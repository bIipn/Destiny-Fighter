#include "game/duel.h"
#include <string>
#include "game/library.h"

namespace game {
using namespace fight;
namespace {
const char* kName[2] = {"boone", "truck"};
const Clip* own(int who, const char* c, const char* fallback = "stance") { static std::string a, b; a = std::string(kName[who]) + "/" + c; b = std::string(kName[who]) + "/" + fallback; return clip(a.c_str(), b.c_str()); }
const Clip* pair(int who, const char* c) { std::string p = std::string("pair/") + c + (who == BOONE ? "_b" : "_t"); return clip(p.c_str()); }

// Paired states: the clip, and whether it comes in a left and a right version.
struct PairClip { State s; const char* name; bool sided; bool loop; };
const PairClip kPair[] = {{P_SHOT, "shot"}, {P_STUFF, "stuff"}, {P_CHOKE, "choke_loop", false, true}, {P_CHOKE_OUT, "choke_out"}, {P_CHOKE_FINISH, "choke_finish"}, {P_CLINCH_IN, "clinch_in"}, {P_CLINCH, "clinch_loop", false, true}, {P_CLINCH_OUT, "clinch_out"}, {P_MOUNT, "mount_loop", false, true}, {P_REST, "rest_loop", false, true},
  {P_ELBOW, "elbow", true}, {P_BUCK, "buck", true}, {P_SAVE, "save", true}, {P_THROWN, "thrown", true}, {P_GETUP, "getup", true}, {P_TAP, "tap_loop", false, true}, {P_RELEASE, "release"}, {P_LATE, "late"}, {P_KO_GROUND, "ko_ground"}};

// Tied up, but on their feet.
bool onFeet(State s) { return s == P_CHOKE || s == P_CLINCH || s == P_STUFF || s == P_CHOKE_OUT || s == P_CLINCH_IN || s == P_CLINCH_OUT; }

// Stretch a clip so the moment that matters falls on the frame the rules chose.
float warp(const Clip* c, const char* mark, float frame, float markFrame, float length) {
  float d = c->duration(), h = c->eventTime(mark, d * 0.4f); if (markFrame < 1) return length > 0 ? d * sat(frame / length) : frame / HZ;
  return frame <= markFrame ? h * (frame / markFrame) : h + (d - h) * sat((frame - markFrame) / maxf(length - markFrame, 1));
}
}

bool Duel::create() { bool ok = a[0].create("boone") & int(a[1].create("truck")); for (int i = 0; i < 2; i++) { a[i].wounds = i; a[i].stepTime = i ? 0.30f : 0.23f; skin_[i].create(a[i]); } return ok; }
void Duel::reset(const Fight& f) { for (int i = 0; i < 2; i++) { s_[i] = Side(); strain[i] = 0; a[i].snap(); } sway_ = Spring3(); haul_ = {}; ride_ = tussle_ = 0; sweatK = 0; update(f, f, 1, 1 / 60.0f, 1 / 60.0f); }

void Duel::event(const Event& e, const Fight& f) {
  int w = e.who, o = 1 - w;
  if (e.type == E_SWING) { s_[w].aim = a[o].headCenter(); s_[w].missed = false; s_[w].tell = 0; }
  if (e.type == E_TELL) s_[TRUCK].tell = float(f.f[TRUCK].frame);
  if (e.type == E_WHIFF || e.type == E_SLIPPED) s_[e.type == E_SLIPPED ? int(TRUCK) : w].missed = true;
  if (e.type == E_HIT || e.type == E_BLOCK || e.type == E_ELBOW) struck(w, e, f);
  if (e.type == E_PEEL && w == BOONE) {              // one pull at his hands: Boone wrenches, and both of them lurch
    pull_ = -pull_; const float k = 0.75f + 0.5f * e.power; const quat y = yawQuat(f.anchorYaw);
    haul_ += vec3{1.5f * pull_, 3.2f * pull_, -1.0f} * k; s_[BOONE].tug += rotate(y, {-4.5f, 5.0f * pull_, 3.2f * pull_}) * k; s_[TRUCK].tug += rotate(y, {2.0f, -2.6f * pull_, -2.6f * pull_}) * k; s_[BOONE].drop -= 0.035f * k;
  }
  if (e.type == E_SQUEEZE) { const quat y = yawQuat(f.anchorYaw); haul_ += {-0.9f * pull_, -1.6f * pull_, 1.0f}; s_[TRUCK].tug += rotate(y, {-4.0f, 0, 2.2f * pull_}); s_[BOONE].tug += rotate(y, {3.4f, 0, 0}); s_[BOONE].drop += 0.05f; }       // and Truck cranks down on it
  if (e.type == E_STUFFED || e.type == E_CLINCH) sway_.v += {0.3f * pull_, 0.5f * pull_, 0.5f};
  if (e.type == E_LAND) { a[TRUCK].flinch(yawDir(f.anchorYaw) * -1.0f, 0.25f); s_[TRUCK].hurt = 0.9f; }
}

// Every blow shows on the man it lands on, whatever he is in the middle of: his head whips away from the fist, his body gives, and it all hangs there for the instant the rules hold time still.
void Duel::struck(int w, const Event& e, const Fight& f) {
  const int o = 1 - w; Actor& V = a[o]; const Fighter& him = f.f[o]; vec3 d = yawDir(a[w].yaw), side = rotate(yawQuat(a[w].yaw), {1, 0, 0}); if (e.dir) d = normalize(d * 0.6f + side * float(e.dir) * -0.8f);
  if (e.type == E_BLOCK) { V.flinch(d, 0.16f + 0.16f * e.power); if (o == TRUCK) V.react(own(o, "hit_f"), 0.22f, 0.30f); s_[o].hurt = 0.15f; return; }
  if (e.type == E_ELBOW) {                          // across the face and into the gravel
    d = normalize(rotate(yawQuat(f.anchorYaw), {float(e.dir), 0, 0}) + vec3{0, -0.35f, 0}); V.flinch(d, 0.55f + 0.45f * e.power); V.react(own(o, e.dir < 0 ? "hit_l" : "hit_r", "hit_f"), 0.35f + 0.25f * e.power, 0.42f);
    s_[o].lean.v += rotate(yawQuat(f.anchorYaw), {0, 0, -2.0f * float(e.dir)}) * (0.5f + e.power); s_[o].hurt = 0.40f + 0.5f * e.power; return;
  }
  const bool whole = him.state == S_HIT || him.state == S_KO;       // a clip of its own takes care of most of it
  if (him.hurt == HURT_BODY && whole) V.flinch(d * -1.0f, 0.20f);          // folds over it
  else V.flinch(d, whole ? (e.power > 0.45f ? 0.06f : 0.28f) : 0.60f + 0.20f * e.power);
  if (!whole) V.react(own(o, e.power > 0.45f ? (e.dir < 0 ? "hit_heavy_l" : "hit_heavy_r") : e.dir < 0 ? "hit_l" : e.dir > 0 ? "hit_r" : "hit_f", "hit_f"), 0.42f + 0.30f * e.power, e.power > 0.45f ? 0.60f : 0.42f);
  s_[o].hurt = 0.35f + 0.6f * e.power;
}

// Two men who have hold of each other are never still. They lean on one another, drop their hips, shuffle round for a grip, give a little and take it back.
void Duel::tussle(const Fight& f, float dt) {
  const State s = f.f[BOONE].state; const float want = s == P_CHOKE ? 1.0f : s == P_CLINCH ? 0.9f : s == P_STUFF ? 0.45f : s == P_CLINCH_IN ? 0.5f : s == P_CHOKE_OUT || s == P_CLINCH_OUT ? 0.12f : s == P_MOUNT || s == P_REST ? 0.10f : 0;
  tussle_ += (want - tussle_) * damp(want > tussle_ ? 7.0f : 6.0f, dt); const float k = tussle_; ride_ += ((s == P_MOUNT || s == P_REST ? 0.42f : 0) - ride_) * damp(4, dt); if (want > 0.4f || ride_ > 0.05f) swayT_ += dt; const float t = swayT_;      // ride_: on top of him there is no pulling, but a big man breathing hard under you moves you all the time
  auto n = [&](float r, int i) { return noise1(t * r, i) + 0.45f * noise1(t * r * 2.3f, i + 40); };
  const float u = damp(20, dt);                      // a pull is muscle, not a hammer: it comes on over a few hundredths of a second
  sway_.v += haul_ * u; haul_ = haul_ * (1 - u); for (Side& S : s_) { S.lean.v += S.tug * u; S.tug = S.tug * (1 - u); const float d = S.drop * u; S.sink = maxf(S.sink + d, -0.02f); S.drop -= d; }
  sway_.step(vec3{0.17f * n(0.75f, 1), 0.46f * n(0.55f, 2), 0.10f * n(0.9f, 3)} * k, 2.1f, 0.60f, dt);
  const quat y = yawQuat(f.anchorYaw); const float heave = n(0.8f, 4);
  for (int w = 0; w < 2; w++) {
    const float me = w ? -0.8f : 1.0f; Side& S = s_[w];
    S.lean.step(rotate(y, vec3{0.20f * n(1.1f, 5 + w * 9), 0.26f * n(0.9f, 6) * me, 0.17f * n(1.0f, 7) * me}) * maxf(k, ride_) + rotate(y, vec3{0.075f * sinf(t * (w ? 3.5f : 2.9f)), 0, 0}) * ride_, 2.4f, 0.50f, dt); S.sink += ((onFeet(s) ? k * (0.050f + 0.050f * heave * me) : 0) - S.sink) * damp(9, dt);
  }
}

// Heads, hands and forearms lie against the other man's body, never in it.
void Duel::keepOff(float dt) {
  const bool near = length(flat(a[0].bone(B_PELVIS) - a[1].bone(B_PELVIS))) < 1.75f; if (near) for (int i = 0; i < 2; i++) skin_[i].update(a[i]);
  const State st = State(s_[BOONE].state < 0 ? 0 : s_[BOONE].state);
  for (int w = 0; w < 2; w++) {                      // the head first: the back bends to bring it out
    Actor& A = a[w]; const vec3 h = A.headCenter(); vec3 out, push; if (near) { const float over = minf(0.100f * A.scale - skin_[1 - w].outside(h, &out, true), 0.16f); if (over > 0) push = out * over; }
    // In a headlock there is an arm on every side of him, and the shortest way out changes from picture to picture: there it only settles, slowly and a little.
    vec3& now = s_[w].head; const bool locked = w == BOONE && (st == P_STUFF || st == P_CHOKE || st == P_CHOKE_OUT); if (locked) { const float l = length(push); if (l > 0.06f) push = push * (0.06f / l); }
    now += (push - now) * damp(locked ? 5.0f : length2(push) > length2(now) ? 30.0f : 10.0f, dt); if (length2(now) < 4e-6f) continue; A.moveHead(now); skin_[w].update(A);
  }
  static const int kBone[2][3] = {{B_L_ARM, B_L_FORE, B_L_HAND}, {B_R_ARM, B_R_FORE, B_R_HAND}};
  // An arm that has hold of something goes where that goes: Truck's with Boone's neck, Boone's with Truck's back, or with the hands he is peeling off.
  auto moved = [&](int w, int b) { return a[w].bone(b) - a[w].plain[b].p; };
  const bool neck = st == P_STUFF || st == P_CHOKE || st == P_CHOKE_OUT; const float grip = near && onFeet(st) ? sat(tussle_ * 1.3f) : 0;
  for (int w = 1; w >= 0; w--) for (int h = 0; h < 2; h++) {
    Actor& A = a[w]; Arm& arm = s_[w].arm[h]; const vec3 S = A.bone(kBone[h][0]), E0 = A.bone(kBone[h][1]), W0 = A.bone(kBone[h][2]), tip = armPoint(A, h, 6) - W0; vec3 E = E0, W = W0; const float l1 = length(E0 - S), l2 = length(W0 - E0);
    if (grip > 0.02f) { const vec3 by = w == TRUCK ? moved(BOONE, neck ? B_HEAD : B_SPINE2) : neck ? (moved(TRUCK, B_L_HAND) + moved(TRUCK, B_R_HAND)) * 0.5f : moved(TRUCK, B_SPINE1); E += (A.plain[kBone[h][1]].p + by - E0) * grip; W += (A.plain[kBone[h][2]].p + by - W0) * grip; E = S + normalize(E - S) * l1; W = E + normalize(W - E) * l2; }
    if (near) for (int pass = 0; pass < 4; pass++) {
      vec3 pe, pw; float de = 0, dw = 0;
      for (int k = 0; k < 7; k++) {
        const vec3 p = k == 0 ? lerp(S, E, 0.45f) : k == 1 ? lerp(S, E, 0.75f) : k == 2 ? E : k == 3 ? lerp(E, W, 0.33f) : k == 4 ? lerp(E, W, 0.68f) : k == 5 ? W : W + tip; vec3 out; const float soft = k < 2 ? 0.030f : 0.012f;       // upper arms press into a big man a little
        const float over = minf(skin_[w].arm[k] - soft - skin_[1 - w].outside(p, &out), 0.14f); if (over <= 0) continue;
        if (k <= 4 && over > de) { de = over; pe = out * over * (k < 2 ? 1.25f : 1.0f); } if (k >= 3 && over > dw) { dw = over; pw = out * over; }
      }
      if (de <= 0 && dw <= 0) break; E += pe; W += pw; E = S + normalize(E - S) * l1; W = E + normalize(W - E) * l2;
    }
    const vec3 we = E - E0, ww = W - W0; const bool more = length2(ww) + length2(we) > length2(arm.wrist) + length2(arm.elbow); const float k = damp(more ? 70.0f : 16.0f, dt); arm.elbow += (we - arm.elbow) * k; arm.wrist += (ww - arm.wrist) * k;
    if (length2(arm.elbow) + length2(arm.wrist) > 4e-6f) A.moveArm(h, E0 + arm.elbow, W0 + arm.wrist);
  }
}

void Duel::drive(int w, const Fight& was, const Fight& now, float alpha, float dt) {
  const Fighter &me = now.f[w], &old = was.f[w], &him = now.f[1 - w]; Actor& A = a[w]; Side& S = s_[w]; float tf = float(me.frame) + alpha; bool fresh = me.state != S.state || me.dir != S.dir || int(me.move) != S.move || me.frame < S.frame;
  bool tied = together(me.state); const float slip = old.state == me.state && old.frame <= me.frame ? alpha : 1.0f;       // a new state can stand somewhere else at once: its clip says where the bodies are
  vec3 p = tied ? lerp(was.anchor, now.anchor, slip) : lerp(old.pos, me.pos, together(old.state) ? 1.0f : alpha); float y = tied ? was.anchorYaw + wrapPi(now.anchorYaw - was.anchorYaw) * slip : old.yaw + wrapPi(me.yaw - old.yaw) * (together(old.state) ? 1.0f : alpha);
  // ---- where he stands, and how far he turns toward the other man
  const bool gripped = me.state == P_CHOKE || me.state == P_CLINCH;
  if (tied) { y += sway_.x.y; p += rotate(yawQuat(y), {sway_.x.x, 0, sway_.x.z}); }
  const bool faces = !tied && (me.state == S_IDLE || me.state == S_ATTACK || me.state == S_GUARD_HIT || me.state == S_TAUNT) && !(me.state == S_ATTACK && S.missed && me.frame > me.hitFrame);
  const float off = tied ? 0 : wrapPi(yawOf(lerp(was.f[1 - w].pos, him.pos, alpha) - p) - y); S.twist += ((faces ? clampf(off, -1.0f, 1.0f) : tied ? 0.0f : S.twist * 0.9f) - S.twist) * damp(10, dt);
  A.pos = p; A.yaw = wrapPi(y + clampf(S.twist * 0.45f, -0.30f, 0.30f)); A.bend = S.lean.x + vec3{0, clampf(S.twist * 0.55f, -0.50f, 0.50f), 0};
  A.vel = tied ? vec3{} : me.vel; A.plant = gripped || !(tied || me.state == S_KO) ? 1.0f : 0.0f; A.hold = onFeet(me.state) || me.state == P_GETUP || me.state == P_SHOT; A.sink = S.sink; A.fistK[0] = A.fistK[1] = 0;
  const Clip* c = nullptr; float t = tf / HZ, blend = 0.18f; bool loops = false;
  switch (me.state) {
    case S_IDLE: {
      if (S.tired ? me.stamina > 0.42f : me.stamina < 0.30f) S.tired = !S.tired; vec3 fwd = yawDir(me.yaw); float ahead = dot(me.vel, fwd); blend = 0.20f; loops = true;
      c = me.guard && w == BOONE ? own(w, "guard") : w == TRUCK && ahead > 0.25f ? own(w, "stalk") : S.tired ? own(w, "stance_tired") : own(w, "stance"); break; }
    case S_ATTACK: {
      const char* n = me.move == MV_JAB ? "jab" : me.move == MV_RIGHT ? "right" : me.move == MV_PAW ? "paw" : me.move == MV_HOOK ? "hook" : S.missed ? "wide_right_miss" : "wide_right"; c = own(w, n); blend = me.move == MV_WIDE_RIGHT ? 0.16f : me.move == MV_JAB ? 0.10f : 0.12f; float hf = float(me.hitFrame);
      if (me.move == MV_WIDE_RIGHT && tf <= hf) { float h = c->eventTime("hit", c->duration() * 0.5f), d = c->eventTime("tell", h * 0.25f), k = clampf(S.tell, 0, hf - 2); t = tf <= k && k > 0 ? d * tf / k : d + (h - d) * (tf - k) / maxf(hf - k, 1); } else t = warp(c, "hit", tf, hf, float(me.length));
      bool lead = me.move == MV_JAB || me.move == MV_PAW || me.move == MV_HOOK; float k = smoothstepf(hf - 7, hf - 1, tf) * (1 - smoothstepf(hf + 2, hf + 9, tf)); vec3 d = normalize(flat(a[1 - w].pos - A.pos)), head = him.state == S_SLIP ? S.aim : a[1 - w].headCenter();
      if (S.missed) k *= 0.25f; A.fist[lead ? 0 : 1] = head - d * (0.13f * a[1 - w].scale) - vec3{0, 0.02f, 0} + (me.move == MV_HOOK || me.move == MV_WIDE_RIGHT ? rotate(yawQuat(A.yaw), {lead ? 0.06f : -0.06f, 0, 0}) : vec3{}); A.fistK[lead ? 0 : 1] = k; break; }
    case S_SLIP: c = own(w, me.dir < 0 ? "slip_l" : me.dir > 0 ? "slip_r" : "slip_b"); t = me.length ? c->duration() * sat(tf / float(me.length)) : t; blend = 0.10f; break;
    case S_GUARD_HIT: c = own(w, "guard_hit", "guard"); blend = 0.10f; break;
    case S_HIT: { const char* n = me.hurt == HURT_BODY ? "hit_body" : me.hurt == HURT_STAGGER ? "stagger" : me.hurt == HURT_HEAVY ? (me.dir < 0 ? "hit_heavy_l" : "hit_heavy_r") : me.dir < 0 ? "hit_l" : me.dir > 0 ? "hit_r" : "hit_f"; c = own(w, n); blend = 0.10f; break; }
    case S_SHOVED: c = own(w, "shoved"); blend = 0.12f; break;
    case S_TAUNT: c = own(w, "laugh"); break;
    case S_WINDED: c = own(w, "winded", "stance_tired"); blend = 0.3f; break;
    case S_KO: c = own(w, me.dir > 0 ? "ko_front" : "ko_back"); blend = 0.12f; break;
    default: for (auto& pc : kPair) if (pc.s == me.state) { std::string n = pc.name; if (pc.sided) n += me.dir < 0 ? "_l" : "_r"; c = pair(w, n.c_str()); loops = pc.loop; } if (!c) c = pair(w, "mount_loop"); blend = together(State(S.state < 0 ? 0 : S.state)) ? 0.15f : 0.20f;
  }
  if (loops) { if (S.loop != c) { S.loop = c; S.loopT = tied ? t : fmodf(S.loopT, maxf(c->duration(), 0.01f)); } else S.loopT += dt * (me.state == S_IDLE ? 1 + 0.35f * me.breath : 1.0f) * (tied ? now.timeScale : 1); t = S.loopT; } else {
    S.loop = nullptr; if (!tied && me.state != S_ATTACK && me.state != S_SLIP && me.state != S_KO && me.length > 0) t = tf / HZ * clampf(c->duration() * HZ / float(me.length), 0.6f, 1.7f); }
  bool restart = !loops && fresh && me.state != S_IDLE; if (restart || A.playing() != c) A.again(c, blend, t);
  // ---- eyes, breath, face
  A.watching = nullptr; A.lookAt = a[1 - w].ok() && !a[1 - w].bones.empty() ? a[1 - w].headCenter() : him.pos + vec3{0, 1.7f, 0}; bool out = me.state == S_KO || me.state == P_CHOKE_FINISH || (w == TRUCK && me.state == P_KO_GROUND); A.look = out || me.state == S_WINDED ? 0 : tied ? (me.state == P_MOUNT || me.state == P_ELBOW || me.state == P_REST || me.state == P_RELEASE ? 0.35f : 0.0f) : me.state == S_IDLE || me.state == S_TAUNT ? 0.75f : me.state == S_HIT ? 0.0f : 0.45f;
  strain[w] += (me.breath - strain[w]) * damp(1.5f, dt); A.breathRate = lerpf(0.28f, 1.05f, strain[w]); A.breathDepth = lerpf(0.5f, w ? 2.0f : 1.6f, strain[w]) * (out ? 0.3f : 1); S.hurt = maxf(S.hurt - dt, 0);
  A.face = out ? FACE_OUT : S.hurt > 0 ? FACE_HURT : me.state == S_TAUNT ? FACE_LAUGH : me.state == S_ATTACK || me.state == P_ELBOW || me.state == P_BUCK || me.state == P_SAVE || me.state == P_SHOT || me.state == P_CHOKE || me.state == P_CLINCH ? FACE_EFFORT : w == TRUCK ? (me.head > 0.6f ? FACE_WORRY : FACE_ANGRY) : FACE_CALM; A.jaw = 0.12f + 0.22f * strain[w] * (0.6f + 0.4f * sinf(now.tick * 0.09f)); A.sweat = sat(0.10f + sweatK * 0.8f);
  A.updateAt(t, dt); S.state = me.state; S.dir = me.dir; S.move = me.move; S.frame = me.frame;
}

void Duel::update(const Fight& was, const Fight& now, float alpha, float dt, float real) {
  sweatK = minf(sweatK + dt / 110, 1); tussle(now, dt); for (int i = 0; i < 2; i++) { a[i].quick = maxf(dt, real * 0.75f); drive(i, was, now, alpha, dt); }
  keepOff(real);
}
}  // namespace game
