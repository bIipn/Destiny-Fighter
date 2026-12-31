#include <algorithm>
#include <cstring>
#include <string>
#include "gfx/lite_parts.h"
#include "platform/platform.h"

namespace gfx::lite {
GLuint gPeople = 0; std::vector<Someone> gCast; std::unordered_map<int, Body> gBodies;
namespace {
constexpr int ROW = 256, FACT = BONE_W;                         // pixels per person: the bones, then twelve facts, see lite_people.glsl
Shaders sNear, sNearCut, sNearHair, sFar, sFarCut, sFarHair; Shader sDepth; Stack gLarge{512}, gSmall{256}; std::vector<float> gRows;
GLuint gShadow = 0, gShadowFbo = 0; int gMapped[SHADOW_LAMPS]; float gMappedK[SHADOW_LAMPS]; mat4 gSee[SHADOW_LAMPS], gSeeUv[SHADOW_LAMPS]; vec3 gGroup; float gGroupR = 0;      // the three lamps with real shadows, how much each shadow counts, and the ball around the people in them

struct Post { float x, z, top; bool close; };                   // a person as something that stands in the light: upright, 20 cm to each side
std::vector<Post> gPosts; std::unordered_map<int, std::vector<float>> gSeen; int gTurn = 0;                                                             // gSeen: for people in the crowd, how much of each lamp gets past the others; a few are worked out again each picture

// How much of one lamp (its two bulbs) gets past everybody else, at three heights above the same spot.
void past(const Lamp& l, vec3 at, const float* y, int n, size_t self, bool close, float* out) {
  for (int i = 0; i < n; i++) out[i] = 0;
  for (float side : {-1.0f, 1.0f}) {
    vec3 b = l.pos + l.right * (l.half * side); float dx = at.x - b.x, dz = at.z - b.z, len2 = dx * dx + dz * dz; float v[3] = {1, 1, 1}; if (len2 < 0.01f) len2 = 0.01f; float inv = 1 / sqrtf(len2);
    for (size_t k = 0; k < gPosts.size(); k++) {
      const Post& p = gPosts[k]; if (k == self || p.close != close) continue;
      float px = p.x - b.x, pz = p.z - b.z, t = (px * dx + pz * dz) / len2; if (t < 0.02f || t > 0.985f) continue;
      float off = fabsf(px * dz - pz * dx) * inv, soft = 0.05f + 0.12f * (1 - t); if (off > 0.20f + soft) continue;
      float gap = smoothstepf(0.20f - soft, 0.20f + soft, off); for (int i = 0; i < n; i++) { float h = b.y + (y[i] - b.y) * t; v[i] *= maxf(gap, smoothstepf(p.top - 0.05f, p.top + 0.12f, h)); }
    }
    for (int i = 0; i < n; i++) out[i] += v[i] * 0.5f;
  }
}

struct Soft { float c[3][4] = {}; void add(vec3 dir, vec3 color, float flat = 0.25f, float turn = 0.5f) { for (int i = 0; i < 3; i++) { c[i][0] += color[i] * flat; for (int k = 0; k < 3; k++) c[i][k + 1] += color[i] * dir[k] * turn; } } };      // light from many sides, boiled down to four numbers per colour

Part upload(const SmallMesh& s, const Level& l, const std::vector<Skin>* skins, GLuint face) {      // skins: what the crowd shader needs drawn together is put together
  Part p; p.subs = l.subs; p.count = int(l.indices.size()); std::vector<u16> order; order.reserve(l.indices.size());
  if (skins) { for (int g = 0; g < 3; g++) { p.group[g].first = u32(order.size()); for (size_t i = 0; i < l.subs.size(); i++) if ((*skins)[i].group == g) { p.subs[i].first = u32(order.size()); order.insert(order.end(), l.indices.begin() + l.subs[i].first, l.indices.begin() + l.subs[i].first + l.subs[i].count); } p.group[g].count = u32(order.size()) - p.group[g].first; } }
  else { order = l.indices; p.group[0].count = u32(order.size()); }
  glGenVertexArrays(1, &p.vao); GLuint* b = p.buf; glGenBuffers(2, b); glBindVertexArray(p.vao); glBindBuffer(GL_ARRAY_BUFFER, b[0]); glBufferData(GL_ARRAY_BUFFER, GLsizeiptr(l.verts.size()), l.verts.data(), GL_STATIC_DRAW); peopleAttribs(s.stride());
  if (face) { glBindBuffer(GL_ARRAY_BUFFER, face); for (int k = 0; k < 2; k++) { GLuint at = k ? 12 : 7; glEnableVertexAttribArray(at); glVertexAttribPointer(at, 3, GL_FLOAT, GL_FALSE, 24, reinterpret_cast<const void*>(size_t(k) * 12)); } }
  glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, b[1]); glBufferData(GL_ELEMENT_ARRAY_BUFFER, GLsizeiptr(order.size() * 2), order.data(), GL_STATIC_DRAW); glBindVertexArray(0); return p;
}
void shape(Shader& s, const Body& b) { s.v3("uPosK", b.posK); s.v3("uPosB", b.posB); }
void drawRange(const Range& r, int copies) { if (!r.count || !copies) return; glDrawElementsInstanced(GL_TRIANGLES, GLsizei(r.count), GL_UNSIGNED_SHORT, (void*)(size_t(r.first) * 2), copies); drawn(int(r.count / 3) * copies); }
}  // namespace

