// What happens between the two men: a blow is aimed at the man who is really there, lands on his skin and shows on him, and arms stay out of bodies.
#include <string>
#include "game/duel.h"
#include "game/ease.h"
#include "game/library.h"

namespace game {
using namespace fight;
namespace {
constexpr int SLIPS_AFTER = 11;                                // a slip lasts this many frames after the last one in which a blow goes past him
int partOf(Goal at) { return at == AT_HEAD ? Actor::HEAD : at == AT_BODY ? Actor::TRUNK : Actor::LEFT_LEG_ALL; }
bool covered(const Fighter& f) { return f.guard || f.state == S_GUARD_HIT; }

// What the blow goes for, inside him. The height is the one the blow comes at, as far as there is a head or a rib at that height.
vec3 insideOf(const Actor& V, Goal at, float height, vec3 way) {
  if (at == AT_LEG) return lerp(V.bone(B_L_THIGH), V.bone(B_L_CALF), 0.62f); if (at == AT_HEAD) { const float rising = smoothstepf(0.4f, 0.8f, way.y); vec3 h = V.headCenter() + V.faceDir() * ((0.02f + 0.045f * rising) * V.scale); h.y = lerpf(clampf(height, h.y - 0.060f * V.scale, h.y + 0.02f * V.scale), h.y - 0.05f * V.scale, rising); return h; }
  const vec3 low = V.bone(B_SPINE), top = V.bone(B_SPINE2); return lerp(low, top, clampf((height - low.y) / maxf(top.y - low.y, 0.05f), 0.15f, 0.80f));
}
}

// How far his own clip moves his head, his ribs or his legs from now until then. In the middle of a blow of his own a head can go half a metre.
vec3 Duel::goes(int w, const Fighter& me, Goal at, float ahead) {
  const Actor& A = a[w]; const Clip* c = A.playing(); if (!c || at == AT_LEG) return {}; const bool blow = me.state == S_ATTACK && me.move != MV_NONE && me.move != MV_SIGNATURE; const int b = at == AT_HEAD ? B_HEAD : B_SPINE1;
  const float then = blow ? blowTime(w, me, c, s_[w].tf + ahead * HZ) : A.time + ahead; vec3 by = A.clipPoint(*c, then, b) - A.clipPoint(*c, A.time, b);
  if (const Actor::Thrown& h = A.thrown[0]; blow && h.k > 0) by += (h.s.shift + cross(h.s.trunk, vec3{0, b == B_HEAD ? 0.42f : 0.10f, 0} * A.scale)) * (glide((s_[w].tf + ahead * HZ) / maxf(float(me.hitFrame), 1)) - h.k); return rotate(yawQuat(A.yaw), by);
}

const Duel::Way& Duel::way(int w, const Clip* c, float hit, int limb, bool bent) {
  for (const Way& k : ways_[w]) if (k.clip == c && k.t.limb == limb) return k; Way k; k.clip = c; k.t = a[w].throwOf(*c, hit, limb); if (const float own = acosf(clampf(dot(normalize(k.t.bend - k.t.joint), normalize(k.t.end - k.t.bend)), -1, 1)); bent && (limb == LEFT_ARM || own > 0.6f)) { k.t.bent = true; k.t.open = clampf(own - 1.05f, 0, k.t.open); }      // a right the clip throws straight to the ribs stays a straight one
  if (limb >= LEFT_LEG) a[w].inAir(*c, limb - LEFT_LEG, hit, k.up, k.down); ways_[w].push_back(k); return ways_[w].back();
}

// From the first moment of a blow: where will both of them be when it lands, and what is missing? His whole body makes up for it, all the way from the guard to the other man's chin.
void Duel::aim(int w, const Bout& now, const Blow& B, const Clip* c, float hit, float t, bool fresh, float dt) {
  const Fighter &me = now.f[w], &him = now.f[1 - w]; Actor& A = a[w]; const Actor& V = a[1 - w]; Side& S = s_[w]; const float tf = S.tf, hf = maxf(float(me.hitFrame), 1), left = maxf(hf - tf, 0) / HZ, back = clampf(0.55f * (float(me.length) - hf), 6, 13);
  const bool folded = me.move == MV_HOOK || me.move == MV_UPPER || me.move == MV_BODY_L || me.move == MV_BODY_R; const Way& W = way(w, c, hit, B.limb, folded); const Throw& T = W.t; Actor::Thrown& h = A.thrown[0]; if (fresh) { S.walk = S.go; if (h.k > 0.01f) A.thrown[1] = h; h = {}; h.limb = B.limb; h.hinge = T.axis; S.limb = B.limb; S.aims = B.at; S.seen = false; }
  S.guards = covered(him) ? S.guards + dt : 0; const bool shut = him.state == S_GUARD_HIT || S.guards > 0.045f || (S.guards > 0 && left < 0.05f);      // arms that go up for a moment do not change where he aims
  const quat y = yawQuat(A.yaw); const vec3 stand = S.atTo + me.vel * left + (S.at - S.atTo) * expf(-SHOWN * left);
  if (tf <= hf) {                                    // later it is too late to aim
    const bool wide = B.at != AT_HEAD || me.move == MV_HOOK || me.move == MV_UPPER; const float then = float(him.frame) + left * HZ;      // in Versus nobody slips a wide one
    S.gone = (him.state == S_SLIP && !(wide && look[w].versus) && then >= 3 && then <= float(him.length - SLIPS_AFTER)) || (him.state == S_ATTACK && him.move == MV_NONE && then >= 5 && B.at == AT_HEAD && me.move != MV_UPPER);      // he will have slipped it, or dived under it: it goes where his head was
    const vec3 flies{T.way.x, me.move == MV_UPPER ? T.way.y : clampf(T.way.y, -0.35f, B.at == AT_BODY ? 0.30f : 0.45f), T.way.z}; S.way = rotate(y, normalize(flies));
    if (!S.gone || !S.seen) { S.drift += (goes(1 - w, him, B.at, left) * (1 / maxf(left, 0.02f)) - S.drift) * (S.seen ? damp(40, dt) : 1.0f); const vec3 ahead = S.drift * left, is = insideOf(V, B.at, stand.y + T.tip.y, S.way) + flat(V.vel) * (left * 0.85f); S.inner = is + ahead; S.goal = V.skinAt(partOf(B.at), is, S.way, shut) + ahead; S.seen = true; }
    const vec3 to = rotate(conj(y), S.goal - stand - h.adrift - h.late * A.melts(left)), bent = rotate(conj(y), A.bend); Steer s = aimAt(T, to, bent); if (fresh) h.s = s; else { const float life = lerpf(0.036f, 0.011f, sat(tf / hf)); Steer &a = h.s, &v = h.went; const Steer was = a; settleTo(a.shift, v.shift, s.shift, life, dt); settleTo(a.trunk, v.trunk, s.trunk, life, dt); settleTo(a.swing, v.swing, s.swing, life, dt); settle(a.hips, v.hips, s.hips, life, dt); settle(a.fold, v.fold, s.fold, life, dt);
      auto heavy = [&](vec3& x, vec3& speed, vec3 from, float most) { const vec3 d = x - from; if (const float l = length(d); l > most * dt) { x = from + d * (most * dt / l); speed = clampLen(speed, most); } }; heavy(a.shift, v.shift, was.shift, 1.5f); heavy(a.trunk, v.trunk, was.trunk, 5); heavy(a.swing, v.swing, was.swing, 12); }      // he goes after a head that moves, but he has weight: his hips most of all
  }
  h.k = tf <= hf ? glide(tf / hf) : 1 - glide((tf - hf - 1) / back); h.wrist = B.limb < LEFT_LEG ? smoothstepf(0.35f * hf, 0.9f * hf, tf) * (1 - smoothstepf(hf + 2, hf + 8, tf)) : 0;
  // ---- and his feet: a foot that is on the ground stays there
  auto spot = [&](int i) { return flat(stand + rotate(y, T.ball[i] + h.s.shift * (i ? 0.6f : 0.9f))); }; const float n = float(me.length), in = 1 / float(HZ);
  if (B.limb >= LEFT_LEG) {
    // He stands on one leg until the other one is back, and the rules take him along a little all the while: so the foot he stands on goes to the middle of that way.
    const float lasts = (W.down - hit) / maxf(c->duration() - hit, 0.05f) * (n - hf) * in; A.tread[0] = {t < W.down, false, spot(0) + clampLen(S.walk * (0.2f * lasts), 0.13f), A.yaw + T.footYaw[0], 0, maxf(0.42f * hf - tf, 0) * in};
    if (t >= W.up && t < W.down) A.tread[1] = {true, true}; else if (t < W.up) A.tread[1] = {true, false, flat(stand + rotate(y, T.first[1])), A.yaw + T.footYaw[1], 9, 9}; return;
  }
  const bool straight = !B.round && !folded; const float lands = straight ? hf + 0.5f : maxf(0.5f * hf, 6), free = hf + (straight ? 0.40f : 0.30f) * (n - hf);      // a straight one lands together with the front foot; for a round one and for every short one he is there before, and turns
  if (tf < free) { A.tread[0] = {true, false, spot(0), A.yaw + T.footYaw[0], 0, maxf(lands - tf, 0) * in}; A.tread[1] = {true, false, spot(1), A.yaw + T.footYaw[1], straight ? 9.0f : maxf(0.45f * hf - tf, 0) * in, straight ? 9.0f : maxf(0.95f * hf - tf, 0) * in}; }
}

// The last few centimetres: skin on skin, and there it stays for as long as time hangs.
void Duel::land(int w, const Bout& now, float dt) {
  const Fighter &me = now.f[w], &him = now.f[1 - w]; Actor& A = a[w]; const Actor& V = a[1 - w]; Side& S = s_[w]; const float tf = S.tf, hf = float(me.hitFrame); S.rest *= expf(-16 * dt);
  const float k = me.state == S_ATTACK && me.move != MV_SIGNATURE && me.move != MV_NONE && S.seen && !S.missed && !(S.gone && tf < hf) ? smoothstepf(hf - 4, hf, tf) * (1 - smoothstepf(hf + 1.5f, hf + 7, tf)) : 0; if (k <= 0 && S.touch > 0) S.rest = S.on; S.touch = k;
  if (k > 0) {
    const vec3 inner = insideOf(V, S.aims, S.inner.y, S.way), miss = V.skinAt(partOf(S.aims), inner, S.way, covered(him)) - A.tipOf(S.limb, S.way); const float along = dot(miss, S.way);
    S.on = (clampLen(miss - S.way * along, 0.08f) + S.way * clampf(along, -0.14f, 0.09f)) * k + S.rest;
  } else S.on = S.rest;
  if (length2(S.on) > 1e-7f) A.moveLimb(S.limb, S.on);
}

// Every blow shows on the man it lands on, whatever he is in the middle of: his head goes first, the way the fist went, then his back, then his knees, and it all hangs there for the instant the rules hold time still.
void Duel::struck(int w, const Event& e, const Bout& f) {
  const int o = 1 - w; Actor &A = a[w], &V = a[o]; const Fighter& him = f.f[o]; vec3 d = yawDir(a[w].yaw), side = rotate(yawQuat(a[w].yaw), {1, 0, 0}); if (e.dir) d = normalize(d * 0.6f + side * float(e.dir) * -0.8f); const float p = e.power;
  if (e.type == E_ELBOW) {                          // across the face and into the gravel
    d = normalize(rotate(yawQuat(f.anchorYaw), {float(e.dir), 0, 0}) + vec3{0, -0.35f, 0}); V.flinch(d, 0.55f + 0.45f * p); V.react(own(o, e.dir < 0 ? "hit_l" : "hit_r", "hit_f"), 0.35f + 0.25f * p, 0.42f);
    s_[o].lean.v += rotate(yawQuat(f.anchorYaw), {0, 0, -2.0f * float(e.dir)}) * (0.5f + p); s_[o].hurt = 0.40f + 0.5f * p; return;
  }
  const bool free = !together(him.state) && f.f[w].state == S_ATTACK && f.f[w].move != MV_SIGNATURE && s_[w].limb >= 0, whole = him.state == S_HIT || him.state == S_KO || him.state == S_DOWN;       // whole: a clip of its own takes care of most of it
  s_[o].hurt = e.type == E_BLOCK ? 0.15f : him.hurt == HURT_LEG && him.state == S_HIT ? 0.45f : 0.35f + 0.6f * p;
  if (!free) {
    if (e.type == E_BLOCK) { V.flinch(d, 0.16f + 0.16f * p); if (him.state != S_GUARD_HIT) V.react(own(o, "hit_f"), 0.22f, 0.30f); return; } if (him.hurt == HURT_LEG && him.state == S_HIT) return;
    if (him.hurt == HURT_BODY && whole) V.flinch(d * -1.0f, 0.20f); else V.flinch(d, whole ? (p > 0.45f ? 0.06f : 0.28f) : 0.60f + 0.20f * p);
    if (!whole) V.react(own(o, p > 0.45f ? (e.dir < 0 ? "hit_heavy_l" : "hit_heavy_r") : e.dir < 0 ? "hit_l" : e.dir > 0 ? "hit_r" : "hit_f", "hit_f"), 0.42f + 0.30f * p, p > 0.45f ? 0.60f : 0.42f); return;
  }
  const Side& S = s_[w]; const vec3 way = S.way, up{0, 1, 0}, arm = A.tipOf(S.limb, way) - V.bone(B_NECK) + up * 0.06f, turn = normalize(cross(arm, way) + cross(up, flat(way)) * 0.03f);
  if (e.type == E_BLOCK) { V.cover(way * (0.030f + 0.05f * p)); V.take(turn * (2.0f + 3.0f * p), cross(up, flat(way)) * (1.0f + 1.5f * p), 0.010f + 0.015f * p, 0); return; }
  if (S.aims == AT_LEG) { V.take({}, cross(up, flat(way)) * -1.6f, 0.060f, 0.10f); return; }                                                          // that leg gives
  if (S.aims == AT_BODY) { const vec3 folds = cross(up, flat(way)) * -1.0f; V.take(folds * (4 + 3 * p), folds * (4 + 5 * p), 0.030f + 0.04f * p, 0.25f + 0.3f * p); }      // he folds over it
  else V.take(turn * (9 + 12 * p), turn * (1.6f + 6.5f * p), 0.012f + 0.055f * p, p > 0.45f ? 0.45f + 0.35f * p : 0.12f);
  if (!whole) V.react(own(o, p > 0.45f ? (e.dir < 0 ? "hit_heavy_l" : "hit_heavy_r") : e.dir < 0 ? "hit_l" : e.dir > 0 ? "hit_r" : "hit_f", "hit_f"), 0.25f + 0.25f * p, p > 0.45f ? 0.60f : 0.42f);
}

// Heads, hands and forearms lie against the other man's body, never in it.
void Duel::keepOff(const Bout& now, float dt) {
  const bool near = length(flat(a[0].bone(B_PELVIS) - a[1].bone(B_PELVIS))) < 1.75f; if (near) for (int i = 0; i < 2; i++) skin_[i].update(a[i]);
  const State st = State(s_[0].state < 0 ? 0 : s_[0].state); const int shot = top_;
  for (int w = 0; w < 2; w++) {                      // the head first: the back bends to bring it out
    Actor& A = a[w]; const vec3 h = A.headCenter(); vec3& now = s_[w].head; const bool locked = w == shot && (st == P_STUFF || st == P_CHOKE || st == P_CHOKE_OUT);
    // From where it was held a picture ago, like the arms below: in a headlock there is an arm on every side of him, and the shortest way out from inside would change all the time. There it only settles, slowly.
    vec3 p = h + now * expf(-(locked ? 2.0f : 8.0f) * dt), out; if (near) for (int pass = 0; pass < 3; pass++) { const float over = minf(0.100f * A.scale - skin_[1 - w].outside(p, &out, true), 0.16f); if (over < 0.001f) break; p += out * over; }
    now += clampLen((clampLen(p - h, locked ? 0.12f : 0.20f) - now) * damp(locked ? 9.0f : 30.0f, dt), (locked ? 0.8f : 4.0f) * dt); if (length2(now) < 4e-6f) continue; A.moveHead(now); skin_[w].update(A);
  }
  for (int w = 0; w < 2; w++) land(w, now, dt);      // after the heads are where they stay
  if (together(st)) armsHold(near, st, dt); else armsApart(near, dt);
}

// Two men who stand free: an arm that would go into the other one is turned at the shoulder, and its elbow bends a little further, the way it bends anyway. Whoever is hitting touches him, of course.
void Duel::armsApart(bool near, float dt) {
  for (int w = 0; w < 2; w++) for (int h = 0; h < 2; h++) {
    Actor& A = a[w]; Side& Z = s_[w]; Arm& arm = Z.arm[h]; const bool hits = Z.limb == h && Z.touch > 0; const int J = h ? B_R_ARM : B_L_ARM; const vec3 S = A.bone(J), E0 = A.bone(J + 1) - S, W0 = A.bone(J + 2) - A.bone(J + 1), tip0 = armPoint(A, h, 6) - A.bone(J + 2), hinge = A.hinge(h); vec3 turn = arm.turn * expf(-9 * dt); float fold = arm.fold * expf(-9 * dt);
    if (near && !hits) for (int pass = 0; pass < 4; pass++) {
      const quat q = fromRotVec(turn), b = q * axisAngle(hinge, fold); const vec3 E = S + rotate(q, E0), W = E + rotate(b, W0), T = W + rotate(b, tip0); float deep = 0; vec3 push, at;
      for (int k = 0; k < 7; k++) { const vec3 p = k == 0 ? lerp(S, E, 0.45f) : k == 1 ? lerp(S, E, 0.75f) : k == 2 ? E : k == 3 ? lerp(E, W, 0.33f) : k == 4 ? lerp(E, W, 0.68f) : k == 5 ? W : T; vec3 out; const float over = minf(skin_[w].arm[k] - (k < 2 ? 0.030f : 0.012f) - skin_[1 - w].outside(p, &out), 0.12f); if (over > deep) { deep = over; push = out * over; at = p; } }
      if (deep < 0.002f) break; const vec3 r = at - S; turn = clampLen(turn + cross(r, push) * (1 / maxf(length2(r), 0.03f)), 0.42f); const vec3 r2 = at - E; if (length2(r2) > 0.01f) fold = clampf(fold + 0.5f * dot(cross(r2, push), rotate(q, hinge)) / length2(r2), -0.10f, 0.50f);
    }
    settleTo(arm.turn, arm.turnV, turn, 0.022f, dt); vec3 f{arm.fold, 0, 0}, fv{arm.foldV, 0, 0}; settleTo(f, fv, {fold, 0, 0}, 0.022f, dt); arm.fold = f.x; arm.foldV = fv.x;
    if (length2(arm.turn) > 1e-7f || fabsf(arm.fold) > 1e-3f) A.swingArm(h, arm.turn, arm.fold);
  }
}

// Two men who have hold of each other.
void Duel::armsHold(bool near, State st, float dt) {
  const int shot = top_, held = 1 - top_; static const int kBone[2][3] = {{B_L_ARM, B_L_FORE, B_L_HAND}, {B_R_ARM, B_R_FORE, B_R_HAND}};
  // An arm that has hold of something goes where that goes: one man's with the other's neck; his with the other's back, or with the hands he is peeling off.
  auto moved = [&](int w, int b) { return a[w].bone(b) - a[w].plain[b].p; };
  const bool neck = st == P_STUFF || st == P_CHOKE || st == P_CHOKE_OUT; const float hold = near && onFeet(st) ? sat(tussle_ * 1.3f) : 0;
  for (int w : {held, shot}) for (int h = 0; h < 2; h++) {
    Actor& A = a[w]; Arm& arm = s_[w].arm[h]; arm.turn = arm.turnV = {}; arm.fold = arm.foldV = 0; const vec3 S = A.bone(kBone[h][0]), E0 = A.bone(kBone[h][1]), W0 = A.bone(kBone[h][2]), tip = armPoint(A, h, 6) - W0; const float l1 = length(E0 - S), l2 = length(W0 - E0); vec3 E1 = E0, W1 = W0;
    const float grip = s_[w].short_ < SHORT_LAST && s_[w].hand == h ? 0 : hold; arm.grip += (grip - arm.grip) * damp(24, dt);      // not the arm he is hitting with
    if (arm.grip > 0.02f) { const vec3 by = w == held ? moved(shot, neck ? B_HEAD : B_SPINE2) : neck ? (moved(held, B_L_HAND) + moved(held, B_R_HAND)) * 0.5f : moved(held, B_SPINE1); E1 += (A.plain[kBone[h][1]].p + by - E0) * arm.grip; W1 += (A.plain[kBone[h][2]].p + by - W0) * arm.grip; E1 = S + normalize(E1 - S) * l1; W1 = E1 + normalize(W1 - E1) * l2; }
    // It starts from where it was held a picture ago, on its way back to where the clip has it, and is pushed out again from there. Started from inside the other man, the shortest way out would change from picture to picture and the arm would jump.
    const float back = expf(-8.0f * dt); vec3 E = S + normalize(E1 + arm.elbow * back - S) * l1, W = E + normalize(W1 + arm.wrist * back - E) * l2;
    if (near) for (int pass = 0; pass < 4; pass++) {
      vec3 pe, pw; float de = 0, dw = 0;
      for (int k = 0; k < 7; k++) {
        const vec3 p = k == 0 ? lerp(S, E, 0.45f) : k == 1 ? lerp(S, E, 0.75f) : k == 2 ? E : k == 3 ? lerp(E, W, 0.33f) : k == 4 ? lerp(E, W, 0.68f) : k == 5 ? W : W + tip; vec3 out; const float soft = k < 2 ? 0.030f : 0.012f;       // upper arms press into a big man a little
        float over = minf(skin_[w].arm[k] - soft - skin_[1 - w].outside(p, &out), 0.14f); const float under = skin_[w].arm[k] * 0.6f - p.y; if (under > maxf(over, 0)) { over = minf(under, 0.14f); out = {0, 1, 0}; } if (over <= 0) continue;      // nor in the ground
        if (k <= 4 && over > de) { de = over; pe = out * over * (k < 2 ? 1.25f : 1.0f); } if (k >= 3 && over > dw) { dw = over; pw = out * over; }
      }
      if (de <= 0 && dw <= 0) break; E += pe; W += pw; E = S + normalize(E - S) * l1; W = E + normalize(W - E) * l2;
    }
    const vec3 we = clampLen(E - E1, 0.24f), ww = clampLen(W - W1, 0.30f); follow(arm.elbow, arm.elbowV, arm.elbowTo, we, 60, dt); follow(arm.wrist, arm.wristV, arm.wristTo, ww, 60, dt);
    const vec3 oe = S + normalize(E1 + arm.elbow - S) * l1, ow = oe + normalize(W1 + arm.wrist - oe) * l2; if (length2(oe - E0) + length2(ow - W0) > 4e-6f) A.moveArm(h, oe, ow);
  }
}
}
