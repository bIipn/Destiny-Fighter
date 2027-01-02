#include "gfx/gpu.h"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <list>
#include "asset/formats.h"
#include "platform/platform.h"
#include "stb/stb_image.h"
#include "stb/stb_image_write.h"
#ifndef __EMSCRIPTEN__
#include <pthread.h>
#endif

#ifdef __EMSCRIPTEN__
static const char* kHead = "#version 300 es\nprecision highp float;\nprecision highp int;\nprecision highp sampler2D;\nprecision highp sampler2DShadow;\nprecision highp sampler2DArray;\n#define GLES 1\n";
#else
static const char* kHead = "#version 330 core\n#define GLES 0\n";
#endif

static bool readShader(const std::string& file, std::string& out, int depth = 0) {
  std::vector<u8> d; std::string path = std::string(plat::assetRoot()) + "shaders/" + file;
  if (depth > 8 || !readFile(path.c_str(), d)) { logf("shader file missing: %s", path.c_str()); return false; }
  std::string s(d.begin(), d.end()); size_t i = 0;
  while (i < s.size()) {
    size_t e = s.find('\n', i); if (e == std::string::npos) e = s.size();
    std::string line = s.substr(i, e - i); i = e + 1;
    if (line.rfind("#include", 0) == 0) { size_t a = line.find('"'), b = line.rfind('"'); if (a == std::string::npos || b <= a || !readShader(line.substr(a + 1, b - a - 1), out, depth + 1)) return false; }
    else { out += line; out += '\n'; }
  }
  return true;
}

static GLuint compile(GLenum type, const std::string& src, const char* name) {
  GLuint s = glCreateShader(type); const char* p = src.c_str(); glShaderSource(s, 1, &p, nullptr); glCompileShader(s); GLint ok = 0; glGetShaderiv(s, GL_COMPILE_STATUS, &ok);
  if (!ok) {
    char log[4096] = {}; glGetShaderInfoLog(s, sizeof log, nullptr, log); logf("shader %s (%s) failed:\n%s", name, type == GL_VERTEX_SHADER ? "vertex" : "fragment", log);
    int ln = 1; std::string cur; std::string num; for (char c : src) { if (c == '\n') { if (strstr(log, (std::to_string(ln)).c_str()) && ln < 2000) logf("%4d| %s", ln, cur.c_str()); cur.clear(); ln++; } else cur += c; }
    glDeleteShader(s); return 0;
  }
  return s;
}

bool Shader::later = false;
bool Shader::source(const char* n, const std::string& vs, const std::string& fs, const char* defines) {
  name = n; std::string head = std::string(kHead) + defines + "\n"; locs.clear();
  if (later) {
    id = glCreateProgram(); for (int i = 0; i < 2; i++) { const std::string src = head + (i ? fs : vs); const char* p = src.c_str(); part[i] = glCreateShader(i ? GL_FRAGMENT_SHADER : GL_VERTEX_SHADER); glShaderSource(part[i], 1, &p, nullptr); glCompileShader(part[i]); glAttachShader(id, part[i]); }
    glLinkProgram(id); return true;
  }
  GLuint v = compile(GL_VERTEX_SHADER, head + vs, n), f = compile(GL_FRAGMENT_SHADER, head + fs, n); if (!v || !f) return false;
  id = glCreateProgram(); glAttachShader(id, v); glAttachShader(id, f); glLinkProgram(id); glDeleteShader(v); glDeleteShader(f); GLint ok = 0; glGetProgramiv(id, GL_LINK_STATUS, &ok);
  if (!ok) { char log[4096] = {}; glGetProgramInfoLog(id, sizeof log, nullptr, log); logf("shader %s did not link:\n%s", n, log); glDeleteProgram(id); id = 0; return false; }
  return true;
}
void Shader::ask() {
  GLint ok = 0; glGetProgramiv(id, GL_LINK_STATUS, &ok);
  if (!ok) { char log[4096] = {}; glGetProgramInfoLog(id, sizeof log, nullptr, log); logf("shader %s did not link:\n%s", name.c_str(), log); for (GLuint s : part) { log[0] = 0; glGetShaderInfoLog(s, sizeof log, nullptr, log); if (log[0]) logf("%s", log); } }
  for (GLuint& s : part) { glDeleteShader(s); s = 0; }
}
bool Shader::load(const char* n, const char* defines, const char* vert) {
  std::string vs, fs; if (!readShader(std::string(vert ? vert : n) + ".vert", vs) || !readShader(std::string(n) + ".frag", fs)) return false;
  return source(n, vs, fs, defines);
}
GLint Shader::loc(const char* n) { if (part[0]) ask(); for (auto& l : locs) if (l.first == n) return l.second; GLint g = glGetUniformLocation(id, n); locs.push_back({n, g}); return g; }

