#include "game/crowd.h"
#include <algorithm>
#include <cstdio>
#include <string>
#include "game/library.h"
#include "game/places.h"

namespace game {
namespace {
const char* kCalm[] = {"idle_1", "idle_2", "idle_3", "idle_4", "idle_5", "idle_6", "talk_1", "talk_2", "talk_3", "phone_1", "drink_1"}; const char* kWarm[] = {"clap_1", "clap_2", "fistpump_1", "cheer_1", "cheer_4", "phone_1"}; const char* kHot[] = {"cheer_1", "cheer_2", "cheer_3", "cheer_4", "cheer_5", "cheer_6", "fistpump_1", "fistpump_2"};
const char* wCalm[] = {"f_idle_1", "f_idle_2", "f_idle_3"}; const char* wWarm[] = {"f_clap_1", "f_cheer_1", "f_idle_2"}; const char* wHot[] = {"f_cheer_1", "f_cheer_2", "f_cheer_3"};
template <int N> const char* any(const char* (&l)[N], Rng& r) { return l[r.i(N)]; }
const Clip* cc(const char* n) { static std::string s; s = std::string("crowd/") + n; return clip(s.c_str(), "crowd/idle_1"); }
const vec3 kTints[] = {{1, 1, 1}, {0.75f, 0.80f, 0.95f}, {1.0f, 0.82f, 0.66f}, {0.62f, 0.62f, 0.62f}, {0.80f, 1.0f, 0.82f}, {1.1f, 1.05f, 0.95f}, {0.95f, 0.66f, 0.60f}, {0.55f, 0.62f, 0.75f}};
}

void Crowd::create(int count) {
  const Scene& scene = arena().scene; const bool lot = scene.people.empty(); r_ = Rng(21); fans_.clear(); std::vector<bool> lady; std::vector<std::string> names, all; for (int i = 1; i <= 14; i++) { char n[16]; snprintf(n, sizeof n, "crowd%02d", i); all.push_back(n); }
  for (auto& n : own_) if (std::find(scene.people.begin(), scene.people.end(), n) == scene.people.end()) release(n.c_str()); own_.clear();
  auto take = [&](const std::string& n) { const int m = person(n.c_str()); if (m < 0) return; names.push_back(n); bool w = false; for (auto& s : meshOf(m).subs) w |= s.material.find("_f") != std::string::npos || s.material.find("woman") != std::string::npos; lady.push_back(w); };
  for (auto& n : scene.people) { take(n); if (std::find(all.begin(), all.end(), n) == all.end()) own_.push_back(n); } if (names.empty()) for (auto& n : all) take(n); if (names.empty()) return;
  auto& seats = scene.seats; std::vector<int> order; for (size_t i = 0; i < seats.size(); i++) order.push_back(int(i)); for (size_t i = order.size(); i > 1; i--) std::swap(order[i - 1], order[size_t(r_.i(int(i)))]);
  auto first = [&](int a) { const SceneSeat& s = seats[size_t(a)]; return s.calm || length(flat(s.pos)) < 6.3f; }; if (!lot) std::stable_sort(order.begin(), order.end(), [&](int a, int b) { return first(a) > first(b); });      // the front row and those who work there come first
  std::vector<int> used(names.size(), 0);                       // how often each of them stands there already: everybody about as often, and nobody near somebody in the same clothes
  for (int i = 0; i < count && i < int(order.size()); i++) {
    const SceneSeat& s = seats[size_t(order[size_t(i)])]; size_t k = size_t(i) % names.size();
    if (!s.who.empty()) { for (size_t j = 0; j < names.size(); j++) if (names[j] == s.who) { k = j; used[k]++; } }
    else if (!lot) { float most = -1e9f; for (size_t j = 0; j < names.size(); j++) { float d = 9; for (auto& f : fans_) if (f.name == j) d = minf(d, length(f.a.pos - s.pos)); const float good = d - 2.2f * float(used[j]) + 0.5f * r_.f(); if (good > most) { most = good; k = j; } } used[k]++; }
    fans_.emplace_back(); Fan& f = fans_.back(); f.name = k; f.a.create(names[k].c_str(), r_.range(0.965f, 1.035f)); f.woman = lady[k]; f.seat = order[size_t(i)]; f.a.pos = s.pos; f.a.yaw = s.yaw + r_.range(-0.18f, 0.18f); f.side = s.pos.z < 0 ? 1 : -1; if (r_.f() < 0.2f) f.side = -f.side; if (lot) f.a.tint = kTints[r_.i(8)]; else f.a.tint = vec3{1, 1, 1} * r_.range(0.82f, 1.05f); if (length2(s.tint) > 0) f.a.tint = s.tint; f.a.dust = r_.range(0.1f, 0.5f) * (lot ? 1 : scene.under.dust); f.a.look = 0.55f;
  }
  reset();
}
void Crowd::reset() { for (auto& f : fans_) { f.next = 0; f.joy = 0; choose(f, 0.1f); f.a.snap(); f.a.time = r_.range(0, 6); } }

void Crowd::choose(Fan& f, float heat) {
  int kind = arena().scene.seats[size_t(f.seat)].kind; const char* n;
  if (kind == SEAT_HOOD || kind == SEAT_TAILGATE) n = f.woman ? "f_sit_1" : (r_.i(3) == 0 ? "sit_1" : r_.i(2) ? "sit_2" : "sit_3");
  else if (f.woman) n = heat > 0.68f ? any(wHot, r_) : heat > 0.40f ? any(wWarm, r_) : any(wCalm, r_); else n = heat > 0.68f ? any(kHot, r_) : heat > 0.40f ? any(kWarm, r_) : any(kCalm, r_);
  const Clip* c = cc(n); f.a.play(c, 0.55f, r_.range(0, maxf(c->duration(), 0.01f)), r_.range(0.88f, 1.12f)); f.hot = heat; f.next = r_.range(2.2f, 6.5f);
  const std::string what = n[1] == '_' ? n + 2 : n; const bool loud = what[0] == 'c' && what[1] == 'h', fist = what[0] == 'f', claps = what[0] == 'c' && !loud, sits = what[0] == 's'; f.talks = what[0] == 't' || what[0] == 'p';
  f.a.face = loud || fist || claps || (sits && heat > 0.55f) ? FACE_JOY : FACE_REST; f.a.faceK = loud || fist ? r_.range(0.75f, 1.0f) : r_.range(0.25f, 0.55f);
}
void Crowd::update(float energy, float mood, vec3 focus, float dt) {
  energy_ = energy; mood_ = mood; if (hidden) return;
  for (auto& f : fans_) {
    f.next -= dt; f.joy = maxf(f.joy - dt, 0); float heat = calm ? (f.seat % 4 ? 0.1f : 0.5f) : sat(energy * (0.72f + 0.42f * mood * float(f.side)) + (f.joy > 0 ? 0.45f : 0)); if (arena().scene.seats[size_t(f.seat)].calm) heat = 0.1f; bool busy = f.a.playing() && !f.a.playing()->loop();
    if (busy ? f.a.finished() : f.next <= 0 || (heat - f.hot > 0.28f && f.next < 5.8f && r_.f() < dt * 4)) choose(f, heat);
    f.a.jaw = f.talks ? 0.55f * fabsf(sinf(f.a.time * 8.5f)) * sat(sinf(f.a.time * 1.9f + float(f.seat)) + 0.5f) : 0; f.a.lookAt = focus + vec3{0, 0.2f, 0}; float s = still; f.a.updateAt(f.a.time + dt * f.a.speed * (1 - 0.92f * s), dt);
  }
}
void Crowd::wince(int side, float chance) { for (auto& f : fans_) if (f.side == side && !f.woman && arena().scene.seats[size_t(f.seat)].kind == SEAT_STAND && r_.f() < chance) { f.a.again(cc(r_.i(2) ? "wince_1" : "wince_2"), 0.18f, 0, r_.range(0.85f, 1.15f)); f.joy = 0; f.talks = false; f.a.face = FACE_HURT; f.a.faceK = r_.range(0.7f, 1.0f); } else if (f.side == -side) f.joy = 2.2f; }
void Crowd::cheer(int side, float s) { for (auto& f : fans_) if (side == 0 || f.side == side) { f.joy = s * r_.range(0.7f, 1.3f); f.next = minf(f.next, r_.range(0, 0.5f)); } }
void Crowd::shove(vec3 at) { for (int n = 0; n < 2; n++) { Fan* b = nullptr; float best = 2.6f; for (auto& f : fans_) { if (arena().scene.seats[size_t(f.seat)].kind != SEAT_STAND || (f.a.playing() && !f.a.playing()->loop())) continue; float d = length(flat(f.a.pos - at)); if (d < best) { best = d; b = &f; } } if (b) b->a.again(cc("shove_1"), 0.08f, 0, 1.15f); } }
vec3 Crowd::voiceAt(int side) { for (int k = 0; k < 12 && !fans_.empty(); k++) { Fan& f = fans_[size_t(r_.i(size()))]; if (side == 0 || f.side == side) return f.a.pos + vec3{0, 1.6f, 0}; } return {side < 0 ? -5.5f : 5.5f, 1.6f, 1}; }
bool inTheWay(vec3 who, vec3 eye, vec3 target) { const vec3 d = flat(target - eye), q = flat(who - eye); const float len = length(d); const vec3 u = normalize(d); const float along = dot(q, u), off = length(q - u * along); return (along < len - 0.3f && along > -0.6f && off < 0.75f + 0.2f * maxf(along, 0)) || length(q) < 0.9f; }
void Crowd::submit(gfx::Frame& out, vec3 eye, vec3 target) {
  if (hidden) return; int key = 100;
  for (auto& f : fans_) { key++; const float want = inTheWay(f.a.pos, eye, target) ? 0.0f : 1.0f; f.a.fade = out.cut || atOnce ? want : f.a.fade + (want - f.a.fade) * 0.16f; f.a.submit(out, key); }
}
}  // namespace game
