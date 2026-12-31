#include <algorithm>
#include <cstring>
#include "gfx/lite_parts.h"
#include "platform/platform.h"

namespace gfx::lite {
namespace {
struct WorldVertex { vec3 pos; u32 normal, tangent; float uv[2]; u8 color[4], paint[4], misc[4]; };                       // see lite_world.vert
enum { G_LARGE, G_SMALL, G_CUT, G_KINDS };                                                                                // pictures of 1024, of 512, and cut-outs (512)
struct Place { int group = G_SMALL, ground = -1; float layer = 0, kind = 0, shine = 0; vec3 color{1, 1, 1}; float tile = 1; bool shadow = true; };      // where a material's pictures went, and how it is drawn
struct GroundKind { MaterialDef d; Pair pics; float kind = 0; };                                                          // kind: 0 ground, 1 loose stones, 2 prints and wear painted on top
struct Batch { u32 first = 0, count = 0, inner = 0; };                                                                    // inner: how many of them can be seen from inside the ring; those come first
struct GroundPart { Batch part; int kind = 0; vec3 lo{1e9f, 1e9f, 1e9f}, hi{-1e9f, -1e9f, -1e9f}; };
struct Sector { Batch part[G_KINDS]; vec3 lo{1e9f, 1e9f, 1e9f}, hi{-1e9f, -1e9f, -1e9f}; std::vector<vec3> at, up; std::vector<float> light, gain, power; std::vector<u64> key; };      // at, up: some of its corners and which way they face; light: what every lamp gives each of them; gain: how much a lamp matters here
struct Moving { GLuint vao = 0; Batch part[G_KINDS]; };                                                                   // a thing that can move has its own buffers
struct Thing { SmallMesh mesh; std::vector<Place> places; Moving own; };

Shaders sWorld, sWorldCut, sGround, sPainted; Shader sNeon; Stack gLarge{1024}, gLargeN{1024, false}, gMid{512}, gMidN{512, false}, gCut{512};
std::unordered_map<int, Thing> gThings; std::unordered_map<std::string, int> gLayers; std::unordered_map<std::string, Place> gPlaces; std::vector<GroundKind> gKinds;
std::vector<Sector> gSectors; std::vector<GroundPart> gGroundParts; Batch gNeon; GLuint gVao = 0, gVbo = 0, gIbo = 0; Still gStill; GLuint gStillVbo = 0; int gVersion = -1; size_t gStones = 0;

u8 byte(float x) { return u8(sat(x) * 255 + 0.5f); }
Place place(const std::string& name, const Defs& defs) {
  auto it = gPlaces.find(name); if (it != gPlaces.end()) return it->second;
  MaterialDef d = findMaterial(defs, name); Place p; bool lit = d.glowK > 0 || d.glow.x + d.glow.y + d.glow.z > 0; p.color = d.tint; p.tile = d.tile; p.kind = d.flags & MAT_GLASS ? 1.0f : lit ? 2.0f : 0.0f; if (lit) { p.color = d.glow; p.shine = d.glowK > 0 ? d.glowK : 1; } p.shadow = !(d.flags & MAT_NOSHADOW);
  bool cut = d.flags & MAT_ALPHA, onGround = (d.flags & MAT_GROUND) || name == "tracks" || name == "rock";
  if (onGround) { GroundKind g; g.d = d; g.kind = cut ? 2.0f : name == "rock" ? 1.0f : 0.0f; int size = name == "rock" || name == "dirt" ? 512 : 1024; g.pics = uploadPair(readPictures(d, USE_GROUND, size, size)); p.ground = int(gKinds.size()); gKinds.push_back(g); return gPlaces[name] = p; }
  p.group = cut ? G_CUT : name == "truck_paint" || name == "truck_parts" || name == "signs" || name == "props" ? G_LARGE : G_SMALL; int size = p.group == G_LARGE ? 1024 : 512;
  std::string key = d.albedo + "|" + d.normal + "|" + d.orm + "|" + std::to_string(d.rough) + std::to_string(d.metal) + std::to_string(d.bump) + char('0' + p.group); auto l = gLayers.find(key);
  if (l == gLayers.end()) { Pictures q = readPictures(d, USE_WORLD, size, size); int at; if (cut) at = gCut.add(std::move(q.color)); else { Stack &a = p.group == G_LARGE ? gLarge : gMid, &b = p.group == G_LARGE ? gLargeN : gMidN; at = a.add(std::move(q.color)); b.add(std::move(q.relief)); } l = gLayers.emplace(key, at).first; }
  p.layer = float(l->second); return gPlaces[name] = p;
}

void attribs() {
  const int st = sizeof(WorldVertex); auto on = [&](GLuint at, int n, GLenum type, bool norm, size_t from) { glEnableVertexAttribArray(at); glVertexAttribPointer(at, n, type, norm ? GL_TRUE : GL_FALSE, st, (void*)from); };
  on(0, 3, GL_FLOAT, false, offsetof(WorldVertex, pos)); on(1, 4, GL_INT_2_10_10_10_REV, true, offsetof(WorldVertex, normal)); on(2, 4, GL_INT_2_10_10_10_REV, true, offsetof(WorldVertex, tangent)); on(3, 2, GL_FLOAT, false, offsetof(WorldVertex, uv)); on(4, 4, GL_UNSIGNED_BYTE, true, offsetof(WorldVertex, color)); on(5, 4, GL_UNSIGNED_BYTE, true, offsetof(WorldVertex, paint)); on(6, 4, GL_UNSIGNED_BYTE, true, offsetof(WorldVertex, misc));
}
// One submesh, set down in the world (or left where it is, with its tint still to come), added to a list of corners.
void add(const Thing& t, size_t sub, const vec3& pos, const quat& rot, float scale, vec3 tint, float glow, bool moves, std::vector<WorldVertex>& verts, std::vector<u32>& idx, vec3* lo, vec3* hi) {
  const Level& l = t.mesh.levels[0]; const Range& r = l.subs[sub]; const Place& pl = t.places[sub]; if (!r.count) return; std::vector<u32> at(l.numVerts, ~0u);
  for (u32 i = 0; i < r.count; i++) {
    u32 k = l.indices[r.first + i];
    if (at[k] == ~0u) {
      at[k] = u32(verts.size()); Vertex v = unpack(t.mesh, l, k); WorldVertex w{}; w.pos = pos + rotate(rot, vec3{v.pos[0], v.pos[1], v.pos[2]} * scale); w.normal = packDir(rotate(rot, {v.normal[0], v.normal[1], v.normal[2]}), 1); w.tangent = packDir(rotate(rot, {v.tangent[0], v.tangent[1], v.tangent[2]}), v.tangent[3]);
      w.uv[0] = v.uv[0] * pl.tile; w.uv[1] = v.uv[1] * pl.tile; w.color[0] = v.color[0]; w.color[1] = v.color[1]; w.color[3] = moves ? v.color[2] : 0; vec3 c = pl.color; if (!moves) c = c * lerp(vec3{1, 1, 1}, tint, float(v.color[2]) / 255.0f);
      for (int j = 0; j < 3; j++) w.paint[j] = byte(sqrtf(maxf(c[j], 0) * 0.5f)); w.misc[0] = u8(pl.layer); w.misc[1] = u8(pl.kind); w.misc[2] = byte(sqrtf(pl.shine * glow / 32)); if (lo) { *lo = vmin(*lo, w.pos); *hi = vmax(*hi, w.pos); } verts.push_back(w);
    }
    idx.push_back(at[k]);
  }
}
void own(Thing& t) {
  std::vector<WorldVertex> v; std::vector<u32> idx; for (int g = 0; g < G_KINDS; g++) { t.own.part[g].first = u32(idx.size()); for (size_t s = 0; s < t.places.size(); s++) if (t.places[s].ground < 0 && t.places[s].group == g) add(t, s, {}, {}, 1, {1, 1, 1}, 1, true, v, idx, nullptr, nullptr); t.own.part[g].count = t.own.part[g].inner = u32(idx.size()) - t.own.part[g].first; }
  GLuint b[2]; glGenBuffers(2, b); glGenVertexArrays(1, &t.own.vao); glBindVertexArray(t.own.vao); glBindBuffer(GL_ARRAY_BUFFER, b[0]); glBufferData(GL_ARRAY_BUFFER, GLsizeiptr(v.size() * sizeof(WorldVertex)), v.data(), GL_STATIC_DRAW); attribs(); glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, b[1]); glBufferData(GL_ELEMENT_ARRAY_BUFFER, GLsizeiptr(idx.size() * 4), idx.data(), GL_STATIC_DRAW); glBindVertexArray(0);
}
// Tells the shader about the eight lamps that light something the most; the last ones fade out, so that nothing jumps when two change places, and what is lost that way the others give. e: how much each lamp gives
void nearLamps(Shader& s, const std::vector<float>& e) {
  std::vector<int> best; for (size_t i = 0; i < e.size(); i++) if (e[i] > 0.0005f) best.push_back(int(i)); std::sort(best.begin(), best.end(), [&](int a, int b) { return e[size_t(a)] > e[size_t(b)]; });
  GLint n[8]; float w[8], after = best.size() > 8 ? e[size_t(best[8])] : 0, all = 0, got = 0; int c = 0; for (int i : best) all += e[size_t(i)]; for (; c < 8 && size_t(c) < best.size(); c++) { n[c] = best[size_t(c)]; float x = e[size_t(n[c])]; w[c] = sat((x - after) / (0.3f * x)); got += w[c] * x; }
  for (int k = 0; k < c; k++) w[k] *= minf(all / maxf(got, 1e-6f), 2); s.i("uNumNear", c); if (c) { glUniform1iv(s.loc("uNear"), c, n); glUniform1fv(s.loc("uNearK"), c, w); }
}
void nearLamps(Shader& s, Sector& q) {                          // a part of the lot that never moves: only looked at again when a lamp moves or changes
  size_t nl = gLamps.size(), n = q.at.size(); bool fresh = q.key.size() != nl; if (fresh) { q.key.assign(nl, 0); q.power.assign(nl, -1); q.gain.assign(nl, 0); q.light.assign(nl * n, 0); }
  for (size_t i = 0; i < nl; i++) {
    const Lamp& l = gLamps[i]; if (q.key[i] != l.key || q.power[i] < 0) { Lamp one = l; one.power = 1; for (size_t k = 0; k < n; k++) { float x = reach(one, q.at[k]); q.light[i * n + k] = x > 0 ? x * (0.1f + 0.9f * maxf(dot(q.up[k], normalize(l.pos - q.at[k])), 0)) : 0; } q.key[i] = l.key; fresh = true; }
    if (q.power[i] != l.power) { q.power[i] = l.power; fresh = true; }
  }
  if (fresh) { // a lamp counts by its share of the light at every corner: one that dazzles a single bumper must not push out four that light all the rest
    std::fill(q.gain.begin(), q.gain.end(), 0.0f);
    for (size_t k = 0; k < n; k++) { float sum = 0.01f; for (size_t i = 0; i < nl; i++) sum += q.light[i * n + k] * q.power[i]; for (size_t i = 0; i < nl; i++) q.gain[i] += q.light[i * n + k] * q.power[i] / (sum * float(n)); }
  }
  nearLamps(s, q.gain);
}
void nearLamps(Shader& s, vec3 middle, float r) { std::vector<float> e; for (auto& l : gLamps) { float x = 0; for (vec3 d : {vec3{0, 0, 0}, vec3{r, 0, 0}, vec3{-r, 0, 0}, vec3{0, 0, r}, vec3{0, 0, -r}, vec3{0, r, 0}}) x += reach(l, middle + d) / 6; e.push_back(x); } nearLamps(s, e); }
// What faces away from everywhere inside the ring (the far side of the trucks, the undersides of small stones) need not be drawn as long as the camera is in there.
constexpr float RING = 6.5f, LOW = 0.1f, HIGH = 3.0f;
bool inRing(const View& v) { return length(flat(v.eye)) < RING && v.eye.y > LOW && v.eye.y < HIGH; }
bool facesRing(const std::vector<WorldVertex>& v, const u32* t, bool stone) { vec3 a = v[t[0]].pos, n = cross(v[t[1]].pos - a, v[t[2]].pos - a); if (stone) return n.y > -0.25f * length(n); return RING * length(flat(n)) + maxf(n.y * LOW, n.y * HIGH) > dot(n, a); }
void drawBatch(const Batch& b, bool all) { u32 n = all ? b.count : b.inner; if (!n) return; glDrawElements(GL_TRIANGLES, GLsizei(n), GL_UNSIGNED_INT, (void*)(size_t(b.first) * 4)); drawn(int(n / 3)); }
}  // namespace

