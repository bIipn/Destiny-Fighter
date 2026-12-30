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
  void work(vec3 at, vec3 toward, float power);                // later: one lamp somebody left on
  // Later: Strother's pickup, the last thing out here that moves. How far it has rolled, how bright its lamps are, and how far down his window is (1: an inch).
  void truck(float metres, float lamps) { rolled_ = metres; lit_ = lamps; }
  vec3 truckPoint(vec3 local) const { return truckAt_ + rotate(yawQuat(truckYaw_), local + vec3{0, 0, rolled_}); }
  float window = 0;
  int hour = 0;                                                // 0 night, 1 sunset, 2 day
  float wet = 0.62f;                                           // it rained this evening: how much water still stands on the lot
  void spot(vec3 at, float on, float dt);                      // the hunting light on one of the pickups: somebody up there keeps it on this man
  void submit(gfx::Frame& f) const;
  bool later = false;
 private:
  struct Lamp { gfx::Light l; float base; float seed; }; std::vector<Lamp> lamps_; float flick_ = 0, spotK_ = 0, spotT_ = 0; gfx::Light work_, spot_; Spring3 aim_;
  std::vector<gfx::Prop> truck_; vec3 truckAt_; float truckYaw_ = 0, rolled_ = 0, lit_ = 0; int window_ = -1;
};
}
