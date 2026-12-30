#include "anim/skin.h"
void skinMesh(const Mesh& m, const xform* W, float scale, const float* mw, std::vector<Vertex>& out) {
  out = m.verts;
  if (mw) for (size_t k = 0; k < m.morphs.size(); k++) if (mw[k] != 0) for (auto& d : m.morphs[k].deltas) for (int i = 0; i < 3; i++) { out[d.vertex].pos[i] += d.dpos[i] * mw[k]; out[d.vertex].normal[i] += d.dnrm[i] * mw[k]; }
  size_t nb = m.parent.size(); std::vector<xform> S(nb); std::vector<mat3> R(nb);
  for (size_t i = 0; i < nb; i++) { S[i] = xform{W[i].q * m.invBind[i].q, W[i].p + rotate(W[i].q, m.invBind[i].p * scale)}; R[i] = toMat3(S[i].q); }
  for (auto& v : out) {
    vec3 p{v.pos[0], v.pos[1], v.pos[2]}, n{v.normal[0], v.normal[1], v.normal[2]}, t{v.tangent[0], v.tangent[1], v.tangent[2]}, P, N, T;
    p = p * scale; for (int k = 0; k < 4; k++) if (v.weights[k]) { float w = v.weights[k] / 255.0f; int j = v.joints[k]; P += (R[j] * p + S[j].p) * w; N += (R[j] * n) * w; T += (R[j] * t) * w; }
    N = normalize(N); T = normalize(T); memcpy(v.pos, &P, 12); memcpy(v.normal, &N, 12); memcpy(v.tangent, &T, 12);
  }
}
void bindPose(const Mesh& m, Pose& o) {
  o = Pose(); size_t n = m.bindLocal.size() < size_t(NUM_BONES) ? m.bindLocal.size() : size_t(NUM_BONES);
  for (size_t i = 0; i < n; i++) o.q[i] = m.bindLocal[i].q;
  if (n) { float h = m.bindLocal[0].p.y > 0.01f ? m.bindLocal[0].p.y : 1.0f; o.hip = m.bindLocal[0].p * (1.0f / h); }
}
