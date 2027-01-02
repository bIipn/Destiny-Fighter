#include "gfx/render.h"
#include <algorithm>
#include <cstdio>
#include <string>
#include <unordered_map>
#include "gfx/lite.h"
#include "gfx/shared.h"
#include "platform/platform.h"

namespace gfx {
// ---- shared with the phone renderer, see shared.h
Quality gQ; std::deque<Model> gModels; std::vector<Mat> gMats; GLuint gWhite, gFlat, gBones, gQuad, gPuddles; bool gWater = true; Target gWounds, gGround; std::vector<Prop> gStatic; int gStaticVersion = 0; std::vector<Scatter> gScatter; std::vector<float> gBoneData; Timing gTime;
void vertexAttribs(bool person) {
  const int st = sizeof(Vertex); glEnableVertexAttribArray(0); glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, st, (void*)offsetof(Vertex, pos)); glEnableVertexAttribArray(1); glVertexAttribPointer(1, 3, GL_FLOAT, GL_FALSE, st, (void*)offsetof(Vertex, normal)); glEnableVertexAttribArray(2); glVertexAttribPointer(2, 4, GL_FLOAT, GL_FALSE, st, (void*)offsetof(Vertex, tangent));
  glEnableVertexAttribArray(3); glVertexAttribPointer(3, 2, GL_FLOAT, GL_FALSE, st, (void*)offsetof(Vertex, uv)); glEnableVertexAttribArray(6); glVertexAttribPointer(6, 4, GL_UNSIGNED_BYTE, GL_TRUE, st, (void*)offsetof(Vertex, color));
  if (person) { glEnableVertexAttribArray(4); glVertexAttribIPointer(4, 4, GL_UNSIGNED_BYTE, st, (void*)offsetof(Vertex, joints)); glEnableVertexAttribArray(5); glVertexAttribPointer(5, 4, GL_UNSIGNED_BYTE, GL_TRUE, st, (void*)offsetof(Vertex, weights)); }
}
void instanceAttribs(GLuint buf, int n, int stride, bool fresh) { glBindBuffer(GL_ARRAY_BUFFER, buf); for (int i = 0; i < n; i++) { glVertexAttribPointer(GLuint(8 + i), 4, GL_FLOAT, GL_FALSE, stride, (void*)(size_t(i) * 16)); if (fresh) { glEnableVertexAttribArray(GLuint(8 + i)); glVertexAttribDivisor(GLuint(8 + i), 1); } } }
// A lighter set of triangles for shadows: vertices that fall in the same small cube are merged.
std::vector<u32> lighten(const Mesh& m, float cell, const std::vector<int>& mats) {
  std::unordered_map<u64, u32> first; std::vector<u32> rep(m.verts.size()), out;
  for (size_t i = 0; i < m.verts.size(); i++) { const float* p = m.verts[i].pos; u64 k = (u64(u32(i32(floorf(p[0] / cell)) + 4096) & 0x1FFFFF) << 42) | (u64(u32(i32(floorf(p[1] / cell)) + 4096) & 0x1FFFFF) << 21) | u64(u32(i32(floorf(p[2] / cell)) + 4096) & 0x1FFFFF); auto it = first.find(k); if (it == first.end()) { first[k] = u32(i); rep[i] = u32(i); } else rep[i] = it->second; }
  for (size_t s = 0; s < m.subs.size(); s++) { if (s < mats.size() && (gMats[size_t(mats[s])].d.flags & (MAT_PAINTED | MAT_NOSHADOW))) continue; for (size_t i = m.subs[s].first, e = i + m.subs[s].count; i + 2 < e; i += 3) { u32 a = rep[m.indices[i]], b = rep[m.indices[i + 1]], c = rep[m.indices[i + 2]]; if (a != b && b != c && a != c) { out.push_back(a); out.push_back(b); out.push_back(c); } } }
  return out;
}
void rows(const vec3& p, const quat& q, float s, float* r0, float* r1, float* r2) { mat3 m = toMat3(q); for (int c = 0; c < 3; c++) { r0[c] = m.c[c].x * s; r1[c] = m.c[c].y * s; r2[c] = m.c[c].z * s; } r0[3] = p.x; r1[3] = p.y; r2[3] = p.z; }
vec3 rightOf(vec3 d) { const vec3 r = cross(d, vec3{0, 1, 0}); return length2(r) > 1e-4f ? normalize(r) : vec3{1, 0, 0}; }
Night nightOf(const Frame& f) {
  const Sky& k = f.sky; const vec3 fd = normalize(flat(f.flareDir)); const bool told = length2(k.moonDir) > 0; Night n; n.moon = vec3{0.55f, 0.72f, 1.0f} * (0.024f * f.look.moon); n.moonDir = normalize(told ? k.moonDir : vec3{-fd.x, 0.95f, -fd.z}); n.soil = {k.ground.x * (1.0f / 0.34f), k.ground.y * (0.90f / 0.29f), k.ground.z * (0.74f / 0.22f)};
  n.far = V4(k.sunPower > 0 ? lerp(k.horizon, k.top, 0.04f) : k.horizon * vec3{6.0f / 7.0f, 65.0f / 78.0f, 90.0f / 115.0f} + f.flareColor * 0.004f + n.moon * 0.18f, (k.sunPower > 0 ? 0.0022f : 0.0035f) * k.haze); n.more = {k.flame, k.haze, told ? f.look.moon : 0.0f, k.clouds}; return n;
}
vec3 eyeOf(const Model& m) { return m.mesh.invBind.size() > size_t(B_FACE0 + 1) ? inverse(m.mesh.invBind[size_t(B_FACE0 + 1)]).p : vec3{}; }      // the left eye of the resting body
void updateFace(Model& m, const float* w) {
  if (!m.face) return;
  bool any = false; for (size_t i = 0; i < m.mesh.morphs.size(); i++) if (w && fabsf(w[i]) > 0.002f) any = true;
  if (!any && !m.faceOn) return;
  std::fill(m.faceD.begin(), m.faceD.end(), vec3{}); if (any) for (size_t i = 0; i < m.mesh.morphs.size(); i++) if (fabsf(w[i]) > 0.002f) for (auto& d : m.mesh.morphs[i].deltas) { vec3 *o = &m.faceD[d.vertex * 2], *n = o + 1; o->x += d.dpos[0] * w[i]; o->y += d.dpos[1] * w[i]; o->z += d.dpos[2] * w[i]; n->x += d.dnrm[0] * w[i]; n->y += d.dnrm[1] * w[i]; n->z += d.dnrm[2] * w[i]; }
  m.faceOn = any; glBindBuffer(GL_ARRAY_BUFFER, m.face); glBufferData(GL_ARRAY_BUFFER, GLsizeiptr(m.faceD.size() * 12), m.faceD.data(), GL_DYNAMIC_DRAW);
}

