#include "game/ambience.h"
#include "audio/audio.h"
#include "game/places.h"
#include "game/sights.h"

namespace game {
void Ambience::start(const Scene& s, int place, int hour) {
  for (int h : loops_) aud::stop(h, 0.8f); for (int h : idle_) aud::stop(h, 0.8f); loops_.clear(); idle_.clear(); once_.clear(); bangs_.clear(); const u32 now = hourBit(hour);
  static const char* const kinds[] = {"", "_stone", "_wood", "_carpet"}; const std::string own = "shout_" + placeAt(place).id; aud::place(kinds[s.under.kind], place == LOT ? nullptr : own.c_str());
  if (place == LOT) {
    loops_ = {aud::loop("night", {}, 0.5f, false), aud::loop("flare", normalize(s.flare) * 28.0f, 0.8f)}; if (!s.glows.empty()) loops_.push_back(aud::loop("neon", s.glows[0].pos, 0.5f));
    for (size_t i = 2; i < s.trucks.size(); i += 7) idle_.push_back(aud::loop("engine_idle", s.trucks[i].pos + vec3{0, 0.8f, 0}, 0.5f)); return;
  }
  for (auto& a : s.sounds) { if (!(a.hours & now)) continue; if (a.every > 0) { once_.push_back({a.names, a.pos, a.placed, a.gain, a.every, a.every * r_.range(0.15f, 0.8f)}); continue; } for (auto& n : a.names) loops_.push_back(aud::loop(n.c_str(), a.pos, a.gain, a.placed)); }
  for (auto& k : s.sparks) if ((k.hours & now) && !k.sound.empty() && k.every > 0) bangs_.push_back({k, -1});
}
void Ambience::update(float time) {
  const float dt = clampf(time - last_, 0, 0.5f); last_ = time;
  for (auto& o : once_) if ((o.next -= dt) <= 0) { o.next = o.every * r_.range(0.6f, 1.4f); const char* n = o.names[size_t(r_.i(int(o.names.size())))].c_str(); const float g = o.gain * r_.range(0.75f, 1.0f); if (o.placed) aud::play(n, o.pos, g); else { const float a = r_.range(0, TAU); aud::play(n, {sinf(a) * 24, 4, cosf(a) * 24}, g); } }
  for (auto& b : bangs_) { const float lead = b.s.kind == SPARKS_BURST ? FUSE : 0; const int n = int(floorf(time / b.s.every)); for (int k = n - 1; k <= n + 1; k++) { const float at = starts(b.s, k) - lead; if (k > b.last && at <= time && at > time - 0.25f) { b.last = k; aud::play(b.s.sound.c_str(), b.s.pos, 1); } } }
}
void Ambience::idling(float g) { for (int h : idle_) aud::gain(h, g, 1.5f); }
void GroundFx::dust(vec3 at, vec3 dir, float amount, int count) { if (dusty >= 0.999f || gfx::puddle(at.x, at.z, wet) > 0.35f) Fx::dust(at, dir, amount, count); else if (const int n = int(float(count) * dusty + 0.5f); n > 0) Fx::dust(at, dir, amount * (0.35f + 0.65f * dusty), n); }
void GroundFx::gravel(vec3 at, vec3 dir, int count) { if (const int n = int(float(count) * stony + 0.5f); n > 0) Fx::gravel(at, dir, n); }
}
