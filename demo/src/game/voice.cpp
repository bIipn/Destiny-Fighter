#include "game/voice.h"
#include <cstring>

namespace game {
void Voice::reset() { hush(); rest_.clear(); }
void Voice::hush() { for (auto& s : now_) { aud::stop(s.handle, 0.12f); if (s.actor) s.actor->visemes = nullptr; } now_.clear(); }
bool Voice::say(const char* id, int rank, bool close) {
  const aud::Line* l = aud::line(id); if (!l) return false;
  bool lot = !strncmp(l->group, "crowd", 5);
  for (size_t i = 0; i < now_.size();) { Said& s = now_[i]; bool same = !strcmp(s.line->speaker, l->speaker), sameKind = lot == !strncmp(s.line->group, "crowd", 5); if (same || sameKind) { if (s.rank > rank) return false; if (s.rank == rank && s.t < s.line->seconds) return false; aud::stop(s.handle, 0.10f); if (s.actor) s.actor->visemes = nullptr; now_.erase(now_.begin() + long(i)); } else i++; }
  Said s{l, 0, rank, 0, 0, close, nullptr, {}, {}}; for (auto& p : people_) if (p.name == l->speaker) s.actor = p.a; int side = !strcmp(l->group, "crowd_truck") ? -1 : !strcmp(l->group, "crowd_boone") ? 1 : 0; s.at = s.actor && s.actor->ok() && !s.actor->bones.empty() ? s.actor->headCenter() : crowd_ ? crowd_->voiceAt(side) : vec3{0, 1.6f, 5}; s.handle = aud::say(id, s.at, 1, !close); now_.push_back(s); lips(); return true;
}
void Voice::lips() { for (auto& p : people_) p.a->visemes = nullptr; for (auto& s : now_) if (s.actor) s.actor->visemes = s.mouth; }
bool Voice::group(const char* g, float rest, int rank) { for (auto& r : rest_) if (r.g == g && r.t > 0) return false; const aud::Line* l = aud::pick(g); if (!l || !say(l->id, rank)) return false; for (auto& r : rest_) if (r.g == g) { r.t = rest; return true; } rest_.push_back({g, rest}); return true; }
float Voice::left(const char* id) const { for (auto& s : now_) if (!strcmp(s.line->id, id)) return maxf(s.line->seconds - s.t, 0); return 0; }
bool Voice::talking(const char* sp) const { for (auto& s : now_) if (!strcmp(s.line->speaker, sp)) return true; return false; }
void Voice::update(float dt) {
  for (auto& r : rest_) r.t -= dt;
  for (size_t i = 0; i < now_.size();) { Said& s = now_[i]; s.t += dt; if (s.t > s.line->seconds + 0.05f) { if (s.actor) s.actor->visemes = nullptr; now_.erase(now_.begin() + long(i)); continue; } if (s.actor && s.actor->ok() && !s.actor->bones.empty()) { s.at = s.actor->headCenter(); if (!s.close) aud::move(s.handle, s.at); aud::mouth(s.handle, s.mouth); } i++; }
  lips();
}
}
