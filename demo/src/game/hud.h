// Everything drawn over the picture: prompts, the clock, subtitles and the menus.
#pragma once
#include <string>
#include <vector>
#include "game/camera.h"
#include "game/voice.h"
#include "gfx/ui.h"

namespace game {
struct Menu {                                                      // a short list to pick from
  std::vector<std::string> items; int at = 0; float held = 0; int lastDir = 0;
  int update(const PadState& pad, u32 pressed, float dt, bool sideways = false);     // the picked item, or -1
};
class Hud {
 public:
  bool subtitles = true; PadKind pad = PadKind::PlayStation;
  void update(float dt) { t_ += dt; step_ = dt; }
  void fight(const fight::Fight& f, const CameraRig& rig, float show, float dt);
  void pulled() { pull_ = 1; }                                 // one press while he is being held
  void talk(const Voice& v, bool film);                            // film: inside the black bar under the picture
  void title(float t, float alpha);
  void place(const char* a, const char* b, float t);              // where and when, over the first shot
  void skipHint(float alpha);
  void pause(const Menu& m, bool subs, bool rumble, float alpha);
  void corner(const Menu& m, float alpha, float left);
  void failed(const Menu& m, const char* why, const char* tip, float t);
  void ending(const fight::Fight& f, int losses, const Menu& m, float t);
  void toast(const char* s, float seconds) { toast_ = s; toastT_ = seconds; }
  void hint(const char* text, float alpha);
  void phone(float t);                                             // frames the picture as a phone video
 private:
  float t_ = 0, step_ = 1 / 60.0f, promptK_ = 0, barK_ = 0, pull_ = 0, out_ = 0, stam_[2] = {1, 1}; fight::Prompt last_ = fight::PR_NONE; int lastDir_ = 0; std::string toast_; float toastT_ = 0;
};
}
