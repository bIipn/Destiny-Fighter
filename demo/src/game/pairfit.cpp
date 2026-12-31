#include "game/pairfit.h"
#include <memory>
#include "game/actor.h"

namespace game {
namespace {
const int kParent[B_L_FINGER0] = {-1, 0, 1, 2, 3, 4, 5, 5, 7, 8, 9, 5, 11, 12, 13, 2, 15, 16, 17, 2, 19, 20, 21};
enum { PELVIS, WAIST, RIBS, CHEST, NECK, HEAD, L_UPPER, L_LOWER, R_UPPER, R_LOWER, L_THIGH, L_SHIN, R_THIGH, R_SHIN };
const int kBone[Build::PARTS] = {B_PELVIS, B_SPINE, B_SPINE1, B_SPINE2, B_NECK, B_HEAD, B_L_ARM, B_L_FORE, B_R_ARM, B_R_FORE, B_L_THIGH, B_L_CALF, B_R_THIGH, B_R_CALF};
const int kNext[Build::PARTS] = {B_SPINE, B_SPINE1, B_SPINE2, B_NECK, B_HEAD, -1, B_L_FORE, B_L_HAND, B_R_FORE, B_R_HAND, B_L_CALF, B_L_FOOT, B_R_CALF, B_R_FOOT};
constexpr u32 TRUNK = 0x3F, THIGHS = 1u << L_THIGH | 1u << R_THIGH, ARMS = 0x3C0, ALL = 0x3FFF;

// Which skin belongs to which part.
bool covers(int part, int b) {
  switch (part) {
    case PELVIS: return b <= B_SPINE || b == B_L_THIGH || b == B_R_THIGH; case WAIST: return b >= B_PELVIS && b <= B_SPINE1; case RIBS: return b >= B_SPINE && b <= B_SPINE2; case CHEST: return (b >= B_SPINE1 && b <= B_NECK) || b == B_L_CLAV || b == B_R_CLAV;
    case NECK: return b == B_NECK || b == B_HEAD; case HEAD: return b == B_HEAD || b >= B_FACE0; default: return b == kBone[part];
  }
}
// Which way round a bone, 0 to 4, without a call to atan2.
float around(float y, float z) { const float s = fabsf(y) + fabsf(z); if (s < 1e-9f) return 0; return y >= 0 ? (z >= 0 ? z / s : 3 + y / s) : (z >= 0 ? 1 - y / s : 2 - z / s); }
float falls(float from, float to, float x) { return 1 - smoothstepf(from, to, x); }
vec3 dir(vec3 a, vec3 b) { return normalize(b - a); }
}

// ---------------------------------------------------------------- a body in numbers
void Build::measure(const Mesh& m, float s) {
  *this = Build{}; xform rest[NUM_BODY_BONES]; for (int b = 0; b < NUM_BODY_BONES; b++) { at[b] = m.bindLocal[size_t(b)].p * s; rest[b] = inverse(m.invBind[size_t(b)]); }
  std::vector<u8> use(m.verts.size(), 1);
  for (auto& sub : m.subs) for (const char* w : {"hair", "beard", "eye", "teeth", "lash", "brow", "tongue", "tie"}) if (sub.material.find(w) != std::string::npos) for (u32 i = 0; i < sub.count; i++) use[m.indices[sub.first + i]] = 0;
  auto owner = [](const Vertex& v) { int k = 0; for (int j = 1; j < 4; j++) if (v.weights[j] > v.weights[k]) k = j; return int(v.joints[k]); };
  for (int p = 0; p < PARTS; p++) { to[p] = kNext[p] < 0 ? 0 : at[kNext[p]].x; from[p] = p == PELVIS ? -to[p] : 0; }
  for (size_t i = 0; i < m.verts.size(); i++) if (use[i] && covers(HEAD, owner(m.verts[i]))) to[HEAD] = maxf(to[HEAD], (inverse(rest[B_HEAD]) * vec3{m.verts[i].pos[0], m.verts[i].pos[1], m.verts[i].pos[2]}).x * s);
  for (int p = 0; p < PARTS; p++) {
    const xform in = inverse(rest[kBone[p]]); float most[ALONG][AROUND] = {}, sum[ALONG][AROUND] = {}, n[ALONG][AROUND] = {};
    for (int pass = 0; pass < 2; pass++) for (size_t i = 0; i < m.verts.size(); i++) {
      if (!use[i] || !covers(p, owner(m.verts[i]))) continue; const vec3 q = (in * vec3{m.verts[i].pos[0], m.verts[i].pos[1], m.verts[i].pos[2]}) * s;
      const float a = (q.x - from[p]) / (to[p] - from[p]) * (ALONG - 1), r = sqrtf(q.y * q.y + q.z * q.z); if (a < -0.5f || a > float(ALONG) - 0.5f) continue;
      const int k = int(a + 0.5f), d = int(around(q.y, q.z) * (AROUND / 4) + 0.5f) % AROUND; if (!pass) most[k][d] = maxf(most[k][d], r); else if (r > most[k][d] * 0.85f) { sum[k][d] += r; n[k][d]++; } }
    for (int k = 0; k < ALONG; k++) for (int d = 0; d < AROUND; d++) girth[p][k][d] = n[k][d] > 0 ? sum[k][d] / n[k][d] : 0;
    for (int again = 0; again < 8; again++) { float was[ALONG][AROUND]; memcpy(was, girth[p], sizeof was); for (int k = 0; k < ALONG; k++) for (int d = 0; d < AROUND; d++) if (was[k][d] <= 0) {      // no skin seen there: like next to it
      float v = 0, c = 0; for (int e : {(d + 1) % AROUND, (d + AROUND - 1) % AROUND}) if (was[k][e] > 0) { v += was[k][e]; c++; } if (c <= 0) for (int e : {k - 1, k + 1}) if (e >= 0 && e < ALONG && was[e][d] > 0) { v += was[e][d]; c++; } if (c > 0) girth[p][k][d] = v / c; } }
  }
  for (int f = 0; f < 2; f++) {
    const int foot = f ? B_R_FOOT : B_L_FOOT; const xform in = inverse(rest[foot]), tip = inverse(rest[foot + 1]); float down = 0, back = 1, front = -1;
    for (int pass = 0; pass < 2; pass++) for (size_t i = 0; i < m.verts.size(); i++) { const int b = owner(m.verts[i]); if (b != foot && b != foot + 1) continue; const vec3 q = (in * vec3{m.verts[i].pos[0], m.verts[i].pos[1], m.verts[i].pos[2]}) * s; if (!pass) down = maxf(down, q.x); else if (q.x > down - 0.03f * s) { back = minf(back, q.y); front = maxf(front, q.y); } }
    sole[f][0] = {down, back + 0.02f * s, 0}; sole[f][1] = {down, at[foot + 1].y, 0}; sole[f][2] = tip * (rest[foot] * (vec3{down, front - 0.02f * s, 0} * (1 / s))) * s;
  }
  { const xform in = inverse(rest[B_L_HAND]); const float mid = at[B_L_FINGER0 + 6].x; float sum = 0, n = 0; for (size_t i = 0; i < m.verts.size(); i++) if (owner(m.verts[i]) == B_L_HAND) { const vec3 q = (in * vec3{m.verts[i].pos[0], m.verts[i].pos[1], m.verts[i].pos[2]}) * s; if (q.x > mid * 0.4f && q.x < mid && fabsf(q.z) < mid * 0.25f && q.y > 0) { sum += q.y; n++; } } if (n > 0) palm = sum / n; }
}

float Build::radius(int p, float share, float y, float z) const {
  const float a = sat(share) * (ALONG - 1), d = around(y, z) * (AROUND / 4); const int k = a >= ALONG - 1 ? ALONG - 2 : int(a), e = int(d) % AROUND, f = (e + 1) % AROUND; const float u = a - float(k), v = d - float(int(d));
  return lerpf(lerpf(girth[p][k][e], girth[p][k][f], v), lerpf(girth[p][k + 1][e], girth[p][k + 1][f], v), u);
}

namespace {
#include "game/pairfit_people.inl"

// A point near one body, and the same place on another: as far along the same part, on the same side of it, and as far off the skin. own: how thick the thing is whose middle the point is, on both.
struct Near { float gap, w; int bone; vec3 at, out; };
Near onPart(const Build& ref, const Build& real, const xform* R, vec3 p, int part, float own, float own2) {
  const xform& B = R[kBone[part]]; const vec3 q = rotate(conj(B.q), p - B.p); const float f = ref.from[part], l = ref.to[part], f2 = real.from[part], l2 = real.to[part], share = (q.x - f) / (l - f), rho = sqrtf(q.y * q.y + q.z * q.z);
  const float r = ref.radius(part, share, q.y, q.z), r2 = real.radius(part, share, q.y, q.z), past = q.x < f ? f - q.x : q.x > l ? q.x - l : 0, over = rho - r - own;
  Near n; n.gap = past > 0 ? sqrtf(past * past + (over > 0 ? over * over : 0)) : over; if (past > 0 && over <= 0) n.gap = maxf(past - own, over);
  const float rho2 = over > 0 ? r2 + own2 + over : rho * (r2 + own2) / maxf(r + own, 1e-4f), s = rho > 1e-6f ? rho2 / rho : 1;
  n.at = {q.x < f ? f2 - (f - q.x) : q.x > l ? l2 + (q.x - l) : lerpf(f2, l2, share), q.y * s, q.z * s}; n.out = rho > 1e-6f ? vec3{0, q.y / rho, q.z / rho} : vec3{0, 1, 0}; n.bone = kBone[part];
  const float g = maxf(n.gap, 0) + 0.02f; n.w = 1 / (g * g * g); return n;
}

// ---------------------------------------------------------------- one moment
struct Spot { int n = 0, bone[3] = {0, 0, 0}; vec3 at[3]; float w[3] = {0, 0, 0}, gap = 9; };        // a place on or near a body, told from the nearest of its bones
vec3 where(const Spot& s, const xform* X) { vec3 p; for (int i = 0; i < s.n; i++) p += (X[s.bone[i]] * s.at[i]) * s.w[i]; return p; }
Spot find(const Build& ref, const Build& real, const xform* R, vec3 p, u32 parts, float own = 0, float own2 = 0) {
  Near best[4]; int n = 0; Spot s;
  for (int k = 0; k < Build::PARTS; k++) if (parts >> k & 1) { const Near c = onPart(ref, real, R, p, k, own, own2); s.gap = minf(s.gap, c.gap); if (n == 4 && c.w <= best[3].w) continue; int i = n < 4 ? n++ : 3; while (i > 0 && best[i - 1].w < c.w) { best[i] = best[i - 1]; i--; } best[i] = c; }
  const float low = n > 3 ? best[3].w : 0; float sum = 0; s.n = n < 3 ? n : 3; for (int i = 0; i < s.n; i++) sum += best[i].w - low + 1e-6f;       // less the weight of the first one left out, so that nothing jumps when they change places
  for (int i = 0; i < s.n; i++) { s.bone[i] = best[i].bone; s.at[i] = best[i].at; s.w[i] = (best[i].w - low + 1e-6f) / sum; }
  return s;
}
// How deep a ball at p is inside a body (0: it is not), and which way leads out.
float inside(const Build& b, const xform* X, vec3 p, float r, u32 parts, vec3& out) {
  float deep = 0; vec3 way; for (int k = 0; k < Build::PARTS; k++) if (parts >> k & 1) {
    const xform& B = X[kBone[k]]; const vec3 q = rotate(conj(B.q), p - B.p); const float past = maxf(maxf(b.from[k] - q.x, q.x - b.to[k]), 0); if (past > r) continue;
    const float rho = sqrtf(q.y * q.y + q.z * q.z), d = b.radius(k, (q.x - b.from[k]) / (b.to[k] - b.from[k]), q.y, q.z) + sqrtf(r * r - past * past) - rho; if (d > 0 && rho > 1e-4f) { way += rotate(B.q, {0, q.y / rho, q.z / rho}) * d; deep = maxf(deep, d); } }
  out = normalize(way); return deep;
}
void chain(const Build& b, const quat* q, vec3 hip, xform* X) { X[0] = {q[0], hip}; for (int i = 1; i < B_L_FINGER0; i++) X[i] = {X[kParent[i]].q * q[i], X[kParent[i]] * b.at[i]}; }

// Two bones from a that have to end in c, or as near as they reach; the joint between them goes to this side.
vec3 joint(vec3 a, vec3& c, vec3 side, float l1, float l2) {
  const vec3 d = c - a; const float L = maxf(length(d), 1e-4f), D = clampf(L, fabsf(l1 - l2) + 0.02f, (l1 + l2) * 0.998f); const vec3 u = d * (1 / L); c = a + u * D;
  const float x = (l1 * l1 - l2 * l2 + D * D) / (2 * D); return a + u * x + normalize(side - u * dot(side, u)) * sqrtf(maxf(l1 * l1 - x * x, 0));
}
quat frame(vec3 x, vec3 z) { z = normalize(z - x * dot(x, z)); return fromMat3({{x, cross(z, x), z}}); }
// A limb went from a over b to c and now goes from a2 over b2 to c2: how its two bones turn. bends: which way round its hinge (z of the upper bone) it bends, 1 or -1; the hinge does not twist.
void turned(vec3 a, vec3 b, vec3 c, vec3 hinge, float bends, vec3 a2, vec3 b2, vec3 c2, quat& upper, quat& lower) {
  const vec3 x1 = dir(a, b), y1 = dir(b, c), x2 = dir(a2, b2), y2 = dir(b2, c2), was = cross(x1, y1) * bends, is = cross(x2, y2) * bends, h2 = rotate(fromTo(x1, x2), hinge); const float k1 = smoothstepf(0.08f, 0.35f, length(was)), k2 = smoothstepf(0.08f, 0.35f, length(is));
  const vec3 z1 = lerp(hinge, normalize(was), k1), z2 = lerp(h2, normalize(is), k2); upper = frame(x2, z2) * conj(frame(x1, z1)); lower = frame(y2, z2) * conj(frame(y1, z1));
}

// Places on the skin of the trunk, neck and head that may rest on the other man or on the ground: part, how far along it, and which way (y front, z his left).
struct Site { int part; float share, y, z; };
const Site kSite[PairFit::SITES] = {{PELVIS, 0.35f, 1, 0}, {PELVIS, 0.35f, -0.8f, 0.6f}, {PELVIS, 0.35f, -0.8f, -0.6f}, {PELVIS, 0.5f, 0, 1}, {PELVIS, 0.5f, 0, -1}, {PELVIS, 0.02f, 0.6f, 0.8f}, {PELVIS, 0.02f, 0.6f, -0.8f},
  {WAIST, 0.4f, 1, 0}, {WAIST, 0.4f, 0.7f, 0.7f}, {WAIST, 0.4f, 0.7f, -0.7f}, {WAIST, 0.4f, -1, 0}, {WAIST, 0.4f, 0, 1}, {WAIST, 0.4f, 0, -1}, {RIBS, 0.5f, 1, 0}, {RIBS, 0.5f, 0, 1}, {RIBS, 0.5f, 0, -1}, {RIBS, 0.5f, -1, 0},
  {CHEST, 0.5f, 0.8f, 0.6f}, {CHEST, 0.5f, 0.8f, -0.6f}, {CHEST, 0.6f, -0.8f, 0.6f}, {CHEST, 0.6f, -0.8f, -0.6f}, {CHEST, 0.4f, 0, 1}, {CHEST, 0.4f, 0, -1}, {NECK, 0.5f, 1, 0}, {NECK, 0.5f, -1, 0}, {NECK, 0.5f, 0, 1}, {NECK, 0.5f, 0, -1},
  {HEAD, 0.45f, 1, 0}, {HEAD, 0.45f, -1, 0}, {HEAD, 0.45f, 0, 1}, {HEAD, 0.45f, 0, -1}, {HEAD, 1, 0, 0}, {L_UPPER, 0, 0, 0}, {R_UPPER, 0, 0, 0}};
vec3 skinAt(const Build& b, const Site& s) { const float r = s.y == 0 && s.z == 0 ? 0 : b.radius(s.part, s.share, s.y, s.z); return {lerpf(b.from[s.part], b.to[s.part], s.share), s.y * r, s.z * r}; }
float ball(const Build& b, const Site& s) { return s.part >= L_UPPER ? b.radius(s.part, 0, 1, 0) : 0; }          // the shoulders count as balls around their joint

// The back bends in five places: the hips, two in the back, the neck and the head. How many of them move this bone?
int level(int b) { return b == B_SPINE1 ? 2 : b == B_SPINE2 ? 3 : b == B_HEAD ? 5 : b == B_NECK || (b >= B_L_CLAV && b <= B_R_HAND) ? 4 : 1; }
const int kHinge[PairFit::JOINTS] = {B_ROOT, B_SPINE1, B_SPINE2, B_NECK, B_HEAD};
const int kArm[2] = {B_L_ARM, B_R_ARM}, kThigh[2] = {B_L_THIGH, B_R_THIGH}, kUpper[2] = {L_UPPER, R_UPPER}, kUpperLeg[2] = {L_THIGH, R_THIGH}, kMiddle[2] = {B_L_FINGER0 + 6, B_R_FINGER0 + 6};

// The lowest point of a boot, seen from the ankle.
float under(const Build& b, const xform& foot, const quat& toe, int s) { const xform t{toe, rotate(foot.q, b.at[s ? B_R_TOE : B_L_TOE])}; return minf(minf(rotate(foot.q, b.sole[s][0]).y, rotate(foot.q, b.sole[s][1]).y), (t * b.sole[s][2]).y); }

// Everything that touches something, from 0 to 1. Per man: the sites on the other man, the sites on the ground, what carries him (feet, knees, sites), then hands, elbows, knees and feet (beside: next to the trunk of the other man).
// Air: nothing of him is near the ground.
enum { ON_HIM = 0, ON_FLOOR = PairFit::SITES, CARRIES = ON_FLOOR + PairFit::SITES, PALM = CARRIES + PairFit::RESTS, ELBOW = PALM + 2, PALM_LOW = ELBOW + 2, ELBOW_LOW = PALM_LOW + 2, KNEE = ELBOW_LOW + 2, FOOT = KNEE + 2, KNEE_LOW = FOOT + 2, FOOT_LOW = KNEE_LOW + 2, BESIDE = FOOT_LOW + 2, CLASP = BESIDE + 2, AIR, CHANNELS };

// Many small wishes, each of them "this should move that far that way", settled together with the least bending.
constexpr int N = 36, HALF = 18;                                // for each of the two: hips along x, y, z, then five joints about x, y, z
struct Wishes {
  float h[N][N] = {}, g[N] = {}, row[N] = {}; u32 used = 0;
  void moves(int man, int bone, const xform* X, vec3 p, vec3 n, float w) {
    const int at = man * HALF, l = level(bone); auto put = [&](int block, vec3 v) { float* r = row + at + block * 3; r[0] += v.x * w; r[1] += v.y * w; r[2] += v.z * w; used |= 1u << (man * 6 + block); };
    put(0, n); for (int i = 0; i < l; i++) put(i + 1, cross(p - X[kHinge[i]].p, n)); }
  void wish(float error, float weight) {                         // the row just described should change by -error
    int on[12], n = 0; for (int b = 0; b < 12; b++) if (used >> b & 1) on[n++] = b * 3;
    for (int a = 0; a < n; a++) for (int i = on[a]; i < on[a] + 3; i++) { const float r = row[i] * weight; g[i] -= r * error; for (int c = 0; c <= a; c++) for (int j = on[c]; j < on[c] + 3; j++) h[i][j] += r * row[j]; }
    for (int a = 0; a < n; a++) row[on[a]] = row[on[a] + 1] = row[on[a] + 2] = 0; used = 0; }
  void settle(float* x) {
    for (int i = 0; i < N; i++) for (int j = 0; j <= i; j++) { float s = h[i][j]; for (int k = 0; k < j; k++) s -= h[i][k] * h[j][k]; h[i][j] = i == j ? sqrtf(maxf(s, 1e-9f)) : s / h[j][j]; }
    for (int i = 0; i < N; i++) { float s = g[i]; for (int k = 0; k < i; k++) s -= h[i][k] * x[k]; x[i] = s / h[i][i]; }
    for (int i = N - 1; i >= 0; i--) { float s = x[i]; for (int k = i + 1; k < N; k++) s -= h[k][i] * x[k]; x[i] = s / h[i][i]; } }
};
const vec3 kAxis[3] = {{1, 0, 0}, {0, 1, 0}, {0, 0, 1}};
}

// One of the two at one moment: R is where the clip has the bones of the body it was made for, X where the real one's go.
struct PairFit::Man {
  const Build *ref, *real; Pose in; quat q[BONES]; xform R[BONES], X[BONES]; float k[CHANNELS], height;
  struct Arm { Spot palm, elbow; vec3 elbow0, wrist0, byElbow, byWrist, byTurn; quat turn0; } arm[2];                       // where the arm would be without holding on to anything, and how much each end of it has to move from there
  struct Leg { Spot knee, foot, beside; vec3 byKnee, byFoot, stand; float planted; } leg[2];
  struct Clear { vec3 middle, end; } clear[4];                  // arms, then legs: what keeps elbow and hand, knee and foot out of the bodies
  void take(const Clip& c, float t, const Build& r, const Build& b) { sampleClip(c, t, in); ref = &r; real = &b; in.hip = in.hip * r.at[0].y; memcpy(q, in.q, sizeof q); chain(r, q, in.hip, R); chain(b, q, in.hip, X); }
  void bend(vec3 hip, const vec3* by) { for (int j = 0; j < JOINTS; j++) q[kHinge[j]] = normalize(fromRotVec(by[j]) * in.q[kHinge[j]]); chain(*real, q, hip, X); }
  vec3 bent(int j) const { return toRotVec(q[kHinge[j]] * conj(in.q[kHinge[j]])); }
  void look(const Man& o); void stand();
  void legWish(const Man& o); void legsGo(const float* bends); void armWish(const Man& o); void armsGo(const float* bends); void keepOut(const Man& o);
};

// What does each hand, elbow, knee and foot have to do with the other man?
void PairFit::Man::look(const Man& o) {
  for (int s = 0; s < 2; s++) {
    const int A = kArm[s], T = kThigh[s]; auto on = [&](vec3 p, u32 parts, float a, float b) { return find(*o.ref, *o.real, o.R, p, parts, a, b); };
    arm[s].palm = on(R[A + 2] * vec3{ref->at[kMiddle[s]].x * 0.75f, ref->palm, 0}, ALL, 0, 0); arm[s].elbow = on(R[A + 1].p, ALL, ref->radius(kUpper[s], 1, 1, 0), real->radius(kUpper[s], 1, 1, 0));
    leg[s].knee = on(R[T + 1].p, ALL & ~ARMS, ref->radius(kUpperLeg[s], 1, 1, 0), real->radius(kUpperLeg[s], 1, 1, 0)); leg[s].foot = on(R[T + 2].p, ALL & ~ARMS, 0.05f, 0.05f); leg[s].beside = on(R[T + 2].p, TRUNK | THIGHS, 0.05f, 0.05f);
  }
}

// ---------------------------------------------------------------- over time
// No sudden moves: what the fit adds to a clip changes slowly. At the ends of a clip it stays as it was, so that the next clip fits on.
struct Calm {
  int n; bool loop; std::vector<vec3> was;
  template <class At> void operator()(At at) {
    if (n < 6) return; const int last = n - 1; const float w[3] = {0.375f, 0.25f, 0.0625f}; was.resize(size_t(n)); for (int f = 0; f < n; f++) was[size_t(f)] = at(f); auto get = [&](int f) { return was[size_t(f)]; };
    for (int f = 0; f < n; f++) { vec3 v = get(f) * w[0]; for (int e = 1; e < 3; e++) for (int g : {f - e, f + e}) v += (loop ? get((g + last) % last) : g < 0 ? get(0) * 2 - get(-g) : g > last ? get(last) * 2 - get(2 * last - g) : get(g)) * w[e]; at(f) = v; }
  }
};

struct PairFit::Trail {
  int n = 0; bool loop = false; float step = 0; std::vector<float> k;              // so many moments, that many seconds apart: both men, all channels
  const float* at(int f, int man) const { return &k[size_t((f * 2 + man) * CHANNELS)]; }
};

const PairFit::Trail& PairFit::trail(const Clip& top, const Clip& other) {
  static std::vector<std::pair<const Clip*, std::unique_ptr<Trail>>> all; for (auto& t : all) if (t.first == &top) return *t.second;
  auto trail = std::make_unique<Trail>(); Trail& t = *trail; const int frames = int(top.frames.size()), n = t.n = (frames + 1) / 2 < 2 ? 2 : (frames + 1) / 2; t.loop = top.loop(); t.step = top.duration() / float(n - 1); std::vector<float> raw(size_t(n * 2 * CHANNELS)); auto men = std::make_unique<Man[]>(2);
  for (int f = 0; f < n; f++) {
    men[0].take(top, t.step * float(f), boone(), boone()); men[1].take(other, t.step * float(f), truck(), truck());
    for (int i = 0; i < 2; i++) {
      Man &a = men[i], &o = men[1 - i]; float* k = &raw[size_t((f * 2 + i) * CHANNELS)]; const Build& b = *a.ref; a.look(o); float sum = 0, low = 9; auto rests = [&](int c, float clear) { const float d = maxf(clear, 0) + 0.05f; sum += k[CARRIES + c] = 1 / (d * d * d); };
      for (int s = 0; s < SITES; s++) { const Site& site = kSite[s]; const vec3 p = a.R[kBone[site.part]] * skinAt(b, site); const float r = ball(b, site); k[ON_HIM + s] = falls(0.02f, 0.20f, find(*o.ref, *o.ref, o.R, p, TRUNK | THIGHS, r, r).gap); k[ON_FLOOR + s] = falls(0.01f, 0.10f, p.y - r); k[CARRIES + 4 + s] = 0; low = minf(low, p.y - r); if (site.y < 0 || site.part >= L_UPPER) rests(4 + s, p.y - r); }
      for (int s = 0; s < 2; s++) {
        const int A = kArm[s], T = kThigh[s]; const float foot = a.R[T + 2].p.y + under(b, a.R[T + 2], a.R[T + 3].q, s), knee = a.R[T + 1].p.y - b.radius(kUpperLeg[s], 1, 1, 0); rests(s, foot); rests(2 + s, knee);
        k[PALM + s] = falls(0.03f, 0.10f, a.arm[s].palm.gap); k[ELBOW + s] = falls(0.02f, 0.10f, a.arm[s].elbow.gap); k[PALM_LOW + s] = falls(0.05f, 0.16f, a.R[A + 2].p.y); k[ELBOW_LOW + s] = falls(0.02f, 0.10f, a.R[A + 1].p.y - b.radius(kUpper[s], 1, 1, 0));
        k[KNEE + s] = falls(0.02f, 0.12f, a.leg[s].knee.gap); k[FOOT + s] = falls(0.02f, 0.10f, a.leg[s].foot.gap); k[KNEE_LOW + s] = falls(0.02f, 0.10f, knee); k[FOOT_LOW + s] = falls(0.02f, 0.16f, foot); k[BESIDE + s] = falls(0.03f, 0.15f, a.leg[s].beside.gap) * k[FOOT_LOW + s]; low = minf(low, minf(foot, knee)); }
      k[CLASP] = falls(0.10f, 0.18f, length(a.R[B_L_HAND].p - a.R[B_R_HAND].p)); for (int s = 0; s < RESTS; s++) k[CARRIES + s] /= sum; k[AIR] = smoothstepf(0.04f, 0.20f, low);
    }
  }
  // A touch does not begin from one picture to the next: he knows a moment before where he is going to hold on. At the ends of a clip things are as they are.
  t.k.resize(raw.size()); std::vector<float> wide(size_t(n), 0.0f); constexpr int SOFT = 5; const int last = n - 1; auto wrap = [&](int f) { return t.loop ? (f % last + last) % last : f < 0 ? 0 : f > last ? last : f; };
  for (int c = 0; c < 2 * CHANNELS; c++) {
    const int kind = c % CHANNELS, early = (kind >= CARRIES && kind < PALM) || kind == AIR ? 0 : kind >= ON_FLOOR && kind < CARRIES ? 1 : 3; auto get = [&](int f) { return raw[size_t(wrap(f) * 2 * CHANNELS + c)]; };
    for (int f = 0; f < n; f++) { float v = 0; for (int e = -early; e <= early; e++) v = maxf(v, get(f + e)); wide[size_t(f)] = v; }
    for (int f = 0; f < n; f++) { float v = 0, w = 0; for (int e = -SOFT; e <= SOFT; e++) { const float g = 0.5f + 0.5f * cosf(PI * float(e) / float(SOFT + 1)); v += wide[size_t(wrap(f + e))] * g; w += g; } const float end = t.loop ? 1 : smooth01(minf(float(f), float(last - f)) / float(SOFT)); t.k[size_t(f * 2 * CHANNELS + c)] = lerpf(get(f), v / w, end); }
  }
  all.emplace_back(&top, std::move(trail)); return *all.back().second;
}

// ---------------------------------------------------------------- hips, back, neck and head
// How high his hips are, if whatever carries him stays as near to the ground.
void PairFit::Man::stand() {
  const Build &a = *ref, &b = *real; float h = 0;
  for (int s = 0; s < 2; s++) {
    const int T = kThigh[s]; const vec3 H = R[T].p, K = R[T + 1].p, F = R[T + 2].p; const float up = X[0].p.y - X[T].p.y, l1 = (H - K).y * length(b.at[T + 1]) / length(a.at[T + 1]), l2 = (K - F).y * length(b.at[T + 2]) / length(a.at[T + 2]);
    h += k[CARRIES + s] * (F.y + under(a, R[T + 2], R[T + 3].q, s) - under(b, R[T + 2], R[T + 3].q, s) + l2 + l1 + up) + k[CARRIES + 2 + s] * (K.y - a.radius(kUpperLeg[s], 1, 1, 0) + b.radius(kUpperLeg[s], 1, 1, 0) + l1 + up);
  }
  for (int s = 0; s < SITES; s++) if (k[CARRIES + 4 + s] > 0) h += k[CARRIES + 4 + s] * ((R[kBone[kSite[s].part]] * skinAt(a, kSite[s])).y - ball(a, kSite[s]) + ball(b, kSite[s]) + X[0].p.y - (X[kBone[kSite[s].part]] * skinAt(b, kSite[s])).y);
  height = h; X[0].p.y = h; chain(b, q, X[0].p, X);
}

namespace {
void trunks(PairFit::Man& one, PairFit::Man& two) {
  struct Touch { Spot on; vec3 at; float k, floor, y, r; } touch[2][PairFit::SITES]; PairFit::Man* man[2] = {&one, &two};
  for (int w = 0; w < 2; w++) for (int i = 0; i < PairFit::SITES; i++) {
    const PairFit::Man &m = *man[w], &o = *man[1 - w]; const Site& s = kSite[i]; Touch& t = touch[w][i]; const float r = ball(*m.ref, s); const vec3 p = m.R[kBone[s.part]] * skinAt(*m.ref, s); t.at = skinAt(*m.real, s); t.r = ball(*m.real, s); t.y = p.y - r; t.k = m.k[ON_HIM + i]; t.floor = m.k[ON_FLOOR + i] * 2;
    if (t.k > 0.004f) t.on = find(*o.ref, *o.real, o.R, p, TRUNK | THIGHS, r, t.r); }
  for (int round = 0; round < 4; round++) {
    Wishes all; float x[N];
    for (int w = 0; w < 2; w++) {
      PairFit::Man &m = *man[w], &o = *man[1 - w]; const float lying = falls(0.30f, 0.60f, m.R[0].p.y / m.ref->at[0].y);
      for (int i = 0; i < PairFit::SITES; i++) {
        const Touch& t = touch[w][i]; const int b = kBone[kSite[i].part]; const vec3 p = m.X[b] * t.at; const float y = p.y - t.r, in = y - minf(t.y, 0.005f);
        if (t.k > 0.004f) { const vec3 e = p - where(t.on, o.X); for (int c = 0; c < 3; c++) { all.moves(w, b, m.X, p, kAxis[c], 1); for (int j = 0; j < t.on.n; j++) if (t.on.w[j] > 0.01f) all.moves(1 - w, t.on.bone[j], o.X, p, kAxis[c], -t.on.w[j]); all.wish(e[c], t.k); } }
        if (t.floor > 0.004f) { all.moves(w, b, m.X, p, kAxis[1], 1); all.wish(y - t.y, t.floor); }
        if (in < 0) { all.moves(w, b, m.X, p, kAxis[1], 1); all.wish(in, 2); }
      }
      for (int s = 0; s < 2; s++) if (m.k[PALM + s] > 0.01f) {                         // an arm that is too short pulls the two of them together
        const int A = kArm[s]; const Spot& on = m.arm[s].palm; const vec3 S = m.X[A].p, P = where(on, o.X); const float reach = (length(m.real->at[A + 1]) + length(m.real->at[A + 2])) * 0.96f + m.real->at[kMiddle[s]].x * 0.6f, d = length(P - S);
        if (d > reach) { const vec3 u = (S - P) * (1 / d); all.moves(w, A, m.X, S, u, 1); for (int j = 0; j < on.n; j++) all.moves(1 - w, on.bone[j], o.X, P, u, -on.w[j]); all.wish(d - reach, m.k[PALM + s]); } }
      const vec3 off = m.X[0].p - m.R[0].p; const float stay = 0.25f + 3 * lying; for (int c = 0; c < 3; c++) { all.moves(w, B_ROOT, m.X, m.X[0].p, kAxis[c], 1); all.wish(c == 1 ? m.X[0].p.y - m.height : off[c], c == 1 ? 0.6f : stay); }
      for (int j = 0; j < PairFit::JOINTS; j++) {                                        // and nobody bends more than he has to
        const vec3 bent = rotate(j ? m.X[kParent[kHinge[j]]].q : quat{}, m.bent(j)); const float stiff = j == 0 ? 0.05f : j < 3 ? 0.04f : 0.02f; const int at = w * HALF + 3 + j * 3; for (int c = 0; c < 3; c++) { all.h[at + c][at + c] += stiff; all.g[at + c] -= stiff * bent[c]; } }
    }
    all.settle(x);
    for (int w = 0; w < 2; w++) {
      PairFit::Man& m = *man[w]; const float* d = x + w * HALF; const vec3 hip = m.X[0].p + vec3{d[0], d[1], d[2]};
      for (int j = 0; j < PairFit::JOINTS; j++) { vec3 r{d[3 + j * 3], d[4 + j * 3], d[5 + j * 3]}; const float a = length(r); if (a > 0.6f) r *= 0.6f / a; const quat over = j ? m.X[kParent[kHinge[j]]].q : quat{}; m.q[kHinge[j]] = normalize(conj(over) * fromRotVec(r) * over * m.q[kHinge[j]]); }
      chain(*m.real, m.q, hip, m.X);
    }
  }
}
}

// ---------------------------------------------------------------- legs
namespace {
// Where his legs would be without anything to stand or kneel on: as in the clip, from his own hips.
void hanging(const PairFit::Man& m, int s, vec3& knee, vec3& foot) { const int T = kThigh[s]; knee = m.X[T].p + (m.R[T + 1].p - m.R[T].p) * (length(m.real->at[T + 1]) / length(m.ref->at[T + 1])); foot = knee + (m.R[T + 2].p - m.R[T + 1].p) * (length(m.real->at[T + 2]) / length(m.ref->at[T + 2])); }
}
void PairFit::Man::legWish(const Man& o) { for (int s = 0; s < 2; s++) { vec3 K, F; hanging(*this, s, K, F); leg[s].byKnee = (where(leg[s].knee, o.X) - K) * k[KNEE + s]; leg[s].byFoot = (where(leg[s].foot, o.X) - F) * (k[FOOT + s] * (1 - k[FOOT_LOW + s])); } }

void PairFit::Man::legsGo(const float* bends) {
  const Build &a = *ref, &b = *real;
  for (int s = 0; s < 2; s++) {
    const int T = kThigh[s]; const Leg& l = leg[s]; const vec3 H = R[T].p, K = R[T + 1].p, F = R[T + 2].p, H2 = X[T].p; const float l1 = length(b.at[T + 1]), l2 = length(b.at[T + 2]), knee = k[KNEE_LOW + s], stands = l.planted;
    vec3 K2, F2; hanging(*this, s, K2, F2); const vec3 F0 = F2; K2 += l.byKnee; F2 += l.byFoot; F2 = lerp(F2, F + l.stand + vec3{0, under(a, R[T + 2], R[T + 3].q, s) - under(b, R[T + 2], R[T + 3].q, s), 0}, stands); K2.y = lerpf(K2.y, K.y - a.radius(kUpperLeg[s], 1, 1, 0) + b.radius(kUpperLeg[s], 1, 1, 0), knee);
    // Led by the foot, or by the knee when that is what he kneels on. What is on the ground stays on the ground; how far away it gets depends on the length of his bones.
    auto level = [](vec3 d, float l, float k) { const vec3 u = normalize(d) * l; if (k < 0.001f) return u; const float drop = clampf(d.y, -l * 0.999f, l * 0.999f); return lerp(u, normalize(flat(d)) * sqrtf(maxf(l * l - drop * drop, 0)) + vec3{0, drop, 0}, k); };
    const vec3 side = rotate(fromTo(dir(H2, F0), dir(H2, F2)), K - H), wish = K2 - H2; vec3 Fa = F2; const vec3 Ka = joint(H2, Fa, lerp(side, wish, k[KNEE + s]), l1, l2), Kb = H2 + level(wish, l1, knee); const float lead = maxf(knee, k[KNEE + s] * (1 - stands) * 0.8f);
    const vec3 K3 = H2 + dir(H2, lerp(Ka, Kb, lead)) * l1, F3 = K3 + normalize(level(lerp(Fa, F2, lead) - K3, l2, stands * lead)) * l2;
    quat up, lo; turned(H, K, F, rotate(R[T].q, {0, 0, 1}), bends[s], H2, K3, F3, up, lo); X[T].q = up * R[T].q; X[T + 1] = {lo * R[T + 1].q, K3}; X[T + 2] = {R[T + 2].q, F3}; X[T + 3] = {R[T + 3].q, F3 + rotate(R[T + 2].q, b.at[T + 3])};
  }
}

// ---------------------------------------------------------------- arms
void PairFit::Man::armWish(const Man& o) {
  const Build &a = *ref, &b = *real; const quat chest = X[B_NECK].q * conj(R[B_NECK].q); const float size = b.at[kMiddle[0]].x / a.at[kMiddle[0]].x, both = k[CLASP]; vec3 wrist[2]; quat turn[2]; float most[2];
  for (int s = 0; s < 2; s++) {
    const int A = kArm[s]; Arm& h = arm[s]; const vec3 S = R[A].p, E = R[A + 1].p, W = R[A + 2].p; const float l1 = length(b.at[A + 1]), l2 = length(b.at[A + 2]), onHim = k[PALM + s]; most[s] = (l1 + l2) * 0.995f;
    h.elbow0 = X[A].p + rotate(chest, E - S) * (l1 / length(a.at[A + 1])); h.wrist0 = h.elbow0 + rotate(chest, W - E) * (l2 / length(a.at[A + 2])); h.turn0 = chest * R[A + 2].q; wrist[s] = h.wrist0; turn[s] = h.turn0; vec3 elbow = h.elbow0;
    if (onHim > 0.001f) {                                                                 // the palm lies on the same place of the other man, and turns with that part of him
      const Spot& p = h.palm; quat t{0, 0, 0, 0}, first; for (int i = 0; i < p.n; i++) { quat d = o.X[p.bone[i]].q * conj(o.R[p.bone[i]].q); if (!i) first = d; const float w = dot(first, d) < 0 ? -p.w[i] : p.w[i]; t = {t.x + d.x * w, t.y + d.y * w, t.z + d.z * w, t.w + d.w * w}; }
      t = normalize(t) * R[A + 2].q; wrist[s] = lerp(wrist[s], where(p, o.X) - rotate(t, {b.at[kMiddle[s]].x * 0.75f, b.palm, 0}), onHim); turn[s] = nlerp(turn[s], t, onHim); }
    if (k[ELBOW + s] > 0.001f) elbow = lerp(elbow, where(h.elbow, o.X), k[ELBOW + s]);
    wrist[s].y = lerpf(wrist[s].y, W.y * size, k[PALM_LOW + s]); elbow.y = lerpf(elbow.y, E.y - a.radius(kUpper[s], 1, 1, 0) + b.radius(kUpper[s], 1, 1, 0), k[ELBOW_LOW + s]); h.byElbow = elbow - h.elbow0;
  }
  if (both > 0.001f) {                                                                    // his hands hold each other: they stay together, where both can reach
    const vec3 apart = rotate(nlerp(turn[0] * conj(R[B_L_HAND].q), turn[1] * conj(R[B_R_HAND].q), 0.5f), R[B_L_HAND].p - R[B_R_HAND].p) * (size * 0.5f); vec3 c = (wrist[0] + wrist[1]) * 0.5f;
    for (int again = 0; again < 3; again++) for (int s = 0; s < 2; s++) { const vec3 d = c + apart * (s ? -1.0f : 1.0f) - X[kArm[s]].p; const float l = length(d); if (l > most[s]) c += d * (most[s] / l - 1); }
    for (int s = 0; s < 2; s++) wrist[s] = lerp(wrist[s], c + apart * (s ? -1.0f : 1.0f), both);
  }
  for (int s = 0; s < 2; s++) { arm[s].byWrist = wrist[s] - arm[s].wrist0; arm[s].byTurn = toRotVec(turn[s] * conj(arm[s].turn0)); }
}

void PairFit::Man::armsGo(const float* bends) {
  const Build& b = *real;
  for (int s = 0; s < 2; s++) {
    const int A = kArm[s]; const Arm& h = arm[s]; const vec3 S2 = X[A].p, W2 = h.wrist0 + h.byWrist, E2 = h.elbow0 + h.byElbow; const float l1 = length(b.at[A + 1]), l2 = length(b.at[A + 2]), set = maxf(k[ELBOW + s], k[ELBOW_LOW + s]), lead = set * (1 - maxf(k[PALM + s], k[CLASP]));
    const vec3 u = dir(S2, W2), side = rotate(fromTo(dir(S2, h.wrist0), u), h.elbow0 - S2), own = (E2 - S2) - u * dot(E2 - S2, u); vec3 Wa = W2;                    // the elbow keeps the swing it has in the clip, unless it has a place of its own
    const vec3 Ea = joint(S2, Wa, lerp(normalize(side - u * dot(side, u)), normalize(own), set * smoothstepf(0.02f, 0.10f, length(own))), l1, l2), Eb = S2 + dir(S2, E2) * l1, E3 = S2 + dir(S2, lerp(Ea, Eb, lead)) * l1, W3 = E3 + dir(E3, lerp(Wa, W2, lead)) * l2;
    quat up, lo; turned(R[A].p, R[A + 1].p, R[A + 2].p, rotate(R[A].q, {0, 0, 1}), bends[s], S2, E3, W3, up, lo); X[A].q = up * R[A].q; X[A + 1] = {lo * R[A + 1].q, E3}; X[A + 2] = {normalize(fromRotVec(h.byTurn) * h.turn0), W3};
  }
}

// ---------------------------------------------------------------- these two bodies
void PairFit::create(const Actor& a, const Actor& b) { ready_ = false; if (a.ok() && b.ok()) create(*a.mesh, a.scale, *b.mesh, b.scale); }

void PairFit::create(const Mesh& a, float sa, const Mesh& b, float sb) {
  same_ = ready_ = true; learnt_.clear(); const Mesh* m[2] = {&a, &b}; const float s[2] = {sa, sb};
  for (int i = 0; i < 2; i++) {
    Build& B = build_[i]; const Build& ref = i ? truck() : boone(); B.measure(*m[i], s[i]); float off = 0;
    for (int k = 0; k < NUM_BODY_BONES; k++) off = maxf(off, length(B.at[k] - ref.at[k])); for (int p = 0; p < Build::PARTS; p++) for (int k = 0; k < Build::ALONG; k++) for (int d = 0; d < Build::AROUND; d++) off = maxf(off, fabsf(B.girth[p][k][d] - ref.girth[p][k][d]));
    if (off < 0.002f) B = ref; else same_ = false;
    legs_[i] = (length(B.at[B_L_CALF]) + length(B.at[B_L_FOOT])) / (length(ref.at[B_L_CALF]) + length(ref.at[B_L_FOOT]));
  }
}

void PairFit::learn(const Clip& top, const Clip& other) { if (!same_) known(top, other); }

const PairFit::Learnt& PairFit::known(const Clip& top, const Clip& other) {
  for (auto& l : learnt_) if (l.clip == &top) return l;
  const Trail& tr = trail(top, other); const Clip* clip[2] = {&top, &other}; const int n = tr.n, last = n - 1; Calm calm{n, tr.loop, {}}; std::unique_ptr<Man[]> men[2] = {std::make_unique<Man[]>(size_t(n)), std::make_unique<Man[]>(size_t(n))}; float knees[2][2] = {}, elbows[2][2] = {};
  for (int f = 0; f < n; f++) {
    for (int i = 0; i < 2; i++) {
      Man& m = men[i][f]; m.take(*clip[i], tr.step * float(f), i ? truck() : boone(), build_[i]); memcpy(m.k, tr.at(f, i), sizeof m.k);
      for (int s = 0; s < 2; s++) for (int leg = 0; leg < 2; leg++) { const int j = leg ? kThigh[s] : kArm[s]; (leg ? knees : elbows)[i][s] += dot(cross(m.R[j + 1].p - m.R[j].p, m.R[j + 2].p - m.R[j + 1].p), rotate(m.R[j].q, {0, 0, 1})); }
    }
    for (int i = 0; i < 2; i++) { men[i][f].look(men[1 - i][f]); men[i][f].stand(); }
    trunks(men[0][f], men[1][f]);
  }
  for (int i = 0; i < 2; i++) {
    Man* m = men[i].get(); std::vector<vec3> hip(static_cast<size_t>(n)), bent(size_t(n * JOINTS)); for (int s = 0; s < 2; s++) { knees[i][s] = signf(knees[i][s]); elbows[i][s] = signf(elbows[i][s]); }
    for (int f = 0; f < n; f++) { hip[size_t(f)] = m[f].X[0].p - m[f].R[0].p; for (int j = 0; j < JOINTS; j++) bent[size_t(f * JOINTS + j)] = m[f].bent(j); }
    calm([&](int f) -> vec3& { return hip[size_t(f)]; }); for (int j = 0; j < JOINTS; j++) calm([&](int f) -> vec3& { return bent[size_t(f * JOINTS + j)]; });
    for (int f = 0; f < n; f++) m[f].bend(m[f].R[0].p + hip[size_t(f)], &bent[size_t(f * JOINTS)]);
    for (int s = 0; s < 2; s++) {                                                          // a foot that stands still in the clip stands still here: moved by as much for as long as it is down, and all of the change happens while it is in the air
      struct Stand { int a, b; vec3 from, to; }; std::vector<Stand> stands; std::vector<vec3> by(static_cast<size_t>(n)); auto at = [&](int f) { return m[f < 0 ? 0 : f > last ? last : f].R[kThigh[s] + 2].p; };
      for (int f = 0; f < n; f++) { by[size_t(f)] = flat(hip[size_t(f)]) + flat(at(f) - m[f].R[0].p) * (legs_[i] - 1); m[f].leg[s].planted = m[f].k[FOOT_LOW + s]; }
      auto still = [&](int f) { const xform& F = m[f].R[kThigh[s] + 2]; return F.p.y + under(*m[f].ref, F, m[f].R[kThigh[s] + 3].q, s) < 0.03f && minf(length(flat(at(f + 1) - at(f))), length(flat(at(f) - at(f - 1)))) < 0.15f * tr.step; };
      for (int f = 0; f < n; f++) if (still(f)) { const int a = f; while (f < last && still(f + 1)) f++; if (f - a < 2) continue; vec3 v; for (int g = a; g <= f; g++) v += by[size_t(g)]; v = v * (1 / float(f - a + 1)); stands.push_back({a, f, a == 0 ? by[0] : v, f == last ? by[size_t(last)] : v}); if (a > 0) stands.back().from = stands.back().to; else if (f < last) stands.back().to = stands.back().from; }
      for (size_t k = 0; k <= stands.size(); k++) {
        const Stand* l = k > 0 ? &stands[k - 1] : nullptr; const Stand* r = k < stands.size() ? &stands[k] : nullptr; const int a = l ? l->b + 1 : 0, b = r ? r->a - 1 : last; constexpr float FAR = 6;
        for (int f = a; f <= b; f++) { vec3& v = by[size_t(f)]; const float u = l ? float(f - l->b) : 99, w = r ? float(r->a - f) : 99; if (l && r) v = lerp(l->to, r->from, smooth01(u / (u + w))); else if (l) v = lerp(l->to, v, smooth01(u / FAR)); else if (r) v = lerp(r->from, v, smooth01(w / FAR)); m[f].leg[s].planted = maxf(m[f].leg[s].planted, 1 - smooth01(minf(u, w) / FAR)); }
        if (r) for (int f = r->a; f <= r->b; f++) { by[size_t(f)] = lerp(r->from, r->to, float(f - r->a) / float(r->b - r->a)); m[f].leg[s].planted = 1; }
      }
      for (int f = 0; f < n; f++) m[f].leg[s].stand = by[size_t(f)];
    }
  }
  for (int i = 0; i < 2; i++) { for (int f = 0; f < n; f++) men[i][f].legWish(men[1 - i][f]); for (int s = 0; s < 2; s++) { calm([&](int f) -> vec3& { return men[i][f].leg[s].byKnee; }); calm([&](int f) -> vec3& { return men[i][f].leg[s].byFoot; }); } }
  for (int i = 0; i < 2; i++) for (int f = 0; f < n; f++) men[i][f].legsGo(knees[i]);
  for (int again = 0; again < 2; again++) for (int i : {1, 0}) {
    Man* m = men[i].get(); for (int f = 0; f < n; f++) m[f].armWish(men[1 - i][f]);
    for (int s = 0; s < 2; s++) { calm([&](int f) -> vec3& { return m[f].arm[s].byWrist; }); calm([&](int f) -> vec3& { return m[f].arm[s].byElbow; }); calm([&](int f) -> vec3& { return m[f].arm[s].byTurn; }); }
    for (int f = 0; f < n; f++) m[f].armsGo(elbows[i]);
  }
  Learnt l{&top, n, {}};
  for (int i = 0; i < 2; i++) { l.at[i].resize(size_t(n)); for (int f = 0; f < n; f++) { const Man& m = men[i][f]; Change& c = l.at[i][size_t(f)]; c.hip = m.X[0].p - m.R[0].p; for (int b = 0; b < BONES; b++) c.turn[b] = normalize(conj(m.in.q[b]) * (b ? conj(m.X[kParent[b]].q) * m.X[b].q : m.X[0].q)); } }
  learnt_.push_back(std::move(l)); return learnt_.back();
}

// ---------------------------------------------------------------- in the fight
void PairFit::pose(const Clip& top, const Clip& other, float t, Pose& outTop, Pose& outOther) {
  Pose* out[2] = {&outTop, &outOther}; const Clip* clip[2] = {&top, &other}; for (int i = 0; i < 2; i++) { sampleClip(*clip[i], t, *out[i]); out[i]->hip = out[i]->hip * (i ? truck() : boone()).at[0].y; }
  if (same_) return; const Learnt& l = known(top, other); const float d = top.duration(); if (top.loop()) { t = fmodf(t, d); if (t < 0) t += d; }
  const float f = d > 0 ? sat(t / d) * float(l.n - 1) : 0; const int a = int(f) < l.n - 1 ? int(f) : l.n - 2; const float u = f - float(a);
  for (int i = 0; i < 2; i++) { const Change &p = l.at[i][size_t(a)], &q = l.at[i][size_t(a + 1)]; out[i]->hip += lerp(p.hip, q.hip, u); for (int b = 0; b < BONES; b++) out[i]->q[b] = normalize(out[i]->q[b] * nlerp(p.turn[b], q.turn[b], u)); }
}
}
