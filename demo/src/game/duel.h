// Turns what the fight rules decide into two bodies: picks clips, keeps time with the rules, lands fists on faces.
#pragma once
#include "fight/fight.h"
#include "game/actor.h"
#include "game/touch.h"

namespace game {
class Duel {
 public:
  bool create();
  void reset(const fight::Fight& f);
  void update(const fight::Fight& was, const fight::Fight& now, float alpha, float dt, float real);     // alpha: how far between the last two steps of the rules. dt runs slower than real while time hangs
  void event(const fight::Event& e, const fight::Fight& f);
  void submit(gfx::Frame& f) const { for (int i = 0; i < 2; i++) a[i].submit(f, i); }
  Actor a[2];
  float strain[2] = {0, 0};                                    // how hard they are breathing, smoothed
  float sweatK = 0;
 private:
  struct Arm { vec3 elbow, wrist; };                           // how far it is being held away from where the clip has it
  struct Side { int state = -1, dir = 0, move = 0, frame = 0; const Clip* loop = nullptr; float loopT = 0, tell = 0, hurt = 0, twist = 0, sink = 0, drop = 0; bool missed = false, tired = false; vec3 aim, head, tug; Spring3 lean; Arm arm[2]; } s_[2];
  void drive(int who, const fight::Fight& was, const fight::Fight& now, float alpha, float dt);
  void struck(int by, const fight::Event& e, const fight::Fight& f);
  void tussle(const fight::Fight& f, float dt); void keepOff(float dt);
  Spring3 sway_; vec3 haul_; float ride_ = 0, tussle_ = 0, swayT_ = 0, pull_ = 1;     // both men together while they hold on: x sideways, y turning, z forward; how hard they are at it; which way the last pull went
  Skin skin_[2];
};
}
