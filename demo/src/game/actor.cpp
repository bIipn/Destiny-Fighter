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

constexpr size_t R_EYE = 53, L_EYE = 54;                       // the bones that the eyeballs hang on, see tools/dfio.py

// Face shapes by feeling: name fragments and strengths, matched against the shapes the mesh carries.
struct FaceKey { Face f; const char* part; float w; };
const FaceKey kFace[] = {
  {FACE_HURT, "BrowDown", 0.9f}, {FACE_HURT, "EyeSquint", 0.9f}, {FACE_HURT, "EyeBlink", 0.60f}, {FACE_HURT, "MouthStretch", 0.9f}, {FACE_HURT, "JawOpen", 0.34f}, {FACE_HURT, "CheekSquint", 0.7f}, {FACE_HURT, "MouthUpperUp", 0.4f}, {FACE_HURT, "MouthLowerDown", 0.35f}, {FACE_HURT, "NoseSneer", 0.6f},
  {FACE_EFFORT, "BrowDown", 0.9f}, {FACE_EFFORT, "EyeSquint", 0.70f}, {FACE_EFFORT, "MouthStretch", 0.7f}, {FACE_EFFORT, "MouthUpperUp", 0.55f}, {FACE_EFFORT, "MouthLowerDown", 0.6f}, {FACE_EFFORT, "NoseSneer", 0.5f},      // clenched teeth, bared
  {FACE_CALM, "EyeSquint", 0.22f}, {FACE_CALM, "BrowDown", 0.30f}, {FACE_CALM, "MouthPress", 0.2f},
  {FACE_LAUGH, "MouthSmile", 1.0f}, {FACE_LAUGH, "JawOpen", 0.50f}, {FACE_LAUGH, "CheekSquint", 0.8f}, {FACE_LAUGH, "EyeSquint", 0.7f}, {FACE_LAUGH, "BrowOuterUp", 0.35f}, {FACE_LAUGH, "MouthUpperUp", 0.35f},
  {FACE_ANGRY, "BrowDown", 1.0f}, {FACE_ANGRY, "NoseSneer", 0.6f}, {FACE_ANGRY, "EyeSquint", 0.35f}, {FACE_ANGRY, "MouthFrown", 0.5f}, {FACE_ANGRY, "MouthPress", 0.4f},
  {FACE_WORRY, "BrowInnerUp", 0.9f}, {FACE_WORRY, "MouthFrown", 0.5f}, {FACE_WORRY, "EyeWide", 0.35f},
  {FACE_JOY, "MouthSmile", 0.85f}, {FACE_JOY, "BrowInnerUp", 0.4f}, {FACE_JOY, "BrowOuterUp", 0.5f}, {FACE_JOY, "EyeSquint", 0.3f}, {FACE_JOY, "JawOpen", 0.42f}, {FACE_JOY, "CheekSquint", 0.7f},
  {FACE_OUT, "EyeBlink", 0.92f}, {FACE_OUT, "JawOpen", 0.28f}};
bool has(const std::string& s, const char* part) { std::string a, b; for (char c : s) a += char(tolower(c)); for (const char* p = part; *p; p++) b += char(tolower(*p)); return a.find(b) != std::string::npos; }
}

