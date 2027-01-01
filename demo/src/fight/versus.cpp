// Versus: the round, the buttons, and two pairs of feet. The same rules for both men, whoever they are.
// What happens when a blow arrives is in versus_blows.cpp, holding on to each other in versus_tied.cpp, the crowd and the scoring in versus_lot.cpp,
// the fourteen fighters in versus_styles.cpp, the computer in versus_brain.cpp, and every number in versus_tuning.h.
#include <type_traits>
#include "fight/versus_tuning.h"

namespace fight {

static_assert(std::is_trivially_copyable_v<Versus> && std::is_trivially_copyable_v<Brain>, "copying a fight is how a replay works");

static Keys tidy(const Keys& in) { Keys k = in; k.move = flat(in.move); const float l = length(k.move); if (!(l < 1e6f)) k.move = {}; else if (l > 1) k.move *= 1 / l; return k; }

// ---------------------------------------------------------------- the round
void Versus::begin(const Card& c) {
  *this = Versus();
  card = c; card.rounds = c.rounds < 1 ? 1 : c.rounds > 9 ? 9 : c.rounds; rng = Rng(c.seed);
  for (int i = 0; i < 2; i++) {
    if (card.style[i] < 0 || card.style[i] >= kNumStyles) card.style[i] = 0;
    style[i] = &kStyles[card.style[i]]; hp[i] = card.handicap[i] = clampf(c.handicap[i], 0.1f, 1);
  }
  toTheMarks();
}

void Versus::nextRound() {
  if (phase != PH_BREAK) return;
  round++;
  for (int i = 0; i < 2; i++) {
    hp[i] = maxf(hp[i], minf(card.handicap[i], hp[i] + BREAK_HEALTH * (2 - hp[i]))); f[i].stamina = minf(1, f[i].stamina + BREAK_WIND); man[i].leg = maxf(0, man[i].leg - BREAK_LEG);
  }
  toTheMarks();
}

// Both men on their marks, facing each other, with a clean slate for the round.
void Versus::toTheMarks() {
  phase = PH_FIGHT; clock = VERSUS_CLOCK; rung = bellDue = false; freeze = 0; timeScale = 1; choke = peel = up = 0; count = 0; holdFor = groundFor = 0;
  for (int i = 0; i < 2; i++) {
    const float leg = man[i].leg, total = man[i].total; const bool ready = man[i].ready;
    man[i] = Man(); man[i].leg = leg; man[i].total = total; man[i].ready = ready;
    enter(i, S_IDLE); f[i].vel = {}; f[i].balance = 1; f[i].guard = false; freed = -1; f[i].pos = {0, 0, i ? 1.6f : -1.6f}; f[i].yaw = i ? PI : 0;
    prompt[i] = PR_NONE; promptDir[i] = promptAge[i] = 0; combo[i] = -1; comboAt[i] = 0;
  }
}

void Versus::step(const Keys& one, const Keys& two) {
  numEv = 0; tick++; promptAge[0]++; promptAge[1]++;
  for (Fighter& x : f) x.frame++;
  if (phase != PH_FIGHT) { close(); return; }
  if (!rung) { rung = true; emit(E_BELL); }
  const Keys k[2] = {tidy(one), tidy(two)};
  for (int i = 0; i < 2; i++) remember(i, k[i]);
  first = rng.i(2);
  if (ending != END_NONE) theEnd(); else if (together(f[0].state)) tiedUp(k); else onTheFeet(k);
  breathe();
  prompts();
  lot();
  runClock();
  slowTime();
}

// It is decided, but a man still has to fall down, or climb off. phase turns to PH_OVER when that is done.
void Versus::finish(Ending e, int who) { ending = e; winner = who; endFor = 0; count = 0; }

void Versus::theEnd() {
  endFor++;
  if (together(f[0].state)) { place(); return; }
  for (int i = 0; i < 2; i++) {
    Fighter& x = f[i]; x.guard = false; x.vel = x.vel * 0.9f; x.pos += (x.vel + man[i].knock) * DT; man[i].knock *= 0.86f; if (const float r = length(x.pos); r > CIRCLE) x.pos *= CIRCLE / r;
    if (x.length && x.frame >= x.length && x.state != S_KO) enter(i, S_IDLE);
    if (i == winner && x.state == S_IDLE && endFor >= WINS_AFTER) enter(i, S_WIN);
  }
}

// After the bell: nothing more can happen, but frames keep counting so whoever is watching can let a pose run out.
void Versus::close() {
  for (Fighter& x : f) { x.vel = {}; if (x.length && x.frame > x.length - 1) x.frame = x.length - 1; }
  prompt[0] = prompt[1] = PR_NONE; timeScale = 1;
}

void Versus::runClock() {
  const State a = f[0].state, b = f[1].state;
  if (ending != END_NONE) {
    const bool done = together(a) ? f[0].length && f[0].frame >= f[0].length - 1 : endFor >= KO_DOWN;
    if (done) { phase = PH_OVER; prompt[0] = prompt[1] = PR_NONE; emit(E_OVER); }
    return;
  }
  if (!bellDue) {
    const float before = clock; clock = maxf(0, clock - VERSUS_RATE * DT);
    if (before > 10 && clock <= 10) emit(E_TEN_SECONDS);
    if (clock > 0) return;
    bellDue = true;
  }
  // Nobody rings a bell over a man who is lying there, flying through the air, or about to be hit with everything the other one has.
  const auto busy = [](const Fighter& x) { return x.state == S_DOWN || x.state == S_RISE || (x.state == S_ATTACK && x.move == MV_SIGNATURE); };
  if (busy(f[0]) || busy(f[1]) || a == P_SHOT || a == P_SLAM || a == P_SIGNATURE || a == P_TAP || a == P_THROWN || a == P_GETUP) return;
  if (round >= card.rounds && together(a) && a != P_CHOKE_OUT && a != P_CLINCH_OUT) { if (f[0].frame > 0 && (a != P_STUFF || holdFor > 0)) breakUp(); return; }      // the last bell: on your feet for the decision. A hold that has only just begun gets its first step
  if (round >= card.rounds && together(b)) return;
  emit(E_ROUND_END); prompt[0] = prompt[1] = PR_NONE; timeScale = 1; judgeRound();
  if (round < card.rounds) { phase = PH_BREAK; return; }
  decide(); f[0].guard = f[1].guard = false; if (winner >= 0) enter(winner, S_WIN);
  phase = PH_OVER; emit(E_OVER);
}

// Hit-stop and the slow moment at the end both work by asking the game to call step() less often.
void Versus::slowTime() {
  if (phase != PH_FIGHT) return;
  timeScale = 1;
  if (ending != END_NONE) timeScale = lerpf(0.4f, 1, smoothstepf(6, 60, float(endFor)));
  if (freeze > DT) timeScale = DT / freeze;                             // one step that takes this long
  freeze = 0;
}

// ---------------------------------------------------------------- small helpers
void Versus::emit(Ev type, int who, float power, int dir, Move move, vec3 pos) { if (numEv < 32) ev[numEv++] = {type, Who(who), move, dir, power, pos}; }

void Versus::enter(int who, State s, int length, int dir) {
  Fighter& x = f[who]; x.state = s; x.frame = 0; x.length = length; x.hitFrame = 0; x.dir = dir; x.move = MV_NONE; man[who].dive = man[who].reels = 0;
}

void Versus::spend(int who, float amount) { f[who].stamina = maxf(0, f[who].stamina - amount / style[who]->gas); man[who].effort = minf(1, man[who].effort + amount * 2.5f); }
void Versus::work(int who, float amount) { man[who].owes = minf(DEBT, man[who].owes + maxf(0, amount / style[who]->gas - f[who].stamina)); spend(who, amount); }      // his own blows cost him even when he has nothing left
void Versus::breatheIn(int who, float amount) { Man& m = man[who]; const float back = minf(m.owes, amount); m.owes -= back; f[who].stamina = minf(1, f[who].stamina + amount - back); }
void Versus::warm(int who, float amount) { heat[who] = minf(1, heat[who] + amount); if (heat[who] >= 1 && !man[who].ready) { man[who].ready = true; emit(E_HEAT, who); } }
void Versus::score(int who, float amount) { man[who].score += amount; }

float Versus::gap() const { return length(flat(f[1].pos - f[0].pos)); }
float Versus::bearing(int who) const { return -wrapPi(yawOf(f[1 - who].pos - f[who].pos) - f[who].yaw); }      // how far to his own right the other man is
float Versus::girth(int who) const { return clampf(BODY + (style[who]->weight / style[who]->height - 45.9f) * 0.0055f, BODY_LEAST, BODY_MOST); }
float Versus::thick(int who) const { return girth(who) - BODY; }

// Above 300 kilos more iron doesn't make much of a difference to whoever gets hit with it.
float Versus::heft(int who) const { const float w = style[who]->weight; return w < 300 ? w : 300 + (w - 300) * 0.1f; }
float Versus::shoves(int who) const { return clampf(powf(heft(who) / heft(1 - who), 0.28f), 0.70f, 1.40f); }

// How much a blow of his takes out of the other man's bar, compared with two ordinary men who are level.
float Versus::hurts(int who) const { const Style &a = *style[who], &v = *style[1 - who]; return TAKES * a.trim / (v.chin * v.trim) * edge(card.style[who], card.style[1 - who]) * (1 + DESPERATE * maxf(0, hp[1 - who] - hp[who])); }

// A tired man hits softer and moves slower, and so does a man with a sore leg.
float Versus::strength(int who) const { return lerpf(WEAK, 1, smoothstepf(0.02f, 0.40f, f[who].stamina)) * (1 - DEBT_WEAK / DEBT * man[who].owes) * (1 - LAME * smoothstepf(SORE, 1, man[who].leg)); }
float Versus::legs(int who) const { return style[who]->pace * lerpf(0.76f, 1, smoothstepf(0.02f, 0.35f, f[who].stamina)) * (1 - LIMP * smoothstepf(SORE, 1, man[who].leg)); }

// ---------------------------------------------------------------- buttons
void Versus::remember(int who, const Keys& k) {
  Man& m = man[who]; const State now = f[who].state; Keys in = k; if ((in.press & KEY_SIGNATURE) && (together(now) ? now < P_MOUNT || now > P_SAVE : heat[who] < 1)) in.press &= ~KEY_SIGNATURE;      // his big moment isn't here yet: that press doesn't cost him the one before it
  if (in.press) { m.asked = in; m.waited = 0; }
  else if (const State s = now; m.asked.press && ++m.waited > (s == S_ATTACK || (who == top && s >= P_MOUNT && s <= P_ELBOW) ? BUFFER_BLOW : BUFFER) && !((m.asked.press & SLIPS) && incoming(who))) m.asked.press = 0;      // a slip pressed under a coming blow is never forgotten: he goes the moment he can
}
bool Versus::pressed(int who, u32 keys) { if (!(man[who].asked.press & keys)) return false; man[who].asked.press = 0; return true; }

bool Versus::diving(int who) const {
  const Fighter& x = f[who]; if (x.state == S_ATTACK && x.move == MV_SIGNATURE) return style[who]->sig.grabs && man[who].blow == 0;
  return man[who].dive > 0 || (x.state == S_ATTACK && x.move == MV_NONE && x.frame <= x.hitFrame) || (x.state == P_SHOT && top == who);
}

// The frame of whatever he is doing from which this button can cut in.
int Versus::cutIn(int who, u32 keys) const {
  const Fighter& x = f[who]; const Man& m = man[who]; const bool away = keys & (SLIPS | KEY_SHOOT);
  switch (x.state) {
    case S_IDLE: case S_WIN: return 0;
    case S_ATTACK: {
      if (x.move == MV_SIGNATURE || x.move == MV_NONE) return NEVER;
      const Strike& s = STRIKE[x.move]; const int slow = x.length - x.hitFrame - s.missed, wait = m.landed || m.blocked ? s.next + (m.blocked ? BLOCKED_LATER : 0) : s.nextMissed;
      return x.hitFrame + wait + (slow > 0 ? slow / (away ? 3 : 2) : 0);
    }
    case S_SLIP: return keys & BLOWS ? SLIP_STRIKE : keys & KEY_SHOOT ? SLIP_STRIKE - 1 : x.length - 3;
    case S_HIT: return m.stun + (away ? 0 : 2);
    case S_GUARD_HIT: return x.length >= GUARD_BLOWN ? GUARD_BLOWN_FREE : GUARD_HIT_FREE;
    case S_SHOVED: return SHOVED_FREE + (away ? 0 : 6);
    case S_TAUNT: return TAUNT_FREE;
    default: return NEVER;
  }
}

void Versus::control(int who, const Keys& k) {
  Fighter& x = f[who]; Man& m = man[who]; const int o = 1 - who, n = x.frame;
  if (f[o].state == S_DOWN || f[o].state == S_RISE) {                                     // he is down. Give him room; and if you must, tell the lot about it
    x.guard = false; m.dive = 0; if (x.state == S_IDLE && pressed(who, EVERY_KEY)) { enter(who, S_TAUNT, TAUNT); warm(who, HEAT_TAUNT); }
    return;
  }
  const bool stillUnder = x.state == S_SLIP && incoming(who) && n + incoming(who) <= m.slipTo;
  if (stillUnder) { if (m.asked.press) m.waited = 0; x.guard = false; return; }           // keep the button for when the blow has gone by
  if ((m.asked.press & KEY_SIGNATURE) && heat[who] >= 1 && n >= cutIn(who, KEY_LEFT)) { m.asked.press = 0; signature(who); return; }
  if ((m.asked.press & KEY_SHOOT) && diving(o) && n >= cutIn(who, KEY_SHOOT) && x.state != S_SLIP) { m.asked.press = 0; m.sprawl = man[o].dive ? DIVE_MOST + 4 : SPRAWL_HOLDS; m.dive = 0; if (x.state != S_IDLE) enter(who, S_IDLE); }
  if ((m.asked.press & SLIPS) && n >= cutIn(who, KEY_SLIP)) { const u32 how = m.asked.press; m.asked.press = 0; slip(who, how); return; }
  if ((m.asked.press & KEY_SHOOT) && n >= cutIn(who, KEY_SHOOT)) { m.asked.press = 0; shoot(who); return; }
  if ((m.asked.press & BLOWS) && m.sprawl > 0) m.waited = 0; else if (m.asked.press & BLOWS) {                                                       // first his hips, then his hands
    const vec3 to = normalize(flat(f[o].pos - x.pos)); const bool at = dot(m.asked.move, to) > 0.55f, low = m.asked.low; const u32 b = m.asked.press & BLOWS;
    const Move mv = b & KEY_RIGHT ? (x.state == S_SLIP || m.sharp > SHARP - 14 ? (low ? MV_BODY_R : MV_UPPER) : low ? MV_BODY_R : at ? MV_OVERHAND : MV_RIGHT)
                  : b & KEY_LEFT ? (low ? MV_BODY_L : at ? MV_HOOK : MV_JAB) : low ? MV_BODY_KICK : at ? MV_HIGH_KICK : MV_LOW_KICK;
    if (n >= cutIn(who, b) + (x.state == S_ATTACK && x.move == mv ? SAME_AGAIN : 0)) { m.asked.press = 0; throwBlow(who, mv); return; }
  }
  if (m.dive > 0) {                                                                       // running in, until he is close enough to drop
    if (x.state != S_IDLE || ++m.dive > DIVE_LONGEST) m.dive = 0; else if (gap() <= SHOT_FROM + 0.45f) { shoot(who); return; }
  }
  const bool can = x.state == S_IDLE || x.state == S_GUARD_HIT || ((x.state == S_ATTACK || x.state == S_HIT || x.state == S_SHOVED || x.state == S_SLIP || x.state == S_TAUNT) && n >= cutIn(who, KEY_SLIP) + 1);
  x.guard = k.guard && can && m.dive == 0 && m.sprawl <= 0;
  if (x.guard && m.asked.press && x.state != S_IDLE) x.guard = x.state == S_GUARD_HIT; else if (x.guard && x.state != S_IDLE && x.state != S_GUARD_HIT) enter(who, S_IDLE);      // whatever he has asked for goes first
}

void Versus::throwBlow(int who, Move mv) {
  Fighter& x = f[who]; Man& m = man[who]; const Strike& s = STRIKE[mv]; const Style& st = *style[who];
  const bool flows = x.state == S_ATTACK && m.landed && x.frame <= x.hitFrame + s.next + 6; const float weary = (1 - smoothstepf(0, ARMS_GO, x.stamina) + DEBT_SLOW / DEBT * m.owes) * (s.heavy ? LOADED : 1), quick = 1 / st.speed;
  const Move last = x.state == S_ATTACK ? x.move : MV_NONE; const int hit = int(float(s.hit) * quick + 0.5f) + int(float(WEARY[0]) * weary) - (flows ? FLOW : 0);
  enter(who, S_ATTACK, hit + int(float(s.missed) * quick + 0.5f) + int(float(WEARY[1]) * weary)); x.move = mv; x.hitFrame = hit; x.guard = false;
  m.before = last; m.landed = m.blocked = false; m.handsUp = 0; m.ducks = 0; m.stepLeft = s.step + SHORT_ARMS * maxf(0, -st.reach);
  for (float& n : m.often) n *= SEEN_FADES;
  m.often[s.where == AT_BODY && !s.heavy ? MV_BODY_L : mv]++; work(who, s.cost); tally[who].thrown++; if (s.where == AT_LEG || mv == MV_BODY_KICK || mv == MV_HIGH_KICK) tally[who].kicks++;
}

void Versus::slip(int who, u32 how) {
  Fighter& x = f[who]; Man& m = man[who]; const Fighter& h = f[1 - who];
  const vec3 to = normalize(flat(h.pos - x.pos)), s = m.asked.move; const float ahead = dot(s, to), side = dot(s, rightOf(yawOf(to)));
  const int coming = incoming(who), from = !coming ? 0 : -STRIKE[h.move].side;                                 // which side the arm comes from: always the plain way to go
  int dir = from ? from : rng.i(2) ? 1 : -1;
  if (how & KEY_SLIP_LEFT) dir = -1; else if (how & KEY_SLIP_RIGHT) dir = 1;
  else if (fabsf(side) > 0.5f && fabsf(side) >= fabsf(ahead)) dir = side < 0 ? -1 : 1;
  else if (ahead < -0.6f) dir = 0;
  const bool tired = x.stamina < 0.15f; m.slipFrom = SLIP_FROM + (tired ? 1 : 0); m.slipTo = SLIP_TO;
  if (coming > m.slipTo && coming <= 22 && m.ducks < 3) m.slipTo = coming + 1;                                 // pressed on time for a slow one, he stays down until it has gone by
  enter(who, S_SLIP, SLIP + m.slipTo - SLIP_TO + (tired ? 8 : 0), dir); x.guard = false; m.handsUp = 0;
  if (!coming) m.ducks++;
  work(who, SLIP_COST * (1 + 0.5f * minf(4, float(m.ducks))));
}

// Cross does whatever the distance asks for: lock up chest to chest, drop for the legs, or run in first.
void Versus::shoot(int who) {
  Fighter& x = f[who]; Man& m = man[who]; const int o = 1 - who; const float d = gap();
  if (m.dive == 0 && m.apart <= 0 && d <= girth(0) + girth(1) + CLINCH_FROM && x.state != S_SLIP) { lockUp(who); return; }
  if (m.dive == 0 && x.state != S_IDLE) enter(who, S_IDLE);
  if (d > SHOT_FROM + 0.45f) { m.dive = 1; return; }
  const float quick = style[who]->shoot / style[o]->sprawl; const int drop = int(clampf(float(DIVE) / quick, float(DIVE_LEAST), float(DIVE_MOST)));
  enter(who, S_ATTACK, drop + SHOT_MISSED); x.hitFrame = drop; x.guard = false; m.landed = m.blocked = false; m.stepLeft = 0.9f; m.ducks = 0;
  emit(E_TELL, who, 0.4f, 0, MV_NONE, x.pos);
}

// He is under your arms now. In time with your hips, or not?
void Versus::arrive(int who) {
  Fighter &x = f[who], &h = f[1 - who]; const int o = 1 - who; const vec3 to = normalize(flat(h.pos - x.pos)); const float d = gap();
  const bool spent = x.stamina < SPENT; tally[who].shots++; work(who, SHOT_COST);
  if (spent && man[who].apart <= 0 && h.stamina < TIRED && d <= girth(0) + girth(1) + CLINCH_FROM + FALLS_IN && h.state != S_SLIP) { top = who; anchorYaw = yawOf(to); anchor = x.pos + to * (0.5f * (d - GRAB_DIST)); tie(P_CLINCH_IN, F_CLINCH_IN); holdFor = 0; peel = fought[0] = fought[1] = 0; for (Man& m : man) { m.shortWait = SHORT_WAIT / 2; m.shortLands = 0; } return; }      // no legs left to drive with, and the other man is no better off: they hang on to each other. A fresh one just steps out of the way
  if (d > SHOT_FROM + 0.12f || h.state == S_SLIP || spent) { man[who].open = OPEN[1]; emit(E_WHIFF, who, 0.5f, 0, MV_NONE, x.pos + vec3{0, 0.8f, 0}); return; }              // nobody there any more, or no legs left to drive with
  if (diving(o) && h.state == S_ATTACK && h.frame >= h.hitFrame - 4) { top = who; anchorYaw = yawOf(to); anchor = x.pos + to * (0.5f * (d - 0.95f)); emit(E_SHOT, who, 0.5f, 0, MV_NONE, x.pos); tie(P_CLINCH_IN, F_CLINCH_IN); holdFor = 0; peel = 0; return; }      // both had the same idea
  const bool ready = man[o].sprawl > 0, stuck = !ready && cutIn(o, KEY_SHOOT) > h.frame + SPRAWL_LATEST - SHOT_ENTRY;
  latest = stuck ? 0 : SPRAWL_LATEST - (h.guard ? GUARD_BLINDS : 0);
  top = who; anchorYaw = yawOf(to); anchor = h.pos - to * SHOT_DIST; peel = 0; emit(E_SHOT, who, 1, 0, MV_NONE, x.pos);
  tie(P_SHOT, F_SHOT, 0, SHOT_ENTRY); if (ready) { latest = SPRAWL_LATEST; man[o].sprawl = 2; }
}

void Versus::signature(int who) {
  Fighter& x = f[who]; Man& m = man[who]; const Signature& s = style[who]->sig;
  enter(who, S_ATTACK, s.grabs || s.sting == STING_SHOT ? s.hit[0] + GRAB_MISSED : s.length); x.move = MV_SIGNATURE; x.hitFrame = s.hit[0]; x.guard = false;
  m.blow = 0; m.landed = m.blocked = false; m.before = MV_NONE; m.handsUp = 0; m.stepLeft = s.travel; m.ready = false; heat[who] = 0; m.ducks = 0;
  spend(who, 0.05f); emit(E_SIGNATURE, who, 1, 0, MV_SIGNATURE, x.pos + vec3{0, 1.2f, 0});
}

// ---------------------------------------------------------------- one step on the feet
void Versus::onTheFeet(const Keys* k) {
  for (int i = 0; i < 2; i++) {
    Fighter& x = f[i]; Man& m = man[i];
    if (x.length && x.frame >= x.length) { if (x.state == S_DOWN) { enter(i, S_RISE, RISE, x.dir); emit(E_RISE, i, 0.3f); } else enter(i, S_IDLE); }
    if (m.reels && x.state == S_ATTACK && x.frame > x.hitFrame + 1) reel(i, m.reel, m.reels, m.reelSide);
    m.shy = x.state == S_ATTACK || x.state == S_DOWN || f[1 - i].state == S_DOWN ? 0 : m.shy + 1;
    if (m.shoved < NEVER) m.shoved++;
    if (m.sharp > 0) m.sharp--;
    if (m.open > 0) m.open--;
    if (m.apart > 0) m.apart--;
    if (m.sprawl > 0 && !man[1 - i].dive) m.sprawl--;                  // he can see him coming all the way
    if (m.sinceLanded < NEVER && ++m.sinceLanded > COMBO_GAP) { m.links = 0; combo[i] = -1; comboAt[i] = 0; }
    if (++m.sinceHit > CATCHES_HIS_BREATH) { m.sinceHit = NEVER; m.taken = 0; }
    m.handsUp = x.guard ? m.handsUp + 1 : 0; m.hiding = x.guard ? m.hiding + 1 : m.hiding > 3 ? m.hiding - 3 : 0;
  }
  for (int j = 0; j < 2 && !together(f[0].state); j++) { const int i = first ^ j; if (f[i].state == S_DOWN) lyingThere(i, k[i]); else control(i, k[i]); }
  if (together(f[0].state) || ending != END_NONE) return;
  for (int i = 0; i < 2; i++) {                                        // the arm starts to move nine frames before it lands
    const Fighter& x = f[i]; if (x.state != S_ATTACK || x.move == MV_NONE) continue;
    const int starts = x.hitFrame > 9 ? x.hitFrame - 9 : 0; if (x.frame == starts) emit(E_SWING, i, x.move == MV_SIGNATURE ? 1.0f : STRIKE[x.move].power, 0, x.move, x.pos + vec3{0, 1.4f, 0});
  }
  footwork(k);
  Blow b[2]; const bool hits[2] = {lands(0), lands(1)};
  for (int i = 0; i < 2; i++) if (hits[i]) b[i] = judge(i);            // both from the same picture, so two men can hit each other at once
  for (int j = 0; j < 2; j++) if (hits[first ^ j] && !together(f[0].state)) strike(b[first ^ j]);
  for (int j = 0; j < 2 && !together(f[0].state) && ending == END_NONE; j++) { const int i = first ^ j; const Fighter& x = f[i]; if (x.state == S_ATTACK && x.move == MV_NONE && x.frame == x.hitFrame) arrive(i); }
  if (together(f[0].state)) return;
  theFence(0); theFence(1);
}

// ---------------------------------------------------------------- footwork
void Versus::footwork(const Keys* k) {
  drive(0, k[0]); drive(1, k[1]);
  const float near = girth(0) + girth(1) + ELBOW_ROOM, d = gap(), share = heft(1) / (heft(0) + heft(1));
  if (d < near && f[0].state != S_DOWN && f[1].state != S_DOWN) {      // hands and forearms keep a man off before the bodies touch; the lighter one gives more of the ground
    const vec3 out = normalize(flat(f[0].pos - f[1].pos)) * ((near - d) * 8 * DT); f[0].pos += out * share; f[1].pos -= out * (1 - share);
  }
  for (int i = 0; i < 2; i++) { vec3 go = f[i].vel + man[i].knock; if (const float v = length(go); v > THROWN_MOST) go *= THROWN_MOST / v; f[i].pos += go * DT; man[i].knock *= 1 - damp(KNOCK_FADES, DT); }
  keepApart();
  turn(0); turn(1);
}

void Versus::drive(int who, const Keys& k) {
  Fighter& x = f[who]; Man& m = man[who]; const Fighter& h = f[1 - who]; const vec3 to = normalize(flat(h.pos - x.pos)), side = rightOf(yawOf(to));
  const float ahead = dot(k.move, to), across = dot(k.move, side), quick = legs(who);
  const vec3 steer = (to * (ahead * (ahead > 0 ? SPEED_IN : SPEED_BACK)) + side * (across * SPEED_SIDE)) * quick;
  float ease = SPEED_EASE; vec3 want;
  if (h.state == S_DOWN || h.state == S_RISE) {                        // back off and let him get up. If the crowd is behind you, go around
    const float d = gap(), r = length(x.pos); const vec3 out = normalize(to * -1.0f - x.pos * (r > 3.4f ? 0.45f * (r - 3.4f) : 0.0f));
    want = d < ROOM_TO_GET_UP ? out * (SPEED_BACK * lerpf(1, 0.3f, smoothstepf(ROOM_TO_GET_UP - 0.5f, ROOM_TO_GET_UP, d))) + side * (across * 0.8f) : steer - to * maxf(0, dot(steer, to));
    if (x.state != S_IDLE && x.state != S_TAUNT) want *= 0.3f;
    x.vel += (want - x.vel) * damp(7, DT); return;
  }
  switch (x.state) {
    case S_IDLE: want = m.dive > 0 ? to * (SPEED_DIVE * minf(1.1f, quick)) : steer * (x.guard ? GUARD_PACE : 1.0f) * (m.sprawl > 0 ? 0.3f : 1.0f); break;
    case S_GUARD_HIT: want = steer * 0.25f; ease = 9; break;
    case S_ATTACK:
      if (x.move == MV_SIGNATURE && style[who]->sig.vanish && x.frame <= x.hitFrame) { behindHim(who); return; }
      if (x.frame <= x.hitFrame || (x.move == MV_SIGNATURE && m.blow < style[who]->sig.hits)) { stepIn(who); return; }
      want = steer * 0.4f; ease = 10; break;
    case S_SLIP: if (x.frame <= 14) want = (x.dir ? side * (1.15f * float(x.dir)) : to * -1.8f) * quick; if (gap() < girth(0) + girth(1) + 0.40f) want -= to * 0.7f; break;
    case S_HIT: ease = 6; if (x.frame > m.stun) want = steer * 0.35f; break;
    case S_SHOVED: ease = 3.5f; break;
    default: ease = 6; break;
  }
  x.vel += (want - x.vel) * damp(ease, DT);
}

// A blow carries its man forward, up to a limit, so that it arrives at its proper distance. Short arms have to step in further, and everybody can start from about the same range.
void Versus::stepIn(int who) {
  Fighter& x = f[who]; Man& m = man[who]; vec3 to = normalize(flat(f[1 - who].pos - x.pos)); const bool leaps = x.move == MV_SIGNATURE && style[who]->sig.travel > LEAPS;
  float goal = SHOT_DIST - 0.05f; int hit = x.hitFrame, from = 0;
  if (x.move == MV_SIGNATURE) { const Signature& s = style[who]->sig; hit = s.hit[m.blow < s.hits ? m.blow : s.hits - 1]; from = int(float(s.hit[0]) * 0.35f); goal = (s.sting == STING_SHOT ? SHOT_DIST : s.reach - 0.22f) + thick(1 - who); }
  else if (x.move != MV_NONE) goal = STRIKE[x.move].at + style[who]->reach + thick(1 - who);
  goal = maxf(goal, girth(0) + girth(1) + 0.06f);
  if (leaps && x.frame >= from) { if (x.frame == from) m.leap = to; to = m.leap; }
  const int left = hit - x.frame + 1; float go = x.frame < from || left < 1 ? 0 : clampf((gap() - goal) / float(left), -0.02f, STEP_MOST);
  if (go > m.stepLeft) go = m.stepLeft;
  m.stepLeft -= maxf(0, go);
  x.vel += (to * (go / DT) - x.vel) * 0.6f;
}

// Gone. While nobody can see him he walks half a circle, and comes out behind.
void Versus::behindHim(int who) {
  Fighter& x = f[who]; const Fighter& h = f[1 - who]; const Signature& s = style[who]->sig; const int left = s.hit[0] - x.frame;
  if (x.frame < VANISHES || left < 1) { x.vel *= left < 1 ? 0 : 0.8f; return; }
  const vec3 from = flat(x.pos - h.pos); const float d = length(from), at = maxf(s.reach - 0.25f, girth(0) + girth(1) + 0.06f), turnBy = wrapPi(yawOf(yawDir(h.yaw + PI)) - yawOf(from));
  const float a = yawOf(from) + clampf(turnBy / float(left), -0.11f, 0.11f), r = d + clampf((at - d) / float(left), -0.05f, 0.05f);
  x.vel = (h.pos + yawDir(a) * r - x.pos) * (1 / DT); if (const float v = length(x.vel); v > 11) x.vel *= 11 / v;
}

// Fighters turn to face each other by themselves; heavy ones take longer, and nobody can steer a fist that is already on its way.
void Versus::turn(int who) {
  Fighter& x = f[who]; const Fighter& h = f[1 - who]; if (x.state == S_DOWN || x.state == S_RISE || x.state == S_KO) return;
  float fastest = lerpf(TURN, TURN_HEAVY, smoothstepf(70, 250, style[who]->weight)); const bool lost = h.state == S_ATTACK && h.move == MV_SIGNATURE && style[1 - who]->sig.vanish && h.frame >= VANISHES && h.frame <= h.hitFrame + 8;
  if (lost || (x.state == S_ATTACK && x.move == MV_SIGNATURE && style[who]->sig.travel > LEAPS && x.frame > x.hitFrame / 3)) return;
  if (x.state == S_HIT) fastest *= 0.3f; else if (x.state == S_ATTACK) fastest *= x.move == MV_SIGNATURE && style[who]->sig.vanish && x.frame > VANISHES && x.frame <= x.hitFrame ? 3.0f : x.frame > x.hitFrame - 6 && x.frame <= x.hitFrame ? 0.25f : 0.6f;
  x.yaw = wrapPi(x.yaw + clampf(wrapPi(yawOf(h.pos - x.pos) - x.yaw) * 14, -fastest, fastest) * DT);
}

// Two men can't stand in the same place. The lighter one gives most of the ground.
void Versus::keepApart() {
  const auto inside = [](vec3& p) { const float r = length(p); if (r > CIRCLE) p *= CIRCLE / r; };
  inside(f[0].pos); inside(f[1].pos);
  squeezed = maxf(0, squeezed - 0.015f); const float closest = girth(0) + girth(1) - squeezed, share = heft(1) / (heft(0) + heft(1));
  float d = gap(); if (d >= closest) return;
  const vec3 out = d > 1e-4f ? flat(f[0].pos - f[1].pos) * (1 / d) : yawDir(f[1].yaw);
  f[0].pos += out * ((closest - d) * share); f[1].pos -= out * ((closest - d) * (1 - share)); inside(f[0].pos); inside(f[1].pos);
  d = gap(); if (d < closest) { const int in = length(f[0].pos) < length(f[1].pos) ? 0 : 1; const vec3 a = normalize(flat(f[in].pos - f[1 - in].pos)); f[in].pos = f[1 - in].pos + a * closest; }
  for (int i = 0; i < 2; i++) { const vec3 o = i ? -out : out; const float into = dot(f[i].vel, o); if (into < 0) f[i].vel -= o * into; }
}

// The crowd is the fence: hands shove whoever backs into it, and they reach for whoever only runs.
void Versus::theFence(int who) {
  Fighter& x = f[who]; const float r = length(x.pos), hands = r > 0.1f && dot(x.vel, x.pos) > -0.3f * r ? HANDS * smoothstepf(float(SHY), float(SHY + 90), float(man[who].shy)) : 0; if (r < CIRCLE - 0.03f - hands) return;
  if (r > CIRCLE) x.pos *= CIRCLE / r;
  const State o = f[1 - who].state; const vec3 out = x.pos * (1 / r);
  if ((x.state != S_IDLE && x.state != S_GUARD_HIT) || o == S_DOWN || o == S_RISE || ((x.guard || man[who].shoved < SHOVED_ONCE) && man[who].shy <= SHY)) { x.vel -= out * maxf(0, dot(x.vel, out)); return; }      // they hold up a man who covers, and they don't play ball with anybody
  man[who].shoved = 0; man[who].shy = man[who].shy > SHY ? SHY / 2 : 0; enter(who, S_SHOVED, SHOVED); x.vel = out * -2.7f; x.guard = false; x.balance = maxf(0, x.balance - 0.35f); spend(who, 0.05f);
  emit(E_SHOVE, who, 0.8f, 0, MV_NONE, x.pos + vec3{0, 1.2f, 0});
}

// ---------------------------------------------------------------- breath
void Versus::breathe() {
  for (int i = 0; i < 2; i++) {
    Fighter& x = f[i]; Man& m = man[i]; const float gas = style[i]->gas;
    if (x.state == S_IDLE && x.frame > 45) m.ducks = 0;
    if (x.state == S_IDLE || x.state == S_TAUNT) breatheIn(i, DT * gas * (x.guard ? BREATHE_GUARDED[m.hiding > GUARD_TIRES] : lerpf(BREATHE_STILL, BREATHE_MOVING, sat(length(x.vel) / 1.2f))));
    if (x.guard && m.hiding > GUARD_TIRES) spend(i, GUARD_COST * DT);
    x.balance = minf(1, x.balance + (together(x.state) ? 0 : BALANCE_BACK) * DT); m.leg = maxf(0, m.leg - LEG_BACK * DT); m.effort *= 1 - 0.35f * DT;
    x.head = 1 - hp[i]; x.body = maxf(0, x.body - 0.01f * DT);
    const float want = sat(1.05f - x.stamina + m.effort); x.breath += (want - x.breath) * damp(want > x.breath ? 1.2f : 0.35f, DT);
  }
}

// ---------------------------------------------------------------- what each player ought to do right now
void Versus::prompts() {
  for (int i = 0; i < 2; i++) {
    const Fighter &x = f[i], &h = f[1 - i]; const bool mine = top == i; Prompt p = PR_NONE; int dir = 0;
    if (ending == END_NONE) switch (x.state) {
      case P_SHOT: if (!mine && x.frame <= latest) p = PR_SPRAWL; break;
      case P_STUFF: if (mine && x.frame > 14) p = PR_PEEL; break;
      case P_CHOKE: if (mine) p = PR_PEEL; break;
      case P_CLINCH: p = PR_BREAK; break;
      case P_SLAM: if (!mine && x.frame <= latest) p = PR_SPRAWL; break;
      case P_BUCK: if (mine) { p = PR_LEAN; dir = -x.dir; } break;
      case P_MOUNT: case P_REST: case P_ELBOW: if (mine) { if (idleOnTop > 75) p = PR_ELBOW; } else if (buckWait <= 0) p = PR_BUCK; break;
      case S_DOWN: if (!x.length) p = PR_GET_UP; break;
      default: if (!together(x.state) && diving(1 - i) && h.state == S_ATTACK && h.frame <= h.hitFrame && man[i].sprawl <= 0) p = PR_SPRAWL; break;
    }
    if (p != prompt[i] || dir != promptDir[i]) { prompt[i] = p; promptDir[i] = dir; promptAge[i] = 0; }
  }
}

}  // namespace fight