static bool openImage(const char* path, Image& out) {
  std::vector<u8> d; if (!readFile(path, d)) return false;
  int c = 0; u8* p = stbi_load_from_memory(d.data(), int(d.size()), &out.w, &out.h, &c, 4); if (!p) return false;
  out.px.assign(p, p + size_t(out.w) * out.h * 4); stbi_image_free(p); return true;
}
namespace {
struct Ahead { std::string path; Image im; int state = 0; };      // 0 waiting, 1 being opened, 2 open, 3 not there
std::list<Ahead> gAhead; bool gOpened = false;
Ahead* ahead(const char* p) { for (auto& a : gAhead) if (a.path == p) return &a; return nullptr; }
#ifndef __EMSCRIPTEN__
pthread_mutex_t gLock = PTHREAD_MUTEX_INITIALIZER; pthread_cond_t gMore = PTHREAD_COND_INITIALIZER, gDone = PTHREAD_COND_INITIALIZER; bool gRuns = false;
struct Hold { Hold() { pthread_mutex_lock(&gLock); } ~Hold() { pthread_mutex_unlock(&gLock); } };
void* opener(void*) {
  pthread_mutex_lock(&gLock);
  for (;;) {
    Ahead* a = nullptr; for (auto& x : gAhead) if (!x.state) { a = &x; break; } if (!a) { pthread_cond_wait(&gMore, &gLock); continue; }
    a->state = 1; const std::string p = a->path; pthread_mutex_unlock(&gLock); Image im; const bool ok = openImage(p.c_str(), im); pthread_mutex_lock(&gLock); a->im = std::move(im); a->state = ok ? 2 : 3; pthread_cond_broadcast(&gDone);      // nobody takes a picture away while it is being opened
  }
  return nullptr;
}
#else
struct Hold { Hold() {} };
#endif
}
void imageAhead(const char* p) {
  Hold h; if (ahead(p)) return; gAhead.push_back({p, {}, 0});
#ifndef __EMSCRIPTEN__
  if (!gRuns) { pthread_t t; pthread_attr_t a; pthread_attr_init(&a); pthread_attr_setstacksize(&a, 1 << 20); gRuns = pthread_create(&t, &a, opener, nullptr) == 0; pthread_attr_destroy(&a); if (gRuns) pthread_detach(t); }
  pthread_cond_signal(&gMore);
#endif
}
bool imageReady(const char* p) {
  Hold h; Ahead* a = ahead(p); if (!a) return true;
#ifdef __EMSCRIPTEN__
  if (!a->state) { if (gOpened) return false; gOpened = true; a->state = openImage(p, a->im) ? 2 : 3; }
#else
  if (!gRuns && !a->state) a->state = openImage(p, a->im) ? 2 : 3;
#endif
  return a->state >= 2;
}
void imagesNewFrame() { gOpened = false; }
bool loadImage(const char* path, Image& out) {
  {
    Hold h; if (Ahead* a = ahead(path)) {
#ifndef __EMSCRIPTEN__
      while (a->state == 1) pthread_cond_wait(&gDone, &gLock);
#endif
      const int s = a->state; if (s == 2) out = std::move(a->im); for (auto it = gAhead.begin(); it != gAhead.end(); ++it) if (&*it == a) { gAhead.erase(it); break; } if (s == 2) return true;
    }
  }
  return openImage(path, out);
}
float maxAnisotropy() { static float a = -1; if (a < 0) { a = 0; glGetFloatv(0x84FF, &a); while (glGetError()) a = 0; } return a; }
GLuint uploadTexture(const Image& im, u32 fl) {
  GLuint t; glGenTextures(1, &t); glBindTexture(GL_TEXTURE_2D, t); glPixelStorei(GL_UNPACK_ALIGNMENT, 1);
  glTexImage2D(GL_TEXTURE_2D, 0, fl & TEX_SRGB ? GL_SRGB8_ALPHA8 : GL_RGBA8, im.w, im.h, 0, GL_RGBA, GL_UNSIGNED_BYTE, im.px.data());
  GLint wrap = fl & TEX_CLAMP ? GL_CLAMP_TO_EDGE : GL_REPEAT; glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, wrap); glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, wrap);
  bool mip = !(fl & TEX_NOMIP); if (mip) glGenerateMipmap(GL_TEXTURE_2D);
  glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, fl & TEX_NEAREST ? GL_NEAREST : GL_LINEAR); glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, fl & TEX_NEAREST ? GL_NEAREST : mip ? GL_LINEAR_MIPMAP_LINEAR : GL_LINEAR);
  if (mip && maxAnisotropy() > 1) glTexParameterf(GL_TEXTURE_2D, 0x84FE, minf(8, maxAnisotropy()));
  return t;
}
int gMostPixels = 0;
void halve(Image& im) {
  int w = im.w / 2, h = im.h / 2; const u8* s = im.px.data(); u8* d = im.px.data();      // in place: every pixel is written after the four it is made from are read
  for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) for (int c = 0; c < 4; c++) { size_t a = (size_t(y) * 2 * size_t(im.w) + size_t(x) * 2) * 4 + size_t(c), b = a + size_t(im.w) * 4; d[(size_t(y) * size_t(w) + size_t(x)) * 4 + size_t(c)] = u8((s[a] + s[a + 4] + s[b] + s[b + 4] + 2) / 4); }
  im.w = w; im.h = h; im.px.resize(size_t(w) * size_t(h) * 4);
}
GLuint loadTexture(const char* path, u32 fl) {
  Image im; if (!loadImage(path, im)) { logf("texture missing: %s", path); return 0; }
  static bool asked = false; if (!asked) { asked = true; if (const char* e = getenv("DF_PICTURES")) gMostPixels = atoi(e); }
  int most = strstr(path, "/places/") ? 0 : gMostPixels; if (most && strstr(path, "/crowd")) most /= 2; while (most >= 64 && (im.w > most || im.h > most) && im.w > 1 && im.h > 1) halve(im);
  return uploadTexture(im, fl);
}
GLuint solidTexture(u8 r, u8 g, u8 b, u8 a) { Image im; im.w = im.h = 1; im.px = {r, g, b, a}; return uploadTexture(im, TEX_NOMIP); }
GLuint floatTexture(int w, int h, const float* d) {
  GLuint t; glGenTextures(1, &t); glBindTexture(GL_TEXTURE_2D, t); glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA32F, w, h, 0, GL_RGBA, GL_FLOAT, d);
  for (GLenum p : {GL_TEXTURE_MIN_FILTER, GL_TEXTURE_MAG_FILTER}) glTexParameteri(GL_TEXTURE_2D, p, GL_NEAREST);
  for (GLenum p : {GL_TEXTURE_WRAP_S, GL_TEXTURE_WRAP_T}) glTexParameteri(GL_TEXTURE_2D, p, GL_CLAMP_TO_EDGE);
  return t;
}

