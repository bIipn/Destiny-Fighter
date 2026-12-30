// What flies through the air and what it leaves behind: dust, gravel, sweat, blood. Never allocates while playing.
#pragma once
#include "gfx/render.h"

namespace game {
class Fx {
 public:
  void clear() { n_ = 0; }
  void dust(vec3 at, vec3 dir, float amount, int count);
  void gravel(vec3 at, vec3 dir, int count);
  void drops(vec3 at, vec3 dir, float amount, int count, bool blood);
  void update(float dt);
  void submit(gfx::Frame& f) const;
 private:
  struct Bit { vec3 p, v; float life, age, size, grow, alpha; vec3 col; float turn, spin; u8 kind; };      // kind: 0 dust, 1 stone, 2 blood, 3 sweat
  Bit* add(); Bit b_[480]; int n_ = 0; Rng r_{7}; float marks_ = 0;
};
}
