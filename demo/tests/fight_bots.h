// Pretend players for the fight tests, from somebody who has put the controller down to somebody who never misses.
// They see and hear the fight late, as people do. Reactions are in real seconds, so slow motion really does help them.
#pragma once
#include "fight/fight.h"

enum Style { PLAYS, IDLES, MASHES, REPEATS, DANCES };     // REPEATS: found one button and never lets it go. DANCES: walks round him all night and never touches him

struct Skill {
  const char* name;
  float react, spread;             // seconds from seeing or hearing something to pressing the button
  float hears;                     // chance of catching a tell at full loudness
  float fumbles;                   // chance of pressing the wrong button when it matters
  float follows, counters;         // after making him miss: chance of shooting, chance of throwing the right hand
  float early;                     // shots thrown at nothing, per minute
  float jabs, rights;              // thrown per second when he is near enough
  float mash;                      // presses per second when it's time to mash
  float leans;                     // chance of leaning the right way under a buck
  float elbows;                    // per second when on top
  float letsGo;                    // chance of stopping when he taps
  float circles, backs, stands;    // how he spends his feet: shares of the time, the rest is walking in
  float guards;                    // chance of covering up for a moment when Truck is near
  float obeys;                     // chance of doing what a prompt says
  float learns;                    // how much every tell so far improves the next one
  Style style = PLAYS;
  u32 button = 0, thenButton = 0;  // for REPEATS; none at all means both hands up and nothing else
};

//                                  react spread hears fumble follow count early  jabs right  mash lean  elbow letgo  circ back stand  guard obeys learns
constexpr Skill BEGINNER_BOT = {"beginner", .43f, .12f, .48f, .19f, .48f, .15f, 1.0f, .45f, .16f, 6.1f, .64f, 1.9f, .75f, .35f, .25f, .25f, .22f, .60f, .045f};
constexpr Skill AVERAGE_BOT  = {"average",  .30f, .07f, .60f, .14f, .66f, .18f, 0.8f, .60f, .16f, 6.4f, .74f, 1.8f, .92f, .50f, .15f, .18f, .18f, .85f, .030f};
constexpr Skill GOOD_BOT     = {"good",     .25f, .045f,.90f, .04f, .85f, .12f, 0.2f, .70f, .18f, 7.5f, .95f, 1.5f, .99f, .62f, .10f, .10f, .12f, .97f, .020f};
constexpr Skill PERFECT_BOT  = {"perfect",  .20f, .000f,1.00f, .00f, 1.0f, .00f, 0.0f, .80f, .10f, 9.0f, 1.0f, 1.35f, 1.00f, .80f, .05f, .02f, .05f, 1.00f, .000f};
// Good, but he would rather box than go for the legs; and a man who sticks him, moves, slips, and never takes a risk.
constexpr Skill BOXER_BOT    = {"boxer",    .26f, .050f,.85f, .05f, 0.0f, 1.0f, 0.0f, 1.00f, .22f, 7.0f, .80f, 1.6f, .98f, .62f, .12f, .10f, .12f, .10f, .020f};
constexpr Skill CAREFUL_BOT  = {"careful",  .26f, .050f,.92f, .03f, 0.0f, 0.0f, 0.0f, .55f, .00f, 7.0f, .80f, 1.6f, .98f, .85f, .08f, .02f, .15f, .10f, .020f};

// People who don't play, and an average player who thinks he has found a trick.
constexpr Skill oddOne(const char* name, Style style, u32 button = 0, u32 thenButton = 0) {
  Skill s = AVERAGE_BOT; s.name = name; s.style = style; s.button = button; s.thenButton = thenButton; return s;
}
constexpr Skill IDLE_BOT = oddOne("idle", IDLES), MASHER_BOT = oddOne("masher", MASHES), DANCER_BOT = oddOne("only dances", DANCES);
constexpr Skill TRICKS[] = {
  oddOne("only guards", REPEATS), oddOne("only jabs", REPEATS, fight::PRESS_JAB), oddOne("only rights", REPEATS, fight::PRESS_RIGHT), oddOne("only shoots", REPEATS, fight::PRESS_SHOOT),
  oddOne("slips, slips", REPEATS, fight::PRESS_SLIP), oddOne("slips, shoots", REPEATS, fight::PRESS_SLIP, fight::PRESS_SHOOT), oddOne("jabs, shoots", REPEATS, fight::PRESS_JAB, fight::PRESS_SHOOT),
};

class Bot {
 public:
  Bot(const Skill& skill, u32 seed) : k(skill), rng(seed * 7919u + 17u) {}
  double now = 0;                  // real seconds since the bell