namespace {
float gDistance = 1;                                            // what the painted far views keep of their light in this picture
constexpr int SHADOW_COLS = 4, SHADOW_ROWS = 6;
constexpr float SH_NEAR = 0.30f, SH_FAR = 45.0f, SH_TANH = 1.28f, SH_TANV = 0.64f;

struct PersonInst { float a[4], b[4], c[4], d[4]; };
struct ShPerson { float a[4]; };
struct ShProp { float r0[4], r1[4], r2[4], a[4]; };

std::unordered_map<std::string, MaterialDef> gDefs; std::unordered_map<std::string, int> gMatIdx; std::unordered_map<std::string, GLuint> gTex; std::vector<int> gFree, gMatFree;      // gFree, gMatFree: numbers of models and materials that were dropped
Shader sPerson, sProp, sShPerson, sShProp, sHalf, sAo, sBeams, sBlur, sLight, sSprite, sGlare, sTaa, sLens, sDown, sUp, sFinal, sStamp, sMark, sDrop;
GLuint gNoise, gQuadVao[3], gQuadInst[2]; Target gG, gHdr, gHalf, gAo[2], gBeam[2], gHist[2], gLens, gBloom[7]; GLuint gHdrDepthFbo = 0, gLensDepthFbo = 0, gAlbedoFbo = 0, gStaticDepth = 0, gShadowDepth = 0, gStaticFbo = 0, gShadowFbo = 0;
int gW = 0, gH = 0, gFrame = 0, gShTile = 0, gHistIdx = 0; bool gStaticDirty = true, gHistValid = false; std::unordered_map<int, std::vector<float>> gPrev; mat4 gPrevVP; u64 gLightHash = 0; float gBefore = 0;      // gBefore: the time of the last picture

GLuint tex(const std::string& p, u32 fl, GLuint none) { if (p.empty()) return none; std::string k = p + char('0' + fl); auto it = gTex.find(k); if (it != gTex.end()) return it->second; GLuint t = loadTexture((std::string(plat::assetRoot()) + p).c_str(), fl); return gTex[k] = t ? t : none; }
int material(const std::string& n) {
  auto it = gMatIdx.find(n); if (it != gMatIdx.end()) return it->second;
  Mat m; auto d = gDefs.find(n); if (d != gDefs.end()) m.d = d->second; else { logf("no material called %s", n.c_str()); m.d.name = n; m.d.tint = {0.45f, 0.42f, 0.40f}; m.d.metal = 0; m.d.rough = 0.8f; }
  m.alb = tex(m.d.albedo, TEX_SRGB, gWhite); m.nrm = tex(m.d.normal, 0, gFlat); m.orm = tex(m.d.orm, 0, 0); if (!m.orm) { bool skin = (m.d.flags & MAT_CHAR) && n.find("head") != std::string::npos; static GLuint noSkin = solidTexture(255, 255, 0, 255), allSkin = solidTexture(255, 255, 255, 255); m.orm = (m.d.flags & MAT_CHAR) ? (skin ? allSkin : noSkin) : gWhite; }
  m.emis = tex(m.d.emissive, TEX_SRGB, 0); if (m.emis && m.d.glowK <= 0) m.d.glowK = 6;
  m.head = n.find("head") != std::string::npos || n.find("hair") != std::string::npos || n.find("beard") != std::string::npos ? 1.0f : 0.0f; m.part = float(bodyPart(n)); return gMatIdx[n] = keepMaterial(std::move(m));
}

// The sun: two squares of shadow in the picture the headlights use at night. The sharp one follows the camera in steps of two metres, the wide one holds the whole lot.
struct Sun { bool on = false; mat4 vp[2]; vec3 dir, col, x, y, at[2]; float half[2] = {8.5f, 42.0f}; Sky sky; } gSun;
void placeSun(const Sky& k, vec3 at) {
  gSun.on = k.sunPower > 0; gSun.sky = k; if (!gSun.on) return;
  vec3 z = normalize(k.sunDir); gSun.dir = z; gSun.col = k.sunColor * k.sunPower; gSun.x = normalize(cross(vec3{0, 1, 0}, z)); gSun.y = cross(z, gSun.x); gSun.at[0] = {roundf(at.x * 0.5f) * 2, 0.8f, roundf(at.z * 0.5f) * 2}; gSun.at[1] = {0, 0, 0};
  for (int i = 0; i < 2; i++) { // one third taller than wide, because the picture is
    const vec3 ax[3] = {gSun.x * (0.5f / gSun.half[i]), gSun.y * (0.666667f / gSun.half[i]), z * (-1.0f / 75.0f)}; const float off[3] = {i ? 0.5f : -0.5f, -0.333333f, 0};
    for (int r = 0; r < 3; r++) { gSun.vp[i].m[r] = ax[r].x; gSun.vp[i].m[4 + r] = ax[r].y; gSun.vp[i].m[8 + r] = ax[r].z; gSun.vp[i].m[12 + r] = off[r] - dot(ax[r], gSun.at[i]); gSun.vp[i].m[r * 4 + 3] = 0; } gSun.vp[i].m[15] = 1;
  }
}
bool inSquare(int i, vec3 p, float r) { vec3 d = p - gSun.at[i]; return fabsf(dot(d, gSun.x)) < gSun.half[i] + r && fabsf(dot(d, gSun.y)) < gSun.half[i] + r; }

void setLights(Shader& s, const std::vector<Light>& L) {
  vec4 a[MAX_LIGHTS], b[MAX_LIGHTS], c[MAX_LIGHTS], d[MAX_LIGHTS]; int n = int(L.size()) < MAX_LIGHTS ? int(L.size()) : MAX_LIGHTS;
  for (int i = 0; i < n; i++) { const Light& l = L[size_t(i)]; vec3 f = normalize(l.dir); a[i] = V4(l.pos, l.power); b[i] = V4(f, l.gap * 0.5f * l.spread); c[i] = V4(rightOf(f) * (1 / l.spread), l.width); d[i] = V4(l.color, l.shadow && !gSun.on ? float(i) : -1.0f); }
  s.i("uDay", gSun.on ? 1 : 0); if (gSun.on) { s.v3("uSunDir", gSun.dir); s.v3("uSunCol", gSun.col); s.v3("uTop", gSun.sky.top); s.v3("uHorizon", gSun.sky.horizon); s.f("uFill", gSun.sky.fill); s.v3("uSoil", gSun.sky.ground); s.m4("uSunVP[0]", gSun.vp[0]); s.m4("uSunVP[1]", gSun.vp[1]); }
  s.i("uNumLights", n); if (n) { s.v4a("uL0", a, n); s.v4a("uL1", b, n); s.v4a("uL2", c, n); s.v4a("uL3", d, n); }
  s.v4("uShadowGrid", {SHADOW_COLS, SHADOW_ROWS, 1.0f / SHADOW_COLS, 1.0f / SHADOW_ROWS}); s.v4("uShadowProj", {SH_TANH, SH_TANV, 0.5f * ((SH_FAR + SH_NEAR) / (SH_FAR - SH_NEAR) + 1.0f), -SH_FAR * SH_NEAR / (SH_FAR - SH_NEAR)}); s.v2("uShadowRange", {SH_NEAR, SH_FAR});
}
bool inCone(const Light& l, vec3 p, float r) { vec3 f = normalize(l.dir), rt = rightOf(f), d = p - l.pos; float z = dot(d, f), x = fabsf(dot(d, rt)), y = fabsf(dot(d, cross(rt, f))), H = l.width < 0 ? -l.width * 1.2f : SH_TANH * l.spread, Y = l.width < 0 ? H : SH_TANV * l.spread; return z > -r && z < SH_FAR && x < maxf(z, 0) * H + r * 1.7f && y < maxf(z, 0) * Y + r * 1.3f; }

GLuint depthTex(int w, int h, bool compare) {
  GLuint t; glGenTextures(1, &t); glBindTexture(GL_TEXTURE_2D, t); glTexImage2D(GL_TEXTURE_2D, 0, GL_DEPTH_COMPONENT32F, w, h, 0, GL_DEPTH_COMPONENT, GL_FLOAT, nullptr);
  glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, compare ? GL_LINEAR : GL_NEAREST); glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, compare ? GL_LINEAR : GL_NEAREST); glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE); glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE);
  if (compare) { glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_COMPARE_MODE, GL_COMPARE_REF_TO_TEXTURE); glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_COMPARE_FUNC, GL_LEQUAL); }
  return t;
}
GLuint depthFbo(GLuint t) { GLuint f; glGenFramebuffers(1, &f); glBindFramebuffer(GL_FRAMEBUFFER, f); glFramebufferTexture2D(GL_FRAMEBUFFER, GL_DEPTH_ATTACHMENT, GL_TEXTURE_2D, t, 0); GLenum none = GL_NONE; glDrawBuffers(1, &none); glReadBuffer(GL_NONE); if (glCheckFramebufferStatus(GL_FRAMEBUFFER) != GL_FRAMEBUFFER_COMPLETE) logf("shadow picture not usable"); return f; }
void ensureShadows() {
  if (gShTile == gQ.shadowTile) return;
  if (gStaticDepth) { glDeleteTextures(1, &gStaticDepth); glDeleteTextures(1, &gShadowDepth); glDeleteFramebuffers(1, &gStaticFbo); glDeleteFramebuffers(1, &gShadowFbo); }
  gShTile = gQ.shadowTile; int w = gShTile * SHADOW_COLS, h = gShTile / 2 * SHADOW_ROWS; gStaticDepth = depthTex(w, h, false); gShadowDepth = depthTex(w, h, true); gStaticFbo = depthFbo(gStaticDepth); gShadowFbo = depthFbo(gShadowDepth); gStaticDirty = true;
}
void ensureSize(int w, int h) {
  float k = minf(gQ.scale, float(gQ.mostLines) / float(h)); int W = int(w * k + 0.5f), H = int(h * k + 0.5f); W = W < 64 ? 64 : W; H = H < 64 ? 64 : H; if (W == gW && H == gH) return;
  gW = W; gH = H; int hw = (W + 1) / 2, hh = (H + 1) / 2; gG.create(W, H, {GL_RGBA8, GL_RGB10_A2, GL_RGBA8, GL_RGBA16F}, true, GL_NEAREST); gHdr.create(W, H, {GL_RGBA16F}); gHalf.create(hw, hh, {GL_RGBA32F}, false, GL_NEAREST);
  for (int i = 0; i < 2; i++) { gAo[i].create(hw, hh, {GL_RGBA8}); gBeam[i].create(hw, hh, {GL_RGBA16F}); gHist[i].create(W, H, {GL_RGBA16F}); } gLens.create(W, H, {GL_RGBA16F});
  int bw = W, bh = H; for (auto& b : gBloom) { bw = bw / 2 > 2 ? bw / 2 : 2; bh = bh / 2 > 2 ? bh / 2 : 2; b.create(bw, bh, {GL_RGBA16F}); }
  auto behind = [](GLuint& fbo, const Target& picture) { if (fbo) glDeleteFramebuffers(1, &fbo); glGenFramebuffers(1, &fbo); glBindFramebuffer(GL_FRAMEBUFFER, fbo); glFramebufferTexture2D(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_2D, picture.color[0], 0); glFramebufferTexture2D(GL_FRAMEBUFFER, GL_DEPTH_ATTACHMENT, GL_TEXTURE_2D, gG.depth, 0); GLenum b0 = GL_COLOR_ATTACHMENT0; glDrawBuffers(1, &b0); };      // a picture that knows what stands in front
  behind(gHdrDepthFbo, gHdr); behind(gLensDepthFbo, gLens); behind(gAlbedoFbo, gG); gHistValid = false; logf("picture size %dx%d", W, H);
}