float getsPast(const Lamp& l, vec3 p) { float v; past(l, p, &p.y, 1, ~size_t(0), false, &v); return v; }
void drawBody(Shader& s, const Someone& a, int copies) { const Body& b = gBodies[a.model]; const Part& p = b.fighter && b.levels.size() > 1 ? b.levels[1] : b.shadow; shape(s, b); s.i("uRow", a.row); glBindVertexArray(p.vao); for (int g = 0; g < 2; g++) drawRange(p.group[g], copies); }

void peopleAttribs(int st) {
  auto on = [&](GLuint at, int n, GLenum type, bool norm, size_t from) { glEnableVertexAttribArray(at); glVertexAttribPointer(at, n, type, norm ? GL_TRUE : GL_FALSE, st, (void*)from); };
  on(0, 3, GL_SHORT, true, offsetof(SmallVertex, pos)); on(9, 1, GL_SHORT, false, offsetof(SmallVertex, part)); on(1, 4, GL_INT_2_10_10_10_REV, true, offsetof(SmallVertex, normal)); on(2, 4, GL_INT_2_10_10_10_REV, true, offsetof(SmallVertex, tangent));
  on(3, 2, GL_SHORT, true, offsetof(SmallVertex, uv)); on(6, 4, GL_UNSIGNED_BYTE, true, offsetof(SmallVertex, color)); if (st < STRIDE_BENDS) return;
  glEnableVertexAttribArray(4); glVertexAttribIPointer(4, 4, GL_UNSIGNED_BYTE, st, (void*)offsetof(SmallVertex, joints)); on(5, 4, GL_UNSIGNED_BYTE, true, offsetof(SmallVertex, weights));
}

bool peopleInit() {
  bool ok = sNear.load("lite_person", "#define NEAR") && sNearCut.load("lite_person", "#define NEAR\n#define CUT") && sNearHair.load("lite_person", "#define NEAR\n#define ALPHA") && sFar.load("lite_crowd", "", "lite_person") && sFarCut.load("lite_crowd", "#define CUT", "lite_person") && sFarHair.load("lite_crowd", "#define ALPHA", "lite_person") && sDepth.load("lite_depth");
  gPeople = floatTexture(ROW, MAX_PEOPLE, nullptr); gRows.assign(size_t(ROW) * MAX_PEOPLE * 4, 0.0f);
  glGenTextures(1, &gShadow); glBindTexture(GL_TEXTURE_2D, gShadow); glTexImage2D(GL_TEXTURE_2D, 0, GL_DEPTH_COMPONENT24, SHADOW_TILE * SHADOW_LAMPS, SHADOW_TILE, 0, GL_DEPTH_COMPONENT, GL_UNSIGNED_INT, nullptr);
  for (GLenum p : {GL_TEXTURE_MIN_FILTER, GL_TEXTURE_MAG_FILTER}) glTexParameteri(GL_TEXTURE_2D, p, GL_LINEAR); for (GLenum p : {GL_TEXTURE_WRAP_S, GL_TEXTURE_WRAP_T}) glTexParameteri(GL_TEXTURE_2D, p, GL_CLAMP_TO_EDGE); glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_COMPARE_MODE, GL_COMPARE_REF_TO_TEXTURE); glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_COMPARE_FUNC, GL_LEQUAL);
  glGenFramebuffers(1, &gShadowFbo); glBindFramebuffer(GL_FRAMEBUFFER, gShadowFbo); glFramebufferTexture2D(GL_FRAMEBUFFER, GL_DEPTH_ATTACHMENT, GL_TEXTURE_2D, gShadow, 0); GLenum none = GL_NONE; glDrawBuffers(1, &none); glReadBuffer(GL_NONE);
  if (glCheckFramebufferStatus(GL_FRAMEBUFFER) != GL_FRAMEBUFFER_COMPLETE) { logf("people's shadow picture is not usable"); ok = false; } return ok;
}

