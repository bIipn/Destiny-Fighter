// SPDX-License-Identifier: GPL-3.0-or-later
#include "ps5_quick_gl.h"
#include <EGL/egl.h>
#include <cstring>
#include "gfx/gpu.h"
#include "platform/platform.h"
#include "ps5_log.h"

namespace ps5 {
namespace {
// ---- the library's own functions
struct Library {
  PFNGLCLEARPROC clear; PFNGLCLEARBUFFERFVPROC clearBuffer; PFNGLBLITFRAMEBUFFERPROC blit; PFNGLFRAMEBUFFERTEXTURE2DPROC attach; PFNGLCOMPILESHADERPROC compile; PFNGLLINKPROGRAMPROC link;
  PFNGLGETFRAMEBUFFERATTACHMENTPARAMETERIVPROC attachment; PFNGLGETTEXLEVELPARAMETERIVPROC level; PFNGLGETTEXPARAMETERIVPROC parameter; PFNGLGETRENDERBUFFERPARAMETERIVPROC buffer;
} lib;
template <class F> void take(F& f, const char* name) { f = reinterpret_cast<F>(eglGetProcAddress(name)); }
void takeLibrary() {
  if (lib.clear) return;
  take(lib.clearBuffer, "glClearBufferfv"); take(lib.blit, "glBlitFramebuffer"); take(lib.attach, "glFramebufferTexture2D"); take(lib.compile, "glCompileShader"); take(lib.link, "glLinkProgram");
  take(lib.attachment, "glGetFramebufferAttachmentParameteriv"); take(lib.level, "glGetTexLevelParameteriv"); take(lib.parameter, "glGetTexParameteriv"); take(lib.buffer, "glGetRenderbufferParameteriv"); take(lib.clear, "glClear");
}
GLint get(GLenum what) { GLint v = 0; glGetIntegerv(what, &v); return v; }

// The plain texture behind one attachment of a framebuffer, or 0 if it is anything else.
GLuint attached(GLenum target, GLenum at) {
  GLint kind = GL_NONE, name = 0, level = 1; lib.attachment(target, at, GL_FRAMEBUFFER_ATTACHMENT_OBJECT_TYPE, &kind); if (kind != GL_TEXTURE) return 0;
  lib.attachment(target, at, GL_FRAMEBUFFER_ATTACHMENT_OBJECT_NAME, &name); lib.attachment(target, at, GL_FRAMEBUFFER_ATTACHMENT_TEXTURE_LEVEL, &level); return level == 0 ? GLuint(name) : 0;
}

// A triangle over the whole picture is how the chip does what the library would do with the processor. It writes depth whatever was there, and afterwards every setting is as it was.
const char* const kOver = "uniform float uDepth; void main() { vec2 p = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2); gl_Position = vec4(p * 2.0 - 1.0, uDepth * 2.0 - 1.0, 1.0); }";
struct Over {
  static constexpr GLenum OFF[] = {GL_CULL_FACE, GL_BLEND, GL_POLYGON_OFFSET_FILL, GL_SAMPLE_ALPHA_TO_COVERAGE};
  GLint view[4] = {}, program = get(GL_CURRENT_PROGRAM), vao = get(GL_VERTEX_ARRAY_BINDING), func = get(GL_DEPTH_FUNC); bool test = get(GL_DEPTH_TEST) != 0, on[4] = {};
  Over(GLint x, GLint y, GLint w, GLint h) { glGetIntegerv(GL_VIEWPORT, view); glViewport(x, y, w, h); for (int i = 0; i < 4; i++) if ((on[i] = get(OFF[i]) != 0)) glDisable(OFF[i]); glEnable(GL_DEPTH_TEST); glDepthFunc(GL_ALWAYS); }
  ~Over() { glViewport(view[0], view[1], view[2], view[3]); for (int i = 0; i < 4; i++) if (on[i]) glEnable(OFF[i]); if (!test) glDisable(GL_DEPTH_TEST); glDepthFunc(GLenum(func)); glUseProgram(GLuint(program)); glBindVertexArray(GLuint(vao)); }
};

// ---- clearing a picture with several samples per pixel, which is what the phone's renderer paints into. The library would clear its depth with the processor: 33 MB, every picture.
bool clearSamples(GLbitfield what) {
  static Shader fill; static bool tried = false; if (!(what & GL_DEPTH_BUFFER_BIT) || (what & GL_STENCIL_BUFFER_BIT) || get(GL_DRAW_FRAMEBUFFER_BINDING) == 0 || get(GL_SAMPLE_BUFFERS) == 0 || get(GL_STENCIL_TEST) || get(GL_SCISSOR_TEST)) return false;
  GLint kind = GL_NONE, name = 0, w = 0, h = 0; lib.attachment(GL_DRAW_FRAMEBUFFER, GL_DEPTH_ATTACHMENT, GL_FRAMEBUFFER_ATTACHMENT_OBJECT_TYPE, &kind); if (kind != GL_RENDERBUFFER) return false;
  if (!tried) { tried = true; fill.source("clear", kOver, "uniform vec4 uColor; out vec4 c; void main() { c = uColor; }"); }
  if (!fill.id) return false;
  const GLint bound = get(GL_RENDERBUFFER_BINDING); lib.attachment(GL_DRAW_FRAMEBUFFER, GL_DEPTH_ATTACHMENT, GL_FRAMEBUFFER_ATTACHMENT_OBJECT_NAME, &name); glBindRenderbuffer(GL_RENDERBUFFER, GLuint(name));
  lib.buffer(GL_RENDERBUFFER, GL_RENDERBUFFER_WIDTH, &w); lib.buffer(GL_RENDERBUFFER, GL_RENDERBUFFER_HEIGHT, &h); glBindRenderbuffer(GL_RENDERBUFFER, GLuint(bound));
  GLfloat color[4] = {}, depth = 1; GLint mask[4] = {}; glGetFloatv(GL_COLOR_CLEAR_VALUE, color); glGetFloatv(GL_DEPTH_CLEAR_VALUE, &depth); glGetIntegerv(GL_COLOR_WRITEMASK, mask); const bool colours = what & GL_COLOR_BUFFER_BIT;
  { Over over(0, 0, w, h); if (!colours) glColorMask(GL_FALSE, GL_FALSE, GL_FALSE, GL_FALSE); fill.use(); fill.f("uDepth", depth); fill.v4("uColor", {color[0], color[1], color[2], color[3]}); drawFullscreen(); }      // clearing obeys the masks, and so does drawing
  if (!colours) glColorMask(mask[0] != 0, mask[1] != 0, mask[2] != 0, mask[3] != 0);
  return true;
}

// ---- clearing one of several colour pictures. The library lets the graphics chip do it only when the picture is alone, so it is taken alone.
bool severalColours() { return get(GL_DRAW_FRAMEBUFFER_BINDING) != 0 && get(GL_DRAW_BUFFER1) != GL_NONE; }
bool clearAlone(GLint i, const GLfloat* v) {
  static GLuint own = 0; GLenum at = GLenum(get(GLenum(GL_DRAW_BUFFER0 + i))); if (at == GL_NONE) return true;
  GLuint t = attached(GL_DRAW_FRAMEBUFFER, at); if (!t) return false;
  GLuint before = GLuint(get(GL_DRAW_FRAMEBUFFER_BINDING)); if (!own) glGenFramebuffers(1, &own);
  glBindFramebuffer(GL_DRAW_FRAMEBUFFER, own); lib.attach(GL_DRAW_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_2D, t, 0); lib.clearBuffer(GL_COLOR, 0, v);
  lib.attach(GL_DRAW_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_2D, 0, 0); glBindFramebuffer(GL_DRAW_FRAMEBUFFER, before); return true;      // let go of it, so the game can delete it
}
void APIENTRY clearBuffer(GLenum what, GLint i, const GLfloat* v) { if (what != GL_COLOR || !severalColours() || !clearAlone(i, v)) lib.clearBuffer(what, i, v); }
void APIENTRY clear(GLbitfield what) {
  if ((what & GL_COLOR_BUFFER_BIT) && severalColours()) {
    GLfloat v[4] = {}; glGetFloatv(GL_COLOR_CLEAR_VALUE, v); for (GLint i = 0; i < 8; i++) if (!clearAlone(i, v)) lib.clearBuffer(GL_COLOR, i, v);
    what &= ~GLbitfield(GL_COLOR_BUFFER_BIT);
  }
  if (what && !clearSamples(what)) lib.clear(what);
}

// ---- copying a depth picture. The library does that with the processor, every pixel, every time; here a triangle over the whole picture writes the same numbers.
bool copyDepth(GLint x, GLint y, GLint w, GLint h) {
  static Shader copy; static bool tried = false;
  if (get(GL_READ_FRAMEBUFFER_BINDING) == 0 || get(GL_DRAW_FRAMEBUFFER_BINDING) == 0 || get(GL_DRAW_BUFFER0) != GL_NONE) return false;
  GLuint from = attached(GL_READ_FRAMEBUFFER, GL_DEPTH_ATTACHMENT), to = attached(GL_DRAW_FRAMEBUFFER, GL_DEPTH_ATTACHMENT); if (!from || !to || from == to) return false;
  if (!tried) {
    tried = true; copy.source("depth copy", kOver, "uniform sampler2D uFrom; void main() { gl_FragDepth = texelFetch(uFrom, ivec2(gl_FragCoord.xy), 0).r; }");
  }
  if (!copy.id) return false;
  GLint unit = get(GL_ACTIVE_TEXTURE), mask = get(GL_DEPTH_WRITEMASK); glActiveTexture(GL_TEXTURE0); GLint bound = get(GL_TEXTURE_BINDING_2D), sampler = get(GL_SAMPLER_BINDING), compare = GL_NONE; glBindTexture(GL_TEXTURE_2D, from); lib.parameter(GL_TEXTURE_2D, GL_TEXTURE_COMPARE_MODE, &compare);
  bool ok = compare == GL_NONE;
  if (ok) {
    glBindSampler(0, 0); glDepthMask(GL_TRUE); { Over over(x, y, w, h); copy.use(); copy.i("uFrom", 0); drawFullscreen(); }
    glBindSampler(0, GLuint(sampler)); glDepthMask(mask ? GL_TRUE : GL_FALSE);
  }
  glBindTexture(GL_TEXTURE_2D, GLuint(bound)); glActiveTexture(GLenum(unit)); return ok;
}
void APIENTRY blit(GLint sx0, GLint sy0, GLint sx1, GLint sy1, GLint dx0, GLint dy0, GLint dx1, GLint dy1, GLbitfield mask, GLenum filter) {
  bool same = sx0 == dx0 && sy0 == dy0 && sx1 == dx1 && sy1 == dy1 && sx1 > sx0 && sy1 > sy0;
  if (mask != GL_DEPTH_BUFFER_BIT || !same || !copyDepth(sx0, sy0, sx1 - sx0, sy1 - sy0)) lib.blit(sx0, sy0, sx1, sy1, dx0, dy0, dx1, dy1, mask, filter);
}

// ---- drawing into 32-bit numbers. The chip can draw into 16-bit ones directly; into 32-bit ones only by way of the processor. So a picture that is about to be drawn into gets 16.
void APIENTRY attach(GLenum target, GLenum at, GLenum kind, GLuint t, GLint level) {
  if (t && kind == GL_TEXTURE_2D && level == 0 && at >= GL_COLOR_ATTACHMENT0 && at < GL_COLOR_ATTACHMENT0 + 8) {
    GLint bound = get(GL_TEXTURE_BINDING_2D), format = 0, w = 0, h = 0; glBindTexture(GL_TEXTURE_2D, t); lib.level(GL_TEXTURE_2D, 0, GL_TEXTURE_INTERNAL_FORMAT, &format);
    if (format == GL_RGBA32F) {
      lib.level(GL_TEXTURE_2D, 0, GL_TEXTURE_WIDTH, &w); lib.level(GL_TEXTURE_2D, 0, GL_TEXTURE_HEIGHT, &h); glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA16F, w, h, 0, GL_RGBA, GL_HALF_FLOAT, nullptr);
      logf("  a %d x %d picture of 32-bit numbers is drawn into: made it 16-bit, which this console can do quickly", w, h);
    }
    glBindTexture(GL_TEXTURE_2D, GLuint(bound));
  }
  lib.attach(target, at, kind, t, level);
}

// ---- building shaders: only timed, for the log
double gCompiling = 0;
void APIENTRY compile(GLuint s) { double t = seconds(); lib.compile(s); gCompiling += seconds() - t; }
void APIENTRY link(GLuint p) { double t = seconds(); lib.link(p); logf("  shader %s: %.1f ms", lastShader(), (gCompiling + seconds() - t) * 1000); gCompiling = 0; }
}

void* quickFunction(const char* name) {
  static const struct { const char* name; void* f; } ours[] = {
    {"glClear", reinterpret_cast<void*>(clear)}, {"glClearBufferfv", reinterpret_cast<void*>(clearBuffer)}, {"glBlitFramebuffer", reinterpret_cast<void*>(blit)},
    {"glFramebufferTexture2D", reinterpret_cast<void*>(attach)}, {"glCompileShader", reinterpret_cast<void*>(compile)}, {"glLinkProgram", reinterpret_cast<void*>(link)}};
  takeLibrary(); if (!lib.clear || !lib.clearBuffer || !lib.blit || !lib.attach || !lib.compile || !lib.link || !lib.attachment || !lib.level || !lib.parameter || !lib.buffer) return nullptr;
  for (const auto& o : ours) if (!strcmp(o.name, name)) return o.f;
  return nullptr;
}
}
