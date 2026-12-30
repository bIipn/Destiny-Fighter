// Every number that decides how the fight feels, in one place.
// Change one, build, run fight_test (are the targets still met?) and read a few fights with fight_watch.
// Lengths are in frames (60 a second), distances in metres, damage and stamina from 0 to 1.
#pragma once
#include "fight/fight.h"

namespace fight {

constexpr float DT = 1.0f / HZ;
constexpr int NEVER = 9999;

// ---------------------------------------------------------------- feet
constexpr float ELBOW_ROOM = 0.95f;                                           // nearer than this, hands and forearms push the other man off
constexpr float CLOSEST = 0.28f + 0.38f;                                      // Boone's and Truck's bodies: two standing men never get nearer than this
constexpr float SPEED_IN = 1.6f, SPEED_BACK = 1.4f, SPEED_SIDE = 1.7f;        // Boone, metres per second
constexpr float SPEED_LUNGE = 3.0f;                                           // the run-in when he shoots from too far out
constexpr float SPEED_STALK = 0.95f, SPEED_CHARGE = 2.1f;                     // Truck
constexpr float SPEED_EASE = 19.0f;                                           // speeds settle in about 0.12 s
constexpr float GUARD_PACE = 0.55f;                                           // hands up, feet slow
constexpr float TURN_BOONE = 7.0f, TURN_TRUCK = 1.45f, TURN_LOADING = 0.7f;   // radians per second. Truck can't follow a man who circles close

// ---------------------------------------------------------------- blows
struct Blow {
  int hit, afterHit, afterMiss;          // frames to contact, then frames of recovery if it landed or missed
  float reach, step;                     // how far between the two standing points it still lands, and how far he may step in with it
  float damage, shake, cost, power;      // to the head, to balance, to the thrower's stamina; how loud it is (0..1)
};
constexpr Blow BLOW[MOVE_COUNT] = {
  {},
  { 8, 14, 14,   1.17f, 0.35f,   0.007f, 0.05f, 0.015f, 0.30f},      // jab
  {14, 22, 22,   1.17f, 0.35f,   0.024f, 0.16f, 0.034f, 0.60f},      // right hand
  {14, 20, 24,   1.28f, 0.30f,   0.028f, 0.10f, 0.007f, 0.32f},      // Truck's pawing left
  {20, 26, 34,   1.14f, 0.35f,   0.085f, 0.30f, 0.016f, 0.65f},      // Truck's left hook
  {39, 30, 50,   1.30f, 0.45f,   0.280f, 0.60f, 0.030f, 1.00f},      // the wide right
};
constexpr float STRAIGHT_AT = 1.05f;     // the distance Boone's straight punches are thrown to land at
constexpr float COUNTER = 2.0f;          // a right hand thrown while Truck is open counts double
constexpr int BUFFER = 9;                // a button pressed a little early waits this many frames for its turn

// ---------------------------------------------------------------- getting hit
constexpr int HURT_LENGTH[4] = {24, 48, 72, 36};      // light, heavy, stagger, body
constexpr int HURT_FREE[4] = {12, 32, 52, 22};        // from this frame Boone can act again
constexpr float HURT_PUSH[4] = {0.6f, 2.1f, 2.6f, 0.5f};
constexpr int GUARD_HIT = 18, GUARD_HIT_FREE = 8, GUARD_BLOWN = 36, GUARD_BLOWN_FREE = 22;
constexpr int SHOVED = 36, SHOVED_FREE = 18;
constexpr int TAUNT = 84, WINDED = 100, KO_DOWN = 150;

// ---------------------------------------------------------------- slipping and shooting
constexpr int SLIP = 26, SLIP_FROM = 3, SLIP_TO = 15; // length, and the frames in which a punch goes over him
constexpr int SLIP_HOLD = 24;                         // pressed up to this many frames before a paw or a hook, he stays down until it has gone by
constexpr int SLIP_LATE = 16;                         // under the wide right he always waits it out, but leave it this late and Truck falls further out of position
constexpr int OPEN = 36, OPEN_LATE = 46;              // after a clean slip Truck is open for this long: shoot, or make the right hand count double
constexpr int OPEN_WIDE = 26;                         // he only stepped out of the way instead of going under it
constexpr float SLIP_COST = 0.034f, SHOT_COST = 0.13f;
constexpr float SHOT_FROM = 1.52f;                    // from further out Boone runs in first
constexpr int LUNGE = 26;
constexpr float GASSED = 0.12f;                       // with less stamina than this Truck can't sprawl any more

// ---------------------------------------------------------------- tied up
constexpr float CHOKE_START = 0.28f;                  // how deep the choke is when he first has the neck
constexpr float CHOKE_RISE = 0.17f, CHOKE_TIGHTEN = 0.022f;  // how fast it closes, per second, and how much faster every second after that
constexpr int CHOKE_LONG = 300;                       // after five seconds in there it closes fast, one way or the other
constexpr float CHOKE_PEEL = 0.055f;                  // what one press of X wins back
constexpr float CLINCH_FADE = 0.10f, CLINCH_AWAY = 0.34f, CLINCH_PRESS = 0.085f;     // how fast his grip goes: by itself, moving off, per press
constexpr int CLINCH_MAX = 330;                       // then he has had his rest and pushes off

// ---------------------------------------------------------------- on top
constexpr int LEAN_WINDOW = 39, LEAN_LEAST = 31;       // 0.65 s to lean the right way when he bucks. A fresh Truck leaves less and less each time, down to 0.52
constexpr float BASE_LOST = 0.70f, BASE_LOST_TIRED = 0.28f;  // balance a missed buck costs, from a fresh Truck and from an empty one
constexpr float BASE_SAVED = 0.16f, BASE_SAVED_TIRED = 0.05f, BASE_ELBOW = 0.055f, BASE_CAUGHT = 0.07f;        // riding a buck out, throwing an elbow, throwing one while he bucks
constexpr float BASE_SITTING = 0.04f, BASE_RESTING = 0.26f;  // balance won back per second
constexpr float ELBOW_COST = 0.030f, ELBOW_PAIN = 0.090f, ELBOW_HEAD = 0.022f;
constexpr int ELBOW_AIM = 44;                         // frames between elbows for a clean one: posture up, pick the gap, drop it. Faster than that he covers up
constexpr int TAP_GRACE = 21, TAP_WAIT = 60;          // 0.35 s in which nothing you press counts, then a second to do nothing
constexpr int SLAPS[4] = {6, 20, 33, 47};             // frames of the tap loop on which his hand hits the gravel
constexpr float ROOM = CIRCLE - 0.10f;                // tied-up men are eased inward until their whole path fits inside this

// ---------------------------------------------------------------- the Read
constexpr float READ_DEPTH[4] = {1.0f, 0.5f, 0.25f, 0.15f};     // each one quieter than the last
constexpr float TELL_POWER[4] = {1.0f, 0.75f, 0.62f, 0.52f};
constexpr float READ_IN = 0.25f;                      // seconds for the crowd to drop away
constexpr float SLOWEST = 0.5f;                       // time at the bottom of the first Read
constexpr float HIT_STOP = 0.22f;                     // time for the few steps after a heavy blow

}  // namespace fight
