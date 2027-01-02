#include "game/aim.h"
#include "game/ease.h"

namespace game {
namespace {
struct Give { float easy, least, most; };                                   // what he does without thinking about it, and how far he can go: metres or radians
constexpr int PARTS = 11;
constexpr float BENT = 2.09f;
constexpr Give kArm[PARTS] = {{0.040f, -0.10f, 0.10f}, {0.065f, -0.16f, 0.06f}, {0.100f, -0.12f, 0.24f}, {0.09f, -0.25f, 0.25f},      // hips aside, up, ahead, turned: his feet go along
  {0.08f, -0.22f, 0.20f}, {0.10f, -0.26f, 0.26f}, {0.04f, -0.12f, 0.12f},                                                                // his back forward, round, over to the side
  {0.13f, -0.55f, 0.55f}, {0.11f, -0.40f, 0.40f}, {0.11f, -0.40f, 0.40f}, {0.12f, -1.0f, 1.0f}};                                          // the limb in the shoulder, and the elbow
constexpr Give kLeg[PARTS] = {{0.030f, -0.07f, 0.07f}, {0.035f, -0.07f, 0.04f}, {0.050f, -0.10f, 0.10f}, {0.12f, -0.35f, 0.35f},
  {0, 0, 0}, {0, 0, 0}, {0, 0, 0}, {0.16f, -0.50f, 0.50f}, {0.12f, -0.40f, 0.40f}, {0.14f, -0.45f, 0.45f}, {0.15f, -0.5f, 0.8f}};      // what his back does moves no leg

Steer steerOf(const float* p) { return {{p[0], p[1], p[2]}, {p[4], p[5], p[6]}, {p[7], p[8], p[9]}, p[3], p[10]}; }

// The smallest answer to three equations: A is symmetric.
vec3 solve(const float (&a)[6], vec3 b) {      // xx xy xz yy yz zz
  const float c0 = a[3] * a[5] - a[4] * a[4], c1 = a[2] * a[4] - a[1] * a[5], c2 = a[1] * a[4] - a[2] * a[3], d = a[0] * c0 + a[1] * c1 + a[2] * c2; if (fabsf(d) < 1e-20f) return {};
  const float c3 = a[0] * a[5] - a[2] * a[2], c4 = a[1] * a[2] - a[0] * a[4], c5 = a[0] * a[3] - a[1] * a[1]; return vec3{c0 * b.x + c1 * b.y + c2 * b.z, c1 * b.x + c3 * b.y + c4 * b.z, c2 * b.x + c4 * b.y + c5 * b.z} * (1 / d);
}
}

vec3 landsAt(const Throw& t, const Steer& s) {
  const bool arm = t.limb < LEFT_LEG; const quat h = yawQuat(s.hips), b = fromRotVec(s.trunk), w = fromRotVec(s.swing), all = w * (arm ? b * h : h); const vec3 hips = t.hips + s.shift, back = hips + rotate(h, t.back - t.hips);
  auto at = [&](vec3 p) { const vec3 q = hips + rotate(h, p - t.hips); return arm ? back + rotate(b, q - back) : q; };
  const vec3 J = at(t.joint), E = J + rotate(all, t.bend - t.joint), T = J + rotate(all, t.tip - t.joint); return E + rotate(fromRotVec(rotate(all, t.hinge) * s.fold), T - E);
}

// Everything that can give does, each as readily as it does in a man, until the blow gets there (damped least squares).
Steer aimAt(const Throw& t, vec3 to, vec3 bent) {
  const Give* give = t.limb < LEFT_LEG ? kArm : kLeg; float p[PARTS] = {}, mid[PARTS] = {};
  if (t.limb < LEFT_LEG) {      // the other one is nearer than the clip's arm is long: the elbow stays bent, he does not fold up his whole body for it
    const float all = length(t.tip - t.joint), near = length(to - t.joint) + 0.06f, a = length(t.bend - t.joint), b = length(t.tip - t.bend); auto inside = [&](float d) { return acosf(clampf((a * a + b * b - d * d) / (2 * a * b), -1, 1)); };
    const float close = near < all && inside(all) > 2.1f ? clampf(inside(all) - inside(near), 0, 1.7f) : 0, fold = t.bent ? maxf(close, inside(all) - BENT) : close;
    if (fold > 0) { Steer s; s.fold = fold; const vec3 aim = clampLen(toRotVec(fromTo(normalize(landsAt(t, s) - t.joint), normalize(to - t.joint))), 1.1f) * (t.bent ? 1.0f : smoothstepf(0, 0.06f, all - near)); for (int i = 0; i < 3; i++) mid[PARTS - 4 + i] = aim[i]; mid[PARTS - 1] = s.fold; } for (int i = 0; i < PARTS; i++) p[i] = mid[i];
  }
  auto least = [&](int i) { return mid[i] + (i == PARTS - 1 ? maxf(give[i].least, -t.open) : give[i].least); }; auto most = [&](int i) { return mid[i] + give[i].most + (t.bent && i == 2 ? 0.10f : 0); }; auto lands = [&](const float* q) { Steer s = steerOf(q); s.trunk += bent; return landsAt(t, s); };
  for (int round = 0; round < 7; round++) {
    const vec3 is = lands(p), miss = to - is; if (length2(miss) < 1e-6f) break; vec3 J[PARTS]; float A[6] = {2e-5f, 0, 0, 2e-5f, 0, 2e-5f}; bool free[PARTS];
    for (int i = 0; i < PARTS; i++) {
      const float keep = p[i]; free[i] = give[i].easy > 0; if (!free[i]) continue; p[i] += 1e-3f; J[i] = (lands(p) - is) * (1e3f * give[i].easy); p[i] = keep;
      const float pull = dot(J[i], miss); if ((p[i] <= least(i) + 1e-5f && pull < 0) || (p[i] >= most(i) - 1e-5f && pull > 0)) { free[i] = false; continue; }      // he can give no more there
      const vec3 j = J[i]; A[0] += j.x * j.x; A[1] += j.x * j.y; A[2] += j.x * j.z; A[3] += j.y * j.y; A[4] += j.y * j.z; A[5] += j.z * j.z;
    }
    const vec3 y = solve(A, miss); for (int i = 0; i < PARTS; i++) if (free[i]) p[i] = clampf(p[i] + clampf(dot(J[i], y), -2, 2) * give[i].easy, least(i), most(i));
  }
  return steerOf(p);
}
}
