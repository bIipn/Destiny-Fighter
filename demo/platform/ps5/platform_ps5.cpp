// The PS5 side of src/platform/platform.h. The game calls these; the work is done by the ps5_*.cpp files next to this one.
// SPDX-License-Identifier: GPL-3.0-or-later
#include "platform/platform.h"
#include <algorithm>
#include <atomic>
#include <cstdio>
#include <pthread.h>
#include "gfx/gpu.h"
#include "ps5_app.h"
#include "ps5_console.h"
#include "ps5_graphics.h"
#include "ps5_heap.h"
#include "ps5_log.h"
#include "ps5_pad.h"
#include "ps5_screen.h"
#include "ps5_sound.h"

namespace {
pthread_t gGameThread; std::atomic<bool> gHaveGameThread{false};
std::atomic<u64> gSwaps{0}; std::atomic<int> gFatalWaiting{0}; char gFatalText[1200] = ""; bool gInFatal = false, gToldFatal = false;
double gLastSwap = 0, gBadSince = 0, gFirstAt = 0; int gSteady = 0, gBadSwaps = 0, gOwn = 0;       // gOwn: pictures drawn by the game's own code

// How fast the game runs, one line in the log every half minute. This is what we need to know to tune it for the real console.
struct Speed { double from = 0, work = 0, worst = 0, mostWork = 0; int pictures = 0, late = 0; } gSpeed;
void measure(double gap, double work) {                                    // seconds since the last picture, and how much of that the processor really worked for it
  Speed& s = gSpeed; double now = ps5::seconds(); if (!ps5::startupIsFinished() || gap > 1) { s = {}; return; }      // a pause is not slowness
  if (!s.pictures) s.from = now - gap;
  s.pictures++; s.work += work; s.worst = std::max(s.worst, gap); s.mostWork = std::max(s.mostWork, work); s.late += gap > 0.025; if (now - s.from < 30) return;
  ps5::SoundStats a = ps5::soundStats(true); double n = s.pictures;
  logf("speed: %.1f pictures a second, %d of %d late, slowest %.0f ms; the processor worked %.1f ms on each (most %.1f), the rest was waiting for the graphics chip and the TV; sound: slowest block %.1f of 5.3 ms, %u late", n / (now - s.from), s.late, s.pictures, s.worst * 1000, s.work / n * 1000, s.mostWork * 1000, double(a.worstMs), a.late);
  // The game has turned its quality down long before this. If it still crawls after a whole minute, the next start uses the light picture. If it is only not smooth, the player decides.
  static int crawls = 0, jerks = 0; const double rate = n / (now - s.from); s = {}; crawls = rate < 26 ? crawls + 1 : 0; jerks = rate < 45 ? jerks + 1 : 0;
  if (crawls == 2) logf("too slow: only %.0f pictures a second", rate);
  if (ps5::lightPicture()) return;
  if (crawls == 2) ps5::notify("Headlights runs at only %.0f pictures a second. Close it and start it again: it then uses its light picture.", rate);
  else if (jerks == 2) ps5::notify("Headlights runs at %.0f pictures a second. For a smoother fight: close it, hold L1 and R1 as it starts, and choose the light picture with LEFT.", rate);
}

void showFatal(const char* message, const char* cross = "to go on") {
  static char log[12000]; gInFatal = gToldFatal = true; ps5::soundMixer(nullptr, nullptr); ps5::logSave(); ps5::notify("Headlights: %.300s", message); ps5::logTail(log, sizeof log);
  const bool had = ps5::graphicsRunning(); ps5::showPage("HEADLIGHTS ran into a problem", message, log, "headlights.log", had ? cross : "to close the game", 600);
  gInFatal = false; if (had && !ps5::graphicsRunning()) ps5::quit("the game cannot go on without a picture");
}

// A picture that is black from edge to edge, seconds after loading, is an error that nothing else would report. Three looks, because a scene may fade in.
void lookAtPicture(double since) {
  static constexpr double when[] = {3, 8, 20}; static int looks = 0; if (looks == 3 || since < when[looks]) return;
  int brightest = 0; float average = 0; if (!ps5::graphicsLook(brightest, average)) { looks = 3; return; }
  logf("a look at the picture after %.0f seconds: brightness %.0f of 255, the brightest spot %d", since, double(average), brightest); glCheck("the first pictures of the game");
  if (brightest >= 8) looks = 3; else if (++looks == 3) plat::fatal("The game is running, but its picture is completely black. That is a mistake in the game, not in your console. Please close the game and start it once more: it then draws in its other way.");
}
}

