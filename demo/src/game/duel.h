// Turns what the fight rules decide into two bodies: picks clips, keeps time with the rules, lands fists on faces.
#pragma once
#include <string>
#include "fight/bout.h"
#include "game/actor.h"
#include "game/pairfit.h"
#include "game/touch.h"

namespace game {
struct Look {                                                  // who a fighter is to the eye
  std::string id = "boone";                                    // his model, and his own folder of clips
  std::string spare = "boone";                                 // whose clips he borrows for what he hasn't got: boone, or truck for the big ones
  float scale = 1; bool heavy = false, versus = false, beast = false;      // heavy: slow feet, deep breaths. versus: knows the moves in anim/vs too. beast: moves its own head while it waits
  bool vanish = false;                                         // his signature move: he is gone, and then he is behind you
  Face temper = FACE_CALM;                                     // what he looks like when nothing is happening
};

class Duel {
 public:
  bool create(const Look& one, const Look& two);
  bool create();                                               // the two men of the story
  bool cast(int who, const Look& l);                            // somebody else on one side
  bool pairUp(int clips = 1);                                   // Versus, once both are there: work out how these two hold each other, so many clips at a time; true when that is done. The fight does the rest by itself when it needs it
  void reset(const fight::Bout& f);
  void update(const fight::Bout& was, const fight::Bout& now, float alpha, float dt, float real);     // alpha: how far between the last two steps of the rules. dt runs slower than real while time hangs
  void event(const fight::Event& e, const fight::Bout& f);
  void submit(gfx::Frame& f) const { for (int i = 0; i < 2; i++) a[i].submit(f, i); }
  const Clip* own(int who, const char* c, const char* fallback = "stance");      // this fighter's version of a move
  Actor a[2]; Look look[2];
  float strain[2] = {0, 0};                                    // how hard they are breathing, smoothed
  float sweatK = 0;
 private:
  struct Arm { vec3 elbow, wrist, elbowV, wristV, elbowTo, wristTo; float grip = 0; };           // how far it is being held away from where the clip has it, and how firmly it goes with what it has hold of
  struct Side { int state = -1, from = -1, dir = 0, move = 0, frame = 0; const Clip* loop = nullptr; float loopT = 0, tell = 0, hurt = 0, twist = 0, sink = 0, drop = 0, short_ = 9; int hand = 0; bool missed = false, tired = false, link = false; vec3 aim, head, tug; Spring3 lean; Arm arm[2]; } s_[2];
  const Clip* pair(int who, const char* c, const char* fallback = "mount_loop");
  void drive(int who, const fight::Bout& was, const fight::Bout& now, float alpha, float dt);
  void struck(int by, const fight::Event& e, const fight::Bout& f);
  void tussle(const fight::Bout& f, float dt); void keepOff(float dt);
  Spring3 sway_; vec3 haul_; float ride_ = 0, tussle_ = 0, swayT_ = 0, pull_ = 1;     // both men together while they hold on: x sideways, y turning, z forward; how hard they are at it; which way the last pull went
  int top_ = 0;                                                // who has Boone's part when they are tied up
  PairFit fit_[2]; Pose fitted_[2]; bool paired_ = false; size_t learnt_ = 0;      // fit_[i]: when i has Boone's part
  Skin skin_[2]; struct Known { const char *name, *fallback; const Clip* clip; }; std::vector<Known> known_[2];
};
}