void addPerson(int model, const SmallMesh& s, const Defs& defs) {
  Body& b = gBodies[model]; const Model& m = gModels[size_t(model)]; b.posK = s.posK; b.posB = s.posB; b.uvK = s.uvK; b.eye = eyeOf(m); b.named = !s.morphs.empty();
  for (auto& n : s.materials) {
    Skin k; k.d = findMaterial(defs, n); auto ends = [&](const char* e) { size_t l = strlen(e); return n.size() > l && n.compare(n.size() - l, l, e) == 0; }; bool head = ends("_head"), body = ends("_body"); if ((k.d.flags & MAT_FIGHTER) || n.compare(0, 6, "boone_") == 0 || n.compare(0, 6, "truck_") == 0) b.fighter = true;
    k.cut = k.d.flags & MAT_ALPHA; k.tinted = n.find("head") == std::string::npos && n.find("hair") == std::string::npos && n.find("beard") == std::string::npos; k.half = head ? 1.0f : body ? 0.0f : -1.0f; k.group = k.cut ? 2 : (head || body) && !b.named ? 0 : 1; b.skins.push_back(k);
  }
  for (auto& k : b.skins) {
    bool large = k.half >= 0; int size = b.fighter && large ? 1024 : b.named ? 512 : k.group == 0 ? 512 : 256; Pictures p = readPictures(k.d, USE_PERSON, size, b.named ? size : size / 2); if (b.named || b.fighter) k.pics = uploadPair(p);
    if (!k.d.emissive.empty()) { Image e; if (loadImage((std::string(plat::assetRoot()) + k.d.emissive).c_str(), e)) { while (e.w > 512 && e.h > 512) halve(e); k.emis = uploadTexture(e, TEX_SRGB); if (k.d.glowK <= 0) k.d.glowK = 6; } }
    if (b.fighter) continue;                                     // always drawn by itself, never as part of the crowd
    Stack& to = k.group == 0 ? gLarge : gSmall; k.layer = float(to.add(crowdPicture(p, to.size)));
  }
  for (size_t i = 0; i < s.levels.size(); i++) b.levels.push_back(upload(s, s.levels[i], &b.skins, i == 0 ? m.face : 0)); b.shadow = upload(s, s.shadow, nullptr, 0); if (b.named) { for (u32 i = 0; i < s.shadow.numVerts; i++) b.coarse.push_back(unpack(s, s.shadow, i)); b.triangles = s.shadow.indices; }
}

void dropPerson(int model) {
  auto it = gBodies.find(model); if (it == gBodies.end()) return; Body& b = it->second; auto part = [](Part& p) { if (p.vao) glDeleteVertexArrays(1, &p.vao); if (p.buf[0]) glDeleteBuffers(2, p.buf); };
  for (auto& l : b.levels) part(l); part(b.shadow); for (auto& k : b.skins) for (GLuint t : {k.pics.color, k.pics.relief, k.emis}) if (t) glDeleteTextures(1, &t); gBodies.erase(it);
}

