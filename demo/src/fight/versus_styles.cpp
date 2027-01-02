// Versus: who the fifteen are, in numbers. 1 is the middle; most differences are between 5 and 15 percent, which is plenty.
// Names, looks and voices are in src/game/roster.h, what they are like in VERSUS.md. `trim` and the table EDGE belong to versus_fight_balance: change them there, not by hand.
//
// The signature moves, for whoever draws them (60 frames a second, frame 0 is the one after the button):
//   `hit` are the frames on which it lands, `length` is all of it, `travel` how far he comes in with it, from a third of the way to the first hit until he lands.
//   The clip is <id>/sig, played one to one, never stretched. If it misses, the same clip plays to its end.
//   The three that take hold of him (grabs): <id>/sig is the reaching, hit[0] + 40 frames (64 for everett, 66 for thicket and raul), and hit[0] is the frame he gets hold; if there is nobody there, it plays to its end.
//   If there is, <id>/sig_b and <id>/sig_t take over: `length` frames, and hit[1] is the frame the other man meets the ground. They start with the two of them 0.95 m apart (like pair/clinch_in).
//     everett ends on top of him, in pair/mount_loop with the anchor 0.60 m further on (like pair/slam). thicket is left standing where he was, and the other man lies on his back 2.20 m away from him.
//     raul is left standing too, 2.20 m from the man he has bumped off his feet. There is no time to turn with him: when the crowd is close behind the other man, nothing is thrown, he goes down where he stands and raul/sig plays to its end.
//   boone's takes him down with pair/shot from frame 8 on, and nobody stuffs it: boone/sig is only the way in, 22 frames, and what happens when nobody is there, 62 frames in all.
//   billy goes under everything straight on his way in. marfa can't be seen from frame 10 until the hit.
#include "fight/versus_tuning.h"

