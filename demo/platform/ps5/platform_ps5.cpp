// The PS5 side of src/platform/platform.h. The game calls these; the work is done by the ps5_*.cpp files next to this one.
// SPDX-License-Identifier: GPL-3.0-or-later
#include "platform/platform.h"
#include <algorithm>
#include <atomic>
#include <cstdio>
#include <pthread.h>
#include "ps5_app.h"
#include "ps5_console.h"
#include "ps5_graphics.h"
#include "ps5_log.h"
#include "ps5_pad.h"
#include "ps5_screen.h"
#include "ps5_sound.h"

namespace {
pthread_t gGameThread; std::atomic<bool> gHaveGameThread{false};
std::atomic<u64> gSwaps{0}; std::atomic<int> gFatalWaiting{0}; char gFatalText[1200] = ""; bool gInFatal = false, gToldFatal = false;
double gLastSwap = 0; int gSteady = 0, gBadSwaps = 0, gFirstOnes = 0;

// How fast the game runs, one line in the log every half minute. This is what we need to know to tune it for the real console.
struct Speed { double from = 0, work = 0, wait = 0, worst = 0, mostWork = 0; int pictures = 0, late = 0; } gSpeed;
void measure(double work, double wait) {                                   // seconds spent on this picture by us, and by the graphics chip and the TV after that
  Speed& s = gSpeed; double now = ps5::seconds(), gap = work + wait; if (!ps5::startupIsFinished() || gap > 1) { s = {}; return; }      // a pause is not slowness
  if (!s.pictures) s.from = now - gap;
  s.pictures++; s.work += work; s.wait += wait; s.worst = std::max(s.worst, gap); s.mostWork = std::max(s.mostWork, work); s.late += gap > 0.025; if (now - s.from < 30) return;
  ps5::SoundStats a = ps5::soundStats(true); double n = s.pictures;
  logf("speed: %.1f pictures a second, %d of %d late, slowest %.0f ms; our own work %.1f ms (most %.1f), then waiting %.1f ms; sound: slowest block %.1f of 5.3 ms, %u late", n / (now - s.from), s.late, s.pictures, s.worst * 1000, s.work / n * 1000, s.mostWork * 1000, s.wait / n * 1000, double(a.worstMs), a.late); s = {};
}

// Shows a message on the TV by whichever way still works, and waits for a button.
void showFatal(const char* message) {
  static ps5::Canvas page; static char log[12000]; gInFatal = gToldFatal = true; ps5::soundMixer(nullptr, nullptr); ps5::logSave(); ps5::notify("Headlights: %.300s", message);
  ps5::logTail(log, sizeof log); char footer[200]; snprintf(footer, sizeof footer, "Take a photo of this page. The log is %s. Press CROSS to go on.", ps5::logWhere());
  ps5::drawReport(page, "HEADLIGHTS ran into a problem", message, log, footer);
  const bool had = ps5::graphicsRunning(); bool shown = had && ps5::graphicsShow(page) && ps5::graphicsShow(page); const bool lost = had && !shown;
  if (!shown) { ps5::graphicsStop(); shown = ps5::screenOpen(); if (shown) ps5::screenShow(page); }
  PadState pad; bool released = false; int round = 0;                       // a button still held from the game does not count
  for (double t0 = plat::seconds(); plat::seconds() - t0 < 600; round++) {
    ps5::padRead(pad); if (!(pad.buttons & BTN_CROSS)) released = true; else if (released) break;
    if (round % 60 == 59 && ps5::graphicsRunning()) ps5::graphicsShow(page);
    ps5::stillAlive(); sceKernelUsleep(16000);
  }
  ps5::screenClose(); gInFatal = false; if (lost) ps5::quit("the game cannot go on without a picture");
}
}

namespace ps5 {
void setGameThread() { gGameThread = pthread_self(); gHaveGameThread = true; }
bool onGameThread() { return gHaveGameThread && pthread_equal(pthread_self(), gGameThread); }
u64 swapCount() { return gSwaps; }
bool fatalWasShown() { return gToldFatal; }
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
  double done = seconds(); if (!ps5::graphicsSwap()) { if (++gBadSwaps == 3) fatal("The console stopped showing our pictures."); return; }
  gBadSwaps = 0; double now = seconds(); u64 n = ++gSwaps; if (n > 1) measure(done - gLastSwap, now - done);
  if (ps5::graphicsLoading(false)) { gFirstOnes = 1; logf("first picture drawn by the game's own code"); }
  else if (gFirstOnes && gFirstOnes < 6) logf("picture %d came %.0f ms later", ++gFirstOnes, (now - gLastSwap) * 1000);      // the first ones build the last bits of the shaders
  // Loading counts as finished when the game says so ("loading finished ..." in the log) or, failing that, once it has run smoothly for a while.
  gSteady = now - gLastSwap < 0.1 ? gSteady + 1 : 0; gLastSwap = now;
  if (!ps5::startupIsFinished() && gSteady > 300) ps5::startupFinished();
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
bool headlessContext(int, int) { return false; }

void fatal(const char* message) {
  logf("FATAL: %s", message); ps5::logSave();
  if (ps5::onGameThread()) { if (!gInFatal) showFatal(message); return; }
  int none = 0; if (gFatalWaiting.compare_exchange_strong(none, 1)) { snprintf(gFatalText, sizeof gFatalText, "%s", message); gFatalWaiting = 2; }      // only the game thread may draw; it looks here every frame
}
}
