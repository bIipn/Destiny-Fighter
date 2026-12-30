#include "game/world.h"
#include "platform/platform.h"

namespace game {
void World::create() { set(false); }
void World::set(bool l) {
  later = l; Arena& A = arena(); const Scene& s = A.scene; std::vector<gfx::Prop> st; lamps_.clear(); Rng r(11); auto isStone = [&](int m) { return s.meshes[size_t(m)].name.find("pebble") != std::string::npos; };
  for (auto& p : s.puts) if (!isStone(p.mesh) && A.models[size_t(p.mesh)] >= 0) st.push_back({A.models[size_t(p.mesh)], p.pos, yawQuat(p.yaw), p.scale, p.tint});
  int i = 0; for (auto& t : s.trucks) {
    i++; bool gone = l && i % 7 != 0; if (gone || A.models[size_t(t.mesh)] < 0) continue; gfx::Prop p{A.models[size_t(t.mesh)], t.pos, yawQuat(t.yaw), 1, t.tint}; p.light = int(lamps_.size()); if (l) p.glow = 0; st.push_back(p);
    vec3 h = s.meshes[size_t(t.mesh)].lamp; quat q = yawQuat(t.yaw); Lamp L; L.l.pos = t.pos + rotate(q, {0, h.y, h.z}); L.l.dir = normalize(rotate(q, {0, -0.02f, 1})); L.l.gap = fabsf(h.x) * 2; L.l.color = t.lamp == LAMP_LED ? vec3{0.84f, 0.93f, 1.13f} : t.lamp == LAMP_WHITE ? vec3{1.0f, 0.96f, 0.88f} : vec3{1.0f, 0.79f, 0.54f}; L.base = t.power * 26 * (l ? 0.0f : 1.0f); L.seed = r.range(0, 100); lamps_.push_back(L);
  }
  if (l) { // one pickup across the lot still has its lights on
    if (!lamps_.empty()) { lamps_[0].base = 13; } }
  gfx::setStatic(st); gfx::clearScatter();
  for (size_t m = 0; m < s.meshes.size(); m++) if (isStone(int(m)) && A.models[m] >= 0) { std::vector<vec4> at; for (int k = 0; k < 420; k++) { float a = r.range(0, TAU), d = 0.4f + 7.4f * sqrtf(r.f()); at.push_back({sinf(a) * d, r.range(-0.004f, 0.004f), cosf(a) * d, r.range(0.5f, 1.35f)}); } gfx::scatter(A.models[m], at); }
}
void World::light(gfx::Frame& f, float time, float key) {
  const Scene& s = arena().scene; vec3 view = normalize(flat(f.cam.at - f.cam.eye)); f.lights.clear();
  for (auto& L : lamps_) { gfx::Light l = L.l; float k = dot(flat(l.dir), view), b = L.base * (k > 0 ? lerpf(1.0f, key > 0 ? 0.50f : 0.24f, smoothstepf(0.0f, 0.9f, k)) : lerpf(1.0f, 1.45f, smoothstepf(0.0f, 0.9f, -k))); b *= 1 + 0.018f * noise1(time * 7, int(L.seed)); if (flick_ > 0) b *= 1 + flick_ * noise1(time * 23, int(L.seed)); l.power = b; f.lights.push_back(l); }
  vec3 back = f.cam.eye - f.cam.at; float d = length(back); key *= 1 - smoothstepf(3.3f, 5.2f, d);
  if (key > 0.01f && int(f.lights.size()) < gfx::MAX_LIGHTS) {   // from the lit side: the middle of the ring
    vec3 b = normalize(flat(back)), r = cross({0, 1, 0}, b); float side = dot(flat(f.cam.at) * -1.0f, r) >= 0 ? 1.0f : -1.0f; gfx::Light l; l.pos = f.cam.at + (b * 0.62f + r * (0.78f * side)) * 2.1f + vec3{0, 0.55f, 0}; l.dir = normalize(f.cam.at - l.pos); l.color = {1.0f, 0.87f, 0.70f}; l.power = 1.15f * key; l.width = 1.7f; l.gap = 0.5f; l.shadow = false; f.lights.push_back(l);
  }
  f.glows.clear(); for (auto& g : s.glows) { float b = 1 + 0.05f * noise1(time * 11, int(g.pos.x * 10)); f.glows.push_back({g.pos, g.color * b, g.radius}); } f.flareDir = normalize(s.flare); float fl = 1 + 0.22f * noise1(time * 5.3f, 3) + 0.12f * noise1(time * 13, 4); f.flareColor = vec3{1.0f, 0.42f, 0.10f} * fl;
}
}
