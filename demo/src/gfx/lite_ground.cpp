#include <algorithm>
#include <cstring>
#include "gfx/lite_parts.h"
#include "platform/platform.h"

namespace gfx::lite {
namespace {
// How much of every lamp reaches every spot of the lot, seen from above: one lamp per channel, four to a layer. gStill: past the trucks and everything else that never moves. gNow: past the crowd as well, two lamps worked out again each picture.
constexpr float FULL = 1.3f;                                    // the brightest the middle of a beam gets
Shader sStill, sCrowd, sClose, sDown, sPutStill, sPutNow; GLuint gStill = 0, gNow = 0, gMapFbo = 0, gThrough = 0, gThroughFbo = 0, gThroughDepth = 0, gLoss = 0, gLossFbo = 0, gLossDepth = 0, gWhoBuf = 0;
std::vector<int> gSlots; u64 gBaked[MAX_LAYERS] = {}; int gTurn = 0; bool gFresh[MAX_LAYERS * 2] = {};
struct CloseVertex { float pos[3]; u8 joints[4], weights[4], who[4]; }; struct CloseMesh { GLuint vao = 0; int count = 0; }; std::unordered_map<std::string, CloseMesh> gCloseMeshes;
vec4 gLossAt, gFeet[2]; bool gLossOn = false;

GLuint renderbuffer(int w, int h, GLenum format) { GLuint r; glGenRenderbuffers(1, &r); glBindRenderbuffer(GL_RENDERBUFFER, r); glRenderbufferStorage(GL_RENDERBUFFER, format, w, h); return r; }
GLuint layers() { GLuint t; glGenTextures(1, &t); glBindTexture(GL_TEXTURE_2D_ARRAY, t); glTexImage3D(GL_TEXTURE_2D_ARRAY, 0, GL_RGBA8, MASK, MASK, MAX_LAYERS, 0, GL_RGBA, GL_UNSIGNED_BYTE, nullptr); for (GLenum p : {GL_TEXTURE_MIN_FILTER, GL_TEXTURE_MAG_FILTER}) glTexParameteri(GL_TEXTURE_2D_ARRAY, p, GL_LINEAR); for (GLenum p : {GL_TEXTURE_WRAP_S, GL_TEXTURE_WRAP_T}) glTexParameteri(GL_TEXTURE_2D_ARRAY, p, GL_CLAMP_TO_EDGE); return t; }
GLuint flatPicture(int n, bool mips) { GLuint t; glGenTextures(1, &t); glBindTexture(GL_TEXTURE_2D, t); glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA8, n, n, 0, GL_RGBA, GL_UNSIGNED_BYTE, nullptr); if (mips) glGenerateMipmap(GL_TEXTURE_2D); glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, mips ? GL_LINEAR_MIPMAP_LINEAR : GL_LINEAR); glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR); for (GLenum p : {GL_TEXTURE_WRAP_S, GL_TEXTURE_WRAP_T}) glTexParameteri(GL_TEXTURE_2D, p, GL_CLAMP_TO_EDGE); return t; }
GLuint framebuffer(GLuint t, GLuint depth, bool& ok) { GLuint f; glGenFramebuffers(1, &f); glBindFramebuffer(GL_FRAMEBUFFER, f); if (t) glFramebufferTexture2D(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_2D, t, 0); if (depth) glFramebufferRenderbuffer(GL_FRAMEBUFFER, GL_DEPTH_ATTACHMENT, GL_RENDERBUFFER, depth); if (t && glCheckFramebufferStatus(GL_FRAMEBUFFER) != GL_FRAMEBUFFER_COMPLETE) { logf("a lamp map is not usable"); ok = false; } return f; }

const Lamp& lampAt(int slot) { static const Lamp none; return slot >= 0 && size_t(slot) < gSlots.size() ? gLamps[size_t(gSlots[size_t(slot)])] : none; }
void bulbs(Shader& s, const int* slot, int n) { vec4 a[8], b[8], c[8]; for (int i = 0; i < n; i++) { const Lamp& l = lampAt(slot[i]); a[i] = V4(l.pos, l.half); b[i] = V4(l.right, l.width); c[i] = V4(l.dir, 0); } s.v4a("uBulb", a, n); s.v4a("uBulbR", b, n); s.v4a("uBulbF", c, n); }
constexpr float STEP16 = 2.0f / 65535.0f;                       // one step of a 16-bit depth buffer: each lamp's shadow gets its own exact depth, nearer than the one before, so that no spot is counted twice

