#include "game/actor.h"
#include <algorithm>
#include <cstdio>
#include <cstring>
#include <unordered_map>
#include "anim/skin.h"
#include "game/ease.h"
#include "game/library.h"
#include "platform/platform.h"

namespace game {
namespace {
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
  {FACE_OUT, "EyeBlink", 0.92f}, {FACE_OUT, "JawOpen", 0.28f},
  {FACE_GRIN, "MouthSmile", 0.95f}, {FACE_GRIN, "MouthDimple", 0.5f}, {FACE_GRIN, "CheekSquint", 0.75f}, {FACE_GRIN, "EyeSquint", 0.45f}, {FACE_GRIN, "BrowOuterUp", 0.25f}, {FACE_GRIN, "MouthUpperUp", 0.18f},      // teeth, but the mouth stays shut
  {FACE_ROAR, "JawOpen", 0.95f}, {FACE_ROAR, "MouthStretch", 0.5f}, {FACE_ROAR, "MouthUpperUp", 0.5f}, {FACE_ROAR, "MouthLowerDown", 0.5f}, {FACE_ROAR, "NoseSneer", 0.45f}, {FACE_ROAR, "EyeSquint", 0.5f}, {FACE_ROAR, "CheekSquint", 0.6f},
  {FACE_WONDER, "BrowInnerUp", 0.8f}, {FACE_WONDER, "BrowOuterUp", 0.9f}, {FACE_WONDER, "EyeWide", 0.7f}, {FACE_WONDER, "JawOpen", 0.22f}};
bool has(const std::string& s, const char* part) { std::string a, b; for (char c : s) a += char(tolower(c)); for (const char* p = part; *p; p++) b += char(tolower(*p)); return a.find(b) != std::string::npos; }
}