void drawModel(Model& m, int count, bool person, Shader& s) {
  if (person) s.v3("uFace", eyeOf(m));
  for (size_t i = 0; i < m.mesh.subs.size(); i++) {
    const Mat& mt = gMats[size_t(m.mats[i])]; const MaterialDef& d = mt.d; s.tex("uAlb", 0, mt.alb); s.tex("uNrm", 1, mt.nrm); s.tex("uOrm", 2, mt.orm); s.v3("uTint", d.tint); s.f("uRough", d.rough); s.f("uMetal", d.metal); s.f("uBump", d.bump); s.f("uCut", d.flags & MAT_SHEER ? 2.0f : d.flags & MAT_ALPHA ? 1.0f : 0.0f);
    if (person) { const bool own = m.mesh.skinned() && mt.emis; const vec3 g = d.glow.x + d.glow.y + d.glow.z > 0 ? d.glow : vec3{1, 1, 1}; if (own) s.tex("uEmis", 5, mt.emis); s.v4("uGlow", V4(g, own ? d.glowK : 0.0f)); s.f("uPart", mt.part); s.f("uTintable", mt.head > 0 ? 0.0f : 1.0f); } else { s.f("uTile", d.tile); s.f("uTwice", d.flags & MAT_LAID ? 0.0f : 1.0f); s.f("uThin", d.flags & MAT_THIN ? 1.0f : 0.0f); s.i("uKind", d.flags & MAT_PAINTED ? 4 : d.flags & MAT_GROUND ? 1 : d.flags & MAT_GLASS ? 2 : d.shines() ? 3 : 0); s.v3("uGlow", d.shines() ? d.glow : vec3{1, 1, 1}); s.f("uGlowK", (d.glowK > 0 ? d.glowK : 1.0f) * (d.flags & MAT_PAINTED ? gDistance : 1.0f)); }
    glDrawElementsInstanced(GL_TRIANGLES, GLsizei(m.mesh.subs[i].count), GL_UNSIGNED_INT, (void*)(size_t(m.mesh.subs[i].first) * 4), count); gTime.draws++; gTime.tris += int(m.mesh.subs[i].count / 3) * count;
  }
}
void screenPass(Shader& s, const Target& t) { t.bind(); s.use(); }
}  // namespace

// Where the ground lies low, and so where water stands. Kept on this side too: feet splash in the same puddles.
namespace { constexpr int LOW_N = 512; std::vector<u8> gLow; }
static float lowAt(float x, float z) { float u = clampf((x / PUDDLE_SPAN + 0.5f) * LOW_N - 0.5f, 0, LOW_N - 1.001f), v = clampf((z / PUDDLE_SPAN + 0.5f) * LOW_N - 0.5f, 0, LOW_N - 1.001f); int i = int(u), j = int(v); float a = u - float(i), b = v - float(j); auto g = [&](int p, int q) { return float(gLow[size_t(q) * LOW_N + size_t(p)]) / 255.0f; }; return lerpf(lerpf(g(i, j), g(i + 1, j), a), lerpf(g(i, j + 1), g(i + 1, j + 1), a), b); }
float puddle(float x, float z, float wet) { if (wet <= 0 || !gWater || gLow.empty() || fabsf(x) > PUDDLE_SPAN * 0.5f || fabsf(z) > PUDDLE_SPAN * 0.5f) return 0; float level = lerpf(1.0f, 0.56f, wet); return smoothstepf(level, level + 0.035f, lowAt(x, z)); }
static void makePuddles() {
  gLow.resize(size_t(LOW_N) * LOW_N); auto h = [](int x, int y) { return hash1(x * 127 + y * 7919 + 5) * 0.5f + 0.5f; }; auto n2 = [&](float x, float y) { float X = floorf(x), Y = floorf(y), a = smooth01(x - X), b = smooth01(y - Y); int i = int(X), j = int(Y); return lerpf(lerpf(h(i, j), h(i + 1, j), a), lerpf(h(i, j + 1), h(i + 1, j + 1), a), b); };
  // a few that the picture wants: around the two men, where the cameras look past them, and in front of the trucks
  const float spot[][4] = {{1.9f, 1.5f, 1.35f, 0.62f}, {-2.2f, 0.7f, 1.15f, 0.60f}, {0.3f, -2.4f, 1.45f, 0.62f}, {-1.0f, 3.1f, 1.30f, 0.58f}, {3.9f, -1.6f, 1.20f, 0.56f}, {-4.4f, -2.3f, 1.70f, 0.60f}, {4.6f, 3.6f, 1.90f, 0.60f}, {-3.4f, 5.6f, 1.80f, 0.58f}, {0.8f, 6.6f, 1.60f, 0.55f}, {-6.8f, 1.8f, 2.00f, 0.58f}, {7.2f, 0.4f, 1.90f, 0.58f}, {1.6f, -6.4f, 2.10f, 0.60f}};
  for (int j = 0; j < LOW_N; j++) for (int i = 0; i < LOW_N; i++) {
    float x = ((float(i) + 0.5f) / LOW_N - 0.5f) * PUDDLE_SPAN, z = ((float(j) + 0.5f) / LOW_N - 0.5f) * PUDDLE_SPAN, wx = x + (n2(x * 0.9f + 40, z * 0.9f) - 0.5f) * 1.5f, wz = z + (n2(x * 0.9f, z * 0.9f + 70) - 0.5f) * 1.5f, f = 0.50f * n2(wx * 0.38f + 11, wz * 0.38f + 3) + 0.30f * n2(wx * 0.85f + 7, wz * 0.85f + 19) + 0.20f * n2(wx * 2.1f, wz * 2.1f + 31);
    f = 0.16f + f * 0.62f; for (auto& s : spot) { float dx = wx - s[0], dz = wz - s[1]; f += (s[3] - 0.22f) * expf(-(dx * dx * 1.35f + dz * dz * 0.8f) / (s[2] * s[2])); } gLow[size_t(j) * LOW_N + size_t(i)] = u8(sat(f) * 255);
  }
  glGenTextures(1, &gPuddles); glBindTexture(GL_TEXTURE_2D, gPuddles); glPixelStorei(GL_UNPACK_ALIGNMENT, 1); glTexImage2D(GL_TEXTURE_2D, 0, GL_R8, LOW_N, LOW_N, 0, GL_RED, GL_UNSIGNED_BYTE, gLow.data()); for (GLenum p : {GL_TEXTURE_MIN_FILTER, GL_TEXTURE_MAG_FILTER}) glTexParameteri(GL_TEXTURE_2D, p, GL_LINEAR); for (GLenum p : {GL_TEXTURE_WRAP_S, GL_TEXTURE_WRAP_T}) glTexParameteri(GL_TEXTURE_2D, p, GL_CLAMP_TO_EDGE);
}

void blank(int w, int h, GLuint target) { glBindFramebuffer(GL_FRAMEBUFFER, target); glViewport(0, 0, w, h); glDepthMask(GL_TRUE); glDisable(GL_SCISSOR_TEST); glClearColor(0, 0, 0, 1); glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT); }
mat4 viewProj(const Camera& c, float asp) { vec3 up{0, 1, 0}; if (c.roll != 0) up = rotate(axisAngle(normalize(c.at - c.eye), c.roll), up); return perspective(c.fov, asp, CAM_NEAR, CAM_FAR) * lookAt(c.eye, c.at, up); }
const Timing& timing() { return gTime; }
const Mesh& mesh(int m) { return gModels[size_t(m)].mesh; }
static bool gWantExtras = true;
bool phone() { return gQ.lite; }
void setQuality(const Quality& q) { const bool lite = gQ.lite; gQ = q; gQ.lite = lite; gQ.extras = q.extras && gWantExtras; gW = gH = 0; }
void setExtras(bool on) { gWantExtras = on; gQ.extras = on; }
bool loadMaterialFile(const char* p, u32 flags) { std::unordered_map<std::string, MaterialDef> d; if (!loadMaterials(p, d)) return false; for (auto& [n, m] : d) { m.flags |= flags; gDefs[n] = m; } return true; }
bool loadMaterialFolder(const char* folder) {
  const std::string at = folder; std::unordered_map<std::string, MaterialDef> d; if (!loadMaterials((std::string(plat::assetRoot()) + at + "materials.txt").c_str(), d)) return false;
  for (auto& [n, m] : d) { for (std::string* p : {&m.albedo, &m.normal, &m.orm, &m.emissive}) if (!p->empty() && p->find('/') == std::string::npos) *p = at + *p; m.flags |= MAT_OWN; gDefs[n] = m; } return true;
}

