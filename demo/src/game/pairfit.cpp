#include "game/pairfit.h"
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
}

void PairFit::create(const Actor& a, const Actor& b) { if (a.ok() && b.ok()) create(*a.mesh, a.scale, *b.mesh, b.scale); }

void PairFit::create(const Mesh& a, float sa, const Mesh& b, float sb) {
  same_ = true; const Mesh* m[2] = {&a, &b}; const float s[2] = {sa, sb}; const Build* ref[2] = {&boone(), &truck()};
  for (int i = 0; i < 2; i++) {
    Man& M = man_[i]; M.ref = ref[i]; M.real.measure(*m[i], s[i]);
    float off = 0; for (int k = 0; k < NUM_BODY_BONES; k++) off = maxf(off, length(M.real.at[k] - M.ref->at[k])); for (int p = 0; p < Build::PARTS; p++) for (int k = 0; k < Build::ALONG; k++) for (int d = 0; d < Build::AROUND; d++) off = maxf(off, fabsf(M.real.girth[p][k][d] - M.ref->girth[p][k][d]));
    if (off < 0.002f) M.real = *M.ref; else same_ = false;
    M.legs = (length(M.real.at[B_L_CALF]) + length(M.real.at[B_L_FOOT])) / (length(M.ref->at[B_L_CALF]) + length(M.ref->at[B_L_FOOT]));
  }
  ready_ = true;
}

