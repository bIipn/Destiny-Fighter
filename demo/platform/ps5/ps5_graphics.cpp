// The order of the EGL calls follows src/ps5/ps5_egl.c of ps5-yamagi-quake2 (Copyright (C) 2026 BlackBearReloaded,
// GPL-3.0-or-later), a finished game that is known to run on consoles with this graphics library.
// SPDX-License-Identifier: GPL-3.0-or-later
#include "ps5_graphics.h"
#include <atomic>
#include <cstdlib>
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <sys/stat.h>
#include "gfx/gpu.h"
#include "platform/platform.h"
#include "ps5_app.h"
#include "ps5_console.h"
#include "ps5_log.h"
#include "ps5_quick_gl.h"

int ps5_no_chip = 0;

namespace ps5 {
namespace {
EGLDisplay gDisplay = EGL_NO_DISPLAY; EGLSurface gSurface = EGL_NO_SURFACE; EGLContext gContext = EGL_NO_CONTEXT; EGLint gW = 1920, gH = 1080;
bool gRunning = false; GLuint gPage = 0, gPageFbo = 0; Shader gPageShader;                                      // the shader is there once the chip has proved that it draws a page right
Canvas gStartPage, gBackdrop; bool gPageWorks = true, gQuiet = false; double gNextPage = 0, gAllBytes = 0;      // the page people look at while the game loads
bool gReadsRight = false;                                                                                       // pixels read back from the window were what we had drawn there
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
  bool right = ok && ((px[0] > 58 && px[0] < 70 && px[12] > 186 && px[12] < 196 && px[1] == 255) || ps5_no_chip); GLenum e = glGetError();
  snprintf(note, room, "%s, compiled in %.1f ms, drawn in %.1f ms%s", right ? "right colours" : ok ? "WRONG colours" : "no render target", (t1 - t0) * 1000, (t2 - t1) * 1000, e ? ", with an OpenGL error" : "");
  if (!right) logf("  got %d %d %d %d and %d %d %d %d, OpenGL error 0x%04x", px[0], px[1], px[2], px[3], px[12], px[13], px[14], px[15], unsigned(e));
  return right && !e;
}

// Everything a page changes in OpenGL, put back afterwards: pages come up in the middle of the game's own work.
struct KeepGL {
  static constexpr GLenum PIXELS[] = {GL_UNPACK_ALIGNMENT, GL_UNPACK_ROW_LENGTH, GL_UNPACK_SKIP_PIXELS, GL_UNPACK_SKIP_ROWS, GL_PACK_ALIGNMENT}, SWITCHES[] = {GL_SCISSOR_TEST, GL_DEPTH_TEST, GL_BLEND, GL_CULL_FACE, GL_STENCIL_TEST};
  GLint unit = 0, texture = 0, sampler = 0, unpack = 0, pack = 0, draw = 0, read = 0, program = 0, vao = 0, view[4] = {}, mask[4] = {1, 1, 1, 1}, pixels[5] = {}, on[5] = {};
  KeepGL() {
    glGetIntegerv(GL_ACTIVE_TEXTURE, &unit); glActiveTexture(GL_TEXTURE0); glGetIntegerv(GL_TEXTURE_BINDING_2D, &texture); glGetIntegerv(GL_SAMPLER_BINDING, &sampler); glGetIntegerv(GL_PIXEL_UNPACK_BUFFER_BINDING, &unpack); glGetIntegerv(GL_PIXEL_PACK_BUFFER_BINDING, &pack);
    glGetIntegerv(GL_DRAW_FRAMEBUFFER_BINDING, &draw); glGetIntegerv(GL_READ_FRAMEBUFFER_BINDING, &read); glGetIntegerv(GL_CURRENT_PROGRAM, &program); glGetIntegerv(GL_VERTEX_ARRAY_BINDING, &vao); glGetIntegerv(GL_VIEWPORT, view); glGetIntegerv(GL_COLOR_WRITEMASK, mask);
    for (int i = 0; i < 5; i++) { glGetIntegerv(PIXELS[i], &pixels[i]); glGetIntegerv(SWITCHES[i], &on[i]); glDisable(SWITCHES[i]); }
    glBindSampler(0, 0); glBindBuffer(GL_PIXEL_UNPACK_BUFFER, 0); glBindBuffer(GL_PIXEL_PACK_BUFFER, 0); glColorMask(GL_TRUE, GL_TRUE, GL_TRUE, GL_TRUE); for (int i = 0; i < 5; i++) glPixelStorei(PIXELS[i], i % 4 ? 0 : 4);
  }
  ~KeepGL() {
    glBindTexture(GL_TEXTURE_2D, GLuint(texture)); glBindSampler(0, GLuint(sampler)); glActiveTexture(GLenum(unit)); glBindBuffer(GL_PIXEL_UNPACK_BUFFER, GLuint(unpack)); glBindBuffer(GL_PIXEL_PACK_BUFFER, GLuint(pack));
    glBindFramebuffer(GL_DRAW_FRAMEBUFFER, GLuint(draw)); glBindFramebuffer(GL_READ_FRAMEBUFFER, GLuint(read)); glUseProgram(GLuint(program)); glBindVertexArray(GLuint(vao)); glViewport(view[0], view[1], view[2], view[3]);
    glColorMask(mask[0] != 0, mask[1] != 0, mask[2] != 0, mask[3] != 0); for (int i = 0; i < 5; i++) { glPixelStorei(PIXELS[i], pixels[i]); if (on[i]) glEnable(SWITCHES[i]); }
  }
};

// Puts a page into the window, inside a KeepGL. Copying it there takes the library's processor 150 ms, drawing it takes the graphics chip
// one. So it is copied until the chip has proved that it can draw, and if it cannot.
void putPage(const Canvas& c) {
  if (!gPage) {
    glGenTextures(1, &gPage); glBindTexture(GL_TEXTURE_2D, gPage); glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA8, c.W, c.H, 0, GL_RGBA, GL_UNSIGNED_BYTE, c.px.data());
    for (GLenum p : {GL_TEXTURE_MIN_FILTER, GL_TEXTURE_MAG_FILTER}) glTexParameteri(GL_TEXTURE_2D, p, GL_LINEAR);
    for (GLenum p : {GL_TEXTURE_WRAP_S, GL_TEXTURE_WRAP_T}) glTexParameteri(GL_TEXTURE_2D, p, GL_CLAMP_TO_EDGE);
    glGenFramebuffers(1, &gPageFbo); glBindFramebuffer(GL_READ_FRAMEBUFFER, gPageFbo); glFramebufferTexture2D(GL_READ_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_2D, gPage, 0);
  } else { glBindTexture(GL_TEXTURE_2D, gPage); glTexSubImage2D(GL_TEXTURE_2D, 0, 0, 0, c.W, c.H, GL_RGBA, GL_UNSIGNED_BYTE, c.px.data()); }
  if (gPageShader.id) { glBindFramebuffer(GL_FRAMEBUFFER, 0); glViewport(0, 0, gW, gH); gPageShader.use(); gPageShader.i("uPage", 0); drawFullscreen(); return; }
  glBindFramebuffer(GL_READ_FRAMEBUFFER, gPageFbo); glReadBuffer(GL_COLOR_ATTACHMENT0); glBindFramebuffer(GL_DRAW_FRAMEBUFFER, 0);
  bool same = gW == c.W && gH == c.H; glBlitFramebuffer(0, 0, c.W, c.H, 0, gH, gW, 0, GL_COLOR_BUFFER_BIT, same ? GL_NEAREST : GL_LINEAR);      // upside down on purpose: OpenGL starts at the bottom
}
// Draws the page with the chip and compares one row of it, the one through the first line of text, with what it should be.
bool chipDrawsPages() {
  if (!gPageShader.source("page", "out vec2 p; void main() { vec2 q = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2); p = vec2(q.x, 1.0 - q.y); gl_Position = vec4(q * 2.0 - 1.0, 0.0, 1.0); }",
                          "uniform sampler2D uPage; in vec2 p; out vec4 c; void main() { c = vec4(texture(uPage, p).rgb, 1.0); }")) return false;
  KeepGL keep; putPage(gStartPage); if (gW != Canvas::W || gH != Canvas::H || ps5_no_chip) return true;                   // a small test window: nothing to compare
  static u32 row[Canvas::W]; const int y = Canvas::TOP + 12; glBindFramebuffer(GL_READ_FRAMEBUFFER, 0); glReadPixels(0, gH - 1 - y, gW, 1, GL_RGBA, GL_UNSIGNED_BYTE, row);
  int wrong = 0; const u32* want = &gStartPage.px[size_t(y) * Canvas::W]; for (int x = 0; x < gW; x++) for (int s = 0; s < 24; s += 8) if (abs(int(row[x] >> s & 255) - int(want[x] >> s & 255)) > 3) { wrong++; break; }
  gReadsRight = wrong <= gW / 100; if (gReadsRight) return true;
  logf("  a page drawn by the graphics chip has %d wrong pixels in a row of %d, so pages are copied instead", wrong, gW); glDeleteProgram(gPageShader.id); gPageShader.id = 0; return false;
}

