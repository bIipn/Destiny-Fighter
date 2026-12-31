// Everything the two men do while holding on to each other: the shot, the choke, the clinch, the mount and the tap.
// Both are always in the same P_ state and stand relative to one shared anchor. Lengths and distances are the ones in fight.h, because the clips are built to them.
#include "fight/tuning.h"

namespace fight {

// ---------------------------------------------------------------- holding on and letting go
void Fight::tie(State s, int frames, int dir) {
  const bool fresh = !together(f[BOONE].state); vec3 were[2] = {f[BOONE].pos, f[TRUCK].pos};
  for (int i = 0; i < 2; i++) { enter(Who(i), s, frames, dir); f[i].vel = {}; f[i].guard = false; }
  lunge = guardFor = 0; stillFor = 0; lull = 0; sure = tellIsOut = false;
  if (!fresh) return;
  if (const float r = length(anchor); r > ROOM) anchor *= ROOM / r;
  anchorVel = {}; carry[BOONE] = carry[TRUCK] = {}; knock[0] = knock[1] = {};
  place();
  for (int i = 0; i < 2; i++) { carry[i] = were[i] - f[i].pos; f[i].pos = were[i]; }
}

void Fight::untie() {
  place();
  for (int i = 0; i < 2; i++) { enter(Who(i), S_IDLE); f[i].vel = {}; f[i].balance = maxf(f[i].balance, 0.6f); }
  held = 0; open = plant = shrug = 0; due = maxf(due, DUE_AFTER); sure = tellIsOut = false; plan = T_STALK; planFor = 0;
  f[BOONE].yaw = anchorYaw; f[TRUCK].yaw = wrapPi(anchorYaw + PI);
}

// Where each man is along the anchor's +Z when a state begins and when it ends.
struct Spots { float b0, t0, b1, t1; };
static Spots spotsOf(State s) {
  switch (s) {
    case P_SHOT: return {0, SHOT_DIST, SHOT_DRIVE, SHOT_DRIVE};
    case P_STUFF: return {0, SHOT_DIST, 0, CHOKE_DIST};
    case P_CHOKE: case P_CHOKE_FINISH: return {0, CHOKE_DIST, 0, CHOKE_DIST};
    case P_CHOKE_OUT: return {0, CHOKE_DIST, -0.35f, 1.25f};
    case P_CLINCH_IN: return {0, 0.95f, 0, CLINCH_DIST};
    case P_CLINCH: return {0, CLINCH_DIST, 0, CLINCH_DIST};
    case P_CLINCH_OUT: return {0, CLINCH_DIST, -0.55f, 0.85f};
    case P_THROWN: return {0, 0, -0.55f, 0.55f};
    case P_GETUP: return {-0.55f, 0.55f, -GETUP_DIST, GETUP_DIST};
    default: return {};
  }
}

// Keep pos and yaw meaningful for the camera and the sound while the clips do the drawing.
void Fight::place() {
  const State s = f[BOONE].state; if (!together(s)) return;
  const Spots p = spotsOf(s); const float n = float(f[BOONE].frame), k = f[BOONE].length ? sat(n / float(f[BOONE].length)) : 1;
  const float t = s == P_SHOT ? smoothstepf(float(F_SHOT_CONTACT), float(F_SHOT_LAND + 12), n) : smooth01(k);
  const vec3 fwd = yawDir(anchorYaw);
  for (vec3& c : carry) c *= 0.84f;
  f[BOONE].pos = anchor + fwd * lerpf(p.b0, p.b1, t) + carry[BOONE]; f[TRUCK].pos = anchor + fwd * lerpf(p.t0, p.t1, t) + carry[TRUCK];
  for (Fighter& x : f) if (const float r = length(x.pos); r > CIRCLE) x.pos *= CIRCLE / r;
  f[BOONE].yaw = anchorYaw; f[TRUCK].yaw = wrapPi(anchorYaw + PI);
}

// The pile never ends up in the crowd: the anchor eases toward the middle until everything from `from` to `to` along it fits in the circle.
void Fight::drift(float from, float to, float fastest) {
  vec3 need; const vec3 ends[2] = {anchor + yawDir(anchorYaw) * from, anchor + yawDir(anchorYaw) * to};
  for (int i = 0; i < 4; i++) { const vec3 p = ends[i & 1] + need; const float r = length(p); if (r > ROOM) need += p * (ROOM / r - 1); }
  vec3 want = need * 3.2f; const float v = length(want); if (v > fastest) want *= fastest / v;
  anchorVel += (want - anchorVel) * damp(9, DT); anchor += anchorVel * DT;
}

// Through his hips, around the corner, and there he is, sitting on 280 pounds.
void Fight::climbOn() {
  anchor += yawDir(anchorYaw) * SHOT_DRIVE; tie(P_MOUNT, 0);
  base = (climbed ? 1.0f : 0.8f) * lerpf(0.6f, 1, (strength(BOONE) - 0.6f) / 0.4f);          // a better seat if he climbed on the way down, a worse one if his legs are gone
  bucks = failedBucks = elbowSide = sameSide = idleOnTop = 0; sinceElbow = sinceSave = NEVER; held = 0;
  buckWait = lesson != L_OFF ? 66 : nextBuck() + 30; emit(E_MOUNT, BOONE, 1, 0, MV_NONE, anchor);
}

// Too early, and now the big man is lying on his shoulders with an arm around his neck. It never lasts: one way or the other it breaks within three seconds.
void Fight::takeTheNeck() { chokes++; choke = 0.3f; tie(P_CHOKE, 0); emit(E_CHOKE, TRUCK, 0.8f); }

// Every press of X is one pull at his hands, and so is every swing of the stick from side to side. Any other button is half of one.
void Fight::tug(const Input& in, float worth) {
  float pull = in.press & PRESS_SHOOT ? 1.0f : in.press ? 0.6f : 0;
  const float x = dot(in.move, rightOf(anchorYaw)); const int side = x > 0.5f ? 1 : x < -0.5f ? -1 : 0;
  if (side && side != stickSide) { if (stickSide) pull += 0.8f; stickSide = side; }
  if (pull <= 0) return;
  peel = minf(1, peel + pull * worth * lerpf(0.8f, 1, strength(BOONE))); emit(E_PEEL, BOONE, peel);
}

void Fight::tiedUp(const Input& in) {
  Fighter &b = f[BOONE], &t = f[TRUCK]; const State s = b.state; const int n = b.frame; const bool ends = b.length && n >= b.length;
  switch (s) {
    case P_SHOT:
      drift(SHOT_DRIVE - GETUP_DIST, SHOT_DRIVE + GETUP_DIST, 1.8f);
      if (n == F_SHOT_LAND) {
        stats.takedowns++; spend(TRUCK, DOWN_COST); t.body = minf(1, t.body + 0.12f); t.head = minf(0.98f, t.head + 0.03f); scored[BOONE] += 0.12f; freeze = FREEZE_LAND; climbed = false;
        emit(E_LAND, TRUCK, 1, 0, MV_NONE, anchor + yawDir(anchorYaw) * SHOT_DRIVE);
      }
      if (n >= F_SHOT_LAND - 20 && (in.press & PRESS_SHOOT || dot(in.move, yawDir(anchorYaw)) > 0.5f)) climbed = true;       // stick toward his head, or X
      if (ends) climbOn();
      break;
    case P_STUFF:
      drift(-0.35f, 1.25f, 0.5f);
      if (n == 14) emit(E_STUFFED, TRUCK, 0.8f, 0, MV_NONE, anchor + vec3{0, 1.0f, 0});
      if (n == 0) peel = 0, stickSide = 0; else tug(in, PEEL_PRESS);                       // a quick man is already fighting the hands
      peel = minf(peel, 0.4f);
      if (ends) takeTheNeck();
      break;
    case P_CHOKE: inTheChoke(in); break;
    case P_CHOKE_OUT: drift(-0.35f, 1.25f, 0.5f); choke = maxf(0, choke - DT * 1.5f); if (ends) { const bool shoved = b.dir < 0; untie(); wait = shoved ? 30 : 60; choke = peel = 0; } break;      // thrown off, and he is coming; out by himself, and he has a moment
    case P_CHOKE_FINISH: case P_KO_GROUND: case P_RELEASE: break;                        // over; runClock() ends the fight when the clip has run
    case P_CLINCH_IN: drift(-0.55f, 0.85f, 0.5f); if (n == 0) peel = 0, stickSide = 0; if (ends) { tie(P_CLINCH, 0); emit(E_CLINCH, TRUCK, 0.6f); } break;
    case P_CLINCH: inTheClinch(in); break;
    case P_CLINCH_OUT: drift(-0.55f, 0.85f, 0.5f); if (ends) { untie(); wait = 45; peel = 0; } break;
    case P_MOUNT: case P_REST: case P_ELBOW: onTop(in); break;
    case P_BUCK: bucking(in); break;
    case P_SAVE: drift(-GETUP_DIST, GETUP_DIST, 0.4f); if (ends) { tie(P_MOUNT, 0); sinceSave = 0; buckWait = nextBuck(); } break;
    case P_THROWN: drift(-GETUP_DIST, GETUP_DIST, 0.6f); if (ends) { tie(P_GETUP, F_GETUP, b.dir); emit(E_GETUP, BOONE); } break;
    case P_GETUP: drift(-GETUP_DIST, GETUP_DIST, 0.6f); if (ends) { untie(); wait = 100; } break;
    case P_TAP: tapping(in); break;
    case P_LATE: if (n == F_LATE_HIT) emit(E_LATE, BOONE, 1, b.dir, MV_NONE, anchor + yawDir(anchorYaw) * 0.6f + vec3{0, 0.2f, 0}); break;
    default: break;
  }
  if (together(f[BOONE].state)) place();
}

// ---------------------------------------------------------------- the neck and the clinch
// He has the neck. Peel his hands off before he has had enough of it: get out by yourself and he is the one off balance, wait for him and he throws you off like a jacket.
void Fight::inTheChoke(const Input& in) {
  Fighter &b = f[BOONE], &t = f[TRUCK]; const int n = b.frame; drift(-0.35f, 1.25f, 0.5f);
  tug(in, PEEL_PRESS); if (peel < 1) peel = maxf(0, peel - PEEL_SLIPS[round - 1] * DT);
  choke = lerpf(0.3f, 1, sat(float(n) / float(CHOKE_MOST))) * (1 - 0.65f * peel);
  spend(BOONE, SQUEEZED_COST * DT); spend(TRUCK, SQUEEZING_COST * DT); scored[TRUCK] += 0.02f * DT;
  if (n % 40 == 18) emit(E_SQUEEZE, TRUCK, sat(0.4f + choke * 0.6f));
  if (peel >= 1 && n >= CHOKE_LEAST) { t.balance = maxf(0, t.balance - 0.25f); tie(P_CHOKE_OUT, F_CHOKE_OUT, 1); emit(E_CHOKE_OUT, BOONE, 1); }
  else if (n >= CHOKE_MOST) {
    const float again = 1 + 0.5f * float(chokes - 1), hurt = THROWN_OFF_HURTS[round - 1] * again;                // every early shot teaches him: next time he means it more
    spend(BOONE, THROWN_OFF * again); b.head = minf(0.97f, b.head + hurt); blame[MISS_EARLY_SHOT] += hurt; scored[TRUCK] += hurt; freeze = FREEZE_JAB;
    tie(P_CHOKE_OUT, F_CHOKE_OUT, -1); emit(E_CHOKE_OUT, TRUCK, 1);
  }
}

// Chest to chest he just leans, and leaning is work for whoever is underneath. Move off him and fight the hands.
void Fight::inTheClinch(const Input& in) {
  const int n = f[BOONE].frame; drift(-0.55f, 0.85f, 0.5f);
  const float back = -dot(in.move, yawDir(anchorYaw)), across = fabsf(dot(in.move, rightOf(anchorYaw)));
  tug(in, CLINCH_PRESS); peel = minf(1, peel + DT * (CLINCH_FADE + CLINCH_AWAY * maxf(sat(back), 0.7f * sat(across))) * strength(BOONE));
  spend(BOONE, 0.050f * DT); f[TRUCK].stamina = minf(0.7f, maxf(f[TRUCK].stamina, f[TRUCK].stamina + 0.012f * DT)); scored[TRUCK] += 0.012f * DT;
  if (n < CLINCH_LEAST) return;
  if (peel >= 1 || n >= CLINCH_MOST) { if (peel < 1) spend(BOONE, 0.08f); tie(P_CLINCH_OUT, F_CLINCH_OUT); emit(E_CLINCH_OUT, peel < 1 ? TRUCK : BOONE, 0.6f); }
}

// ---------------------------------------------------------------- on top
// How much of this he takes before he slaps the ground.
float Fight::quits() const { return QUITS - QUITS_HURT * smoothstepf(0.35f, 0.95f, f[TRUCK].head) - QUITS_SPENT * (1 - fresh()); }

void Fight::onTop(const Input& in) {
  Fighter &b = f[BOONE], &t = f[TRUCK]; const int n = b.frame; drift(-GETUP_DIST, GETUP_DIST, 0.4f);
  if (sinceSave < NEVER) sinceSave++;
  if (sinceElbow < NEVER) sinceElbow++;
  buckWait--; if (b.state != P_ELBOW) idleOnTop++;
  scored[BOONE] += 0.010f * DT;
  if (b.state == P_ELBOW) {
    if (n == F_ELBOW_HIT) landElbow();
    if (n < F_ELBOW) return;
    if (pain >= quits()) {
      if (t.head > 0.85f && rng.f() < 0.6f) { tie(P_KO_GROUND, F_KO_GROUND, b.dir); emit(E_KO, TRUCK, 0.8f, 0, MV_NONE, anchor + yawDir(anchorYaw) * 0.6f); finish(R_WIN_KO); return; }
      tie(P_TAP, 0); held = 0; prompt = PR_NONE; return;
    }
  }
  const bool resting = b.state == P_REST;
  base = minf(1, base + DT * (resting ? BASE_RESTING : BASE_SITTING)); b.stamina = minf(1, b.stamina + DT * (resting ? BREATHE_RESTING : BREATHE_ON_TOP));
  t.stamina = maxf(0, t.stamina - DT * (resting ? UNDER_REST_COST : UNDER_COST) * (advice == C_STAY_ON_TOP ? 1.7f : 1)); pain = maxf(0, pain - DT * 0.012f);
  if (buckWait <= 0) {
    const int dir = rng.i(2) ? 1 : -1; bucks++; leaned = 0; heavy = resting;
    spend(TRUCK, BUCK_COST); tie(P_BUCK, F_BUCK, dir); emit(E_BUCK, TRUCK, lerpf(0.6f, 1, strength(TRUCK)), dir, MV_NONE, anchor); return;
  }
  if (resting && n < REST_FOR) { if (held) heldFor = 0; return; }      // whatever he asks for: when he has lain there for a moment
  if (pressed(PRESS_JAB)) { elbow(-1); return; }
  if (pressed(PRESS_RIGHT)) { elbow(1); return; }
  if (b.state == P_ELBOW) { tie(P_MOUNT, 0); return; }
  if (pressed(PRESS_SHOOT)) { tie(resting ? P_MOUNT : P_REST, 0); idleOnTop = 0; }
}

void Fight::elbow(int side) {
  sameSide = side == elbowSide ? sameSide + 1 : 0; elbowSide = side; idleOnTop = 0;
  tie(P_ELBOW, F_ELBOW, side); spend(BOONE, ELBOW_COST); base = maxf(0.05f, base - BASE_ELBOW);
}

void Fight::landElbow() {
  // He covers up under a flurry, and covers the side he has just been hit on: take your time and change hands. The first one after a save finds him wide open.
  float q = lerpf(FLURRY, 1, sat(float(sinceElbow - F_ELBOW) / float(ELBOW_AIM - F_ELBOW))) * (sameSide >= 2 ? 0.55f : sameSide == 1 ? 0.8f : 1.0f) * lerpf(0.5f, 1, strength(BOONE));
  if (sinceSave < 80 && sinceElbow > sinceSave) q *= AFTER_SAVE;
  sinceElbow = 0;
  Fighter& t = f[TRUCK]; stats.elbows++;
  pain += ELBOW_PAIN * q; t.head = minf(0.98f, t.head + ELBOW_HEAD * q); scored[BOONE] += ELBOW_HEAD * q; spend(TRUCK, ELBOWED_COST); freeze = lerpf(FREEZE_ELBOW[0], FREEZE_ELBOW[1], sat(q));
  emit(E_ELBOW, BOONE, sat(0.4f + 0.55f * q), f[BOONE].dir, MV_NONE, anchor + yawDir(anchorYaw) * 0.62f + vec3{0, 0.22f, 0});
}

// He bridges and rolls. Lean the other way before it is too late.
void Fight::bucking(const Input& in) {
  Fighter& b = f[BOONE]; drift(-GETUP_DIST, GETUP_DIST, 0.4f);
  const bool gentle = lesson == L_GROUND && bucks == 1; const float x = dot(in.move, rightOf(anchorYaw)) * float(-b.dir);        // above 0: the right way
  if (x > 0.35f && b.frame <= (gentle ? F_BUCK : leanWindow())) leaned++; else if (x < -0.35f && leaned > 0 && leaned < 3) leaned = 0;
  if (in.press & (PRESS_JAB | PRESS_RIGHT)) base = maxf(0, base - BASE_CAUGHT);                 // swinging while he is tipping you over
  held = 0;
  if (b.frame < F_BUCK) return;
  const int dir = b.dir; const bool saved = leaned >= 3;
  if (saved) { failedBucks = 0; base = maxf(0.05f, base - lerpf(SAVED_SPENT, SAVED_FRESH, fresh())); }
  else { base -= gentle ? 0.25f : lerpf(LOST_SPENT, LOST_FRESH, fresh()) * (heavy ? HEAVY : 1); if (!gentle) failedBucks++; }
  if (failedBucks >= 2 || base <= 0) {
    base = 0; stats.thrownOff++; blame[MISS_MOUNT] += 0.20f; pain *= PAIN_KEPT; tie(P_THROWN, F_THROWN, dir); emit(E_THROWN, TRUCK, 1, dir, MV_NONE, anchor); return;
  }
  tie(P_SAVE, F_SAVE, dir); emit(E_SAVE, BOONE, saved ? 1.0f : 0.4f, dir, MV_NONE, anchor);
}

// ---------------------------------------------------------------- the tap
// He has quit. For a third of a second nothing you press counts; after that an elbow is a choice, and everybody sees it.
void Fight::tapping(const Input& in) {
  const int n = f[BOONE].frame;
  for (int s : SLAPS) if (n % F_TAP_LOOP == s) emit(E_TAP, TRUCK, 0.8f, 0, MV_NONE, anchor + rightOf(anchorYaw) * -0.7f);
  held = 0; if (n <= TAP_GRACE) return;
  if (in.press & (PRESS_JAB | PRESS_RIGHT)) { late = true; tie(P_LATE, F_LATE, in.press & PRESS_JAB ? -1 : 1); finish(R_WIN_TAP); return; }
  if (in.press || n >= TAP_GRACE + TAP_WAIT) { tie(P_RELEASE, F_RELEASE); emit(E_LET_GO, BOONE, 1); finish(R_WIN_TAP); }
}

}  // namespace fight
