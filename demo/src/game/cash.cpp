#include "places.h"
#include "game/cash.h"
#include "game/library.h"

namespace game {
xform place(const Actor& who, int grip) {
  const int hand = grip & 1, f0 = hand ? B_R_FINGER0 : B_L_FINGER0; auto at = [&](int i) { return who.bones[size_t(i)].p; }; vec3 y, z, o;
  if (grip >= LEFT_FINGERS) {
    const vec3 side = normalize(at(f0 + 3) - at(f0 + 12)) * (hand ? 1.0f : -1.0f); y = {}; for (int j : {3, 6, 9}) y += normalize(at(f0 + j + 1) - at(f0 + j)); y = normalize(y); z = normalize(cross(side, y)); o = (at(f0 + 6) + at(f0 + 7)) * 0.5f;
  } else if (grip >= LEFT_TIPS) {
    const vec3 t = at(f0 + 2), i = at(f0 + 5), dt = t - at(f0 + 1), di = i - at(f0 + 4), tip = t + dt * 0.8f, top = i + di * 0.8f; z = normalize(top - tip); y = normalize(dt + di); y = normalize(y - z * dot(y, z)); o = (tip + top) * 0.5f;
  } else {
    const vec3 w = at(hand ? B_R_HAND : B_L_HAND), m = at(f0 + 6), side = normalize(at(f0 + 3) - at(f0 + 12)) * (hand ? 1.0f : -1.0f); y = normalize(m - w); z = normalize(cross(side, y)); o = lerp(w, m, 0.60f) + z * (0.016f * who.scale);
  }
  return {lookRot(z, y), o};
}
gfx::Prop inHand(const Actor& who, int hand, int model, vec3 off, float turn) {
  if (!hand) off.x = -off.x; const xform a = place(who, hand) * xform{axisAngle({0, 0, 1}, turn), off * who.scale}; gfx::Prop p; p.model = model; p.pos = a.p; p.rot = a.q; return p;
}

// What lies on a table has its long side along +X and looks up along +Y; in a hand its long side runs along +Y and it looks to +Z.
static const quat kUp{0.5f, 0.5f, 0.5f, 0.5f};
Hold across(int hand) { const float k = hand ? 1.0f : -1.0f; return {LEFT_FINGERS + hand, {axisAngle({0, 0, 1}, k * 0.5f * PI), {-0.016f * k, 0.002f, 0.028f}}}; }
Hold across(int hand, float up, float turn) { Hold h = across(hand); h.in = h.in * xform{axisAngle({0, 0, 1}, turn) * kUp, {0, 0, up}}; return h; }
Hold along(int hand) { return {LEFT_FINGERS + hand, {axisAngle({0, 1, 0}, PI), {hand ? 0.005f : -0.005f, 0.052f, 0.036f}}}; }
Hold bill(int hand, float out, float turn) { const quat q = axisAngle({1, 0, 0}, 28 * DEG) * axisAngle({0, 0, 1}, turn); return {LEFT_TIPS + hand, {q * kUp, rotate(q, {0, out, 0})}}; }
Hold folded(int hand) { return {LEFT_TIPS + hand, {quat{}, vec3{}}}; }

int Cash::lay(const char* model, xform at, float wind) { Bit b; b.model = arenaModel(model); b.at = at; b.wind = wind; bits_.push_back(b); return int(bits_.size()) - 1; }
int Cash::hand(const char* model, const Actor& who, Hold h) { const int i = lay(model, {}); Bit& b = bits_[size_t(i)]; b.who = &who; b.hold = h; return i; }
void Cash::put(int i, xform at, float s) { if (!ok(i)) return; Bit& b = bits_[size_t(i)]; b.from = now(b); b.who = nullptr; b.at = at; b.t = 0; b.over = s; b.there = true; }
void Cash::give(int i, const Actor& who, Hold h, float s) { if (!ok(i)) return; Bit& b = bits_[size_t(i)]; b.from = now(b); b.who = &who; b.hold = h; b.wind = 0; b.t = 0; b.over = s; b.there = true; }

void Cash::update(float dt) {
  time_ += dt; for (Bit& b : bits_) b.t += dt;
  while (!cues_.empty() && cues_.front().who->crossed(cues_.front().event.c_str())) { auto f = std::move(cues_.front().f); cues_.erase(cues_.begin()); f(); }
}
xform Cash::now(const Bit& b) const {
  xform a = b.at; if (b.who) { if (!b.who->bones.empty()) a = place(*b.who, b.hold.grip) * b.hold.in; }
  else if (b.wind > 0) {      // one long edge is held down by what lies on it, the other one lifts when a breath of wind comes over the hood
    const float gust = smoothstepf(-0.1f, 0.7f, noise1(time_ * 0.55f, 3)), flap = 0.5f + 0.5f * noise1(time_ * 6.5f, 11 + int(b.at.p.x * 97)), lift = b.wind * gust * flap; const quat q = a.q * axisAngle({1, 0, 0}, lift); a.p += rotate(a.q, vec3{0, 0, 0.033f}) - rotate(q, vec3{0, 0, 0.033f}); a.q = q;
  }
  const float k = b.over > 0 ? smooth01(sat(b.t / b.over)) : 1; return k >= 1 ? a : xform{slerp(b.from.q, a.q, k), lerp(b.from.p, a.p, k)};
}
void Cash::submit(gfx::Frame& f) const { for (const Bit& b : bits_) if (b.there && b.model >= 0) { const xform a = now(b); gfx::Prop p; p.model = b.model; p.pos = a.p; p.rot = a.q; f.props.push_back(p); } }
}
