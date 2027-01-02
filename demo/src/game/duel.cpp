#include "game/duel.h"
#include <string>
#include "game/ease.h"
#include "game/library.h"

namespace game {
using namespace fight;
namespace {
// Paired states: the clip, and whether it comes in a left and a right version.
struct PairClip { State s; const char* name; bool sided; bool loop; };
const PairClip kPair[] = {{P_SHOT, "shot"}, {P_STUFF, "stuff"}, {P_CHOKE, "choke_loop", false, true}, {P_CHOKE_OUT, "choke_out"}, {P_CHOKE_FINISH, "choke_finish"}, {P_CLINCH_IN, "clinch_in"}, {P_CLINCH, "clinch_loop", false, true}, {P_CLINCH_OUT, "clinch_out"}, {P_MOUNT, "mount_loop", false, true}, {P_REST, "rest_loop", false, true},
  {P_ELBOW, "elbow", true}, {P_BUCK, "buck", true}, {P_SAVE, "save", true}, {P_THROWN, "thrown", true}, {P_GETUP, "getup", true}, {P_TAP, "tap_loop", false, true}, {P_RELEASE, "release"}, {P_LATE, "late"}, {P_KO_GROUND, "ko_ground"}, {P_KNEE, "knee", true}, {P_SLAM, "slam"}};
// Between some of them there is a way of its own: it plays first, and then the loop begins with its first picture.
struct Link { State from, to; const char* name; bool sided; };
const Link kLink[] = {{P_MOUNT, P_REST, "rest_in"}, {P_REST, P_MOUNT, "rest_out"}, {P_REST, P_ELBOW, "rest_elbow", true}, {P_REST, P_BUCK, "rest_buck", true}, {P_ELBOW, P_TAP, "tap_in"}};

const Blow kBlow[] = {{MV_JAB, "jab", LEFT_ARM, AT_HEAD, false, 0.17f}, {MV_RIGHT, "right", RIGHT_ARM, AT_HEAD, false, 0.17f}, {MV_PAW, "paw", LEFT_ARM, AT_HEAD, false, 0.17f}, {MV_HOOK, "hook", LEFT_ARM, AT_HEAD, true, 0.17f}, {MV_WIDE_RIGHT, "wide_right", RIGHT_ARM, AT_HEAD, true, 0.17f},
  {MV_OVERHAND, "overhand", RIGHT_ARM, AT_HEAD, true, 0.17f}, {MV_UPPER, "upper", RIGHT_ARM, AT_HEAD, false, 0.17f}, {MV_BODY_L, "body_l", LEFT_ARM, AT_BODY, true, 0.17f}, {MV_BODY_R, "body_r", RIGHT_ARM, AT_BODY, false, 0.17f}, {MV_LOW_KICK, "low_kick", RIGHT_LEG, AT_LEG, true, 0.17f}, {MV_BODY_KICK, "body_kick", RIGHT_LEG, AT_BODY, true, 0.17f}, {MV_HIGH_KICK, "high_kick", RIGHT_LEG, AT_HEAD, true, 0.17f}, {MV_SIGNATURE, "sig", RIGHT_ARM, AT_HEAD, true, 0.17f}};

constexpr float PAIR_HIP[2] = {0.9005f, 0.9682f};              // the hips of Boone and Truck, whom the paired clips were made for
constexpr float ENTRY = 8;                                     // Versus goes into the paired takedown at this frame: what comes before is him dropping his hips, for as long as it takes to get there

// Stretch a clip so the moment that matters falls on the frame the rules chose.
float warp(const Clip* c, const char* mark, float frame, float markFrame, float length) {
  float d = c->duration(), h = c->eventTime(mark, d * 0.4f); if (markFrame < 1) return length > 0 ? d * sat(frame / length) : frame / HZ;
  return frame <= markFrame ? h * (frame / markFrame) : h + (d - h) * sat((frame - markFrame) / maxf(length - markFrame, 1));
}
}

// Where in its clip a blow is. The wide right waits for as long as he lets everybody see it coming.
float Duel::blowTime(int w, const Fighter& me, const Clip* c, float tf) const {
  const float hf = float(me.hitFrame); if (me.move != MV_WIDE_RIGHT || tf > hf) return warp(c, "hit", tf, hf, float(me.length));
  const float h = c->eventTime("hit", c->duration() * 0.5f), d = c->eventTime("tell", h * 0.25f), k = clampf(s_[w].tell, 0, hf - 2); return tf <= k && k > 0 ? d * tf / k : d + (h - d) * (tf - k) / maxf(hf - k, 1);
}

const Blow& blowOf(Move m) { for (const Blow& b : kBlow) if (b.m == m) return b; return kBlow[0]; }
bool onFeet(State s) { return s == P_CHOKE || s == P_CLINCH || s == P_STUFF || s == P_CHOKE_OUT || s == P_CLINCH_IN || s == P_CLINCH_OUT || s == P_KNEE; }

bool Duel::create(const Look& one, const Look& two) { const bool a = cast(0, one), b = cast(1, two); return a && b; }
bool Duel::cast(int i, const Look& l) {
  bool ok = true; if (look[i].id != l.id || !a[i].ok()) { a[i] = Actor(); ok = a[i].create(l.id.c_str(), l.scale); if (ok) skin_[i].create(a[i]); }
  look[i] = l; known_[i].clear(); ways_[i].clear(); stands_[i].clear(); a[i].stands = nullptr; paired_ = false; a[i].fitted = nullptr; a[i].wounds = i; a[i].man = !l.beast; a[i].stepTime = l.heavy ? 0.30f : 0.23f; return ok;
}
bool Duel::pairUp(int clips) {
  if (!a[0].ok() || !a[1].ok() || !(look[0].versus || look[1].versus)) return true; if (!paired_) { fit_[0].create(a[0], a[1]); fit_[1].create(a[1], a[0]); paired_ = true; learnt_ = 0; return false; }
  static std::vector<std::string> all; if (all.empty()) { for (auto& pc : kPair) for (const char* side : {"_l", "_r"}) { if (pc.sided) all.push_back(std::string("pair/") + pc.name + side); else if (side[1] == 'l') all.push_back(std::string("pair/") + pc.name); }
    for (auto& l : kLink) for (const char* side : {"_l", "_r"}) if (l.sided || side[1] == 'l') all.push_back(std::string("pair/") + l.name + (l.sided ? side : "")); }
  const size_t common = all.size() * 2;                           // after the ones everybody has: his own special grab
  for (; clips > 0 && learnt_ < common + 2; learnt_++) { const std::string n = learnt_ < common ? all[learnt_ / 2] : look[learnt_ % 2].id + "/sig"; const Clip *b = findClip((n + "_b").c_str()), *t = findClip((n + "_t").c_str()); if (b && t) { fit_[learnt_ % 2].learn(*b, *t); clips--; } }
  return learnt_ >= common + 2;
}
bool Duel::create() { Look b, t; t.id = t.spare = "truck"; t.heavy = true; t.temper = FACE_ANGRY; return create(b, t); }
void Duel::reset(const Bout& f) { for (int i = 0; i < 2; i++) { s_[i] = Side(); strain[i] = 0; a[i].snap(); a[i].fitted = nullptr; } if (!paired_) pairUp(); sway_ = Spring3(); haul_ = {}; ride_ = tussle_ = 0; sweatK = 0; update(f, f, 1, 1 / 60.0f, 1 / 60.0f); }

// His own version of a move, else the common one of Versus, else the one of whoever he borrows from.
const Clip* Duel::own(int w, const char* c, const char* fallback) {
  for (const Known& k : known_[w]) if (k.name == c && k.fallback == fallback) return k.clip;
  const Look& l = look[w]; const Clip* found = nullptr; for (const char* n : {c, fallback}) { const std::string at = std::string("/") + n; if (!found) found = findClip((l.id + at).c_str()); if (!found && l.versus) found = findClip(("vs" + at).c_str()); if (!found) found = findClip((l.spare + at).c_str()); if (!found && l.versus && l.spare != "boone") found = findClip(("boone" + at).c_str()); }
  if (!found) found = clip((l.spare + "/stance").c_str()); known_[w].push_back({c, fallback, found}); return found;
}
const Footing* Duel::footing(int w, const Clip* c) { const auto k = stands_[w].find(c); return k != stands_[w].end() ? &k->second : &(stands_[w][c] = a[w].footing(*c)); }
// His own step-and-drag, if he has one: forward, back, to his left, to his right. He keeps to it until another one is clearly nearer to the way he goes.
const Clip* Duel::stepping(int w, const Fighter& me) {
  static const char* const kStep[4] = {"/step_f", "/step_b", "/step_l", "/step_r"}; int& s = s_[w].step; const vec3 go = rotate(conj(yawQuat(me.yaw)), s_[w].go); if (length(go) < (s < 0 ? 0.30f : 0.12f)) { s = -1; return nullptr; }
  const float way[4] = {go.z, -go.z, go.x, -go.x}; int best = 0; for (int i = 1; i < 4; i++) if (way[i] > way[best]) best = i; if (s < 0 || way[best] > way[s] * 1.35f + 0.05f) s = best; return findClip((look[w].id + kStep[s]).c_str());
}
const Clip* Duel::pair(int w, const char* c, const char* fallback) { const char* part = w == top_ ? "_b" : "_t"; for (const char* n : {c, fallback}) if (const Clip* k = findClip((std::string("pair/") + n + part).c_str())) return k; return clip((std::string("pair/mount_loop") + part).c_str()); }

void Duel::event(const Event& e, const Bout& f) {
  const int w = e.who, o = 1 - w, shot = f.top, held = 1 - f.top;       // shot: who has Boone's part: he shoots, he is on top, it is his neck
  if (e.type == E_SWING) { s_[w].missed = false; s_[w].tell = 0; if (together(f.f[w].state) && (e.move == MV_BODY_L || e.move == MV_BODY_R)) { s_[w].short_ = 0; s_[w].hand = e.move == MV_BODY_L ? 0 : 1; if (const Clip* k = findClip((std::string("pair/clinch_body_") + (s_[w].hand ? "r" : "l") + (w == f.top ? "_b" : "_t")).c_str())) a[w].strike(k, s_[w].hand, 0.70f); } }      // chest to chest a punch has no state of its own; a knee has one, and both his hands stay where they hold
  if (e.type == E_TELL) s_[w].tell = float(f.f[w].frame);
  if (e.type == E_WHIFF || e.type == E_SLIPPED) s_[e.type == E_SLIPPED ? o : w].missed = true;
  if (e.type == E_HIT || e.type == E_BLOCK || e.type == E_ELBOW) struck(w, e, f);
  if (e.type == E_PEEL) {                            // one pull at the hands that hold him: he wrenches, and both of them lurch
    pull_ = -pull_; const float k = 0.75f + 0.5f * e.power, away = w == f.top ? 1.0f : -1.0f; const quat y = yawQuat(f.anchorYaw);
    haul_ += vec3{1.5f * pull_, 3.2f * pull_, -1.0f * away} * k; s_[w].tug += rotate(y, {-4.5f * away, 5.0f * pull_, 3.2f * pull_}) * k; s_[o].tug += rotate(y, {2.0f * away, -2.6f * pull_, -2.6f * pull_}) * k; s_[w].drop -= 0.035f * k;
  }
  if (e.type == E_SQUEEZE) { const quat y = yawQuat(f.anchorYaw); haul_ += {-0.9f * pull_, -1.6f * pull_, 1.0f}; s_[held].tug += rotate(y, {-4.0f, 0, 2.2f * pull_}); s_[shot].tug += rotate(y, {3.4f, 0, 0}); s_[shot].drop += 0.05f; }       // and the other man cranks down on it
  if (e.type == E_STUFFED || e.type == E_CLINCH) sway_.v += {0.3f * pull_, 0.5f * pull_, 0.5f};
  if (e.type == E_LAND) { a[w].flinch(yawDir(f.anchorYaw) * -1.0f, 0.25f); s_[w].hurt = 0.9f; }
}

// Two men who have hold of each other are never still. They lean on one another, drop their hips, shuffle round for a grip, give a little and take it back.
void Duel::tussle(const Bout& f, float dt) {
  const State s = f.f[0].state; const float want = s == P_CHOKE ? 1.0f : s == P_CLINCH || s == P_KNEE ? 0.9f : s == P_STUFF ? 0.45f : s == P_CLINCH_IN ? 0.5f : s == P_CHOKE_OUT || s == P_CLINCH_OUT ? 0.12f : s == P_MOUNT || s == P_REST ? 0.10f : 0;
  tussle_ += (want - tussle_) * damp(want > tussle_ ? 7.0f : 6.0f, dt); const float k = tussle_; ride_ += ((s == P_MOUNT || s == P_REST ? 0.42f : 0) - ride_) * damp(4, dt); if (want > 0.4f || ride_ > 0.05f) swayT_ += dt; const float t = swayT_;      // ride_: on top of him there is no pulling, but a big man breathing hard under you moves you all the time
  auto n = [&](float r, int i) { return noise1(t * r, i) + 0.45f * noise1(t * r * 2.3f, i + 40); };
  const float u = damp(20, dt);                      // a pull is muscle, not a hammer: it comes on over a few hundredths of a second
  sway_.v += haul_ * u; haul_ = haul_ * (1 - u); for (Side& S : s_) { S.lean.v += S.tug * u; S.tug = S.tug * (1 - u); const float d = S.drop * u; S.sink = maxf(S.sink + d, -0.02f); S.drop -= d; }
  sway_.step(vec3{0.17f * n(0.75f, 1), 0.46f * n(0.55f, 2), 0.10f * n(0.9f, 3)} * k, 2.1f, 0.60f, dt);
  const quat y = yawQuat(f.anchorYaw); const float heave = n(0.8f, 4);
  for (int w = 0; w < 2; w++) {
    const float me = w != top_ ? -0.8f : 1.0f; Side& S = s_[w];
    S.lean.step(rotate(y, vec3{0.20f * n(1.1f, 5 + w * 9), 0.26f * n(0.9f, 6) * me, 0.17f * n(1.0f, 7) * me}) * maxf(k, ride_) + rotate(y, vec3{0.075f * sinf(t * (w != top_ ? 3.5f : 2.9f)), 0, 0}) * ride_, 2.4f, 0.50f, dt); S.sink += ((onFeet(s) ? k * (0.050f + 0.050f * heave * me) : 0) - S.sink) * damp(9, dt);
  }
}

void Duel::drive(int w, const Bout& was, const Bout& now, float alpha, float dt) {
  const Fighter &me = now.f[w], &old = was.f[w], &him = now.f[1 - w]; Actor& A = a[w]; Side& S = s_[w]; const Look& L = look[w]; const bool shot = w == now.top; const float tf = S.tf = float(me.frame) + alpha; bool fresh = me.state != S.state || me.dir != S.dir || int(me.move) != S.move || me.frame < S.frame;
  bool tied = together(me.state); const float slip = old.state == me.state && old.frame <= me.frame ? alpha : 1.0f;       // a new state can stand somewhere else at once: its clip says where the bodies are
  vec3 p = tied ? lerp(was.anchor, now.anchor, slip) : lerp(old.pos, me.pos, together(old.state) ? 1.0f : alpha); float y = tied ? was.anchorYaw + wrapPi(now.anchorYaw - was.anchorYaw) * slip : old.yaw + wrapPi(me.yaw - old.yaw) * (together(old.state) ? 1.0f : alpha);
  // ---- where he stands, and how far he turns toward the other man
  const bool gripped = me.state == P_CHOKE || me.state == P_CLINCH, struck = me.state == S_HIT || me.state == S_SHOVED || me.state == S_GUARD_HIT;
  if (tied) { y += sway_.x.y; p += rotate(yawQuat(y), {sway_.x.x, 0, sway_.x.z}); }
  const bool faces = !tied && (me.state == S_IDLE || me.state == S_ATTACK || me.state == S_GUARD_HIT || me.state == S_TAUNT) && !(me.state == S_ATTACK && S.missed && me.frame > me.hitFrame);
  const vec3 sees = me.state == S_ATTACK && S.seen && !fresh ? flat(S.inner) : lerp(was.f[1 - w].pos, him.pos, alpha); const float off = tied ? 0 : wrapPi(yawOf(sees - p) - y); S.twist += ((faces ? clampf(off, -1.0f, 1.0f) : tied ? 0.0f : S.twist * 0.9f) - S.twist) * damp(10, dt);
  if (tied || S.state < 0 || together(State(S.state)) || length2(p - S.at) > 0.16f) { S.at = S.atTo = p; S.atV = {}; } else follow(S.at, S.atV, S.atTo, p, struck ? STRUCK : SHOWN, dt, struck ? 0.0f : 4.0f);      // the rules push him about in an instant, a body takes a moment
  A.due = struck ? S.atTo - S.at : vec3{}; A.dueIn = STRUCK;
  if (tied) S.slip = {}; else if (me.state != S_ATTACK || me.move != MV_SIGNATURE) S.slip -= S.slip * damp(5, dt); A.pos = S.at + S.slip; A.yaw = wrapPi(y + clampf(S.twist * 0.45f, -0.30f, 0.30f)); A.bend = S.lean.x + vec3{0, clampf(S.twist * 0.55f, -0.50f, 0.50f), 0};
  const bool dives = me.state == S_ATTACK && me.move == MV_NONE, sig = me.state == S_ATTACK && me.move == MV_SIGNATURE, lying = me.state == S_KO || me.state == S_DOWN || me.state == S_RISE;
  const vec3 speed = tied || together(old.state) ? vec3{} : clampLen(flat(me.pos - old.pos) * float(HZ), 3.5f); S.go += (speed - S.go) * damp(45, dt); A.vel = S.go; A.slows = me.state == S_HIT || me.state == S_GUARD_HIT ? 8.0f : me.state == S_SHOVED ? 3.5f : 0;
  A.plant = gripped || !(tied || lying || dives || sig) ? 1.0f : 0.0f; A.hold = tied || me.state == S_RISE || dives || sig; A.low = tied && !onFeet(me.state); A.sink = S.sink; for (float& k : A.fistK) k = 0; A.upright = struck ? 1.0f : 0.0f; A.gives = me.state == S_HIT && me.hurt == HURT_LIGHT ? 0.40f : me.state == S_GUARD_HIT ? 0.35f : 1.0f;
  A.brace = me.state == S_HIT && me.hurt != HURT_LIGHT && me.frame < 20 ? S.go * 0.10f : vec3{};
  const Clip* c = nullptr; float t = tf / HZ, blend = 0.18f; bool loops = false; A.paced = false; if (me.state != S_IDLE) S.step = -1;
  switch (me.state) {
    case S_IDLE: {
      if (S.tired ? me.stamina > 0.42f : me.stamina < 0.30f) S.tired = !S.tired; vec3 fwd = yawDir(me.yaw); float ahead = dot(me.vel, fwd); blend = 0.20f; loops = true;
      c = me.guard && (L.versus || !L.heavy) ? own(w, "guard") : ahead > 0.25f && L.heavy && !L.versus ? own(w, "stalk") : S.tired ? own(w, "stance_tired") : own(w, "stance");
      if (!me.guard && !S.tired) if (const Clip* k = stepping(w, me)) { c = k; t = A.stride * k->duration(); blend = 0.12f; loops = false; A.paced = true; } break; }
    case S_ATTACK: {
      if (dives) {                                   // going for the legs: his hips drop, and when he gets there the two of them go on together from the same picture
        const float hf = maxf(float(me.hitFrame), 1), u = sat(tf / hf); if (tf > hf + 1) { c = own(w, "shot_miss", "stance_tired"); loops = c->loop(); t = (tf - hf) / HZ; blend = 0.32f; break; }
        c = clip("pair/shot_b"); t = u * ENTRY / HZ; blend = 0.12f; Pose at; sampleClip(*c, 0, at); const quat face = yawQuat(A.yaw); const float legs = A.mesh->bindLocal[0].p.y * A.scale; const vec3 from = rotate(face, vec3{at.hip.x, 0, at.hip.z} * -legs), d = flat(him.pos - p); sampleClip(*c, ENTRY / HZ, at); const vec3 to = d - normalize(d) * SHOT_DIST + rotate(face, vec3{at.hip.x, 0, at.hip.z} * (PAIR_HIP[0] - legs)); A.pos = p + lerp(from, length(to) < 0.6f ? to : from, u * u);
        const Throw& T = way(w, c, ENTRY / HZ, LEFT_ARM).t; const float left = maxf(hf - tf, 0) / HZ; const vec3 end = p + me.vel * left + (length(to) < 0.6f ? to : from); auto tread = [&](int i, float starts) { A.tread[i] = {true, false, flat(end + rotate(face, T.ball[i])), A.yaw + T.footYaw[i], maxf(starts * hf - tf, 0) / HZ, left}; }; tread(0, 0.25f); tread(1, 9); A.plant = 1; A.hold = false; break; }      // a long step with the front foot, and the other one goes along
      if (sig) { const std::string n = L.id + "/sig"; if (const Clip* mine = findClip(n.c_str())) { c = mine; blend = 0.12f;
        // A blow from above is at a small man's head some pictures later than at a tall one's, so it is thrown that much earlier. falls: metres a picture; from: how high a head it was made for.
        const bool mailbox = L.id == "truck", call = L.id == "nathan"; const float falls = mailbox ? 0.060f : 0.095f, from = mailbox ? 1.58f : 1.50f, hf = float(me.hitFrame); if (tf < 3) S.soon = 0;
        if ((mailbox || call) && tf < hf) { const float want = clampf((from - a[1 - w].headCenter().y) / falls, -1.5f, 6) * smoothstepf(5, hf - 4, tf), most = 0.45f * dt * HZ; S.soon += clampf(want - S.soon, -most, most); } t = (tf + S.soon) / HZ;
        // and he steps where his fist has to be: half a foot to the side, and it goes past the ear
        if (const bool count = L.id == "jonathan"; (mailbox || call || count) && tf > 7 && tf < hf && A.playing() == mine) {      // where the wrist will be when it lands, from where it is now and what the clip still does with it
          const int b = count ? B_L_HAND : B_R_HAND; const vec3 lands = A.bone(b) + rotate(yawQuat(A.yaw), A.clipPoint(*mine, (hf + S.soon) / HZ, b) - A.clipPoint(*mine, A.time, b)), goal = count ? a[1 - w].chest() : a[1 - w].headCenter();
          const vec3 miss = flat(goal - lands) - normalize(flat(goal - S.at)) * (count ? 0.24f : 0.15f); if (length(miss + S.slip) < 0.80f) S.slip = clampLen(S.slip + clampLen(miss * (0.22f * dt * HZ), 2.2f * dt), 0.45f); } A.pos = S.at + S.slip; } else { c = own(w, "overhand", "right"); t = warp(c, "hit", tf, float(me.hitFrame), float(me.length)); } break; }        // made to land by itself, picture by picture
      const Blow& B = blowOf(me.move); const bool big = me.move == MV_WIDE_RIGHT; c = big && S.missed ? own(w, "wide_right_miss", "wide_right") : own(w, B.name, B.limb == RIGHT_LEG ? "low_kick" : B.limb == LEFT_ARM ? "jab" : "right"); blend = B.blend; t = blowTime(w, me, c, tf);
      aim(w, now, B, c, c->eventTime("hit", c->duration() * 0.4f), t, fresh, dt); break; }
    case S_SLIP: c = own(w, me.dir < 0 ? "slip_l" : me.dir > 0 ? "slip_r" : "slip_b"); t = me.length ? c->duration() * sat(tf / float(me.length)) : t; blend = 0.10f; break;
    case S_GUARD_HIT: c = own(w, "guard_hit", "guard"); blend = 0.10f; break;
    case S_HIT: { const char* n = me.hurt == HURT_BODY ? "hit_body" : me.hurt == HURT_LEG ? "hit_leg" : me.hurt == HURT_STAGGER ? "stagger" : me.hurt == HURT_HEAVY ? (me.dir < 0 ? "hit_heavy_l" : "hit_heavy_r") : me.dir < 0 ? "hit_l" : me.dir > 0 ? "hit_r" : "hit_f"; c = own(w, n, me.hurt == HURT_LEG ? "hit_body" : "hit_f"); blend = me.hurt == HURT_LIGHT ? 0.22f : 0.12f; break; }
    case S_SHOVED: c = own(w, "shoved"); blend = 0.12f; break;
    case S_TAUNT: c = L.versus ? own(w, "taunt", "laugh") : own(w, "laugh"); if (L.versus && me.length) t *= clampf(c->duration() * HZ / float(me.length), 1, 1.2f); break;      // his own: a touch quicker than on the fighter screen, so that he gets to the end of it
    case S_WINDED: c = own(w, "winded", "stance_tired"); blend = 0.3f; break;
    case S_KO: c = own(w, me.dir > 0 ? "ko_front" : "ko_back"); blend = 0.12f; break;
    case S_DOWN: {                                   // he falls, and lies there
      const Clip *fall = own(w, me.dir > 0 ? "fall_front" : "fall_back", me.dir > 0 ? "ko_front" : "ko_back"), *lie = own(w, me.dir > 0 ? "lie_front" : "lie_back", me.dir > 0 ? "fall_front" : "fall_back"); const float down = fall->duration();
      c = tf / HZ < down ? fall : lie; loops = c == lie && lie->loop(); t = c == fall ? tf / HZ : lie->duration(); blend = c == fall ? 0.12f : 0.25f; break; }
    case S_RISE: c = own(w, me.dir > 0 ? "rise_front" : "rise_back", "stance_tired"); blend = 0.22f; break;
    case S_WIN: c = own(w, "win", "win_1"); blend = 0.30f; break;
    case P_SIGNATURE: { const std::string n = look[now.top].id + "/sig" + (shot ? "_b" : "_t"); c = findClip(n.c_str()); if (!c) c = pair(w, "slam", "shot"); blend = 0.15f; break; }
    default: for (auto& pc : kPair) if (pc.s == me.state) { std::string n = pc.name; if (pc.sided) n += me.dir < 0 ? "_l" : "_r"; c = pair(w, n.c_str(), pc.s == P_KNEE ? "clinch_loop" : pc.s == P_SLAM ? "shot" : "mount_loop"); loops = pc.loop; } if (!c) c = pair(w, "mount_loop"); { const int from = S.state < 0 ? 0 : S.state; const bool lay = from == P_REST || me.state == P_REST;       // lying on him and sitting up are most of a metre apart: that takes a moment
        blend = !together(State(from)) ? 0.20f : me.state == P_TAP ? 0.35f : lay && (from == P_MOUNT || me.state == P_MOUNT) ? 0.42f : lay ? 0.24f : me.state == P_GETUP && from == P_MOUNT ? 0.28f : 0.15f;
        const bool half = S.link; S.link = false; if (me.state != S.state || me.frame < S.frame) S.from = half && S.frame < 15 ? S.from : S.state;      // hardly on his way: it counts as if he had never left
        for (auto& l : kLink) if (l.to == me.state && l.from == S.from) { std::string n = std::string("pair/") + l.name; if (l.sided) n += me.dir < 0 ? "_l" : "_r"; const Clip* k = findClip((n + (shot ? "_b" : "_t")).c_str()); if (!k) continue;
          if (t < k->duration() || !loops) { c = k; loops = false; S.link = t < k->duration() - 0.05f; } else t -= k->duration(); blend = 0.12f; }
        if (half && me.state != S.state) blend = 0.24f; }                               // he changed his mind on the way
  }
  const bool strides = c->flags & DFA_ROOT_MOTION && me.state == S_IDLE && !A.paced; if (strides) { A.plant = 0; A.hold = true; }
  A.stands = A.plant > 0 && !gripped && me.state != S_TAUNT && me.state != S_WINDED && me.state != S_WIN ? footing(w, me.state == S_IDLE && !A.paced ? c : own(w, me.guard ? "guard" : "stance")) : nullptr;
  S.short_ += dt * HZ; if (tied && S.short_ < SHORT_LAST) {      // a short one: the swing is in the clip (Actor::strike), here the fist finds the ribs that are really there
    const Actor& V = a[1 - w]; const vec3 side = rotate(yawQuat(A.yaw), {S.hand ? -1.0f : 1.0f, 0, 0}), d = normalize(flat(V.bone(B_SPINE1) - A.bone(B_SPINE1))); const float q = S.short_;
    A.fist[S.hand] = V.bone(B_SPINE1) + side * (0.15f * V.scale) - d * 0.05f; A.fistK[S.hand] = smoothstepf(4, SHORT_HIT, q) * (1 - smoothstepf(SHORT_HIT + 1, SHORT_HIT + 6, q)); }
  if (L.vanish) { const bool gone = sig && tf >= 9 && tf < float(me.hitFrame) - 1; A.fade = gone ? maxf(A.fade - dt * 14, 0) : minf(A.fade + dt * 12, 1); if (A.fade <= 0) A.snap(); }
  if (loops) { if (S.loop != c) { S.loop = c; S.loopT = tied ? t : lying ? 0 : fmodf(S.loopT, maxf(c->duration(), 0.01f)); } else S.loopT += dt * (me.state == S_IDLE ? 1 + 0.35f * me.breath : 1.0f) * (tied ? now.timeScale : 1); t = S.loopT; } else {
    S.loop = nullptr; if (!tied && !A.paced && me.state != S_ATTACK && me.state != S_SLIP && me.state != S_KO && me.state != S_DOWN && me.length > 0) t = tf / HZ * clampf(c->duration() * HZ / float(me.length), 0.6f, me.state == S_HIT ? 1.1f : 1.7f); }
  A.fitted = nullptr; if (tied && paired_ && him.state == me.state) {      // two bodies the clips were not made for: hands on the skin that is really there, feet on the ground
    std::string n = c->name; const Clip* his = nullptr; if (n.size() > 2) { n.back() = shot ? 't' : 'b'; his = findClip(n.c_str()); }
    if (his) { Pose two[2]; fit_[top_].pose(shot ? *c : *his, shot ? *his : *c, t, two[0], two[1]); fitted_[w] = two[shot ? 0 : 1]; A.fitted = &fitted_[w]; } }
  bool restart = !loops && fresh && me.state != S_IDLE; if (restart || A.playing() != c) A.again(c, blend, t);
  // ---- eyes, breath, face
  A.watching = nullptr; A.lookAt = a[1 - w].ok() && !a[1 - w].bones.empty() ? a[1 - w].headCenter() : him.pos + vec3{0, 1.7f, 0}; bool out = me.state == S_KO || (me.state == S_DOWN && me.frame < 110) || (shot && me.state == P_CHOKE_FINISH) || (!shot && me.state == P_KO_GROUND); A.look = out || lying || me.state == S_WINDED || me.state == S_WIN ? 0 : tied ? (me.state == P_MOUNT || me.state == P_ELBOW || me.state == P_REST || me.state == P_RELEASE ? 0.35f : 0.0f) : me.state == S_IDLE || me.state == S_TAUNT ? (L.beast ? 0.30f : 0.75f) : me.state == S_HIT ? 0.0f : 0.45f; A.lookFade = me.state == S_HIT || lying ? 40.0f : 6.0f;
  strain[w] += (me.breath - strain[w]) * damp(1.5f, dt); A.breathRate = lerpf(0.28f, 1.05f, strain[w]); A.breathDepth = lerpf(0.5f, L.heavy ? 2.0f : 1.6f, strain[w]) * (out ? 0.3f : 1); S.hurt = maxf(S.hurt - dt, 0);
  A.face = out ? FACE_OUT : S.hurt > 0 || lying ? FACE_HURT : me.state == S_TAUNT ? FACE_LAUGH : me.state == S_WIN ? FACE_JOY : me.state == S_ATTACK || me.state == P_ELBOW || me.state == P_BUCK || me.state == P_SAVE || me.state == P_SHOT || me.state == P_CHOKE || me.state == P_CLINCH || me.state == P_KNEE || me.state == P_SLAM || me.state == P_SIGNATURE ? FACE_EFFORT : L.temper == FACE_CALM ? FACE_CALM : me.head > 0.6f ? FACE_WORRY : L.temper; A.jaw = 0.12f + 0.22f * strain[w] * (0.6f + 0.4f * sinf(now.tick * 0.09f)); A.sweat = sat(0.10f + sweatK * 0.8f);
  A.updateAt(t, dt); S.state = me.state; S.dir = me.dir; S.move = me.move; S.frame = me.frame;
}

void Duel::update(const Bout& was, const Bout& now, float alpha, float dt, float real) {
  top_ = now.top; sweatK = minf(sweatK + dt / 110, 1); tussle(now, dt); for (int i = 0; i < 2; i++) { a[i].quick = maxf(dt, real * 0.75f); drive(i, was, now, alpha, dt); }
  keepOff(now, real);
}
}  // namespace game
