// Plays a scene: a list of cuts, lines, moves and waits, one after another.
#pragma once
#include <functional>
#include <vector>
#include "game/camera.h"
#include "game/voice.h"

namespace game {
class Director {
 public:
  Director& cut(Shot s, float hand = 1);
  Director& say(const char* id, float gap = 0.22f);                 // waits for the line to end; a negative gap comes in early
  Director& over(const char* id);                                   // starts a line and moves on
  Director& wait(float s);
  Director& act(std::function<void()> f);
  Director& fade(float to, float seconds, bool hold = true);        // 1 picture, 0 black
  void start(CameraRig* c, Voice* v) { cam_ = c; voice_ = v; steps_.clear(); at_ = 0; t_ = 0; begun_ = false; running_ = true; shots = 0; take_++; }
  bool update(float dt);                                            // false once the scene is over
  bool running() const { return running_; }
  void stop() { running_ = false; steps_.clear(); at_ = 0; begun_ = false; take_++; }
  float dark() const { return fade_; } void setFade(float f) { fade_ = fadeTo_ = f; }
  int shots = 0;                                                    // cuts so far
 private:
  enum Kind { CUT, SAY, OVER, WAIT, ACT, FADE }; struct Step { Kind k; Shot shot; std::function<void()> f; const char* id = ""; float a = 0, b = 0; bool hold = false; };
  std::vector<Step> steps_; size_t at_ = 0; float t_ = 0, fade_ = 1, fadeTo_ = 1, fadeRate_ = 1; bool begun_ = false, running_ = false; int take_ = 0; CameraRig* cam_ = nullptr; Voice* voice_ = nullptr;
};
}