bool Actor::create(const char* name, float sc) {
  model = person(name); scale = sc; if (model < 0) return false;
  mesh = &meshOf(model); bones.assign(NUM_BONES, {}); below_.assign(NUM_BONES, 0); static int count = 0; seed_ = ++count; blinkT_ = 1 + fabsf(hash1(seed_ * 7)) * 3;
  Pose b; bindPose(*mesh, b); std::vector<xform> w(NUM_BONES); poseToWorld(*mesh, b, {}, 1, w.data()); headFwd_ = conj(w[B_HEAD].q); thighFwd_[0] = conj(w[B_L_THIGH].q); thighFwd_[1] = conj(w[B_R_THIGH].q); morph_.assign(mesh->morphs.size(), 0.0f);
  visIdx_.assign(15, -1); for (int& b : bellyShape_) b = -1; lids_.clear(); jaws_.clear(); eye_.clear(); shapes_.clear(); bellyRest_ = conj(w[B_SPINE].q); loose.load((std::string(plat::assetRoot()) + "characters/" + name + ".rig").c_str(), *mesh);
  for (size_t k = 0; k < mesh->morphs.size(); k++) {
    const std::string& n = mesh->morphs[k].name; char vi[8]; for (int i = 0; i < 15; i++) { snprintf(vi, sizeof vi, "VI_%02d", i); if (has(n, vi)) visIdx_[size_t(i)] = int(k); } for (int i = 0; i < 3; i++) { const char axis[] = {char('X' + i), 0}; if (n.size() > 6 && has(n, (std::string("Belly") + axis).c_str())) bellyShape_[i] = int(k); } if (!has(n, "AK_")) continue;
    if (has(n, "EyeBlink")) { lids_.push_back(int(k)); eye_.push_back(has(n, "Right")); } if (has(n, "JawOpen")) jaws_.push_back(int(k)); for (auto& f : kFace) if (has(n, f.part)) shapes_.push_back({f.f, int(k), f.w, has(n, "Mouth") || has(n, "Jaw")});
  }
  for (int i = 0; i < 2; i++) {
    const int F = i ? B_R_FOOT : B_L_FOOT; const xform in[2] = {inverse(w[size_t(F)]), inverse(w[size_t(F + 1)])}; float most[2][14]; Sole at[2][14]; for (auto& m : most) for (float& v : m) v = -1e9f;
    for (const Vertex& v : mesh->verts) {
      float k[2] = {}; for (int j = 0; j < 4; j++) if (v.joints[j] == F || v.joints[j] == F + 1) k[v.joints[j] - F] += float(v.weights[j]); const int t = k[1] > k[0]; if (k[t] < 0.5f * (k[0] + k[1]) || k[0] + k[1] <= 0 || k[0] + k[1] < 0.6f * (float(v.weights[0]) + float(v.weights[1]) + float(v.weights[2]) + float(v.weights[3]))) continue;
      const vec3 p{v.pos[0], v.pos[1], v.pos[2]}; for (int d = 0; d < 14; d++) { const vec3 dir = d < 6 ? vec3{d == 0 ? 1.0f : d == 1 ? -1.0f : 0, d == 2 ? 1.0f : d == 3 ? -1.0f : 0, d == 4 ? 1.0f : d == 5 ? -1.0f : 0} : vec3{d & 1 ? 1.0f : -1, d & 2 ? 1.0f : -1, d & 4 ? 1.0f : -1}; const float far = dot(p, dir); if (far > most[t][d]) { most[t][d] = far; at[t][d] = {(in[0] * p) * scale, (in[1] * p) * scale, k[0] / (k[0] + k[1])}; } }
    }
    for (int t = 0; t < 2; t++) for (int d = 0; d < 14; d++) if (most[t][d] > -1e8f) sole_[i].push_back(at[t][d]);
  }
  landing(w); return true;
}
// The skin that lands blows and the skin that takes them, a dot for every two or three centimetres, and the size of his head.
void Actor::landing(const std::vector<xform>& w) {
  std::vector<u8> use(mesh->verts.size(), 1); for (auto& s : mesh->subs) for (const char* n : {"hair", "beard", "eye", "teeth", "lash", "brow", "tongue", "cap", "hat"}) if (s.material.find(n) != std::string::npos) for (u32 i = 0; i < s.count; i++) use[mesh->indices[s.first + i]] = 0;
  std::vector<vec3> head; struct Cell { float far; Dot d; }; std::unordered_map<u32, Cell> cells[8];
  for (size_t i = 0; i < mesh->verts.size(); i++) {
    if (!use[i]) continue; const Vertex& v = mesh->verts[i]; int k = 0; for (int j = 1; j < 4; j++) if (v.weights[j] > v.weights[k]) k = j; int b = v.joints[k]; const vec3 p{v.pos[0], v.pos[1], v.pos[2]};
    const int part = b == B_L_HAND || (b >= B_L_FINGER0 && b < B_R_FINGER0) ? LEFT_ARM : b == B_R_HAND || (b >= B_R_FINGER0 && b < B_FACE0) ? RIGHT_ARM : b == B_HEAD || b >= B_FACE0 ? HEAD : b == B_L_THIGH || b == B_L_CALF ? LEFT_LEG_ALL : b == B_R_THIGH || b == B_R_CALF ? RIGHT_LEG_ALL : b <= B_NECK || b == B_L_CLAV || b == B_R_CLAV ? TRUNK : -1; if (part < 0) continue;
    if (part == HEAD) { head.push_back(rotate(conj(w[B_HEAD].q * headFwd_), p - w[B_HEAD].p) * scale); b = B_HEAD; }
    const Dot d{b, (inverse(w[size_t(b)]) * p) * scale}; const float cell = part <= RIGHT_ARM || part == HEAD ? 0.02f : 0.03f, far = part == TRUNK ? length(flat(p - w[size_t(b)].p)) : length(d.rest); const u32 key = u32(b) << 24 | u32(int(floorf(p.x / cell)) & 255) << 16 | u32(int(floorf(p.y / cell)) & 255) << 8 | u32(int(floorf(p.z / cell)) & 255);
    auto put = [&](int to) { const auto at = cells[to].find(key); if (at == cells[to].end()) cells[to][key] = {far, d}; else if (far > at->second.far) at->second = {far, d}; };
    put(part); if ((b == B_L_CALF || b == B_R_CALF) && fabsf(length(d.rest) - 0.74f * scale * length(w[size_t(b + 1)].p - w[size_t(b)].p)) < 0.07f) put(b == B_L_CALF ? LEFT_LEG : RIGHT_LEG);      // the part of a shin that one kicks with
  }
  for (int i = 0; i < 8; i++) for (auto& c : cells[i]) dots_[i].push_back(c.second.d);
  if (head.size() > 30) { vec3 lo, hi; for (int a = 0; a < 3; a++) { std::vector<float> x; for (const vec3& h : head) if (a == 1 || h.y > 0.0f) x.push_back(h[a]); std::sort(x.begin(), x.end()); lo[a] = x[x.size() / 50]; hi[a] = x[x.size() - 1 - x.size() / 50]; } skull_ = (lo + hi) * 0.5f; skullR_ = vmax((hi - lo) * 0.5f, vec3{1, 1, 1} * (0.06f * scale));
    std::vector<float> jaw; for (const vec3& h : head) if (const vec3 d = h - skull_; d.z > 0 && d.y < 0) jaw.push_back(length(vec3{d.x / skullR_.x, d.y / skullR_.y, d.z / skullR_.z})); if (jaw.size() > 20) { std::sort(jaw.begin(), jaw.end()); skullR_ = skullR_ * clampf(jaw[jaw.size() * 9 / 10], 1, 1.25f); } }      // a face is broader at the jaw than an egg is
}

