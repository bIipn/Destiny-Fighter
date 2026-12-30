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
  PFNGLGETFRAMEBUFFERATTACHMENTPARAMETERIVPROC attachment; PFNGLGETTEXLEVELPARAMETERIVPROC level; PFNGLGETTEXPARAMETERIVPROC parameter;
} lib;
template <class F> void take(F& f, const char* name) { f = reinterpret_cast<F>(eglGetProcAddress(name)); }
void takeLibrary() {
  if (lib.clear) return;
  take(lib.clearBuffer, "glClearBufferfv"); take(lib.blit, "glBlitFramebuffer"); take(lib.attach, "glFramebufferTexture2D"); take(lib.compile, "glCompileShader"); take(lib.link, "glLinkProgram");
  take(lib.attachment, "glGetFramebufferAttachmentParameteriv"); take(lib.level, "glGetTexLevelParameteriv"); take(lib.parameter, "glGetTexParameteriv"); take(lib.clear, "glClear");
}
GLint get(GLenum what) { GLint v = 0; glGetIntegerv(what, &v); return v; }

// The plain texture behind one attachment of a framebuffer, or 0 if it is anything else.
GLuint attached(GLenum target, GLenum at) {
  GLint kind = GL_NONE, name = 0, level = 1; lib.attachment(target, at, GL_FRAMEBUFFER_ATTACHMENT_OBJECT_TYPE, &kind); if (kind != GL_TEXTURE) return 0;
  lib.attachment(target, at, GL_FRAMEBUFFER_ATTACHMENT_OBJECT_NAME, &name); lib.attachment(target, at, GL_FRAMEBUFFER_ATTACHMENT_TEXTURE_LEVEL, &level); return level == 0 ? GLuint(name) : 0;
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
  if (what) lib.clear(what);
}

// ---- copying a depth picture. The library does that with the processor, every pixel, every time; here a triangle over the whole picture writes the same numbers.
bool copyDepth(GLint x, GLint y, GLint w, GLint h) {
  static Shader copy; static bool tried = false;
  if (get(GL_READ_FRAMEBUFFER_BINDING) == 0 || get(GL_DRAW_FRAMEBUFFER_BINDING) == 0 || get(GL_DRAW_BUFFER0) != GL_NONE) return false;
  GLuint from = attached(GL_READ_FRAMEBUFFER, GL_DEPTH_ATTACHMENT), to = attached(GL_DRAW_FRAMEBUFFER, GL_DEPTH_ATTACHMENT); if (!from || !to || from == to) return false;
  if (!tried) {
    tried = true; copy.source("depth copy", "void main() { vec2 p = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2); gl_Position = vec4(p * 2.0 - 1.0, 0.0, 1.0); }",
                              "uniform sampler2D uFrom; void main() { gl_FragDepth = texelFetch(uFrom, ivec2(gl_FragCoord.xy), 0).r; }");
  }
  if (!copy.id) return false;
  GLint view[4]; glGetIntegerv(GL_VIEWPORT, view); GLint program = get(GL_CURRENT_PROGRAM), vao = get(GL_VERTEX_ARRAY_BINDING), unit = get(GL_ACTIVE_TEXTURE), func = get(GL_DEPTH_FUNC), mask = get(GL_DEPTH_WRITEMASK);
  bool test = get(GL_DEPTH_TEST) != 0, cull = get(GL_CULL_FACE) != 0;
  glActiveTexture(GL_TEXTURE0); GLint bound = get(GL_TEXTURE_BINDING_2D), sampler = get(GL_SAMPLER_BINDING), compare = GL_NONE; glBindTexture(GL_TEXTURE_2D, from); lib.parameter(GL_TEXTURE_2D, GL_TEXTURE_COMPARE_MODE, &compare);
  bool ok = compare == GL_NONE;
  if (ok) {
    glBindSampler(0, 0); glViewport(x, y, w, h); glEnable(GL_DEPTH_TEST); glDepthFunc(GL_ALWAYS); glDepthMask(GL_TRUE); glDisable(GL_CULL_FACE); copy.use(); copy.i("uFrom", 0); drawFullscreen();
    glBindSampler(0, GLuint(sampler)); glViewport(view[0], view[1], view[2], view[3]); if (!test) glDisable(GL_DEPTH_TEST); glDepthFunc(GLenum(func)); glDepthMask(mask ? GL_TRUE : GL_FALSE); if (cull) glEnable(GL_CULL_FACE);
    glUseProgram(GLuint(program)); glBindVertexArray(GLuint(vao));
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
  takeLibrary(); if (!lib.clear || !lib.clearBuffer || !lib.blit || !lib.attach || !lib.compile || !lib.link || !lib.attachment || !lib.level || !lib.parameter) return nullptr;
  for (const auto& o : ours) if (!strcmp(o.name, name)) return o.f;
  return nullptr;
}
}
