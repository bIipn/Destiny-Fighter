#include "game/strands.h"
#include <cstdio>
#include <cstdlib>
#include <string>

namespace game {
bool Strands::load(const char* path, const Mesh& m) {
  chains_.clear(); fresh_ = true; FILE* f = fopen(path, "rb"); if (!f) return false; char line[512];
  while (fgets(line, sizeof line, f)) {
    std::vector<std::string> w; std::string t; for (const char* p = line;; p++) { if (*p == ' ' || *p == '\t' || *p == '\n' || *p == '\r' || !*p || *p == '#') { if (!t.empty()) w.push_back(t); t.clear(); if (!*p || *p == '#') break; } else t += *p; }
    if (w.size() < 3 || w[0] != "chain") continue; Chain c;
    for (size_t i = 2; i < w.size(); i++) { const size_t q = w[i].find('='); if (q == std::string::npos) { const int b = atoi(w[i].c_str()); if (b > 0 && b < int(m.bindLocal.size())) c.links.push_back({b, {0, 1, 0}, 0.1f, {}, {}}); continue; } const std::string k = w[i].substr(0, q); const float v = strtof(w[i].c_str() + q + 1, nullptr); if (k == "stiff") c.stiff = v; else if (k == "damp") c.damp = v; else if (k == "heavy") c.heavy = v; else if (k == "reach") c.reach = v; }
    // each link points at the next one; the last goes on the way the one before it did
    for (size_t i = 0; i < c.links.size(); i++) { Link& l = c.links[i]; vec3 o = i + 1 < c.links.size() ? m.bindLocal[size_t(c.links[i + 1].bone)].p : i ? rotate(conj(m.bindLocal[size_t(l.bone)].q), c.links[i - 1].out * c.links[i - 1].len) : m.bindLocal[size_t(l.bone)].p; const float n = length(o); l.len = maxf(n, 0.01f); l.out = n > 1e-5f ? o * (1 / n) : vec3{0, 1, 0}; }
    if (!c.links.empty()) chains_.push_back(std::move(c));
  }
  fclose(f); return any();
}

void Strands::update(std::vector<xform>& bones, const Mesh& m, float scale, float dt) {
  if (chains_.empty()) return; const int steps = dt > 1 / 45.0f ? 2 : 1; const float h = clampf(dt, 1 / 240.0f, 1 / 15.0f) / float(steps);
  for (int n = 0; n < steps; n++) for (Chain& c : chains_) {
    const float pull = 30.0f + 900.0f * c.stiff * c.stiff, drag = lerpf(1.5f, 14.0f, c.damp), most = c.reach * DEG;
    for (size_t i = 0; i < c.links.size(); i++) {
      Link& l = c.links[i]; const int up = m.parent[size_t(l.bone)]; const xform& P = bones[size_t(up)]; const vec3 at = P.p + rotate(P.q, m.bindLocal[size_t(l.bone)].p * scale); const quat rest = P.q * m.bindLocal[size_t(l.bone)].q; const vec3 want = rotate(rest, l.out); const float len = l.len * scale;
      if (fresh_) { l.tip = at + want * len; l.vel = {}; }
      l.vel += ((at + want * len - l.tip) * pull + vec3{0, -9.8f * c.heavy, 0}) * h; l.vel = l.vel * expf(-drag * h); vec3 tip = l.tip + l.vel * h; if (tip.y < 0.03f) { tip.y = 0.03f; l.vel.x *= 0.8f; l.vel.z *= 0.8f; }
      vec3 d = tip - at; const float dl = length(d); d = dl > 1e-5f ? d * (1 / dl) : want; const float ang = acosf(clampf(dot(d, want), -1, 1)); if (ang > most) d = normalize(rotate(scaleRot(fromTo(want, d), most / ang), want));
      tip = at + d * len; l.vel = (tip - l.tip) * (1 / h); if (length(l.vel) > 12) l.vel = l.vel * (12 / length(l.vel)); l.tip = tip; bones[size_t(l.bone)] = {normalize(fromTo(want, d) * rest), at};
    }
  }
  fresh_ = false;
}
}
