#include "game/surface.h"
#include "gfx/render.h"

namespace game {
namespace { constexpr float CELL = 0.02f; int side(float x) { return int(floorf(x / CELL)); } vec3 v3(const float* f) { return {f[0], f[1], f[2]}; } }

void Surface::build(const Mesh& m) {
  if (mesh_ == &m && !nodes_.empty()) return; mesh_ = &m; nodes_.clear(); first_.assign(4096, -1); std::vector<int> at(m.verts.size(), -1); std::vector<float> size;
  for (const Submesh& s : m.subs) {
    const int part = gfx::bodyPart(s.material); if (part < 0) continue;
    for (u32 i = s.first; i + 2 < s.first + s.count; i += 3) {
      const Vertex* c[3]; for (u32 k = 0; k < 3; k++) { const u32 id = m.indices[i + k]; c[k] = &m.verts[id]; if (at[id] >= 0) continue; at[id] = int(nodes_.size()); size.push_back(0); Node o; o.s.p = v3(c[k]->pos); o.s.n = normalize(v3(c[k]->normal)); o.s.uv = {c[k]->uv[0], c[k]->uv[1]}; o.s.part = part; int w = 0; for (int j = 1; j < 4; j++) if (c[k]->weights[j] > c[k]->weights[w]) w = j; o.s.bone = c[k]->joints[w]; int& f = first_[size_t(cell(side(o.s.p.x), side(o.s.p.y), side(o.s.p.z)))]; o.next = f; f = at[id]; nodes_.push_back(o); }
      const vec3 e1 = v3(c[1]->pos) - v3(c[0]->pos), e2 = v3(c[2]->pos) - v3(c[0]->pos), n = cross(e1, e2); const float n2 = length2(n); if (n2 < 1e-16f) continue;
      auto slope = [&](int k) { return (cross(e2, n) * (c[1]->uv[k] - c[0]->uv[k]) + cross(n, e1) * (c[2]->uv[k] - c[0]->uv[k])) * (1 / sqrtf(n2)); }; const vec3 gu = slope(0), gv = slope(1);      // times the size of the triangle: the large ones count for more
      for (u32 k = 0; k < 3; k++) { const size_t q = size_t(at[m.indices[i + k]]); nodes_[q].s.gu += gu; nodes_[q].s.gv += gv; size[q] += sqrtf(n2); }
    }
  }
  for (size_t i = 0; i < nodes_.size(); i++) { const float k = 1 / maxf(size[i], 1e-12f); nodes_[i].s.gu *= k; nodes_[i].s.gv *= k; }
}

bool Surface::near(vec3 p, float within, Spot& out) const {
  const int X = side(p.x), Y = side(p.y), Z = side(p.z), r = int(ceilf(within / CELL)); float best = within * within; int b = -1;
  for (int z = Z - r; z <= Z + r; z++) for (int y = Y - r; y <= Y + r; y++) for (int x = X - r; x <= X + r; x++) for (int i = first_[size_t(cell(x, y, z))]; i >= 0; i = nodes_[size_t(i)].next) { const float d = length2(nodes_[size_t(i)].s.p - p); if (d < best) { best = d; b = i; } }
  if (b < 0) return false; out = nodes_[size_t(b)].s; const vec3 d = p - out.p, flat_ = d - out.n * dot(d, out.n); const vec2 by = out.along(flat_); out.p += flat_; out.uv = out.uv + by; return true;
}
}
