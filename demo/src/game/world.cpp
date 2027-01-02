#include "game/world.h"
#include "game/sights.h"
#include "platform/platform.h"

namespace game {
void World::set(bool l) {
  later = l; Arena& A = arena(); const Scene& s = A.scene; const bool lot = A.place == LOT; const u32 now = hourBit(hour); std::vector<gfx::Prop> st; lamps_.clear(); moving_.clear(); work_ = gfx::Light(); Rng r(11); auto isStone = [&](int m) { return lot && s.meshes[size_t(m)].name.find("pebble") != std::string::npos; };
  const ScenePut* own = nullptr; truck_.clear(); far_.clear(); rolled_ = lit_ = window = 0; bed_ = 1; bedGlow_ = -1; window_ = arenaModel("strother_window"); overBed_ = arenaModel("strother_lamp"); if (l) for (auto& p : s.puts) if (s.meshes[size_t(p.mesh)].name == "strother_truck") { own = &p; truckAt_ = p.pos; truckYaw_ = p.yaw; }
  if (own) { const vec3 lamp = own->pos + rotate(yawQuat(own->yaw), {0, 1.70f, -1.00f}); for (size_t i = 0; i < s.glows.size(); i++) if (length(s.glows[i].pos - lamp) < 0.3f) bedGlow_ = int(i); }      // what the lamp over his bed lights up
  static const struct { const char* name; int kind; } kFar[] = {{"horizon_lamps", LAMPS}, {"tower_lamps", MAST}, {"far_car", CAR}, {"pump_beam", BEAM}, {"pump_arms", ARMS}, {"pump_crank", CRANK}};
  auto left = [l](int i) { return l && i % 7 != 0; };           // which of the twenty (counted from 1) have gone home by then
  for (auto& p : s.puts) if ((p.hours & now) && !isStone(p.mesh) && A.models[size_t(p.mesh)] >= 0 && !(p.on && left(p.on))) {
    gfx::Prop g{A.models[size_t(p.mesh)], p.pos, yawQuat(p.yaw), p.scale, p.tint}; const std::string& n = s.meshes[size_t(p.mesh)].name;
    const SceneMove* m = nullptr; for (auto& k : s.moves) if (k.mesh == p.mesh) m = &k;
    if (m) { moving_.push_back({g, *m, m->phase + (m->every > 0 ? 0 : 0.37f * float(moving_.size()))}); if (m->kind != MOVE_RIDE && !m->burn) { g.fade = 0; st.push_back(g); } continue; }      // fade 0: its shadow stays where it is, the thing itself is drawn by moving()
    int far = -1; if (lot) for (auto& k : kFar) if (n == k.name) far = k.kind; if (far >= BEAM && length(p.pos) > 150) far = -1;      // only the nearer pump is working tonight
    if (far >= 0) { g.shadow = false; far_.push_back({g, p.yaw, far}); continue; }
    bool his = own && (&p == own || n.compare(0, 9, "strother_") == 0 || (n.compare(0, 5, "plate") == 0 && length(p.pos - own->pos) < 4.0f)); (his ? truck_ : st).push_back(g);
  }
  int i = 0; for (auto& t : s.trucks) {
    i++; if (left(i) || A.models[size_t(t.mesh)] < 0) continue; gfx::Prop p{A.models[size_t(t.mesh)], t.pos, yawQuat(t.yaw), 1, t.tint}; p.light = int(lamps_.size()); if (l && !lamps_.empty()) p.glow = 0; st.push_back(p);      // the first one left behind still has its lights on
   
    vec3 h = s.meshes[size_t(t.mesh)].lamp; quat q = yawQuat(t.yaw); Lamp L; L.l.pos = t.pos + rotate(q, {0, h.y, h.z}); L.l.dir = normalize(rotate(q, {0, -0.02f, 1})); L.l.gap = fabsf(h.x) * 2; L.l.color = t.lamp == LAMP_LED ? vec3{0.84f, 0.93f, 1.13f} : t.lamp == LAMP_WHITE ? vec3{1.0f, 0.96f, 0.88f} : vec3{1.0f, 0.79f, 0.54f}; L.base = t.power * 26 * (l ? 0.0f : 1.0f); L.seed = r.range(0, 100); lamps_.push_back(L);
  }
  for (auto& k : s.lights) if ((k.hours & now) && !l) { Lamp L; L.l.pos = k.pos; L.l.dir = k.dir; L.l.color = k.color; L.l.width = k.width; L.l.spread = k.spread; L.l.gap = k.gap; L.l.shadow = k.shadow; L.base = k.power; L.flicker = k.flicker; L.seed = float(lamps_.size()) * 7.3f; lamps_.push_back(L); }
  for (auto& L : lamps_) L.l.power = L.base; const gfx::Light* best = strongest(); warm_ = s.hasFlare || lot ? s.flare : length2(s.hour[hour].glowColor) > 0.01f ? s.hour[hour].glowDir : best ? best->pos : vec3{1, 0, 0};
  spot_ = gfx::Light(); spotK_ = 0; aim_ = Spring3(); if (lot && !l && s.trucks.size() > 10) { const SceneTruck& t = s.trucks[10]; spot_.pos = t.pos + rotate(yawQuat(t.yaw), {0.52f, 2.20f, 0.35f}); spot_.color = {0.93f, 0.97f, 1.08f}; spot_.width = -0.120f; spot_.gap = 0; spot_.moves = true; }      // on the roof of the lifted one, across from the icehouse
  if (l) { // one pickup across the lot still has its lights on
    if (!lamps_.empty()) { lamps_[0].base = 13; } }
  wet = s.under.wet; gfx::setStatic(st); gfx::clearScatter();
  for (size_t m = 0; m < s.meshes.size(); m++) if (isStone(int(m)) && A.models[m] >= 0) { std::vector<vec4> at; for (int k = 0; k < 420; k++) { float a = r.range(0, TAU), d = 0.4f + 7.4f * sqrtf(r.f()); at.push_back({sinf(a) * d, r.range(-0.004f, 0.004f), cosf(a) * d, r.range(0.5f, 1.35f)}); } gfx::scatter(A.models[m], at); }
  for (auto& c : s.scatters) if (A.models[size_t(c.mesh)] >= 0) { std::vector<vec4> at; for (int k = 0; k < c.count; k++) { float a = r.range(0, TAU), d = 0.4f + (c.radius - 0.4f) * sqrtf(r.f()); at.push_back({sinf(a) * d, 0, cosf(a) * d, r.range(0.6f, 1.3f)}); } gfx::scatter(A.models[size_t(c.mesh)], at); }
}
// How much of a lamp reaches a point, shadows aside. The same beam as beam() in lights.glsl.
float reach(const gfx::Light& l, vec3 p) {
  vec3 d = p - l.pos, r = gfx::rightOf(l.dir); float z = dot(d, l.dir); if (z < 0.05f || l.power <= 0) return 0;
  float x = dot(d, r) / (z * l.spread), y = dot(d, cross(l.dir, r)) / (z * l.spread); if (l.width < 0) { const float q = length(vec2{x, y}) / -l.width; return l.power * (1 - smoothstepf(0.70f, 1.0f, q)) * (0.65f + 0.35f * expf(-q * q * 3)) / (dot(d, d) + 0.4f); }
  if (fabsf(x) > 1.5f || fabsf(y) > 0.62f) return 0; x /= l.width;
  return l.power * (expf(-x * x * 3.4f - y * y * (y > 0 ? 13.0f : 22.0f)) + 0.30f * expf(-x * x * 1.2f - y * y * 4.0f)) / (dot(d, d) + 0.4f);
}
const gfx::Light* World::strongest() const { const gfx::Light* best = nullptr; float most = 0; for (auto& L : lamps_) for (float y : {0.3f, 1.3f}) if (const float e = reach(L.l, {0, y, 0}); e > most) { most = e; best = &L.l; } return best; }
void World::work(vec3 at, vec3 toward, float power) { work_ = gfx::Light(); work_.pos = at; work_.dir = normalize(toward - at); work_.color = {1.0f, 0.74f, 0.45f}; work_.power = power; work_.width = 1.5f; work_.gap = 0.12f; }
void World::spot(vec3 at, float on, float dt) {
  spotK_ += (on - spotK_) * damp(on > spotK_ ? 2.2f : 4.0f, dt); spotT_ += dt; if (length2(aim_.x) < 1e-6f) aim_.x = vec3{4, 0, -5};      // comes swinging in from the dirt
  const vec3 hand{noise1(spotT_ * 1.7f, 21) * 0.10f, noise1(spotT_ * 1.3f, 22) * 0.07f, noise1(spotT_ * 1.5f, 23) * 0.10f}; aim_.step(at + hand, 1.15f, 0.62f, dt); if (length2(spot_.pos) > 0.01f) spot_.dir = normalize(aim_.x - spot_.pos); spot_.power = 68 * spotK_ * (hour == 2 ? 0.0f : hour == 1 ? 0.5f : 1.0f);
}
void World::moving(gfx::Frame& f) const {
  const float t = f.time;
  for (const Moving& o : moving_) {
    gfx::Prop p = o.p; const SceneMove& m = o.how; const float u = t / m.seconds + o.phase;
    if (m.kind == MOVE_SPIN) p.rot = p.rot * axisAngle(m.axis, TAU * fmodf(m.every > 0 ? turned(m, t) : m.much * t + o.phase, 1.0f));
    else if (m.kind == MOVE_SWAY) p.rot = p.rot * axisAngle({0, 0, 1}, m.much * DEG * sinf(u * TAU) * (0.7f + 0.3f * noise1(u * 0.37f, 5))) * axisAngle({1, 0, 0}, m.much * 0.55f * DEG * sinf(u * TAU * 0.83f + 1.3f));
    else if (m.kind == MOVE_BLINK) p.glow = 0.03f + 0.97f * smoothstepf(-0.15f, 0.55f, sinf(u * TAU));
    else { const float k = u - floorf(u); p.pos += m.axis * k; p.fade = p.glow = sat(minf(k, 1 - k) * m.seconds * 0.8f); }
    if (m.burn) { const float a = t - m.every * (floorf(t / m.every - m.phase) + m.phase), k = sat(a / 0.3f) * (1 - sat(a - m.lasts)); p.glow *= k; p.fade *= minf(k * 2, 1); }      // it flares up and dies down with the sparks that have the same every, lasts and phase
    if (p.fade > 0.01f) f.props.push_back(p);
  }
}
void World::submit(gfx::Frame& f) const {
  moving(f); sights(f, arena().scene, hour); if (arena().place != LOT) return;
  vec3 on = yawDir(truckYaw_) * rolled_;
  for (gfx::Prop p : truck_) { p.pos += on; if (p.model == window_) p.pos.y -= 0.03f * window; p.glow = p.model == overBed_ ? bed_ : lit_; p.light = int(lamps_.size()); f.props.push_back(p); }      // light: see World::light, where its headlights come right after the others
  distance(f);
}
void World::distance(gfx::Frame& f) const {
  const float t = f.time;
  // The pump's linkage from the side, as in tools/env/place/far.py: x is up, y along it. The crank turns, the arms hang on its pins, and the beam goes where they let it.
  const vec2 pivot{5.85f, 0.35f}, shaft{1.65f, -2.55f}, pin{0, -0.46f}, tail{-0.30f, -3.05f}, arm = shaft + pin - pivot - tail; auto spin = [](vec2 v, float a) { float c = cosf(a), s = sinf(a); return vec2{v.x * c - v.y * s, v.x * s + v.y * c}; };
  const float turn = t * (TAU / 7.5f), R = length(tail); const vec2 q = shaft + spin(pin, turn) - pivot; const float d = length(q), rock = atan2f(q.y, q.x) + acosf(clampf((R * R + d * d - dot(arm, arm)) / (2 * R * d), -1, 1)) - atan2f(tail.y, tail.x); const vec2 hang = spin(tail, rock), now = q - hang;
  for (const Far& o : far_) {
    gfx::Prop p = o.p; const vec3 side{1, 0, 0};
    if (o.kind == LAMPS) { if (hour == 2) continue; p.glow = hour ? 0.75f : 1.0f; }
    else if (o.kind == MAST) p.glow = 0.03f + 0.97f * smoothstepf(-0.15f, 0.55f, sinf(t * 2.3f));
    else if (o.kind == CAR) { float u = fmodf(t + (p.pos.z > 0 ? 9.0f : 31.0f), 44.0f) * 27, edge = sat(minf(u, 398 - u) / 30); if (edge <= 0) continue; p.pos += yawDir(o.yaw) * u; p.fade = p.glow = edge; }      // one lane, then the other, and a while of nothing
    else if (o.kind == BEAM) p.rot = p.rot * axisAngle(side, rock);
    else if (o.kind == ARMS) { p.pos += rotate(p.rot, {0, hang.x - tail.x, hang.y - tail.y}); p.rot = p.rot * axisAngle(side, atan2f(now.y, now.x) - atan2f(arm.y, arm.x)); }
    else p.rot = p.rot * axisAngle(side, turn);
    f.props.push_back(p);
  }
}
void World::light(gfx::Frame& f, float time, float key) {
  const Arena& A = arena(); const Scene& s = A.scene; const SceneHour& H = s.hour[hour]; const bool lot = A.place == LOT, flame = lot || s.hasFlare, dark = H.sunPower <= 0; vec3 view = normalize(flat(f.cam.at - f.cam.eye)); f.lights.clear();
  f.sky = gfx::Sky(); f.sky.sunPower = H.sunPower; f.sky.top = H.top; f.sky.horizon = H.horizon; f.sky.ground = H.ground; f.sky.haze = H.haze; f.sky.clouds = H.clouds; if (!dark) { f.sky.sunDir = normalize(H.sun); f.sky.sunColor = H.sunColor; f.sky.fill = H.fill; key *= 0.4f; }
  if (!lot) { f.sky.flame = flame ? 1.0f : 0.0f; f.sky.over = (H.top + H.horizon) * (0.55f * H.fill); f.sky.rim = H.glowColor * 0.012f; f.sky.moonDir = H.moonDir; }
  // Lamps behind the camera are turned down and those that shine at it a little up, as a film crew would: faces keep their shape. By day they are still on, but nobody would notice.
  const float behind = lot ? (key > 0 ? 0.50f : 0.24f) : key > 0 ? 0.80f : 0.62f, against = lot ? 1.45f : 1.20f;
  for (auto& L : lamps_) { gfx::Light l = L.l; float k = dot(flat(l.dir), view), b = L.base * (k > 0 ? lerpf(1.0f, behind, smoothstepf(0.0f, 0.9f, k)) : lerpf(1.0f, against, smoothstepf(0.0f, 0.9f, -k))); b *= 1 + L.flicker * noise1(time * 7, int(L.seed)); if (flick_ > 0) b *= 1 + flick_ * noise1(time * 23, int(L.seed)); l.power = b * H.lamps; f.lights.push_back(l); }
  if (lot && !later) f.lights.push_back(spot_);                // always in the same place in the list: its shadow has its own square
  if (later && lit_ > 0.001f) {
    vec3 fw = yawDir(truckYaw_); gfx::Light h; h.pos = truckPoint({0, 0.985f, 2.73f}); h.dir = normalize(fw + vec3{0, -0.03f, 0}); h.color = {0.90f, 0.95f, 1.05f}; h.power = 24 * lit_; h.gap = 1.47f; f.lights.push_back(h);
    gfx::Light t; t.pos = truckPoint({0, 1.05f, -2.97f}); t.dir = normalize(fw * -1.0f + vec3{0, -0.10f, 0}); t.color = {1.0f, 0.055f, 0.025f}; t.power = 13.0f * lit_; t.gap = 1.854f; t.width = 1.6f; t.shadow = false; f.lights.push_back(t);
  }
  if (later && work_.power > 0) f.lights.push_back(work_);
  flashes(f, s, hour);
  vec3 back = f.cam.eye - f.cam.at; float d = length(back); key *= 1 - smoothstepf(3.3f, 5.2f, d);
  if (key > 0.01f && int(f.lights.size()) + 2 <= gfx::MAX_LIGHTS) {
    // The lighting crew. A soft lamp by the camera brings the face up to the same level wherever they stand, and a warm one behind them, from the side of the gas flare or whatever glows here, lifts them off the night.
    vec3 b = normalize(flat(back)), r = cross({0, 1, 0}, b), face = f.cam.at; float side = dot(flat(face) * -1.0f, r) >= 0 ? 1.0f : -1.0f, have = 0; vec3 n = normalize(b + r * (0.3f * side));
    for (auto& l : f.lights) have += reach(l, face) * maxf(dot(n, normalize(l.pos - face)), 0);
    auto soft = [&](vec3 from, vec3 color, float level) { gfx::Light l; l.pos = from; l.dir = normalize(face - from); l.color = color; l.power = level * (dot(from - face, from - face) + 0.4f); l.width = 1.7f; l.gap = 0.5f; l.shadow = false; f.lights.push_back(l); };
    soft(face + (b * 0.62f + r * (0.78f * side)) * 2.1f + vec3{0, 0.55f, 0}, {1.0f, 0.88f, 0.72f}, clampf(1.00f - have, 0.16f, 0.85f) * key);
    float fs = dot(flat(warm_), r) >= 0 ? 1.0f : -1.0f; soft(face - b * 1.35f + r * (0.95f * fs) + vec3{0, 0.75f, 0}, {1.0f, 0.62f, 0.33f}, 0.55f * key);
  }
  f.glows.clear(); for (auto& g : s.glows) { if (!(g.hours & hourBit(hour))) continue; float b = 1 + 0.05f * noise1(time * 11, int(g.pos.x * 10)); if (int(&g - s.glows.data()) == bedGlow_) b *= bed_; f.glows.push_back({g.pos, g.color * (b * H.glows), g.radius}); }
  if (flame) { f.flareDir = normalize(s.flare); float fl = 1 + 0.22f * noise1(time * 5.3f, 3) + 0.12f * noise1(time * 13, 4); f.flareColor = vec3{1.0f, 0.42f, 0.10f} * fl; } else { f.flareDir = normalize(H.glowDir); f.flareColor = H.glowColor; }
}
void World::look(gfx::Look& L) const {
  const Scene& s = arena().scene; const SceneHour& H = s.hour[hour]; L.exposure = (hour == 2 ? 0.66f : hour == 1 ? 0.92f : 1.0f) * H.exposure; L.wet = wet * (hour == 2 ? 0.8f : 1.0f); L.bloom = hour == 2 ? 0.018f : 0.05f; L.stars = H.stars; L.moon = H.moon; L.dust = (later ? 0.5f : 1.0f) * H.beams;
  if (later && !hour) { L.moon = 7.0f; L.exposure = 1.25f; }
}
}
