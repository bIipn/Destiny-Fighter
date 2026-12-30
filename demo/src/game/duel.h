// Turns what the fight rules decide into two bodies: picks clips, keeps time with the rules, lands fists on faces.
#pragma once
#include "fight/fight.h"
#include "game/actor.h"

namespace game {
class Duel {
 public:
  bool create();
  void reset(const fight::Fight& f);
  void update(const fight::Fight& was, const fight::Fight& now, float alpha, float dt);     // alpha: how far between the last two steps of the rules
  void event(const fight::Event& e, const fight::Fight& f);
  void submit(gfx::Frame& f) const { for (int i = 0; i < 2; i++) a[i].submit(f, i); }
  Actor a[2];
  float strain[2] = {0, 0};                                    // how hard they are breathing, smoothed
  float sweatK = 0;
 private:
  struct Side { int state = -1, dir = 0, move = 0, frame = 0; const Clip* loop = nullptr; float loopT = 0, tell = 0, hurt = 0; bool missed = false, tired = false; vec3 aim; } s_[2];
  void drive(int who, const fight::Fight& was, const fight::Fight& now, float alpha, float dt);
};
}
