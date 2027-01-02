// Where on a body something lies: the nearest spot on his skin or clothes, which way it faces there, and how his picture is laid over it. For painting one small thing on one place.
#pragma once
#include <vector>
#include "asset/formats.h"

namespace game {
class Surface {
 public:
  struct Spot { vec3 p, n; vec2 uv; vec3 gu, gv; int part = -1, bone = 0; vec2 along(vec3 d) const { return {dot(gu, d), dot(gv, d)}; } };      // all on the resting body. gu, gv: how the picture's two sides grow with every metre
  void build(const Mesh& m);
  const Mesh* of() const { return mesh_; }
  bool near(vec3 p, float within, Spot& out) const;            // moved flat along the skin to right under p
 private:
  struct Node { Spot s; int next; }; int cell(int x, int y, int z) const { return int((u32(x) * 73856093u ^ u32(y) * 19349663u ^ u32(z) * 83492791u) & 4095u); }
  std::vector<Node> nodes_; std::vector<int> first_; const Mesh* mesh_ = nullptr;
};
}
