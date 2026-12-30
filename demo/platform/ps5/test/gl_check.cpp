// Checks on a PC that our quicker OpenGL calls (ps5_quick_gl.cpp) end in the same picture as the library's own,
// and lists what one picture of the game asks of the graphics library.  Built and run by gl_check.sh.
//   gl_check calls                       our versions against the library's, number by number
//   gl_check picture plain|quick x.png   the same moment of the fight, drawn with one or the other
//   gl_check compare a.png b.png         how far two pictures are apart
//   gl_check frame                       how often each OpenGL function is called for one picture
// SPDX-License-Identifier: GPL-3.0-or-later
#include <algorithm>
#include <cstring>
#include "../tools/no_console.h"
#include "ps5_quick_gl.h"

namespace ps5 { double seconds() { return plat::seconds(); } const char* lastShader() { return "being checked"; } }

namespace {
void* quick(const char* name) { void* f = ps5::quickFunction(name); return f ? f : plat::eglProc(name); }

// ---------------------------------------------------------------- counting every call
enum Which {
#define X(T, N) ID_##N,
  DF_GL_FUNCS(X)
#undef X
  HOW_MANY };
long gCalls[HOW_MANY];
template <int I, class T> struct Counter;
template <int I, class R, class... A> struct Counter<I, R (*)(A...)> { static inline R (*real)(A...); static R call(A... a) { gCalls[I]++; return real(a...); } };
void* counted(const char* name) {
#define X(T, N) if (!strcmp(name, "gl" #N)) { using C = Counter<ID_##N, T>; C::real = reinterpret_cast<T>(quick(name)); return reinterpret_cast<void*>(C::call); }
  DF_GL_FUNCS(X)
#undef X
  return nullptr;
}

// ---------------------------------------------------------------- number by number
int gBad = 0;
void expect(bool ok, const char* what) { printf("%s %s\n", ok ? "ok  " : "BAD ", what); if (!ok) gBad++; }
GLint get(GLenum what) { GLint v = 0; glGetIntegerv(what, &v); return v; }

struct Result { std::vector<float> color[4], depth; };
// Fills everything with a pattern, clears it the way the renderer does, and copies a depth picture.
Result work(bool oneCall) {
  const int W = 200, H = 160; Result r; Target g, from; g.create(W, H, {GL_RGBA8, GL_RGB10_A2, GL_RGBA8, GL_RGBA16F}, true, GL_NEAREST); from.create(W, H, {}, true); GLuint depthOnly = 0;
  Shader fill; fill.source("pattern", "void main() { vec2 p = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2); gl_Position = vec4(p * 2.0 - 1.0, 0.0, 1.0); }",
    "layout(location=0) out vec4 a; layout(location=1) out vec4 b; layout(location=2) out vec4 c; layout(location=3) out vec4 d; void main() { vec2 p = gl_FragCoord.xy / 200.0; a = b = c = vec4(p, 0.5, 1.0); d = vec4(p * 9.0, -3.0, 1.0); gl_FragDepth = fract(p.x * 7.0 + p.y * 3.1); }");
  glEnable(GL_DEPTH_TEST); glDepthFunc(GL_ALWAYS); glDepthMask(GL_TRUE); g.bind(); fill.use(); drawFullscreen(); from.bind(); drawFullscreen();
  g.bind(); const float c[4][4] = {{0, 0, 0, 0}, {0.25f, 0.5f, 0.75f, 1}, {1, 0, 0.2f, 0.4f}, {-2.5f, 100, 0.001f, 7}}, one = 1;
  if (oneCall) { glClearColor(0.5f, 0.25f, 0.125f, 1); glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT); } else { for (int i = 0; i < 4; i++) glClearBufferfv(GL_COLOR, i, c[i]); glClearBufferfv(GL_DEPTH, 0, &one); }
  expect(get(GL_DRAW_FRAMEBUFFER_BINDING) == GLint(g.fbo), "clearing leaves the framebuffer as it was");
  for (int i = 0; i < 4; i++) { r.color[i].resize(size_t(W * H * 4)); glReadBuffer(GLenum(GL_COLOR_ATTACHMENT0 + i)); glReadPixels(0, 0, W, H, GL_RGBA, GL_FLOAT, r.color[i].data()); }
  // the depth copy, with the state in a mess
  Target to; to.create(W, H, {}, true); depthOnly = to.fbo; float far = 0.5f; glClearBufferfv(GL_DEPTH, 0, &far); glDepthFunc(GL_LESS); glDepthMask(GL_FALSE); glDisable(GL_DEPTH_TEST); glEnable(GL_CULL_FACE); glViewport(3, 4, 5, 6); glActiveTexture(GL_TEXTURE5); glEnable(GL_POLYGON_OFFSET_FILL); glPolygonOffset(4, 1000);
  GLint before[] = {get(GL_CURRENT_PROGRAM), get(GL_VERTEX_ARRAY_BINDING), get(GL_ACTIVE_TEXTURE), get(GL_TEXTURE_BINDING_2D), get(GL_DEPTH_FUNC), get(GL_DEPTH_WRITEMASK), get(GL_DEPTH_TEST), get(GL_CULL_FACE)};
  glBindFramebuffer(GL_READ_FRAMEBUFFER, from.fbo); glBindFramebuffer(GL_DRAW_FRAMEBUFFER, depthOnly); glBlitFramebuffer(0, 0, W, H, 0, 0, W, H, GL_DEPTH_BUFFER_BIT, GL_NEAREST);
  GLint after[] = {get(GL_CURRENT_PROGRAM), get(GL_VERTEX_ARRAY_BINDING), get(GL_ACTIVE_TEXTURE), get(GL_TEXTURE_BINDING_2D), get(GL_DEPTH_FUNC), get(GL_DEPTH_WRITEMASK), get(GL_DEPTH_TEST), get(GL_CULL_FACE)}, v[4]; glGetIntegerv(GL_VIEWPORT, v);
  expect(!memcmp(before, after, sizeof before) && v[0] == 3 && v[1] == 4 && v[2] == 5 && v[3] == 6, "copying depth leaves every setting as it was");
  r.depth.resize(size_t(W * H)); glBindFramebuffer(GL_READ_FRAMEBUFFER, to.fbo); glReadPixels(0, 0, W, H, GL_DEPTH_COMPONENT, GL_FLOAT, r.depth.data()); glDisable(GL_CULL_FACE); glDisable(GL_POLYGON_OFFSET_FILL); glActiveTexture(GL_TEXTURE0); expect(glCheck("the check"), "no OpenGL error");
  g.destroy(); from.destroy(); to.destroy(); glDeleteProgram(fill.id); return r;
}
// The same for a picture with several samples per pixel: all of it or a corner, with or without its colours, and every setting in a mess.
Result samples(GLbitfield what, bool corner) {
  const int W = 200, H = 160; Result r; GLuint b[4], f[2]; glGenRenderbuffers(4, b); glGenFramebuffers(2, f);
  for (int i = 0; i < 4; i++) {
    const GLenum format = i % 2 ? GL_DEPTH_COMPONENT24 : GL_RGBA8; glBindRenderbuffer(GL_RENDERBUFFER, b[i]); if (i < 2) glRenderbufferStorageMultisample(GL_RENDERBUFFER, 4, format, W, H); else glRenderbufferStorage(GL_RENDERBUFFER, format, W, H);
    glBindFramebuffer(GL_FRAMEBUFFER, f[i / 2]); glFramebufferRenderbuffer(GL_FRAMEBUFFER, i % 2 ? GL_DEPTH_ATTACHMENT : GL_COLOR_ATTACHMENT0, GL_RENDERBUFFER, b[i]);
  }
  Shader fill; fill.source("pattern", "void main() { vec2 p = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2); gl_Position = vec4(p * 2.0 - 1.0, 0.0, 1.0); }", "out vec4 a; void main() { vec2 p = gl_FragCoord.xy / 200.0; a = vec4(p, 0.5, 1.0); gl_FragDepth = fract(p.x * 7.0 + p.y * 3.1); }");
  glBindFramebuffer(GL_FRAMEBUFFER, f[0]); glViewport(0, 0, W, H); glEnable(GL_DEPTH_TEST); glDepthFunc(GL_ALWAYS); glDepthMask(GL_TRUE); fill.use(); drawFullscreen();
  const GLenum on[] = {GL_CULL_FACE, GL_BLEND, GL_POLYGON_OFFSET_FILL, GL_SAMPLE_ALPHA_TO_COVERAGE}; for (GLenum e : on) glEnable(e);
  glBlendFunc(GL_ZERO, GL_ONE); glPolygonOffset(4, 1000); glDisable(GL_DEPTH_TEST); glDepthFunc(GL_LESS); glViewport(3, 4, 5, 6); glColorMask(GL_TRUE, GL_FALSE, GL_TRUE, GL_TRUE); glClearColor(0.5f, 0.25f, 0.125f, 0); if (corner) { glEnable(GL_SCISSOR_TEST); glScissor(20, 30, 50, 60); }
  auto state = [&](GLint* s) { int n = 0; for (GLenum e : {GL_CURRENT_PROGRAM, GL_VERTEX_ARRAY_BINDING, GL_DEPTH_FUNC, GL_DEPTH_WRITEMASK, GL_DEPTH_TEST, GL_CULL_FACE, GL_BLEND, GL_POLYGON_OFFSET_FILL, GL_SAMPLE_ALPHA_TO_COVERAGE, GL_SCISSOR_TEST, GL_RENDERBUFFER_BINDING, GL_DRAW_FRAMEBUFFER_BINDING}) s[n++] = get(e); glGetIntegerv(GL_VIEWPORT, s + n); glGetIntegerv(GL_COLOR_WRITEMASK, s + n + 4); };
  GLint before[20] = {}, after[20] = {}; state(before); glClear(what); state(after); expect(!memcmp(before, after, sizeof before), "clearing many samples leaves every setting as it was");
  for (GLenum e : on) glDisable(e); glDisable(GL_SCISSOR_TEST); glColorMask(GL_TRUE, GL_TRUE, GL_TRUE, GL_TRUE); glBlendFunc(GL_ONE, GL_ZERO); glPolygonOffset(0, 0);
  glBindFramebuffer(GL_READ_FRAMEBUFFER, f[0]); glBindFramebuffer(GL_DRAW_FRAMEBUFFER, f[1]); glBlitFramebuffer(0, 0, W, H, 0, 0, W, H, GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT, GL_NEAREST); glBindFramebuffer(GL_FRAMEBUFFER, f[1]);
  r.color[0].resize(size_t(W * H * 4)); r.depth.resize(size_t(W * H)); glReadPixels(0, 0, W, H, GL_RGBA, GL_FLOAT, r.color[0].data()); glReadPixels(0, 0, W, H, GL_DEPTH_COMPONENT, GL_FLOAT, r.depth.data()); expect(glCheck("the check"), "no OpenGL error");
  glBindFramebuffer(GL_FRAMEBUFFER, 0); glDeleteFramebuffers(2, f); glDeleteRenderbuffers(4, b); glDeleteProgram(fill.id); return r;
}
int calls() {
  for (bool oneCall : {false, true}) {
    loadGL(plat::eglProc); Result a = work(oneCall); loadGL(quick); Result b = work(oneCall);
    for (int i = 0; i < 4; i++) { char t[80]; snprintf(t, sizeof t, "%s, colour picture %d is the same", oneCall ? "cleared in one go" : "cleared one by one", i); expect(a.color[i] == b.color[i] && !a.color[i].empty(), t); }
    float lo = 1, hi = 0; for (float d : b.depth) { lo = std::min(lo, d); hi = std::max(hi, d); } expect(a.depth == b.depth && hi > 0.9f && lo < 0.1f, "the copied depth is the same, bit for bit");
  }
  for (GLbitfield what : {GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT, GL_DEPTH_BUFFER_BIT}) for (bool corner : {false, true}) {
    loadGL(plat::eglProc); Result a = samples(what, corner); loadGL(quick); Result b = samples(what, corner); char t[100]; snprintf(t, sizeof t, "clearing %s of many samples%s is the same", what & GL_COLOR_BUFFER_BIT ? "colour and depth" : "only the depth", corner ? ", one corner" : ""); expect(a.color[0] == b.color[0] && a.depth == b.depth && a.depth[size_t(200 * 50 + 40)] == 1, t);
  }
  Target t; t.create(64, 32, {GL_RGBA32F}); GLint format = 0; auto level = reinterpret_cast<PFNGLGETTEXLEVELPARAMETERIVPROC>(plat::eglProc("glGetTexLevelParameteriv")); glBindTexture(GL_TEXTURE_2D, t.color[0]); level(GL_TEXTURE_2D, 0, GL_TEXTURE_INTERNAL_FORMAT, &format); expect(format == GL_RGBA16F, "a 32-bit picture that is drawn into became 16-bit"); expect(glCheck("the check"), "no OpenGL error");
  printf(gBad ? "%d BAD\n" : "all the same\n", gBad); return gBad != 0;
}

