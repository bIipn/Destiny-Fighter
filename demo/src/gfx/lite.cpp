#include "gfx/lite_parts.h"
#include <algorithm>
#include <cstring>
#include "platform/platform.h"

namespace gfx::lite {
std::vector<Lamp> gLamps; GLuint gClouds = 0; LastPicture gLast; bool gSunny = false;
namespace {
Shaders sSky; Shader sSprite, sDrop, sHaze, sGlow, sStar, sDown, sUp, sFinal, sFinalBlur, sFinalGlass; GLuint gPaint = 0, gPaintColor = 0, gPaintDepth = 0, gDots = 0, gDotBuf = 0, gStars = 0, gStarBuf = 0; Target gScene, gHaze, gSmall[4], gWide[3]; int gW = 0, gH = 0, gFrameNo = 0;      // gPaint: the picture with four samples per pixel. gSmall: what glows, a quarter as wide and smaller; gWide: the same, spread out
std::unordered_map<const Shader*, int> gTold;

void ensureSize(int w, int h) {
  if (w == gW && h == gH) return;
  gW = w; gH = h; gLast.ok = false; if (gPaint) { glDeleteFramebuffers(1, &gPaint); glDeleteRenderbuffers(1, &gPaintColor); glDeleteRenderbuffers(1, &gPaintDepth); }
  GLint most = 4; glGetIntegerv(GL_MAX_SAMPLES, &most); int samples = most < 4 ? most : 4; auto buffer = [&](GLenum format) { GLuint r; glGenRenderbuffers(1, &r); glBindRenderbuffer(GL_RENDERBUFFER, r); glRenderbufferStorageMultisample(GL_RENDERBUFFER, samples, format, w, h); return r; };
  gPaintColor = buffer(GL_RGBA8); gPaintDepth = buffer(GL_DEPTH_COMPONENT24); glGenFramebuffers(1, &gPaint); glBindFramebuffer(GL_FRAMEBUFFER, gPaint); glFramebufferRenderbuffer(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_RENDERBUFFER, gPaintColor); glFramebufferRenderbuffer(GL_FRAMEBUFFER, GL_DEPTH_ATTACHMENT, GL_RENDERBUFFER, gPaintDepth);
  if (glCheckFramebufferStatus(GL_FRAMEBUFFER) != GL_FRAMEBUFFER_COMPLETE) logf("the picture %dx%d with %d samples is not usable", w, h, samples);
  gScene.create(w, h, {GL_RGBA8}); int a = (w + 3) / 4, b = (h + 3) / 4; for (int i = 0; i < 4; i++) { gSmall[i].create(a, b, {GL_RGBA8}); if (i < 3) gWide[i].create(a, b, {GL_RGBA8}); a = (a + 1) / 2; b = (b + 1) / 2; } logf("phone picture %dx%d, %d samples", w, h, samples);
}
View look(const Frame& f, float asp, int columns, int lines) {
  View v; v.f = &f; v.asp = asp; v.columns = columns; v.lines = lines; v.eye = f.cam.eye; v.fwd = normalize(f.cam.at - f.cam.eye); vec3 up{0, 1, 0}; if (f.cam.roll != 0) up = rotate(axisAngle(v.fwd, f.cam.roll), up); v.right = normalize(cross(v.fwd, up)); v.up = cross(v.right, v.fwd); v.th = tanf(f.cam.fov * 0.5f); v.rayX = v.right * (v.th * asp); v.rayY = v.up * v.th; v.vp = viewProj(f.cam, asp);
  v.side[0] = normalize(cross(v.fwd + v.rayX, v.up)); v.side[1] = normalize(cross(v.up, v.fwd - v.rayX)); v.side[2] = normalize(cross(v.right, v.fwd + v.rayY)); v.side[3] = normalize(cross(v.fwd - v.rayY, v.right));
  for (auto& l : gLamps) v.bounce += l.color * (l.power / 64.0f); v.bounce = v.bounce * (0.020f * f.look.bounce); return v;
}
void takeLamps(const Frame& f) {
  gLamps.clear();
  for (auto& l : f.lights) {
    if (gLamps.size() >= MAX_LIGHTS) break;
    Lamp o; o.pos = l.pos; o.dir = normalize(l.dir); o.right = rightOf(o.dir) * (1 / l.spread); o.up = cross(o.dir, o.right); o.color = l.color; o.power = maxf(l.power, 0); o.half = l.gap * 0.5f * l.spread; o.width = l.width; o.shadow = l.shadow; o.moves = l.moves; if (f.sky.sunPower > 1 && o.power < 6) o.power = 0;      // headlights left on at noon light nothing
    o.key = 1469598103934665603ull; for (float x : {o.pos.x, o.pos.y, o.pos.z, o.dir.x, o.dir.y, o.dir.z, o.half, o.width, l.spread}) { u32 b; memcpy(&b, &x, 4); o.key = (o.key ^ b) * 1099511628211ull; } gLamps.push_back(o);
  }
}

void sky(const View& v) { Shader& s = sSky.now(); begin(s, v, false); rays(s, v); s.f("uStars", v.f->look.stars); s.f("uTime", v.f->time); s.tex("uNoise", 3, gClouds); glDepthMask(GL_FALSE); drawFullscreen(); drawn(1); glDepthMask(GL_TRUE); }
void sprites(const View& v) {
  const Frame& f = *v.f; if (f.sprites.empty()) return;
  std::vector<Sprite> sp; for (auto& s : f.sprites) if (dot(s.pos - v.eye, v.fwd) > 0.1f) sp.push_back(s); if (sp.empty()) return; std::sort(sp.begin(), sp.end(), [&](const Sprite& a, const Sprite& b) { return dot(a.pos - v.eye, v.fwd) > dot(b.pos - v.eye, v.fwd); });
  std::vector<float> d; d.reserve(sp.size() * 12); for (auto& s : sp) for (float x : {s.pos.x, s.pos.y, s.pos.z, s.size, s.color.x, s.color.y, s.color.z, s.alpha, s.stretch.x, s.stretch.y, s.stretch.z, float(s.kind) + clampf(s.turn - floorf(s.turn), 0, 0.999f)}) d.push_back(x);
  glDepthMask(GL_FALSE); glDisable(GL_CULL_FACE); glEnable(GL_BLEND); glBlendEquation(GL_FUNC_ADD); glBlendFuncSeparate(GL_ONE, GL_ONE_MINUS_SRC_ALPHA, GL_ZERO, GL_ONE); begin(sSprite, v, true); sSprite.v3("uCamR", v.right); sSprite.v3("uCamU", v.up); sSprite.f("uLines", float(v.lines)); sSprite.tex("uNoise", 3, gClouds);
  glBindVertexArray(gDots); glBindBuffer(GL_ARRAY_BUFFER, gDotBuf); glBufferData(GL_ARRAY_BUFFER, GLsizeiptr(d.size() * 4), d.data(), GL_STREAM_DRAW); glDrawArraysInstanced(GL_TRIANGLE_STRIP, 0, 4, GLsizei(sp.size())); drawn(int(sp.size()) * 2); glDisable(GL_BLEND); glDepthMask(GL_TRUE);
}

void drops(const View& v) {                                     // blood and water in the air
  const auto& d = v.f->drops; if (d.empty()) return;
  glDepthMask(GL_FALSE); glDisable(GL_CULL_FACE); glEnable(GL_BLEND); glBlendEquation(GL_FUNC_ADD); glBlendFuncSeparate(GL_ONE, GL_ONE_MINUS_SRC_ALPHA, GL_ZERO, GL_ONE); begin(sDrop, v, true); sDrop.f("uLines", float(v.lines));
  glBindVertexArray(gDots); glBindBuffer(GL_ARRAY_BUFFER, gDotBuf); glBufferData(GL_ARRAY_BUFFER, GLsizeiptr(d.size() * sizeof(Drop)), d.data(), GL_STREAM_DRAW); glDrawArraysInstanced(GL_TRIANGLE_STRIP, 0, 4, GLsizei(d.size())); drawn(int(d.size()) * 2); glDisable(GL_BLEND); glDepthMask(GL_TRUE);
}

// Everything that glows, in a small picture: bright spots, dust in the beams, the glare of lamps that look at the camera. Then that picture, spread out.
// air: with the dust and the bright spots. Without them (effects switched off, slow phones) only the lamps and the neon are left; those have to glow, or they look switched off.
void glow(const View& v, vec2 use, bool air) {
  const Frame& f = *v.f; int w = int(use.x * gW + 0.5f), h = int(use.y * gH + 0.5f); vec2 at[4]; int a = (w + 3) / 4, b = (h + 3) / 4, sw[4], sh[4]; for (int i = 0; i < 4; i++) { sw[i] = a; sh[i] = b; at[i] = {float(a) / gSmall[i].w, float(b) / gSmall[i].h}; a = (a + 1) / 2; b = (b + 1) / 2; }
  auto to = [&](const Target& t, int i) { glBindFramebuffer(GL_FRAMEBUFFER, t.fbo); GLenum c = GL_COLOR_ATTACHMENT0; if (glInvalidateFramebuffer) glInvalidateFramebuffer(GL_FRAMEBUFFER, 1, &c); glViewport(0, 0, sw[i], sh[i]); };
  const float dust = f.look.dust * 0.0105f * f.look.exposure;
  if (air) { // the beams that count: strong, and passing through what the camera sees
    std::vector<std::pair<float, const Lamp*>> best; for (auto& l : gLamps) if (l.power > 0.5f && l.shadow && !l.spot()) { vec3 d = l.pos - v.eye; float along = dot(d, v.fwd), k = l.power * (0.6f + 0.4f * dot(l.dir, v.fwd) * -1.0f) / (4 + length(d)); if (along < -6) k *= 0.3f; best.push_back({k, &l}); } std::sort(best.begin(), best.end(), [](auto& x, auto& y) { return x.first > y.first; });
    vec4 q[4][10]; int n = 0; for (auto& [k, l] : best) { if (n == 10) break; q[0][n] = V4(l->pos, l->power); q[1][n] = V4(l->dir, l->half); q[2][n] = V4(l->right, l->width); q[3][n] = V4(l->color, 0); n++; }
    gHaze.bind(); Shader& s = sHaze; begin(s, v, false); rays(s, v); s.f("uDust", dust); s.i("uNumBeams", n); if (n) { s.v4a("uB0", q[0], n); s.v4a("uB1", q[1], n); s.v4a("uB2", q[2], n); s.v4a("uB3", q[3], n); } drawFullscreen(); drawn(1);
  }
  to(gSmall[0], 0); if (!air) { glClearColor(0, 0, 0, 1); glClear(GL_COLOR_BUFFER_BIT); } else { begin(sGlow, v, false); rays(sGlow, v); sGlow.tex("uTex", 0, gScene.color[0]); sGlow.tex("uNoise", 3, gClouds); sGlow.tex("uHaze", 1, gHaze.color[0]); sGlow.v2("uPx", {1.0f / gW, 1.0f / gH}); sGlow.v2("uUse", use); sGlow.f("uTime", f.time); sGlow.f("uDust", dust); sGlow.f("uBright", f.look.bloom * 1.85f); spotlight(sGlow); drawFullscreen(); drawn(1); }
  drawNeon(v, gScene.color[0], sw[0], sh[0], use);
  std::vector<float> d; for (auto& l : gLamps) if (l.power > 0 && l.shadow) for (float side : {-1.0f, 1.0f}) { if (l.half == 0 && side > 0) break; vec3 p = l.pos + l.right * (l.half * side), e = v.eye - p; float dist = length(e), c = dot(e, l.dir) / maxf(dist, 0.1f); if (c <= 0.05f) continue; float s = powf(c, 5.0f) * minf(l.power / 26.0f, l.spot() ? 1.2f : 2.0f) / (1 + dist * 0.045f); for (float x : {p.x, p.y, p.z, 0.09f + 0.30f * s, l.color.x * s * 3.0f, l.color.y * s * 3.0f, l.color.z * s * 3.0f, 0.0f}) d.push_back(x); }
  if (!d.empty()) { glEnable(GL_BLEND); glBlendEquation(GL_MAX); glBlendFunc(GL_ONE, GL_ONE); begin(sStar, v, false); sStar.tex("uTex", 0, gScene.color[0]); sStar.v2("uUse", use); sStar.f("uAspect", v.asp); glBindVertexArray(gStars); glBindBuffer(GL_ARRAY_BUFFER, gStarBuf); glBufferData(GL_ARRAY_BUFFER, GLsizeiptr(d.size() * 4), d.data(), GL_STREAM_DRAW); glDrawArraysInstanced(GL_TRIANGLE_STRIP, 0, 4, GLsizei(d.size() / 8)); drawn(int(d.size() / 4)); glBlendEquation(GL_FUNC_ADD); glDisable(GL_BLEND); }
  sDown.use(); for (int i = 1; i < 4; i++) { to(gSmall[i], i); sDown.tex("uTex", 0, gSmall[i - 1].color[0]); sDown.v2("uPx", {1.0f / gSmall[i - 1].w, 1.0f / gSmall[i - 1].h}); sDown.v2("uUse", at[i - 1]); drawFullscreen(); drawn(1); }
  sUp.use(); for (int i = 2; i >= 0; i--) { const Target& from = i == 2 ? gSmall[3] : gWide[i + 1]; to(gWide[i], i); sUp.tex("uTex", 0, from.color[0]); sUp.tex("uOwn", 1, gSmall[i].color[0]); sUp.v2("uPx", {1.0f / from.w, 1.0f / from.h}); sUp.v2("uUse", at[i + 1]); sUp.v2("uOwnUse", at[i]); sUp.f("uGain", i == 2 ? 1.5f : i ? 0.9f : 0.42f); drawFullscreen(); drawn(1); }
}
}  // namespace

float reach(const Lamp& l, vec3 p) {
  vec3 d = p - l.pos; float z = dot(d, l.dir); if (z < 0.05f || l.power <= 0) return 0;
  if (l.width < 0) { float r = length(d - l.dir * z) / (z * -l.width); return l.power * (1 - smoothstepf(0.70f, 1, r)) * (0.65f + 0.35f * expf(-r * r * 3)) / (dot(d, d) + 0.4f); }
  float x = dot(d, l.right) / z, y = dot(d, l.up) / z, ex = fabsf(x) / 1.28f, ey = fabsf(y) / 0.64f; if (ex >= 1 || ey >= 1) return 0; x /= l.width;
  return l.power * (expf(-x * x * 3.4f - y * y * (y > 0 ? 13.0f : 22.0f)) + 0.30f * expf(-x * x * 1.2f - y * y * 4.0f)) * (1 - smoothstepf(0.8f, 1, ex)) * (1 - smoothstepf(0.75f, 1, ey)) / (dot(d, d) + 0.4f);
}
bool inView(const View& v, vec3 c, float r) { vec3 d = c - v.eye; if (dot(d, v.fwd) < -r) return false; for (auto& s : v.side) if (dot(d, s) > r) return false; return true; }
bool inView(const View& v, vec3 lo, vec3 hi) { auto least = [&](vec3 n) { return minf(n.x * (lo.x - v.eye.x), n.x * (hi.x - v.eye.x)) + minf(n.y * (lo.y - v.eye.y), n.y * (hi.y - v.eye.y)) + minf(n.z * (lo.z - v.eye.z), n.z * (hi.z - v.eye.z)); }; if (least(v.fwd * -1.0f) > 0) return false; for (auto& s : v.side) if (least(s) > 0) return false; return true; }
void drawn(int tris) { gTime.draws++; gTime.tris += tris; }
#ifdef LITE_STATS
void step(const char* name) {                                   // corners and pixels: how many went through a shader, where the driver counts them (GL_ARB_pipeline_statistics_query)
  static double t = 0; static int draws = 0, tris = 0; static GLuint q[2] = {}; const GLenum what[2] = {0x82F0, 0x82F4}; GLuint64 n[2] = {}; glFinish(); double now = plat::seconds();
  if (!q[0]) glGenQueries(2, q); else for (int i = 0; i < 2; i++) { glEndQuery(what[i]); glGetQueryObjectui64v(q[i], GL_QUERY_RESULT, &n[i]); }
  if (name) logf("  %-22s %4d draws %7d triangles %7d corners %8d pixels %7.1f ms", name, gTime.draws - draws, gTime.tris - tris, int(n[0]), int(n[1]), (now - t) * 1000);
  draws = gTime.draws; tris = gTime.tris; for (int i = 0; i < 2; i++) glBeginQuery(what[i], q[i]); t = plat::seconds();
}
#endif
void rays(Shader& s, const View& v) { s.v3("uRayX", v.rayX); s.v3("uRayY", v.rayY); s.v3("uRayZ", v.fwd); }
void spotlight(Shader& s) { vec4 at, dir{0, 0, 1, 1}; vec3 color; for (auto& l : gLamps) if (l.spot()) { at = V4(l.pos, l.power); dir = V4(l.dir, -l.width); color = l.color; } s.v4("uSpotAt", at); s.v4("uSpotDir", dir); s.v3("uSpotCol", color); }
void glows(Shader& s, const std::vector<Glow>& all) { vec4 a[MAX_GLOWS], b[MAX_GLOWS]; int n = 0; for (auto& g : all) { if (n == MAX_GLOWS) break; a[n] = V4(g.pos, g.radius); b[n++] = V4(g.color, 0); } s.i("uNumGlows", n); if (n) { s.v4a("uGlowPos", a, n); s.v4a("uGlowCol", b, n); } }
void softEdges(bool on) {
  if (!on) { glDisable(GL_BLEND); glDisable(GL_SAMPLE_ALPHA_TO_COVERAGE); return; }
  glEnable(GL_SAMPLE_ALPHA_TO_COVERAGE); glEnable(GL_BLEND); glBlendEquation(GL_FUNC_ADD); glBlendFuncSeparate(GL_ONE, GL_ZERO, GL_CONSTANT_ALPHA, GL_ONE_MINUS_SRC_ALPHA);
}
void howFar(const View& v, vec3 middle) { glBlendColor(0, 0, 0, 1 / (1 + 0.25f * maxf(dot(middle - v.eye, v.fwd), 0))); }
void begin(Shader& s, const View& v, bool lamps) {
  s.use(); int& told = gTold[&s]; if (told == gFrameNo) return; told = gFrameNo; const Frame& f = *v.f; const Night n0 = nightOf(f);
  s.m4("uVP", v.vp); s.f("uExposure", f.look.exposure); s.v3("uEye", v.eye); s.f("uTime", f.time); s.f("uDistance", f.look.distance); s.v3("uSky", f.sky.over); s.v3("uBounce", v.bounce * n0.soil); s.v3("uFlareDir", normalize(f.flareDir)); s.v3("uFlareCol", f.flareColor); s.v3("uMoon", n0.moon); s.v3("uMoonDir", n0.moonDir); s.v3("uRim", f.sky.rim); s.v4("uMore", n0.more); s.v4("uFar", n0.far); sunLight(s, f); if (!lamps) return;
  vec4 a[MAX_LIGHTS], b[MAX_LIGHTS], c[MAX_LIGHTS], d[MAX_LIGHTS]; int n = 0; for (auto& l : gLamps) { a[n] = V4(l.pos, l.power); b[n] = V4(l.dir, l.half); c[n] = V4(l.right, l.width); d[n++] = V4(l.color, 0); } s.i("uNumLights", n); if (n) { s.v4a("uL0", a, n); s.v4a("uL1", b, n); s.v4a("uL2", c, n); s.v4a("uL3", d, n); }
}

bool init() {
  double t0 = plat::seconds(); if (!glRenderbufferStorageMultisample || !glFramebufferRenderbuffer || !glGenRenderbuffers || !glRenderbufferStorage) { logf("no pictures with several samples per pixel here"); return false; }
#ifdef __EMSCRIPTEN__
  Shader::later = true;
#endif
  bool ok = sSky.load("lite_sky") && sSprite.load("lite_sprite") && sDrop.load("lite_drop") && sHaze.load("lite_haze", "", "screen") && sGlow.load("lite_glow", "", "screen") && sStar.load("lite_star") && sDown.load("lite_blur", "", "screen") && sUp.load("lite_blur", "#define UP", "screen") && sFinal.load("lite_final", "", "screen") && sFinalBlur.load("lite_final", "#define BLUR", "screen") && sFinalGlass.load("lite_final", "#define BLUR\n#define GLASS", "screen"); ok = peopleInit() && ok; ok = worldInit() && ok; ok = groundInit() && ok; ok = gHaze.create(256, 32, {GL_RGB10_A2}) && ok; if (!ok) return false;
  gClouds = noisePicture(); GLuint* vao[2] = {&gDots, &gStars}; GLuint* buf[2] = {&gDotBuf, &gStarBuf};
  for (int i = 0; i < 2; i++) { glGenVertexArrays(1, vao[i]); glGenBuffers(1, buf[i]); glBindVertexArray(*vao[i]); glBindBuffer(GL_ARRAY_BUFFER, gQuad); glEnableVertexAttribArray(0); glVertexAttribPointer(0, 2, GL_FLOAT, GL_FALSE, 8, nullptr); glBindBuffer(GL_ARRAY_BUFFER, *buf[i]); glBufferData(GL_ARRAY_BUFFER, 64, nullptr, GL_STREAM_DRAW); instanceAttribs(*buf[i], i ? 2 : 3, i ? 32 : 48); }
  glBindVertexArray(0); logf("phone renderer ready in %.2f s", plat::seconds() - t0); return glCheck("phone renderer start");
}

// assets/env/icehouse.dfm is drawn from assets/lite/icehouse.dfl, assets/env/plaza/church.dfm from assets/lite/plaza/church.dfl.
static std::string smallFile(const std::string& model) { const std::string root = plat::assetRoot(); const size_t from = (model.compare(0, root.size(), root) == 0 ? model.find('/', root.size()) : model.rfind('/')) + 1; return root + "lite/" + model.substr(from, model.rfind('.') - from) + ".dfl"; }
std::vector<std::string> materialsOf(const char* model) {
  std::vector<std::string> out; FILE* f = fopen(smallFile(model).c_str(), "rb"); if (!f) return out; u32 h[8] = {}; char n[49] = {};
  if (fread(h, 4, 8, f) == 8 && h[0] == DFL_MAGIC && h[4] <= 256 && fseek(f, 84, SEEK_SET) == 0) for (u32 i = 0; i < h[4] && fread(n, 48, 1, f) == 1; i++) out.push_back(n);      // in the order of loadSmall: 32 bytes of numbers, 52 of sizes, then the names
  fclose(f); return out;
}
int addModel(const char* path, const Defs& defs) {
  const std::string small = smallFile(path); SmallMesh s;
  if (!loadSmall(small.c_str(), s)) { logf("no small mesh for %s (tools/phone/build.sh makes them)", path); return -1; }
#ifndef __EMSCRIPTEN__
  if (u32 now = stampOf(path); now && now != s.stamp) logf("the small mesh for %s is older than the big one: run tools/phone/build.sh", path);
#endif
  // the rest of the game asks for corners, bones and expressions: give it the small body
  Model m; m.mesh.flags = s.flags; m.mesh.bmin = s.bmin; m.mesh.bmax = s.bmax; m.mesh.parent = s.parent; m.mesh.bindLocal = s.bindLocal; m.mesh.invBind = s.invBind; m.mesh.morphs = s.morphs; m.center = (s.bmin + s.bmax) * 0.5f; m.radius = length(s.bmax - s.bmin) * 0.5f; bool person = m.mesh.skinned();
  if (person) { const Level& l = s.levels[0]; m.mesh.verts.reserve(l.numVerts); for (u32 i = 0; i < l.numVerts; i++) m.mesh.verts.push_back(unpack(s, l, i)); m.mesh.indices.assign(l.indices.begin(), l.indices.end()); }
  for (size_t i = 0; i < s.materials.size(); i++) {
    const std::string& n = s.materials[i]; m.mesh.subs.push_back({n, s.levels[0].subs[i].first, s.levels[0].subs[i].count}); Mat mt; mt.d = findMaterial(defs, n); mt.part = float(bodyPart(n)); m.mats.push_back(keepMaterial(std::move(mt)));
  }
  if (!m.mesh.morphs.empty()) {                                 // expressions, and what is needed to paint wounds
    glGenBuffers(1, &m.face); glBindBuffer(GL_ARRAY_BUFFER, m.face); m.faceD.assign(m.mesh.verts.size() * 2, vec3{}); glBufferData(GL_ARRAY_BUFFER, GLsizeiptr(m.faceD.size() * 12), m.faceD.data(), GL_DYNAMIC_DRAW);
    glGenVertexArrays(1, &m.shVao); GLuint b[2]; glGenBuffers(2, b); m.vbo = b[0]; m.ibo = m.shIbo = b[1]; glBindVertexArray(m.shVao); glBindBuffer(GL_ARRAY_BUFFER, m.vbo); glBufferData(GL_ARRAY_BUFFER, GLsizeiptr(m.mesh.verts.size() * sizeof(Vertex)), m.mesh.verts.data(), GL_STATIC_DRAW); vertexAttribs(false); glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, m.ibo); glBufferData(GL_ELEMENT_ARRAY_BUFFER, GLsizeiptr(m.mesh.indices.size() * 4), m.mesh.indices.data(), GL_STATIC_DRAW); glBindVertexArray(0);
  }
  const int id = placeModel(std::move(m)); if (person) addPerson(id, s, defs); else addThing(id, std::move(s), defs); return id;
}

