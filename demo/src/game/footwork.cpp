// Feet. One that carries weight stays where it is and turns on its ball. When he moves it is picked up and put down where he is going to stand: the foot on that side first, then the other one after it, like a boxer.
#include <algorithm>
#include "game/actor.h"
#include "game/ease.h"

namespace game {
namespace { constexpr int T[2] = {B_L_THIGH, B_R_THIGH}, C[2] = {B_L_CALF, B_R_CALF}, F[2] = {B_L_FOOT, B_R_FOOT}; constexpr float MOVES = 0.15f; }      // metres a second from which he is on his way somewhere

// Which way a foot points, also when he stands on his toes or the foot hangs: the line from ankle to toes alone turns right round when it passes the vertical, and the knee with it.
float Actor::footYaw(int i, quat q) const {
  const xform a = inverse(mesh->invBind[size_t(F[i])]), b = inverse(mesh->invBind[size_t(F[i] + 1)]); const vec3 rest = flat(b.p - a.p); const quat r = q * conj(a.q);
  const vec3 fw = rotate(r, length2(rest) > 1e-4f ? normalize(rest) : vec3{0, 0, 1}), up = rotate(r, {0, 1, 0}), way = flat(fw * up.y - up * fw.y); return yawOf(length2(way) > 1e-4f ? way : flat(fw));
}

// How far the toes point up, in radians. Below 0: the heel is off the ground.
float Actor::toesUp(int i, quat q) const { const xform a = inverse(mesh->invBind[size_t(F[i])]), b = inverse(mesh->invBind[size_t(F[i] + 1)]); return asinf(clampf(rotate(q * conj(a.q), normalize(flat(b.p - a.p))).y, -1, 1)); }

Footing Actor::footing(const Clip& c) const {
  Footing f; std::vector<xform> w(NUM_BONES); vec3 back; constexpr int N = 8; Pose p;
  for (int k = 0; k < N; k++) { sampleClip(c, c.duration() * float(k) / N, p); poseToWorld(*mesh, p, {}, scale, w.data()); for (int i = 0; i < 2; i++) { f.ball[i] += flat(w[size_t(F[i] + 1)].p) * (1.0f / N); if (!k) f.yaw[i] = footYaw(i, w[size_t(F[i])].q); } f.hips += flat(w[B_PELVIS].p) * (1.0f / N); back += w[B_NECK].p - w[B_SPINE].p; }
  f.back = normalize(back); f.wide = maxf(length(f.ball[0] - f.ball[1]), 0.2f); return f;
}

float Actor::soleOf(int i, const xform& foot, const xform& toes) const { float y = 9; for (const Sole& s : sole_[i]) y = minf(y, lerpf((toes * s.toes).y, (foot * s.foot).y, s.w)); return y; }

// In a hold the clip says where a foot belongs. One that it has standing still stays on its spot in the world, even when the two men sway.
// When a new clip wants it somewhere else, or the spot has drifted too far off, the foot is picked up and put down there: never dragged. What counts is the ball of the foot: the heel may be up.
void Actor::standing(float dt, const xform* leg, bool joined) {
  const quat back = conj(yawQuat(yaw)); landed[0] = landed[1] = false; const bool first = !holding_; since_ = first || joined ? 0 : since_ + dt;
  vec3 to[2], toe[2]; float toYaw[2], err[2], clear[2]; bool down[2];
  for (int i = 0; i < 2; i++) {
    Foot& f = foot_[i]; to[i] = leg[F[i] + 1].p; toe[i] = bones[size_t(F[i] + 1)].p - bones[size_t(F[i])].p; const vec3 own = rotate(back, to[i] - pos), aims = flat(to[i] - leg[F[i]].p); const float v = first || joined ? 0 : length(flat(own - clipFoot_[i])) / dt; clipFoot_[i] = own; toYaw[i] = length2(aims) > 0.0036f ? yawOf(aims) : shownYaw_[i];
    clear[i] = soleOf(i, leg[F[i]], leg[F[i] + 1]); down[i] = (to[i].y < 0.045f * scale || leg[F[i]].p.y < 0.115f * scale || clear[i] < (low ? 0.035f : 0.012f)) && v < (with_[i] ? 0.35f : low ? 1.6f : 0.60f);
    if (fresh_) { f = Foot(); f.pos = flat(to[i]); f.yaw = toYaw[i]; with_[i] = !down[i]; rise_[i] = riseV_[i] = {}; }
    else if (first || (joined && length(flat(shownBall_[i] - to[i])) > 0.015f)) {       // from where it is now
      const bool air = f.stepping || shownBall_[i].y > 0.07f * scale; f.pos = flat(shownBall_[i]); f.yaw = shownYaw_[i]; with_[i] = f.with = false; rise_[i] = {0, shownBall_[i].y - to[i].y, 0}; riseV_[i] = {}; f.stepping = false; if (air) lift(i, to[i], toYaw[i]);
    }
    if (with_[i]) { f.pos = flat(to[i]); f.yaw = toYaw[i]; if (down[i]) with_[i] = false; }
    err[i] = length(flat(to[i]) - f.pos) + fabsf(wrapPi(toYaw[i] - f.yaw)) * 0.10f;
  }
  for (int k = 0; k < 2; k++) {
    const int i = err[0] >= err[1] ? k : 1 - k, o = 1 - i; if (with_[i] || foot_[i].stepping) continue; const bool other = foot_[o].stepping && foot_[o].s < 0.55f;
    const vec3 hip = bones[size_t(T[i])].p, at = vec3{foot_[i].pos.x, to[i].y, foot_[i].pos.z} - toe[i]; const float full = length(bones[size_t(C[i])].p - hip) + length(bones[size_t(F[i])].p - bones[size_t(C[i])].p); const bool shortLeg = err[i] > 0.03f && length(at - hip) > full * 0.99f;
    if (!down[i] && err[i] < 0.015f) { with_[i] = true; continue; }
    if (!down[i] || shortLeg || err[i] > 0.42f || (err[i] > (low ? 0.20f : since_ < 0.35f ? 0.045f : 0.11f) && !other)) lift(i, to[i], toYaw[i]);
  }
  for (int i = 0; i < 2; i++) {
    Foot& f = foot_[i]; float up = 0;
    if (f.stepping) { f.s += dt / f.dur; const float u = sat(f.s), e = glide(u); f.pos = lerp(f.from, flat(to[i]), e); f.yaw = f.fromYaw + wrapPi(toYaw[i] - f.fromYaw) * e; up = sinf(u * PI) * f.lift * (1 - sat(clear[i] / 0.06f)); if (f.s >= 1) { f.stepping = false; f.s = 1; landed[i] = down[i] && !low; with_[i] = !down[i]; } }
    settle(rise_[i], riseV_[i], 0.05f, dt); const float level = length(flat(toe[i])), turn = clampf(wrapPi(f.yaw - yawOf(level > 1e-3f ? flat(toe[i]) : yawDir(f.yaw))), -0.9f, 0.9f) * smoothstepf(0.05f, 0.09f, level); const quat q = yawQuat(turn) * bones[size_t(F[i])].q;
    vec3 at = vec3{f.pos.x, maxf(to[i].y + rise_[i].y, 0) + up, f.pos.z} - rotate(yawQuat(turn), toe[i]); at.y = maxf(at.y, 0.05f * scale);
    const vec3 pole = rotate(yawQuat(turn * 0.5f), bones[size_t(C[i])].p - (bones[size_t(T[i])].p + bones[size_t(F[i])].p) * 0.5f + rotate(bones[size_t(T[i])].q * thighFwd_[i], vec3{0, 0, 0.03f})); reach(T[i], C[i], F[i], at, pole); turnFrom(F[i], normalize(q * conj(bones[size_t(F[i])].q)));
  }
  holding_ = true; feetSet_ = false;
}
void Actor::lift(int i, vec3 to, float toYaw) { Foot& f = foot_[i]; const float far = length(flat(to) - f.pos) + fabsf(wrapPi(toYaw - f.yaw)) * 0.10f; f.from = f.pos; f.fromYaw = f.yaw; f.s = 0; f.dur = clampf(0.11f + far * 0.28f, 0.11f, 0.22f); f.lift = clampf(0.02f + far * 0.16f, 0.02f, 0.085f); f.stepping = true; }

void Actor::feet(float dt) {
  landed[0] = landed[1] = false; const bool over = holding_ && !fresh_; holding_ = false;
  plantK_ += (plant - plantK_) * damp(14, dt); if (fresh_) plantK_ = plant; if (over) plantK_ = 1; if (plant < 0.01f && plantK_ < 0.03f) { feetSet_ = false; return; }
  // ---- where the clip has his feet
  struct Has { vec3 toe, ball, knee; quat rot; xform toes; float yaw, want; } c[2];
  for (int i = 0; i < 2; i++) {
    const xform &a = plain[F[i]], &b = plain[F[i] + 1]; c[i] = {b.p - a.p, b.p, plain[C[i]].p - (plain[T[i]].p + a.p) * 0.5f, a.q, inverse(a) * b, footYaw(i, a.q), 0}; const vec3 fw = yawDir(c[i].yaw); c[i].knee += fw * maxf(0.04f - dot(c[i].knee, fw), 0); c[i].want = stands && !tread[0].on && !tread[1].on ? yaw + stands->yaw[i] : c[i].yaw;      // during a blow the clip turns his feet
    if (!feetSet_) { Foot f; const bool there = !fresh_ && (over || length(flat(shownBall_[i] - b.p)) < 0.3f); f.pos = flat(there ? shownBall_[i] : b.p); f.yaw = there ? shownYaw_[i] : c[i].yaw; foot_[i] = f; rise_[i] = {0, there ? shownBall_[i].y - b.p.y : 0, 0}; riseV_[i] = {}; }
  }
  if (!feetSet_) { first_ = 0; taut_[0] = taut_[1] = false; weight_ = Spring3(); drop_ = dropV_ = 0; caught_ = false; for (int i = 0; i < 2; i++) ownBall_[i] = bones[size_t(F[i] + 1)].p; } feetSet_ = true;
  // ---- where they belong, now and in a moment
  const vec3 v = flat(vel); const float sp = length(v), spin = fresh_ || dt < 1e-3f ? 0 : clampf(wrapPi(yaw - yawWas_) / dt, -4, 4); const vec3 go = sp > 0.01f ? v * (1 / sp) : vec3{}; yawWas_ = yaw;
  auto gone = [&](float ahead) { return v * (slows > 0 ? (1 - expf(-slows * ahead)) / slows : ahead); };      // how far he gets in so many seconds
  auto spot = [&](int i, float ahead) { return flat(stands ? pos + rotate(yawQuat(yaw + clampf(spin * minf(ahead, 0.45f), -0.6f, 0.6f)), stands->ball[i]) : c[i].ball) + gone(ahead) + flat(due) * (1 - expf(-dueIn * ahead)); };
  const vec3 across = stands ? rotate(yawQuat(yaw), stands->ball[0] - stands->ball[1]) : flat(c[0].ball - c[1].ball); const float wide = maxf(length(across), 0.2f), each = clampf(stepTime - sp * 0.045f, 0.115f, 0.26f);
  const float span = man ? maxf(1.45f * wide, 1.02f * (length(plain[C[0]].p - plain[T[0]].p) + length(plain[F[0]].p - plain[C[0]].p))) : 9;      // his feet get no further apart than one of his legs is long
  if (const float a = dot(across, go); sp > MOVES && fabsf(a) > 0.05f) first_ = a > 0 ? 0 : 1;      // the foot on the side he goes to
  auto begin = [&](int i, float dur, float far, vec3 v0 = {}) { Foot& f = foot_[i]; f.stepping = true; f.turning = f.brief = false; f.held = {}; f.s = 0; f.from = f.to = f.pos; f.fromYaw = f.yaw; f.dur = maxf(dur, 0.09f + 0.14f * far + 0.13f * maxf(far - 0.45f, 0)); f.went = v0 * f.dur; f.lift = clampf(0.022f + far * 0.06f, 0.025f, 0.055f) * scale; };
  const float chased = slows > 0 ? sp + length(flat(due)) * dueIn * 0.5f : 0; const bool pushed = chased > 0.7f;      // somebody else decides where he goes: he has to catch himself
  if (pushed && !caught_) for (int i = 0; i < 2; i++) if (Foot& f = foot_[i]; f.stepping && !f.with && f.s < 0.85f) { const float h = shownBall_[i].y - c[i].ball.y; const bool right = i == first_; const float far = length(spot(i, 9) - f.pos); begin(i, right ? 0.11f : 0.075f, right ? far : 0, flat(clampLen(ballV_[i], 3))); f.brief = !right; rise_[i].y = maxf(h - f.lift * 0.3f, 0); }      // a foot that was on its way goes where he needs it now, or straight down
  if (pushed) caught_ = true; else if (slows <= 0) caught_ = false;
  const float soon = sp > 0.8f ? 0.75f : 1;      // at speed one foot leaves as the other comes down
  const bool blow = tread[0].on || tread[1].on, busy = pushed ? (foot_[0].stepping && foot_[0].s < 0.6f) || (foot_[1].stepping && foot_[1].s < 0.6f) : (foot_[0].stepping && foot_[0].s < soon) || (foot_[1].stepping && foot_[1].s < soon); if (!blow || tread[0].till > till_ + 0.05f) trod_[0] = trod_[1] = false; till_ = blow ? tread[0].till : 0; auto flies = [&](int i) { return (foot_[i].stepping && foot_[i].s < 0.6f) || (foot_[i].with && shownBall_[i].y > 0.05f * scale); };
  float far[2], late[2]; for (int i = 0; i < 2; i++) { const vec3 d = spot(i, sp > MOVES ? each : 0) - foot_[i].pos; const float on = dot(d, go); far[i] = length(d); late[i] = maxf(on, 0) + length(d - go * on); }
  auto stretched = [&](int i) { if (taut_[i]) return true; const vec3 d = flat(bones[size_t(T[i])].p - foot_[i].pos); const float full = length(plain[C[i]].p - plain[T[i]].p) + length(plain[F[i]].p - plain[C[i]].p), h = bones[size_t(T[i])].p.y - 0.16f * scale; return length(d) > sqrtf(maxf(full * full - h * h, 0.01f)) + 0.13f * scale; };
  auto needs = [&](int i) { const Tread& t = tread[i]; return t.on && !t.with && !trod_[i] && t.from <= 0 && t.till < 1 && length(flat(t.to) - (foot_[i].stepping ? foot_[i].to : foot_[i].pos)) > 0.10f; }; const bool leads = needs(0);      // the front foot goes first, before his body does
  for (int i = 0; i < 2; i++) if (Foot& f = foot_[i]; tread[i].on && !tread[i].with && !trod_[i] && f.stepping) {      // on its way somewhere else when the blow begins
    if (i && leads) { if (f.s < 1 - 0.05f / maxf(f.dur, 0.05f)) { const float h = shownBall_[i].y - c[i].ball.y; begin(i, 0.06f, 0, flat(clampLen(ballV_[i], 3))); f.dur = 0.06f; f.brief = true; rise_[i].y = maxf(h - f.lift * 0.3f, 0); } trod_[i] = true; }      // down with it: he pushes off from it
    else if (f.s > 0.25f && needs(i)) { const float h = shownBall_[i].y - c[i].ball.y; begin(i, clampf(tread[i].till, 0.085f, 0.28f), length(flat(tread[i].to) - f.pos), flat(clampLen(ballV_[i], 5))); rise_[i].y += h; trod_[i] = true; } }
  auto drags = [&](int i) { const Foot& o = foot_[1 - i]; return i && o.stepping && !o.with && o.s > 0.25f && length(o.to - foot_[i].pos) > 0.92f * span; };      // a long way: the rear foot comes along over the ground while the front one is still on its way
  if (blow) { for (int i = 0; i < 2; i++) if (const Tread& t = tread[i]; t.on && !t.with && !foot_[i].stepping && !foot_[i].with && (!flies(1 - i) || (!i && leads) || drags(i))) {
    const float d = length(flat(t.to) - foot_[i].pos); const Foot& o = foot_[1 - i]; const bool due = t.from <= 0 && (t.till > 0.03f || (!i && d > 0.12f)) && !trod_[i];
    if (d > 0.03f && (due || stretched(i) || (!o.with && length((o.stepping ? o.to : o.pos) - foot_[i].pos) > 1.30f * wide))) { const bool low = drags(i); begin(i, t.till > 1 ? 0.15f : clampf(t.till, 0.085f, 0.28f), d); if (low) foot_[i].lift = 0.022f * scale; trod_[i] = trod_[i] || due; } } }
  else if (!busy && !foot_[0].with && !foot_[1].with) {
    if (sp > MOVES) { const int i = late[1 - first_] > late[first_] + 0.06f ? 1 - first_ : first_; if (late[i] > 0.07f && !foot_[i].stepping) begin(i, pushed ? 0.11f : each, far[i]); stood_ = 0; }
    else { stood_ += dt; const float k = 1 - 0.45f * smoothstepf(0.5f, 1.2f, stood_), most[2] = {0.115f * k, 0.070f * k}; const int i = far[0] / most[0] >= far[1] / most[1] ? 0 : 1; if (far[i] > most[i] && !foot_[i].stepping) begin(i, clampf(0.12f + 0.25f * far[i], 0.13f, 0.24f), far[i]); }      // on the spot the front foot only turns on its ball and the other one goes round; after a moment he sorts his feet
  }
  else for (int i = 0; i < 2; i++) if (!foot_[i].stepping && !foot_[i].with && !flies(1 - i) && stretched(i)) begin(i, each, far[i]);
  // ---- on the way, or standing
  vec3 lean; float heel[2] = {0, 0}, up[2] = {0, 0};
  for (int i = 0; i < 2; i++) {
    Foot& f = foot_[i]; const Tread& t = tread[i];
    const vec3 own = bones[size_t(F[i] + 1)].p, ownV = clampLen((own - ownBall_[i]) * (1 / dt), 12); ownBall_[i] = own;
    if (t.on && t.with) { if (!f.with) { f.with = true; f.stepping = false; f.off = shownBall_[i] - (own - ownV * dt); f.offV = ballV_[i] - ownV; f.life = 0.050f + 0.0018f * length(f.offV); } const float y = f.off.y * expf(-45 * dt); settle(f.off, f.offV, f.life, dt); f.off.y = y; f.pos = flat(own + f.off); f.yaw = footYaw(i, bones[size_t(F[i])].q); continue; }
    if (f.with) {                                    // the clip lets go of it: it is down already, or has to get down from where it is
      f.with = false; f.pos = flat(shownBall_[i]); f.yaw = shownYaw_[i]; rise_[i] = {0, shownBall_[i].y - c[i].ball.y, 0}; riseV_[i] = {0, ballV_[i].y, 0}; if (shownBall_[i].y > 0.06f * scale) begin(i, 0.16f, length(spot(i, 0) - f.pos), flat(clampLen(ballV_[i], 5))); }
    if (!f.stepping) {        // it turns on its ball, along with him
      const float off = wrapPi(c[i].want - f.yaw); if (fabsf(off) > (blow ? 0.03f : 0.20f)) f.turning = true; if (f.turning) { f.yaw += off * damp(blow ? 30.0f : 9.0f, dt); if (fabsf(off) < 0.02f) f.turning = false; } continue; }
    f.s += dt / f.dur; const float u = sat(f.s), left = (1 - u) * f.dur; const float changes = f.s < 0.25f ? 1.0f : damp(40, dt) * (1 - smoothstepf(0.45f, 0.85f, u)); vec3 to = t.on ? flat(t.to) : f.brief ? f.from + f.went * 0.3f : spot(i, i == first_ && sp > MOVES ? left + each + 0.02f : left) + (i == first_ ? brace : vec3{}); f.toYaw += wrapPi((t.on ? t.yaw : c[i].want + clampf(spin * minf(left, 0.30f), -0.5f, 0.5f)) - f.toYaw) * changes;
    const vec3 o = foot_[1 - i].stepping ? foot_[1 - i].to : foot_[1 - i].pos, side = across * ((i ? -1.0f : 1.0f) / wide); const vec3 out = rotate(yawQuat(yaw), {i ? -1.0f : 1.0f, 0, 0}); if (!foot_[1 - i].with) { to += side * maxf(0.75f * wide - dot(to - o, side), 0); to += out * maxf(0.07f - dot(to - o, out), 0); if (const float l = length(to - o), most = 1.45f * wide; !t.on && l > most) to = o + (to - o) * (most / l); }      // never next to the other one, or past it, or across it
    f.to += f.s < 0.25f ? to - f.to : clampLen((to - f.to) * changes, 2.0f * dt); const float e = glide((u - 0.05f) / 0.92f), q1 = 1 - u; f.pos = lerp(f.from, f.to, e) + f.went * (u * q1 * q1 * q1); f.yaw = f.fromYaw + wrapPi(f.toYaw - f.fromYaw) * e;      // near the end it no longer changes its mind
    const vec3 by = f.pos - foot_[1 - i].pos; if (const float l = length(by), least = 0.55f * wide; l < least && !foot_[1 - i].with) f.pos += side * (least - l);
    { const vec3 d = f.pos + f.held - foot_[1 - i].pos; const float l = length(d); const vec3 need = l > span && !foot_[1 - i].with ? d * (span / l - 1) : vec3{}; if (length2(need) > 1e-8f) f.held += clampLen(need, 4.0f * dt); else f.held -= clampLen(f.held, 2.0f * dt); f.pos += f.held; if (f.s >= 1) f.to = f.pos; }
    const float q = 2 * u - 1; up[i] = f.lift * (1 - q * q); heel[i] = 0.28f * sinf(u * PI) * (1 - 1.5f * u); const float b = sinf(u * PI); if (!blow && !paced) lean += flat(foot_[1 - i].pos - f.pos) * (0.05f * b) + go * ((i == first_ ? 0.030f : -0.015f) * b * sat(sp)) - vec3{0, 0.014f * b, 0};      // his hips lead, and settle with the second foot
    if (f.s >= 1) { f.stepping = false; f.s = 1; f.pos = f.to; landed[i] = plantK_ > 0.5f; }
  }
  for (int i = 0; i < 2; i++) if (foot_[i].stepping) { const float to = (i == first_ ? 0.0f : 0.5f) + 0.5f * foot_[i].s, by = to - stride - floorf(to - stride); if (by < 0.8f) stride += minf(by, 6 * dt); } else if (!foot_[1 - i].stepping && !foot_[i].with) { const float to = i == first_ ? 0.5f : 1.0f, by = to - stride; if (by > 0 && by < 0.45f) stride += minf(by, 4 * dt); } stride -= floorf(stride);      // the clip's feet are where his are
  // the foot he stands on holds him back a little when he gets too far from it
  for (int i = 0; i < 2; i++) if (!foot_[i].stepping && !foot_[i].with) { const vec3 hip = bones[size_t(T[i])].p, d = flat(hip - foot_[i].pos); const float full = length(plain[C[i]].p - plain[T[i]].p) + length(plain[F[i]].p - plain[C[i]].p), h = hip.y - 0.13f * scale, far2 = sqrtf(maxf(full * full * 0.97f - h * h, 0.01f)) + 0.06f * scale; if (const float l = length(d); l > far2) lean -= d * (minf(l - far2, 0.16f * scale) / l); }
  // hit with one leg in the air: until that foot is down his hips stay over the one he stands on. Without this he sits on nothing while the blow carries him off
  if (!blow) for (int i = 0; i < 2; i++) if (const Foot& o = foot_[1 - i]; foot_[i].stepping && !o.stepping && !o.with) { const vec3 d = flat(bones[1].p + lean - o.pos); const float l = length(d), high = smoothstepf(0.10f * scale, 0.28f * scale, shownBall_[i].y); if (l > 0.15f * scale) lean -= d * (high * minf(l - 0.15f * scale, 0.34f * scale) / l); }
  weight_.step(lean, 6.5f, 0.85f, dt); if (length2(weight_.x) > 1e-8f) for (auto& b : bones) b.p += weight_.x * plantK_;      // his weight goes over the foot that stays
  // ---- the legs: a heel comes up before a leg gets too long, and if that is not enough his hips sink
  struct Put { vec3 ankle; quat foot, toes; } at[2]; float need = 0, full[2];
  for (int pass = 0; pass < 2; pass++) {
    for (int i = 0; i < 2; i++) {
      Foot& f = foot_[i]; const vec3 hip = bones[size_t(T[i])].p; full[i] = length(bones[size_t(C[i])].p - hip) + length(bones[size_t(F[i])].p - bones[size_t(C[i])].p);
      auto goesOn = [&](quat mine) { if (!pass) { if (f.led != int(f.with)) { f.twist = fresh_ ? vec3{} : clampLen(toRotVec(normalize(shownFoot_[i] * conj(mine))), 2.6f); f.twistV = {}; } settle(f.twist, f.twistV, 0.06f, dt); } return fromRotVec(f.twist); };      // somebody else leads this leg now: the foot goes on from the way it was turned. It turns round its ball, and the ankle goes along
      if (f.with) { const xform &a = bones[size_t(F[i])], &b = bones[size_t(F[i] + 1)]; const quat q = goesOn(a.q); at[i] = {b.p + f.off - rotate(q, b.p - a.p), q * a.q, q * b.q}; continue; }
      const vec3 side = rotate(yawQuat(f.yaw), {1, 0, 0}); const float u = f.stepping ? sat(f.s) : 1, flatK = f.stepping ? maxf(1 - smoothstepf(0, 0.3f, u), smoothstepf(0.65f, 1, u)) : 1;
      const quat flatly = axisAngle(side, heel[i] + maxf(toesUp(i, c[i].rot), 0) * flatK) * yawQuat(wrapPi(f.yaw - c[i].yaw)), by = goesOn(flatly * c[i].rot) * flatly, foot = by * c[i].rot, toes = foot * c[i].toes.q; const vec3 toe = rotate(by, c[i].toe); if (!pass) settle(rise_[i], riseV_[i], 0.05f, dt);
      vec3 ball{f.pos.x, c[i].ball.y + rise_[i].y + up[i], f.pos.z}; const float sole = soleOf(i, {foot, ball - toe}, {toes, ball}), floats = smoothstepf(0.035f, 0.06f, sole - up[i]); ball.y -= f.stepping ? minf(sole - 0.8f * up[i], 0) + maxf(sole - up[i] - maxf(rise_[i].y, 0), 0) * (1 - floats) * (1 - smoothstepf(0.10f, 0.45f, u) * (1 - smoothstepf(0.55f, 0.95f, u))) : (sole - maxf(rise_[i].y, 0)) * (1 - floats);      // it stands on the ground, whatever it is: boot, hoof or claw
      float raise = 0; taut_[i] = false; if (length(ball - toe - hip) > full[i] * 0.992f && dot(flat(hip - ball), yawDir(f.yaw)) > 0) { float a = 0, b = clampf(1.05f + toesUp(i, foot), 0, 0.95f); taut_[i] = length(ball - rotate(axisAngle(side, b), toe) - hip) > full[i] * 0.992f; for (int k = 0; k < 6; k++) { raise = (a + b) * 0.5f; if (length(ball - rotate(axisAngle(side, raise), toe) - hip) > full[i] * 0.992f) a = raise; else b = raise; } }
      at[i] = {ball - rotate(axisAngle(side, raise), toe), axisAngle(side, raise) * foot, toes};
      if (!pass) if (const float l = length(at[i].ankle - hip); l > full[i] * 0.994f) { const vec3 d = flat(at[i].ankle - hip); const float h2 = full[i] * full[i] * 0.988f - length2(d), h = h2 > 0 ? sqrtf(h2) : 0.3f; need = maxf(need, clampf(hip.y - at[i].ankle.y - h, 0, 0.09f)); }
    }
    if (!pass) { settle(drop_, dropV_, need, need > drop_ ? 0.035f : 0.08f, dt); if (drop_ < 1e-4f) break; for (auto& b : bones) b.p.y -= drop_ * plantK_; }
  }
  for (int i = 0; i < 2; i++) {
    const vec3 own = bones[size_t(F[i])].p, ankle = lerp(own, at[i].ankle, plantK_); const float by = foot_[i].with ? 0 : wrapPi(foot_[i].yaw - c[i].yaw) * plantK_; const vec3 pole = foot_[i].with ? bones[size_t(C[i])].p - (bones[size_t(T[i])].p + own) * 0.5f : rotate(yawQuat(by * 0.85f), c[i].knee);
    Foot& f = foot_[i]; quat foot = nlerp(bones[size_t(F[i])].q, at[i].foot, plantK_), toes = nlerp(bones[size_t(F[i] + 1)].q, at[i].toes, plantK_); const vec3 along = normalize(ankle - bones[size_t(T[i])].p); auto square = [&](vec3 v) { return v - along * dot(v, along); };
    if (f.led != int(f.with)) { if (!fresh_) { const vec3 a = square(shownKnee_[i]), b = square(pole); if (length2(a) > 4e-6f && length2(b) > 4e-6f) f.knee = {atan2f(dot(cross(b, a), along), dot(b, a)), 0, 0}; } f.led = int(f.with); }      // and the knee from where it is
    settle(f.knee.x, f.knee.y, 0, 0.06f, dt); setLeg(i, ankle, rotate(axisAngle(along, f.knee.x), pole), foot, toes, f.with ? 0 : plantK_ * (f.stepping ? 1 - sat(up[i] / (0.03f * scale)) : 1), plantK_, f.with || fresh_ ? 0 : 2.5f * dt);
  }
}
}
