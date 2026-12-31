// A pretend PS5 for a Linux PC. It has every console function the PS5 side calls, ordinary folders in place of the console's,
// Mesa's software OpenGL in place of the graphics chip, and PNG files in place of the TV. So the whole start-up, the test page,
// the error pages and the game itself run here with the same code as on the console. run.sh lists what is tried.
//
// It is steered by environment variables:
//   FAKE_OUT      where pictures and the sound recording go
//   FAKE_SHOTS    "1,2.5"             save the TV picture at these seconds
//   FAKE_BUTTONS  "0-3:L1+R1,8-8.2:CROSS"   what is held, and when
//   FAKE_BREAK    any of: egl window context crash latecrash plaincrash hang swap pictures black sound port pad history video notify memory    what goes wrong
//   FAKE_RAM      gigabytes of memory for pictures (12)
//   FAKE_PAD_AT, FAKE_DATA_AT         the controller, or the /data folder, turns up this many seconds late
//   FAKE_SECOND   "3-7", FAKE_BUTTONS2      a second person with a controller of their own, and what they press
//   FAKE_ASLEEP   "5-9"               the console goes to sleep in between: the whole program stands still, the clock does not
//   FAKE_SECONDS  the person closes the app from the PS menu after this long
//   FAKE_SIZE     "640x360"           picture size, because drawing with a processor is slow
//   FAKE_SPEED    0.2                 the clock runs this much slower than real time, for the same reason
// SPDX-License-Identifier: GPL-3.0-or-later
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include "khronos/GL/glcorearb.h"
#include <algorithm>
#include <atomic>
#include <cstdio>
#include <csignal>
#include <cstdlib>
#include <cstring>
#include <mutex>
#include <spawn.h>
#include <string>
#include <sys/mman.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>
#include <vector>
#include "gfx/gpu.h"
#include "platform/platform.h"
#include "ps5_console.h"
#include "ps5_log.h"

extern "C" int __real_clock_gettime(clockid_t which, timespec* t);

namespace {
double realSeconds() { timespec t; __real_clock_gettime(CLOCK_MONOTONIC, &t); return double(t.tv_sec) + double(t.tv_nsec) * 1e-9; }
const char* env(const char* name, const char* none = "") { const char* s = getenv(name); return s ? s : none; }
bool broken(const char* what) { std::string all = std::string(" ") + env("FAKE_BREAK") + " "; return all.find(std::string(" ") + what + " ") != std::string::npos; }
double speed() { static double v = atof(env("FAKE_SPEED", "1")); return v; }
void rest(double seconds) { if (seconds > 0) usleep(useconds_t(seconds / speed() * 1e6)); }
double now() { static timespec t0 = {}; timespec t; clock_gettime(CLOCK_MONOTONIC, &t); if (!t0.tv_sec) t0 = t; return double(t.tv_sec - t0.tv_sec) + double(t.tv_nsec - t0.tv_nsec) * 1e-9; }
std::mutex gClock; double gFrozenAt = -1, gLost = 0;                       // the clock stands still while a picture of the TV is being saved
#define SAY(...) dprintf(1, __VA_ARGS__)

void houseKeeping() {
  static double end = atof(env("FAKE_SECONDS", "0")), data = atof(env("FAKE_DATA_AT", "0")); double t = now();
  if (data > 0 && t > data) { data = 0; mkdir(PS5_DATA, 0777); SAY("[fake %.1f] /data is there now\n", t); }
  static double asleep = atof(env("FAKE_ASLEEP", "0")); static std::mutex once; std::lock_guard<std::mutex> hold(once);
  if (asleep > 0 && t > asleep) {
    const char* until = strchr(env("FAKE_ASLEEP"), '-'); double rest = until ? atof(until + 1) - asleep : 3; asleep = 0; SAY("[fake %.1f] the console goes to sleep for %.1f seconds\n", t, rest);
    char wake[100]; snprintf(wake, sizeof wake, "sleep %.2f; kill -CONT %d", rest / speed(), int(getpid())); char sh[] = "sh", c[] = "-c"; char* args[] = {sh, c, wake, nullptr}; pid_t pid; posix_spawn(&pid, "/bin/sh", nullptr, nullptr, args, environ); raise(SIGSTOP);
    SAY("[fake %.1f] the console is awake again\n", now());
  }
  if (end > 0 && t > end) { SAY("[fake %.1f] closed from the PS menu\n", t); _exit(0); }
}
void picture(const char* kind, int w, int h, const u8* rgba, bool flip) {
  static int n = 0; char path[600]; snprintf(path, sizeof path, "%s/%02d-%s-%05.1fs.png", env("FAKE_OUT", "."), n++, kind, now());
  double from = realSeconds(); { std::lock_guard<std::mutex> hold(gClock); gFrozenAt = from; } savePng(path, w, h, rgba, flip); { std::lock_guard<std::mutex> hold(gClock); gLost += realSeconds() - from; gFrozenAt = -1; } SAY("[fake %.1f] picture %s\n", now(), path);
}
bool shotDue() { static std::string list = env("FAKE_SHOTS"); static size_t at = 0; if (at >= list.size() || now() < atof(list.c_str() + at)) return false; size_t c = list.find(',', at); at = c == std::string::npos ? list.size() : c + 1; return true; }

// ---------------------------------------------------------------- the console's allocator: pieces are cut off the front and reused by size
struct Space { std::mutex lock; u8 *next, *end; void* spare[256] = {}; };
struct Head { u32 size, kind; u64 check; };
u32 kindOf(size_t n) { u32 k = 0; size_t s = 16; while (s < n) { s += k < 32 ? 16 : (s / 8 + 15) & ~size_t(15); k++; } return k; }
size_t sizeOf(u32 kind) { size_t s = 16; for (u32 k = 0; k < kind; k++) s += k < 32 ? 16 : (s / 8 + 15) & ~size_t(15); return s; }
Head* head(const void* p) { Head* h = reinterpret_cast<Head*>(uintptr_t(p)) - 1; if (h->check != (uintptr_t(p) ^ 0x5AFE5AFE5AFE5AFEull)) { SAY("[fake] a block of memory was damaged or does not belong here: %p\n", p); _exit(9); } return h; }
}