bool worldInit() { return sNeon.load("lite_neon") && sWorld.load("lite_world") && sWorldCut.load("lite_world", "#define ALPHA") && sGround.load("lite_ground") && sPainted.load("lite_ground", "#define PAINTED"); }
const Still& stillShadows() { return gStill; }

void addThing(int model, SmallMesh&& s, const Defs& defs) { Thing& t = gThings[model]; t.mesh = std::move(s); for (auto& n : t.mesh.materials) t.places.push_back(place(n, defs)); }

void prepareWorld() {
  gLarge.finish(); gLargeN.finish(); gMid.finish(); gMidN.finish(); gCut.finish(); size_t stones = 0; for (auto& s : gScatter) stones += s.at.size(); if (gVersion == gStaticVersion && stones == gStones) return;
  double t0 = plat::seconds(); gVersion = gStaticVersion; gStones = stones; constexpr int SLICES = 12; struct Pile { std::vector<u32> part[G_KINDS]; Sector s; }; std::vector<Pile> piles((SLICES + 4) * 2); std::vector<WorldVertex> v; std::vector<std::vector<u32>> ground(gKinds.size()); std::vector<vec4> still; std::vector<u32> neon;
  auto pileAt = [&](vec3 c, bool wide) -> Pile& { float a = (atan2f(c.x, c.z) + PI) / TAU; return piles[(length(flat(c)) > 32 ? size_t(SLICES + int(a * 4) % 4) : size_t(int(a * SLICES) % SLICES)) + (wide ? SLICES + 4 : 0)]; };      // the lot is cut like a cake, and what lies further out into four parts; once more for what lies all over it, or no slice behind the camera could be left out
  auto put = [&](const Prop& p) {
    auto it = gThings.find(p.model); if (it == gThings.end()) return; const Thing& t = it->second; const Model& m = gModels[size_t(p.model)]; vec3 c = p.pos + rotate(p.rot, m.center * p.scale); float d = length(flat(c)); bool wide = m.radius * p.scale > 9; Pile& q = pileAt(c, false);
    for (size_t s = 0; s < t.places.size(); s++) { const Place& pl = t.places[s]; if (pl.ground >= 0) add(t, s, p.pos, p.rot, p.scale, p.tint, p.glow, false, v, ground[size_t(pl.ground)], nullptr, nullptr); else if (!wide) add(t, s, p.pos, p.rot, p.scale, p.tint, p.glow, false, v, q.part[pl.group], &q.s.lo, &q.s.hi);
      else { // litter all over the lot, the icehouse, the hills: every triangle goes where it lies
        std::vector<u32> all; add(t, s, p.pos, p.rot, p.scale, p.tint, p.glow, false, v, all, nullptr, nullptr); if (pl.kind > 1.5f && pl.group == G_SMALL) neon.insert(neon.end(), all.begin(), all.end());
        for (size_t i = 0; i < all.size(); i += 3) { vec3 e[3] = {v[all[i]].pos, v[all[i + 1]].pos, v[all[i + 2]].pos}; Pile& w = pileAt((e[0] + e[1] + e[2]) * (1 / 3.0f), true); for (size_t j = 0; j < 3; j++) { w.part[pl.group].push_back(all[i + j]); w.s.lo = vmin(w.s.lo, e[j]); w.s.hi = vmax(w.s.hi, e[j]); } }
      } }
    if (p.shadow && d < 40) for (size_t s = 0; s < t.places.size(); s++) if (t.places[s].shadow && t.places[s].kind < 1.5f) { const Range& g = t.mesh.shadow.subs[s]; for (u32 i = 0; i < g.count; i++) { Vertex a = unpack(t.mesh, t.mesh.shadow, t.mesh.shadow.indices[g.first + i]); still.push_back(V4(p.pos + rotate(p.rot, vec3{a.pos[0], a.pos[1], a.pos[2]} * p.scale), float(p.light))); } }
  };
  for (auto& p : gStatic) if (p.fade > 0.5f) put(p);
  for (auto& s : gScatter) { auto it = gThings.find(s.model); if (it != gThings.end()) for (auto& i : s.at) for (size_t b = 0; b < it->second.places.size(); b++) if (it->second.places[b].ground >= 0) add(it->second, b, i.pos, i.rot, i.scale, i.tint, 1, false, v, ground[size_t(it->second.places[b].ground)], nullptr, nullptr); }
  std::vector<u32> idx; enum { TWO_SIDED, SOLID, STONES };
  auto take = [&](const std::vector<u32>& from, int how) { Batch b{u32(idx.size()), u32(from.size()), 0}; for (bool ring : {true, false}) { for (size_t i = 0; i < from.size(); i += 3) if ((how == TWO_SIDED || facesRing(v, &from[i], how == STONES)) == ring) idx.insert(idx.end(), &from[i], &from[i] + 3); if (ring) b.inner = u32(idx.size()) - b.first; } return b; };
  gNeon = take(neon, TWO_SIDED); gSectors.clear(); for (auto& p : piles) { bool any = false; for (int g = 0; g < G_KINDS; g++) { p.s.part[g] = take(p.part[g], g == G_CUT ? TWO_SIDED : SOLID); any |= p.s.part[g].count > 0; } if (!any) continue; 
    std::vector<u32> lit; for (auto& g : p.part) for (u32 c : g) if (length(flat(v[c].pos)) < 22) lit.push_back(c);      // only where the lamps get to: most of a slice is far out in the dark
    for (size_t k = 0; k < 128 && k < lit.size(); k++) { const WorldVertex& w = v[lit[lit.size() < 128 ? k : k * lit.size() / 128]]; p.s.at.push_back(w.pos); p.s.up.push_back(unpackDir(w.normal)); } gSectors.push_back(p.s); } 
  gGroundParts.clear(); for (size_t k = 0; k < ground.size(); k++) { // the ground itself in one piece, the thousands of small stones on it as a round middle and slices around that
    bool stones = gKinds[k].kind == 1; std::vector<u32> cut[SLICES + 1]; GroundPart part[SLICES + 1]; const std::vector<u32>& g = ground[k];
    for (size_t i = 0; i < g.size(); i += 3) { vec3 p = v[g[i]].pos; size_t a = stones && length(flat(p)) > 7 ? 1 + size_t((atan2f(p.x, p.z) + PI) / TAU * SLICES) % SLICES : 0; for (size_t j = i; j < i + 3; j++) { cut[a].push_back(g[j]); part[a].lo = vmin(part[a].lo, v[g[j]].pos); part[a].hi = vmax(part[a].hi, v[g[j]].pos); } }
    for (size_t a = 0; a <= SLICES; a++) if (!cut[a].empty()) { part[a].part = take(cut[a], stones ? STONES : SOLID); part[a].kind = int(k); gGroundParts.push_back(part[a]); }
  }
  if (!gVao) { glGenVertexArrays(1, &gVao); GLuint b[3]; glGenBuffers(3, b); gVbo = b[0]; gIbo = b[1]; gStillVbo = b[2]; glGenVertexArrays(1, &gStill.vao); }
  glBindVertexArray(gVao); glBindBuffer(GL_ARRAY_BUFFER, gVbo); glBufferData(GL_ARRAY_BUFFER, GLsizeiptr(v.size() * sizeof(WorldVertex)), v.data(), GL_STATIC_DRAW); attribs(); glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, gIbo); glBufferData(GL_ELEMENT_ARRAY_BUFFER, GLsizeiptr(idx.size() * 4), idx.data(), GL_STATIC_DRAW);
  glBindVertexArray(gStill.vao); glBindBuffer(GL_ARRAY_BUFFER, gStillVbo); glBufferData(GL_ARRAY_BUFFER, GLsizeiptr(still.size() * 16), still.data(), GL_STATIC_DRAW); glEnableVertexAttribArray(0); glVertexAttribPointer(0, 4, GL_FLOAT, GL_FALSE, 16, nullptr); glBindVertexArray(0); gStill.count = int(still.size()); gStill.version++;
  size_t inner = 0; for (auto& s : gSectors) for (auto& b : s.part) inner += b.inner; for (auto& g : gGroundParts) inner += g.part.inner;
  logf("lot put together: %zu triangles, %zu of them seen from inside the ring, %zu corners, %zu for shadows, %.2f s", idx.size() / 3, inner / 3, v.size(), still.size() / 3, plat::seconds() - t0);
}

