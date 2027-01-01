// One animated person. Plays clips with smooth joins, keeps feet planted, looks at things, breathes, flinches and talks.
#pragma once
#include <vector>
#include "asset/formats.h"
#include "game/strands.h"
#include "gfx/render.h"

namespace game {
enum Face { FACE_REST, FACE_HURT, FACE_EFFORT, FACE_CALM, FACE_LAUGH, FACE_ANGRY, FACE_WORRY, FACE_JOY, FACE_OUT, FACE_COUNT };

struct Foot { vec3 pos, from, to; float yaw = 0, fromYaw = 0, toYaw = 0, s = 1, dur = 0.2f, lift = 0; bool stepping = false; };

class Actor {
 public:
  bool create(const char* name, float scale = 1);
  bool ok() const { return model >= 0; }

  // Choose what to play. `blend` is roughly how long the join takes, in seconds.
  void play(const Clip* c, float blend = 0.2f, float start = 0, float speed = 1);
  void again(const Clip* c, float blend = 0.1f, float start = 0, float speed = 1);       // restart even if it is already playing
  const Clip* playing() const { return clip_; }
  bool crossed(const char* event) const;                       // did the clip pass this mark during the last update?
  bool finished() const { return clip_ && !clip_->loop() && time >= clip_->duration(); }

  void update(float dt);                                       // advances the clip by dt, then poses
  void updateAt(float clipTime, float dt);                     // the caller keeps the time (fights)
  void snap();                                                 // forget the past: use after a camera cut or a teleport

  void flinch(vec3 dir, float power);                          // a shove through the neck and spine, in the world. 1 whips the head about 35 degrees
  void react(const Clip* c, float weight, float seconds);      // taking a blow: the upper body plays a few moments of this on top of whatever else he is doing
  void strike(const Clip* c, int hand, float seconds);         // a short punch out of a hold: back, that arm (0 left, 1 right) and its fingers play this on top of the pose, the other arm keeps hold
  void moveArm(int side, vec3 elbow, vec3 wrist);              // after update(): put an elbow and a wrist somewhere else (left, right)
  void moveHead(vec3 by);                                      // after update(): bend the back so that the head comes this much further
  void submit(gfx::Frame& f, int key) const;
  vec3 bone(int b) const { return bones[size_t(b)].p; }
  vec3 mouth() const { return bones[B_HEAD] * vec3{0, 0, 0} + vec3{0, 0.06f * scale, 0}; }
  vec3 headCenter() const; vec3 faceDir() const;               // faceDir: where the nose points
  vec3 eyeMiddle() const;                                      // between his eyes: where somebody looks who looks at him
  vec3 chest() const { return bones[B_SPINE2].p; }
  vec3 restPoint(int b) const;                                 // where a bone sits on the resting body
  vec3 bindPoint(int b, vec3 world) const;                     // a point on the body, back on the resting body: where to paint a wound

  int model = -1; float scale = 1; const Mesh* mesh = nullptr;
  vec3 pos; float yaw = 0;                                     // where they stand
  vec3 vel;                                                    // how fast they are travelling: tells the feet where to land
  float time = 0, speed = 1, blendLife = 0.05f;
  float plant = 0;                                             // 1: feet stay where they are put; 0: feet follow the clip
  bool low = false;                                            // on the ground: a blow goes through his back and his head, but his hips and his feet stay where they are
  bool hold = false;                                           // with plant 0: a foot stays where it is for as long as the clip has it standing still, and steps to where a new clip wants it
  vec3 bend;                                                   // the upper body turned a little further, in the world (radians): straining, or facing somebody
  float sink = 0;                                              // hips this much lower, in metres: the knees give
  float quick = 0;                                             // seconds that have really gone by, for when time hangs on a blow and the head must still snap. 0: the same as dt
  float stepTime = 0.24f; bool landed[2] = {false, false};     // a foot came down this frame
  vec3 footPos(int i) const { return bones[size_t(i ? B_R_FOOT : B_L_FOOT)].p; }
  vec3 lookAt; float look = 0, lookFade = 6;                   // 0 to 1; how quickly the eyes let go or find it again
  const Actor* watching = nullptr;                             // follows this person's face instead of a fixed point
  vec3 fist[2]; float fistK[2] = {0, 0};                       // pull a hand (left, right) to a point in the world
  vec3 boot[2]; float bootK[2] = {0, 0};                       // the same for a kicking foot: the shin lands there
  const Pose* fitted = nullptr;                                // this pose instead of the clip's, for paired moves on bodies they were not made for; its hip is in metres from pos
  float breathRate = 0.25f, breathDepth = 0.3f;
  Face face = FACE_REST; float faceK = 1; const float* visemes = nullptr; float jaw = 0;
  vec3 tint{1, 1, 1}; float fade = 1, sweat = 0, dust = 0.3f, glow = 1; int wounds = -1; bool shadow = true;
  std::vector<xform> bones; Strands loose;                     // loose: tails, ears, chains
  xform plain[15];                                             // pelvis to hands the way the clip alone has them: before leaning, sinking, flinching and looking

 private:
  void pose(float dt);
  void feet(float dt); void standing(float dt, const xform* leg, bool joined); void lift(int i, vec3 to, float toYaw); void blows(quat* q, vec3& hip, quat turn, float hipH, float dt, float own); void neckLimit();
  void faceUpdate(float dt); void eyes(float dt); void simpleFace(float blink);
  void turnFrom(int b, quat q);                                // turn a bone and everything below it, in the world
  void reach(int a, int b, int c, vec3 target, vec3 pole);
  const Clip* clip_ = nullptr; bool fresh_ = true, joined_ = false; float was_ = 0;
  vec3 baseP_, basePrevP_, offP_, offPV_; quat base_[NUM_BODY_BONES], basePrev_[NUM_BODY_BONES]; vec3 off_[NUM_BODY_BONES], offV_[NUM_BODY_BONES]; float lastDt_ = 1 / 60.0f;
  struct Blow { const Clip* clip = nullptr; float t = 0, life = 0, weight = 0; int arm = -1; } blow_[2];      // arm: his own punch, with this one
  Foot foot_[2]; bool feetSet_ = false, holding_ = false, with_[2] = {false, false}; vec3 clipFoot_[2], shown_[2], shownBall_[2], rise_[2], riseV_[2]; float shownYaw_[2] = {0, 0}, since_ = 0; quat thighFwd_[2];      // with_: the clip is moving this foot
  struct Sole { vec3 foot, toes; float w = 1; }; std::vector<Sole> sole_[2]; float soleOf(int i, const xform& foot, const xform& toes) const;       // what sticks out of each foot, boot, hoof or claw: how far it is off the ground, whichever way it lies
  float plantK_ = 0; Spring3 neck_, spine_, belly_; bool bellySet_ = false; vec3 bellyWorld_, bellyVel_;
  float breathT_ = 0, lookK_ = 0; vec3 lookDir_{0, 0, 1}; std::vector<float> morph_; struct Shape { int face, morph; float w; bool mouth; }; std::vector<Shape> shapes_; std::vector<int> lids_, jaws_, visIdx_; float faceW_[FACE_COUNT] = {1}, blinkT_ = 2, blink_ = 0; vec2 gaze_, glance_; float glanceT_ = 0, lid_ = 0; int glances_ = 0; std::vector<u8> below_; quat headFwd_; int seed_ = 0;
};
}
