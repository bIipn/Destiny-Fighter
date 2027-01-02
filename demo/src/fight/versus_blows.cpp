// Versus: what happens when a fist, a shin or something stranger gets there. Slipped, blocked or landed; how much it hurts; and going down.
#include "fight/versus_tuning.h"

namespace fight {

static float tall(const Style& s, Where w) { return s.height * (w == AT_HEAD ? 0.885f : w == AT_BODY ? 0.63f : 0.27f); }
static bool withLegs(Move m) { return m == MV_LOW_KICK || m == MV_BODY_KICK || m == MV_HIGH_KICK || m == MV_KNEE; }

// One blow of a signature move, written down like any other. Together they do what the table in versus_styles.cpp says.
static Strike partOf(const Signature& s, int blow) {
  constexpr float SHARE[3][3] = {{1, 0, 0}, {0.42f, 0.58f, 0}, {0.26f, 0.30f, 0.44f}};
  const bool last = blow >= s.hits - 1, body = s.grabs || (s.sting == STING_BODY && blow == 0); Strike k = STRIKE[MV_OVERHAND];
  k.hit = s.hit[blow]; k.landed = k.missed = s.length - s.hit[0]; k.reach = k.at = s.reach; k.damage = s.damage * SHARE[s.hits - 1][blow]; k.power = last ? 1.0f : 0.8f; k.cost = 0; k.shake = last ? 0.5f : 0.15f;
  k.stun = last ? 34 : 30; k.hurt = body ? HURT_BODY : HURT_HEAVY; k.side = 0; k.where = body ? AT_BODY : s.sting == STING_LEGS ? AT_LEG : AT_HEAD; k.wind = body ? 0.38f : 0; k.leg = s.sting == STING_LEGS ? 0.35f : 0; k.heavy = true;
  return k;
}

int Versus::incoming(int who) const {
  const Fighter& h = f[1 - who]; if (h.state != S_ATTACK || h.move == MV_NONE) return 0;
  if (h.move == MV_SIGNATURE) { const Signature& s = style[1 - who]->sig; const int n = man[1 - who].blow; return n < s.hits && h.frame < s.hit[n] ? s.hit[n] - h.frame : 0; }
  return h.frame < h.hitFrame ? h.hitFrame - h.frame : 0;
}

bool Versus::lands(int who) const {
  const Fighter& x = f[who]; if (x.state != S_ATTACK || x.move == MV_NONE) return false;
  if (x.move != MV_SIGNATURE) return x.frame == x.hitFrame;
  const Signature& s = style[who]->sig; const int n = man[who].blow; return n < s.hits && x.frame == s.hit[n];
}

// ---------------------------------------------------------------- does it get there?
Versus::Blow Versus::judge(int who) const {
  const Fighter &x = f[who], &h = f[1 - who]; const Man &m = man[who], &hm = man[1 - who]; const Style &a = *style[who], &v = *style[1 - who];
  const bool own = x.move == MV_SIGNATURE; const Strike s = own ? partOf(a.sig, m.blow) : STRIKE[x.move];
  Blow b; b.who = who; b.move = x.move; b.power = s.power;
  const float reach = s.reach + (own ? 0 : a.reach) + thick(1 - who), d = gap(), off = fabsf(bearing(who)); const bool wide = own ? a.sig.wide : s.where != AT_HEAD || x.move == MV_HOOK || x.move == MV_UPPER;
  const bool hidden = h.state == S_ATTACK && h.move == MV_SIGNATURE && v.sig.vanish && h.frame >= VANISHES && h.frame < h.hitFrame;
  if (d > reach || off > (own && a.sig.travel > LEAPS ? 0.38f : wide ? 0.95f : 0.6f) || h.state == S_DOWN || h.state == S_RISE || h.state == S_KO || hidden) return b;
  const bool low = h.state == S_ATTACK && h.move == MV_NONE && h.frame >= 5;                                  // he has dropped his hips to go for the legs
  if (low && s.where == AT_HEAD && x.move != MV_UPPER && !own) { b.fate = OVER_HIM; return b; }
  const bool ducking = h.state == S_ATTACK && h.move == MV_SIGNATURE && v.sig.under && h.frame >= SLIP_FROM && h.frame < h.hitFrame - 2;
  if (!wide && (ducking || (h.state == S_SLIP && h.frame >= hm.slipFrom && h.frame <= hm.slipTo))) { b.fate = SLIPPED; return b; }
  b.flush = minf(1, 0.35f + (reach - d) / 0.15f * 0.65f); b.fate = LANDS; b.counter = m.sharp > 0; b.under = low && (x.move == MV_UPPER || x.move == MV_BODY_KICK);
  const bool caught = h.state == S_SLIP || hm.open > 0 || h.state == S_WINDED || h.state == S_TAUNT || (h.state == S_ATTACK && h.move != MV_NONE && h.frame <= h.hitFrame);
  const bool digging = caught && h.state == S_ATTACK && h.move != MV_SIGNATURE && STRIKE[h.move].where == AT_BODY && s.where == AT_HEAD;
  b.hurt = s.damage * (withLegs(x.move) ? a.kick : a.power) * hurts(who) * (own ? 1 : strength(who) * lerpf(0.6f, 1, b.flush)) * (b.under ? UNDER_HIM : b.counter ? COUNTER : digging ? OVER_THE_TOP : caught ? CAUGHT : 1) * FADES[hm.taken < 4 ? hm.taken : 4] * (own ? 1 : stale(who, x.move) * (combo[who] >= 0 ? 1 / (1 + KNOWN_HURTS * m.known[combo[who]]) : 1));
  if (caught && h.state == S_ATTACK && h.move != MV_SIGNATURE && h.move != MV_NONE) b.hurt *= 1 + READ * (1 - stale(1 - who, h.move));
  b.wind = s.wind * (withLegs(x.move) ? a.kick : a.power) * (own ? 1 : strength(who) * lerpf(0.6f, 1, b.flush) * stale(who, x.move)); b.leg = s.leg * a.kick * lerpf(0.6f, 1, b.flush);
  if (own && a.sig.throughGuard && a.sig.reach > 2) b.hurt *= lerpf(1, WAVE_FADES, sat((d - 1.2f) / (reach - 1.2f)));      // it comes through the ground: worst where he hits it
  if (own && a.sig.grabs && hm.sprawl > 0) { b.fate = STUFFED; return b; }
  const bool covered = h.guard && hm.handsUp >= GUARD_UP && s.where != AT_LEG && !(own && (a.sig.throughGuard || a.sig.grabs || a.sig.sting == STING_SHOT)) && fabsf(bearing(1 - who)) < 1.6f;
  if (covered) {
    b.fate = BLOCKED; const bool through = s.heavy && hm.hiding > GUARD_HEAVY;
    b.hurt *= through ? PUSHED_THROUGH : (s.where == AT_BODY ? ARMS_BODY : s.heavy ? ARMS_HEAD_HEAVY : ARMS_HEAD) * lerpf(ARMS_SINK, 1, smoothstepf(0, 0.12f, h.stamina)); b.wind *= ARMS_BODY; if (through) b.power = minf(1, b.power + 0.2f);
  }
  return b;
}

// The other man has eyes: what he has seen three times in a row does less, and less again.
float Versus::stale(int who, Move mv) const {
  const float often = maxf(0, man[who].often[mv == MV_BODY_R ? MV_BODY_L : mv] - 1 - (mv == MV_JAB ? SEEN_FREE_JAB : SEEN_FREE));      // left or right makes no difference to his ribs
  return 1 / (1 + (SEEN_IT[0] + SEEN_IT[1] * often) * often);
}

void Versus::strike(const Blow& b) {
  Fighter& x = f[b.who]; Man &m = man[b.who], &hm = man[1 - b.who]; const Fighter& h = f[1 - b.who]; const bool own = b.move == MV_SIGNATURE, stopped = x.state != S_ATTACK || x.move != b.move;
  const bool heavy = own || STRIKE[b.move].heavy; const Signature& sig = style[b.who]->sig; const vec3 to = normalize(flat(h.pos - x.pos));
  if (own && !stopped) { m.blow++; m.stepLeft += FOLLOWS; }
  if (b.fate >= BLOCKED && !own && !stopped) {                         // it met something, so he has his hands back sooner
    const Strike& s = STRIKE[b.move]; const float quick = 1 / style[b.who]->speed; const int slow = x.length - x.hitFrame - int(float(s.missed) * quick + 0.5f);
    x.length = x.hitFrame + int(float(s.landed) * quick + 0.5f) + (slow > 0 ? slow : 0);
  }
  if (b.fate == BLOCKED) { m.blocked = true; m.sharp = 0; block(b); return; }
  if (b.fate == LANDS) { m.landed = true; m.sharp = 0; land(b); return; }
  m.links = 0; combo[b.who] = -1; comboAt[b.who] = 0;
  if (b.fate == STUFFED) {                                             // hips back, and he has two hands full of nothing
    enter(b.who, S_SHOVED, SHOVED); x.vel = to * -1.6f; m.open = SHOVED; hm.sprawl = 0; hm.sharp = SHARP; spend(1 - b.who, SPRAWL_COST); warm(1 - b.who, HEAT_SLIP);
    emit(E_STUFFED, 1 - b.who, 1, 0, MV_SIGNATURE, x.pos + to * 0.5f + vec3{0, 1.0f, 0}); return;
  }
  const vec3 over = x.pos + to * 0.7f + vec3{0, tall(*style[b.who], own ? AT_HEAD : STRIKE[b.move].where), 0};
  if (b.fate == SLIPPED) {
    hm.sharp = SHARP; hm.ducks = 0; m.open = own ? 36 : OPEN[heavy]; tally[1 - b.who].slips++; breatheIn(1 - b.who, SLIP_COST); warm(1 - b.who, HEAT_SLIP * (heavy ? 1.6f : 1.0f));
    emit(E_SLIPPED, 1 - b.who, b.power, h.dir, b.move, h.pos + vec3{0, tall(*style[1 - b.who], AT_HEAD), 0}); return;
  }
  if (!own || m.blow >= sig.hits) m.open = heavy ? OPEN[1] : withLegs(b.move) ? OPEN[1] / 2 : 0;
  emit(E_WHIFF, b.who, b.power, 0, b.move, over);
}

// ---------------------------------------------------------------- on the arms
void Versus::block(const Blow& b) {
  const int v = 1 - b.who; Fighter &x = f[b.who], &h = f[v]; Man& hm = man[v]; const bool own = b.move == MV_SIGNATURE; const Strike s = own ? partOf(style[b.who]->sig, man[b.who].blow - 1) : STRIKE[b.move];
  const vec3 away = normalize(flat(h.pos - x.pos)); const float push = shoves(b.who);
  man[b.who].links = 0; combo[b.who] = -1; comboAt[b.who] = 0;
  hurtHim(v, minf(b.hurt, maxf(0, hp[v] - 0.012f))); spend(v, GUARD_HIT_COST[s.heavy] * (own ? 1 : strength(b.who)) + b.wind); h.balance = maxf(0, h.balance - s.shake * 0.4f); freeze = s.heavy ? FREEZE_BLOCK_BIG : FREEZE_BLOCK;
  emit(E_BLOCK, b.who, b.power, s.side, b.move, h.pos + vec3{0, tall(*style[v], s.where), 0} - away * (0.20f + thick(v)));
  const bool blown = s.heavy && (h.balance < 0.25f || hm.hiding > GUARD_HEAVY); hm.knock += away * ((blown ? 0.22f : s.heavy ? 0.12f : KNOCK_BLOCK) * push * KNOCK_FADES);
  enter(v, S_GUARD_HIT, blown ? GUARD_BLOWN : GUARD_HIT, s.side); h.guard = !blown; if (blown) hm.hiding = 0;
}

// ---------------------------------------------------------------- landed
// Health goes down, tempers go up. Both men get closer to their big moment: the one who hits, and a little less the one who is hit.
void Versus::hurtHim(int who, float amount) {
  if (amount <= 0) return;
  const int by = 1 - who; hp[who] = maxf(0, hp[who] - amount); tally[by].damage += amount; score(by, amount); warm(by, HEAT_LAND * amount); warm(who, HEAT_TAKE * amount);
}

// What he has landed, one after another, and which of his combinations that is the beginning of. True when this blow finishes one.
bool Versus::chained(int who, Move mv) {
  Man& m = man[who]; const Style& s = *style[who]; int best = 0, which = -1;
  if (m.links == 5) { for (int i = 1; i < 5; i++) m.chain[i - 1] = m.chain[i]; m.links = 4; }
  m.chain[m.links++] = mv; m.sinceLanded = 0;
  for (int c = 0; c < 4; c++) for (int n = m.links < s.combo[c].n ? m.links : s.combo[c].n; n > best; n--) {
    bool same = true; for (int i = 0; i < n; i++) same = same && m.chain[m.links - n + i] == s.combo[c].move[i];
    if (same) { best = n; which = c; break; }
  }
  combo[who] = which; comboAt[who] = best;
  if (which < 0 || best < s.combo[which].n) return false;
  for (float& k : m.known) k *= KNOWN_FADES;
  m.known[which]++; m.links = 0; return true;
}

// Something light doesn't stop a man who is already letting a big one go.
bool Versus::walksThrough(int who, const Blow& b) const {
  const Fighter& x = f[who]; if (x.state != S_ATTACK || x.move == MV_NONE || b.move == MV_SIGNATURE || b.counter || x.frame > x.hitFrame + 2) return false;
  const bool big = x.move == MV_SIGNATURE || STRIKE[x.move].heavy, light = STRIKE[b.move].hurt == HURT_LIGHT || STRIKE[b.move].where == AT_LEG;
  return light && big && x.frame * 2 >= x.hitFrame;
}

void Versus::land(const Blow& b) {
  const int v = 1 - b.who; Fighter &x = f[b.who], &h = f[v]; Man &m = man[b.who], &hm = man[v]; const Style &a = *style[b.who], &st = *style[v];
  const bool own = b.move == MV_SIGNATURE, last = !own || m.blow >= a.sig.hits; const Strike s = own ? partOf(a.sig, m.blow - 1) : STRIKE[b.move];
  const vec3 away = normalize(flat(h.pos - x.pos)), at = h.pos + vec3{0, tall(st, s.where), 0} - away * (0.12f + thick(v)); const float push = shoves(b.who);
  const bool bump = own && a.sig.grabs && a.sig.sting == STING_PUSH && a.sig.hit[1] < BUMPED, room = !bump || length(flat(h.pos) + away * (THROWN_AWAY + LIES - GRAB_DIST)) < ROOM - 0.1f;      // a throw that is over at once: there is no time to turn with him, so without room behind him he goes down where he stands
  const bool takesHold = own && room && (a.sig.grabs || a.sig.sting == STING_SHOT), falling = x.state == S_DOWN || x.state == S_KO; if (takesHold && falling) return;      // he was hit in the same moment: nobody grabs anybody on his way down
  tally[b.who].landed++; if (withLegs(b.move)) tally[b.who].kicksLanded++;
  score(b.who, SCORE_LANDED);

  if (takesHold) { gone(b.who); return; }                              // he has hold of him: versus_tied.cpp
  float hurt = b.hurt * rng.range(0.94f, 1.06f); const bool whole = !own && chained(b.who, b.move);
  if (whole) { hurt *= 1 + (WHOLE_COMBO - 1) * powf(KNOWN, m.known[combo[b.who]] - 1); tally[b.who].combos++; warm(b.who, HEAT_COMBO); emit(E_COMBO, b.who, 1, combo[b.who], b.move, at); }
  const float before = hp[v]; hurtHim(v, falling ? minf(hurt, maxf(0, hp[v] - 0.01f)) : hurt); if (hp[v] <= 0 && b.move == MV_JAB && before > EMPTY) hp[v] = 0.01f;                       // a jab never finished anybody who had anything left
  spend(v, b.wind); hm.leg = minf(1, hm.leg + b.leg / st.chin); h.balance = maxf(0, h.balance - s.shake * (b.counter ? 1.8f : 1) * push); h.body = minf(1, h.body + (s.where == AT_BODY ? hurt * 2 : 0));
  hm.taken++; hm.sinceHit = 0; hm.sprawl = 0;

  // On his feet, or not?
  const bool big = b.counter || b.under || whole || s.heavy; const float power = minf(1, b.power + (b.counter || whole ? 0.15f : 0) + (hurt > 0.12f ? 0.1f : 0));
  const bool flash = s.heavy && !falling && ((before < ON_THE_EDGE && hurt > 0.09f) || (before < IN_TROUBLE && b.counter && h.balance <= 0.25f)); const int falls = s.where == AT_BODY ? 1 : s.side && rng.f() < 0.45f ? 1 : -1;
  hm.rattled = sat((hurt - RATTLES[0]) / (RATTLES[1] - RATTLES[0]));
  freeze = big ? FREEZE_HEAVY : s.hurt == HURT_LIGHT && b.move != MV_RIGHT ? FREEZE_LIGHT : FREEZE_SOLID; hm.knock += away * (KNOCK[s.hurt] * push * (b.counter ? 1.3f : 1) * KNOCK_FADES);
  emit(E_HIT, b.who, power, s.side, b.move, at);
  if (hp[v] <= 0 || (flash && last)) { h.vel = away * (1.4f * push); knockDown(v, falls, power); return; }
  if (own && last && !falling && (bump || a.sig.sting == STING_DOWN || a.sig.sting == STING_LEGS)) { h.vel = away * (1.2f * push); const int over = bump || a.sig.sting == STING_LEGS ? -1 : falls; if (hp[v] < ON_THE_EDGE) knockDown(v, bump ? -1 : falls, 1); else sweep(v, over); return; }
  if (own && last && a.sig.sting == STING_PUSH) hm.knock += away * (0.55f * push * KNOCK_FADES);
  if (walksThrough(v, b)) return;
  const bool staggered = (h.balance <= 0.02f && s.hurt != HURT_LEG && b.move != MV_JAB) || (own && last && a.sig.sting == STING_PUSH); const Hurt how = staggered ? HURT_STAGGER : b.counter && s.hurt == HURT_LIGHT ? HURT_HEAVY : s.hurt;
  const float share = FADES[hm.taken - 1 < 4 ? hm.taken - 1 : 4]; const int side = s.side;
  const int stun = staggered ? STAGGER_FREE : int(float(s.stun) * share * (own ? 1 : lerpf(0.6f, 1, stale(b.who, b.move)) * lerpf(0.5f, 1, strength(b.who))) * (b.counter ? 1.3f : 1) * lerpf(1, push, 0.4f));
  if (!staggered && !s.heavy && !b.counter && h.state == S_ATTACK && h.move != MV_NONE && h.move != MV_SIGNATURE && h.frame < h.hitFrame && h.frame >= h.hitFrame - (st.weight > GIANT ? TRADE_GIANT : TRADE)) { hm.reels = stun; hm.reelSide = side; hm.reel = how; return; }
  reel(v, how, stun, side); h.vel = normalize(away + rightOf(h.yaw) * (-0.4f * float(side))) * (HURT_PUSH[how] * push);
}

void Versus::reel(int who, Hurt how, int stun, int side) {
  Fighter& h = f[who]; enter(who, S_HIT, HURT_LENGTH[how], side); h.hurt = how; h.guard = false; man[who].stun = stun; if (how == HURT_STAGGER) h.balance = 0.5f;
}

// ---------------------------------------------------------------- going down, and getting up
void Versus::knockDown(int who, int dir, float power, bool lying) {
  Fighter& x = f[who]; downs[who]++; tally[1 - who].downs++; score(1 - who, SCORE_DOWN); freeze = FREEZE_DOWN; x.guard = false; count = 0; up = 0;
  man[0].links = man[1].links = 0; man[who].sharp = man[who].open = 0;
  if (downs[who] >= EVERYTHING) { hp[who] = 0; enter(who, S_KO, 0, dir); x.hurt = HURT_HEAVY; emit(E_KO, who, 1, dir, MV_NONE, x.pos); finish(END_STOPPED, 1 - who); return; }
  hp[who] = 0.01f; enter(who, S_DOWN, 0, dir); if (lying) x.frame = FALL;
  emit(E_DOWN, who, power, dir, MV_NONE, x.pos);
}

// His feet go out from under him, but he isn't beaten: he gets straight up again.
void Versus::sweep(int who, int dir) { enter(who, S_DOWN, SWEPT, dir); f[who].guard = false; freeze = FREEZE_DOWN; emit(E_LAND, who, 0.8f, dir, MV_NONE, f[who].pos); }

// Lonnie counts, and he pushes himself up off the gravel: a hand, a knee, a foot. Every time it takes more, and he comes back with less.
void Versus::lyingThere(int who, const Keys& k) {
  Fighter& x = f[who]; x.guard = false; if (x.length) return;
  const int n = x.frame, times = downs[who] >= 2 ? 1 : 0;
  if (n >= COUNT_FROM && (n - COUNT_FROM) % COUNT_EVERY == 0) {
    count++; emit(E_COUNT, who, float(count) * 0.1f, count, MV_NONE, x.pos);
    if (count >= 10) { hp[who] = 0; emit(E_KO, who, 0.6f, x.dir, MV_NONE, x.pos); finish(END_KO, 1 - who); return; }
  }
  if (n >= MASH_FROM && k.press) up = minf(1, up + UP_PRESS[times] * (1 - RATTLED * man[who].rattled)); else if (up < 1) up = maxf(0, up - UP_SLIPS[times] * DT);
  man[who].asked.press = 0; hp[who] = maxf(0.01f, up * COMES_BACK[times] * minf(1, card.handicap[who] + 0.3f));
  if (up < 1 || n < FALL) return;
  x.stamina = minf(1, maxf(0.35f, x.stamina + 0.20f)); x.balance = 0.8f; man[who].leg *= 0.6f; man[who].owes = 0;
  enter(who, S_RISE, RISE, x.dir); emit(E_RISE, who, 1, 0, MV_NONE, x.pos);
}

}  // namespace fight