void preparePeople(const View& v) {
  const Frame& f = *v.f; gLarge.finish(); gSmall.finish(); int n = minf(float(f.people.size()), float(MAX_PEOPLE)); gCast.clear(); gPosts.clear(); gTurn++;
  for (int i = 0; i < n; i++) {
    const Person& p = f.people[size_t(i)]; Someone s; s.bones = p.bones; s.who = i; s.model = p.model; s.middle = (p.bones[B_PELVIS].p + p.bones[B_SPINE2].p) * 0.5f; s.head = p.bones[B_HEAD].p; s.foot = minf(p.bones[B_L_FOOT].p.y, p.bones[B_R_FOOT].p.y) - 0.08f; s.dist = length(s.middle - v.eye); const Body& b = gBodies[p.model];
    s.visible = p.fade > 0.01f && inView(v, s.middle, 1.15f * p.scale); s.fading = p.fade < 0.999f; s.close = b.fighter || (b.named && s.dist < 9.0f); float k = s.dist * v.th;      // k: half the height of the view there, in metres
    s.level = b.levels.size() < 2 ? 0 : b.fighter ? (k > 2.6f ? 1 : 0) : !s.close ? 1 : 0; if (!b.named && b.levels.size() > 1) s.level = k > 3.0f ? 1 : 0; gCast.push_back(s);
  }
  // everyone of one kind next to each other, so that one call can draw them all
  std::sort(gCast.begin(), gCast.end(), [](const Someone& a, const Someone& b) { if (a.visible != b.visible) return a.visible; if (a.close != b.close) return a.close; if (a.close && b.close) return a.dist < b.dist; if (a.model != b.model) return a.model < b.model; if (a.level != b.level) return a.level < b.level; if (a.fading != b.fading) return b.fading; return a.who < b.who; });
  for (size_t i = 0; i < gCast.size(); i++) { Someone& s = gCast[i]; s.row = int(i); const Person& p = f.people[size_t(s.who)]; gPosts.push_back({(s.middle.x + s.head.x) * 0.5f, (s.middle.z + s.head.z) * 0.5f, p.fade > 0.5f && p.shadow ? maxf(s.head.y, s.middle.y) + 0.14f : 0.0f, s.close}); }

  // ---- the three lamps that throw real shadows: the strongest where the fighters are
  size_t nl = gLamps.size(); vec3 lo{1e9f, 1e9f, 1e9f}, hi{-1e9f, -1e9f, -1e9f}; int in = 0; auto widen = [&](const Someone& s) { for (int b : {B_PELVIS, B_HEAD, B_L_HAND, B_R_HAND, B_L_FOOT, B_R_FOOT}) { vec3 q = s.bones[b].p; lo = vmin(lo, q - vec3{0.16f, 0.12f, 0.16f}); hi = vmax(hi, q + vec3{0.16f, 0.16f, 0.16f}); } in++; };
  for (auto& s : gCast) if (s.close && gBodies[s.model].fighter && s.dist < 14) widen(s);
  if (!in) for (auto& s : gCast) if (s.close && s.visible && (!in || length(s.middle - (lo + hi) * 0.5f) < 2.0f)) widen(s);
  gGroup = (lo + hi) * 0.5f; gGroupR = in ? minf(length(hi - lo) * 0.5f, 2.6f) : 0; for (int& m : gMapped) m = -1;
  std::vector<std::pair<float, int>> best; if (in) for (size_t l = 0; l < nl; l++) if (gLamps[l].shadow) { float e = reach(gLamps[l], gGroup + vec3{0, 0.3f, 0}); if (e > 0.002f && length(gLamps[l].pos - gGroup) > gGroupR + 0.4f) best.push_back({e, int(l)}); }
  std::sort(best.begin(), best.end(), [](auto& a, auto& b) { return a.first > b.first; }); float next = best.size() > SHADOW_LAMPS ? best[SHADOW_LAMPS].first : 0;
  for (size_t i = 0; i < SHADOW_LAMPS && i < best.size(); i++) {
    gMapped[i] = best[i].second; gMappedK[i] = sat((best[i].first - next) / (0.2f * best[i].first)); vec3 from = gLamps[size_t(gMapped[i])].pos, d = gGroup - from; float dist = length(d), r = gGroupR; float t = r / sqrtf(maxf(dist * dist - r * r, 0.01f));
    gSee[i] = perspective(2 * atanf(t), 1, maxf(dist - r, 0.2f), dist + r) * lookAt(from, gGroup); mat4 to; to.m[0] = 0.5f / SHADOW_LAMPS; to.m[12] = (float(i) + 0.5f) / SHADOW_LAMPS; to.m[5] = to.m[13] = to.m[10] = to.m[14] = 0.5f; gSeeUv[i] = to * gSee[i];
  }

  // ---- bones and light for everyone
  vec3 flare = normalize(f.flareDir), moon = normalize(vec3{-normalize(flat(f.flareDir)).x, 0.95f, -normalize(flat(f.flareDir)).z}), moonC = vec3{0.55f, 0.72f, 1.0f} * (0.024f * f.look.moon);
  for (size_t i = 0; i < gCast.size(); i++) {
    Someone& s = gCast[i]; const Person& p = f.people[size_t(s.who)]; Model& m = gModels[size_t(p.model)]; float* row = &gRows[i * ROW * 4]; int nb = minf(float(m.mesh.invBind.size()), float(NUM_BONES));
    for (int b = 0; b < nb; b++) { quat q = p.bones[b].q * m.mesh.invBind[size_t(b)].q; vec3 t = p.bones[b].p + rotate(p.bones[b].q, m.mesh.invBind[size_t(b)].p * p.scale); rows(t, q, p.scale, row + b * 12, row + b * 12 + 4, row + b * 12 + 8); }
    if (s.close && s.level == 0 && (p.morphs || m.faceOn)) updateFace(m, p.morphs);
    float* fact = row + FACT * 4; auto put = [&](int k, float a, float b, float c, float d) { float* o = fact + k * 4; o[0] = a; o[1] = b; o[2] = c; o[3] = d; };
    put(0, p.tint.x, p.tint.y, p.tint.z, p.sweat); put(1, p.jiggle.x, p.jiggle.y, p.jiggle.z, float(p.wounds)); put(2, p.dust, p.fade, s.foot, p.glow);
    // which lamps matter, and how much of each gets here
    float ys[3] = {s.foot + 0.12f, s.middle.y, maxf(s.head.y, s.middle.y)}; struct Hit { float e; int l; float v[3]; }; std::vector<Hit> hits; Soft soft; bool all = s.close; std::vector<float>& seen = gSeen[p.key]; if (seen.size() != nl) { seen.assign(nl, 1.0f); all = true; } if ((p.key + gTurn) % 8 == 0 || f.cut) all = true;
    if (s.visible) for (size_t l = 0; l < nl; l++) {
      const Lamp& L = gLamps[l]; float e = maxf(reach(L, s.middle), 0.7f * reach(L, s.head)); if (e < 0.0008f) continue;
      Hit h{e, int(l), {1, 1, 1}}; if (L.shadow) { if (all) { past(L, s.middle, ys, 3, i, false, h.v); seen[l] = (h.v[1] + h.v[2]) * 0.5f; } else h.v[0] = h.v[1] = h.v[2] = seen[l]; } h.e *= (h.v[1] + h.v[2]) * 0.5f; hits.push_back(h);
    }
    auto rest = [&](const Hit& h, float k) { const Lamp& L = gLamps[size_t(h.l)]; soft.add(normalize(L.pos - s.middle), L.color * (reach(L, s.middle) * (h.v[1] + h.v[2]) * 0.5f * k)); };
    if (s.close) {
      for (auto& k : s.pick) { k[0] = -1; k[1] = k[2] = k[3] = 0; } s.mapped = 0; bool near = length(s.middle - gGroup) < gGroupR + 0.2f; int slot = SHADOW_LAMPS;
      if (near) for (int k = 0; k < SHADOW_LAMPS; k++) for (auto& h : hits) if (h.l == gMapped[k]) { s.pick[k][0] = float(h.l); for (int c = 0; c < 3; c++) s.pick[k][c + 1] = h.v[c]; s.mapped |= 1 << k; h.e = 0; }
      for (auto& h : hits) if (h.e > 0 && gLamps[size_t(h.l)].shadow) { float v[3]; past(gLamps[size_t(h.l)], s.middle, ys, 3, i, true, v); for (int c = 0; c < 3; c++) h.v[c] *= v[c]; }
      std::sort(hits.begin(), hits.end(), [](const Hit& a, const Hit& b) { return a.e > b.e; }); int room = near ? CLOSE_LAMPS - SHADOW_LAMPS : CLOSE_LAMPS; if (!near) slot = 0; float after = size_t(room) < hits.size() ? hits[size_t(room)].e : 0;
      for (size_t k = 0; k < hits.size(); k++) { const Hit& h = hits[k]; if (h.e <= 0) continue; float w = int(k) < room ? sat((h.e - after) / (0.25f * h.e)) : 0; if (w > 0) { s.pick[slot][0] = float(h.l); for (int c = 0; c < 3; c++) s.pick[slot][c + 1] = h.v[c] * w; slot++; } if (w < 1) rest(h, 1 - w); }
    } else {
      std::sort(hits.begin(), hits.end(), [](const Hit& a, const Hit& b) { return a.e > b.e; }); float after = hits.size() > FAR_LAMPS ? hits[FAR_LAMPS].e : 0;
      for (size_t k = 0; k < FAR_LAMPS; k++) if (k >= hits.size()) put(6 + int(k), -1, 0, 0, 0); else { const Hit& h = hits[k]; const Lamp& L = gLamps[size_t(h.l)]; float w = sat((h.e - after) / (0.25f * h.e)), y0 = s.foot; auto at = [&](float up, int i) { return reach(L, {s.middle.x, y0 + up, s.middle.z}) * h.v[i] * w; }; put(6 + int(k), float(h.l), at(0.05f, 0), at(0.9f, 1), at(1.65f, 2)); if (w < 1) rest(h, 1 - w); }
      for (size_t k = FAR_LAMPS; k < hits.size(); k++) rest(hits[k], 1);
    }
    soft.add(flare, f.flareColor * 0.05f, 0.3f, 0.45f); soft.add(moon, moonC, 0.2f, 0.4f);
    for (auto& g : f.glows) { if (g.own >= 0 && g.own == p.key) continue; vec3 d = g.pos - s.middle; float r2 = dot(d, d), R = g.radius * g.radius; if (r2 < R) { float w = 1 - r2 / R; soft.add(normalize(d), g.color * (w * w / (r2 + 0.25f)), 0.32f, 0.5f); } }
    for (int c = 0; c < 3; c++) put(3 + c, soft.c[c][0], soft.c[c][1], soft.c[c][2], soft.c[c][3]);
  }
  if (!gCast.empty()) { glActiveTexture(GL_TEXTURE0); glBindTexture(GL_TEXTURE_2D, gPeople); glPixelStorei(GL_UNPACK_ALIGNMENT, 4); glTexSubImage2D(GL_TEXTURE_2D, 0, 0, 0, ROW, GLsizei(gCast.size()), GL_RGBA, GL_FLOAT, gRows.data()); }
}

