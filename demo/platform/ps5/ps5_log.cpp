// SPDX-License-Identifier: GPL-3.0-or-later
#include "ps5_log.h"
#include <cerrno>
#include <cstdarg>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <ctime>
#include <fcntl.h>
#include <pthread.h>
#include <sys/stat.h>
#include <unistd.h>
#include "platform/platform.h"
#include "ps5_app.h"
#include "ps5_console.h"

#ifndef PS5_BUILD_NAME
#define PS5_BUILD_NAME "without a name"                                         // build.sh gives every build a name, so that tools/where.py finds what belongs to it
#define PS5_TITLE "PPSA99280"                                                    // and tells us the title id from param.json
#endif

namespace ps5 {
namespace {
constexpr size_t RING = 512 * 1024;                      // far more than a start-up writes
char gRing[RING]; u64 gTotal = 0;                        // gTotal counts every byte ever logged
pthread_mutex_t gLock = PTHREAD_MUTEX_INITIALIZER, gSaveLock = PTHREAD_MUTEX_INITIALIZER;

struct File { const char* path; const char* before; u64 saved; bool fresh, works; int error; };
File gFiles[] = {
  {PS5_DOWNLOAD0 "/headlights.log", PS5_DOWNLOAD0 "/headlights-before.log", 0, false, false, 0},
  {PS5_DATA "/headlights.log", PS5_DATA "/headlights-before.log", 0, false, false, 0},
};
constexpr u64 MAX_FILE = 4 * 1024 * 1024;                // stop there: a log that fills the disk helps nobody

LastRun gLast;
Step gSteps[S_COUNT] = {
  {"log file", WAITING, 0, ""}, {"memory", WAITING, 0, ""}, {"game files", WAITING, 0, ""}, {"controller", WAITING, 0, ""}, {"sound", WAITING, 0, ""},
  {"graphics library (EGL)", WAITING, 0, ""}, {"picture on the TV (window)", WAITING, 0, ""}, {"OpenGL context", WAITING, 0, ""}, {"OpenGL functions", WAITING, 0, ""},
  {"OpenGL version", WAITING, 0, ""}, {"first picture shown", WAITING, 0, ""}, {"shader test", WAITING, 0, ""}, {"loading the game", WAITING, 0, ""}, {"first pictures of the game", WAITING, 0, ""},
};
volatile int gRunning = -1; double gRunningSince = 0; volatile bool gFinished = false, gTestPage = false, gRanOut = false;
char gLastFile[200] = "none", gLastShader[64] = "of the PS5 side";

void put(const char* s, size_t n) {                      // the caller holds the lock
  if (n > RING) { s += n - RING; n = RING; }
  size_t at = size_t(gTotal % RING), first = n < RING - at ? n : RING - at;
  memcpy(gRing + at, s, first); memcpy(gRing, s + first, n - first); gTotal += n;
}
void putLine(const char* s, size_t n, const char* tag) {
  while (n && (s[n - 1] == '\n' || s[n - 1] == '\r')) n--;
  // Whole numbers only: printing fractions can ask for memory, which must not happen inside the crash handler.
  int ms = int(seconds() * 1000); char head[48]; int h = snprintf(head, sizeof head, "[%4d.%03d] %s%s", ms / 1000, ms % 1000, tag ? tag : "", tag ? ": " : "");
  put(head, size_t(h)); put(s, n); put("\n", 1);
}
size_t copyOut(u64 from, char* out, size_t room, u64* start) {           // the caller holds the lock
  u64 oldest = gTotal > RING ? gTotal - RING : 0; if (from < oldest) from = oldest;
  size_t n = size_t(gTotal - from); if (n > room) n = room;
  size_t at = size_t(from % RING), first = n < RING - at ? n : RING - at;
  memcpy(out, gRing + at, first); memcpy(out + first, gRing, n - first); *start = from; return n;
}
bool writeAll(int fd, const char* p, size_t n) { while (n) { ssize_t k = write(fd, p, n); if (k <= 0) return false; p += k; n -= size_t(k); } return true; }

void saveFile(File& f, bool mayLock) {
  if (f.fresh && f.saved >= gTotal) return;
  if (!f.fresh) { struct stat st; if (stat(f.path, &st) == 0) rename(f.path, f.before); }      // keep the start before this one
  int fd = open(f.path, O_WRONLY | O_CREAT | (f.fresh ? O_APPEND : O_TRUNC), 0666);
  if (fd < 0) { f.error = errno; f.works = false; return; }
  static char chunk[32 * 1024]; bool ok = true;
  while (f.saved < gTotal && f.saved < MAX_FILE) {
    u64 start = 0; if (mayLock) pthread_mutex_lock(&gLock);
    size_t n = copyOut(f.saved, chunk, sizeof chunk, &start);
    if (mayLock) pthread_mutex_unlock(&gLock);
    if (!n) break;
    if (start > f.saved) { static const char gap[] = "... some lines are missing here ...\n"; ok = writeAll(fd, gap, sizeof gap - 1); }
    if (!ok || !writeAll(fd, chunk, n)) { ok = false; break; }
    f.saved = start + n;
  }
  if (!ok) f.error = errno;
  close(fd); f.fresh = true; f.works = ok; if (ok) f.error = 0;
}

bool gFailedBefore = false;                              // the start before the last one had not finished either
bool starts(const char* s, const char* with) { return strncmp(s, with, strlen(with)) == 0; }
void readLine(const char* s) {                           // one line of the last log, without its time
  LastRun& l = gLast; int k = 0; char name[80] = ""; const bool early = l.step >= S_GAME && !l.finished;      // early: while the game loads or shows its first pictures
  if (sscanf(s, "step %d of %*d: %79[^\n]", &k, name) == 2 && k > 0 && k <= S_COUNT) { l.step = k - 1; l.ended = false; snprintf(l.where, sizeof l.where, "%s", name); }
  else if (l.step >= 0 && !l.ended && (starts(s, "  ok after") || starts(s, "  NOT GREAT after"))) { l.ended = true; if (strstr(s, "left out, because")) l.leftOut |= 1u << l.step; }
  else if (starts(s, "Headlights for PS5")) l.sameBuild = strstr(s, "build " PS5_BUILD_NAME ",") != nullptr;
  else if (starts(s, "start-up finished")) l.finished = true;
  else if (starts(s, "closed normally")) l.closed = true;
  else if (starts(s, "*** CRASH")) { l.crashed = true; l.badPicture |= early || strstr(s, "stopped from inside"); }
  else if (starts(s, "FATAL")) l.badPicture |= early || strstr(s, "completely black");
  else if (starts(s, "message on the TV") && strstr(s, "is taking very long")) l.badPicture |= early;
  else if (starts(s, "picture quality: ")) sscanf(s, "picture quality: %11[a-z]", l.quality);
  else if (starts(s, "too slow")) l.slow = true;
  else if (starts(s, "the start before this one: did NOT")) gFailedBefore = !strstr(s, "on the test page");
  else if (starts(s, "test page opened")) l.testPage = true;
  else if (starts(s, "test page closed")) l.testPage = false;
  else if (starts(s, "plain page opened") || starts(s, "plain page left out")) l.plainPage = true;
  else if (starts(s, "plain page shown")) l.plainPage = false;
  else if (starts(s, "pictures no larger than ")) { l.pictures = atoi(s + 24); l.heldBack = strstr(s, "ran out") != nullptr; }
  else if (starts(s, "out of picture memory")) l.ranOut = true;
}
void readLast(const char* path) {
  int fd = open(path, O_RDONLY, 0); if (fd < 0) return;
  struct stat st; size_t size = fstat(fd, &st) == 0 && st.st_size > 0 ? size_t(st.st_size) : 0; if (size > MAX_FILE + RING) size = MAX_FILE + RING;
  char* text = static_cast<char*>(malloc(size + 1)); size_t have = 0;
  while (text && have < size) { ssize_t n = read(fd, text + have, size - have); if (n <= 0) break; have += size_t(n); }
  close(fd); if (!text) return;
  for (size_t i = 0; i < have; i++) if (!text[i]) text[i] = ' ';
  text[have] = 0; gLast.known = have > 0;
  const char* from = text; if (have > sizeof gLast.tail - 1) { from = text + have - (sizeof gLast.tail - 1); if (const char* nl = strchr(from, '\n')) from = nl + 1; }
  snprintf(gLast.tail, sizeof gLast.tail, "%s", from);
  for (char *line = text, *next; line && *line; line = next) { next = strchr(line, '\n'); if (next) *next++ = 0; const char* at = *line == '[' ? strstr(line, "] ") : nullptr; if (at) readLine(at + 2); }
  gLast.failed = gLast.crashed || (!gLast.finished && !gLast.testPage && !gLast.closed); free(text);
  // It ended without a word: during the first pictures, which take no time, that is the picture's fault. While the game loads, it may be somebody who did not want to wait, unless it happens twice.
  if (gLast.failed && (gLast.step == S_FIRST || (gLast.step == S_GAME && gFailedBefore)) && !gLast.finished) gLast.badPicture = true;
}
}

double seconds() {
  static timespec t0 = {0, 0}; timespec t; clock_gettime(CLOCK_MONOTONIC, &t); if (!t0.tv_sec && !t0.tv_nsec) t0 = t;
  return double(t.tv_sec - t0.tv_sec) + double(t.tv_nsec - t0.tv_nsec) * 1e-9;
}
double ownTime() { timespec t; return clock_gettime(CLOCK_THREAD_CPUTIME_ID, &t) == 0 ? double(t.tv_sec) + double(t.tv_nsec) * 1e-9 : 0; }

void logOpen() {
  seconds();
  readLast(gFiles[0].path); if (!gLast.known) readLast(gFiles[1].path);
  time_t now = time(nullptr); struct tm* t = localtime(&now); char when[40] = "?"; if (t) strftime(when, sizeof when, "%Y-%m-%d %H:%M:%S", t);
  logf("Headlights for PS5, build %s, started %s", PS5_BUILD_NAME, when);
  if (gLast.known) logf("the start before this one: %s, last step \"%s\"%s%s", gLast.finished ? "loaded fully" : "did NOT finish loading", gLast.where, gLast.crashed ? ", CRASHED" : "", gLast.testPage ? ", ended on the test page" : "");
}

void logText(const char* text, size_t n, const char* tag) { pthread_mutex_lock(&gLock); putLine(text, n, tag); pthread_mutex_unlock(&gLock); }

bool logUnsaved() { return gFiles[0].saved < gTotal; }
void logSave() { pthread_mutex_lock(&gSaveLock); for (File& f : gFiles) saveFile(f, true); pthread_mutex_unlock(&gSaveLock); }

size_t logTail(char* out, size_t room) {
  pthread_mutex_lock(&gLock); u64 start = 0; size_t n = copyOut(gTotal > room - 1 ? gTotal - (room - 1) : 0, out, room - 1, &start); pthread_mutex_unlock(&gLock); out[n] = 0;
  if (start) { char* nl = strchr(out, '\n'); if (nl) { n -= size_t(nl + 1 - out); memmove(out, nl + 1, n + 1); } }
  return n;
}
const char* logWhere() { return gFiles[1].works ? "/data/headlights.log" : gFiles[0].works ? "inside the app (/user/download/" PS5_TITLE "/download0.dat)" : "nowhere: no file could be written"; }
void logAsk(char* out, size_t room, const char* file, const char* cross) {
  if (gFiles[1].works) snprintf(out, room, "Please send a photo of this page and the file /data/%s. Press CROSS %s.", file, cross);
  else snprintf(out, room, "Please send a photo of this page. Press CROSS %s.", cross);
}

bool logCopyToUsb(char* where, size_t room) {
  for (int i = 0; i < 8; i++) {
    char path[200]; snprintf(path, sizeof path, PS5_USB "%d/headlights.log", i);
    File usb = {path, path, 0, true, false, 0};          // "fresh": write over an old copy instead of keeping it
    unlink(path); pthread_mutex_lock(&gSaveLock); saveFile(usb, true); pthread_mutex_unlock(&gSaveLock);
    if (usb.works) { snprintf(where, room, "%s", path); logf("log copied to %s", path); return true; }
  }
  snprintf(where, room, "no USB stick the app can see"); return false;
}

void notify(const char* fmt, ...) {
  static SceNotification n; static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER; pthread_mutex_lock(&lock);
  memset(&n, 0, sizeof n); va_list a; va_start(a, fmt); vsnprintf(n.message, sizeof n.message, fmt, a); va_end(a);
  logf("message on the TV: %s", n.message); sceKernelSendNotificationRequest(0, &n, sizeof n, 0); pthread_mutex_unlock(&lock);
}

const LastRun& lastRun() { return gLast; }
void logFile(const char* path) {
  snprintf(gLastFile, sizeof gLastFile, "%s", path); size_t n = strlen(path);
  if (n > 5 && !strcmp(path + n - 5, ".frag")) { const char* base = strrchr(path, '/'); snprintf(gLastShader, sizeof gLastShader, "%s", base ? base + 1 : path); }
}
bool leaveOut(StepId id) {
  const LastRun& l = gLast; if (!l.sameBuild || !((l.failed && !l.finished && l.step == id && !l.ended) || (l.leftOut >> id & 1))) return false;
  stepEnd(id, WARNING, "left out, because an earlier start stopped here"); return true;
}
const char* lastFile() { return gLastFile; }
const char* lastShader() { return gLastShader; }
const Step* steps() { return gSteps; }

void stepBegin(StepId id) {
  Step& s = gSteps[id]; s.state = RUNNING; s.note[0] = 0; gRunningSince = seconds(); gRunning = id;
  logf("step %d of %d: %s", id + 1, S_COUNT, s.name); logSave();
  if (!gFiles[0].works && !gFiles[1].works) notify("Headlights: %s ...", s.name);        // no file to read afterwards, so say it on the TV
}
void stepEnd(StepId id, StepState state, const char* fmt, ...) {
  Step& s = gSteps[id]; va_list a; va_start(a, fmt); vsnprintf(s.note, sizeof s.note, fmt, a); va_end(a);
  s.ms = float((seconds() - gRunningSince) * 1000); s.state = state; if (gRunning == id) gRunning = -1;
  logf("  %s after %.1f ms%s%s", state == GOOD ? "ok" : state == WARNING ? "NOT GREAT" : "FAILED", double(s.ms), s.note[0] ? ": " : "", s.note);
  if (state == FAILED) logSave();
}
void stepNote(StepId id, const char* fmt, ...) { va_list a; va_start(a, fmt); vsnprintf(gSteps[id].note, sizeof gSteps[id].note, fmt, a); va_end(a); }
int runningStep(double* since) { if (since) *since = gRunningSince; return gRunning; }
void loadingFinished() { if (gRunning != S_GAME || gTestPage) return; stepEnd(S_GAME, GOOD, "%.1f seconds after the start", seconds()); stepBegin(S_FIRST); }
void startupFinished() { if (gFinished || gTestPage) return; loadingFinished(); if (gRunning == S_FIRST) stepEnd(S_FIRST, GOOD, "they are moving"); gFinished = true; logf("start-up finished"); }
void testPageOpen(bool open) { gTestPage = open; logf(open ? "test page opened" : "test page closed"); logSave(); }
bool startupIsFinished() { return gFinished; }
void pictureLost() { gRanOut = true; }
bool outOfPictureMemory() { return gRanOut; }

void crashText(const char* text) { bool got = pthread_mutex_trylock(&gLock) == 0; putLine(text, strlen(text), nullptr); if (got) pthread_mutex_unlock(&gLock); }
void crashSave() {
  bool got = false; for (int i = 0; i < 20 && !(got = pthread_mutex_trylock(&gSaveLock) == 0); i++) sceKernelUsleep(10000);
  for (File& f : gFiles) saveFile(f, false);
  if (got) pthread_mutex_unlock(&gSaveLock);
}
}