void Actor::snap() { loose.forget(); fresh_ = true; feetSet_ = holding_ = false; bellySet_ = false; neck_ = spine_ = chest_ = waist_ = cover_ = Spring3(); knees_ = Spring1(); loose_ = loosen_ = upK_ = 0; lookK_ = 0; bend = {}; sink = 0; for (auto& b : blow_) b.clip = nullptr; for (auto& j : jolt_) j.in = -1; for (auto& t : thrown) t = Thrown(); for (auto& f : face_) f = {}; }
float Actor::melts(float t) const { const float y = 1.386294f / (maxf(offLifeP_, maxf(offLife_[0], offLife_[B_SPINE1])) + 1e-5f); return (1 + y * (joinT_ + t)) * expf(-y * t) / (1 + y * joinT_); }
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
void Actor::reach(int a, int b, int c, vec3 target, vec3 pole, float most) {
  vec3 A = bones[size_t(a)].p, B = bones[size_t(b)].p, C = bones[size_t(c)].p; float l1 = length(B - A), l2 = length(C - B); vec3 d = target - A; float L = clampf(length(d), fabsf(l1 - l2) + 0.01f, (l1 + l2) * most); d = normalize(d);
  vec3 side = pole - d * dot(pole, d); if (length2(side) < 1e-6f) side = cross(d, {1, 0, 0}); side = normalize(side);
  float ca = clampf((l1 * l1 + L * L - l2 * l2) / (2 * l1 * L), -1, 1), sa = sqrtf(1 - ca * ca); vec3 knee = A + d * (l1 * ca) + side * (l1 * sa), end = A + d * L;
  turnFrom(a, fromTo(normalize(B - A), normalize(knee - A))); turnFrom(b, fromTo(normalize(bones[size_t(c)].p - bones[size_t(b)].p), normalize(end - bones[size_t(b)].p)));
}

