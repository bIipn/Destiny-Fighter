#include "gfx/ui.h"
#include <string>
#include <unordered_map>
#include <vector>
#include "asset/formats.h"
#include "gfx/gpu.h"
#include "stb/stb_truetype.h"

namespace ui {
namespace {
constexpr float BAKE = 48; constexpr int PAD = 7, ATLAS = 1024;
struct Glyph { float u0, v0, u1, v1, x, y, w, h, adv; int index; };
struct Face { std::vector<u8> data; stbtt_fontinfo info; float scale = 1; std::unordered_map<int, Glyph> g; };
struct Vert { float x, y, u, v; float c[4]; float s[4]; };
Face gFace[3]; Shader gShader; GLuint gAtlas, gVao, gVbo; std::vector<Vert> gV; struct Cut { size_t at; GLuint pic; }; std::vector<Cut> gCuts; std::unordered_map<std::string, GLuint> gPics;      // gCuts: from this corner on, pictures come from another file
 int gW, gH; float gScale = 1, gOx = 0, gOy = 0;

int decode(const char*& s) { u8 c = u8(*s++); if (c < 0x80) return c; int n = c >= 0xF0 ? 3 : c >= 0xE0 ? 2 : 1, v = c & (0x3F >> n); while (n-- && (u8(*s) & 0xC0) == 0x80) v = v << 6 | (u8(*s++) & 0x3F); return v; }
void quad(float x0, float y0, float x1, float y1, float u0, float v0, float u1, float v1, vec4 c, vec4 s) {
  Vert a{x0, y0, u0, v0, {c.x, c.y, c.z, c.w}, {s.x, s.y, s.z, s.w}}, b = a, d = a, e = a; b.x = x1; b.u = u1; d.y = y1; d.v = v1; e.x = x1; e.u = u1; e.y = y1; e.v = v1; for (auto& q : {a, b, e, a, e, d}) gV.push_back(q);
}
vec4 lin(vec4 c) { return c; }
}

bool init() {
  const char* files[3] = {"BarlowCondensed-ExtraBold.ttf", "BarlowCondensed-SemiBold.ttf", "Barlow-Medium.ttf"}; std::vector<u8> px(size_t(ATLAS) * ATLAS, 0); int cx = 1, cy = 1, row = 0; bool full = false; std::vector<int> cps; for (int i = 32; i < 127; i++) cps.push_back(i); for (int c : {0xA0, 0xB7, 0xD7, 0xC1, 0xC9, 0xCD, 0xD1, 0xD3, 0xDA, 0xE1, 0xE9, 0xED, 0xF1, 0xF3, 0xFA, 0x2013, 0x2014, 0x2018, 0x2019, 0x201C, 0x201D, 0x2022, 0x2026}) cps.push_back(c);
  for (int f = 0; f < 3; f++) {
    Face& F = gFace[f]; if (!readFile((std::string(plat::assetRoot()) + "fonts/" + files[f]).c_str(), F.data) || !stbtt_InitFont(&F.info, F.data.data(), stbtt_GetFontOffsetForIndex(F.data.data(), 0))) { logf("font missing: %s", files[f]); return false; }
    F.scale = stbtt_ScaleForPixelHeight(&F.info, BAKE);
    for (int cp : cps) {
      Glyph g{}; g.index = stbtt_FindGlyphIndex(&F.info, cp); int adv, lsb; stbtt_GetGlyphHMetrics(&F.info, g.index, &adv, &lsb); g.adv = adv * F.scale / BAKE; int w = 0, h = 0, xo = 0, yo = 0; u8* sdf = stbtt_GetGlyphSDF(&F.info, F.scale, g.index, PAD, 128, 128.0f / PAD, &w, &h, &xo, &yo);
      if (sdf) { if (cx + w + 1 > ATLAS) { cx = 1; cy += row + 1; row = 0; } if (cy + h + 1 > ATLAS) full = true; else { for (int y = 0; y < h; y++) memcpy(&px[size_t(cy + y) * ATLAS + cx], sdf + y * w, size_t(w)); g.u0 = float(cx) / ATLAS; g.v0 = float(cy) / ATLAS; g.u1 = float(cx + w) / ATLAS; g.v1 = float(cy + h) / ATLAS; g.x = xo / BAKE; g.y = yo / BAKE; g.w = w / BAKE; g.h = h / BAKE; cx += w + 1; row = h > row ? h : row; } stbtt_FreeSDF(sdf, nullptr); }
      F.g[cp] = g;
    }
  }
  if (full) logf("the letter sheet is too small");
  glGenTextures(1, &gAtlas); glBindTexture(GL_TEXTURE_2D, gAtlas); glPixelStorei(GL_UNPACK_ALIGNMENT, 1); glTexImage2D(GL_TEXTURE_2D, 0, GL_R8, ATLAS, ATLAS, 0, GL_RED, GL_UNSIGNED_BYTE, px.data()); glPixelStorei(GL_UNPACK_ALIGNMENT, 4); for (GLenum p : {GL_TEXTURE_MIN_FILTER, GL_TEXTURE_MAG_FILTER}) glTexParameteri(GL_TEXTURE_2D, p, GL_LINEAR); for (GLenum p : {GL_TEXTURE_WRAP_S, GL_TEXTURE_WRAP_T}) glTexParameteri(GL_TEXTURE_2D, p, GL_CLAMP_TO_EDGE);
  glGenVertexArrays(1, &gVao); glGenBuffers(1, &gVbo); glBindVertexArray(gVao); glBindBuffer(GL_ARRAY_BUFFER, gVbo); const int st = sizeof(Vert); const int n[4] = {2, 2, 4, 4}; size_t off = 0; for (int i = 0; i < 4; i++) { glEnableVertexAttribArray(GLuint(i)); glVertexAttribPointer(GLuint(i), n[i], GL_FLOAT, GL_FALSE, st, (void*)off); off += size_t(n[i]) * 4; } glBindVertexArray(0);
  return gShader.load("ui");
}

void begin(int w, int h) { gW = w; gH = h; gV.clear(); gCuts.clear(); float a = float(w) / h; gScale = a >= W / H ? h / H : w / W; gOx = (w - W * gScale) * 0.5f; gOy = (h - H * gScale) * 0.5f; }
float left() { return -gOx / gScale; }
float right() { return W + gOx / gScale; }
void end(GLuint target) {
  if (gV.empty()) return;
  glBindFramebuffer(GL_FRAMEBUFFER, target); glViewport(0, 0, gW, gH); glDisable(GL_DEPTH_TEST); glDisable(GL_CULL_FACE); glEnable(GL_BLEND); glBlendEquation(GL_FUNC_ADD); glBlendFuncSeparate(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA, GL_ONE, GL_ONE_MINUS_SRC_ALPHA); gShader.use(); gShader.tex("uFont", 0, gAtlas);
  gShader.v4("uView", {2 * gScale / gW, -2 * gScale / gH, 2 * gOx / gW - 1, 1 - 2 * gOy / gH}); glBindVertexArray(gVao); glBindBuffer(GL_ARRAY_BUFFER, gVbo); glBufferData(GL_ARRAY_BUFFER, GLsizeiptr(gV.size() * sizeof(Vert)), gV.data(), GL_STREAM_DRAW); for (size_t i = 0; i <= gCuts.size(); i++) { const size_t from = i ? gCuts[i - 1].at : 0, to = i < gCuts.size() ? gCuts[i].at : gV.size(); if (i) gShader.tex("uPic", 1, gCuts[i - 1].pic); if (to > from) glDrawArrays(GL_TRIANGLES, GLint(from), GLsizei(to - from)); } glDisable(GL_BLEND); gV.clear();
}

float width(Font f, float size, const char* s, float track) { Face& F = gFace[f]; float x = 0; int prev = -1; while (*s) { auto it = F.g.find(decode(s)); if (it == F.g.end()) continue; if (prev >= 0) x += stbtt_GetGlyphKernAdvance(&F.info, prev, it->second.index) * F.scale / BAKE * size + track; x += it->second.adv * size; prev = it->second.index; } return x; }
void text(Font f, float size, float x, float y, const char* s, vec4 c, Align al, float track, float shadow) {
  if (c.w <= 0.003f) return;
  if (al != LEFT) x -= width(f, size, s, track) * (al == CENTER ? 0.5f : 1.0f);
  Face& F = gFace[f];
  for (int pass = shadow > 0 ? 0 : 1; pass < 2; pass++) { float px = x; const char* p = s; int prev = -1; while (*p) { auto it = F.g.find(decode(p)); if (it == F.g.end()) continue; const Glyph& g = it->second; if (prev >= 0) px += stbtt_GetGlyphKernAdvance(&F.info, prev, g.index) * F.scale / BAKE * size + track; prev = g.index; if (g.w > 0) { float o = pass ? 0 : size * 0.02f + 1; quad(px + g.x * size, y + g.y * size + o, px + (g.x + g.w) * size, y + (g.y + g.h) * size + o, g.u0, g.v0, g.u1, g.v1, pass ? lin(c) : vec4{0, 0, 0, c.w * shadow}, {pass ? 0.0f : 1.0f, 0, 0, 0}); } px += g.adv * size; } }
}
float paragraph(Font f, float size, float x, float y, float mw, const char* s, vec4 c, Align al, float lead, float shadow) {
  std::vector<std::string> lines; std::string cur, word; auto push = [&] { std::string t = cur.empty() ? word : cur + " " + word; if (!cur.empty() && width(f, size, t.c_str()) > mw) { lines.push_back(cur); cur = word; } else cur = t; word.clear(); };
  for (const char* p = s;; p++) { if (*p == ' ' || *p == '\n' || !*p) { if (!word.empty()) push(); if (*p == '\n') { lines.push_back(cur); cur.clear(); } if (!*p) break; } else word += *p; } if (!cur.empty()) lines.push_back(cur);
  for (size_t i = 0; i < lines.size(); i++) text(f, size, x, y + float(i) * size * lead, lines[i].c_str(), c, al, 0, shadow);
  return float(lines.size()) * size * lead;
}
void panel(float x, float y, float w, float h, vec4 c, float r) { if (c.w > 0.002f) quad(x - 1, y - 1, x + w + 1, y + h + 1, -w / 2 - 1, -h / 2 - 1, w / 2 + 1, h / 2 + 1, c, {2, w / 2, h / 2, minf(r, minf(w, h) / 2)}); }
void outline(float x, float y, float w, float h, vec4 c, float r) { if (c.w > 0.002f) quad(x - 3, y - 3, x + w + 3, y + h + 3, -w / 2 - 3, -h / 2 - 3, w / 2 + 3, h / 2 + 3, c, {4, w / 2, h / 2, minf(r, minf(w, h) / 2)}); }
void glow(float x, float y, float w, float h, vec4 c, float s) { float m = s * 2.4f; if (c.w > 0.002f) quad(x - m, y - m, x + w + m, y + h + m, -w / 2 - m, -h / 2 - m, w / 2 + m, h / 2 + m, c, {3, w / 2, h / 2, s}); }
void ring(float x, float y, float r, float a, vec4 c) { quad(x - r, y + r, x + r, y - r, -1, -1, 1, 1, c, {8, sat(a), 0, 0}); }
void arrow(float x, float y, float s, float ang, vec4 c) {
  size_t n = gV.size(); quad(-0.55f, -0.55f, 0.55f, 0.55f, -0.55f, -0.55f, 0.55f, 0.55f, c, {7, 0, 0, 0}); float ca = cosf(ang), sa = sinf(ang); for (size_t i = n; i < gV.size(); i++) { float px = gV[i].x * s, py = gV[i].y * s; gV[i].x = x + px * ca - py * sa; gV[i].y = y - (px * sa + py * ca); }
}
float button(Btn b, PadKind k, float x, float y, float s, float a) {
  int sym = b == BTN_CROSS ? 0 : b == BTN_CIRCLE ? 1 : b == BTN_SQUARE ? 2 : b == BTN_TRIANGLE ? 3 : -1; float r = s * 0.5f; vec4 base{0.055f, 0.06f, 0.07f, 0.92f * a};
  if (k == PadKind::Keyboard) {
    const char* t = b == BTN_CROSS ? "SPACE" : b == BTN_CIRCLE ? "L" : b == BTN_SQUARE ? "J" : b == BTN_TRIANGLE ? "K" : b == BTN_R2 ? "SHIFT" : b == BTN_OPTIONS ? "ESC" : b == BTN_L1 ? "Q" : b == BTN_R1 ? "E" : "?"; float w = maxf(s, width(BOLD, s * 0.52f, t) + s * 0.5f);
    panel(x - w / 2, y - r, w, s, {0.86f, 0.85f, 0.82f, a}, s * 0.18f); panel(x - w / 2 + 2, y - r + 2, w - 4, s - 7, base, s * 0.15f); text(BOLD, s * 0.52f, x, y + s * 0.15f, t, {0.95f, 0.94f, 0.90f, a}, CENTER, 0, 0); return w;
  }
  if (sym < 0) { const char* t = b == BTN_R2 ? (k == PadKind::Xbox ? "RT" : "R2") : b == BTN_L2 ? (k == PadKind::Xbox ? "LT" : "L2") : b == BTN_R1 ? (k == PadKind::Xbox ? "RB" : "R1") : b == BTN_L1 ? (k == PadKind::Xbox ? "LB" : "L1") : b == BTN_OPTIONS ? (k == PadKind::Xbox ? "MENU" : "OPTIONS") : "?"; float w = maxf(s * 1.25f, width(BOLD, s * 0.5f, t) + s * 0.55f); panel(x - w / 2, y - r, w, s, base, s * 0.28f); outline(x - w / 2, y - r, w, s, {1, 1, 1, 0.28f * a}, s * 0.28f); text(BOLD, s * 0.5f, x, y + s * 0.17f, t, {0.96f, 0.96f, 0.96f, a}, CENTER, 0, 0); return w; }
  quad(x - r - 1, y + r + 1, x + r + 1, y - r - 1, -1 - 1 / r, -1 - 1 / r, 1 + 1 / r, 1 + 1 / r, base, {6, 0, 0, 0});
  if (k == PadKind::Xbox || k == PadKind::Other) { const char* t[4] = {"A", "B", "X", "Y"}; const vec4 col[4] = {{0.45f, 0.80f, 0.32f, a}, {0.92f, 0.32f, 0.26f, a}, {0.28f, 0.58f, 0.95f, a}, {0.98f, 0.78f, 0.22f, a}}; text(HEAD, s * 0.66f, x, y + s * 0.225f, t[sym], col[sym], CENTER, 0, 0); return s; }
  const vec4 col[4] = {{0.56f, 0.70f, 0.95f, a}, {0.96f, 0.45f, 0.42f, a}, {0.93f, 0.60f, 0.80f, a}, {0.42f, 0.84f, 0.72f, a}}; float q = r * 1.02f; quad(x - q, y + q, x + q, y - q, -0.80f, -0.80f, 0.80f, 0.80f, col[sym], {5, float(sym), 0, 0}); return s;
}
float stick(PadKind k, float x, float y, float s, vec2 d, float a) {
  float r = s * 0.5f, l = length(d); vec2 n = l > 0.01f ? d * (1 / l) : vec2{};
  if (k == PadKind::Keyboard) { const char* t[4] = {"W", "A", "S", "D"}; const vec2 at[4] = {{0, 1}, {-1, 0}, {0, 0}, {1, 0}}, dir[4] = {{0, 1}, {-1, 0}, {0, -1}, {1, 0}}; float c = s * 0.46f; for (int i = 0; i < 4; i++) { bool on = l > 0.01f && dot(n, dir[i]) > 0.38f; float kx = x + at[i].x * c * 1.08f, ky = y + c * 0.54f - at[i].y * c * 1.08f; panel(kx - c / 2, ky - c / 2, c, c, on ? vec4{0.98f, 0.80f, 0.42f, a} : vec4{0.06f, 0.065f, 0.075f, 0.9f * a}, c * 0.18f); outline(kx - c / 2, ky - c / 2, c, c, {1, 1, 1, 0.25f * a}, c * 0.18f); text(BOLD, c * 0.62f, kx, ky + c * 0.21f, t[i], on ? vec4{0.08f, 0.06f, 0.03f, a} : vec4{0.92f, 0.92f, 0.92f, a}, CENTER, 0, 0); } return s * 1.6f; }
  quad(x - r, y + r, x + r, y - r, -1, -1, 1, 1, {0.05f, 0.055f, 0.065f, 0.80f * a}, {6, 0, 0, 0}); float q = r * 0.60f, kx = x + n.x * r * 0.34f, ky = y - n.y * r * 0.34f; quad(kx - q, ky + q, kx + q, ky - q, -1, -1, 1, 1, {0.22f, 0.23f, 0.25f, a}, {6, 0, 0, 0}); text(BOLD, s * 0.30f, kx, ky + s * 0.10f, "L", {0.9f, 0.9f, 0.9f, a}, CENTER, 0, 0);
  if (l > 0.01f) arrow(x + n.x * r * 1.42f, y - n.y * r * 1.42f, s * 0.44f, atan2f(n.y, n.x), {0.98f, 0.80f, 0.42f, a}); return s;
}
void fade(vec4 c) { if (c.w > 0.002f) panel(left() - 4, -gOy / gScale - 4, right() - left() + 8, H + 2 * gOy / gScale + 8, c, 0); }
GLuint image(const char* path) { auto it = gPics.find(path); if (it != gPics.end()) return it->second; const std::string p = std::string(plat::assetRoot()) + path; FILE* f = fopen(p.c_str(), "rb"); if (f) fclose(f); return gPics[path] = f ? loadTexture(p.c_str(), TEX_CLAMP) : 0; }
void forget(const char* path) { auto it = gPics.find(path); if (it == gPics.end()) return; if (it->second) glDeleteTextures(1, &it->second); gPics.erase(it); }
void picture(GLuint pic, float x, float y, float w, float h, vec4 tint, float r, bool mirrored) {
  if (!pic || tint.w <= 0.002f) return; if (gCuts.empty() || gCuts.back().pic != pic) gCuts.push_back({gV.size(), pic}); quad(x, y, x + w, y + h, mirrored ? 1.0f : 0.0f, 0, mirrored ? 0.0f : 1.0f, 1, tint, {9, w / 2, h / 2, minf(r, minf(w, h) / 2)});
}
}  // namespace ui