// A block of soft noise that repeats, N wide. It is made of slopes at the corners of a grid, not of heights: heights show as rows of round spots wherever a lamp shines through them.
static std::vector<u8> softBlock(int N) {
  std::vector<float> f(size_t(N) * N * N); float a = 1;
  for (int p = 4; p <= 16; p *= 2, a *= 0.5f) {
    std::vector<vec3> g(size_t(p) * p * p); for (size_t i = 0; i < g.size(); i++) { const int k = int(i) * 3 + p * 7919; g[i] = {hash1(k), hash1(k + 1), hash1(k + 2)}; }
    auto at = [&](int x, int y, int z, vec3 d) { return dot(g[(size_t(z % p) * p + y % p) * p + x % p], d); };
    for (int z = 0; z < N; z++) for (int y = 0; y < N; y++) for (int x = 0; x < N; x++) {
      const vec3 q = vec3{float(x), float(y), float(z)} * (float(p) / N) + vec3{0.5f, 0.5f, 0.5f}; const int X = int(q.x), Y = int(q.y), Z = int(q.z); const vec3 d = q - vec3{float(X), float(Y), float(Z)}; const float u = smooth01(d.x), v = smooth01(d.y), w = smooth01(d.z); float c[4];
      for (int k = 0; k < 4; k++) { const int b = k & 1, e = k >> 1; c[k] = lerpf(at(X, Y + b, Z + e, d - vec3{0, float(b), float(e)}), at(X + 1, Y + b, Z + e, d - vec3{1, float(b), float(e)}), u); }
      f[(size_t(z) * N + y) * N + x] += a * lerpf(lerpf(c[0], c[1], v), lerpf(c[2], c[3], v), w);
    }
  }
  float mean = 0, wide = 0; for (float k : f) mean += k / float(f.size()); for (float k : f) wide += (k - mean) * (k - mean) / float(f.size()); std::vector<u8> out; for (float k : f) out.push_back(u8(sat(0.5f + (k - mean) * 0.11f / sqrtf(wide)) * 255)); return out;
}
bool init(const Quality& q) {
  gQ = q; gWhite = solidTexture(255, 255, 255, 255); gFlat = solidTexture(128, 128, 255, 255); double t0 = plat::seconds();
  struct { Shader* s; const char *frag, *vert; } list[] = {{&sPerson, "person", nullptr}, {&sProp, "prop", nullptr}, {&sShPerson, "shadow", "shadow_person"}, {&sShProp, "shadow", "shadow_prop"}, {&sHalf, "halfdepth", "screen"}, {&sAo, "ao", "screen"}, {&sBeams, "beams", "screen"}, {&sBlur, "softblur", "screen"}, {&sLight, "lighting", "screen"},
    {&sSprite, "sprite", nullptr}, {&sDrop, "drop", nullptr}, {&sGlare, "glare", nullptr}, {&sTaa, "taa", "screen"}, {&sLens, "lens", "screen"}, {&sDown, "bloom_down", "screen"}, {&sUp, "bloom_up", "screen"}, {&sFinal, "final", "screen"}, {&sStamp, "stamp", nullptr}, {&sMark, "mark", nullptr}};
  bool ok = true; for (auto& e : list) if ((!q.lite || e.s == &sStamp || e.s == &sMark) && !e.s->load(e.frag, "", e.vert)) ok = false;      // the phone renderer brings its own
  if (!ok) return false;
  logf("shaders ready in %.2f s", plat::seconds() - t0); if (!q.lite) { gBones = floatTexture(BONE_W, MAX_PEOPLE * 2, nullptr); gBoneData.resize(size_t(BONE_W) * MAX_PEOPLE * 2 * 4); }
  if (!q.lite) { // drifting dust: a small block of soft noise that repeats
    const int N = 48; const std::vector<u8> v = softBlock(N);
    glGenTextures(1, &gNoise); glBindTexture(GL_TEXTURE_3D, gNoise); glPixelStorei(GL_UNPACK_ALIGNMENT, 1); glTexImage3D(GL_TEXTURE_3D, 0, GL_R8, N, N, N, 0, GL_RED, GL_UNSIGNED_BYTE, v.data()); for (GLenum p : {GL_TEXTURE_MIN_FILTER, GL_TEXTURE_MAG_FILTER}) glTexParameteri(GL_TEXTURE_3D, p, GL_LINEAR); for (GLenum p : {GL_TEXTURE_WRAP_S, GL_TEXTURE_WRAP_T, GL_TEXTURE_WRAP_R}) glTexParameteri(GL_TEXTURE_3D, p, GL_REPEAT);
  }
  const float quad[8] = {-1, -1, 1, -1, -1, 1, 1, 1}; glGenBuffers(1, &gQuad); glBindBuffer(GL_ARRAY_BUFFER, gQuad); glBufferData(GL_ARRAY_BUFFER, sizeof quad, quad, GL_STATIC_DRAW); glGenVertexArrays(3, gQuadVao); glGenBuffers(2, gQuadInst);
  for (int i = 0; i < 3; i++) { glBindVertexArray(gQuadVao[i]); glBindBuffer(GL_ARRAY_BUFFER, gQuad); glEnableVertexAttribArray(0); glVertexAttribPointer(0, 2, GL_FLOAT, GL_FALSE, 8, nullptr); if (i < 2) { glBindBuffer(GL_ARRAY_BUFFER, gQuadInst[i]); glBufferData(GL_ARRAY_BUFFER, 64, nullptr, GL_STREAM_DRAW); instanceAttribs(gQuadInst[i], i == 0 ? 3 : 2, i == 0 ? 48 : 32); } }
  if (!initStains()) return false; gGround.create(GROUND_SIZE, GROUND_SIZE, {GL_RGBA8}); clearGround(); makePuddles(); if (q.lite) return lite::init(); ensureShadows(); return glCheck("renderer start");
}

