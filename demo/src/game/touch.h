// Two bodies can touch but never share the same space. Each body's skin is boiled down to a few hundred points, and arms are kept outside it.
#pragma once
#include <vector>
#include "game/actor.h"

namespace game {
struct Skin {
  struct Point { vec3 rest[2], normal[2]; float w[2]; int bone[2]; };       // where it sits on each of the two bones that move it most
  std::vector<Point> points; std::vector<vec3> at, out;                     // in the world, after update()
  int torso = 0;                                                            // the first so many are trunk and head, the rest thighs
  float arm[7] = {};                                                        // how thick the arm is at each of the places armPoint() names
  void create(const Actor& a);
  void update(const Actor& a);
  float outside(vec3 p, vec3* away = nullptr, bool trunkOnly = false) const;   // metres from the skin to p, below 0 inside; `away` points straight out. Far away it is only roughly right
};
vec3 armPoint(const Actor& a, int side, int k);                             // side 0 left, 1 right. k: 0, 1 upper arm, 2 elbow, 3, 4 forearm, 5 wrist, 6 the middle of the hand
}