// ---------------------------------------------------------------- one moment
namespace {
void chain(const Build& b, const quat* q, vec3 hip, xform* X) { X[0] = {q[0], hip}; for (int i = 1; i < B_L_FINGER0; i++) X[i] = {X[kParent[i]].q * q[i], X[kParent[i]] * b.at[i]}; }
template <class S> vec3 where(const S& s, const xform* X) { vec3 p; for (int i = 0; i < s.n; i++) p += (X[s.bone[i]] * s.at[i]) * s.w[i]; return p; }
template <class S> void find(S& s, const Build& ref, const Build& real, const xform* R, vec3 p, u32 parts, float own = 0, float own2 = 0) {
  Near best[4]; int n = 0; s.gap = 9;
  for (int k = 0; k < Build::PARTS; k++) if (parts >> k & 1) { const Near c = onPart(ref, real, R, p, k, own, own2); s.gap = minf(s.gap, c.gap); if (n == 4 && c.w <= best[3].w) continue; int i = n < 4 ? n++ : 3; while (i > 0 && best[i - 1].w < c.w) { best[i] = best[i - 1]; i--; } best[i] = c; }
  const float low = n > 3 ? best[3].w : 0; float sum = 0; s.n = n < 3 ? n : 3; for (int i = 0; i < s.n; i++) sum += best[i].w - low + 1e-6f;
  for (int i = 0; i < s.n; i++) { s.bone[i] = best[i].bone; s.at[i] = best[i].at; s.w[i] = (best[i].w - low + 1e-6f) / sum; }
}
// Two bones from a that have to end in c; the joint between them goes to the side where `pole` is.
vec3 joint(vec3 a, vec3& c, vec3 pole, float l1, float l2) {
  const vec3 d = c - a; const float L = maxf(length(d), 1e-4f), D = clampf(L, fabsf(l1 - l2) + 0.02f, (l1 + l2) * 0.998f); const vec3 u = d * (1 / L); c = a + u * D;
  const float x = (l1 * l1 - l2 * l2 + D * D) / (2 * D); vec3 side = pole - a; side = side - u * dot(side, u); return a + u * x + normalize(side) * sqrtf(maxf(l1 * l1 - x * x, 0));
}
quat frame(vec3 x, vec3 z) { z = normalize(z - x * dot(x, z)); return fromMat3({{x, cross(z, x), z}}); }
// A limb goes from a, b, c to a2, b2, c2: how its two bones turn, without twisting the hinge between them.
void turned(vec3 a, vec3 b, vec3 c, vec3 hinge, vec3 a2, vec3 b2, vec3 c2, quat& upper, quat& lower) {
  const vec3 x1 = dir(a, b), y1 = dir(b, c), x2 = dir(a2, b2), y2 = dir(b2, c2), was = cross(x1, y1), is = cross(x2, y2), h2 = rotate(fromTo(x1, x2), hinge); const float k1 = smoothstepf(0.08f, 0.35f, length(was)), k2 = smoothstepf(0.08f, 0.35f, length(is));
  const vec3 z1 = normalize(lerp(hinge, normalize(was) * signf(dot(was, hinge)), k1)), z2 = normalize(lerp(h2, normalize(is) * signf(dot(is, h2)), k2));
  upper = frame(x2, z2) * conj(frame(x1, z1)); lower = frame(y2, z2) * conj(frame(y1, z1));
}
// Places on the skin of the trunk, neck and head that may rest on the other man or on the ground: part, how far along it, and which way (y front, z his left).
struct Site { int part; float share, y, z; };
const Site kSite[] = {{PELVIS, 0.35f, 1, 0}, {PELVIS, 0.35f, -0.8f, 0.6f}, {PELVIS, 0.35f, -0.8f, -0.6f}, {PELVIS, 0.5f, 0, 1}, {PELVIS, 0.5f, 0, -1}, {PELVIS, 0.02f, 0.6f, 0.8f}, {PELVIS, 0.02f, 0.6f, -0.8f},
  {WAIST, 0.4f, 1, 0}, {WAIST, 0.4f, 0.7f, 0.7f}, {WAIST, 0.4f, 0.7f, -0.7f}, {WAIST, 0.4f, -1, 0}, {WAIST, 0.4f, 0, 1}, {WAIST, 0.4f, 0, -1}, {RIBS, 0.5f, 1, 0}, {RIBS, 0.5f, 0, 1}, {RIBS, 0.5f, 0, -1}, {RIBS, 0.5f, -1, 0},
  {CHEST, 0.5f, 0.8f, 0.6f}, {CHEST, 0.5f, 0.8f, -0.6f}, {CHEST, 0.6f, -0.8f, 0.6f}, {CHEST, 0.6f, -0.8f, -0.6f}, {CHEST, 0.4f, 0, 1}, {CHEST, 0.4f, 0, -1}, {NECK, 0.5f, 1, 0}, {NECK, 0.5f, -1, 0}, {NECK, 0.5f, 0, 1}, {NECK, 0.5f, 0, -1},
  {HEAD, 0.45f, 1, 0}, {HEAD, 0.45f, -1, 0}, {HEAD, 0.45f, 0, 1}, {HEAD, 0.45f, 0, -1}, {HEAD, 1, 0, 0}, {L_UPPER, 0.05f, 0, 0}, {R_UPPER, 0.05f, 0, 0}};
constexpr int SITES = int(sizeof kSite / sizeof *kSite);
vec3 skinAt(const Build& b, const Site& s) { const float r = s.part >= L_UPPER || (s.y == 0 && s.z == 0) ? 0 : b.radius(s.part, s.share, s.y, s.z); return {lerpf(b.from[s.part], b.to[s.part], s.share), s.y * r, s.z * r}; }

// The back bends in five places: the hips, two in the back, the neck and the head. How many of them move this bone?
int level(int b) { return b == B_SPINE1 ? 2 : b == B_SPINE2 ? 3 : b == B_HEAD ? 5 : b == B_NECK || (b >= B_L_CLAV && b <= B_R_HAND) ? 4 : 1; }
const int kHinge[5] = {B_ROOT, B_SPINE1, B_SPINE2, B_NECK, B_HEAD};
constexpr int N = 36;                                           // for each of the two: hips along x, y, z, then five joints about x, y, z

// Many small wishes, each of them "this should move that far that way", settled together with the least bending.
struct Wishes {
  float h[N][N] = {}, g[N] = {}, row[N] = {}; u32 used = 0;
  void moves(int man, int bone, const xform* X, vec3 p, vec3 n, float w) {
    const int at = man * 18, l = level(bone); auto put = [&](int block, vec3 v) { float* r = row + at + block * 3; r[0] += v.x * w; r[1] += v.y * w; r[2] += v.z * w; used |= 1u << (man * 6 + block); };
    put(0, n); for (int i = 0; i < l; i++) put(i + 1, cross(p - X[kHinge[i]].p, n)); }
  void wish(float error, float weight) {                         // the row just described should change by -error
    int on[12], n = 0; for (int b = 0; b < 12; b++) if (used >> b & 1) on[n++] = b * 3;
    for (int a = 0; a < n; a++) for (int i = on[a]; i < on[a] + 3; i++) { const float r = row[i] * weight; g[i] -= r * error; for (int c = 0; c <= a; c++) for (int j = on[c]; j < on[c] + 3; j++) h[i][j] += r * row[j]; }
    for (int a = 0; a < n; a++) row[on[a]] = row[on[a] + 1] = row[on[a] + 2] = 0; used = 0; }
  void settle(float* x) {
    for (int i = 0; i < N; i++) { for (int j = 0; j <= i; j++) { float s = h[i][j]; for (int k = 0; k < j; k++) s -= h[i][k] * h[j][k]; h[i][j] = i == j ? sqrtf(maxf(s, 1e-9f)) : s / h[j][j]; } }
    for (int i = 0; i < N; i++) { float s = g[i]; for (int k = 0; k < i; k++) s -= h[i][k] * x[k]; x[i] = s / h[i][i]; }
    for (int i = N - 1; i >= 0; i--) { float s = x[i]; for (int k = i + 1; k < N; k++) s -= h[k][i] * x[k]; x[i] = s / h[i][i]; } }
};
const vec3 kAxis[3] = {{1, 0, 0}, {0, 1, 0}, {0, 0, 1}};
}