void peopleShadows() {
  glBindFramebuffer(GL_FRAMEBUFFER, gShadowFbo); glViewport(0, 0, SHADOW_TILE * SHADOW_LAMPS, SHADOW_TILE); glEnable(GL_DEPTH_TEST); glDepthFunc(GL_LEQUAL); glDepthMask(GL_TRUE); glDisable(GL_BLEND); glClear(GL_DEPTH_BUFFER_BIT); if (gGroupR <= 0) return;
  glEnable(GL_CULL_FACE); glCullFace(GL_FRONT); sDepth.use(); sDepth.tex("uPeople", 0, gPeople);
  for (int k = 0; k < SHADOW_LAMPS; k++) if (gMapped[k] >= 0) {
    glViewport(SHADOW_TILE * k, 0, SHADOW_TILE, SHADOW_TILE); glEnable(GL_SCISSOR_TEST); glScissor(SHADOW_TILE * k, 0, SHADOW_TILE, SHADOW_TILE); sDepth.m4("uSee", gSee[k]);
    for (auto& s : gCast) if (s.close && length(s.middle - gGroup) < gGroupR + 0.9f) { drawBody(sDepth, s, 1); }
  }
  glDisable(GL_SCISSOR_TEST); glCullFace(GL_BACK);
}

void drawPeople(const View& v) {
  glEnable(GL_CULL_FACE);
  auto person = [&](Shaders& kind, const Someone& o, bool hair) {
    const Body& b = gBodies[o.model]; const Part& p = b.levels[size_t(o.level)]; bool any = false; for (size_t i = 0; i < b.skins.size(); i++) if (b.skins[i].cut == hair && p.subs[i].count) any = true; if (!any) return;
    howFar(v, o.middle); Shader& s = kind.now(); begin(s, v, true); s.tex("uPeople", 6, gPeople); s.tex("uWounds", 2, gWounds.color[0]); s.tex("uNoise", 3, gClouds); s.tex("uShadow", 4, gShadow); shape(s, b); s.f("uUvK", b.uvK); s.i("uRow", o.row); s.v3("uFace", b.eye); vec4 pick[CLOSE_LAMPS]; float on[4] = {};
    vec3 at[CLOSE_LAMPS], col[CLOSE_LAMPS]; for (int k = 0; k < CLOSE_LAMPS; k++) { const float* q = o.pick[k]; pick[k] = {q[0], q[1], q[2], q[3]}; if (q[0] >= 0) { const Lamp& l = gLamps[size_t(q[0])]; at[k] = l.pos; col[k] = l.color; } if (k < SHADOW_LAMPS && (o.mapped >> k & 1)) on[k] = gMappedK[k]; }
    s.v4a("uPick", pick, CLOSE_LAMPS); glUniform3fv(s.loc("uLampAt"), CLOSE_LAMPS, &at[0].x); glUniform3fv(s.loc("uLampCol"), CLOSE_LAMPS, &col[0].x); s.m4a("uShMat", gSeeUv, SHADOW_LAMPS); s.v3("uShOn", {on[0], on[1], on[2]}); glBindVertexArray(p.vao);
    for (size_t i = 0; i < b.skins.size(); i++) { const Skin& k = b.skins[i]; if (k.cut != hair || !p.subs[i].count) continue; s.tex("uAlb", 0, k.pics.color); s.tex("uNrm", 1, k.pics.relief); s.v3("uTint", k.d.tint); s.v4("uMat", {k.d.bump, k.half, k.tinted ? 1.0f : 0.0f, k.d.metal}); const vec3 g = k.d.glow.x + k.d.glow.y + k.d.glow.z > 0 ? k.d.glow : vec3{1, 1, 1}; if (k.emis) s.tex("uEmis", 5, k.emis); s.v4("uGlow", V4(g, k.emis ? k.d.glowK * v.f->people[size_t(o.who)].glow : 0.0f)); drawRange(p.subs[i], 1); }
  };
  for (auto& s : gCast) if (s.visible && s.close && !s.fading) person(sNear, s, false);
  enum { SOLID, FADING, HAIR }; auto crowd = [&](int what) {
    bool hair = what == HAIR;
    for (size_t i = 0; i < gCast.size();) {
      const Someone& a = gCast[i]; size_t e = i + 1; if (!a.visible || a.close) { i++; continue; } while (e < gCast.size() && gCast[e].visible && !gCast[e].close && gCast[e].model == a.model && gCast[e].level == a.level && gCast[e].fading == a.fading) e++; if (!hair && a.fading != (what == FADING)) { i = e; continue; }
      const Body& b = gBodies[a.model]; const Part& p = b.levels[size_t(a.level)]; Shader& s = (hair ? sFarHair : a.fading ? sFarCut : sFar).now(); bool any = hair ? p.group[2].count : p.group[0].count + p.group[1].count;
      if (any) {
        vec3 mid; for (size_t k = i; k < e; k++) mid += gCast[k].middle * (1.0f / float(e - i)); howFar(v, mid);
        begin(s, v, true); s.tex("uPeople", 6, gPeople); shape(s, b); s.f("uUvK", b.uvK); s.i("uRow", a.row); float layer[12] = {}; for (size_t k = 0; k < b.skins.size() && k < 12; k++) layer[k] = b.skins[k].layer; glUniform1fv(s.loc("uLayer"), 12, layer); glBindVertexArray(p.vao);
        if (hair) { s.tex("uAlb", 0, gSmall.id, GL_TEXTURE_2D_ARRAY); drawRange(p.group[2], int(e - i)); } else for (int g = 0; g < 2; g++) if (p.group[g].count) { s.tex("uAlb", 0, g ? gSmall.id : gLarge.id, GL_TEXTURE_2D_ARRAY); drawRange(p.group[g], int(e - i)); }
      }
      i = e;
    }
  };
  crowd(SOLID);
  // hair last, and whoever is fading away because the camera is too close
  softEdges(true); for (auto& s : gCast) if (s.visible && s.close && s.fading) person(sNearCut, s, false); crowd(FADING);
  glDisable(GL_CULL_FACE); for (auto& s : gCast) if (s.visible && s.close) person(sNearHair, s, true); crowd(HAIR); softEdges(false);
}
}  // namespace gfx::lite
