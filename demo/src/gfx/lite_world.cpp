#include <algorithm>
#include <cstring>
#include "gfx/lite_parts.h"
#include "platform/platform.h"

namespace gfx::lite {
namespace {
struct WorldVertex { vec3 pos; u32 normal, tangent; float uv[2]; u8 color[4], paint[4], misc[4]; };                       // see lite_world.vert
struct Lit { u8 beam[8], glow[4]; };                                                                                      // what such a corner knows about the lamps that never move, see settle: how much of eight beams gets there (square root); colour and strength (fourth root) of what neon, windows and bulbs give it
enum { G_LARGE, G_SMALL, G_CUT, G_SHEER, G_KINDS };                                                                       // pictures of 1024, of 512, cut-outs (512), and what one sees through (512, with the cut-outs)
struct Place { int group = G_SMALL, ground = -1, users = 0; float layer = 0, kind = 0, shine = 0; vec3 color{1, 1, 1}; float tile = 1; bool shadow = true, both = false, own = false; std::string pictures; };      // where a material's pictures went, and how it is drawn. users: how many things have it. both: it has two sides and no holes. own: it came with a place. pictures: their name in gLayers. kind: 0 plain, 1 glass, 2 a lamp, 3 painted, 4 thin
struct GroundKind { MaterialDef d; Pair pics; float kind = 0; };                                                          // kind: 0 ground, 1 loose stones, 2 prints and wear painted on top
struct Batch { u32 first = 0, count = 0, inner = 0; };                                                                    // inner: how many of them can be seen from inside the ring; those come first
struct GroundPart { Batch part; int kind = 0; vec3 lo{1e9f, 1e9f, 1e9f}, hi{-1e9f, -1e9f, -1e9f}; };
struct Sector { Batch part[2][G_KINDS]; std::vector<vec4> trucks; bool far = false; vec3 lo{1e9f, 1e9f, 1e9f}, hi{-1e9f, -1e9f, -1e9f}; std::vector<vec3> at, up; std::vector<float> light, gain, power; std::vector<u64> key, fixed; };      // part: all of it, once with the whole trucks and once with their second, much smaller mesh; trucks: where they stand, and how large; far: the second is drawn. at, up: some of its corners and which way they face; light: what every lamp gives each of them; gain: how much a lamp matters here; fixed: the lamps its corners know about, by their keys
struct Layer { int at = 0, users = 0; };
struct Moving { GLuint vao = 0, buf[2] = {0, 0}; Batch part[G_KINDS], lamps; };                                                                   // a thing that can move has its own buffers. lamps: what shines on it, once more for its glow
struct Thing { SmallMesh mesh; std::vector<Place> places; Moving own; };

Shaders sWorld, sWorldCut, sWorldSheer, sGround, sPainted; Shader sNeon; Stack gLarge{1024}, gLargeN{1024, false}, gMid{512}, gMidN{512, false}, gCut{512};
std::unordered_map<int, Thing> gThings; std::unordered_map<std::string, Layer> gLayers; std::unordered_map<std::string, Place> gPlaces; std::vector<GroundKind> gKinds;
std::vector<Sector> gSectors; std::vector<GroundPart> gGroundParts; Batch gNeon; GLuint gVao = 0, gVbo = 0, gIbo = 0; Still gStill; GLuint gStillVbo = 0, gLitVbo = 0; int gVersion = -1; size_t gStones = 0;
std::vector<u64> gKnown; float gGlowSum = 0, gGlowTop = 1, gGlowK = 0; std::vector<Glow> gUnknown;      // the small lights the corners know about: which, how bright all of them were, the brightest a corner can get, and how bright they are now. gUnknown: the others, like the one a creature carries

u8 byte(float x) { return u8(sat(x) * 255 + 0.5f); }
Place place(const std::string& name, const Defs& defs) {
  auto it = gPlaces.find(name); if (it != gPlaces.end()) { it->second.users++; return it->second; }
  MaterialDef d = findMaterial(defs, name); Place p; p.users = 1; const bool lit = d.shines(); p.color = d.tint; p.tile = d.tile; p.kind = d.flags & MAT_GLASS ? 1.0f : lit ? 2.0f : 0.0f; if (lit) { p.color = d.glow; p.shine = d.glowK > 0 ? d.glowK : 1; } p.shadow = !(d.flags & (MAT_NOSHADOW | MAT_PAINTED)) && !lit; p.own = d.flags & MAT_OWN; if ((d.flags & MAT_THIN) && !lit) p.kind = 4; if (d.flags & MAT_PAINTED) { const vec3 c = (lit ? d.glow : d.tint) * (d.glowK > 0 ? d.glowK : 1.0f); p.kind = 3; p.shine = maxf(maxf(c.x, maxf(c.y, c.z)) * 0.5f, 1); p.color = c * (1 / p.shine); }
  bool cut = d.flags & MAT_ALPHA; p.both = (d.flags & MAT_TWOSIDE) && !cut; bool onGround = (d.flags & MAT_GROUND) || name == "tracks" || name == "rock";
  if (onGround) { GroundKind g; g.d = d; g.kind = cut ? 2.0f : name == "rock" ? 1.0f : 0.0f; int size = name == "rock" || name == "dirt" ? 512 : 1024; g.pics = uploadPair(readPictures(d, USE_GROUND, size, size)); for (size_t i = 0; i < gKinds.size() && p.ground < 0; i++) if (!gKinds[i].pics.color) p.ground = int(i); if (p.ground < 0) { p.ground = int(gKinds.size()); gKinds.emplace_back(); } gKinds[size_t(p.ground)] = g; return gPlaces[name] = p; }
  p.group = d.flags & MAT_SHEER ? G_SHEER : cut ? G_CUT : name == "truck_paint" || name == "truck_parts" || name == "signs" || name == "props" || (d.flags & MAT_LARGE) ? G_LARGE : G_SMALL; int size = p.group == G_LARGE ? 1024 : 512;
  std::string& key = p.pictures; key = d.albedo + "|" + d.normal + "|" + d.orm + "|" + std::to_string(d.rough) + std::to_string(d.metal) + std::to_string(d.bump) + char('0' + p.group); auto l = gLayers.find(key);
  if (l == gLayers.end()) { Pictures q = readPictures(d, USE_WORLD, size, size); int at; if (cut) at = gCut.add(std::move(q.color)); else { Stack &a = p.group == G_LARGE ? gLarge : gMid, &b = p.group == G_LARGE ? gLargeN : gMidN; at = a.add(std::move(q.color)); b.add(std::move(q.relief)); } l = gLayers.emplace(key, Layer{at, 0}).first; }
  l->second.users++; p.layer = float(l->second.at); return gPlaces[name] = p;
}

float speckle(float x, float y) {                               // vnoise in common.glsl
  auto fr = [](float a) { return a - floorf(a); }; auto h = [&](float a, float b) { vec3 q{fr(a * 0.1031f), fr(b * 0.1031f), fr(a * 0.1031f)}; q += vec3{1, 1, 1} * dot(q, vec3{q.y, q.z, q.x} + vec3{33.33f, 33.33f, 33.33f}); return fr((q.x + q.y) * q.z); };
  float i = floorf(x), j = floorf(y), u = x - i, v = y - j; u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v); return lerpf(lerpf(h(i, j), h(i + 1, j), u), lerpf(h(i, j + 1), h(i + 1, j + 1), u), v);
}
void attribs() {
  const int st = sizeof(WorldVertex); auto on = [&](GLuint at, int n, GLenum type, bool norm, size_t from) { glEnableVertexAttribArray(at); glVertexAttribPointer(at, n, type, norm ? GL_TRUE : GL_FALSE, st, (void*)from); };
  on(0, 3, GL_FLOAT, false, offsetof(WorldVertex, pos)); on(1, 4, GL_INT_2_10_10_10_REV, true, offsetof(WorldVertex, normal)); on(2, 4, GL_INT_2_10_10_10_REV, true, offsetof(WorldVertex, tangent)); on(3, 2, GL_FLOAT, false, offsetof(WorldVertex, uv)); on(4, 4, GL_UNSIGNED_BYTE, true, offsetof(WorldVertex, color)); on(5, 4, GL_UNSIGNED_BYTE, true, offsetof(WorldVertex, paint)); on(6, 4, GL_UNSIGNED_BYTE, true, offsetof(WorldVertex, misc));
}
// One submesh, set down in the world (or left where it is, with its tint still to come), added to a list of corners.
void add(const Thing& t, size_t sub, const vec3& pos, const quat& rot, float scale, vec3 tint, float glow, bool moves, std::vector<WorldVertex>& verts, std::vector<u32>& idx, vec3* lo, vec3* hi, size_t level = 0) {
  const Level& l = t.mesh.levels[level]; const Range& r = l.subs[sub]; const Place& pl = t.places[sub]; if (!r.count) return; std::vector<u32> at(l.numVerts, ~0u); const size_t first = idx.size(), corners = verts.size();
  for (u32 i = 0; i < r.count; i++) {
    u32 k = l.indices[r.first + i];
    if (at[k] == ~0u) {
      at[k] = u32(verts.size()); Vertex v = unpack(t.mesh, l, k); WorldVertex w{}; w.pos = pos + rotate(rot, vec3{v.pos[0], v.pos[1], v.pos[2]} * scale); w.normal = packDir(rotate(rot, {v.normal[0], v.normal[1], v.normal[2]}), 1); w.tangent = packDir(rotate(rot, {v.tangent[0], v.tangent[1], v.tangent[2]}), v.tangent[3]);
      w.uv[0] = v.uv[0] * pl.tile; w.uv[1] = v.uv[1] * pl.tile; w.color[0] = v.color[0]; w.color[1] = pl.ground >= 0 || v.color[1] == 255 ? v.color[1] : byte(1 - sat(1 - float(v.color[1]) / 255) * (0.75f + 0.5f * speckle(w.pos.x * 3.1f + w.pos.z * 2.3f, w.pos.y * 3.1f + w.pos.z * 2.3f))); w.color[2] = v.color[3]; w.color[3] = moves ? v.color[2] : 0; vec3 c = pl.color; if (!moves) c = c * lerp(vec3{1, 1, 1}, tint, float(v.color[2]) / 255.0f);
      for (int j = 0; j < 3; j++) w.paint[j] = byte(sqrtf(maxf(c[j], 0) * 0.5f)); w.misc[0] = u8(pl.layer); w.misc[1] = u8(pl.kind); w.misc[2] = byte(sqrtf(pl.shine * (pl.kind > 2.5f ? 1 : glow) / 32)); if (lo) { *lo = vmin(*lo, w.pos); *hi = vmax(*hi, w.pos); } verts.push_back(w);
    }
    idx.push_back(at[k]);
  }
  if (!pl.both) return; const u32 n = u32(verts.size() - corners); const size_t last = idx.size();      // cloth and sheets that one sees from behind too: once more, turned over
  for (u32 i = 0; i < n; i++) { WorldVertex w = verts[corners + i]; w.normal = packDir(unpackDir(w.normal) * -1.0f, 1); w.tangent ^= 0x80000000u; verts.push_back(w); } for (size_t i = first; i < last; i += 3) for (size_t j : {0, 2, 1}) idx.push_back(idx[i + j] + n);
}
// Lamps light corners only. Where the light on an edge is not what its two ends say (a pool of light in the middle of a wall), it is cut in half, as often as that helps. The ends alone decide, so the triangle next door cuts it too and no gap opens.
size_t gCuts = 0;
void finer(std::vector<WorldVertex>& v, std::vector<u32>& list, size_t from) {
  auto sum = [](vec3 p) { float s = 0; for (auto& l : gLamps) { Lamp one = l; one.power = maxf(l.power, 1); s += reach(one, p); } return s; }; std::unordered_map<u32, float> lit; auto at = [&](u32 i) { auto [it, fresh] = lit.emplace(i, 0.0f); if (fresh) it->second = sum(v[i].pos); return it->second; };
  for (int turn = 0; turn < 4 && gCuts < 60000; turn++) {
    std::unordered_map<u64, u32> halves; std::vector<u32> out; bool any = false;
    auto half = [&](u32 a, u32 b) -> u32 { // the corner in the middle of an edge, or none
      const vec3 p = v[a].pos, q = v[b].pos; const float l = length(p - q); if (l < 0.9f) return ~0u; const u64 key = a < b ? u64(a) << 32 | b : u64(b) << 32 | a; auto it = halves.find(key); if (it != halves.end()) return it->second;
      const float x = at(a), y = at(b), m = sum((p + q) * 0.5f), most = maxf(m, maxf(x, y)); u32& to = halves[key]; to = ~0u; if (fabsf(m - (x + y) * 0.5f) < 0.10f * most + 0.006f && l < 6 + length(flat(p + q)) * 0.3f) return to;
      const WorldVertex &A = v[a], &B = v[b]; WorldVertex w = A; w.pos = (p + q) * 0.5f; w.normal = packDir(normalize(unpackDir(A.normal) + unpackDir(B.normal)), 1); w.tangent = packDir(normalize(unpackDir(A.tangent) + unpackDir(B.tangent)), (A.tangent >> 30) == 1 ? 1.0f : -1.0f); for (int j = 0; j < 2; j++) w.uv[j] = (A.uv[j] + B.uv[j]) * 0.5f; for (int j = 0; j < 4; j++) { w.color[j] = u8((A.color[j] + B.color[j] + 1) / 2); w.paint[j] = u8((A.paint[j] + B.paint[j] + 1) / 2); }
      to = u32(v.size()); v.push_back(w); lit[to] = m; return to;
    };
    for (size_t i = from; i < list.size(); i += 3) {
      const u32 t[3] = {list[i], list[i + 1], list[i + 2]}; u32 h[3]; int n = 0; for (int k = 0; k < 3; k++) { h[k] = half(t[k], t[(k + 1) % 3]); n += h[k] != ~0u; } auto tri = [&](u32 a, u32 b, u32 c) { out.insert(out.end(), {a, b, c}); }; if (!n) { tri(t[0], t[1], t[2]); continue; } any = true; gCuts += size_t(n);
      if (n == 3) { tri(t[0], h[0], h[2]); tri(h[0], t[1], h[1]); tri(h[2], h[1], t[2]); tri(h[0], h[1], h[2]); continue; }
      for (int k = 0; k < 3; k++) { const u32 a = t[k], b = t[(k + 1) % 3], c = t[(k + 2) % 3], ab = h[k], bc = h[(k + 1) % 3], ca = h[(k + 2) % 3]; if (n == 1 && ab != ~0u) { tri(a, ab, c); tri(ab, b, c); break; } if (n == 2 && ca == ~0u) { tri(a, ab, c); tri(ab, b, bc); tri(ab, bc, c); break; } }
    }
    if (!any) return; list.resize(from); list.insert(list.end(), out.begin(), out.end());
  }
}
void own(Thing& t) {
  std::vector<WorldVertex> v; std::vector<u32> idx; for (int g = 0; g < G_KINDS; g++) { t.own.part[g].first = u32(idx.size()); for (size_t s = 0; s < t.places.size(); s++) if (t.places[s].ground < 0 && t.places[s].group == g) add(t, s, {}, {}, 1, {1, 1, 1}, 1, true, v, idx, nullptr, nullptr); t.own.part[g].count = t.own.part[g].inner = u32(idx.size()) - t.own.part[g].first; }
  t.own.lamps.first = u32(idx.size()); for (size_t s = 0; s < t.places.size(); s++) if (t.places[s].own && t.places[s].kind == 2 && t.places[s].group == G_SMALL) add(t, s, {}, {}, 1, {1, 1, 1}, 1, true, v, idx, nullptr, nullptr); t.own.lamps.count = t.own.lamps.inner = u32(idx.size()) - t.own.lamps.first;
  GLuint* b = t.own.buf; glGenBuffers(2, b); glGenVertexArrays(1, &t.own.vao); glBindVertexArray(t.own.vao); glBindBuffer(GL_ARRAY_BUFFER, b[0]); glBufferData(GL_ARRAY_BUFFER, GLsizeiptr(v.size() * sizeof(WorldVertex)), v.data(), GL_STATIC_DRAW); attribs(); glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, b[1]); glBufferData(GL_ELEMENT_ARRAY_BUFFER, GLsizeiptr(idx.size() * 4), idx.data(), GL_STATIC_DRAW); glBindVertexArray(0);
}
// Tells the shader about the lamps that light something the most, eight at the most; the last ones fade out, so that nothing jumps when two change places, and what is lost that way the others give. e: how much each lamp gives; have: what it gets already; least: not worth it below this
void nearLamps(Shader& s, const std::vector<float>& e, size_t most = 8, float least = 0.0005f, float have = 0) {
  std::vector<int> best; for (size_t i = 0; i < e.size(); i++) if (e[i] > least) best.push_back(int(i)); std::sort(best.begin(), best.end(), [&](int a, int b) { return e[size_t(a)] > e[size_t(b)]; });
  GLint n[8]; float w[8], after = best.size() > most ? e[size_t(best[most])] : least, all = have, got = have; int c = 0; for (int i : best) all += e[size_t(i)]; for (; size_t(c) < most && size_t(c) < best.size(); c++) { n[c] = best[size_t(c)]; float x = e[size_t(n[c])]; w[c] = sat((x - after) / (0.3f * x)); got += w[c] * x; }
  for (int k = 0; k < c; k++) w[k] *= minf(all / maxf(got, 1e-6f), 2); s.i("uNumNear", c); if (c) { glUniform1iv(s.loc("uNear"), c, n); glUniform1fv(s.loc("uNearK"), c, w); }
}
// How much every lamp matters for a part of the lot that never moves: only looked at again when a lamp moves or changes. even: as if all were equally strong
void weigh(Sector& q, bool even = false) {
  size_t nl = gLamps.size(), n = q.at.size(); bool fresh = q.key.size() != nl; if (fresh) { q.key.assign(nl, 0); q.power.assign(nl, -1); q.gain.assign(nl, 0); q.light.assign(nl * n, 0); }
  for (size_t i = 0; i < nl; i++) {
    const Lamp& l = gLamps[i]; float power = even ? 1.0f : l.power; if (q.key[i] != l.key || q.power[i] < 0) { Lamp one = l; one.power = 1; for (size_t k = 0; k < n; k++) { float x = reach(one, q.at[k]); q.light[i * n + k] = x > 0 ? x * (0.1f + 0.9f * maxf(dot(q.up[k], normalize(l.pos - q.at[k])), 0)) : 0; } q.key[i] = l.key; fresh = true; }
    if (q.power[i] != power) { q.power[i] = power; fresh = true; }
  }
  if (!fresh) return;                                           // a lamp counts by its share of the light at every corner: one that dazzles a single bumper must not push out four that light all the rest
  std::fill(q.gain.begin(), q.gain.end(), 0.0f);
  for (size_t k = 0; k < n; k++) { float sum = 0.01f; for (size_t i = 0; i < nl; i++) sum += q.light[i * n + k] * q.power[i]; for (size_t i = 0; i < nl; i++) q.gain[i] += q.light[i * n + k] * q.power[i] / (sum * float(n)); }
}
constexpr float BEAM = 1.3f;                                    // the middle of a beam, see beam() in lite_beam.glsl
size_t fixedLamps(Shader& s, const Sector* q, std::vector<float>* e, float* have) {    // the lamps the corners know about: where they are and how bright they are now. e: takes them off this list. Returns how many
  size_t n = 0; vec4 at[8], col[8]; for (auto& a : at) a = {0, -50, 0, 0}; if (q) for (size_t k = 0; k < q->fixed.size(); k++) for (size_t i = 0; i < gLamps.size(); i++) if (gLamps[i].key == q->fixed[k]) { const Lamp& l = gLamps[i]; at[k] = V4(l.pos, 0); col[k] = V4(l.color * (l.power * BEAM), l.power * BEAM); *have += (*e)[i]; (*e)[i] = 0; n++; break; }
  s.v4a("uFixAt", at, 8); s.v4a("uFixCol", col, 8); return n;
}
void nearLamps(Shader& s, Sector& q) { weigh(q); std::vector<float> e = q.gain; float have = 0; size_t n = fixedLamps(s, &q, &e, &have); nearLamps(s, e, n < 4 ? 8 - n : 4, n ? 0.01f : 0.0005f, have); }
void nearLamps(Shader& s, vec3 middle, float r) { std::vector<float> e; for (auto& l : gLamps) { float x = 0; for (vec3 d : {vec3{0, 0, 0}, vec3{r, 0, 0}, vec3{-r, 0, 0}, vec3{0, 0, r}, vec3{0, 0, -r}, vec3{0, r, 0}}) x += reach(l, middle + d) / 6; e.push_back(x); } nearLamps(s, e); }
// What faces away from everywhere inside the ring (the far side of the trucks, the undersides of small stones) need not be drawn as long as the camera is in there.
constexpr float RING = 6.5f, LOW = 0.1f, HIGH = 3.0f;
bool inRing(const View& v) { return length(flat(v.eye)) < RING && v.eye.y > LOW && v.eye.y < HIGH; }
bool facesRing(const std::vector<WorldVertex>& v, const u32* t, bool stone) { vec3 a = v[t[0]].pos, n = cross(v[t[1]].pos - a, v[t[2]].pos - a); if (stone) return n.y > -0.25f * length(n); return RING * length(flat(n)) + maxf(n.y * LOW, n.y * HIGH) > dot(n, a); }
void drawBatch(const Batch& b, bool all) { u32 n = all ? b.count : b.inner; if (!n) return; glDrawElements(GL_TRIANGLES, GLsizei(n), GL_UNSIGNED_INT, (void*)(size_t(b.first) * 4)); drawn(int(n / 3)); }
}  // namespace

