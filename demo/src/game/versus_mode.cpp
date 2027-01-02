// Versus: two players on one couch, or one against the computer. Picking a fighter, face to face, the fight, and who won.
// The rules are in fight/versus.h, who can be picked is in roster.cpp, the screens are in hud_versus.cpp.
#include <algorithm>
#include "game/game.h"
#include "game/hud_parts.h"
#include "game/library.h"
#include "game/roster.h"
#include "platform/platform.h"

namespace game {
using namespace fight;
namespace {
constexpr float APART = 0.80f, DEPTH = 0.55f;                     // where the two stand while they are looked at: to each side of the middle, and how far back
const vec3 EYE{-4.85f, 1.00f, 0}, AT{DEPTH, 0.86f, 0};
vec3 place(int side) { return {DEPTH, 0, side ? APART : -APART}; }
float facing(int side) { return -90 * DEG + (side ? -0.30f : 0.30f); }                     // toward the camera, and a little toward each other
vec3 tint(int side) { return side ? vec3{0.42f, 0.80f, 1.0f} : vec3{1.0f, 0.66f, 0.30f}; }
vec2 stickOf(const PadState& p) {
  vec2 s{p.lx, p.ly}; const float l = length(s); s = l > 0.18f ? s * (minf((l - 0.18f) / 0.74f, 1) / l) : vec2{};
  if (p.buttons & BTN_UP) s.y = 1; if (p.buttons & BTN_DOWN) s.y = -1; if (p.buttons & BTN_LEFT) s.x = -1; if (p.buttons & BTN_RIGHT) s.x = 1; return s;
}
}

bool Game::versusMode() const { return mode == Mode::Select || mode == Mode::FaceOff || mode == Mode::Match || mode == Mode::Result || mode == Mode::Where; }
const Entry& Game::who(int side) const { return kRoster[screen_.side[side].at]; }

// ---------------------------------------------------------------- people come and go: only so many of them fit in memory
void Game::seat(int i, int roster) {
  if (!duel_.cast(i, lookOf(roster))) { logf("%s has no body here", kRoster[roster].id); roster = rosterIndex(i ? "truck" : "boone"); screen_.side[i].at = roster; duel_.cast(i, lookOf(roster)); }      // somebody always stands there
  const std::string id = kRoster[roster].id; screen_.side[i].cast = roster; auto it = std::find(guests_.begin(), guests_.end(), id); if (it != guests_.end()) guests_.erase(it); guests_.push_back(id);
  for (size_t k = 0; int(guests_.size()) > keep && k < guests_.size();) { const std::string g = guests_[k]; if (g == "boone" || g == "truck" || g == duel_.look[0].id || g == duel_.look[1].id) { k++; continue; } release(g.c_str()); guests_.erase(guests_.begin() + long(k)); }
  // two of the same: the second one a shade cooler, so that nobody loses himself
  const bool twins = duel_.look[0].id == duel_.look[1].id; duel_.a[0].tint = {1, 1, 1}; duel_.a[1].tint = {twins ? -1.0f : 1.0f, 1, 1};      // two of the same: the second one in other colours
}
void Game::pose(int i, bool hello) {
  Actor& a = duel_.a[i]; if (!a.ok()) return; a.pos = place(i); a.yaw = facing(i); a.vel = {}; a.plant = 0; a.hold = false; a.sink = 0; a.bend = {}; a.look = 0.45f; a.watching = nullptr; a.lookAt = EYE + vec3{0, 0.5f, 0}; a.face = duel_.look[i].temper; a.sweat = 0; a.dust = 0.3f; for (float& k : a.fistK) k = 0;
  const Clip* c = hello ? duel_.own(i, "taunt", "stance") : duel_.own(i, "stance"); a.again(c, 0.15f); a.snap();
}

void Game::studio(gfx::Frame& f) {                                // two lamps for the two of them, and a coloured one behind each: the lot is still there, only further away
  auto lamp = [&](vec3 from, vec3 at, vec3 color, float level, float width) { if (int(f.lights.size()) >= gfx::MAX_LIGHTS) return; gfx::Light l; l.pos = from; l.dir = normalize(at - from); l.color = color; l.power = level * (dot(from - at, from - at) + 0.4f); l.width = width; l.gap = 0.5f; l.shadow = false; f.lights.push_back(l); };
  for (int i = 0; i < 2; i++) { const Actor& a = duel_.a[i]; if (!a.ok() || a.fade < 0.02f) continue; const float s = i ? 1.0f : -1.0f; const vec3 c = a.chest(), h = party_.on() ? vec3{c.x, maxf(c.y, 1.35f), c.z} : a.pos + vec3{0, 1.35f, 0}; lamp(h + vec3{-2.3f, 1.05f, -0.75f * s}, h, {1.0f, 0.90f, 0.76f}, 1.15f, 1.6f); lamp(h + vec3{1.5f, 0.95f, 1.25f * s}, h, tint(i), 1.6f, 1.6f); if (bare) { lamp(h + vec3{1.5f, 0.95f, -1.25f * s}, h, tint(1 - i), 1.6f, 1.6f); break; } }
}

// Some of them give light: a coloured pool that goes where they go, over the ground, the other one and the people in front.
void Game::shine(gfx::Frame& f) {
  static const struct { const char* id; int bone; vec3 off, one, two; float reach, drift, flicker; } kShine[] = {                 // it wanders from one colour to the other
    {"tizon", B_SPINE2, {0, 0.05f, 0.30f}, {1.55f, 0.46f, 0.09f}, {1.25f, 0.30f, 0.05f}, 3.0f, 1.7f, 0.30f},
    {"pumpjack", B_HEAD, {0, -0.10f, 0.55f}, {1.50f, 1.08f, 0.58f}, {1.50f, 1.08f, 0.58f}, 3.2f, 0, 0.10f},
    {"marfa", B_SPINE2, {0, 0.02f, 0.10f}, {1.50f, 0.92f, 0.42f}, {0.52f, 0.84f, 1.60f}, 3.4f, 0.33f, 0.16f},
  };
  for (int i = 0; i < 2; i++) { const Actor& a = duel_.a[i]; if (!a.ok() || a.bones.empty() || a.fade < 0.02f) continue; for (auto& s : kShine) if (duel_.look[i].id == s.id) {
    gfx::Glow g; g.pos = a.bone(s.bone) + rotate(yawQuat(a.yaw), s.off) * a.scale; g.radius = s.reach; g.own = i; const float turn = s.drift > 0 ? 0.5f + 0.5f * noise1(time_ * s.drift, 40 + i) : 0, live = 1 + s.flicker * (0.65f * noise1(time_ * 7.3f, 50 + i) + 0.35f * noise1(time_ * 17, 60 + i));
    g.color = lerp(s.one, s.two, turn) * (live * a.fade * maxf(a.glow, 0)); f.glows.insert(f.glows.begin(), g);      // in front: if there are too many, a bulb far away goes without
  } }
}

// ---------------------------------------------------------------- the fighter screen
void Game::selectScene() {
  stage(); duelOn_ = false; crowd_.reset(); energy_ = 0.34f; mood_ = 0; for (Actor* a : {&cast_.lonnie, &cast_.ofelia, &cast_.wyatt}) a->fade = 0; says_.clear(); startT_ = -1; hud_.clear();
  FighterScreen& s = screen_; s.turn = 0; s.side[0].here = true; s.side[1].here = s.two; for (int i = 0; i < 2; i++) { Picker& p = s.side[i]; p.ready = false; p.shown = 0; p.rest = 9; p.cast = duel_.a[i].ok() ? rosterIndex(duel_.look[i].id.c_str()) : -1; if (!available(p.at)) p.at = rosterIndex(i ? "truck" : "boone"); duel_.a[i].fade = 1; if (p.cast >= 0) pose(i, false); }
  director.start(&rig, &voice_); director.setFade(0); director.cut([](gfx::Camera& c, float t) { c.eye = EYE + vec3{0.05f * sinf(t * 0.23f), 0.02f * sinf(t * 0.31f), 0.10f * sinf(t * 0.17f)}; c.at = AT; c.fov = 30 * DEG; c.focus = DEPTH - EYE.x; c.aperture = 0.004f; }, 0.4f).fade(1, 0.5f).wait(1e6f);
}

void Game::stepSelect(const PadState* pad, const u32* pressed, float dt) {
  FighterScreen& s = screen_; s.level = level;
  if (!s.two && pad[1].connected && pressed[1]) { s.two = true; s.side[1].here = true; s.side[1].ready = false; s.turn = 0; aud::play2d("ui_pick"); hud_.toast("Player 2 is in", 1.6f); if (startT_ >= 0) startT_ = -1; }
  if (s.two && !pad[1].connected) { s.two = false; s.side[1].here = s.side[1].ready = false; if (s.side[0].ready) s.turn = 1; }
  // ---- the figures: when a cursor has rested on somebody for a moment, he walks in. His pictures are read while the old one fades out
  for (int i = 0; i < 2; i++) {
    Picker& p = s.side[i]; Actor& a = duel_.a[i]; p.rest += dt; const bool other = p.cast != p.at; if (!other) { p.shown += dt; a.fade = hud_.still ? 1.0f : minf(a.fade + dt * 5, 1); if (a.ok() && a.finished()) a.play(duel_.own(i, "stance"), 0.35f); continue; }
    p.shown = 0; a.fade = maxf(a.fade - dt * 8, 0); if (p.rest < 0.14f) continue; if (hud_.still || (fetch(kRoster[p.at].id) && a.fade <= 0)) { seat(i, p.at); duel_.a[i].fade = 0; pose(i, true); }
  }
  // ---- the players
  for (int i = 0; i < 2; i++) { Picker& p = s.side[i]; if (!p.ready) p.hello = 0; if (p.hello <= 0 || (p.hello -= dt) > 0) continue; if (p.cast != p.at) { p.hello = 0.05f; continue; } aud::play2d((std::string("taunt_") + kRoster[p.at].id).c_str(), 0.7f); duel_.a[i].again(duel_.own(i, "taunt", "stance"), 0.2f); }
  if (startT_ >= 0) {                                             // both are chosen: the second one gets to answer too, unless somebody can't wait
    const u32 k = pressed[0] | (s.two ? pressed[1] : 0); startT_ += dt; if ((k & BTN_CROSS) && startT_ > 0.2f) startT_ = 99;
    if (startT_ > 2.1f && s.side[0].cast == s.side[0].at && s.side[1].cast == s.side[1].at) go(Mode::Where); else if (k & BTN_CIRCLE) { startT_ = -1; s.side[1].ready = false; if (s.two) s.side[0].ready = false; else s.turn = 1; aud::play2d("ui_back"); } return;
  }
  auto pick = [&](int i) { Picker& p = s.side[i]; if (p.ready) return; p.ready = true; p.hello = 0.7f; aud::play2d("ui_pick"); says_.clear(); say(std::string("vs_name_") + kRoster[p.at].id); if (!s.two && i == 0) s.turn = 1; if (s.side[0].ready && s.side[1].ready) startT_ = 0; };      // Lonnie calls his name, and then he answers
  std::vector<int> row; for (int i = 0; i < kRosterSize; i++) if (available(i)) row.push_back(i);
  auto move = [&](int i, int d) { if (!d || s.side[i].ready || row.empty()) return; const long at = std::find(row.begin(), row.end(), s.side[i].at) - row.begin(), n = long(row.size()); s.side[i].at = row[size_t((at + d + n) % n)]; s.side[i].rest = 0; aud::play2d("ui_move"); };
  for (int q = 0; q < (s.two ? 2 : 1); q++) {
    const PadState& p = pad[q]; const u32 k = pressed[q] | (p.tapX >= 0 && inside(hud_.back, p.tapX, p.tapY) ? u32(BTN_CIRCLE) : 0u); const int i = s.two ? q : s.turn; Picker& me = s.side[i];
    int d = k & BTN_RIGHT ? 1 : k & BTN_LEFT ? -1 : 0; const int v = p.lx > 0.55f ? 1 : p.lx < -0.55f ? -1 : 0; if (v && v == me.lastDir) { me.held += dt; if (me.held > 0.34f) { me.held -= 0.11f; d = v; } } else { if (v) d = v; me.held = 0; } me.lastDir = v; move(i, d);
    if (p.tapX >= 0) {
      if (inside(hud_.go, p.tapX, p.tapY)) { pick(i); continue; } if (inside(hud_.chips[0], p.tapX, p.tapY)) { nextLevel(); continue; } bool hit = false;
      for (int r : row) if (size_t(r) < hud_.tiles.size() && inside(hud_.tiles[size_t(r)], p.tapX, p.tapY)) { hit = true; if (me.at == r && me.rest > 0.25f) pick(i); else if (me.at != r) { me.at = r; me.rest = 0; aud::play2d("ui_move"); } } if (hit) continue; }
    if (k & BTN_CROSS) pick(i); if ((k & BTN_SQUARE) && !s.two) nextLevel();
    if (k & BTN_CIRCLE) { aud::play2d("ui_back"); if (me.ready) me.ready = false; else if (!s.two && s.turn) { s.turn = 0; s.side[0].ready = false; } else if (q) { s.two = false; s.side[1].here = s.side[1].ready = false; s.turn = s.side[0].ready ? 1 : 0; } else { go(Mode::Title); return; } }
  }
}
void Game::nextLevel() { level = (level + 1) % 3; aud::play2d("ui_move"); settings(true); }

void Game::say(const std::string& id) { says_.push_back(id); }      // Lonnie says one thing after another. "@group" for any line of a group
void Game::calls() { while (!says_.empty() && !voice_.talking("lonnie")) { const std::string id = says_.front(); says_.erase(says_.begin()); if (id[0] == '@' ? voice_.group(id.c_str() + 1, 0, 9) : voice_.say(id.c_str(), 9)) return; } }

// ---------------------------------------------------------------- face to face
void Game::faceOff() {
  stage(); duelOn_ = false; energy_ = 0.75f; for (Actor* a : {&cast_.lonnie, &cast_.ofelia, &cast_.wyatt}) a->fade = 0; says_.clear(); hud_.clear();
  for (int i = 0; i < 2; i++) { Picker& p = screen_.side[i]; if (p.cast != p.at) seat(i, p.at); duel_.a[i].fade = 1; pose(i, false); duel_.a[i].yaw = facing(i) + (i ? -0.42f : 0.42f); duel_.a[i].snap(); duel_.a[i].watching = &duel_.a[1 - i]; duel_.a[i].look = 0.7f; duel_.a[i].face = FACE_ANGRY; hud_.names[i] = nameOf(p.at); } { const Place& p = placeAt(arena().place); hud_.here[0] = p.title; hud_.here[1] = p.where; }
  duel_.pairUp(0); aud::play2d("versus_sting", 1); crowd_.cheer(0, 5); aud::play2d("crowd_roar", 0.6f); say(std::string("vs_name_") + who(0).id); say("vs_versus"); say(std::string("vs_name_") + who(1).id);
  director.start(&rig, &voice_); director.setFade(0); director.cut([](gfx::Camera& c, float t) { const float k = 1 - expf(-t * 1.1f); c.eye = lerp(EYE, vec3{-3.55f, 0.62f, 0}, k); c.at = lerp(AT, vec3{DEPTH, 1.06f, 0}, k); c.fov = lerpf(32, 30, k) * DEG; c.focus = DEPTH - c.eye.x; c.aperture = 0.0045f; }, 0.7f).fade(1, 0.25f).wait(3.0f).fade(0, 0.30f).act([this] { startMatch(); });
}

// ---------------------------------------------------------------- the fight
void Game::startMatch() {
  party_.end();
  mode = Mode::Match; modeT = 0; paused = false; director.stop(); director.setFade(0); stage(); clearRing(); crowd_.reset(); voice_.reset(); fx_.clear(); hud_.clear(); says_.clear(); over_ = 0; pace_.reset(); latched_ = latched2_ = 0; for (float* v : {hurtOf_, lowOf_}) v[0] = v[1] = 0;
  fight::Card c; const u32 luck = u32(seed++ * 7919 + 13); for (int i = 0; i < 2; i++) { Picker& p = screen_.side[i]; if (p.cast != p.at) seat(i, p.at); const int st = styleIndex(kRoster[p.at].id); c.style[i] = st < 0 ? i : st; hud_.names[i] = nameOf(p.at); duel_.a[i].fade = 1; duel_.a[i].watching = nullptr; human_[i] = !demo && (i == 0 || screen_.two); }
  c.seed = luck; match = fight::Versus(); match.begin(c); if (special) match.heat[0] = match.heat[1] = 1; static const float skill[3] = {0.19f, 0.50f, 0.88f}; for (int i = 0; i < 2; i++) brain_[i].begin(i, demo ? 0.6f : skill[level], luck * 31 + u32(i) * 977 + 5);
  duelOn_ = true; duel_.reset(match); blood_.begin(duel_.a, bleeds(0), bleeds(1), luck); if (gore > 0) blood_.start(gore); matchBefore = match; rig.startFight(duel_, match, true); roundCall(); breaths(true);
}
void Game::roundCall() { char s[24]; snprintf(s, sizeof s, "ROUND %d", match.round); hud_.call(s, "", 1.25f); snprintf(s, sizeof s, "vs_round_%d", match.round); say(s); }

// Each of them breathes with his own lungs.
void Game::breaths(bool on) {
  for (int i = 0; i < 2; i++) { if (hVs_[i]) aud::stop(hVs_[i], 0.3f); hVs_[i] = 0; if (!on) continue; hVs_[i] = aud::loop((std::string("breath_") + who(i).id).c_str(), {}, 0); if (!hVs_[i]) hVs_[i] = aud::loop(who(i).big ? "breath_truck" : "breath_hard", {}, 0); }
}

Keys Game::keysOf(int i, const PadState& pad, u32 pressed) {
  Keys k; k.move = rig.toWorld(stickOf(pad)); k.guard = pad.buttons & BTN_R2; k.low = pad.buttons & BTN_L2 || (pad.touch && pad.ly < -0.55f && fabsf(pad.lx) < 0.65f);      // a phone has no button for it: the stick pulled down
  static const struct { u32 b, k; } map[] = {{BTN_SQUARE, KEY_LEFT}, {BTN_TRIANGLE, KEY_RIGHT}, {BTN_R1, KEY_KICK}, {BTN_CROSS, KEY_SHOOT}, {BTN_CIRCLE, KEY_SLIP}, {BTN_L1, KEY_SIGNATURE}}; for (auto& m : map) if (pressed & m.b) k.press |= m.k;
  const vec2 r{pad.rx, pad.ry}; const float l = length(r); if (l < 0.35f) flick_[i] = false; else if (l > 0.60f && !flick_[i]) { flick_[i] = true; const vec3 w = rig.toWorld(r), right = cross(yawDir(match.f[i].yaw), {0, 1, 0}); const float s = dot(w, right); k.press |= fabsf(s) < 0.45f * l ? KEY_SLIP : s > 0 ? KEY_SLIP_RIGHT : KEY_SLIP_LEFT; if (fabsf(s) < 0.45f * l) k.move = {}; }
  return k;
}

void Game::stepMatch(const PadState* pad, float dt) {
  u32 press[2] = {latched_, latched2_};
  if (modeT < 1.0f && match.round == 1 && match.tick == 0) duel_.update(matchBefore, match, 1, dt, dt); else {
    const float gone = pace_.run(dt, match, [&] {
      matchBefore = match; Keys k[2]; for (int i = 0; i < 2; i++) { k[i] = human_[i] ? keysOf(i, pad[i], press[i]) : brain_[i].think(match); press[i] = 0; } latched_ = latched2_ = 0;
      match.step(k[0], k[1]); const int n = match.numEv; for (int e = 0; e < n; e++) matchEvent(match.ev[e]); return match.phase != PH_BREAK; });
    duel_.update(matchBefore, match, pace_.alpha, gone, dt);
  }
  energy_ = match.energy; mood_ = match.mood; idleT_ -= dt; if (idleT_ <= 0 && match.phase == PH_FIGHT) { idleT_ = rng_.range(5, 10); const int up = rng_.i(2); if (!voice_.talking("lonnie") && !(rng_.f() < 0.6f && voice_.group((std::string("vs_go_") + who(up).id).c_str(), 0, 2)) && arena().place == LOT && !voice_.group("vs_lot", 0, 2)) voice_.say(rng_.f() < 0.5f ? "cr_12" : "cr_08", 2); }      // somebody hollers his name
  noiseT_ -= dt; if (noiseT_ <= 0) { noiseT_ = rng_.range(5, 13); if (arena().place == LOT) aud::play("can_open", crowd_.voiceAt(0), 0.6f, rng_.range(0.94f, 1.06f)); }
  if (match.phase == PH_BREAK) {                                 // between rounds: who took it, and on with the next
    over_ += dt; director.setFade(maxf(1 - (over_ - 0.6f) * 2.4f, 0)); if (over_ > 3.4f || (over_ > 1.4f && ((latched_ | latched2_) & BTN_CROSS))) { over_ = 0; match.nextRound(); matchBefore = match; const float sw = duel_.sweatK; duel_.reset(match); duel_.sweatK = sw; blood_.corner(); pace_.reset(); rig.startFight(duel_, match, true); director.setFade(0); latched_ = latched2_ = 0; roundCall(); }
  } else if (match.phase == PH_OVER) { over_ += dt; if (over_ > 1.7f) go(Mode::Result); } else director.setFade(minf(director.dark() + dt * 2.2f, 1));
}

bool Game::bleeds(int i) const { return !who(i).beast && who(i).gore == GORE_BLOOD; }      // nobody bleeds who was never made of blood
void Game::matchEvent(const Event& e) {
  duel_.event(e, match); blood_.event(e, match); const int w = e.who, o = 1 - w; Actor &A = duel_.a[w], &V = duel_.a[o]; const vec3 dir = yawDir(A.yaw); const float p = e.power; const Entry &me = who(w), &him = who(o);
  auto rum = [&](int side, float lo, float hi, int ms) { if (rumble_ && human_[side]) plat::rumble2(side, lo, hi, ms); }; auto both = [&](float lo, float hi, int ms) { rum(0, lo, hi, ms); rum(1, lo, hi, ms); };
  auto snd = [](const char* own, const char* spare, vec3 at, float g) { if (!aud::play(own, at, g)) aud::play(spare, at, g); };
  auto voice = [&](const char* kind, int side, float g) { const Entry& x = who(side); const std::string own = std::string(kind) + "_" + x.id, spare = std::string(kind) + (x.big ? "_truck" : "_boone"); snd(own.c_str(), spare.c_str(), duel_.a[side].headCenter(), g); };
  // What comes off a creature when it is hit. For blood see gore.cpp.
  auto flies = [&](int side, vec3 at, vec3 d, float k, int n) { const Entry& x = who(side); if (x.gore != GORE_BLOOD) { static const vec3 col[] = {{}, {1.0f, 0.36f, 0.08f}, {1.0f, 0.78f, 0.42f}, {0.55f, 0.78f, 1.0f}}; fx_.glints(at, d, k, n * 2, col[x.gore], x.gore == GORE_SPARKS ? 1.0f : x.gore == GORE_EMBERS ? -0.12f : -0.02f); } else fx_.puff(at, d, k); };
  switch (e.type) {
    case E_BELL: aud::play("bell", cast_.lonnie.headCenter(), 1); crowd_.cheer(0, 3); hud_.call("FIGHT", "", 0.75f); says_.clear(); say("@vs_fight"); break;
    case E_ROUND_END: aud::play("bell", cast_.lonnie.headCenter(), 1); aud::play2d("crowd_cheer", 0.7f); break;
    case E_TEN_SECONDS: aud::play("phone_beep", cast_.lonnie.headCenter(), 0.8f); voice_.group("coach_ten", 30, 5); break;
    case E_SWING: { const bool kick = e.move == MV_LOW_KICK || e.move == MV_BODY_KICK || e.move == MV_HIGH_KICK, big = kick || e.move == MV_OVERHAND || e.move == MV_HOOK || e.move == MV_RIGHT || e.move == MV_UPPER; aud::play(big ? "swing_heavy" : "swing_light", A.chest(), big ? 0.9f : 0.7f); if (big && rng_.f() < 0.6f) voice("effort", w, 0.8f); break; }
    case E_TELL: { const vec3 f = A.footPos(1); aud::play("crunch", f, 0.35f + 0.6f * p); fx_.gravel(f, dir * -0.7f, 6 + int(8 * p)); break; }
    case E_HIT: case E_BLOCK: {
      const bool block = e.type == E_BLOCK, body = (e.move == MV_BODY_L || e.move == MV_BODY_R || e.move == MV_BODY_KICK || e.move == MV_KNEE || match.f[o].hurt == HURT_BODY) && e.move != MV_LOW_KICK, leg = e.move == MV_LOW_KICK, big = p > 0.6f; const vec3 at = leg ? lerp(V.bone(B_L_THIGH), V.bone(B_L_CALF), 0.6f) : body ? V.chest() - dir * 0.15f - vec3{0, 0.12f, 0} : V.headCenter() - dir * 0.10f;
      const char* spare = block ? "punch_guard" : body || leg ? "punch_body" : big ? "punch_heavy" : "punch_light"; const char* own = block ? "punch_guard" : e.move == MV_LOW_KICK ? "kick_leg" : e.move == MV_BODY_KICK ? "kick_body" : e.move == MV_HIGH_KICK ? "kick_head" : e.move == MV_KNEE ? "knee" : spare; snd(own, spare, at, 0.7f + 0.5f * p); if (!block && rng_.f() < 0.30f + p) voice("hurt", o, 0.7f + 0.3f * p);
      if (him.beast) fx_.drops(at, dir * 0.8f, p, block ? 2 : 6 + int(8 * p), false); if (him.beast || block) fx_.flash(at - dir * 0.09f, block ? 0.045f : 0.075f + 0.055f * p, block ? 0.35f : 0.7f + 0.5f * p); if (him.beast && !block && !leg) fx_.mist(at, dir, p);
      if (!block && !body && !leg) { if (!bleeds(o) && (p > 0.8f || (big && match.f[o].head > 0.30f) || him.gore != GORE_BLOOD)) flies(o, at, normalize(dir + rotate(yawQuat(A.yaw), {float(e.dir) * -0.7f, 0.1f, 0})), p, 5 + int(14 * p)); } else if (!block && him.gore != GORE_BLOOD) flies(o, at, dir, p, 4 + int(8 * p));
      rig.shake((block ? 0.20f : 0.34f) + (block ? 0.22f : 0.46f) * p); rig.kick(dir * (block ? 0.010f : 0.016f + 0.026f * p)); if (big && !block) rig.punch(p > 0.8f ? 1.0f : 0.6f); rum(o, 0.35f + 0.65f * p, 0.4f + 0.4f * p, 90 + int(220 * p)); rum(w, 0.10f + 0.25f * p, 0.30f + 0.3f * p, 60); if (!block) hurtOf_[o] = minf(hurtOf_[o] + 0.18f + 0.55f * p, 1);
      if (big && !block) { aud::play2d("crowd_ooh", 0.7f); crowd_.wince(o ? -1 : 1, 0.6f); fx_.dust(V.pos, dir * 0.4f, 0.8f, 5); } break; }
    case E_WHIFF: aud::play("cloth", A.chest(), 0.5f); break;
    case E_SLIPPED: aud::play2d("crowd_gasp", 0.45f); fx_.dust(A.pos, yawDir(match.f[w].yaw) * 0.4f, 0.6f, 4); rum(w, 0.1f, 0.4f, 70); break;
    case E_LAUGH: voice("taunt", w, 0.9f); if (rng_.f() < 0.5f) aud::play2d("crowd_laugh", 0.5f); break;
    case E_SHOVE: aud::play("shove", A.chest(), 1); crowd_.shove(A.pos); rig.shake(0.3f); rum(w, 0.5f, 0.3f, 160); if (arena().place == LOT && rng_.f() < 0.4f) voice_.say("cr_05", 4); break;
    case E_SHOT: voice("effort", w, 1); aud::play("scuff", A.pos, 0.9f); fx_.dust(A.pos, dir * 0.6f, 0.9f, 6); break;
    case E_LAND: { vec3 at = duel_.a[w].bone(B_SPINE); at.y = 0; const bool slam = match.f[w].state == P_SLAM || match.f[w].state == P_SIGNATURE; snd(slam ? "slam" : "bodyfall_heavy", "bodyfall_heavy", at, 1); const float big = (him.big || me.big ? 1.3f : 1.0f) * (slam ? 1.25f : 1.0f); fx_.dust(at, {}, 1.6f * big, 24); fx_.gravel(at, {}, 14); gfx::groundMark(at.x, at.z, 0.55f, 0.95f, match.anchorYaw, {0, 0.8f, 0, 0}, 0, rng_.range(0, 40)); rig.shake(minf(0.85f * big, 1.2f)); rig.punch(0.8f); rig.kick({0, -0.05f * big, 0}); both(1, 0.6f, 300); aud::play2d("crowd_cheer", 0.9f); crowd_.cheer(o ? -1 : 1, 4); voice("hurt", w, 0.9f); hurtOf_[w] = minf(hurtOf_[w] + 0.5f, 1); break; }
    case E_STUFFED: aud::play("grab", V.chest(), 1); voice("grunt", w, 0.9f); rig.shake(0.45f); both(0.6f, 0.2f, 180); aud::play2d("crowd_ooh", 0.6f); break;
    case E_CHOKE: voice("hurt", match.top, 0.7f); break;
    case E_SQUEEZE: aud::play("cloth", A.chest(), 0.7f); rum(match.top, 0.5f, 0.1f, 180); break;
    case E_CHOKE_OUT: aud::play("shove", A.chest(), 0.9f); voice("effort", w, 0.9f); aud::play("scuff", A.pos, 1); rig.shake(0.4f); break;
    case E_CLINCH: aud::play("grab", A.chest(), 0.8f); both(0.3f, 0.1f, 110); break; case E_CLINCH_OUT: aud::play("shove", A.chest(), 0.7f); break;
    case E_MOUNT: aud::play("scuff", A.pos, 0.8f); break;
    case E_BUCK: voice("effort", w, 1); aud::play("scuff", A.pos, 1); fx_.dust(A.bone(B_L_FOOT), {}, 1.0f, 8); rig.shake(0.32f); both(0.5f, 0.3f, 180); break;
    case E_SAVE: aud::play("scuff", A.pos, 0.9f); fx_.dust(A.bone(e.dir < 0 ? B_L_HAND : B_R_HAND), {}, 0.6f, 4); break;
    case E_THROWN: aud::play("bodyfall", A.pos, 1); fx_.dust(A.bone(B_PELVIS), {}, 1.3f, 14); rig.shake(0.55f); both(0.7f, 0.4f, 220); aud::play2d("crowd_ooh", 0.7f); break;
    case E_GETUP: aud::play("scuff", A.pos, 0.8f); break;
    case E_ELBOW: { const vec3 h = V.headCenter(), s = rotate(yawQuat(match.anchorYaw), {e.dir < 0 ? 0.05f : -0.05f, 0, 0}); if (p <= 0.02f) { aud::play("cloth", h, 0.6f); break; } aud::play("elbow", h, 0.8f + 0.4f * p); fx_.flash(h + vec3{0, 0.10f, 0} - s, 0.050f + 0.030f * p, 0.7f + 0.4f * p); if (him.beast) fx_.mist(h + vec3{0, 0.1f, 0}, normalize(s), p); rig.kick(vec3{0, -0.020f, 0} + s * (0.3f + 0.3f * p)); if (p > 0.8f) rig.punch(0.5f); if (!bleeds(o)) flies(o, h + vec3{0, 0.1f, 0}, normalize(s * 9.0f + vec3{0, 0.8f, 0}), p, 6 + int(8 * p)); rig.shake(0.30f + 0.34f * p); rum(o, 0.4f + 0.4f * p, 0.4f, 90); rum(w, 0.2f, 0.3f, 60); hurtOf_[o] = minf(hurtOf_[o] + 0.25f + 0.4f * p, 1); if (rng_.f() < 0.45f) voice("hurt", o, 0.8f); break; }
    case E_TAP: { const vec3 h = A.bone(B_R_HAND); aud::play("slap_gravel", h, 1); fx_.dust({h.x, 0.02f, h.z}, {}, 0.6f, 4); break; }
    case E_PEEL: aud::play("cloth", A.chest(), 0.45f + 0.3f * p); if (rng_.f() < 0.22f) voice("effort", w, 0.6f); rum(w, 0.12f, 0.30f, 45); break;
    case E_CHOKED: aud::play2d("crowd_ooh", 0.8f); break;
    case E_COMBO: { const Combo& c = match.style[w]->combo[e.dir < 0 || e.dir > 3 ? 0 : e.dir]; if (c.name) hud_.landed(w, c.name); aud::play2d("combo", 0.9f); crowd_.cheer(w ? -1 : 1, 2); if (!voice_.talking("lonnie")) voice_.group("vs_combo", 9, 5); break; }
    case E_HEAT: aud::play2d("heat_ready", 0.9f); rum(w, 0.2f, 0.5f, 120); break;
    case E_SIGNATURE: { const std::string s = std::string("sig_") + me.id; if (!aud::play(s.c_str(), A.chest(), 1)) voice("effort", w, 1); hud_.landed(w, match.style[w]->sig.name); aud::play2d("crowd_gasp", 0.8f); rig.punch(0.5f); rum(w, 0.4f, 0.6f, 160); if (me.gore != GORE_BLOOD) flies(w, A.chest(), {0, 0.5f, 0}, 1, 14); else for (int h : {B_L_HAND, B_R_HAND}) fx_.flash(A.bone(h), 0.08f, 0.9f); voice_.group("vs_sig", 6, 6); break; }
    case E_DOWN: { vec3 at = A.pos; snd("crowd_down", "crowd_ooh", at, 1); aud::play2d("crowd_ooh", 1); aud::play("bodyfall", at, 0.9f); fx_.dust(at, dir * -0.5f, 1.2f, 12); rig.shake(0.7f); rig.punch(1); hud_.call("DOWN", hud_.names[w].c_str(), 1.2f, o); crowd_.cheer(o ? -1 : 1, 5); rum(w, 1, 0.8f, 420); rum(o, 0.4f, 0.6f, 160); hurtOf_[w] = 1; break; }
    case E_COUNT: { char s[24]; snprintf(s, sizeof s, "vs_count_%d", e.dir); says_.clear(); voice_.say(s, 9); aud::play2d("crowd_count", 0.5f + 0.05f * float(e.dir)); break; }
    case E_RISE: says_.clear(); say("@vs_up"); crowd_.cheer(w ? -1 : 1, 3); aud::play2d("crowd_cheer", 0.8f); break;
    case E_BREAK_UP: say("@vs_break"); hud_.call("BREAK", "", 0.8f); break;
    case E_KO: aud::play2d("crowd_roar", 1); crowd_.cheer(0, 6); both(1, 1, 500); rig.shake(0.9f); break;
    case E_OVER: {
      aud::play("bell", cast_.lonnie.headCenter(), 1); says_.clear(); const Ending x = match.ending; const char* big = x == END_KO ? "KNOCKOUT" : x == END_STOPPED ? "IT'S OVER" : x == END_TAP ? "HE TAPPED" : x == END_CHOKE ? "HE'S OUT" : x == END_DRAW ? "A DRAW" : "TIME"; hud_.call(big, "", 1.6f, match.winner); say(x == END_KO || x == END_STOPPED ? "@vs_ko" : x == END_TAP || x == END_CHOKE ? "@vs_tap" : x == END_DRAW ? "vs_draw" : "vs_decision"); aud::play2d("crowd_roar", 1); crowd_.cheer(match.winner == 1 ? -1 : match.winner == 0 ? 1 : 0, 7); break; }
    default: break;
  }
}

// ---------------------------------------------------------------- who won
void Game::resultScene() {
  duelOn_ = false; breaths(false); energy_ = 0.8f; const int w = match.winner; menu_ = Menu(); menu_.items = {"Rematch", "Another place", "Change fighters", "Main menu"}; if (w >= 0) { score_[w]++; say(std::string("vs_name_") + who(w).id); say("@vs_wins"); const std::string s = std::string("win_") + who(w).id; aud::play(s.c_str(), duel_.a[w].headCenter(), 1); }
  // Behind the cut everybody finds a new place: the winner in front, in the right half of the picture, and the other man behind him, the way the fight left him.
  const int front = w < 0 ? 0 : w; stage(); for (Actor* a : {&cast_.lonnie, &cast_.ofelia, &cast_.wyatt}) a->fade = 0;
  for (int i = 0; i < 2; i++) {
    Actor& a = duel_.a[i]; const State s = match.f[i].state; const bool lies = match.ending == END_KO || match.ending == END_STOPPED || match.ending == END_CHOKE || s == S_KO || s == S_DOWN; const bool first = i == front; a.vel = {}; a.plant = 0; a.hold = false; a.sink = 0; a.bend = {}; a.watching = nullptr; a.fitted = nullptr; a.low = a.paced = false; a.fade = 1; for (float& k : a.fistK) k = 0;      // fitted: a match that ends in a hold would leave him lying in it
    a.pos = first ? vec3{0.15f, 0, 0.62f} : w < 0 ? vec3{0.75f, 0, -0.75f} : lies ? vec3{1.75f, 0, -0.55f} : vec3{1.90f, 0, -0.62f}; a.yaw = first ? -90 * DEG - 0.12f : w < 0 ? -90 * DEG + 0.25f : lies ? 0.55f : -90 * DEG + 0.95f; a.look = first ? 0.3f : 0; a.lookAt = EYE + vec3{0, 0.4f, 0};
    if (first && w >= 0) { a.again(duel_.own(i, "win", "win_1"), 0.1f); a.face = FACE_JOY; } else if (lies && w >= 0) { a.again(duel_.own(i, "lie_back", "ko_back"), 0.1f, 99); a.face = FACE_OUT; } else { a.again(duel_.own(i, w < 0 ? "stance" : "stance_tired", "stance"), 0.1f); a.face = FACE_WORRY; } a.snap();
  }
  crowd_.cheer(0, 8); director.start(&rig, &voice_); director.setFade(0); if (w >= 0 && party_.begin({&duel_.a[w], w, likes.empty() ? who(w).id : likes, &rig, &crowd_, &fx_, arena().hour})) { duel_.a[1 - w].fade = 0; director.fade(1, 0.35f).wait(1e6f); return; }      // he has a celebration of his own
  aud::play2d("versus_win", 0.8f); director.cut([](gfx::Camera& c, float t) { const float k = 1 - expf(-t * 0.35f); c.eye = lerp(vec3{-3.55f, 0.72f, 0.50f}, vec3{-3.20f, 0.82f, -0.35f}, k); c.at = {0.15f, 1.02f, 0.02f}; c.fov = 38 * DEG; c.focus = length(vec3{0.15f, 1, 0.62f} - c.eye); c.aperture = 0.004f; }, 0.7f).fade(1, 0.35f).wait(1e6f);
}
void Game::stepResult(const PadState* pad, const u32* pressed, float dt) {
  party_.before(dt); if (party_.on()) { energy_ = party_.heat(); if (modeT > 1 && !party_.settled() && ((pressed[0] | pressed[1]) || pad[0].tapX >= 0)) { party_.skip(); return; } } if (party_.on() ? party_.since() < 0.4f || !party_.settled() : modeT < 1.2f) return; const bool two = screen_.two && length(vec2{pad[1].lx, pad[1].ly}) > length(vec2{pad[0].lx, pad[0].ly}); const int k = menu_.update(two ? pad[1] : pad[0], pressed[0] | (screen_.two ? pressed[1] : 0), dt); if (k == 0) startMatch(); else if (k == 1) go(Mode::Where); else if (k == 2) go(Mode::Select); else if (k == 3) go(Mode::Title);
}

// ---------------------------------------------------------------- how it all sounds and feels
void Game::versusAir(float dt) {
  const bool on = mode == Mode::Match; aud::focus(0); aud::crowd(mode == Mode::Select ? 0.18f : mode == Mode::Where || trip_.on ? 0.0f : energy_, on ? mood_ : 0); aud::listener(rig.cam.eye, normalize(rig.cam.at - rig.cam.eye), {0, 1, 0}); sound_.idling(0.4f); aud::gain(hMusic_, 0, 0.8f); aud::gain(hBreath_, 0, 0.3f); aud::gain(hTruck_, 0, 0.3f);
  if (!hTheme_) hTheme_ = aud::loop("versus_theme", {}, 0, false);      // on a web page it may arrive after the menu; until then the title's music goes on
  const float theme = mode == Mode::Select || mode == Mode::Where ? 0.70f : mode == Mode::Result && !(party_.on() && (party_.sings() || !party_.settled())) ? 0.35f : 0; aud::gain(hTheme_ ? hTheme_ : hTitle_, theme, 0.8f); if (hTheme_) aud::gain(hTitle_, 0, 0.8f); float most = 0;
  for (int i = 0; i < 2; i++) {
    hurtOf_[i] = maxf(hurtOf_[i] - dt * 1.1f, 0); const bool sore = on && match.phase == PH_FIGHT; lowOf_[i] += ((sore ? smoothstepf(0.34f, 0.10f, match.hp[i]) : 0) - lowOf_[i]) * damp(sore ? 3.0f : 6.0f, dt); most = maxf(most, lowOf_[i]);
    if (hVs_[i]) { const float b = duelOn_ ? duel_.strain[i] : 0; aud::move(hVs_[i], duel_.a[i].ok() && !duel_.a[i].bones.empty() ? duel_.a[i].headCenter() : vec3{}); aud::gain(hVs_[i], on ? 0.15f + 0.6f * b : 0, 0.25f); aud::pitch(hVs_[i], 0.88f + 0.26f * b); }
    const float h = on ? 1 - match.hp[i] : 0; const vec3 c = i ? vec3{0.10f, 0.75f, 0.85f} : vec3{1.0f, 0.62f, 0.18f}; const vec3 l = lerp(c, vec3{0.95f, 0.04f, 0.02f}, h * h); plat::lightbar2(i, l.x, l.y, l.z);
  }
  const float beat = beat_; beat_ += dt * lerpf(1.15f, 2.0f, most); aud::gain(hHeart_, 0.55f * most, 0.2f); aud::pitch(hHeart_, 1 + 0.25f * most);
  if (floorf(beat) != floorf(beat_) && rumble_ && !hud_.touch) for (int i = 0; i < 2; i++) if (human_[i] && lowOf_[i] > 0.25f && on) plat::rumble2(i, 0.16f * lowOf_[i], 0, 70);
}

// ---------------------------------------------------------------- tools
// The picture on his tile: head and shoulders, hands down, a lamp of each colour behind him.
void Game::portrait() {
  bare = true; Actor& a = duel_.a[0]; duel_.a[1].fade = 0; if (!a.ok()) return; const Clip* c = who(0).beast ? duel_.own(0, "stance") : clip("scene/boone_stand", "boone/stance"); if (a.playing() != c) { a.again(c, 0.1f); a.snap(); } a.yaw = -90 * DEG + 0.16f; a.look = 0.8f; a.face = duel_.look[0].temper;
  if (a.bones.empty()) return; const vec3 h = a.headCenter(); const std::string id = who(0).id;
  const vec3 room = id == "tizon" ? vec3{1.58f, 0.19f, 0.03f} : id == "jack" ? vec3{1.22f, 0.12f, 0.02f} : vec3{1, 0, 0};      // horns and antlers need room: how many times as far away, and how much higher and further aside the camera looks
  const float w = length(a.bone(B_L_ARM) - a.bone(B_R_ARM)), d = (0.95f + 2.1f * w) * room.x; gfx::Camera& k = rig.cam; k.eye = h + vec3{-d, 0.02f, 0.10f}; k.at = h + vec3{0, -0.20f * w - 0.02f + room.y, room.z}; k.fov = 21 * DEG; k.focus = d; k.aperture = 0.010f; a.lookAt = k.eye;
}
// The picture of a place: its best side, the circle empty, everybody waiting.
void Game::postcard() {
  if (!crowd_.calm) { crowd_.calm = true; crowd_.reset(); } bare = true; for (Actor& a : duel_.a) a.fade = 0; const auto& v = arena().scene.view; gfx::Camera& k = rig.cam; k.eye = v.eye; k.at = v.at; k.fov = v.fov * DEG; k.roll = 0; k.focus = 12; k.aperture = 0;
}
void Game::pickFighters(const char* one, const char* two) { const char* n[2] = {one, two}; for (int i = 0; i < 2; i++) { const int k = rosterIndex(n[i]); if (k >= 0 && available(k)) screen_.side[i].at = k; else logf("no fighter called %s", n[i]); } }
void Game::playOut() { startMatch(); for (int n = 0; n < 60 * 60 * 8 && match.phase != PH_OVER; n++) { if (match.phase == PH_BREAK) match.nextRound(); const Keys a = brain_[0].think(match), b = brain_[1].think(match); match.step(a, b); } if (winner >= 0) { match.winner = winner; if (match.ending == END_DRAW) match.ending = END_KO; } matchBefore = match; duel_.reset(match); go(Mode::Result); }
}  // namespace game
