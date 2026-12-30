#include "game/director.h"

namespace game {
Director& Director::cut(Shot s, float hand) { Step x{CUT}; x.shot = std::move(s); x.a = hand; steps_.push_back(std::move(x)); return *this; }
Director& Director::say(const char* id, float gap) { Step x{SAY}; x.id = id; x.a = gap; steps_.push_back(std::move(x)); return *this; }
Director& Director::over(const char* id) { Step x{OVER}; x.id = id; steps_.push_back(std::move(x)); return *this; }
Director& Director::wait(float s) { Step x{WAIT}; x.a = s; steps_.push_back(std::move(x)); return *this; }
Director& Director::act(std::function<void()> f) { Step x{ACT}; x.f = std::move(f); steps_.push_back(std::move(x)); return *this; }
Director& Director::fade(float to, float s, bool hold) { Step x{FADE}; x.a = to; x.b = s; x.hold = hold; steps_.push_back(std::move(x)); return *this; }

// An ACT step may start another scene, so nothing here may touch the old list after calling it.
bool Director::update(float dt) {
  if (fade_ != fadeTo_) { float d = fadeRate_ * dt; fade_ = fabsf(fadeTo_ - fade_) <= d ? fadeTo_ : fade_ + (fadeTo_ > fade_ ? d : -d); }
  if (!running_) return false;
  t_ += dt;
  while (at_ < steps_.size()) {
    Step& s = steps_[at_]; if (!begun_) { begun_ = true; t_ = 0; switch (s.k) { case CUT: cam_->shot(s.shot, s.a); shots++; break; case SAY: case OVER: voice_->say(s.id, 9, true); break; case ACT: { auto f = std::move(s.f); int take = take_; f(); if (take != take_) return running_; break; } case FADE: fadeTo_ = s.a; fadeRate_ = 1 / maxf(s.b, 0.01f); break; default: break; } }
    bool done = true; if (s.k == SAY) { float left = voice_->left(s.id); done = s.a < 0 ? left <= -s.a : left <= 0 && t_ >= s.a; if (s.a >= 0 && left > 0) t_ = 0; } else if (s.k == WAIT) done = t_ >= s.a; else if (s.k == FADE && s.hold) done = t_ >= s.b;
    if (!done) return true; at_++; begun_ = false;
  }
  running_ = false; return false;
}
}
