// The order of the EGL calls follows src/ps5/ps5_egl.c of ps5-yamagi-quake2 (Copyright (C) 2026 BlackBearReloaded,
// GPL-3.0-or-later), a finished game that is known to run on consoles with this graphics library.
// SPDX-License-Identifier: GPL-3.0-or-later
#include "ps5_graphics.h"
#include <atomic>
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <sys/stat.h>
#include "gfx/gpu.h"
#include "platform/platform.h"
#include "ps5_app.h"
#include "ps5_console.h"
#include "ps5_log.h"
#include "ps5_quick_gl.h"

namespace ps5 {
namespace {
EGLDisplay gDisplay = EGL_NO_DISPLAY; EGLSurface gSurface = EGL_NO_SURFACE; EGLContext gContext = EGL_NO_CONTEXT; EGLint gW = 1920, gH = 1080;
bool gRunning = false; GLuint gPage = 0, gPageFbo = 0;
Canvas gStartPage, gBackdrop; bool gPageWorks = true; double gNextPage = 0, gAllBytes = 0;                      // the page people look at while the game loads
std::atomic<bool> gLoading{false}; std::atomic<int> gFilesRead{0}; std::atomic<u64> gBytesRead{0};

bool fail(StepId id, const char* what) { stepEnd(id, FAILED, "%s, EGL error 0x%04x", what, unsigned(eglGetError())); graphicsStop(); return false; }
const char* glText(GLenum name) { const char* s = reinterpret_cast<const char*>(glGetString(name)); return s ? s : "?"; }

bool openWindow(int width, int height) {
  stepBegin(S_EGL);
  gDisplay = eglGetDisplay(EGL_DEFAULT_DISPLAY); if (gDisplay == EGL_NO_DISPLAY) return fail(S_EGL, "no display");
  using SetMode = EGLBoolean (*)(EGLDisplay, EGLint, EGLint); using SetRate = EGLBoolean (*)(EGLDisplay, EGLint);
  if (auto mode = reinterpret_cast<SetMode>(eglGetProcAddress("eglSetDisplayModePS5"))) { if (!mode(gDisplay, width, height)) return fail(S_EGL, "the picture size was refused"); }
  if (auto rate = reinterpret_cast<SetRate>(eglGetProcAddress("eglSetDisplayRefreshPS5"))) { if (!rate(gDisplay, 60)) return fail(S_EGL, "60 pictures a second was refused"); }
  EGLint major = 0, minor = 0; if (!eglInitialize(gDisplay, &major, &minor)) return fail(S_EGL, "eglInitialize failed");
  if (!eglBindAPI(EGL_OPENGL_API)) return fail(S_EGL, "eglBindAPI failed");
  static const EGLint want[] = {EGL_SURFACE_TYPE, EGL_WINDOW_BIT, EGL_RENDERABLE_TYPE, EGL_OPENGL_BIT, EGL_RED_SIZE, 8, EGL_GREEN_SIZE, 8, EGL_BLUE_SIZE, 8, EGL_ALPHA_SIZE, 8, EGL_DEPTH_SIZE, 24, EGL_STENCIL_SIZE, 8, EGL_NONE};
  EGLConfig config = nullptr; EGLint count = 0; if (!eglChooseConfig(gDisplay, want, &config, 1, &count) || count != 1) return fail(S_EGL, "no usable picture format");
  stepEnd(S_EGL, GOOD, "version %d.%d", major, minor);

  stepBegin(S_WINDOW);
  gSurface = eglCreateWindowSurface(gDisplay, config, EGLNativeWindowType(0), nullptr); if (gSurface == EGL_NO_SURFACE) return fail(S_WINDOW, "eglCreateWindowSurface failed");
  stepEnd(S_WINDOW, GOOD, "asked for %d x %d", width, height);

  stepBegin(S_CONTEXT);
  static const EGLint core33[] = {EGL_CONTEXT_MAJOR_VERSION_KHR, 3, EGL_CONTEXT_MINOR_VERSION_KHR, 3, EGL_CONTEXT_OPENGL_PROFILE_MASK_KHR, EGL_CONTEXT_OPENGL_CORE_PROFILE_BIT_KHR, EGL_NONE};
  gContext = eglCreateContext(gDisplay, config, EGL_NO_CONTEXT, core33); if (gContext == EGL_NO_CONTEXT) return fail(S_CONTEXT, "eglCreateContext failed");
  if (!eglMakeCurrent(gDisplay, gSurface, gSurface, gContext)) return fail(S_CONTEXT, "eglMakeCurrent failed");
  if (!eglQuerySurface(gDisplay, gSurface, EGL_WIDTH, &gW) || !eglQuerySurface(gDisplay, gSurface, EGL_HEIGHT, &gH) || gW <= 0 || gH <= 0) { gW = width; gH = height; }
  bool sync = eglSwapInterval(gDisplay, 1); stepEnd(S_CONTEXT, sync ? GOOD : WARNING, "%d x %d%s", gW, gH, sync ? ", waits for the TV" : ", does NOT wait for the TV");
  return true;
}

// The cheapest proof that the whole road from shader text to a pixel on the screen works.
bool shaderTest(char* note, size_t room) {
  Shader s; Target t; double t0 = seconds();
  if (!s.source("start-up test", "out vec2 p; void main() { p = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2); gl_Position = vec4(p * 2.0 - 1.0, 0.0, 1.0); }",
                "in vec2 p; out vec4 c; uniform float uK; void main() { c = vec4(p.x < 0.5 ? 0.25 : 0.75, uK, 0.5, 1.0); }")) { snprintf(note, room, "the test shader did not compile"); return false; }
  double t1 = seconds(); u8 px[4 * 4 * 4] = {}; bool ok = t.create(4, 4, {GL_RGBA8}, false, GL_NEAREST);
  if (ok) { t.bind(); glDisable(GL_DEPTH_TEST); glDisable(GL_BLEND); glDisable(GL_SCISSOR_TEST); s.use(); s.f("uK", 1); drawFullscreen(); glPixelStorei(GL_PACK_ALIGNMENT, 1); glReadPixels(0, 0, 4, 4, GL_RGBA, GL_UNSIGNED_BYTE, px); }
  double t2 = seconds(); t.destroy(); glDeleteProgram(s.id); glBindFramebuffer(GL_FRAMEBUFFER, 0); glUseProgram(0);
  bool right = ok && px[0] > 58 && px[0] < 70 && px[12] > 186 && px[12] < 196 && px[1] == 255; GLenum e = glGetError();
  snprintf(note, room, "%s, compiled in %.1f ms, drawn in %.1f ms%s", right ? "right colours" : ok ? "WRONG colours" : "no render target", (t1 - t0) * 1000, (t2 - t1) * 1000, e ? ", with an OpenGL error" : "");
  if (!right) logf("  got %d %d %d %d and %d %d %d %d, OpenGL error 0x%04x", px[0], px[1], px[2], px[3], px[12], px[13], px[14], px[15], unsigned(e));
  return right && !e;
}

// Everything graphicsShow changes, put back afterwards.
struct KeepGL {
  static constexpr GLenum PIXELS[] = {GL_UNPACK_ALIGNMENT, GL_UNPACK_ROW_LENGTH, GL_UNPACK_SKIP_PIXELS, GL_UNPACK_SKIP_ROWS};
  GLint unit = 0, texture = 0, buffer = 0, draw = 0, read = 0, scissor = 0, mask[4] = {1, 1, 1, 1}, pixels[4] = {};
  KeepGL() {
    glGetIntegerv(GL_ACTIVE_TEXTURE, &unit); glActiveTexture(GL_TEXTURE0); glGetIntegerv(GL_TEXTURE_BINDING_2D, &texture); glGetIntegerv(GL_PIXEL_UNPACK_BUFFER_BINDING, &buffer);
    glGetIntegerv(GL_DRAW_FRAMEBUFFER_BINDING, &draw); glGetIntegerv(GL_READ_FRAMEBUFFER_BINDING, &read); glGetIntegerv(GL_SCISSOR_TEST, &scissor); glGetIntegerv(GL_COLOR_WRITEMASK, mask);
    for (int i = 0; i < 4; i++) glGetIntegerv(PIXELS[i], &pixels[i]);
  }
  ~KeepGL() {
    glBindTexture(GL_TEXTURE_2D, GLuint(texture)); glActiveTexture(GLenum(unit)); glBindBuffer(GL_PIXEL_UNPACK_BUFFER, GLuint(buffer));
    glBindFramebuffer(GL_DRAW_FRAMEBUFFER, GLuint(draw)); glBindFramebuffer(GL_READ_FRAMEBUFFER, GLuint(read)); if (scissor) glEnable(GL_SCISSOR_TEST);
    glColorMask(mask[0] != 0, mask[1] != 0, mask[2] != 0, mask[3] != 0); for (int i = 0; i < 4; i++) glPixelStorei(PIXELS[i], pixels[i]);
  }
};
bool showLoading() { drawChecklist(gStartPage, "HEADLIGHTS is loading. If this page stays for more than a minute, please take a photo of it.", gBackdrop, gAllBytes > 0 ? float(double(gBytesRead) / gAllBytes) : -1); return graphicsShow(gStartPage); }
}

bool graphicsStart(int width, int height) {
  if (gRunning) return true;
  if (!openWindow(width, height)) return false;

  stepBegin(S_FUNCTIONS);
  if (!loadGL(graphicsFunction)) { stepEnd(S_FUNCTIONS, FAILED, "some are missing, see the log"); graphicsStop(); return false; }
  stepEnd(S_FUNCTIONS, GOOD, "all found");

  stepBegin(S_VERSION);
  GLint size = 0, units = 0, samples = 0; glGetIntegerv(GL_MAX_TEXTURE_SIZE, &size); glGetIntegerv(GL_MAX_COMBINED_TEXTURE_IMAGE_UNITS, &units); glGetIntegerv(0x8D57, &samples);
  logf("  vendor %s, shading language %s, textures up to %d, %d texture units, %d samples", glText(GL_VENDOR), glText(GL_SHADING_LANGUAGE_VERSION), size, units, samples);
  stepEnd(S_VERSION, GOOD, "%s, %s", glText(GL_VERSION), glText(GL_RENDERER)); gRunning = true;

  stepBegin(S_PICTURE);
  bool behind = loadBackdrop(gBackdrop, PS5_APP0 "/start.jpg"); drawChecklist(gStartPage, "HEADLIGHTS is starting.", gBackdrop);
  bool shown = true; for (int i = 0; i < 2; i++) shown = shown && graphicsShow(gStartPage);   // twice: the TV swaps between two pictures
  if (!shown) return fail(S_PICTURE, "showing it failed");
  GLint rate = 0, mw = 0, mh = 0; using GetMode = EGLBoolean (*)(EGLDisplay, EGLint*, EGLint*, EGLint*);
  if (auto get = reinterpret_cast<GetMode>(eglGetProcAddress("eglGetDisplayModePS5"))) get(gDisplay, &mw, &mh, &rate);
  stepEnd(S_PICTURE, GOOD, "%d x %d at %d a second%s", mw ? mw : gW, mh ? mh : gH, rate, behind ? "" : ", without the picture behind this text");

  stepBegin(S_SHADER); char note[100]; bool ok = shaderTest(note, sizeof note); stepEnd(S_SHADER, ok ? GOOD : WARNING, "%s", note);
  stepBegin(S_GAME); showLoading(); return true;
}
bool graphicsRunning() { return gRunning; }

void graphicsStop() {
  if (gRunning && gPage) { glDeleteTextures(1, &gPage); glDeleteFramebuffers(1, &gPageFbo); }
  gRunning = false; gPage = gPageFbo = 0; if (gDisplay == EGL_NO_DISPLAY) return;
  bool ok = true;
  if (gContext != EGL_NO_CONTEXT) { ok = eglMakeCurrent(gDisplay, EGL_NO_SURFACE, EGL_NO_SURFACE, EGL_NO_CONTEXT) && ok; ok = eglDestroyContext(gDisplay, gContext) && ok; }
  if (gSurface != EGL_NO_SURFACE) ok = eglDestroySurface(gDisplay, gSurface) && ok;
  ok = eglTerminate(gDisplay) && ok; gDisplay = EGL_NO_DISPLAY; gSurface = EGL_NO_SURFACE; gContext = EGL_NO_CONTEXT;
  logf("graphics closed%s", ok ? "" : ", with errors");
}

bool graphicsSwap() { if (eglSwapBuffers(gDisplay, gSurface)) return true; logf("showing the picture failed, EGL error 0x%04x", unsigned(eglGetError())); return false; }

bool graphicsLoading(bool on, double bytes) {
  const bool was = gLoading; if (on == was) return was;
  if (on) { gFilesRead = 0; gBytesRead = 0; gNextPage = 0; gAllBytes = bytes; } else { logf("%d files read while loading", gFilesRead.load()); for (Canvas* c : {&gStartPage, &gBackdrop}) std::vector<u32>().swap(c->px); }
  gLoading = on; return was;
}
// Called for every file, in the middle of whatever the game is doing. A few times a second it brings the page up to date, so that it is
// alive, and so that a photo of it tells us where the game stopped. Any thread may open files, only the game thread draws.
void graphicsReading(const char* file) {
  if (!gLoading) return;
  struct stat st; if (stat(file, &st) == 0) gBytesRead += u64(st.st_size);
  const int files = ++gFilesRead; double now = seconds(); if (!gPageWorks || !gRunning || !onGameThread() || now < gNextPage) return;
  gNextPage = now + 1000;                                                   // not again while this one is being drawn
  const char* name = strstr(file, "/assets/"); stepNote(S_GAME, "%d files read, now %.60s", files, name ? name + 8 : file);
  { KeepGL keep; gPageWorks = showLoading(); }
  gNextPage = seconds() + 0.3;
}
void graphicsSize(int& w, int& h) { w = gW; h = gH; }
void* graphicsFunction(const char* name) { void* quick = quickFunction(name); return quick ? quick : reinterpret_cast<void*>(eglGetProcAddress(name)); }

bool graphicsShow(const Canvas& c) {
  if (!gRunning || c.px.empty()) return false;
  // The game may have left anything switched on, so everything this needs is set here.
  glBindBuffer(GL_PIXEL_UNPACK_BUFFER, 0); glActiveTexture(GL_TEXTURE0); glDisable(GL_SCISSOR_TEST); glColorMask(GL_TRUE, GL_TRUE, GL_TRUE, GL_TRUE);
  glPixelStorei(GL_UNPACK_ALIGNMENT, 4); glPixelStorei(GL_UNPACK_ROW_LENGTH, 0); glPixelStorei(GL_UNPACK_SKIP_PIXELS, 0); glPixelStorei(GL_UNPACK_SKIP_ROWS, 0);
  if (!gPage) {
    glGenTextures(1, &gPage); glBindTexture(GL_TEXTURE_2D, gPage); glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA8, c.W, c.H, 0, GL_RGBA, GL_UNSIGNED_BYTE, c.px.data());
    for (GLenum p : {GL_TEXTURE_MIN_FILTER, GL_TEXTURE_MAG_FILTER}) glTexParameteri(GL_TEXTURE_2D, p, GL_NEAREST);
    glGenFramebuffers(1, &gPageFbo); glBindFramebuffer(GL_READ_FRAMEBUFFER, gPageFbo); glFramebufferTexture2D(GL_READ_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_2D, gPage, 0);
  } else { glBindTexture(GL_TEXTURE_2D, gPage); glTexSubImage2D(GL_TEXTURE_2D, 0, 0, 0, c.W, c.H, GL_RGBA, GL_UNSIGNED_BYTE, c.px.data()); }
  glBindFramebuffer(GL_READ_FRAMEBUFFER, gPageFbo); glReadBuffer(GL_COLOR_ATTACHMENT0); glBindFramebuffer(GL_DRAW_FRAMEBUFFER, 0);
  bool same = gW == c.W && gH == c.H; glBlitFramebuffer(0, 0, c.W, c.H, 0, gH, gW, 0, GL_COLOR_BUFFER_BIT, same ? GL_NEAREST : GL_LINEAR);      // upside down on purpose: OpenGL starts at the bottom
  glBindFramebuffer(GL_FRAMEBUFFER, 0); glBindTexture(GL_TEXTURE_2D, 0);
  return graphicsSwap();
}
}
