// Makes the small meshes the phone version draws (assets/lite/*.dfl) from the big ones.
//   shrink <assets folder> <name> ...      name: characters/boone, env/ground, env/plaza/church, props/party/hat, ...; "all" for every model
//   --dfm <file> <level>                   also writes one level of the last model as a normal .dfm, to look at it with dfview (level -1: the shadow body)
//   --force                                make it again even if nothing changed
// Models whose big mesh has not changed since the last time are left alone.
#include <algorithm>
#include <cstdarg>
#include <cstdio>
#include <cstring>
#include <map>
#include <string>
#include <tuple>
#include <vector>
#include <dirent.h>
#include <sys/stat.h>
#include <unistd.h>
#include "asset/material.h"
#include "asset/scene.h"
#include "gfx/lite_mesh.h"
#include "meshoptimizer/meshoptimizer.h"

void logf(const char* f, ...) { va_list a; va_start(a, f); vprintf(f, a); va_end(a); printf("\n"); }
namespace {
using namespace gfx::lite;
struct Plan { std::vector<int> levels; int shadow; float hair = 1; bool loose = false; float hands = 1; bool told = false; };      // triangles for each level, and for the shadow; hair: how many of the hair cards stay; loose: many separate things in one model; hands: see prepare(). told: the scene of the place says how many

Plan planFor(const std::string& n) {
  auto is = [&](const char* s) { return n.find(s) != std::string::npos; };
  if (is("characters/boone") || is("characters/truck")) return {{16000, 3800}, 900, 0.62f, false, 1.6f};
  if (is("characters/crowd")) return {{2600, 1000}, 150, 0.7f};
  for (const char* c : {"ofelia", "lonnie", "strother", "wyatt"}) if (is(c)) return {{16000, 3400}, 800, 0.62f, false, 2.2f};
  if (is("characters/")) return {{17000, 4000}, 900, 0.62f, false, 1.6f};                    // the fighters of Versus
  if (is("env/ground")) return {{9000}, 0};
  if (is("env/icehouse")) return {{12000}, 900};
  if (is("env/horizon")) return {{4200}, 0};
  if (is("env/desert")) return {{900}, 0};
  if (is("env/tracks")) return {{2600}, 0};
  if (is("env/strother_truck")) return {{9000}, 900};
  if (is("env/pickup") || is("env/water_truck") || is("env/tackett")) return {{5600}, 800};
  if (is("env/creosote")) return {{340}, 60};
  if (is("env/mesquite")) return {{1000}, 120};
  if (is("env/tumbleweed")) return {{1100}, 60};
  if (is("env/rock") || is("env/pebble") || is("env/plate") || is("env/grass")) return {{100000}, 0};
  if (is("env/left_behind")) return {{8000}, 900, 1, true};
  if (is("env/gone_later")) return {{2600}, 300, 1, true};
  if (is("env/worn") || is("env/wet")) return {{1300}, 0};
  if (is("env/cargo_spotlight") || is("env/cooler")) return {{900}, 120};
  if (is("env/seed_shells")) return {{1200}, 0};
  if (is("env/fence")) return {{420}, 0};
  if (is("env/pole_span")) return {{240}, 0};
  if (is("env/tank_battery") || is("env/propane") || is("env/power_pole") || is("env/oil_pump")) return {{420}, 0};
  if (is("env/phone") || is("env/bills") || is("env/ice_bag")) return {{700}, 0};
  return {{700}, 160};
}

// ---- the places that have a folder of their own (assets/env/<place>): the scene and the materials in there say what a model needs. Things for an occasion (assets/props/<occasion>) have only materials: assets/materials/<occasion>.txt
struct Folder { Scene scene; std::unordered_map<std::string, MaterialDef> defs; };
std::string folderOf(const std::string& name) { const size_t a = name.find('/'), b = name.rfind('/'); return a == b ? "" : name.substr(a + 1, b - a - 1); }      // env/plaza/church: plaza
Folder* placeOf(const std::string& root, const std::string& name) {
  static std::map<std::string, Folder> known; const std::string f = folderOf(name); if (f.empty()) return nullptr; auto [it, fresh] = known.emplace(f, Folder{}); const std::string at = root + "env/" + f + "/";
  if (fresh && name.compare(0, 6, "props/") == 0) loadMaterials((root + "materials/" + f + ".txt").c_str(), it->second.defs); else if (fresh) { loadScene((at + "scene.txt").c_str(), it->second.scene); loadMaterials((at + "materials.txt").c_str(), it->second.defs); } return &it->second;
}
u32 flagsIn(const Folder* place, const std::string& mat) { if (!place) return 0; auto it = place->defs.find(mat); return it == place->defs.end() ? 0 : it->second.flags; }
bool noShadow(const Folder* place, const std::string& mat) { if (!place) return false; auto it = place->defs.find(mat); return it != place->defs.end() && (it->second.shines() || (it->second.flags & (MAT_NOSHADOW | MAT_PAINTED | MAT_GROUND))); }
Plan planFor(const Folder& place, const std::string& file, const Mesh& m) { // small things stay as they are, large ones keep nearly half; phone=9000 on the mesh's line in scene.txt says it otherwise
  const int all = int(m.indices.size() / 3); int wish = 0, solid = 0; for (auto& x : place.scene.meshes) if (x.file == file) wish = std::max(wish, x.phone); for (auto& s : m.subs) if (!noShadow(&place, s.material)) solid += int(s.count / 3);
  bool ground = false; for (auto& s : m.subs) ground |= (flagsIn(&place, s.material) & MAT_GROUND) != 0;      // a floor keeps its corners: its picture is laid by them, in rings or along a path
  Plan p{{wish > 0 ? wish : ground ? std::min(all, 24000) : all <= 1500 ? all : std::min(14000, std::max(1500, all * 45 / 100))}, std::min(solid, std::max(200, std::min(900, solid / 10)))}; p.loose = true; p.told = wish > 0; return p;
}

// ---- the body bent the way it is in the game: corners there are worth more than corners on a stiff limb
std::vector<std::vector<vec3>> bent(const Mesh& m, const std::string& root) {
  std::vector<std::vector<vec3>> out;
  for (auto [clip, k] : {std::pair<const char*, float>{"crowd/sit_1", 0.5f}, {"boone/stance", 0.2f}, {"crowd/cheer_1", 0.5f}}) {
    Clip c; if (!loadClip((root + "anim/" + clip + ".dfa").c_str(), c)) continue;
    Pose p; sampleClip(c, c.duration() * k, p); std::vector<xform> b(size_t(NUM_BONES) + 8); poseToWorld(m, p, xform{}, 1, b.data()); std::vector<vec3> v;
    for (auto& s : m.verts) { vec3 o, q{s.pos[0], s.pos[1], s.pos[2]}; for (int j = 0; j < 4; j++) if (s.weights[j]) { const xform& i = m.invBind[s.joints[j]]; const xform& w = b[s.joints[j]]; o += (w.p + rotate(w.q, i.p + rotate(i.q, q))) * (s.weights[j] / 255.0f); } v.push_back(o); }
    out.push_back(v);
  }
  return out;
}

struct Work { const Mesh& m; const Folder* place = nullptr; bool far = false; std::vector<float> pos, attr, weight; size_t na = 0; std::vector<u8> lock; float extent = 1; };
void prepare(Work& w, const std::string& root, float hands) {
  const Mesh& m = w.m; size_t n = m.verts.size(); vec3 e = m.bmax - m.bmin; w.extent = maxf(e.x, maxf(e.y, e.z)); auto poses = m.skinned() ? bent(m, root) : std::vector<std::vector<vec3>>();
  float uv = 1e-3f; for (auto& v : m.verts) uv = maxf(uv, maxf(fabsf(v.uv[0]), fabsf(v.uv[1]))); bool person = m.skinned();
  w.weight = {0.35f, 0.35f, 0.35f, 0.5f, 0.5f, 0.1f, 0.1f, 0.1f}; for (size_t k = 0; k < poses.size() * 3; k++) w.weight.push_back(0.8f); bool wind = false; if (!person) for (auto& v : m.verts) wind |= v.color[3] < 255; if (wind) w.weight.push_back(0.4f); w.na = w.weight.size();      // wind: how firmly each corner is held
  // people talk and fight with their hands, but those are small: the tool sees them larger than they are, and so leaves them their fingers
  auto handOf = [&](int j) { for (; j >= 0; j = m.parent[size_t(j)]) if (j == B_L_HAND || j == B_R_HAND) return j; return -1; };
  auto larger = [&](const Vertex& v) {
    vec3 p{v.pos[0], v.pos[1], v.pos[2]}; if (!person || hands <= 1) return p; float share = 0; int hand = -1; for (int j = 0; j < 4; j++) if (int h = v.weights[j] ? handOf(v.joints[j]) : -1; h >= 0) { hand = h; share += v.weights[j] / 255.0f; }
    if (hand < 0) return p; const xform& b = m.invBind[size_t(hand)]; vec3 wrist = rotate(conj(b.q), b.p * -1.0f); return wrist + (p - wrist) * (1 + (hands - 1) * share);
  };
  for (size_t i = 0; i < n; i++) {
    const Vertex& v = m.verts[i]; vec3 at = larger(v); for (int k = 0; k < 3; k++) w.pos.push_back(at[k]);
    for (float x : v.normal) w.attr.push_back(x);
    for (float x : v.uv) w.attr.push_back(person ? x : x / uv);
    w.attr.push_back(v.color[0] / 255.0f); w.attr.push_back(v.color[2] / 255.0f); w.attr.push_back(v.color[person ? 3 : 1] / 255.0f);
    for (auto& p : poses) for (int k = 0; k < 3; k++) w.attr.push_back(p[i][k] / w.extent); if (wind) w.attr.push_back(v.color[3] / 255.0f);
  }
  // corners shared by two materials stay where they are, so no gaps open between them
  std::map<std::tuple<i32, i32, i32>, int> seen; w.lock.assign(n, 0); auto key = [&](u32 i) { const float* p = m.verts[i].pos; return std::make_tuple(i32(floorf(p[0] * 20000 + 0.5f)), i32(floorf(p[1] * 20000 + 0.5f)), i32(floorf(p[2] * 20000 + 0.5f))); };
  for (size_t s = 0; s < m.subs.size(); s++) for (u32 k = 0; k < m.subs[s].count; k++) { auto it = seen.emplace(key(m.indices[m.subs[s].first + k]), int(s)).first; if (it->second != int(s)) it->second = -1; }
  for (size_t i = 0; i < n; i++) { auto it = seen.find(key(u32(i))); if (it != seen.end() && it->second < 0) w.lock[i] = meshopt_SimplifyVertex_Lock; }
}

bool isHair(const std::string& mat) { return mat.find("_hair") != std::string::npos || mat.find("_beard") != std::string::npos; }
bool isLamp(const Folder* place, const std::string& mat) { if (place) { auto it = place->defs.find(mat); return it != place->defs.end() && it->second.shines() && !(it->second.flags & MAT_PAINTED); } return mat == "lit" || mat == "far_lights" || mat == "truck_lamps" || mat == "cab_light" || mat.compare(0, 6, "phone_") == 0; }      // small, but what the eye looks for at night: none of them may disappear

// The separate things in a list of triangles (chairs, bottles, ...): corners at the same place belong together.
std::vector<std::vector<u32>> pieces(const Mesh& m, const std::vector<u32>& in) {
  std::map<std::tuple<i32, i32, i32>, u32> at; std::vector<u32> root(m.verts.size()); for (size_t i = 0; i < root.size(); i++) root[i] = u32(i);
  auto find = [&](u32 x) { while (root[x] != x) x = root[x] = root[root[x]]; return x; };
  for (u32 i : in) { const float* p = m.verts[i].pos; root[find(i)] = find(at.emplace(std::make_tuple(i32(floorf(p[0] * 2000 + 0.5f)), i32(floorf(p[1] * 2000 + 0.5f)), i32(floorf(p[2] * 2000 + 0.5f))), i).first->second); }
  for (size_t i = 0; i < in.size(); i += 3) { root[find(in[i + 1])] = find(in[i]); root[find(in[i + 2])] = find(in[i]); }
  std::map<u32, std::vector<u32>> by; for (size_t i = 0; i < in.size(); i += 3) { auto& s = by[find(in[i])]; s.insert(s.end(), &in[i], &in[i] + 3); } std::vector<std::vector<u32>> out; for (auto& [k, s] : by) out.push_back(std::move(s)); return out;
}
// A coarse body for shadows out of many separate things: each one is made coarse by itself, what is too small to throw a shadow worth seeing is left out.
// together: what would get less than a box all by itself (the stones of a wall, the rails of a fence) is melted into one rough body first, or a wall of a thousand stones would need a thousand boxes.
std::vector<u32> coarse(const Mesh& m, const std::vector<float>& pos, const std::vector<u32>& in, size_t want, bool together) {
  struct Piece { std::vector<u32> idx; float area = 0; }; std::vector<Piece> all; float total = 0; auto P = [&](u32 i) { const float* p = m.verts[i].pos; return vec3{p[0], p[1], p[2]}; };
  for (auto& p : pieces(m, in)) { vec3 lo = P(p[0]), hi = lo; float a = 0; for (size_t i = 0; i < p.size(); i += 3) { a += length(cross(P(p[i + 1]) - P(p[i]), P(p[i + 2]) - P(p[i]))) * 0.5f; for (int k = 0; k < 3; k++) { lo = vmin(lo, P(p[i + size_t(k)])); hi = vmax(hi, P(p[i + size_t(k)])); } } if (length(hi - lo) < 0.12f) continue; total += a; all.push_back({std::move(p), a}); }
  std::vector<u32> out, small; float rest = 0; if (together) for (size_t i = 0; i < all.size();) { if (float(want) * all[i].area / total >= 36) { i++; continue; } small.insert(small.end(), all[i].idx.begin(), all[i].idx.end()); rest += all[i].area; all.erase(all.begin() + long(i)); }
  if (!small.empty()) { const size_t mine = std::max(size_t(float(want) * rest / total) / 3 * 3, size_t(36)); std::vector<u32> o(small.size()); o.resize(small.size() <= mine ? 0 : meshopt_simplifySloppy(o.data(), small.data(), small.size(), pos.data(), m.verts.size(), 12, nullptr, mine, 1.0f, nullptr)); out = small.size() <= mine ? small : o; }
  for (auto& p : all) {
    size_t mine = size_t(float(want) * p.area / total) / 3 * 3; if (mine < 36) mine = 36; std::vector<u32> o(p.idx.size()); size_t n = p.idx.size() <= mine ? 0 : meshopt_simplify(o.data(), p.idx.data(), p.idx.size(), pos.data(), m.verts.size(), 12, mine, 1.0f, meshopt_SimplifySparse, nullptr);
    if (n > mine * 3 / 2) { std::vector<u32> q(p.idx.size()); size_t g = meshopt_simplifySloppy(q.data(), p.idx.data(), p.idx.size(), pos.data(), m.verts.size(), 12, nullptr, mine, 1.0f, nullptr); if (g >= 24) { o = q; n = g; } }
    if (!n) { o = p.idx; n = o.size(); } out.insert(out.end(), o.begin(), o.begin() + long(n));
  }
  return out;
}

// Leaves, paper, feathers: pictures with holes on little sheets. They must not lose their corners; some are left out and the others grow.
std::vector<u32> fewerCards(Mesh& m, const std::vector<u32>& in, float keep) {
  std::vector<u32> out; float owed = 0.5f; const float grow = minf(1 / sqrtf(maxf(keep, 0.02f)), 2.5f);
  for (auto& p : pieces(m, in)) {
    owed += keep; if (p.size() <= 48 && owed < 1) continue; if (p.size() > 48) { out.insert(out.end(), p.begin(), p.end()); owed -= keep; continue; } owed -= 1; std::vector<u32> v = p; std::sort(v.begin(), v.end()); v.erase(std::unique(v.begin(), v.end()), v.end());
    vec3 mid; for (u32 i : v) mid += vec3{m.verts[i].pos[0], m.verts[i].pos[1], m.verts[i].pos[2]} * (1.0f / float(v.size())); for (u32 i : v) for (int k = 0; k < 3; k++) m.verts[i].pos[k] = mid[k] + (m.verts[i].pos[k] - mid[k]) * grow; out.insert(out.end(), p.begin(), p.end());
  }
  return out;
}

// Hair is many separate little strips. Some are left out and the others made wider.
std::vector<u32> thinHair(Mesh& m, const std::vector<u32>& in, float keep) {
  std::vector<u32> root(m.verts.size()); for (size_t i = 0; i < root.size(); i++) root[i] = u32(i);
  auto find = [&](u32 x) { while (root[x] != x) x = root[x] = root[root[x]]; return x; };
  for (size_t i = 0; i < in.size(); i += 3) { root[find(in[i + 1])] = find(in[i]); root[find(in[i + 2])] = find(in[i]); }
  std::map<u32, std::vector<u32>> strips; for (size_t i = 0; i < in.size(); i += 3) { auto& s = strips[find(in[i])]; s.insert(s.end(), &in[i], &in[i] + 3); }
  std::vector<u32> out; float wider = keep < 1 ? 1.0f / sqrtf(keep) : 1; Rng r(5); float owed = 0;
  for (auto& [k, s] : strips) {
    if (s.size() <= 24 && keep < 1) { owed += keep; if (owed < 1) continue; owed -= 1; }
    std::vector<u32> v = s; std::sort(v.begin(), v.end()); v.erase(std::unique(v.begin(), v.end()), v.end());
    if (s.size() == 18 && v.size() == 8) {              // three pieces in a row; its corners come in pairs along the strip, in the order they were made
      auto P = [&](u32 i) { const float* p = m.verts[i].pos; return vec3{p[0], p[1], p[2]}; };
      auto widen = [&](u32 l, u32 q) { vec3 mid = (P(l) + P(q)) * 0.5f; for (u32 x : {l, q}) { vec3 p = mid + (P(x) - mid) * wider; for (int c = 0; c < 3; c++) m.verts[x].pos[c] = p[c]; } };
      if (length(P(v[0]) - P(v[1])) < 0.06f && length(P(v[6]) - P(v[7])) < 0.06f) for (size_t k = 0; k < 8; k += 2) widen(v[k], v[k + 1]);
    }
    out.insert(out.end(), s.begin(), s.end());
  }
  return out;
}

// How many square metres a list of triangles covers.
double areaOf(const Mesh& m, const std::vector<u32>& t) { auto P = [&](u32 k) { const float* p = m.verts[k].pos; return vec3{p[0], p[1], p[2]}; }; double a = 0; for (size_t i = 0; i + 2 < t.size(); i += 3) a += 0.5 * double(length(cross(P(t[i + 1]) - P(t[i]), P(t[i + 2]) - P(t[i])))); return a; }

std::vector<std::vector<u32>> reduce(Work& w, const std::vector<std::vector<u32>>& from, int target, bool shadow, bool loose) {
  const Mesh& m = w.m; size_t total = 0, fixed = 0; auto keep = [&](size_t i) { return (isHair(m.subs[i].material) && !shadow) || (flagsIn(w.place, m.subs[i].material) & MAT_ALPHA); };
  for (size_t i = 0; i < from.size(); i++) (keep(i) ? fixed : total) += from[i].size() / 3;
  float share = total ? sat((float(target) - float(fixed)) / float(total)) : 1; std::vector<std::vector<u32>> out;
  for (size_t i = 0; i < from.size(); i++) {
    const auto& in = from[i]; if (in.empty() || keep(i) || share >= 1) { out.push_back(in); continue; }
    float mine = share; const std::string& mat = m.subs[i].material; bool head = mat.find("_head") != std::string::npos;
    if (m.skinned() && !shadow) mine *= head ? 1.25f : 0.92f;                                       // faces keep more than trousers
    bool lamp = !shadow && isLamp(w.place, mat); if (lamp && mine < 0.4f) mine = 0.4f;
    if (!shadow && mat == "far_lights") {                                                           // balls a few pixels wide: eight triangles each are plenty
      std::vector<u32> o; for (auto& p : pieces(m, in)) { std::vector<u32> q(p.size()); size_t n = p.size() > 24 && p.size() < 100 ? meshopt_simplify(q.data(), p.data(), p.size(), w.pos.data(), m.verts.size(), 12, 24, 1.0f, meshopt_SimplifySparse | meshopt_SimplifyPermissive, nullptr) : 0; if (n < 12) { q = p; n = p.size(); } o.insert(o.end(), q.begin(), q.begin() + long(n)); }
      out.push_back(o); continue;
    }
    size_t want = size_t(float(in.size()) * sat(mine)) / 3 * 3; if (want < 12) want = in.size() < 12 ? in.size() : 12;
    std::vector<u32> o(in.size()); unsigned opt = meshopt_SimplifySparse | (m.skinned() || lamp ? 0u : unsigned(meshopt_SimplifyPrune)); std::vector<float> wt = w.weight; if (shadow) for (size_t k = 0; k < 8; k++) wt[k] = 0.02f;
    if (!shadow && w.far && !m.skinned()) { for (size_t k = 0; k < 8; k++) wt[k] = k < 3 ? 0.35f : k < 5 ? 0.2f : 1.5f; opt = (opt & ~unsigned(meshopt_SimplifyPrune)) | meshopt_SimplifyPermissive; }      // a truck far away: what makes it one is the dark of its grille and wheels, and that is in the colours
    std::vector<u8> lock = w.lock;      // one looks through the windows of a truck: its thin posts and its roof stay as they are, or torn sheets hang in the windscreen
    if (!shadow && w.far && mat == "truck_paint") for (size_t k = 0; k < lock.size(); k++) if (m.verts[k].pos[1] > m.bmin.y + 0.72f * (m.bmax.y - m.bmin.y)) lock[k] |= meshopt_SimplifyVertex_Lock;
    size_t got = meshopt_simplifyWithAttributes(o.data(), in.data(), in.size(), w.pos.data(), m.verts.size(), 12, w.attr.data(), w.na * 4, wt.data(), w.na, lock.data(), want, 1.0f, opt, nullptr); o.resize(got);
    if (got > want * 5 / 4 && !lamp) {                                                                       // seams in the way: allow it to close them
      std::vector<u32> p(in.size()); size_t g2 = meshopt_simplifyWithAttributes(p.data(), in.data(), in.size(), w.pos.data(), m.verts.size(), 12, w.attr.data(), w.na * 4, wt.data(), w.na, shadow ? nullptr : lock.data(), want, 1.0f, opt | meshopt_SimplifyPermissive | (!shadow && w.far && !m.skinned() ? 0u : unsigned(meshopt_SimplifyPrune)), nullptr);
      if (g2 < got) { p.resize(g2); o = p; }
    }
    if (!shadow && !m.skinned()) {                                                                    // a wall is one loose flat piece, and to the tool such a piece is small stuff that may go: where much of the surface went, once more, and nothing may be dropped
      const double all = areaOf(m, in); double left = areaOf(m, o); const unsigned soft = (opt & ~unsigned(meshopt_SimplifyPrune)) | meshopt_SimplifyPermissive;
      for (float may : {0.06f, 0.02f, 0.006f}) { if (left >= 0.9 * all) break; std::vector<u32> p(in.size()); p.resize(meshopt_simplifyWithAttributes(p.data(), in.data(), in.size(), w.pos.data(), m.verts.size(), 12, w.attr.data(), w.na * 4, wt.data(), w.na, lock.data(), want, may, soft, nullptr)); if (const double a = areaOf(m, p); a > left) { o = p; left = a; } }
      if (left < 0.75 * all) o = in;
    }
    if (shadow && loose) o = coarse(m, w.pos, in, want, w.place != nullptr);
    else if (shadow && o.size() > want * 5 / 4) { std::vector<u32> p(in.size()); size_t g2 = meshopt_simplifySloppy(p.data(), in.data(), in.size(), w.pos.data(), m.verts.size(), 12, nullptr, want, 1.0f, nullptr); if (g2 && g2 < o.size()) { p.resize(g2); o = p; } }
    std::vector<u32> c(o.size()); if (!o.empty()) meshopt_optimizeVertexCache(c.data(), o.data(), o.size(), m.verts.size()); out.push_back(c);
  }
  return out;
}

// The square truck has a white band down its sides. A mesh knows its colours at its corners only, and with as few corners as here the edge of the band becomes a saw. So the paint is cut along that edge: where it runs, the big mesh knows.
void straightBand(Mesh& m, const Mesh& big) {
  float lo = 1e9f, hi = -1e9f, side = 1e9f; bool other = false;
  for (auto& s : big.subs) if (s.material == "truck_paint") for (u32 k = 0; k < s.count; k++) { const Vertex& v = big.verts[big.indices[s.first + k]]; if (v.color[2] > 127) { other = true; continue; } lo = minf(lo, v.pos[1]); hi = maxf(hi, v.pos[1]); side = minf(side, fabsf(v.pos[0])); }
  if (!other || hi < lo) return; lo -= 0.01f; hi += 0.02f; side -= 0.005f;
  std::vector<u32> all;
  for (auto& s : m.subs) {
    std::vector<u32> in(m.indices.begin() + s.first, m.indices.begin() + s.first + s.count); s.first = u32(all.size());
    if (s.material == "truck_paint") {
      std::map<std::pair<u32, u32>, u32> made, twin;
      auto between = [&](u32 a, u32 b, int axis, float at) {      // the corner where an edge crosses one of the four planes
        if (a > b) std::swap(a, b); auto [it, fresh] = made.emplace(std::pair{a, b}, u32(m.verts.size())); if (!fresh) return it->second;
        const Vertex p = m.verts[a], q = m.verts[b]; Vertex v = p; float t = (at - p.pos[axis]) / (q.pos[axis] - p.pos[axis]); auto mix = [&](float x, float y) { return x + (y - x) * t; };
        for (int k = 0; k < 3; k++) { v.pos[k] = mix(p.pos[k], q.pos[k]); v.normal[k] = mix(p.normal[k], q.normal[k]); v.tangent[k] = mix(p.tangent[k], q.tangent[k]); } for (int k = 0; k < 2; k++) v.uv[k] = mix(p.uv[k], q.uv[k]); for (int k = 0; k < 4; k++) v.color[k] = u8(mix(p.color[k], q.color[k]) + 0.5f);
        m.verts.push_back(v); return it->second;
      };
      for (auto [axis, at] : {std::pair<int, float>{1, hi}, {1, lo}, {0, side}, {0, -side}}) {
        std::vector<u32> out; made.clear();
        for (size_t i = 0; i < in.size(); i += 3) {
          u32 t[3] = {in[i], in[i + 1], in[i + 2]}; auto P = [&](u32 v, int k) { return m.verts[v].pos[k]; }; auto out3 = [&](u32 a, u32 b, u32 c) { out.insert(out.end(), {a, b, c}); };
          bool outside = axis == 0 && (minf(P(t[0], 1), minf(P(t[1], 1), P(t[2], 1))) > hi - 0.002f || maxf(P(t[0], 1), maxf(P(t[1], 1), P(t[2], 1))) < lo + 0.002f);
          int up = 0, down = 0, on = -1, above[3]; for (int k = 0; k < 3; k++) { float d = P(t[k], axis) - at; above[k] = d > 0.001f ? 1 : d < -0.001f ? -1 : 0; if (above[k] > 0) up++; else if (above[k] < 0) down++; else on = k; }
          if (outside || !up || !down) { out3(t[0], t[1], t[2]); continue; }
          if (on >= 0) { u32 a = t[on], b = t[(on + 1) % 3], c = t[(on + 2) % 3], bc = between(b, c, axis, at); out3(a, b, bc); out3(a, bc, c); continue; }
          int one = 0; while (above[one] != (up == 1 ? 1 : -1)) one++; u32 a = t[one], b = t[(one + 1) % 3], c = t[(one + 2) % 3], ab = between(a, b, axis, at), ca = between(c, a, axis, at); out3(a, ab, ca); out3(ab, b, c); out3(ab, c, ca);
        }
        in = out;
      }
      for (size_t i = 0; i < in.size(); i += 3) {
        float x = 0, y = 0; for (int k = 0; k < 3; k++) { x += m.verts[in[i + size_t(k)]].pos[0] / 3; y += m.verts[in[i + size_t(k)]].pos[1] / 3; } u8 want = fabsf(x) > side && y > lo && y < hi ? 0 : 255;
        for (int k = 0; k < 3; k++) { u32& v = in[i + size_t(k)]; if (m.verts[v].color[2] == want) continue; auto [it, fresh] = twin.emplace(std::pair{v, u32(want)}, u32(m.verts.size())); if (fresh) { Vertex w = m.verts[v]; w.color[2] = want; m.verts.push_back(w); } v = it->second; }
      }
    }
    s.count = u32(in.size()); all.insert(all.end(), in.begin(), in.end());
  }
  m.indices = all;
}

// The thousands of small stones on the lot are a few pixels wide, but every one of their facets had corners of its own: 42 to 372 for a stone of 13 to 113 places. Here all facets that meet in a place share one corner there, and the stone is a third of the work.
void weld(Mesh& m) {
  std::map<std::tuple<i32, i32, i32>, u32> at; std::vector<Vertex> out; std::vector<vec3> n, c; std::vector<float> many; std::vector<u32> to(m.verts.size());
  for (size_t i = 0; i < m.verts.size(); i++) {
    const Vertex& v = m.verts[i]; auto [it, fresh] = at.emplace(std::make_tuple(i32(floorf(v.pos[0] * 20000 + 0.5f)), i32(floorf(v.pos[1] * 20000 + 0.5f)), i32(floorf(v.pos[2] * 20000 + 0.5f))), u32(out.size())); if (fresh) { out.push_back(v); n.push_back({}); c.push_back({}); many.push_back(0); }
    to[i] = it->second; n[to[i]] += vec3{v.normal[0], v.normal[1], v.normal[2]}; c[to[i]] += vec3{float(v.color[0]), float(v.color[1]), float(v.color[2])}; many[to[i]] += 1;
  }
  for (size_t i = 0; i < out.size(); i++) { Vertex& v = out[i]; vec3 a = normalize(n[i]), t = normalize(cross(a, fabsf(a.y) < 0.9f ? vec3{0, 1, 0} : vec3{1, 0, 0})); for (int k = 0; k < 3; k++) { v.normal[k] = a[k]; v.tangent[k] = t[k]; v.color[k] = u8(c[i][k] / many[i] + 0.5f); } v.tangent[3] = 1; }
  m.verts = out; for (u32& i : m.indices) i = to[i];
}

bool newer(const std::string& a, const std::string& b) { struct stat x, y; return stat(a.c_str(), &x) == 0 && stat(b.c_str(), &y) == 0 && x.st_mtime > y.st_mtime; }

// Is everything still there? A level that has lost an arm or a leg must never get into the game. slack: how much may be gone all round, in metres; a shadow can do without the tips of the hair
bool whole(const Mesh& m, const SmallMesh& s, const Level& l, float slack = 0.03f) {
  if (!m.skinned()) return true; vec3 lo{1e9f, 1e9f, 1e9f}, hi{-1e9f, -1e9f, -1e9f}, big = m.bmax - m.bmin;
  for (u16 i : l.indices) { Vertex v = unpack(s, l, i); vec3 p{v.pos[0], v.pos[1], v.pos[2]}; lo = vmin(lo, p); hi = vmax(hi, p); }
  for (int k = 0; k < 3; k++) if (lo[k] > m.bmin[k] + 0.08f * big[k] + slack || hi[k] < m.bmax[k] - 0.08f * big[k] - slack) return false; return true;
}

bool toldFor(const Folder& place, const std::string& name) { const std::string file = name.substr(name.rfind('/') + 1) + ".dfm"; for (auto& x : place.scene.meshes) if (x.file == file && x.phone > 0) return true; return false; }

bool shrink(const std::string& root, const std::string& name, bool force, const char* dfm, int level) {
  const Folder* place = placeOf(root, name); if (place) mkdir((root + "lite/" + folderOf(name)).c_str(), 0755);
  std::string big = root + name + ".dfm", own = root + "../tools/env/light/" + name.substr(name.find('/') + 1) + ".dfm", from = stampOf(own.c_str()) ? own : big;  // the trucks have a small version of their own, whole and clean: it is taken as it is
  std::string to = root + "lite/" + name.substr(name.find('/') + 1) + ".dfl"; u32 stamp = stampOf(big.c_str());                                               // the game asks whether this is still the stamp of the big mesh
  if (!stamp) { printf("%s is missing\n", big.c_str()); return false; }
  { SmallMesh old; if (!force && !dfm && loadSmall(to.c_str(), old) && old.stamp == stamp && !(from == own && newer(own, to)) && !(place && toldFor(*place, name) && newer(root + "env/" + folderOf(name) + "/scene.txt", to))) return true; }
  Mesh m; if (!loadMesh(from.c_str(), m)) return false;
  Plan plan = place ? planFor(*place, name.substr(name.rfind('/') + 1) + ".dfm", m) : planFor(name); if (from == own) { plan.levels = {100000, 3800}; Mesh b; if (loadMesh(big.c_str(), b)) straightBand(m, b); }
  if (name.find("env/pebble") != std::string::npos || name.find("env/rock") != std::string::npos) weld(m);
  SmallMesh s; startSmall(m, s); s.stamp = stamp;
  std::vector<std::vector<u32>> all; for (auto& b : m.subs) { std::vector<u32> t(m.indices.begin() + b.first, m.indices.begin() + b.first + b.count); const float cards = float(plan.levels[0]) / maxf(float(m.indices.size() / 3), 1); all.push_back(isHair(b.material) && plan.hair < 1 && b.count > 3000 ? thinHair(m, t, plan.hair) : (flagsIn(place, b.material) & MAT_ALPHA) && cards < 1 ? fewerCards(m, t, cards) : t); }
  Work w{m, place}; prepare(w, root, plan.hands); std::vector<std::vector<u32>> now = all; bool first = true;
  for (int t : plan.levels) {
    // far away hair may take three tenths of the triangles and no more: the body needs the others
    size_t hair = 0; if (!first) for (size_t i = 0; i < now.size(); i++) if (isHair(m.subs[i].material)) hair += now[i].size() / 3; float part = 0.3f * float(t);
    if (float(hair) > part) for (size_t i = 0; i < now.size(); i++) if (isHair(m.subs[i].material)) now[i] = thinHair(m, now[i], part / float(hair));
    std::vector<std::vector<u32>> next; std::vector<u32> order; Level l; for (float more = 1; more < 3; more *= 1.25f) { next = reduce(w, now, int(float(t) * more), false, false); order.clear(); l = makeLevel(m, s, next, &order); if (whole(m, s, l)) break; }
    if (!whole(m, s, l)) { printf("%s: something is missing at %d triangles\n", name.c_str(), t); return false; } now = next; s.levels.push_back(l); if (first) addMorphs(m, order, s); first = false; w.far = true;
  }
  if (place) { float solid = 0; for (size_t i = 0; i < all.size(); i++) { if (noShadow(place, m.subs[i].material)) all[i].clear(); solid += float(all[i].size() / 3); } for (size_t i = 0; i < all.size(); i++) if (flagsIn(place, m.subs[i].material) & MAT_ALPHA) all[i] = fewerCards(m, all[i], minf(float(plan.shadow) / maxf(solid, 1), 1)); }
  if (plan.shadow) { for (float more = 1; more < 3; more *= 1.25f) { s.shadow = makeLevel(m, s, reduce(w, all, int(float(plan.shadow) * more), true, plan.loose)); if (whole(m, s, s.shadow, 0.08f)) break; } } else s.shadow = makeLevel(m, s, std::vector<std::vector<u32>>(m.subs.size()));
  if (plan.shadow && !whole(m, s, s.shadow, 0.08f)) { printf("%s: something is missing in the shadow\n", name.c_str()); return false; }
  std::string tmp = to + ".new"; if (!saveSmall(tmp.c_str(), s)) { printf("could not write %s\n", tmp.c_str()); return false; } rename(tmp.c_str(), to.c_str());
  std::vector<u8> d; readFile(to.c_str(), d); printf("%-28s %6zu ->", name.c_str(), m.indices.size() / 3); for (auto& l : s.levels) printf(" %5zu (%5u corners)", l.indices.size() / 3, l.numVerts); printf(", shadow %4zu, %4zu K\n", s.shadow.indices.size() / 3, d.size() / 1024);
  if (dfm) { const Level& l = level < 0 ? s.shadow : s.levels[size_t(level)]; Mesh o = m; o.verts.clear(); o.indices.clear(); o.subs.clear(); o.morphs.clear(); for (u32 i = 0; i < l.numVerts; i++) o.verts.push_back(unpack(s, l, i)); for (u16 i : l.indices) o.indices.push_back(i); for (size_t i = 0; i < l.subs.size(); i++) o.subs.push_back({s.materials[i], l.subs[i].first, l.subs[i].count}); saveMesh(dfm, o); }
  return true;
}
}  // namespace

