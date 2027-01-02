// Joints. Whatever the clip, a blow, a hit and the ground ask for together: every joint of a man bends only the way one does and only as far, and the joints of a back or a neck share a bend, so that the skin over them keeps its shape.
#include "game/actor.h"
#include "game/ease.h"

namespace game {
namespace {
constexpr int T[2] = {B_L_THIGH, B_R_THIGH}, C[2] = {B_L_CALF, B_R_CALF}, F[2] = {B_L_FOOT, B_R_FOOT};
// A value between two bounds, low below and high above 0: the first two thirds as they are, what is beyond more and more held back.
float kept(float x, float low, float high) { const float L = x < 0 ? -low : high, a = fabsf(x) / L; return a < 0.65f ? x : (x < 0 ? -L : L) * (0.65f + 0.35f * tanhf((a - 0.65f) / 0.35f)); }
quat keptTurn(quat q, float most) { const vec3 r = toRotVec(q); const float a = length(r); return a < 0.65f * most ? q : fromRotVec(r * (kept(a, -most, most) / a)); }
// The turn whose own X lies along x and whose Z is as near z as it can be: how a bone of a leg lies, its hinge along Z.
quat lies(vec3 x, vec3 z) { x = normalize(x); z = normalize(z - x * dot(z, x)); return fromMat3({{x, cross(z, x), z}}); }
float about(quat q, float axis) { return wrapPi(2 * atan2f(axis, q.w)); }
}

quat Actor::turned(int b) const { return normalize(bones[size_t(b)].q * mesh->invBind[size_t(b)].q); }

// From the hips to the chest.
void Actor::backLimit() {
  const quat hips = turned(B_PELVIS), all = normalize(conj(hips) * turned(B_SPINE2)), now = keptTurn(all, 0.82f); const float part[3] = {0.26f, 0.62f, 1.0f}; const int b[3] = {B_SPINE, B_SPINE1, B_SPINE2};
  float worst = 0, was = 0; for (int k = 0; k < 3; k++) { const float a = length(toRotVec(normalize(conj(hips) * turned(b[k])))); worst = maxf(worst, fabsf(a - was)); was = a; } const float w = plantK_ * maxf(smoothstepf(0.30f, 0.42f, worst), length2(toRotVec(normalize(now * conj(all)))) > 1e-5f ? 1.0f : 0.0f); if (w < 0.01f) return;
  for (int k = 0; k < 3; k++) { const quat want = normalize(hips * slerp({}, now, part[k])); turnFrom(b[k], scaleRot(normalize(want * conj(turned(b[k]))), w)); }
}

// A neck only bends so far. Whatever the clip, the blow and the eyes ask for together, the head stays on the man.
void Actor::neckLimit() {
  const quat chest = turned(B_SPINE2); const vec3 r = toRotVec(normalize(conj(chest) * turned(B_HEAD))); vec3 s = man ? vec3{kept(r.x, -0.72f, 0.80f), kept(r.y, -1.0f, 1.0f), kept(r.z, -0.52f, 0.52f)} : vec3{kept(r.x, -0.80f, 0.85f), kept(r.y, -1.25f, 1.25f), kept(r.z, -0.62f, 0.62f)};      // back and forward, round, over to the side
  if (man) { const float a = length(s); if (a > 0.7f) s = s * (kept(a, -1.06f, 1.06f) / a); }
  const quat want = normalize(chest * fromRotVec(s)); if (!man && length2(r - s) < 1e-5f) return;
  if (man) { const quat half = normalize(chest * fromRotVec(s * 0.48f)); const float w = maxf(plantK_, length2(r - s) < 1e-5f ? 0.0f : 1.0f); if (w < 0.01f) return; turnFrom(B_NECK, scaleRot(normalize(half * conj(turned(B_NECK))), w)); }      // both joints of the neck do the same
  else turnFrom(B_NECK, scaleRot(normalize(want * conj(turned(B_HEAD))), 0.6f));
  turnFrom(B_HEAD, normalize(want * conj(turned(B_HEAD))));
}

// How far a shoulder comes up and forward.
void Actor::collarLimit() {
  const quat chest = turned(B_SPINE2);
  for (int i = 0; i < 2; i++) {
    const int c = i ? B_R_CLAV : B_L_CLAV; const float x = i ? -1.0f : 1.0f; const vec3 rest = normalize(restPoint(c + 1) - restPoint(c)), v = rotate(normalize(conj(chest) * turned(c)), rest);
    const float up0 = asinf(clampf(rest.y, -1, 1)), on0 = atan2f(rest.z, x * rest.x), up = asinf(clampf(v.y, -1, 1)) - up0, on = wrapPi(atan2f(v.z, x * v.x) - on0), u = kept(up, -0.14f, 0.34f), o = kept(on, -0.26f, 0.44f); if (fabsf(u - up) + fabsf(o - on) < 1e-3f) continue;
    const vec3 want{x * cosf(up0 + u) * cosf(on0 + o), sinf(up0 + u), cosf(up0 + u) * sinf(on0 + o)}; turnFrom(c, scaleRot(fromTo(rotate(chest, v), rotate(chest, want)), plantK_));
  }
}

// One leg: the ankle there, the foot like this, the knee as near this way as it can. The knee is a hinge; the shin does not turn against the foot, nor the foot fold up or tip over further than one does. stands: it is on the ground, and gives way round its ball. most: how far to the side the knee may go since the last picture, in metres (0: as far as it likes).
void Actor::setLeg(int i, vec3 ankle, vec3 pole, quat foot, quat toes, float stands, float w, float most) {
  const int t = T[i], c = C[i], f = F[i]; const vec3 A = bones[size_t(t)].p; const float l1 = length(bones[size_t(c)].p - A), l2 = length(bones[size_t(f)].p - bones[size_t(c)].p); const quat restC = mesh->invBind[size_t(c)].q, restF = mesh->invBind[size_t(f)].q; const vec3 toe = mesh->bindLocal[size_t(f + 1)].p * scale; const quat foot0 = foot; quat thigh, shin;
  for (int k = 0; k < 4; k++) {
    vec3 d = ankle - A; const float L = clampf(length(d), fabsf(l1 - l2) + 0.01f, (l1 + l2) * 0.9985f); d = normalize(d); vec3 side = pole - d * dot(pole, d); if (length2(side) < 1e-6f) side = cross(d, {1, 0, 0}); side = normalize(side);
    const float ca = clampf((l1 * l1 + L * L - l2 * l2) / (2 * l1 * L), -1, 1), out = l1 * sqrtf(1 - ca * ca);
    if (const vec3 was = shownKnee_[i] - d * dot(shownKnee_[i], d); most > 0 && length2(was) > 2e-4f && out > 0.015f) { const vec3 a = normalize(was); const float by = atan2f(dot(cross(a, side), d), dot(a, side)), far = most / maxf(out, 0.03f); if (fabsf(by) > far) side = rotate(axisAngle(d, by > 0 ? far : -far), a); } const vec3 knee = d * (l1 * ca) + side * (l1 * sqrtf(1 - ca * ca)), hinge = cross(d, side); thigh = lies(knee, hinge); shin = lies(d * L - knee, hinge); if (k == 3) break;
    const quat a = normalize(conj(normalize(shin * restC)) * normalize(foot * restF)); const float yawBy = about(a, a.y); const vec3 tip = toRotVec(normalize(axisAngle({0, 1, 0}, -yawBy) * a)); const float over = yawBy - kept(yawBy, -0.38f, 0.38f); bool more = false;
    if (fabsf(over) > 0.01f) { pole = rotate(axisAngle(d, -over * 0.9f), side); more = true; }
    if (stands > 0.01f) {
      const float fold = minf(maxf(-tip.x - 0.58f, 0), 0.5f) * stands, roll = (tip.z - kept(tip.z, -0.34f, 0.34f)) * stands; if (fold > 0.01f || fabsf(roll) > 0.01f) {
        const quat flatFoot = normalize(foot * restF); const vec3 ball = ankle + rotate(foot, toe), ahead = rotate(flatFoot, {0, 0, 1}), across = rotate(flatFoot, {1, 0, 0}); const quat by = axisAngle(ahead, -roll * 0.8f) * axisAngle(across, fold); foot = normalize(by * foot); toes = normalize(axisAngle(ahead, -roll * 0.8f) * toes); ankle = ball - rotate(foot, toe); more = true; } }
    if (!more) break;
  }
  if (stands > 0.01f && fabsf(dot(foot, foot0)) < 0.99999f) { const float low = soleOf(i, {foot, ankle}, {toes, ankle + rotate(foot, toe)}); if (low < 0) ankle.y -= low * stands; }
  turnFrom(t, scaleRot(normalize(thigh * conj(bones[size_t(t)].q)), w)); turnFrom(c, scaleRot(normalize(shin * conj(bones[size_t(c)].q)), w));
  turnFrom(f, normalize(foot * conj(bones[size_t(f)].q))); turnFrom(f + 1, normalize(toes * conj(bones[size_t(f + 1)].q)));
}
}