bool Actor::create(const char* name, float sc) {
  model = person(name); scale = sc; if (model < 0) return false;
  mesh = &meshOf(model); bones.assign(NUM_BONES, {}); below_.assign(NUM_BONES, 0); static int count = 0; seed_ = ++count; blinkT_ = 1 + fabsf(hash1(seed_ * 7)) * 3;
  Pose b; bindPose(*mesh, b); std::vector<xform> w(NUM_BONES); poseToWorld(*mesh, b, {}, 1, w.data()); headFwd_ = conj(w[B_HEAD].q); thighFwd_[0] = conj(w[B_L_THIGH].q); thighFwd_[1] = conj(w[B_R_THIGH].q); morph_.assign(mesh->morphs.size(), 0.0f);
  visIdx_.assign(15, -1); loose.load((std::string(plat::assetRoot()) + "characters/" + name + ".rig").c_str(), *mesh);
  for (size_t k = 0; k < mesh->morphs.size(); k++) {
    const std::string& n = mesh->morphs[k].name; char vi[8]; for (int i = 0; i < 15; i++) { snprintf(vi, sizeof vi, "VI_%02d", i); if (has(n, vi)) visIdx_[size_t(i)] = int(k); } if (!has(n, "AK_")) continue;
    if (has(n, "EyeBlink")) lids_.push_back(int(k)); if (has(n, "JawOpen")) jaws_.push_back(int(k)); for (auto& f : kFace) if (has(n, f.part)) shapes_.push_back({f.f, int(k), f.w, has(n, "Mouth") || has(n, "Jaw")});
  }
  for (int i = 0; i < 2; i++) {
    const int F = i ? B_R_FOOT : B_L_FOOT; const xform in[2] = {inverse(w[size_t(F)]), inverse(w[size_t(F + 1)])}; float most[2][14]; Sole at[2][14]; for (auto& m : most) for (float& v : m) v = -1e9f;
    for (const Vertex& v : mesh->verts) {
      float k[2] = {}; for (int j = 0; j < 4; j++) if (v.joints[j] == F || v.joints[j] == F + 1) k[v.joints[j] - F] += float(v.weights[j]); const int t = k[1] > k[0]; if (k[t] < 0.5f * (k[0] + k[1]) || k[0] + k[1] <= 0 || k[0] + k[1] < 0.6f * (float(v.weights[0]) + float(v.weights[1]) + float(v.weights[2]) + float(v.weights[3]))) continue;
      const vec3 p{v.pos[0], v.pos[1], v.pos[2]}; for (int d = 0; d < 14; d++) { const vec3 dir = d < 6 ? vec3{d == 0 ? 1.0f : d == 1 ? -1.0f : 0, d == 2 ? 1.0f : d == 3 ? -1.0f : 0, d == 4 ? 1.0f : d == 5 ? -1.0f : 0} : vec3{d & 1 ? 1.0f : -1, d & 2 ? 1.0f : -1, d & 4 ? 1.0f : -1}; const float far = dot(p, dir); if (far > most[t][d]) { most[t][d] = far; at[t][d] = {(in[0] * p) * scale, (in[1] * p) * scale, k[0] / (k[0] + k[1])}; } }
    }
    for (int t = 0; t < 2; t++) for (int d = 0; d < 14; d++) if (most[t][d] > -1e8f) sole_[i].push_back(at[t][d]);
  }
  return true;
}
float Actor::soleOf(int i, const xform& foot, const xform& toes) const { float y = 9; for (const Sole& s : sole_[i]) y = minf(y, lerpf((toes * s.toes).y, (foot * s.foot).y, s.w)); return y; }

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

vec3 Actor::eyeMiddle() const { return (bones[R_EYE].p + bones[L_EYE].p) * 0.5f; }
vec3 Actor::faceDir() const { return rotate(bones[B_HEAD].q * headFwd_, {0, 0, 1}); }
vec3 Actor::restPoint(int b) const { return inverse(mesh->invBind[size_t(b)]).p; }
vec3 Actor::bindPoint(int b, vec3 w) const { vec3 l = rotate(conj(bones[size_t(b)].q), w - bones[size_t(b)].p) * (1.0f / scale); xform bind = inverse(mesh->invBind[size_t(b)]); return bind * l; }

void Actor::turnFrom(int b, quat q) {
  vec3 c = bones[size_t(b)].p; std::fill(below_.begin(), below_.end(), u8(0)); below_[size_t(b)] = 1; bones[size_t(b)].q = q * bones[size_t(b)].q;
  for (int i = b + 1; i < NUM_BONES; i++) { int p = mesh->parent[size_t(i)]; if (b == B_SPINE && (i == B_L_THIGH || i == B_R_THIGH)) continue;        // this skeleton hangs the legs on the spine: a man who bows or is turned by a blow keeps them under him
    if (p >= 0 && below_[size_t(p)]) { below_[size_t(i)] = 1; xform& x = bones[size_t(i)]; x.p = c + rotate(q, x.p - c); x.q = q * x.q; } }
}

