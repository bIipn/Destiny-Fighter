// Turns real time into steps of the rules, at the same speed on a console and on a slow phone.
#pragma once
#include "fight/fight.h"

namespace game {
struct Pace {
  float alpha = 0;                                             // how far we are between the last step and the next one
  void reset() { left_ = alpha = 0; }
  // Calls step() as often as `dt` real seconds ask for. Each step lasts as long as the rules say: longer in slow motion, and much longer while time hangs on a blow.
  // Returns how many seconds of the fight went by. step() answers false to stop early.
  template <class Step> float run(float dt, const fight::Fight& f, Step step) {
    const float was = alpha; int n = 0; left_ += dt;
    for (float one = 1 / (fight::HZ * f.timeScale); left_ >= one; one = 1 / (fight::HZ * f.timeScale)) { left_ -= one; n++; if (!step() || n >= 12) { left_ = 0; break; } }
    alpha = sat(left_ * fight::HZ * f.timeScale); return maxf((float(n) + alpha - was) / fight::HZ, 1e-4f);
  }
 private:
  float left_ = 0;
};
}