namespace fight {

constexpr Move J = MV_JAB, R = MV_RIGHT, H = MV_HOOK, O = MV_OVERHAND, U = MV_UPPER, BL = MV_BODY_L, BR = MV_BODY_R, LK = MV_LOW_KICK, BK = MV_BODY_KICK, HK = MV_HIGH_KICK;

// likes: {legs*, jab, right, -, hook, -, overhand, uppercut, body left, body right, low kick, body kick, high kick, knee**, signature}      * going for a takedown   ** and the clinch
extern const Style kStyles[] = {
  {.id = "everett", .height = 1.73f, .weight = 84, .reach = -0.070f, .speed = 0.999f, .pace = 0.930f, .power = 1.072f, .kick = 0.993f, .chin = 1.154f, .gas = 0.946f, .shoot = 1.136f, .sprawl = 1.105f, .ground = 1.175f, .escape = 1.011f, .trim = 0.967f,
   .combo = {{"GATE LATCH", {J, R, H}, 3}, {"BARN DOOR", {H, BR, H}, 3}, {"DAY'S WORK", {J, BL, H, R}, 4}},
   .sig = {.name = "HAY BALE", .hit = {24, 64}, .hits = 1, .length = 116, .reach = 1.12f, .travel = 0.85f, .damage = 0.189f, .grabs = true, .wide = true},
   .likes = {1.35f, 1.0f, 0.8f, 0, 1.3f, 0, 0.7f, 0.6f, 0.9f, 0.7f, 0.5f, 0.2f, 0.1f, 0.8f, 1}},

  {.id = "nathan", .height = 1.80f, .weight = 73, .reach = 0.055f, .speed = 0.960f, .pace = 1.108f, .power = 0.927f, .kick = 0.904f, .chin = 0.881f, .gas = 1.139f, .shoot = 0.963f, .sprawl = 1.020f, .ground = 0.932f, .escape = 1.016f, .trim = 1.004f,
   .combo = {{"LONG ROAD", {J, J, R}, 3}, {"LAST ROUND", {J, R, O}, 3}, {"SIDE STREET", {LK, J, R}, 3}},
   .sig = {.name = "LAST CALL", .hit = {36}, .hits = 1, .length = 84, .reach = 1.50f, .travel = 0.80f, .damage = 0.150f, .sting = STING_DOWN},
   .likes = {0.3f, 1.7f, 1.2f, 0, 0.5f, 0, 1.2f, 0.5f, 0.3f, 0.4f, 0.9f, 0.4f, 0.3f, 1.5f, 1}},

  {.id = "jonathan", .height = 1.73f, .weight = 70, .reach = -0.030f, .speed = 1.033f, .pace = 1.021f, .power = 1.154f, .kick = 0.818f, .chin = 0.999f, .gas = 0.972f, .shoot = 0.866f, .sprawl = 1.008f, .ground = 0.987f, .escape = 0.948f, .trim = 0.986f,
   .combo = {{"UNO DOS", {J, R, H}, 3}, {"AL CUERPO", {J, BL, H}, 3}, {"LA ESCALERA", {BL, BR, H, R}, 4}, {"SIN PRISA", {J, R, BL, H, O}, 5}},
   .sig = {.name = "LA CUENTA", .hit = {24, 40}, .hits = 2, .length = 74, .reach = 1.14f, .travel = 0.60f, .damage = 0.217f, .sting = STING_BODY, .wide = true},
   .likes = {0.1f, 1.7f, 1.2f, 0, 1.4f, 0, 0.5f, 0.8f, 1.2f, 0.9f, 0.2f, 0.1f, 0.05f, 0.4f, 1}},

  {.id = "billy", .height = 1.57f, .weight = 57, .reach = -0.070f, .speed = 1.075f, .pace = 1.140f, .power = 1.004f, .kick = 0.898f, .chin = 0.861f, .gas = 1.167f, .shoot = 0.953f, .sprawl = 1.005f, .ground = 0.968f, .escape = 1.009f, .trim = 1.022f,
   .combo = {{"QUICK HANDS", {J, J, R, H}, 4}, {"FROM BELOW", {U, H, R}, 3}, {"ALL FOUR", {J, R, BL, R}, 4}},
   .sig = {.name = "NOW YOU DON'T", .hit = {24, 33, 45}, .hits = 3, .length = 76, .reach = 1.10f, .travel = 0.85f, .damage = 0.240f, .sting = STING_PUSH, .wide = true, .under = true},
   .likes = {0.2f, 1.4f, 1.3f, 0, 1.0f, 0, 0.4f, 1.8f, 0.8f, 0.6f, 0.6f, 0.2f, 0.2f, 0.2f, 1}},

  {.id = "raul", .height = 1.73f, .weight = 104, .reach = -0.045f, .speed = 0.985f, .pace = 0.985f, .power = 1.190f, .kick = 0.930f, .chin = 1.200f, .gas = 1.000f, .shoot = 1.050f, .sprawl = 1.100f, .ground = 1.110f, .escape = 0.970f, .trim = 0.987f,
   .combo = {{"ROLLING STOP", {J, R, BL}, 3}, {"WIDE LOAD", {H, O}, 2}, {"SUNDAY DRIVE", {BL, BR, H, R}, 4}},
   .sig = {.name = "SPEED BUMP", .hit = {26, 46}, .hits = 1, .length = 120, .reach = 1.15f, .travel = 0.53f, .damage = 0.185f, .sting = STING_PUSH, .grabs = true},
   .likes = {0.7f, 1.0f, 1.0f, 0, 1.3f, 0, 1.0f, 0.7f, 1.2f, 1.1f, 0.3f, 0.1f, 0.05f, 0.9f, 1}},

  {.id = "boone", .height = 1.83f, .weight = 84, .reach = -0.020f, .speed = 1.040f, .pace = 1.011f, .power = 0.856f, .kick = 1.013f, .chin = 1.032f, .gas = 0.992f, .shoot = 1.071f, .sprawl = 1.046f, .ground = 1.066f, .escape = 0.983f, .trim = 0.985f,
   .combo = {{"COUNTY LINE", {J, R, H}, 3}, {"HIGH LOW", {J, BR, R}, 3}, {"KEEP HIM HONEST", {J, J, LK}, 3}},
   .sig = {.name = "THE DOUBLE", .hit = {22}, .hits = 1, .length = 62, .reach = 1.80f, .travel = 1.00f, .damage = 0.180f, .sting = STING_SHOT},
   .likes = {1.1f, 1.8f, 1.1f, 0, 0.6f, 0, 0.4f, 0.5f, 0.4f, 0.6f, 0.6f, 0.2f, 0.1f, 0.3f, 1}},

  {.id = "truck", .height = 1.98f, .weight = 127, .reach = 0.110f, .speed = 0.873f, .pace = 0.997f, .power = 1.127f, .kick = 0.876f, .chin = 1.060f, .gas = 1.067f, .shoot = 0.941f, .sprawl = 1.057f, .ground = 1.013f, .escape = 0.963f, .trim = 1.047f,
   .combo = {{"JUMP START", {J, H, O}, 3}, {"TOW STRAP", {H, R, H}, 3}, {"PAID IN FULL", {BR, H, O}, 3}},
   .sig = {.name = "THE MAILBOX", .hit = {39}, .hits = 1, .length = 91, .reach = 1.50f, .travel = 0.50f, .damage = 0.170f, .sting = STING_DOWN},
   .likes = {0.2f, 1.0f, 1.1f, 0, 1.2f, 0, 1.4f, 0.4f, 0.4f, 0.6f, 0.3f, 0.1f, 0.05f, 0.7f, 1}},

  {.id = "tizon", .height = 2.10f, .weight = 320, .reach = 0.100f, .speed = 0.882f, .pace = 0.947f, .power = 1.312f, .kick = 0.988f, .chin = 1.238f, .gas = 0.976f, .shoot = 0.957f, .sprawl = 1.023f, .ground = 1.096f, .escape = 0.898f, .trim = 1.010f,
   .combo = {{"FLARE STACK", {H, O}, 2}, {"SLAG", {BR, H, O}, 3}, {"ANVIL", {J, H, R}, 3}},
   .sig = {.name = "PIT FIRE", .hit = {40}, .hits = 1, .length = 96, .reach = 2.50f, .travel = 0, .damage = 0.128f, .sting = STING_PUSH, .throughGuard = true, .wide = true},
   .likes = {0.4f, 0.6f, 0.8f, 0, 1.4f, 0, 1.5f, 0.5f, 0.6f, 1.0f, 0.6f, 0.3f, 0.05f, 0.9f, 1}},

  {.id = "thicket", .height = 2.08f, .weight = 270, .reach = 0.110f, .speed = 0.962f, .pace = 0.935f, .power = 1.215f, .kick = 1.014f, .chin = 1.104f, .gas = 0.948f, .shoot = 1.085f, .sprawl = 1.035f, .ground = 1.111f, .escape = 0.934f, .trim = 0.994f,
   .combo = {{"DEADFALL", {BL, BR, O}, 3}, {"UNDERGROWTH", {LK, H, R}, 3}, {"BIG BRANCH", {J, O}, 2}},
   .sig = {.name = "TIMBER", .hit = {26, 88}, .hits = 1, .length = 132, .reach = 1.25f, .travel = 0.80f, .damage = 0.208f, .sting = STING_PUSH, .grabs = true, .wide = true},
   .likes = {1.1f, 0.8f, 0.9f, 0, 1.1f, 0, 1.0f, 0.5f, 0.8f, 0.9f, 0.6f, 0.2f, 0.05f, 1.4f, 1}},

  {.id = "chupa", .height = 1.68f, .weight = 55, .reach = -0.060f, .speed = 1.161f, .pace = 1.058f, .power = 0.885f, .kick = 1.093f, .chin = 0.898f, .gas = 1.062f, .shoot = 0.965f, .sprawl = 1.016f, .ground = 1.014f, .escape = 1.163f, .trim = 0.970f,
   .combo = {{"GOAT PEN", {LK, J, H}, 3}, {"NIGHT SHIFT", {J, H, HK}, 3}, {"SCRATCH", {J, J, H, R}, 4}},
   .sig = {.name = "NIGHT POUNCE", .hit = {34}, .hits = 1, .length = 78, .reach = 1.05f, .travel = 2.10f, .damage = 0.151f, .sting = STING_DOWN},
   .likes = {0.8f, 1.1f, 0.9f, 0, 1.2f, 0, 0.8f, 0.9f, 0.6f, 0.5f, 1.3f, 0.9f, 0.5f, 0.3f, 1}},

  {.id = "sabine", .height = 1.95f, .weight = 220, .reach = 0.050f, .speed = 0.974f, .pace = 0.920f, .power = 1.240f, .kick = 1.038f, .chin = 1.243f, .gas = 0.918f, .shoot = 1.099f, .sprawl = 1.052f, .ground = 1.193f, .escape = 0.956f, .trim = 0.988f,
   .combo = {{"SLACK WATER", {LK, BR, H}, 3}, {"SNAG", {J, H, R}, 3}, {"UNDERTOW", {H, LK}, 2}},
   .sig = {.name = "TAIL SWEEP", .hit = {38}, .hits = 1, .length = 84, .reach = 1.80f, .travel = 0.30f, .damage = 0.107f, .sting = STING_LEGS, .throughGuard = true, .wide = true},
   .likes = {1.4f, 0.8f, 0.8f, 0, 1.2f, 0, 0.8f, 0.5f, 0.6f, 0.8f, 0.9f, 0.3f, 0.05f, 0.8f, 1}},

  {.id = "lechuza", .height = 1.75f, .weight = 64, .reach = 0.0f, .speed = 1.039f, .pace = 1.060f, .power = 0.826f, .kick = 1.099f, .chin = 1.077f, .gas = 0.989f, .shoot = 0.878f, .sprawl = 1.020f, .ground = 0.912f, .escape = 1.138f, .trim = 0.977f,
   .combo = {{"THREE KNOCKS", {J, J, HK}, 3}, {"TALONS", {LK, BK, HK}, 3}, {"WINGBEAT", {J, R, LK}, 3}},
   .sig = {.name = "NO MOON", .hit = {34, 40}, .hits = 2, .length = 84, .reach = 1.10f, .travel = 2.20f, .damage = 0.270f, .sting = STING_PUSH},
   .likes = {0.3f, 1.4f, 0.9f, 0, 0.8f, 0, 0.5f, 0.8f, 0.3f, 0.3f, 1.2f, 1.0f, 0.6f, 0.2f, 1}},

  {.id = "jack", .height = 1.80f, .weight = 86, .reach = 0.0f, .speed = 1.076f, .pace = 1.037f, .power = 0.906f, .kick = 1.184f, .chin = 1.056f, .gas = 0.983f, .shoot = 0.848f, .sprawl = 0.986f, .ground = 0.903f, .escape = 1.112f, .trim = 0.964f,
   .combo = {{"FENCE LINE", {LK, LK, HK}, 3}, {"HIGH PLAINS", {J, R, HK}, 3}, {"DRY CREEK", {LK, R, BK}, 3}},
   .sig = {.name = "BOTH BARRELS", .hit = {28}, .hits = 1, .length = 80, .reach = 1.60f, .travel = 0.55f, .damage = 0.148f, .sting = STING_PUSH, .wide = true},
   .likes = {0.2f, 1.0f, 0.8f, 0, 0.5f, 0, 0.4f, 0.4f, 0.3f, 0.3f, 1.8f, 1.6f, 0.8f, 0.8f, 1}},

  {.id = "pumpjack", .height = 2.10f, .weight = 860, .reach = 0.120f, .speed = 0.892f, .pace = 0.938f, .power = 1.300f, .kick = 0.855f, .chin = 1.273f, .gas = 0.919f, .shoot = 0.865f, .sprawl = 1.067f, .ground = 0.994f, .escape = 0.965f, .trim = 1.027f,
   .combo = {{"SHIFT CHANGE", {J, R, O}, 3}, {"DOWNHOLE", {BL, BR, BL}, 3}, {"DOUBLE TIME", {R, H, R}, 3}},
   .sig = {.name = "FULL STROKE", .hit = {46}, .hits = 1, .length = 104, .reach = 1.60f, .travel = 0.50f, .damage = 0.189f, .sting = STING_PUSH, .throughGuard = true},
   .likes = {0.1f, 1.1f, 1.4f, 0, 0.9f, 0, 1.1f, 0.4f, 1.0f, 1.2f, 0.2f, 0.1f, 0.02f, 0.7f, 1}},

  {.id = "marfa", .height = 1.85f, .weight = 62, .reach = 0.030f, .speed = 0.994f, .pace = 1.034f, .power = 0.915f, .kick = 0.962f, .chin = 0.916f, .gas = 1.089f, .shoot = 0.914f, .sprawl = 1.067f, .ground = 0.938f, .escape = 1.191f, .trim = 0.982f,
   .combo = {{"LOW LIGHTS", {LK, J, R}, 3}, {"STATIC", {J, H, HK}, 3}, {"MIRAGE", {J, LK, H, R}, 4}},
   .sig = {.name = "LIGHTS OUT", .hit = {46}, .hits = 1, .length = 86, .reach = 1.20f, .travel = 0, .damage = 0.153f, .sting = STING_PUSH, .vanish = true},
   .likes = {0.3f, 1.3f, 1.0f, 0, 0.8f, 0, 0.5f, 1.2f, 0.4f, 0.4f, 1.1f, 0.9f, 0.45f, 0.3f, 1}},
};
extern const int kNumStyles = int(sizeof kStyles / sizeof *kStyles);

// Some styles are awkward for others. This takes the worst off it, so that every fight between two of them is worth playing: how much more, in thousandths,
// of the blows of the one in front arrives in the bar of the one who stands in that place of the row, in the order of kStyles (and as much less the other way round).
static constexpr short EDGE[][15] = {
  /* everett  */ {  0, -13,  19,   9,  31, -15,  12,  14,   2,  -9,   8,   7,   6,  20,  14},
  /* nathan   */ { 13,   0,  17,  31,  -8,  14,   8,  23,  27,  33,   4,  12,  15,  18,  25},
  /* jonathan */ {-19, -17,   0, -12,  -6,  20, -11,   0,   6,   0,   0,  -8,  13,  -2,   7},
  /* billy    */ { -9, -31,  12,   0,  -8,  -5,  -2,  23,   7, -17,  21, -32,  13,  10, -11},
  /* raul     */ {-31,   8,   6,   8,   0, -26,   4,   8, -19, -15,  -4,   8,  -7,  28,  23},
  /* boone    */ { 15, -14, -20,   5,  26,   0,   9,   4,   4,   8,   0, -14, -26,  -7, -14},
  /* truck    */ {-12,  -8,  11,   2,  -4,  -9,   0,   2, -26,  12, -32,  13,  15,   1,  15},
  /* tizon    */ {-14, -23,   0, -23,  -8,  -4,  -2,   0, -22,  -2,   7,  30,   8,  10,   4},
  /* thicket  */ { -2, -27,  -6,  -7,  19,  -4,  26,  22,   0, -14,   3,  -7,  -8,   7,   7},
  /* chupa    */ {  9, -33,   0,  17,  15,  -8, -12,   2,  14,   0,  30,  -7,  -9, -26, -15},
  /* sabine   */ { -8,  -4,   0, -21,   4,   0,  32,  -7,  -3, -30,   0,  15,   7,  13,  -4},
  /* lechuza  */ { -7, -12,   8,  32,  -8,  14, -13, -30,   7,   7, -15,   0,  -1, -18,  -7},
  /* jack     */ { -6, -15, -13, -13,   7,  26, -15,  -8,   8,   9,  -7,   1,   0, -10,  -2},
  /* pumpjack */ {-20, -18,   2, -10, -28,   7,  -1, -10,  -7,  26, -13,  18,  10,   0,  12},
  /* marfa    */ {-14, -25,  -7,  11, -23,  14, -15,  -4,  -7,  15,   4,   7,   2, -12,   0},
};
float edge(int style, int other) { return 1 + 0.001f * float(EDGE[style][other]); }

int styleIndex(const char* id) { for (int i = 0; id && i < kNumStyles; i++) if (!strcmp(kStyles[i].id, id)) return i; return -1; }

}  // namespace fight
