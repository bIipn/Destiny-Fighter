// Versus: the computer. It plays the way a person does: it sees what happened a moment ago, makes up its mind once, walks in, throws what it likes to throw, and gets out.
// It never looks at the other player's buttons, only at what everybody can see, and that a quarter of a second late.
#include "fight/versus_tuning.h"

namespace fight {

// How each of them goes about it, in the order of kStyles: how often he starts something, how much he hides, how much he ducks, how far out he waits (metres between their feet).
struct Temper { float push, guard, duck, range; };
static constexpr Temper TEMPER[] = {
  /* everett  */ {1.00f, 1.00f, 0.60f, 1.70f}, /* nathan  */ {0.95f, 0.80f, 0.80f, 2.05f}, /* jonathan */ {1.25f, 1.00f, 0.90f, 1.50f}, /* billy */ {0.90f, 0.60f, 1.70f, 1.75f},
  /* boone    */ {1.00f, 0.95f, 1.00f, 1.80f}, /* truck   */ {0.85f, 1.10f, 0.40f, 1.75f}, /* tizon    */ {0.90f, 1.00f, 0.30f, 1.80f}, /* thicket */ {0.95f, 1.00f, 0.50f, 1.80f},
  /* chupa    */ {1.00f, 0.60f, 1.30f, 2.10f}, /* sabine  */ {0.95f, 1.05f, 0.50f, 1.75f}, /* lechuza  */ {1.00f, 0.70f, 1.30f, 2.10f}, /* jack  */ {1.05f, 0.80f, 1.00f, 1.95f},
  /* pumpjack */ {0.85f, 1.25f, 0.20f, 1.70f}, /* marfa   */ {0.95f, 0.70f, 1.50f, 1.95f},
};

void Brain::begin(int side, float s, u32 seed) {
  *this = Brain(); me = side; skill = sat(s); rng = Rng(seed * 7919u + u32(side) * 104729u + 17u); late = int(lerpf(25, 12, skill) + 0.5f); next = 30 + rng.i(40); circle = rng.i(2) ? 1 : -1;
}

void Brain::look(const Versus& v) {
  const Fighter& h = v.f[1 - me]; now = (now + 1) & 63; nowStep++; seen[now] = {h.state, h.move, h.frame, h.hitFrame, h.dir, h.guard};
  if (nowStep % 23 == 0) slack = rng.i(int(lerpf(9, 4, skill)));      // nobody is equally awake all the time
  wary = maxf(0, wary - 0.0006f);
}

void Brain::press(u32 keys, int in, vec3 stick, bool low) { will.press = keys; will.move = stick; will.low = low; willIn = in; }

// The buttons and the stick that make a blow.
void Brain::throwIt(const Versus& v, Move m, int in) {
  const vec3 to = normalize(flat(v.f[1 - me].pos - v.f[me].pos)); const bool at = m == MV_HOOK || m == MV_OVERHAND || m == MV_HIGH_KICK, low = m == MV_BODY_L || m == MV_BODY_R || m == MV_BODY_KICK;
  const u32 key = m == MV_JAB || m == MV_HOOK || m == MV_BODY_L ? KEY_LEFT : m == MV_LOW_KICK || m == MV_BODY_KICK || m == MV_HIGH_KICK || m == MV_KNEE ? KEY_KICK : KEY_RIGHT;
  press(key, in, at ? to : vec3{}, low);
}

Keys Brain::think(const Versus& v) {
  Keys k; look(v);
  if (v.phase != PH_FIGHT || v.ending != END_NONE) { will.press = 0; return k; }
  const Fighter &x = v.f[me], &h = v.f[1 - me];
  if (together(x.state)) { tied(v, k); return k; }
  if (x.state == S_DOWN) { if (x.frame > 20) hammer(k, KEY_SHOOT); return k; }
  grab = 0; lean = 0; if (next > 0) next--; if (hold > 0) hold--; if (retreat > 0) retreat--;
  if (h.state == S_DOWN || h.state == S_RISE) { will.press = 0; want = MV_NONE; string = -1; next = 20 + rng.i(30); hold = 0; return k; }
  answer(v); lead(v); walk(v, k);
  k.guard = hold > 0 && !will.press;
  if (will.press && willIn-- <= 0) { k.press = will.press; k.low = will.low; if (length(will.move) > 0.1f) k.move = will.move; else if (will.press & BLOWS) k.move = {}; will.press = 0; }
  return k;
}

// ---------------------------------------------------------------- something is coming
void Brain::answer(const Versus& v) {
  const Glance& g = past(); const int behind = late + slack; if (g.state != S_ATTACK) return;
  const int began = nowStep - behind - g.frame; if (began == answered) return;                                // he has thought about this one already
  answered = began;
  const Style &a = *v.style[me], &b = *v.style[1 - me]; const Temper& t = TEMPER[v.card.style[me]]; const Fighter& x = v.f[me]; const float d = v.gap(), sharp = lerpf(0.30f, 0.92f, skill);
  const bool busy = x.state == S_ATTACK && x.frame <= x.hitFrame;
  if (g.move == MV_NONE) {                                                                                     // he is dropping for the legs
    wary = minf(1, wary + 0.25f); if (busy || rng.f() > sharp + 0.25f * wary) return;
    const bool under = rng.f() < 0.15f * skill * a.likes[MV_UPPER]; hold = 0; want = MV_NONE; string = -1; if (!under) press(KEY_SHOOT, rng.i(3)); return;
  }
  const bool own = g.move == MV_SIGNATURE; const int in = (own ? b.sig.hit[0] : g.hitFrame) - g.frame - behind; const float reach = own ? b.sig.reach + b.sig.travel : STRIKE[g.move].reach + b.reach + STRIKE[g.move].step;
  if (in <= 0 || d > reach + 0.35f || busy || rng.f() > sharp) return;
  const Move m = g.move; const bool wide = own ? b.sig.wide : m == MV_HOOK || m == MV_UPPER || STRIKE[m].where != AT_HEAD, through = own && b.sig.throughGuard;
  const float duck = wide ? 0 : t.duck * lerpf(0.4f, 1.1f, skill), guard = through || m == MV_LOW_KICK ? 0 : t.guard, back = in > 9 ? (through ? 3.0f : 0.5f) : 0.05f; float r = rng.f() * (duck + guard + back);
  want = MV_NONE; string = -1; will.press = 0;
  if ((r -= duck) < 0) { press(KEY_SLIP, maxf(0, float(in - 9)) > 0 ? in - 9 : 0); return; }
  if ((r -= guard) < 0) { hold = in + 6 + rng.i(14); return; }
  retreat = in + 6; hold = 0;
}

// ---------------------------------------------------------------- his own ideas
void Brain::lead(const Versus& v) {
  const Fighter& x = v.f[me]; const Style& a = *v.style[me]; const Temper& t = TEMPER[v.card.style[me]]; const Glance& g = past(); const float d = v.gap();
  for (int i = 0; i < v.numEv; i++) if (v.ev[i].type == E_SLIPPED && v.ev[i].who == me && rng.f() < lerpf(0.35f, 0.95f, skill)) {      // it went over him: now
    const Move m = rng.f() < 0.5f * a.likes[MV_UPPER] ? MV_UPPER : rng.f() < 0.6f ? MV_RIGHT : MV_HOOK; throwIt(v, m, 4 + rng.i(4)); want = MV_NONE; string = -1; next = 20; return;
  }
  // The next blow of a combination goes in as the last one lands.
  if (string >= 0) {
    const Combo& c = a.combo[string];
    if (x.state == S_ATTACK && x.frame >= x.hitFrame - 1 && !will.press) {
      bool stopped = false; for (int i = 0; i < v.numEv; i++) if (v.ev[i].who == me && (v.ev[i].type == E_BLOCK || v.ev[i].type == E_WHIFF)) stopped = true;
      if (stopped && rng.f() < 0.5f + 0.3f * skill) string = -1;
      else if (x.frame == x.hitFrame) { if (stringAt >= c.n) string = -1; else throwIt(v, c.move[stringAt++], rng.i(int(lerpf(8, 3, skill)))); }
    }
    if (x.state == S_HIT || x.state == S_GUARD_HIT || (x.state == S_IDLE && x.frame > 20)) string = -1;
    return;
  }
  if (will.press || x.state == S_HIT || x.state == S_GUARD_HIT || x.state == S_SLIP || x.state == S_SHOVED || (x.state == S_ATTACK && x.frame < x.hitFrame + 3)) return;
  const bool helpless = g.state == S_SHOVED || (g.state == S_ATTACK && g.move != MV_NONE && g.move != MV_JAB && g.frame > g.hitFrame + 2) || (g.state == S_HIT && g.frame < 14);
  if (want != MV_NONE) {                                                                                       // walking in with something
    const float from = want == MV_SIGNATURE ? a.sig.reach + a.sig.travel * 0.85f : STRIKE[want].at + a.reach + STRIKE[want].step + 0.05f;
    if (d <= from + 0.02f) {
      if (want == MV_SIGNATURE) press(KEY_SIGNATURE); else { throwIt(v, want); if (string < 0 && stringAt < 0) { string = -1 - stringAt; string = string > 3 ? -1 : string; stringAt = 1; } }
      want = MV_NONE; hold = 0;
    } else if (next <= -90) { want = MV_NONE; next = 20; }
    else next--;
    return;
  }
  if (next > 0 && !(helpless && d < 1.9f && rng.f() < 0.05f + 0.12f * skill)) return;
  hold = 0; stringAt = 0; next = int(rng.range(0.6f, 1.5f) * lerpf(62, 34, skill) / t.push * lerpf(1.7f, 1, smoothstepf(0.10f, 0.50f, x.stamina)));
  if (v.heat[me] >= 1 && rng.f() < (helpless ? 0.8f : 0.25f)) { want = MV_SIGNATURE; return; }
  // His legs? Not when he is tired, and best when the other one is swinging, hiding or hurt.
  const float legs = a.likes[MV_NONE] * (x.stamina > 0.3f ? 1.0f : 0.15f) * (g.guard ? 2.0f : 1.0f) * (helpless ? 1.8f : 1.0f), chest = d < 1.05f ? 0.8f * a.likes[MV_KNEE] : 0.08f * a.likes[MV_KNEE];
  float all = legs + chest; for (int m = MV_JAB; m < MV_KNEE; m++) all += m == MV_UPPER ? 0 : a.likes[m];
  float r = rng.f() * all;
  if ((r -= legs) < 0) { press(KEY_SHOOT); if (d < 1.05f) retreat = 14, will.press = 0; return; }
  if ((r -= chest) < 0) { if (d < 0.95f) press(KEY_SHOOT); else { want = MV_JAB; stringAt = 0; } return; }
  Move m = MV_JAB; for (int i = MV_JAB; i < MV_KNEE; i++) if (i != MV_UPPER && (r -= a.likes[i]) < 0) { m = Move(i); break; }
  want = m; stringAt = 0; string = -1;
  // A combination, if one starts with this.
  if (rng.f() < lerpf(0.25f, 0.75f, skill)) { const int from = rng.i(4); for (int i = 0; i < 4; i++) { const int c = (from + i) & 3; if (a.combo[c].n && a.combo[c].move[0] == m) { stringAt = -1 - c; break; } } }
}

// ---------------------------------------------------------------- his feet
void Brain::walk(const Versus& v, Keys& k) {
  const Fighter &x = v.f[me], &h = v.f[1 - me]; const Temper& t = TEMPER[v.card.style[me]]; const vec3 to = normalize(flat(h.pos - x.pos)), side = rightOf(yawOf(to)); const float d = v.gap(), edge = length(x.pos);
  if (nowStep % 97 == 0 && rng.f() < 0.4f) circle = -circle;
  if (edge > CIRCLE - 1.1f && dot(x.pos, side) * float(circle) > 0) circle = -circle;                          // never into the crowd
  const float range = t.range + (x.stamina < 0.3f ? 0.35f : 0); float in = clampf((d - range) * 2.0f, -0.8f, 1); float around = 0.55f;
  if (want != MV_NONE) { in = 1; around = 0.1f; }
  if (retreat > 0) { in = -1; around = 0.35f; }
  if (hold > 0) { in = minf(in, 0.1f); around = 0.3f; }
  vec3 m = to * in + side * (around * float(circle)); if (edge > CIRCLE - 0.9f) m -= x.pos * ((edge - CIRCLE + 0.9f) * 1.5f / edge);
  const float l = length(m); k.move = l > 1 ? m * (1 / l) : m;
}

// ---------------------------------------------------------------- holding on to each other
void Brain::hammer(Keys& k, u32 key) { if (--mash > 0) return; k.press |= key; mash = int(lerpf(20, 8, skill) * rng.range(0.75f, 1.3f)); }

void Brain::tied(const Versus& v, Keys& k) {
  const Fighter& x = v.f[me]; const bool mine = v.top == me; const Style& a = *v.style[me]; const State s = x.state; want = MV_NONE; string = -1; hold = 0; next = 25; const vec3 right = rightOf(v.anchorYaw);
  switch (s) {
    case P_SHOT: if (will.press && willIn-- <= 0) { k.press = will.press; will.press = 0; } break;           // the sprawl he had already decided on
    case P_STUFF: case P_CHOKE: if (mine || rng.f() < 0.6f) hammer(k, KEY_SHOOT); break;
    case P_CLINCH: {
      if (--mash > 0) break;
      mash = int(lerpf(26, 14, skill) * rng.range(0.7f, 1.4f)); const float knee = 1.2f * a.likes[MV_KNEE], lift = x.stamina > 0.35f ? 0.8f * a.likes[MV_NONE] : 0, fists = 1.2f, out = a.likes[MV_KNEE] + a.likes[MV_NONE] > 1.4f ? 0.4f : 1.8f; float r = rng.f() * (knee + lift + fists + out);
      if ((r -= knee) < 0) k.press = KEY_KICK; else if ((r -= lift) < 0) k.press = KEY_SHOOT; else if ((r -= fists) < 0) k.press = rng.i(2) ? KEY_LEFT : KEY_RIGHT; else { k.press = KEY_SLIP; }
      break;
    }
    case P_SLAM: if (!mine) { if (x.frame == 0) grab = 0; if (!grab && x.frame >= late) { grab = 1; if (rng.f() < lerpf(0.3f, 0.85f, skill)) k.press = KEY_SHOOT; } } break;
    case P_MOUNT: case P_REST: case P_ELBOW:
      lean = 0;
      if (mine) {
        if (--mash > 0 || s == P_ELBOW) break;
        if (x.balance < lerpf(0.15f, 0.5f, skill) && s == P_MOUNT && rng.f() < 0.7f) { k.press = KEY_SHOOT; mash = 45 + rng.i(30); break; }                       // lie on him a moment
        k.press = v.elbowSide < 0 ? KEY_RIGHT : KEY_LEFT; mash = int(lerpf(34, 20, skill) * rng.range(0.7f, 1.6f));
      } else {
        k.guard = (nowStep / 40) % 3 != 0 || skill > 0.7f;
        if (v.prompt[me] == PR_BUCK && v.promptAge[me] > late / 2 && rng.f() < lerpf(0.03f, 0.10f, skill)) { k.press = KEY_SHOOT; k.move = right * (rng.i(2) ? 1.0f : -1.0f); }
      }
      break;
    case P_BUCK:
      if (mine) { if (!lean && x.frame >= late + slack / 2) lean = rng.f() < lerpf(0.55f, 0.97f, skill) ? -x.dir : x.dir; k.move = right * float(lean); }
      else hammer(k, KEY_SHOOT);
      break;
    default: break;
  }
}

}  // namespace fight
