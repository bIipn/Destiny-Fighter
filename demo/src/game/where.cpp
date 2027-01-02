// Where they fight: the players choose a place and its light, and the whole game moves there. Only one place stands at a time; the next one is put up behind a picture of it, a little with every frame.
#include <cstring>
#include "game/game.h"
#include "game/hud_parts.h"
#include "game/library.h"
#include "game/roster.h"

namespace game {
// The story plays on the lot, a match where the players want it, and while they choose, whatever stands there stays.
bool Game::elsewhere(Mode m) const {
  const int p = m == Mode::Select || m == Mode::Where ? arena().place : m == Mode::FaceOff || m == Mode::Match || m == Mode::Result ? spot_ : LOT; return p != arena().place || hourAt(p, hour_) != arena().hour;
}
void Game::travel(Mode then) {
  trip_ = Trip(); trip_.on = true; trip_.then = then; trip_.place = then == Mode::FaceOff || then == Mode::Match || then == Mode::Result ? spot_ : LOT; trip_.from = versusMode() ? 0.0f : director.dark(); paused = false;
  director.stop(); held_.clear(); walks_.clear(); voice_.reset(); says_.clear(); if (hud_.still) arrive();
}
void Game::onTheWay(const PadState* pad, u32 pressed, float dt) {
  Trip& t = trip_; t.t += dt; aud::crowd(0, 0); ambience(dt);
  if (!t.begun) { // its files may still be on their way, on a web page; whoever does not want to wait goes back
    bool back = pressed & BTN_CIRCLE; for (int q = 0; q < 2; q++) back |= pad[q].tapX >= 0 && inside(hud_.back, pad[q].tapX, pad[q].tapY);
    if (!placeHere(t.place)) { if (back && versusMode()) { t.on = false; aud::play2d("ui_back"); go(Mode::Where); } return; }
    if (t.t > 0.35f) { beginPlace(t.place, hour_); t.begun = true; } return;
  }
  if (!stepPlace(0.028)) return; const double t0 = plat::seconds(); for (auto& n : arena().scene.people) while (!fetch(n.c_str())) { if (!OPENS_ALONE || plat::seconds() - t0 > 0.028) return; imagesNewFrame(); }
  if (t.t > 0.9f) arrive();
}
void Game::arrive() {
  if (!trip_.on) return; if (arena().place != trip_.place || !trip_.begun) beginPlace(trip_.place, hour_); while (!stepPlace(1)) {} trip_.on = false; settle(); logf("%s stands after %.1f s", placeAt(arena().place).id.c_str(), trip_.t); go(trip_.then);
}
std::string Game::waitsFor() const { return trip_.on && !placeHere(trip_.place) ? placeAt(trip_.place).id : std::string(); }
// The place stands: lamps, people and sounds move in.
void Game::settle() {
  lightUp(false); const Scene& s = arena().scene; crowd_.create(seats_); fx_.clear(); fx_.dusty = s.under.dust; fx_.stony = s.under.gravel; rig.ring = s.ring; gfx::clearGround();
}
void Game::lightUp(bool later) { world_.hour = arena().hour; world_.set(later); sound_.start(arena().scene, arena().place, world_.hour); }
bool Game::setPlace(const char* name) { if (!strcmp(name, "any")) { choice_ = ANY; return true; } const int p = placeIndex(name); if (p < 0) { logf("no place called %s", name); return false; } choice_ = spot_ = p; return true; }
void Game::setHour(int h) {
  hour_ = h; if (trip_.on || hourAt(arena().place, h) == arena().hour) return; if (arena().place == LOT) { world_.hour = arena().hour = h; return; }      // the lot is the same at every hour but for its light
  loadPlace(arena().place, h); lightUp(world_.later);
}
void Game::everyHour(int h) { hours_[0] = hours_[1] = h; setHour(h); }
void Game::nextHour() { const int was = hour_; do hour_ = (hour_ + 1) % 3; while (hourAt(mode == Mode::Where && way_.at != ANY ? way_.at : arena().place, hour_) != hour_ && hour_ != was); const int now = hour_; hour_ = was; if (mode == Mode::Where) hour_ = now; else setHour(now); settings(true); }

// ---------------------------------------------------------------- choosing
void Game::whereScene() {
  director.stop(); hud_.clear(); says_.clear(); if (choice_ != ANY && !placeOffered(choice_)) choice_ = LOT; way_ = PlaceScreen(); way_.at = way_.was = choice_; way_.hour = way_.wasHour = hour_; duelOn_ = false;
}
void Game::stepWhere(const PadState* pad, const u32* pressed, float dt) {
  PlaceScreen& s = way_; s.t += dt; if (modeT < 0.15f) return; std::vector<int> row; for (int i = 0; i < placeCount(); i++) if (placeOffered(i)) row.push_back(i); const int real = int(row.size()); row.push_back(ANY);
  auto show = [&](int at, int hour) { if (at == s.at && hour == s.hour) return; s.was = s.at; s.wasHour = s.hour; s.at = at; s.hour = hour; s.t = 0; aud::play2d("ui_move"); };
  auto light = [&](int at, int wish) { return at == ANY ? wish : hourAt(at, wish); };
  auto move = [&](int d) { if (!d) return; int k = 0; while (k < real && row[size_t(k)] != s.at) k++; const int at = row[size_t((k + d + real + 1) % (real + 1))]; s.push = float(d); show(at, light(at, hour_)); };
  for (int q = 0; q < (screen_.two ? 2 : 1); q++) {
    const PadState& p = pad[q]; const u32 k = pressed[q]; int d = k & BTN_RIGHT ? 1 : k & BTN_LEFT ? -1 : 0; const int v = p.lx > 0.55f ? 1 : p.lx < -0.55f ? -1 : 0; Picker& me = screen_.side[q];
    if (v && v == me.lastDir) { me.held += dt; if (me.held > 0.45f) { me.held -= 0.28f; d = v; } } else { if (v) d = v; me.held = 0; } me.lastDir = v; move(d);
    bool go = k & BTN_CROSS, back = k & BTN_CIRCLE;
    if (p.tapX >= 0) { go |= inside(hud_.go, p.tapX, p.tapY); back |= inside(hud_.back, p.tapX, p.tapY); for (int i = 0; i < 2; i++) if (inside(hud_.chips[i], p.tapX, p.tapY)) move(i ? 1 : -1); for (int i = 0; i < 3; i++) if (inside(hud_.lights[i], p.tapX, p.tapY)) { hour_ = i; show(s.at, light(s.at, i)); settings(true); } }
    if (k & BTN_TRIANGLE) { nextHour(); show(s.at, light(s.at, hour_)); }
    if (go) { choice_ = s.at; spot_ = choice_ == ANY ? row[size_t(rng_.i(real))] : choice_; settings(true); aud::play2d("ui_pick"); this->go(Mode::FaceOff); return; } if (back) { aud::play2d("ui_back"); this->go(Mode::Select); return; }
  }
}
// The picture of a place instead of the place: while it is chosen, and while it is put up.
void Game::drawWay(int w, int h, GLuint target) {
  gfx::blank(w, h, target); ui::begin(w, h); PlaceScreen s = way_; const bool card = mode == Mode::Where; if (trip_.on && mode == Mode::Where) { s.was = s.at = trip_.place; s.hour = s.wasHour = hourAt(trip_.place, hour_); s.t = 9; }
  if (card) hud_.where(s, hud_.still ? 9.0f : modeT, trip_.on ? trip_.t : -1); else if (trip_.on) { ui::fade({0, 0, 0, 1}); hud_.loading(trip_.t); } ui::end(target);
}
}  // namespace game
