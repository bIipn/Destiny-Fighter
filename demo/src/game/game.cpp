#include "game/game.h"
#include <cstdio>
#include "game/library.h"
#include "platform/platform.h"

namespace game {
using namespace fight;

bool Game::create(int crowd) {
  if (!loadLibrary()) return false;
  if (!storyDuel()) { logf("the fighters are missing"); return false; }
  struct P { Actor* a; const char *name, *other; float s; }; for (P p : {P{&cast_.lonnie, "lonnie", "crowd01", 0.97f}, P{&cast_.strother, "strother", "crowd02", 1}, P{&cast_.wyatt, "wyatt", "crowd03", 1}, P{&cast_.ofelia, "ofelia", "crowd04", 1}, P{&cast_.driver, "crowd05", "crowd01", 1.04f}, P{&cast_.kid, "crowd06", "crowd02", 0.86f}}) if (!p.a->create(p.name, p.s)) p.a->create(p.other, p.s);
  crowd_.create(crowd); world_.create(); voice_.attach("lonnie", &cast_.lonnie); voice_.attach("boone", &duel_.a[0]); voice_.attach("truck", &duel_.a[1]); voice_.attach("wyatt", &cast_.wyatt); voice_.attach("ofelia", &cast_.ofelia); voice_.bind(&crowd_); settings(false); screen_.side[0].at = rosterIndex("everett"); screen_.side[1].at = rosterIndex("nathan"); for (int i = 0; i < 2; i++) if (!available(screen_.side[i].at)) screen_.side[i].at = rosterIndex(i ? "truck" : "boone"); guests_ = {"boone", "truck"};
  hNight_ = aud::loop("night", {}, 0.5f, false); hFlare_ = aud::loop("flare", normalize(arena().scene.flare) * 28.0f, 0.8f); for (auto& g : arena().scene.glows) if (!hNeon_) hNeon_ = aud::loop("neon", g.pos, 0.5f); { auto& tr = arena().scene.trucks; for (size_t i = 2; i < tr.size(); i += 7) hIdle_.push_back(aud::loop("engine_idle", tr[i].pos + vec3{0, 0.8f, 0}, 0.5f)); } hMusic_ = aud::loop("conjunto_phone", markPos("cooler", {3.4f, 0, -3.9f}) + vec3{0.5f, 0.4f, 0}, 0.0f); hBreath_ = aud::loop("breath_hard", {}, 0, false); hTruck_ = aud::loop("breath_truck", {}, 0); hHeart_ = aud::loop("heart", {}, 0, false); hTitle_ = aud::loop("title_theme", {}, 0, false); hTheme_ = aud::loop("versus_theme", {}, 0, false);
  go(Mode::Title); return true;
}

// The two men of the story.
bool Game::storyDuel() { hud_.names[0] = "BOONE"; hud_.names[1] = "TRUCK"; const bool ok = duel_.create(); for (auto& a : duel_.a) { a.tint = {1, 1, 1}; a.watching = nullptr; } return ok; }

void Game::go(Mode m) {
  const bool was = versusMode(); mode = m; modeT = 0; paused = false; if (was && !versusMode()) { breaths(false); says_.clear(); hud_.clear(); score_[0] = score_[1] = 0; plat::lightbar2(1, 0.2f, 0.4f, 0.45f); storyDuel(); }       // back to the two men of the story
  if (hTruck2_) { aud::stop(hTruck2_, 0.6f); hTruck2_ = 0; } voice_.reset(); fx_.clear(); skip_ = 0; hurt_ = 0; still_ = 0; place_ = -1; tape_ = -1; over_ = 0; aud::focus(0); if (m != Mode::Won && world_.later) world_.set(false); if (m != Mode::Fight) duel_.a[0].fade = duel_.a[1].fade = 1;
  switch (m) {
    case Mode::Title: memset(bled_, 0, sizeof bled_); gfx::clearWounds(-1); gfx::clearGround(); energy_ = 0.18f; mood_ = 0; menu_ = Menu(); menu_.items = {"STORY", "VERSUS", "SETTINGS"}; notes_ = {"Headlights: five hundred dollars, winner take all", "", ""}; if (canQuit) { menu_.items.push_back("QUIT"); notes_.push_back(""); } titleScene(); break;
    case Mode::Intro: memset(bled_, 0, sizeof bled_); gfx::clearWounds(-1); gfx::clearGround(); losses = 0; assist_ = learned_ = false; duel_.sweatK = 0; intro(); break;
    case Mode::Fight: startFight(false); break;
    case Mode::Corner: cornerScene(); break;
    case Mode::Won: wonScene(); break;
    case Mode::Failed: failScene(); break;
    case Mode::Card: menu_ = Menu(); menu_.items = {"Fight him again", "Watch it from the top", "Title"}; aud::play2d("payday", 0.9f); break;
    case Mode::Select: memset(bled_, 0, sizeof bled_); gfx::clearWounds(-1); gfx::clearGround(); breaths(false); selectScene(); break;
    case Mode::FaceOff: faceOff(); break;
    case Mode::Match: startMatch(); break;
    case Mode::Result: resultScene(); break;
  }
}

void Game::startFight(bool fromBell) {
  mode = Mode::Fight; modeT = 0; director.stop(); director.setFade(0); if (world_.later) world_.set(false); stage(); crowd_.reset(); voice_.reset(); fx_.clear(); over_ = 0; pace_.reset(); latched_ = 0; tapped_ = false; hurt_ = 0;
  if (fromBell && haveBell_) { fight = bell_; if (losses) { Setup s; s.seed = u32(seed++ * 7919 + losses); s.truckTired = assist_; fight.freshen(s); } fight.nextRound(advice_); } else { memset(bled_, 0, sizeof bled_); gfx::clearWounds(-1); gfx::clearGround(); duel_.sweatK = 0; haveBell_ = false; Setup s; s.seed = u32(seed++ * 7919 + losses); s.teach = !learned_; s.truckTired = assist_; fight = Fight(); fight.begin(s); }
  before = fight; duelOn_ = true; float sw = duel_.sweatK; duel_.reset(fight); duel_.sweatK = sw; for (auto& a : duel_.a) a.fade = 1; rig.startFight(duel_, fight);
}

void Game::forceResult(Result r, bool late) { duelOn_ = true; if (mode != Mode::Fight) startFight(false); fight.phase = PH_OVER; fight.result = r; fight.late = late; fight.anchor = {0.4f, 0, 0.3f}; fight.anchorYaw = 0.5f; losses = r >= R_LOSE_KO ? losses + 1 : losses; go(r >= R_LOSE_KO ? Mode::Failed : Mode::Won); }

// ---------------------------------------------------------------- the fight
void Game::stepFight(const PadState& pad, float dt) {
  u32 pressed = latched_; vec2 st{pad.lx, pad.ly}; float l = length(st); st = l > 0.18f ? st * (minf((l - 0.18f) / 0.74f, 1) / l) : vec2{}; if (pad.buttons & BTN_UP) st.y = 1; if (pad.buttons & BTN_DOWN) st.y = -1; if (pad.buttons & BTN_LEFT) st.x = -1; if (pad.buttons & BTN_RIGHT) st.x = 1;
  Input in; in.move = rig.toWorld(st); in.guard = pad.buttons & BTN_R2; if (pressed & BTN_SQUARE) in.press |= PRESS_JAB; if (pressed & BTN_TRIANGLE) in.press |= PRESS_RIGHT; if (pressed & BTN_CROSS) in.press |= PRESS_SHOOT; vec3 right = cross(yawDir(fight.f[0].yaw), {0, 1, 0});
  if (pressed & BTN_CIRCLE) { float s = dot(in.move, right); in.press |= fabsf(s) > 0.45f ? (s > 0 ? PRESS_SLIP_RIGHT : PRESS_SLIP_LEFT) : PRESS_SLIP; } if (pressed & BTN_R3) { float s = dot(rig.toWorld({pad.rx, pad.ry}), right); in.press |= s > 0 ? PRESS_SLIP_RIGHT : PRESS_SLIP_LEFT; }
  if (modeT < 0.9f) duel_.update(before, fight, 1, dt, dt); else {
    const float gone = pace_.run(dt, fight, [&] { before = fight; fight.step(in); in.press = 0; latched_ = 0; const int n = fight.numEv; for (int i = 0; i < n; i++) event(fight.ev[i]); return fight.phase != PH_BREAK; });
    duel_.update(before, fight, pace_.alpha, gone, dt);
  }
  energy_ = fight.energy; mood_ = fight.mood; coach(dt); if (fight.stats.tellsHeard > 0) learned_ = true;
  if (fight.result >= R_LOSE_KO) hurt_ = minf(hurt_ + dt * 0.55f, 1);
  if (fight.phase == PH_BREAK) { over_ += dt; if (over_ > 0.9f) { director.setFade(maxf(1 - (over_ - 0.9f) * 2.2f, 0)); if (over_ > 1.5f) go(Mode::Corner); } } else if (fight.phase == PH_OVER) overFight(dt); else director.setFade(minf(director.dark() + dt * 1.8f, 1));
}

// phase turns to PH_OVER once the last fall, or the climb back up, has played out
void Game::overFight(float dt) {
  bool lost = fight.result >= R_LOSE_KO; if (over_ == 0) { if (lost) losses++; voice_.hush(); } over_ += dt; State s = fight.f[0].state; if (!lost && (s == P_RELEASE || s == P_LATE)) { go(Mode::Won); return; }
  float hold = fight.result == R_LOSE_DECISION || fight.result == R_WIN_DECISION ? 1.4f : 1.1f; director.setFade(sat((hold - over_) / 0.7f)); if (over_ >= hold) go(lost ? Mode::Failed : Mode::Won);
}

// Faces open where faces open: the brow, the bridge of the nose, the lip, the cheekbone. side: -1 their left, +1 their right.
void Game::bleed(int k, int side, float blood, float bruise) {
  Actor& who = duel_.a[k];
  static const struct { int left, right; vec3 off; float size, run; } spots[] = {{B_FACE0 + 26, B_FACE0 + 25, {0.003f, 0.005f, 0.004f}, 0.013f, 0.075f}, {B_FACE0 + 27, B_FACE0 + 27, {0.006f, -0.012f, 0}, 0.010f, 0.026f}, {B_FACE0 + 3, B_FACE0 + 3, {0.012f, 0.002f, 0}, 0.010f, 0.026f}, {B_FACE0 + 19, B_FACE0 + 18, {0.006f, 0.012f, 0.004f}, 0.014f, 0.045f}};   // face bones: outer brows, nose, lower lip, cheeks
  int spot = rng_.i(4); auto& s = spots[spot]; float sx = side ? float(-side) : rng_.f() < 0.5f ? 1.0f : -1.0f; vec3 b = who.restPoint(sx > 0 ? s.left : s.right) + vec3{s.off.x * sx, s.off.y, s.off.z}; float seed = 5.3f * float(spot) + (sx > 0 ? 1.7f : 44.1f) + 23.0f * float(k); int& bled = bled_[k][spot * 2 + (sx > 0 ? 1 : 0)];   // a cut stays where it is and bleeds a little further each time
  if (bruise > 0.02f) gfx::wound(k, who.model, b, 0.052f, {0, bruise, 0, 0}, seed, 0);
  if (blood > 0.02f) { gfx::wound(k, who.model, b, s.size * (0.8f + 0.7f * blood), {minf(blood * 1.25f, 1), 0, 0, 0}, seed, blood > 0.28f ? s.run * minf(0.55f + 0.5f * blood + 0.16f * float(bled++), 1.7f) : 0); if (blood > 0.45f) gfx::wound(k, who.model, b + vec3{0, -0.02f, 0}, 0.045f, {0.22f * blood, 0, 0, 0}, seed + 5, 0); }
}

void Game::event(const Event& e) {
  duel_.event(e, fight); int w = e.who, o = 1 - w; Actor &A = duel_.a[w], &V = duel_.a[o], &B = duel_.a[0], &T = duel_.a[1]; vec3 dir = yawDir(A.yaw); float p = e.power; auto rum = [&](float lo, float hi, int ms) { if (rumble_) plat::rumble(lo, hi, ms); };
  auto cut = [&](Actor& who, int side, float blood, float bruise) { bleed(&who == &duel_.a[0] ? 0 : 1, side, blood, bruise); };
  switch (e.type) {
    case E_BELL: aud::play("bell", cast_.lonnie.headCenter(), 1); crowd_.cheer(0, 3); break;
    case E_ROUND_END: aud::play("bell", cast_.lonnie.headCenter(), 1); break;
    case E_TEN_SECONDS: aud::play("phone_beep", cast_.lonnie.headCenter(), 0.8f); voice_.group("coach_ten", 30, 5); break;
    case E_SWING: { bool big = e.move == MV_WIDE_RIGHT || e.move == MV_HOOK || e.move == MV_RIGHT; aud::play(big ? "swing_heavy" : "swing_light", A.chest(), big ? 0.9f : 0.7f); if (big && rng_.f() < 0.7f) aud::play(w ? "effort_truck" : "effort_boone", A.headCenter(), 0.8f); break; }
    case E_TELL: { vec3 f = T.footPos(1); aud::play("crunch", f, 0.35f + 0.75f * p); fx_.gravel(f, dir * -0.7f, 8 + int(10 * p)); fx_.dust(f, dir * -0.3f, 0.7f, 4); rum(0.10f * p, 0.35f * p, 90); break; }
    case E_READ: aud::play2d("read_in", 0.9f); break;
    case E_HIT: case E_BLOCK: {
      vec3 at = V.headCenter() - dir * 0.10f; bool block = e.type == E_BLOCK, body = V.model >= 0 && fight.f[o].hurt == HURT_BODY && !block, big = p > 0.45f; if (body) at = V.chest() - dir * 0.15f;
      aud::play(block ? "punch_guard" : body ? "punch_body" : big ? "punch_heavy" : "punch_light", at, 0.7f + 0.5f * p); if (!block && rng_.f() < 0.35f + p) aud::play(o ? "hurt_truck" : "hurt_boone", at, 0.7f + 0.3f * p); fx_.drops(at, dir * 0.8f, p, block ? 2 : 6 + int(8 * p), false); fx_.flash(at - dir * 0.09f, block ? 0.045f : 0.075f + 0.055f * p, block ? 0.35f : 0.7f + 0.5f * p); if (!block) fx_.mist(at, dir, p);
      if (!block && !body) { cut(V, e.dir, p > 0.8f ? 0.75f : fight.f[o].head > 0.30f ? 0.20f + 0.45f * p : 0.0f, 0.08f + 0.36f * p); if (p > 0.8f || (big && fight.f[o].head > 0.30f)) fx_.drops(at, normalize(dir + rotate(yawQuat(A.yaw), {float(e.dir) * -0.7f, 0.1f, 0})), p, 5 + int(14 * p), true); }
      rig.shake((block ? 0.22f : o == BOONE ? 0.42f : 0.34f) + (block ? 0.25f : 0.50f) * p); rig.kick(dir * (block ? 0.012f : 0.018f + 0.030f * p)); if (big && !block) rig.punch(o == BOONE || p > 0.8f ? 1.0f : 0.6f); if (o == BOONE) { rum(0.35f + 0.65f * p, 0.4f + 0.4f * p, 90 + int(220 * p)); if (!block) hurt_ = minf(hurt_ + 0.25f + 0.6f * p, 1); } else rum(0.10f + 0.25f * p, 0.35f + 0.3f * p, 60 + int(60 * p));
      if (big && !block) { aud::play2d("crowd_ooh", 0.8f); crowd_.wince(o == BOONE ? 1 : -1, 0.7f); if (o == BOONE) { aud::play2d("ring", 0.55f + 0.4f * p); voice_.group("coach_ate", 6, 5); vec3 g = B.pos + dir * 0.5f; gfx::groundMark(g.x + rng_.range(-0.2f, 0.2f), g.z + rng_.range(-0.2f, 0.2f), 0.20f, 0.30f, A.yaw, {0.9f, 0, 0, 0}, 1, rng_.range(0, 60)); fx_.dust(B.pos, dir * 0.4f, 0.8f, 5); } } break; }
    case E_WHIFF: aud::play("cloth", A.chest(), 0.5f); break;
    case E_SLIPPED: aud::play2d("read_out", 0.8f); aud::play2d("crowd_gasp", 0.7f); fx_.dust(T.pos, dir * 0.5f, 0.9f, 6); if (!voice_.group("coach_read", 40, 6)) voice_.group("coach_shoot", 8, 5); rum(0.1f, 0.5f, 70); break;
    case E_LAUGH: voice_.group(rng_.f() < 0.55f ? "truck_laugh" : "truck_taunt", 4, 6); if (rng_.f() < 0.5f) aud::play2d("crowd_laugh", 0.5f); break;
    case E_WINDED: voice_.group("truck_gassed", 25, 6); voice_.group("coach_gassed", 30, 4); break;
    case E_SHOVE: aud::play("shove", A.chest(), 1); if (w == BOONE) aud::play("grunt_boone", A.headCenter(), 0.8f); crowd_.shove(A.pos); rig.shake(0.35f); if (w == BOONE) { rum(0.5f, 0.3f, 160); if (rng_.f() < 0.5f) voice_.say("cr_05", 4); else voice_.group("coach_circle", 6, 4); } break;
    case E_SHOT: aud::play("effort_boone", B.headCenter(), 1); aud::play("scuff", B.pos, 0.9f); fx_.dust(B.pos, yawDir(fight.anchorYaw) * 0.6f, 0.9f, 6); break;
    case E_LAND: { vec3 at = T.bone(B_SPINE); at.y = 0; aud::play("bodyfall_heavy", at, 1); fx_.dust(at, {}, 1.8f, 26); fx_.gravel(at, {}, 16); gfx::groundMark(at.x, at.z, 0.55f, 0.95f, fight.anchorYaw, {0, 0.8f, 0, 0}, 0, rng_.range(0, 40)); rig.shake(0.95f); rig.punch(0.8f); rig.kick({0, -0.05f, 0}); rum(1, 0.6f, 320); voice_.group("coach_takedown", 12, 8); aud::play2d("crowd_cheer", 1); crowd_.cheer(1, 6); gfx::wound(1, T.model, T.bindPoint(B_SPINE2, T.bone(B_SPINE2) - vec3{0, 0.14f, 0}), 0.34f, {0, 0, 0, 0.7f}, 4); break; }
    case E_STUFFED: aud::play("grab", T.chest(), 1); aud::play("grunt_truck", T.headCenter(), 1); voice_.group("coach_early", 6, 6); rig.shake(0.5f); rum(0.7f, 0.2f, 200); break;
    case E_CHOKE: aud::play("choke_boone", B.headCenter(), 0.9f); break;
    case E_SQUEEZE: aud::play("cloth", T.chest(), 0.7f); if (rng_.f() < 0.4f) aud::play("choke_boone", B.headCenter(), 0.8f); rum(0.5f, 0.1f, 180); break;
    case E_CHOKE_OUT:
      if (w == TRUCK) { aud::play("shove", B.chest(), 1); aud::play("grunt_truck", T.headCenter(), 0.9f); voice_.group("truck_laugh", 3, 7); rig.shake(0.45f); rum(0.6f, 0.4f, 200); }       // he lets go because he feels like it
      else { aud::play("effort_boone", B.headCenter(), 0.9f); crowd_.cheer(1, 3); }
      aud::play("scuff", B.pos, 1); break;
    case E_CLINCH: aud::play("grab", T.chest(), 0.8f); voice_.group("coach_clinch", 12, 4); break; case E_CLINCH_OUT: aud::play("shove", T.chest(), 0.7f); break;
    case E_MOUNT: aud::play("scuff", B.pos, 0.8f); voice_.group("coach_elbow", 9, 5); break;
    case E_BUCK: aud::play("effort_truck", T.headCenter(), 1); aud::play("scuff", T.pos, 1); fx_.dust(T.bone(B_L_FOOT), {}, 1.0f, 8); rig.shake(0.35f); rum(0.6f, 0.3f, 200); voice_.group("coach_base", 7, 5); break;
    case E_SAVE: aud::play("scuff", B.pos, 0.9f); fx_.dust(B.bone(e.dir < 0 ? B_L_HAND : B_R_HAND), {}, 0.6f, 4); break;
    case E_THROWN: aud::play("bodyfall", B.pos, 1); fx_.dust(B.bone(B_PELVIS), {}, 1.3f, 14); rig.shake(0.6f); rum(0.8f, 0.4f, 240); voice_.group("coach_thrown", 8, 6); aud::play2d("crowd_ooh", 0.8f); break;
    case E_GETUP: aud::play("scuff", T.pos, 0.8f); break;
    case E_ELBOW: { vec3 h = T.headCenter(), s = rotate(yawQuat(fight.anchorYaw), {e.dir < 0 ? 0.05f : -0.05f, 0, 0}); if (p <= 0.02f) { aud::play("cloth", h, 0.6f); break; } aud::play("elbow", h, 0.8f + 0.4f * p); cut(T, e.dir < 0 ? 1 : -1, 0.30f + 0.45f * p, 0.30f); fx_.flash(h + vec3{0, 0.10f, 0} - s, 0.050f + 0.030f * p, 0.7f + 0.4f * p); fx_.mist(h + vec3{0, 0.1f, 0}, normalize(s), p); rig.kick(vec3{0, -0.020f, 0} + s * (0.3f + 0.3f * p)); if (p > 0.8f) rig.punch(0.5f); fx_.drops(h + vec3{0, 0.1f, 0}, normalize(s * 9.0f + vec3{0, 0.8f, 0}), p, 6 + int(8 * p), true); rig.shake(0.34f + 0.36f * p); rum(0.3f + 0.4f * p, 0.5f, 90); if (rng_.f() < 0.45f) aud::play("hurt_truck", h, 0.8f); vec3 g = h + s * 4.0f; gfx::groundMark(g.x, g.z, 0.12f, 0.16f, rng_.range(0, TAU), {0.8f, 0, 0, 0}, 1, rng_.range(0, 70)); if (fight.stats.elbows % 3 == 1) voice_.group("coach_elbow", 9, 4); break; }
    case E_TAP: { vec3 h = T.bone(B_R_HAND); aud::play("slap_gravel", h, 1); fx_.dust({h.x, 0.02f, h.z}, {}, 0.6f, 4); if (!tapped_) { tapped_ = true; voice_.say("tr_tap_1", 8); voice_.group("coach_letgo", 3, 6); } break; }
    case E_LET_GO: aud::play2d("crowd_gasp", 0.4f); break;
    case E_LATE: aud::play("elbow", T.headCenter(), 1.1f); aud::play2d("crowd_boo", 1); cut(T, 0, 0.9f, 0.4f); rig.shake(0.5f); voice_.group("crowd_late", 2, 8); break;
    case E_KO: { bool bo = w == BOONE; Actor& D = fight.f[1].state == S_KO || fight.result == R_WIN_KO ? T : B; bo = &D == &B; aud::play2d(bo ? "crowd_roar" : "crowd_gasp", 1); aud::play2d("ring", bo ? 1.0f : 0.5f); crowd_.cheer(bo ? -1 : 1, 6); rum(1, 1, 500); rig.shake(0.8f); break; }
    case E_PEEL: aud::play("cloth", B.chest(), 0.45f + 0.3f * p); if (rng_.f() < 0.22f) aud::play("effort_boone", B.headCenter(), 0.6f); hud_.pulled(); rum(0.12f, 0.30f, 45); break;
    case E_CHOKED: aud::play2d("ring", 0.8f); aud::play2d("crowd_ooh", 0.8f); break;
    default: break;
  }
}

// Lonnie sees what you see. The crowd has opinions.
void Game::coach(float dt) {
  if (fight.phase != PH_FIGHT || fight.read > 0.4f) return;
  if (fight.promptAge > 45) { if (fight.prompt == PR_CIRCLE) voice_.group("coach_circle", 6, 4); if (fight.prompt == PR_JAB) voice_.group("coach_jab", 6, 4); if (fight.prompt == PR_GUARD) voice_.group("coach_guard", 8, 5); if (fight.prompt == PR_SHOOT) voice_.group("coach_shoot", 5, 5); if (fight.prompt == PR_LET_GO) voice_.group("coach_letgo", 2, 7); }
  idleT_ -= dt; if (idleT_ <= 0) { idleT_ = rng_.range(4.5f, 9.0f); shout(); }
  // whistles, claps and laughs come with the crowd bed; beer cans are ours
  noiseT_ -= dt; if (noiseT_ <= 0) { noiseT_ = rng_.range(5, 13); aud::play("can_open", crowd_.voiceAt(0), 0.6f, rng_.range(0.94f, 1.06f)); }
}

// Somebody in the crowd has something to say about what is happening right now.
void Game::shout() {
  struct S { const char* id; bool feet, ground; float hurtFrom, hurtTo; float last; }; static S lines[] = {{"cr_01", true, false, 0, 1, -99}, {"cr_02", true, false, 0, 1, -99}, {"cr_03", true, false, 0, 1, -99}, {"cr_04", true, true, 0, 1, -99}, {"cr_06", true, false, 0, 1, -99}, {"cr_07", true, false, 0, 0.35f, -99}, {"cr_08", false, true, 0, 1, -99}, {"cr_09", false, true, 0, 1, -99}, {"cr_10", true, true, 0.42f, 1, -99}, {"cr_11", true, false, 0, 1, -99}, {"cr_12", true, true, 0, 1, -99}};
  bool ground = fight.f[0].state >= P_MOUNT; float hurt = fight.f[1].head; S* best = nullptr; float bestT = 0; for (S& s : lines) { if (!(ground ? s.ground : s.feet) || hurt < s.hurtFrom || hurt > s.hurtTo) continue; if (s.last > time_) s.last = -99; float age = time_ - s.last + rng_.range(0, 25); if (time_ - s.last > 28 && age > bestT) { bestT = age; best = &s; } } if (best && voice_.say(best->id, 2)) best->last = time_;
}

// ---------------------------------------------------------------- everybody else, and the sound of the place
void Game::people(float dt) {
  if (world_.later) {      // Strother's pickup: parking lamps while it idles, then it rolls off
    world_.window += clampf(winTo_ - world_.window, -dt * 1.1f, dt * 1.1f); if (rollT_ >= 0) rollT_ += dt; float s = maxf(rollT_ - 0.45f, 0); world_.truck(0.55f * s * s, rollT_ < 0 ? 0.16f : lerpf(0.16f, 1.0f, sat(rollT_ * 6))); if (rollT_ > 0.5f && s < 3.4f && int(rollT_ * 14) != int((rollT_ - dt) * 14)) { vec3 out = yawDir(markYaw("strother")); int side = int(rollT_ * 14) & 1; fx_.dust(world_.truckPoint({side ? 0.86f : -0.86f, 0.10f, -1.75f}), out * 0.9f + vec3{0, 0.35f, 0}, 0.9f, 2); if (s < 0.6f) fx_.gravel(world_.truckPoint({side ? 0.86f : -0.86f, 0.05f, -1.9f}), out * 1.6f + vec3{0, 0.8f, 0}, 1); }
    if (hTruck2_ && rollT_ > 0) aud::move(hTruck2_, world_.truckPoint({0, 0.8f, 2.0f}));
  }
  for (size_t i = 0; i < walks_.size();) { Walk& w = walks_[i]; w.t += dt; float k = sat(w.t / w.dur); w.a->pos = lerp(w.from, w.to, k); if (k >= 1) { w.a->vel = {}; walks_.erase(walks_.begin() + long(i)); } else i++; }
  if (!duelOn_) for (auto& a : duel_.a) { a.breathRate = 0.35f; a.breathDepth = 0.6f; a.update(dt); if (a.crossed("step")) aud::play(&a == &duel_.a[1] ? "step_heavy" : "step", a.pos, 0.8f); if (a.crossed("tell")) aud::play("crunch", a.footPos(1), 1.2f, 0.9f); }
  if (mode == Mode::Fight || mode == Mode::Match) { Actor& L = cast_.lonnie; cornerT_ -= dt; L.watching = &duel_.a[0]; L.look = 0.8f; L.yaw += wrapPi(yawOf(duel_.a[0].pos - L.pos) - L.yaw) * damp(3, dt); if (cornerT_ < 0) { cornerT_ = rng_.range(2.5f, 5); const char* h[] = {"scene/lonnie_hype_1", "scene/lonnie_hype_3", "scene/lonnie_hype_4", "scene/lonnie_listen"}; float hot = energy_ * 0.6f + (voice_.talking("lonnie") ? 0.5f : 0); L.play(clip(hot > 0.5f ? h[rng_.i(3)] : h[3], "crowd/idle_1"), 0.35f); } L.face = mode == Mode::Fight && duel_.a[0].face == FACE_HURT ? FACE_WORRY : FACE_JOY; for (Actor* a : {&cast_.wyatt, &cast_.strother, &cast_.ofelia}) { a->watching = &duel_.a[0]; a->look = 0.6f; } }
  for (Actor* a : {&cast_.lonnie, &cast_.strother, &cast_.wyatt, &cast_.ofelia, &cast_.driver, &cast_.kid}) if (a->ok()) a->update(dt);
  vec3 focus = duelOn_ || mode == Mode::Won ? (duel_.a[0].headCenter() + duel_.a[1].headCenter()) * 0.5f : mode == Mode::Intro ? cast_.lonnie.headCenter() : vec3{0, 1.5f, 0}; crowd_.still = still_; crowd_.update(energy_, mood_, focus, dt);
}
void Game::stepSounds() { if (!duelOn_) return; for (int i = 0; i < 2; i++) for (int k = 0; k < 2; k++) if (duel_.a[i].landed[k]) { vec3 f = duel_.a[i].footPos(k); f.y = 0; float s = length(duel_.a[i].vel); aud::play(i ? "step_heavy" : "step", f, 0.30f + 0.25f * minf(s, 2)); if (s > 0.5f && (rng_.f() < 0.6f || gfx::puddle(f.x, f.z, fx_.wet) > 0.35f)) fx_.dust(f, duel_.a[i].vel * 0.2f, i ? 0.55f : 0.38f, 1); } }

void Game::ambience(float dt) {
  if (versusMode()) { read_ = 0; hurt_ = low_ = 0; versusAir(dt); return; } aud::gain(hTheme_, 0, 0.8f);
  bool fightOn = mode == Mode::Fight; read_ = fightOn ? fight.read : 0; hurt_ = maxf(hurt_ - dt * (fightOn && fight.phase == PH_OVER ? 0 : 0.9f), 0); aud::focus(maxf(maxf(read_, 0.35f * low_), fightOn && fight.result == R_LOSE_KO ? 0.8f : 0)); aud::crowd(world_.later || mode == Mode::Card ? 0 : mode == Mode::Title ? 0.16f : energy_ * (1 - 0.75f * still_), mood_);
  vec3 f = normalize(rig.cam.at - rig.cam.eye); aud::listener(rig.cam.eye, f, {0, 1, 0}); for (int h : hIdle_) aud::gain(h, world_.later ? 0 : 0.5f, 1.5f); aud::gain(hTitle_, mode == Mode::Title ? 0.75f : mode == Mode::Card ? 0.6f : 0, 1.2f); aud::gain(hMusic_, world_.later || mode == Mode::Card ? 0 : mode == Mode::Title ? 0.0f : fightOn ? 0.35f : 0.8f, 0.8f);
  float b = duelOn_ ? duel_.strain[0] : 0, t = duelOn_ ? duel_.strain[1] : 0; aud::gain(hBreath_, duelOn_ ? 0.10f + 0.55f * b + 0.45f * read_ : 0, 0.25f); aud::pitch(hBreath_, 0.88f + 0.28f * b); aud::move(hTruck_, duel_.a[1].headCenter()); aud::gain(hTruck_, duelOn_ ? 0.25f + 0.6f * t + 0.8f * read_ : 0, 0.25f); aud::pitch(hTruck_, 0.85f + 0.25f * t); aud::gain(hHeart_, duelOn_ ? minf(0.75f * read_ + 0.5f * hurt_ + 0.6f * low_, 1) : 0, 0.2f); aud::pitch(hHeart_, 1 + 0.25f * low_);
  // How he feels. Every blow flashes red round the picture; when he is nearly done it stays there and beats with his heart, and the colour goes out of the world.
  const bool sore = fightOn && fight.phase != PH_BREAK; low_ += ((sore ? smoothstepf(0.46f, 0.12f, fight.health(BOONE)) : 0) - low_) * damp(sore ? 3.0f : 6.0f, dt); const float beat = beat_; beat_ += dt * lerpf(1.15f, 2.0f, low_);
  if (low_ > 0.25f && rumble_ && !hud_.touch && floorf(beat) != floorf(beat_)) plat::rumble(0.16f * low_, 0, 70);
  float h = duelOn_ ? maxf(fight.f[0].head, 0) : 0; plat::lightbar(lerpf(1.0f, 0.9f, h), lerpf(0.72f, 0.05f, h), lerpf(0.35f, 0.02f, h));
}

// The list that comes up while the game waits. It depends on what is being played.
enum { P_BACK, P_AGAIN, P_CHANGE, P_SUBTITLES, P_VIBRATION, P_LIGHT, P_EFFECTS, P_TITLE, P_QUIT };
void Game::openPause() {
  const bool title = mode == Mode::Title; does_ = {P_BACK}; if (!title) does_.push_back(P_AGAIN); if (versusMode()) does_.push_back(P_CHANGE); for (int k : {P_SUBTITLES, P_VIBRATION, P_LIGHT, P_EFFECTS}) if (k != P_VIBRATION || !hud_.touch) does_.push_back(k); if (!title) { does_.push_back(P_TITLE); if (canQuit) does_.push_back(P_QUIT); }
  pause_ = Menu(); namePause(); paused = true; latched_ = latched2_ = 0; if (!title) aud::pause(true); aud::play2d("ui_back");
}
void Game::namePause() {
  static const char* const hours[3] = {"Light: night", "Light: sunset", "Light: day"}; pause_.items.clear();
  for (int k : does_) pause_.items.push_back(k == P_BACK ? (mode == Mode::Title ? "Back" : "Carry on") : k == P_AGAIN ? (versusMode() ? "Start the match over" : "Start the fight over") : k == P_CHANGE ? "Change fighters" : k == P_SUBTITLES ? (hud_.subtitles ? "Subtitles: on" : "Subtitles: off") : k == P_VIBRATION ? (rumble_ ? "Vibration: on" : "Vibration: off") : k == P_LIGHT ? hours[world_.hour] : k == P_EFFECTS ? (effects_ ? "Effects: full" : "Effects: light, for speed") : k == P_TITLE ? "Quit to the main menu" : "Quit the game");
}
void Game::pauseMenu(const PadState& pad, float dt) {
  const u32 pressed = latched_ | latched2_; int k = pause_.update(pad, pressed, dt); if (pressed & (BTN_OPTIONS | BTN_CIRCLE)) { k = 0; aud::play2d("ui_back"); } latched_ = latched2_ = 0; if (k < 0 || k >= int(does_.size())) return;
  switch (does_[size_t(k)]) {
    case P_BACK: paused = false; break;
    case P_AGAIN: paused = false; if (versusMode()) startMatch(); else startFight(false); break;
    case P_CHANGE: go(Mode::Select); break;
    case P_SUBTITLES: hud_.subtitles = !hud_.subtitles; settings(true); break;
    case P_VIBRATION: rumble_ = !rumble_; if (rumble_) plat::rumble(0.4f, 0.4f, 150); settings(true); break;
    case P_LIGHT: world_.hour = (world_.hour + 1) % 3; settings(true); break;
    case P_EFFECTS: effects_ = !effects_; gfx::setExtras(effects_); settings(true); break;
    case P_TITLE: go(Mode::Title); break;
    case P_QUIT: quit = true; break;
  }
  if (!paused) aud::pause(false); else namePause();
}
// What the player chose, kept for next time.
void Game::settings(bool save) {
  const std::string p = std::string(plat::saveRoot()) + "settings.txt"; if (FILE* f = fopen(p.c_str(), save ? "w" : "r")) {
    if (save) fprintf(f, "subtitles %d\nvibration %d\nlight %d\neffects %d\nlevel %d\n", hud_.subtitles, rumble_, world_.hour, effects_, level); else { char n[32]; int v = 0; while (fscanf(f, "%31s %d", n, &v) == 2) { const std::string s = n; if (s == "subtitles") hud_.subtitles = v; else if (s == "vibration") rumble_ = v; else if (s == "light") world_.hour = v < 0 || v > 2 ? 0 : v; else if (s == "effects") effects_ = v; else if (s == "level") level = v < 0 || v > 2 ? 1 : v; } }
    fclose(f); }
  if (!save) gfx::setExtras(effects_);
}

int Game::thumbs() const {
  if (mode == Mode::Match && !paused) {
    if (match.phase != PH_FIGHT || !human_[0]) return 1; const State s = match.f[0].state; const bool above = match.top == 0;
    switch (s) {
      case S_DOWN: case S_RISE: return 9; case S_KO: case S_WIN: case P_KO_GROUND: case P_CHOKE_FINISH: case P_TAP: case P_RELEASE: case P_LATE: return 1;
      case P_STUFF: case P_CHOKE: return above ? 8 : 1; case P_CLINCH_IN: case P_CLINCH: return match.heat[0] >= 1 ? 6 : 5;
      case P_SHOT: case P_MOUNT: case P_REST: case P_ELBOW: case P_BUCK: case P_SAVE: case P_SLAM: return above ? 7 : 8; default: return match.heat[0] >= 1 ? 6 : 5;
    }
  }
  if (paused || versusMode() || mode == Mode::Title || mode == Mode::Failed || mode == Mode::Card || (mode == Mode::Corner && cornerPick_)) return 0;
  if (mode != Mode::Fight || fight.phase != PH_FIGHT) return 1;
  switch (fight.f[BOONE].state) {
    case P_STUFF: case P_CHOKE: case P_CLINCH_IN: case P_CLINCH: return 4;
    case P_SHOT: case P_MOUNT: case P_REST: case P_ELBOW: case P_BUCK: case P_SAVE: case P_TAP: return 3;
    case P_RELEASE: case P_LATE: case P_KO_GROUND: case P_CHOKE_FINISH: return 1;
    default: return 2;
  }
}

// ---------------------------------------------------------------- one frame
void Game::titleMenu(const PadState& pad, u32 pressed, float dt) {
  title_ += ((modeT > 0.5f ? 1.0f : 0.0f) - title_) * damp(2, dt); if (modeT < 1.2f) return; const int k = menu_.update(pad, pressed, dt); if (k < 0) return;
  if (k == 0) go(Mode::Intro); else if (k == 1) go(Mode::Select); else if (k == 2) openPause(); else quit = true;
}

void Game::frame(const PadState& pad, float dt, const PadState* second) {
  dt_ = dt; const PadState none, &pad2 = second ? *second : none, pads[2] = {pad, pad2};
  u32 pressed = (pad.buttons & ~was_) | pad.tapped, pressed2 = (pad2.buttons & ~was2_) | pad2.tapped; was_ = pad.buttons; was2_ = pad2.buttons; latched_ |= pressed; latched2_ |= pressed2; hud_.pad = pad.kind; hud_.touch = pad.touch; hud_.update(dt); if (pad.tapX >= 0 && !paused && (mode == Mode::Intro || mode == Mode::Won || (mode == Mode::Match && match.phase == PH_BREAK))) { pressed |= BTN_CROSS; latched_ |= BTN_CROSS; }
  fx_.wet = world_.wet; if (paused) { pauseMenu(length(vec2{pad2.lx, pad2.ly}) > length(vec2{pad.lx, pad.ly}) ? pad2 : pad, dt); aud::update(dt); return; }
  const bool gone = (there_ && !pad.connected) || (there2_ && !pad2.connected && mode == Mode::Match && human_[1]); there_ = pad.connected; there2_ = pad2.connected;      // a controller went away, or the console's own menu or another page is in front: wait for the player
  const bool opts = (pressed | (mode == Mode::Match ? pressed2 : 0)) & BTN_OPTIONS; if ((opts || gone) && mode != Mode::Title && mode != Mode::Card && mode != Mode::Failed && mode != Mode::Select && mode != Mode::FaceOff && mode != Mode::Result) { openPause(); return; }
  modeT += dt; time_ += dt; bool scene = mode != Mode::Fight && mode != Mode::Match; bars_ += ((mode == Mode::Intro || mode == Mode::Won ? 1.0f : 0.0f) - bars_) * damp(5, dt); if (place_ >= 0) place_ += dt; if (tape_ >= 0) tape_ += dt;
  Mode m = mode; switch (mode) {
    case Mode::Title: titleMenu(pad, pressed, dt); break;
    case Mode::Intro: case Mode::Won: skip_ = maxf(skip_ - dt, 0); if (pressed & BTN_CROSS) { if (skip_ > 0) { aud::play2d("ui_pick"); go(mode == Mode::Intro ? Mode::Fight : Mode::Card); } else skip_ = 3; } break;
    case Mode::Fight: stepFight(pad, dt); break;
    case Mode::Corner: if (cornerPick_) { pickT_ += dt; int k = menu_.update(pad, pressed, dt, true); if (k < 0 && (pickT_ > 14 || (botCorner && pickT_ > 1.5f))) k = menu_.at; if (k >= 0) { static const char* ids[3] = {"ad_jab", "ad_miss", "ad_top"}; advice_ = Corner(k + 1); cornerPick_ = false; Actor& L = cast_.lonnie; director.start(&rig, &voice_); director.cut(over(duel_.a[0], L, -1, 34, 0.75f)).act([&L] { L.play(clip("scene/lonnie_talk_2", "crowd/talk_2"), 0.2f); }).say(ids[k], 0.2f).fade(0, 0.4f).act([this] { bell_ = fight; haveBell_ = true; startFight(true); }); } } break;
    case Mode::Failed: if (modeT > 1.6f) { int k = menu_.update(pad, pressed, dt); if (k >= 0) { std::string s = menu_.items[size_t(k)]; if (s == "Run it back") startFight(false); else if (s == "From the last bell") startFight(true); else if (k == int(menu_.items.size()) - 1) go(Mode::Title); else { assist_ = !assist_; startFight(false); } } } break;
    case Mode::Card: if (modeT > 2.6f) { int k = menu_.update(pad, pressed, dt); if (k == 0) { losses = 0; startFight(false); } else if (k == 1) go(Mode::Intro); else if (k == 2) go(Mode::Title); } break;
    case Mode::Select: { const u32 p[2] = {pressed, pressed2}; stepSelect(pads, p, dt); break; }
    case Mode::FaceOff: duel_.pairUp(); if (modeT > 0.6f && ((pressed | pressed2) & BTN_CROSS || pad.tapX >= 0)) startMatch(); break;
    case Mode::Match: stepMatch(pads, dt); break;
    case Mode::Result: { const u32 p[2] = {pressed, pressed2}; stepResult(pads, p, dt); break; }
  }
  if (scene || m != mode) latched_ = latched2_ = 0;
  const bool fighting = mode == Mode::Fight || mode == Mode::Match; const Bout& bout = mode == Mode::Match ? static_cast<const Bout&>(match) : fight; if (!fighting) director.update(dt); calls();
  people(mode == Mode::Fight ? maxf(dt * lerpf(1, 0.55f, read_), 1e-4f) : dt); stepSounds(); voice_.update(dt); if (fighting) rig.fight(duel_, bout, dt); else rig.scene(dt); fx_.update(dt * (fighting ? maxf(bout.timeScale, 0.05f) : 1), dt);
  fx_.air = effects_; fx_.drift(rig.cam.at, dt); const Actor& lit = mode == Mode::Result && match.winner == 1 ? duel_.a[1] : duel_.a[0]; world_.spot(mode == Mode::Match ? (duel_.a[0].chest() + duel_.a[1].chest()) * 0.5f : lit.chest() + vec3{0, 0.10f, 0}, (fighting || mode == Mode::Corner || mode == Mode::Result) && !world_.later ? 1.0f : 0.0f, dt); ambience(dt); aud::update(dt);
}

// Something lying in a palm: origin where it touches, +Z out of the palm, +Y toward the finger tips.
static gfx::Prop inHand(const std::vector<xform>& b, int hand, int model, vec3 off, float turn, float scale) {
  int f0 = hand ? B_R_FINGER0 : B_L_FINGER0; vec3 w = b[size_t(hand ? B_R_HAND : B_L_HAND)].p, m = b[size_t(f0 + 6)].p, y = normalize(m - w), thumb = normalize(b[size_t(f0 + 3)].p - b[size_t(f0 + 12)].p), x = hand ? thumb : thumb * -1.0f, z = normalize(cross(x, y)); x = cross(y, z);
  gfx::Prop p; p.model = model; p.pos = lerp(w, m, 0.60f) + (thumb * off.x + y * off.y + z * (off.z + 0.016f)) * scale; p.rot = lookRot(z, y) * axisAngle({0, 0, 1}, turn); return p;
}
void Game::draw(int w, int h, GLuint target) {
  gfx::Frame& f = frame_; f.people.clear(); f.props.clear(); f.sprites.clear(); f.time = time_; f.cam = rig.cam; f.cut = rig.cut; rig.cut = false; float asp = float(w) / h; if (asp < 1.6f) f.cam.fov = 2 * atanf(tanf(f.cam.fov * 0.5f) * 1.6f / asp);
  if (mode != Mode::Card) { world_.submit(f); duel_.submit(f); const bool fighting = mode == Mode::Fight || mode == Mode::Match; const vec3 middle = fighting ? (duel_.a[0].chest() + duel_.a[1].chest()) * 0.5f : f.cam.at; int k = 0;
    Actor* cast[6] = {&cast_.lonnie, &cast_.strother, &cast_.wyatt, &cast_.ofelia, &cast_.driver, &cast_.kid}; for (Actor* a : cast) { float& s = aside_[k]; const float want = fighting && inTheWay(a->pos, f.cam.eye, middle) ? 0.0f : 1.0f, own = a->fade; s = f.cut || crowd_.atOnce || !fighting ? want : s + (want - s) * 0.16f; a->fade = own * s; a->submit(f, 10 + k++); a->fade = own; }
    for (auto& h : held_) { bool gone = h.who->bones.empty(); for (k = 0; k < 6; k++) gone |= h.who == cast[k] && aside_[k] < 0.5f; if (!gone) f.props.push_back(inHand(h.who->bones, h.hand, h.model, h.off, h.turn, h.who->scale)); }
    crowd_.submit(f, f.cam.eye, middle); fx_.submit(f); }
  float key = 0; if (mode == Mode::Intro || mode == Mode::Won || mode == Mode::Corner || mode == Mode::Failed) for (auto& p : f.people) key = maxf(key, 1 - smoothstepf(0.7f, 1.3f, length(p.bones[B_HEAD].p - f.cam.at)));      // the soft light is for faces: none on a truck door
  world_.light(f, time_, key); if (versusMode()) shine(f); if (mode == Mode::Select || mode == Mode::FaceOff || mode == Mode::Result) studio(f); gfx::Look& L = f.look; L = gfx::Look(); L.exposure = world_.hour == 2 ? 0.66f : world_.hour == 1 ? 0.92f : 1.0f; L.wet = world_.wet * (world_.hour == 2 ? 0.8f : 1.0f); L.bloom = world_.hour == 2 ? 0.018f : 0.05f; L.read = read_ * 0.85f; { auto knock = [](float d) { return expf(-d * d); }; const float p = beat_ - floorf(beat_), thump = minf(knock((p - 0.10f) / 0.07f) + 0.7f * knock((p - 0.34f) / 0.10f), 1), neck = mode == Mode::Fight && (fight.f[0].state == P_CHOKE || fight.f[0].state == P_STUFF) ? 0.55f * fight.choke : 0; L.hurt = sat(maxf(maxf(hurt_, neck), low_ * (0.62f + 0.38f * thump))); L.saturation = 1 - 0.45f * low_;
    if (mode == Mode::Match) { float h[2]; for (int i = 0; i < 2; i++) h[i] = human_[i] || demo ? sat(maxf(hurtOf_[i], lowOf_[i] * (0.62f + 0.38f * thump))) : 0; if (human_[0] && !human_[1]) h[1] = h[0]; L.hurt = h[0]; L.hurtR = h[1]; L.saturation = 1 - 0.30f * minf(human_[0] && !human_[1] ? lowOf_[0] : maxf(lowOf_[0], lowOf_[1]), 1); } } L.fade = mode == Mode::Card ? 1 : director.dark(); L.bars = bars_; L.dust = world_.later ? 0.5f : 1; if (world_.later && !world_.hour) { L.moon = 7.0f; L.exposure = 1.25f; } L.shutter = 0.45f + 0.5f * rig.punched(); L.blur = rig.punched(); gfx::draw(f, w, h, target); if (bare) return;
  ui::begin(w, h); bool sceneOn = mode == Mode::Intro || mode == Mode::Won;
  if (tape_ >= 0) hud_.phone(tape_);
  if (mode == Mode::Title && notes_.size() > 1) notes_[1] = hud_.touch ? "Pick anybody, fight anybody" : "Two controllers, one couch"; if (mode == Mode::Title && !paused) hud_.title(menu_, notes_, hud_.still ? 9.0f : modeT, director.dark()); if (mode == Mode::Select) hud_.fighters(screen_, modeT, director.dark()); if (mode == Mode::FaceOff) { const int w2[2] = {screen_.side[0].at, screen_.side[1].at}; hud_.faceOff(w2, modeT, director.dark()); }
  hud_.waiting = paused; hud_.night = world_.hour == 2 ? 0.26f : world_.hour == 1 ? 0.40f : 0.52f; if (mode == Mode::Match) { hud_.match(match, rig, human_, paused ? 0.0f : match.phase == PH_BREAK ? 1.0f : director.dark(), dt_); if (match.phase == PH_BREAK && !paused) hud_.roundOver(match, score_, over_, 1); } if (mode == Mode::Result) hud_.result(match, menu_, score_, modeT);
  if (mode == Mode::Fight) hud_.fight(fight, rig, paused ? 0.0f : director.dark(), dt_); if (mode == Mode::Intro && !paused && place_ >= 0 && place_ < 4.8f) hud_.place("THE FLARE STACK ICEHOUSE", world_.hour == 2 ? "US 285, Sorrel County. Payday Friday, 2:40 p.m." : world_.hour == 1 ? "US 285, Sorrel County. Payday Friday, 7:50 p.m." : "US 285, Sorrel County. Payday Friday, 11:40 p.m.", place_); if (sceneOn && !paused) hud_.skipHint(sat(skip_)); if (mode == Mode::Corner && cornerPick_ && !paused) { hud_.bars(fight, smooth01(pickT_ * 3), dt_); hud_.corner(menu_, smooth01(pickT_ * 3), 1 - pickT_ / 14); } if (mode == Mode::Failed && tape_ < 0) hud_.failed(menu_, why_.c_str(), tip_.c_str(), modeT); if (mode == Mode::Card) hud_.ending(fight, losses, menu_, modeT);
  hud_.called = versusMode(); if (mode != Mode::Card && mode != Mode::Title && !paused) hud_.talk(voice_, sceneOn); if (paused) { const Style* moves[2] = {match.style[0], match.style[1]}; if (mode == Mode::Title) hud_.settings(pause_, speed.c_str(), 1); else hud_.pause(pause_, speed.c_str(), 1, mode == Mode::Match && moves[0] && moves[1] ? moves : nullptr); } ui::end(target);
}
}  // namespace game
