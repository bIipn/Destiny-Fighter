// Aiming a blow. A clip knows nothing of the man it lands on: he may be half a head shorter, or bend down, or come closer. What is missing is shared out over the whole body, so that no single arm has to do it.
#pragma once
#include "core/math.h"

namespace game {
enum Limb { LEFT_ARM, RIGHT_ARM, LEFT_LEG, RIGHT_LEG };

// What he adds to the clip, in his own frame: x to his left, y up, z ahead. Turns are rotation vectors, in radians.
struct Steer { vec3 shift, trunk, swing; float hips = 0, fold = 0; };      // hips moved; back bent and turned; the whole limb swung at the shoulder or the hip; hips turned; elbow or knee bent further

// The moment a clip lands its blow, on one body that stands at the origin and looks ahead.
struct Throw {
  int limb = RIGHT_ARM;
  vec3 hips, back, joint, bend, end, tip;                                   // pelvis; the middle of his back; shoulder or hip; elbow or knee; wrist or ankle; the skin that touches
  vec3 hinge, axis, way;                                                    // what his elbow or knee bends round, and the same as his upper arm or thigh sees it; where the blow is going
  float open = 0;                                                           // how much further the limb may open
  bool bent = false;                                                        // a hook, an uppercut, a blow to the body: the elbow stays at 120 degrees or less, and his feet and hips bring the rest
  vec3 ball[2], first[2]; float footYaw[2] = {0, 0};                        // where his feet are, and where they were in the first picture
};
inline Steer operator*(const Steer& s, float k) { return {s.shift * k, s.trunk * k, s.swing * k, s.hips * k, s.fold * k}; }
vec3 landsAt(const Throw& t, const Steer& s);                               // where it lands with this added
Steer aimAt(const Throw& t, vec3 to, vec3 bent = {});                       // what to add so that it lands there, or as near to it as a man can. bent: how far his back is turned already
}