// What does each hand, elbow, knee and foot have to do with the other man?
void PairFit::look(Man& m, const Man& o) {
  for (int s = 0; s < 2; s++) {
    const int A = s ? B_R_ARM : B_L_ARM, T = s ? B_R_THIGH : B_L_THIGH, up = s ? R_UPPER : L_UPPER, th = s ? R_THIGH : L_THIGH; Hand& h = m.hand[s]; Leg& l = m.leg[s]; const Build &a = *m.ref, &b = m.real;
    const vec3 mid = a.at[(s ? B_R_FINGER0 : B_L_FINGER0) + 6]; const xform& W = m.R[A + 2]; const vec3 palm = W * vec3{mid.x * 0.75f, a.palm, 0};
    find(h.palm, *o.ref, o.real, o.R, palm, ALL); find(h.along, *o.ref, o.real, o.R, palm + rotate(W.q, {0.04f, 0, 0}), ALL); find(h.across, *o.ref, o.real, o.R, palm + rotate(W.q, {0, 0, 0.04f}), ALL); h.palmK = falls(0.03f, 0.14f, h.palm.gap);
    find(h.elbow, *o.ref, o.real, o.R, m.R[A + 1].p, ALL, a.radius(up, 1, 1, 0), b.radius(up, 1, 1, 0)); h.elbowK = falls(0.02f, 0.12f, h.elbow.gap);
    find(l.knee, *o.ref, o.real, o.R, m.R[T + 1].p, ALL & ~ARMS, a.radius(th, 1, 1, 0), b.radius(th, 1, 1, 0)); l.kneeK = falls(0.02f, 0.14f, l.knee.gap);
    find(l.foot, *o.ref, o.real, o.R, m.R[T + 2].p, ALL & ~ARMS, 0.05f, 0.05f); l.footK = falls(0.02f, 0.12f, l.foot.gap);
  }
}

namespace {
float under(const Build& b, const xform& foot, const quat& toe, int s) { float low = 0; const xform t{toe, rotate(foot.q, b.at[s ? B_R_TOE : B_L_TOE])}; low = minf(minf(rotate(foot.q, b.sole[s][0]).y, rotate(foot.q, b.sole[s][1]).y), (t * b.sole[s][2]).y); return low; }     // the lowest point of a boot, seen from the ankle
}