// ---------------------------------------------------------------- a moment of the real game
constexpr int W = 960, H = 540;
bool play(int warm, Target& pic) {
  static game::Game g; if (!gfx::init({}) || !ui::init()) return false; g.seed = 3; if (!g.create(26)) return false; g.go(game::Mode::Fight); pic.create(W, H, {GL_RGBA8});
  for (int i = 0; i < 240; i++) { PadState p; g.frame(p, 1 / 60.0f); if (i >= 240 - warm) { if (i == 239) memset(gCalls, 0, sizeof gCalls); g.draw(W, H, pic.fbo); } } return glCheck("the game");
}
int picture(const char* how, const char* file) {
  loadGL(!strcmp(how, "quick") ? quick : plat::eglProc); Target pic; if (!play(8, pic)) return 1;
  std::vector<u8> px(size_t(W * H * 4)); glBindFramebuffer(GL_FRAMEBUFFER, pic.fbo); glReadPixels(0, 0, W, H, GL_RGBA, GL_UNSIGNED_BYTE, px.data()); for (size_t i = 3; i < px.size(); i += 4) px[i] = 255; return savePng(file, W, H, px.data(), true) ? 0 : 1;
}
int compare(const char* fa, const char* fb) {
  Image a, b; if (!loadImage(fa, a) || !loadImage(fb, b) || a.px.size() != b.px.size()) { printf("BAD  the pictures cannot be compared\n"); return 1; }
  int most = 0; long over2 = 0; double sum = 0; for (size_t i = 0; i < a.px.size(); i++) { int d = abs(int(a.px[i]) - int(b.px[i])); most = std::max(most, d); sum += d; over2 += d > 2; }
  printf("the two pictures: %.4f of 255 apart on average, %d at most, %.4f %% of the values more than 2 apart\n", sum / double(a.px.size()) * 4 / 3, most, 100.0 * double(over2) / double(a.px.size())); return sum / double(a.px.size()) > 0.75 || over2 * 50 > long(a.px.size());      // 16-bit distances round a little; nobody can see that
}
int frame() {
  loadGL(counted); Target pic; if (!play(3, pic)) return 1;
  static const char* const names[] = {
#define X(T, N) "gl" #N,
    DF_GL_FUNCS(X)
#undef X
  };
  static const struct { const char* name; const char* why; } slow[] = {{"glReadPixels", "waits for the graphics chip"}, {"glFinish", "waits for the graphics chip"}, {"glBufferSubData", "waits if the buffer is still being drawn with; glBufferData does not"}, {"glTexSubImage2D", "waits if the texture is still being drawn with"},
    {"glGenerateMipmap", "partly done by the processor"}, {"glBeginQuery", "ends the batch of draws"}, {"glTexImage2D", "new memory"}, {"glCompileShader", "belongs in the loading time"}};
  long draws = gCalls[ID_DrawArrays] + gCalls[ID_DrawElements] + gCalls[ID_DrawArraysInstanced] + gCalls[ID_DrawElementsInstanced]; printf("one picture of the game: %ld draws (about %.1f ms of processor time on the PS5), %ld changes of the drawing target\n", draws, double(draws) * 0.02, gCalls[ID_BindFramebuffer]);
  std::vector<int> order; for (int i = 0; i < HOW_MANY; i++) if (gCalls[i]) order.push_back(i);
  std::sort(order.begin(), order.end(), [](int a, int b) { return gCalls[a] > gCalls[b]; });
  for (int i : order) { const char* why = ""; for (auto& s : slow) if (!strcmp(s.name, names[i])) why = s.why; printf("  %6ld  %-28s %s\n", gCalls[i], names[i], why); }
  return 0;
}
}

int main(int argc, char** argv) {
  auto is = [&](const char* s, int n) { return argc == n && !strcmp(argv[1], s); };
  if (is("compare", 4)) return compare(argv[2], argv[3]);
  if (!plat::headlessContext(64, 64)) return 1;
  if (is("calls", 2)) return calls();
  if (is("picture", 4)) return picture(argv[2], argv[3]);
  if (is("frame", 2)) return frame();
  printf("gl_check calls | picture plain|quick x.png | compare a.png b.png | frame\n"); return 2;
}
