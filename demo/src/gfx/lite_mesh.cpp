#include "gfx/lite_mesh.h"
#include <cstring>

namespace gfx::lite {
namespace {
i32 snorm(float x, int bits) { float k = float((1 << (bits - 1)) - 1); return i32(floorf(clampf(x, -1, 1) * k + 0.5f)); }
float unpack10(u32 p, int at) { i32 v = i32(p << (22 - at)) >> 22; return maxf(float(v) / 511.0f, -1); }

struct Out { std::vector<u8> d; void raw(const void* p, size_t n) { const u8* b = static_cast<const u8*>(p); d.insert(d.end(), b, b + n); } template <class T> void put(const T& v) { raw(&v, sizeof v); } void name(const std::string& s, size_t n) { std::vector<char> c(n); memcpy(c.data(), s.data(), s.size() < n ? s.size() : n - 1); raw(c.data(), n); } };
struct In {
  const std::vector<u8>& d; size_t at = 0; bool ok = true;
  bool raw(void* p, size_t n) { if (!ok || n > d.size() - at) return ok = false; if (n) memcpy(p, d.data() + at, n); at += n; return true; }
  template <class T> T get() { T v{}; raw(&v, sizeof v); return v; }
  std::string name(size_t n) { std::vector<char> c(n + 1); raw(c.data(), n); return c.data(); }
};
struct SmallDelta { u16 vertex; i16 dpos[3]; i8 dnrm[4]; };
constexpr float MORPH_REACH = 0.12f;                    // no expression moves skin further than this, in metres

void putLevel(Out& o, const Level& l) { o.put(l.numVerts); o.put(u32(l.indices.size())); for (auto& r : l.subs) o.put(r); o.raw(l.verts.data(), l.verts.size()); o.raw(l.indices.data(), l.indices.size() * 2); if (l.indices.size() & 1) o.put(u16(0)); }
bool getLevel(In& i, Level& l, size_t subs, size_t stride) {
  l.numVerts = i.get<u32>(); u32 n = i.get<u32>(); if (!i.ok || l.numVerts > 65536 || n > 4000000) return i.ok = false;
  for (size_t k = 0; k < subs; k++) l.subs.push_back(i.get<Range>()); l.verts.resize(l.numVerts * stride); l.indices.resize(n); i.raw(l.verts.data(), l.verts.size()); i.raw(l.indices.data(), n * 2); if (n & 1) i.get<u16>();
  for (auto& r : l.subs) if (r.first > n || r.count > n - r.first) i.ok = false;
  for (u16 v : l.indices) if (v >= l.numVerts) { i.ok = false; break; } return i.ok;
}
}  // namespace

u32 packDir(vec3 v, float w) { return (u32(snorm(v.x, 10)) & 1023) | (u32(snorm(v.y, 10)) & 1023) << 10 | (u32(snorm(v.z, 10)) & 1023) << 20 | (w < 0 ? 3u : 1u) << 30; }
u32 stampOf(const char* path) {
  std::vector<u8> d; if (!readFile(path, d) || d.empty()) return 0;
  u32 h = 2166136261u ^ DFL_VERSION; for (u8 b : d) h = (h ^ b) * 16777619u; return h ? h : 1;
}

bool saveSmall(const char* path, const SmallMesh& m) {
  Out o; o.put(DFL_MAGIC); o.put(DFL_VERSION); o.put(m.stamp); o.put(m.flags); for (u32 v : {u32(m.materials.size()), u32(m.levels.size()), u32(m.parent.size()), u32(m.morphs.size())}) o.put(v);
  o.put(m.bmin); o.put(m.bmax); o.put(m.posK); o.put(m.posB); o.put(m.uvK); for (auto& s : m.materials) o.name(s, 48);
  for (size_t i = 0; i < m.parent.size(); i++) { o.put(i32(m.parent[i])); o.put(m.bindLocal[i]); o.put(m.invBind[i]); }
  for (auto& l : m.levels) putLevel(o, l); putLevel(o, m.shadow);
  for (auto& mo : m.morphs) { o.name(mo.name, 32); o.put(u32(mo.deltas.size())); for (auto& d : mo.deltas) { SmallDelta s{}; s.vertex = u16(d.vertex); for (int k = 0; k < 3; k++) { s.dpos[k] = i16(snorm(d.dpos[k] / MORPH_REACH, 16)); s.dnrm[k] = i8(snorm(d.dnrm[k] * 0.5f, 8)); } o.put(s); } }
  return writeFile(path, o.d.data(), o.d.size());
}

bool loadSmall(const char* path, SmallMesh& m) {
  std::vector<u8> d; if (!readFile(path, d)) return false;
  In i{d}; m = SmallMesh(); if (i.get<u32>() != DFL_MAGIC || i.get<u32>() != DFL_VERSION) return false;
  m.stamp = i.get<u32>(); m.flags = i.get<u32>(); u32 ns = i.get<u32>(), nl = i.get<u32>(), nb = i.get<u32>(), nm = i.get<u32>(); if (!i.ok || ns > 256 || nl < 1 || nl > 8 || nb > 256 || nm > 256) return false;
  m.bmin = i.get<vec3>(); m.bmax = i.get<vec3>(); m.posK = i.get<vec3>(); m.posB = i.get<vec3>(); m.uvK = i.get<float>(); for (u32 k = 0; k < ns; k++) m.materials.push_back(i.name(48));
  for (u32 k = 0; k < nb; k++) { m.parent.push_back(i.get<i32>()); m.bindLocal.push_back(i.get<xform>()); m.invBind.push_back(i.get<xform>()); }
  m.levels.resize(nl); for (auto& l : m.levels) if (!getLevel(i, l, ns, size_t(m.stride()))) return false;
  if (!getLevel(i, m.shadow, ns, size_t(m.stride()))) return false;
  for (u32 k = 0; k < nm; k++) {
    Morph mo; mo.name = i.name(32); u32 n = i.get<u32>(); if (!i.ok || n > 65536) return false;
    for (u32 j = 0; j < n; j++) { SmallDelta s = i.get<SmallDelta>(); DfmMorphDelta b{}; b.vertex = s.vertex; if (s.vertex >= m.levels[0].numVerts) return false; for (int c = 0; c < 3; c++) { b.dpos[c] = s.dpos[c] / 32767.0f * MORPH_REACH; b.dnrm[c] = s.dnrm[c] / 127.0f * 2; } mo.deltas.push_back(b); }
    m.morphs.push_back(std::move(mo));
  }
  return i.ok;
}

void startSmall(const Mesh& big, SmallMesh& o) {
  o.flags = big.flags; o.bmin = big.bmin; o.bmax = big.bmax; o.parent = big.parent; o.bindLocal = big.bindLocal; o.invBind = big.invBind; for (auto& s : big.subs) o.materials.push_back(s.material);
  vec3 lo{1e9f, 1e9f, 1e9f}, hi{-1e9f, -1e9f, -1e9f}; float uv = 1e-3f; for (auto& v : big.verts) { vec3 p{v.pos[0], v.pos[1], v.pos[2]}; lo = vmin(lo, p); hi = vmax(hi, p); uv = maxf(uv, maxf(fabsf(v.uv[0]), fabsf(v.uv[1]))); }
  o.posB = (lo + hi) * 0.5f; o.posK = (hi - lo) * 0.5f; for (int k = 0; k < 3; k++) o.posK[k] = maxf(o.posK[k], 1e-4f); o.uvK = uv;
}

Level makeLevel(const Mesh& big, const SmallMesh& to, const std::vector<std::vector<u32>>& idx, std::vector<u32>* order) {
  Level l; std::vector<u32> at(big.verts.size(), ~0u), from; std::vector<i16> part; size_t st = size_t(to.stride());
  for (size_t s = 0; s < idx.size(); s++) { l.subs.push_back({u32(l.indices.size()), u32(idx[s].size())}); for (u32 v : idx[s]) { if (at[v] == ~0u || part[at[v]] != i16(s)) { at[v] = u32(from.size()); from.push_back(v); part.push_back(i16(s)); } l.indices.push_back(u16(at[v])); } }
  l.numVerts = u32(from.size()); l.verts.resize(from.size() * st);
  for (size_t i = 0; i < from.size(); i++) {
    const Vertex& v = big.verts[from[i]]; SmallVertex s{}; s.part = part[i]; for (int k = 0; k < 3; k++) s.pos[k] = i16(snorm((v.pos[k] - to.posB[k]) / to.posK[k], 16)); for (int k = 0; k < 2; k++) s.uv[k] = i16(snorm(v.uv[k] / to.uvK, 16));
    s.normal = packDir({v.normal[0], v.normal[1], v.normal[2]}, 1); s.tangent = packDir({v.tangent[0], v.tangent[1], v.tangent[2]}, v.tangent[3]); memcpy(s.color, v.color, 4); memcpy(s.joints, v.joints, 4); memcpy(s.weights, v.weights, 4); memcpy(&l.verts[i * st], &s, st);
  }
  if (order) *order = from; return l;
}

void addMorphs(const Mesh& big, const std::vector<u32>& order, SmallMesh& o) {
  std::vector<u32> at(big.verts.size(), ~0u); for (size_t i = 0; i < order.size(); i++) at[order[i]] = u32(i);
  for (auto& m : big.morphs) { Morph n; n.name = m.name; for (auto& d : m.deltas) if (at[d.vertex] != ~0u) { DfmMorphDelta e = d; e.vertex = at[d.vertex]; n.deltas.push_back(e); } o.morphs.push_back(std::move(n)); }
}

Vertex unpack(const SmallMesh& m, const Level& l, size_t i) {
  SmallVertex s{}; memcpy(&s, &l.verts[i * size_t(m.stride())], size_t(m.stride())); Vertex v{};
  for (int k = 0; k < 3; k++) { v.pos[k] = s.pos[k] / 32767.0f * m.posK[k] + m.posB[k]; v.normal[k] = unpack10(s.normal, k * 10); v.tangent[k] = unpack10(s.tangent, k * 10); }
  v.tangent[3] = s.tangent >> 31 ? -1.0f : 1.0f; for (int k = 0; k < 2; k++) v.uv[k] = s.uv[k] / 32767.0f * m.uvK; memcpy(v.color, s.color, 4); memcpy(v.joints, s.joints, 4); memcpy(v.weights, s.weights, 4); return v;
}
}  // namespace gfx::lite
