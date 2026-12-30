// The back lot of the Flare: trucks, their headlights, neon, and what is left of it all an hour later.
#pragma once
#include "game/library.h"
#include "gfx/render.h"

namespace game {
class World {
 public:
  void create();
  void set(bool later);                                        // later: most trucks have gone home
  void light(gfx::Frame& f, float time, float key = 0);        // call after the camera is set: lamps are balanced for the shot. key: a soft light on the face in close-ups, as a film crew would hold up
  void flicker(float amount) { flick_ = amount; }
  bool later = false;
 private:
  struct Lamp { gfx::Light l; float base; float seed; }; std::vector<Lamp> lamps_; float flick_ = 0;
};
}