  fight::Input play(const fight::Fight& f) {
    using namespace fight;
    const double dt = double(1.0f / HZ) / double(f.timeScale); now += dt;
    Input in; if (k.style == IDLES) return in;
    if (k.style == MASHES) return mash(f, float(dt));
    const Fighter &b = f.f[BOONE], &t = f.f[TRUCK]; const vec3 to = normalize(flat(t.pos - b.pos)), right{-to.z, 0, to.x}; const float d = length(flat(t.pos - b.pos));

    for (int i = 0; i < f.numEv; i++) notice(f, f.ev[i]);
    if (f.prompt != lastPrompt) { lastPrompt = f.prompt; obeying = chance(k.obeys); }
    for (Later& l : later) if (l.press && now >= l.at) { in.press |= l.press; l.press = 0; }

    if (together(b.state)) { onTheGround(f, in, float(dt), right); return in; }
    onTop = false;
    if (k.style == REPEATS) { repeat(f, in, to, d); return in; }
    if (k.style == DANCES) {
      in.move = normalize(right + to * clampf(d - 2.1f, -1, 1)); if (length(b.pos) > 3.7f) in.move = normalize(in.move - b.pos * 0.3f);
      return in;
    }

    // Feet
    if (now >= stepUntil) {
      const float r = rng.f(); const bool told = obeying && f.prompt == PR_CIRCLE;
      feet = told || r < k.circles ? (told || chance(0.72f) ? CIRCLE_RIGHT : CIRCLE_LEFT) : r < k.circles + k.backs ? BACK : r < k.circles + k.backs + k.stands ? STAND : IN;
      stepUntil = now + rng.range(0.5f, 1.6f); hold = d < 2.0f && chance(k.guards);
    }
    vec3 m;
    if (feet == CIRCLE_RIGHT) m = right; else if (feet == CIRCLE_LEFT) m = right * -1.0f; else if (feet == BACK) m = to * -1.0f; else if (feet == IN) m = to;
    if (feet != STAND && feet != BACK) { if (d < 1.15f) m += to * -0.6f; else if (d > 1.9f) m += to * 0.8f; }
    if (feet == BACK && (d > 2.2f || length(b.pos) > 3.9f)) m = right;
    const float l = length(m); in.move = l > 1 ? m * (1 / l) : m;

    // Hands
    in.guard = (hold && d < 2.0f) || (obeying && f.prompt == PR_GUARD && now > guardFrom);
    if (f.prompt == PR_GUARD && f.promptAge == 0) guardFrom = now + reaction();
    if (busyUntil > now) return in;                                       // waiting to slip or shoot: no jabbing
    const float rate = f.prompt == PR_JAB && obeying ? maxf(1.4f, k.jabs) : k.jabs;
    if (d < 1.55f && !in.guard && chance(rate * float(dt))) in.press |= PRESS_JAB, wantRight = chance(0.25f) ? now + 0.18 : 0;
    if (d < 1.45f && !in.guard && chance(k.rights * float(dt))) in.press |= PRESS_RIGHT;
    if (wantRight > 0 && now >= wantRight) { in.press |= PRESS_RIGHT; wantRight = 0; }
    if (d < 2.4f && chance(k.early / 60 * float(dt))) in.press |= PRESS_SHOOT;
    return in;
  }

 private:
  enum Feet { CIRCLE_RIGHT, CIRCLE_LEFT, BACK, STAND, IN };
  struct Later { double at = 0; u32 press = 0; };
  Skill k; Rng rng;
  Later later[6]; double stepUntil = 0, busyUntil = 0, guardFrom = 0, wantRight = 0, leanFrom = 0, leanUntil = 0, nextPress = 0, stickUntil = 0;
  Feet feet = STAND; bool hold = false, obeying = true, onTop = false, stopped = false, alternate = true, second = false;
  int leanSide = 0, side = -1, tells = 0, rides = 0; float fingers = 1; vec3 wander; fight::Prompt lastPrompt = fight::PR_NONE;

  bool chance(float p) { return rng.f() < p; }
  float reaction() { return maxf(0.17f, k.react + k.spread * 1.7f * (rng.f() + rng.f() + rng.f() - 1.5f)); }
  void plan(double at, u32 press) { for (Later& l : later) if (!l.press) { l = {at, press}; return; } }