void dropModel(int id) { dropPerson(id); dropThing(id); }                      // what render.cpp knows of it, it gives back itself

void draw(const Frame& f, int w, int h, GLuint target) {
  double t0 = plat::seconds(); gTime = Timing(); gFrameNo++; gSunny = f.sky.sunPower > 0; float full = minf(1, float(gQ.mostLines) / float(h)), k = minf(gQ.scale, 1) * full; int FW = int(w * full + 0.5f), FH = int(h * full + 0.5f), W = maxf(float(int(w * k + 0.5f)), 64), H = maxf(float(int(h * k + 0.5f)), 64); if (FW < W) FW = W; if (FH < H) FH = H;
  gTime.w = W; gTime.h = H; ensureSize(FW, FH); takeLamps(f); View v = look(f, float(w) / float(h), W, H); v.use = {float(W) / FW, float(H) / FH}; glDisable(GL_SCISSOR_TEST); glDisable(GL_POLYGON_OFFSET_FILL); glDisable(GL_BLEND);
  step(nullptr); prepareWorld(f); step("world put together"); preparePeople(v); step("bones, picking lamps"); peopleShadows(); step("shadows on people"); lampMaps(); step("lamp maps"); lotLight(v); step("light on the lot"); closeShadows(); step("fighters' shadows"); puddleMirror(v, (FW + 2) / 3, (FH + 2) / 3); step("mirror"); sunShadows(f); step("sun's shadows");
  // ---- the picture itself, in one go
  glBindFramebuffer(GL_FRAMEBUFFER, gPaint); glViewport(0, 0, W, H); glColorMask(GL_TRUE, GL_TRUE, GL_TRUE, GL_TRUE); glDepthMask(GL_TRUE); glClearColor(0, 0, 0, 0); glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT); glEnable(GL_DEPTH_TEST); glDepthFunc(GL_LEQUAL);
  drawPeople(v); step("people"); drawWorld(v); step("world"); drawGround(v); drawSpots(v.vp, v.lines, {0.52f, 0.155f, 0.13f}); step("ground"); sky(v); step("sky"); drawWorld(v, true); step("wire and haze"); sprites(v); drops(v); step("sprites");
  glBindFramebuffer(GL_READ_FRAMEBUFFER, gPaint); glBindFramebuffer(GL_DRAW_FRAMEBUFFER, gScene.fbo); GLenum old[2] = {GL_COLOR_ATTACHMENT0, GL_DEPTH_ATTACHMENT}; if (glInvalidateFramebuffer) glInvalidateFramebuffer(GL_DRAW_FRAMEBUFFER, 1, old); glBlitFramebuffer(0, 0, W, H, 0, 0, W, H, GL_COLOR_BUFFER_BIT, GL_NEAREST); if (glInvalidateFramebuffer) glInvalidateFramebuffer(GL_READ_FRAMEBUFFER, 2, old); step("resolve");
  gLast.tex = gScene.color[0]; gLast.eye = v.eye; gLast.x = v.rayX; gLast.y = v.rayY; gLast.z = v.fwd; gLast.use = v.use; gLast.px = {1.0f / FW, 1.0f / FH}; gLast.ok = true;
  // ---- glow, and the film
  glDisable(GL_DEPTH_TEST); glDepthMask(GL_FALSE); glDisable(GL_CULL_FACE); const vec2 use = v.use; glow(v, use, gQ.extras); step("glow");
  const Look& L = f.look; float blur = gQ.extras ? L.blur : 0; Shader& s = L.glass >= 0 ? sFinalGlass : blur > 0.01f ? sFinalBlur : sFinal; glBindFramebuffer(GL_FRAMEBUFFER, target); glViewport(0, 0, w, h); begin(s, v, false); s.tex("uTex", 0, gScene.color[0]); s.tex("uGlow", 1, gWide[0].color[0]); s.v2("uUse", use); s.v2("uPx", {1.0f / FW, 1.0f / FH}); s.v2("uGlowUse", {float((W + 3) / 4) / gWide[0].w, float((H + 3) / 4) / gWide[0].h}); s.f("uLift", gQ.extras ? 1.0f : 1 + L.bloom * 2.5f); s.f("uSharp", W < w ? 0.5f * (1 - float(W) / w) + 0.1f : 0);
  s.f("uSaturation", L.saturation); s.f("uVignette", L.vignette); s.f("uGrain", L.grain); s.f("uRead", L.read); s.f("uFade", L.fade); s.f("uTime", f.time); if (L.glass >= 0) { s.f("uGlass", L.glass); s.v2("uGlassAt", {L.glassAt.x, 1 - L.glassAt.y}); } s.f("uBars", L.bars); s.v2("uHurt", {L.hurt, L.hurtR < 0 ? L.hurt : L.hurtR}); s.f("uAspect", v.asp); s.f("uPunch", blur); drawFullscreen(); drawn(1); glDepthMask(GL_TRUE); step("film"); gTime.ms = float((plat::seconds() - t0) * 1000);
}
}  // namespace gfx::lite