void bake(int layer, bool rough) {                              // the four lamps of one layer, past everything that never moves
  int slot[4] = {layer * 4, layer * 4 + 1, layer * 4 + 2, layer * 4 + 3}, spots = rough ? 2 : 12; const Still& st = stillShadows();
  glBindFramebuffer(GL_FRAMEBUFFER, gThroughFbo); glViewport(0, 0, MASK, MASK); glClearColor(1, 1, 1, 1); glDepthMask(GL_TRUE); glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT);
  glEnable(GL_DEPTH_TEST); glDepthFunc(GL_LESS); glDisable(GL_CULL_FACE); glEnable(GL_BLEND); glBlendEquation(GL_FUNC_REVERSE_SUBTRACT); glBlendFunc(GL_ONE, GL_ONE);
  sStill.use(); bulbs(sStill, slot, 4); float own[4]; for (int i = 0; i < 4; i++) own[i] = size_t(slot[i]) < gSlots.size() ? float(gSlots[size_t(slot[i])]) : -9.0f; glUniform1fv(sStill.loc("uOwner"), 4, own); sStill.i("uSpots", spots); sStill.f("uStep", 1.0f / float(spots) + 0.002f); sStill.v4("uArea", {0, 0, 1 / LOT, 600 * STEP16});
  if (st.count) { glBindVertexArray(st.vao); glDrawArraysInstanced(GL_TRIANGLES, 0, st.count, 4 * spots); drawn(st.count / 3 * 4 * spots); }
  glBlendEquation(GL_FUNC_ADD); glDisable(GL_BLEND); glDisable(GL_DEPTH_TEST); glBindFramebuffer(GL_FRAMEBUFFER, gMapFbo); glFramebufferTextureLayer(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, gStill, 0, layer); sPutStill.use(); bulbs(sPutStill, slot, 4); sPutStill.tex("uThrough", 0, gThrough); drawFullscreen(); drawn(1);
}
void crowd(int half) {                                          // two lamps, past the crowd as it stands now
  int layer = half / 2, slot[2] = {half * 2, half * 2 + 1}; if (size_t(slot[0]) >= gSlots.size()) return;
  glBindFramebuffer(GL_FRAMEBUFFER, gThroughFbo); glViewport(0, 0, MASK, MASK); glClearColor(1, 1, 1, 1); glClear(GL_COLOR_BUFFER_BIT); glDisable(GL_DEPTH_TEST); glDisable(GL_CULL_FACE); glEnable(GL_BLEND); glBlendEquation(GL_FUNC_ADD); glBlendFunc(GL_ZERO, GL_ONE_MINUS_SRC_COLOR);
  sCrowd.use(); bulbs(sCrowd, slot, 2); sCrowd.tex("uPeople", 0, gPeople); sCrowd.v4("uArea", {0, 0, 1 / LOT, 0});
  std::unordered_map<int, std::vector<vec4>> by; for (auto& s : gCast) { if (gBodies[s.model].fighter || length(flat(s.middle)) > 17) continue; for (int k = 0; k < 2; k++) { const Lamp& l = lampAt(slot[k]); if (reach(l, s.middle) > 0.003f || reach(l, {s.middle.x, 0.3f, s.middle.z}) > 0.003f) for (float side : {-1.0f, 1.0f}) by[s.model].push_back({float(s.row), float(k), side, 0}); } }
  for (auto& [m, who] : by) { const Body& b = gBodies[m]; if (!b.shadow.count) continue; sCrowd.v3("uPosK", b.posK); sCrowd.v3("uPosB", b.posB); glBindVertexArray(b.shadow.vao); glBindBuffer(GL_ARRAY_BUFFER, gWhoBuf); glBufferData(GL_ARRAY_BUFFER, GLsizeiptr(who.size() * 16), who.data(), GL_STREAM_DRAW); instanceAttribs(gWhoBuf, 1, 16); glDrawElementsInstanced(GL_TRIANGLES, b.shadow.count, GL_UNSIGNED_SHORT, nullptr, GLsizei(who.size())); drawn(b.shadow.count / 3 * int(who.size())); }
  glDisable(GL_BLEND); glBindFramebuffer(GL_FRAMEBUFFER, gMapFbo); glFramebufferTextureLayer(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, gNow, 0, layer); bool second = half & 1; glColorMask(!second, !second, second, second); sPutNow.use(); int pair[4] = {slot[0], slot[1], slot[0], slot[1]}; bulbs(sPutNow, pair, 4); sPutNow.tex("uThrough", 0, gThrough); sPutNow.tex("uStill", 1, gStill, GL_TEXTURE_2D_ARRAY); sPutNow.f("uLayer", float(layer)); drawFullscreen(); drawn(1); glColorMask(GL_TRUE, GL_TRUE, GL_TRUE, GL_TRUE);
}
const CloseMesh& closeMesh(const std::vector<const Someone*>& who) {      // the shadow bodies of everyone close by, as one mesh
  std::string key; for (auto* s : who) key += std::to_string(s->model) + ","; auto it = gCloseMeshes.find(key); if (it != gCloseMeshes.end()) return it->second;
  std::vector<CloseVertex> v; for (size_t w = 0; w < who.size(); w++) for (auto& c : gBodies[who[w]->model].coarse) { CloseVertex q{}; memcpy(q.pos, c.pos, 12); memcpy(q.joints, c.joints, 4); memcpy(q.weights, c.weights, 4); q.who[0] = u8(w); q.who[1] = u8(255 - c.color[3]); v.push_back(q); }
  CloseMesh m; m.count = int(v.size()); GLuint b; glGenVertexArrays(1, &m.vao); glGenBuffers(1, &b); glBindVertexArray(m.vao); glBindBuffer(GL_ARRAY_BUFFER, b); glBufferData(GL_ARRAY_BUFFER, GLsizeiptr(v.size() * sizeof(CloseVertex)), v.data(), GL_STATIC_DRAW); const int st = sizeof(CloseVertex);
  glEnableVertexAttribArray(0); glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, st, nullptr); glEnableVertexAttribArray(4); glVertexAttribIPointer(4, 4, GL_UNSIGNED_BYTE, st, (void*)offsetof(CloseVertex, joints)); glEnableVertexAttribArray(5); glVertexAttribPointer(5, 4, GL_UNSIGNED_BYTE, GL_TRUE, st, (void*)offsetof(CloseVertex, weights)); glEnableVertexAttribArray(6); glVertexAttribIPointer(6, 4, GL_UNSIGNED_BYTE, st, (void*)offsetof(CloseVertex, who)); glBindVertexArray(0);
  return gCloseMeshes[key] = m;
}
}  // namespace

