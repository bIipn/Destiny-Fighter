// One animated person. Plays clips with smooth joins, keeps feet planted, looks at things, breathes, flinches and talks.
#pragma once
#include <vector>
#include "asset/formats.h"
#include "game/aim.h"
#include "game/strands.h"
#include "gfx/render.h"

namespace game {
enum Face { FACE_REST, FACE_HURT, FACE_EFFORT, FACE_CALM, FACE_LAUGH, FACE_ANGRY, FACE_WORRY, FACE_JOY, FACE_OUT, FACE_GRIN, FACE_ROAR, FACE_WONDER, FACE_COUNT };

struct Foot { vec3 pos, from, to; float yaw = 0, fromYaw = 0, toYaw = 0, s = 1, dur = 0.2f, lift = 0; bool stepping = false, turning = false, with = false, brief = false; vec3 off, offV, went, held, twist, twistV, knee; float life = 0.05f; int led = -1; };      // with: the clip is moving it, `off` away from where the clip alone would have it. went: how it was moving when the step began. held: how far the other foot holds it back. twist, knee: what is left of the way foot and knee were turned before somebody else took over (led: the clip 1, the ground 0)
struct Footing { vec3 ball[2], hips, back{0, 1, 0}; float yaw[2] = {0, 0}, wide = 0.4f; };      // how he stands in a clip, from the spot he stands on, looking ahead: the balls of his feet and which way they point, his hips, which way his back goes up, how far apart his feet are
struct Tread { bool on = false, with = false; vec3 to; float yaw = 0, from = 0, till = 0; };      // during a blow: where this foot has to be when it lands, and the seconds from now in which it gets there. with: the clip has this one in the air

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
  void take(vec3 head, vec3 back, float knees, float arms);    // a blow on a man who stands: how hard his head is turned and then his back (turns, in the world, radians a second), how far his knees give (metres), and how much his arms hang for a moment (0 to 1)
  void cover(vec3 push);                                       // a blow on his guard: his hands and shoulders go this way
  void react(const Clip* c, float weight, float seconds);      // taking a blow: the upper body plays a few moments of this on top of whatever else he is doing
  void strike(const Clip* c, int hand, float seconds);         // a short punch out of a hold: back, that arm (0 left, 1 right) and its fingers play this on top of the pose, the other arm keeps hold
  void moveArm(int side, vec3 elbow, vec3 wrist);              // after update(): put an elbow and a wrist somewhere else (left, right)
  void moveHead(vec3 by);                                      // after update(): bend the back so that the head comes this much further
  void moveLimb(int limb, vec3 by);                            // after update(): a fist or a shin comes this much further. The elbow stays in the plane it is in, and an arm never gets straighter than an arm does
  Throw throwOf(const Clip& c, float hit, int limb) const;     // how this clip lands its blow on this body
  void inAir(const Clip& c, int foot, float hit, float& up, float& down) const;      // between which two moments of a clip this foot is off the ground
  Footing footing(const Clip& c) const;                        // how he stands in this clip
  vec3 clipPoint(const Clip& c, float t, int b) const;         // where a clip has a bone, from the spot he stands on, looking ahead
  vec3 tipOf(int limb, vec3 way) const;                        // the skin of a fist or a shin that gets there first
  enum Part { HEAD = 4, TRUNK, LEFT_LEG_ALL, RIGHT_LEG_ALL };  // where a blow can land
  vec3 skinAt(int part, vec3 inner, vec3 way, bool covered) const;      // where something the size of a fist that flies this way toward a point inside him touches his skin. covered: his arms may be in between
  vec3 hinge(int limb) const;                                  // what an elbow or a knee bends round, in the world
  void swingArm(int side, vec3 turn, float fold);              // after update(): the whole arm turned at the shoulder, and its elbow bent further, in the plane it is in
  void nudge(vec3 v) { bellyVel_ += v; }                       // a slap on his belly: metres a second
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
  vec3 vel; float slows = 0;                                   // how fast they are travelling, and how quickly that fades (0: it does not): tells the feet where to land
  vec3 due; float dueIn = 0;                                   // how far they still have to go to where they should be already, and how quickly they do
  float time = 0, speed = 1, blendLife = 0.05f;
  float plant = 0;                                             // 1: feet stay where they are put and step when he moves; 0: feet follow the clip
  const Footing* stands = nullptr;                             // with plant 1: where his feet belong; without it they belong where the clip has them
  Tread tread[2]; vec3 brace;                                  // brace: he catches himself, and puts the first foot this much further
  bool man = true;                                             // built like one: a creature bends in its own way
  bool low = false;                                            // on the ground: a blow goes through his back and his head, but his hips and his feet stay where they are
  bool hold = false;                                           // with plant 0: a foot stays where it is for as long as the clip has it standing still, and steps to where a new clip wants it
  vec3 bend;                                                   // the upper body turned a little further, in the world (radians): straining, or facing somebody
  float sink = 0;                                              // hips this much lower, in metres: the knees give
  float quick = 0;                                             // seconds that have really gone by, for when time hangs on a blow and the head must still snap. 0: the same as dt
  float stepTime = 0.24f; bool landed[2] = {false, false};     // a foot came down this frame
  float stride = 0; bool paced = false;                        // with plant 1: how far he is in a step, 0 to 0.5 for the foot that goes first and on to 1 for the other one; it waits while he stands. paced: the clip goes along with that, and has in it what the hips do
  quat headTurn() const { return bones[B_HEAD].q * headFwd_; }      // +Y to the top of his head, +Z out of his face
  vec3 footPos(int i) const { return bones[size_t(i ? B_R_FOOT : B_L_FOOT)].p; }
  vec3 lookAt; float look = 0, lookFade = 6;                   // 0 to 1; how quickly the eyes let go or find it again
  const Actor* watching = nullptr;                             // follows this person's face instead of a fixed point
  float melts(float t) const;                                  // how much of the way from the last clip to this one is still left after t seconds
  struct Thrown { Steer s, went; int limb = -1; float k = 0, wrist = 0; vec3 hinge, adrift, late; } thrown[2];      // a blow of his own, aimed: the one he throws and the one before it. k: how much of it, wrist: how much the hand comes in line with the forearm, adrift: how far weight, knees and blows he takes have moved the fist (or the foot) away from there, late: how far the clip before this one still has
  vec3 fist[2]; float fistK[2] = {0, 0};                       // pull a hand (left, right) to a point in the world: the short punch of a clinch
  float upright = 0, gives = 1;                                // upright 1: whatever the clip does, his hips stay over his feet and his back gives only so far; gives: how far, 1 for a heavy blow
  const Pose* fitted = nullptr;                                // this pose instead of the clip's, for paired moves on bodies they were not made for; its hip is in metres from pos
  float breathRate = 0.25f, breathDepth = 0.3f;
  Face face = FACE_REST; float faceK = 1; const float* visemes = nullptr; float jaw = 0, lids[2] = {0, 0};      // lids: how far his left and right eye are shut, for a wink or a dreamy look
  vec3 tint{1, 1, 1}; float fade = 1, sweat = 0, dust = 0.3f, glow = 1, aura = 0; int wounds = -1; bool shadow = true;
  std::vector<xform> bones; Strands loose;                     // loose: tails, ears, chains
  xform plain[B_R_TOE + 1];                                    // pelvis to hands and feet the way the clip alone has them: before leaning, sinking, flinching and looking