// How high his hips are, if whatever is nearest to the ground stays as near to it.
void PairFit::stand(Man& m) {
  const Build &a = *m.ref, &b = m.real; float sum = 0, all = 0; auto rests = [&](float clear, float hips) { const float c = maxf(clear, 0) + 0.05f, w = 1 / (c * c * c); sum += hips * w; all += w; };
  for (int s = 0; s < 2; s++) {
    const int T = s ? B_R_THIGH : B_L_THIGH, th = s ? R_THIGH : L_THIGH; const vec3 H = m.R[T].p, K = m.R[T + 1].p, F = m.R[T + 2].p; const float up = m.X[0].p.y - m.X[T].p.y, k = (H - K).y * length(b.at[T + 1]) / length(a.at[T + 1]), f = (K - F).y * length(b.at[T + 2]) / length(a.at[T + 2]);
    const float low = under(a, m.R[T + 2], m.R[T + 3].q, s), low2 = under(b, m.R[T + 2], m.R[T + 3].q, s), thick = a.radius(th, 1, 1, 0), thick2 = b.radius(th, 1, 1, 0); rests(F.y + low, F.y + low - low2 + f + k + up); rests(K.y - thick, K.y - thick + thick2 + k + up);
  }
  for (const Site& t : kSite) if (t.y < 0 || t.part >= L_UPPER) { const vec3 p = m.R[kBone[t.part]] * skinAt(a, t), q = m.X[kBone[t.part]] * skinAt(b, t); const float r = t.part >= L_UPPER ? a.radius(t.part, 0, 1, 0) : 0, r2 = t.part >= L_UPPER ? b.radius(t.part, 0, 1, 0) : 0; rests(p.y - r, p.y - r + r2 + m.X[0].p.y - q.y); }
  m.height = sum / all; m.lying = falls(0.30f, 0.60f, m.R[0].p.y / length(a.at[0]));
}

