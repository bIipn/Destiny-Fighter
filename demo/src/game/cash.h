// The money of the pay-off. Every piece of it lies somewhere or is in somebody's hand, and when it changes place it goes over in a moment instead of jumping.
#pragma once
#include <functional>
#include <string>
#include <vector>
#include "game/actor.h"

namespace game {
// Places in a hand. PALM: +Z out of the palm, +Y toward the finger tips. TIPS: between the thumb and the first finger, +Y on past them, +Z from the one to the other. FINGERS: on the first bones of the fingers, +Y along them, +Z away from them.
enum Grip { LEFT_PALM, RIGHT_PALM, LEFT_TIPS, RIGHT_TIPS, LEFT_FINGERS, RIGHT_FINGERS };
xform place(const Actor& who, int grip);

// Something in a palm. off: toward the thumb, toward the finger tips, out of the palm. turn: about the line out of the palm.
gfx::Prop inHand(const Actor& who, int hand, int model, vec3 off = {}, float turn = 0);

struct Hold { int grip; xform in; };                                      // in: where it is, seen from the place in the hand. tools/anim/payoff.py bends the fingers for these:
Hold across(int hand);                                                    // a stack across the fingers, the thumb on top
Hold across(int hand, float up, float turn);                              // the same for what was made to lie on a table, this much higher and turned
Hold along(int hand);                                                     // a stack along the fingers, which lie on it: to hand it over
Hold bill(int hand, float out = 0.066f, float turn = 0);                  // one bill by its end. out: how far its middle is from the finger tips
Hold folded(int hand);

class Cash {
 public:
  void clear() { bits_.clear(); cues_.clear(); }
  bool any() const { return !bits_.empty(); }
  int lay(const char* model, xform at, float wind = 0);                   // puts a piece somewhere and returns its number. wind: how far its loose edge lifts, in radians
  int hand(const char* model, const Actor& who, Hold h);                  // the same, in a hand
  void put(int bit, xform at, float seconds = 0.12f);                     // from now on it lies there
  void give(int bit, const Actor& who, Hold h, float seconds = 0.08f);
  void gone(int bit) { if (ok(bit)) bits_[size_t(bit)].there = false; }
  void when(const Actor& who, const char* event, std::function<void()> f) { cues_.push_back({&who, event, std::move(f)}); }      // when a clip passes this mark. They wait for each other, in this order
  void update(float dt);
  void submit(gfx::Frame& f) const;

 private:
  struct Bit { int model; const Actor* who = nullptr; Hold hold{}; xform at, from; float t = 1, over = 0, wind = 0; bool there = true; };
  struct Cue { const Actor* who; std::string event; std::function<void()> f; };
  bool ok(int bit) const { return bit >= 0 && bit < int(bits_.size()); }
  xform now(const Bit& b) const;
  std::vector<Bit> bits_; std::vector<Cue> cues_; float time_ = 0;
};
}
