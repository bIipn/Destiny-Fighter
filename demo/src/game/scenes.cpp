// The scenes around the fight, staged on the marks in env/scene.txt. The words are in audio/voice.txt; the pages they come from are scenes 0.4 to 0.6 of the Prologue.
#include "game/game.h"
#include "game/library.h"

namespace game {
using namespace fight;
namespace {
vec3 M(const char* n, vec3 f = {}) { return markPos(n, f); }
void put(Actor& a, const char* mark, vec3 f, float yaw) { a.pos = M(mark, f); a.yaw = markYaw(mark, yaw); a.vel = {}; a.plant = 0; a.fade = 1; a.look = 0; a.watching = nullptr; a.face = FACE_REST; a.snap(); }
void face(Actor& a, vec3 at) { a.yaw = yawOf(at - a.pos); }
const Clip* C(const char* n, const char* f = "boone/stance") { return clip(n, f); }
void watch(Actor& a, const Actor& b, float k = 0.7f) { a.watching = &b; a.look = k; }
// Up on a pickup's front bumper, for a man who wants to be heard. Which truck counts from 0, as in env/scene.txt; this fits a crew cab.
vec3 onBumper(size_t truck, float& yaw) { const auto& ts = arena().scene.trucks; if (truck >= ts.size()) { yaw = -1.4f; return {7.6f, 0.77f, -1.2f}; } yaw = ts[truck].yaw; return ts[truck].pos + rotate(yawQuat(yaw), {0, 0.777f, 2.815f}); }
}

// Everybody at the places they keep all night.
void Game::stage() {
  walks_.clear(); held_.clear(); helpT_ = -1; rollT_ = -1; winTo_ = 0; crowd_.hidden = world_.later; still_ = 0;
  put(cast_.strother, "strother", {10.2f, 0.8f, 9.5f}, -2.3f); cast_.strother.play(C("scene/strother_seeds", "crowd/sit_1"));
  put(cast_.driver, "driver", {12.4f, 0, 9.0f}, -2.3f); cast_.driver.play(C("scene/boone_stand", "crowd/idle_2"));
  put(cast_.ofelia, "ofelia", {-5.0f, 0, -2.2f}, 1.2f); cast_.ofelia.play(C("scene/ofelia_arms", "crowd/f_idle_1"));
  put(cast_.wyatt, "wyatt", {5.2f, 0, -2.4f}, -1.1f); cast_.wyatt.play(C("crowd/cheer_4", "crowd/idle_1"));
  put(cast_.kid, "kid", {4, 3.6f, -19}, 0); cast_.kid.play(C("crowd/idle_4"));
  put(cast_.lonnie, "corner_lonnie", {4.6f, 0, -3.4f}, -0.9f); cast_.lonnie.play(C("scene/lonnie_hype_1", "crowd/cheer_1"));
}
void Game::hold(const Actor& a, int hand, const char* n, vec3 off, float turn) { int m = arenaModel(n); if (m >= 0) held_.push_back({&a, hand, m, off, turn}); }
void Game::walk(Actor& a, vec3 to, float s, const char* n) { walks_.push_back({&a, a.pos, to, 0, s}); a.yaw = yawOf(to - a.pos); a.vel = (to - a.pos) * (1 / s); a.plant = 0; a.play(C(n, "boone/stance"), 0.25f); }

void Game::titleScene() {   // his back, and all those lamps
  stage(); duelOn_ = false; Actor& B = duel_.a[0]; duel_.a[1].fade = cast_.lonnie.fade = cast_.ofelia.fade = cast_.wyatt.fade = 0; B.fade = 1; B.pos = {-1.35f, 0, 0.26f}; B.yaw = 1.62f; B.vel = {}; B.plant = 0; B.look = 0; B.watching = nullptr; B.play(C("scene/boone_stand")); B.face = FACE_CALM; B.snap();
  director.start(&rig, &voice_); director.setFade(0); director.cut(fixed({-4.30f, 1.22f, 0.20f}, {0.0f, 1.34f, -0.56f}, 40, {0.020f, 0.002f, 0.006f}, {0.020f, 0, 0.004f}, 0.006f), 0.7f).fade(1, 1.8f).wait(1e6f);
}

void Game::intro() {
  stage(); duelOn_ = false; Actor &B = duel_.a[0], &T = duel_.a[1], &L = cast_.lonnie, &W = cast_.wyatt, &O = cast_.ofelia, &S = cast_.strother; crowd_.reset();
  put(B, "cooler", {3.4f, 0, -3.9f}, -0.75f); B.play(C("scene/boone_sit_tape")); B.face = FACE_CALM; put(T, "truck_start", {0, 0, 1.6f}, PI); T.pos = {-0.4f, 0, 3.6f}; T.yaw = PI; T.play(C("scene/truck_stand", "truck/stance")); T.face = FACE_CALM;
  L.pos = {0.7f, 0, -1.2f}; L.yaw = -1.4f; L.play(C("scene/lonnie_hype_1", "crowd/cheer_1")); L.snap(); vec3 tape = M("tape", {2.9f, 0, -3.4f}); float tapeYaw = yawOf(B.pos - tape); float bumperYaw = 0; vec3 bumper = onBumper(1, bumperYaw);
  director.start(&rig, &voice_); director.setFade(0); vec3 fl = normalize(flat(arena().scene.flare)), side = cross(fl, {0, 1, 0});
  director.act([=, this] { place_ = 0; energy_ = 0.45f; mood_ = 0; }).cut(fixed(fl * -15.0f + side * 3.0f + vec3{0, 6.4f, 0}, fl * 1.5f + vec3{0, 0.4f, 0}, 40, vec3{0, -0.42f, 0} + fl * 0.55f)).fade(1, 1.4f, false).wait(4.2f)
    .cut(closeUp(S, 0.55f, 1.55f, -0.10f, 30, 0.05f)).wait(2.4f)
    .act([&] { L.play(C("scene/lonnie_hype_1", "crowd/cheer_1"), 0.3f); L.face = FACE_JOY; }).cut(closeUp(L, -0.45f, 2.2f, -0.16f, 34, 0.06f)).say("in_01", 0.05f)
    .act([&] { L.play(C("scene/lonnie_hype_2", "crowd/cheer_2"), 0.25f); }).say("in_02", 0.15f)
    .act([=, &B, &L] { L.pos = B.pos + yawDir(B.yaw) * 1.15f + vec3{0.35f, 0, 0}; face(L, B.pos); L.snap(); L.play(C("scene/lonnie_talk_1", "crowd/talk_1")); L.face = FACE_LAUGH; watch(L, B); watch(B, L, 0.35f); }).cut(over(B, L, -1, 36, 0.85f)).say("in_03", 0.5f)
    // the tape goes on, and the kid from the rig has a problem
    .act([=, &L, &B, &W] { L.pos = tape; L.yaw = tapeYaw; L.snap(); L.play(C("scene/lonnie_tape", "crowd/idle_2")); L.face = FACE_CALM; L.look = 0; W.pos = B.pos + rotate(yawQuat(B.yaw), {1.15f, 0, 0.75f}); face(W, B.pos); W.snap(); W.play(C("scene/wyatt_talk", "crowd/talk_2")); W.face = FACE_WORRY; watch(W, B); watch(B, W); }).act([=] { aud::play("tape_rip", tape + vec3{0, 0.9f, 0}, 0.9f); }).cut(over(B, W, 1, 34, 0.75f)).say("in_04", 0.25f)
    .cut(closeUp(B, -0.88f, 1.05f, 0.02f, 30, 0.02f)).say("in_05", 0.15f).cut(over(B, W, 1, 32, 0.75f)).say("in_06", 0.15f).cut(closeUp(B, -0.84f, 0.95f, 0.02f, 29, 0.02f)).say("in_07", 0.5f)
    .cut(over(B, W, 1, 32, 0.75f)).act([&] { W.play(C("scene/wyatt_nod", "crowd/idle_1"), 0.2f); }).wait(1.1f)
    // the money
    .act([=, &L, &O, &W] { W.fade = 0; O.pos = tape + rotate(yawQuat(tapeYaw), {-1.15f, 0, -0.35f}); face(O, tape); O.snap(); O.play(C("scene/ofelia_hold", "crowd/f_idle_2")); O.face = FACE_ANGRY; watch(O, L); face(L, O.pos); L.snap(); L.play(C("scene/lonnie_listen", "crowd/idle_1")); L.face = FACE_WORRY; watch(L, O); }).cut(over(L, O, 1, 36, 0.8f)).say("in_08", 0.2f).cut(closeUp(L, -0.4f, 1.1f, 0.0f, 32)).say("in_09", 0.45f)
    .act([=, &L, &B] { L.pos = tape; L.yaw = tapeYaw; L.snap(); L.play(C("scene/lonnie_tape", "crowd/idle_2")); L.face = FACE_CALM; watch(L, B); watch(B, L); aud::play("tape_rip", tape + vec3{0, 0.9f, 0}, 0.8f, 1.06f); }).cut(closeUp(L, 0.55f, 1.0f, 0.03f, 31, 0.02f)).say("in_10", 0.25f).cut(closeUp(B, -0.90f, 0.95f, 0.02f, 29, 0.02f)).say("in_11", 0.25f).cut(closeUp(L, 0.55f, 1.0f, 0.03f, 31)).say("in_12", 0.5f)
    // barn rules
    .act([=, this, &L, &O, &W] { L.pos = bumper; L.yaw = bumperYaw; L.look = 0; L.snap(); L.play(C("scene/lonnie_hype_3", "crowd/cheer_3")); L.face = FACE_JOY; put(O, "ofelia", {-5.0f, 0, -2.2f}, 1.2f); O.play(C("scene/ofelia_arms", "crowd/f_idle_1")); O.face = FACE_ANGRY; put(W, "wyatt", {5.2f, 0, -2.4f}, -1.1f); W.play(C("crowd/idle_3")); energy_ = 0.62f; aud::play("hood_dent", bumper, 1); aud::play("phone_beep", bumper, 0.6f); }).cut(closeUp(L, -0.62f, 2.7f, -0.42f, 38, 0.08f)).say("in_13", 0.1f)
    .cut(fixed(flat(bumper) + yawDir(bumperYaw - 0.10f) * 6.6f + vec3{0, 1.25f, 0}, flat(bumper) + yawDir(bumperYaw - PI * 0.5f) * -1.5f + vec3{0, 2.0f, 0}, 40, yawDir(bumperYaw) * -0.30f, yawDir(bumperYaw - PI * 0.5f) * 0.09f)).act([&] { L.play(C("scene/lonnie_hype_4", "crowd/cheer_4"), 0.3f); }).say("in_14", 0.15f).cut(closeUp(O, -0.35f, 1.25f, 0.02f, 30, 0.03f)).say("in_15", 0.25f)
    .act([&, this] { L.play(C("scene/lonnie_hype_2", "crowd/cheer_2"), 0.2f); energy_ = 0.85f; mood_ = 0.6f; crowd_.cheer(1, 5); aud::play2d("crowd_cheer", 0.8f); }).cut(closeUp(L, -0.55f, 2.3f, -0.30f, 36, 0.10f)).say("in_16", 0.15f).act([&] { L.play(C("scene/lonnie_talk_2", "crowd/talk_1"), 0.25f); watch(L, B, 0.6f); }).say("in_17", 0.05f).cut(closeUp(B, 0.35f, 1.0f, 0.0f, 29, 0.02f)).say("in_18", 0.1f).cut(closeUp(L, -0.50f, 1.7f, -0.16f, 33)).say("in_19", 0.35f)
    // Truck
    .act([&, this] { T.yaw = PI + 0.95f; T.snap(); T.play(C("scene/truck_hairtie", "truck/stance")); energy_ = 0.9f; mood_ = -0.7f; crowd_.cheer(-1, 5); aud::play2d("crowd_roar", 0.7f); }).cut([&T](gfx::Camera& c, float t) { vec3 h = lerp(T.bone(B_R_HAND), T.bone(B_L_HAND), 0.4f); float k = smoothstepf(1.7f, 2.7f, t); c.at = lerp(h, T.headCenter() + vec3{0, -0.18f, 0}, k); c.eye = c.at + yawDir(T.yaw + 0.34f) * lerpf(0.75f, 1.75f, k) + vec3{0, lerpf(0.02f, -0.16f, k), 0}; c.fov = 34 * DEG; c.focus = length(c.at - c.eye); c.aperture = 0.010f; }).wait(4.6f)
    // to the middle
    .act([=, this, &B, &L, &O] { B.look = 0; B.play(C("scene/boone_rise"), 0.15f); L.pos = tape + vec3{0.5f, 0, -0.5f}; L.fade = 0; face(L, {0, 0, 0}); L.snap(); L.play(C("scene/lonnie_listen", "crowd/idle_1")); L.face = FACE_WORRY; O.pos = {2.35f, 0, -4.75f}; face(O, {0, 0, 0}); O.snap(); energy_ = 0.7f; mood_ = 0; }).cut(closeUp(B, 0.55f, 2.35f, -0.30f, 40, 0.05f)).wait(1.7f)
    .act([&, this] { L.fade = 1; vec3 to{0, 0, -0.62f}; walk(B, to, maxf(length(to - B.pos) / 1.0f, 0.5f), "scene/boone_walk"); vec3 tt{0, 0, 0.62f}; walk(T, tt, maxf(length(tt - T.pos) / 0.95f, 0.5f), "truck/stalk"); }).cut([&B](gfx::Camera& c, float t) { vec3 h = B.headCenter(); c.at = h + vec3{0, -0.25f, 0}; c.eye = h - yawDir(B.yaw) * 1.7f + rotate(yawQuat(B.yaw), {-0.55f, 0, 0}) + vec3{0, 0.02f, 0}; c.fov = 40 * DEG; c.focus = 1.7f; c.aperture = 0.006f; }).wait(2.5f)
    .act([&] { B.pos = {0, 0, -0.62f}; T.pos = {0, 0, 0.62f}; walks_.clear(); B.vel = T.vel = {}; B.yaw = 0; T.yaw = PI; B.snap(); T.snap(); B.play(C("scene/boone_stand")); T.play(C("scene/truck_stand", "truck/stance")); watch(B, T, 0.9f); watch(T, B, 0.9f); B.face = T.face = FACE_CALM; }).cut(fixed({-3.0f, 1.46f, 0.10f}, {0, 1.52f, 0.10f}, 31, {0.10f, 0, 0}, {}, 0.008f)).wait(1.3f).cut(over(B, T, -1, 32, 0.62f)).say("in_20", 0.35f).cut(over(T, B, 1, 32, 0.72f)).say("in_21", 0.3f)
    .act([] { aud::play2d("seed_crack", 1); }).cut(closeUp(S, 0.35f, 1.1f, -0.05f, 28, 0.04f)).wait(1.5f).fade(0, 0.35f).act([this] { go(Mode::Fight); });
}

// ---------------------------------------------------------------- between rounds
void Game::cornerScene() {
  Actor &B = duel_.a[0], &T = duel_.a[1], &L = cast_.lonnie; duelOn_ = false; stage(); put(B, "corner_boone", {3.6f, 0, -3.6f}, -0.8f); B.play(C("scene/boone_sit_ice", "scene/boone_sit_tape")); put(T, "corner_truck", {-3.6f, 0, 3.6f}, 2.3f); T.play(C("truck/winded_loop", "truck/stance_tired")); L.pos = B.pos + yawDir(B.yaw) * 0.95f + rotate(yawQuat(B.yaw), {0.35f, 0, 0}); face(L, B.pos); L.snap(); L.play(C("scene/lonnie_talk_1", "crowd/talk_1")); watch(L, B); watch(B, L); B.face = FACE_CALM;
  float me = fight.f[0].head + fight.f[0].body * 0.6f, him = fight.f[1].head + fight.f[1].body * 0.6f; const char* g = me < him - 0.12f ? "corner_win" : me > him + 0.12f ? "corner_lose" : "corner_even"; const aud::Line* l = aud::pick(g); const char* id = l ? l->id : "ro_even_2"; L.face = me > him + 0.12f ? FACE_WORRY : FACE_JOY; cornerPick_ = false; menu_ = Menu(); menu_.items = {"", "", ""}; menu_.at = 1; pickT_ = 0;
  director.start(&rig, &voice_); director.setFade(0); director.act([] { aud::play2d("ice", 0.8f); }).cut(over(L, B, 1, 38, 0.80f)).fade(1, 0.5f, false).wait(0.5f).cut(over(B, L, -1, 36, 0.80f)).say(id, 0.25f).cut(closeUp(B, -0.75f, 1.10f, -0.05f, 36, 0.006f)).act([this] { cornerPick_ = true; pickT_ = 0; }).wait(1e6f);
}

// ---------------------------------------------------------------- after a win
void Game::wonScene() {
  Actor &B = duel_.a[0], &T = duel_.a[1], &L = cast_.lonnie, &S = cast_.strother, &O = cast_.ofelia; bool late = fight.late, call = fight.result == R_WIN_DECISION; duelOn_ = false; vec3 at = fight.anchor; float yaw = fight.anchorYaw; crowd_.still = 0; for (Actor* a : {&B, &T}) { a->fistK[0] = a->fistK[1] = 0; a->vel = {}; a->plant = 0; a->look = 0; a->watching = nullptr; }
  director.start(&rig, &voice_);
  if (call) {
    at = {}; yaw = 0; director.fade(0, 0.5f).act([&, this] { stage(); B.pos = {0, 0, -0.9f}; T.pos = {0, 0, 0.9f}; B.yaw = 0; T.yaw = PI; B.snap(); T.snap(); B.play(C("boone/stance_tired")); T.play(C("truck/winded_loop", "truck/stance_tired")); watch(B, O, 0.6f); watch(T, O, 0.4f); O.play(C("scene/ofelia_talk", "crowd/f_idle_1")); energy_ = 0.25f; }).cut(closeUp(O, 0.3f, 1.7f, -0.12f, 34, 0.05f)).fade(1, 0.4f).say("wi_house", 0.3f).act([this] { energy_ = 1; mood_ = 0.8f; crowd_.cheer(0, 8); aud::play2d("crowd_roar", 1); }).cut(closeUp(L, 0.3f, 1.4f, 0, 34)).act([&] { L.play(C("scene/lonnie_talk_3", "crowd/talk_1")); L.face = FACE_HURT; }).say("wi_brand", 0.4f);
  }
  auto settle = [&, at, yaw] { for (Actor* a : {&B, &T}) { a->pos = at; a->yaw = yaw; a->snap(); } B.play(C("pair/help_up_b")); T.play(C("pair/help_up_t")); }; vec3 fw = yawDir(yaw), sd = rotate(yawQuat(yaw), {1, 0, 0});
  if (!call) director.fade(1, 0.45f, false);
  if (!late) {
    if (call) director.act([&, at, yaw] { for (Actor* a : {&B, &T}) { a->pos = at; a->yaw = yaw; a->snap(); } B.pos = {0, 0, -0.75f}; T.pos = {0, 0, 0.75f}; B.yaw = 0; T.yaw = PI; if (findClip("pair/handshake_b") && findClip("pair/handshake_t")) { for (Actor* a : {&B, &T}) { a->pos = at; a->yaw = yaw; a->snap(); } B.play(C("pair/handshake_b")); T.play(C("pair/handshake_t")); } else { B.play(C("scene/boone_stand")); T.play(C("scene/truck_stand")); } watch(B, T, 0.9f); watch(T, B, 0.9f); }).cut(both(B, T, 0.12f, 34, 0.42f, -0.04f)).wait(findClip("pair/handshake_b") ? 3.4f : 2.6f);
    else director.act([this] { still_ = 1; energy_ = 0.12f; }).act(settle).cut(fixed(at + sd * 2.6f - fw * 1.3f + vec3{0, 0.72f, 0}, at + fw * 0.25f + vec3{0, 0.78f, 0}, 40, sd * -0.10f, {0, 0.05f, 0}, 0.005f)).wait(2.2f).cut(both(B, T, 0.45f, 36, 0.34f, 0.05f)).wait(2.2f).cut(both(B, T, -0.62f, 34, 0.30f, -0.05f)).wait(1.8f);
    director.act([&] { S.play(C("scene/strother_stop", "scene/strother_seeds"), 0.2f); watch(S, B, 0.3f); }).cut(closeUp(S, 0.3f, 1.05f, -0.04f, 27, 0.03f)).wait(2.7f)
      .act([=, this, &B, &L] { still_ = 0; energy_ = 1; mood_ = 0.9f; crowd_.cheer(0, 12); aud::play2d("crowd_roar", 1); aud::play2d("win_theme", 0.8f); aud::play("truck_horn", {8, 1, 4}); aud::play("truck_horn", {-8, 1, -3}, 0.8f, 0.93f); L.pos = at + sd * 1.7f - fw * 1.3f; face(L, B.pos); L.snap(); L.play(C("scene/lonnie_hype_4", "crowd/cheer_4")); L.face = FACE_JOY; cast_.wyatt.play(C("crowd/cheer_6", "crowd/cheer_1")); cast_.wyatt.face = FACE_JOY; B.play(C("scene/boone_stand"), 0.4f); }).cut(fixed(at - fw * 4.0f + sd * 2.4f + vec3{0, 1.9f, 0}, at + vec3{0, 1.1f, 0}, 44, fw * 0.25f + vec3{0, 0.10f, 0})).wait(3.6f).cut(closeUp(cast_.wyatt, 0.3f, 1.6f, -0.1f, 34)).wait(1.4f);
  } else {
    director.act([this] { mood_ = -1; energy_ = 0.7f; aud::play2d("crowd_boo", 1); voice_.group("crowd_late", 1, 8); }).act([&, at, yaw] { for (Actor* a : {&B, &T}) { a->pos = at; a->yaw = yaw; a->snap(); } B.play(C("pair/help_refused_b", "pair/help_up_b")); T.play(C("pair/help_refused_t", "pair/help_up_t")); }).cut(both(B, T, -0.35f, 38, 0.40f, -0.18f)).wait(5.4f).cut(closeUp(B, 0.4f, 1.2f, 0, 31, 0.03f)).wait(1.6f).act([&] { S.play(C("scene/strother_seeds", "crowd/sit_1")); aud::play2d("seed_crack", 1); }).cut(closeUp(S, 0.3f, 1.05f, -0.04f, 27, 0.03f)).wait(2.6f);
  }
  director.fade(0, 0.9f).act([this] { payoff(); });
}

void Game::payoff() {   // later: the lot is nearly empty
  Actor &B = duel_.a[0], &T = duel_.a[1], &L = cast_.lonnie, &S = cast_.strother; bool late = fight.late; world_.set(true); stage(); crowd_.hidden = true; cast_.wyatt.fade = cast_.ofelia.fade = cast_.kid.fade = cast_.driver.fade = 0; energy_ = 0; mood_ = 0;
  put(L, "payoff_lonnie", {1.2f, 0, -7.0f}, -0.6f); put(B, "payoff_boone", {0.2f, 0, -6.6f}, 0.3f); put(T, "payoff_truck", {-7.5f, 0.75f, 5.0f}, 2.2f); L.play(C("scene/lonnie_count", "crowd/idle_2")); B.play(C("scene/boone_sit_ice", "scene/boone_sit_tape")); T.play(C("scene/truck_sit_phone", "crowd/sit_1")); L.face = FACE_JOY; B.face = FACE_CALM; watch(B, L, 0.3f); hold(B, 0, "ice_bag"); hold(L, 0, "bills"); hold(T, 0, "phone"); S.fade = 0; vec3 mid = (L.pos + B.pos) * 0.5f, fw = yawDir(B.yaw), sd = rotate(yawQuat(B.yaw), {1, 0, 0}); world_.work(flat(mid) + sd * 2.6f + fw * 1.4f + vec3{0, 2.55f, 0}, flat(mid) + vec3{0, 0.9f, 0}, 9.0f);
  director.start(&rig, &voice_); director.setFade(0); director.act([] { aud::play("engine_leave", {12, 1, 8}, 0.8f); aud::play("tire_gravel", {9, 0, 7}, 0.7f); }).cut(fixed(mid + fw * 5.2f + sd * 1.6f + vec3{0, 1.5f, 0}, mid + vec3{0, 1.15f, 0}, 38, fw * -0.12f)).fade(1, 1.6f).wait(1.4f)
    .cut(closeUp(L, -0.5f, 1.45f, 0.02f, 34, 0.03f)).act([] { aud::play2d("money", 0.8f); }).say("ou_01", 0.35f).cut(over(B, L, 1, 38, 0.8f)).say("ou_02", 0.15f).cut(closeUp(B, 0.5f, 1.05f, 0.0f, 30, 0.02f)).act([&] { watch(B, L, 0.9f); }).say("ou_03", 0.3f).cut(closeUp(L, -0.4f, 1.15f, 0.0f, 31)).act([&] { L.play(C("scene/lonnie_listen", "crowd/idle_1"), 0.2f); watch(L, B); L.face = FACE_WORRY; }).say("ou_04", 0.8f).say("ou_05", 0.5f)
    .cut(closeUp(T, 0.5f, 2.3f, 0.1f, 32, 0.05f)).wait(3.4f)
    .act([&] { L.play(C("scene/lonnie_talk_2", "crowd/talk_2"), 0.3f); L.face = FACE_CALM; watch(L, B, 0.9f); }).cut(closeUp(L, -0.45f, 1.05f, 0.02f, 30, 0.02f)).say("ou_06", 0.2f).act([&] { L.again(C("scene/lonnie_snap", "crowd/talk_2"), 0.12f); }).wait(0.35f).act([] { aud::play2d("finger_snap", 1); }).wait(0.7f).say("ou_07", 0.7f).cut(closeUp(B, 0.42f, 0.98f, 0.0f, 29, 0.02f)).say("ou_08", 0.55f).cut(over(B, L, 1, 34, 0.72f)).say("ou_09", 0.6f);
  if (late) director.act([&] { L.look = 0; }).say("ou_late", 0.5f);
  // Strother never got out. The tinted window comes down an inch and goes back up, and the pickup leaves without hurrying.
  hTruck2_ = aud::loop("engine_idle", world_.truckPoint({0, 0.8f, 2.0f}), 0.0f); vec3 door = world_.truckPoint({-0.98f, 1.40f, 0.42f}), eye = world_.truckPoint({-2.60f, 1.30f, 1.95f}), tail = world_.truckPoint({0, 0.95f, -3.4f}), pile = flat(M("strother")) + vec3{0, 0.03f, 0}, away = normalize(flat(world_.truckPoint({0, 0, 1}) - world_.truckPoint({0, 0, 0}))), left = cross({0, 1, 0}, away);
  director.act([this, door] { if (hTruck2_) aud::gain(hTruck2_, 0.8f, 0.6f); world_.work(world_.truckPoint({-3.4f, 2.7f, 4.2f}), door, 13.0f); }).cut(fixed(eye, door, 30, normalize(door - eye) * 0.05f, {}, 0.007f)).wait(late ? 0.5f : 1.0f);
  if (!late) director.act([this] { aud::play2d("window_down", 0.9f); winTo_ = 1; }).wait(2.3f).act([this] { aud::play2d("window_up", 0.9f); winTo_ = 0; }).wait(1.1f);
  vec3 low = pile - away * 2.05f + left * 0.42f + vec3{0, 0.24f, 0};
  director.cut([=](gfx::Camera& c, float t) { float k = smooth01(sat((t - 0.7f) / 1.3f)); c.eye = low; c.at = lerp(pile + vec3{0, 0.36f, 0}, tail + away * 2.0f + vec3{0, -0.18f, 0}, 0.45f + 0.35f * k); c.fov = 33 * DEG; c.focus = lerpf(length(pile - low), length(tail - low) + 1.0f, k); c.aperture = 0.010f; }).wait(0.9f)
    .act([this] { rollT_ = 0; aud::play("engine_leave", world_.truckPoint({0, 0.8f, 0}), 1); aud::play("tire_gravel", world_.truckPoint({0, 0, -2}), 0.8f); }).wait(4.2f).fade(0, 1.6f).act([this] { go(Mode::Card); });
}

// ---------------------------------------------------------------- after a loss
void Game::failScene() {
  static const char* kId[6] = {"de_mailbox", "de_nojab", "de_slip", "de_early", "de_mount", "de_decision"}; static const char* kWhy[6] = {"You stood in front of him.", "You never stuck the jab in his face.", "You heard his back foot. You didn't move.", "You shot before he swung.", "You had him on his back and gave it up.", "Three rounds, no finish. Ofelia called it for Truck."};
  int m = int(fight.miss); why_ = kWhy[m]; tip_ = losses == 2 ? "Before every big right hand his back foot digs into the gravel. Listen for the crunch, then slip." : losses >= 3 ? "Truck pulled a double shift today. You can take him tired if you want." : ""; const char* extra = losses == 2 ? "de_tape" : losses == 3 ? "de_assist" : nullptr;
  menu_ = Menu(); menu_.items = {"Run it back"}; if (haveBell_) menu_.items.push_back("From the last bell"); if (losses >= 3) menu_.items.push_back(assist_ ? "Truck at full strength" : "Take him tired (easier)"); menu_.items.push_back("Quit to the title"); Actor &B = duel_.a[0], &L = cast_.lonnie; duelOn_ = false; stage(); put(B, "corner_boone", {3.6f, 0, -3.6f}, -0.8f); B.play(C("scene/boone_sit_ice", "scene/boone_sit_tape")); L.pos = B.pos + yawDir(B.yaw) * 1.05f + rotate(yawQuat(B.yaw), {0.3f, 0, 0}); face(L, B.pos); L.snap(); L.play(C("scene/lonnie_talk_3", "crowd/talk_1")); watch(L, B); watch(B, L, 0.3f); B.face = FACE_WORRY; duel_.a[1].fade = 0;
  director.start(&rig, &voice_); director.setFade(0); director.act([] { aud::play2d("failed", 1); }).cut(over(B, L, -1, 36, 0.85f)).fade(1, 0.7f).wait(0.6f).say(kId[m], 0.4f);
  if (losses == 2) {   // Wyatt has it on his phone: the foot digs in, and only then does the hand come
    Actor &T = duel_.a[1], &W = cast_.wyatt; W.pos = B.pos + rotate(yawQuat(B.yaw), {1.05f, 0, 0.70f}); face(W, B.pos); W.snap(); W.play(C("scene/wyatt_talk", "crowd/phone_1")); W.face = FACE_CALM; watch(W, B);
    director.act([&] { watch(B, W, 0.8f); }).cut(over(B, W, 1, 34, 0.75f)).say("de_tape", 0.1f).act([&, this] { tape_ = 0; T.fade = 1; T.pos = {0, 0, 0.6f}; T.yaw = PI; T.vel = {}; T.look = 0; T.face = FACE_ANGRY; T.again(C("truck/wide_right"), 0.05f, 0, 0.34f); T.snap(); }).cut([&T](gfx::Camera& c, float t) { float k = smoothstepf(1.0f, 2.0f, t); vec3 f = T.footPos(1), h = T.chest(); c.at = lerp(f + vec3{0, 0.12f, 0}, h, k); c.eye = c.at + yawDir(T.yaw + 1.15f) * -1.0f * lerpf(1.7f, 3.0f, k) * -1.0f + vec3{0, lerpf(0.25f, 0.1f, k), 0}; c.fov = 50 * DEG; c.focus = length(c.at - c.eye); c.aperture = 0; }, 2.2f)
      .wait(4.6f).act([&, this] { tape_ = -1; T.fade = 0; modeT = 1.7f; }).cut(over(B, L, -1, 36, 0.85f)); extra = nullptr;
  }
  if (extra) director.say(extra, 0.3f); director.wait(1e6f);
}
}  // namespace game
