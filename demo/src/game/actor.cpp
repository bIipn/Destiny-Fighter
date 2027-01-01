#include "game/actor.h"
#include <algorithm>
#include <cstdio>
#include <cstring>
#include "anim/skin.h"
#include "game/library.h"
#include "platform/platform.h"

namespace game {
namespace {
// A spring that settles without overshoot; `life` is about how long half of the way takes.
void settle(vec3& x, vec3& v, float life, float dt) { float y = 1.386294f / (life + 1e-5f); vec3 j = v + x * y; float e = expf(-y * dt); x = (x + j * dt) * e; v = (v - j * (y * dt)) * e; }
vec3 clampLen(vec3 v, float m) { float l = length(v); return l > m ? v * (m / l) : v; }

// Face shapes by feeling: name fragments and strengths, matched against the shapes the mesh carries.
struct FaceKey { Face f; const char* part; float w; };
const FaceKey kFace[] = {
  {FACE_HURT, "BrowDown", 0.8f}, {FACE_HURT, "EyeSquint", 0.9f}, {FACE_HURT, "EyeBlink", 0.45f}, {FACE_HURT, "MouthStretch", 0.5f}, {FACE_HURT, "JawOpen", 0.30f}, {FACE_HURT, "CheekSquint", 0.6f}, {FACE_HURT, "MouthFrown", 0.5f}, {FACE_HURT, "NoseSneer", 0.5f},
  {FACE_EFFORT, "BrowDown", 0.9f}, {FACE_EFFORT, "EyeSquint", 0.55f}, {FACE_EFFORT, "MouthPress", 0.7f}, {FACE_EFFORT, "NoseSneer", 0.45f}, {FACE_EFFORT, "MouthStretch", 0.3f},
  {FACE_CALM, "EyeSquint", 0.22f}, {FACE_CALM, "BrowDown", 0.30f}, {FACE_CALM, "MouthPress", 0.2f},
  {FACE_LAUGH, "MouthSmile", 0.9f}, {FACE_LAUGH, "JawOpen", 0.35f}, {FACE_LAUGH, "CheekSquint", 0.7f}, {FACE_LAUGH, "EyeSquint", 0.5f}, {FACE_LAUGH, "BrowOuterUp", 0.3f},
  {FACE_ANGRY, "BrowDown", 1.0f}, {FACE_ANGRY, "NoseSneer", 0.7f}, {FACE_ANGRY, "EyeSquint", 0.4f}, {FACE_ANGRY, "MouthFrown", 0.4f}, {FACE_ANGRY, "JawForward", 0.4f},
  {FACE_WORRY, "BrowInnerUp", 0.9f}, {FACE_WORRY, "MouthFrown", 0.4f}, {FACE_WORRY, "EyeWide", 0.35f},
  {FACE_JOY, "MouthSmile", 1.0f}, {FACE_JOY, "BrowInnerUp", 0.6f}, {FACE_JOY, "BrowOuterUp", 0.7f}, {FACE_JOY, "EyeWide", 0.4f}, {FACE_JOY, "JawOpen", 0.45f}, {FACE_JOY, "CheekSquint", 0.4f},
  {FACE_OUT, "EyeBlink", 0.92f}, {FACE_OUT, "JawOpen", 0.28f}};
bool has(const std::string& s, const char* part) { std::string a, b; for (char c : s) a += char(tolower(c)); for (const char* p = part; *p; p++) b += char(tolower(*p)); return a.find(b) != std::string::npos; }
}

bool Actor::create(const char* name, float sc) {
  model = person(name); scale = sc; if (model < 0) return false;
  mesh = &meshOf(model); bones.assign(NUM_BONES, {}); below_.assign(NUM_BONES, 0); static int count = 0; seed_ = ++count; blinkT_ = 1 + fabsf(hash1(seed_ * 7)) * 3;
  Pose b; bindPose(*mesh, b); std::vector<xform> w(NUM_BONES); poseToWorld(*mesh, b, {}, 1, w.data()); headFwd_ = conj(w[B_HEAD].q); morph_.assign(mesh->morphs.size(), 0.0f);
  visIdx_.assign(15, -1); loose.load((std::string(plat::assetRoot()) + "characters/" + name + ".rig").c_str(), *mesh);
  for (size_t k = 0; k < mesh->morphs.size(); k++) {
    const std::string& n = mesh->morphs[k].name; char vi[8]; for (int i = 0; i < 15; i++) { snprintf(vi, sizeof vi, "VI_%02d", i); if (has(n, vi)) visIdx_[size_t(i)] = int(k); } if (!has(n, "AK_")) continue;
    if (has(n, "EyeBlink")) lids_.push_back(int(k)); if (has(n, "JawOpen")) jaws_.push_back(int(k)); for (auto& f : kFace) if (has(n, f.part)) shapes_.push_back({f.f, int(k), f.w, has(n, "Mouth") || has(n, "Jaw")});
  }
  return true;
}

void Actor::snap() { loose.forget(); fresh_ = true; feetSet_ = holding_ = false; bellySet_ = false; neck_ = spine_ = Spring3(); lookK_ = 0; bend = {}; sink = 0; for (auto& b : blow_) b.clip = nullptr; }
void Actor::again(const Clip* c, float blend, float start, float sp) { clip_ = c; time = start; speed = sp; blendLife = maxf(blend * 0.27f, 0.008f); joined_ = true; }
void Actor::play(const Clip* c, float blend, float start, float sp) { if (c == clip_) { speed = sp; return; } again(c, blend, start, sp); }
void Actor::update(float dt) { updateAt(time + dt * speed, dt); }
void Actor::updateAt(float t, float dt) { was_ = time; time = t; if (clip_ && ok()) pose(dt > 1e-5f ? dt : 1e-5f); }
bool Actor::crossed(const char* n) const {
  if (!clip_ || time <= was_) return false; float d = clip_->duration(), a = was_, b = time; if (clip_->loop() && d > 0) { float laps = floorf(a / d) * d; a -= laps; b -= laps; }
  for (auto& e : clip_->events) if (!strcmp(e.name, n) && ((e.time > a && e.time <= b) || (e.time + d > a && e.time + d <= b))) return true; return false;
}
void Actor::flinch(vec3 d, float p) { vec3 ax = cross({0, 1, 0}, d); neck_.v += ax * (p * 22.0f); spine_.v += ax * (p * 7.0f); }
void Actor::react(const Clip* c, float weight, float seconds) {        // the weaker of the two that may still be playing makes room
  auto left = [](const Blow& b) { return b.clip ? b.weight * (1 - b.t / b.life) : 0.0f; }; Blow& b = left(blow_[0]) <= left(blow_[1]) ? blow_[0] : blow_[1]; b = {c, 0, seconds, weight};
}
void Actor::strike(const Clip* c, int hand, float seconds) { react(c, 1, seconds); for (Blow& b : blow_) if (b.clip == c && b.t <= 0) b.arm = hand; }
vec3 Actor::headCenter() const { return bones[B_HEAD].p + rotate(bones[B_HEAD].q * headFwd_, vec3{0, 0.09f, 0.02f} * scale); }

vec3 Actor::faceDir() const { return rotate(bones[B_HEAD].q * headFwd_, {0, 0, 1}); }
vec3 Actor::restPoint(int b) const { return inverse(mesh->invBind[size_t(b)]).p; }
vec3 Actor::bindPoint(int b, vec3 w) const { vec3 l = rotate(conj(bones[size_t(b)].q), w - bones[size_t(b)].p) * (1.0f / scale); xform bind = inverse(mesh->invBind[size_t(b)]); return bind * l; }

void Actor::turnFrom(int b, quat q) {
  vec3 c = bones[size_t(b)].p; std::fill(below_.begin(), below_.end(), u8(0)); below_[size_t(b)] = 1; bones[size_t(b)].q = q * bones[size_t(b)].q;
  for (int i = b + 1; i < NUM_BONES; i++) { int p = mesh->parent[size_t(i)]; if (p >= 0 && below_[size_t(p)]) { below_[size_t(i)] = 1; xform& x = bones[size_t(i)]; x.p = c + rotate(q, x.p - c); x.q = q * x.q; } }
}

// Bend a two-part limb so its end lands on the target.
void Actor::reach(int a, int b, int c, vec3 target, vec3 pole) {
  vec3 A = bones[size_t(a)].p, B = bones[size_t(b)].p, C = bones[size_t(c)].p; float l1 = length(B - A), l2 = length(C - B); vec3 d = target - A; float L = clampf(length(d), fabsf(l1 - l2) + 0.01f, (l1 + l2) * 0.9985f); d = normalize(d);
  vec3 side = pole - d * dot(pole, d); if (length2(side) < 1e-6f) side = cross(d, {1, 0, 0}); side = normalize(side);
  float ca = clampf((l1 * l1 + L * L - l2 * l2) / (2 * l1 * L), -1, 1), sa = sqrtf(1 - ca * ca); vec3 knee = A + d * (l1 * ca) + side * (l1 * sa), end = A + d * L;
  turnFrom(a, fromTo(normalize(B - A), normalize(knee - A))); turnFrom(b, fromTo(normalize(bones[size_t(c)].p - bones[size_t(b)].p), normalize(end - bones[size_t(b)].p)));
}

void Actor::pose(float dt) {
  // ---- the clip, in the world
  float hipH = mesh->bindLocal[0].p.y * scale; Pose ps; if (fitted) ps = *fitted; else { sampleClip(*clip_, time, ps); ps.hip = ps.hip * hipH; } quat turn = yawQuat(yaw); vec3 P = pos + rotate(turn, ps.hip); quat Q[NUM_BODY_BONES]; Q[0] = turn * ps.q[0]; for (int i = 1; i < NUM_BODY_BONES; i++) Q[i] = ps.q[i];
  if (fresh_) { offP_ = offPV_ = {}; for (int i = 0; i < NUM_BODY_BONES; i++) { off_[i] = offV_[i] = {}; base_[i] = basePrev_[i] = Q[i]; } baseP_ = basePrevP_ = P; joined_ = false; }
  else if (joined_) {   // a new clip: remember how far we are from it and let that difference melt away
    offP_ = baseP_ - P; offPV_ = clampLen((baseP_ - basePrevP_) * (1 / lastDt_) - vel, 3); for (int i = 0; i < NUM_BODY_BONES; i++) { off_[i] = toRotVec(normalize(base_[i] * conj(Q[i]))); offV_[i] = clampLen(toRotVec(normalize(base_[i] * conj(basePrev_[i]))) * (0.6f / lastDt_), 12); } joined_ = false;
  }
  settle(offP_, offPV_, blendLife, dt); basePrevP_ = baseP_; baseP_ = P + offP_; for (int i = 0; i < NUM_BODY_BONES; i++) { settle(off_[i], offV_[i], blendLife, dt); basePrev_[i] = base_[i]; base_[i] = length2(off_[i]) > 1e-8f ? normalize(fromRotVec(off_[i]) * Q[i]) : Q[i]; } lastDt_ = dt;
  // ---- bones, with the last blow or two still in them
  const float quickDt = quick > 0 ? quick : dt; quat N[NUM_BODY_BONES]; for (int i = 0; i < NUM_BODY_BONES; i++) N[i] = base_[i]; for (int i = 0; i < 15; i++) { const int p = mesh->parent[size_t(i)]; plain[i] = p < 0 ? xform{base_[i], baseP_} : plain[p] * xform{base_[i], mesh->bindLocal[size_t(i)].p * scale}; }
  vec3 hipAt = baseP_; hipAt.y -= sink; blows(N, hipAt, turn, hipH, quickDt, dt);
  for (int i = 0; i < NUM_BONES; i++) { int p = mesh->parent[size_t(i)]; quat q = i < NUM_BODY_BONES ? N[i] : mesh->bindLocal[size_t(i)].q; bones[size_t(i)] = p < 0 ? xform{q, hipAt} : bones[size_t(p)] * xform{q, mesh->bindLocal[size_t(i)].p * scale}; }
  // ---- breathing: the chest lifts, the shoulders follow
  breathT_ += dt * breathRate; float br = sinf(breathT_ * TAU); vec3 r = rotate(yawQuat(yaw), {1, 0, 0}); if (breathDepth > 0.01f) { turnFrom(B_SPINE2, axisAngle(r, -0.035f * breathDepth * br)); turnFrom(B_NECK, axisAngle(r, 0.030f * breathDepth * br)); for (int c : {int(B_L_CLAV), int(B_R_CLAV)}) turnFrom(c, axisAngle(rotate(yawQuat(yaw), {0, 0, 1}), (c == B_L_CLAV ? 1 : -1) * 0.05f * breathDepth * br)); }
  // ---- leaning, straining, turning toward somebody
  if (length2(bend) > 1e-6f) { quat q = fromRotVec(bend * 0.34f); for (int b : {int(B_SPINE), int(B_SPINE1), int(B_SPINE2)}) turnFrom(b, q); }
  // ---- being hit: neck and spine whip and settle
  neck_.step({}, 3.4f, 0.34f, quickDt); spine_.step({}, 2.6f, 0.42f, quickDt); if (length2(spine_.x) > 1e-7f) { quat q = fromRotVec(clampLen(spine_.x, 0.55f) * 0.5f); turnFrom(B_SPINE, q); turnFrom(B_SPINE2, q); } if (length2(neck_.x) > 1e-7f) { quat q = fromRotVec(clampLen(neck_.x, 0.9f) * 0.5f); turnFrom(B_NECK, q); turnFrom(B_HEAD, q); }
  // ---- eyes on something
  if (watching && watching->ok() && !watching->bones.empty()) lookAt = watching->headCenter();
  lookK_ += (look - lookK_) * damp(lookFade, dt); if (lookK_ > 0.01f) {
    quat hf = bones[B_HEAD].q * headFwd_; vec3 f = rotate(hf, {0, 0, 1}), want = normalize(lookAt - bones[B_HEAD].p); if (fresh_) lookDir_ = want; lookDir_ = normalize(lerp(lookDir_, want, damp(9, dt))); float ang = acosf(clampf(dot(f, lookDir_), -1, 1)), lim = 1.05f; quat q = scaleRot(fromTo(f, lookDir_), lookK_ * (ang > lim ? lim / ang * sat((2.6f - ang) / (2.6f - lim)) : 1.0f)); turnFrom(B_NECK, scaleRot(q, 0.45f)); turnFrom(B_HEAD, scaleRot(q, 0.55f));
  }
  neckLimit();
  // ---- hands to where the punch lands
  for (int h = 0; h < 2; h++) if (fistK[h] > 0.005f) { int a = h ? B_R_ARM : B_L_ARM, e = h ? B_R_FORE : B_L_FORE, w = h ? B_R_HAND : B_L_HAND; vec3 to = bones[size_t(w)].p + clampLen(fist[h] - bones[size_t(w)].p, 0.42f) * fistK[h]; vec3 d = normalize(to - bones[size_t(a)].p); float over = length(to - bones[size_t(a)].p) - (length(bones[size_t(e)].p - bones[size_t(a)].p) + length(bones[size_t(w)].p - bones[size_t(e)].p)); if (over > 0) { vec3 ax = cross(bones[size_t(a)].p - bones[B_SPINE].p, d); turnFrom(B_SPINE, fromRotVec(clampLen(ax, 1) * minf(over * 1.6f, 0.35f))); } quat keep = bones[size_t(w)].q; reach(a, e, w, to, bones[size_t(e)].p - bones[size_t(a)].p + vec3{0, -0.05f, 0}); quat fix = normalize(keep * conj(bones[size_t(w)].q)); turnFrom(w, scaleRot(fix, 0.6f)); }
  if (hold && plant < 0.01f) { feetSet_ = false; plantK_ = 0; standing(dt); } else { holding_ = false; feet(dt); }
  // ---- and the shin to where a kick lands
  for (int i = 0; i < 2; i++) if (bootK[i] > 0.005f) { const int T = i ? B_R_THIGH : B_L_THIGH, C = i ? B_R_CALF : B_L_CALF, F = i ? B_R_FOOT : B_L_FOOT; const vec3 knee = bones[size_t(C)].p, ankle = bones[size_t(F)].p, shin = lerp(knee, ankle, 0.72f), to = ankle + clampLen(boot[i] - shin, 0.45f) * bootK[i]; const quat keep = bones[size_t(F)].q; reach(T, C, F, to, knee - (bones[size_t(T)].p + ankle) * 0.5f); turnFrom(F, scaleRot(normalize(keep * conj(bones[size_t(F)].q)), 0.7f)); }
  for (int i = 0; i < 2; i++) shown_[i] = bones[size_t(i ? B_R_FOOT : B_L_FOOT)].p;
  // ---- the belly lags behind the body
  vec3 b = bones[B_SPINE].p; if (!bellySet_ || dt > 0.2f) { bellyWorld_ = b; bellyVel_ = {}; bellySet_ = true; } { int n = 1 + int(dt * 240); float hh = dt / n, w = TAU * 3.1f; for (int i = 0; i < n; i++) { bellyVel_ += ((b - bellyWorld_) * (w * w) - bellyVel_ * (2 * 0.22f * w)) * hh; bellyWorld_ += bellyVel_ * hh; } if (length(bellyWorld_ - b) > 0.35f) { bellyWorld_ = b; bellyVel_ = {}; } }
  faceUpdate(dt); loose.update(bones, *mesh, scale, dt); fresh_ = false;
}

// What being hit adds: how far the reaction clip has moved from where it began, on top of the pose. It comes up at once and goes slowly.
void Actor::blows(quat* q, vec3& hip, quat turn, float hipH, float dt, float own) {
  static const float kShare[NUM_BODY_BONES] = {0, 0.35f, 0.9f, 0.9f, 1, 1, 1, 0.8f, 0.55f, 0.5f, 0.4f, 0.8f, 0.55f, 0.5f, 0.4f};      // pelvis, spine, neck and head, then both arms; the legs only follow
  for (Blow& b : blow_) {
    if (!b.clip) continue; b.t += b.arm < 0 ? dt : own; if (b.t >= b.life) { b.clip = nullptr; continue; }
    const float k = b.weight * smoothstepf(0, 0.045f, b.t) * (1 - smoothstepf(0.40f * b.life, b.life, b.t)); Pose from, now; sampleClip(*b.clip, 0, from); sampleClip(*b.clip, b.t, now);
    const int arm = b.arm ? B_R_CLAV : B_L_CLAV, fingers = b.arm ? B_R_FINGER0 : B_L_FINGER0;
    for (int i = 1; i < NUM_BODY_BONES; i++) {
      const float share = b.arm < 0 ? (i < 15 ? kShare[i] : 0) : (i >= arm && i < arm + 4) || (i >= fingers && i < fingers + 15) ? 1.0f : i < B_NECK ? 0.8f * kShare[i] : 0;
      if (share > 0) q[i] = normalize(q[i] * scaleRot(normalize(conj(from.q[i]) * now.q[i]), k * share)); }
    if (!low) hip += rotate(turn, clampLen(now.hip - from.hip, 0.16f)) * (hipH * k * 0.7f);
  }
}

// A neck only bends so far. Whatever the clip, the blow and the eyes ask for together, the head stays on the man.
void Actor::neckLimit() {
  auto turned = [&](int b) { return normalize(bones[size_t(b)].q * mesh->invBind[size_t(b)].q); };          // how far this bone is from where it is on the resting body
  auto soft = [](float x, float back, float ahead) { const float L = x < 0 ? back : ahead, a = fabsf(x) / L; return a < 0.65f ? x : (x < 0 ? -L : L) * (0.65f + 0.35f * tanhf((a - 0.65f) / 0.35f)); };
  const quat chest = turned(B_SPINE2); const vec3 r = toRotVec(normalize(conj(chest) * turned(B_HEAD))), s{soft(r.x, 0.80f, 0.85f), soft(r.y, 1.25f, 1.25f), soft(r.z, 0.62f, 0.62f)};      // back and forward, round, over to the side
  if (length2(r - s) < 1e-5f) return;
  const quat want = normalize(chest * fromRotVec(s)); turnFrom(B_NECK, scaleRot(normalize(want * conj(turned(B_HEAD))), 0.6f)); turnFrom(B_HEAD, normalize(want * conj(turned(B_HEAD))));
}

void Actor::moveHead(vec3 by) {
  for (int b : {int(B_SPINE1), int(B_NECK)}) { const vec3 arm = headCenter() - bones[size_t(b)].p; turnFrom(b, fromRotVec(clampLen(cross(arm, by) * (0.55f / maxf(length2(arm), 0.01f)), 0.30f))); }
}

void Actor::moveArm(int h, vec3 elbow, vec3 wrist) {
  int a = h ? B_R_ARM : B_L_ARM, e = h ? B_R_FORE : B_L_FORE, w = h ? B_R_HAND : B_L_HAND; quat keep = bones[size_t(w)].q; reach(a, e, w, wrist, elbow - bones[size_t(a)].p); turnFrom(w, normalize(keep * conj(bones[size_t(w)].q)));
}

// The feet go where the clip takes them, but one the clip has standing still stays on its spot in the world, even when the two men sway.
void Actor::standing(float dt) {
  const int T[2] = {B_L_THIGH, B_R_THIGH}, C[2] = {B_L_CALF, B_R_CALF}, F[2] = {B_L_FOOT, B_R_FOOT}; const quat back = conj(yawQuat(yaw)); landed[0] = landed[1] = false;
  for (int i = 0; i < 2; i++) {
    const vec3 want = bones[size_t(F[i])].p + vec3{0, sink, 0}, own = rotate(back, want - pos); if (!holding_) { clipFoot_[i] = own; slide_[i] = fresh_ ? vec3{} : clampLen(flat(shown_[i] - want), 0.25f); slideV_[i] = {}; locked_[i] = false; }
    const float v = length(flat(own - clipFoot_[i])) / dt; clipFoot_[i] = own; const bool down = want.y < 0.115f * scale && v < (locked_[i] ? 0.60f : 0.35f);
    if (down && !locked_[i]) { locked_[i] = true; lock_[i] = flat(want + slide_[i]); } else if (!down) locked_[i] = false;
    if (locked_[i]) { slide_[i] = lock_[i] - flat(want); slideV_[i] = {}; if (length(slide_[i]) > 0.17f) locked_[i] = false; } else settle(slide_[i], slideV_[i], 0.055f, dt);
    if (length2(slide_[i]) < 1e-6f && sink < 1e-3f) continue;
    vec3 hip = bones[size_t(T[i])].p, toe = flat(bones[size_t(F[i] + 1)].p - want), knee = bones[size_t(C[i])].p - (hip + want) * 0.5f, fw = normalize(toe); if (length2(knee) < 0.0009f || dot(knee, fw) < 0) knee += fw * 0.12f;
    quat keep = bones[size_t(F[i])].q; reach(T[i], C[i], F[i], want + slide_[i], knee); turnFrom(F[i], normalize(keep * conj(bones[size_t(F[i])].q)));
  }
  holding_ = true;
}

void Actor::feet(float dt) {
  landed[0] = landed[1] = false;
  plantK_ += (plant - plantK_) * damp(14, dt); if (fresh_) plantK_ = plant; if (plant < 0.01f && plantK_ < 0.03f) { feetSet_ = false; return; }
  const int T[2] = {B_L_THIGH, B_R_THIGH}, C[2] = {B_L_CALF, B_R_CALF}, F[2] = {B_L_FOOT, B_R_FOOT}; vec3 want[2], knee[2]; float wantYaw[2]; quat rot[2];
  for (int i = 0; i < 2; i++) { const xform& a = bones[size_t(F[i])]; vec3 toe = bones[size_t(F[i] + 1)].p - a.p; want[i] = a.p + vec3{0, sink, 0}; wantYaw[i] = yawOf(toe); rot[i] = a.q; vec3 hip = bones[size_t(T[i])].p; knee[i] = bones[size_t(C[i])].p - (hip + a.p) * 0.5f; vec3 fw = yawDir(wantYaw[i]); if (length2(knee[i]) < 0.0009f || dot(knee[i], fw) < 0) knee[i] = knee[i] + fw * 0.12f; }
  if (!feetSet_) { for (int i = 0; i < 2; i++) { foot_[i] = Foot(); foot_[i].pos = flat(fresh_ || length(flat(shown_[i] - want[i])) > 0.3f ? want[i] : shown_[i]); foot_[i].yaw = wantYaw[i]; } feetSet_ = true; }
  float sp = length(flat(vel)), dur = clampf(stepTime - sp * 0.045f, 0.13f, 0.32f); vec3 v = flat(vel);
  float err[2]; for (int i = 0; i < 2; i++) err[i] = length(flat(want[i]) + v * (dur * 0.5f) - foot_[i].pos) + fabsf(wrapPi(wantYaw[i] - foot_[i].yaw)) * 0.16f;
  for (int k = 0; k < 2; k++) { int i = err[0] >= err[1] ? k : 1 - k, o = 1 - i; Foot& f = foot_[i]; if (f.stepping) continue; float gate = sp > 0.3f ? 0.10f : 0.085f; bool other = foot_[o].stepping && foot_[o].s < 0.72f; if ((err[i] > gate && !other) || err[i] > 0.52f) { f.stepping = true; f.s = 0; f.from = f.pos; f.fromYaw = f.yaw; f.dur = maxf(dur, clampf(err[i] * 0.30f, 0.13f, 0.19f)); f.lift = clampf(0.035f + err[i] * 0.13f, 0.03f, 0.10f); } }
  float drop = 0; vec3 shift;
  for (int i = 0; i < 2; i++) {
    Foot& f = foot_[i]; if (f.stepping) { f.s += dt / f.dur; float left = maxf(1 - f.s, 0) * f.dur; f.to = flat(want[i]) + v * (left + dur * 0.5f); f.toYaw = wantYaw[i]; const float u = sat(f.s), e = u * u * u * (u * (u * 6 - 15) + 10); f.pos = lerp(f.from, f.to, e); f.yaw = f.fromYaw + wrapPi(f.toYaw - f.fromYaw) * e; float b = sinf(sat(f.s) * PI); drop = maxf(drop, b * 0.012f); shift += flat(foot_[1 - i].pos - f.pos) * (0.045f * b); if (f.s >= 1) { f.stepping = false; f.s = 1; landed[i] = plantK_ > 0.5f; } }
  }
  if (plantK_ > 0.02f) { vec3 mv = (shift + vec3{0, -drop, 0}) * plantK_; for (auto& b : bones) b.p += mv; }
  for (int i = 0; i < 2; i++) {
    Foot& f = foot_[i]; float up = f.stepping ? sinf(sat(f.s) * PI) * f.lift : 0; vec3 at = {f.pos.x, maxf(want[i].y, 0.07f * scale) + up, f.pos.z}; at = lerp(want[i], at, plantK_); quat r = yawQuat(wrapPi(f.yaw - wantYaw[i]) * plantK_) * rot[i]; if (f.stepping) r = axisAngle(rotate(yawQuat(f.yaw), {1, 0, 0}), 0.35f * sinf(sat(f.s) * PI) * (1 - 1.6f * sat(f.s)) * plantK_) * r;
    // never stretch: let the hips sink a little instead
    float full = length(bones[size_t(C[i])].p - bones[size_t(T[i])].p) + length(bones[size_t(F[i])].p - bones[size_t(C[i])].p); vec3 hip = bones[size_t(T[i])].p; float need = length(at - hip); if (need > full * 0.995f) { vec3 fl = flat(at - hip); float h2 = full * full * 0.99f - dot(fl, fl), h = h2 > 0 ? sqrtf(h2) : 0.3f, dy = clampf((hip.y - at.y) - h, 0, 0.12f); for (auto& b : bones) b.p.y -= dy * plantK_; }
    vec3 pole = rotate(yawQuat(wrapPi(f.yaw - wantYaw[i]) * 0.6f * plantK_), knee[i]); reach(T[i], C[i], F[i], at, pole); turnFrom(F[i], normalize(r * conj(bones[size_t(F[i])].q)));
  }
}

void Actor::faceUpdate(float dt) {
  if (morph_.empty()) return;
  for (int i = 0; i < FACE_COUNT; i++) faceW_[i] += ((i == int(face) ? faceK : 0.0f) - faceW_[i]) * damp(face == FACE_HURT ? 22.0f : 9.0f, dt);
  blinkT_ -= dt; if (blinkT_ < 0) { blinkT_ = 1.6f + fabsf(hash1(int(breathT_ * 977) + seed_)) * 4; blink_ = 1; } blink_ = maxf(blink_ - dt * 6.5f, 0); float bl = blink_ > 0 ? sinf(sat(blink_) * PI) : 0;
  std::fill(morph_.begin(), morph_.end(), 0.0f); float talk = 0; if (visemes) for (int i = 0; i < 15; i++) if (visIdx_[size_t(i)] >= 0) { morph_[size_t(visIdx_[size_t(i)])] = visemes[i]; if (i) talk += visemes[i]; } talk = sat(talk);
  for (auto& sh : shapes_) morph_[size_t(sh.morph)] += faceW_[sh.face] * sh.w * (sh.mouth ? 1 - 0.75f * talk : 1.0f);
  for (int k : lids_) morph_[size_t(k)] = maxf(morph_[size_t(k)], bl); for (int k : jaws_) morph_[size_t(k)] = maxf(morph_[size_t(k)], jaw * (1 - talk)); for (auto& m : morph_) m = sat(m);
}

void Actor::submit(gfx::Frame& f, int key) const {
  if (!ok() || fade <= 0.01f || bones.empty()) return;
  gfx::Person p; p.model = model; p.key = key; p.bones = bones.data(); p.scale = scale; p.morphs = morph_.empty() ? nullptr : morph_.data(); p.tint = tint; p.jiggle = clampLen(bellyWorld_ - bones[B_SPINE].p, 0.05f); p.fade = fade; p.sweat = sweat; p.dust = dust; p.glow = glow; p.wounds = wounds; p.shadow = shadow; f.people.push_back(p);
}
}  // namespace game
