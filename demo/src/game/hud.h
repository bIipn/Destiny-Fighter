// Everything drawn over the picture: prompts, the clock, subtitles and the menus.
#pragma once
#include <string>
#include <vector>
#include "fight/fight.h"
#include "fight/versus.h"
#include "game/camera.h"
#include "game/voice.h"
#include "gfx/ui.h"

namespace game {
struct Menu {                                                      // a short list to pick from
  std::vector<std::string> items; int at = 0; float held = 0; int lastDir = 0;
  mutable std::vector<vec4> box;                               // where each item was drawn, left, top, right, bottom, 0 to 1 over the screen: a finger can pick it
  int update(const PadState& pad, u32 pressed, float dt, bool sideways = false);     // the picked item, or -1
};
// One half of the fighter screen: who is looking for a fighter there, and how far he has got.
struct Picker {
  int at = 0, cast = -1;                                         // whose picture he is on, and who stands there: both count along kRoster
  bool here = false, ready = false;                              // a player holds this side (otherwise it is the computer); he has made up his mind
  float shown = 0, rest = 0, held = 0, bump = 0, hello = 0; int lastDir = 0;      // hello: seconds until he answers to his name
};
struct FighterScreen { Picker side[2]; int turn = 0; int level = 1; bool two = false; };      // turn: with one player, whose fighter he is choosing. two: a second controller is there
// The place they are looking at, and the one before it. Both count along the list in places.h, -1 is ANY.
struct PlaceScreen { int at = 0, was = 0, hour = 0, wasHour = 0; float t = 9, push = 1; };      // t: seconds since it changed, push: which way
class Hud {
 public:
  bool waiting = false;                                        // the pause menu is up: nothing asks for a button behind it
  bool called = false;                                         // Versus: what Lonnie calls out stands on the screen in big letters already
  bool subtitles = true, touch = false, still = false; PadKind pad = PadKind::PlayStation;
  void update(float dt) { t_ += dt; step_ = dt; callT_ = maxf(callT_ - dt, 0); countT_ += dt; for (float& c : chainT_) c = maxf(c - dt, 0); }                 // still: single pictures, so nothing is caught halfway through fading in
  void fight(const fight::Fight& f, const CameraRig& rig, float show, float dt);
  float night = 0.52f;                                         // how strong the next one is: less by day
  void shade(float alpha);                                      // a soft dark edge along the top, so that names and small words stand clear of lit signs
  void bars(const fight::Bout& f, float alpha, float dt, bool names = true);          // health and wind, both of them. names: say what they are for the first few seconds
  std::string names[2] = {"BOONE", "TRUCK"};                      // over the bars
  void pulled() { pull_ = 1; }                                 // one press while he is being held
  void talk(const Voice& v, bool film);                            // film: inside the black bar under the picture
  void title(const Menu& m, const std::vector<std::string>& notes, float t, float alpha);      // the main menu. notes: a few words beside each item
  // Versus (hud_versus.cpp)
  void fighters(const FighterScreen& s, float t, float alpha);
  void where(const PlaceScreen& s, float t, float going);      // choosing the place. going: seconds since it was picked, while it is put up; below 0 not yet
  void loading(float t);                                       // on a dark screen
  void faceOff(const int who[2], float t, float alpha);
  std::string here[2];                                         // the place they stand in, for the face-off: its name, and where that is
  void match(const fight::Versus& f, const CameraRig& rig, const bool human[2], float show, float dt);
  void roundOver(const fight::Versus& f, const int wins[2], float t, float alpha);
  void result(const fight::Versus& f, const Menu& m, const int score[2], float t);
  void call(const char* big, const char* small, float seconds, int side = -1);       // across the middle for a moment. side: in that player's colour
  void landed(int side, const char* combo) { chain_[side] = combo; chainT_[side] = 1.9f; }
  void clear() { callT_ = 0; chainT_[0] = chainT_[1] = 0; for (auto& p : ask_) p = Ask(); }
  std::vector<vec4> tiles; vec4 chips[2], lights[3], go, back;   // where the last screen drew things, for fingers: the pictures, the setting or the two arrows, the three hours, the big button, the way back
  void place(const char* a, const char* b, float t);              // where and when, over the first shot
  void skipHint(float alpha);
  void pause(const Menu& m, const char* speed, float alpha, const fight::Style* const* moves = nullptr);      // moves: Versus: both fighters' lists of combinations. Otherwise the story's buttons
  void settings(const Menu& m, const char* speed, float alpha);
  void corner(const Menu& m, float alpha, float left);
  void failed(const Menu& m, const char* why, const char* tip, float t);
  void ending(const fight::Fight& f, int losses, const Menu& m, float t);
  void toast(const char* s, float seconds) { toast_ = s; toastT_ = seconds; }
  void hint(const char* text, float alpha);
  void phone(float t);                                             // frames the picture as a phone video
 private:
  float t_ = 0, step_ = 1 / 60.0f, promptK_ = 0, barK_ = 0, pull_ = 0, out_ = 0; struct Bar { float hp = 1, was = 1, wind = 1, jolt = 0, hold = 0; } bar_[2]; fight::Prompt last_ = fight::PR_NONE; int lastDir_ = 0; std::string toast_; float toastT_ = 0;
  void heat(const fight::Versus& f, float alpha, float dt); void moveList(const fight::Style* const* s, float a);
  struct Ask { fight::Prompt p = fight::PR_NONE; int dir = 0; float k = 0, fill = 0; } ask_[2]; std::string call_, callSmall_; float callT_ = 0, callFor_ = 1; int callSide_ = -1; std::string chain_[2]; float chainT_[2] = {0, 0}, heat_[2] = {0, 0}; float countT_ = 9; int count_ = 0;
};
}
