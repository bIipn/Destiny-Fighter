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
struct Batch { u32 first = 0, count = 0; };
struct Sector { Batch part[G_KINDS]; vec3 lo{1e9f, 1e9f, 1e9f}, hi{-1e9f, -1e9f, -1e9f}; };
struct Moving { GLuint vao = 0; Batch part[G_KINDS]; };                                                                   // a thing that can move has its own buffers
struct Thing { SmallMesh mesh; std::vector<Place> places; Moving own; };

Shader sWorld, sWorldCut, sGround, sPainted; Stack gLarge{1024}, gLargeN{1024, false}, gMid{512}, gMidN{512, false}, gCut{512};
std::unordered_map<int, Thing> gThings; std::unordered_map<std::string, int> gLayers; std::unordered_map<std::string, Place> gPlaces; std::vector<GroundKind> gKinds;
std::vector<Sector> gSectors; std::vector<Batch> gGroundParts; GLuint gVao = 0, gVbo = 0, gIbo = 0; Still gStill; GLuint gStillVbo = 0; int gVersion = -1; size_t gStones = 0;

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
  std::vector<WorldVertex> v; std::vector<u32> idx; for (int g = 0; g < G_KINDS; g++) { t.own.part[g].first = u32(idx.size()); for (size_t s = 0; s < t.places.size(); s++) if (t.places[s].ground < 0 && t.places[s].group == g) add(t, s, {}, {}, 1, {1, 1, 1}, 1, true, v, idx, nullptr, nullptr); t.own.part[g].count = u32(idx.size()) - t.own.part[g].first; }
  GLuint b[2]; glGenBuffers(2, b); glGenVertexArrays(1, &t.own.vao); glBindVertexArray(t.own.vao); glBindBuffer(GL_ARRAY_BUFFER, b[0]); glBufferData(GL_ARRAY_BUFFER, GLsizeiptr(v.size() * sizeof(WorldVertex)), v.data(), GL_STATIC_DRAW); attribs(); glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, b[1]); glBufferData(GL_ELEMENT_ARRAY_BUFFER, GLsizeiptr(idx.size() * 4), idx.data(), GL_STATIC_DRAW); glBindVertexArray(0);
}
void nearLamps(Shader& s, vec3 lo, vec3 hi) {                   // the eight lamps that light this corner of the lot the most
  std::vector<std::pair<float, int>> best; for (size_t i = 0; i < gLamps.size(); i++) { float e = 0; for (int k = 0; k < 9; k++) { vec3 p = k == 8 ? (lo + hi) * 0.5f : vec3{k & 1 ? hi.x : lo.x, k & 2 ? hi.y : lo.y, k & 4 ? hi.z : lo.z}; e = maxf(e, reach(gLamps[i], p)); } if (e > 0.004f) best.push_back({e, int(i)}); }
  std::sort(best.begin(), best.end(), [](auto& a, auto& b) { return a.first > b.first; }); GLint n[8]; int c = 0; for (; c < 8 && size_t(c) < best.size(); c++) n[c] = best[size_t(c)].second; s.i("uNumNear", c); if (c) glUniform1iv(s.loc("uNear"), c, n);
}
void drawBatch(const Batch& b) { glDrawElements(GL_TRIANGLES, GLsizei(b.count), GL_UNSIGNED_INT, (void*)(size_t(b.first) * 4)); drawn(int(b.count / 3)); }
}  // namespace

bool worldInit() { return sWorld.load("lite_world") && sWorldCut.load("lite_world", "#define ALPHA") && sGround.load("lite_ground") && sPainted.load("lite_ground", "#define PAINTED"); }
const Still& stillShadows() { return gStill; }

void addThing(int model, SmallMesh&& s, const Defs& defs) { Thing& t = gThings[model]; t.mesh = std::move(s); for (auto& n : t.mesh.materials) t.places.push_back(place(n, defs)); }