  void notice(const fight::Fight& f, const fight::Event& e) {
    using namespace fight;
    if (k.style != PLAYS && !together(f.f[BOONE].state)) return;                                                 // a trick is a trick: he isn't listening for anything
    if (e.type == E_READ && chance(k.hears)) { busyUntil = now + 1.1; hold = false; }                            // the lot goes quiet: stop swinging and listen
    if (e.type == E_TELL) {
      tells++; const float help = f.prompt == PR_SLIP ? 0.20f : f.prompt == PR_LISTEN ? 0.10f : 0;
      if (!chance(minf(0.99f, k.hears * (0.55f + 0.45f * e.power) + help + k.learns * float(tells)))) return;
      const double at = now + double(reaction()); busyUntil = now + 1.5; hold = false;
      plan(at, chance(k.fumbles) ? (chance(0.4f) ? PRESS_JAB : chance(0.5f) ? PRESS_SHOOT : PRESS_RIGHT) : PRESS_SLIP);
    }
    if (e.type == E_SLIPPED || (e.type == E_WHIFF && e.who == TRUCK && e.move == MV_WIDE_RIGHT)) {
      const float r = rng.f(), told = f.prompt == PR_SHOOT ? 0.15f : 0; const double at = now + double(reaction());
      if (r < k.follows + told) plan(at, PRESS_SHOOT); else if (r < k.follows + told + k.counters) plan(at, PRESS_RIGHT);
      busyUntil = at + 0.1;
    }
    if (e.type == E_BUCK) {
      leanFrom = now + double(reaction()) + 0.10; leanUntil = leanFrom + 0.55; leanSide = chance(k.leans * minf(1, 0.72f + 0.07f * float(rides++))) ? -e.dir : chance(0.5f) ? e.dir : 0;
    }
    if (e.type == E_CHOKE) k.early *= 0.4f;                                    // once is enough to learn not to shoot at nothing
    if (e.type == E_MOUNT) { stopped = false; onTop = true; nextPress = now + double(reaction()) + 0.3; alternate = chance(0.35f + 0.6f * k.leans); }
  }

  void onTheGround(const fight::Fight& f, fight::Input& in, float dt, vec3) {
    using namespace fight;
    const vec3 right{-cosf(f.anchorYaw), 0, sinf(f.anchorYaw)}, fwd = yawDir(f.anchorYaw); const State s = f.f[BOONE].state; const float every = 1 / k.mash;
    if (s == P_STUFF && f.f[BOONE].frame == 0) { nextPress = now + double(reaction()) + 0.25; fingers = rng.range(0.78f, 1.22f); }
    if (s == P_STUFF || s == P_CHOKE) {
      if (now >= nextPress) { in.press |= chance(0.92f) ? PRESS_SHOOT : PRESS_JAB; nextPress = now + double(every * rng.range(0.7f, 1.3f) / fingers); }
      return;
    }
    if (s == P_CLINCH) {
      in.move = chance(k.obeys) ? fwd * -1.0f : right;
      if (now >= nextPress) { in.press |= PRESS_JAB; nextPress = now + double(every * rng.range(0.8f, 1.6f)); }
      return;
    }
    if (s == P_SHOT && f.f[BOONE].frame == F_SHOT_LAND + 14 && chance(k.obeys)) in.press |= PRESS_SHOOT;
    if (now >= leanFrom && now < leanUntil && leanSide) { in.move = right * float(leanSide); }
    if (s == P_TAP && f.f[BOONE].frame == 0) stopped = chance(k.letsGo);
    const bool working = s == P_MOUNT || s == P_REST || s == P_ELBOW || (s == P_TAP && !stopped);
    if (!working || now < nextPress) return;
    if (s == P_MOUNT && f.base < 0.3f && k.leans > 0.7f && chance(0.6f)) { in.press |= PRESS_SHOOT; nextPress = now + 0.9; return; }
    in.press |= side < 0 ? PRESS_JAB : PRESS_RIGHT; if (alternate || chance(0.3f)) side = -side;
    nextPress = now + double(rng.range(0.8f, 1.2f) / k.elbows);
  }

  // Walk up to him and press the same thing again and again.
  void repeat(const fight::Fight& f, fight::Input& in, vec3 to, float d) {
    if (d > 1.25f) in.move = to;
    in.guard = !k.button; if (!k.button || now < nextPress) return;
    in.press |= second && k.thenButton ? k.thenButton : k.button; second = !second; nextPress = now + double(rng.range(0.30f, 0.45f));
  }

  fight::Input mash(const fight::Fight& f, float dt) {
    using namespace fight; Input in;
    if (now >= stickUntil) { const float a = rng.range(0, TAU); wander = chance(0.25f) ? vec3{} : vec3{sinf(a), 0, cosf(a)}; stickUntil = now + rng.range(0.15f, 0.7f); hold = chance(0.12f); }
    in.move = wander; in.guard = hold;
    if (chance(7 * dt)) { const u32 b[] = {PRESS_JAB, PRESS_RIGHT, PRESS_SLIP, PRESS_SHOOT}; in.press = b[rng.i(4)]; }
    return in;
  }
};

constexpr const Skill* ALL_BOTS[] = {&IDLE_BOT, &MASHER_BOT, &BEGINNER_BOT, &AVERAGE_BOT, &GOOD_BOT, &PERFECT_BOT, &BOXER_BOT, &CAREFUL_BOT, &DANCER_BOT};