static void formatInfo(GLenum f, GLenum& fmt, GLenum& type) {
  switch (f) {
    case GL_R8: fmt = GL_RED; type = GL_UNSIGNED_BYTE; break; case GL_RG8: fmt = GL_RG; type = GL_UNSIGNED_BYTE; break;
    case GL_R16F: fmt = GL_RED; type = GL_HALF_FLOAT; break; case GL_RG16F: fmt = GL_RG; type = GL_HALF_FLOAT; break; case GL_R32F: fmt = GL_RED; type = GL_FLOAT; break;
    case GL_RGBA16F: fmt = GL_RGBA; type = GL_HALF_FLOAT; break; case GL_RGBA32F: fmt = GL_RGBA; type = GL_FLOAT; break; case GL_R11F_G11F_B10F: fmt = GL_RGB; type = GL_HALF_FLOAT; break;
    case GL_RGB10_A2: fmt = GL_RGBA; type = GL_UNSIGNED_INT_2_10_10_10_REV; break; default: fmt = GL_RGBA; type = GL_UNSIGNED_BYTE;
  }
}
bool Target::create(int ww, int hh, std::initializer_list<GLenum> fs, bool dt, GLenum filter) {
  destroy(); w = ww; h = hh; n = 0; glGenFramebuffers(1, &fbo); glBindFramebuffer(GL_FRAMEBUFFER, fbo); GLenum bufs[6];
  for (GLenum f : fs) {
    GLenum fmt, type; formatInfo(f, fmt, type); glGenTextures(1, &color[n]); glBindTexture(GL_TEXTURE_2D, color[n]); glTexImage2D(GL_TEXTURE_2D, 0, GLint(f), w, h, 0, fmt, type, nullptr);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GLint(filter)); glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GLint(filter)); glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE); glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE);
    glFramebufferTexture2D(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0 + n, GL_TEXTURE_2D, color[n], 0); bufs[n] = GL_COLOR_ATTACHMENT0 + n; n++;
  }
  if (dt) {
    glGenTextures(1, &depth); glBindTexture(GL_TEXTURE_2D, depth); glTexImage2D(GL_TEXTURE_2D, 0, GL_DEPTH_COMPONENT32F, w, h, 0, GL_DEPTH_COMPONENT, GL_FLOAT, nullptr);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_NEAREST); glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_NEAREST); glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE); glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE);
    glFramebufferTexture2D(GL_FRAMEBUFFER, GL_DEPTH_ATTACHMENT, GL_TEXTURE_2D, depth, 0);
  }
  if (n) glDrawBuffers(n, bufs); else { GLenum none = GL_NONE; glDrawBuffers(1, &none); glReadBuffer(GL_NONE); }
  bool ok = glCheckFramebufferStatus(GL_FRAMEBUFFER) == GL_FRAMEBUFFER_COMPLETE; if (!ok) logf("render target %dx%d is not usable", w, h);
  return ok;
}
void Target::destroy() { if (fbo) glDeleteFramebuffers(1, &fbo); for (GLuint& c : color) if (c) { glDeleteTextures(1, &c); c = 0; } if (depth) glDeleteTextures(1, &depth); fbo = depth = 0; n = 0; }

void drawFullscreen() { static GLuint vao = 0; if (!vao) glGenVertexArrays(1, &vao); glBindVertexArray(vao); glDrawArrays(GL_TRIANGLES, 0, 3); }
bool glCheck(const char* where) { GLenum e = glGetError(); if (!e) return true; logf("OpenGL error 0x%04x at %s", e, where); while (glGetError()) {} return false; }
bool savePng(const char* path, int w, int h, const u8* rgba, bool flip) { stbi_flip_vertically_on_write(flip); bool ok = stbi_write_png(path, w, h, 4, rgba, w * 4) != 0; stbi_flip_vertically_on_write(0); return ok; }
