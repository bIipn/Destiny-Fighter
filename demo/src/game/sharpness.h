// Keeps the picture as sharp as this phone can draw it in time. It only watches the clock: a browser does not say how busy the graphics chip is.
//   Late for a second: fewer pixels, and when that is not enough, no film effects. On time for a while: a little more again, one step at a time, up to the size that was too much. That one is tried again much later, and later still every time it fails.
//   A screen shows 60 pictures a second, or 30, or 20, nothing in between. So when a smaller picture is not faster, that does not mean that pixels are not the problem: the smallest one is tried before giving up.
//   When even that is no faster (a phone that saves its battery shows 30 a second whatever we do), the sharp picture comes back and that pace is good enough.
#pragma once
#include "core/math.h"

namespace game {
struct Sharpness {
  float scale = 1; bool film = true;                           // film: glow, beams and smear
  bool step(float dt) {                                        // once a picture; true when something changed
    if (dt > 0.25f) { n_ = 0; sum_ = 0; return false; }        // the page was away
    n_++; sum_ += dt; age_ += dt; if (sum_ < 0.5f || n_ < 6) return false;
    const float pace = sum_ / float(n_); n_ = 0; sum_ = 0; if (skip_ > 0) { skip_--; return false; }
    if (pace < goal_ * 0.70f && goal_ > BEST) goal_ = maxf(BEST, pace * 1.05f);              // it can do better again
    return pace > goal_ * 1.15f ? late(pace) : calm();
  }
 private:
  static constexpr float BEST = 1 / 60.0f, LEAST = 0.60f, WAIT = 40, LONGEST = 160;          // WAIT, LONGEST: seconds until more is tried than what was too much
  struct Size { float scale = 1; bool film = true; };
  bool change(Size to) { scale = to.scale; film = to.film; skip_ = 1; return true; }
  bool late(float pace) {
    calm_ = 0; if (++late_ < 2) return false; late_ = 0;
    if (trying_) { trying_ = false; most_ = was_.scale; born_ = age_; next_ = age_ + wait_; wait_ = minf(wait_ * 2, LONGEST); return change(was_); }      // the last little step up was one too many
    if (!falling_) { falling_ = true; from_ = {scale, film}; fromPace_ = pace; }
    const bool helps = pace < fromPace_ * 0.92f, least = scale < LEAST + 0.005f; most_ = maxf(LEAST, scale - 0.03f); born_ = age_;
    if (least && !film) { falling_ = false; goal_ = pace * 1.05f; if (helps || (from_.scale < scale + 0.005f && !from_.film)) return false; most_ = from_.scale; return change(from_); }      // that is all there is
    if (least || (!helps && scale < from_.scale - 0.005f)) { next_ = age_ + (least ? wait_ : 3); return change({LEAST, false}); }      // no faster so far: what does the smallest one do?
    return change({maxf(LEAST, scale * clampf(sqrtf(goal_ / pace), 0.78f, 0.94f)), film});
  }
  bool calm() {
    late_ = 0; falling_ = false; if (++calm_ < 6) return false;
    trying_ = false; if (age_ - born_ > wait_) { most_ = minf(1, most_ + 0.06f); born_ = age_; if (scale > 0.995f) wait_ = WAIT; }      // phones cool down, too
    if (film ? scale > most_ - 0.005f : age_ < next_) return false;
    calm_ = 0; trying_ = true; was_ = {scale, film}; return change(film ? Size{minf(most_, scale + 0.05f), true} : Size{scale, true});
  }
  Size from_, was_; float sum_ = 0, goal_ = BEST, most_ = 1, fromPace_ = 0, wait_ = WAIT; double age_ = 0, born_ = 0, next_ = 0; int n_ = 0, late_ = 0, calm_ = 0, skip_ = 4; bool falling_ = false, trying_ = false;
};
}