namespace ps5 {
void setGameThread() { gGameThread = pthread_self(); gHaveGameThread = true; }
bool onGameThread() { return gHaveGameThread && pthread_equal(pthread_self(), gGameThread); }
u64 swapCount() { return gSwaps; }
bool fatalWasShown() { return gToldFatal; }

bool showPage(const char* title, const char* message, const char* log, const char* file, const char* cross, double most) {
  static Canvas page; char footer[200]; auto draw = [&](const char* button) { logAsk(footer, sizeof footer, file, button); drawReport(page, title, message, log, footer); };
  draw(cross); const bool had = graphicsRunning(); bool shown = had && graphicsShow(page) && graphicsShow(page);      // twice: the TV swaps between two pictures
  if (!shown) {
    graphicsStop(); if (had) draw("to close the game");
    logf("plain page opened"); logSave(); shown = screenOpen(); if (shown) screenShow(page); logf(shown ? "plain page shown" : "plain page: not possible"); logSave();
  }
  PadState pad; bool released = false; int round = 0;                       // a button still held from the game does not count
  for (double t0 = seconds(); seconds() - t0 < most; round++) {
    padRead(pad); if (!((pad.buttons | pad.tapped) & BTN_CROSS)) released = true; else if (released) break;
    if (round % 60 == 59 && graphicsRunning()) graphicsShow(page);
    stillAlive(); sceKernelUsleep(16000);
  }
  screenClose(); return shown;
}

// The driver leaves out whatever it has no memory for, and goes on. If that is a picture the game draws into, the whole screen stays black.
void watchMemory() {
  static bool told = false; if (told || gInFatal || !outOfPictureMemory()) return; told = true; logf("out of picture memory");
  if (gMostPixels && gMostPixels <= 512) { showFatal("The PS5 does not have enough free memory, not even for small pictures, so parts of the screen may stay black. Please close everything else that is running, restart the console, and try once more."); return; }
  showFatal("The PS5 does not have enough free memory for all of the game's pictures, so parts of the screen would stay black. Press CROSS to close the game, then start it again: it will use smaller pictures by itself.", "to close the game");
  quit("closed, so that it can start again with smaller pictures");
}
void gameIsLoaded() { loadingFinished(); if (onGameThread()) graphicsPage(); }      // the page stays until the game draws, so it has to say what we are waiting for
}

namespace plat {
bool init(const PlatformConfig& cfg) {
  if (!ps5::graphicsRunning() && !ps5::graphicsStart(cfg.width, cfg.height)) { fatal("The graphics did not start, so there is no picture. The last lines below say at which step."); return false; }
  return true;
}
void shutdown() { ps5::soundMixer(nullptr, nullptr); ps5::padRumble(0, 0, 0); }

bool pump(PadState& pad) {
  if (gFatalWaiting == 2) { gFatalWaiting = 0; showFatal(gFatalText); }      // another thread asked for it
  ps5::padRead(pad); return true;                                            // a PS5 app is closed from the PS menu, so there is never a reason to stop here
}

void swap() {
  ps5::watchMemory(); if (gOwn) lookAtPicture(seconds() - gFirstAt);
  double done = seconds();
  if (!ps5::graphicsSwap()) {                                               // after a sleep the console may need a moment before it shows pictures again
    if (!gBadSwaps++) gBadSince = done;
    if (gBadSwaps >= 3 && seconds() - gBadSince > 5) fatal("The PS5 stopped showing the game's pictures. That can happen after rest mode. Please start the game again."); else sceKernelUsleep(50000);
    return;
  }
  if (gBadSwaps) logf("the console shows our pictures again, after %d that it refused", gBadSwaps);
  static double ownBefore = 0; const double own = ps5::ownTime();
  gBadSwaps = 0; double now = seconds(); u64 n = ++gSwaps; if (n > 1) measure(now - gLastSwap, own - ownBefore);
  ownBefore = own;
  if (ps5::graphicsLoading(false)) { gOwn = 1; gFirstAt = now; logf("first picture drawn by the game's own code"); }
  else if (gOwn && ++gOwn <= 6) logf("picture %d came %.0f ms later", gOwn, (now - gLastSwap) * 1000);      // the first ones build the last bits of the shaders
  // The start counts as finished when the game has said that it is loaded and has shown some pictures, or, if it never says so, once it has run smoothly for a while.
  gSteady = now - gLastSwap < 0.1 ? gSteady + 1 : 0; gLastSwap = now;
  if (!gOwn || ps5::startupIsFinished() || !((ps5::runningStep(nullptr) == ps5::S_FIRST && gOwn >= 20) || gSteady > 300)) return;
  ps5::startupFinished(); logf("memory for pictures: %.1f GB or more are still free", double(ps5_memory_left(u64(6) << 30)) / (1 << 30));
}
void drawableSize(int& w, int& h) { ps5::graphicsSize(w, h); }
double seconds() { return ps5::seconds(); }
void* glProc(const char* name) { return ps5::graphicsFunction(name); }
const char* assetRoot() { return PS5_APP0 "/assets/"; }
const char* saveRoot() { return PS5_DOWNLOAD0 "/"; }

bool startAudio(void (*mix)(float*, int, void*), void* user) { ps5::soundMixer(mix, user); bool open = ps5::soundStats().open; logf("sound: the game's mixer is %s", open ? "playing" : "waiting for an output"); return open; }
void stopAudio() { ps5::soundMixer(nullptr, nullptr); }
void rumble(float low, float high, int ms) { ps5::padRumble(low, high, ms); }
void lightbar(float r, float g, float b) { ps5::padLight(r, g, b); }
// Two players: pump() first, then pads(). who: 0 or 1.
int pads(PadState out[2]) { return ps5::padBoth(out); }
void rumble2(int who, float low, float high, int ms) { ps5::padRumble(low, high, ms, who); }
void lightbar2(int who, float r, float g, float b) { ps5::padLight(r, g, b, who); }
bool headlessContext(int, int) { return false; }

void fatal(const char* message) {
  logf("FATAL: %s", message); ps5::logSave();
  if (ps5::onGameThread()) { if (!gInFatal) showFatal(message); return; }
  int none = 0; if (gFatalWaiting.compare_exchange_strong(none, 1)) { snprintf(gFatalText, sizeof gFatalText, "%s", message); gFatalWaiting = 2; }      // only the game thread may draw; it looks here every frame
}
}
