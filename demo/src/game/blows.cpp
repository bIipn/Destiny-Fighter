// What blows do to a body: his own, which he throws with all of it, and the other man's, which go through his head first, then his back, then his knees.
#include <algorithm>
#include "game/actor.h"
#include "game/ease.h"

namespace game {
namespace {
constexpr int JOINT[4] = {B_L_ARM, B_R_ARM, B_L_THIGH, B_R_THIGH}, KNUCKLE[2] = {B_L_FINGER0 + 6, B_R_FINGER0 + 6}; constexpr float FOLDED = 2.35f, STRAIGHT = 0.985f;      // nobody hits with an arm straighter than that, his elbow would not like it
enum Part { NECK, CHEST, WAIST };
// What two parts of a limb bend round. When they are nearly in line only `usual` knows.
vec3 hingeOf(vec3 a, vec3 b, vec3 c, vec3 usual) { const vec3 x = cross(normalize(b - a), normalize(c - b)) + usual * 0.10f; return length2(x) > 1e-8f ? normalize(x) : vec3{1, 0, 0}; }
}

// ---------------------------------------------------------------- his own
Throw Actor::throwOf(const Clip& c, float hit, int limb) const {
  Throw t; t.limb = limb; const bool arm = limb < LEFT_LEG; const size_t J = size_t(JOINT[limb]); std::vector<xform> w(NUM_BONES), was(NUM_BONES), first(NUM_BONES); Pose p;
  sampleClip(c, 0, p); poseToWorld(*mesh, p, {}, scale, first.data()); sampleClip(c, maxf(hit - 0.033f, 0), p); poseToWorld(*mesh, p, {}, scale, was.data()); sampleClip(c, hit, p); poseToWorld(*mesh, p, {}, scale, w.data());
  t.hips = w[B_PELVIS].p; t.back = (w[B_SPINE].p + w[B_SPINE1].p + w[B_SPINE2].p) * (1 / 3.0f); t.joint = w[J].p; t.bend = w[J + 1].p; t.end = w[J + 2].p;
  const vec3 usual = rotate(w[J].q * conj(first[J].q), hingeOf(first[J].p, first[J + 1].p, first[J + 2].p, {})); t.hinge = hingeOf(t.joint, t.bend, t.end, usual); t.axis = rotate(conj(w[J].q), t.hinge);
  if (arm) {                                                                // the hand in line with the forearm
    const size_t K = size_t(KNUCKLE[limb]); t.way = normalize(w[K].p - was[K].p); const quat q = fromTo(normalize(w[K].p - t.end), normalize(t.end - t.bend)); for (size_t b = J + 2; b < NUM_BONES; b++) if (b == J + 2 || (b >= K - 6 && b < K + 9)) w[b] = {normalize(q * w[b].q), t.end + rotate(q, w[b].p - t.end)};
  } else t.way = normalize(lerp(w[J + 1].p, t.end, 0.75f) - lerp(was[J + 1].p, was[J + 2].p, 0.75f));
  const vec3 mid = arm ? w[size_t(KNUCKLE[limb])].p : lerp(t.bend, t.end, 0.74f); float most = 0; for (const Dot& d : dots_[limb]) most = maxf(most, dot(w[size_t(d.bone)] * d.rest - mid, t.way)); t.tip = mid + t.way * most;
  const float a = length(t.bend - t.joint), b = length(t.end - t.bend), L = (arm ? STRAIGHT : 0.99f) * (a + b), is = acosf(clampf(dot(normalize(t.bend - t.joint), normalize(t.end - t.bend)), -1, 1)); t.open = maxf(is - acosf(clampf((L * L - a * a - b * b) / (2 * a * b), -1, 1)), 0);
  for (int i = 0; i < 2; i++) { const size_t F = size_t(i ? B_R_FOOT : B_L_FOOT); t.ball[i] = flat(w[F + 1].p); t.first[i] = flat(first[F + 1].p); t.footYaw[i] = footYaw(i, w[F].q); } return t;
}

// Between which two moments of a clip this foot is off the ground. down: already when it is on its way down and nearly there, so that he can choose where to put it.
void Actor::inAir(const Clip& c, int foot, float hit, float& up, float& down) const {
  std::vector<xform> w(NUM_BONES); Pose p; const size_t F = size_t(foot ? B_R_FOOT : B_L_FOOT); up = down = -1; float rest = -1; for (float t = 0; t <= c.duration(); t += 1 / 60.0f) { sampleClip(c, t, p); poseToWorld(*mesh, p, {}, scale, w.data()); const float ball = w[F + 1].p.y; if (rest < 0) rest = ball; if (soleOf(foot, w[F], w[F + 1]) > (t < hit ? 0.02f : 0.06f) * scale || ball > rest + 0.05f * scale) { if (up < 0) up = t; down = t; } }
}

vec3 Actor::clipPoint(const Clip& c, float t, int b) const {
  Pose p; if (c.loop()) t = fmodf(t, maxf(c.duration(), 0.01f)); sampleClip(c, clampf(t, 0, c.duration()), p); vec3 at; for (int i = b; i > 0; i = mesh->parent[size_t(i)]) at = mesh->bindLocal[size_t(i)].p * scale + (i == b ? vec3{} : rotate(p.q[i], at)); return p.hip * (mesh->bindLocal[0].p.y * scale) + rotate(p.q[0], at);
}

// Where the limb of a blow is, against where the clip and the aim alone would have it.
void Actor::drifts(Thrown& h, quat turn) const {
  const size_t J = size_t(JOINT[h.limb]); const quat in = conj(turn); auto own = [&](vec3 p) { return rotate(in, p - pos); }; Throw t; t.limb = h.limb; t.hips = own(plain[B_PELVIS].p); t.back = own((plain[B_SPINE].p + plain[B_SPINE1].p + plain[B_SPINE2].p) * (1 / 3.0f)); t.joint = own(plain[J].p); t.bend = own(plain[J + 1].p); t.end = t.tip = own(plain[J + 2].p);
  t.hinge = hingeOf(t.joint, t.bend, t.end, rotate(in * plain[J].q, h.hinge)); Steer s = h.s * h.k; s.trunk += rotate(in, bend); h.adrift = bones[J + 2].p - pos - rotate(turn, landsAt(t, s));
}

vec3 Actor::tipOf(int limb, vec3 way) const {
  const bool arm = limb < LEFT_LEG; const size_t J = size_t(JOINT[limb]); const vec3 mid = arm ? bones[size_t(KNUCKLE[limb])].p : lerp(bones[J + 1].p, bones[J + 2].p, 0.74f); float most = 0; for (const Dot& d : dots_[limb]) most = maxf(most, dot(bones[size_t(d.bone)] * d.rest - mid, way)); return mid + way * most;
}

vec3 Actor::skinAt(int part, vec3 inner, vec3 way, bool covered) const {
  float first = -1e9f; auto meets = [&](vec3 p, float wide, float thick) { const vec3 d = p - inner; const float on = -dot(d, way), off2 = length2(d) - on * on; if (off2 < wide * wide) first = maxf(first, on + sqrtf(maxf(thick * thick - off2, 0))); };
  for (const Dot& d : dots_[part]) meets(bones[size_t(d.bone)] * d.rest, 0.036f, 0);
  if (covered) for (int h = 0; h < 2; h++) { for (const Dot& d : dots_[h]) meets(bones[size_t(d.bone)] * d.rest, 0.036f, 0); const vec3 e = bones[size_t(JOINT[h] + 1)].p, x = bones[size_t(JOINT[h] + 2)].p; for (float u : {0.35f, 0.5f, 0.65f, 0.8f, 0.95f}) meets(lerp(e, x, u), 0.05f * scale, 0.04f * scale); }
  return inner - way * (first > -1e8f ? first : 0.08f * scale);
}

vec3 Actor::hinge(int limb) const { const int a = JOINT[limb]; return hingeOf(bones[size_t(a)].p, bones[size_t(a + 1)].p, bones[size_t(a + 2)].p, {}); }
void Actor::swingArm(int side, vec3 turn, float fold) { const int a = JOINT[side]; if (length2(turn) > 1e-8f) turnFrom(a, fromRotVec(turn)); if (fabsf(fold) > 1e-4f) turnFrom(a + 1, fromRotVec(hinge(side) * fold)); }

// The limb's share of an aimed blow. The hips and the back have done theirs already.
void Actor::swingLimb(const Thrown& h, quat turn) {
  const int J = JOINT[h.limb]; turnFrom(J, fromRotVec(rotate(turn, h.s.swing) * h.k)); const vec3 usual = rotate(bones[size_t(J)].q, h.hinge), u = bones[size_t(J)].p, e = bones[size_t(J + 1)].p, o = bones[size_t(J + 2)].p; float fold = h.s.fold * h.k;
  if (h.limb < LEFT_LEG && fold > 0) fold = minf(fold, maxf(FOLDED - acosf(clampf(dot(normalize(e - u), normalize(o - e)), -1, 1)), 0));      // on the way out of his guard the arm is bent as it is: an elbow shuts only so far, and past that the fist would go round the shoulder
  turnFrom(J + 1, fromRotVec(hingeOf(u, e, o, usual) * fold));
  if (h.limb < LEFT_LEG && h.wrist > 0) { const vec3 W = bones[size_t(J + 2)].p; turnFrom(J + 2, scaleRot(fromTo(normalize(bones[size_t(KNUCKLE[h.limb])].p - W), normalize(W - bones[size_t(J + 1)].p)), h.wrist)); }
}

void Actor::moveLimb(int limb, vec3 by) {
  const int a = JOINT[limb], e = a + 1, w = a + 2; const vec3 S = bones[size_t(a)].p, to = bones[size_t(w)].p + by, was = normalize(bones[size_t(w)].p - S); const float all = length(bones[size_t(e)].p - S) + length(bones[size_t(w)].p - bones[size_t(e)].p);
  reach(a, e, w, to, rotate(fromTo(was, normalize(to - S)), bones[size_t(e)].p - S), maxf(limb < LEFT_LEG ? STRAIGHT : 0.99f, length(bones[size_t(w)].p - S) / all));
}

// ---------------------------------------------------------------- the other man's
void Actor::jolt(vec3 v, float in, int part) { Jolt* j = &jolt_[0]; for (Jolt& x : jolt_) if (x.in < j->in) j = &x; *j = {v, in, part}; }
void Actor::take(vec3 head, vec3 back, float knees, float arms) { jolt(head, 0, NECK); jolt(back, 0.030f, CHEST); jolt(back * 0.6f, 0.055f, WAIST); knees_.v += knees * 34; loosen_ = maxf(loosen_, arms); }
void Actor::cover(vec3 push) { cover_.v += push * 30; }

void Actor::jolts(float dt) {
  for (Jolt& j : jolt_) if (j.in >= 0 && (j.in -= dt) < 0) { (j.part == NECK ? neck_ : j.part == CHEST ? chest_ : waist_).v += j.v; j.in = -1; }
  neck_.step({}, 3.4f, 0.36f, dt); spine_.step({}, 2.6f, 0.42f, dt); chest_.step({}, 2.7f, 0.55f, dt); waist_.step({}, 2.3f, 0.65f, dt); cover_.step({}, 3.6f, 0.60f, dt); knees_.step(0, 2.6f, 0.75f, dt); loosen_ *= expf(-3.4f * dt); loose_ += (loosen_ - loose_) * damp(14, dt);
}

// Old clips tip a man over like a plank when he is hit. Here his hips stay over his feet, his back gives only so far, and his neck does the rest.
void Actor::stayUpright(quat turn, float dt) {
  giveK_ += (gives - giveK_) * damp(20, dt); if (upK_ < 0.01f || !stands) return; const Footing& f = *stands; const float g = giveK_ * scale; const vec3 off = flat(bones[B_PELVIS].p - pos) - rotate(turn, flat(f.hips)), back = (soften(off, 0.10f * g) - off) * upK_; if (length2(back) > 1e-7f) for (auto& b : bones) b.p += back;
  const vec3 lean = toRotVec(fromTo(f.back, rotate(conj(turn), normalize(bones[B_NECK].p - bones[B_SPINE].p)))), most{lean.x < 0 ? 0.24f * giveK_ : 0.60f, 0, 0.26f * giveK_}, fix = vec3{soften(lean.x, most.x) - lean.x, 0, soften(lean.z, most.z) - lean.z} * upK_; if (length2(fix) < 1e-6f) return;
  const quat q = fromRotVec(rotate(turn, fix) * 0.5f); turnFrom(B_SPINE, q); turnFrom(B_SPINE1, q); turnFrom(B_NECK, conj(scaleRot(q, 0.5f))); turnFrom(B_HEAD, conj(scaleRot(q, 0.4f)));
}

// Arms that hang for a moment after a hard one, and arms that are pushed against him when he covers up.
void Actor::armsGive(float) {
  for (int h = 0; h < 2; h++) {
    const int a = JOINT[h]; if (loose_ > 0.01f) { const vec3 out = vec3{0, -1, 0} + flat(bones[size_t(a)].p - bones[B_SPINE2].p) * 1.2f; for (int b : {a, a + 1}) turnFrom(b, scaleRot(fromTo(normalize(bones[size_t(b + 1)].p - bones[size_t(b)].p), normalize(b == a ? out : out + yawDir(yaw) * 0.8f)), loose_ * (b == a ? 0.30f : 0.42f))); }      // a forearm that points up falls to the front
    if (length2(cover_.x) > 1e-6f) { const vec3 r = bones[size_t(a + 2)].p - bones[size_t(a)].p; turnFrom(a - 1, fromRotVec(cross(r, cover_.x) * (0.25f / length2(r)))); moveLimb(h, clampLen(cover_.x, 0.09f) * 0.75f); }
  }
}

// However two moves run into each other: a fist goes round his own face, not through it.
void Actor::ownFace(float dt) {
  const quat q = bones[B_HEAD].q * headFwd_; const vec3 mid = bones[B_HEAD].p + rotate(q, skull_);
  for (int h = 0; h < 2; h++) {
    const int a = JOINT[h]; vec3 want; const vec3 W = bones[size_t(a + 2)].p, K = bones[size_t(KNUCKLE[h])].p, E = bones[size_t(a + 1)].p;
    for (int k = 0; k < 3; k++) { const vec3 p = (k == 0 ? lerp(W, K, 1.1f) : k == 1 ? lerp(W, K, 0.4f) : lerp(E, W, 0.72f)) + want, in = rotate(conj(q), p - mid), room = skullR_ + vec3{1, 1, 1} * ((k == 0 ? 0.042f : 0.036f) * scale); const float d = sqrtf(in.x * in.x / (room.x * room.x) + in.y * in.y / (room.y * room.y) + in.z * in.z / (room.z * room.z)); if (d < 1) { const vec3 e{in.x / room.x, in.y / room.y, in.z / room.z}, o = normalize(e + vec3{h ? -0.5f : 0.5f, -0.1f, 0.8f}); const float b = dot(e, o); want += rotate(q, o * (sqrtf(maxf(b * b + 1 - d * d, 0)) - b) * room); }      // out to the front and to its own side, never through
      const vec3 n0 = bones[B_NECK].p, n = bones[B_HEAD].p - n0, off = p - n0 - n * clampf(dot(p - n0, n) / maxf(length2(n), 1e-5f), -0.3f, 1); const float l = length(off), wide = 0.098f * scale; if (l < wide && d >= 1) want += normalize(off * (1 / wide) + rotate(q, {h ? -0.4f : 0.4f, 0, 0.7f})) * (wide - l); }      // and his neck
    want = clampLen(want, 0.16f); if (fresh_) { face_[h] = want; faceV_[h] = {}; } settleTo(face_[h], faceV_[h], want, length2(want) > length2(face_[h]) ? 0.022f : 0.07f, dt); if (length2(want) < 1e-8f && length2(face_[h]) < 1e-6f) continue;
    moveLimb(h, face_[h]);
  }
}
}