void Actor::pose(float dt) {
  // ---- the clip, in the world
  float hipH = mesh->bindLocal[0].p.y * scale; Pose ps; if (fitted) ps = *fitted; else { sampleClip(*clip_, time, ps); ps.hip = ps.hip * hipH; } quat turn = yawQuat(yaw); vec3 P = pos + rotate(turn, ps.hip); quat Q[NUM_BODY_BONES]; Q[0] = turn * ps.q[0]; for (int i = 1; i < NUM_BODY_BONES; i++) Q[i] = ps.q[i];
  const bool joined = joined_; xform leg[B_R_TOE + 1]; if (hold) for (int i = 0; i <= B_R_TOE; i++) { const int p = mesh->parent[size_t(i)]; leg[i] = p < 0 ? xform{Q[i], P} : leg[p] * xform{ps.q[i], mesh->bindLocal[size_t(i)].p * scale}; }        // where the clip alone has his legs
  if (fresh_) { offP_ = offPV_ = {}; for (int i = 0; i < NUM_BODY_BONES; i++) { off_[i] = offV_[i] = {}; base_[i] = basePrev_[i] = Q[i]; } baseP_ = basePrevP_ = P; joined_ = false; }
  else if (joined_) {   // a new clip: remember how far we are from it and let that difference melt away
    offP_ = baseP_ - P; offPV_ = clampLen((baseP_ - basePrevP_) * (1 / lastDt_) - vel, 3); for (int i = 0; i < NUM_BODY_BONES; i++) { off_[i] = toRotVec(normalize(base_[i] * conj(Q[i]))); offV_[i] = clampLen(toRotVec(normalize(base_[i] * conj(basePrev_[i]))) * (0.6f / lastDt_), 12); } joined_ = false;
    offLifeP_ = maxf(blendLife, fitted ? 0 : 0.19f * length(offP_)); for (int i = 0; i < NUM_BODY_BONES; i++) offLife_[i] = fitted ? blendLife : i >= B_L_ARM && i <= B_R_HAND && i != B_R_CLAV ? 0.7f * blendLife : maxf(blendLife, 0.085f * length(off_[i]));      // a body has weight: the further it is from where the new clip wants it, the longer it takes; an arm is quick
  }
  // ...and when the new clip has shown how fast it sets off, he does not set off like that from one picture to the next (somebody who is hit does)
  if (starts_ && dt > 0.004f && !fitted) { const float own = 1 - sat(upright); offPV_ -= clampLen((P - pos - clipHip_) * (own / dt), 4); for (int i = 0; i < NUM_BODY_BONES; i++) offV_[i] -= clampLen(toRotVec(normalize(Q[i] * conj(clipQ_[i]))) * (own / dt), 20); }
  starts_ = joined && !fresh_; if (starts_) { clipHip_ = P - pos; for (int i = 0; i < NUM_BODY_BONES; i++) clipQ_[i] = Q[i]; }
  settle(offP_, offPV_, offLifeP_, dt); basePrevP_ = baseP_; baseP_ = P + offP_; for (int i = 0; i < NUM_BODY_BONES; i++) { settle(off_[i], offV_[i], offLife_[i], dt); basePrev_[i] = base_[i]; base_[i] = length2(off_[i]) > 1e-8f ? normalize(fromRotVec(off_[i]) * Q[i]) : Q[i]; } lastDt_ = dt;
  // ---- bones, with the last blow or two still in them
  const float quickDt = quick > 0 ? quick : dt; quat N[NUM_BODY_BONES]; for (int i = 0; i < NUM_BODY_BONES; i++) N[i] = base_[i]; for (int i = 0; i <= B_R_TOE; i++) { const int p = mesh->parent[size_t(i)]; plain[i] = p < 0 ? xform{base_[i], baseP_} : plain[p] * xform{base_[i], mesh->bindLocal[size_t(i)].p * scale}; }
  joinT_ = joined ? 0 : joinT_ + dt; for (Thrown& h : thrown) if (h.k > 0 && h.limb >= 0) { const int end = (h.limb < LEFT_LEG ? (h.limb == LEFT_ARM ? B_L_ARM : B_R_ARM) : (h.limb == LEFT_LEG ? B_L_THIGH : B_R_THIGH)) + 2; vec3 at{0, 0, 0}; for (int b = end; b >= 0; b = mesh->parent[size_t(b)]) at = mesh->parent[size_t(b)] < 0 ? P + rotate(Q[b], at) : mesh->bindLocal[size_t(b)].p * scale + rotate(Q[b], at); h.late = plain[end].p - at; }      // how far the last clip still holds back the fist
  jolts(quickDt); upK_ += (upright - upK_) * damp(25, dt); vec3 hipAt = baseP_, lean = bend; hipAt.y -= sink + knees_.x; blows(N, hipAt, turn, hipH, quickDt, dt);
  for (const Thrown& h : thrown) if (h.k > 0) { hipAt += rotate(turn, h.s.shift) * h.k; N[0] = yawQuat(h.s.hips * h.k) * N[0]; lean += rotate(turn, h.s.trunk) * h.k; }      // a blow of his own: hips and back help to get it there
  for (int i = 0; i < NUM_BONES; i++) { int p = mesh->parent[size_t(i)]; quat q = i < NUM_BODY_BONES ? N[i] : mesh->bindLocal[size_t(i)].q; bones[size_t(i)] = p < 0 ? xform{q, hipAt} : bones[size_t(p)] * xform{q, mesh->bindLocal[size_t(i)].p * scale}; }
  // ---- breathing: the chest lifts, the shoulders follow
  breathT_ += dt * breathRate; float br = sinf(breathT_ * TAU); vec3 r = rotate(yawQuat(yaw), {1, 0, 0}); if (breathDepth > 0.01f) { turnFrom(B_SPINE2, axisAngle(r, -0.035f * breathDepth * br)); turnFrom(B_NECK, axisAngle(r, 0.030f * breathDepth * br)); for (int c : {int(B_L_CLAV), int(B_R_CLAV)}) turnFrom(c, axisAngle(rotate(yawQuat(yaw), {0, 0, 1}), (c == B_L_CLAV ? 1 : -1) * 0.05f * breathDepth * br)); }
  // ---- leaning, straining, turning toward somebody
  stayUpright(turn, dt); if (length2(lean) > 1e-6f) { quat q = fromRotVec(lean * (1 / 3.0f)); for (int b : {int(B_SPINE), int(B_SPINE1), int(B_SPINE2)}) turnFrom(b, q); }
  for (const Thrown& h : thrown) if (h.k > 0 && h.limb >= 0 && h.limb < LEFT_LEG) { const quat q = fromRotVec(rotate(turn, h.s.trunk) * (-0.38f * h.k)); turnFrom(B_NECK, q); turnFrom(B_HEAD, q); }      // and his eyes stay on the other man
  // ---- being hit: neck and spine whip and settle
  if (length2(spine_.x) > 1e-7f) { quat q = fromRotVec(clampLen(spine_.x, 0.55f) * 0.5f); turnFrom(B_SPINE, q); turnFrom(B_SPINE2, q); } if (length2(waist_.x) > 1e-7f) turnFrom(B_SPINE, fromRotVec(soften(waist_.x, 0.30f))); if (length2(chest_.x) > 1e-7f) { quat q = fromRotVec(soften(chest_.x, 0.40f) * 0.5f); turnFrom(B_SPINE1, q); turnFrom(B_SPINE2, q); } if (length2(neck_.x) > 1e-7f) { quat q = fromRotVec(clampLen(neck_.x, 0.9f) * 0.5f); turnFrom(B_NECK, q); turnFrom(B_HEAD, q); }
  if (man && plantK_ > 0.01f) { backLimit(); collarLimit(); }
  // ---- eyes on something
  if (watching && watching->ok() && !watching->bones.empty()) lookAt = watching->headCenter();
  lookK_ += (look - lookK_) * damp(lookFade, dt); if (lookK_ > 0.01f) {
    quat hf = bones[B_HEAD].q * headFwd_; vec3 f = rotate(hf, {0, 0, 1}), want = normalize(lookAt - bones[B_HEAD].p); if (fresh_) lookDir_ = want; lookDir_ = normalize(lerp(lookDir_, want, damp(9, dt))); float ang = acosf(clampf(dot(f, lookDir_), -1, 1)), lim = 1.05f; quat q = scaleRot(fromTo(f, lookDir_), lookK_ * (ang > lim ? lim / ang * sat((2.6f - ang) / (2.6f - lim)) : 1.0f)); turnFrom(B_NECK, scaleRot(q, 0.45f)); turnFrom(B_HEAD, scaleRot(q, 0.55f));
  }
  neckLimit(); eyes(dt);
  // ---- feet, then hands: to where a punch lands, and out of his own face
  for (const Thrown& h : thrown) if (h.k > 0 && h.limb >= LEFT_LEG) swingLimb(h, turn);
  if (hold && plant < 0.01f) { plantK_ = 0; standing(dt, leg, joined); } else feet(dt);
  for (const Thrown& h : thrown) if (h.k > 0 && h.limb >= 0 && h.limb < LEFT_LEG) swingLimb(h, turn);
  for (int h = 0; h < 2; h++) if (fistK[h] > 0.005f) { int a = h ? B_R_ARM : B_L_ARM, e = h ? B_R_FORE : B_L_FORE, w = h ? B_R_HAND : B_L_HAND; vec3 to = bones[size_t(w)].p + clampLen(fist[h] - bones[size_t(w)].p, 0.42f) * fistK[h]; vec3 d = normalize(to - bones[size_t(a)].p); float over = length(to - bones[size_t(a)].p) - (length(bones[size_t(e)].p - bones[size_t(a)].p) + length(bones[size_t(w)].p - bones[size_t(e)].p)); if (over > 0) { vec3 ax = cross(bones[size_t(a)].p - bones[B_SPINE].p, d); turnFrom(B_SPINE, fromRotVec(clampLen(ax, 1) * minf(over * 1.6f, 0.35f))); } quat keep = bones[size_t(w)].q; reach(a, e, w, to, bones[size_t(e)].p - bones[size_t(a)].p + vec3{0, -0.05f, 0}); quat fix = normalize(keep * conj(bones[size_t(w)].q)); turnFrom(w, scaleRot(fix, 0.6f)); }
  if (thrown[0].k > 0 && thrown[0].limb >= 0) drifts(thrown[0], turn); armsGive(dt); if (!fitted) ownFace(dt);
  for (int i = 0; i < 2; i++) { const int F = i ? B_R_FOOT : B_L_FOOT; shown_[i] = bones[size_t(F)].p; const vec3 ball = bones[size_t(F + 1)].p; if (dt > 0.004f) ballV_[i] = fresh_ ? vec3{} : (ball - shownBall_[i]) * (1 / dt); shownBall_[i] = ball; shownFoot_[i] = bones[size_t(F)].q; shownKnee_[i] = bones[size_t(F - 1)].p - (bones[size_t(F - 2)].p + bones[size_t(F)].p) * 0.5f; const vec3 toe = flat(shownBall_[i] - shown_[i]); if (fresh_ || length2(toe) > 0.0036f) shownYaw_[i] = yawOf(toe); }
  // ---- the belly lags behind the body. A body with shapes for it swings heavier, and only when he speeds up, lands or is hit, not because he walks
  vec3 b = bones[B_SPINE].p; const bool heavy = bellyShape_[0] >= 0; if (!bellySet_ || dt > 0.2f) { bellyWorld_ = bellyWas_ = b; bellyVel_ = {}; bellySet_ = true; } { int n = 1 + int(dt * 240); float hh = dt / n, w = TAU * (heavy ? 3.5f : 3.1f), z = heavy ? 0.24f : 0.22f; const vec3 goes = heavy ? (b - bellyWas_) * (1 / dt) : vec3{}; for (int i = 0; i < n; i++) { const vec3 to = heavy ? lerp(bellyWas_, b, float(i + 1) / float(n)) : b; bellyVel_ += ((to - bellyWorld_) * (w * w) - (bellyVel_ - goes) * (2 * z * w)) * hh; bellyWorld_ += bellyVel_ * hh; } bellyWas_ = b; if (length(bellyWorld_ - b) > 0.35f) { bellyWorld_ = b; bellyVel_ = {}; } }
  faceUpdate(dt); loose.update(bones, *mesh, scale, dt); fresh_ = false;
  if (heavy) { const vec3 o = rotate(conj(bones[B_SPINE].q * bellyRest_), bellyWorld_ - b) * (100 / scale); const float v[] = {o.x, o.y, o.z}; for (int i = 0; i < 3; i++) if (bellyShape_[i] >= 0) morph_[size_t(bellyShape_[i])] = v[i] * 3.0f / (3.0f + fabsf(v[i])); }      // in centimetres, along his own left, up and ahead
  // ---- a fight asks for these anew for every picture; without one they melt away
  for (Thrown& h : thrown) { h.k *= expf(-13 * dt); h.wrist *= expf(-13 * dt); if (h.k < 0.004f) h.k = 0; } for (Tread& t : tread) t = {}; stands = nullptr; brace = due = {}; upright = 0;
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

void Actor::moveHead(vec3 by) {
  for (int b : {int(B_SPINE1), int(B_NECK)}) { const vec3 arm = headCenter() - bones[size_t(b)].p; turnFrom(b, fromRotVec(clampLen(cross(arm, by) * (0.55f / maxf(length2(arm), 0.01f)), 0.30f))); }
}

void Actor::moveArm(int h, vec3 elbow, vec3 wrist) {
  int a = h ? B_R_ARM : B_L_ARM, e = h ? B_R_FORE : B_L_FORE, w = h ? B_R_HAND : B_L_HAND; quat keep = bones[size_t(w)].q; reach(a, e, w, wrist, elbow - bones[size_t(a)].p); turnFrom(w, normalize(keep * conj(bones[size_t(w)].q)));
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
  for (size_t i = 0; i < 2; i++) { const float shut = sat(maxf(maxf(maxf(blink, lid_), lids[1 - i]), maxf(0.75f * wince, 0.2f * cheer))); const vec3 eye = bones[R_EYE + i].p; swing(UPPER_LIDS + i, eye, 0.75f * shut); swing(LOWER_LIDS + i, eye, -0.16f * shut); }
}

void Actor::faceUpdate(float dt) {
  for (int i = 0; i < FACE_COUNT; i++) faceW_[i] += ((i == int(face) ? faceK : 0.0f) - faceW_[i]) * damp(face == FACE_HURT ? 22.0f : i == FACE_HURT ? 4.5f : 9.0f, dt);      // pain comes at once and stays a moment
  blinkT_ -= dt; if (blinkT_ < 0) { blinkT_ = 1.6f + fabsf(hash1(int(breathT_ * 977) + seed_)) * 4; blink_ = 1; } blink_ = maxf(blink_ - dt * 6.5f, 0); float bl = blink_ > 0 ? sinf(sat(blink_) * PI) : 0;
  if (morph_.empty()) return simpleFace(bl);
  std::fill(morph_.begin(), morph_.end(), 0.0f); float talk = 0; if (visemes) for (int i = 0; i < 15; i++) if (visIdx_[size_t(i)] >= 0) { morph_[size_t(visIdx_[size_t(i)])] = visemes[i]; if (i) talk += visemes[i]; } talk = sat(talk);
  for (auto& sh : shapes_) morph_[size_t(sh.morph)] += faceW_[sh.face] * sh.w * (sh.mouth ? 1 - 0.75f * talk : 1.0f);
  for (size_t i = 0; i < lids_.size(); i++) { float& m = morph_[size_t(lids_[i])]; m = maxf(m, maxf(maxf(bl, lid_), lids[eye_[i]])); } for (int k : jaws_) morph_[size_t(k)] = maxf(morph_[size_t(k)], jaw * (1 - talk)); for (auto& m : morph_) m = sat(m);
}

void Actor::submit(gfx::Frame& f, int key) const {
  if (!ok() || fade <= 0.01f || bones.empty()) return;
  gfx::Person p; p.model = model; p.key = key; p.bones = bones.data(); p.scale = scale; p.morphs = morph_.empty() ? nullptr : morph_.data(); p.tint = tint; if (bellyShape_[0] < 0) p.jiggle = clampLen(bellyWorld_ - bones[B_SPINE].p, 0.05f); p.fade = fade; p.sweat = sweat; p.dust = dust; p.glow = glow; p.aura = aura; p.wounds = wounds; p.shadow = shadow; f.people.push_back(p);
}
}  // namespace game
