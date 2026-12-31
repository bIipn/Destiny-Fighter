// Every number that decides how the fight feels, in one place.
// Change one, build, run fight_test (are the targets still met?) and read a few fights with fight_watch.
// Lengths are in frames (60 a second) unless it says seconds, distances in metres, damage and stamina from 0 to 1.
#pragma once
#include "fight/fight.h"

namespace fight {

constexpr float DT = 1.0f / HZ;
constexpr int NEVER = 9999;

// ---------------------------------------------------------------- feet
constexpr float ELBOW_ROOM = 0.95f;                   // nearer than this, hands and forearms push the other man off
constexpr float CLOSEST = 0.28f + 0.38f;              // Boone's and Truck's bodies: two standing men never get nearer than this
constexpr float SPEED_IN = 1.6f, SPEED_BACK = 1.4f, SPEED_SIDE = 1.7f;        // Boone, metres per second
constexpr float SPEED_LUNGE = 3.0f;                   // the run-in when he shoots from too far out
constexpr float SPEED_STALK = 0.95f, SPEED_CHARGE = 2.1f;                     // Truck
constexpr float SPEED_EASE = 19.0f;                   // speeds settle in about 0.12 s
constexpr float GUARD_PACE = 0.55f;                   // hands up, feet slow
constexpr float TURN_BOONE = 7.0f, TURN_TRUCK = 1.45f, TURN_CHASE = 2.4f, TURN_LOADING = 0.7f;      // radians per second: Truck can't follow a man who circles close

// ---------------------------------------------------------------- blows
struct Blow {
  int hit, afterHit, afterMiss;          // frames to contact, then frames of recovery if it landed or missed
  float reach, step;                     // how far between the two standing points it still lands, and how far he may step in with it
  float damage, shake, cost, power;      // to the head, to balance, to the thrower's stamina; how loud it is (0..1)
};
constexpr Blow BLOW[MOVE_COUNT] = {
  {},
  { 8, 14, 14,   1.17f, 0.35f,   0.005f, 0.05f, 0.017f, 0.30f},      // jab
  {14, 22, 22,   1.17f, 0.35f,   0.020f, 0.16f, 0.042f, 0.60f},      // right hand
  {14, 22, 28,   1.28f, 0.30f,   0.018f, 0.10f, 0.007f, 0.32f},      // Truck's pawing left
  {20, 30, 37,   1.14f, 0.35f,   0.080f, 0.30f, 0.016f, 0.65f},      // Truck's left hook
  {39, 34, 52,   1.30f, 0.45f,   0.260f, 0.60f, 0.030f, 1.00f},      // the wide right
};
constexpr float STRAIGHT_AT = 1.05f;                  // the distance Boone's straight punches are thrown to land at
constexpr float COUNTER = 2.0f;                       // a right hand thrown while Truck is open counts double
constexpr float PICKS_OFF = 0.55f;                    // how many straight punches a fresh Truck takes on his arms when Boone stands right in front of him
constexpr float IRON_CHIN = 0.75f;                    // the worse he looks the less a plain punch adds: only counters and elbows finish him
constexpr int BUFFER = 9;                             // a button pressed a little early waits this many frames for its turn

// ---------------------------------------------------------------- getting hit
constexpr int HURT_LENGTH[4] = {24, 48, 72, 36};      // light, heavy, stagger, body: as long as the clips
constexpr int HURT_FREE[4] = {12, 32, 52, 22};        // from this frame Boone can act again
constexpr float HURT_PUSH[4] = {0.6f, 2.1f, 2.6f, 0.5f};
constexpr int GUARD_HIT = 21, GUARD_HIT_FREE = 8, GUARD_BLOWN = 36, GUARD_BLOWN_FREE = 22;
constexpr int SHOVED = 36, SHOVED_FREE = 16;
constexpr int TAUNT = 84, WINDED = 120, KO_DOWN = 150;
constexpr float MEANER[3] = {0.78f, 0.84f, 1.32f};    // how hard he means it, by round
constexpr float HANGING_ON = 0.72f;                   // the closer Boone is to going out, the less of a blow gets through: down to this much of it

// ---------------------------------------------------------------- slipping and shooting
constexpr int SLIP = 26, SLIP_FROM = 3, SLIP_TO = 15; // length, and the frames in which a punch goes over him
constexpr int SLIP_HOLD = 24;                         // pressed up to this many frames before a paw or a hook, he stays down until it has gone by
constexpr int SLIP_LATE = 16;                         // under the wide right he always waits it out, but leave it this late and Truck falls further out of position
constexpr int OPEN = 36, OPEN_LATE = 46;              // after a clean slip Truck is open for this long: shoot, or make the right hand count double
constexpr int OPEN_WIDE = 26;                         // he only stepped out of the way instead of going under it
constexpr int A_BEAT_LONGER = 10;                     // "make him miss, then shoot": what Lonnie's advice adds to the wind-up and to the opening
constexpr float SHOT_FROM = 1.52f;                    // from further out Boone runs in first
constexpr int LUNGE = 50;                             // long enough to get there from anywhere in the circle where a man would try it

// ---------------------------------------------------------------- breath
constexpr float BREATHE_STILL = 0.060f, BREATHE_MOVING = 0.030f, BREATHE_GUARDED = 0.012f;    // what Boone wins back per second on his feet
constexpr float BREATHE_ON_TOP = 0.012f, BREATHE_RESTING = 0.075f;                            // and on top of him
constexpr float ARMS_GO = 0.28f;                      // below this Boone's arms get heavy: up to WEARY frames slower to start and to come back
constexpr int WEARY[2] = {5, 13};
constexpr float SLIP_COST = 0.034f, SHOT_COST = 0.13f, ELBOW_COST = 0.030f;
constexpr float STALK_COST = 0.0035f;                 // what walking a man down takes out of Truck, per second
constexpr float DOWN_COST = 0.05f, BUCK_COST = 0.012f, ELBOWED_COST = 0.003f;                 // being taken down, each buck, each elbow
constexpr float UNDER_COST = 0.004f, UNDER_REST_COST = 0.012f;                                // lying under Boone, per second: more when Boone lies heavy
constexpr float GASSED = 0.12f;                       // with less than this Truck can't sprawl any more, as long as Boone still has legs to drive with
constexpr float SPENT = 0.06f, FRESH = 0.40f;         // on the ground he is as good as empty below the first and at his best above the second
constexpr float LEGS[3] = {0.76f, 0.80f, 0.05f}, LEGS_TIRED = 0.60f;                          // but his legs always have this much left in them, by round: less after a double shift
constexpr float BREAK_BOONE = 0.44f, BREAK_TRUCK = 0.35f, BREAK_HEAD = 0.28f;                 // what a minute on the tailgate gives back
constexpr float FIT_TO_GO = 0.65f;                    // nobody is sent out for a round in worse shape than this: one more big one and he is still standing
constexpr float FULLEST[3] = {1.0f, 0.80f, 0.60f};    // the best Truck can start each round
constexpr float TIRED_START = 0.62f, TIRED_DRAIN = 1.30f;                                      // the assist after three losses: he pulled a double

// ---------------------------------------------------------------- Truck's mind
constexpr float DUE[3][2] = {{12.5f, 16.0f}, {9.0f, 12.5f}, {4.5f, 8.5f}};    // seconds on his feet from one big right hand to the next, by round
constexpr float DUE_AFTER = 8.0f;                     // when they get up again he needs at least this long
constexpr float DUE_BELL = 4.5f;                      // and never in the first seconds of a round: give a man time to find his hands
constexpr float DUE_ANGRY = 0.4f, DUE_GUARD = 0.5f;   // stung, or looking at a man who only covers up, he gets there sooner
constexpr float HOOKS[3] = {0, 0.30f, 0.34f};         // how often the smaller punch is the hook
constexpr float WAIT[3][2] = {{1.0f, 2.0f}, {0.85f, 1.7f}, {0.55f, 1.4f}};    // seconds between the smaller ones
constexpr float RANGE[MOVE_COUNT] = {1.30f, 0, 0, 1.44f, 1.32f, 1.48f};       // how close he likes to be before he throws each one
constexpr int LULL = 240;                             // frames of nothing before he loses patience
constexpr int WINDUP[3] = {40, 38, 36};               // from the crunch to the big one landing: he hurries as the night goes on
constexpr int GREEDY = 6;                             // but once two in a row have landed he takes his time over the next, and everybody hears it

// ---------------------------------------------------------------- held on the feet
// Held by the neck for three seconds at the very most. About five presses a second gets him out by himself before that.
constexpr int CHOKE_MOST = HOLD_MOST - F_STUFF - 4, CHOKE_LEAST = 24;
constexpr float PEEL_PRESS = 0.102f;                  // what one press of X is worth, out of 1
constexpr float PEEL_SLIPS[3] = {0.10f, 0.14f, 0.18f};       // what he wins back per second, by round
constexpr float THROWN_OFF = 0.16f;                   // the wind it costs Boone to wait until Truck throws him off
constexpr float THROWN_OFF_HURTS[3] = {0.05f, 0.08f, 0.11f}; // and what the arm across his face on the way out does, by round
constexpr float SQUEEZING_COST = 0.006f, SQUEEZED_COST = 0.050f;                              // the hold, per second: what it takes out of Truck, and out of Boone
constexpr int CLINCH_MOST = HOLD_MOST - F_CLINCH_IN - 4, CLINCH_LEAST = 24;                  // chest to chest he pushes off after three seconds too
constexpr float CLINCH_FADE = 0.10f, CLINCH_AWAY = 0.45f, CLINCH_PRESS = 0.11f;       // how fast it comes loose: by itself, moving off, per press

// ---------------------------------------------------------------- on top
constexpr float BUCK_FRESH[2] = {70, 115}, BUCK_SPENT[2] = {120, 180};      // from settling back to the next buck
constexpr int LEAN_WINDOW = 39, LEAN_LEAST = 34, LEAN_MOST = 45;            // 0.65 s to lean the right way: a little less each time under a fresh Truck, more under a spent one
constexpr float LOST_FRESH = 0.80f, LOST_SPENT = 0.44f;                     // balance a missed buck costs, from a fresh Truck and from an empty one
constexpr float SAVED_FRESH = 0.23f, SAVED_SPENT = 0.05f;                   // and riding one out
constexpr float HEAVY = 0.5f;                         // lying on him when he bucks, a miss costs only this much of it
constexpr float BASE_ELBOW = 0.055f, BASE_CAUGHT = 0.07f;                   // throwing an elbow; throwing one while he bucks
constexpr float BASE_SITTING = 0.04f, BASE_RESTING = 0.26f;                 // balance won back per second
constexpr int REST_FOR = 36;                          // who lies down on him stays there for this long at least
constexpr float ELBOW_PAIN = 0.10f, ELBOW_HEAD = 0.016f;                    // a clean one
constexpr int ELBOW_AIM = 44;                         // frames between elbows for a clean one: posture up, pick the gap, drop it. Faster than that he covers up
constexpr float FLURRY = 0.58f;                       // and one thrown as fast as he can does only this much of it
constexpr float AFTER_SAVE = 1.25f;                   // the first elbow after riding a buck out
constexpr float QUITS = 1.15f, QUITS_HURT = 0.20f, QUITS_SPENT = 0.15f;     // he taps when the pain adds up to this: less once he is badly hurt, or empty
constexpr float PAIN_KEPT = 0.30f;                    // what he still feels after throwing Boone off
constexpr int TAP_GRACE = 21, TAP_WAIT = 60;          // 0.35 s in which nothing you press counts, then a second to do nothing
constexpr int SLAPS[4] = {6, 20, 33, 47};             // frames of the tap loop on which his hand hits the gravel
constexpr float ROOM = CIRCLE - 0.10f;                // tied-up men are eased inward until their whole path fits inside this

// ---------------------------------------------------------------- the Read
constexpr float READ_DEPTH[4] = {1.0f, 0.5f, 0.25f, 0.15f};                 // each one quieter than the last
constexpr float TELL_POWER[4] = {1.0f, 0.75f, 0.62f, 0.52f};
constexpr float READ_IN = 0.25f;                      // seconds for the crowd to drop away
constexpr float SLOWEST = 0.5f;                       // time at the bottom of the first Read

// ---------------------------------------------------------------- the moment of impact
// Both men hang still for this long when a blow lands, in seconds: long enough to feel it, too short to wait for.
constexpr float FREEZE_JAB = 0.060f, FREEZE_RIGHT = 0.075f, FREEZE_HEAVY = 0.090f, FREEZE_KO = 0.150f;
constexpr float FREEZE_ELBOW[2] = {0.060f, 0.090f};   // a glancing one, a clean one
constexpr float FREEZE_BLOCK = 0.040f, FREEZE_BLOCK_BIG = 0.070f, FREEZE_LAND = 0.090f;       // on the forearms; the big right on the forearms; his back hitting the gravel
// And every blow moves the man it lands on, even one who walks straight through it: metres.
constexpr float KNOCK_JAB = 0.06f, KNOCK_RIGHT = 0.15f, KNOCK_COUNTER = 0.30f, KNOCK_STAGGER = 0.40f, KNOCK_BLOCK = 0.03f;
constexpr float KNOCK_FADES = 9.0f;                   // per second: most of it is over in a quarter of a second
constexpr int TRUCK_HURT[4] = {18, 48, 72, 36};       // how long he is out of it: light, heavy, stagger, body
constexpr int ROCKED = 30, ROCKED_AGAIN = 60;         // a clean right hand stops him for half a second, but then he has his chin down for a second

}  // namespace fight