bool worldInit() { return sNeon.load("lite_neon") && sWorld.load("lite_world") && sWorldCut.load("lite_world", "#define ALPHA") && sWorldSheer.load("lite_world", "#define ALPHA\n#define SHEER") && sGround.load("lite_ground") && sPainted.load("lite_ground", "#define PAINTED"); }
const Still& stillShadows() { return gStill; }

void addThing(int model, SmallMesh&& s, const Defs& defs) { Thing& t = gThings[model]; t.mesh = std::move(s); for (auto& n : t.mesh.materials) t.places.push_back(place(n, defs)); }

void dropThing(int model) {                                      // and the pictures nobody else needs
  auto it = gThings.find(model); if (it == gThings.end()) return; Thing& t = it->second; if (t.own.vao) { glDeleteVertexArrays(1, &t.own.vao); glDeleteBuffers(2, t.own.buf); }
  for (auto& n : t.mesh.materials) {
    auto p = gPlaces.find(n); if (p == gPlaces.end() || --p->second.users > 0) continue; const Place& pl = p->second;
    if (pl.ground >= 0) { GroundKind& g = gKinds[size_t(pl.ground)]; glDeleteTextures(1, &g.pics.color); glDeleteTextures(1, &g.pics.relief); g = GroundKind(); }
    else if (auto l = gLayers.find(pl.pictures); l != gLayers.end() && --l->second.users == 0) { const int at = l->second.at; if (pl.group >= G_CUT) gCut.drop(at); else if (pl.group == G_LARGE) { gLarge.drop(at); gLargeN.drop(at); } else { gMid.drop(at); gMidN.drop(at); } gLayers.erase(l); }
    gPlaces.erase(p);
  }
  gThings.erase(it); gVersion = -1;
}

