// The rules of the Headlights fight. No graphics, no sound, no clock of its own: call step() 60 times a second.
// The same inputs and seed always give the same fight, so it can be tested without a screen and replayed.
#pragma once
#include "core/math.h"

namespace fight {

constexpr int HZ = 60;
constexpr float CIRCLE = 4.6f;            // how far from the middle a fighter can back up before the crowd shoves them in
constexpr float ROUND_SECONDS = 180;      // what the clock shows; it runs CLOCK_RATE times faster than real time
constexpr float CLOCK_RATE = 1.5f;

enum Who : u8 { BOONE = 0, TRUCK = 1 };

enum State : u8 {
  // On the feet, each fighter on their own. Position and facing are in pos and yaw.
  S_IDLE,            // in stance: standing, circling or walking (see vel)
  S_ATTACK,          // see move; contact happens on frame hitFrame
  S_SLIP,            // see dir: -1 to their own left, +1 to their own right, 0 straight back
  S_GUARD_HIT,       // took it on the arms
  S_HIT,             // see hurt and dir (the side the punch came from: -1 their left, +1 their right, 0 front)
  S_SHOVED,          // the crowd just pushed them back in
  S_TAUNT,           // Truck laughs it off
  S_WINDED,          // hands on knees, gone for a moment
  S_KO,              // out on their feet and falling; stays down
  // Tied up together. Both fighters are always in the same P_ state and stand relative to the shared anchor.
  P_SHOT,            // the double-leg that works. Ends in P_MOUNT
  P_STUFF,           // shot too early: he sprawls and wraps the neck. Ends in P_CHOKE
  P_CHOKE, P_CHOKE_OUT, P_CHOKE_FINISH,
  P_CLINCH_IN, P_CLINCH, P_CLINCH_OUT,
  P_MOUNT,           // Boone on top
  P_REST,            // Boone on top, chest down, heavy, resting
  P_ELBOW,           // see dir: -1 left elbow, +1 right elbow
  P_BUCK,            // Truck bridges; dir is the way Boone is being thrown (-1 his left, +1 his right)
  P_SAVE,            // Boone posted a hand and settled back (dir as in the buck)
  P_THROWN,          // thrown off to dir. Ends in P_GETUP
  P_GETUP,           // both scramble to their feet. Ends in S_IDLE
  P_TAP,             // Truck is slapping the gravel; Boone's elbow is cocked. LET GO
  P_RELEASE,         // Boone lets go and stands up. The fight is over
  P_LATE,            // Boone hits him after the tap. The fight is over, and everybody saw it
  P_KO_GROUND,       // Truck goes out under the elbows. The fight is over
  STATE_COUNT
};
inline bool together(State s) { return s >= P_SHOT; }

enum Move : u8 { MV_NONE, MV_JAB, MV_RIGHT, MV_PAW, MV_HOOK, MV_WIDE_RIGHT, MOVE_COUNT };
enum Hurt : u8 { HURT_LIGHT, HURT_HEAVY, HURT_STAGGER, HURT_BODY };

// Lengths in frames. The grappling clips are built to these exact numbers.
constexpr int F_SHOT = 84, F_SHOT_CONTACT = 18, F_SHOT_LAND = 52;
constexpr int F_STUFF = 42, F_CHOKE_LOOP = 90, F_CHOKE_OUT = 54, F_CHOKE_FINISH = 150;
constexpr int F_CLINCH_IN = 24, F_CLINCH_LOOP = 90, F_CLINCH_OUT = 40;
constexpr int F_MOUNT_LOOP = 120, F_REST_LOOP = 120, F_ELBOW = 28, F_ELBOW_HIT = 11;
constexpr int F_BUCK = 45, F_SAVE = 30, F_THROWN = 54, F_GETUP = 66;
constexpr int HOLD_MOST = 3 * HZ;         // no hold on the feet lasts longer than this, from locking up to breaking apart
constexpr int F_TAP_LOOP = 60, F_RELEASE = 132, F_LATE = 42, F_LATE_HIT = 10, F_KO_GROUND = 90;

// Where things are, in metres, relative to the anchor. The anchor's +Z runs from Boone to Truck; on the ground, from Truck's feet to his head.
constexpr float SHOT_DIST = 1.30f;        // P_SHOT and P_STUFF start with Boone at z 0 and Truck at z 1.30
constexpr float SHOT_DRIVE = 1.90f;       // P_MOUNT's anchor is P_SHOT's anchor moved 1.90 along +Z
constexpr float CHOKE_DIST = 0.75f;       // Boone z 0, Truck z 0.75. P_CHOKE_OUT ends with Boone z -0.35, Truck z 1.25
constexpr float CLINCH_DIST = 0.55f;      // P_CLINCH_IN starts with Boone z 0, Truck z 0.95. P_CLINCH_OUT ends with Boone z -0.55, Truck z 0.85
constexpr float GETUP_DIST = 1.05f;       // P_GETUP ends with Boone z -1.05 and Truck z +1.05, facing each other

enum Press : u32 { PRESS_JAB = 1, PRESS_RIGHT = 2, PRESS_SLIP = 4, PRESS_SHOOT = 8, PRESS_SLIP_LEFT = 16, PRESS_SLIP_RIGHT = 32 };   // true only on the frame a button goes down
struct Input {
  vec3 move;                              // where the stick points, in the world, length 0 to 1. On the ground it is the way Boone leans
  bool guard = false;
  u32 press = 0;
};

enum Prompt : u8 {                        // the one instruction on screen, if any
  PR_NONE, PR_CIRCLE, PR_JAB, PR_GUARD, PR_LISTEN, PR_SLIP, PR_SHOOT, PR_CLIMB, PR_LEAN, PR_ELBOW, PR_LET_GO, PR_PEEL, PR_BREAK, PROMPT_COUNT
};
enum Ev : u8 {
  E_BELL, E_ROUND_END, E_TEN_SECONDS,
  E_SWING,                                // who, move
  E_TELL,                                 // Truck's back foot digs in. power is how loud it is
  E_READ,                                 // the crowd drops away: the Read begins
  E_HIT,                                  // who threw it, move, dir, power 0..1, pos where it landed
  E_BLOCK, E_WHIFF, E_SLIPPED,            // E_SLIPPED: a clean slip under the wide right
  E_LAUGH, E_WINDED, E_SHOVE,             // who
  E_SHOT, E_LAND, E_STUFFED, E_CHOKE, E_SQUEEZE, E_CHOKE_OUT, E_CLINCH, E_CLINCH_OUT,
  E_MOUNT, E_BUCK, E_SAVE, E_THROWN, E_GETUP, E_ELBOW,
  E_TAP,                                  // every slap
  E_LET_GO, E_LATE, E_KO, E_CHOKED,
  E_PEEL,                                 // one more pull at his hands. power: how far out he is
  E_OVER
};
struct Event { Ev type; Who who; Move move; int dir; float power; vec3 pos; };

enum Phase : u8 { PH_FIGHT, PH_BREAK, PH_OVER };
enum Result : u8 { R_NONE, R_WIN_TAP, R_WIN_KO, R_WIN_DECISION, R_LOSE_KO, R_LOSE_CHOKE, R_LOSE_DECISION };
enum Miss : u8 { MISS_MAILBOX, MISS_NO_JAB, MISS_SLIP, MISS_EARLY_SHOT, MISS_MOUNT, MISS_DECISION };     // what Lonnie will talk about after a loss
enum Corner : u8 { C_NONE, C_JAB_AND_MOVE, C_MAKE_HIM_MISS, C_STAY_ON_TOP };

struct Fighter {
  State state = S_IDLE; Move move = MV_NONE; Hurt hurt = HURT_LIGHT; int dir = 0;
  int frame = 0, length = 0, hitFrame = 0;                       // frames since the state began, its full length (0 = until something happens), contact frame
  vec3 pos, vel; float yaw = 0;                                  // standing point on the ground, metres per second, facing
  float stamina = 1, head = 0, body = 0, balance = 1;            // head and body are damage, 0 fresh to 1 finished
  float breath = 0;                                              // 0 calm, 1 gasping
  bool guard = false;
};
struct Stats { int jabs = 0, jabsLanded = 0, rights = 0, rightsLanded = 0, elbows = 0, slips = 0, shots = 0, takedowns = 0, tellsHeard = 0, tellsMissed = 0, taken = 0, thrownOff = 0; float seconds = 0; };

struct Setup {
  u32 seed = 1; int round = 1;
  bool teach = true;                      // round one follows the lesson plan: circle, jab, the punch that lands, the Read
  bool truckTired = false;                // the assist after three losses
  float slipWindow = 1;                   // above 1 is more forgiving
};

struct Fight {
  // ---- read these after step()
  Phase phase = PH_FIGHT; Result result = R_NONE; Miss miss = MISS_MAILBOX; bool late = false;
  int round = 1, tick = 0; float clock = ROUND_SECONDS;           // seconds left on Lonnie's phone
  Fighter f[2];
  vec3 anchor; float anchorYaw = 0;                               // for the P_ states
  Prompt prompt = PR_NONE; int promptDir = 0, promptAge = 0;      // PR_LEAN: which way to lean, -1 Boone's left, +1 his right
  float read = 0;                                                 // 0 normal, 1 deep in the Read: sound falls away, colour drains
  float timeScale = 1;                                            // how fast the game should run step(); below 1 is slow motion
  float base = 1, choke = 0;                                      // Boone's balance on top; how hard his neck is being squeezed
  float peel = 0;                                                 // how far he has worked himself out of the hold he is in: at 1 he is free
  float energy = 0.3f, mood = 0;                                  // crowd: 0 quiet to 1 roaring; -1 for Truck to +1 for Boone
  Corner advice = C_NONE; Stats stats;
  Event ev[32]; int numEv = 0;                                    // what happened during the last step()

  void begin(const Setup& s);
  void step(const Input& in);
  void nextRound(Corner advice);                                  // from PH_BREAK
  float health(Who who) const;                                    // what the bar shows: 1 fresh, 0 finished, and never 0 before he is
  // Copying a Fight copies everything: that is how "retry from the last round break" works.

  // ---- private to the rules (fight.cpp, truck.cpp, lesson.cpp)
#include "fight/fight_private.inl"
};

const char* stateName(State s); const char* moveName(Move m); const char* eventName(Ev e); const char* promptName(Prompt p); const char* resultName(Result r); const char* missName(Miss m);
}  // namespace fight
