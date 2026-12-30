// OpenGL without a window, for tests and asset previews on Linux.
#if defined(__linux__) && !defined(__EMSCRIPTEN__) && !defined(DF_PS5)
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include "gfx/gl.h"
#include "gfx/gpu.h"
#include "platform/platform.h"
namespace plat {
static void* eglProc(const char* n) { return reinterpret_cast<void*>(eglGetProcAddress(n)); }
bool headlessContext(int, int) {
  if (!gMostPixels) gMostPixels = 1024;      // the software renderer keeps every picture in ordinary memory: DF_PICTURES=0 brings back the full size, 512 is lighter still
  auto getDisplay = reinterpret_cast<PFNEGLGETPLATFORMDISPLAYEXTPROC>(eglGetProcAddress("eglGetPlatformDisplayEXT"));
  EGLDisplay d = getDisplay ? getDisplay(EGL_PLATFORM_SURFACELESS_MESA, EGL_DEFAULT_DISPLAY, nullptr) : eglGetDisplay(EGL_DEFAULT_DISPLAY);
  if (d == EGL_NO_DISPLAY || !eglInitialize(d, nullptr, nullptr) || !eglBindAPI(EGL_OPENGL_API)) { logf("EGL did not start"); return false; }
  const EGLint ca[] = {EGL_SURFACE_TYPE, EGL_PBUFFER_BIT, EGL_RENDERABLE_TYPE, EGL_OPENGL_BIT, EGL_NONE}; EGLConfig cfg = nullptr; EGLint n = 0; eglChooseConfig(d, ca, &cfg, 1, &n);
  const EGLint xa[] = {EGL_CONTEXT_MAJOR_VERSION, 3, EGL_CONTEXT_MINOR_VERSION, 3, EGL_CONTEXT_OPENGL_PROFILE_MASK, EGL_CONTEXT_OPENGL_CORE_PROFILE_BIT, EGL_NONE};
  EGLContext c = eglCreateContext(d, n ? cfg : EGL_NO_CONFIG_KHR, EGL_NO_CONTEXT, xa);
  if (c == EGL_NO_CONTEXT || !eglMakeCurrent(d, EGL_NO_SURFACE, EGL_NO_SURFACE, c)) { logf("no OpenGL 3.3 context"); return false; }
  return loadGL(eglProc);
}
}
#endif