bool groundInit() {
  bool ok = sStill.load("lite_shadow", "#define STILL") && sCrowd.load("lite_shadow", "#define CROWD") && sClose.load("lite_shadow", "#define CLOSE") && sDown.load("lite_shadow", "#define DOWN") && sPutStill.load("lite_mask", "#define STILL", "screen") && sPutNow.load("lite_mask", "", "screen"); if (!ok) return false;
  gStill = layers(); gNow = layers(); gThrough = flatPicture(MASK, false); gThroughDepth = renderbuffer(MASK, MASK, GL_DEPTH_COMPONENT16); gThroughFbo = framebuffer(gThrough, gThroughDepth, ok); gLoss = flatPicture(LOSS, true); gLossDepth = renderbuffer(LOSS, LOSS, GL_DEPTH_COMPONENT16); gLossFbo = framebuffer(gLoss, gLossDepth, ok); gMapFbo = framebuffer(0, 0, ok); glGenBuffers(1, &gWhoBuf); return ok;
}

void lampMaps() {
  gSlots.clear(); for (size_t i = 0; i < gLamps.size() && gSlots.size() < MAX_LAYERS * 4; i++) if (gLamps[i].shadow) gSlots.push_back(int(i));
  int nl = int(gSlots.size() + 3) / 4; gTurn++;
  for (int k = 0; k < nl; k++) {
    u64 h = u64(stillShadows().version) * 31 + 7; for (int i = 0; i < 4; i++) { const Lamp& l = lampAt(k * 4 + i); for (float x : {l.pos.x, l.pos.y, l.pos.z, l.dir.x, l.dir.y, l.dir.z, l.width}) { u32 b; memcpy(&b, &x, 4); h = h * 1099511628211ull ^ b; } }
    if (h != gBaked[k]) { static u64 last[MAX_LAYERS]; bool moving = last[k] == u64(gTurn - 1); last[k] = u64(gTurn); bake(k, moving); gBaked[k] = h; gFresh[k * 2] = gFresh[k * 2 + 1] = false; }
  }
  int done = 0; for (int h = 0; h < nl * 2; h++) if (!gFresh[h]) { crowd(h); gFresh[h] = true; done++; }
  if (!done && nl) { int lit[MAX_LAYERS * 2], n = 0; for (int h = 0; h < nl * 2; h++) if (lampAt(h * 2).power + lampAt(h * 2 + 1).power > 0) lit[n++] = h; if (n) crowd(lit[gTurn % n]); }
}

