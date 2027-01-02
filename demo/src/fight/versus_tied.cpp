// Versus: everything two fighters do while holding on to each other. The takedown and the sprawl, the neck, the clinch, the slam and the ground.
// `top` has Boone's part in the clips, the other man Truck's. Lengths and distances are the ones in bout.h, because the clips are built to them.
// No hold on the feet lasts longer than three seconds, and nobody stays on the ground longer than the lot has patience for.
#include "fight/versus_tuning.h"

namespace fight {

// ---------------------------------------------------------------- holding on and letting go
void Versus::tie(State s, int frames, int dir, int from) {
  const bool fresh = !together(f[0].state); const vec3 were[2] = {f[0].pos, f[1].pos}; const float faced[2] = {f[0].yaw, f[1].yaw};
  for (int i = 0; i < 2; i++) { enter(i, s, frames, dir); f[i].frame = from; f[i].vel = {}; f[i].guard = false; if (fresh) { man[i].asked.press = 0; man[i].sprawl = man[i].handsUp = man[i].taken = man[i].links = man[i].shy = 0; man[i].knock = {}; combo[i] = -1; comboAt[i] = 0; } }
  if (fresh) { anchorVel = {}; swing = 0; if (const float r = length(anchor); r > ROOM) anchor *= ROOM / r; }
  for (int i = 0; i < 2; i++) { carry[i] = {}; twist[i] = 0; }
  place();
  for (int i = 0; i < 2; i++) { carry[i] = were[i] - f[i].pos; f[i].pos = were[i]; twist[i] = wrapPi(faced[i] - f[i].yaw); f[i].yaw = faced[i]; }       // nobody jumps: whatever is left between them and the clip melts away
}

void Versus::untie() {
  place(); if (f[0].state == P_CLINCH_OUT) man[0].apart = man[1].apart = CLINCH_AGAIN;
  for (int i = 0; i < 2; i++) { enter(i, S_IDLE); f[i].vel = {}; f[i].guard = false; f[i].balance = maxf(f[i].balance, 0.6f); man[i].asked.press = 0; man[i].sharp = man[i].open = 0; }
  choke = peel = 0; squeezed = maxf(0, girth(0) + girth(1) - gap());
  if (freed >= 0) { man[freed].sharp = BROKE_FREE; man[1 - freed].open = LEFT_STANDING; freed = -1; }
}

// How long a man who is thrown away is in the air, frames: thicket lets go of him up there; raul's belly meets him nine frames after they have hold of each other.
static int flight(const Signature& s) { return s.hit[1] < BUMPED ? s.hit[1] - 9 : 24; }

// Where each man is along the anchor's +Z when a state begins and when it ends.
struct Spots { float b0, t0, b1, t1; int from, to; };                  // and the frames between which they get there, if it isn't the whole state
static Spots spotsOf(State s, const Signature& sig) {
  switch (s) {
    case P_SHOT: return {0, SHOT_DIST, SHOT_DRIVE, SHOT_DRIVE, F_SHOT_CONTACT, F_SHOT_LAND + 12};
    case P_STUFF: return {0, SHOT_DIST, 0, CHOKE_DIST, 0, 0};
    case P_CHOKE: case P_CHOKE_FINISH: return {0, CHOKE_DIST, 0, CHOKE_DIST, 0, 0};
    case P_CHOKE_OUT: return {0, CHOKE_DIST, -0.35f, 1.25f, 0, 0};
    case P_CLINCH_IN: return {0, GRAB_DIST, 0, CLINCH_DIST, 0, 0};
    case P_CLINCH: case P_KNEE: return {0, CLINCH_DIST, 0, CLINCH_DIST, 0, 0};
    case P_CLINCH_OUT: return {0, CLINCH_DIST, -0.55f, 0.85f, 0, 0};
    case P_SLAM: return {0, CLINCH_DIST, SLAM_DRIVE, SLAM_DRIVE, 18, F_SLAM_LAND};
    case P_SIGNATURE: if (sig.sting == STING_PUSH) return {0, GRAB_DIST, 0, THROWN_AWAY, sig.hit[1] - flight(sig), sig.hit[1] + 6}; return {0, GRAB_DIST, HAY_BALE, HAY_BALE, 14, sig.hit[1]};
    case P_THROWN: return {0, 0, -0.55f, 0.55f, 0, 0};
    case P_GETUP: return {-0.55f, 0.55f, -GETUP_DIST, GETUP_DIST, 0, 0};
    default: return {};
  }
}

// Keep pos and yaw meaningful for the camera and the sound while the clips do the drawing.
void Versus::place() {
  Fighter &b = f[top], &t = f[1 - top]; const State s = b.state; if (!together(s)) return;
  const Spots p = spotsOf(s, style[top]->sig); const float n = float(b.frame), k = p.to ? smoothstepf(float(p.from), float(p.to), n) : smooth01(b.length ? n / float(b.length) : 1);
  const vec3 fwd = yawDir(anchorYaw);
  for (int i = 0; i < 2; i++) { carry[i] *= 0.84f; twist[i] *= 0.84f; }
  b.pos = anchor + fwd * lerpf(p.b0, p.b1, k) + carry[top]; t.pos = anchor + fwd * lerpf(p.t0, p.t1, k) + carry[1 - top];
  for (Fighter& x : f) if (const float r = length(x.pos); r > CIRCLE) x.pos *= CIRCLE / r;
  b.yaw = wrapPi(anchorYaw + twist[top]); t.yaw = wrapPi(anchorYaw + PI + twist[1 - top]);
}

// The pile never ends up in the crowd: the anchor eases toward the middle until everything from `back` to `ahead` along it fits in the circle.
void Versus::drift(float back, float ahead, float fastest) {
  vec3 need; const vec3 ends[2] = {anchor + yawDir(anchorYaw) * back, anchor + yawDir(anchorYaw) * ahead};
  for (int i = 0; i < 4; i++) { const vec3 p = ends[i & 1] + need; const float r = length(p); if (r > ROOM) need += p * (ROOM / r - 1); }
  vec3 want = need * 3.2f; const float v = length(want); if (v > fastest) want *= fastest / v;
  anchorVel += (want - anchorVel) * damp(9, DT); anchor += anchorVel * DT;
}

// The other man has the better idea, so he gets Boone's part. Nobody moves: only the anchor changes ends.
void Versus::swapParts() { anchor += yawDir(anchorYaw) * CLINCH_DIST; anchorYaw = wrapPi(anchorYaw + PI); anchorVel = {}; top = 1 - top; }

void Versus::tiedUp(const Keys* k) {
  const int b = top, t = 1 - top; Fighter &x = f[b], &h = f[t]; const State s = x.state; const int n = x.frame; const bool ends = x.length && n >= x.length;
  if (s == P_STUFF) { man[0].tugged++; man[1].tugged++; }
  if (s == P_STUFF || s == P_CHOKE || s == P_CLINCH_IN || s == P_CLINCH || s == P_KNEE) holdFor++;
  if (s >= P_MOUNT && s <= P_SAVE) { groundFor++; tally[b].onTop += DT; if (sinceElbow < WORKING) score(b, SCORE_CONTROL * DT); }
  switch (s) {
    case P_SHOT:
      drift(SHOT_DRIVE - GETUP_DIST, SHOT_DRIVE + GETUP_DIST, 1.8f);
      if (latest && n <= latest && (man[t].sprawl > 0 || pressed(t, KEY_SHOOT))) {      // hips back, chest on his shoulders, and an arm around his neck
        spend(b, STUFFED_COST); spend(t, SPRAWL_COST); man[t].sprawl = 0; holdFor = 0; peel = 0; tie(P_STUFF, F_STUFF, 0, n); break;
      }
      if (n == F_SHOT_LAND) {
        const float hurt = minf((x.move == MV_SIGNATURE ? style[b]->sig.damage : SHOT_HURTS) * style[b]->power * hurts(b), maxf(0, hp[t] - 0.01f)); tally[b].takedowns++; hurtHim(t, hurt); spend(t, SHOT_WINDS); score(b, SCORE_TAKEDOWN); warm(b, 0.05f); freeze = FREEZE_LAND;
        emit(E_LAND, t, 1, 0, MV_NONE, anchor + yawDir(anchorYaw) * SHOT_DRIVE);
      }
      if (ends) climbOn(SHOT_DRIVE);
      break;
    case P_STUFF:
      drift(-0.35f, 1.25f, 0.5f);
      if (n == 14) emit(E_STUFFED, t, 0.8f, 0, MV_NONE, anchor + vec3{0, 1.0f, 0});
      if (k[b].press) { peel = minf(0.4f, peel + PEEL_PRESS * 0.6f * tug(b)); emit(E_PEEL, b, peel); }             // a quick man is already fighting the hands
      if (ends) { choke = 0.3f; deep = rng.range(1 - DEEP, 1 + DEEP); tie(P_CHOKE, 0); emit(E_CHOKE, t, 0.8f); }
      break;
    case P_CHOKE: inTheChoke(k); break;
    case P_CHOKE_OUT: drift(-0.35f, 1.25f, 0.5f); choke = maxf(0, choke - DT * 1.5f); if (ends) untie(); break;
    case P_CLINCH_IN: drift(-0.55f, 0.85f, 0.5f); if (ends) { tie(P_CLINCH, 0); emit(E_CLINCH, b, 0.6f); } break;
    case P_CLINCH: inTheClinch(k); break;
    case P_KNEE:
      drift(-0.55f, 0.85f, 0.5f); wantsOut(t, k[t]);
      if (n == F_KNEE_HIT) {
        const Strike& w = STRIKE[MV_KNEE]; const float hurt = w.damage * style[b]->kick * strength(b) * hurts(b) * rng.range(0.94f, 1.06f);
        tally[b].landed++; tally[b].kicksLanded++; peel = minf(1, peel + ON_ONE_LEG); hurtHim(t, hurt); spend(t, w.wind * strength(b)); score(b, SCORE_LANDED); h.balance = maxf(0, h.balance - w.shake); freeze = FREEZE_SOLID;
        const vec3 at = h.pos + vec3{0, style[t]->height * 0.60f, 0}; emit(E_HIT, b, w.power, x.dir, MV_KNEE, at);
        if (hp[t] <= 0) { man[t].rattled = 0; untie(); knockDown(t, 1, 0.8f); return; }
      }
      if (ends) tie(P_CLINCH, 0);
      break;
    case P_CLINCH_OUT: drift(-0.55f, 0.85f, 0.5f); if (ends) untie(); break;
    case P_SLAM: slam(); break;
    case P_SIGNATURE: hayBale(); break;
    case P_MOUNT: case P_REST: case P_ELBOW: onTheGround(k); break;
    case P_BUCK: bucking(k); break;
    case P_SAVE: drift(-GETUP_DIST, GETUP_DIST, 0.4f); if (ends) { tie(P_MOUNT, 0); buckWait = BUCK_AGAIN; } break;
    case P_THROWN: drift(-GETUP_DIST, GETUP_DIST, 0.6f); if (ends) { tie(P_GETUP, F_GETUP, x.dir); emit(E_GETUP, b); } break;
    case P_GETUP: drift(-GETUP_DIST, GETUP_DIST, 0.6f); if (ends) untie(); break;
    case P_TAP:
      for (int slap : SLAPS) if (n % F_TAP_LOOP == slap) emit(E_TAP, t, 0.8f, 0, MV_NONE, anchor + rightOf(anchorYaw) * -0.7f);
      if (n >= TAP_FOR) { tie(P_RELEASE, F_RELEASE); emit(E_LET_GO, b, 1); finish(END_TAP, b); }
      break;
    default: break;                                                    // over: runClock() ends the fight when the clip has run
  }
  if (together(f[0].state)) place();
}

// ---------------------------------------------------------------- the neck
// How much this press counts: all of it once he has had time to set his grip again.
float Versus::tug(int who) { const float set = minf(1, float(man[who].tugged) / float(TUG)); man[who].tugged = 0; return set; }

// He shot, and now he is under the other man with an arm around his neck. He pulls at the hands, the other one squeezes, and within three seconds it is over one way or the other.
void Versus::inTheChoke(const Keys* k) {
  const int b = top, t = 1 - top; const int n = f[b].frame; drift(-0.35f, 1.25f, 0.5f); const float better = grip(style[b]->escape, style[t]->ground); man[0].tugged++; man[1].tugged++;
  if (k[b].press) { peel = minf(1, peel + PEEL_PRESS * (k[b].press & KEY_SHOOT ? 1.0f : 0.5f) * better * deep * lerpf(0.6f, 1, strength(b)) * tug(b)); emit(E_PEEL, b, peel); }
  if (k[t].press && peel < 1) { peel = maxf(0, peel - SQUEEZE_PRESS * (k[t].press & KEY_SHOOT ? 1.0f : 0.5f) * tug(t)); spend(t, SQUEEZE_COST); emit(E_SQUEEZE, t, sat(0.5f + choke * 0.5f)); }
  if (peel < 1) peel = maxf(0, peel - PEEL_SLIPS * DT);
  man[b].asked.press = man[t].asked.press = 0;
  choke = lerpf(0.3f, 1, sat(float(n) / float(CHOKE_MOST))) * (1 - 0.65f * peel); spend(b, CHOKED_COST * DT); score(t, SCORE_CONTROL * DT);
  hurtHim(b, minf(maxf(0, hp[b] - 0.01f), CHOKED_HURTS * choke * DT * style[t]->ground / style[b]->chin));
  if (n % 40 == 18) emit(E_SQUEEZE, t, sat(0.4f + choke * 0.6f));
  if (peel >= 1 && n >= CHOKE_LEAST) { f[t].balance = maxf(0, f[t].balance - 0.25f); tie(P_CHOKE_OUT, F_CHOKE_OUT, 1); emit(E_CHOKE_OUT, b, 1); return; }
  if (n < CHOKE_MOST) return;
  if (hp[b] < SLEEPS) { hp[b] = 0; tie(P_CHOKE_FINISH, F_CHOKE_FINISH); emit(E_CHOKED, b, 1); finish(END_CHOKE, t); return; }      // he had nothing left to pull with
  spend(b, THROWN_OFF); hurtHim(b, minf(maxf(0, hp[b] - 0.01f), THROWN_OFF_HURTS * style[t]->power / style[b]->chin)); freeze = FREEZE_LIGHT; freed = t; tie(P_CHOKE_OUT, F_CHOKE_OUT, -1); emit(E_CHOKE_OUT, t, 1);
}

// ---------------------------------------------------------------- chest to chest
void Versus::lockUp(int who) {
  const Fighter &x = f[who], &h = f[1 - who]; const vec3 to = normalize(flat(h.pos - x.pos)); top = who; anchorYaw = yawOf(to); anchor = x.pos + to * (0.5f * (gap() - GRAB_DIST));
  holdFor = 0; peel = fought[0] = fought[1] = 0; for (Man& m : man) { m.shortWait = SHORT_WAIT / 2; m.shortLands = 0; }
  spend(who, 0.015f); tie(P_CLINCH_IN, F_CLINCH_IN);
}

// True when one of them has put the other man down.
bool Versus::shortPunches() {
  for (int j = 0; j < 2; j++) {
    const int i = first ^ j, o = 1 - i; Man& m = man[i]; if (m.shortWait > 0) m.shortWait--;
    if (m.shortLands > 0 && --m.shortLands == 0) {
      const float hurt = SHORT_HURTS * style[i]->power * strength(i) * hurts(i); const bool last = hp[o] <= EMPTY; tally[i].landed++; hurtHim(o, minf(hurt, maxf(0, hp[o] - 0.01f))); spend(o, SHORT_WINDS); score(i, SCORE_LANDED * 0.5f); freeze = maxf(freeze, 0.035f);
      emit(E_HIT, i, 0.30f, m.shortSide < 0 ? 1 : -1, m.shortSide < 0 ? MV_BODY_L : MV_BODY_R, f[o].pos + vec3{0, style[o]->height * 0.62f, 0});
      if (last) { man[o].rattled = 0; untie(); knockDown(o, 1, 0.6f); return true; }
    }
    if (!(m.asked.press & (KEY_LEFT | KEY_RIGHT))) continue;
    if (m.shortWait > 0) { m.waited = 0; continue; }                   // the other hand first; this one is not forgotten
    m.shortSide = m.asked.press & KEY_LEFT ? -1 : 1; m.asked.press = 0; m.shortWait = SHORT_WAIT; m.shortLands = SHORT_HIT; tally[i].thrown++; work(i, SHORT_COST);
    emit(E_SWING, i, 0.3f, m.shortSide, m.shortSide < 0 ? MV_BODY_L : MV_BODY_R, f[i].pos + vec3{0, 1.2f, 0});
  }
  return false;
}

// Moving off, and fighting the hands.
void Versus::wantsOut(int who, const Keys& k) {
  const vec3 to = yawDir(anchorYaw) * (who == top ? 1.0f : -1.0f); const float back = sat(-dot(k.move, to)), across = fabsf(dot(k.move, rightOf(anchorYaw))), better = grip(style[who]->escape, style[1 - who]->escape) * lerpf(0.6f, 1, strength(who)) * (f[who].state == P_KNEE ? 2.0f : 1.0f);
  const float work = CLINCH_AWAY * DT * maxf(back, 0.4f * across) * better + (pressed(who, SLIPS) ? CLINCH_PRESS * better : 0); peel = minf(1, peel + work); fought[who] += work; if (work > 0.05f) emit(E_PEEL, who, peel);
}

// Forehead to forehead. Short punches, a knee, or pick him up; and whoever wants out moves off and fights the hands.
void Versus::inTheClinch(const Keys* k) {
  const int n = holdFor; drift(-0.55f, 0.85f, 0.5f); if (shortPunches()) return; peel = minf(1, peel + CLINCH_FADE * DT);
  for (int i = 0; i < 2; i++) { wantsOut(i, k[i]); breatheIn(i, LEANING * style[i]->gas * DT); }
  if (n < F_CLINCH_IN + CLINCH_LEAST) { man[0].waited = man[1].waited = 0; return; }                              // first they have to get hold of each other; what they press meanwhile is kept
  if (peel >= 1 || n >= F_CLINCH_IN + CLINCH_MOST) { const bool lot = peel < 1; const float more = fought[0] - fought[1]; freed = lot || fabsf(more) < 0.2f ? -1 : more > 0 ? 0 : 1; tie(P_CLINCH_OUT, F_CLINCH_OUT); emit(E_CLINCH_OUT, top, 0.6f); if (lot) emit(E_BREAK_UP, top); return; }
  for (int j = 0; j < 2; j++) {
    const int i = first ^ j; Man& m = man[i]; if (m.shortLands > 0) continue;
    if ((m.asked.press & KEY_KICK) && n + F_KNEE < HOLD_MOST) {
      m.asked.press = 0; if (i != top) swapParts(); tally[i].thrown++; tally[i].kicks++; work(i, STRIKE[MV_KNEE].cost); man[0].shortLands = man[1].shortLands = 0;
      tie(P_KNEE, F_KNEE, rng.i(2) ? 1 : -1); emit(E_SWING, i, STRIKE[MV_KNEE].power, 0, MV_KNEE, f[i].pos + vec3{0, 1, 0}); return;
    }
    if ((m.asked.press & KEY_SHOOT) && f[i].stamina < SPENT) { m.asked.press = 0; peel = minf(1, peel + CLINCH_PRESS * 0.3f); emit(E_PEEL, i, peel); }      // he heaves, and nothing comes up
    if (m.asked.press & KEY_SHOOT) {
      m.asked.press = 0; if (i != top) swapParts(); tally[i].shots++; work(i, SLAM_COST); man[0].shortLands = man[1].shortLands = 0; man[1 - i].sprawl = 0;
      latest = int(clampf(float(LIFT) * style[1 - i]->sprawl / style[i]->shoot, float(LIFT_LEAST), float(LIFT_MOST)));
      tie(P_SLAM, F_SLAM); emit(E_TELL, i, 0.5f, 0, MV_NONE, f[i].pos); return;
    }
  }
}

// He bends his knees and wraps his hips. Drop your own in time and you stay on your feet; or go for a ride.
void Versus::slam() {
  const int b = top, t = 1 - top, n = f[b].frame; drift(SLAM_DRIVE - GETUP_DIST, SLAM_DRIVE + GETUP_DIST, 1.2f);
  if (n <= latest && pressed(t, KEY_SHOOT | SLIPS)) { spend(t, SPRAWL_COST); peel = minf(1, peel + 0.35f); emit(E_STUFFED, t, 0.6f, 0, MV_NONE, anchor + vec3{0, 1.0f, 0}); tie(P_CLINCH, 0); return; }
  if (n == F_SLAM_LAND) {
    const float hurt = minf(SLAM_HURTS * style[b]->power * hurts(b), maxf(0, hp[t] - 0.01f)); tally[b].takedowns++; hurtHim(t, hurt); spend(t, SLAM_WINDS); score(b, SCORE_TAKEDOWN); warm(b, 0.05f); freeze = FREEZE_HEAVY;
    emit(E_LAND, t, 1, 0, MV_NONE, anchor + yawDir(anchorYaw) * SLAM_DRIVE);
  }
  if (n >= F_SLAM) climbOn(SLAM_DRIVE);
}

// ---------------------------------------------------------------- the signature moves that take hold of him
void Versus::gone(int who) {
  const Fighter &x = f[who], &h = f[1 - who]; const Signature& s = style[who]->sig; const vec3 to = normalize(flat(h.pos - x.pos)); top = who; anchorYaw = yawOf(to); peel = 0; holdFor = 0;
  if (s.sting == STING_SHOT) { anchor = h.pos - to * SHOT_DIST; latest = 0; tally[who].shots++; emit(E_SHOT, who, 1, 0, MV_SIGNATURE, x.pos); tie(P_SHOT, F_SHOT, 0, SHOT_ENTRY); f[who].move = MV_SIGNATURE; return; }
  anchor = h.pos - to * GRAB_DIST; tie(P_SIGNATURE, s.length); f[who].move = MV_SIGNATURE;
}

// Whoever has another man up turns toward the middle until there is room for him to come down `ahead` of them, and stands still again by the time he lets go. 0: he has let go.
void Versus::turnIn(float ahead) {
  float off = 0; const float r = length(anchor), room = ROOM - CLEAR;
  if (ahead > 0 && r > 0.01f) {
    const float out = wrapPi(anchorYaw - yawOf(anchor)), least = acosf(clampf((room * room - r * r - ahead * ahead) / (2 * r * ahead), -1, 1));       // how far he looks away from "straight out", and how far he has to
    if (fabsf(out) < least) off = (out < 0 ? -1.0f : 1.0f) * (least - fabsf(out));
  }
  swing += (clampf(off * 8, -SWINGS, SWINGS) - swing) * damp(12, DT); anchorYaw = wrapPi(anchorYaw + swing * DT);
}

void Versus::hayBale() {
  const int b = top, t = 1 - top, n = f[b].frame; const Signature& s = style[b]->sig; const bool away = s.sting == STING_PUSH, up = n < s.hit[1] - (away ? flight(s) : 8);
  turnIn(!up ? 0 : away ? THROWN_AWAY + LIES : HAY_BALE + GETUP_DIST);
  if (up) drift(-0.3f, 0.3f, 0.5f); else if (away) drift(-0.3f, THROWN_AWAY + LIES, 1.2f); else drift(HAY_BALE - GETUP_DIST, HAY_BALE + GETUP_DIST, 1.2f);
  if (away && s.hit[1] < BUMPED && n == s.hit[1] - flight(s)) { freeze = FREEZE_HEAVY; emit(E_HIT, b, 0.85f, 0, MV_KNEE, f[t].pos + vec3{0, 1, 0}); }      // belly to belly: it sounds and shakes like a knee to the body
  if (n == s.hit[1]) {
    const float hurt = s.damage * style[b]->power * hurts(b); tally[b].shots++; tally[b].takedowns++; hurtHim(t, minf(hurt, maxf(0, hp[t] - 0.01f))); spend(t, SLAM_WINDS); score(b, SCORE_TAKEDOWN); freeze = FREEZE_DOWN;
    emit(E_LAND, t, 1, 0, MV_SIGNATURE, anchor + yawDir(anchorYaw) * (away ? THROWN_AWAY : HAY_BALE));
  }
  if (n < s.length) return;
  if (!away) { climbOn(HAY_BALE); return; }
  untie(); man[t].rattled = 0.5f; if (hp[t] <= 0.05f) knockDown(t, -1, 1, true); else { enter(t, S_RISE, RISE, -1); emit(E_RISE, t, 0.3f); }
}

// ---------------------------------------------------------------- on the ground
void Versus::climbOn(float ahead) {
  anchor += yawDir(anchorYaw) * ahead; tie(P_MOUNT, 0); groundFor = idleOnTop = elbowSide = sameSide = 0; sinceElbow = NEVER; buckWait = BUCK_FIRST; man[0].asked.press = man[1].asked.press = 0;
  f[top].balance = lerpf(0.65f, 1, strength(top)); emit(E_MOUNT, top, 1, 0, MV_NONE, anchor);
}

// His balance is what he sits on: every elbow costs some, sitting still wins it back, and lying on him wins it back fast.
void Versus::onTheGround(const Keys* k) {
  const int b = top, t = 1 - top; Fighter &x = f[b], &h = f[t]; const int n = x.frame; drift(-GETUP_DIST, GETUP_DIST, 0.4f);
  if (sinceElbow < NEVER) sinceElbow++;
  buckWait--; if (x.state != P_ELBOW) idleOnTop++;
  h.guard = k[t].guard && h.stamina > 0.03f; if (h.guard) spend(t, COVER_COST * DT);
  if (x.state == P_ELBOW) {
    if (n == F_ELBOW_HIT) { landElbow(); if (!(x.state == P_ELBOW)) return; }
    if (n < F_ELBOW) return;
  }
  const bool resting = x.state == P_REST, settling = resting && n < REST_LEAST; if (settling && man[b].waited > UP_AFTER) man[b].waited = UP_AFTER;      // whatever he asks for: when he has lain there for a moment
  x.balance = minf(1, x.balance + DT * (resting ? BASE_RESTING : BASE_SITTING)); breatheIn(b, DT * (resting ? BREATHE_RESTING : BREATHE_ON_TOP) * style[b]->gas);
  spend(t, DT * (resting ? LAIN_ON_COST : UNDER_COST));
  if (buckWait <= 0 && pressed(t, KEY_SHOOT)) {                        // hips up, and over one shoulder
    const float side = dot(man[t].asked.move, rightOf(anchorYaw)); const int dir = side > 0.3f ? 1 : side < -0.3f ? -1 : rng.i(2) ? 1 : -1; leaned = 0; heavy = resting; if (x.state == P_ELBOW) x.balance = maxf(0, x.balance - BASE_CAUGHT);
    spend(t, BUCK_COST); tie(P_BUCK, F_BUCK, dir); emit(E_BUCK, t, lerpf(0.6f, 1, strength(t)), dir, MV_NONE, anchor); return;
  }
  if (pressed(t, buckWait > 0 ? EVERY_KEY : EVERY_KEY & ~KEY_SHOOT)) { x.balance = maxf(0.02f, x.balance - SQUIRM * grip(style[t]->escape, style[b]->ground)); emit(E_PEEL, t, 1 - x.balance); }      // he never lies still
  if (groundFor >= GROUND_MOST || idleOnTop >= STALLING) { breakUp(); return; }
  if (settling) return;
  if (x.state != P_ELBOW && man[b].waited >= UP_AFTER && pressed(b, SLIPS)) { tie(P_GETUP, F_GETUP, elbowSide ? elbowSide : 1); emit(E_GETUP, b); return; }                              // he has had enough of the ground: up, and carry on
  const u32 hand = man[b].asked.press & BLOWS;
  if (pressed(b, BLOWS | KEY_SIGNATURE)) {
    const int side = hand & KEY_LEFT ? -1 : hand & KEY_RIGHT ? 1 : elbowSide ? elbowSide : 1; sameSide = side == elbowSide ? sameSide + 1 : 0; elbowSide = side; idleOnTop = 0; const bool guard = h.guard;
    tie(P_ELBOW, F_ELBOW, side); h.guard = guard; work(b, ELBOW_COST); x.balance = maxf(0.05f, x.balance - BASE_ELBOW); tally[b].thrown++; return;
  }
  if (x.state == P_ELBOW) { const bool guard = h.guard; tie(P_MOUNT, 0); h.guard = guard; return; }
  if (pressed(b, KEY_SHOOT)) { const bool guard = h.guard; tie(resting ? P_MOUNT : P_REST, 0); h.guard = guard; }
}

void Versus::landElbow() {
  const int b = top, t = 1 - top; Fighter& h = f[t];
  // He covers up under a flurry, covers the side he has just been hit on, and holds on for dear life when he has little left: take your time and change hands.
  const float q = lerpf(FLURRY, 1, sat(float(sinceElbow - F_ELBOW) / float(ELBOW_AIM - F_ELBOW))) * (sameSide >= 2 ? 0.6f : sameSide == 1 ? 0.85f : 1.0f) * strength(b) * (h.guard ? COVERED : 1.0f), clings = lerpf(DEAR_LIFE, 1, smoothstepf(0, 0.45f, hp[t]));
  sinceElbow = 0; const float hurt = hp[t] <= EMPTY ? EMPTY : ELBOW_HURTS * q * clings * style[b]->ground * hurts(b) * rng.range(0.92f, 1.08f);
  tally[b].landed++; hurtHim(t, hurt); score(b, SCORE_LANDED); freeze = lerpf(FREEZE_ELBOW[0], FREEZE_ELBOW[1], sat(q));
  emit(E_ELBOW, b, sat((h.guard ? 0.1f : 0.4f) + 0.55f * q), f[b].dir, MV_NONE, anchor + yawDir(anchorYaw) * 0.62f + vec3{0, 0.22f, 0});
  if (hp[t] > 0) return;
  hp[t] = 0; h.guard = false;                                          // that is enough. He taps, or he can't any more
  if (q > 0.7f && rng.f() < 0.4f) { tie(P_KO_GROUND, F_KO_GROUND, f[b].dir); emit(E_KO, t, 0.8f, 0, MV_NONE, anchor + yawDir(anchorYaw) * 0.6f); finish(END_KO, b); } else tie(P_TAP, 0);
}

// He bridges and rolls. Lean the other way before it is too late.
void Versus::bucking(const Keys* k) {
  const int b = top, t = 1 - top; Fighter& x = f[b]; drift(-GETUP_DIST, GETUP_DIST, 0.4f);
  const float lean = dot(k[b].move, rightOf(anchorYaw)) * float(-x.dir);                                         // above 0: the right way
  if (lean > 0.35f && x.frame <= LEAN_WINDOW) leaned++; else if (lean < -0.35f && leaned > 0 && leaned < 3) leaned = 0;
  if (k[b].press & (KEY_LEFT | KEY_RIGHT)) x.balance = maxf(0, x.balance - BASE_CAUGHT);                         // swinging while he is tipping you over
  if (k[t].press & KEY_SHOOT) { x.balance = maxf(0, x.balance - BUCK_PRESS); emit(E_PEEL, t, 1 - x.balance); }
  man[b].asked.press = man[t].asked.press = 0;
  if (x.frame < F_BUCK) return;
  const int dir = x.dir; const bool saved = leaned >= 3; const float better = grip(style[t]->escape, style[b]->ground) * strength(t) * lerpf(1.25f, 1, strength(b));
  x.balance -= (saved ? SAVED_LOSES : MISSED_LOSES * (heavy ? HEAVY : 1)) * better;
  if (x.balance <= 0) { x.balance = 0; score(t, 0.02f); warm(t, 0.05f); tie(P_THROWN, F_THROWN, dir); emit(E_THROWN, t, 1, dir, MV_NONE, anchor); return; }
  tie(P_SAVE, F_SAVE, dir); emit(E_SAVE, b, saved ? 1.0f : 0.4f, dir, MV_NONE, anchor);
}

// "All right, break it up." Whatever they were doing, a moment later they are standing again.
void Versus::breakUp() {
  const State s = f[0].state; const vec3 at = anchor;
  if (s == P_CLINCH_IN || s == P_CLINCH || s == P_KNEE) tie(P_CLINCH_OUT, F_CLINCH_OUT); else if (s == P_STUFF || s == P_CHOKE) tie(P_CHOKE_OUT, F_CHOKE_OUT, 1); else tie(P_GETUP, F_GETUP, rng.i(2) ? 1 : -1);
  emit(E_BREAK_UP, top, 1, 0, MV_NONE, at);
}

}  // namespace fight
