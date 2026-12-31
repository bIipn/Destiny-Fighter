// Everything drawn over the picture: prompts, the clock, subtitles and the menus.
#pragma once
#include <string>
#include <vector>
#include "fight/fight.h"
#include "game/camera.h"
#include "game/voice.h"
#include "gfx/ui.h"

namespace game {
struct Menu {                                                      // a short list to pick from
  std::vector<std::string> items; int at = 0; float held = 0; int lastDir = 0;
  mutable std::vector<vec4> box;                               // where each item was drawn, left, top, right, bottom, 0 to 1 over the screen: a finger can pick it
  int update(const PadState& pad, u32 pressed, float dt, bool sideways = false);     // the picked item, or -1
};
class Hud {
 public:
  bool subtitles = true, touch = false, still = false; PadKind pad = PadKind::PlayStation;
  void update(float dt) { t_ += dt; step_ = dt; }                 // still: single pictures, so nothing is caught halfway through fading in
  void fight(const fight::Fight& f, const CameraRig& rig, float show, float dt);
  void bars(const fight::Bout& f, float alpha, float dt);          // health and wind, both of them
  std::string names[2] = {"BOONE", "TRUCK"};                      // over the bars
  void pulled() { pull_ = 1; }                                 // one press while he is being held
  void talk(const Voice& v, bool film);                            // film: inside the black bar under the picture
  void title(float t, float alpha);
  void place(const char* a, const char* b, float t);              // where and when, over the first shot
  void skipHint(float alpha);
  void pause(const Menu& m, const char* speed, float alpha);
  void corner(const Menu& m, float alpha, float left);
  void failed(const Menu& m, const char* why, const char* tip, float t);
  void ending(const fight::Fight& f, int losses, const Menu& m, float t);
  void toast(const char* s, float seconds) { toast_ = s; toastT_ = seconds; }
  void hint(const char* text, float alpha);
  void phone(float t);                                             // frames the picture as a phone video
 private:
  float t_ = 0, step_ = 1 / 60.0f, promptK_ = 0, barK_ = 0, pull_ = 0, out_ = 0; struct Bar { float hp = 1, was = 1, wind = 1, jolt = 0, hold = 0; } bar_[2]; fight::Prompt last_ = fight::PR_NONE; int lastDir_ = 0; std::string toast_; float toastT_ = 0;
};
}