// Bend a two-part limb so its end lands on the target.
void Actor::reach(int a, int b, int c, vec3 target, vec3 pole) {
  vec3 A = bones[size_t(a)].p, B = bones[size_t(b)].p, C = bones[size_t(c)].p; float l1 = length(B - A), l2 = length(C - B); vec3 d = target - A; float L = clampf(length(d), fabsf(l1 - l2) + 0.01f, (l1 + l2) * 0.9985f); d = normalize(d);
  vec3 side = pole - d * dot(pole, d); if (length2(side) < 1e-6f) side = cross(d, {1, 0, 0}); side = normalize(side);
  float ca = clampf((l1 * l1 + L * L - l2 * l2) / (2 * l1 * L), -1, 1), sa = sqrtf(1 - ca * ca); vec3 knee = A + d * (l1 * ca) + side * (l1 * sa), end = A + d * L;
  turnFrom(a, fromTo(normalize(B - A), normalize(knee - A))); turnFrom(b, fromTo(normalize(bones[size_t(c)].p - bones[size_t(b)].p), normalize(end - bones[size_t(b)].p)));
}

// Which way a foot points, also when he stands on his toes or the foot hangs: the line from ankle to toes alone turns right round when it passes the vertical, and the knee with it.
static float footYaw(const Mesh& m, int F, quat q) {
  const xform a = inverse(m.invBind[size_t(F)]), b = inverse(m.invBind[size_t(F + 1)]); const vec3 rest = flat(b.p - a.p); const quat r = q * conj(a.q);
  const vec3 fw = rotate(r, length2(rest) > 1e-4f ? normalize(rest) : vec3{0, 0, 1}), up = rotate(r, {0, 1, 0}), way = flat(fw * up.y - up * fw.y); return yawOf(length2(way) > 1e-4f ? way : flat(fw));
}

