// Versus: who the fourteen are, in numbers. 1 is the middle; most differences are between 5 and 15 percent, which is plenty.
// Names, looks and voices are in src/game/roster.h, what they are like in VERSUS.md. `trim` and the table EDGE belong to versus_fight_balance: change them there, not by hand.
//
// The signature moves, for whoever draws them (60 frames a second, frame 0 is the one after the button):
//   `hit` are the frames on which it lands, `length` is all of it, `travel` how far he comes in with it, from a third of the way to the first hit until he lands.
//   The clip is <id>/sig, played one to one, never stretched. If it misses, the same clip plays to its end.
//   The two that take hold of him (grabs): <id>/sig is the reaching, hit[0] + 40 frames (64 for everett, 66 for thicket), and hit[0] is the frame he gets hold; if there is nobody there, it plays to its end.
//   If there is, <id>/sig_b and <id>/sig_t take over: `length` frames, and hit[1] is the frame the other man meets the ground. They start with the two of them 0.95 m apart (like pair/clinch_in).
//     everett ends on top of him, in pair/mount_loop with the anchor 0.60 m further on (like pair/slam). thicket is left standing where he was, and the other man lies on his back 2.20 m away from him.
//   boone's takes him down with pair/shot from frame 8 on, and nobody stuffs it: boone/sig is only the way in, 22 frames, and what happens when nobody is there, 62 frames in all.
//   billy goes under everything straight on his way in. marfa can't be seen from frame 10 until the hit.
#include "fight/versus_tuning.h"