int addModel(const char* path) {
  if (gQ.lite) return lite::addModel(path, gDefs);
  Model m; if (!loadMesh(path, m.mesh)) { logf("model missing: %s", path); return -1; }
  bool person = m.mesh.skinned(); for (auto& s : m.mesh.subs) m.mats.push_back(material(s.material)); m.center = (m.mesh.bmin + m.mesh.bmax) * 0.5f; m.radius = length(m.mesh.bmax - m.mesh.bmin) * 0.5f;
  glGenVertexArrays(1, &m.vao); glGenVertexArrays(1, &m.shVao); GLuint b[5]; glGenBuffers(5, b); m.vbo = b[0]; m.ibo = b[1]; m.shIbo = b[2]; m.inst = b[3]; m.shInst = b[4];
  glBindVertexArray(m.vao); glBindBuffer(GL_ARRAY_BUFFER, m.vbo); glBufferData(GL_ARRAY_BUFFER, GLsizeiptr(m.mesh.verts.size() * sizeof(Vertex)), m.mesh.verts.data(), GL_STATIC_DRAW); vertexAttribs(person); glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, m.ibo); glBufferData(GL_ELEMENT_ARRAY_BUFFER, GLsizeiptr(m.mesh.indices.size() * 4), m.mesh.indices.data(), GL_STATIC_DRAW);
  if (!m.mesh.morphs.empty()) { glGenBuffers(1, &m.face); glBindBuffer(GL_ARRAY_BUFFER, m.face); m.faceD.assign(m.mesh.verts.size() * 2, vec3{}); glBufferData(GL_ARRAY_BUFFER, GLsizeiptr(m.faceD.size() * 12), m.faceD.data(), GL_DYNAMIC_DRAW); for (int k = 0; k < 2; k++) { GLuint at = k ? 12 : 7; glEnableVertexAttribArray(at); glVertexAttribPointer(at, 3, GL_FLOAT, GL_FALSE, 24, reinterpret_cast<const void*>(size_t(k) * 12)); } }
  glBindBuffer(GL_ARRAY_BUFFER, m.inst); glBufferData(GL_ARRAY_BUFFER, 256, nullptr, GL_STREAM_DRAW); instanceAttribs(m.inst, person ? 4 : 5, person ? int(sizeof(PersonInst)) : int(sizeof(PropInst)));
  std::vector<u32> li = lighten(m.mesh, person ? 0.024f : maxf(m.radius * 0.02f, 0.01f), m.mats); m.shCount = int(li.size()); glBindVertexArray(m.shVao); glBindBuffer(GL_ARRAY_BUFFER, m.vbo); vertexAttribs(person); glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, m.shIbo); glBufferData(GL_ELEMENT_ARRAY_BUFFER, GLsizeiptr(li.size() * 4), li.data(), GL_STATIC_DRAW);
  glBindBuffer(GL_ARRAY_BUFFER, m.shInst); glBufferData(GL_ARRAY_BUFFER, 256, nullptr, GL_STREAM_DRAW); instanceAttribs(m.shInst, person ? 1 : 4, person ? int(sizeof(ShPerson)) : int(sizeof(ShProp))); glBindVertexArray(0); return placeModel(std::move(m));
}
int keepMaterial(Mat&& m) { if (gMatFree.empty()) { gMats.push_back(std::move(m)); return int(gMats.size()) - 1; } const int i = gMatFree.back(); gMatFree.pop_back(); gMats[size_t(i)] = std::move(m); return i; }
void dropMaterial(int i) { gMats[size_t(i)] = Mat(); gMatFree.push_back(i); }
int placeModel(Model&& m) { if (gFree.empty()) { gModels.push_back(std::move(m)); return int(gModels.size()) - 1; } const int i = gFree.back(); gFree.pop_back(); gModels[size_t(i)] = std::move(m); return i; }
// Starts opening the pictures of one material and puts at most one of them on the graphics card. False: some are still missing.
static bool openPictures(const MaterialDef& d, bool& sent) {
  const struct { const std::string* p; u32 fl; } pic[4] = {{&d.albedo, TEX_SRGB}, {&d.normal, 0}, {&d.orm, 0}, {&d.emissive, TEX_SRGB}}; bool all = true;
  for (auto& q : pic) { if (q.p->empty() || gTex.count(*q.p + char('0' + q.fl))) continue; const std::string at = std::string(plat::assetRoot()) + *q.p; imageAhead(at.c_str()); if (!imageReady(at.c_str())) { all = false; continue; } if (gQ.lite) continue; if (sent) { all = false; continue; } tex(*q.p, q.fl, gWhite); sent = true; }
  return all;
}
bool ready(const char* prefix) { const size_t n = strlen(prefix); bool all = true, sent = false; for (auto& [name, d] : gDefs) if (name.compare(0, n, prefix) == 0) all &= openPictures(d, sent); return all && !sent; }
static std::vector<std::string> materialsOf(const char* model) {      // the names of its materials, without reading all of the file
  std::vector<std::string> out; FILE* f = fopen(model, "rb"); if (!f) return out; DfmHeader h; DfmSubmesh s;
  if (fread(&h, sizeof h, 1, f) == 1 && h.magic == DFM_MAGIC) for (u32 i = 0; i < h.numSubmeshes && i < 1024 && fread(&s, sizeof s, 1, f) == 1; i++) { s.material[47] = 0; out.push_back(s.material); } fclose(f); return out;
}
int openAhead(const char* model) {
  static std::string now; static std::vector<std::string> mats; if (now != model) { now = model; mats = gQ.lite ? lite::materialsOf(model) : materialsOf(model); }
  imagesNewFrame(); bool all = true, sent = false; for (auto& n : mats) if (auto d = gDefs.find(n); d != gDefs.end()) all &= openPictures(d->second, sent); return sent ? 1 : all ? 2 : 0;
}
void dropModel(int id) {
  if (id < 0 || id >= int(gModels.size())) return; if (gQ.lite) lite::dropModel(id);
  Model& m = gModels[size_t(id)]; std::vector<int> mine = m.mats; for (GLuint b : {m.vbo, m.ibo, m.shIbo, m.inst, m.shInst, m.face}) if (b) glDeleteBuffers(1, &b); for (GLuint v : {m.vao, m.shVao}) if (v) glDeleteVertexArrays(1, &v); m = Model(); gFree.push_back(id); if (gQ.lite) { for (int k : mine) dropMaterial(k); return; }
  auto uses = [](const Mat& a, GLuint t) { return a.alb == t || a.nrm == t || a.orm == t || a.emis == t; };
  for (int k : mine) {      // pictures nobody else needs
    bool other = false; for (auto& o : gModels) for (int j : o.mats) other = other || j == k; if (other) continue; Mat& a = gMats[size_t(k)]; const GLuint all[4] = {a.alb, a.nrm, a.orm, a.emis}; gMatIdx.erase(a.d.name); dropMaterial(k);
    for (GLuint t : all) { bool kept = !t; for (auto& o : gModels) for (int j : o.mats) kept = kept || uses(gMats[size_t(j)], t); for (int j : mine) kept = kept || uses(gMats[size_t(j)], t); auto it = gTex.begin(); while (it != gTex.end() && it->second != t) ++it; if (kept || it == gTex.end() || t == gWhite || t == gFlat) continue; glDeleteTextures(1, &t); gTex.erase(it); }
  }
}
void setStatic(const std::vector<Prop>& p) { gStatic = p; gStaticDirty = true; gStaticVersion++; }
void scatter(int model, const std::vector<vec4>& at) {
  if (model < 0 || at.empty()) return;
  std::vector<PropInst> v; std::vector<Prop> one; Rng r(77); for (auto& a : at) { PropInst i{}; quat q = yawQuat(r.range(0, TAU)) * axisAngle({1, 0, 0}, r.range(-0.6f, 0.6f)); rows(xyz(a), q, a.w, i.r0, i.r1, i.r2); float t = r.range(0.7f, 1.15f); i.tint[0] = t; i.tint[1] = t * 0.98f; i.tint[2] = t * 0.95f; i.tint[3] = 1; v.push_back(i); if (gQ.lite) { Prop p; p.model = model; p.pos = xyz(a); p.rot = q; p.scale = a.w; p.tint = {i.tint[0], i.tint[1], i.tint[2]}; one.push_back(p); } }
  gStaticVersion++; Scatter s{model, 0, int(v.size()), std::move(one)}; if (gQ.lite) { gScatter.push_back(std::move(s)); return; } glGenBuffers(1, &s.buf); glBindBuffer(GL_ARRAY_BUFFER, s.buf); glBufferData(GL_ARRAY_BUFFER, GLsizeiptr(v.size() * sizeof(PropInst)), v.data(), GL_STATIC_DRAW); gScatter.push_back(s);
}
void clearScatter() { for (auto& s : gScatter) glDeleteBuffers(1, &s.buf); gScatter.clear(); gStaticVersion++; }

void clearGround() { clearSpots(); glBindFramebuffer(GL_FRAMEBUFFER, gGround.fbo); glClearColor(0, 0, 0, 0); glClear(GL_COLOR_BUFFER_BIT); }
// Blood on the ground sinks in: a twentieth of it goes every two seconds, so that a drop is gone after about a minute. Scuffs and body prints stay.
float gBloodAt = 0, gBloodLeft = 0;      // when it was last made paler; for how many seconds there can still be any
void dryBlood(float time) {
  const float gone = time - gBloodAt; if (gone >= 0 && gone < 2) return; gBloodAt = time; if (gone < 0 || gBloodLeft <= 0) return; gBloodLeft -= 2;
  gGround.bind(); glDisable(GL_DEPTH_TEST); glEnable(GL_BLEND); glBlendEquation(GL_FUNC_ADD); glBlendFunc(GL_ZERO, GL_ONE_MINUS_SRC_COLOR); sMark.use(); sMark.v4("uAt", {0, 0, 5.2f, 5.2f}); sMark.f("uTurn", 0); sMark.v4("uAmount", {1 - expf(-minf(gone, 6) / 39), 0, 0, 0}); sMark.i("uShape", 2); glBindVertexArray(gQuadVao[2]); glDrawArrays(GL_TRIANGLE_STRIP, 0, 4); glDisable(GL_BLEND);
}
void wound(int who, int model, vec3 at, float radius, vec4 amt, float seed, float drip) {
  if (model < 0) return;
  Model& m = gModels[size_t(model)]; gWounds.bind(); glDisable(GL_DEPTH_TEST); glDisable(GL_CULL_FACE); glEnable(GL_BLEND); glBlendEquation(GL_FUNC_ADD); glBlendFunc(GL_ONE, GL_ONE); sStamp.use(); sStamp.v3("uAt", at); sStamp.f("uRadius", radius); sStamp.f("uSeed", seed); sStamp.f("uDrip", drip); sStamp.v4("uAmount", amt); vec3 eye = eyeOf(m); sStamp.v4("uEye", {fabsf(eye.x), eye.y, eye.z, 0.0165f}); glBindVertexArray(m.shVao); glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, m.ibo);
  for (size_t i = 0; i < m.mesh.subs.size(); i++) { const Mat& mt = gMats[size_t(m.mats[i])]; if (mt.part < 0) continue; sStamp.v4("uCell", {1.0f / WOUND_PARTS, 0.5f, mt.part / WOUND_PARTS, float(who) * 0.5f}); glDrawElements(GL_TRIANGLES, GLsizei(m.mesh.subs[i].count), GL_UNSIGNED_INT, (void*)(size_t(m.mesh.subs[i].first) * 4)); }
  glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, m.shIbo); glDisable(GL_BLEND);
}
void groundMark(float x, float z, float hw, float hl, float turn, vec4 amt, int shape, float seed) {
  if (amt.x > 0) gBloodLeft = 120;
  gGround.bind(); glDisable(GL_DEPTH_TEST); glEnable(GL_BLEND); glBlendEquation(GL_FUNC_ADD); glBlendFunc(GL_ONE, GL_ONE_MINUS_SRC_COLOR); sMark.use(); sMark.v4("uAt", {x, z, hw, hl}); sMark.f("uTurn", turn); sMark.v4("uAmount", amt); sMark.i("uShape", shape); sMark.f("uSeed", seed); glBindVertexArray(gQuadVao[2]); glDrawArrays(GL_TRIANGLE_STRIP, 0, 4); glDisable(GL_BLEND);
}

