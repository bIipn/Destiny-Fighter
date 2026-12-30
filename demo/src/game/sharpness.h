// Keeps the picture as sharp as this phone can draw it in time. It only watches the clock: a browser does not say how busy the graphics chip is.
//   Late for a second: fewer pixels. On time for a while: a few more, and back again if that was too many.
//   When fewer pixels do not make it any faster, pixels are not the problem (a phone that saves its battery shows 30 pictures a second whatever we do): then the sharp picture comes back and that pace is good enough.
#pragma once
#include "core/math.h"

namespace game {
struct Sharpness {
  float scale = 1; bool film = true;                           // film: glow, beams and smear, the last thing to go
  bool step(float dt) {                                        // once a picture; true when something changed
    if (dt > 0.25f) { n_ = 0; sum_ = 0; return false; }        // the page was away
    n_++; sum_ += dt; age_ += dt; if (sum_ < 0.5f || n_ < 6) return false;
    const float pace = sum_ / float(n_); n_ = 0; sum_ = 0; if (skip_ > 0) { skip_--; return false; }
    if (pace < goal_ * 0.70f && goal_ > BEST) goal_ = maxf(BEST, pace * 1.05f);              // it can do better again
    if (pace > goal_ * 1.15f) {
      calm_ = 0; if (++late_ < 2) return false; late_ = 0;
      if (tried_ > 0) { most_ = scale = tried_; tried_ = 0; return change(); }              // the last little step up was one too many
      if (!falling_) { falling_ = true; fromScale_ = scale; fromPace_ = pace; }
      else if (scale * scale < 0.68f * fromScale_ * fromScale_ && pace > fromPace_ * 0.92f) { scale = fromScale_; falling_ = false; goal_ = pace * 1.05f; return change(); }
      if (scale > LEAST + 0.005f) { scale = maxf(LEAST, scale * clampf(sqrtf(goal_ / pace), 0.78f, 0.94f)); return change(); }
      if (film) { film = false; return change(); }
      goal_ = pace * 1.05f; return false;                      // that is all there is
    }
    late_ = 0; tried_ = 0; if (falling_) { falling_ = false; most_ = minf(most_, scale + 0.04f); born_ = age_; }
    if (most_ < 1 && age_ - born_ > 40) { most_ = minf(1, most_ + 0.06f); born_ = age_; }   // phones cool down, too
    if (++calm_ < 8 || scale >= most_ - 0.005f) return false;
    calm_ = 0; tried_ = scale; scale = minf(most_, scale + 0.05f); return change();
  }
 private:
  static constexpr float BEST = 1 / 60.0f, LEAST = 0.60f;
  bool change() { skip_ = 1; return true; }
  float sum_ = 0, goal_ = BEST, most_ = 1, tried_ = 0, fromScale_ = 1, fromPace_ = 0; double age_ = 0, born_ = 0; int n_ = 0, late_ = 0, calm_ = 0, skip_ = 4; bool falling_ = false;
};
}