// Hips, back, neck and head of both men, together.
void PairFit::trunk() {
  struct Touch { Spot on; vec3 at, at2, out; float k, y, r, r2, floorK; } touch[2][SITES];
  for (int w = 0; w < 2; w++) for (int i = 0; i < SITES; i++) {
    const Man &m = man_[w], &o = man_[1 - w]; const Site& s = kSite[i]; Touch& t = touch[w][i]; t.at = skinAt(*m.ref, s); t.at2 = skinAt(m.real, s); t.r = s.part >= L_UPPER ? m.ref->radius(s.part, 0, 1, 0) : 0; t.r2 = s.part >= L_UPPER ? m.real.radius(s.part, 0, 1, 0) : 0;
    const vec3 p = m.R[kBone[s.part]] * t.at; find(t.on, *o.ref, o.real, o.R, p, TRUNK | THIGHS, t.r, t.r2); t.k = falls(0.02f, 0.22f, t.on.gap); t.y = p.y - t.r; t.floorK = falls(0.01f, 0.10f, t.y);
  }
  for (int round = 0; round < 4; round++) {
    Wishes all; float x[N];
    for (int w = 0; w < 2; w++) {
      Man &m = man_[w], &o = man_[1 - w];
      for (int i = 0; i < SITES; i++) {
        const Touch& t = touch[w][i]; const int b = kBone[kSite[i].part]; const vec3 p = m.X[b] * t.at2;
        if (t.k > 0.004f) { const vec3 e = p - where(t.on, o.X); for (int c = 0; c < 3; c++) { all.moves(w, b, m.X, p, kAxis[c], 1); for (int j = 0; j < t.on.n; j++) if (t.on.w[j] > 0.01f) all.moves(1 - w, t.on.bone[j], o.X, p, kAxis[c], -t.on.w[j]); all.wish(e[c], t.k); } }
        const float y = p.y - t.r2, e = y - t.y; if (t.floorK > 0.004f) { all.moves(w, b, m.X, p, kAxis[1], 1); all.wish(e, t.floorK * 2); } const float in = y - minf(t.y, 0.005f); if (in < 0) { all.moves(w, b, m.X, p, kAxis[1], 1); all.wish(in, 2); }
      }
      for (int s = 0; s < 2; s++) if (m.hand[s].palmK > 0.01f) {                       // an arm that is too short pulls the two of them together
        const int A = s ? B_R_ARM : B_L_ARM; const vec3 S = m.X[A].p, P = where(m.hand[s].palm, o.X); const float reach = (length(m.real.at[A + 1]) + length(m.real.at[A + 2])) * 0.96f + m.real.at[(s ? B_R_FINGER0 : B_L_FINGER0) + 6].x * 0.6f, d = length(P - S);
        if (d > reach) { const vec3 u = (S - P) * (1 / d); all.moves(w, A, m.X, S, u, 1); for (int j = 0; j < m.hand[s].palm.n; j++) all.moves(1 - w, m.hand[s].palm.bone[j], o.X, P, u, -m.hand[s].palm.w[j]); all.wish(d - reach, m.hand[s].palmK); } }
      const vec3 off = m.X[0].p - m.R[0].p; const float stay = 0.25f + 3 * m.lying; all.moves(w, B_ROOT, m.X, m.X[0].p, kAxis[0], 1); all.wish(off.x, stay); all.moves(w, B_ROOT, m.X, m.X[0].p, kAxis[2], 1); all.wish(off.z, stay); all.moves(w, B_ROOT, m.X, m.X[0].p, kAxis[1], 1); all.wish(m.X[0].p.y - m.height, 0.6f);
      for (int j = 0; j < 5; j++) {                                                      // and nobody bends more than he has to
        const int b = kHinge[j]; const quat over = j ? m.X[kParent[b]].q : quat{}; const vec3 bent = rotate(over, toRotVec(m.q[b] * conj(m.in.q[b]))); const float stiff = j == 0 ? 0.05f : j < 3 ? 0.04f : 0.02f; const int at = w * 18 + 3 + j * 3; for (int c = 0; c < 3; c++) { all.h[at + c][at + c] += stiff; all.g[at + c] -= stiff * bent[c]; } }
    }
    all.settle(x);
    for (int w = 0; w < 2; w++) {
      Man& m = man_[w]; const float* d = x + w * 18; vec3 hip = m.X[0].p + vec3{d[0], d[1], d[2]}; quat q[5];
      for (int j = 0; j < 5; j++) { vec3 r{d[3 + j * 3], d[4 + j * 3], d[5 + j * 3]}; const float a = length(r); if (a > 0.6f) r *= 0.6f / a; const quat over = j ? m.X[kParent[kHinge[j]]].q : quat{}; q[j] = normalize(conj(over) * fromRotVec(r) * over * m.q[kHinge[j]]); }
      for (int j = 0; j < 5; j++) m.q[kHinge[j]] = q[j];
      chain(m.real, m.q, hip, m.X);
    }
  }
}

