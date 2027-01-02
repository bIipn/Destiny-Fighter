// Versus: the computer. It plays the way a person does: it sees what happened a moment ago, makes up its mind once, walks in, throws what it likes to throw, and gets out.
// It never looks at the other player's buttons, only at what everybody can see, and that a quarter of a second late. Whatever is quicker than that it has to guess, like anybody;
// and like anybody it guesses better the longer it knows the other man: who only has one trick doesn't get far with it.
#include "fight/versus_tuning.h"

namespace fight {

// How each of them goes about it, in the order of kStyles: how often he starts something, how much he hides, how much he ducks, and how far out he waits (metres between their feet).
struct Temper { float push, guard, duck, range; };
static constexpr Temper TEMPER[] = {
  /* everett  */ {1.00f, 1.00f, 0.70f, 1.70f}, /* nathan   */ {0.97f, 0.88f, 0.85f, 1.95f}, /* jonathan */ {1.08f, 1.32f, 0.98f, 1.78f}, /* billy    */ {1.04f, 0.92f, 1.35f, 1.65f},
  /* raul     */ {1.02f, 1.04f, 0.72f, 1.68f},
  /* boone    */ {1.00f, 0.97f, 1.00f, 1.80f}, /* truck    */ {0.90f, 1.05f, 0.60f, 1.75f}, /* tizon    */ {0.96f, 1.05f, 0.55f, 1.75f}, /* thicket  */ {0.96f, 1.00f, 0.65f, 1.80f},
  /* chupa    */ {1.00f, 0.80f, 1.20f, 2.00f}, /* sabine   */ {0.96f, 1.02f, 0.65f, 1.75f}, /* lechuza  */ {1.00f, 0.82f, 1.15f, 1.78f}, /* jack     */ {1.03f, 0.88f, 1.00f, 1.90f},
  /* pumpjack */ {0.90f, 1.12f, 0.50f, 1.70f}, /* marfa    */ {0.97f, 0.84f, 1.30f, 1.90f},
};

// What each answer is worth against what is coming. Below 0: exactly the wrong thing to do.
static constexpr float WORTH[Brain::ANSWERS][Brain::KINDS] = {
  //                              a straight  a big one  round it   the body   the legs   he shoots  he hugs
  /* hands up                 */ {  1.00f,      1.00f,     1.00f,     0.75f,    -0.30f,    -0.50f,    -0.10f },
  /* under it                 */ {  0.90f,      1.50f,    -0.40f,    -0.40f,     0.00f,     0.30f,     0.30f },
  /* out of there             */ {  0.30f,      0.70f,     0.60f,     0.50f,     0.55f,     0.35f,     0.60f },
  /* hit him first            */ {  0.05f,      0.50f,     0.40f,     1.00f,     0.90f,    -0.20f,     1.10f },
  /* hands low, knees bent    */ {  0.00f,      0.00f,     0.00f,     0.05f,     0.15f,     1.20f,     0.05f },
};

static bool kick(Move m) { return m == MV_LOW_KICK || m == MV_BODY_KICK || m == MV_HIGH_KICK; }
static bool straight(Move m) { return m == MV_JAB || m == MV_RIGHT || m == MV_OVERHAND || m == MV_HIGH_KICK; }                  // what a slip goes under
static Brain::Kind kindOf(Move m) {
  switch (m) {
    case MV_JAB: case MV_RIGHT: return Brain::STRAIGHT;
    case MV_OVERHAND: case MV_HIGH_KICK: return Brain::BIG_ONE;
    case MV_BODY_L: case MV_BODY_R: case MV_BODY_KICK: return Brain::TO_BODY;
    case MV_LOW_KICK: return Brain::TO_LEGS;
    case MV_NONE: return Brain::GRABS;
    case MV_KNEE: return Brain::HUGS;
    default: return Brain::ROUND;
  }
}

void Brain::begin(int side, float s, u32 seed) {
  *this = Brain(); me = side; skill = sat(s); rng = Rng(seed * 7919u + u32(side) * 104729u + 17u); late = int(lerpf(25, 12, skill) + 0.5f); green = maxf(0, 1 - skill / 0.45f); next = 20 + rng.i(40); circle = rng.i(2) ? 1 : -1; bold = rng.i(2) ? 60 : -60;
}

Keys Brain::think(const Versus& v) {
  Keys k; look(v); learn(v);
  if (v.phase != PH_FIGHT || v.ending != END_NONE) { will.press = 0; return k; }
  const Fighter &x = v.f[me], &h = v.f[1 - me];
  if (together(x.state)) { tied(v, k); return k; }
  if (x.state == S_DOWN) {                                             // up? The first time always, the second time it depends on how much of him is still there
    if (x.frame < 3) { nerve = v.downs[me] > 1 ? 8 + rng.i(int(lerpf(18, 13, skill))) : 8 + rng.i(int(lerpf(14, 8, skill))); forget(); }
    if (x.frame > 24 + late / 2 && --mash <= 0) { k.press = KEY_SHOOT; mash = int(float(nerve) * rng.range(0.8f, 1.2f) + 0.5f); }
    return k;
  }
  if (grab == 1 && x.state == S_IDLE) { forget(); throwIt(v, v.gap() < 1.15f ? MV_HOOK : MV_RIGHT, rng.i(int(lerpf(14, 4, skill)))); }      // out of his arms, and one to remember me by
  grab = lean = 0;
  if (h.state == S_DOWN || h.state == S_RISE) {                        // he is down: breathe, and now and then tell the lot about it
    forget(); next = 25 + rng.i(30); if (h.state == S_DOWN && !h.length && h.frame == 100 && rng.f() < 0.35f) k.press = KEY_LEFT; return k;
  }
  mercy = green * sat((v.hp[me] - v.hp[1 - me] + 0.3f * float(v.downs[1 - me] - v.downs[me])) * 4);
  if (hold > 0) hold--;
  if (retreat > 0) retreat--;
  if (next > 0 && (bold > 0 || steps % 5 == 0) && (float(calm) >= 240 * green || steps % 7 == 0) && (rng.f() > 1.2f * mercy)) next--;      // a beginner under fire forgets to hit back
  quiet = x.state == S_IDLE && h.state == S_IDLE ? quiet + 1 : 0; if (quiet > patience) { quiet = next = 0; patience = 90 + rng.i(80) + int(70 * (1 - x.stamina) + 60 * green); if (bold < 40) bold = 40; mind = hold = 0; }      // nobody came to see two men look at each other
  notice(v); if (string >= 0) follow(v); else { wait(v); lead(v); }
  walk(v, k);
  if (steps % 41 == 0) wary = rng.f() < skill * TEMPER[v.card.style[me]].guard * sat(0.35f * (habit[STRAIGHT] - 5)) * (1 - green);      // somebody who pokes from out there finds his hands up more and more often
  k.guard = (hold > 0 || (wary && x.state == S_IDLE && want == MV_NONE && v.gap() < 1.55f + v.style[1 - me]->reach)) && !will.press;
  if (will.press && willIn-- <= 0) { k.press = will.press; k.low = will.low; if (length(will.move) > 0.1f) k.move = will.move; else if (will.press & BLOWS) k.move = {}; will.press = 0; }
  return k;
}

// ---------------------------------------------------------------- eyes and thumbs
void Brain::look(const Versus& v) {
  const Fighter& h = v.f[1 - me]; now = (now + 1) & 63; steps++; seen[now] = {h.state, h.move, h.frame, h.hitFrame, h.guard, dot(h.vel, normalize(flat(v.f[me].pos - h.pos)))};
  if (steps % 23 == 0) slack = rng.i(int(lerpf(9, 4, skill)));         // nobody is equally awake all the time
  const Glance& g = past(late + slack); hides += ((g.guard || g.state == S_GUARD_HIT ? 1.0f : 0.0f) - hides) * 0.004f; ducks *= 0.9990f; storm *= 0.97f;
  if (g.state == S_SLIP && g.frame == 1) ducks += (1 - ducks) * 0.20f;
  rush = g.state == S_IDLE && g.coming > 0.9f ? rush + 1 : 0;
}

// Did that work? What got him hit he will do less of, whatever the book says, and what helped he will do again.
void Brain::learn(const Versus& v) {
  const float bad = lerpf(0.90f, 0.68f, skill), good = lerpf(0.05f, 0.22f, skill); int worked = -1; bool failed = false;
  for (float& t : trust) t += (1 - t) * 0.0010f;
  for (float& t : fond) t *= 0.9995f;
  const auto tell = [&](Move m, float how) { fond[m] = clampf(fond[m] + how * lerpf(0.4f, 1, skill), -1.2f, 0.8f); };
  for (int i = 0; i < v.numEv; i++) {
    const Event& e = v.ev[i]; const bool mine = e.who == me;
    switch (e.type) {
      case E_SWING: if (mine) threw = e.move, threwAt = steps; break;
      case E_HIT:
        if (mine) { tell(e.move, 0.12f); if (tried == HIT_HIM) worked = HIT_HIM; }
        else { failed = true; if (steps - threwAt < 34) tell(threw, -0.16f * e.power); }                                            // that is what I got for it
        break;
      case E_LAND: if (!mine) tell(MV_NONE, 0.25f); failed = failed || mine; break;
      case E_CLINCH: failed = failed || !mine; break;
      case E_BLOCK: if (mine) tell(e.move, -0.10f); else worked = COVER; break;
      case E_SLIPPED: if (mine) worked = DUCK; else tell(e.move, -0.25f); break;
      case E_WHIFF: if (mine) tell(e.move, -0.12f); else if (retreat > 0) worked = BACK_OFF; break;
      case E_STUFFED: if (mine) worked = WATCH; else tell(MV_NONE, -0.45f); break;
      default: break;
    }
  }
  if (worked >= 0) trust[worked] = minf(1.9f, trust[worked] + good);
  if (failed && tried >= 0 && triedFor > 0) { trust[tried] = maxf(0.15f, trust[tried] * bad); tried = -1; }
  if (triedFor > 0) triedFor--;
}

void Brain::forget() { will.press = 0; want = MV_NONE; plan = string = -1; mind = hold = retreat = 0; riposte = false; }
void Brain::press(u32 keys, int in, vec3 stick, bool low) { will.press = keys; will.move = stick; will.low = low; willIn = in > 0 ? in : 0; }

// The button and the stick that make a blow.
void Brain::throwIt(const Versus& v, Move m, int in) {
  const vec3 to = normalize(flat(v.f[1 - me].pos - v.f[me].pos)); const bool at = m == MV_HOOK || m == MV_OVERHAND || m == MV_HIGH_KICK, low = m == MV_BODY_L || m == MV_BODY_R || m == MV_BODY_KICK;
  press(m == MV_JAB || m == MV_HOOK || m == MV_BODY_L ? KEY_LEFT : kick(m) || m == MV_KNEE ? KEY_KICK : KEY_RIGHT, in, at ? to : vec3{}, low);
}

// ---------------------------------------------------------------- what is he going to do, and what do I do about it?
// What a man like him usually throws (everybody has heard of everybody here), and what he has been throwing tonight. The better the player, the sooner he believes his own eyes.
void Brain::expected(const Versus& v, float* odds) const {
  const Style& b = *v.style[1 - me]; const float slow = lerpf(1.1f, 0.28f, skill); float all = 0; for (int i = 0; i < KINDS; i++) odds[i] = habit[i];
  for (int m = 0; m < MOVE_COUNT; m++) if (m != MV_UPPER && m != MV_SIGNATURE && m != MV_PAW && m != MV_WIDE_RIGHT) odds[kindOf(Move(m))] += slow * lerpf(1, b.likes[m], sat(skill * 1.5f)) * (m == MV_KNEE ? 0.2f : 1);
  for (int i = 0; i < KINDS; i++) all += odds[i];
  for (int i = 0; i < KINDS; i++) odds[i] /= all;
}

int Brain::pick(const Versus& v, const float* odds, bool blind) {
  const Temper& t = TEMPER[v.card.style[me]]; const float wind = v.f[me].stamina, like[ANSWERS] = {t.guard, lerpf(1, t.duck, sat(skill * 1.5f)) * (wind < 0.2f ? 0.5f : 1) * (blind ? 0.55f : 1), wind < 0.3f ? 1.2f : 0.7f, 0.6f * t.push * (1 - 0.8f * green) * (1 - mercy), 1}; float w[ANSWERS], all = 0;
  for (int a = 0; a < ANSWERS; a++) { float worth = 0; for (int i = 0; i < KINDS; i++) worth += odds[i] * WORTH[a][i]; all += w[a] = powf(maxf(0.03f, worth * like[a] * trust[a]), lerpf(1, 2.5f, skill)); }
  float r = rng.f() * all; for (int a = 0; a < ANSWERS; a++) if ((r -= w[a]) < 0) return a;
  return COVER;
}

// `in`: frames until it lands; 0 when it is about whatever comes next.
void Brain::act(const Versus& v, int answer, int in) {
  forget(); tried = answer; triedFor = 70;
  switch (answer) {
    case COVER: hold = mind = (in > 0 ? in + 12 : 26) + rng.i(24); riposte = rng.f() < lerpf(0.20f, 0.80f, skill); break;
    case DUCK: press(KEY_SLIP, in > 0 ? in - 9 : rng.i(5)); break;
    case BACK_OFF: retreat = mind = 12 + in + rng.i(10); break;
    case HIT_HIM: {
      const float r = rng.f(); const Move m = r < 0.55f ? MV_JAB : r < 0.80f && v.gap() < 1.25f ? MV_HOOK : MV_RIGHT;
      if (v.gap() < from(v, m) + 0.10f) throwIt(v, m); else want = m;
      mind = 12; break;
    }
    default: mind = 14 + rng.i(14); break;
  }
}
void Brain::guess(const Versus& v) { float odds[KINDS]; expected(v, odds); act(v, pick(v, odds, true), 0); }

// He notices every attack once, too late for the quick ones: for those he thinks about what comes after. What he is waiting for he sees sooner. And he notices when the other man walks in.
void Brain::notice(const Versus& v) {
  const Fighter& x = v.f[me]; const Style& b = *v.style[1 - me]; const float d = v.gap(), sharp = lerpf(0.30f, 0.95f, skill) * (1 - 0.6f * green); const bool busy = x.state == S_ATTACK && x.frame <= x.hitFrame;
  int age = 12; for (; age < late + slack; age++) if (const Glance& g = past(age); g.state == S_ATTACK && g.move != MV_SIGNATURE && float(late + slack - age) <= habit[kindOf(g.move)] * 1.1f + (g.move == MV_NONE ? 3 : 0)) break;
  const Glance& g = past(age);
  if (g.state != S_ATTACK) {
    if (rush != 4 || d > 2.3f || d < 0.9f || busy || rash || x.state == S_HIT || string >= 0 || rng.f() > lerpf(0.25f, 0.85f, skill)) return;
    if (bold > 0) { if (rng.f() < 0.5f) return; bold = -30 - rng.i(40); }                                                          // go to meet him, or let him come
    guess(v); return;
  }
  const int began = steps - age - g.frame; if (began <= answered) return;
  answered = began; const int behind = steps - began, in = g.hitFrame - behind, kind = kindOf(g.move);
  if (g.move == MV_SIGNATURE) { against(v, b.sig, b.sig.hit[0] - behind); return; }
  for (float& n : habit) n *= 0.90f;
  habit[kind]++;
  if (g.move == MV_NONE) {                                             // he is coming for my legs
    if ((in < 0 && !together(x.state)) || rng.f() > 0.64f * (1 - 0.5f * green) * trust[WATCH] + 0.05f * habit[GRABS]) return;      // or he was, and got nothing
    forget(); tried = WATCH; triedFor = 70; if (!busy && rng.f() < 0.12f * skill * v.style[me]->likes[MV_UPPER]) throwIt(v, MV_UPPER); else press(KEY_SHOOT, busy ? x.hitFrame + 3 - x.frame : rng.i(3)); return;
  }
  if (d > STRIKE[g.move].reach + b.reach + v.thick(me) + STRIKE[g.move].step + 0.40f) return;
  storm = minf(1.2f, storm + 0.55f); if (bold > 0 && !busy && string < 0 && rng.f() < 0.55f * skill * (1 - poker())) bold = -30 - rng.i(40);      // he goes first this time. But one who only pokes never lets anybody in by himself
  if (busy || rng.f() > sharp) return;
  if (in < GUARD_UP) { if (hold > 0 && trust[COVER] > 0.8f) hold = mind = hold > 24 ? hold : 24; else guess(v); return; }         // that one is past. What will the next one be?
  float odds[KINDS] = {}; odds[kind] = 1; act(v, pick(v, odds, false), in);
}

// The big ones everybody sees coming; and everybody knows by now what works against whose.
void Brain::against(const Versus& v, const Signature& s, int in) {
  const Fighter& x = v.f[me]; if ((x.state == S_ATTACK && x.frame <= x.hitFrame) || in < 2 || v.gap() > s.reach + s.travel + 0.5f || rng.f() > lerpf(0.25f, 0.90f, skill)) return;
  const Temper& t = TEMPER[v.card.style[me]];
  if (s.grabs) { forget(); press(KEY_SHOOT, in > 16 ? rng.i(in - 14) : 0); return; }
  const float cover = s.throughGuard || s.sting == STING_SHOT ? 0.0f : t.guard, duck = s.wide ? 0.0f : 0.6f * t.duck, back = s.travel > 1.2f ? 0.1f : 0.5f, first = v.gap() < 1.4f && in > 16 ? 0.5f : 0.0f;
  float r = rng.f() * (cover + duck + back + first);
  if ((r -= cover) < 0) { act(v, COVER, in); hold = mind = in + 24; } else if ((r -= duck) < 0) act(v, DUCK, in); else if ((r -= back) < 0) act(v, BACK_OFF, in); else { forget(); throwIt(v, MV_HOOK); }
}

// Between blows: hands up, out of reach, or ready to go. He makes up his mind a couple of times a second, and after every blow that hurts.
void Brain::wait(const Versus& v) {
  const Fighter& x = v.f[me]; const Temper& t = TEMPER[v.card.style[me]]; const bool struck = x.state == S_HIT || x.state == S_GUARD_HIT;
  calm = struck ? 0 : calm + 1; bold += bold > 0 ? -1 : 1;
  if (bold == 0) bold = rng.f() < 0.40f * t.push + (v.hp[me] < v.hp[1 - me] - 0.25f ? 0.15f : 0) + 0.4f * skill * (1 - smoothstepf(0.05f, 0.35f, v.f[1 - me].stamina)) - 0.45f * (1 - smoothstepf(0.10f, 0.50f, x.stamina)) + 0.45f * skill * (1 - smoothstepf(0.04f, 0.28f, v.hp[1 - me])) * (1 - mercy) ? 80 + rng.i(130) : -40 - rng.i(80);
  if (x.state == S_HIT && x.frame == 1 && ouch <= 0) ouch = late + slack;
  if (ouch > 0 && --ouch == 0) {                                       // that hurt. Most people hide until it stops
    if (bold > 0 && rng.f() < 0.65f) bold = -30 - rng.i(50);
    if (rng.f() < lerpf(0.45f, 0.95f, skill) * (1 - 0.4f * green)) { guess(v); if (hold) hold = mind = 34 + rng.i(40); }
  }
  if (will.press || want != MV_NONE || x.state == S_ATTACK) return;
  if (v.gap() > 1.55f + v.style[1 - me]->reach) { mind = 0; return; }
  if (--mind > 0) return;
  mind = 14 + rng.i(28); hold = 0;
  const float danger = sat((bold < 0 ? 0.80f : 0.30f) + 0.5f * storm + 0.15f * (1 - v.hp[me]) + (calm < 45 ? 0.25f : 0)); if (rng.f() < lerpf(0.45f, 0.95f, skill) * (1 - 0.4f * green) * danger) guess(v);
}

// ---------------------------------------------------------------- his own ideas
// What he feels like throwing: what he is fond of, and what the other man has been leaving open.
Move Brain::fancy(const Versus& v, bool open) {
  const Fighter& x = v.f[me]; const Style& a = *v.style[me]; const float d = v.gap(), s = lerpf(0.20f, 1.0f, skill), fresh = smoothstepf(0.05f, 0.45f, x.stamina), covered = s * maxf(hides, past(late).guard ? 0.8f : 0.0f), ducking = s * ducks, under = poker();
  const float shoots = sat(habit[GRABS] * 0.25f), kicks = sat((habit[TO_LEGS] + habit[BIG_ONE] * 0.3f) * 0.25f), dares = sat(0.15f + 1.35f * skill); float w[MOVE_COUNT] = {}, all = 0;      // a beginner keeps to the simple ones
  for (int m = 0; m < MOVE_COUNT; m++) {
    const Strike& k = STRIKE[m]; float f = a.likes[m];
    if (m == MV_UPPER || m == MV_SIGNATURE || m == MV_PAW || m == MV_WIDE_RIGHT) f = 0;
    else if (m == MV_NONE) f *= (x.stamina > 0.25f ? 1.0f : 0.1f) * dares * dares * ((open ? 1 + 1.6f * s : 1 - 0.4f * s) + 1.6f * covered + 0.5f * s * kicks + 1.2f * under) * (d < 1.0f ? 0.3f : 1);                             // his legs; and a man who pokes has his hands up there
    else if (m == MV_KNEE) f *= v.man[me].apart > 0 ? 0 : d < 1.05f ? 0.9f : 0.12f;                                                                                                                                  // lock up with him
    else {
      if (k.heavy) f *= lerpf(0.25f, 1, fresh) * dares * (kick(Move(m)) ? dares : 1) * (open ? 1 + 1.4f * s : 1 - 0.3f * s);                    // the big ones: when they are most likely to get there
      f *= k.where == AT_HEAD ? 1 - 0.80f * covered : k.where == AT_BODY ? 1 + 0.9f * covered + 0.5f * under : 1 + 1.1f * covered + 1.5f * under;
      f *= straight(Move(m)) ? 1 - 0.6f * ducking : 1 + 0.6f * ducking;
      if (m == MV_JAB) f *= 1 + 2.5f * green;
      if (kick(Move(m))) f *= (1 - 0.5f * s * shoots) * (d < 1.0f ? 0.5f : 1); else if (d < 1.0f && m != MV_JAB) f *= 1.3f;
    }
    all += w[m] = f * powf(2, 1.4f * fond[m]);                         // and what has been working
  }
  float r = rng.f() * all; for (int m = 0; m < MOVE_COUNT; m++) if (w[m] > 0 && (r -= w[m]) < 0) return Move(m);
  return MV_JAB;
}

void Brain::lead(const Versus& v) {
  const Fighter& x = v.f[me]; const Style& a = *v.style[me]; const Temper& t = TEMPER[v.card.style[me]]; const Glance& g = past(late + slack); const float d = v.gap();
  for (int i = 0; i < v.numEv; i++) if (v.ev[i].type == E_SLIPPED && v.ev[i].who == me && rng.f() < lerpf(0.35f, 0.95f, skill)) {      // it went over me: now
    throwIt(v, rng.f() < 0.45f * a.likes[MV_UPPER] ? MV_UPPER : rng.f() < 0.55f ? MV_RIGHT : MV_HOOK, 3 + rng.i(4)); want = MV_NONE; next = 24; hold = 0; return;
  }
  if (x.state == S_GUARD_HIT && x.frame == 2) {                        // on my arms: and back
    if (riposte && rng.f() > mercy) { const float r = rng.f(); const Move m = r < 0.60f ? MV_JAB : r < 0.85f ? MV_RIGHT : MV_HOOK; throwIt(v, m, 1 + rng.i(int(lerpf(10, 3, skill)))); string = planFor(v, m); stringAt = 1; riposte = false; return; }
    hold = mind = hold > 26 ? hold : 26; riposte = rng.f() < lerpf(0.20f, 0.80f, skill);
  }
  if (x.state == S_ATTACK && x.frame == x.hitFrame + 2 && !will.press) stepOut(v);
  if (will.press || x.state == S_HIT || x.state == S_GUARD_HIT || x.state == S_SLIP || x.state == S_SHOVED || (x.state == S_ATTACK && x.frame < x.hitFrame + 3)) return;
  const bool open = g.state == S_SHOVED || (g.state == S_ATTACK && g.move != MV_JAB && g.frame > g.hitFrame + 2) || (g.state == S_HIT && g.frame < 16);      // he has missed, or he is hurt
  const float blown = 1 - smoothstepf(0.05f, 0.35f, v.f[1 - me].stamina);                                                   // and everybody can see when a man has no breath left
  if (want != MV_NONE) {                                               // walking in with something
    if (rush == 5 && !rash && want != MV_SIGNATURE && rng.f() < lerpf(0.15f, 0.75f, skill)) { next = 20 + rng.i(30); guess(v); return; }      // but so is he
    const bool own = want == MV_SIGNATURE;
    if (d <= from(v, want) + misjudged) {
      if (own) press(KEY_SIGNATURE); else if (want == MV_KNEE) press(KEY_SHOOT); else { throwIt(v, want); string = plan; stringAt = 1; }
      want = MV_NONE; plan = -1; hold = 0;
    } else if (--next < -80) { want = MV_NONE; plan = -1; next = 15; }
    return;
  }
  if (open && d < 1.9f && next > 3 && rng.f() < 0.10f * skill * smoothstepf(0, 0.5f, skill)) next = 0;                      // a good one is on him at once
  if (next > 0 || ((storm > 0.45f + 0.8f * poker() || rush > 3) && !open && !rash && rng.f() > 0.05f * skill * blown)) return;                                                       // not while he is throwing, or on his way
  next = int(rng.range(0.5f, 1.6f) * (lerpf(36, 28, skill) + 24 * green) / t.push * lerpf(lerpf(2.2f, 4.5f, skill), 1, smoothstepf(0.10f, 0.65f, x.stamina)) * (v.hp[me] < v.hp[1 - me] - 0.25f ? 0.85f : 1)); plan = -1; rash = rng.f() > lerpf(0.35f, 0.95f, skill);
  if (v.heat[me] >= 1 && rng.f() < (open ? 0.8f : 0.25f) * (1 - 0.9f * green) * (1 - mercy) && (a.sig.throughGuard || a.sig.grabs || !g.guard)) { want = MV_SIGNATURE; return; }
  const Move m = fancy(v, open);
  if (m == MV_NONE) { press(KEY_SHOOT); hold = 0; return; }
  want = m; misjudged = green * rng.range(0, 0.60f); hold = rng.f() < 0.7f * t.guard * (1 - 0.7f * green) ? 60 : 0;                 // often behind his hands until he is there
  plan = planFor(v, m);
}

// Maybe one of his combinations begins with that.
int Brain::planFor(const Versus& v, Move m) {
  const Style& a = *v.style[me]; if (rng.f() > lerpf(0.40f, 0.70f, skill) - 0.35f * green - mercy) return -1;
  const int from = rng.i(4); for (int i = 0; i < 4; i++) { const int c = (from + i) & 3; if (a.combo[c].n && a.combo[c].move[0] == m) return c; }
  return -1;
}

// The next blow of a combination goes in as the last one lands, unless it hit his arms or nothing at all.
void Brain::follow(const Versus& v) {
  const Fighter& x = v.f[me]; const Combo& c = v.style[me]->combo[string];
  if (x.state != S_ATTACK) { if (x.state != S_IDLE || x.frame > 16) string = -1; return; }
  if (will.press || x.frame < x.hitFrame) return;
  bool landed = false, stopped = false; for (int i = 0; i < v.numEv; i++) if (v.ev[i].who == me) { landed = landed || v.ev[i].type == E_HIT; stopped = stopped || v.ev[i].type == E_BLOCK || v.ev[i].type == E_WHIFF; }
  if (x.frame > x.hitFrame) { if (x.frame > x.hitFrame + 12) string = -1; return; }
  if (stringAt >= c.n || x.stamina < lerpf(0.05f, 0.25f, skill) || (!landed && stopped && rng.f() < 0.45f + 0.35f * skill)) { stepOut(v); return; }
  throwIt(v, c.move[stringAt++], rng.i(int(lerpf(8, 3, skill))));
}

// How near he has to be to throw this and have it get there. If the other man is on his way out, a good one knows he has to come nearer still.
float Brain::from(const Versus& v, Move m) const {
  const Style& a = *v.style[me]; const Glance& g = past(late + slack); const float leaves = g.state == S_IDLE ? clampf(-g.coming, 0, 1.2f) * skill : 0;
  if (m == MV_SIGNATURE) return a.sig.reach * 0.93f + a.sig.travel * 0.75f;
  if (m == MV_KNEE) return v.girth(0) + v.girth(1) + CLINCH_FROM - 0.02f;
  return STRIKE[m].at + a.reach + v.thick(1 - me) + STRIKE[m].step + 0.06f - leaves * float(STRIKE[m].hit) * DT;
}

// Enough for now: out of there, or hands up and breathe. Unless the other man is hurt.
void Brain::stepOut(const Versus& v) {
  const Temper& t = TEMPER[v.card.style[me]]; const Fighter& h = v.f[1 - me]; string = plan = -1; want = MV_NONE;
  if (h.state == S_HIT && (h.hurt == HURT_HEAVY || h.hurt == HURT_STAGGER || v.hp[1 - me] < 0.2f) && v.f[me].stamina > 0.25f && rng.f() < 0.45f * t.push) { next = 2 + rng.i(8); if (bold < 0) bold = 40; return; }
  next = next > 30 ? next : 30 + rng.i(40); if (rng.f() < green) return;                                                    // a beginner stays where he is, and waits to be hit
  if (rng.f() < 0.5f) retreat = 14 + rng.i(18); else { hold = mind = 16 + rng.i(26); riposte = rng.f() < 0.6f * skill; }
}

// ---------------------------------------------------------------- his feet
void Brain::walk(const Versus& v, Keys& k) {
  const Fighter &x = v.f[me], &h = v.f[1 - me]; const Temper& t = TEMPER[v.card.style[me]]; const vec3 to = normalize(flat(h.pos - x.pos)), side = rightOf(yawOf(to)); const float d = v.gap(), edge = length(x.pos);
  if (steps % 97 == 0) { if (rng.f() < 0.45f) circle = -circle; sway = rng.range(-0.20f, 0.20f); }
  if (edge > CIRCLE - 1.1f && dot(x.pos, side) * float(circle) > 0) circle = -circle;                          // never into the crowd
  const float off = d - t.range - sway - 0.6f * (1 - smoothstepf(0.10f, lerpf(0.30f, 0.60f, skill), x.stamina)); float in = fabsf(off) < 0.08f ? 0 : clampf(off * 2.2f, -0.8f + 0.7f * green, 1), around = (steps / 53 % 5 == 0 ? 0.15f : 0.5f) * lerpf(0.2f, 1, smoothstepf(0.10f, 0.45f, x.stamina));      // a tired man saves his steps
  if (want != MV_NONE) { in = 1; around = 0.1f; } else if (retreat > 0) { in = -1; around = 0.35f; } else if (hold > 0) { in = clampf(in, -0.6f, 0.1f); around *= 0.6f; }
  vec3 m = to * in + side * (around * float(circle)); if (edge > CIRCLE - 0.9f) m -= x.pos * ((edge - CIRCLE + 0.9f) * 1.5f / edge);
  const float l = length(m); k.move = l > 1 ? m * (1 / l) : m;
}

// ---------------------------------------------------------------- holding on to each other
void Brain::hammer(Keys& k, u32 key) { if (--mash > 0) return; k.press |= key; mash = int(lerpf(20, 8, skill) * rng.range(0.75f, 1.3f)); }

void Brain::tied(const Versus& v, Keys& k) {
  const Fighter& x = v.f[me]; const bool mine = v.top == me; const vec3 right = rightOf(v.anchorYaw);
  if (x.state != P_SHOT || mine) forget();
  next = 20 + rng.i(20); if (x.state != P_MOUNT && x.state != P_REST && x.state != P_BUCK) lean = 0;
  switch (x.state) {
    case P_SHOT: if (!mine) notice(v); if (will.press && willIn-- <= 0) { k.press = will.press; will.press = 0; } break;                   // hips back, if he sees it in time
    case P_STUFF: case P_CHOKE: if (mine || rng.f() < 0.6f) hammer(k, KEY_SHOOT); break;
    case P_CLINCH_IN: case P_CLINCH: clinched(v, k); break;
    case P_KNEE: if (!mine && x.frame > late / 2) hammer(k, KEY_SLIP); break;                                                            // he is on one leg: now
    case P_SLAM: if (x.frame == 0) grab = 0; if (!mine && !grab && x.frame >= late) { grab = 1; if (rng.f() < lerpf(0.3f, 0.85f, skill)) k.press = KEY_SHOOT; } break;
    case P_MOUNT: case P_REST: case P_ELBOW: if (mine) onTop(v, k); else underneath(v, k); break;
    case P_BUCK:
      if (!mine) hammer(k, KEY_SHOOT); else { if (!lean && x.frame >= late + slack / 2) lean = rng.f() < lerpf(0.55f, 0.97f, skill) - 0.25f * green ? -x.dir : x.dir; k.move = right * float(lean); }
      break;
    default: break;
  }
}

// Whoever is better in here stays; the other one wants out, and fights the hands until he is.
void Brain::clinched(const Versus& v, Keys& k) {
  const Fighter& x = v.f[me]; const Style &a = *v.style[me], &b = *v.style[1 - me]; const float knee = a.likes[MV_KNEE], lift = x.stamina > 0.35f ? a.likes[MV_NONE] : 0;
  if (x.state == P_CLINCH_IN) { if (x.frame == 0) { grab = 0; mash = v.top == me ? 0 : late + slack; if (v.top != me) habit[HUGS]++; } if (v.top == me) return; if (--mash > 0) return; }
  if (!grab) { grab = rng.f() < sat(0.55f + 0.35f * (b.likes[MV_KNEE] + b.likes[MV_NONE] - knee - lift) + 0.25f * (1 - x.stamina) + 0.12f * skill * habit[HUGS]) ? 1 : 2; if (v.top == me && rng.f() < 0.7f) grab = 2; }
  if (grab == 1) { hammer(k, KEY_SLIP); return; }
  if (--mash > 0) return;
  mash = int(lerpf(26, 14, skill) * rng.range(0.7f, 1.4f)); float r = rng.f() * (1.2f * knee + 0.8f * lift + 0.7f);
  k.press = (r -= 1.2f * knee) < 0 ? KEY_KICK : (r -= 0.8f * lift) < 0 ? KEY_SHOOT : rng.i(2) ? KEY_LEFT : KEY_RIGHT;
}

void Brain::onTop(const Versus& v, Keys& k) {
  const Fighter& x = v.f[me]; lean = 0; if (--mash > 0 || x.state == P_ELBOW) return;
  if (x.balance < lerpf(0.15f, 0.5f, skill) && x.state == P_MOUNT && rng.f() < 0.7f) { k.press = KEY_SHOOT; mash = 45 + rng.i(30); return; }                       // lie on him a moment
  k.press = v.elbowSide < 0 ? KEY_RIGHT : KEY_LEFT; mash = int((lerpf(34, 20, skill) + 60 * green + 80 * mercy) * rng.range(0.7f, 1.6f));
}

void Brain::underneath(const Versus& v, Keys& k) {
  k.guard = (steps / 40) % 3 != 0 || skill > 0.7f;
  if (v.prompt[me] == PR_BUCK && v.promptAge[me] > late / 2 && rng.f() < lerpf(0.03f, 0.10f, skill) * (1 - 0.7f * green)) { k.press = KEY_SHOOT; k.move = rightOf(v.anchorYaw) * (rng.i(2) ? 1.0f : -1.0f); }
}

}  // namespace fight
