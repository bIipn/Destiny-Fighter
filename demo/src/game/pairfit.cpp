#include "game/pairfit.h"
#include <memory>
#include "game/actor.h"

namespace game {
namespace {
const int kParent[B_L_FINGER0] = {-1, 0, 1, 2, 3, 4, 5, 5, 7, 8, 9, 5, 11, 12, 13, 2, 15, 16, 17, 2, 19, 20, 21};
enum { PELVIS, WAIST, RIBS, CHEST, NECK, HEAD, L_UPPER, L_LOWER, R_UPPER, R_LOWER, L_THIGH, L_SHIN, R_THIGH, R_SHIN };
const int kBone[Build::PARTS] = {B_PELVIS, B_SPINE, B_SPINE1, B_SPINE2, B_NECK, B_HEAD, B_L_ARM, B_L_FORE, B_R_ARM, B_R_FORE, B_L_THIGH, B_L_CALF, B_R_THIGH, B_R_CALF};
const int kNext[Build::PARTS] = {B_SPINE, B_SPINE1, B_SPINE2, B_NECK, B_HEAD, -1, B_L_FORE, B_L_HAND, B_R_FORE, B_R_HAND, B_L_CALF, B_L_FOOT, B_R_CALF, B_R_FOOT};
const int kCorner[Build::CORNERS / 14] = {B_PELVIS, B_SPINE, B_SPINE1, B_SPINE2, B_NECK, B_HEAD, B_L_CLAV, B_R_CLAV};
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
  for (size_t i = 0; i < m.verts.size(); i++) { int b = owner(m.verts[i]); if (b < B_FACE0) continue; while (b >= B_FACE0) b = m.parent[size_t(b)]; if (b != B_HEAD) use[i] = 0; }      // a tail, a bell, the end of a chain: they hang on spare bones of the face, and swing by themselves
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
  float most[CORNERS], out[LIMBS][EDGES], tread[2][BOOT]; for (float& v : most) v = -1e9f; for (auto& f : out) for (float& v : f) v = -1e9f; for (auto& f : tread) for (float& v : f) v = -1e9f; for (int c = 0; c < CORNERS; c++) corner[c] = {kCorner[c / 14], {}}; for (int f = 0; f < 10; f++) tip[f / 5][f % 5] = {at[(f < 5 ? B_L_FINGER0 : B_R_FINGER0) + f % 5 * 3 + 2].x * 0.9f, 0, 0};
  static const vec3 round[14] = {{1, 0, 0}, {-1, 0, 0}, {0, 1, 0}, {0, -1, 0}, {0, 0, 1}, {0, 0, -1}, {1, 1, 1}, {1, 1, -1}, {1, -1, 1}, {1, -1, -1}, {-1, 1, 1}, {-1, 1, -1}, {-1, -1, 1}, {-1, -1, -1}}, step[BOOT / 2] = {{0, -3, -1}, {0, -3, 1}, {1, -3, 0}, {-1, -3, 0}, {0, 1, 0}, {0, 0, 1}, {0, 0, -1}, {0, -1, 2}};
  for (size_t i = 0; i < m.verts.size(); i++) if (use[i]) {
    int b = owner(m.verts[i]); if (b >= B_FACE0) b = B_HEAD; const vec3 p{m.verts[i].pos[0], m.verts[i].pos[1], m.verts[i].pos[2]};
    const vec3 q = (inverse(rest[b]) * p) * s; if (b >= B_L_FINGER0 && b < B_FACE0) { const int f = b - B_L_FINGER0; if (vec3& t = tip[f / 15][f % 15 / 3]; f % 3 == 2 && q.x > t.x) t = q; }
    for (int l = 0; l < LIMBS; l++) if (kBone[L_UPPER + l] == b) for (int d = 0; d < EDGES; d++) { const float v = dot(q, round[d]); if (v > out[l][d]) { out[l][d] = v; edge[l][d] = q; } }
    for (int k = 0; k < CORNERS / 14; k++) if (kCorner[k] == b) for (int d = 0; d < 14; d++) { const int c = k * 14 + d; const float v = dot(q, round[d]); if (v > most[c]) { most[c] = v; corner[c].at = q; } }
    for (int f = 0; f < 2; f++) { const int F = f ? B_R_FOOT : B_L_FOOT, toes = b - F; if (toes != 0 && toes != 1) continue; float w[2] = {}; for (int j = 0; j < 4; j++) w[m.verts[i].joints[j] == F + 1] += float(m.verts[i].weights[j]);
      for (int d = 0; d < BOOT / 2; d++) { const int k = toes * BOOT / 2 + d; const float v = dot(p - rest[b].p, step[d]); if (v > tread[f][k]) { tread[f][k] = v; boot[f][k] = {(inverse(rest[F]) * p) * s, (inverse(rest[F + 1]) * p) * s, w[0] / (w[0] + w[1])}; } } }
  }
  { const xform in = inverse(rest[B_L_HAND]); const float mid = at[B_L_FINGER0 + 6].x; float sum = 0, n = 0; for (size_t i = 0; i < m.verts.size(); i++) if (use[i] && owner(m.verts[i]) == B_L_HAND) { const vec3 q = (in * vec3{m.verts[i].pos[0], m.verts[i].pos[1], m.verts[i].pos[2]}) * s; if (q.x > mid * 0.4f && q.x < mid && fabsf(q.z) < mid * 0.25f && q.y > 0) { sum += q.y; n++; } } if (n > 0) palm = sum / n; }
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
vec3 joint(vec3 a, vec3& c, vec3 side, float l1, float l2, float least) {
  const vec3 d = c - a; const float L = maxf(length(d), 1e-4f), D = clampf(L, maxf(fabsf(l1 - l2) + 0.02f, least), (l1 + l2) * 0.998f); const vec3 u = d * (1 / L); c = a + u * D;
  const float x = (l1 * l1 - l2 * l2 + D * D) / (2 * D); return a + u * x + normalize(side - u * dot(side, u)) * sqrtf(maxf(l1 * l1 - x * x, 0));
}
// To which side a limb bends, when it went from a over b to c and now goes from a towards c2: as before, by its hinge when it was straight, and by habit when it has to point somewhere else altogether.
vec3 bendSide(vec3 a, vec3 b, vec3 c, vec3 hinge, float bends, vec3 a2, vec3 c2, vec3 habit) {
  const vec3 d = dir(a, c), u = dir(a2, c2), e = dir(a, b), off = e - d * dot(e, d), by = cross(d, hinge) * bends; const float l = length(off), k = smoothstepf(0.05f, 0.25f, l), far = smoothstepf(-0.3f, -0.8f, dot(d, u));
  return normalize(lerp(rotate(fromTo(d, u), normalize(lerp(normalize(by - d * dot(by, d)), l > 1e-4f ? off * (1 / l) : by, k))), habit, far));
}
// This long, and (k = 1) ending as much higher or lower as d does, on a level with where it was; k = 0: simply along d. side: the way out for a d that points straight down.
vec3 level(vec3 d, float l, float k, vec3 side) {
  const vec3 u = normalize(d) * l; k *= falls(1, 1.25f, fabsf(d.y) / l); if (k < 0.001f) return u; const vec3 h = flat(d); const float drop = clampf(d.y, -l * 0.999f, l * 0.999f), out = length(h), need = sqrtf(l * l - drop * drop);
  vec3 to = h * (need / maxf(out, 1e-4f)); if (need > out) { const vec3 way = normalize(lerp(normalize(flat(side)), normalize(h), sat(out / 0.12f))); const float q = dot(h, way); to = h + way * (sqrtf(q * q + need * need - out * out) - q); }
  return lerp(u, to + vec3{0, drop, 0}, k);
}
// An elbow that is lower than it may be goes up on its circle between shoulder and wrist, as far as it has to.
vec3 upTo(vec3 S, vec3 W, vec3 E, float least) {
  if (E.y >= least) return E; const vec3 ax = dir(S, W), C = S + ax * dot(E - S, ax), e = E - C; const float r = length(e); const vec3 x = normalize(e), y = cross(ax, x); const float most = sqrtf(x.y * x.y + y.y * y.y), top = atan2f(y.y, x.y);
  if (r < 0.01f || most < 0.01f) return E; const float by = top - signf(top) * acosf(clampf((least - C.y) / (r * most), -1, 1)); return C + (x * cosf(by) + y * sinf(by)) * r;
}
vec3 turnTo(vec3 a, vec3 b, float k) { return k <= 0 ? a : k >= 1 ? b : rotate(fromRotVec(toRotVec(fromTo(a, b)) * k), a); }        // from one direction towards another, this share of the way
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

// The lowest point of a foot, seen from the ankle.
float under(const Build& b, const xform& foot, const quat& toe, int s) { const float at = rotate(foot.q, b.at[s ? B_R_TOE : B_L_TOE]).y; float y = 9; for (const Build::Sole& p : b.boot[s]) y = minf(y, lerpf(at + rotate(toe, p.toes).y, rotate(foot.q, p.foot).y, p.w)); return y; }

// How far a limb reaches down below its elbow or knee, or (end) below its wrist or ankle, when its two bones are turned like this.
float below(const Build& b, int upper, const quat& q1, const quat& q2, bool end) {
  const float l1 = b.to[upper], l2 = b.to[upper + 1]; const auto &one = b.edge[upper - L_UPPER], &two = b.edge[upper + 1 - L_UPPER]; float y = 0;
  if (!end) for (const vec3& p : one) if (p.x > l1 * 0.5f) y = minf(y, rotate(q1, {p.x - l1, p.y, p.z}).y);
  for (const vec3& p : two) if (end == (p.x > l2 * 0.5f)) y = minf(y, rotate(q2, {end ? p.x - l2 : p.x, p.y, p.z}).y);
  return y;
}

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
  struct Arm { Spot palm, elbow; vec3 elbow0, wrist0, byElbow, byWrist, byTurn, side; quat turn0; float rest, low; } arm[2];                 // where the arm would be without holding on to anything, how much each end of it has to move from there, and to which side the elbow goes
  struct Leg { Spot knee, foot, beside; vec3 byKnee, byFoot, stand, side; float planted, rest, low; } leg[2];            // rest, low: elbow and wrist, knee and ankle do not come nearer to the ground than this
  vec3 tip[2][5]; float tipLow[2];                               // where his fingertips are, seen from the hand; and how low the lowest of them is in the clip
  struct Clear { vec3 end; float swing = 0; } clear[4];         // arms, then legs: a free hand or foot goes round a body, elbow and knee swing round it
  void take(const Clip& c, float t, const Build& r, const Build& b) { sampleClip(c, t, in); ref = &r; real = &b; in.hip = in.hip * r.at[0].y; memcpy(q, in.q, sizeof q); chain(r, q, in.hip, R); chain(b, q, in.hip, X);
    auto tipOf = [&](const Build& w, int s, int i, vec3 end) { const int f = (s ? B_R_FINGER0 : B_L_FINGER0) + i * 3; return xform{in.q[f], w.at[f]} * xform{in.q[f + 1], w.at[f + 1]} * xform{in.q[f + 2], w.at[f + 2]} * end; };
    for (int s = 0; s < 2; s++) { tipLow[s] = 0.01f; for (int i = 0; i < 5; i++) { tip[s][i] = tipOf(b, s, i, b.tip[s][i]); tipLow[s] = minf(tipLow[s], (R[kArm[s] + 2] * tipOf(r, s, i, {r.at[(s ? B_R_FINGER0 : B_L_FINGER0) + i * 3 + 2].x * 0.9f, 0, 0})).y); } } }
  void bend(vec3 hip, const vec3* by) { for (int j = 0; j < JOINTS; j++) q[kHinge[j]] = normalize(fromRotVec(by[j]) * in.q[kHinge[j]]); chain(*real, q, hip, X); }
  vec3 bent(int j) const { return toRotVec(q[kHinge[j]] * conj(in.q[kHinge[j]])); }
  void look(const Man& o); void stand();
  vec3 footTo(int s, vec3& knee) const; void legWish(const Man& o, const float* bends); void legAt(int s, float swing, vec3& knee, vec3& foot) const; void legsGo(const float* bends);
  void armWish(const Man& o, const float* bends); void armAt(int s, float swing, vec3& elbow, vec3& wrist) const; void armsGo(const float* bends);
  void heights(); float folds(int s) const; void slide(const Man& o, int s, vec3 steady);
  float blocked(const Man& o, int limb, vec3 a, vec3 b, vec3 c) const; void makeWay(const Man& o);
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

// The same for turns.
void calmTurns(std::vector<quat>& q, bool loop) {
  const int n = int(q.size()), last = n - 1; if (n < 6) return; const float w[3] = {0.375f, 0.25f, 0.0625f}; const std::vector<quat> was = q; auto get = [&](int f) { return was[size_t(f)]; }; auto over = [&](quat end, quat in) { return end * conj(in) * end; };
  for (int f = 0; f < n; f++) { const quat m = get(f); quat v = {m.x * w[0], m.y * w[0], m.z * w[0], m.w * w[0]}; for (int e = 1; e < 3; e++) for (int g : {f - e, f + e}) { const quat o = loop ? get((g + last) % last) : g < 0 ? over(get(0), get(-g)) : g > last ? over(get(last), get(2 * last - g)) : get(g); const float k = dot(o, m) < 0 ? -w[e] : w[e]; v = {v.x + o.x * k, v.y + o.y * k, v.z + o.z * k, v.w + o.w * k}; } q[size_t(f)] = normalize(v); }
}

struct PairFit::Trail {
  int n = 0; bool loop = false; float step = 0; std::vector<float> k; std::vector<u8> free;      // so many moments, that many seconds apart: both men, all channels; and who is in the air with nobody holding him
  struct End { vec3 apart; quat q[2][BONES]; } end[2];           // how the two hold each other where the clip begins and ends
  const Clip* like[2] = {}; int its[2] = {};                    // a clip that begins (0) or ends (1) in the same pose as this one does
  static bool same(const End& a, const End& b) { if (length(a.apart - b.apart) > 0.01f) return false; for (int i = 0; i < 2; i++) for (int j = 0; j < BONES; j++) if (fabsf(dot(a.q[i][j], b.q[i][j])) < 0.9998f) return false; return true; }
  const float* at(int f, int man) const { return &k[size_t((f * 2 + man) * CHANNELS)]; }
};

const PairFit::Trail& PairFit::trail(const Clip& top, const Clip& other) {
  static std::vector<std::pair<const Clip*, std::unique_ptr<Trail>>> all; for (auto& t : all) if (t.first == &top) return *t.second;
  auto trail = std::make_unique<Trail>(); Trail& t = *trail; const int frames = int(top.frames.size()), n = t.n = (frames + 1) / 2 < 2 ? 2 : (frames + 1) / 2; t.loop = top.loop(); t.step = top.duration() / float(n - 1); std::vector<float> raw(size_t(n * 2 * CHANNELS)); auto men = std::make_unique<Man[]>(2);
  for (int f = 0; f < n; f++) {
    men[0].take(top, t.step * float(f), boone(), boone()); men[1].take(other, t.step * float(f), truck(), truck());
    for (int e = 0; e < 2; e++) if (f == (e ? n - 1 : 0)) { t.end[e].apart = men[1].in.hip - men[0].in.hip; for (int i = 0; i < 2; i++) memcpy(t.end[e].q[i], men[i].in.q, sizeof t.end[e].q[i]); }
    for (int i = 0; i < 2; i++) {
      Man &a = men[i], &o = men[1 - i]; float* k = &raw[size_t((f * 2 + i) * CHANNELS)]; const Build& b = *a.ref; a.look(o); float sum = 0, low = 9; auto rests = [&](int c, float clear) { const float d = maxf(clear, 0) + 0.05f; sum += k[CARRIES + c] = 1 / (d * d * d); };
      for (int s = 0; s < SITES; s++) { const Site& site = kSite[s]; const vec3 p = a.R[kBone[site.part]] * skinAt(b, site); const float r = ball(b, site); k[ON_HIM + s] = falls(0.02f, 0.20f, find(*o.ref, *o.ref, o.R, p, TRUNK | THIGHS, r, r).gap); k[ON_FLOOR + s] = falls(0.01f, 0.10f, p.y - r); k[CARRIES + 4 + s] = 0; low = minf(low, p.y - r); if (site.y < 0 || site.part >= L_UPPER) rests(4 + s, p.y - r); }
      for (int s = 0; s < 2; s++) {
        const int A = kArm[s], T = kThigh[s]; const float foot = a.R[T + 2].p.y + under(b, a.R[T + 2], a.R[T + 3].q, s), knee = a.R[T + 1].p.y - b.radius(kUpperLeg[s], 1, 1, 0); rests(s, foot); rests(2 + s, knee);
        k[PALM + s] = falls(0.03f, 0.10f, a.arm[s].palm.gap); k[ELBOW + s] = falls(0.02f, 0.10f, a.arm[s].elbow.gap); k[PALM_LOW + s] = falls(0.05f, 0.16f, a.R[A + 2].p.y); k[ELBOW_LOW + s] = falls(0.02f, 0.10f, a.R[A + 1].p.y - b.radius(kUpper[s], 1, 1, 0));
        k[KNEE + s] = falls(0.02f, 0.12f, a.leg[s].knee.gap); k[FOOT + s] = falls(0.02f, 0.10f, a.leg[s].foot.gap); k[KNEE_LOW + s] = falls(0.02f, 0.10f, knee); k[FOOT_LOW + s] = falls(0.02f, 0.16f, foot); k[BESIDE + s] = falls(0.03f, 0.15f, a.leg[s].beside.gap) * k[FOOT_LOW + s]; low = minf(low, minf(foot, knee)); }
      k[CLASP] = falls(0.10f, 0.18f, length(a.R[B_L_HAND].p - a.R[B_R_HAND].p)); for (int s = 0; s < RESTS; s++) k[CARRIES + s] /= sum; k[AIR] = smoothstepf(0.04f, 0.20f, low);
    }
    float touch = 0; for (int i = 0; i < 2; i++) { const float* k = &raw[size_t((f * 2 + i) * CHANNELS)]; for (int s = 0; s < SITES; s++) touch = maxf(touch, k[ON_HIM + s]); for (int s = 0; s < 2; s++) touch = maxf(touch, k[PALM + s]); }
    for (int i = 0; i < 2; i++) t.free.push_back(touch < 0.05f && raw[size_t((f * 2 + i) * CHANNELS + AIR)] > 0.1f);
  }
  // A touch does not begin from one picture to the next: he knows a moment before where he is going to hold on.
  t.k.resize(raw.size()); std::vector<float> wide(size_t(n), 0.0f); constexpr int SOFT = 5; const int last = n - 1; auto wrap = [&](int f) { return t.loop ? (f % last + last) % last : f < 0 ? 0 : f > last ? last : f; };
  for (int c = 0; c < 2 * CHANNELS; c++) {
    const int kind = c % CHANNELS, early = (kind >= CARRIES && kind < PALM) || kind == AIR ? 0 : kind >= ON_FLOOR && kind < CARRIES ? 1 : 3; auto get = [&](int f) { return raw[size_t(wrap(f) * 2 * CHANNELS + c)]; };
    for (int f = 0; f < n; f++) { float v = 0; for (int e = -early; e <= early; e++) v = maxf(v, get(f + e)); wide[size_t(f)] = v; }
    for (int f = 0; f < n; f++) { float v = 0, w = 0; for (int e = -SOFT; e <= SOFT; e++) { const float g = 0.5f + 0.5f * cosf(PI * float(e) / float(SOFT + 1)); v += wide[size_t(wrap(f + e))] * g; w += g; } t.k[size_t(f * 2 * CHANNELS + c)] = v / w; }
  }
  // Where one clip begins in the pose in which another ends they agree on who touches what, or the two bodies would jump there: whoever came first is right, and the other goes over to his own mind in a third of a second.
  constexpr int GOES_OVER = 10;
  for (int e = 0; e < 2; e++) {
    const float* right = nullptr; for (auto& o : all) for (int g = 0; g < 2 && !right; g++) if (Trail::same(t.end[e], o.second->end[g])) { right = o.second->at(g ? o.second->n - 1 : 0, 0); t.like[e] = o.first; t.its[e] = g; } if (!right && e && !t.loop && Trail::same(t.end[0], t.end[1])) right = t.at(0, 0); if (!right) continue;
    float by[2 * CHANNELS]; const float* is = t.at(e ? last : 0, 0); for (int c = 0; c < 2 * CHANNELS; c++) by[c] = right[c] - is[c];
    for (int g = 0; g < GOES_OVER && g <= last; g++) { const float w = 1 - smooth01(float(g) / float(GOES_OVER < last ? GOES_OVER : last)); float* k = &t.k[size_t((e ? last - g : g) * 2 * CHANNELS)]; for (int c = 0; c < 2 * CHANNELS; c++) k[c] = sat(k[c] + by[c] * w); }
  }
  all.emplace_back(&top, std::move(trail)); return *all.back().second;
}

// ---------------------------------------------------------------- hips, back, neck and head
// How high his hips are, if whatever carries him stays as near to the ground.
void PairFit::Man::stand() {
  const Build &a = *ref, &b = *real; float h = 0;
  for (int s = 0; s < 2; s++) {
    const int T = kThigh[s]; const vec3 H = R[T].p, K = R[T + 1].p, F = R[T + 2].p; const float up = X[0].p.y - X[T].p.y, l1 = (H - K).y * length(b.at[T + 1]) / length(a.at[T + 1]), l2 = (K - F).y * length(b.at[T + 2]) / length(a.at[T + 2]);
    h += k[CARRIES + s] * (F.y + under(a, R[T + 2], R[T + 3].q, s) - under(b, R[T + 2], R[T + 3].q, s) + l2 + l1 + up) + k[CARRIES + 2 + s] * (K.y + below(a, kUpperLeg[s], R[T].q, R[T + 1].q, false) - below(b, kUpperLeg[s], R[T].q, R[T + 1].q, false) + l1 + up);
  }
  for (int s = 0; s < SITES; s++) if (k[CARRIES + 4 + s] > 0) h += k[CARRIES + 4 + s] * ((R[kBone[kSite[s].part]] * skinAt(a, kSite[s])).y - ball(a, kSite[s]) + ball(b, kSite[s]) + X[0].p.y - (X[kBone[kSite[s].part]] * skinAt(b, kSite[s])).y);
  height = h; X[0].p.y = h; chain(b, q, X[0].p, X);
}

namespace {
// How far a limb folds: its two ends never come nearer to each other than this (or than in the clip). Thick arms fold less.
float fold(const Build& b, int bone, int part) { const float l = length(b.at[bone + 1]) + length(b.at[bone + 2]); return 0.2f * l + 0.6f * (b.radius(part, 0.5f, 1, 0) + b.radius(part + 1, 0.4f, 1, 0)); }

struct Hold {                                                    // which places of the two touch which, at one moment
  struct Touch { Spot on; vec3 at; float k, floor, y, r; } touch[2][PairFit::SITES]; bool low[2][Build::CORNERS] = {};
  void look(const PairFit::Man& one, const PairFit::Man& two) {
    const PairFit::Man* man[2] = {&one, &two};
    for (int w = 0; w < 2; w++) for (int i = 0; i < PairFit::SITES; i++) {
      const PairFit::Man &m = *man[w], &o = *man[1 - w]; const Site& s = kSite[i]; Touch& t = touch[w][i]; const float r = ball(*m.ref, s); const vec3 p = m.R[kBone[s.part]] * skinAt(*m.ref, s); t.at = skinAt(*m.real, s); t.r = ball(*m.real, s); t.y = p.y - r; t.k = m.k[ON_HIM + i]; t.floor = m.k[ON_FLOOR + i] * 2;
      if (t.k > 0.004f) t.on = find(*o.ref, *o.real, o.R, p, TRUNK | THIGHS, r, t.r); }
  }
};

// One step towards it: both together, with the least bending.
void trunks(PairFit::Man& one, PairFit::Man& two, Hold& hold) {
  PairFit::Man* man[2] = {&one, &two}; Wishes all; float x[N];
  for (int w = 0; w < 2; w++) {
    PairFit::Man &m = *man[w], &o = *man[1 - w]; const float lying = falls(0.30f, 0.60f, m.R[0].p.y / m.ref->at[0].y);
    for (int i = 0; i < PairFit::SITES; i++) {
      const Hold::Touch& t = hold.touch[w][i]; const int b = kBone[kSite[i].part]; const vec3 p = m.X[b] * t.at; const float y = p.y - t.r, in = y - minf(t.y, 0.005f);
      if (t.k > 0.004f) { const vec3 e = p - where(t.on, o.X); for (int c = 0; c < 3; c++) { all.moves(w, b, m.X, p, kAxis[c], 1); for (int j = 0; j < t.on.n; j++) if (t.on.w[j] > 0.01f) all.moves(1 - w, t.on.bone[j], o.X, p, kAxis[c], -t.on.w[j]); all.wish(e[c], t.k); } }
      if (t.floor > 0.004f) { all.moves(w, b, m.X, p, kAxis[1], 1); all.wish(y - t.y, t.floor); }
      if (in < 0) { all.moves(w, b, m.X, p, kAxis[1], 1); all.wish(in, 2); }
    }
    for (int i = 0; i < Build::CORNERS; i++) { const Build::Corner& c = m.real->corner[i]; const vec3 p = m.X[c.bone] * c.at; bool& low = hold.low[w][i]; low = p.y < (low ? 0.02f : 0.0f); if (low) { all.moves(w, c.bone, m.X, p, kAxis[1], 1); all.wish(p.y, 40); } }        // whatever sticks out of him, a hump or a horn, stays above the ground
    for (int s = 0; s < 2; s++) if (m.k[PALM + s] > 0.01f) {
      const int A = kArm[s]; const Spot& on = m.arm[s].palm; const vec3 S = m.X[A].p, P = where(on, o.X); const float grown = m.real->at[kMiddle[s]].x / m.ref->at[kMiddle[s]].x, reach = (length(m.real->at[A + 1]) + length(m.real->at[A + 2])) * 0.96f + m.real->at[kMiddle[s]].x * 0.6f, d = length(P - S);
      if (const float air = o.k[AIR] * m.k[PALM + s]; air > 0.01f) {                    // whoever hangs in the air goes where the hands that carry him are
        const vec3 want = S + rotate(m.X[B_NECK].q * conj(m.R[B_NECK].q), m.R[A + 2].p + rotate(m.R[A + 2].q, {m.ref->at[kMiddle[s]].x * 0.75f, m.ref->palm, 0}) - m.R[A].p) * (reach / ((length(m.ref->at[A + 1]) + length(m.ref->at[A + 2])) * 0.96f + m.ref->at[kMiddle[s]].x * 0.6f)), e = P - want;
        for (int c = 0; c < 3; c++) { all.moves(w, A, m.X, want, kAxis[c], -1); for (int j = 0; j < on.n; j++) all.moves(1 - w, on.bone[j], o.X, P, kAxis[c], on.w[j]); all.wish(e[c], air); } }
      if (d > reach) { const vec3 u = (S - P) * (1 / d); all.moves(w, A, m.X, S, u, 1); for (int j = 0; j < on.n; j++) all.moves(1 - w, on.bone[j], o.X, P, u, -on.w[j]); all.wish(d - reach, m.k[PALM + s]); }         // an arm that is too short pulls the two of them together
      const vec3 W = P - rotate(m.R[A + 2].q, {m.ref->at[kMiddle[s]].x * 0.75f, m.ref->palm, 0}) * grown; const float near = length(W - S), least = minf(fold(*m.real, A, kUpper[s]), length(m.R[A + 2].p - m.R[A].p) * reach / ((length(m.ref->at[A + 1]) + length(m.ref->at[A + 2])) * 0.96f + m.ref->at[kMiddle[s]].x * 0.6f));
      if (near < least) { const vec3 u = (S - W) * (1 / maxf(near, 0.02f)); all.moves(w, A, m.X, S, u, 1); for (int j = 0; j < on.n; j++) all.moves(1 - w, on.bone[j], o.X, P, u, -on.w[j]); all.wish(near - least, m.k[PALM + s] * 2); } }        // and one that is too long to fold holds them apart
    const vec3 off = m.X[0].p - m.R[0].p; const float held = 1 - 0.95f * m.k[AIR], stay = 0.25f + 3 * lying; for (int c = 0; c < 3; c++) { all.moves(w, B_ROOT, m.X, m.X[0].p, kAxis[c], 1); all.wish(c == 1 ? m.X[0].p.y - m.height : off[c], (c == 1 ? 0.6f : stay) * held); }
    for (int j = 0; j < PairFit::JOINTS; j++) {                                          // and nobody bends more than he has to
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

// How low elbows, wrists, knees and ankles may come: no plate, no bracer and no thick calf goes into the ground, turned as it is now. (Where the clip has some skin below the ground by our measure, it may stay that much below it.)
void PairFit::Man::heights() {
  const Build &a = *ref, &b = *real; auto least = [&](int j, int part, bool end) { return minf(R[j + 1 + end].p.y + below(a, part, R[j].q, R[j + 1].q, end), 0) - below(b, part, X[j].q, X[j + 1].q, end); };
  for (int s = 0; s < 2; s++) {
    const int A = kArm[s], T = kThigh[s], M = kMiddle[s]; arm[s].rest = least(A, kUpper[s], false); arm[s].low = maxf(least(A, kUpper[s], true), minf(R[A + 2].p.y * b.at[M].x / a.at[M].x, 0.03f));
    leg[s].rest = least(T, kUpperLeg[s], false); leg[s].low = maxf(least(T, kUpperLeg[s], true), -under(b, R[T + 2], R[T + 3].q, s) - 0.004f);
  }
}

// ---------------------------------------------------------------- legs
namespace {
// Where his legs would be without anything to stand or kneel on: as in the clip, from his own hips.
void hanging(const PairFit::Man& m, int s, vec3& knee, vec3& foot) { const int T = kThigh[s]; knee = m.X[T].p + (m.R[T + 1].p - m.R[T].p) * (length(m.real->at[T + 1]) / length(m.ref->at[T + 1])); foot = knee + (m.R[T + 2].p - m.R[T + 1].p) * (length(m.real->at[T + 2]) / length(m.ref->at[T + 2])); }
}
// Where his ankle has to be: on the other man, where it hangs, or where it stands.
vec3 PairFit::Man::footTo(int s, vec3& knee) const {
  const Build &a = *ref, &b = *real; const int T = kThigh[s]; const Leg& l = leg[s]; vec3 foot; hanging(*this, s, knee, foot); knee += l.byKnee; foot += l.byFoot + clear[2 + s].end;
  knee.y = lerpf(knee.y, R[T + 1].p.y + below(a, kUpperLeg[s], R[T].q, R[T + 1].q, false) - below(b, kUpperLeg[s], R[T].q, R[T + 1].q, false), k[KNEE_LOW + s]);
  return lerp(foot, R[T + 2].p + l.stand + vec3{0, under(a, R[T + 2], R[T + 3].q, s) - under(b, R[T + 2], R[T + 3].q, s), 0}, l.planted);
}

void PairFit::Man::legWish(const Man& o, const float* bends) {
  for (int s = 0; s < 2; s++) {
    const int T = kThigh[s]; Leg& l = leg[s]; vec3 K, F; hanging(*this, s, K, F); l.byKnee = (where(l.knee, o.X) - K) * k[KNEE + s]; l.byFoot = (where(l.foot, o.X) - F) * (k[FOOT + s] * (1 - k[FOOT_LOW + s])); F = footTo(s, K);
    l.side = lerp(bendSide(R[T].p, R[T + 1].p, R[T + 2].p, rotate(R[T].q, {0, 0, 1}), bends[s], X[T].p, F, rotate(X[B_PELVIS].q, {0.2f, 1, s ? -0.2f : 0.2f})), dir(X[T].p, K), k[KNEE + s]);
  }
}

void PairFit::Man::legAt(int s, float swing, vec3& K3, vec3& F3) const {
  const Build& b = *real; const int T = kThigh[s]; const vec3 H = X[T].p; vec3 K; const vec3 F = footTo(s, K); const float l1 = length(b.at[T + 1]), l2 = length(b.at[T + 2]), knee = k[KNEE_LOW + s], stands = leg[s].planted, floor = leg[s].low, rest = leg[s].rest;
  // Led by the foot, or by the knee when that is what he kneels on (it swings to the side along the ground). What is on the ground stays there; how far away it gets depends on the length of his bones.
  const float lead = maxf(knee, k[KNEE + s] * (1 - stands) * 0.8f); vec3 Fa = F; const vec3 Ka = joint(H, Fa, rotate(fromRotVec(dir(H, F) * (swing * (1 - lead))), leg[s].side), l1, l2, minf(fold(b, T, kUpperLeg[s]), length(R[T + 2].p - R[T].p) * (l1 + l2) / (length(ref->at[T + 1]) + length(ref->at[T + 2])))), Kb = H + level(rotate(fromRotVec({0, swing * lead, 0}), K - H), l1, knee, leg[s].side);
  K3 = H + turnTo(dir(H, Ka), dir(H, Kb), lead) * l1; if (K3.y < rest) K3 = H + level(vec3{K3.x, rest, K3.z} - H, l1, 1, leg[s].side);
  F3 = K3 + normalize(level(lerp(Fa, F, lead) - K3, l2, stands * lead, leg[s].side)) * l2; if (F3.y < floor) F3 = K3 + level(vec3{F3.x, floor, F3.z} - K3, l2, 1, leg[s].side);        // never through the ground
}

void PairFit::Man::legsGo(const float* bends) {
  for (int s = 0; s < 2; s++) {
    const int T = kThigh[s]; vec3 K3, F3; legAt(s, clear[2 + s].swing, K3, F3); quat up, lo; turned(R[T].p, R[T + 1].p, R[T + 2].p, rotate(R[T].q, {0, 0, 1}), bends[s], X[T].p, K3, F3, up, lo);
    X[T].q = up * R[T].q; X[T + 1] = {lo * R[T + 1].q, K3}; X[T + 2] = {R[T + 2].q, F3}; X[T + 3] = {R[T + 3].q, F3 + rotate(R[T + 2].q, real->at[T + 3])};
  }
}

// ---------------------------------------------------------------- arms
// How near to its shoulder this wrist can come.
float PairFit::Man::folds(int s) const { const int A = kArm[s]; return minf(fold(*real, A, kUpper[s]), length(R[A + 2].p - R[A].p) * (length(real->at[A + 1]) + length(real->at[A + 2])) / (length(ref->at[A + 1]) + length(ref->at[A + 2]))); }

void PairFit::Man::armWish(const Man& o, const float* bends) {
  const Build &a = *ref, &b = *real; const quat chest = X[B_NECK].q * conj(R[B_NECK].q); const float size = b.at[kMiddle[0]].x / a.at[kMiddle[0]].x, both = k[CLASP]; vec3 wrist[2]; quat turn[2]; float most[2];
  for (int s = 0; s < 2; s++) {
    const int A = kArm[s]; Arm& h = arm[s]; const vec3 S = R[A].p, E = R[A + 1].p, W = R[A + 2].p; const float l1 = length(b.at[A + 1]), l2 = length(b.at[A + 2]), onHim = k[PALM + s]; most[s] = (l1 + l2) * 0.995f;
    h.elbow0 = X[A].p + rotate(chest, E - S) * (l1 / length(a.at[A + 1])); h.wrist0 = h.elbow0 + rotate(chest, W - E) * (l2 / length(a.at[A + 2])); h.turn0 = chest * R[A + 2].q; wrist[s] = h.wrist0; turn[s] = h.turn0; vec3 elbow = h.elbow0;
    if (onHim > 0.001f) {                                                                 // the palm lies on the same place of the other man, and turns with that part of him
      const Spot& p = h.palm; quat t{0, 0, 0, 0}, first; for (int i = 0; i < p.n; i++) { quat d = o.X[p.bone[i]].q * conj(o.R[p.bone[i]].q); if (!i) first = d; const float w = dot(first, d) < 0 ? -p.w[i] : p.w[i]; t = {t.x + d.x * w, t.y + d.y * w, t.z + d.z * w, t.w + d.w * w}; }
      t = normalize(t) * R[A + 2].q; const vec3 to = where(p, o.X) - rotate(t, {b.at[kMiddle[s]].x * 0.75f, b.palm, 0});
      wrist[s] = lerp(wrist[s], to, onHim); turn[s] = nlerp(turn[s], t, onHim); }
    turn[s] = nlerp(turn[s], R[A + 2].q, k[PALM_LOW + s] * (1 - onHim));                   // on the ground it lies as in the clip
    if (k[ELBOW + s] > 0.001f) elbow = lerp(elbow, where(h.elbow, o.X), k[ELBOW + s]);
    wrist[s].y = lerpf(wrist[s].y, W.y * size, k[PALM_LOW + s]); elbow.y = lerpf(elbow.y, E.y + below(a, kUpper[s], R[A].q, R[A + 1].q, false) - below(b, kUpper[s], R[A].q, R[A + 1].q, false), k[ELBOW_LOW + s]); h.byElbow = elbow - h.elbow0;
  }
  if (both > 0.001f) {                                                                    // his hands hold each other: they stay together, where both can reach
    const vec3 apart = rotate(nlerp(turn[0] * conj(R[B_L_HAND].q), turn[1] * conj(R[B_R_HAND].q), 0.5f), R[B_L_HAND].p - R[B_R_HAND].p) * (size * 0.5f); vec3 c = (wrist[0] + wrist[1]) * 0.5f;
    for (int again = 0; again < 3; again++) for (int s = 0; s < 2; s++) { const vec3 d = c + apart * (s ? -1.0f : 1.0f) - X[kArm[s]].p; const float l = length(d); if (l > most[s]) c += d * (most[s] / l - 1); }
    for (int s = 0; s < 2; s++) wrist[s] = lerp(wrist[s], c + apart * (s ? -1.0f : 1.0f), both);
  }
  for (int s = 0; s < 2; s++) {
    Arm& h = arm[s]; const vec3 S = X[kArm[s]].p; h.byWrist = wrist[s] - h.wrist0; h.byTurn = toRotVec(turn[s] * conj(h.turn0));
    h.side = bendSide(S, h.elbow0, h.wrist0, rotate(chest * R[kArm[s]].q, {0, 0, 1}), bends[s], S, wrist[s], rotate(X[B_NECK].q, {-1, -0.3f, s ? -0.7f : 0.7f}));
  }
}

// A hand whose place is too near to its own shoulder: the arm does not fold that far, so the hand slides away over the other man's skin. steady: where its place has been for a while, so that the hand does not run round the shoulder.
void PairFit::Man::slide(const Man& o, int s, vec3 steady) {
  Arm& h = arm[s]; const float least = folds(s); const vec3 W = h.wrist0 + h.byWrist, d = W - X[kArm[s]].p; const float l = length(d), on = k[PALM + s] * (1 - k[CLASP]) * falls(0.8f, 1, l / least); if (on < 0.001f) return;
  const quat t = normalize(fromRotVec(h.byTurn) * h.turn0); const vec3 palm = rotate(t, {real->at[kMiddle[s]].x * 0.75f, real->palm, 0}), in = rotate(t, {0, 1, 0}), along = steady - in * dot(steady, in), habit = rotate(X[B_NECK].q, {-1, 0, s ? -0.6f : 0.6f});
  const vec3 way = normalize(along + normalize(habit - in * dot(habit, in)) * maxf(0.08f - length(along), 0)); const float q = dot(d, way); vec3 to = W + way * (sqrtf(q * q + least * least - l * l) - q);
  to += in * clampf(find(*o.real, *o.real, o.X, to + palm, ALL).gap - minf(h.palm.gap, 0.02f), -0.10f, 0.10f); h.byWrist += (to - W) * on;
}

void PairFit::Man::armAt(int s, float swing, vec3& E3, vec3& W3) const {
  const Build& b = *real; const int A = kArm[s]; const Arm& h = arm[s]; const vec3 S = X[A].p, E = h.elbow0 + h.byElbow; vec3 W = h.wrist0 + h.byWrist + clear[s].end; const float l1 = length(b.at[A + 1]), l2 = length(b.at[A + 2]), least = folds(s);
  const float set = maxf(k[ELBOW + s], k[ELBOW_LOW + s]) * smoothstepf(0.4f, 0.8f, length(E - S) / l1), lead = set * (1 - maxf(k[PALM + s], k[CLASP]));      // (a place much too near to its shoulder is no place for an elbow)
  float low = h.low; const float rest = h.rest; const quat hand = fromRotVec(h.byTurn) * h.turn0; for (const vec3& t : tip[s]) low = maxf(low, tipLow[s] - rotate(hand, t).y); W.y = maxf(W.y, low);
  if (const vec3 d = W - S; length2(d) < least * least) { W = S + d * (least / maxf(length(d), 1e-4f)); if (const float drop = S.y - low; W.y < low && drop < least) W = vec3{S.x, low, S.z} + normalize(flat(d) + flat(rotate(X[B_NECK].q, {0, 0.05f, s ? -0.1f : 0.1f}))) * sqrtf(least * least - drop * drop); }      // too near to its shoulder: it goes out along the ground, not into it
  const vec3 u = dir(S, W), own = (E - S) - u * dot(E - S, u); vec3 Wa = W;                    // the elbow keeps the swing it has in the clip, unless it has a place of its own
  const vec3 way = lerp(normalize(h.side - u * dot(h.side, u)), normalize(own), set * smoothstepf(0.02f, 0.10f, length(own))); vec3 Ea = joint(S, Wa, rotate(fromRotVec(u * (swing * (1 - lead))), way), l1, l2, least);
  Ea = upTo(S, Wa, Ea, rest);
  E3 = S + turnTo(dir(S, Ea), dir(S, E), lead) * l1; if (E3.y < rest) E3 = S + level(vec3{E3.x, rest, E3.z} - S, l1, lead, h.side);
  W3 = E3 + dir(E3, lerp(Wa, W, lead)) * l2; if (W3.y < low) W3 = E3 + level(vec3{W3.x, low, W3.z} - E3, l2, 1, h.side);
}

void PairFit::Man::armsGo(const float* bends) {
  for (int s = 0; s < 2; s++) {
    const int A = kArm[s]; const Arm& h = arm[s]; vec3 E3, W3; armAt(s, clear[s].swing, E3, W3); quat up, lo; turned(R[A].p, R[A + 1].p, R[A + 2].p, rotate(R[A].q, {0, 0, 1}), bends[s], X[A].p, E3, W3, up, lo);
    X[A].q = up * R[A].q; X[A + 1] = {lo * R[A + 1].q, E3}; X[A + 2] = {normalize(fromRotVec(h.byTurn) * h.turn0), W3};
  }
}

// ---------------------------------------------------------------- limbs do not go through bodies
// How badly a limb from a over b to c is in the way: how much deeper it is in a body than in the clip (arms in his own trunk and in the other man, legs in the other man), or in the ground.
float PairFit::Man::blocked(const Man& o, int limb, vec3 a, vec3 b, vec3 c) const {
  const bool legs = limb > 1; const int s = limb & 1, U = legs ? kThigh[s] : kArm[s], part = legs ? kUpperLeg[s] : kUpper[s]; float bad = 0; vec3 way; const vec3 is[3] = {a, b, c}, was[3] = {R[U].p, R[U + 1].p, R[U + 2].p};
  for (int i = 0; i < 6; i++) {
    const int low = i / 3; const float share = low ? 0.35f + 0.325f * float(i - 3) : 0.45f + 0.275f * float(i); const vec3 p = lerp(is[low], is[low + 1], share), p0 = lerp(was[low], was[low + 1], share); const float r = real->radius(part + low, share, 1, 0) * 0.8f, r0 = ref->radius(part + low, share, 1, 0) * 0.8f;
    for (int own = legs ? 1 : 0; own < 2; own++) { const Man& m = own ? o : *this; if (!own && i < 1) continue; const u32 parts = own ? TRUNK | THIGHS : u32(TRUNK & ~(1u << NECK)); const float deep = inside(*m.real, m.X, p, r, parts, way); if (deep > 0.008f) { const float more = deep - inside(*m.ref, m.R, p0, r0, parts, way) - 0.008f; if (more > 0) bad += more * more; } }
    const float under = minf(p0.y, r) - p.y; if (under > 0) bad += under * under;
  }
  return bad;
}

// A hand or foot that is not on anything goes round the bodies as a whole.
void PairFit::Man::makeWay(const Man& o) {
  for (int l = 0; l < 4; l++) {
    const bool legs = l > 1; const int s = l & 1, E = (legs ? kThigh[s] : kArm[s]) + 2; const float fixed = legs ? maxf(leg[s].planted, k[FOOT + s]) : maxf(maxf(k[PALM + s], k[CLASP]), k[PALM_LOW + s]), far = legs ? 0 : ref->at[kMiddle[s]].x * 0.6f, far2 = legs ? 0 : real->at[kMiddle[s]].x * 0.6f; if (fixed > 0.99f) continue;
    for (int own = legs ? 1 : 0; own < 2; own++) { const Man& m = own ? o : *this; const u32 parts = own ? TRUNK | THIGHS : u32(TRUNK); vec3 way, was; const float more = inside(*m.real, m.X, X[E] * vec3{far2, 0, 0}, 0.05f, parts, way) - inside(*m.ref, m.R, R[E] * vec3{far, 0, 0}, 0.05f, parts, was) - 0.008f; if (more > 0) clear[l].end += way * (minf(more, 0.10f) * (1 - fixed)); }
  }
}

namespace {
// Elbows and knees swing round what is in their way: over the whole clip, the way through with the least swinging. set: where they have to begin and to end, so that this clip fits on to one that is known already.
void swings(PairFit::Man* m, const PairFit::Man* o, int n, bool loop, int limb, const float* const* set) {
  constexpr int WAYS = 11, MID = WAYS / 2; constexpr float STEP = 0.22f; const int s = limb & 1, U = limb > 1 ? kThigh[s] : kArm[s]; auto bad = [&](int f, float swing) { vec3 b, c; if (limb > 1) m[f].legAt(s, swing, b, c); else m[f].armAt(s, swing, b, c); return maxf(m[f].blocked(o[f], limb, m[f].X[U].p, b, c) - 0.0001f, 0); }; const auto fixed = [&](int e) { return int(floorf(*set[e] / STEP + 0.5f)) + MID; };
  std::vector<float> base(static_cast<size_t>(n)), way(static_cast<size_t>(n)); float worst = 0; for (int f = 0; f < n; f++) worst = maxf(worst, base[size_t(f)] = bad(f, 0)); for (int e = 0; e < 2; e++) if (set[e]) worst = maxf(worst, fabsf(*set[e])); if (worst <= 0) return;
  std::vector<float> best(size_t(n * WAYS)); std::vector<int> from(size_t(n * WAYS)); int first = MID, now = MID;
  for (int f = 0; f < n; f++) {
    float cost[WAYS]; int& least = f == n - 1 && loop ? first : now; least = f == n - 1 && loop ? first : MID; const float* must = f == 0 ? set[0] : f == n - 1 ? set[1] : nullptr; for (int j = 0; j < WAYS; j++) { const float a = float(j - MID) * STEP; cost[j] = (j == MID ? base[size_t(f)] : bad(f, a)) * 500 + a * a * 0.12f; if (cost[j] < cost[least] && !(f == n - 1 && loop)) least = j; } if (must) least = fixed(f ? 1 : 0); if (f == 0) first = least;
    for (int j = 0; j < WAYS; j++) {
      float low = f ? 1e9f : 0; int at = j; if (f) for (int i = j ? j - 1 : 0; i <= j + 1 && i < WAYS; i++) { const float c = best[size_t((f - 1) * WAYS + i)] + (i == j ? 0 : 0.5f); if (c < low) { low = c; at = i; } }
      best[size_t(f * WAYS + j)] = low + cost[j] + ((f == 0 || f == n - 1) && j != least ? 1e6f : 0); from[size_t(f * WAYS + j)] = at; } }
  int j = 0; for (int i = 1; i < WAYS; i++) if (best[size_t((n - 1) * WAYS + i)] < best[size_t((n - 1) * WAYS + j)]) j = i; for (int f = n - 1; f >= 0; f--) { way[size_t(f)] = float(j - MID) * STEP; j = from[size_t(f * WAYS + j)]; }
  for (int again = 0; again < 4; again++) { const std::vector<float> was = way; auto get = [&](int f) { return was[size_t(loop ? (f + n - 1) % (n - 1) : f < 0 ? 0 : f >= n ? n - 1 : f)]; }; for (int f = 1; f < n - 1; f++) way[size_t(f)] = get(f) * 0.5f + (get(f - 1) + get(f + 1)) * 0.25f; }
  for (int f = 0; f < n; f++) m[f].clear[limb].swing = way[size_t(f)];
}
}

// ---------------------------------------------------------------- these two bodies
void PairFit::create(const Actor& a, const Actor& b) { ready_ = false; if (a.ok() && b.ok()) create(*a.mesh, a.scale, *b.mesh, b.scale); }

void PairFit::create(const Mesh& a, float sa, const Mesh& b, float sb) {
  same_ = ready_ = true; learnt_.clear(); const Mesh* m[2] = {&a, &b}; const float s[2] = {sa, sb};
  for (int i = 0; i < 2; i++) {
    Build& B = build_[i]; const Build& ref = i ? truck() : boone(); B.measure(*m[i], s[i]); float off = 0;
    for (int k = 0; k < NUM_BODY_BONES; k++) off = maxf(off, length(B.at[k] - ref.at[k])); for (int p = 0; p < Build::PARTS; p++) for (int k = 0; k < Build::ALONG; k++) for (int d = 0; d < Build::AROUND; d++) off = maxf(off, fabsf(B.girth[p][k][d] - ref.girth[p][k][d]));
    if (off < 0.002f) { memcpy(B.at, ref.at, sizeof B.at); memcpy(B.girth, ref.girth, sizeof B.girth); } else same_ = false;
    legs_[i] = (length(B.at[B_L_CALF]) + length(B.at[B_L_FOOT])) / (length(ref.at[B_L_CALF]) + length(ref.at[B_L_FOOT]));
  }
}

void PairFit::learn(const Clip& top, const Clip& other) { if (!same_) known(top, other); }

// Whatever of an arm or a leg is still in the ground after all the smoothing comes out of it: wrist or ankle straight up, elbow or knee along its circle. Hand and foot keep their angle.
void PairFit::raise(Man* m, std::vector<Change>& at, bool loop) {
  const int n = int(at.size()); Calm calm{n, loop, {}}; std::vector<vec3> by(size_t(n * 8));
  for (int f = 0; f < n; f++) {
    Man& a = m[f]; for (int b = 0; b < BONES; b++) a.q[b] = normalize(a.in.q[b] * at[size_t(f)].turn[b]); chain(*a.real, a.q, a.R[0].p + at[size_t(f)].hip, a.X); a.heights();
    for (int k = 0; k < 4; k++) {
      const bool leg = k > 1; const int s = k & 1, J = leg ? kThigh[s] : kArm[s]; const vec3 S = a.X[J].p, E = a.X[J + 1].p, W = a.X[J + 2].p; const float rest = leg ? a.leg[s].rest : a.arm[s].rest; float low = leg ? a.leg[s].low : a.arm[s].low; if (!leg) for (const vec3& t : a.tip[s]) low = maxf(low, a.tipLow[s] - rotate(a.X[J + 2].q, t).y);
      if (E.y >= rest && W.y >= low) continue; const float l1 = length(E - S), l2 = length(W - E); vec3 W2 = {W.x, maxf(W.y, low), W.z}; const vec3 u = dir(S, W2), side = (E - S) - u * dot(E - S, u); const vec3 as = joint(S, W2, side, l1, l2, 0.05f), over = upTo(S, W2, as, rest), out = S + level(vec3{as.x, maxf(as.y, rest), as.z} - S, l1, 1, side); vec3 E2 = S + turnTo(dir(S, over), dir(S, out), smoothstepf(0.3f, 0.8f, length(toRotVec(fromTo(dir(S, as), dir(S, over)))))) * l1; if (E2.y < rest) E2 = S + level(vec3{E2.x, rest, E2.z} - S, l1, 1, side);
      vec3 W3 = E2 + dir(E2, W2) * l2; if (W3.y < low) W3 = E2 + level(vec3{W3.x, low, W3.z} - E2, l2, 1, side); by[size_t(f * 8 + k * 2)] = toRotVec(fromTo(dir(S, E), dir(S, E2))); by[size_t(f * 8 + k * 2 + 1)] = toRotVec(fromTo(dir(E, W), dir(E2, W3)));
    }
  }
  for (int k = 0; k < 4; k++) {
    const int J = k > 1 ? kThigh[k & 1] : kArm[k]; for (int e = 0; e < 2; e++) calm([&](int f) -> vec3& { return by[size_t(f * 8 + k * 2 + e)]; });
    for (int f = 0; f < n; f++) {
      const vec3 v = by[size_t(f * 8 + k * 2)], w = by[size_t(f * 8 + k * 2 + 1)]; if (length2(v) + length2(w) < 1e-6f) continue; const Man& a = m[f]; quat* turn = at[size_t(f)].turn; const quat up = fromRotVec(v) * a.X[J].q, lo = fromRotVec(w) * a.X[J + 1].q;
      turn[J] = normalize(conj(a.in.q[J]) * conj(a.X[kParent[J]].q) * up); turn[J + 1] = normalize(conj(a.in.q[J + 1]) * conj(up) * lo); turn[J + 2] = normalize(conj(a.in.q[J + 2]) * conj(lo) * a.X[J + 2].q); }
  }
}

const PairFit::Learnt& PairFit::known(const Clip& top, const Clip& other) {
  for (auto& l : learnt_) if (l.clip == &top) return l;
  // round: a loop is smoothed right round, but one that goes on from another clip begins and ends exactly in that clip's pose
  const Trail& tr = trail(top, other); const Clip* clip[2] = {&top, &other}; const int n = tr.n, last = n - 1; const bool round = tr.loop && !tr.like[0]; Calm calm{n, round, {}}; std::unique_ptr<Man[]> men[2] = {std::make_unique<Man[]>(size_t(n)), std::make_unique<Man[]>(size_t(n))}; std::vector<Hold> hold(static_cast<size_t>(n)); float knees[2][2] = {}, elbows[2][2] = {};
  for (int f = 0; f < n; f++) {
    for (int i = 0; i < 2; i++) {
      Man& m = men[i][f]; m.take(*clip[i], tr.step * float(f), i ? truck() : boone(), build_[i]); memcpy(m.k, tr.at(f, i), sizeof m.k);
      for (int s = 0; s < 2; s++) for (int leg = 0; leg < 2; leg++) { const int j = leg ? kThigh[s] : kArm[s]; (leg ? knees : elbows)[i][s] += dot(cross(m.R[j + 1].p - m.R[j].p, m.R[j + 2].p - m.R[j + 1].p), rotate(m.R[j].q, {0, 0, 1})); }
    }
    for (int i = 0; i < 2; i++) { men[i][f].look(men[1 - i][f]); men[i][f].stand(); }
    hold[size_t(f)].look(men[0][f], men[1][f]);
  }
  std::vector<vec3> shift(size_t(n * (JOINTS + 1))); auto easy = [&](Man* m) {                  // hips and bends change slowly
    for (int f = 0; f < n; f++) { vec3* v = &shift[size_t(f * (JOINTS + 1))]; v[JOINTS] = m[f].X[0].p - m[f].R[0].p; for (int j = 0; j < JOINTS; j++) v[j] = m[f].bent(j); }
    for (int j = 0; j <= JOINTS; j++) calm([&](int f) -> vec3& { return shift[size_t(f * (JOINTS + 1) + j)]; }); for (int f = 0; f < n; f++) { const vec3* v = &shift[size_t(f * (JOINTS + 1))]; m[f].bend(m[f].R[0].p + v[JOINTS], v); } };
  for (int round = 0; round < 7; round++) { for (int f = 0; f < n; f++) trunks(men[0][f], men[1][f], hold[size_t(f)]); if (round > 0) for (auto& m : men) easy(m.get()); }
  for (int i = 0; i < 2; i++) {                                                               // while nobody holds him and he touches nothing, he flies as in the clip: all that is different goes over evenly from where he left to where he lands
    Man* m = men[i].get(); auto free = [&](int f) { return tr.free[size_t(f * 2 + i)] != 0; }; if (tr.loop) continue;
    for (int f = 0; f < n; f++) if (free(f)) { const int a = f; while (f < last && free(f + 1)) f++; if (a == 0 || f == last || f - a < 2) continue; const Man &from = m[a - 1], &to = m[f + 1]; const vec3 h0 = from.X[0].p - from.R[0].p, h1 = to.X[0].p - to.R[0].p; vec3 b0[JOINTS], b1[JOINTS], by[JOINTS]; for (int j = 0; j < JOINTS; j++) { b0[j] = from.bent(j); b1[j] = to.bent(j); }
      for (int g = a; g <= f; g++) { const float u = float(g - a + 1) / float(f - a + 2); for (int j = 0; j < JOINTS; j++) by[j] = lerp(b0[j], b1[j], u); m[g].bend(m[g].R[0].p + lerp(h0, h1, u), by); } }
  }
  for (int i = 0; i < 2; i++) {                                                               // a body that falls hits the ground when it gets there, not later: whatever would still be under it lifts him, a little before and after as well
    Man* m = men[i].get(); easy(m); std::vector<float> under(static_cast<size_t>(n)), wide(static_cast<size_t>(n)); auto wrap = [&](int f) { return size_t(round ? (f + last) % last : f < 0 ? 0 : f > last ? last : f); };
    for (int f = 0; f < n; f++) { float low = -0.01f; for (const Build::Corner& c : m[f].real->corner) low = minf(low, (m[f].X[c.bone] * c.at).y); under[size_t(f)] = -0.01f - low; } for (int f = 0; f < n; f++) { float v = 0; for (int e = -2; e <= 2; e++) v = maxf(v, under[wrap(f + e)]); wide[size_t(f)] = v; }
    for (int f = 0; f < n; f++) { float v = 0; for (int e = -2; e <= 2; e++) v += wide[wrap(f + e)] * (e ? abs(e) == 1 ? 0.25f : 0.0625f : 0.375f); v = lerpf(under[size_t(f)], v, round ? 1 : smooth01(minf(float(f), float(last - f)) / 5)); if (v < 0.001f) continue; vec3 bent[JOINTS]; for (int j = 0; j < JOINTS; j++) bent[j] = m[f].bent(j); m[f].bend(m[f].X[0].p + vec3{0, v, 0}, bent); }
  }
  for (int i = 0; i < 2; i++) { for (int s = 0; s < 2; s++) { knees[i][s] = signf(knees[i][s]); elbows[i][s] = signf(elbows[i][s]); } }
  for (int i = 0; i < 2; i++) {
    Man* m = men[i].get(); std::vector<vec3> hip(static_cast<size_t>(n)); for (int f = 0; f < n; f++) hip[size_t(f)] = m[f].X[0].p - m[f].R[0].p;
    for (int s = 0; s < 2; s++) {                                                          // a foot that stands still in the clip stands still here: moved by as much for as long as it is down, and all of the change happens while it is in the air
      struct Stand { int a, b; vec3 from, to; }; std::vector<Stand> stands; std::vector<vec3> by(static_cast<size_t>(n)); auto at = [&](int f) { return m[f < 0 ? 0 : f > last ? last : f].R[kThigh[s] + 2].p; };
      for (int f = 0; f < n; f++) { const vec3 own = flat(hip[size_t(f)]) + flat(at(f) - m[f].R[0].p) * (legs_[i] - 1); by[size_t(f)] = lerp(own, flat(where(m[f].leg[s].beside, men[1 - i][f].X) - at(f)), m[f].k[BESIDE + s]); m[f].leg[s].planted = m[f].k[FOOT_LOW + s]; }
      auto still = [&](int f) { const xform& F = m[f].R[kThigh[s] + 2]; return F.p.y + under(*m[f].ref, F, m[f].R[kThigh[s] + 3].q, s) < 0.03f && minf(length(flat(at(f + 1) - at(f))), length(flat(at(f) - at(f - 1)))) < 0.15f * tr.step; };
      for (int f = 0; f < n; f++) if (still(f)) { const int a = f; while (f < last && still(f + 1)) f++; if (!stands.empty() && a - stands.back().b < 5 && length(flat(at(a) - at(stands.back().b))) < 0.03f) stands.back().b = f; else if (f - a > 1) stands.push_back({a, f, {}, {}}); }      // (a foot that only twitches stands on)
      for (Stand& l : stands) { vec3 v; for (int g = l.a; g <= l.b; g++) v += by[size_t(g)]; v = v * (1 / float(l.b - l.a + 1)); l.from = l.a == 0 ? by[0] : l.b == last ? by[size_t(last)] : v; l.to = l.b == last ? by[size_t(last)] : l.from; }
      for (size_t k = 0; k <= stands.size(); k++) {
        const Stand* l = k > 0 ? &stands[k - 1] : nullptr; const Stand* r = k < stands.size() ? &stands[k] : nullptr; const int a = l ? l->b + 1 : 0, b = r ? r->a - 1 : last; float FAR = 6; if (a <= b && !(l && r)) FAR = clampf(length(l ? by[size_t(minf(float(a + 6), float(b)))] - l->to : by[size_t(maxf(float(b - 6), float(a)))] - (r ? r->from : vec3{})) / 0.05f, 6, 16);
        for (int f = a; f <= b; f++) { vec3& v = by[size_t(f)]; const float u = l ? float(f - l->b) : 99, w = r ? float(r->a - f) : 99; if (l && r) v = lerp(l->to, r->from, smooth01(u / (u + w))); else if (l) v = lerp(l->to, v, smooth01(u / FAR)); else if (r) v = lerp(r->from, v, smooth01(w / FAR)); m[f].leg[s].planted = maxf(m[f].leg[s].planted, 1 - smooth01(minf(u, w) / FAR)); }
        if (r) for (int f = r->a; f <= r->b; f++) { by[size_t(f)] = lerp(r->from, r->to, float(f - r->a) / float(r->b - r->a)); m[f].leg[s].planted = 1; }
      }
      for (int f = 0; f < n; f++) m[f].leg[s].stand = by[size_t(f)];
    }
    std::vector<vec3> down(static_cast<size_t>(n));                                       // and his hips are low enough for both feet to get there
    for (int f = 0; f < n; f++) for (int s = 0; s < 2; s++) { const Man& a = m[f]; const int T = kThigh[s]; const vec3 F = a.R[T + 2].p + a.leg[s].stand + vec3{0, under(*a.ref, a.R[T + 2], a.R[T + 3].q, s) - under(*a.real, a.R[T + 2], a.R[T + 3].q, s), 0}, d = a.X[T].p - F;
      const float l = (length(a.real->at[T + 1]) + length(a.real->at[T + 2])) * 0.997f, across = length2(flat(d)); if (across < l * l) down[size_t(f)].y = minf(down[size_t(f)].y, (sqrtf(l * l - across) - d.y) * a.leg[s].planted); }
    calm([&](int f) -> vec3& { return down[size_t(f)]; }); for (int f = 0; f < n; f++) if (down[size_t(f)].y < 0) { vec3 bent[JOINTS]; for (int j = 0; j < JOINTS; j++) bent[j] = m[f].bent(j); m[f].bend(m[f].X[0].p + down[size_t(f)], bent); }
  }
  for (int i = 0; i < 2; i++) { for (int f = 0; f < n; f++) men[i][f].legWish(men[1 - i][f], knees[i]); for (int s = 0; s < 2; s++) { calm([&](int f) -> vec3& { return men[i][f].leg[s].byKnee; }); calm([&](int f) -> vec3& { return men[i][f].leg[s].byFoot; }); for (int again = 0; again < 2; again++) calm([&](int f) -> vec3& { return men[i][f].leg[s].side; }); } }
  std::vector<vec3> steady(static_cast<size_t>(n)); auto go = [&] {
    for (auto& m : men) for (int f = 0; f < n; f++) m[f].heights(); for (int i = 0; i < 2; i++) for (int f = 0; f < n; f++) men[i][f].legsGo(knees[i]);
    for (int i : {1, 0}) {
      Man* m = men[i].get(); for (int f = 0; f < n; f++) m[f].armWish(men[1 - i][f], elbows[i]);
      for (int s = 0; s < 2; s++) {
        bool near = false; for (int f = 0; f < n; f++) { const auto& h = m[f].arm[s]; steady[size_t(f)] = h.wrist0 + h.byWrist - m[f].X[kArm[s]].p; near |= m[f].k[PALM + s] > 0.001f && length(steady[size_t(f)]) < m[f].folds(s); }
        if (near) { for (int again = 0; again < 40; again++) calm([&](int f) -> vec3& { return steady[size_t(f)]; }); for (int f = 0; f < n; f++) m[f].slide(men[1 - i][f], s, steady[size_t(f)]); }
        for (int f = 0; f < n; f++) steady[size_t(f)] = m[f].arm[s].byWrist; calm([&](int f) -> vec3& { return m[f].arm[s].byWrist; });
        for (int f = 0; f < n; f++) m[f].arm[s].byWrist = lerp(m[f].arm[s].byWrist, steady[size_t(f)], 0.7f * m[f].k[PALM + s]);      // (a hand that holds something goes with it, however fast)
        calm([&](int f) -> vec3& { return m[f].arm[s].byElbow; }); calm([&](int f) -> vec3& { return m[f].arm[s].byTurn; }); for (int again = 0; again < 2; again++) calm([&](int f) -> vec3& { return m[f].arm[s].side; }); }
      for (int f = 0; f < n; f++) m[f].armsGo(elbows[i]);
    }
  };
  go();
  for (int i = 0; i < 2; i++) { Man *m = men[i].get(), *o = men[1 - i].get(); for (int f = 0; f < n; f++) m[f].makeWay(o[f]); for (int l = 0; l < 4; l++) { for (int again = 0; again < 8; again++) calm([&](int f) -> vec3& { return m[f].clear[l].end; }); } }
  go(); const Learnt* before[2]; for (int e = 0; e < 2; e++) { before[e] = nullptr; for (auto& l : learnt_) if (l.clip == tr.like[e]) before[e] = &l; }
  for (int i = 0; i < 2; i++) for (int l = 0; l < 4; l++) { const float* set[2]; for (int e = 0; e < 2; e++) set[e] = before[e] ? &before[e]->swing[tr.its[e]][i][l] : nullptr; swings(men[i].get(), men[1 - i].get(), n, tr.loop, l, set); }
  go();
  Learnt l{&top, n, {}, {}}; for (int e = 0; e < 2; e++) for (int i = 0; i < 2; i++) for (int k = 0; k < 4; k++) l.swing[e][i][k] = men[i][e ? last : 0].clear[k].swing;
  for (int i = 0; i < 2; i++) { l.at[i].resize(size_t(n)); for (int f = 0; f < n; f++) { const Man& m = men[i][f]; Change& c = l.at[i][size_t(f)]; c.hip = m.X[0].p - m.R[0].p; for (int b = 0; b < BONES; b++) c.turn[b] = normalize(conj(m.in.q[b]) * (b ? conj(m.X[kParent[b]].q) * m.X[b].q : m.X[0].q)); } }
  // Whatever still flips, flips in several pictures and not in one; limbs that move calmly stay exactly where they are.
  struct Limb { int from, to; }; std::vector<quat> turn(static_cast<size_t>(n)); std::vector<float> hasty(static_cast<size_t>(n)), wide(static_cast<size_t>(n)); auto wrap = [&](int f) { return round ? (f + last) % last : f < 0 ? 0 : f > last ? last : f; };
  for (auto& at : l.at) for (const Limb limb : {Limb{B_L_ARM, B_L_HAND}, Limb{B_R_ARM, B_R_HAND}, Limb{B_L_THIGH, B_L_TOE}, Limb{B_R_THIGH, B_R_TOE}}) {
    for (int f = 0; f < n; f++) { float v = 0; for (int b = limb.from; b < limb.to; b++) v = maxf(v, 1 - fabsf(dot(at[size_t(f)].turn[b], at[size_t(wrap(f + 1))].turn[b]))); hasty[size_t(f)] = smoothstepf(0.10f, 0.25f, 2 * sqrtf(2 * v)); }
    for (int f = 0; f < n; f++) { float v = 0; for (int e = -4; e <= 3; e++) v = maxf(v, hasty[size_t(wrap(f + e))] * falls(2, 5, fabsf(float(e) + 0.5f))); wide[size_t(f)] = v; }
    for (int b = limb.from; b <= limb.to; b++) { for (int f = 0; f < n; f++) turn[size_t(f)] = at[size_t(f)].turn[b]; for (int again = 0; again < 3; again++) calmTurns(turn, round); for (int f = 0; f < n; f++) { quat& q = at[size_t(f)].turn[b]; q = nlerp(q, turn[size_t(f)], wide[size_t(f)]); } }
  }
  for (int i = 0; i < 2; i++) for (int again = 0; again < 3; again++) raise(men[i].get(), l.at[i], round);      // (each time softly, so it takes a few)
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
