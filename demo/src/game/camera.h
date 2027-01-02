// The camera: a shoulder-height operator who circles with the fight, and composed shots for the scenes.
#pragma once
#include <functional>
#include "fight/bout.h"
#include "game/duel.h"

namespace game {
using Shot = std::function<void(gfx::Camera& c, float t)>;      // t: seconds since the cut

class CameraRig {
 public:
  float ring = 0;                                              // how far out the operator may go in this place, in metres; 0: as far as usual
  gfx::Camera cam; bool cut = true;                            // cut: tell the renderer the picture jumped
  void startFight(const Duel& d, const fight::Bout& f, bool square = false);      // square: from the side, for two players: the first is always on the left
  void fight(const Duel& d, const fight::Bout& f, float dt);
  void shot(Shot s, float hand = 1);                           // cut to a scene shot
  void scene(float dt);
  void shake(float amount) { shake_ = minf(shake_ + amount, 1.2f); }
  void kick(vec3 v) { kick_.v += v * 38.0f; }                  // knocked along by a blow: v is how far, in metres
  void punch(float k) { punch_ = maxf(punch_, k); }            // the picture jumps closer for a moment, for the heavy ones
  float punched() const { return punch_ * punch_; }
  vec3 toWorld(vec2 stick) const;                              // what a push of the stick means in the world
  vec2 toScreen(vec3 worldDir) const;                          // which way a world direction points on the stick
 private:
  void finish(float dt, float hand); void square(const Duel& d, const fight::Bout& f, float dt);
  vec3 eye_, at_; float az_ = 0, dist_ = 3.4f, high_ = 1.4f, aim_ = 1.05f, fov_ = 40 * DEG, side_ = 1, azV_ = 0, line_ = 0, lineV_ = 0, shake_ = 0, punch_ = 0, lift_ = 0, t_ = 0, hand_ = 1, focus_ = 3.4f, ap_ = 0.004f; vec3 mid_; Spring3 kick_; Shot shot_; float shotT_ = 0; bool started_ = false, square_ = false;
};
// Ready-made framings around people.
Shot closeUp(const Actor& a, float angle, float dist, float high, float fov, float drift = 0);        // angle: 0 straight in front of the face, positive toward their left
Shot over(const Actor& from, const Actor& to, float side, float fov, float back = 0.75f);             // over one person's shoulder at another
Shot both(const Actor& a, const Actor& b, float angle, float fov, float room, float high = 0);        // two heads in one picture, however they move. angle: 0 square to them with the first on the left
Shot fixed(vec3 eye, vec3 at, float fov, vec3 eyeMove = {}, vec3 atMove = {}, float aperture = 0.004f);   // moves are metres per second
}