void closeShadows() {
  std::vector<const Someone*> who; for (auto& s : gCast) if (s.close && who.size() < 4 && (gBodies[s.model].fighter || (s.visible && s.dist < 8))) who.push_back(&s); gLossOn = !who.empty(); if (!gLossOn) return;
  std::sort(who.begin(), who.end(), [](auto* a, auto* b) { return a->model < b->model; }); vec3 mid; int n = 0; bool fight = false; for (auto* s : who) fight |= gBodies[s->model].fighter; for (auto* s : who) if (!fight || gBodies[s->model].fighter) { mid += s->middle; n++; } mid = mid * (1.0f / float(n)); float cell = LOSS_SIZE / LOSS * 8; mid = {roundf(mid.x / cell) * cell, 0, roundf(mid.z / cell) * cell};
  int f = 0; for (auto& c : gFeet) c = {999, 999, 999, 999}; for (auto* s : who) if (f < 2 && (!fight || gBodies[s->model].fighter)) { const xform* b = s->bones; gFeet[f++] = {b[B_L_FOOT].p.x, b[B_L_FOOT].p.z, b[B_R_FOOT].p.x, b[B_R_FOOT].p.z}; }
  std::vector<std::pair<float, int>> best; float all = 0; for (size_t i = 0; i < gSlots.size(); i++) { const Lamp& l = lampAt(int(i)); vec3 d = l.pos - mid; float e = reach(l, mid) * l.pos.y / maxf(length(d), 0.3f); if (e > 0) best.push_back({e, int(i)}); all += e; } std::sort(best.begin(), best.end(), [](auto& a, auto& b) { return a.first > b.first; });
  int nl = minf(8, float(best.size())); float most = maxf(all * 1.5f, 1e-3f); gLossAt = {mid.x, mid.z, LOSS_SIZE, most}; const CloseMesh& m = closeMesh(who); int row[4] = {}; for (size_t i = 0; i < who.size(); i++) row[i] = who[i]->row;
  glBindFramebuffer(GL_FRAMEBUFFER, gLossFbo); glViewport(0, 0, LOSS, LOSS); glClearColor(0, 0, 0, 0); glDepthMask(GL_TRUE); glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT); glDisable(GL_CULL_FACE); glEnable(GL_BLEND); glBindVertexArray(m.vao);
  if (nl) {
    int slot[8]; vec4 pw[8]; for (int i = 0; i < nl; i++) { slot[i] = best[size_t(i)].second; pw[i] = {lampAt(slot[i]).power * FULL, float(slot[i] / 4), float(slot[i] % 4), 1 / most}; }
    glEnable(GL_DEPTH_TEST); glDepthFunc(GL_LESS); glBlendEquation(GL_FUNC_ADD); glBlendFunc(GL_ONE, GL_ONE); glColorMask(GL_TRUE, GL_TRUE, GL_TRUE, GL_FALSE); sClose.use(); bulbs(sClose, slot, nl); sClose.v4a("uLampPw", pw, nl); sClose.tex("uPeople", 0, gPeople); sClose.tex("uMask", 1, gNow, GL_TEXTURE_2D_ARRAY); sClose.v4("uArea", {mid.x, mid.z, 2 / LOSS_SIZE, 1500 * STEP16}); sClose.f("uPixel", 1.0f / LOSS); glUniform1iv(sClose.loc("uRows"), 4, row);
    glDrawArraysInstanced(GL_TRIANGLES, 0, m.count, nl * 2); drawn(m.count / 3 * nl * 2);
  }
  glDisable(GL_DEPTH_TEST); glColorMask(GL_FALSE, GL_FALSE, GL_FALSE, GL_TRUE); glBlendEquation(GL_MAX); glBlendFunc(GL_ONE, GL_ONE); sDown.use(); sDown.tex("uPeople", 0, gPeople); sDown.v4("uArea", {mid.x, mid.z, 2 / LOSS_SIZE, 0}); glUniform1iv(sDown.loc("uRows"), 4, row); glDrawArrays(GL_TRIANGLES, 0, m.count); drawn(m.count / 3);
  glColorMask(GL_TRUE, GL_TRUE, GL_TRUE, GL_TRUE); glBlendEquation(GL_FUNC_ADD); glDisable(GL_BLEND); glActiveTexture(GL_TEXTURE0); glBindTexture(GL_TEXTURE_2D, gLoss); glGenerateMipmap(GL_TEXTURE_2D);
}

