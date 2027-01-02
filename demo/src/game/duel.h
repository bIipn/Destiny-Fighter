// Turns what the fight rules decide into two bodies: picks clips, keeps time with the rules, lands fists on faces.
#pragma once
#include <map>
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

enum Goal { AT_HEAD, AT_BODY, AT_LEG };
struct Blow { fight::Move m; const char* name; int limb; Goal at; bool round; float blend; };      // the clip, the hand or foot that lands, and where. round: it comes in from the side
const Blow& blowOf(fight::Move m);
bool onFeet(fight::State s);                                   // tied up, but on their feet
constexpr float SHORT_HIT = 7, SHORT_LAST = 16;                // a short punch from a clinch, in frames
constexpr float SHOWN = 26, STRUCK = 11;                       // how quickly a body catches up with where the rules have moved it, each second; and when a blow has moved it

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
  struct Arm { vec3 elbow, wrist, elbowV, wristV, elbowTo, wristTo; float grip = 0; vec3 turn, turnV; float fold = 0, foldV = 0; };           // how far it is being held away from where the clip has it, and how firmly it goes with what it has hold of. turn, fold: the same for men who stand free, at the shoulder and the elbow
  struct Side {
    int state = -1, from = -1, dir = 0, move = 0, frame = 0; float tf = 0; const Clip* loop = nullptr; float loopT = 0, tell = 0, hurt = 0, twist = 0, sink = 0, drop = 0, short_ = 9, soon = 0; vec3 slip; int hand = 0; bool missed = false, tired = false, link = false; vec3 head, tug; Spring3 lean; Arm arm[2];
    vec3 at, atV, atTo, go, walk;                              // where he is shown: on the heels of where the rules have him; how fast he travels, and how fast he did when his blow began
    int step = -1; int limb = -1; Goal aims = AT_HEAD; bool seen = false, gone = false; vec3 way, inner, goal, drift, on, rest; float touch = 0, guards = 0;      // the blow he is throwing: with what, at what, which way it flies, what it goes for inside the other man and on his skin, how quickly that moves by itself; guards: for how long the other one has had his arms up; gone: it will not be there any more; then the last centimetres, and how much they count
  } s_[2];
  struct Way { const Clip* clip = nullptr; Throw t; float up = 0, down = 0; }; std::vector<Way> ways_[2]; std::map<const Clip*, Footing> stands_[2];      // what there is to know about his blows and his stances, worked out once. up, down: when a kicking foot leaves the ground and when it is back
  const Way& way(int who, const Clip* c, float hit, int limb, bool bent = false); vec3 goes(int who, const fight::Fighter& me, Goal at, float ahead); float blowTime(int who, const fight::Fighter& me, const Clip* c, float tf) const; const Footing* footing(int who, const Clip* c); const Clip* stepping(int who, const fight::Fighter& me);
  const Clip* pair(int who, const char* c, const char* fallback = "mount_loop");
  void drive(int who, const fight::Bout& was, const fight::Bout& now, float alpha, float dt);
  void aim(int who, const fight::Bout& now, const Blow& b, const Clip* c, float hit, float t, bool fresh, float dt); void land(int who, const fight::Bout& now, float dt);
  void struck(int by, const fight::Event& e, const fight::Bout& f);
  void tussle(const fight::Bout& f, float dt); void keepOff(const fight::Bout& now, float dt); void armsApart(bool near, float dt); void armsHold(bool near, fight::State st, float dt);
  Spring3 sway_; vec3 haul_; float ride_ = 0, tussle_ = 0, swayT_ = 0, pull_ = 1;     // both men together while they hold on: x sideways, y turning, z forward; how hard they are at it; which way the last pull went
  int top_ = 0;                                                // who has Boone's part when they are tied up
  PairFit fit_[2]; Pose fitted_[2]; bool paired_ = false; size_t learnt_ = 0;      // fit_[i]: when i has Boone's part
  Skin skin_[2]; struct Known { const char *name, *fallback; const Clip* clip; }; std::vector<Known> known_[2];
};
}