void drawWorld(const View& v) {
  const Frame& f = *v.f; const bool all = !inRing(v); std::vector<std::pair<float, Sector*>> see; for (auto& s : gSectors) if (inView(v, s.lo, s.hi)) { vec3 q = vmax(s.lo, vmin(s.hi, v.eye)); see.push_back({length(q - v.eye), &s}); } std::sort(see.begin(), see.end(), [](auto& a, auto& b) { return a.first < b.first; });
  auto start = [&](Shader& s) { begin(s, v, true); glows(s, v); vec4 id[3] = {{1, 0, 0, 0}, {0, 1, 0, 0}, {0, 0, 1, 0}}; s.v4a("uRow", id, 3); s.v4("uTint", {1, 1, 1, 1}); };
  auto pictures = [&](Shader& s, int g) { s.tex("uAlb", 0, g == G_LARGE ? gLarge.id : g == G_SMALL ? gMid.id : gCut.id, GL_TEXTURE_2D_ARRAY); if (g != G_CUT) s.tex("uNrm", 1, g == G_LARGE ? gLargeN.id : gMidN.id, GL_TEXTURE_2D_ARRAY); };
  auto movers = [&](Shader& s, int from, int to) {
    for (auto& p : f.props) {
      auto it = gThings.find(p.model); if (it == gThings.end() || p.fade < 0.5f) continue; Thing& t = it->second; const Model& m = gModels[size_t(p.model)]; vec3 c = p.pos + rotate(p.rot, m.center * p.scale); float r = m.radius * p.scale; if (!inView(v, c, r)) continue; if (!t.own.vao) own(t);
      bool any = false; for (int g = from; g < to; g++) any |= t.own.part[g].count > 0; if (!any) continue;
      vec4 row[3]; rows(p.pos, p.rot, p.scale, &row[0].x, &row[1].x, &row[2].x); s.v4a("uRow", row, 3); s.v4("uTint", V4(p.tint, p.glow)); nearLamps(s, c, r * 0.6f); glBindVertexArray(t.own.vao); for (int g = from; g < to; g++) if (t.own.part[g].count) { pictures(s, g); drawBatch(t.own.part[g], true); }
    }
  };
  auto still = [&](Shader& s, int from, int to) { for (auto& [d, q] : see) { bool any = false; for (int g = from; g < to; g++) any |= q->part[g].count > 0; if (!any) continue; nearLamps(s, *q); glBindVertexArray(gVao); for (int g = from; g < to; g++) if (q->part[g].count) { pictures(s, g); drawBatch(q->part[g], all); } } };
  glEnable(GL_CULL_FACE); { Shader& s = sWorld.now(); start(s); still(s, G_LARGE, G_CUT); movers(s, G_LARGE, G_CUT); }
  glDisable(GL_CULL_FACE); glEnable(GL_SAMPLE_ALPHA_TO_COVERAGE); glColorMask(GL_TRUE, GL_TRUE, GL_TRUE, GL_FALSE); { Shader& s = sWorldCut.now(); start(s); still(s, G_CUT, G_KINDS); movers(s, G_CUT, G_KINDS); } glColorMask(GL_TRUE, GL_TRUE, GL_TRUE, GL_TRUE); glDisable(GL_SAMPLE_ALPHA_TO_COVERAGE);
}

