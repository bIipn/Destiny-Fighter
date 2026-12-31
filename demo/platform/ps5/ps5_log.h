// The log lives in memory and goes to files only at safe moments: every start-up step, when loading is done,
// on errors and on the way out. So a crash still leaves a useful file, and the game never waits for a disk.
//
// Files: /download0/headlights.log always, /data/headlights.log when the console lets us (that one can be
// fetched over the network). The log of the start before this one is kept next to it as headlights-before.log.
// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <cstddef>
#include "core/math.h"

namespace ps5 {
// ---- the log
double seconds();                                        // since the program started
double ownTime();                                        // how long the processor has worked for this thread, without its waiting; 0 if the console does not tell
void logOpen();
void logText(const char* text, size_t n, const char* tag = nullptr);     // any thread; adds the time and a line end
void logSave();                                          // write what is new to the files (any thread, a few milliseconds)
bool logUnsaved();                                       // is there anything new?
size_t logTail(char* out, size_t room);                  // the last lines, for showing on screen
const char* logWhere();                                  // where the person can find the log, in words
void logAsk(char* out, size_t room, const char* file, const char* cross);      // the last line of a page: what to send, and what the button does
bool logCopyToUsb(char* where, size_t room);             // the whole log onto the first USB stick we can see
void notify(const char* fmt, ...) __attribute__((format(printf, 1, 2)));  // a message in the corner of the TV; works without any picture of ours
void logFile(const char* path);                          // remembers the file the program opened last, for crash reports
const char* lastFile();
const char* lastShader();                                // and the last shader file, so the log can say which one is being built

// ---- the start-up checklist
enum StepId { S_LOG, S_MEMORY, S_FILES, S_PAD, S_SOUND, S_EGL, S_WINDOW, S_CONTEXT, S_FUNCTIONS, S_VERSION, S_PICTURE, S_SHADER, S_GAME, S_FIRST, S_COUNT };
enum StepState : u8 { WAITING, RUNNING, GOOD, WARNING, FAILED };

// ---- the start before this one, read from its log
struct LastRun {
  bool known = false, sameBuild = false;                        // sameBuild: it was this very program, so what it could not do will not work now either
  bool finished = false, crashed = false, closed = false;       // finished: the game had started and shown its first pictures. closed: by itself, in good order
  bool testPage = false;                                        // it ended while the test page was open
  bool failed = false;                                          // it crashed, or it stopped before the game had started
  int step = -1; bool ended = false; char where[80] = "";       // the last start-up step it began, and whether it got to the end of it
  u32 leftOut = 0;                                              // one bit for every step it left out because of a crash
  bool plainPage = false;                                       // the page without OpenGL stopped it, or was left out for that reason
  char quality[12] = ""; bool slow = false, badPicture = false; // how good the game was asked to look, and like that it was far too slow, or did not get through its first pictures, or the graphics driver gave up, or all was black
  int pictures = 0; bool ranOut = false, heldBack = false;      // no picture was larger than this (0: as they come), the memory for pictures ran out, and: they were made smaller because it had run out before
  char tail[6000] = "";                                         // the end of its log
};
const LastRun& lastRun();
bool leaveOut(StepId id);                                // did this very program die in this step before? Then the step is ended as "left out", and the caller goes on without it

struct Step { const char* name; StepState state; float ms; char note[100]; };
const Step* steps();
void stepBegin(StepId id);                               // saved to the file before the work starts, so the file shows where it stopped
void stepEnd(StepId id, StepState state, const char* fmt, ...) __attribute__((format(printf, 3, 4)));
void stepNote(StepId id, const char* fmt, ...) __attribute__((format(printf, 2, 3)));      // how far it is, for the page on the TV
int runningStep(double* since);                          // -1 when nothing is being waited for
void loadingFinished();                                  // the game is loaded; its first pictures are the last step
void startupFinished();                                  // those were shown too: the next start will not open the test page
void testPageOpen(bool open);                            // closing the app from the test page is not a failed start either
bool startupIsFinished();
void pictureLost();                                      // the console refused memory for a picture, so something on the screen will stay black
bool outOfPictureMemory();                               // has that happened?

// ---- for the crash handler: the same without waiting for anybody
void crashText(const char* text);
void crashSave();
}
extern "C" void ps5_driver_text(const char* text, size_t n);   // what the graphics driver prints, a piece at a time (from ps5_shims.c)