void prepareWorld() {
  gLarge.finish(); gLargeN.finish(); gMid.finish(); gMidN.finish(); gCut.finish(); size_t stones = 0; for (auto& s : gScatter) stones += s.at.size(); if (gVersion == gStaticVersion && stones == gStones) return;
  double t0 = plat::seconds(); gVersion = gStaticVersion; gStones = stones; constexpr int SLICES = 12; struct Pile { std::vector<u32> part[G_KINDS]; Sector s; }; std::vector<Pile> piles(SLICES + 5); std::vector<WorldVertex> v; std::vector<std::vector<u32>> ground(gKinds.size()); std::vector<vec4> still;
  auto put = [&](const Prop& p) {
    auto it = gThings.find(p.model); if (it == gThings.end()) return; const Thing& t = it->second; const Model& m = gModels[size_t(p.model)]; vec3 c = p.pos + rotate(p.rot, m.center * p.scale); float d = length(flat(c)), r = m.radius * p.scale;
    size_t k = r > 9 ? SLICES + 4 : d > 32 ? size_t(SLICES + int((atan2f(c.x, c.z) + PI) / TAU * 4) % 4) : size_t(int((atan2f(c.x, c.z) + PI) / TAU * SLICES) % SLICES); Pile& q = piles[k];
    for (size_t s = 0; s < t.places.size(); s++) { const Place& pl = t.places[s]; if (pl.ground >= 0) add(t, s, p.pos, p.rot, p.scale, p.tint, p.glow, false, v, ground[size_t(pl.ground)], nullptr, nullptr); else add(t, s, p.pos, p.rot, p.scale, p.tint, p.glow, false, v, q.part[pl.group], &q.s.lo, &q.s.hi); }
    if (p.shadow && d < 40) for (size_t s = 0; s < t.places.size(); s++) if (t.places[s].shadow && t.places[s].kind < 1.5f) { const Range& g = t.mesh.shadow.subs[s]; for (u32 i = 0; i < g.count; i++) { Vertex a = unpack(t.mesh, t.mesh.shadow, t.mesh.shadow.indices[g.first + i]); still.push_back(V4(p.pos + rotate(p.rot, vec3{a.pos[0], a.pos[1], a.pos[2]} * p.scale), float(p.light))); } }
  };
  for (auto& p : gStatic) if (p.fade > 0.5f) put(p);
  for (auto& s : gScatter) { auto it = gThings.find(s.model); if (it != gThings.end()) for (auto& i : s.at) for (size_t b = 0; b < it->second.places.size(); b++) if (it->second.places[b].ground >= 0) add(it->second, b, i.pos, i.rot, i.scale, i.tint, 1, false, v, ground[size_t(it->second.places[b].ground)], nullptr, nullptr); }
  std::vector<u32> idx; auto take = [&](const std::vector<u32>& from) { Batch b{u32(idx.size()), u32(from.size())}; idx.insert(idx.end(), from.begin(), from.end()); return b; };
  gSectors.clear(); for (auto& p : piles) { bool any = false; for (int g = 0; g < G_KINDS; g++) { p.s.part[g] = take(p.part[g]); any |= p.s.part[g].count > 0; } if (any) gSectors.push_back(p.s); } gGroundParts.clear(); for (auto& g : ground) gGroundParts.push_back(take(g));
  if (!gVao) { glGenVertexArrays(1, &gVao); GLuint b[3]; glGenBuffers(3, b); gVbo = b[0]; gIbo = b[1]; gStillVbo = b[2]; glGenVertexArrays(1, &gStill.vao); }
  glBindVertexArray(gVao); glBindBuffer(GL_ARRAY_BUFFER, gVbo); glBufferData(GL_ARRAY_BUFFER, GLsizeiptr(v.size() * sizeof(WorldVertex)), v.data(), GL_STATIC_DRAW); attribs(); glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, gIbo); glBufferData(GL_ELEMENT_ARRAY_BUFFER, GLsizeiptr(idx.size() * 4), idx.data(), GL_STATIC_DRAW);
  glBindVertexArray(gStill.vao); glBindBuffer(GL_ARRAY_BUFFER, gStillVbo); glBufferData(GL_ARRAY_BUFFER, GLsizeiptr(still.size() * 16), still.data(), GL_STATIC_DRAW); glEnableVertexAttribArray(0); glVertexAttribPointer(0, 4, GL_FLOAT, GL_FALSE, 16, nullptr); glBindVertexArray(0); gStill.count = int(still.size()); gStill.version++;
  logf("lot put together: %zu triangles, %zu corners, %zu for shadows, %.2f s", idx.size() / 3, v.size(), still.size() / 3, plat::seconds() - t0);
}