namespace fight {

constexpr Move J = MV_JAB, R = MV_RIGHT, H = MV_HOOK, O = MV_OVERHAND, U = MV_UPPER, BL = MV_BODY_L, BR = MV_BODY_R, LK = MV_LOW_KICK, BK = MV_BODY_KICK, HK = MV_HIGH_KICK;

// likes: {legs*, jab, right, -, hook, -, overhand, uppercut, body left, body right, low kick, body kick, high kick, knee**, signature}      * going for a takedown   ** and the clinch
extern const Style kStyles[] = {
  {.id = "everett", .height = 1.73f, .weight = 84, .reach = -0.070f, .speed = 0.980f, .pace = 0.97f, .power = 1.040f, .kick = 0.980f, .chin = 1.104f, .gas = 0.991f, .shoot = 1.18f, .sprawl = 1.12f, .ground = 1.170f, .escape = 1.000f, .trim = 0.978f,
   .combo = {{"GATE LATCH", {J, R, H}, 3}, {"BARN DOOR", {H, BR, H}, 3}, {"DAY'S WORK", {J, BL, H, R}, 4}},
   .sig = {.name = "HAY BALE", .hit = {24, 64}, .hits = 1, .length = 116, .reach = 1.12f, .travel = 0.85f, .damage = 0.189f, .grabs = true, .wide = true},
   .likes = {1.35f, 1.0f, 0.8f, 0, 1.3f, 0, 0.7f, 0.6f, 0.9f, 0.7f, 0.5f, 0.2f, 0.1f, 0.8f, 1}},

  {.id = "nathan", .height = 1.80f, .weight = 73, .reach = 0.055f, .speed = 0.984f, .pace = 0.98f, .power = 0.910f, .kick = 0.960f, .chin = 0.910f, .gas = 1.052f, .shoot = 0.90f, .sprawl = 1.00f, .ground = 0.937f, .escape = 1.033f, .trim = 1.002f,
   .combo = {{"LONG ROAD", {J, J, R}, 3}, {"LAST ROUND", {J, R, O}, 3}, {"SIDE STREET", {LK, J, R}, 3}},
   .sig = {.name = "LAST CALL", .hit = {36}, .hits = 1, .length = 84, .reach = 1.50f, .travel = 0.80f, .damage = 0.150f, .sting = STING_DOWN},
   .likes = {0.3f, 1.7f, 1.2f, 0, 0.5f, 0, 1.2f, 0.5f, 0.3f, 0.4f, 0.9f, 0.4f, 0.3f, 1.5f, 1}},

  {.id = "jonathan", .height = 1.73f, .weight = 70, .reach = -0.030f, .speed = 1.015f, .pace = 1.03f, .power = 1.150f, .kick = 0.820f, .chin = 0.987f, .gas = 0.983f, .shoot = 0.86f, .sprawl = 1.00f, .ground = 0.970f, .escape = 0.950f, .trim = 1.012f,
   .combo = {{"UNO DOS", {J, R, H}, 3}, {"AL CUERPO", {J, BL, H}, 3}, {"LA ESCALERA", {BL, BR, H, R}, 4}, {"SIN PRISA", {J, R, BL, H, O}, 5}},
   .sig = {.name = "LA CUENTA", .hit = {24, 40}, .hits = 2, .length = 74, .reach = 1.14f, .travel = 0.60f, .damage = 0.217f, .sting = STING_BODY, .wide = true},
   .likes = {0.1f, 1.7f, 1.2f, 0, 1.4f, 0, 0.5f, 0.8f, 1.2f, 0.9f, 0.2f, 0.1f, 0.05f, 0.4f, 1}},

  {.id = "billy", .height = 1.57f, .weight = 57, .reach = -0.070f, .speed = 1.090f, .pace = 1.11f, .power = 1.040f, .kick = 0.890f, .chin = 0.899f, .gas = 1.089f, .shoot = 0.92f, .sprawl = 0.99f, .ground = 0.970f, .escape = 1.030f, .trim = 1.000f,
   .combo = {{"QUICK HANDS", {J, J, R, H}, 4}, {"FROM BELOW", {U, H, R}, 3}, {"ALL FOUR", {J, R, BL, R}, 4}},
   .sig = {.name = "NOW YOU DON'T", .hit = {24, 33, 45}, .hits = 3, .length = 76, .reach = 1.10f, .travel = 0.85f, .damage = 0.240f, .sting = STING_PUSH, .wide = true, .under = true},
   .likes = {0.2f, 1.4f, 1.3f, 0, 1.0f, 0, 0.4f, 1.8f, 0.8f, 0.6f, 0.6f, 0.2f, 0.2f, 0.2f, 1}},

  {.id = "boone", .height = 1.83f, .weight = 84, .reach = -0.020f, .speed = 1.035f, .pace = 1.02f, .power = 0.850f, .kick = 1.010f, .chin = 1.021f, .gas = 1.003f, .shoot = 1.08f, .sprawl = 1.05f, .ground = 1.066f, .escape = 0.980f, .trim = 0.996f,
   .combo = {{"COUNTY LINE", {J, R, H}, 3}, {"HIGH LOW", {J, BR, R}, 3}, {"KEEP HIM HONEST", {J, J, LK}, 3}},
   .sig = {.name = "THE DOUBLE", .hit = {22}, .hits = 1, .length = 62, .reach = 1.80f, .travel = 1.00f, .damage = 0.180f, .sting = STING_SHOT},
   .likes = {1.1f, 1.8f, 1.1f, 0, 0.6f, 0, 0.4f, 0.5f, 0.4f, 0.6f, 0.6f, 0.2f, 0.1f, 0.3f, 1}},

  {.id = "truck", .height = 1.98f, .weight = 127, .reach = 0.110f, .speed = 0.894f, .pace = 0.95f, .power = 1.170f, .kick = 0.890f, .chin = 1.120f, .gas = 1.011f, .shoot = 0.90f, .sprawl = 1.04f, .ground = 1.019f, .escape = 0.976f, .trim = 1.026f,
   .combo = {{"JUMP START", {J, H, O}, 3}, {"TOW STRAP", {H, R, H}, 3}, {"PAID IN FULL", {BR, H, O}, 3}},
   .sig = {.name = "THE MAILBOX", .hit = {39}, .hits = 1, .length = 91, .reach = 1.50f, .travel = 0.50f, .damage = 0.170f, .sting = STING_DOWN},
   .likes = {0.2f, 1.0f, 1.1f, 0, 1.2f, 0, 1.4f, 0.4f, 0.4f, 0.6f, 0.3f, 0.1f, 0.05f, 0.7f, 1}},

  {.id = "tizon", .height = 2.10f, .weight = 320, .reach = 0.100f, .speed = 0.885f, .pace = 0.94f, .power = 1.320f, .kick = 0.990f, .chin = 1.249f, .gas = 0.968f, .shoot = 0.95f, .sprawl = 1.02f, .ground = 1.097f, .escape = 0.900f, .trim = 0.998f,
   .combo = {{"FLARE STACK", {H, O}, 2}, {"SLAG", {BR, H, O}, 3}, {"ANVIL", {J, H, R}, 3}},
   .sig = {.name = "PIT FIRE", .hit = {40}, .hits = 1, .length = 96, .reach = 2.50f, .travel = 0, .damage = 0.128f, .sting = STING_PUSH, .throughGuard = true, .wide = true},
   .likes = {0.4f, 0.6f, 0.8f, 0, 1.4f, 0, 1.5f, 0.5f, 0.6f, 1.0f, 0.6f, 0.3f, 0.05f, 0.9f, 1}},

  {.id = "thicket", .height = 2.08f, .weight = 270, .reach = 0.110f, .speed = 0.955f, .pace = 0.95f, .power = 1.200f, .kick = 1.010f, .chin = 1.085f, .gas = 0.964f, .shoot = 1.10f, .sprawl = 1.04f, .ground = 1.110f, .escape = 0.930f, .trim = 0.997f,
   .combo = {{"DEADFALL", {BL, BR, O}, 3}, {"UNDERGROWTH", {LK, H, R}, 3}, {"BIG BRANCH", {J, O}, 2}},
   .sig = {.name = "TIMBER", .hit = {26, 88}, .hits = 1, .length = 132, .reach = 1.25f, .travel = 0.80f, .damage = 0.208f, .sting = STING_PUSH, .grabs = true, .wide = true},
   .likes = {1.1f, 0.8f, 0.9f, 0, 1.1f, 0, 1.0f, 0.5f, 0.8f, 0.9f, 0.6f, 0.2f, 0.05f, 1.4f, 1}},

  {.id = "chupa", .height = 1.68f, .weight = 55, .reach = -0.060f, .speed = 1.140f, .pace = 1.10f, .power = 0.860f, .kick = 1.080f, .chin = 0.861f, .gas = 1.109f, .shoot = 1.00f, .sprawl = 1.03f, .ground = 1.010f, .escape = 1.150f, .trim = 0.988f,
   .combo = {{"GOAT PEN", {LK, J, H}, 3}, {"NIGHT SHIFT", {J, H, HK}, 3}, {"SCRATCH", {J, J, H, R}, 4}},
   .sig = {.name = "NIGHT POUNCE", .hit = {34}, .hits = 1, .length = 78, .reach = 1.05f, .travel = 2.10f, .damage = 0.151f, .sting = STING_DOWN},
   .likes = {0.8f, 1.1f, 0.9f, 0, 1.2f, 0, 0.8f, 0.9f, 0.6f, 0.5f, 1.3f, 0.9f, 0.5f, 0.3f, 1}},

  {.id = "sabine", .height = 1.95f, .weight = 220, .reach = 0.050f, .speed = 0.965f, .pace = 0.94f, .power = 1.220f, .kick = 1.031f, .chin = 1.215f, .gas = 0.940f, .shoot = 1.12f, .sprawl = 1.06f, .ground = 1.190f, .escape = 0.950f, .trim = 0.993f,
   .combo = {{"SLACK WATER", {LK, BR, H}, 3}, {"SNAG", {J, H, R}, 3}, {"UNDERTOW", {H, LK}, 2}},
   .sig = {.name = "TAIL SWEEP", .hit = {38}, .hits = 1, .length = 84, .reach = 1.80f, .travel = 0.30f, .damage = 0.107f, .sting = STING_LEGS, .throughGuard = true, .wide = true},
   .likes = {1.4f, 0.8f, 0.8f, 0, 1.2f, 0, 0.8f, 0.5f, 0.6f, 0.8f, 0.9f, 0.3f, 0.05f, 0.8f, 1}},

  {.id = "lechuza", .height = 1.75f, .weight = 64, .reach = 0.0f, .speed = 1.026f, .pace = 1.09f, .power = 0.810f, .kick = 1.090f, .chin = 1.047f, .gas = 1.019f, .shoot = 0.90f, .sprawl = 1.03f, .ground = 0.910f, .escape = 1.130f, .trim = 1.027f,
   .combo = {{"THREE KNOCKS", {J, J, HK}, 3}, {"TALONS", {LK, BK, HK}, 3}, {"WINGBEAT", {J, R, LK}, 3}},
   .sig = {.name = "NO MOON", .hit = {34, 40}, .hits = 2, .length = 84, .reach = 1.10f, .travel = 2.20f, .damage = 0.270f, .sting = STING_PUSH},
   .likes = {0.3f, 1.4f, 0.9f, 0, 0.8f, 0, 0.5f, 0.8f, 0.3f, 0.3f, 1.2f, 1.0f, 0.6f, 0.2f, 1}},

  {.id = "jack", .height = 1.80f, .weight = 86, .reach = 0.0f, .speed = 1.055f, .pace = 1.08f, .power = 0.880f, .kick = 1.170f, .chin = 1.011f, .gas = 1.028f, .shoot = 0.88f, .sprawl = 1.00f, .ground = 0.900f, .escape = 1.100f, .trim = 0.992f,
   .combo = {{"FENCE LINE", {LK, LK, HK}, 3}, {"HIGH PLAINS", {J, R, HK}, 3}, {"DRY CREEK", {LK, R, BK}, 3}},
   .sig = {.name = "BOTH BARRELS", .hit = {28}, .hits = 1, .length = 80, .reach = 1.60f, .travel = 0.55f, .damage = 0.148f, .sting = STING_PUSH, .wide = true},
   .likes = {0.2f, 1.0f, 0.8f, 0, 0.5f, 0, 0.4f, 0.4f, 0.3f, 0.3f, 1.8f, 1.6f, 0.8f, 0.8f, 1}},

  {.id = "pumpjack", .height = 2.10f, .weight = 860, .reach = 0.120f, .speed = 0.900f, .pace = 0.92f, .power = 1.320f, .kick = 0.860f, .chin = 1.300f, .gas = 0.901f, .shoot = 0.85f, .sprawl = 1.06f, .ground = 0.996f, .escape = 0.970f, .trim = 0.999f,
   .combo = {{"SHIFT CHANGE", {J, R, O}, 3}, {"DOWNHOLE", {BL, BR, BL}, 3}, {"DOUBLE TIME", {R, H, R}, 3}},
   .sig = {.name = "FULL STROKE", .hit = {46}, .hits = 1, .length = 104, .reach = 1.60f, .travel = 0.50f, .damage = 0.189f, .sting = STING_PUSH, .throughGuard = true},
   .likes = {0.1f, 1.1f, 1.4f, 0, 0.9f, 0, 1.1f, 0.4f, 1.0f, 1.2f, 0.2f, 0.1f, 0.02f, 0.7f, 1}},

  {.id = "marfa", .height = 1.85f, .weight = 62, .reach = 0.030f, .speed = 0.991f, .pace = 1.04f, .power = 0.910f, .kick = 0.960f, .chin = 0.910f, .gas = 1.096f, .shoot = 0.92f, .sprawl = 1.07f, .ground = 0.937f, .escape = 1.190f, .trim = 0.994f,
   .combo = {{"LOW LIGHTS", {LK, J, R}, 3}, {"STATIC", {J, H, HK}, 3}, {"MIRAGE", {J, LK, H, R}, 4}},
   .sig = {.name = "LIGHTS OUT", .hit = {46}, .hits = 1, .length = 86, .reach = 1.20f, .travel = 0, .damage = 0.153f, .sting = STING_PUSH, .vanish = true},
   .likes = {0.3f, 1.3f, 1.0f, 0, 0.8f, 0, 0.5f, 1.2f, 0.4f, 0.4f, 1.1f, 0.9f, 0.45f, 0.3f, 1}},
};
extern const int kNumStyles = int(sizeof kStyles / sizeof *kStyles);

// Some styles are awkward for others. This takes the worst off it, so that every fight between two of them is worth playing: how much more, in thousandths,
// of the blows of the one in front arrives in the bar of the one who stands in that place of the row, in the order of kStyles (and as much less the other way round).
static constexpr short EDGE[][14] = {
  /* everett  */ {  0,   3,   8, -19, -23,  12,  13,  -3, -16,  18, -14,  16,  24,  -2},
  /* nathan   */ { -3,   0, -28, -21,   0, -25,  -3,  24,  13, -22, -11, -25,  15, -22},
  /* jonathan */ { -8,  28,   0,  -8,   8, -27,   5,   2,  -5,  -9,  31,  15, -21,  12},
  /* billy    */ { 19,  21,   8,   0,  -4,  17,  29,  13, -39,  18, -23,  11,  13, -15},
  /* boone    */ { 23,  -0,  -8,   4,   0,  12,  21,   8,  -1,   4, -29, -22,   3, -15},
  /* truck    */ {-12,  25,  27, -17, -12,   0, -10, -31,  26, -24,   5,  16,   4,   4},
  /* tizon    */ {-13,   3,  -5, -29, -21,  10,   0,  -2,  12,  -3,  20,   5,  12,  10},
  /* thicket  */ {  3, -24,  -2, -13,  -8,  31,   2,   0, -19,  21,   0, -11,  24,  -4},
  /* chupa    */ { 16, -13,   5,  39,   1, -26, -12,  19,   0,  29, -17, -15, -16,  -9},
  /* sabine   */ {-18,  22,   9, -18,  -4,  24,   3, -21, -29,   0,  14,  -2,  24,  -6},
  /* lechuza  */ { 14,  11, -31,  23,  29,  -5, -20,  -0,  17, -14,   0, -11, -24,  13},
  /* jack     */ {-16,  25, -15, -11,  22, -16,  -5,  11,  15,   2,  11,   0, -23,  -2},
  /* pumpjack */ {-24, -15,  21, -13,  -3,  -4, -12, -24,  16, -24,  24,  23,   0,  34},
  /* marfa    */ {  2,  22, -12,  15,  15,  -4, -10,   4,   9,   6, -13,   2, -34,   0},
};
float edge(int style, int other) { return 1 + 0.001f * float(EDGE[style][other]); }

int styleIndex(const char* id) { for (int i = 0; id && i < kNumStyles; i++) if (!strcmp(kStyles[i].id, id)) return i; return -1; }

}  // namespace fight