 private:
  void pose(float dt);
  void landing(const std::vector<xform>& rest); void swingLimb(const Thrown& h, quat turn); void drifts(Thrown& h, quat turn) const; void stayUpright(quat turn, float dt); void armsGive(float dt); void ownFace(float dt);
  quat turned(int b) const; void backLimit(); void collarLimit(); void setLeg(int i, vec3 ankle, vec3 pole, quat foot, quat toes, float stands, float w, float most = 0);      // joints.cpp. turned: how far a bone is from where it is on the resting body
  float footYaw(int i, quat q) const; float toesUp(int i, quat q) const; void feet(float dt); void standing(float dt, const xform* leg, bool joined); void lift(int i, vec3 to, float toYaw); void blows(quat* q, vec3& hip, quat turn, float hipH, float dt, float own); void neckLimit();
  void faceUpdate(float dt); void eyes(float dt); void simpleFace(float blink);
  void turnFrom(int b, quat q);                                // turn a bone and everything below it, in the world
  void reach(int a, int b, int c, vec3 target, vec3 pole, float most = 0.9985f);      // most: how straight the limb may get
  const Clip* clip_ = nullptr; bool fresh_ = true, joined_ = false; float was_ = 0;
  vec3 baseP_, basePrevP_, offP_, offPV_; quat base_[NUM_BODY_BONES], basePrev_[NUM_BODY_BONES]; vec3 off_[NUM_BODY_BONES], offV_[NUM_BODY_BONES]; vec3 clipHip_; quat clipQ_[NUM_BODY_BONES]; bool starts_ = false; float offLife_[NUM_BODY_BONES] = {}, offLifeP_ = 0.05f, joinT_ = 0, lastDt_ = 1 / 60.0f;
  struct Blow { const Clip* clip = nullptr; float t = 0, life = 0, weight = 0; int arm = -1; } blow_[2];      // arm: his own punch, with this one
  Foot foot_[2]; float till_ = 0; bool feetSet_ = false, holding_ = false, with_[2] = {false, false}; vec3 clipFoot_[2], shown_[2], shownBall_[2], ballV_[2], ownBall_[2], rise_[2], riseV_[2]; float shownYaw_[2] = {0, 0}, since_ = 0, dropV_ = 0; quat shownFoot_[2]; vec3 shownKnee_[2]; float yawWas_ = 0, stood_ = 0; int first_ = 0; bool trod_[2] = {false, false}, caught_ = false, taut_[2] = {false, false}; quat thighFwd_[2];      // with_: the clip is moving this foot
  struct Sole { vec3 foot, toes; float w = 1; }; std::vector<Sole> sole_[2]; float soleOf(int i, const xform& foot, const xform& toes) const;       // what sticks out of each foot, boot, hoof or claw: how far it is off the ground, whichever way it lies
  struct Dot { int bone; vec3 rest; }; std::vector<Dot> dots_[8]; vec3 skull_, skullR_{0.09f, 0.13f, 0.11f};      // skin that lands blows (by Limb) and takes them (by Part); the middle and the size of his head, in its own frame
  struct Jolt { vec3 v; float in = -1; int part = 0; } jolt_[8]; Spring3 chest_, waist_, cover_, weight_; Spring1 knees_; float loose_ = 0, loosen_ = 0, upK_ = 0, giveK_ = 1, drop_ = 0; vec3 face_[2], faceV_[2]; void jolt(vec3 v, float in, int part); void jolts(float dt);
  float plantK_ = 0; Spring3 neck_, spine_, belly_; bool bellySet_ = false; vec3 bellyWorld_, bellyVel_, bellyWas_; int bellyShape_[3] = {-1, -1, -1}; quat bellyRest_;
  float breathT_ = 0, lookK_ = 0; vec3 lookDir_{0, 0, 1}; std::vector<float> morph_; struct Shape { int face, morph; float w; bool mouth; }; std::vector<Shape> shapes_; std::vector<int> lids_, jaws_, visIdx_, eye_; float faceW_[FACE_COUNT] = {1}, blinkT_ = 2, blink_ = 0; vec2 gaze_, glance_; float glanceT_ = 0, lid_ = 0; int glances_ = 0; std::vector<u8> below_; quat headFwd_; int seed_ = 0;
};
}
