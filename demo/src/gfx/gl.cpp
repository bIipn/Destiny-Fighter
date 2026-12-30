#include "gfx/gl.h"
#ifndef __EMSCRIPTEN__
#include "platform/platform.h"
#define X(T, N) T gl##N = nullptr;
DF_GL_FUNCS(X) DF_GL_EXTRAS(X)
#undef X
bool loadGL(GLProcLoader get) {
  bool ok = true;
#define X(T, N) gl##N = reinterpret_cast<T>(get("gl" #N)); if (!gl##N) { logf("OpenGL function missing: gl" #N); ok = false; }
  DF_GL_FUNCS(X)
#undef X
#define X(T, N) gl##N = reinterpret_cast<T>(get("gl" #N));
  DF_GL_EXTRAS(X)
#undef X
  return ok;
}
#endif