void prepareWorld(const Frame& f) {
  gLarge.finish(); gLargeN.finish(); gMid.finish(); gMidN.finish(); gCut.finish(); size_t stones = 0; for (auto& s : gScatter) stones += s.at.size();
  auto name = [](const Glow& g) { u64 k = 7; for (float x : {g.pos.x, g.pos.y, g.pos.z, g.radius}) { u32 b; memcpy(&b, &x, 4); k = (k ^ b) * 1099511628211ull; } return k; }; auto bright = [](const Glow& g) { return g.color.x + g.color.y + g.color.z; };
  float now = 0, could = 0; gUnknown.clear(); for (auto& g : f.glows) { if (g.own < 0) could += bright(g); if (g.own < 0 && std::find(gKnown.begin(), gKnown.end(), name(g)) != gKnown.end()) now += bright(g); else gUnknown.push_back(g); } gGlowK = gGlowSum > 0 ? gGlowTop * now / gGlowSum : 0;
  if (gVersion == gStaticVersion && stones == gStones && (gGlowSum > 0 || could <= 0)) return;
  double t0 = plat::seconds(); gVersion = gStaticVersion; gStones = stones; constexpr int SLICES = 12; gCuts = 0; struct Pile { std::vector<u32> part[G_KINDS], big[2][G_KINDS]; Sector s; }; std::vector<Pile> piles((SLICES + 4) * 2); std::vector<WorldVertex> v; { size_t room = 0; auto count = [&](int model, size_t n) { auto it = gThings.find(model); if (it != gThings.end()) for (auto& l : it->second.mesh.levels) room += l.numVerts * n; }; for (auto& p : gStatic) count(p.model, 1); for (auto& s : gScatter) count(s.model, s.at.size()); v.reserve(room); } std::vector<std::vector<u32>> ground(gKinds.size()); std::vector<vec4> still; std::vector<u32> neon;
  auto pileAt = [&](vec3 c, bool wide) -> Pile& { float a = (atan2f(c.x, c.z) + PI) / TAU; return piles[(length(flat(c)) > 32 ? size_t(SLICES + int(a * 4) % 4) : size_t(int(a * SLICES) % SLICES)) + (wide ? SLICES + 4 : 0)]; };      // the lot is cut like a cake, and what lies further out into four parts; once more for what lies all over it, or no slice behind the camera could be left out
  auto put = [&](const Prop& p) {      // fade 0: it is drawn elsewhere, because it moves, and only its shadow stands here
    auto it = gThings.find(p.model); if (it == gThings.end()) return; const Thing& t = it->second; const Model& m = gModels[size_t(p.model)]; vec3 c = p.pos + rotate(p.rot, m.center * p.scale); float d = length(flat(c)); bool wide = m.radius * p.scale > 9, two = !wide && t.mesh.levels.size() > 1; Pile& q = pileAt(c, false); const bool drawn = p.fade > 0.5f; if (two && drawn) q.s.trucks.push_back(V4(c, m.radius * p.scale));
    if (drawn) for (size_t s = 0; s < t.places.size(); s++) { const Place& pl = t.places[s]; if (pl.ground >= 0) add(t, s, p.pos, p.rot, p.scale, p.tint, p.glow, false, v, ground[size_t(pl.ground)], nullptr, nullptr); else if (two) for (size_t k : {0, 1}) add(t, s, p.pos, p.rot, p.scale, p.tint, p.glow, false, v, q.big[k][pl.group], &q.s.lo, &q.s.hi, k); else if (!wide) { std::vector<u32>& to = q.part[pl.group]; const size_t from = to.size(); add(t, s, p.pos, p.rot, p.scale, p.tint, p.glow, false, v, to, &q.s.lo, &q.s.hi); if (pl.own && pl.kind == 2 && pl.group == G_SMALL) neon.insert(neon.end(), to.begin() + long(from), to.end()); if (pl.own && pl.kind < 1.5f && pl.group < G_CUT) finer(v, to, from); }
      else { // litter all over the lot, the icehouse, the hills: every triangle goes where it lies
        std::vector<u32> all; add(t, s, p.pos, p.rot, p.scale, p.tint, p.glow, false, v, all, nullptr, nullptr); if (pl.kind == 2 && pl.group == G_SMALL) neon.insert(neon.end(), all.begin(), all.end()); if (pl.own && pl.kind < 1.5f && pl.group < G_CUT) finer(v, all, 0);
        for (size_t i = 0; i < all.size(); i += 3) { vec3 e[3] = {v[all[i]].pos, v[all[i + 1]].pos, v[all[i + 2]].pos}; Pile& w = pileAt((e[0] + e[1] + e[2]) * (1 / 3.0f), true); for (size_t j = 0; j < 3; j++) { w.part[pl.group].push_back(all[i + j]); w.s.lo = vmin(w.s.lo, e[j]); w.s.hi = vmax(w.s.hi, e[j]); } }
      } }
    if (p.shadow && d < 40) for (size_t s = 0; s < t.places.size(); s++) if (t.places[s].shadow) { const Range& g = t.mesh.shadow.subs[s]; for (u32 i = 0; i < g.count; i++) { Vertex a = unpack(t.mesh, t.mesh.shadow, t.mesh.shadow.indices[g.first + i]); still.push_back(V4(p.pos + rotate(p.rot, vec3{a.pos[0], a.pos[1], a.pos[2]} * p.scale), float(p.light))); } }
  };
  for (auto& p : gStatic) put(p);
  for (auto& s : gScatter) { auto it = gThings.find(s.model); if (it != gThings.end()) for (auto& i : s.at) for (size_t b = 0; b < it->second.places.size(); b++) if (it->second.places[b].ground >= 0) add(it->second, b, i.pos, i.rot, i.scale, i.tint, 1, false, v, ground[size_t(it->second.places[b].ground)], nullptr, nullptr); }
  std::vector<u32> idx; enum { TWO_SIDED, SOLID, STONES }; auto lamplit = [](vec3 p) { for (auto& l : gLamps) if (reach(l, p) > 0.01f) return true; return false; };
  auto take = [&](const std::vector<u32>& from, int how) { Batch b{u32(idx.size()), u32(from.size()), 0}; for (bool ring : {true, false}) { for (size_t i = 0; i < from.size(); i += 3) if ((how == TWO_SIDED || facesRing(v, &from[i], how == STONES)) == ring) idx.insert(idx.end(), &from[i], &from[i] + 3); if (ring) b.inner = u32(idx.size()) - b.first; } return b; };
  gNeon = take(neon, TWO_SIDED); gSectors.clear(); for (auto& p : piles) { bool any = false; for (size_t k : {0, 1}) for (int g = 0; g < G_KINDS; g++) {
      if (k && p.s.trucks.empty()) { p.s.part[k][g] = p.s.part[0][g]; continue; } std::vector<u32> all = p.part[g]; all.insert(all.end(), p.big[k][g].begin(), p.big[k][g].end()); p.s.part[k][g] = take(all, g >= G_CUT ? TWO_SIDED : SOLID); any |= !all.empty();
    } if (!any) continue;
    std::vector<u32> lit; for (auto* k : {p.part, p.big[0]}) for (int g = 0; g < G_KINDS; g++) for (u32 c : k[g]) if (length(flat(v[c].pos)) < 22 || lamplit(v[c].pos)) lit.push_back(c);      // only where the lamps get to: most of a slice is far out in the dark
    for (size_t k = 0; k < 128 && k < lit.size(); k++) { const WorldVertex& w = v[lit[lit.size() < 128 ? k : k * lit.size() / 128]]; p.s.at.push_back(w.pos); p.s.up.push_back(unpackDir(w.normal)); } gSectors.push_back(p.s); } 
  gGroundParts.clear(); for (size_t k = 0; k < ground.size(); k++) { // the ground itself in one piece, the thousands of small stones on it as a round middle and slices around that
    bool stones = gKinds[k].kind == 1; std::vector<u32> cut[SLICES + 1]; GroundPart part[SLICES + 1]; const std::vector<u32>& g = ground[k];
    for (size_t i = 0; i < g.size(); i += 3) { vec3 p = v[g[i]].pos; size_t a = stones && length(flat(p)) > 7 ? 1 + size_t((atan2f(p.x, p.z) + PI) / TAU * SLICES) % SLICES : 0; for (size_t j = i; j < i + 3; j++) { cut[a].push_back(g[j]); part[a].lo = vmin(part[a].lo, v[g[j]].pos); part[a].hi = vmax(part[a].hi, v[g[j]].pos); } }
    for (size_t a = 0; a <= SLICES; a++) if (!cut[a].empty()) { part[a].part = take(cut[a], stones ? STONES : SOLID); part[a].kind = int(k); gGroundParts.push_back(part[a]); }
  }
  if (!gVao) { glGenVertexArrays(1, &gVao); GLuint b[4]; glGenBuffers(4, b); gVbo = b[0]; gIbo = b[1]; gStillVbo = b[2]; gLitVbo = b[3]; glGenVertexArrays(1, &gStill.vao); }
  // Every part gets corners of its own, in the order in which they are drawn.
  std::vector<u32> order, where(v.size()), mark(v.size(), 0); order.reserve(v.size() + v.size() / 16); u32 turn = 0; struct Run { size_t from, to; const Sector* q; }; std::vector<Run> runs;
  auto settle = [&](u32 a, u32 b, const Sector* q) { turn++; size_t from = order.size(); for (u32 i = a; i < b; i++) { u32& c = idx[i]; if (mark[c] != turn) { mark[c] = turn; where[c] = u32(order.size()); order.push_back(c); } c = where[c]; } runs.push_back({from, order.size(), q}); };
  // The eight lamps that matter the most to a part of the lot, by themselves. The ones that move (the truck that drives up, the spotlight) are worked out picture by picture, see nearLamps.
  for (auto& q : gSectors) {
    weigh(q, true); std::vector<std::pair<float, u64>> best; for (size_t i = 0; i < gLamps.size(); i++) if (gLamps[i].shadow && !gLamps[i].spot() && q.gain[i] > 0.002f) best.push_back({q.gain[i], gLamps[i].key}); std::sort(best.begin(), best.end(), [](auto& a, auto& b) { return a.first > b.first; }); for (size_t k = 0; k < 8 && k < best.size(); k++) q.fixed.push_back(best[k].second);
    const Batch& last = q.part[q.trucks.empty() ? 0 : 1][G_KINDS - 1]; settle(q.part[0][0].first, last.first + last.count, &q);
  }
  settle(gNeon.first, gNeon.first + gNeon.count, nullptr); for (auto& g : gGroundParts) settle(g.part.first, g.part.first + g.part.count, nullptr);
  std::vector<Glow> small; gKnown.clear(); gUnknown.clear(); gGlowSum = gGlowTop = 0; for (auto& g : f.glows) if (g.own < 0) { small.push_back(g); gKnown.push_back(name(g)); gGlowSum += bright(g); gGlowTop = maxf(gGlowTop, 4 * maxf(g.color.x, maxf(g.color.y, g.color.z))); } else gUnknown.push_back(g); gGlowK = gGlowTop;
  auto lightAt = [&](const WorldVertex& w, const Lamp* const* lamps, int n) { // what a corner is told: how much of each beam gets there, and the sum of the small lights (see lite_glows.glsl)
    Lit o{}; vec3 N = unpackDir(w.normal), sum; for (int k = 0; k < n; k++) { vec3 d = w.pos - lamps[k]->pos; float e = reach(*lamps[k], w.pos); if (e > 0) o.beam[k] = byte(sqrtf(e / lamps[k]->power * (dot(d, d) + 0.4f) / BEAM)); }
    if (gGlowTop > 0) for (auto& g : small) { vec3 d = g.pos - w.pos; float r2 = dot(d, d), R2 = g.radius * g.radius; if (r2 > R2) continue; float a = 1 - r2 / R2; sum += g.color * (a * a / (r2 + 0.25f) * sat((dot(N, d) / sqrtf(maxf(r2, 1e-6f)) + 0.25f) / 1.25f)); }
    float top = maxf(sum.x, maxf(sum.y, sum.z)); if (top > 0) { o.glow[0] = byte(sum.x / top); o.glow[1] = byte(sum.y / top); o.glow[2] = byte(sum.z / top); o.glow[3] = byte(sqrtf(sqrtf(top / gGlowTop))); } return o;
  };
  glBindVertexArray(0); glBindBuffer(GL_ARRAY_BUFFER, gVbo); glBufferData(GL_ARRAY_BUFFER, GLsizeiptr(order.size() * sizeof(WorldVertex)), nullptr, GL_STATIC_DRAW); glBindBuffer(GL_ARRAY_BUFFER, gLitVbo); glBufferData(GL_ARRAY_BUFFER, GLsizeiptr(order.size() * sizeof(Lit)), nullptr, GL_STATIC_DRAW);
  std::vector<WorldVertex> corners; std::vector<Lit> lits; for (auto& r : runs) {
    std::vector<Lamp> own; if (r.q) for (u64 key : r.q->fixed) for (auto& l : gLamps) if (l.key == key) { own.push_back(l); own.back().power = 1; break; } const Lamp* lamps[8]; for (size_t k = 0; k < own.size(); k++) lamps[k] = &own[k];
    for (size_t at = r.from; at < r.to; at += corners.size()) { // a few thousand at a time, so that they never lie around twice
      corners.clear(); lits.clear(); for (size_t i = at; i < r.to && i < at + 8192; i++) { corners.push_back(v[order[i]]); lits.push_back(lightAt(corners.back(), lamps, int(own.size()))); }
      glBindBuffer(GL_ARRAY_BUFFER, gVbo); glBufferSubData(GL_ARRAY_BUFFER, GLintptr(at * sizeof(WorldVertex)), GLsizeiptr(corners.size() * sizeof(WorldVertex)), corners.data()); glBindBuffer(GL_ARRAY_BUFFER, gLitVbo); glBufferSubData(GL_ARRAY_BUFFER, GLintptr(at * sizeof(Lit)), GLsizeiptr(lits.size() * sizeof(Lit)), lits.data());
    }
  }
  glBindVertexArray(gVao); glBindBuffer(GL_ARRAY_BUFFER, gVbo); attribs(); glBindBuffer(GL_ARRAY_BUFFER, gLitVbo); for (int k = 0; k < 3; k++) { glEnableVertexAttribArray(GLuint(7 + k)); glVertexAttribPointer(GLuint(7 + k), 4, GL_UNSIGNED_BYTE, GL_TRUE, sizeof(Lit), (void*)(size_t(k) * 4)); } glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, gIbo); glBufferData(GL_ELEMENT_ARRAY_BUFFER, GLsizeiptr(idx.size() * 4), idx.data(), GL_STATIC_DRAW);
  glBindVertexArray(gStill.vao); glBindBuffer(GL_ARRAY_BUFFER, gStillVbo); glBufferData(GL_ARRAY_BUFFER, GLsizeiptr(still.size() * 16), still.data(), GL_STATIC_DRAW); glEnableVertexAttribArray(0); glVertexAttribPointer(0, 4, GL_FLOAT, GL_FALSE, 16, nullptr); glBindVertexArray(0); gStill.count = int(still.size()); gStill.version++;
  size_t inner = 0; for (auto& s : gSectors) for (int g = 0; g < G_KINDS; g++) inner += s.part[0][g].inner; for (auto& g : gGroundParts) inner += g.part.inner;
  logf("place put together: %zu triangles, %zu of them seen from inside the ring, %zu corners, %zu for shadows, %zu edges cut for the light, %.2f s", idx.size() / 3, inner / 3, order.size(), still.size() / 3, gCuts, plat::seconds() - t0);
}

