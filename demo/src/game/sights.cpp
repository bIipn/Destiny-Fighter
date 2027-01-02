#include "game/sights.h"
#include "game/world.h"

namespace game {
namespace {
constexpr int MOST = 700;                                       // sprites in one picture, all places together
constexpr float GRAVITY = 9.8f;
float h01(int a, int b) { return 0.5f + 0.5f * hash1(a * 7919 + b * 104729); }      // a number from 0 to 1 that belongs to this pair
vec3 anyway(int a, int b) { const float y = h01(a, b) * 2 - 1, t = h01(a, b + 1) * TAU, r = sqrtf(maxf(1 - y * y, 0)); return {cosf(t) * r, y, sinf(t) * r}; }

// The time that matters for something that goes off every so often: how long ago it began, and the how manieth time it is. False while nothing burns.
bool burning(const SceneSparks& s, float time, float lasts, float& since, int& n) {
  if (s.every <= 0) { since = time; n = 0; return true; }
  for (n = int(floorf(time / s.every)) + 1; n >= int(floorf(time / s.every)) - 1; n--) { since = time - starts(s, n); if (since >= 0) return since < lasts; } return false;
}
// One spark: a streak as long as it flies while a camera's shutter is open. Far ones are drawn a little larger than they are: what burns that bright runs over into the next pixel.
void spark(gfx::Frame& f, vec3 at, vec3 v, float size, vec3 color, float bright, float open = 0.045f) { if (bright <= 0.01f) return; gfx::Sprite s; s.pos = at; s.size = maxf(size, length(at - f.cam.eye) * 0.0019f); s.color = color; s.alpha = bright; s.kind = 2; s.stretch = v * open; if (length(s.stretch) < s.size * 2) s.stretch = {}; f.sprites.push_back(s); }
// A piece of a jet of fire, from one place to the next: many of them in a row make the whole jet.
void flame(gfx::Frame& f, vec3 from, vec3 to, float size, vec3 color, float bright) { gfx::Sprite s; s.pos = (from + to) * 0.5f; s.size = size; s.color = color; s.alpha = bright; s.kind = 2; s.stretch = (to - from) * 2.4f; f.sprites.push_back(s); }
// Where something light is that was thrown with this speed: the air takes the speed away, then it falls.
struct Flown { vec3 at, v; }; Flown flown(vec3 from, vec3 v, float a, float drag, float fall) { const float e = expf(-drag * a), g = GRAVITY * fall / drag; return {from + v * ((1 - e) / drag) - vec3{0, g * (a - (1 - e) / drag), 0}, v * e - vec3{0, g * (1 - e), 0}}; }

void smoke(gfx::Frame& f, const SceneSmoke& s, int id) {
  const float life = 4 + 5 * s.size; const int n = int(clampf(ceilf(s.rate * life), 1, 40)); const float t = f.time / life, gust = 0.55f + 0.35f * noise1(f.time * 0.11f, 77);
  if (dot(s.pos - f.cam.eye, normalize(f.cam.at - f.cam.eye)) < -s.size * 4) return;
  for (int i = 0; i < n && int(f.sprites.size()) < MOST; i++) {
    const float u = t + float(i) / float(n); const int turn = int(floorf(u)) * 64 + i + id * 997; const float k = u - floorf(u), a = k * life, r = s.size * (0.5f + 2.4f * powf(k, 0.75f)); const float side = powf(a, 1.35f) * 0.30f * gust * sqrtf(s.size + 0.15f);
    gfx::Sprite p; p.pos = s.pos + vec3{0.90f * side, s.rise * a * (1 - 0.25f * k), 0.42f * side} + vec3{hash1(turn) + 0.6f * sinf(a * 0.9f + float(turn % 9)), 0.5f * hash1(turn + 1), hash1(turn + 2) + 0.6f * cosf(a * 0.7f + float(turn % 7))} * (s.size * (0.18f + 0.65f * k));
    p.size = r; p.turn = h01(turn, 3); p.alpha = (f.sky.sunPower > 0 ? 0.20f : 0.42f) * minf(a * 1.6f, 1) * powf(1 - k, 1.4f);
    // The renderer lights it with lamps and sun; what glows near by, a fire under it or a bulb, is added here.
    vec3 glow; float lit = 0.01f; for (auto& g : f.glows) { const float d2 = length2(g.pos - p.pos), R = g.radius * g.radius; if (d2 < R) { const float w = 1 - d2 / R; glow += g.color * (w * w * 0.30f / (d2 + 0.25f)); } } if (f.sky.sunPower > 0) lit += f.sky.sunPower * 0.2f; else for (auto& l : f.lights) lit += reach(l, p.pos) * 0.10f;
    p.color = s.color * (vec3{1, 1, 1} + glow * (1 / lit)); f.sprites.push_back(p);
  }
}
void burst(gfx::Frame& f, const SceneSparks& s, int id, float since, int turn, float life) {
  const float R = s.size > 0 ? s.size : 9; const int at = turn * 131 + id * 17; const vec3 top = s.pos + vec3{hash1(at) * R * 0.8f, hash1(at + 1) * R * 0.35f, hash1(at + 2) * R * 0.8f}, from = {top.x * 0.97f, maxf(top.y - 32, 1), top.z * 0.97f};
  if (since < FUSE) { // the rocket on its way up, with a tail of embers
    auto way = [&](float q) { return lerp(from, top, 1 - (1 - q) * (1 - q)); }; const float k = since / FUSE; spark(f, way(k), (top - from) * (2 * (1 - k) / FUSE), 0.09f, vec3{1, 0.72f, 0.40f} * 7.0f, 0.9f);
    for (int i = 1; i < 9; i++) if (const float b = float(i) * 0.05f; b < since) spark(f, way((since - b) / FUSE) + vec3{0, -4.0f * b * b, 0}, {0, -1, 0}, 0.05f, vec3{1, 0.62f, 0.30f} * 4.0f, 0.8f * (1 - b / 0.5f)); return;
  }
  const float a = since - FUSE; if (a < 0.25f) spark(f, top, {}, R * 0.45f, vec3{1, 0.97f, 0.9f} * 2.6f, powf(1 - a / 0.25f, 2)); if (a < life) spark(f, top, {}, R * 1.5f, s.color, 0.16f * powf(1 - a / life, 2)); const int n = int(clampf(s.rate, 20, 160));      // the flash, the light in the smoke
  for (int i = 0; i < n && int(f.sprites.size()) < MOST; i++) { // every star pulls a tail of glowing ash behind it, and flickers before it dies
    const float own = life * (0.72f + 0.28f * h01(at, i)), k = a / own; if (k > 1) continue; const vec3 v = normalize(anyway(at + i * 3, 11)) * (R * 1.9f * (0.86f + 0.14f * h01(i, at))); const Flown p = flown(top, v, a, 1.9f, 0.22f), q = flown(top, v, maxf(a - 0.16f - 0.22f * k, 0), 1.9f, 0.22f); const float live = (1 - k * k) * (k > 0.6f ? 0.5f + 0.5f * sinf(a * 60 + float(i)) : 1);
    spark(f, p.at, p.v * 0.8f, 0.10f, lerp(s.color, {1, 0.95f, 0.88f}, 0.55f * sat(1 - k * 2.5f)) * 9.0f, live); if (length(p.at - q.at) > 0.1f) flame(f, q.at, p.at, maxf(0.05f, length(p.at - f.cam.eye) * 0.0013f), s.color * 4.0f, 0.55f * (1 - k));
  }
}
void sparks(gfx::Frame& f, const SceneSparks& s, int id) {
  float since; int turn; const bool up = s.kind == SPARKS_BURST, wheel = s.kind == SPARKS_WHEEL; const float life = up ? 2.3f : wheel ? 0.75f : 1.1f; if (!burning(s, f.time + (up ? FUSE : 0), up ? FUSE + life : s.lasts + life, since, turn)) return; if (up) { burst(f, s, id, since, turn, life); return; }
  const vec3 hot = lerp(s.color, {1, 0.95f, 0.85f}, 0.55f) * 9.0f, warm = s.color * 5.0f; const float size = s.size > 0 ? s.size : wheel ? 1.1f : 2.6f, speed = wheel ? size * 5.0f : sqrtf(2 * GRAVITY * size); const int n = int(clampf(s.rate * life, 4, 170));
  const vec3 axis = length2(s.axis) > 0 ? normalize(s.axis) : normalize(flat(s.pos) * -1.0f), x = normalize(cross({0, 1, 0}, axis)), y = cross(axis, x); const bool on = s.every <= 0 || since < s.lasts;
  auto lit = [&](float t0) { return s.every <= 0 || (t0 >= 0 && t0 <= s.lasts); };
  auto leaves = [&](float t0, int jet, vec3& from, vec3& v) { // where the fire comes out of one of the wheel's three tubes at that moment, and how fast
    const float a = TAU * 1.15f * (t0 - 0.8f * (1 - expf(-t0 / 0.8f))) + float(jet) * TAU / 3, c = cosf(a), q = sinf(a); from = s.pos + (x * c + y * q) * size; v = (x * q - y * c) * speed + (x * c + y * q) * (speed * 0.25f);
  };
  // the jets: what is too fine to draw one by one, a soft band of light
  for (int jet = 0; jet < (wheel ? 3 : 1); jet++) {
    vec3 last; const int parts = wheel ? 9 : 7; const float live = 0.85f + 0.15f * noise1(f.time * 23, id * 7 + jet);
    for (int i = 0; i <= parts; i++) { const float a = float(i) / float(parts) * life * (wheel ? 0.55f : 0.42f), k = float(i) / float(parts); vec3 from = s.pos, v{0, speed, 0}; if (wheel) leaves(since - a, jet, from, v); const vec3 p = flown(from, v, a, 1.3f, 0.75f).at; if (i && lit(since - a)) flame(f, last, p, size * (wheel ? 0.10f + 0.42f * k : 0.05f + 0.20f * k), lerp(hot, warm, sat(k * 1.3f)), live * 0.17f * powf(1 - k, 1.5f) + 0.008f); last = p; }
  }
  for (int i = 0; i < n && int(f.sprites.size()) < MOST; i++) {
    const float u = f.time / life + float(i) / float(n); const int born = int(floorf(u)) * 211 + i + id * 31; const float k = u - floorf(u), a = k * life; if (!lit(since - a)) continue; vec3 from = s.pos, v{0, speed * (0.80f + 0.30f * h01(born, 1)), 0}; if (wheel) { leaves(since - a, i % 3, from, v); v = v * (0.55f + 0.65f * h01(born, 1)); }
    const Flown p = flown(from, v + anyway(born, 7) * (speed * (wheel ? 0.17f : 0.12f)), a, 1.3f, 0.75f); spark(f, p.at, p.v, 0.010f, lerp(hot, warm, sat(k * 1.6f)), (1 - k * k) * (0.5f + 0.5f * h01(born, 5)), 0.06f + 0.05f * h01(born, 6));
  }
  if (on) spark(f, wheel ? s.pos : s.pos + vec3{0, size * 0.35f, 0}, {}, size * (wheel ? 2.6f : 1.0f), s.color, 0.20f + 0.05f * noise1(f.time * 17, id));      // the light it makes round itself
}
}  // namespace

float starts(const SceneSparks& s, int n) { return s.every * (float(n) + s.phase + (s.kind == SPARKS_BURST ? 0.30f * hash1(n * 31 + int(s.pos.x * 7)) : 0)); }
float turned(const SceneMove& m, float time) {
  const float all = m.much * m.lasts, n = floorf(time / m.every - m.phase), a = time - m.every * (n + m.phase), up = 0.8f; if (a >= m.lasts + 4) return all * (n + 1);
  const float run = m.much * (minf(a, m.lasts) - up * (1 - expf(-minf(a, m.lasts) / up))), left = all - m.much * (m.lasts - up); return all * n + run + (a > m.lasts ? left * (1 - expf(-(a - m.lasts) * 1.3f)) : 0);      // it takes a moment to get going, and runs out when the fire is gone
}
void sights(gfx::Frame& f, const Scene& s, int hour) {
  const u32 now = hourBit(hour); int id = 0; for (auto& m : s.smokes) { id++; if (m.hours & now) smoke(f, m, id); } for (auto& m : s.sparks) { id++; if (m.hours & now) sparks(f, m, id); }
}
void flashes(gfx::Frame& f, const Scene& s, int hour) {
  int id = int(s.smokes.size()); const SceneSparks* best = nullptr; float most = 0.02f; vec3 from;
  for (auto& m : s.sparks) {
    id++; if (!(m.hours & hourBit(hour))) continue; float since; int n; const bool burst = m.kind == SPARKS_BURST; if (!burning(m, f.time + (burst ? FUSE : 0), burst ? FUSE + 1.4f : m.lasts, since, n) || (burst && since < FUSE)) continue;
    const float a = since - FUSE, k = burst ? (a < 0.05f ? a / 0.05f : expf(-(a - 0.05f) * 2.6f)) : 0.16f * minf(m.every > 0 ? since * 2 : 1, 1) * (0.85f + 0.15f * noise1(f.time * 19, id)); if (k > most) { most = k; best = &m; from = m.pos; }
  }
  if (!best || int(f.lights.size()) >= gfx::MAX_LIGHTS - 2) return; gfx::Light l; l.pos = from; l.dir = normalize(vec3{0, 1, 0} - from); l.color = lerp(best->color, {1, 1, 1}, 0.35f); l.power = most * 0.30f * (length2(from) + 0.4f); l.width = 1.7f; l.spread = 3; l.gap = 0; l.shadow = false; f.lights.push_back(l);
}
}