void drawNeon(const View& v, GLuint scene, int w, int h, vec2 use) {
  if (!gNeon.count) return;
  Shader& s = sNeon; begin(s, v, false); s.tex("uAlb", 2, gMid.id, GL_TEXTURE_2D_ARRAY); s.tex("uTex", 0, scene); s.v2("uPx", {use.x / float(w), use.y / float(h)}); s.f("uBright", v.f->look.bloom * 1.85f); s.f("uDot", 2 * v.th / float(h));
  glEnable(GL_BLEND); glBlendEquation(GL_MAX); glBlendFunc(GL_ONE, GL_ONE); glBindVertexArray(gVao); drawBatch(gNeon, true); glBlendEquation(GL_FUNC_ADD); glDisable(GL_BLEND);
}

void drawGround(const View& v) {
  glEnable(GL_CULL_FACE); glBindVertexArray(gVao); const bool all = !inRing(v); int soft[4], n = 0; for (size_t i = 0; i < gLamps.size() && n < 4; i++) if (!gLamps[i].shadow && gLamps[i].power > 0) soft[n++] = int(i);
  for (int turn = 0; turn < 2; turn++) {
    Shader& s = (turn ? sPainted : sGround).now(); bool begun = false;
    int last = -1; for (auto& part : gGroundParts) {
      const GroundKind& g = gKinds[size_t(part.kind)]; if ((g.kind > 1.5f) != (turn == 1) || !inView(v, part.lo, part.hi)) continue;
      if (!begun) { begun = true; begin(s, v, true); glows(s, v); s.i("uNumNear", n); if (n) glUniform1iv(s.loc("uNear"), n, soft); s.tex("uMarks", 2, gGround.color[0]); s.tex("uNoise", 3, gClouds); groundLight(s, v); if (turn) { glEnable(GL_BLEND); glBlendEquation(GL_FUNC_ADD); glBlendFuncSeparate(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA, GL_ZERO, GL_ONE); glDepthMask(GL_FALSE); glEnable(GL_POLYGON_OFFSET_FILL); glPolygonOffset(-3, -60); } }
      if (last != part.kind) { last = part.kind; s.tex("uAlb", 0, g.pics.color); s.tex("uNrm", 1, g.pics.relief); s.f("uKind", g.kind); s.f("uBump", g.d.bump); } drawBatch(part.part, all);
    }
    if (turn && begun) { glDisable(GL_BLEND); glDepthMask(GL_TRUE); glDisable(GL_POLYGON_OFFSET_FILL); }
  }
}
}  // namespace gfx::lite
