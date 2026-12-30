#include "gfx/lite_parts.h"
#include "platform/platform.h"

namespace gfx::lite {
namespace {
void fit(Image& im, int w, int h) {                             // halve while that is possible, then the nearest size
  while (im.w >= w * 2 && im.h >= h * 2) halve(im);
  if (im.w == w && im.h == h) return;
  Image o; o.w = w; o.h = h; o.px.resize(size_t(w) * size_t(h) * 4);
  for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) {
    float fx = (float(x) + 0.5f) * float(im.w) / float(w) - 0.5f, fy = (float(y) + 0.5f) * float(im.h) / float(h) - 0.5f; int x0 = int(floorf(fx)), y0 = int(floorf(fy)); float u = fx - float(x0), v = fy - float(y0);
    auto at = [&](int a, int b) { return &im.px[(size_t((b + im.h) % im.h) * size_t(im.w) + size_t((a + im.w) % im.w)) * 4]; }; const u8 *a = at(x0, y0), *b = at(x0 + 1, y0), *c = at(x0, y0 + 1), *d = at(x0 + 1, y0 + 1);
    for (int k = 0; k < 4; k++) o.px[(size_t(y) * size_t(w) + size_t(x)) * 4 + size_t(k)] = u8(lerpf(lerpf(a[k], b[k], u), lerpf(c[k], d[k], u), v) + 0.5f);
  }
  im = std::move(o);
}
Image plain(int w, int h, u8 r, u8 g, u8 b, u8 a) { Image im; im.w = w; im.h = h; im.px.resize(size_t(w) * size_t(h) * 4); for (size_t i = 0; i < im.px.size(); i += 4) { im.px[i] = r; im.px[i + 1] = g; im.px[i + 2] = b; im.px[i + 3] = a; } return im; }
bool read(const std::string& path, Image& im, int w, int h) { if (path.empty()) return false; if (!loadImage((std::string(plat::assetRoot()) + path).c_str(), im)) { logf("picture missing: %s", path.c_str()); return false; } fit(im, w, h); return true; }
u8 byte(float x) { return u8(clampf(x, 0, 255) + 0.5f); }
}  // namespace

MaterialDef findMaterial(const Defs& defs, const std::string& name) {
  auto it = defs.find(name); if (it != defs.end()) return it->second;
  logf("no material called %s", name.c_str()); MaterialDef d; d.name = name; d.tint = {0.45f, 0.42f, 0.40f}; d.metal = 0; d.rough = 0.8f; return d;
}

Pictures readPictures(const MaterialDef& d, Use use, int size, int rs) {
  Pictures p; Image nrm, orm, small; bool cut = d.flags & MAT_ALPHA, head = d.name.find("head") != std::string::npos;
  if (!read(d.albedo, p.color, size, size)) p.color = plain(size, size, 255, 255, 255, 255);
  if (!read(d.normal, nrm, rs, rs)) nrm = plain(rs, rs, 128, 128, 255, 255);
  if (!read(d.orm, orm, size, size)) { u8 b = use == USE_PERSON ? (head ? 255 : 0) : 255; orm = plain(size, size, 255, 255, b, 255); }
  small = orm; fit(small, rs, rs); p.relief = std::move(nrm);
  for (size_t i = 0; i < p.color.px.size(); i += 4) {
    u8* c = &p.color.px[i]; const u8* o = &orm.px[i];
    if (!cut) c[3] = use == USE_PERSON ? o[2] : 255;
    if (use == USE_WORLD) { float k = sqrtf(0.45f + 0.55f * float(o[0]) / 255.0f); for (int j = 0; j < 3; j++) c[j] = byte(float(c[j]) * k); }                       // its own creases, painted in
  }
  for (size_t i = 0; i < p.relief.px.size(); i += 4) { u8* c = &p.relief.px[i]; const u8* o = &small.px[i]; c[2] = byte(float(o[1]) * d.rough); c[3] = use == USE_WORLD ? byte(float(o[2]) * d.metal) : o[0]; }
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

int Stack::add(Image&& im) { fit(im, size, size); waiting.push_back(std::move(im)); return used + int(waiting.size()) - 1; }
void Stack::finish() {
  if (waiting.empty()) return;
  int need = used + int(waiting.size()); GLenum form = color ? GL_SRGB8_ALPHA8 : GL_RGBA8;
  if (need > room) {                                            // make a taller stack and carry over what was in the old one
    GLuint t; glGenTextures(1, &t); glBindTexture(GL_TEXTURE_2D_ARRAY, t); int levels = 0; for (int s = size; s; s >>= 1) { glTexImage3D(GL_TEXTURE_2D_ARRAY, levels++, GLint(form), s, s, need, 0, GL_RGBA, GL_UNSIGNED_BYTE, nullptr); }
    glTexParameteri(GL_TEXTURE_2D_ARRAY, GL_TEXTURE_WRAP_S, GL_REPEAT); glTexParameteri(GL_TEXTURE_2D_ARRAY, GL_TEXTURE_WRAP_T, GL_REPEAT); glTexParameteri(GL_TEXTURE_2D_ARRAY, GL_TEXTURE_MAG_FILTER, GL_LINEAR); glTexParameteri(GL_TEXTURE_2D_ARRAY, GL_TEXTURE_MIN_FILTER, GL_LINEAR_MIPMAP_LINEAR); if (maxAnisotropy() > 1) glTexParameterf(GL_TEXTURE_2D_ARRAY, 0x84FE, minf(2, maxAnisotropy()));
    if (id) { GLuint fb[2]; glGenFramebuffers(2, fb); for (int l = 0; l < used; l++) { glBindFramebuffer(GL_READ_FRAMEBUFFER, fb[0]); glFramebufferTextureLayer(GL_READ_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, id, 0, l); glBindFramebuffer(GL_DRAW_FRAMEBUFFER, fb[1]); glFramebufferTextureLayer(GL_DRAW_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, t, 0, l); glBlitFramebuffer(0, 0, size, size, 0, 0, size, size, GL_COLOR_BUFFER_BIT, GL_NEAREST); } glDeleteFramebuffers(2, fb); glDeleteTextures(1, &id); }
    id = t; room = need;
  }
  glBindTexture(GL_TEXTURE_2D_ARRAY, id); glPixelStorei(GL_UNPACK_ALIGNMENT, 1); for (auto& im : waiting) glTexSubImage3D(GL_TEXTURE_2D_ARRAY, 0, 0, 0, used++, size, size, 1, GL_RGBA, GL_UNSIGNED_BYTE, im.px.data());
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
