// The rules of the Headlights fight. No graphics, no sound, no clock of its own: call step() 60 times a second.
// The same inputs and seed always give the same fight, so it can be tested without a screen and replayed.
#pragma once
#include "fight/bout.h"

namespace fight {

constexpr float ROUND_SECONDS = 180;      // what the clock shows; it runs CLOCK_RATE times faster than real time
constexpr float CLOCK_RATE = 1.5f;

enum Press : u32 { PRESS_JAB = 1, PRESS_RIGHT = 2, PRESS_SLIP = 4, PRESS_SHOOT = 8, PRESS_SLIP_LEFT = 16, PRESS_SLIP_RIGHT = 32 };   // true only on the frame a button goes down
struct Input {
  vec3 move;                              // where the stick points, in the world, length 0 to 1. On the ground it is the way Boone leans
  bool guard = false;
  u32 press = 0;
};

enum Result : u8 { R_NONE, R_WIN_TAP, R_WIN_KO, R_WIN_DECISION, R_LOSE_KO, R_LOSE_CHOKE, R_LOSE_DECISION };
enum Miss : u8 { MISS_MAILBOX, MISS_NO_JAB, MISS_SLIP, MISS_EARLY_SHOT, MISS_MOUNT, MISS_DECISION };     // what Lonnie will talk about after a loss
enum Corner : u8 { C_NONE, C_JAB_AND_MOVE, C_MAKE_HIM_MISS, C_STAY_ON_TOP };

struct Stats { int jabs = 0, jabsLanded = 0, rights = 0, rightsLanded = 0, elbows = 0, slips = 0, shots = 0, takedowns = 0, tellsHeard = 0, tellsMissed = 0, taken = 0, thrownOff = 0; float seconds = 0; };

struct Setup {
  u32 seed = 1; int round = 1;
  bool teach = true;                      // round one follows the lesson plan: circle, jab, the punch that lands, the Read
  bool truckTired = false;                // the assist after three losses
  float slipWindow = 1;                   // above 1 is more forgiving
};

struct Fight : Bout {
  // ---- read these, and everything in Bout, after step()
  Result result = R_NONE; Miss miss = MISS_MAILBOX; bool late = false;
  Prompt prompt = PR_NONE; int promptDir = 0, promptAge = 0;      // PR_LEAN: which way to lean, -1 Boone's left, +1 his right
  float base = 1;                                                 // Boone's balance on top
  Corner advice = C_NONE; Stats stats;

  void begin(const Setup& s);
  void step(const Input& in);
  void nextRound(Corner advice);                                  // from PH_BREAK
  float health(Who who) const;                                    // what the bar shows: 1 fresh, 0 finished, and never 0 before he is
  // Copying a Fight copies everything: that is how "retry from the last round break" works.

  // ---- private to the rules (fight.cpp, truck.cpp, lesson.cpp)
#include "fight/fight_private.inl"
};

const char* resultName(Result r); const char* missName(Miss m);
}  // namespace fight
