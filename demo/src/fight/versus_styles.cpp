// Versus: who the fourteen are, in numbers. 1 is the middle; most differences are between 5 and 15 percent, which is plenty.
// Names, looks and voices are in src/game/roster.h, what they are like in VERSUS.md. `trim` belongs to versus_fight_balance: change it there, not by hand.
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
  {.id = "everett", .height = 1.73f, .weight = 84, .reach = -0.05f, .speed = 0.96f, .pace = 0.97f, .power = 1.08f, .kick = 0.92f, .chin = 1.07f, .gas = 0.98f, .shoot = 1.18f, .sprawl = 1.12f, .ground = 1.12f, .escape = 1.05f, .trim = 1,
   .combo = {{"GATE LATCH", {J, R, H}, 3}, {"BARN DOOR", {H, BR, H}, 3}, {"DAY'S WORK", {J, BL, H, R}, 4}},
   .sig = {.name = "HAY BALE", .hit = {24, 64}, .hits = 1, .length = 116, .reach = 1.12f, .travel = 0.85f, .damage = 0.15f, .grabs = true, .wide = true},
   .likes = {1.5f, 1.0f, 0.8f, 0, 1.3f, 0, 0.7f, 0.6f, 0.9f, 0.7f, 0.5f, 0.2f, 0.1f, 0.8f, 1}},

  {.id = "nathan", .height = 1.80f, .weight = 73, .reach = 0.08f, .speed = 1.00f, .pace = 1.00f, .power = 0.93f, .kick = 1.02f, .chin = 0.96f, .gas = 0.98f, .shoot = 0.90f, .sprawl = 0.96f, .ground = 0.95f, .escape = 0.98f, .trim = 1,
   .combo = {{"LONG ROAD", {J, J, R}, 3}, {"LAST ROUND", {J, R, O}, 3}, {"SIDE STREET", {LK, J, R}, 3}},
   .sig = {.name = "LAST CALL", .hit = {36}, .hits = 1, .length = 84, .reach = 1.50f, .travel = 0.80f, .damage = 0.22f, .sting = STING_DOWN},
   .likes = {0.3f, 1.7f, 1.2f, 0, 0.5f, 0, 1.2f, 0.5f, 0.3f, 0.4f, 0.9f, 0.4f, 0.3f, 1.5f, 1}},

  {.id = "jonathan", .height = 1.73f, .weight = 70, .reach = -0.05f, .speed = 1.05f, .pace = 1.03f, .power = 1.08f, .kick = 0.88f, .chin = 1.05f, .gas = 1.10f, .shoot = 0.86f, .sprawl = 1.02f, .ground = 0.92f, .escape = 1.02f, .trim = 1,
   .combo = {{"UNO DOS", {J, R, H}, 3}, {"AL CUERPO", {J, BL, H}, 3}, {"LA ESCALERA", {BL, BR, H, R}, 4}, {"SIN PRISA", {J, R, BL, H, O}, 5}},
   .sig = {.name = "LA CUENTA", .hit = {24, 40}, .hits = 2, .length = 74, .reach = 1.14f, .travel = 0.60f, .damage = 0.20f, .sting = STING_BODY, .wide = true},
   .likes = {0.1f, 1.3f, 1.0f, 0, 1.4f, 0, 0.5f, 0.8f, 1.8f, 1.2f, 0.2f, 0.1f, 0.05f, 0.4f, 1}},

  {.id = "billy", .height = 1.57f, .weight = 57, .reach = -0.11f, .speed = 1.13f, .pace = 1.14f, .power = 1.00f, .kick = 0.95f, .chin = 1.00f, .gas = 1.12f, .shoot = 0.92f, .sprawl = 1.03f, .ground = 0.92f, .escape = 1.12f, .trim = 1,
   .combo = {{"QUICK HANDS", {J, J, R, H}, 4}, {"FROM BELOW", {U, H, R}, 3}, {"ALL FOUR", {J, R, BL, R}, 4}},
   .sig = {.name = "NOW YOU DON'T", .hit = {24, 33, 45}, .hits = 3, .length = 76, .reach = 1.10f, .travel = 0.85f, .damage = 0.20f, .sting = STING_PUSH, .wide = true, .under = true},
   .likes = {0.2f, 1.4f, 1.3f, 0, 1.0f, 0, 0.4f, 1.8f, 0.8f, 0.6f, 0.6f, 0.2f, 0.2f, 0.2f, 1}},

  {.id = "boone", .height = 1.83f, .weight = 84, .reach = 0, .speed = 1.00f, .pace = 1.02f, .power = 0.97f, .kick = 0.95f, .chin = 1.00f, .gas = 1.00f, .shoot = 1.08f, .sprawl = 1.05f, .ground = 1.02f, .escape = 1.03f, .trim = 1,
   .combo = {{"COUNTY LINE", {J, R, H}, 3}, {"HIGH LOW", {J, BR, R}, 3}, {"KEEP HIM HONEST", {J, J, LK}, 3}},
   .sig = {.name = "THE DOUBLE", .hit = {22}, .hits = 1, .length = 62, .reach = 1.80f, .travel = 1.00f, .damage = 0.11f, .sting = STING_SHOT},
   .likes = {1.3f, 1.8f, 1.1f, 0, 0.6f, 0, 0.4f, 0.5f, 0.4f, 0.6f, 0.6f, 0.2f, 0.1f, 0.3f, 1}},

  {.id = "truck", .height = 1.98f, .weight = 127, .reach = 0.09f, .speed = 0.91f, .pace = 0.90f, .power = 1.16f, .kick = 0.95f, .chin = 1.16f, .gas = 0.98f, .shoot = 0.90f, .sprawl = 1.02f, .ground = 1.05f, .escape = 0.98f, .trim = 1,
   .combo = {{"JUMP START", {J, H, O}, 3}, {"TOW STRAP", {H, R, H}, 3}, {"PAID IN FULL", {BR, H, O}, 3}},
   .sig = {.name = "THE MAILBOX", .hit = {39}, .hits = 1, .length = 91, .reach = 1.50f, .travel = 0.50f, .damage = 0.24f, .sting = STING_DOWN},
   .likes = {0.2f, 1.0f, 1.1f, 0, 1.2f, 0, 1.4f, 0.4f, 0.4f, 0.6f, 0.3f, 0.1f, 0.05f, 0.7f, 1}},

  {.id = "tizon", .height = 2.10f, .weight = 320, .reach = 0.08f, .speed = 0.90f, .pace = 0.88f, .power = 1.15f, .kick = 1.05f, .chin = 1.20f, .gas = 1.00f, .shoot = 0.95f, .sprawl = 0.98f, .ground = 1.08f, .escape = 0.92f, .trim = 1,
   .combo = {{"FLARE STACK", {H, O}, 2}, {"SLAG", {BR, H, O}, 3}, {"ANVIL", {J, H, R}, 3}},
   .sig = {.name = "PIT FIRE", .hit = {40}, .hits = 1, .length = 96, .reach = 2.50f, .travel = 0, .damage = 0.17f, .sting = STING_PUSH, .throughGuard = true, .wide = true},
   .likes = {0.4f, 0.6f, 0.8f, 0, 1.4f, 0, 1.5f, 0.5f, 0.6f, 1.0f, 0.6f, 0.3f, 0.05f, 0.9f, 1}},

  {.id = "thicket", .height = 2.08f, .weight = 270, .reach = 0.13f, .speed = 0.90f, .pace = 0.92f, .power = 1.04f, .kick = 0.95f, .chin = 1.08f, .gas = 0.92f, .shoot = 1.10f, .sprawl = 1.06f, .ground = 1.06f, .escape = 0.98f, .trim = 1,
   .combo = {{"DEADFALL", {BL, BR, O}, 3}, {"UNDERGROWTH", {LK, H, R}, 3}, {"BIG BRANCH", {J, O}, 2}},
   .sig = {.name = "TIMBER", .hit = {26, 88}, .hits = 1, .length = 132, .reach = 1.25f, .travel = 0.80f, .damage = 0.20f, .sting = STING_PUSH, .grabs = true, .wide = true},
   .likes = {1.1f, 0.8f, 0.9f, 0, 1.1f, 0, 1.0f, 0.5f, 0.8f, 0.9f, 0.6f, 0.2f, 0.05f, 1.4f, 1}},

  {.id = "chupa", .height = 1.68f, .weight = 55, .reach = -0.04f, .speed = 1.09f, .pace = 1.14f, .power = 0.96f, .kick = 1.02f, .chin = 0.92f, .gas = 1.05f, .shoot = 1.00f, .sprawl = 0.98f, .ground = 1.06f, .escape = 1.10f, .trim = 1,
   .combo = {{"GOAT PEN", {LK, J, H}, 3}, {"NIGHT SHIFT", {J, H, HK}, 3}, {"SCRATCH", {J, J, H, R}, 4}},
   .sig = {.name = "NIGHT POUNCE", .hit = {34}, .hits = 1, .length = 78, .reach = 1.05f, .travel = 2.10f, .damage = 0.20f, .sting = STING_DOWN},
   .likes = {0.8f, 1.1f, 0.9f, 0, 1.2f, 0, 0.8f, 0.9f, 0.6f, 0.5f, 1.3f, 0.6f, 0.7f, 0.3f, 1}},

  {.id = "sabine", .height = 1.95f, .weight = 220, .reach = 0.03f, .speed = 0.92f, .pace = 0.90f, .power = 1.08f, .kick = 1.00f, .chin = 1.12f, .gas = 0.98f, .shoot = 1.12f, .sprawl = 1.10f, .ground = 1.14f, .escape = 1.00f, .trim = 1,
   .combo = {{"SLACK WATER", {LK, BR, H}, 3}, {"SNAG", {J, H, R}, 3}, {"UNDERTOW", {H, LK}, 2}},
   .sig = {.name = "TAIL SWEEP", .hit = {38}, .hits = 1, .length = 84, .reach = 1.80f, .travel = 0.30f, .damage = 0.16f, .sting = STING_LEGS, .throughGuard = true, .wide = true},
   .likes = {1.4f, 0.8f, 0.8f, 0, 1.2f, 0, 0.8f, 0.5f, 0.6f, 0.8f, 0.9f, 0.3f, 0.05f, 0.8f, 1}},

  {.id = "lechuza", .height = 1.75f, .weight = 64, .reach = 0.02f, .speed = 1.04f, .pace = 1.12f, .power = 0.92f, .kick = 1.03f, .chin = 0.94f, .gas = 1.02f, .shoot = 0.90f, .sprawl = 0.98f, .ground = 0.96f, .escape = 1.08f, .trim = 1,
   .combo = {{"THREE KNOCKS", {J, J, HK}, 3}, {"TALONS", {LK, BK, HK}, 3}, {"WINGBEAT", {J, R, LK}, 3}},
   .sig = {.name = "NO MOON", .hit = {34, 40}, .hits = 2, .length = 84, .reach = 1.10f, .travel = 2.20f, .damage = 0.20f, .sting = STING_PUSH},
   .likes = {0.3f, 1.4f, 0.8f, 0, 0.7f, 0, 0.5f, 0.7f, 0.3f, 0.3f, 1.2f, 1.0f, 1.1f, 0.2f, 1}},

  {.id = "jack", .height = 1.80f, .weight = 86, .reach = 0.02f, .speed = 1.02f, .pace = 1.08f, .power = 0.94f, .kick = 1.14f, .chin = 1.00f, .gas = 1.02f, .shoot = 0.88f, .sprawl = 1.00f, .ground = 0.95f, .escape = 1.05f, .trim = 1,
   .combo = {{"FENCE LINE", {LK, LK, HK}, 3}, {"HIGH PLAINS", {J, R, HK}, 3}, {"DRY CREEK", {LK, R, BK}, 3}},
   .sig = {.name = "BOTH BARRELS", .hit = {28}, .hits = 1, .length = 80, .reach = 1.60f, .travel = 0.55f, .damage = 0.21f, .sting = STING_PUSH, .wide = true},
   .likes = {0.2f, 1.0f, 0.8f, 0, 0.5f, 0, 0.4f, 0.4f, 0.3f, 0.3f, 1.8f, 1.3f, 1.2f, 0.8f, 1}},

  {.id = "pumpjack", .height = 2.10f, .weight = 860, .reach = 0.10f, .speed = 0.88f, .pace = 0.85f, .power = 1.16f, .kick = 0.92f, .chin = 1.15f, .gas = 0.97f, .shoot = 0.85f, .sprawl = 1.06f, .ground = 1.02f, .escape = 0.92f, .trim = 1,
   .combo = {{"SHIFT CHANGE", {J, R, O}, 3}, {"DOWNHOLE", {BL, BR, BL}, 3}, {"DOUBLE TIME", {R, H, R}, 3}},
   .sig = {.name = "FULL STROKE", .hit = {46}, .hits = 1, .length = 104, .reach = 1.60f, .travel = 0.50f, .damage = 0.23f, .sting = STING_PUSH, .throughGuard = true},
   .likes = {0.1f, 1.1f, 1.4f, 0, 0.9f, 0, 1.1f, 0.4f, 1.0f, 1.2f, 0.2f, 0.1f, 0.02f, 0.7f, 1}},

  {.id = "marfa", .height = 1.85f, .weight = 62, .reach = 0.08f, .speed = 1.02f, .pace = 1.06f, .power = 0.93f, .kick = 1.02f, .chin = 0.92f, .gas = 1.00f, .shoot = 0.92f, .sprawl = 1.04f, .ground = 0.96f, .escape = 1.14f, .trim = 1,
   .combo = {{"LOW LIGHTS", {LK, J, R}, 3}, {"STATIC", {J, H, HK}, 3}, {"MIRAGE", {J, LK, H, R}, 4}},
   .sig = {.name = "LIGHTS OUT", .hit = {46}, .hits = 1, .length = 86, .reach = 1.20f, .travel = 0, .damage = 0.20f, .sting = STING_PUSH, .vanish = true},
   .likes = {0.3f, 1.3f, 1.0f, 0, 0.8f, 0, 0.5f, 1.2f, 0.4f, 0.4f, 1.1f, 0.7f, 0.7f, 0.3f, 1}},
};
extern const int kNumStyles = int(sizeof kStyles / sizeof *kStyles);

int styleIndex(const char* id) { for (int i = 0; id && i < kNumStyles; i++) if (!strcmp(kStyles[i].id, id)) return i; return -1; }

}  // namespace fight