void drawWorld(const View& v, bool sheer) {
  if (sheer) { bool any = false; for (auto& s : gSectors) any |= s.part[0][G_SHEER].count > 0; for (auto& p : v.f->props) if (auto it = gThings.find(p.model); it != gThings.end()) any |= it->second.own.part[G_SHEER].count > 0; if (!any) return; }
  const Frame& f = *v.f; const bool all = !inRing(v); std::vector<std::pair<float, Sector*>> see; for (auto& s : gSectors) if (inView(v, s.lo, s.hi)) { vec3 q = vmax(s.lo, vmin(s.hi, v.eye)); see.push_back({length(q - v.eye), &s}); } std::sort(see.begin(), see.end(), [](auto& a, auto& b) { return a.first < b.first; });
  for (auto& [d, q] : see) { float near = 1e9f; for (auto& t : q->trucks) near = minf(near, (length(vec3{t.x, t.y, t.z} - v.eye) - t.w) * v.th); q->far = near > (q->far ? 2.0f : 2.6f); }      // how large the nearest truck of a sector stands in the picture, with a wide gap between the two switches
  auto start = [&](Shader& s) { begin(s, v, true); glows(s, gUnknown); s.f("uGlowK", gGlowK); s.f("uLiquid", -1000); vec4 id[3] = {{1, 0, 0, 0}, {0, 1, 0, 0}, {0, 0, 1, 0}}; s.v4a("uRow", id, 3); s.v4("uTint", {1, 1, 1, 1}); };
  auto pictures = [&](Shader& s, int g) { s.tex("uAlb", 0, g == G_LARGE ? gLarge.id : g == G_SMALL ? gMid.id : gCut.id, GL_TEXTURE_2D_ARRAY); if (g < G_CUT) s.tex("uNrm", 1, g == G_LARGE ? gLargeN.id : gMidN.id, GL_TEXTURE_2D_ARRAY); };
  auto movers = [&](Shader& s, int from, int to) {              // their corners know nothing: all of their light is worked out in the shader
    bool first = true; for (auto& p : f.props) {
      auto it = gThings.find(p.model); if (it == gThings.end() || p.fade < 0.5f) continue; Thing& t = it->second; const Model& m = gModels[size_t(p.model)]; vec3 c = p.pos + rotate(p.rot, m.center * p.scale); float r = m.radius * p.scale; if (!inView(v, c, r)) continue; if (!t.own.vao) own(t);
      bool any = false; for (int g = from; g < to; g++) any |= t.own.part[g].count > 0; if (!any) continue; if (first) { first = false; glows(s, f.glows); s.f("uGlowK", 0); fixedLamps(s, nullptr, nullptr, nullptr); }
      vec4 row[3]; rows(p.pos, p.rot, p.scale, &row[0].x, &row[1].x, &row[2].x); s.v4a("uRow", row, 3); s.v4("uTint", V4(p.tint, p.glow)); s.f("uLiquid", p.liquid); nearLamps(s, c, r * 0.6f); howFar(v, c); glBindVertexArray(t.own.vao); for (int g = from; g < to; g++) if (t.own.part[g].count) { pictures(s, g); drawBatch(t.own.part[g], true); }
    }
  };
  auto still = [&](Shader& s, int from, int to) { for (auto& [d, q] : see) { const Batch* part = q->part[q->far]; bool any = false; for (int g = from; g < to; g++) any |= part[g].count > 0; if (!any) continue; nearLamps(s, *q); howFar(v, v.eye + v.fwd * d); glBindVertexArray(gVao); for (int g = from; g < to; g++) if (part[g].count) { pictures(s, g); drawBatch(part[g], all); } } };
  if (sheer) { // on top of everything that is whole already, from the back to the front; how far away things are (the picture's fourth channel) stays as it is
    std::reverse(see.begin(), see.end()); glDisable(GL_CULL_FACE); glEnable(GL_BLEND); glBlendEquation(GL_FUNC_ADD); glBlendFuncSeparate(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA, GL_ZERO, GL_ONE); glDepthMask(GL_FALSE);
    Shader& s = sWorldSheer.now(); start(s); still(s, G_SHEER, G_KINDS); movers(s, G_SHEER, G_KINDS); glDepthMask(GL_TRUE); glDisable(GL_BLEND); return;
  }
  glEnable(GL_CULL_FACE); { Shader& s = sWorld.now(); start(s); still(s, G_LARGE, G_CUT); movers(s, G_LARGE, G_CUT); }
  glDisable(GL_CULL_FACE); softEdges(true); { Shader& s = sWorldCut.now(); start(s); still(s, G_CUT, G_SHEER); movers(s, G_CUT, G_SHEER); } softEdges(false);
}

