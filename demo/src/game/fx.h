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
  void flash(vec3 at, float size, float bright);               // where a fist lands: there for a few hundredths of a second
  void mist(vec3 at, vec3 dir, float amount);                  // sweat knocked off a face, hanging in the headlights
  void update(float dt, float real);                           // real: seconds that have really gone by, when time hangs on a blow
  void submit(gfx::Frame& f) const;
 private:
  struct Bit { vec3 p, v; float life, age, size, grow, alpha; vec3 col; float turn, spin; u8 kind; };      // kind: 0 dust, 1 stone, 2 blood, 3 sweat, 4 flash
  Bit* add(); Bit b_[560]; int n_ = 0; Rng r_{7}; float marks_ = 0;
};
}