// The graphics driver prints some lines again with every picture. The first twelve of a kind are worth keeping, then the
// 100th, the 1000th and so on. Two lines are of one kind when only their numbers differ.
static bool worthKeeping(const char* s, size_t n, u32* count) {
  static struct { u32 kind, count; } seen[128]; u32 h = 2166136261u, at = 0;
  for (size_t i = 0; i < n; i++) if (!((s[i] >= '0' && s[i] <= '9') || (s[i] >= 'a' && s[i] <= 'f'))) h = (h ^ u8(s[i])) * 16777619u;
  if (!h) h = 1;
  while (at < 127 && seen[(h + at) % 128].kind && seen[(h + at) % 128].kind != h) at++;      // when the table is full, strangers share the last place
  auto& e = seen[(h + at) % 128]; e.kind = h; u32 c = *count = ++e.count; if (c <= 12) return true;
  while (c % 10 == 0) c /= 10;
  return c == 1;
}

// The driver leaves out what it has no memory for, prints one of these, and goes on.
static bool noMemory(const char* s) { return strstr(s, "resource-allocate-failed") || strstr(s, "resource-map-failed") || strstr(s, "resource-failure"); }

extern "C" void ps5_driver_text(const char* text, size_t n) {
  using namespace ps5; static char line[1024 + 1]; static size_t len = 0; u32 count = 0;      // it prints in pieces; we keep whole lines
  pthread_mutex_lock(&gLock);
  for (size_t i = 0; i < n; i++) {
    if (text[i] == '\n' || len == sizeof line - 1) {
      line[len] = 0; if (noMemory(line)) pictureLost();
      if (len && worthKeeping(line, len, &count)) { char tag[40]; snprintf(tag, sizeof tag, count > 12 ? "gl, number %u of this kind" : "gl", count); putLine(line, len, tag); }
      len = 0;
    }
    if (text[i] != '\n' && text[i] != '\r') line[len++] = text[i];
  }
  pthread_mutex_unlock(&gLock);
}

void logf(const char* fmt, ...) {
  char small[1024]; va_list a; va_start(a, fmt); int n = vsnprintf(small, sizeof small, fmt, a); va_end(a); if (n < 0) return;
  if (size_t(n) < sizeof small) ps5::logText(small, size_t(n));
  else {                                                                         // a shader's error text can be long
    static char big[24 * 1024]; static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER; pthread_mutex_lock(&lock);
    va_start(a, fmt); vsnprintf(big, sizeof big, fmt, a); va_end(a); ps5::logText(big, strlen(big)); pthread_mutex_unlock(&lock);
  }
  if (strncmp(fmt, "loading finished", 16) == 0) ps5::gameIsLoaded();          // the game says so itself (see README.md)
  if (strncmp(fmt, "render target", 13) == 0 && strstr(fmt, "not usable")) ps5::pictureLost();
}