void drawNeon(const View& v, GLuint scene, int w, int h, vec2 use) {
  std::vector<const Prop*> turning; for (auto& p : v.f->props) if (auto it = gThings.find(p.model); it != gThings.end() && p.fade >= 0.5f && it->second.own.vao && it->second.own.lamps.count) turning.push_back(&p); if (!gNeon.count && turning.empty()) return;
  Shader& s = sNeon; begin(s, v, false); s.tex("uAlb", 2, gMid.id, GL_TEXTURE_2D_ARRAY); s.tex("uTex", 0, scene); s.v2("uPx", {use.x / float(w), use.y / float(h)}); s.f("uBright", v.f->look.bloom * 1.85f); s.f("uDot", 2 * v.th / float(h));
  glEnable(GL_BLEND); glBlendEquation(GL_MAX); glBlendFunc(GL_ONE, GL_ONE); vec4 id[3] = {{1, 0, 0, 0}, {0, 1, 0, 0}, {0, 0, 1, 0}}; s.v4a("uRow", id, 3); s.f("uShine", 1); glBindVertexArray(gVao); drawBatch(gNeon, true);
  for (const Prop* p : turning) { const Thing& t = gThings[p->model]; vec4 row[3]; rows(p->pos, p->rot, p->scale, &row[0].x, &row[1].x, &row[2].x); s.v4a("uRow", row, 3); s.f("uShine", p->glow); glBindVertexArray(t.own.vao); drawBatch(t.own.lamps, true); } glBlendEquation(GL_FUNC_ADD); glDisable(GL_BLEND);
}