void drawLoading() {
  const float done = gAllBytes > 0 ? float(double(gBytesRead) / gAllBytes) : -1;
  if (gQuiet && seconds() < 40) drawQuiet(gStartPage, gBackdrop, done);
  else drawChecklist(gStartPage, gQuiet ? "HEADLIGHTS is taking longer than usual. If this page stays, please send a photo of it."
                               : lastRun().failed ? "HEADLIGHTS is loading. The last start went wrong, so this lists every step. If it stays for more than a minute, please send a photo of it."
                                                  : "HEADLIGHTS is starting for the first time and lists every step. If this page stays for more than a minute, please send a photo of it.", gBackdrop, done);
}
bool showLoading() { drawLoading(); return graphicsShow(gStartPage); }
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

  stepBegin(S_PICTURE); const LastRun& last = lastRun(); gQuiet = last.sameBuild && last.finished && !last.crashed;      // it worked last time: no need to show how
  const bool behind = loadBackdrop(gBackdrop, PS5_APP0 "/start.jpg"); drawLoading();
  if (!leaveOut(S_PICTURE)) {
    if (!showLoading() || !showLoading()) return fail(S_PICTURE, "showing it failed");      // twice: the TV swaps between two pictures
    GLint rate = 0, mw = 0, mh = 0; using GetMode = EGLBoolean (*)(EGLDisplay, EGLint*, EGLint*, EGLint*);
    if (auto get = reinterpret_cast<GetMode>(eglGetProcAddress("eglGetDisplayModePS5"))) get(gDisplay, &mw, &mh, &rate);
    stepEnd(S_PICTURE, GOOD, "%d x %d at %d a second%s", mw ? mw : gW, mh ? mh : gH, rate, behind ? "" : ", without the picture behind this text");
  }
  stepBegin(S_SHADER);
  if (!leaveOut(S_SHADER)) { char note[100]; bool ok = shaderTest(note, sizeof note); if (ok && !chipDrawsPages()) { ok = false; snprintf(note, sizeof note, "the test was right, but not a whole page"); } stepEnd(S_SHADER, ok ? GOOD : WARNING, "%s", note); }
  gPageWorks = gPageShader.id || steps()[S_PICTURE].state == GOOD;          // one of the two ways to show a page is known to work
  stepBegin(S_GAME); if (gPageWorks) showLoading(); return true;            // ps5_log.h: it ends when the game says that it is loaded
}
bool graphicsRunning() { return gRunning; }

