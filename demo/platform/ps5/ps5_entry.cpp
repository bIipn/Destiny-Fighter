// Where the PS5 app begins. The first thread starts the game on a thread of its own, with a stack whose size we know,
// and then keeps house: it writes the log, notices when a step hangs, and never draws.
// SPDX-License-Identifier: GPL-3.0-or-later
#include <atomic>
#include <cstdio>
#include <cstdlib>
#include <fcntl.h>
#include <pthread.h>
#include <sys/stat.h>
#include <unistd.h>
#include "diagnostics.h"
#include "gfx/gpu.h"
#include "platform/platform.h"
#include "ps5_app.h"
#include "ps5_console.h"
#include "ps5_graphics.h"
#include "ps5_heap.h"
#include "ps5_log.h"
#include "ps5_pad.h"
#include "ps5_screen.h"
#include "ps5_sound.h"

#ifndef DF_NO_GAME
int gameMain(int argc, char** argv);                                       // src/game/main.cpp
#endif

namespace ps5 {
namespace {
std::atomic<bool> gDone{false}; std::atomic<double> gAlive{0};
constexpr u32 TEST_PAGE = BTN_L1 | BTN_R1;                                 // held while the app starts

// Pictures need by far the most memory, and the driver silently leaves out what does not fit. So the console is asked how much there is,
// and the pictures are made smaller to suit before the first one is read. What each size needs was measured with test/real_driver.c.
void checkMemory() {
  static const struct { int size; double needs; const char* name; } sizes[] = {{0, 3.7, "full size"}, {1024, 2.0, "half size"}, {512, 1.1, "small"}}; constexpr double MB = 1024.0 * 1024, GB = MB * 1024;
  stepBegin(S_MEMORY); void* volatile first = malloc(64); free(first);      // the first malloc of all sets up the game's own memory
  HeapInfo h; ps5_heap_info(&h); const double left = double(ps5_memory_left(u64(6) << 30)) / GB; int i = 0; while (left > 0 && i < 2 && left < sizes[i].needs) i++;      // 0: the question itself failed, which says nothing
  const LastRun& l = lastRun(); bool before = false;
  if (l.sameBuild && (l.ranOut || l.heldBack)) { int j = l.pictures > 512 ? 1 : l.pictures ? 2 : 0; if (l.ranOut && j < 2) j++; if (j > i) { i = j; before = true; } }
  logf("  the console has %.1f GB for pictures in all, %.1f GB or more are free", double(sceKernelGetDirectMemorySize()) / GB, left);
  gMostPixels = sizes[i].size; if (gMostPixels) logf("pictures no larger than %d%s", gMostPixels, before ? ", because an earlier start ran out of memory" : "");
  stepEnd(S_MEMORY, h.arenas && !i ? GOOD : WARNING, "%.0f MB for the game, %.1f GB%s for pictures: %s", double(h.reserved) / MB, left, left >= 6 ? " or more" : "", sizes[i].name);
}

// build.sh writes a list of every file with its size. Copying over a network often leaves files out or half done, and this finds them.
double gAllBytes = 0; const char* gFilesHelp = "Some of the game's files are missing or damaged. Please copy the whole folder to the console again. The list is below.";
void checkFiles() {
  stepBegin(S_FILES); FILE* f = fopen(PS5_APP0 "/assets/files.list", "rb"); if (!f) { stepEnd(S_FILES, FAILED, "the list of files is missing: was the whole folder copied?"); return; }
  char row[400], first[200] = ""; int all = 0, bad = 0, textFiles = 0; double bytes = 0;
  while (fgets(row, sizeof row, f)) {
    char* name = nullptr; long long want = strtoll(row, &name, 10); if (!name || *name != ' ') continue;
    name++; name[strcspn(name, "\r\n")] = 0; char path[500]; snprintf(path, sizeof path, PS5_APP0 "/%s", name); all++; bytes += double(want);
    int fd = open(path, O_RDONLY, 0); struct stat st; long long have = fd >= 0 && fstat(fd, &st) == 0 ? (long long)st.st_size : -1; if (fd >= 0) close(fd); if (have == want) continue;
    if (++bad <= 20) { if (have < 0) logf("  missing: %s", name); else logf("  %s: %s, %lld bytes instead of %lld", have < want ? "incomplete" : "changed on the way", name, have, want); }
    if (bad == 1) snprintf(first, sizeof first, "%s", name);
    if (size_t n = strlen(name); n > 4 && !strcmp(name + n - 4, ".txt")) textFiles++;
  }
  fclose(f); gAllBytes = bytes; if (!bad) { stepEnd(S_FILES, GOOD, "%d files, %.0f MB, all complete", all, bytes / 1e6); return; }
  // nexHEN's network server refuses everything that is sent "as text", which FileZilla does by itself with files called .txt.
  if (textFiles == bad) gFilesHelp = "Only .txt files are missing or damaged, so the copying program sent them in text mode. In FileZilla choose Transfer > Transfer type > Binary, then copy the whole folder again.";
  stepEnd(S_FILES, FAILED, "%d of %d missing or damaged, first: %.50s", bad, all, first);
}

void startPad() {
  stepBegin(S_PAD); if (leaveOut(S_PAD)) return;
  if (!padStart()) { stepEnd(S_PAD, FAILED, "the controller service did not start"); return; }
  PadState p; for (int i = 0; i < 40 && !p.connected; i++) { padRead(p); if (!p.connected) sceKernelUsleep(15000); }
  char note[80]; padStatus(note, sizeof note); stepEnd(S_PAD, p.connected ? GOOD : WARNING, "%s%s", note, p.connected ? "" : ": switch the controller on, it can join late");
}
void startSound() {
  stepBegin(S_SOUND); if (leaveOut(S_SOUND)) return;
  char note[100]; bool ok = soundStart(note, sizeof note); stepEnd(S_SOUND, ok ? GOOD : WARNING, "%s", note);
}

// What went wrong last time, on a page of its own. If there was no picture last time, this comes before OpenGL is tried again, on the plain
// page; if that one is what went wrong, there is only a message in the corner.
void tellLastStory() {
  const LastRun& l = lastRun(); char text[400], where[120]; snprintf(where, sizeof where, "%s step %d of %d (%s)", l.ended ? "soon after" : "at", l.step + 1, S_COUNT, l.where);
  if (l.finished) snprintf(text, sizeof text, "The game crashed last time. Below is the end of that log. Nothing is broken in your console, and you can simply play again.");
  else snprintf(text, sizeof text, "The last start stopped %s. Below is the end of its log.", where);
  if (!graphicsRunning() && l.sameBuild && l.plainPage) { logf("plain page left out, because an earlier start stopped there"); notify("Headlights: the last start stopped %s. Please send the file /data/headlights-before.log.", where); return; }
  showPage(l.finished ? "HEADLIGHTS crashed last time" : l.testPage ? "The test page crashed last time" : "HEADLIGHTS did not get a picture last time", text, l.tail, "headlights-before.log", l.finished ? "to play. It also goes on by itself after a minute" : "to try again. It also goes on by itself after a minute", 60);
}

bool systemLine(int i, char* out, size_t room) {
  HeapInfo h; ps5_heap_info(&h); SoundStats s = soundStats(); double mb = 1024.0 * 1024.0; char pads[80];
  switch (i) {
    case 0: snprintf(out, room, "game memory   %.0f MB in use, %.0f MB at most, %.0f MB reserved, %llu refused", double(h.live) / mb, double(h.peak) / mb, double(h.reserved) / mb, (unsigned long long)h.failures); return true;
    case 1: snprintf(out, room, "sound         %s, %llu blocks, slowest %.2f ms, %u late", s.open ? "playing" : "!! no output", (unsigned long long)s.blocks, double(s.worstMs), s.late); return true;
    case 2: padStatus(pads, sizeof pads); snprintf(out, room, "controllers   %s", pads); return true;
    case 3: snprintf(out, room, "log           %s", logWhere()); return true;
    default: return false;
  }
}
bool stepLine(int i, char* out, size_t room) {
  if (i >= S_COUNT) return false;
  const Step& s = steps()[i]; static const char* const mood[] = {"-", "...", "ok", "!!", "FAILED"}; snprintf(out, room, "%2d %-27s %-7s %8.1f ms  %.42s%s", i + 1, s.name, mood[s.state], double(s.ms), s.note, strlen(s.note) > 42 ? ".." : ""); return true;
}
bool copyLog(char* where, size_t room) { logSave(); return logCopyToUsb(where, room); }

// The test page lets the person choose how good the game should look, for this one start.
const char* const kQuality[] = {"low", "normal", "high", nullptr}; int gQuality = 1;
#ifdef DF_NO_GAME
constexpr bool TEST_ONLY = true; int playGame() { return 0; }
#else
constexpr bool TEST_ONLY = false;
int playGame() {                                                           // the game gets its options from us, never from whatever started the app
  static char name[] = "headlights", low[] = "--low", high[] = "--high"; char* args[] = {name, gQuality == 0 ? low : gQuality == 2 ? high : nullptr, nullptr};
  if (args[1]) logf("picture quality chosen on the test page: %s", kQuality[gQuality]);
  graphicsLoading(true, gAllBytes); return gameMain(args[1] ? 2 : 1, args);
}
#endif

void testPage(const char* why) {
  DiagnosticsHost host; host.why = why; host.line = systemLine; host.step = stepLine; host.copyLog = copyLog; host.lastLog = lastRun().tail; host.mayPlay = !TEST_ONLY; host.choices = kQuality; host.choice = &gQuality; host.tick = stillAlive;
  logf("%s", why); testPageOpen(true); runDiagnostics(host); testPageOpen(false);
}

void* gameThread(void*) {
  // What went wrong last time matters only if it was this very program: a new build deserves a fresh start.
  setGameThread(); knowStack(); const LastRun& last = lastRun(); const bool crashed = last.sameBuild && last.crashed, stuck = last.sameBuild && last.failed && !last.finished;      // stuck: it never got as far as the game
  const bool dark = stuck && last.step <= S_PICTURE && (last.step > S_SOUND || (last.step == S_SOUND && last.ended));                                                            // dark: nor to a picture on the TV
  checkMemory(); checkFiles(); startPad(); bool held = padHolding(TEST_PAGE); startSound(); held = held || padHolding(TEST_PAGE);
  if (dark || (crashed && last.testPage)) tellLastStory();
  const bool picture = graphicsStart(1920, 1080), files = steps()[S_FILES].state != FAILED; held = held || padHolding(TEST_PAGE);
  if (!files) plat::fatal(gFilesHelp);
  if (!picture) { plat::fatal("The graphics did not start, so there is no picture. The last lines below say at which step."); gDone = true; return nullptr; }
  if (crashed && last.finished && !last.testPage) tellLastStory();
  if (TEST_ONLY || held || (stuck && !last.testPage)) {
    char why[200]; if (TEST_ONLY) snprintf(why, sizeof why, "This build has no game inside, only this page."); else if (held) snprintf(why, sizeof why, "Opened because L1 and R1 were held.");
    else snprintf(why, sizeof why, "Opened because the last start stopped %s step %d: %s.", last.ended ? "after" : "at", last.step + 1, last.where);
    testPage(why);
  }
  if (int result = playGame(); result != 0) { logf("the game ended with %d", result); if (!fatalWasShown()) plat::fatal("The game stopped by itself."); }
  gDone = true; return nullptr;
}

bool startGame() {
  for (size_t mb : {8, 4, 2}) {
    pthread_attr_t a; pthread_attr_init(&a); pthread_attr_setstacksize(&a, mb * 1024 * 1024); pthread_attr_setdetachstate(&a, PTHREAD_CREATE_DETACHED);
    pthread_t t; int rc = pthread_create(&t, &a, gameThread, nullptr); pthread_attr_destroy(&a); if (rc == 0) { logf("game thread: started with a %d MB stack", int(mb)); return true; }
    logf("game thread: a %d MB stack was refused (error %d)", int(mb), rc);
  }
  return false;
}

// Everything that must not hold up the game.
[[noreturn]] void keepHouse() {
  double last = seconds(), saved = last, moved = last, nextTry = 15; u64 swaps = 0; int toldStep = -1; bool toldStuck = false, savedFinish = false;
  for (;;) {
    sceKernelUsleep(100000); double now = seconds(); if (now - last > 2.5) { logf("the app was asleep for %.0f seconds", now - last); moved = now; stillAlive(); } last = now;
    if (gDone) quit("the game is over");
    double since = 0; int step = runningStep(&since); const bool loading = step == S_GAME; const double patience = loading ? 60 : 15;
    if (u64 n = swapCount(); n != swaps) { swaps = n; moved = now; toldStuck = false; }
    if (step >= 0 && step != toldStep && now - since > patience && now - gAlive > patience && now - moved > patience) {
      toldStep = step; notify("Headlights: \"%s\" is taking very long. If nothing happens, close the app and start it again: it will then show what went wrong.", steps()[step].name); logf("  last file opened: %s", lastFile()); logSave();
    }
    if (startupIsFinished() && swaps && !toldStuck && now - moved > 10 && now - gAlive > 10) { toldStuck = true; logf("the picture has not changed for 10 seconds"); logSave(); }
    if (startupIsFinished() && !savedFinish) { savedFinish = true; HeapInfo h; ps5_heap_info(&h); logf("memory after loading: %llu MB in use, %llu MB at most", (unsigned long long)(h.live >> 20), (unsigned long long)(h.peak >> 20)); logSave(); saved = now; }
    if ((logUnsaved() && now - saved > 5) || now > nextTry) { if (now > nextTry) nextTry = now + 30; logSave(); saved = now; }
  }
}
}

void stillAlive() { gAlive = seconds(); }

void quit(const char* why) {
  soundMixer(nullptr, nullptr); logf("%s", why); logf("closed normally"); logSave();
  int rc = sceSystemServiceLoadExec("exit", nullptr); logf("the console did not close the app (0x%08x)", unsigned(rc)); logSave();
  for (;;) sceKernelUsleep(1000000);
}

// Every file the program opens comes past here (from ps5_shims.c).
extern "C" void ps5_file_opened(const char* path) { if (path) { logFile(path); graphicsReading(path); if (onGameThread()) watchMemory(); } }

// The graphics driver ends the program like this when the graphics chip stops answering. Say so before going.
extern "C" [[noreturn]] void ps5_stopped(const char* how, int status) {
  char line[160]; snprintf(line, sizeof line, "*** CRASH: the program was stopped from inside by %s (%d); the lines above say why", how, status); crashText(line); crashSave();
  notify("Headlights had to stop. Start it again, and it will show what went wrong."); crashSave(); sceKernelUsleep(1500000); sceSystemServiceLoadExec("exit", nullptr);
  for (;;) sceKernelUsleep(1000000);
}
}

int main() {
  using namespace ps5;
  logOpen(); knowStack(); catchCrashes(); stepBegin(S_LOG);
  char where[80]; snprintf(where, sizeof where, "%s", logWhere()); stepEnd(S_LOG, where[0] == 'n' ? WARNING : GOOD, "%s", where);
  if (!startGame()) { logf("no thread could be made, so the game runs on the first one"); gameThread(nullptr); quit("the game is over"); }
  keepHouse();
}