void drawGround(const View& v) {
  glEnable(GL_CULL_FACE); glBindVertexArray(gVao); const bool all = !inRing(v); int soft[4], n = 0; for (size_t i = 0; i < gLamps.size() && n < 4; i++) if (!gLamps[i].shadow && gLamps[i].power > 0) soft[n++] = int(i);
  for (int turn = 0; turn < 2; turn++) {
    Shader& s = (turn ? sPainted : sGround).now(); bool begun = false;
    int last = -1; for (auto& part : gGroundParts) {
      const GroundKind& g = gKinds[size_t(part.kind)]; if ((g.kind > 1.5f) != (turn == 1) || !inView(v, part.lo, part.hi)) continue;
      if (!begun) { begun = true; begin(s, v, true); glows(s, gUnknown); s.f("uGlowK", gGlowK); s.f("uLiquid", -1000); s.i("uNumNear", n); if (n) glUniform1iv(s.loc("uNear"), n, soft); s.tex("uMarks", 2, gGround.color[0]); s.tex("uNoise", 3, gClouds); groundLight(s, v); if (turn) { glEnable(GL_BLEND); glBlendEquation(GL_FUNC_ADD); glBlendFuncSeparate(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA, GL_ZERO, GL_ONE); glDepthMask(GL_FALSE); glEnable(GL_POLYGON_OFFSET_FILL); glPolygonOffset(-3, -60); } }
      if (last != part.kind) { last = part.kind; s.tex("uAlb", 0, g.pics.color); s.tex("uNrm", 1, g.pics.relief); s.f("uKind", g.kind); s.f("uBump", g.d.bump); s.f("uTwice", g.d.flags & MAT_LAID ? 0.0f : 1.0f); } drawBatch(part.part, all);
    }
    if (turn && begun) { glDisable(GL_BLEND); glDepthMask(GL_TRUE); glDisable(GL_POLYGON_OFFSET_FILL); }
  }
}
}  // namespace gfx::lite