extern "C" {
void* sceLibcMspaceCreate(const char*, void* base, size_t size, unsigned) { Space* s = new (base) Space; s->next = static_cast<u8*>(base) + sizeof(Space); s->end = static_cast<u8*>(base) + size; return s; }
int sceLibcMspacePosixMemalign(void* space, void** out, size_t align, size_t size) {
  Space& s = *static_cast<Space*>(space); std::lock_guard<std::mutex> hold(s.lock); u32 kind = kindOf(size);
  if (align <= 16 && kind < 256 && s.spare[kind]) { void* p = s.spare[kind]; s.spare[kind] = *static_cast<void**>(p); *out = p; return 0; }
  uintptr_t p = (uintptr_t(s.next) + sizeof(Head) + align - 1) & ~uintptr_t(align - 1); size_t real = sizeOf(kind); if (p + real > uintptr_t(s.end)) return 12;
  s.next = reinterpret_cast<u8*>(p + real); Head* h = reinterpret_cast<Head*>(p) - 1; *h = {u32(real >> 4), kind, p ^ 0x5AFE5AFE5AFE5AFEull}; *out = reinterpret_cast<void*>(p); return 0;
}
void* sceLibcMspaceMalloc(void* space, size_t size) { void* p = nullptr; return sceLibcMspacePosixMemalign(space, &p, 16, size) ? nullptr : p; }
size_t sceLibcMspaceMallocUsableSize(const void* p) { return size_t(head(p)->size) << 4; }
void sceLibcMspaceFree(void* space, void* p) { Space& s = *static_cast<Space*>(space); std::lock_guard<std::mutex> hold(s.lock); u32 k = head(p)->kind; if (k < 256) { *static_cast<void**>(p) = s.spare[k]; s.spare[k] = p; } }
void* sceLibcMspaceRealloc(void* space, void* p, size_t size) { size_t have = sceLibcMspaceMallocUsableSize(p); if (size <= have) return p; void* q = sceLibcMspaceMalloc(space, size); if (q) { memcpy(q, p, have); sceLibcMspaceFree(space, p); } return q; }

// ---------------------------------------------------------------- system
int __wrap_clock_gettime(clockid_t which, timespec* t) {
  if (which != CLOCK_MONOTONIC) return __real_clock_gettime(which, t);
  static const double zero = realSeconds(); std::lock_guard<std::mutex> hold(gClock); double still = gFrozenAt, v = zero + ((still < 0 ? realSeconds() : still) - gLost - zero) * speed(); t->tv_sec = time_t(v); t->tv_nsec = long((v - double(t->tv_sec)) * 1e9); return 0;
}
int sceKernelUsleep(uint32_t us) { houseKeeping(); rest(us * 1e-6); return 0; }
int64_t sceKernelGetDirectMemorySize(void) { return int64_t(atof(env("FAKE_RAM", "12")) * (1 << 30)); }
static std::atomic<int64_t> gTaken{0};
int32_t sceKernelAllocateDirectMemory(int64_t, int64_t, size_t size, size_t, int, int64_t* physical) {
  static std::atomic<int64_t> next{0x10000000}; if (broken("memory") || gTaken + int64_t(size) > sceKernelGetDirectMemorySize()) return int32_t(0x80020023);
  gTaken += int64_t(size); *physical = next.fetch_add(int64_t(size)); return 0;
}
int32_t sceKernelMapDirectMemory(void** address, size_t size, int, int, int64_t, size_t align) { u8* p = static_cast<u8*>(mmap(nullptr, size + align, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0)); *address = reinterpret_cast<void*>((uintptr_t(p) + align - 1) & ~uintptr_t(align - 1)); return 0; }
int32_t sceKernelReleaseDirectMemory(int64_t, size_t size) { gTaken -= int64_t(size); return 0; }
int sceKernelSendNotificationRequest(uint32_t, SceNotification* n, size_t size, int) { static_assert(sizeof(SceNotification) == 3120); if (!broken("notify")) SAY("[fake %.1f] MESSAGE ON THE TV (%zu): %s\n", now(), size, n->message); return 0; }
int sceSystemServiceHideSplashScreen(void) { return 0; }
int sceSystemServiceLoadExec(const char* path, const char**) { SAY("[fake %.1f] the app asked to be closed (%s)\n", now(), path); _exit(0); }

// ---------------------------------------------------------------- controller
int sceUserServiceInitialize(void*) { return broken("pad") ? -1 : 0; }
int sceUserServiceGetForegroundUser(int* user) { *user = 0x1eb6f120; return 0; }
static double second(bool until) { const char* s = env("FAKE_SECOND", "1e9"); char* e; const double from = strtod(s, &e); return !until ? from : *e == '-' ? atof(e + 1) : 1e9; }
int sceUserServiceGetLoginUserIdList(int users[4]) { users[0] = 0x1eb6f120; users[1] = now() >= second(false) ? 0x2b0b : -1; users[2] = users[3] = -1; return 0; }
int scePadInit(void) { return broken("pad") ? int(0x80920001) : 0; }
int scePadOpen(int user, int, int, void*) { return user == 0x2b0b ? 0x102 : 0x101; }
int scePadGetHandle(int, int, int) { return -1; }
int scePadClose(int) { return 0; }
int scePadSetVibrationMode(int, int) { return 0; }
int scePadSetVibration(int pad, const ScePadVibration* v) { SAY("[fake %.1f] rumble %d %d%s\n", now(), v->large, v->small, pad == 0x102 ? " on the second controller" : ""); return 0; }
int scePadSetLightBar(int, const ScePadColor* c) { static int said = 0; if (said++ < 5) SAY("[fake %.1f] light bar %d %d %d\n", now(), c->r, c->g, c->b); return 0; }
static void padAt(int pad, double t, ScePadData* d) {
  const bool two = pad == 0x102; memset(d, 0, sizeof *d); d->left = d->right = {128, 128}; d->connected = two ? t >= second(false) && t < second(true) : t >= atof(env("FAKE_PAD_AT", "0")); d->timestamp = u64(t * 1e6);
  static const struct { const char* name; u32 bit; } names[] = {{"CROSS", PAD_CROSS}, {"CIRCLE", PAD_CIRCLE}, {"SQUARE", PAD_SQUARE}, {"TRIANGLE", PAD_TRIANGLE}, {"L1", PAD_L1}, {"R1", PAD_R1}, {"OPTIONS", PAD_OPTIONS}, {"TOUCH", PAD_TOUCH}, {"UP", PAD_UP}, {"DOWN", PAD_DOWN}, {"LEFT", PAD_LEFT}, {"RIGHT", PAD_RIGHT}};
  for (const char* s = env(two ? "FAKE_BUTTONS2" : "FAKE_BUTTONS"); *s;) {
    char* e; double from = strtod(s, &e), to = *e == '-' ? strtod(e + 1, &e) : from + 0.15; const char* end = strchr(e, ','); std::string held = end ? std::string(static_cast<const char*>(e), end) : std::string(e); s = end ? end + 1 : e + strlen(e);
    if (t < from || t > to) continue;
    for (const auto& n : names) if (held.find(n.name) != std::string::npos) d->buttons |= n.bit;
    if (held.find("STICK") != std::string::npos) { d->left = {255, 0}; d->trigger.l2 = 90; d->trigger.r2 = 255; }
    if (held.find("L2") != std::string::npos) d->trigger.l2 = 255;
    if (held.find("R2") != std::string::npos) d->trigger.r2 = 255;
  }
}
int scePadReadState(int pad, ScePadData* d) { houseKeeping(); padAt(pad, now(), d); return 0; }
int scePadRead(int pad, ScePadData* d, int most) {    // the controller speaks 250 times a second, and the last 64 are kept
  static double lasts[2] = {}; double& last = lasts[pad == 0x102]; houseKeeping(); if (broken("history")) return int(0x80920003); const double t = now(); const int n = std::min({most, 64, int((t - last) * 250)}); if (n <= 0) return 0;
  for (int i = 0; i < n; i++) padAt(pad, t - (n - 1 - i) * 0.004, d + i);
  last = t; return n;
}
// Two people on the couch: what a game would be told about each of them. Both feel it when they press SQUARE.
static void twoPeople() {
  if (second(false) > 1e8) return;
  static std::string told[2]; PadState p[2]; const int n = plat::pads(p);
  for (int i = 0; i < 2; i++) { const std::string is = !p[i].connected ? "away" : (p[i].buttons | p[i].tapped) & BTN_SQUARE ? "SQUARE" : "ready"; if (is != told[i]) SAY("[fake %.1f] player %d: %s, %d there\n", now(), i + 1, is.c_str(), n); told[i] = is; if (p[i].tapped & BTN_SQUARE) plat::rumble2(i, 1, 0, 100); }
}

// ---------------------------------------------------------------- sound: recorded to a file, at the speed of the real thing
int32_t sceAudioOutInit(void) { return 0; }
int32_t sceAudioOutOpen(int32_t user, int32_t, int32_t, uint32_t frames, uint32_t rate, uint32_t format) { SAY("[fake %.1f] sound opened for %x: %u frames, %u a second, format %u\n", now(), unsigned(user), frames, rate, format); if (broken("sound")) return int32_t(0x80260005); return broken("port") && user == USER_SYSTEM ? int32_t(0x80260004) : 7; }
int32_t sceAudioOutOutput(int32_t, const void* samples) {
  static FILE* f = nullptr; static double due = 0; if (!f) { f = fopen((std::string(env("FAKE_OUT", ".")) + "/sound.s16").c_str(), "wb"); due = now(); }
  if (f) { fwrite(samples, 4, 256, f); fflush(f); } due += 256.0 / 48000; double t = now(); if (t - due > 0.1) due = t; rest(due - t); return 0;
}
int32_t sceAudioOutClose(int32_t) { return 0; }

// ---------------------------------------------------------------- the picture without OpenGL
static u8* gBuffers[2]; static bool gVideoOpen = false;
int sceVideoOutOpen(int32_t, int32_t, int32_t, const void*) { if (broken("plaincrash")) *reinterpret_cast<volatile int*>(uintptr_t(0x20)) = 1; if (gVideoOpen) { SAY("[fake] the TV output is still in use\n"); return int(0x80290009); } if (broken("video")) return int(0x80290001); gVideoOpen = true; return 3; }
int sceVideoOutClose(int32_t) { gVideoOpen = false; return 0; }
int sceVideoOutSetFlipRate(int32_t, int32_t) { return 0; }
int sceVideoOutWaitVblank(int32_t) { rest(1 / 60.0); houseKeeping(); return 0; }
void sceVideoOutSetBufferAttribute2(SceVideoAttribute*, uint64_t format, uint32_t tiling, uint32_t w, uint32_t h, uint64_t, uint32_t, uint64_t) { SAY("[fake %.1f] plain picture %ux%u, format %llx, tiling %u\n", now(), w, h, (unsigned long long)format, tiling); }
int sceVideoOutRegisterBuffers2(int32_t, int32_t, int32_t, SceVideoBuffer* b, int32_t n, SceVideoAttribute*, int32_t, void*) { for (int i = 0; i < n && i < 2; i++) gBuffers[i] = static_cast<u8*>(b[i].data); return 0; }
// Where the console looks for a pixel: tiled_byte_offset() of ps5-native-app-boilerplate (Copyright (C) 2026 BlackBearReloaded, GPL-3.0-or-later), left as it is there.
static size_t tiled_byte_offset(unsigned x, unsigned y) {
  const u32 offset = ((y << 4) & 0x70U) ^ ((y << 5) & 0xf00U) ^ ((y << 9) & 0x1000U) ^ ((y << 8) & 0x4000U) ^ ((x << 2) & 0xcU) ^ ((x << 5) & 0x380U) ^ ((x << 4) & 0x400U) ^ ((x << 6) & 0x800U) ^ ((x << 9) & 0xa000U);
  const u32 blocks_per_row = (1920 + 127U) >> 7; const u32 block_index = (y >> 7) * blocks_per_row + (x >> 7); return (size_t(block_index) << 16) + offset;
}
int sceVideoOutSubmitFlip(int32_t, int32_t buffer, uint32_t, int64_t) {
  std::vector<u32> out(1920 * 1080); for (unsigned y = 0; y < 1080; y++) for (unsigned x = 0; x < 1920; x++) out[y * 1920 + x] = *reinterpret_cast<u32*>(gBuffers[buffer] + tiled_byte_offset(x, y));
  picture("plain", 1920, 1080, reinterpret_cast<u8*>(out.data()), false); return 0;
}

// ---------------------------------------------------------------- the graphics library: Mesa on the PC, without a window
EGLDisplay __real_eglGetDisplay(EGLNativeDisplayType); EGLBoolean __real_eglChooseConfig(EGLDisplay, const EGLint*, EGLConfig*, EGLint, EGLint*); EGLContext __real_eglCreateContext(EGLDisplay, EGLConfig, EGLContext, const EGLint*);
EGLBoolean __real_eglSwapBuffers(EGLDisplay, EGLSurface); __eglMustCastToProperFunctionPointerType __real_eglGetProcAddress(const char*);
static int gWide = 1920, gHigh = 1080;
EGLDisplay __wrap_eglGetDisplay(EGLNativeDisplayType) { if (broken("egl")) return EGL_NO_DISPLAY; auto get = reinterpret_cast<PFNEGLGETPLATFORMDISPLAYEXTPROC>(__real_eglGetProcAddress("eglGetPlatformDisplayEXT")); return get(0x31DD, nullptr, nullptr); }
EGLBoolean __wrap_eglChooseConfig(EGLDisplay d, const EGLint* want, EGLConfig* c, EGLint n, EGLint* count) { std::vector<EGLint> w; for (; *want != EGL_NONE; want += 2) { w.push_back(want[0]); w.push_back(want[0] == EGL_SURFACE_TYPE ? EGL_PBUFFER_BIT : want[1]); } w.push_back(EGL_NONE); return __real_eglChooseConfig(d, w.data(), c, n, count); }
EGLSurface __wrap_eglCreateWindowSurface(EGLDisplay d, EGLConfig c, EGLNativeWindowType, const EGLint*) { if (broken("window")) return EGL_NO_SURFACE; sscanf(env("FAKE_SIZE", "1920x1080"), "%dx%d", &gWide, &gHigh); if (gVideoOpen) SAY("[fake] the TV output is still in use by the plain picture\n"); const EGLint a[] = {EGL_WIDTH, gWide, EGL_HEIGHT, gHigh, EGL_NONE}; return eglCreatePbufferSurface(d, c, a); }
EGLContext __wrap_eglCreateContext(EGLDisplay d, EGLConfig c, EGLContext s, const EGLint* a) { if (broken("crash")) *reinterpret_cast<volatile int*>(uintptr_t(0x18)) = 1; if (broken("hang")) for (;;) sceKernelUsleep(100000); return broken("context") ? EGL_NO_CONTEXT : __real_eglCreateContext(d, c, s, a); }
EGLBoolean __wrap_eglSwapBuffers(EGLDisplay d, EGLSurface s) {
  glFinish(); houseKeeping(); twoPeople(); static int n = 0; n++; if (broken("swap") && n > 8) return EGL_FALSE;            // glFinish: or pictures pile up faster than they are drawn
  if (broken("latecrash") && ps5::startupIsFinished()) *reinterpret_cast<volatile int*>(uintptr_t(0x28)) = 1;
  if (broken("pictures") && n == 8) printf("[ps5-gallium] resource-allocate-failed rc=80020023 target=2 format=84 bytes=39190528 alignment=65536 limit=0000000080000000\n");      // the words of the real driver
  if (n == 2 || shotDue()) { static auto photo = reinterpret_cast<PFNGLREADPIXELSPROC>(__real_eglGetProcAddress("glReadPixels")); std::vector<u8> px(size_t(gWide) * size_t(gHigh) * 4); GLint read = 0; glGetIntegerv(GL_READ_FRAMEBUFFER_BINDING, &read); glBindFramebuffer(GL_READ_FRAMEBUFFER, 0); glBindBuffer(GL_PIXEL_PACK_BUFFER, 0); glPixelStorei(GL_PACK_ALIGNMENT, 1); photo(0, 0, gWide, gHigh, GL_RGBA, GL_UNSIGNED_BYTE, px.data()); for (size_t i = 3; i < px.size(); i += 4) px[i] = 255; glBindFramebuffer(GL_READ_FRAMEBUFFER, GLuint(read)); picture("tv", gWide, gHigh, px.data(), true); }
  static double due = 0; double t = now(); due = due + 1 / 60.0 > t ? due + 1 / 60.0 : t; rest(due - t); return __real_eglSwapBuffers(d, s);
}
static EGLBoolean setMode(EGLDisplay, EGLint w, EGLint h) { SAY("[fake %.1f] picture size %dx%d\n", now(), w, h); return EGL_TRUE; }
static EGLBoolean setRate(EGLDisplay, EGLint r) { SAY("[fake %.1f] %d pictures a second\n", now(), r); return EGL_TRUE; }
static EGLBoolean getMode(EGLDisplay, EGLint* w, EGLint* h, EGLint* r) { *w = gWide; *h = gHigh; *r = 60; return EGL_TRUE; }
static void readsBlack(GLint x, GLint y, GLsizei w, GLsizei h, GLenum format, GLenum type, void* px) {      // the shader test still reads what it drew, the game does not
  static auto real = reinterpret_cast<PFNGLREADPIXELSPROC>(__real_eglGetProcAddress("glReadPixels")); real(x, y, w, h, format, type, px); if (ps5::startupIsFinished() || ps5::runningStep(nullptr) == ps5::S_FIRST) memset(px, 0, size_t(w) * size_t(h) * 4);
}
__eglMustCastToProperFunctionPointerType __wrap_eglGetProcAddress(const char* name) {
  using P = __eglMustCastToProperFunctionPointerType; if (!strcmp(name, "eglSetDisplayModePS5")) return P(setMode); if (!strcmp(name, "eglSetDisplayRefreshPS5")) return P(setRate); if (!strcmp(name, "eglGetDisplayModePS5")) return P(getMode); if (!strcmp(name, "glReadPixels") && broken("black")) return P(readsBlack); return __real_eglGetProcAddress(name);
}
}
