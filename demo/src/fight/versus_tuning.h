// Every number that decides how a Versus fight feels, in one place. What makes the fifteen fighters different is in versus_styles.cpp.
// Change one, build, run versus_fight_test (does it still keep its promises?) and versus_fight_balance (is it still fair?), and read a few fights with versus_fight_watch.
// Lengths are in frames (60 a second) unless it says seconds, distances in metres. Damage is a part of a full health bar, wind goes from 0 to 1.
#pragma once
#include "fight/versus.h"

namespace fight {

constexpr float DT = 1.0f / HZ;
constexpr int NEVER = 9999;
constexpr int EVERYTHING = 3;                         // knocked down this often and it is over
constexpr u32 SLIPS = KEY_SLIP | KEY_SLIP_LEFT | KEY_SLIP_RIGHT, BLOWS = KEY_LEFT | KEY_RIGHT | KEY_KICK, EVERY_KEY = ~0u;
inline vec3 rightOf(float yaw) { return {-cosf(yaw), 0, sinf(yaw)}; }           // what is on your right when you face that way

// ---------------------------------------------------------------- feet
constexpr float BODY = 0.28f, BODY_LEAST = 0.24f, BODY_MOST = 0.44f;          // half the width of an 84 kg man, and of the smallest and the biggest: two standing men never get nearer than the sum
constexpr float ELBOW_ROOM = 0.29f;                   // nearer than this, on top of that, hands and forearms push the other man off
constexpr float SPEED_IN = 1.70f, SPEED_BACK = 1.40f, SPEED_SIDE = 1.65f;     // metres per second
constexpr float SPEED_DIVE = 3.0f;                    // running in to shoot
constexpr float STEP_MOST = 0.085f;                   // metres per frame: the fastest a blow carries anybody
constexpr float THROWN_MOST = 5.4f;                   // metres per second: and the fastest anybody is knocked about
constexpr float SPEED_EASE = 19.0f;                   // speeds settle in about 0.12 s
constexpr int SHY = 6 * HZ; constexpr float HANDS = 0.70f;                     // whoever has tried nothing for this long is running away: the crowd reaches further in for him, up to this much
constexpr float GUARD_PACE = 0.55f;                   // hands up, feet slow
constexpr float LIMP = 0.45f;                         // how much of his speed a man loses with a leg that has had enough
constexpr float TURN = 7.5f, TURN_HEAVY = 5.0f;       // radians per second: a man of 70 kg, and one of 250 or more

// ---------------------------------------------------------------- blows
enum Where : u8 { AT_HEAD, AT_BODY, AT_LEG };
struct Strike {
  int hit, landed, missed;                            // frames to contact, then frames of recovery if it landed or was blocked, and if it hit nothing
  int next, nextMissed;                               // frames after contact from which another blow can follow
  float reach, at, step;                              // how far between the two standing points it still lands, the distance it is thrown to land at, and how far he may step in with it
  float damage, wind, leg;                            // what it takes out of the bar, out of the other man's wind, out of his legs
  float shake, cost, power;                           // to his balance; to the thrower's own wind; how loud it is (0..1)
  int stun; Hurt hurt; int side;                      // frames until he can do something again; how it looks; which side of him it lands on: +1 his right (a left hand), -1 his left
  Where where; bool heavy;
};
constexpr Strike STRIKE[MOVE_COUNT] = {
  {}, //  hit land miss  next miss  reach  at     step    dmg    wind   leg    shake  cost   power  stun hurt      side where    heavy
  /* jab */        { 8, 13, 15,   4, 10,  1.22f, 1.06f, 0.36f,  0.0138f,     0,     0,  0.05f, 0.019f, 0.30f,  11, HURT_LIGHT,  0, AT_HEAD, false},
  /* right */      {13, 20, 24,   5, 15,  1.22f, 1.06f, 0.38f,  0.0315f,     0,     0,  0.14f, 0.032f, 0.60f,  15, HURT_LIGHT, -1, AT_HEAD, false},
  {}, /* paw: only in the story */
  /* hook */       {15, 22, 28,   6, 18,  1.06f, 0.94f, 0.42f,  0.0450f,     0,     0,  0.20f, 0.036f, 0.68f,  19, HURT_HEAVY,  1, AT_HEAD, false},
  {}, /* the wide right: only in the story */
  /* overhand */   {21, 26, 38,  10, 28,  1.18f, 1.02f, 0.52f,  0.063f,     0,     0,  0.34f, 0.064f, 0.92f,  28, HURT_HEAVY, -1, AT_HEAD, true},
  /* uppercut */   {11, 24, 34,   8, 24,  1.00f, 0.86f, 0.42f,  0.0522f,     0,     0,  0.30f, 0.050f, 0.90f,  26, HURT_HEAVY,  0, AT_HEAD, true},
  /* body, left */ {13, 19, 24,   5, 15,  1.08f, 0.95f, 0.40f,  0.0290f, 0.050f,    0,  0.06f, 0.031f, 0.50f,  15, HURT_BODY,   1, AT_BODY, false},
  /* body, right */{15, 21, 26,   6, 17,  1.12f, 0.99f, 0.40f,  0.0320f, 0.055f,    0,  0.08f, 0.035f, 0.56f,  16, HURT_BODY,  -1, AT_BODY, false},
  /* low kick */   {15, 21, 32,   9, 22,  1.32f, 1.14f, 0.30f,  0.0216f,     0, 0.160f, 0.10f, 0.031f, 0.55f,  13, HURT_LEG,   -1, AT_LEG,  false},
  /* body kick */  {19, 25, 36,  11, 27,  1.36f, 1.20f, 0.32f,  0.0306f, 0.070f,    0,  0.16f, 0.052f, 0.76f,  20, HURT_BODY,  -1, AT_BODY, true},
  /* high kick */  {23, 28, 44,  13, 33,  1.38f, 1.22f, 0.34f,  0.063f,     0,     0,  0.45f, 0.074f, 1.00f,  30, HURT_HEAVY, -1, AT_HEAD, true},
  /* knee */       {F_KNEE_HIT, 20, 20, 20, 20, 1, 1, 0, 0.0243f, 0.050f,   0,  0.10f, 0.036f, 0.62f,   0, HURT_BODY,   0, AT_BODY, false},      // in the clinch: it always gets there
  /* signature */  {},                                                          // see Style::sig
};
constexpr int BUFFER = 10, BUFFER_BLOW = 24;          // a button pressed a little early waits this many frames for its turn; and longer while he is still busy with a blow of his own, so a quick one-two never loses the two
constexpr int FLOW = 2;                               // thrown right as the last one lands, a blow gets there this many frames sooner
constexpr int BLOCKED_LATER = 4, SAME_AGAIN = 5;      // after a blocked blow the next one waits a little; and so does the same blow twice
constexpr float SHORT_ARMS = 0.7f;                    // a man with short arms may step in further, by this much of what he lacks
constexpr float TAKES = 0.83f;                        // how much of a bar every blow, elbow, slam and signature takes: the one number for shorter or longer fights
constexpr float DESPERATE = 0.50f;                    // a man who is behind gives it everything he has: his blows hurt this much more for a whole bar between them. It keeps a fight open to the end
constexpr float COUNTER = 1.55f;                      // after making him miss
constexpr float CAUGHT = 1.20f, OVER_THE_TOP = 1.25f;  // catching him in the middle of a blow of his own, or slipping the wrong way; and in the head while he digs to the body, because then his hands are down there
constexpr float UNDER_HIM = 1.60f;                    // an uppercut or a kick to the body that meets a man coming in for the legs
constexpr float WHOLE_COMBO = 1.60f;                  // the last blow of a combination of which everything landed
constexpr float KNOWN = 0.55f, KNOWN_FADES = 0.72f, KNOWN_HURTS = 0.30f;       // the same combination again and again: that much less of the extra for every time he has seen it lately, and all of it hurts less; another one in between makes him forget
constexpr int COMBO_GAP = 44;                         // frames from one landing to the next before a combination is forgotten
constexpr float FADES[5] = {1, 0.88f, 0.76f, 0.64f, 0.52f}; constexpr int CATCHES_HIS_BREATH = 36;                      // each blow in a string hurts him less and holds him shorter: after the fourth he is out of it. The string ends when nothing has landed for this long
constexpr float SEEN_IT[2] = {0.20f, 0.15f}, SEEN_FADES = 0.80f; constexpr float SEEN_FREE = 0.9f, SEEN_FREE_JAB = 1.8f;             // the same blow again and again: he sees it coming, and it does less every time. A jab may be repeated once more than the rest
constexpr float READ = 0.9f;                          // and whoever is caught in the middle of a blow that everybody saw coming pays for it: this much more, at the worst

// ---------------------------------------------------------------- the guard
constexpr int GUARD_UP = 3;                           // frames until raised hands are where they should be
constexpr float ARMS_HEAD = 0.14f, ARMS_HEAD_HEAVY = 0.26f, ARMS_BODY = 0.50f, ARMS_SINK = 1.7f;                        // how much of a blow comes through; and that much more when he hasn't the wind to keep them up
constexpr float GUARD_COST = 0.022f, GUARD_HIT_COST[2] = {0.009f, 0.055f};                    // wind: per second after the first two; for a light and a heavy blow on the arms
constexpr int GUARD_TIRES = 120, GUARD_HEAVY = 210;   // frames with the hands up before it starts to cost, and until heavy blows push through
constexpr float PUSHED_THROUGH = 0.55f;
constexpr int GUARD_HIT = 21, GUARD_HIT_FREE = 8, GUARD_BLOWN = 36, GUARD_BLOWN_FREE = 22;

// ---------------------------------------------------------------- getting hit
constexpr int HURT_LENGTH[5] = {24, 48, 72, 36, 36};  // light, heavy, stagger, body, leg: as long as the clips
constexpr int STAGGER_FREE = 50;
constexpr int TRADE = 4, TRADE_GIANT = 6; constexpr float GIANT = 200;          // nothing but a heavy one stops a blow that is this near to landing: they trade, and both feel it. From so many kilos on, a little sooner
constexpr float HURT_PUSH[5] = {0.6f, 1.9f, 2.6f, 0.5f, 0.3f};
constexpr float KNOCK[5] = {0.06f, 0.24f, 0.40f, 0.12f, 0.05f}, KNOCK_BLOCK = 0.05f;          // metres
constexpr float KNOCK_FADES = 9.0f;                   // per second
constexpr float BALANCE_BACK = 0.30f;                 // per second
constexpr int SHOVED = 36, SHOVED_FREE = 16;
constexpr int SHOVED_ONCE = 3 * HZ / 2;                // the crowd gives him this long before it shoves again; and a man behind his hands it only holds up
constexpr int TAUNT = 132, TAUNT_FREE = 44;
constexpr float SORE = 0.30f, LEG_BACK = 0.012f;      // from here a leg makes him limp; and how much of it he walks off per second
constexpr float LAME = 0.18f;                         // and how much of his power goes with it: nobody hits hard off a leg he can't stand on

// ---------------------------------------------------------------- slipping
constexpr int SLIP = 26, SLIP_FROM = 3, SLIP_TO = 15; // length, and the frames in which a straight goes over him
constexpr int SHARP = 38;                             // after a clean slip his next blow is a counter for this long
constexpr int OPEN[2] = {8, 22};                      // and the man who missed is out of position: after a light blow, after a heavy one
constexpr int SLIP_STRIKE = 8;                        // the frame from which he can answer

// ---------------------------------------------------------------- taking him down
constexpr float SHOT_FROM = 1.52f;                    // from further out he runs in first
constexpr int DIVE = 18, DIVE_LEAST = 16, DIVE_MOST = 22;                       // frames he drops his hips before he goes: the other man's warning. Drawn with the first SHOT_ENTRY frames of the takedown
constexpr int SHOT_ENTRY = 8;                         // so the takedown itself starts here
constexpr int SPRAWL_LATEST = 13;                     // up to this frame of P_SHOT he can still be stuffed: until about then the two clips are the same
constexpr int DIVE_LONGEST = 52;                      // and as long as he can keep running
constexpr int SHOT_MISSED = 26;                       // there was nobody there any more: on his hands and knees for this long
constexpr int SPRAWL_HOLDS = 20;                      // a sprawl a little early is good for this long. Against a man who comes running from far away: until he is there
constexpr int GUARD_BLINDS = 5;                       // a man behind his own hands sees it coming this many frames later
constexpr float SHOT_COST = 0.12f, STUFFED_COST = 0.09f, SPRAWL_COST = 0.025f;
constexpr float SHOT_HURTS = 0.032f, SHOT_WINDS = 0.07f;                        // his back hitting the gravel

// ---------------------------------------------------------------- held on the feet: never longer than HOLD_MOST
constexpr int CHOKE_MOST = HOLD_MOST - F_STUFF - 4, CHOKE_LEAST = 24;
constexpr float PEEL_PRESS = 0.145f, PEEL_SLIPS = 0.10f, SQUEEZE_PRESS = 0.040f, SQUEEZE_COST = 0.006f;
constexpr int TUG = 14; constexpr float DEEP = 0.16f;  // hammering faster than this many frames a press gets nobody out any sooner: it is his grip, his wind and how deep the arm went in that decide it, give or take this much
constexpr float CHOKED_COST = 0.055f, CHOKED_HURTS = 0.018f, THROWN_OFF = 0.12f, THROWN_OFF_HURTS = 0.045f;                       // per second in there; and what it costs to be thrown out of it
constexpr float SLEEPS = 0.08f;                       // with less than this left, a man who can't get out goes to sleep
constexpr float GRAB_DIST = 0.95f;                    // locking up starts with this much between them
constexpr float CLINCH_FROM = 0.40f, FALLS_IN = 0.30f;                          // chest to chest: no more than this beyond both bodies; and who has no legs left to shoot with still gets there from this much further out,
constexpr float TIRED = 0.25f;                        // if the other man has less wind than this himself
constexpr float LEANING = 0.050f;                     // wind per second that both get back while they lean on each other
constexpr int CLINCH_MOST = HOLD_MOST - F_CLINCH_IN - 4, CLINCH_LEAST = 20;
constexpr float CLINCH_FADE = 0.10f, CLINCH_AWAY = 0.42f, CLINCH_PRESS = 0.20f, ON_ONE_LEG = 0.25f;                      // how fast it comes loose: by itself, moving off, per press of Circle; and with every knee, because he stands on one leg. That is the time to get out: fighting the hands counts double
constexpr int CLINCH_AGAIN = 150;                     // once they have come apart nobody locks up again for this long: until then Cross is a takedown from up close too. Otherwise two tired men do nothing else all night
constexpr int BROKE_FREE = 24, LEFT_STANDING = 14;    // who fought his way out of it gets the first blow: his next one is a counter for this long, and the other man is out of position for this long
constexpr int SHORT_WAIT = 17, SHORT_HIT = 7;         // frames between short punches in there, and until one lands
constexpr float SHORT_HURTS = 0.010f, SHORT_WINDS = 0.012f, SHORT_COST = 0.008f;
constexpr int LIFT = 24, LIFT_LEAST = 17, LIFT_MOST = 34;                       // he bends his knees to slam him: the other man's warning
constexpr float SLAM_HURTS = 0.058f, SLAM_COST = 0.12f, SLAM_WINDS = 0.10f;

// ---------------------------------------------------------------- on the ground
constexpr int GROUND_MOST = 10 * HZ, STALLING = 7 * HZ / 2, WORKING = 3 * HZ / 2;      // from landing until the lot has seen enough; sooner if the man on top throws no elbow for so long; and being on top counts for this long after each one
constexpr float ELBOW_HURTS = 0.0195f, ELBOW_COST = 0.022f, DEAR_LIFE = 0.28f;                  // the last: how little they do to a man with nothing left, who hangs on to whatever he can reach
constexpr int UP_AFTER = 20;                          // he climbs off this long after the button, unless he presses something else in between: so a stray press doesn't give a takedown away
constexpr int REST_LEAST = 36;                        // who lies down on him stays there for this long at least
constexpr int ELBOW_AIM = 44; constexpr float FLURRY = 0.55f, COVERED = 0.36f;                // a clean one takes this long to aim; as fast as he can does only this much; into the forearms only this much
constexpr float BASE_SITTING = 0.05f, BASE_RESTING = 0.28f, BASE_ELBOW = 0.050f, BASE_CAUGHT = 0.09f;
constexpr int BUCK_FIRST = 40, BUCK_AGAIN = 48, LEAN_WINDOW = 38;
constexpr float SAVED_LOSES = 0.26f, MISSED_LOSES = 0.72f, BUCK_PRESS = 0.035f, HEAVY = 0.55f;
constexpr float SQUIRM = 0.012f;                      // what any other button does for the man underneath: a little of the other one's balance
constexpr float BUCK_COST = 0.040f, COVER_COST = 0.02f, LAIN_ON_COST = 0.035f, UNDER_COST = 0.006f;
constexpr int TAP_FOR = 50;                           // he slaps the gravel three or four times, then the other man lets go
constexpr int SLAPS[4] = {6, 20, 33, 47};
constexpr float ROOM = CIRCLE - 0.10f;                // tied-up men are eased inward until their whole path fits inside this

// ---------------------------------------------------------------- knocked down
constexpr float COMES_BACK[2] = {0.45f, 0.30f};       // what he gets up with, the first and the second time
constexpr float UP_PRESS[2] = {0.100f, 0.070f}, UP_SLIPS[2] = {0.05f, 0.08f};                 // each press of anything; and what he slides back per second
constexpr float RATTLED = 0.38f, RATTLES[2] = {0.06f, 0.20f};                                 // how much less a press does when he went down from a very big one; and how much of a bar is an ordinary blow, and how much a very big one
constexpr int MASH_FROM = 24, COUNT_FROM = 48, COUNT_EVERY = 36;
constexpr float ROOM_TO_GET_UP = 2.5f;                // how far back the other man walks
constexpr float EMPTY = 0.02f;                        // nobody stands there with an empty bar: with less than this left, the next clean one of any kind is the last
constexpr float ON_THE_EDGE = 0.30f, IN_TROUBLE = 0.55f;      // with less than this left, a big one puts him down before the bar is empty; and with less than that, if it was a counter and he was already off balance
constexpr int SWEPT = FALL + 14;                      // swept off his feet, not beaten: he is up again after this
constexpr int KO_DOWN = 150, WINS_AFTER = 70;

// ---------------------------------------------------------------- wind
constexpr float BREATHE_STILL = 0.088f, BREATHE_MOVING = 0.060f, BREATHE_GUARDED[2] = {0.050f, 0.015f}, BREATHE_ON_TOP = 0.012f, BREATHE_RESTING = 0.060f;      // per second. Behind his hands: for the first two seconds, and from then on
constexpr float ARMS_GO = 0.30f;                      // below this his arms get heavy: up to WEARY frames slower to start and to come back
constexpr int WEARY[2] = {5, 13}; constexpr float LOADED = 1.7f, WEAK = 0.52f;        // and heavy blows that much slower again; and how hard he still hits with nothing left
constexpr float SPENT = 0.10f;                        // with less than this nobody takes anybody down
constexpr float DEBT = 0.22f, DEBT_WEAK = 0.15f, DEBT_SLOW = 0.6f;                             // who goes on swinging with nothing left runs up a debt, up to this much: that much weaker again, and slower again by this much of WEARY. He has to breathe it back before he has any wind at all
constexpr float SLIP_COST = 0.028f;                   // and a clean one gives it back: he hardly had to move
constexpr float BREAK_HEALTH = 0.11f, BREAK_WIND = 0.50f, BREAK_LEG = 0.40f;                  // what a minute between rounds gives back. Health: this much for a man who is fine, up to twice as much for one who isn't

// ---------------------------------------------------------------- the signature move
constexpr float HEAT_LAND = 0.80f, HEAT_TAKE = 0.62f, HEAT_SLIP = 0.045f, HEAT_COMBO = 0.06f, HEAT_TAUNT = 0.05f;      // per bar of damage dealt and taken; for a clean slip; for a whole combination
constexpr int VANISHES = 10;                          // the frame of LIGHTS OUT from which nobody can see him
constexpr int GRAB_MISSED = 40;                       // frames of recovery for a signature that grabs and gets nothing
constexpr float FOLLOWS = 0.30f;                      // metres he may still come after him with each further blow of it
constexpr float LEAPS = 1.5f;                         // who travels further than this has left the ground: he can't change direction any more, so step aside
constexpr float WAVE_FADES = 0.55f;                   // what is left of a blow through the ground at the end of its reach
constexpr int BUMPED = 60;                            // a throw that puts him on the ground sooner than this is no throw but a bump: nobody lifts him, and there is no time to turn with him first
constexpr float THROWN_AWAY = 2.20f, HAY_BALE = 0.60f;                          // where the two that grab leave the other man, along +Z of the anchor
constexpr float LIES = 0.60f, SWINGS = 2.2f, CLEAR = 0.30f;                     // how much further his feet reach when he lies there; how fast the thrower turns with him, radians per second, so that he doesn't come down among the front row; and how much room he leaves them

// ---------------------------------------------------------------- the moment of impact, in seconds both men hang still
constexpr float FREEZE_LIGHT = 0.060f, FREEZE_SOLID = 0.075f, FREEZE_HEAVY = 0.090f, FREEZE_DOWN = 0.140f, FREEZE_BLOCK = 0.040f, FREEZE_BLOCK_BIG = 0.065f, FREEZE_LAND = 0.090f;
constexpr float FREEZE_ELBOW[2] = {0.060f, 0.085f};

// ---------------------------------------------------------------- who won the round: damage first, then control, then activity
constexpr float SCORE_DOWN = 0.20f, SCORE_CONTROL = 0.005f, SCORE_TAKEDOWN = 0.015f, SCORE_LANDED = 0.0016f, SCORE_EVEN = 0.018f;

}  // namespace fight