void PairFit::legs(Man& m, const Man& o) {
  const Build &a = *m.ref, &b = m.real; const vec3 off = m.X[0].p - m.R[0].p; const float wide = lerpf(m.legs, 1, 1 - m.lying);
  for (int s = 0; s < 2; s++) {
    const int T = s ? B_R_THIGH : B_L_THIGH, th = s ? R_THIGH : L_THIGH; const Leg& l = m.leg[s]; const vec3 H = m.R[T].p, K = m.R[T + 1].p, F = m.R[T + 2].p, H2 = m.X[T].p; const float l1 = length(b.at[T + 1]), l2 = length(b.at[T + 2]), k1 = l1 / length(a.at[T + 1]), k2 = l2 / length(a.at[T + 2]);
    const vec3 K0 = H2 + (K - H) * k1, F0 = K0 + (F - K) * k2; const float low = under(a, m.R[T + 2], m.R[T + 3].q, s), low2 = under(b, m.R[T + 2], m.R[T + 3].q, s), thick = a.radius(th, 1, 1, 0), thick2 = b.radius(th, 1, 1, 0);
    const float foot = falls(0.02f, 0.14f, F.y + low), knee = falls(0.02f, 0.12f, K.y - thick);
    vec3 G{m.R[0].p.x + off.x + (F.x - m.R[0].p.x) * wide, F.y + low - low2, m.R[0].p.z + off.z + (F.z - m.R[0].p.z) * wide}; vec3 F2 = lerp(F0, G, foot), K2 = K0;
    if (l.footK > 0.001f) { const vec3 p = where(l.foot, o.X); F2 = {lerpf(F2.x, p.x, l.footK), lerpf(F2.y, p.y, l.footK * (1 - foot)), lerpf(F2.z, p.z, l.footK)}; }
    if (l.kneeK > 0.001f) K2 = lerp(K2, where(l.knee, o.X), l.kneeK);
    K2.y = lerpf(K2.y, K.y - thick + thick2, knee);
    // Led by the foot, or by the knee when that is what he kneels on.
    vec3 Fa = F2; const vec3 Ka = joint(H2, Fa, K2, l1, l2); vec3 d = K2 - H2; const float lead = maxf(knee, l.kneeK * (1 - foot) * 0.8f);
    if (knee > 0.001f) { const float drop = clampf(K2.y - H2.y, -l1 * 0.999f, l1 * 0.999f), go = sqrtf(maxf(l1 * l1 - drop * drop, 0)); const vec3 f = normalize(flat(d)); d = lerp(normalize(d) * l1, f * go + vec3{0, drop, 0}, knee); }
    const vec3 Kb = H2 + normalize(d) * l1; const vec3 K3 = H2 + dir(H2, lerp(Ka, Kb, lead)) * l1;
    vec3 e = lerp(Fa, F2, lead) - K3; if (foot > 0.001f) { const float drop = clampf(e.y, -l2 * 0.999f, l2 * 0.999f), go = sqrtf(maxf(l2 * l2 - drop * drop, 0)); const vec3 f = normalize(flat(e)); e = lerp(normalize(e) * l2, f * go + vec3{0, drop, 0}, foot * lead); } const vec3 F3 = K3 + normalize(e) * l2;
    quat up, lo; turned(H, K, F, rotate(m.R[T].q, {0, 0, 1}), H2, K3, F3, up, lo); m.X[T].q = up * m.R[T].q; m.X[T + 1] = {lo * m.R[T + 1].q, K3}; m.X[T + 2] = {m.R[T + 2].q, F3}; m.X[T + 3] = {m.R[T + 3].q, F3 + rotate(m.R[T + 2].q, b.at[T + 3])};
  }
}

