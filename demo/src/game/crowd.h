// The lot: forty people with money on it. They talk, cheer, wince and shove a fighter back in.
#pragma once
#include <string>
#include <vector>
#include "game/actor.h"

namespace game {
bool inTheWay(vec3 who, vec3 eye, vec3 target);                // he stands between the camera and what it looks at
class Crowd {
 public:
  void create(int count);                                      // on the seats of the place that stands. Call it again when that changes
  void reset();
  void update(float energy, float mood, vec3 focus, float dt);
  void wince(int side, float chance);                          // side: +1 the rig hands (Boone's), -1 the frac hands
  void cheer(int side, float seconds);
  void shove(vec3 at);
  void submit(gfx::Frame& f, vec3 eye, vec3 target);
  vec3 voiceAt(int side);                                      // somebody to put a shout on
  int size() const { return int(fans_.size()); }
  bool hidden = false, atOnce = false, calm = false; float still = 0;      // atOnce: whoever is in the way is gone in the same picture (tools). calm: nothing happens yet, they talk and drink, and one in four claps (postcards)
                         // still: 1 holds everyone's breath (Strother's moment, the tap)
 private:
  struct Fan { Actor a; size_t name = 0; int side = 0, seat = 0; bool woman = false, talks = false; float next = 0, hot = 0, joy = 0; };
  void choose(Fan& f, float heat);
  std::vector<Fan> fans_; std::vector<std::string> own_; Rng r_{21}; float energy_ = 0.3f, mood_ = 0;      // own_: people who only come to this place
};
}