void drawWorld(const View& v) {
  const Frame& f = *v.f; std::vector<std::pair<float, const Sector*>> see; for (auto& s : gSectors) if (inView(v, s.lo, s.hi)) { vec3 q = vmax(s.lo, vmin(s.hi, v.eye)); see.push_back({length(q - v.eye), &s}); } std::sort(see.begin(), see.end(), [](auto& a, auto& b) { return a.first < b.first; });
  auto start = [&](Shader& s) { begin(s, v, true); glows(s, v); vec4 id[3] = {{1, 0, 0, 0}, {0, 1, 0, 0}, {0, 0, 1, 0}}; s.v4a("uRow", id, 3); s.v4("uTint", {1, 1, 1, 1}); };
  auto pictures = [&](Shader& s, int g) { s.tex("uAlb", 0, g == G_LARGE ? gLarge.id : g == G_SMALL ? gMid.id : gCut.id, GL_TEXTURE_2D_ARRAY); if (g != G_CUT) s.tex("uNrm", 1, g == G_LARGE ? gLargeN.id : gMidN.id, GL_TEXTURE_2D_ARRAY); };
  auto movers = [&](Shader& s, int from, int to) {
    for (auto& p : f.props) {
      auto it = gThings.find(p.model); if (it == gThings.end() || p.fade < 0.5f) continue; Thing& t = it->second; const Model& m = gModels[size_t(p.model)]; vec3 c = p.pos + rotate(p.rot, m.center * p.scale); float r = m.radius * p.scale; if (!inView(v, c, r)) continue; if (!t.own.vao) own(t);
      bool any = false; for (int g = from; g < to; g++) any |= t.own.part[g].count > 0; if (!any) continue;
      vec4 row[3]; rows(p.pos, p.rot, p.scale, &row[0].x, &row[1].x, &row[2].x); s.v4a("uRow", row, 3); s.v4("uTint", V4(p.tint, p.glow)); nearLamps(s, c - vec3{r, r, r} * 0.6f, c + vec3{r, r, r} * 0.6f); glBindVertexArray(t.own.vao); for (int g = from; g < to; g++) if (t.own.part[g].count) { pictures(s, g); drawBatch(t.own.part[g]); }
    }
  };
  auto still = [&](Shader& s, int from, int to) { for (auto& [d, q] : see) { bool any = false; for (int g = from; g < to; g++) any |= q->part[g].count > 0; if (!any) continue; nearLamps(s, q->lo, q->hi); glBindVertexArray(gVao); for (int g = from; g < to; g++) if (q->part[g].count) { pictures(s, g); drawBatch(q->part[g]); } } };
  glEnable(GL_CULL_FACE); start(sWorld); still(sWorld, G_LARGE, G_CUT); movers(sWorld, G_LARGE, G_CUT);
  glDisable(GL_CULL_FACE); glEnable(GL_SAMPLE_ALPHA_TO_COVERAGE); glColorMask(GL_TRUE, GL_TRUE, GL_TRUE, GL_FALSE); start(sWorldCut); still(sWorldCut, G_CUT, G_KINDS); movers(sWorldCut, G_CUT, G_KINDS); glColorMask(GL_TRUE, GL_TRUE, GL_TRUE, GL_TRUE); glDisable(GL_SAMPLE_ALPHA_TO_COVERAGE);
}

void drawGround(const View& v) {
  glEnable(GL_CULL_FACE); glBindVertexArray(gVao); int soft[4], n = 0; for (size_t i = 0; i < gLamps.size() && n < 4; i++) if (!gLamps[i].shadow && gLamps[i].power > 0) soft[n++] = int(i);
  for (int turn = 0; turn < 2; turn++) {
    Shader& s = turn ? sPainted : sGround; bool begun = false;
    for (size_t i = 0; i < gGroundParts.size(); i++) {
      const GroundKind& g = gKinds[i]; if (!gGroundParts[i].count || (g.kind > 1.5f) != (turn == 1)) continue;
      if (!begun) { begun = true; begin(s, v, true); glows(s, v); s.i("uNumNear", n); if (n) glUniform1iv(s.loc("uNear"), n, soft); s.tex("uMarks", 2, gGround.color[0]); s.tex("uNoise", 3, gClouds); groundLight(s); if (turn) { glEnable(GL_BLEND); glBlendEquation(GL_FUNC_ADD); glBlendFuncSeparate(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA, GL_ZERO, GL_ONE); glDepthMask(GL_FALSE); glEnable(GL_POLYGON_OFFSET_FILL); glPolygonOffset(-3, -60); } }
      s.tex("uAlb", 0, g.pics.color); s.tex("uNrm", 1, g.pics.relief); s.f("uKind", g.kind); s.f("uBump", g.d.bump); drawBatch(gGroundParts[i]);
    }
    if (turn && begun) { glDisable(GL_BLEND); glDepthMask(GL_TRUE); glDisable(GL_POLYGON_OFFSET_FILL); }
  }
}
}  // namespace gfx::lite
