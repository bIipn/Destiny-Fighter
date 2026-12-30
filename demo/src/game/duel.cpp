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

// Stretch a clip so the moment that matters falls on the frame the rules chose.
float warp(const Clip* c, const char* mark, float frame, float markFrame, float length) {
  float d = c->duration(), h = c->eventTime(mark, d * 0.4f); if (markFrame < 1) return length > 0 ? d * sat(frame / length) : frame / HZ;
  return frame <= markFrame ? h * (frame / markFrame) : h + (d - h) * sat((frame - markFrame) / maxf(length - markFrame, 1));
}
}

bool Duel::create() { bool ok = a[0].create("boone") & int(a[1].create("truck")); for (int i = 0; i < 2; i++) { a[i].wounds = i; a[i].stepTime = i ? 0.30f : 0.23f; } return ok; }
void Duel::reset(const Fight& f) { for (int i = 0; i < 2; i++) { s_[i] = Side(); strain[i] = 0; a[i].snap(); } sweatK = 0; update(f, f, 1, 1 / 60.0f); }

void Duel::event(const Event& e, const Fight& f) {
  int w = e.who, o = 1 - w;
  if (e.type == E_SWING) { s_[w].aim = a[o].headCenter(); s_[w].missed = false; s_[w].tell = 0; }
  if (e.type == E_TELL) s_[TRUCK].tell = float(f.f[TRUCK].frame);
  if (e.type == E_WHIFF || e.type == E_SLIPPED) s_[e.type == E_SLIPPED ? int(TRUCK) : w].missed = true;
  if (e.type == E_HIT || e.type == E_BLOCK || e.type == E_ELBOW) {
    vec3 d = yawDir(a[w].yaw), side = rotate(yawQuat(a[w].yaw), {1, 0, 0}); if (e.dir) d = normalize(d * 0.6f + side * float(e.dir) * -0.8f); float p = e.type == E_BLOCK ? 0.12f : e.type == E_ELBOW ? 0.16f + 0.2f * e.power : 0.14f + 0.42f * e.power; if (o == TRUCK) p *= 0.72f;
    a[o].flinch(d, p); s_[o].hurt = e.type == E_BLOCK ? 0.15f : 0.35f + 0.6f * e.power;
  }
  if (e.type == E_LAND) { a[TRUCK].flinch(yawDir(f.anchorYaw) * -1.0f, 0.25f); s_[TRUCK].hurt = 0.9f; }
}

void Duel::drive(int w, const Fight& was, const Fight& now, float alpha, float dt) {
  const Fighter &me = now.f[w], &old = was.f[w], &him = now.f[1 - w]; Actor& A = a[w]; Side& S = s_[w]; float tf = maxf(float(me.frame) - 1 + alpha, 0); bool fresh = me.state != S.state || me.dir != S.dir || int(me.move) != S.move || me.frame < S.frame;
  bool tied = together(me.state); vec3 p = tied ? lerp(was.anchor, now.anchor, together(old.state) ? alpha : 1.0f) : lerp(old.pos, me.pos, together(old.state) ? 1.0f : alpha); float y = tied ? was.anchorYaw + wrapPi(now.anchorYaw - was.anchorYaw) * (together(old.state) ? alpha : 1.0f) : old.yaw + wrapPi(me.yaw - old.yaw) * (together(old.state) ? 1.0f : alpha);
  A.pos = p; A.yaw = y; A.vel = tied ? vec3{} : me.vel; A.plant = tied || me.state == S_KO ? 0.0f : 1.0f; A.fistK[0] = A.fistK[1] = 0;
  const Clip* c = nullptr; float t = tf / HZ, blend = 0.18f; bool loops = false;
  switch (me.state) {
    case S_IDLE: {
      if (S.tired ? me.stamina > 0.42f : me.stamina < 0.30f) S.tired = !S.tired; vec3 fwd = yawDir(me.yaw); float ahead = dot(me.vel, fwd); blend = 0.22f; loops = true;
      c = me.guard && w == BOONE ? own(w, "guard") : w == TRUCK && ahead > 0.25f ? own(w, "stalk") : S.tired ? own(w, "stance_tired") : own(w, "stance"); break; }
    case S_ATTACK: {
      const char* n = me.move == MV_JAB ? "jab" : me.move == MV_RIGHT ? "right" : me.move == MV_PAW ? "paw" : me.move == MV_HOOK ? "hook" : S.missed ? "wide_right_miss" : "wide_right"; c = own(w, n); blend = me.move == MV_WIDE_RIGHT ? 0.16f : 0.07f; float hf = float(me.hitFrame);
      if (me.move == MV_WIDE_RIGHT && tf <= hf) { float h = c->eventTime("hit", c->duration() * 0.5f), d = c->eventTime("tell", h * 0.25f), k = clampf(S.tell, 0, hf - 2); t = tf <= k && k > 0 ? d * tf / k : d + (h - d) * (tf - k) / maxf(hf - k, 1); } else t = warp(c, "hit", tf, hf, float(me.length));
      bool lead = me.move == MV_JAB || me.move == MV_PAW || me.move == MV_HOOK; float k = smoothstepf(hf - 7, hf - 1, tf) * (1 - smoothstepf(hf + 2, hf + 9, tf)); vec3 d = normalize(flat(a[1 - w].pos - A.pos)), head = him.state == S_SLIP ? S.aim : a[1 - w].headCenter();
      if (S.missed) k *= 0.25f; A.fist[lead ? 0 : 1] = head - d * (0.13f * a[1 - w].scale) - vec3{0, 0.02f, 0} + (me.move == MV_HOOK || me.move == MV_WIDE_RIGHT ? rotate(yawQuat(A.yaw), {lead ? 0.06f : -0.06f, 0, 0}) : vec3{}); A.fistK[lead ? 0 : 1] = k; break; }
    case S_SLIP: c = own(w, me.dir < 0 ? "slip_l" : me.dir > 0 ? "slip_r" : "slip_b"); t = me.length ? c->duration() * sat(tf / float(me.length)) : t; blend = 0.06f; break;
    case S_GUARD_HIT: c = own(w, "guard_hit", "guard"); blend = 0.05f; break;
    case S_HIT: { const char* n = me.hurt == HURT_BODY ? "hit_body" : me.hurt == HURT_STAGGER ? "stagger" : me.hurt == HURT_HEAVY ? (me.dir < 0 ? "hit_heavy_l" : "hit_heavy_r") : me.dir < 0 ? "hit_l" : me.dir > 0 ? "hit_r" : "hit_f"; c = own(w, n); blend = 0.05f; break; }
    case S_SHOVED: c = own(w, "shoved"); blend = 0.08f; break;
    case S_TAUNT: c = own(w, "laugh"); break;
    case S_WINDED: c = own(w, "winded", "stance_tired"); blend = 0.3f; break;
    case S_KO: c = own(w, me.dir > 0 ? "ko_front" : "ko_back"); blend = 0.07f; break;
    default: for (auto& pc : kPair) if (pc.s == me.state) { std::string n = pc.name; if (pc.sided) n += me.dir < 0 ? "_l" : "_r"; c = pair(w, n.c_str()); loops = pc.loop; } if (!c) c = pair(w, "mount_loop"); blend = together(State(S.state < 0 ? 0 : S.state)) ? 0.10f : 0.16f;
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

void Duel::update(const Fight& was, const Fight& now, float alpha, float dt) { sweatK = minf(sweatK + dt / 110, 1); for (int i = 0; i < 2; i++) drive(i, was, now, alpha, dt); }
}  // namespace game