void graphicsStop() {
  if (gRunning && gPage) { glDeleteTextures(1, &gPage); glDeleteFramebuffers(1, &gPageFbo); if (gPageShader.id) glDeleteProgram(gPageShader.id); }
  gRunning = false; gPage = gPageFbo = gPageShader.id = 0; if (gDisplay == EGL_NO_DISPLAY) return;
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
  gPageWorks = showLoading(); gNextPage = seconds() + 0.3;
}
void graphicsPage() { if (gLoading && gPageWorks && gRunning) gPageWorks = showLoading(); }
void graphicsSize(int& w, int& h) { w = gW; h = gH; }
void* graphicsFunction(const char* name) { void* quick = quickFunction(name); return quick ? quick : reinterpret_cast<void*>(eglGetProcAddress(name)); }

bool graphicsShow(const Canvas& c) {
  if (!gRunning || c.px.empty()) return false;
  KeepGL keep; putPage(c); return graphicsSwap();
}

// Three rows of pixels right across the finished picture, read back before it is shown.
bool graphicsLook(int& brightest, float& average) {
  brightest = 0; average = 0; if (!gRunning || !gReadsRight) return false;
  static u32 row[3840]; const int w = gW < 3840 ? gW : 3840; KeepGL keep; glBindFramebuffer(GL_READ_FRAMEBUFFER, 0); double sum = 0;
  for (int i = 1; i < 4; i++) { glReadPixels(0, gH * i / 4, w, 1, GL_RGBA, GL_UNSIGNED_BYTE, row); for (int x = 0; x < w; x++) for (int s = 0; s < 24; s += 8) { int v = int(row[x] >> s & 255); sum += v; if (v > brightest) brightest = v; } }
  average = float(sum / (9.0 * w)); return true;
}
}
