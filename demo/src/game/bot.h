// Plays the game by itself, for tests and for recording. It only sees what a player sees: the prompts and the two bodies.
#pragma once
#include "game/game.h"
#include "platform/platform.h"

namespace game {
class Bot {
 public:
  explicit Bot(const char* skill, int seed);
  PadState play(Game& g, float dt);
  bool skipScenes = false;
 private:
  u32 tap(u32 b) { held_ = b; hold_ = 0.05f; return b; }
  Rng r_; float react_ = 0.22f, sloppy_ = 0.1f, t_ = 0, wait_ = 0, hold_ = 0, seen_ = 0, next_ = 0.6f, circle_ = 1; u32 held_ = 0; int key_ = -1; bool will_ = true, left_ = false, shoots_ = false;
};
}
