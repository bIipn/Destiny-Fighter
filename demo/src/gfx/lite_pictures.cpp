#include "gfx/lite_parts.h"
#include <algorithm>
#include "platform/platform.h"

namespace gfx::lite {
namespace {
void fit(Image& im, int w, int h) {                             // halve while that is possible, then the nearest size
  while (im.w >= w * 2 && im.h >= h * 2) halve(im);
  if (im.w == w && im.h == h) return;
  struct Step { size_t a, b; int k; }; auto steps = [](int from, int to, size_t wide) { std::vector<Step> s(static_cast<size_t>(to)); for (int i = 0; i < to; i++) { float f = (float(i) + 0.5f) * float(from) / float(to) - 0.5f; int a = int(floorf(f)); s[size_t(i)] = {size_t((a + from) % from) * wide, size_t((a + 1) % from) * wide, int((f - float(a)) * 256 + 0.5f)}; } return s; };      // which two pixels, and how much of the second in 256ths
  const auto X = steps(im.w, w, 4), Y = steps(im.h, h, size_t(im.w) * 4); Image o; o.w = w; o.h = h; o.px.resize(size_t(w) * size_t(h) * 4); u8* to = o.px.data(); const u8* from = im.px.data();
  for (auto& y : Y) for (auto& x : X) { const u8 *a = from + y.a + x.a, *b = from + y.a + x.b, *c = from + y.b + x.a, *d = from + y.b + x.b; for (int k = 0; k < 4; k++) *to++ = u8(((a[k] * (256 - x.k) + b[k] * x.k) * (256 - y.k) + (c[k] * (256 - x.k) + d[k] * x.k) * y.k + 32768) >> 16); }
  im = std::move(o);
}
Image plain(int w, int h, u8 r, u8 g, u8 b, u8 a) { Image im; im.w = w; im.h = h; im.px.resize(size_t(w) * size_t(h) * 4); for (size_t i = 0; i < im.px.size(); i += 4) { im.px[i] = r; im.px[i + 1] = g; im.px[i + 2] = b; im.px[i + 3] = a; } return im; }
bool read(const std::string& path, Image& im, int size) { if (path.empty()) return false;
#ifdef LITE_STATS
  logf("picture %d %s", size, path.c_str());      // for tools/phone: platform/web/pack.py ships no picture larger than this
#endif
  if (!loadImage((std::string(plat::assetRoot()) + path).c_str(), im)) { logf("picture missing: %s", path.c_str()); im = Image(); return false; } return true; }
u8 byte(float x) { return u8(clampf(x, 0, 255) + 0.5f); }
}  // namespace

MaterialDef findMaterial(const Defs& defs, const std::string& name) {
  auto it = defs.find(name); if (it != defs.end()) return it->second;
  logf("no material called %s", name.c_str()); MaterialDef d; d.name = name; d.tint = {0.45f, 0.42f, 0.40f}; d.metal = 0; d.rough = 0.8f; return d;
}

Pictures readPictures(const MaterialDef& d, Use use, int size, int rs) {
  Pictures p; Image nrm, orm, small; bool cut = d.flags & MAT_ALPHA, head = d.name.find("head") != std::string::npos;
  const bool have[3] = {read(d.albedo, p.color, size), read(d.normal, nrm, rs), read(d.orm, orm, size)}; if (use == USE_PERSON) { const int most = std::max({4, p.color.w, nrm.w, orm.w}); size = std::min(size, most); rs = std::min(rs, most); }      // no memory for more than there is to see
  if (have[0]) fit(p.color, size, size); else p.color = plain(size, size, 255, 255, 255, 255);
  if (have[1]) fit(nrm, rs, rs); else nrm = plain(rs, rs, 128, 128, 255, 255);
  if (have[2]) fit(orm, size, size); else orm = plain(size, size, 255, 255, use == USE_PERSON && !head ? 0 : 255, 255);
  small = orm; fit(small, rs, rs); p.relief = std::move(nrm);
  u8 rough[256], metal[256]; float crease[256]; for (int i = 0; i < 256; i++) { rough[i] = byte(float(i) * d.rough); metal[i] = byte(float(i) * d.metal); crease[i] = sqrtf(0.45f + 0.55f * float(i) / 255.0f); }
  for (size_t i = 0; i < p.color.px.size(); i += 4) {
    u8* c = &p.color.px[i]; const u8* o = &orm.px[i];
    if (!cut) c[3] = use == USE_PERSON ? o[2] : 255;
    if (use == USE_WORLD) { float k = crease[o[0]]; for (int j = 0; j < 3; j++) c[j] = u8(float(c[j]) * k + 0.5f); }                       // its own creases, painted in
  }
  for (size_t i = 0; i < p.relief.px.size(); i += 4) { u8* c = &p.relief.px[i]; const u8* o = &small.px[i]; c[2] = rough[o[1]]; c[3] = use == USE_WORLD ? metal[o[2]] : o[0]; }
  if (use == USE_WORLD && d.bump != 1) for (size_t i = 0; i < p.relief.px.size(); i += 4) for (size_t j = 0; j < 2; j++) p.relief.px[i + j] = byte((float(p.relief.px[i + j]) - 128.0f) * d.bump + 128.0f);
  return p;
}
Pair uploadPair(const Pictures& p) { return {uploadTexture(p.color, TEX_SRGB), uploadTexture(p.relief, 0)}; }

// For the crowd: the shade in the folds and creases goes into the colour itself, so one picture is enough.
Image crowdPicture(const Pictures& p, int size) {
  Image c = p.color, r = p.relief; fit(c, size, size); fit(r, size, size);
  for (size_t i = 0; i < c.px.size(); i += 4) { float x = float(r.px[i]) / 127.5f - 1, y = float(r.px[i + 1]) / 127.5f - 1, z = sqrtf(maxf(1 - x * x - y * y, 0)), shade = float(r.px[i + 3]) / 255.0f; float k = sqrtf(maxf((0.35f + 0.65f * shade) * (1 + 0.55f * y - 0.35f * (1 - z)), 0.1f)); for (size_t j = 0; j < 3; j++) c.px[i + j] = byte(float(c.px[i + j]) * k); }
  return c;
}

int Stack::add(Image&& im) { fit(im, size, size); int at = used; if (spare.empty()) used++; else { at = spare.back(); spare.pop_back(); } waiting.push_back({at, std::move(im)}); return at; }
void Stack::drop(int layer) { for (size_t i = 0; i < waiting.size(); i++) if (waiting[i].first == layer) { waiting.erase(waiting.begin() + long(i)); break; } spare.push_back(layer); }
void Stack::finish() {
  if (waiting.empty()) return;
  const int need = used; GLenum form = color ? GL_SRGB8_ALPHA8 : GL_RGBA8;
  if (need > room) {                                            // make a taller stack and carry over what was in the old one
    GLuint t; glGenTextures(1, &t); glBindTexture(GL_TEXTURE_2D_ARRAY, t); int levels = 0; for (int s = size; s; s >>= 1) { glTexImage3D(GL_TEXTURE_2D_ARRAY, levels++, GLint(form), s, s, need, 0, GL_RGBA, GL_UNSIGNED_BYTE, nullptr); }
    glTexParameteri(GL_TEXTURE_2D_ARRAY, GL_TEXTURE_WRAP_S, GL_REPEAT); glTexParameteri(GL_TEXTURE_2D_ARRAY, GL_TEXTURE_WRAP_T, GL_REPEAT); glTexParameteri(GL_TEXTURE_2D_ARRAY, GL_TEXTURE_MAG_FILTER, GL_LINEAR); glTexParameteri(GL_TEXTURE_2D_ARRAY, GL_TEXTURE_MIN_FILTER, GL_LINEAR_MIPMAP_LINEAR); if (maxAnisotropy() > 1) glTexParameterf(GL_TEXTURE_2D_ARRAY, 0x84FE, minf(2, maxAnisotropy()));
    if (id) { GLuint fb[2]; glGenFramebuffers(2, fb); for (int l = 0; l < room; l++) { glBindFramebuffer(GL_READ_FRAMEBUFFER, fb[0]); glFramebufferTextureLayer(GL_READ_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, id, 0, l); glBindFramebuffer(GL_DRAW_FRAMEBUFFER, fb[1]); glFramebufferTextureLayer(GL_DRAW_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, t, 0, l); glBlitFramebuffer(0, 0, size, size, 0, 0, size, size, GL_COLOR_BUFFER_BIT, GL_NEAREST); } glDeleteFramebuffers(2, fb); glDeleteTextures(1, &id); }
    id = t; room = need;
  }
  glBindTexture(GL_TEXTURE_2D_ARRAY, id); glPixelStorei(GL_UNPACK_ALIGNMENT, 1); for (auto& [l, im] : waiting) glTexSubImage3D(GL_TEXTURE_2D_ARRAY, 0, 0, 0, l, size, size, 1, GL_RGBA, GL_UNSIGNED_BYTE, im.px.data());
  glGenerateMipmap(GL_TEXTURE_2D_ARRAY); waiting.clear(); waiting.shrink_to_fit();
}

// Soft noise that repeats: x and y two different clouds, z larger patches with firmer edges, w speckle.
GLuint noisePicture() {
  const int N = 256; Image im; im.w = im.h = N; im.px.resize(size_t(N) * N * 4); auto h = [](int x, int y, int p, int s) { x = (x % p + p) % p; y = (y % p + p) % p; return hash1(x * 73 + y * 1319 + p * 31 + s * 7907) * 0.5f + 0.5f; };
  auto cloud = [&](float x, float y, int first, int octaves, int s) { float sum = 0, a = 0.5f, all = 0; for (int o = 0; o < octaves; o++) { int p = first << o; float fx = x * float(p), fy = y * float(p); int X = int(floorf(fx)), Y = int(floorf(fy)); float u = smooth01(fx - float(X)), v = smooth01(fy - float(Y)); sum += a * lerpf(lerpf(h(X, Y, p, s), h(X + 1, Y, p, s), u), lerpf(h(X, Y + 1, p, s), h(X + 1, Y + 1, p, s), u), v); all += a; a *= 0.5f; } return sum / all; };
  for (int y = 0; y < N; y++) for (int x = 0; x < N; x++) { float u = float(x) / N, v = float(y) / N; u8* p = &im.px[(size_t(y) * N + size_t(x)) * 4]; p[0] = byte(cloud(u, v, 4, 5, 1) * 255); p[1] = byte(cloud(u, v, 6, 5, 2) * 255); p[2] = byte(cloud(u, v, 8, 2, 3) * 255); p[3] = byte(cloud(u, v, 64, 2, 4) * 255); }
  return uploadTexture(im, 0);
}
}  // namespace gfx::lite
