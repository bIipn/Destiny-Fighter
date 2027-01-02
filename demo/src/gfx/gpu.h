// Thin helpers over OpenGL: shaders, textures, render targets.
// Shaders are written once for GLSL 3.30 and GLSL ES 3.00; keep to what both allow.
#pragma once
#include <string>
#include <vector>
#include "core/math.h"
#include "gfx/gl.h"

struct Shader {
  GLuint id = 0; std::string name; static bool later;                                           // later: only start the compiler. What it has to say is asked at the first use, and a phone reads its pictures meanwhile
  bool load(const char* name, const char* defines = "", const char* vert = nullptr);            // shaders/<name>.frag with <vert or name>.vert; "#include" works
  bool source(const char* name, const std::string& vs, const std::string& fs, const char* defines = "");
  void use() const { glUseProgram(id); }
  GLint loc(const char* n);
  void i(const char* n, int v) { glUniform1i(loc(n), v); }
  void f(const char* n, float v) { glUniform1f(loc(n), v); }
  void v2(const char* n, vec2 v) { glUniform2f(loc(n), v.x, v.y); }
  void v3(const char* n, vec3 v) { glUniform3f(loc(n), v.x, v.y, v.z); }
  void v4(const char* n, vec4 v) { glUniform4f(loc(n), v.x, v.y, v.z, v.w); }
  void v4a(const char* n, const vec4* v, int c) { glUniform4fv(loc(n), c, &v->x); }
  void m4(const char* n, const mat4& m) { glUniformMatrix4fv(loc(n), 1, GL_FALSE, m.m); }
  void m4a(const char* n, const mat4* m, int c) { glUniformMatrix4fv(loc(n), c, GL_FALSE, m->m); }
  void tex(const char* n, int unit, GLuint t, GLenum target = GL_TEXTURE_2D) { glActiveTexture(GL_TEXTURE0 + unit); glBindTexture(target, t); glUniform1i(loc(n), unit); }
 private:
  GLuint part[2] = {0, 0}; void ask();                                                         // the two halves of a program nobody has asked about yet
  std::vector<std::pair<std::string, GLint>> locs;
};

enum TexFlags { TEX_SRGB = 1, TEX_CLAMP = 2, TEX_NOMIP = 4, TEX_NEAREST = 8 };
struct Image { int w = 0, h = 0; std::vector<u8> px; };                                          // RGBA8, top row first
bool loadImage(const char* path, Image& out);
void imageAhead(const char* path);                                                               // start opening it now, on a second thread: loadImage() then has it at once
bool imageReady(const char* path);                                                               // is it open? In a browser there is no second thread: this opens it, if nothing else was opened since the last picture
void imagesNewFrame();                                                                           // once per picture
#ifdef __EMSCRIPTEN__
constexpr bool OPENS_ALONE = true;                              // a web page has nobody who opens pictures on the side: whoever waits for one does it himself, one for each imagesNewFrame()
#else
constexpr bool OPENS_ALONE = false;
#endif
void halve(Image& im);                                                                           // half as wide, half as high
extern int gMostPixels;                                                                          // no picture wider or higher than this (0: as they come); people in the crowd get half. DF_PICTURES sets it too
GLuint uploadTexture(const Image& im, u32 flags);
GLuint loadTexture(const char* path, u32 flags);                                                 // 0 if missing (logged once)
GLuint solidTexture(u8 r, u8 g, u8 b, u8 a);
GLuint floatTexture(int w, int h, const float* rgba);                                            // RGBA32F, nearest: data for shaders
float maxAnisotropy();

struct Target {                                                                                   // an off-screen picture
  GLuint fbo = 0, color[6] = {}, depth = 0; int w = 0, h = 0, n = 0;
  bool create(int w, int h, std::initializer_list<GLenum> formats, bool depthTex = false, GLenum filter = GL_LINEAR);
  void bind() const { glBindFramebuffer(GL_FRAMEBUFFER, fbo); glViewport(0, 0, w, h); }
  void destroy();
};
void drawFullscreen();                                                                             // one big triangle; pairs with shaders/screen.vert
bool glCheck(const char* where);                                                                   // logs and returns false if OpenGL reported an error
bool savePng(const char* path, int w, int h, const u8* rgba, bool flip);
