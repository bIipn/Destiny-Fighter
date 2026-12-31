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
  void splash(vec3 at, vec3 dir, float power);                 // a foot or a body comes down in a puddle
  float wet = 0;                                               // how much water stands on the lot: dust() asks for a splash instead where there is a puddle
  void mist(vec3 at, vec3 dir, float amount);                  // sweat knocked off a face, hanging in the headlights
  void glints(vec3 at, vec3 dir, float power, int count, vec3 color, float fall);      // embers, sparks, small lights: whatever flies off somebody who has no blood. fall: 1 drops like a stone, below 0 rises
  void puff(vec3 at, vec3 dir, float power);                   // fur and dust, knocked loose
  void drift(vec3 around, float dt);                           // specks that hang in the air around the camera's subject and glint in the headlights
  bool air = true;
  void update(float dt, float real);                           // real: seconds that have really gone by, when time hangs on a blow
  void submit(gfx::Frame& f) const;
 private:
  struct Bit { vec3 p, v; float life, age, size, grow, alpha; vec3 col; float turn, spin; u8 kind; };      // kind: 0 dust, 1 stone, 2 blood, 3 sweat, 4 flash, 5 a glint: grow is how it falls
  struct Mote { vec3 p; float size, seed; }; Mote mote_[150]; vec3 around_; float wind_ = 0; bool blown_ = false;
  Bit* add(); Bit b_[640]; int n_ = 0; Rng r_{7}; float marks_ = 0;
};
}
