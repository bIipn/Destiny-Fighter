// What everybody who shows a fight needs to know, whichever rules decide it: the story's (fight.h) or Versus (versus.h).
// No graphics, no sound, no clock of its own. Plain data: copying a fight copies all of it.
#pragma once
#include "core/math.h"

namespace fight {

constexpr int HZ = 60;                    // steps a second
constexpr float CIRCLE = 4.6f;            // how far from the middle a fighter can back up before the crowd shoves them in

enum Who : u8 { BOONE = 0, TRUCK = 1 };   // in Versus: player one and player two

enum State : u8 {
  // On the feet, each fighter on their own. Position and facing are in pos and yaw.
  S_IDLE,            // in stance: standing, circling or walking (see vel)
  S_ATTACK,          // see move; contact happens on frame hitFrame
  S_SLIP,            // see dir: -1 to their own left, +1 to their own right, 0 straight back
  S_GUARD_HIT,       // took it on the arms
  S_HIT,             // see hurt and dir (the side the punch came from: -1 their left, +1 their right, 0 front)
  S_SHOVED,          // the crowd just pushed them back in
  S_TAUNT,           // laughs it off
  S_WINDED,          // hands on knees, gone for a moment
  S_KO,              // out on their feet and falling; stays down
  S_DOWN,            // Versus: knocked down. Falls, then lies there until he can get up. dir: +1 on his front, -1 on his back
  S_RISE,            // Versus: getting up again, from his front or his back like S_DOWN
  S_WIN,             // Versus: it is over and he won it
  // Tied up together. Both fighters are always in the same P_ state and stand relative to the shared anchor.
  // One of them has Boone's part (Bout::top: he shoots, he is on top); the other has Truck's.
  P_SHOT,            // the double-leg that works. Ends in P_MOUNT
  P_STUFF,           // shot too early: the other sprawls and wraps his neck. Ends in P_CHOKE
  P_CHOKE, P_CHOKE_OUT, P_CHOKE_FINISH,
  P_CLINCH_IN, P_CLINCH, P_CLINCH_OUT,
  P_MOUNT,           // on top of him
  P_REST,            // on top, chest down, heavy, resting
  P_ELBOW,           // see dir: -1 left elbow, +1 right elbow
  P_BUCK,            // the man underneath bridges; dir is the way the top man is being thrown (-1 his left, +1 his right)
  P_SAVE,            // the top man posted a hand and settled back (dir as in the buck)
  P_THROWN,          // thrown off to dir. Ends in P_GETUP
  P_GETUP,           // both scramble to their feet. Ends in S_IDLE
  P_TAP,             // he is slapping the gravel; the elbow above him is cocked. LET GO
  P_RELEASE,         // the top man lets go and stands up. The fight is over
  P_LATE,            // he hits him after the tap. The fight is over, and everybody saw it
  P_KO_GROUND,       // out under the elbows. The fight is over
  P_KNEE,            // Versus, in the clinch: a knee to the ribs from the man who has Boone's part. dir: -1 left knee, +1 right knee
  P_SLAM,            // Versus: picked up out of the clinch and put on his back. Ends in P_MOUNT
  P_SIGNATURE,       // Versus: a signature move that takes hold of the other man. Its clips belong to the fighter who throws it
  STATE_COUNT
};
inline bool together(State s) { return s >= P_SHOT; }

enum Move : u8 {
  MV_NONE, MV_JAB, MV_RIGHT, MV_PAW, MV_HOOK, MV_WIDE_RIGHT,                               // the story's
  MV_OVERHAND, MV_UPPER, MV_BODY_L, MV_BODY_R, MV_LOW_KICK, MV_BODY_KICK, MV_HIGH_KICK, MV_KNEE, MV_SIGNATURE,      // and what Versus adds
  MOVE_COUNT
};
enum Hurt : u8 { HURT_LIGHT, HURT_HEAVY, HURT_STAGGER, HURT_BODY, HURT_LEG };

// Lengths in frames. The grappling clips are built to these exact numbers.
constexpr int F_SHOT = 84, F_SHOT_CONTACT = 18, F_SHOT_LAND = 52;
constexpr int F_STUFF = 42, F_CHOKE_LOOP = 90, F_CHOKE_OUT = 54, F_CHOKE_FINISH = 150;
constexpr int F_CLINCH_IN = 24, F_CLINCH_LOOP = 90, F_CLINCH_OUT = 40;
constexpr int F_MOUNT_LOOP = 120, F_REST_LOOP = 120, F_ELBOW = 28, F_ELBOW_HIT = 11;
constexpr int F_BUCK = 45, F_SAVE = 30, F_THROWN = 54, F_GETUP = 66;
constexpr int F_TAP_LOOP = 60, F_RELEASE = 132, F_LATE = 42, F_LATE_HIT = 10, F_KO_GROUND = 90;
constexpr int F_KNEE = 34, F_KNEE_HIT = 14, F_SLAM = 96, F_SLAM_LAND = 58;                 // Versus
constexpr int HOLD_MOST = 3 * HZ;         // no hold on the feet lasts longer than this, from locking up to breaking apart

// Where things are, in metres, relative to the anchor. The anchor's +Z runs from the man with Boone's part to the other; on the ground, from the feet of the man underneath to his head.
constexpr float SHOT_DIST = 1.30f;        // P_SHOT and P_STUFF start with Boone at z 0 and Truck at z 1.30
constexpr float SHOT_DRIVE = 1.90f;       // P_MOUNT's anchor is P_SHOT's anchor moved 1.90 along +Z
constexpr float CHOKE_DIST = 0.75f;       // Boone z 0, Truck z 0.75. P_CHOKE_OUT ends with Boone z -0.35, Truck z 1.25
constexpr float CLINCH_DIST = 0.55f;      // P_CLINCH_IN starts with Boone z 0, Truck z 0.95. P_CLINCH_OUT ends with Boone z -0.55, Truck z 0.85
constexpr float GETUP_DIST = 1.05f;       // P_GETUP ends with Boone z -1.05 and Truck z +1.05, facing each other
constexpr float SLAM_DRIVE = 0.60f;       // P_SLAM starts like P_CLINCH; P_MOUNT's anchor is its anchor moved 0.60 along +Z

enum Prompt : u8 {                        // an instruction on screen, if any
  PR_NONE, PR_CIRCLE, PR_JAB, PR_GUARD, PR_LISTEN, PR_SLIP, PR_SHOOT, PR_CLIMB, PR_LEAN, PR_ELBOW, PR_LET_GO, PR_PEEL, PR_BREAK,
  PR_SPRAWL, PR_BUCK, PR_GET_UP,          // Versus: stuff his shot; throw him off you; mash to beat the count
  PROMPT_COUNT
};
enum Ev : u8 {
  E_BELL, E_ROUND_END, E_TEN_SECONDS,
  E_SWING,                                // who, move
  E_TELL,                                 // a back foot digs in: the big one is coming. power is how loud it is
  E_READ,                                 // the crowd drops away: the Read begins
  E_HIT,                                  // who threw it, move, dir, power 0..1, pos where it landed
  E_BLOCK, E_WHIFF, E_SLIPPED,            // E_SLIPPED: a clean slip under a heavy punch
  E_LAUGH, E_WINDED, E_SHOVE,             // who
  E_SHOT, E_LAND, E_STUFFED, E_CHOKE, E_SQUEEZE, E_CHOKE_OUT, E_CLINCH, E_CLINCH_OUT,
  E_MOUNT, E_BUCK, E_SAVE, E_THROWN, E_GETUP, E_ELBOW,
  E_TAP,                                  // every slap
  E_LET_GO, E_LATE, E_KO, E_CHOKED,
  E_PEEL,                                 // one more pull at the hands that hold him. power: how far out he is
  // Versus
  E_COMBO,                                // who landed a whole combination; dir is its number in his list
  E_HEAT,                                 // who: his signature move is ready
  E_SIGNATURE,                            // who throws it
  E_DOWN,                                 // who has been knocked down. power 0..1
  E_COUNT,                                // dir: the count, 1 to 10
  E_RISE,                                 // who beat the count
  E_BREAK_UP,                             // the lot has seen enough of the two on the ground, or hanging on: back to your feet
  E_OVER
};
struct Event { Ev type; Who who; Move move; int dir; float power; vec3 pos; };

enum Phase : u8 { PH_FIGHT, PH_BREAK, PH_OVER };

struct Fighter {
  State state = S_IDLE; Move move = MV_NONE; Hurt hurt = HURT_LIGHT; int dir = 0;
  int frame = 0, length = 0, hitFrame = 0;                       // frames since the state began, its full length (0 = until something happens), contact frame
  vec3 pos, vel; float yaw = 0;                                  // standing point on the ground, metres per second, facing
  float stamina = 1, head = 0, body = 0, balance = 1;            // head and body are damage, 0 fresh to 1 finished
  float breath = 0;                                              // 0 calm, 1 gasping
  bool guard = false;
};

struct Bout {
  Phase phase = PH_FIGHT; int round = 1, tick = 0; float clock = 180;       // seconds left in the round, as the clock shows them
  Fighter f[2]; float hp[2] = {1, 1};                             // hp: what the bars show. 1 fresh, 0 finished, and never 0 before he is
  vec3 anchor; float anchorYaw = 0; int top = 0;                  // for the P_ states. top: who has Boone's part (always Boone in the story)
  float read = 0;                                                 // 0 normal, 1 deep in the Read: sound falls away, colour drains
  float timeScale = 1;                                            // how fast the game should run step(); below 1 is slow motion
  float choke = 0, peel = 0;                                      // how hard the neck is being squeezed; how far he has worked himself out of the hold he is in: at 1 he is free
  float energy = 0.3f, mood = 0;                                  // crowd: 0 quiet to 1 roaring; -1 for the second fighter to +1 for the first
  Event ev[32]; int numEv = 0;                                    // what happened during the last step
};

const char* stateName(State s); const char* moveName(Move m); const char* eventName(Ev e); const char* promptName(Prompt p);
}  // namespace fight
