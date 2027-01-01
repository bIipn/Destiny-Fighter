// Private test: what a body cannot do, found while the real game plays. One line for every stretch of time in which it happens.
#include <algorithm>
#include <map>
struct HoldWatch {

  vec3 plainP[2][7], plainV[2][7], keepP[2][7], keepV[2][7];
  static vec3 armOff(const Duel& d, int w, const char* n) { const int h = n[0] == 'R'; return strstr(n, "elbow") ? d.s_[w].arm[h].elbow : d.s_[w].arm[h].wrist; }
  std::string why(const Duel& d, int w, int j, int key, const char* n, float dt) { const vec3 pl = d.a[w].plain[key].p, a = (pl - plainP[w][j]) * (1 / dt) - plainV[w][j], kp = armOff(d, w, n), b = (kp - keepP[w][j]) * (1 / dt) - keepV[w][j]; char t[64]; snprintf(t, sizeof t, " [clip %.1f skin %.1f]", double(length(a)), double(length(b))); return t; }
  struct P { vec3 rest[4], n[4]; float w[4]; int b[4], k; int part; };      // part: 0 trunk and head, 1 left arm, 2 right arm, 3 left leg, 4 right leg
  std::vector<P> pts[2]; std::vector<vec3> at[2], out[2], sole[2][2]; std::vector<int> soles[2][2]; const Mesh* of[2] = {};
  struct Run { float from = -1, worst = 0, last = 0; std::string state; vec3 where; }; std::map<std::string, Run> runs; struct Line { float from, to, worst; std::string what, state; }; std::vector<Line> lines;
  std::map<std::string, float> spent; vec3 old[2][15], vel[2][15], heel[2][2][2]; std::vector<std::vector<vec3>> hist[2]; bool first = true; int tick = 0; float slid[2][2] = {}, slidFrom[2][2] = {}; std::string slidIn[2][2];
  static int partOf(int b) { if ((b >= B_L_ARM && b <= B_L_HAND) || (b >= B_L_FINGER0 && b < B_R_FINGER0)) return 1; if ((b >= B_R_ARM && b <= B_R_HAND) || (b >= B_R_FINGER0 && b < B_R_FINGER0 + 15)) return 2; if (b == B_L_THIGH || b == B_L_CALF || b == B_L_FOOT || b == B_L_FOOT + 1) return 3; if (b == B_R_THIGH || b == B_R_CALF || b == B_R_FOOT || b == B_R_FOOT + 1) return 4; return 0; }
  void create(int w, const Actor& a) {
    pts[w].clear(); of[w] = a.mesh; const Mesh& m = *a.mesh; std::vector<u8> use(m.verts.size(), 1);
    for (auto& s : m.subs) { const std::string& n = s.material; bool skip = false; for (const char* x : {"hair", "beard", "eye", "teeth", "lash", "brow", "tongue", "cap", "hat"}) if (n.find(x) != std::string::npos) skip = true; if (skip) for (u32 i = 0; i < s.count; i++) use[m.indices[s.first + i]] = 0; }
    std::map<u64, int> cell; const float size = 0.022f;
    for (size_t i = 0; i < m.verts.size(); i++) { if (!use[i]) continue; const Vertex& v = m.verts[i]; int k = 0; for (int j = 1; j < 4; j++) if (v.weights[j] > v.weights[k]) k = j; const int part = partOf(v.joints[k]); u64 key = (u64(part) << 60) | (u64(u32(int(floorf(v.pos[0] / size)) + 512)) << 40) | (u64(u32(int(floorf(v.pos[1] / size)) + 512)) << 20) | u64(u32(int(floorf(v.pos[2] / size)) + 512)); if (!cell.emplace(key, int(i)).second) continue;
      P p; p.part = part; float t = 0; for (int j = 0; j < 4; j++) t += v.weights[j]; for (int j = 0; j < 4; j++) { p.b[j] = v.joints[j]; p.w[j] = v.weights[j] / maxf(t, 1); const xform& ib = m.invBind[size_t(p.b[j])]; p.rest[j] = (ib * vec3{v.pos[0], v.pos[1], v.pos[2]}) * a.scale; p.n[j] = rotate(ib.q, vec3{v.normal[0], v.normal[1], v.normal[2]}); } pts[w].push_back(p); }
    at[w].resize(pts[w].size()); out[w].resize(pts[w].size());
    for (int l = 0; l < 2; l++) { soles[w][l].clear(); sole[w][l].clear(); const int F = l ? B_R_FOOT : B_L_FOOT; for (size_t i = 0; i < pts[w].size(); i++) { const P& p = pts[w][i]; int k = 0; for (int j = 1; j < 4; j++) if (p.w[j] > p.w[k]) k = j; if (p.b[k] == F || p.b[k] == F + 1) soles[w][l].push_back(int(i)); } }
  }
  void skin(int w, const Actor& a) { for (size_t i = 0; i < pts[w].size(); i++) { const P& p = pts[w][i]; vec3 x, n; for (int j = 0; j < 4; j++) if (p.w[j] > 0) { const xform& B = a.bones[size_t(p.b[j])]; x += (B * p.rest[j]) * p.w[j]; n += rotate(B.q, p.n[j]) * p.w[j]; } at[w][i] = x; out[w][i] = normalize(n); } }
  // signed distance from p to somebody's skin, only the parts in the mask
  float dist(int w, vec3 p, int mask, bool sign, int* hit = nullptr) const { float best = 1e9f; size_t k = 0; for (size_t i = 0; i < at[w].size(); i++) if (mask >> pts[w][i].part & 1) { const float d = length2(at[w][i] - p); if (d < best) { best = d; k = i; } } if (best > 1e8f) return 9; if (hit) *hit = int(k); const float s = dot(p - at[w][k], out[w][k]); best = sqrtf(best); return sign && s < 0 ? -best : best; }
  void note(const std::string& what, bool on, float worst, float t, const std::string& st, float least) {
    Run& r = runs[what]; if (on) { if (r.from < 0) { r.from = t; r.worst = worst; r.state = st; } else if (fabsf(worst) > fabsf(r.worst)) r.worst = worst; r.last = t; if (r.state.find(st) == std::string::npos) r.state += ">" + st; }
    else if (r.from >= 0 && t - r.last > 0.07f) { if (r.last - r.from >= least) lines.push_back({r.from, r.last, r.worst, what, r.state}); r.from = -1; }
  }
  void look(const Duel& d, const fight::Bout& B, float t, float dt) {
    static const int KEY[15] = {B_HEAD, B_SPINE2, B_PELVIS, B_L_FORE, B_R_FORE, B_L_HAND, B_R_HAND, B_L_CALF, B_R_CALF, B_L_FOOT, B_R_FOOT, B_L_FOOT + 1, B_R_FOOT + 1, B_SPINE, B_NECK}; static const char* NAME[15] = {"head", "chest", "hips", "L elbow", "R elbow", "L hand", "R hand", "L knee", "R knee", "L foot", "R foot", "L toe", "R toe", "belly", "neck"};
    const bool tied = fight::together(B.f[0].state) || fight::together(B.f[1].state); const std::string st = std::string(fight::stateName(B.f[0].state)) + (B.f[0].dir < 0 ? "_l" : B.f[0].dir > 0 ? "_r" : ""); if (!tied) { first = true; for (int w = 0; w < 2; w++) hist[w].clear(); for (auto& r : runs) note(r.first, false, 0, t + 1, st, r.first.find("slides") != std::string::npos ? 0 : 0.2f); return; }
    for (int w = 0; w < 2; w++) if (of[w] != d.a[w].mesh) create(w, d.a[w]);
    spent[fight::stateName(B.f[0].state)] += dt; const char* who[2] = {"top", "other"}; tick++;
    for (int w = 0; w < 2; w++) { const int me = w == B.top ? 0 : 1; const Actor& A = d.a[w]; const std::string W = std::string(who[me]) + " ";
      // jumps
      std::vector<vec3> now; for (int j = 0; j < 15; j++) { const vec3 p = A.bone(KEY[j]), v = first ? vec3{} : (p - old[w][j]) * (1 / dt); if (!first) { const float dv = length(v - vel[w][j]); const bool hand = j >= 3 && j <= 6; if (dv > (hand ? 9.0f : 6.0f) && tick > 2) lines.push_back({t, t, dv, W + NAME[j] + " jumps (m/s)", st + " " + std::to_string(B.f[w].frame) + (j >= 3 && j <= 6 ? why(d, w, j, KEY[j], NAME[j], dt) : std::string())}); } vel[w][j] = v; old[w][j] = p; now.push_back(p); }
      for (int j = 3; j <= 6; j++) { const vec3 pl = A.plain[KEY[j]].p, kp = armOff(d, w, NAME[j]); plainV[w][j] = first ? vec3{} : (pl - plainP[w][j]) * (1 / dt); plainP[w][j] = pl; keepV[w][j] = first ? vec3{} : (kp - keepP[w][j]) * (1 / dt); keepP[w][j] = kp; }
      // statue: nothing has gone further than 1.5 cm in half a second
      hist[w].push_back(now); if (hist[w].size() > 30) hist[w].erase(hist[w].begin()); if (hist[w].size() == 30) { float most = 0; for (int j = 0; j < 15; j++) { vec3 lo = now[size_t(j)], hi = lo; for (auto& h : hist[w]) { const vec3 p = h[size_t(j)]; lo = {minf(lo.x, p.x), minf(lo.y, p.y), minf(lo.z, p.z)}; hi = {maxf(hi.x, p.x), maxf(hi.y, p.y), maxf(hi.z, p.z)}; } most = maxf(most, length(hi - lo)); } note(W + "stands still (cm in 0.5 s)", most < 0.02f, 100 - most * 100, t, st, 0.0f); } }
    if (tick % 2 == 0) { for (int w = 0; w < 2; w++) skin(w, d.a[w]);
      for (int w = 0; w < 2; w++) { const int o = 1 - w, me = w == B.top ? 0 : 1; const Actor& A = d.a[w]; const std::string W = std::string(who[me]) + " ";
        for (int h = 0; h < 2; h++) { const int S = h ? B_R_ARM : B_L_ARM, E = h ? B_R_FORE : B_L_FORE, H = h ? B_R_HAND : B_L_HAND, F = h ? B_R_FINGER0 : B_L_FINGER0; const std::string side = h ? "R " : "L "; const vec3 s = A.bone(S), e = A.bone(E), x = A.bone(H), mid = A.bone(F + 6);
          // a hand that touches nothing
          float gap = 9; const int own = 1 | (h ? 2 : 4) | 8 | 16; for (const vec3& p : {lerp(x, mid, 0.5f), mid, A.bone(F + 7), A.bone(F + 8), A.bone(F + 2), A.bone(F + 13)}) gap = minf(gap, minf(minf(dist(o, p, 31, true), dist(w, p, own, true)), p.y)); gap -= 0.015f * A.scale; const float sp = length(vel[w][h ? 6 : 5]);
          note(W + side + "hand holds air (cm)", gap > 0.05f && sp < 1.2f, gap * 100, t, st, 0.35f);
          // an arm in a body: how deep its middle line is
          float deep = 0, selfDeep = 0; for (int k = 0; k < 8; k++) { const vec3 p = k < 3 ? lerp(s, e, 0.55f + 0.2f * float(k)) : lerp(e, x, float(k - 2) / 5); const float a1 = -dist(o, p, 1 | 8 | 16, true); deep = maxf(deep, a1); if (k > 1) selfDeep = maxf(selfDeep, -dist(w, p, 1 | 8 | 16, true)); }
          note(W + side + "arm in him (cm)", deep > 0.005f, deep * 100, t, st, 0.10f); note(W + side + "arm in himself (cm)", selfDeep > 0.005f, selfDeep * 100, t, st, 0.10f); }
        for (int l = 0; l < 2; l++) { const int T = l ? B_R_THIGH : B_L_THIGH, C = l ? B_R_CALF : B_L_CALF, F = l ? B_R_FOOT : B_L_FOOT; const std::string side = l ? "R " : "L "; const vec3 k = A.bone(T), c = A.bone(C), f = A.bone(F), toe = A.bone(F + 1); float deep = 0; for (int q = 0; q < 8; q++) { const vec3 p = q < 3 ? lerp(k, c, 0.5f + 0.25f * float(q)) : q < 7 ? lerp(c, f, float(q - 2) / 4) : toe; deep = maxf(deep, -dist(o, p, 1 | 8 | 16, true)); } note(W + side + "leg in him (cm)", deep > 0.01f, deep * 100, t, st, 0.10f); }
        const vec3 hd = A.headCenter(); note(W + "head in him (cm)", dist(o, hd, 1 | 8 | 16, true) < 0.045f, (0.045f - dist(o, hd, 1 | 8 | 16, true)) * 100, t, st, 0.10f);
        // the lowest skin: under the ground?
        float low = 0; for (const vec3& p : at[w]) low = minf(low, p.y); note(W + "in the ground (cm)", low < -0.035f, low * 100, t, st, 0.10f); }
    }
    // feet that slide while they stand: heel and ball of the foot
    for (int w = 0; w < 2; w++) for (int l = 0; l < 2; l++) { const Actor& A = d.a[w]; std::vector<vec3> now; for (int i : soles[w][l]) { const P& p = pts[w][size_t(i)]; vec3 x; for (int j = 0; j < 4; j++) if (p.w[j] > 0) x += (A.bones[size_t(p.b[j])] * p.rest[j]) * p.w[j]; now.push_back(x); }
      float v = 0; int n = 0; if (!first && sole[w][l].size() == now.size()) for (size_t i = 0; i < now.size(); i++) if (now[i].y < 0.012f && sole[w][l][i].y < 0.012f) { v += length(flat(now[i] - sole[w][l][i])) / dt; n++; } v = n > 2 ? v / float(n) : 0; sole[w][l] = now;
      if (v > 0.15f && v < 9) { if (slid[w][l] <= 0) { slidFrom[w][l] = t; slidIn[w][l] = st; } slid[w][l] += v * dt; } else { if (slid[w][l] > 0.03f) lines.push_back({slidFrom[w][l], t, slid[w][l] * 100, std::string(w == B.top ? "top " : "other ") + (l ? "R foot slides (cm)" : "L foot slides (cm)"), slidIn[w][l] + (slidIn[w][l] == st ? "" : ">" + st)}); slid[w][l] = 0; } }
    { static const char* tr = getenv("DF_TRACE"); float t0, t1; if (tr && sscanf(tr, "%f,%f", &t0, &t1) == 2 && t >= t0 && t <= t1) { printf("T %7.2f %-14s", double(t), st.c_str()); for (int w : {B.top, 1 - B.top}) for (int l = 0; l < 2; l++) { const Actor& A = d.a[w]; const int F = l ? B_R_FOOT : B_L_FOOT; const vec3 b = A.bone(F + 1); float lo = 9; for (const vec3& x : sole[w][l]) lo = minf(lo, x.y); printf(" | %s%s %6.1f %6.1f an %4.1f ball %4.1f sole %4.1f %s%.2f pl%.2f", w == B.top ? "t" : "o", l ? "R" : "L", double(b.x * 100), double(b.z * 100), double(A.bone(F).y * 100), double(b.y * 100), double(lo * 100), A.foot_[l].stepping ? "S" : "-", double(A.foot_[l].s), double(A.plantK_)); } printf("\n"); } }
    first = false;
  }
  void report() { std::sort(lines.begin(), lines.end(), [](const Line& a, const Line& b) { return a.from < b.from; }); printf("HOLDS "); for (auto& s : spent) printf(" %s %.1f s", s.first.c_str(), double(s.second)); printf("\n"); for (auto& l : lines) printf("@ %7.2f %5.2f s  %-34s %7.1f  %s\n", double(l.from), double(l.to - l.from), l.what.c_str(), double(l.worst), l.state.c_str()); }
};