void Actor::pose(float dt) {
  // ---- the clip, in the world
  float hipH = mesh->bindLocal[0].p.y * scale; Pose ps; if (fitted) ps = *fitted; else { sampleClip(*clip_, time, ps); ps.hip = ps.hip * hipH; } quat turn = yawQuat(yaw); vec3 P = pos + rotate(turn, ps.hip); quat Q[NUM_BODY_BONES]; Q[0] = turn * ps.q[0]; for (int i = 1; i < NUM_BODY_BONES; i++) Q[i] = ps.q[i];
  const bool joined = joined_; xform leg[B_R_TOE + 1]; if (hold) for (int i = 0; i <= B_R_TOE; i++) { const int p = mesh->parent[size_t(i)]; leg[i] = p < 0 ? xform{Q[i], P} : leg[p] * xform{ps.q[i], mesh->bindLocal[size_t(i)].p * scale}; }        // where the clip alone has his legs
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
  neckLimit(); eyes(dt);
  // ---- hands to where the punch lands
  for (int h = 0; h < 2; h++) if (fistK[h] > 0.005f) { int a = h ? B_R_ARM : B_L_ARM, e = h ? B_R_FORE : B_L_FORE, w = h ? B_R_HAND : B_L_HAND; vec3 to = bones[size_t(w)].p + clampLen(fist[h] - bones[size_t(w)].p, 0.42f) * fistK[h]; vec3 d = normalize(to - bones[size_t(a)].p); float over = length(to - bones[size_t(a)].p) - (length(bones[size_t(e)].p - bones[size_t(a)].p) + length(bones[size_t(w)].p - bones[size_t(e)].p)); if (over > 0) { vec3 ax = cross(bones[size_t(a)].p - bones[B_SPINE].p, d); turnFrom(B_SPINE, fromRotVec(clampLen(ax, 1) * minf(over * 1.6f, 0.35f))); } quat keep = bones[size_t(w)].q; reach(a, e, w, to, bones[size_t(e)].p - bones[size_t(a)].p + vec3{0, -0.05f, 0}); quat fix = normalize(keep * conj(bones[size_t(w)].q)); turnFrom(w, scaleRot(fix, 0.6f)); }
  if (hold && plant < 0.01f) { plantK_ = 0; standing(dt, leg, joined); } else feet(dt);
  // ---- and the shin to where a kick lands
  for (int i = 0; i < 2; i++) if (bootK[i] > 0.005f) { const int T = i ? B_R_THIGH : B_L_THIGH, C = i ? B_R_CALF : B_L_CALF, F = i ? B_R_FOOT : B_L_FOOT; const vec3 knee = bones[size_t(C)].p, ankle = bones[size_t(F)].p, shin = lerp(knee, ankle, 0.72f), to = ankle + clampLen(boot[i] - shin, 0.45f) * bootK[i]; const quat keep = bones[size_t(F)].q; reach(T, C, F, to, knee - (bones[size_t(T)].p + ankle) * 0.5f); turnFrom(F, scaleRot(normalize(keep * conj(bones[size_t(F)].q)), 0.7f)); }
  for (int i = 0; i < 2; i++) { const int F = i ? B_R_FOOT : B_L_FOOT; shown_[i] = bones[size_t(F)].p; shownBall_[i] = bones[size_t(F + 1)].p; const vec3 toe = flat(shownBall_[i] - shown_[i]); if (fresh_ || length2(toe) > 0.0036f) shownYaw_[i] = yawOf(toe); }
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

// In a hold the clip says where a foot belongs. One that it has standing still stays on its spot in the world, even when the two men sway.
// When a new clip wants it somewhere else, or the spot has drifted too far off, the foot is picked up and put down there: never dragged. What counts is the ball of the foot: the heel may be up.
void Actor::standing(float dt, const xform* leg, bool joined) {
  const int T[2] = {B_L_THIGH, B_R_THIGH}, C[2] = {B_L_CALF, B_R_CALF}, F[2] = {B_L_FOOT, B_R_FOOT}; const quat back = conj(yawQuat(yaw)); landed[0] = landed[1] = false; const bool first = !holding_; since_ = first || joined ? 0 : since_ + dt;
  vec3 to[2], toe[2]; float toYaw[2], err[2], clear[2]; bool down[2];
  for (int i = 0; i < 2; i++) {
    Foot& f = foot_[i]; to[i] = leg[F[i] + 1].p; toe[i] = bones[size_t(F[i] + 1)].p - bones[size_t(F[i])].p; const vec3 own = rotate(back, to[i] - pos), aims = flat(to[i] - leg[F[i]].p); const float v = first || joined ? 0 : length(flat(own - clipFoot_[i])) / dt; clipFoot_[i] = own; toYaw[i] = length2(aims) > 0.0036f ? yawOf(aims) : shownYaw_[i];
    clear[i] = soleOf(i, leg[F[i]], leg[F[i] + 1]); down[i] = (to[i].y < 0.045f * scale || leg[F[i]].p.y < 0.115f * scale || clear[i] < (low ? 0.035f : 0.012f)) && v < (with_[i] ? 0.35f : low ? 1.6f : 0.60f);
    if (fresh_) { f = Foot(); f.pos = flat(to[i]); f.yaw = toYaw[i]; with_[i] = !down[i]; rise_[i] = riseV_[i] = {}; }
    else if (first || (joined && length(flat(shownBall_[i] - to[i])) > 0.015f)) {       // from where it is now
      const bool air = f.stepping || shownBall_[i].y > 0.07f * scale; f.pos = flat(shownBall_[i]); f.yaw = shownYaw_[i]; with_[i] = false; rise_[i] = {0, shownBall_[i].y - to[i].y, 0}; riseV_[i] = {}; f.stepping = false; if (air) lift(i, to[i], toYaw[i]);
    }
    if (with_[i]) { f.pos = flat(to[i]); f.yaw = toYaw[i]; if (down[i]) with_[i] = false; }
    err[i] = length(flat(to[i]) - f.pos) + fabsf(wrapPi(toYaw[i] - f.yaw)) * 0.10f;
  }
  for (int k = 0; k < 2; k++) {
    const int i = err[0] >= err[1] ? k : 1 - k, o = 1 - i; if (with_[i] || foot_[i].stepping) continue; const bool other = foot_[o].stepping && foot_[o].s < 0.55f;
    const vec3 hip = bones[size_t(T[i])].p, at = vec3{foot_[i].pos.x, to[i].y, foot_[i].pos.z} - toe[i]; const float full = length(bones[size_t(C[i])].p - hip) + length(bones[size_t(F[i])].p - bones[size_t(C[i])].p); const bool shortLeg = err[i] > 0.03f && length(at - hip) > full * 0.99f;
    if (!down[i] && err[i] < 0.015f) { with_[i] = true; continue; }
    if (!down[i] || shortLeg || err[i] > 0.42f || (err[i] > (low ? 0.20f : since_ < 0.35f ? 0.045f : 0.11f) && !other)) lift(i, to[i], toYaw[i]);
  }
  for (int i = 0; i < 2; i++) {
    Foot& f = foot_[i]; float up = 0;
    if (f.stepping) { f.s += dt / f.dur; const float u = sat(f.s), e = u * u * u * (u * (u * 6 - 15) + 10); f.pos = lerp(f.from, flat(to[i]), e); f.yaw = f.fromYaw + wrapPi(toYaw[i] - f.fromYaw) * e; up = sinf(u * PI) * f.lift * (1 - sat(clear[i] / 0.06f)); if (f.s >= 1) { f.stepping = false; f.s = 1; landed[i] = down[i] && !low; with_[i] = !down[i]; } }
    settle(rise_[i], riseV_[i], 0.05f, dt); const float level = length(flat(toe[i])), turn = clampf(wrapPi(f.yaw - yawOf(level > 1e-3f ? flat(toe[i]) : yawDir(f.yaw))), -0.9f, 0.9f) * smoothstepf(0.05f, 0.09f, level); const quat q = yawQuat(turn) * bones[size_t(F[i])].q;
    vec3 at = vec3{f.pos.x, maxf(to[i].y + rise_[i].y, 0) + up, f.pos.z} - rotate(yawQuat(turn), toe[i]); at.y = maxf(at.y, 0.05f * scale);
    const vec3 pole = rotate(yawQuat(turn * 0.5f), bones[size_t(C[i])].p - (bones[size_t(T[i])].p + bones[size_t(F[i])].p) * 0.5f + rotate(bones[size_t(T[i])].q * thighFwd_[i], vec3{0, 0, 0.03f})); reach(T[i], C[i], F[i], at, pole); turnFrom(F[i], normalize(q * conj(bones[size_t(F[i])].q)));
  }
  holding_ = true; feetSet_ = false;
}
void Actor::lift(int i, vec3 to, float toYaw) { Foot& f = foot_[i]; const float far = length(flat(to) - f.pos) + fabsf(wrapPi(toYaw - f.yaw)) * 0.10f; f.from = f.pos; f.fromYaw = f.yaw; f.s = 0; f.dur = clampf(0.11f + far * 0.28f, 0.11f, 0.22f); f.lift = clampf(0.02f + far * 0.16f, 0.02f, 0.085f); f.stepping = true; }

void Actor::feet(float dt) {
  landed[0] = landed[1] = false;
  const bool over = holding_ && !fresh_; holding_ = false; plantK_ += (plant - plantK_) * damp(14, dt); if (fresh_) plantK_ = plant; if (over) plantK_ = 1; if (plant < 0.01f && plantK_ < 0.03f) { feetSet_ = false; return; }
  const int T[2] = {B_L_THIGH, B_R_THIGH}, C[2] = {B_L_CALF, B_R_CALF}, F[2] = {B_L_FOOT, B_R_FOOT}; vec3 want[2], knee[2], toes[2], ball[2]; float wantYaw[2]; quat rot[2];      // he stands on the balls of his feet: a heel may lift, the toes stay where they are
  for (int i = 0; i < 2; i++) { const xform& a = bones[size_t(F[i])]; toes[i] = bones[size_t(F[i] + 1)].p - a.p; want[i] = a.p + vec3{0, sink, 0}; wantYaw[i] = footYaw(*mesh, F[i], a.q); rot[i] = a.q; vec3 hip = bones[size_t(T[i])].p; knee[i] = bones[size_t(C[i])].p - (hip + a.p) * 0.5f; vec3 fw = yawDir(wantYaw[i]); knee[i] += fw * maxf(0.04f - dot(knee[i], fw), 0); ball[i] = flat(want[i] + toes[i]); }
  if (!feetSet_) { for (int i = 0; i < 2; i++) { foot_[i] = Foot(); foot_[i].pos = flat(fresh_ || (!over && length(flat(shown_[i] - want[i])) > 0.3f) ? ball[i] : shownBall_[i]); foot_[i].yaw = over ? shownYaw_[i] : wantYaw[i]; rise_[i] = {0, over ? shown_[i].y - maxf(want[i].y, 0.07f * scale) : 0.0f, 0}; riseV_[i] = {}; } feetSet_ = true; }
  float sp = length(flat(vel)), dur = clampf(stepTime - sp * 0.045f, 0.13f, 0.32f); vec3 v = flat(vel);
  float err[2]; for (int i = 0; i < 2; i++) err[i] = length(ball[i] + v * (dur * 0.5f) - foot_[i].pos) + fabsf(wrapPi(wantYaw[i] - foot_[i].yaw)) * 0.16f;
  for (int k = 0; k < 2; k++) { int i = err[0] >= err[1] ? k : 1 - k, o = 1 - i; Foot& f = foot_[i]; if (f.stepping) continue; float gate = sp > 0.3f ? 0.10f : 0.085f; bool other = foot_[o].stepping && foot_[o].s < 0.72f; if ((err[i] > gate && !other) || err[i] > 0.52f) { f.stepping = true; f.s = 0; f.from = f.pos; f.fromYaw = f.yaw; f.dur = maxf(dur, clampf(err[i] * 0.30f, 0.13f, 0.19f)); f.lift = clampf(0.035f + err[i] * 0.13f, 0.03f, 0.10f); } }
  float drop = 0; vec3 shift;
  for (int i = 0; i < 2; i++) {
    Foot& f = foot_[i]; if (f.stepping) { f.s += dt / f.dur; float left = maxf(1 - f.s, 0) * f.dur; f.to = ball[i] + v * (left + dur * 0.5f); f.toYaw = wantYaw[i]; const float u = sat(f.s), e = u * u * u * (u * (u * 6 - 15) + 10); f.pos = lerp(f.from, f.to, e); f.yaw = f.fromYaw + wrapPi(f.toYaw - f.fromYaw) * e; float b = sinf(sat(f.s) * PI); drop = maxf(drop, b * 0.012f); shift += flat(foot_[1 - i].pos - f.pos) * (0.045f * b); if (f.s >= 1) { f.stepping = false; f.s = 1; landed[i] = plantK_ > 0.5f; } }
  }
  if (plantK_ > 0.02f) { vec3 mv = (shift + vec3{0, -drop, 0}) * plantK_; for (auto& b : bones) b.p += mv; }
  for (int i = 0; i < 2; i++) {
    Foot& f = foot_[i]; const float heel = f.stepping ? 0.35f * sinf(sat(f.s) * PI) * (1 - 1.6f * sat(f.s)) : 0, up = f.stepping ? sinf(sat(f.s) * PI) * f.lift : 0, by = wrapPi(f.yaw - wantYaw[i]) * plantK_; settle(rise_[i], riseV_[i], 0.05f, dt);
    const quat lean = axisAngle(rotate(yawQuat(f.yaw), {1, 0, 0}), heel * plantK_), r = lean * yawQuat(by) * rot[i]; const vec3 toe = rotate(lean * yawQuat(by), toes[i]);
    vec3 at = lerp(want[i], vec3{f.pos.x - toe.x, maxf(want[i].y, 0.07f * scale) + rise_[i].y + up, f.pos.z - toe.z}, plantK_);
    const xform foot{r, at}; at.y += maxf(up * 0.6f - soleOf(i, foot, foot * (inverse(bones[size_t(F[i])]) * bones[size_t(F[i] + 1)])), 0) * plantK_;      // whatever his foot is like, boot, hoof or claw: nothing of it drags while it steps
    // never stretch: let the hips sink a little instead
    float full = length(bones[size_t(C[i])].p - bones[size_t(T[i])].p) + length(bones[size_t(F[i])].p - bones[size_t(C[i])].p); vec3 hip = bones[size_t(T[i])].p; float need = length(at - hip); if (need > full * 0.995f) { vec3 fl = flat(at - hip); float h2 = full * full * 0.99f - dot(fl, fl), h = h2 > 0 ? sqrtf(h2) : 0.3f, dy = clampf((hip.y - at.y) - h, 0, 0.12f); for (auto& b : bones) b.p.y -= dy * plantK_; }
    vec3 pole = rotate(yawQuat(by * 0.6f), knee[i]); reach(T[i], C[i], F[i], at, pole); turnFrom(F[i], normalize(r * conj(bones[size_t(F[i])].q)));
  }
}

// Eyes find somebody before the head does. They are never quite still: they go from one eye of the other to his other eye and his mouth, and now and then away for a moment. The lids go with them.
void Actor::eyes(float dt) {
  const quat hf = bones[B_HEAD].q * headFwd_; float yawTo = 0, up = 0, k = 0;
  if (lookK_ > 0.02f && face != FACE_OUT) {
    const vec3 to = rotate(conj(hf), (watching && !watching->bones.empty() ? watching->eyeMiddle() : lookAt) - eyeMiddle()); yawTo = atan2f(to.x, to.z); up = atan2f(to.y, sqrtf(to.x * to.x + to.z * to.z));
    k = sat(lookK_ * 6) * sat((1.45f - fabsf(yawTo)) / 0.45f);        // behind him or far to the side: he looks where his face points
  }
  const bool stares = face == FACE_ANGRY || face == FACE_CALM || face == FACE_EFFORT || face == FACE_HURT;
  if ((glanceT_ -= dt) < 0 || fresh_) {
    const int n = seed_ * 131 + ++glances_ * 7; const float a = hash1(n), b = hash1(n + 1), c = 0.5f + 0.5f * hash1(n + 2); const bool away = !stares && c > 0.82f && !fresh_;
    glance_ = away ? vec2{a > 0 ? 0.16f + 0.12f * a : -0.16f + 0.12f * a, -0.10f + 0.09f * b} : vec2{0.026f * a, 0.018f * b - 0.006f}; glanceT_ = away ? 0.35f + 0.45f * c : 0.45f + 1.9f * c * c;
  }
  const vec2 want{clampf(yawTo * k + glance_.x, -0.56f, 0.56f), face == FACE_OUT ? 0.25f : clampf(up * k + glance_.y, -0.44f, 0.32f)}; const float go = fresh_ ? 1 : damp(38, dt); gaze_.x += (want.x - gaze_.x) * go; gaze_.y += (want.y - gaze_.y) * go;
  // near to him the two eyes turn in toward each other
  const float near = k > 0 ? length((watching && !watching->bones.empty() ? watching->eyeMiddle() : lookAt) - eyeMiddle()) : 4.0f, in = minf(0.032f * scale / maxf(near, 0.25f), 0.09f) * (k > 0 ? k : 1);
  for (size_t e : {R_EYE, L_EYE}) { const float y = gaze_.x + (e == R_EYE ? in : -in), cp = cosf(gaze_.y); bones[e].q = hf * fromTo({0, 0, 1}, {sinf(y) * cp, sinf(gaze_.y), cosf(y) * cp}) * conj(hf) * bones[e].q; }
  lid_ = sat(-gaze_.y / 0.44f) * 0.5f;
}

// The onlookers carry no face shapes, but jaw, lips, cheeks, brows and lids of their models hang on small bones (55 and up, see tools/dfio.py): enough for a cheer, a wince, a word and a blink.
// Millimetres at full strength: out from the middle, up, forward. pair: this bone is his right one, the next one the left.
struct Tug { size_t bone; bool pair; float cheer[3], wince[3]; };
constexpr Tug kTug[] = {{62, false, {0, 8, 0}, {0, 5, 0}}, {67, true, {2, 7, -1}, {2, 6, 0}}, {69, true, {7, 5, -5}, {7, -2, -5}}, {63, true, {4, 5, 0}, {3, 6, 1}}, {71, true, {2, 6, 2}, {0, 6, 2}},
  {75, true, {0, 6, 0}, {-3, -6, 1}}, {77, false, {0, 3, 0}, {0, -6, 1}}, {78, true, {0, 6, 0}, {-1, -3, 1}}};
constexpr size_t JAW = 55, LOWER_LIP = 59, LOWER_LIDS = 65, UPPER_LIDS = 73;

void Actor::simpleFace(float blink) {
  const float cheer = sat(faceW_[FACE_JOY] + faceW_[FACE_LAUGH]), wince = sat(faceW_[FACE_HURT]); const quat hf = bones[B_HEAD].q * headFwd_; const vec3 side = rotate(hf, {1, 0, 0});
  for (auto& t : kTug) for (size_t i = 0; i < (t.pair ? 2u : 1u); i++) { const float out = i ? 1.0f : -1.0f; vec3 d{out * (t.cheer[0] * cheer + t.wince[0] * wince), t.cheer[1] * cheer + t.wince[1] * wince, t.cheer[2] * cheer + t.wince[2] * wince}; bones[t.bone + i].p += rotate(hf, d * (0.001f * scale)); }
  auto swing = [&](size_t b, vec3 about, float a) { const quat r = axisAngle(side, a); bones[b].p = about + rotate(r, bones[b].p - about); bones[b].q = r * bones[b].q; };
  const float open = maxf(0.22f * cheer * sqrtf(cheer), 0.16f * jaw) + 0.07f * wince; const vec3 hinge = bones[JAW].p; for (size_t b = JAW; b <= LOWER_LIP; b++) swing(b, hinge, open);
  const float shut = sat(maxf(maxf(blink, lid_), maxf(0.75f * wince, 0.2f * cheer))); for (size_t i = 0; i < 2; i++) { const vec3 eye = bones[R_EYE + i].p; swing(UPPER_LIDS + i, eye, 0.75f * shut); swing(LOWER_LIDS + i, eye, -0.16f * shut); }
}

void Actor::faceUpdate(float dt) {
  for (int i = 0; i < FACE_COUNT; i++) faceW_[i] += ((i == int(face) ? faceK : 0.0f) - faceW_[i]) * damp(face == FACE_HURT ? 22.0f : i == FACE_HURT ? 4.5f : 9.0f, dt);      // pain comes at once and stays a moment
  blinkT_ -= dt; if (blinkT_ < 0) { blinkT_ = 1.6f + fabsf(hash1(int(breathT_ * 977) + seed_)) * 4; blink_ = 1; } blink_ = maxf(blink_ - dt * 6.5f, 0); float bl = blink_ > 0 ? sinf(sat(blink_) * PI) : 0;
  if (morph_.empty()) return simpleFace(bl);
  std::fill(morph_.begin(), morph_.end(), 0.0f); float talk = 0; if (visemes) for (int i = 0; i < 15; i++) if (visIdx_[size_t(i)] >= 0) { morph_[size_t(visIdx_[size_t(i)])] = visemes[i]; if (i) talk += visemes[i]; } talk = sat(talk);
  for (auto& sh : shapes_) morph_[size_t(sh.morph)] += faceW_[sh.face] * sh.w * (sh.mouth ? 1 - 0.75f * talk : 1.0f);
  for (int k : lids_) morph_[size_t(k)] = maxf(morph_[size_t(k)], maxf(bl, lid_)); for (int k : jaws_) morph_[size_t(k)] = maxf(morph_[size_t(k)], jaw * (1 - talk)); for (auto& m : morph_) m = sat(m);
}

void Actor::submit(gfx::Frame& f, int key) const {
  if (!ok() || fade <= 0.01f || bones.empty()) return;
  gfx::Person p; p.model = model; p.key = key; p.bones = bones.data(); p.scale = scale; p.morphs = morph_.empty() ? nullptr : morph_.data(); p.tint = tint; p.jiggle = clampLen(bellyWorld_ - bones[B_SPINE].p, 0.05f); p.fade = fade; p.sweat = sweat; p.dust = dust; p.glow = glow; p.wounds = wounds; p.shadow = shadow; f.people.push_back(p);
}
}  // namespace game
