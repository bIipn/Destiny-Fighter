// What hangs off a body and swings: a tail, long ears, a chain, a moustache's tips. Described in assets/characters/<id>.rig:
//   chain <name> <bone> <bone> ... stiff=0.5 damp=0.4 heavy=1.0 reach=60          first bone nearest the body
#pragma once
#include <vector>
#include "asset/formats.h"

namespace game {
class Strands {
 public:
  bool load(const char* path, const Mesh& m);                    // false if there is no such file: nothing swings
  bool any() const { return !chains_.empty(); }
  void forget() { fresh_ = true; }                               // after a cut or a teleport
  // bones: the whole body in the world, posed. Turns the bones of every chain, and keeps them out of the ground.
  void update(std::vector<xform>& bones, const Mesh& m, float scale, float dt);
 private:
  struct Link { int bone; vec3 out; float len; vec3 tip, vel; }; // out: which way it points in its own space; tip: where its end is now
  struct Chain { std::vector<Link> links; float stiff = 0.5f, damp = 0.4f, heavy = 1, reach = 60; };
  std::vector<Chain> chains_; bool fresh_ = true;
};
}