// The names of the files in a folder that end in .dfm or .dfl, without the ending.
std::vector<std::string> listed(const std::string& folder, const char* ending) {
  std::vector<std::string> f; DIR* o = opendir(folder.c_str()); if (!o) return f;
  while (dirent* e = readdir(o)) { std::string n = e->d_name; if (n.size() > 4 && n.compare(n.size() - 4, 4, ending) == 0) f.push_back(n.substr(0, n.size() - 4)); }
  closedir(o); std::sort(f.begin(), f.end()); return f;
}

std::vector<std::string> folders(const std::string& in) {
  std::vector<std::string> f; DIR* o = opendir(in.c_str()); if (!o) return f; while (dirent* e = readdir(o)) { struct stat s; if (e->d_name[0] != '.' && stat((in + "/" + e->d_name).c_str(), &s) == 0 && S_ISDIR(s.st_mode)) f.push_back(e->d_name); } closedir(o); std::sort(f.begin(), f.end()); return f;
}

int main(int c, char** v) {
  std::string root; std::vector<std::string> names; bool force = false; const char* dfm = nullptr; int level = 0;
  for (int i = 1; i < c; i++) { std::string a = v[i]; if (a == "--force") force = true; else if (a == "--dfm" && i + 2 < c) { dfm = v[i + 1]; level = atoi(v[i + 2]); i += 2; } else if (root.empty()) root = a + "/"; else names.push_back(a); }
  if (names.empty()) { printf("usage: shrink <assets folder> all | <name> ... [--force] [--dfm out.dfm level]\n"); return 1; }
  if (names[0] == "all") {
    names.clear(); std::vector<std::string> have;
    for (const char* d : {"characters", "env"}) for (auto& n : listed(root + d, ".dfm")) { names.push_back(std::string(d) + "/" + n); have.push_back(n); }
    std::vector<std::string> places; for (auto& n : folders(root + "env")) if (std::vector<u8> d; readFile((root + "env/" + n + "/scene.txt").c_str(), d)) { places.push_back(n); for (auto& x : listed(root + "env/" + n, ".dfm")) names.push_back("env/" + n + "/" + x); }
    std::vector<std::string> things = folders(root + "props"); for (auto& n : things) for (auto& x : listed(root + "props/" + n, ".dfm")) names.push_back("props/" + n + "/" + x);
    for (auto& n : folders(root + "lite")) { // what belongs to no model of a place any more
      const bool thing = std::find(things.begin(), things.end(), n) != things.end(), gone = !thing && std::find(places.begin(), places.end(), n) == places.end(); std::vector<std::string> now = listed(root + (thing ? "props/" : "env/") + n, ".dfm"); for (auto& x : listed(root + "lite/" + n, ".dfl")) if (gone || std::find(now.begin(), now.end(), x) == now.end()) { printf("%s/%s has no big model any more: its small one is deleted\n", n.c_str(), x.c_str()); remove((root + "lite/" + n + "/" + x + ".dfl").c_str()); } if (gone) rmdir((root + "lite/" + n).c_str());
    }
    for (auto& n : listed(root + "lite", ".dfl")) if (std::find(have.begin(), have.end(), n) == have.end()) { printf("%s has no big model any more: its small one is deleted\n", n.c_str()); remove((root + "lite/" + n + ".dfl").c_str()); }
  }
  bool ok = true; for (auto& n : names) ok = shrink(root, n, force, dfm, level) && ok;
  std::map<std::string, size_t> sum; for (auto& n : names) if (const std::string f = folderOf(n); !f.empty()) { struct stat s; if (stat((root + "lite/" + n.substr(n.find('/') + 1) + ".dfl").c_str(), &s) == 0) sum[f] += size_t(s.st_size); } for (auto& [f, k] : sum) printf("%s: %.1f MB for the phone%s\n", f.c_str(), double(k) / 1048576, k > (5u << 20) ? ", MORE THAN THE 5 MB A PLACE MAY HAVE" : "");
  return ok ? 0 : 1;
}
