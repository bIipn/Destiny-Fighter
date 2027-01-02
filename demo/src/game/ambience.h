// What a place sounds like, and what its ground does under feet and bodies. The lot has its insects, its flare and its neon; every other place has the sounds its scene.txt names, and is quiet without them.
#pragma once
#include <string>
#include <vector>
#include "asset/scene.h"
#include "game/fx.h"

namespace game {
class Ambience {
 public:
  void start(const Scene& s, int place, int hour);             // also when only the hour has changed. Stops what was there before
  void update(float time);                                     // once a frame: whatever is heard now and then
  void idling(float gain);                                     // the lot: trucks with their engines on
 private:
  struct Loop { int h = 0; float gain = 1; }; struct Once { std::vector<std::string> names; vec3 pos; bool placed; float gain, every, next; }; struct Bang { SceneSparks s; int last; };
  std::vector<int> loops_, idle_; std::vector<Once> once_; std::vector<Bang> bangs_; Rng r_{5}; float last_ = 0;
};
// Dust and gravel, only where there is some.
struct GroundFx : Fx { float dusty = 1, stony = 1; void dust(vec3 at, vec3 dir, float amount, int count); void gravel(vec3 at, vec3 dir, int count); };
}