#ifdef LITE_STATS
}
#include <cstdlib>
namespace gfx::lite {
void dumpMaps() {
  const char* to = getenv("LITE_DUMP"); if (!to) return; GLuint f; glGenFramebuffers(1, &f); std::vector<u8> px(size_t(MASK) * MASK * 4), out(size_t(MASK) * MASK * 4); char n[300];
  for (int k = 0; k < 2; k++) for (int l = 0; l < 6; l++) { glBindFramebuffer(GL_FRAMEBUFFER, f); glFramebufferTextureLayer(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, k ? gNow : gStill, 0, l); glReadPixels(0, 0, MASK, MASK, GL_RGBA, GL_UNSIGNED_BYTE, px.data()); for (int c = 0; c < 4; c++) { for (size_t i = 0; i < out.size(); i += 4) { out[i] = out[i + 1] = out[i + 2] = px[i + size_t(c)]; out[i + 3] = 255; } snprintf(n, sizeof n, "%s/%s_%d_%d.png", to, k ? "now" : "still", l, c); savePng(n, MASK, MASK, out.data(), true); } }
  glBindFramebuffer(GL_FRAMEBUFFER, gLossFbo); glReadPixels(0, 0, LOSS, LOSS, GL_RGBA, GL_UNSIGNED_BYTE, px.data()); for (size_t i = 0; i < out.size(); i += 4) { out[i] = px[i]; out[i + 1] = px[i + 3]; out[i + 2] = 0; out[i + 3] = 255; } snprintf(n, sizeof n, "%s/loss.png", to); savePng(n, LOSS, LOSS, out.data(), true); glDeleteFramebuffers(1, &f);
}
#endif
void groundLight(Shader& s) {
  vec4 x[MAX_LAYERS], y[MAX_LAYERS], z[MAX_LAYERS], p[MAX_LAYERS], r[MAX_LAYERS], g[MAX_LAYERS], b[MAX_LAYERS]; float at[MAX_LAYERS]; int n = 0;
  for (int k = 0; k * 4 < int(gSlots.size()); k++) { float any = 0; for (int i = 0; i < 4; i++) { const Lamp& l = lampAt(k * 4 + i); x[n][i] = l.pos.x; y[n][i] = l.pos.y; z[n][i] = l.pos.z; p[n][i] = l.power * FULL; r[n][i] = l.color.x; g[n][i] = l.color.y; b[n][i] = l.color.z; any += l.power; } if (any <= 0) continue; at[n++] = float(k); }
  s.i("uLayers", n); if (n) { s.v4a("uLx", x, n); s.v4a("uLy", y, n); s.v4a("uLz", z, n); s.v4a("uLp", p, n); s.v4a("uLr", r, n); s.v4a("uLg", g, n); s.v4a("uLb", b, n); glUniform1fv(s.loc("uLayerAt"), n, at); }
  s.tex("uMask", 5, gNow, GL_TEXTURE_2D_ARRAY); s.tex("uLoss", 4, gLoss); s.v4("uLossAt", gLossOn ? gLossAt : vec4{9999, 9999, 1, 0}); s.v4a("uFeet", gFeet, 2);
}
}  // namespace gfx::lite
