// The place where they fight, as the camera sees it: what stands there, its lamps, its sky, and whatever moves. On the back lot of the Flare that is trucks, their headlights, neon, and what is left of it all an hour later.
#pragma once
#include "game/places.h"
#include "gfx/render.h"

namespace game {
float reach(const gfx::Light& l, vec3 p);                       // how much of a lamp gets to a point, shadows aside
class World {
 public:
  void set(bool later);                                        // puts up the place in arena(), at this hour. later: most trucks have gone home
  void light(gfx::Frame& f, float time, float key = 0);        // call after the camera is set: lamps are balanced for the shot. key: a soft light on the face in close-ups, as a film crew would hold up
  void look(gfx::Look& l) const;                               // how the camera is set for this place and hour
  void flicker(float amount) { flick_ = amount; }
  void work(vec3 at, vec3 toward, float power);                // later: one lamp somebody left on
  // Later: Strother's pickup, the last thing in this lot that moves. How far it has rolled, how bright its headlights and tail lamps are, and how far down his window is (1: an inch).
  // The lamp over its bed has a switch of its own: it is on while he waits, and he puts it out as he pulls away.
  void truck(float metres, float lamps) { rolled_ = metres; lit_ = lamps; bed_ = 1 - sat(metres * 12); }
  vec3 truckPoint(vec3 local) const { return truckAt_ + rotate(yawQuat(truckYaw_), local + vec3{0, 0, rolled_}); }
  float window = 0;
  int hour = 0;                                                // 0 night, 1 sunset, 2 day
  float wet = 0.62f;                                           // it rained this evening: how much water still stands on the lot
  void spot(vec3 at, float on, float dt);                      // the hunting light on one of the pickups: somebody up there keeps it on this man
  void submit(gfx::Frame& f) const;
  bool later = false;
  const gfx::Light* strongest() const;                         // the lamp that matters most at the circle; null if there is none
 private:
  void distance(gfx::Frame& f) const;                          // what moves out there: the lamps on the mast and those that go out by day, a car on the highway, a pump
  void moving(gfx::Frame& f) const;                            // the things under a "move" line
  struct Moving { gfx::Prop p; SceneMove how; float phase; }; std::vector<Moving> moving_; vec3 warm_;      // warm_: where the warm light comes from in this place
  struct Lamp { gfx::Light l; float base, seed, flicker = 0.018f; }; std::vector<Lamp> lamps_; float flick_ = 0, spotK_ = 0, spotT_ = 0; gfx::Light work_, spot_; Spring3 aim_;
  std::vector<gfx::Prop> truck_; vec3 truckAt_; float truckYaw_ = 0, rolled_ = 0, lit_ = 0, bed_ = 1; int window_ = -1, overBed_ = -1, bedGlow_ = -1;
  enum Mover : int { LAMPS, MAST, CAR, BEAM, ARMS, CRANK }; struct Far { gfx::Prop p; float yaw; int kind; }; std::vector<Far> far_;
};
}