void draw(const Frame& f, int w, int h, GLuint target) {
  gDistance = f.look.distance;
  imagesNewFrame(); dryBlood(f.time); paintStains(f.time);
  if (gQ.lite) { lite::draw(f, w, h, target); return; }
  double t0 = plat::seconds(); gTime = Timing(); ensureSize(w, h); gTime.w = gW; gTime.h = gH; ensureShadows(); gFrame++; bool cut = f.cut || !gHistValid; float asp = float(w) / h; float frame = float(gFrame);
  // ---- camera
  vec3 fwd = normalize(f.cam.at - f.cam.eye), up{0, 1, 0}; if (f.cam.roll != 0) up = rotate(axisAngle(fwd, f.cam.roll), up); vec3 right = normalize(cross(fwd, up)); up = cross(right, fwd); float th = tanf(f.cam.fov * 0.5f); vec3 rayX = right * (th * asp), rayY = up * th;
  mat4 vp = viewProj(f.cam, asp), prevVP = cut ? vp : gPrevVP; auto halton = [](int i, int b) { float r = 0, k = 1; while (i > 0) { k /= b; r += k * (i % b); i /= b; } return r; }; int ji = gFrame % 8 + 1; mat4 jm; jm.m[12] = (halton(ji, 2) - 0.5f) * 2.0f / gW; jm.m[13] = (halton(ji, 3) - 0.5f) * 2.0f / gH; mat4 vpj = jm * vp; vec2 nf{CAM_NEAR, CAM_FAR};
  auto rays = [&](Shader& s) { s.v3("uRayX", rayX); s.v3("uRayY", rayY); s.v3("uRayZ", fwd); s.f("uFrame", frame); s.v2("uNearFar", nf); s.v3("uEye", f.cam.eye); s.f("uTime", f.time); };
  // ---- people: bones to the graphics card
  int np = int(f.people.size()) < MAX_PEOPLE ? int(f.people.size()) : MAX_PEOPLE; std::vector<vec3> centers(static_cast<size_t>(np));
  for (int i = 0; i < np; i++) {
    const Person& p = f.people[size_t(i)]; const Mesh& m = gModels[size_t(p.model)].mesh; float* row = &gBoneData[size_t(i) * 2 * BONE_W * 4]; int nb = int(m.invBind.size()) < NUM_BONES ? int(m.invBind.size()) : NUM_BONES;
    for (int b = 0; b < nb; b++) { quat q = p.bones[b].q * m.invBind[size_t(b)].q; vec3 t = p.bones[b].p + rotate(p.bones[b].q, m.invBind[size_t(b)].p * p.scale); rows(t, q, p.scale, row + b * 12, row + b * 12 + 4, row + b * 12 + 8); }
    auto& pv = gPrev[p.key]; if (cut || pv.size() != size_t(BONE_W) * 4) pv.assign(row, row + BONE_W * 4);
    memcpy(row + BONE_W * 4, pv.data(), size_t(BONE_W) * 16); memcpy(pv.data(), row, size_t(BONE_W) * 16); centers[size_t(i)] = p.bones[B_PELVIS].p; if (p.morphs || gModels[size_t(p.model)].faceOn) updateFace(gModels[size_t(p.model)], p.morphs);
  }
  if (np) { glActiveTexture(GL_TEXTURE0); glBindTexture(GL_TEXTURE_2D, gBones); glPixelStorei(GL_UNPACK_ALIGNMENT, 4); glTexSubImage2D(GL_TEXTURE_2D, 0, 0, 0, BONE_W, np * 2, GL_RGBA, GL_FLOAT, gBoneData.data()); }
  // ---- shadows
  placeSun(f.sky, f.cam.at); const bool day = gSun.on; int nl = int(f.lights.size()) < MAX_LIGHTS ? int(f.lights.size()) : MAX_LIGHTS; u64 hash = u64(nl); auto mix = [&](float v) { u32 b; memcpy(&b, &v, 4); hash = hash * 1099511628211ull ^ b; };
  if (day) { hash = 77; for (float v : {gSun.dir.x, gSun.dir.y, gSun.dir.z, gSun.at[0].x, gSun.at[0].z}) mix(v); } else for (int i = 0; i < nl; i++) { const Light& l = f.lights[size_t(i)]; if (l.moves || !l.shadow) continue; for (float v : {l.pos.x, l.pos.y, l.pos.z, l.dir.x, l.dir.y, l.dir.z}) mix(v); } if (hash != gLightHash) { gLightHash = hash; gStaticDirty = true; }
  int sw = gShTile * SHADOW_COLS, sh = gShTile / 2 * SHADOW_ROWS; glEnable(GL_DEPTH_TEST); glDepthFunc(GL_LEQUAL); glDepthMask(GL_TRUE); glDisable(GL_BLEND); glDisable(GL_CULL_FACE); glViewport(0, 0, sw, sh); glEnable(GL_POLYGON_OFFSET_FILL); glPolygonOffset(1.5f, 2.0f);
  if (gStaticDirty) {
    gStaticDirty = false; glBindFramebuffer(GL_FRAMEBUFFER, gStaticFbo); glClear(GL_DEPTH_BUFFER_BIT); sShProp.use(); setLights(sShProp, f.lights);
    for (size_t k = 0; k < gModels.size(); k++) { std::vector<ShProp> v; for (auto& p : gStatic) if (p.model == int(k) && p.shadow) for (int i = 0, all = day ? 2 : nl; i < all; i++) { const vec3 mid = p.pos + rotate(p.rot, gModels[k].center * p.scale); if (day ? !inSquare(i, mid, gModels[k].radius * p.scale) : p.light == i || !f.lights[size_t(i)].shadow || f.lights[size_t(i)].moves || !inCone(f.lights[size_t(i)], mid, gModels[k].radius * p.scale)) continue; ShProp s{}; rows(p.pos, p.rot, p.scale, s.r0, s.r1, s.r2); s.a[0] = float(i); s.a[1] = float(i); v.push_back(s); }
      if (v.empty()) continue;
      glBindVertexArray(gModels[k].shVao); glBindBuffer(GL_ARRAY_BUFFER, gModels[k].shInst); glBufferData(GL_ARRAY_BUFFER, GLsizeiptr(v.size() * sizeof(ShProp)), v.data(), GL_STREAM_DRAW); glDrawElementsInstanced(GL_TRIANGLES, gModels[k].shCount, GL_UNSIGNED_INT, nullptr, GLsizei(v.size())); }
  }
  glBindFramebuffer(GL_READ_FRAMEBUFFER, gStaticFbo); glBindFramebuffer(GL_DRAW_FRAMEBUFFER, gShadowFbo); glBlitFramebuffer(0, 0, sw, sh, 0, 0, sw, sh, GL_DEPTH_BUFFER_BIT, GL_NEAREST); glBindFramebuffer(GL_FRAMEBUFFER, gShadowFbo);
  sShPerson.use(); setLights(sShPerson, f.lights); sShPerson.tex("uBones", 0, gBones);
  for (size_t k = 0; k < gModels.size(); k++) { if (!gModels[k].mesh.skinned()) continue; std::vector<ShPerson> v; for (int i = 0; i < np; i++) { const Person& p = f.people[size_t(i)]; if (p.model != int(k) || !p.shadow) continue; for (int l = 0, all = day ? 2 : nl; l < all; l++) if (day ? inSquare(l, centers[size_t(i)], 1.1f * p.scale) : f.lights[size_t(l)].power > 0 && f.lights[size_t(l)].shadow && inCone(f.lights[size_t(l)], centers[size_t(i)], 1.1f * p.scale)) v.push_back({{float(i * 2), float(l), float(l), 0}}); }
    if (v.empty()) continue;
    glBindVertexArray(gModels[k].shVao); glBindBuffer(GL_ARRAY_BUFFER, gModels[k].shInst); glBufferData(GL_ARRAY_BUFFER, GLsizeiptr(v.size() * sizeof(ShPerson)), v.data(), GL_STREAM_DRAW); glDrawElementsInstanced(GL_TRIANGLES, gModels[k].shCount, GL_UNSIGNED_INT, nullptr, GLsizei(v.size())); gTime.draws++; gTime.tris += gModels[k].shCount / 3 * int(v.size()); }
  glDisable(GL_POLYGON_OFFSET_FILL);
  // ---- solid things
  gG.bind(); const float zero[4] = {0, 0, 0, 0}; for (int i = 0; i < 4; i++) glClearBufferfv(GL_COLOR, i, zero); const float one = 1; glClearBufferfv(GL_DEPTH, 0, &one);
  sPerson.use(); rays(sPerson); sPerson.m4("uVP", vpj); sPerson.m4("uVPNow", vp); sPerson.m4("uVPPrev", prevVP); sPerson.tex("uBones", 4, gBones); sPerson.tex("uWounds", 3, gWounds.color[0]);
  for (size_t k = 0; k < gModels.size(); k++) { if (!gModels[k].mesh.skinned()) continue; std::vector<PersonInst> v; for (int i = 0; i < np; i++) { const Person& p = f.people[size_t(i)]; if (p.model != int(k) || p.fade <= 0.01f) continue; vec3 d = centers[size_t(i)] - f.cam.eye; if (dot(d, fwd) < -1.2f) continue; v.push_back({{float(i * 2), float(i * 2 + 1), p.fade, p.scale}, {p.tint.x, p.tint.y, p.tint.z, p.sweat}, {p.jiggle.x, p.jiggle.y, p.jiggle.z, float(p.wounds)}, {p.dust, p.glow, p.aura, 0}}); }
    if (v.empty()) continue;
    glBindVertexArray(gModels[k].vao); glBindBuffer(GL_ARRAY_BUFFER, gModels[k].inst); glBufferData(GL_ARRAY_BUFFER, GLsizeiptr(v.size() * sizeof(PersonInst)), v.data(), GL_STREAM_DRAW); drawModel(gModels[k], int(v.size()), true, sPerson); }
  sProp.use(); rays(sProp); sProp.m4("uVP", vpj); sProp.m4("uVPNow", vp); sProp.m4("uVPPrev", prevVP); sProp.tex("uGround", 3, gGround.color[0]); sProp.tex("uPuddles", 4, gPuddles); sProp.f("uWet", f.look.wet); sProp.f("uBefore", cut ? f.time : gBefore); gBefore = f.time; vec3 side1 = normalize(cross(fwd + right * (th * asp), up)), side2 = normalize(cross(up, fwd - right * (th * asp)));
  for (size_t k = 0; k < gModels.size(); k++) { if (gModels[k].mesh.skinned()) continue; std::vector<PropInst> v; auto add = [&](const Prop& p) { if (p.model != int(k) || p.fade <= 0.01f) return; float r = gModels[k].radius * p.scale; vec3 c = p.pos + rotate(p.rot, gModels[k].center * p.scale) - f.cam.eye; if (dot(c, fwd) < -r || dot(c, side1) > r || dot(c, side2) > r) return; PropInst i{}; rows(p.pos, p.rot, p.scale, i.r0, i.r1, i.r2); i.tint[0] = p.tint.x; i.tint[1] = p.tint.y; i.tint[2] = p.tint.z; i.tint[3] = p.fade; i.misc[0] = p.glow; i.misc[1] = p.liquid; v.push_back(i); };
    for (auto& p : gStatic) add(p);
    for (auto& p : f.props) add(p);
    if (v.empty()) continue;
    glBindVertexArray(gModels[k].vao); glBindBuffer(GL_ARRAY_BUFFER, gModels[k].inst); glBufferData(GL_ARRAY_BUFFER, GLsizeiptr(v.size() * sizeof(PropInst)), v.data(), GL_STREAM_DRAW); drawModel(gModels[k], int(v.size()), false, sProp); }
  for (auto& s : gScatter) { Model& m = gModels[size_t(s.model)]; glBindVertexArray(m.vao); instanceAttribs(s.buf, 5, sizeof(PropInst), false); drawModel(m, s.count, false, sProp); instanceAttribs(m.inst, 5, sizeof(PropInst), false); }
  glBindFramebuffer(GL_FRAMEBUFFER, gAlbedoFbo); glViewport(0, 0, gW, gH); drawSpots(vpj, gH, {0.50f, 0.15f, 0.13f});
  // ---- soft effects at half size
  glDisable(GL_DEPTH_TEST); glDepthMask(GL_FALSE);
  screenPass(sHalf, gHalf); rays(sHalf); sHalf.tex("uDepth", 0, gG.depth); sHalf.tex("uG1", 1, gG.color[1]); drawFullscreen();
  screenPass(sAo, gAo[0]); rays(sAo); sAo.tex("uHalf", 0, gHalf.color[0]); sAo.i("uSamples", gQ.aoSamples); sAo.f("uRadius", 0.42f); sAo.f("uPixelScale", gHalf.h / (2 * th)); drawFullscreen();
  screenPass(sBeams, gBeam[0]); rays(sBeams); setLights(sBeams, f.lights); sBeams.tex("uHalf", 0, gHalf.color[0]); sBeams.tex("uNoise", 1, gNoise, GL_TEXTURE_3D); sBeams.tex("uShadow", 2, gShadowDepth); sBeams.i("uSteps", gQ.beamSteps); sBeams.f("uDust", f.look.dust * 0.034f); if (gQ.extras) drawFullscreen(); else { glClearColor(0, 0, 0, 1); glClear(GL_COLOR_BUFFER_BIT); }
  sBlur.use(); sBlur.tex("uHalf", 1, gHalf.color[0]); for (int k = 0; k < 2; k++) { gAo[k ? 0 : 1].bind(); sBlur.v2("uDir", k ? vec2{0, 1} : vec2{1, 0}); sBlur.tex("uTex", 0, gAo[k].color[0]); drawFullscreen(); gBeam[k ? 0 : 1].bind(); sBlur.tex("uTex", 0, gBeam[k].color[0]); drawFullscreen(); }
  // ---- light it
  vec3 bounce; for (int i = 0; i < nl; i++) bounce += f.lights[size_t(i)].color * (f.lights[size_t(i)].power / 64.0f); bounce = bounce * (0.020f * f.look.bounce);
  screenPass(sLight, gHdr); rays(sLight); setLights(sLight, f.lights); sLight.tex("uG0", 0, gG.color[0]); sLight.tex("uG1", 1, gG.color[1]); sLight.tex("uG2", 2, gG.color[2]); sLight.tex("uDepth", 3, gG.depth); sLight.tex("uHalf", 4, gHalf.color[0]); sLight.tex("uAo", 5, gAo[0].color[0]); sLight.tex("uBeams", 6, gBeam[0].color[0]); sLight.tex("uShadow", 7, gShadowDepth); sLight.tex("uOld", 8, gHist[gHistIdx].color[0]); sLight.m4("uVPNow", vp); sLight.m4("uVPPrev", prevVP); sLight.f("uSsr", gQ.extras && !cut && f.look.wet > 0 ? 1.0f : 0.0f);
  sLight.i("uTaps", gQ.shadowTaps); { vec4 a[MAX_GLOWS], b[MAX_GLOWS]; int n = int(f.glows.size()) < MAX_GLOWS ? int(f.glows.size()) : MAX_GLOWS; for (int i = 0; i < n; i++) { a[i] = V4(f.glows[size_t(i)].pos, f.glows[size_t(i)].radius); b[i] = V4(f.glows[size_t(i)].color, 0); } sLight.i("uNumGlows", n); if (n) { sLight.v4a("uGlowPos", a, n); sLight.v4a("uGlowCol", b, n); } }
  const Night night = nightOf(f); sLight.v3("uSky", f.sky.over); sLight.v3("uBounce", bounce * night.soil); sLight.v3("uFlareDir", normalize(f.flareDir)); sLight.v3("uFlareCol", f.flareColor); sLight.v3("uMoon", night.moon); sLight.v3("uMoonDir", night.moonDir); sLight.v3("uTop", f.sky.top); sLight.v3("uHorizon", f.sky.horizon); sLight.v3("uRim", f.sky.rim); sLight.v4("uAir", night.far); sLight.v4("uMore", night.more); sLight.f("uStars", f.look.stars); drawFullscreen();
  // ---- dust and drops
  if (!f.sprites.empty()) {
    std::vector<Sprite> sp = f.sprites; std::sort(sp.begin(), sp.end(), [&](const Sprite& a, const Sprite& b) { return dot(a.pos - f.cam.eye, fwd) > dot(b.pos - f.cam.eye, fwd); }); std::vector<float> v; v.reserve(sp.size() * 12);
    for (auto& s : sp) for (float x : {s.pos.x, s.pos.y, s.pos.z, s.size, s.color.x, s.color.y, s.color.z, s.alpha, s.stretch.x, s.stretch.y, s.stretch.z, float(s.kind) + clampf(s.turn - floorf(s.turn), 0, 0.999f)}) v.push_back(x);
    glBindFramebuffer(GL_FRAMEBUFFER, gHdrDepthFbo); glViewport(0, 0, gW, gH); glEnable(GL_DEPTH_TEST); glEnable(GL_BLEND); glBlendEquation(GL_FUNC_ADD); glBlendFunc(GL_ONE, GL_ONE_MINUS_SRC_ALPHA); sSprite.use(); setLights(sSprite, f.lights); sSprite.tex("uShadow", 2, gShadowDepth); sSprite.tex("uHalf", 0, gHalf.color[0]); sSprite.m4("uVP", vpj); sSprite.v3("uEye", f.cam.eye); sSprite.v3("uCamR", right); sSprite.v3("uCamU", up); sSprite.f("uTime", f.time); sSprite.v2("uInvSize", {1.0f / gW, 1.0f / gH});
    glBindVertexArray(gQuadVao[0]); glBindBuffer(GL_ARRAY_BUFFER, gQuadInst[0]); glBufferData(GL_ARRAY_BUFFER, GLsizeiptr(v.size() * 4), v.data(), GL_STREAM_DRAW); glDrawArraysInstanced(GL_TRIANGLE_STRIP, 0, 4, GLsizei(sp.size())); glDisable(GL_BLEND); glDisable(GL_DEPTH_TEST);
  }
  // ---- steady it, focus it
  vec2 px{1.0f / gW, 1.0f / gH}; int cur = gHistIdx ^ 1; screenPass(sTaa, gHist[cur]); rays(sTaa); sTaa.tex("uNow", 0, gHdr.color[0]); sTaa.tex("uOld", 1, gHist[gHistIdx].color[0]); sTaa.tex("uVel", 2, gG.color[3]); sTaa.tex("uDepth", 3, gG.depth); sTaa.v2("uPx", px); sTaa.f("uBlend", cut ? 1.0f : 0.09f); drawFullscreen(); gHistIdx = cur; gHistValid = true; gPrevVP = vp;
  screenPass(sLens, gLens); rays(sLens); sLens.tex("uTex", 0, gHist[cur].color[0]); sLens.tex("uHalf", 1, gHalf.color[0]); sLens.tex("uVel", 2, gG.color[3]); sLens.v2("uPx", px); sLens.f("uFocus", f.cam.focus); const bool lens = gQ.lens && gQ.extras; sLens.f("uAperture", lens ? f.cam.aperture : 0); sLens.f("uShutter", lens && !cut ? f.look.shutter : 0); sLens.f("uMaxBlur", 0.011f); drawFullscreen();
  // ---- blood and water in the air: here, where no older picture is mixed in, because a drop is gone again after a few of them
  if (!f.drops.empty()) {
    glBindFramebuffer(GL_FRAMEBUFFER, gLensDepthFbo); glViewport(0, 0, gW, gH); glEnable(GL_DEPTH_TEST); glEnable(GL_BLEND); glBlendEquation(GL_FUNC_ADD); glBlendFunc(GL_ONE, GL_ONE_MINUS_SRC_ALPHA); sDrop.use(); setLights(sDrop, f.lights); sDrop.tex("uShadow", 2, gShadowDepth); sDrop.m4("uVP", vp); sDrop.v3("uEye", f.cam.eye); sDrop.f("uExposure", f.look.exposure); sDrop.f("uLines", float(gH));
    glBindVertexArray(gQuadVao[0]); glBindBuffer(GL_ARRAY_BUFFER, gQuadInst[0]); glBufferData(GL_ARRAY_BUFFER, GLsizeiptr(f.drops.size() * sizeof(Drop)), f.drops.data(), GL_STREAM_DRAW); glDrawArraysInstanced(GL_TRIANGLE_STRIP, 0, 4, GLsizei(f.drops.size())); glDisable(GL_BLEND); glDisable(GL_DEPTH_TEST); gTime.draws++; gTime.tris += int(f.drops.size()) * 2;
  }
  // ---- lamps that look straight at the camera
  { std::vector<float> v; for (int i = 0; i < nl; i++) { const Light& l = f.lights[size_t(i)]; if (l.power <= 0) continue; vec3 d = normalize(l.dir), r = rightOf(d); for (int k = -1; k <= (l.gap > 0 ? 1 : -1); k += 2) { vec3 p = l.pos + r * (l.gap * 0.5f * k); vec3 e = f.cam.eye - p; float dist = length(e), c = dot(e, d) / maxf(dist, 0.1f); if (c <= 0.05f) continue; float s = powf(c, 5.0f) * minf(l.power / 26.0f, l.width < 0 ? 1.2f : 2.0f) / (1.0f + dist * 0.045f); for (float x : {p.x, p.y, p.z, 0.10f + 0.34f * s, l.color.x * s * 3.4f, l.color.y * s * 3.4f, l.color.z * s * 3.4f, 0.0f}) v.push_back(x); } }
    if (!v.empty() && gQ.extras) { gLens.bind(); glEnable(GL_BLEND); glBlendEquation(GL_FUNC_ADD); glBlendFunc(GL_ONE, GL_ONE); sGlare.use(); sGlare.m4("uVP", vp); sGlare.tex("uHalf", 0, gHalf.color[0]); sGlare.f("uAspect", asp); glBindVertexArray(gQuadVao[1]); glBindBuffer(GL_ARRAY_BUFFER, gQuadInst[1]); glBufferData(GL_ARRAY_BUFFER, GLsizeiptr(v.size() * 4), v.data(), GL_STREAM_DRAW); glDrawArraysInstanced(GL_TRIANGLE_STRIP, 0, 4, GLsizei(v.size() / 8)); glDisable(GL_BLEND); } }
  // ---- bloom
  GLuint src = gLens.color[0]; vec2 sp{px}; int first = 1; for (auto& b : gBloom) { screenPass(sDown, b); sDown.tex("uTex", 0, src); sDown.v2("uPx", sp); sDown.f("uFirst", first ? 1.0f : 0.0f); first = 0; drawFullscreen(); src = b.color[0]; sp = {1.0f / b.w, 1.0f / b.h}; }
  glEnable(GL_BLEND); glBlendEquation(GL_FUNC_ADD); glBlendFunc(GL_ONE, GL_ONE); for (int i = 5; i >= 0; i--) { screenPass(sUp, gBloom[i]); sUp.tex("uTex", 0, gBloom[i + 1].color[0]); sUp.v2("uPx", {1.0f / gBloom[i + 1].w, 1.0f / gBloom[i + 1].h}); sUp.f("uGain", 0.85f); drawFullscreen(); } glDisable(GL_BLEND);
  // ---- the film
  glBindFramebuffer(GL_FRAMEBUFFER, target); glViewport(0, 0, w, h); sFinal.use(); rays(sFinal); sFinal.tex("uTex", 0, gLens.color[0]); sFinal.tex("uBloom", 1, gBloom[0].color[0]); const Look& L = f.look; sFinal.f("uExposure", L.exposure); sFinal.f("uBloomK", gQ.extras ? L.bloom : 0); sFinal.f("uSaturation", L.saturation); sFinal.f("uVignette", L.vignette); sFinal.f("uGrain", L.grain); sFinal.f("uRead", L.read); sFinal.f("uFade", L.fade); sFinal.f("uBars", L.bars); sFinal.v2("uHurt", {L.hurt, L.hurtR < 0 ? L.hurt : L.hurtR}); sFinal.f("uPunch", gQ.extras ? L.blur : 0); sFinal.f("uAspect", asp); sFinal.f("uGlass", L.glass); sFinal.v2("uGlassAt", {L.glassAt.x, 1 - L.glassAt.y}); sFinal.v2("uPx", px); drawFullscreen();
  glDepthMask(GL_TRUE); gTime.ms = float((plat::seconds() - t0) * 1000);
}
}  // namespace gfx
