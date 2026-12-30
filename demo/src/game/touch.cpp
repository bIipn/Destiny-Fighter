#include "game/touch.h"
#include <unordered_map>

namespace game {
namespace {
const int kArm[2][4] = {{B_L_ARM, B_L_FORE, B_L_HAND, B_L_FINGER0 + 6}, {B_R_ARM, B_R_FORE, B_R_HAND, B_R_FINGER0 + 6}};      // shoulder, elbow, wrist, middle knuckle
bool trunk(int b) { return b >= B_PELVIS && b <= B_HEAD ? true : b == B_L_CLAV || b == B_R_CLAV || b >= B_FACE0; }
bool thigh(int b) { return b == B_L_THIGH || b == B_R_THIGH; }
float fromLine(vec3 p, vec3 a, vec3 b) { vec3 d = b - a; float t = sat(dot(p - a, d) / maxf(length2(d), 1e-8f)); return length(p - a - d * t); }
}

vec3 armPoint(const Actor& a, int side, int k) {
  const int* b = kArm[side]; vec3 s = a.bone(b[0]), e = a.bone(b[1]), w = a.bone(b[2]), m = a.bone(b[3]);
  switch (k) { case 0: return lerp(s, e, 0.45f); case 1: return lerp(s, e, 0.75f); case 2: return e; case 3: return lerp(e, w, 0.33f); case 4: return lerp(e, w, 0.68f); case 5: return w; default: return lerp(w, m, 0.75f); }
}

void Skin::create(const Actor& a) {
  points.clear(); if (!a.ok()) return;
  const Mesh& m = *a.mesh; std::vector<u8> use(m.verts.size(), 1);
  for (auto& s : m.subs) { const std::string& n = s.material; bool skip = false; for (const char* w : {"hair", "beard", "eye", "teeth", "lash", "brow", "tongue", "cap", "hat"}) if (n.find(w) != std::string::npos) skip = true; if (skip) for (u32 i = 0; i < s.count; i++) use[m.indices[s.first + i]] = 0; }
  struct Cell { int v = -1; float best = -1e9f; }; const float size = 0.062f; std::vector<int> pick;
  for (int part = 0; part < 2; part++) {                                    // trunk and head first, then thighs; one point for every patch of skin, the outermost one
    std::unordered_map<u64, Cell> cells;
    for (size_t i = 0; i < m.verts.size(); i++) {
      if (!use[i]) continue; const Vertex& v = m.verts[i]; int k = 0; for (int j = 1; j < 4; j++) if (v.weights[j] > v.weights[k]) k = j; int b = v.joints[k]; if (part ? !thigh(b) : !trunk(b)) continue;
      vec3 p{v.pos[0], v.pos[1], v.pos[2]}; const xform rest = inverse(m.invBind[size_t(b >= B_FACE0 ? int(B_HEAD) : b)]); float off = length(p - rest.p);
      u64 key = (u64(u32(int(floorf(p.x / size)) + 512)) << 40) | (u64(u32(int(floorf(p.y / size)) + 512)) << 20) | u64(u32(int(floorf(p.z / size)) + 512)); Cell& c = cells[key]; if (off > c.best) { c.best = off; c.v = int(i); }
    }
    for (auto& c : cells) pick.push_back(c.second.v); if (!part) torso = int(pick.size());
  }
  for (int i : pick) {
    const Vertex& v = m.verts[size_t(i)]; int a0 = 0, a1 = -1; for (int j = 1; j < 4; j++) if (v.weights[j] > v.weights[a0]) a0 = j; for (int j = 0; j < 4; j++) if (j != a0 && (a1 < 0 || v.weights[j] > v.weights[a1])) a1 = j;
    Point p; vec3 at0{v.pos[0], v.pos[1], v.pos[2]}, n{v.normal[0], v.normal[1], v.normal[2]}; int js[2] = {a0, a1}; float total = float(v.weights[a0] + v.weights[a1]);
    for (int k = 0; k < 2; k++) { int b = v.joints[js[k]]; p.bone[k] = b; p.w[k] = float(v.weights[js[k]]) / maxf(total, 1); const xform& ib = m.invBind[size_t(b)]; p.rest[k] = (ib * at0) * a.scale; p.normal[k] = rotate(ib.q, n); }
    points.push_back(p);
  }
  at.resize(points.size()); out.resize(points.size());
  // How thick is an arm? Half of the skin around each place lies further out than this.
  vec3 J[4]; for (int k = 0; k < 4; k++) J[k] = inverse(m.invBind[size_t(kArm[0][k])]).p; const float place[7] = {0.45f, 0.75f, 1.0f, 1.33f, 1.68f, 2.0f, 2.75f}; std::vector<float> near[7];
  for (size_t i = 0; i < m.verts.size(); i++) { if (!use[i]) continue; const Vertex& v = m.verts[i]; int k = 0; for (int j = 1; j < 4; j++) if (v.weights[j] > v.weights[k]) k = j; int b = v.joints[k]; bool hand = b == B_L_HAND || (b >= B_L_FINGER0 && b < B_R_FINGER0); if (b != B_L_ARM && b != B_L_FORE && !hand) continue;
    vec3 p{v.pos[0], v.pos[1], v.pos[2]}; for (int q = 0; q < 7; q++) { int s = minf(floorf(place[q] - 1e-4f), 2) < 0 ? 0 : int(floorf(place[q] - 1e-4f)); if (s > 2) s = 2; vec3 c = lerp(J[s], J[s + 1], place[q] - float(s)), d = normalize(J[s + 1] - J[s]); if (fabsf(dot(p - c, d)) < 0.02f && length(p - c) < 0.14f) near[q].push_back(fromLine(p, J[s], J[s + 1])); } }
  for (int q = 0; q < 7; q++) { auto& n = near[q]; if (n.empty()) { arm[q] = 0.045f; continue; } for (size_t i = 0; i < n.size(); i++) for (size_t j = i + 1; j < n.size() && i <= n.size() / 2; j++) if (n[j] < n[i]) { float t = n[i]; n[i] = n[j]; n[j] = t; } arm[q] = n[n.size() / 2] * a.scale; }
}

void Skin::update(const Actor& a) {
  if (a.bones.empty()) return;
  for (size_t i = 0; i < points.size(); i++) { const Point& p = points[i]; const xform &A = a.bones[size_t(p.bone[0])], &B = a.bones[size_t(p.bone[1])]; at[i] = (A * p.rest[0]) * p.w[0] + (B * p.rest[1]) * p.w[1]; out[i] = normalize(rotate(A.q, p.normal[0]) * p.w[0] + rotate(B.q, p.normal[1]) * p.w[1]); }
}

float Skin::outside(vec3 p, vec3* away, bool trunkOnly) const {
  int n = trunkOnly ? torso : int(at.size()), k[3] = {-1, -1, -1}; float d[3] = {1e9f, 1e9f, 1e9f};
  for (int i = 0; i < n; i++) { float l = length2(at[size_t(i)] - p); if (l >= d[2]) continue; if (l < d[0]) { d[2] = d[1]; k[2] = k[1]; d[1] = d[0]; k[1] = k[0]; d[0] = l; k[0] = i; } else if (l < d[1]) { d[2] = d[1]; k[2] = k[1]; d[1] = l; k[1] = i; } else { d[2] = l; k[2] = i; } }
  if (k[0] < 0) return 1;
  float s = 0, w = 0; vec3 o; for (int j = 0; j < 3; j++) if (k[j] >= 0) { size_t i = size_t(k[j]); float c = 1 / (d[j] + 4e-4f); s += dot(p - at[i], out[i]) * c; o += out[i] * c; w += c; }
  if (away) *away = normalize(o); return s / w;
}
}