void PairFit::arms(Man& m, const Man& o) {
  const Build &a = *m.ref, &b = m.real; const quat chest = m.X[B_NECK].q * conj(m.R[B_NECK].q); vec3 hand[2]; quat turn[2]; const float size = b.at[B_L_FINGER0 + 6].x / a.at[B_L_FINGER0 + 6].x;
  for (int s = 0; s < 2; s++) {
    const int A = s ? B_R_ARM : B_L_ARM; const Hand& h = m.hand[s]; const vec3 S = m.R[A].p, E = m.R[A + 1].p, W = m.R[A + 2].p, S2 = m.X[A].p; const float l1 = length(b.at[A + 1]), l2 = length(b.at[A + 2]); const vec3 E0 = S2 + rotate(chest, E - S) * (l1 / length(a.at[A + 1])), W0 = E0 + rotate(chest, W - E) * (l2 / length(a.at[A + 2]));
    turn[s] = chest * m.R[A + 2].q; hand[s] = W0; const float mid = b.at[(s ? B_R_FINGER0 : B_L_FINGER0) + 6].x;
    if (h.palmK > 0.001f) { const vec3 p = where(h.palm, o.X), x = normalize(where(h.along, o.X) - p), z = where(h.across, o.X) - p; const quat t = frame(x, z); const vec3 w = p - rotate(t, {mid * 0.75f, b.palm, 0}); hand[s] = lerp(W0, w, h.palmK); turn[s] = nlerp(turn[s], t, h.palmK); }
    const float clear = W.y, floor = falls(0.06f, 0.20f, clear); hand[s].y = lerpf(hand[s].y, W.y * size, floor);
  }
  const vec3 apart = m.R[B_L_HAND].p - m.R[B_R_HAND].p; const float both = falls(0.10f, 0.20f, length(apart));      // his own hands hold each other
  for (int pass = 0; pass < 3; pass++) {
    if (both > 0.001f) { const vec3 c = (hand[0] + hand[1]) * 0.5f, v = rotate(nlerp(turn[0] * conj(m.R[B_L_HAND].q), turn[1] * conj(m.R[B_R_HAND].q), 0.5f), apart) * (size * 0.5f); hand[0] = lerp(hand[0], c + v, both); hand[1] = lerp(hand[1], c - v, both); }
    vec3 back; for (int s = 0; s < 2; s++) { const int A = s ? B_R_ARM : B_L_ARM; const vec3 d = hand[s] - m.X[A].p; const float l = length(d), most = (length(b.at[A + 1]) + length(b.at[A + 2])) * 0.995f; if (l > most) back += d * (most / l - 1); } if (both > 0.001f) { hand[0] += back * both; hand[1] += back * both; }
  }
  for (int s = 0; s < 2; s++) {
    const int A = s ? B_R_ARM : B_L_ARM, up = s ? R_UPPER : L_UPPER; const Hand& h = m.hand[s]; const vec3 S = m.R[A].p, E = m.R[A + 1].p, W = m.R[A + 2].p, S2 = m.X[A].p; const float l1 = length(b.at[A + 1]), l2 = length(b.at[A + 2]);
    vec3 E2 = S2 + rotate(chest, E - S) * (l1 / length(a.at[A + 1])); if (h.elbowK > 0.001f) E2 = lerp(E2, where(h.elbow, o.X), h.elbowK); const float thick = a.radius(up, 1, 1, 0), floor = falls(0.02f, 0.12f, E.y - thick); E2.y = lerpf(E2.y, E.y - thick + b.radius(up, 1, 1, 0), floor);
    vec3 Wa = hand[s]; const vec3 Ea = joint(S2, Wa, E2, l1, l2), Eb = S2 + dir(S2, E2) * l1; const float lead = maxf(h.elbowK, floor) * (1 - maxf(h.palmK, both)); const vec3 E3 = S2 + dir(S2, lerp(Ea, Eb, lead)) * l1, W3 = E3 + dir(E3, lerp(Wa, hand[s], lead)) * l2;
    quat u, l; turned(S, E, W, rotate(m.R[A].q, {0, 0, 1}), S2, E3, W3, u, l); m.X[A].q = u * m.R[A].q; m.X[A + 1] = {l * m.R[A + 1].q, E3}; m.X[A + 2] = {turn[s], W3};
  }
}

void PairFit::pose(const Clip& top, const Clip& other, float t, Pose& outTop, Pose& outOther) {
  Pose* out[2] = {&outTop, &outOther}; const Clip* clip[2] = {&top, &other};
  for (int i = 0; i < 2; i++) { sampleClip(*clip[i], t, *out[i]); Man& m = man_[i]; const float h = m.ref->at[0].y; out[i]->hip = out[i]->hip * h; if (same_) continue; m.in = *out[i]; memcpy(m.q, m.in.q, sizeof m.q); chain(*m.ref, m.in.q, m.in.hip, m.R); chain(m.real, m.q, m.in.hip, m.X); }
  if (same_) return;
  for (int i = 0; i < 2; i++) { look(man_[i], man_[1 - i]); stand(man_[i]); }
  for (Man& m : man_) { m.X[0].p.y = m.height; chain(m.real, m.q, m.X[0].p, m.X); }
  trunk();
  legs(man_[0], man_[1]); legs(man_[1], man_[0]);
  for (int i = 0; i < 2; i++) { arms(man_[1], man_[0]); arms(man_[0], man_[1]); }
  for (int i = 0; i < 2; i++) { Man& m = man_[i]; out[i]->hip = m.X[0].p; out[i]->q[0] = m.X[0].q; for (int b = 1; b < B_L_FINGER0; b++) out[i]->q[b] = normalize(conj(m.X[kParent[b]].q) * m.X[b].q); }
}
}
