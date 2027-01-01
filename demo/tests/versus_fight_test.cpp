// Pretend Versus fights between all fourteen, checked at every step:  versus_fight_test [fights, 1500 if you don't say]
// Leaves with an error if anything breaks a rule: somebody jumps, stands inside the other man or outside the circle, a clip starts in the wrong place, a state lasts too long,
// a button does nothing, a hold goes on for ever, a signature move that nobody can stop, or a fight that can't be replayed. Whether it is fair is the business of versus_fight_balance.
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <initializer_list>
#include "fight/versus.h"
using namespace fight;

static int failures = 0;
static void fail(const char* what, const Versus& v, double a = 0, double b = 0) {
  if (++failures > 25) return;
  const Fighter &x = v.f[0], &y = v.f[1];
  printf("FAIL %s  (seed %u, round %d, tick %d, %s %s/%s %d, %s %s/%s %d)  %.3f %.3f\n", what, v.card.seed, v.round, v.tick, v.style[0]->id, stateName(x.state), moveName(x.move), x.frame, v.style[1]->id, stateName(y.state), moveName(y.move), y.frame, a, b);
}

// ---------------------------------------------------------------- the rules every step must keep
struct Row { State s; int length; float b0, t0, b1, t1; };                     // where bout.h says the clips start and end, along the anchor's +Z
static const Row ROWS[] = {
  {P_SHOT, F_SHOT, 0, SHOT_DIST, SHOT_DRIVE, SHOT_DRIVE}, {P_STUFF, F_STUFF, 0, SHOT_DIST, 0, CHOKE_DIST}, {P_CHOKE, 0, 0, CHOKE_DIST, 0, CHOKE_DIST},
  {P_CHOKE_OUT, F_CHOKE_OUT, 0, CHOKE_DIST, -0.35f, 1.25f}, {P_CHOKE_FINISH, F_CHOKE_FINISH, 0, CHOKE_DIST, 0, CHOKE_DIST},
  {P_CLINCH_IN, F_CLINCH_IN, 0, 0.95f, 0, CLINCH_DIST}, {P_CLINCH, 0, 0, CLINCH_DIST, 0, CLINCH_DIST}, {P_CLINCH_OUT, F_CLINCH_OUT, 0, CLINCH_DIST, -0.55f, 0.85f},
  {P_KNEE, F_KNEE, 0, CLINCH_DIST, 0, CLINCH_DIST}, {P_SLAM, F_SLAM, 0, CLINCH_DIST, SLAM_DRIVE, SLAM_DRIVE},
  {P_ELBOW, F_ELBOW}, {P_BUCK, F_BUCK}, {P_SAVE, F_SAVE}, {P_THROWN, F_THROWN, 0, 0, -0.55f, 0.55f}, {P_GETUP, F_GETUP, -0.55f, 0.55f, -GETUP_DIST, GETUP_DIST},
  {P_RELEASE, F_RELEASE}, {P_KO_GROUND, F_KO_GROUND},
};
static const Row* rowOf(State s) { for (const Row& r : ROWS) if (r.s == s) return &r; return nullptr; }
static bool standing(State s) { return !together(s) && s != S_DOWN && s != S_RISE && s != S_KO; }
static bool held(State s) { return s == P_STUFF || s == P_CHOKE || s == P_CLINCH_IN || s == P_CLINCH || s == P_KNEE; }       // on the feet, and somebody can't leave
static bool onGround(State s) { return s >= P_MOUNT && s <= P_SAVE; }

static bool follows(State a, State b) {                                         // may b come straight after a, for two men who hold on to each other?
  if (!together(a)) return !together(b) || b == P_SHOT || b == P_CLINCH_IN || b == P_SIGNATURE;
  switch (a) {
    case P_SHOT: return b == P_MOUNT || b == P_STUFF || b == P_GETUP;
    case P_STUFF: return b == P_CHOKE || b == P_CHOKE_OUT;
    case P_CHOKE: return b == P_CHOKE_OUT || b == P_CHOKE_FINISH;
    case P_CLINCH_IN: return b == P_CLINCH || b == P_CLINCH_OUT;
    case P_CLINCH: return b == P_CLINCH_OUT || b == P_KNEE || b == P_SLAM || b == S_IDLE || b == S_DOWN || b == S_KO;
    case P_KNEE: return b == P_CLINCH || b == P_CLINCH_OUT || b == S_IDLE || b == S_DOWN || b == S_KO;
    case P_SLAM: return b == P_CLINCH || b == P_MOUNT || b == P_GETUP;
    case P_SIGNATURE: return b == P_MOUNT || b == P_GETUP || b == S_IDLE || b == S_DOWN || b == S_RISE || b == S_KO;
    case P_CHOKE_OUT: case P_CLINCH_OUT: case P_GETUP: return b == S_IDLE || b == S_WIN;
    case P_MOUNT: case P_REST: return b == P_MOUNT || b == P_REST || b == P_ELBOW || b == P_BUCK || b == P_GETUP;
    case P_ELBOW: return b == P_MOUNT || b == P_ELBOW || b == P_BUCK || b == P_TAP || b == P_KO_GROUND || b == P_GETUP;
    case P_BUCK: return b == P_SAVE || b == P_THROWN || b == P_GETUP;
    case P_SAVE: return b == P_MOUNT || b == P_GETUP;
    case P_THROWN: return b == P_GETUP;
    case P_TAP: return b == P_RELEASE;
    default: return false;
  }
}

static int longest(const Versus& v, int i) {                                     // more frames than this in one state means something is stuck
  switch (v.f[i].state) {
    case S_IDLE: case S_WIN: return 1 << 30;
    case S_ATTACK: return 150; case S_SLIP: return 60; case S_GUARD_HIT: return 36; case S_HIT: return 72; case S_SHOVED: return 36; case S_TAUNT: return 132; case S_KO: return 151; case S_RISE: return RISE;
    case S_DOWN: return v.f[i].length ? v.f[i].length : 560;
    case P_CHOKE: return HOLD_MOST - F_STUFF; case P_CLINCH: return HOLD_MOST; case P_MOUNT: case P_REST: return 12 * HZ; case P_TAP: return F_TAP_LOOP;
    case P_SIGNATURE: return v.style[v.top]->sig.length;
    default: return rowOf(v.f[i].state) ? rowOf(v.f[i].state)->length : 0;
  }
}

struct Worst { float jump = 0, turn = 0, seam = 0, overlap = 0; int events = 0, hold = 0, ground = 0; };      // how smooth it all is at its worst
struct Watch { int hold = 0, ground = 0, apart = 999; };                                                       // frames held on the feet, on the ground, and since they let go

static bool sane(float x, float lo, float hi) { return std::isfinite(x) && x >= lo - 1e-4f && x <= hi + 1e-4f; }

static void check(const Versus& was, const Versus& v, Watch& n, Worst& w) {
  const bool fresh = v.clock > was.clock;                                        // a new round: everybody is back on his mark
  for (int i = 0; i < 2; i++) {
    const Fighter &x = v.f[i], &p = was.f[i]; const bool unseen = p.state == S_ATTACK && p.move == MV_SIGNATURE && v.style[i]->sig.vanish && p.frame < p.hitFrame;
    if (!sane(x.stamina, 0, 1) || !sane(x.head, 0, 1) || !sane(x.body, 0, 1) || !sane(x.balance, 0, 1) || !sane(x.breath, 0, 1) || !sane(v.hp[i], 0, 1) || !sane(v.heat[i], 0, 1)) fail("a fighter's numbers", v, i);
    if (!sane(x.pos.x, -5, 5) || !sane(x.pos.y, 0, 0) || !sane(x.pos.z, -5, 5) || !sane(x.yaw, -PI, PI) || !sane(length(x.vel), 0, unseen ? 12 : 6.5f)) fail("a fighter's place", v, i, length(x.vel));
    if (length(x.pos) > CIRCLE + 1e-3f) fail("left the circle", v, i, length(x.pos));
    if (x.frame < 0 || x.frame > longest(v, i) || (x.length && x.frame >= x.length)) fail("a state that lasts too long", v, i, x.frame);
    if (!fresh) {
      const float jump = length(x.pos - p.pos), turn = fabsf(wrapPi(x.yaw - p.yaw)); w.jump = maxf(w.jump, unseen ? 0 : jump); w.turn = maxf(w.turn, unseen ? 0 : turn);
      if (jump > (unseen ? 0.20f : 0.105f)) fail("a man jumped", v, i, jump);
      if (turn > (unseen ? 0.40f : together(x.state) ? 0.52f : 0.16f)) fail("a man spun round", v, i, turn);
    }
    if (v.hp[i] <= 0 && v.ending == END_NONE && x.state != P_TAP) fail("no health left and still fighting", v, i);
    if (v.hp[i] > was.hp[i] + 1e-4f && !fresh && was.f[i].state != S_DOWN && x.state != S_DOWN) fail("health out of nowhere", v, i, v.hp[i] - was.hp[i]);
    if (v.downs[i] < was.downs[i] || v.downs[i] > 3 || (v.downs[i] == 3 && v.ending == END_NONE)) fail("knockdowns counted wrong", v, i, v.downs[i]);
    if (x.guard && !(x.state == S_IDLE || x.state == S_GUARD_HIT || onGround(x.state))) fail("hands up in the middle of something else", v, i);
  }
  for (float x : {v.choke, v.peel, v.energy, v.up}) if (!sane(x, 0, 1)) fail("the fight's numbers", v, x);
  if (!sane(v.timeScale, 0.1f, 1) || !sane(v.mood, -1, 1) || !sane(v.clock, 0, VERSUS_CLOCK) || v.count < 0 || v.count > 10 || v.count > was.count + 1) fail("the fight's numbers", v, v.timeScale, v.mood);
  if (v.numEv >= 32) fail("too many events", v);
  w.events = v.numEv > w.events ? v.numEv : w.events;

  const Fighter &b = v.f[v.top], &t = v.f[1 - v.top]; const State s = b.state, old = was.f[v.top].state; const bool tied = together(s);
  if (tied != together(t.state) || (tied && (s != t.state || b.frame != t.frame || b.length != t.length || b.dir != t.dir))) fail("not tied up together", v);
  n.hold = held(s) ? n.hold + 1 : 0; n.ground = onGround(s) ? n.ground + 1 : 0; n.apart = tied ? 0 : n.apart + 1; w.hold = n.hold > w.hold ? n.hold : w.hold; w.ground = n.ground > w.ground ? n.ground : w.ground;
  if (n.hold > HOLD_MOST) fail("a hold that lasts longer than three seconds", v, n.hold);
  if (n.ground > 12 * HZ) fail("on the ground for ever", v, n.ground);
  if (standing(v.f[0].state) && standing(v.f[1].state)) {
    const float d = length(flat(b.pos - t.pos)), least = v.girth(0) + v.girth(1);
    if (d < least - 1e-3f && n.apart > 24) fail("standing inside each other", v, d, least);
    if (n.apart > 24) w.overlap = maxf(w.overlap, least - d);
  }
  if (v.f[0].state == S_DOWN && v.f[1].state == S_DOWN) fail("both on the ground", v);
  if (v.phase == PH_BREAK || was.phase == PH_BREAK || fresh) return;

  const bool entered = tied && (b.frame == 0 || s != old);
  if ((entered || (tied != together(old))) && !follows(old, s)) fail("a move that can't follow", v, old, s);
  if (!tied || v.phase != PH_FIGHT) return;
  const Row* r = rowOf(s); if (!r) return;
  if (b.length != r->length) fail("wrong length", v, b.length, r->length);
  const vec3 z = yawDir(v.anchorYaw); const float bz = dot(b.pos - v.anchor, z), tz = dot(t.pos - v.anchor, z);
  if (entered && !together(old)) w.seam = maxf(w.seam, maxf(fabsf(bz - r->b0), fabsf(tz - r->t0)));                        // the game has to blend this much away
  if (r->length && b.frame == r->length - 1 && (fabsf(bz - r->b1) > 0.03f || fabsf(tz - r->t1) > 0.03f)) fail("ends in the wrong place", v, bz - r->b1, tz - r->t1);
}

// ---------------------------------------------------------------- who is playing
// Somebody's little brother with the controller upside down: any button, any time, the stick anywhere.
struct Fumbler {
  Rng rng{1}; Keys held; int until = 0; float busy = 0.1f;
  Fumbler(u32 seed) : rng(seed * 977 + 3) { busy = rng.range(0.02f, 0.35f); }
  Keys play() {
    if (--until <= 0) { until = 5 + rng.i(50); held.move = rng.f() < 0.3f ? vec3{} : yawDir(rng.range(-PI, PI)) * rng.range(0.3f, 1); held.guard = rng.f() < 0.25f; held.low = rng.f() < 0.3f; }
    Keys k = held; if (rng.f() < busy) k.press = 1u << rng.i(8); if (rng.f() < 0.01f) k.press |= 1u << rng.i(8); return k;
  }
};

// A fingerprint of everything other people can see. (The bytes themselves hold padding.)
static u32 mix(u32 h, float x) { u32 v; memcpy(&v, &x, 4); return (h ^ v) * 16777619u; }
static u32 fingerprint(const Versus& v, u32 h = 1) {
  for (const Fighter& x : v.f) {
    for (int n : {int(x.state), int(x.move), x.frame, x.length}) h = mix(h, float(n));
    for (float n : {x.pos.x, x.pos.z, x.vel.x, x.vel.z, x.yaw, x.stamina, x.head, x.body, x.balance, x.breath}) h = mix(h, n);
  }
  for (int i = 0; i < 2; i++) for (float n : {v.hp[i], v.heat[i], float(v.downs[i]), float(v.points[i]), float(v.prompt[i])}) h = mix(h, n);
  for (int n : {int(v.phase), int(v.ending), v.winner, v.round, v.numEv, v.count, v.top}) h = mix(h, float(n));
  for (float n : {v.clock, v.anchor.x, v.anchor.z, v.timeScale, v.choke, v.peel, v.energy, v.mood, v.up}) h = mix(h, n);
  return h;
}

// ---------------------------------------------------------------- does he do what he is told?
// Press a button now. While it is remembered he must never stand there free without doing it, unless something bigger happens to him first; and in a hold something has to answer.
static bool obeys(Versus v, int who, u32 button, const Keys& how) {
  const State s = v.f[who].state; const bool tied = together(s); Keys k = how; k.press = button; int idle = 0;
  if ((button & KEY_SIGNATURE) && (v.heat[who] < 1 || tied)) return true;                                          // the bar on the screen says why
  for (int i = 0; i < (tied ? 40 : 12) && v.phase == PH_FIGHT && v.ending == END_NONE; i++) {
    v.step(who ? Keys{} : k, who ? k : Keys{}); k.press = 0; const Fighter& x = v.f[who];
    for (int e = 0; e < v.numEv; e++) if (v.ev[e].who == who && (v.ev[e].type == E_PEEL || v.ev[e].type == E_SQUEEZE || v.ev[e].type == E_SWING || v.ev[e].type == E_BUCK || v.ev[e].type == E_STUFFED)) return true;
    if (tied != together(x.state) || (tied && x.state != s) || v.man[who].sprawl > 0) return true;                 // he has his hips ready
    if (x.state == S_DOWN || x.state == S_RISE || x.state == S_KO || x.state == S_HIT || x.state == S_GUARD_HIT || x.state == S_SHOVED) return true;
    if (!tied && x.frame <= i && (x.state == S_ATTACK || x.state == S_SLIP || x.state == S_TAUNT)) return true;
    idle += x.state == S_IDLE;
  }
  if (v.phase != PH_FIGHT || v.ending != END_NONE) return true;                                                    // the bell
  if (tied) return s != P_CHOKE && s != P_CLINCH && s != P_MOUNT && s != P_REST;                                  // in the middle of being thrown about there is nothing to do; everywhere else there is
  return idle < 2 || (button == KEY_SHOOT && dot(v.f[who].vel, v.f[1 - who].pos - v.f[who].pos) > 0) || v.f[1 - who].state == S_ATTACK;
}

// ---------------------------------------------------------------- can it be stopped?
// Both men stand `away` apart, one of them lets his signature move go, and the other does one thing about it a third of a second later. True if it doesn't hurt him much.
enum Answer { NOTHING, GUARD, SLIP_IT, STEP_BACK, SPRAWL, HIT_FIRST, SIDEWAYS, ANSWERS };
static const char* const ANSWER[] = {"nothing", "guard", "slip", "step back", "sprawl", "hit first", "sideways"};
static bool stops(int style, int other, Answer how, float away, u32 seed, int after) {
  Card c; c.style[0] = style; c.style[1] = other; c.seed = seed; Versus v; v.begin(c); v.f[0].pos = {0, 0, -away * 0.5f}; v.f[1].pos = {0, 0, away * 0.5f}; v.heat[0] = 1; const float full = v.hp[1]; const Signature& s = v.style[0]->sig;
  for (int i = 0; i < 260; i++) {
    Keys a, b; if (i == 2) a.press = KEY_SIGNATURE;
    const vec3 off = normalize(flat(v.f[1].pos - v.f[0].pos)); const int late = i - 2 - after, slipAt = s.hit[0] - 9 > after ? s.hit[0] - 9 - after : 0;
    if (late >= 0) switch (how) {
      case GUARD: b.guard = true; break; case STEP_BACK: b.move = off; break; case SIDEWAYS: b.move = {off.z, 0, -off.x}; break;
      case SLIP_IT: if (late == slipAt) b.press = KEY_SLIP; break; case SPRAWL: if (late == slipAt) b.press = KEY_SHOOT; break; case HIT_FIRST: if (late == 0) { b.press = KEY_LEFT; b.move = off * -1.0f; } break; default: break;
    }
    v.step(a, b);
  }
  return full - v.hp[1] < s.damage * 0.45f && !v.downs[1] && !v.tally[0].takedowns;
}

// How long a man has to press Cross once the other one starts to go for his legs, in frames.
static int warning(int style, int other, u32 seed) {
  int last = -1;
  for (int at = 0; at < 60; at++) {
    Card c; c.style[0] = style; c.style[1] = other; c.seed = seed; Versus v; v.begin(c); v.f[0].pos = {0, 0, -0.7f}; v.f[1].pos = {0, 0, 0.7f}; int told = -1; bool stuffed = false;
    for (int i = 0; i < 120; i++) {
      Keys a, b; if (i == 1) a.press = KEY_SHOOT;
      if (told >= 0 && i - told == at) b.press = KEY_SHOOT;
      v.step(a, b);
      for (int e = 0; e < v.numEv; e++) { if (v.ev[e].type == E_TELL && told < 0) told = i; if (v.ev[e].type == E_STUFFED) stuffed = true; }
    }
    if (stuffed) last = at;
  }
  return last;
}

// The two who throw a man over their heads, from everywhere in the ring and in every direction: does he come down in front of the lot, not on its feet?
struct Throws { int thrown = 0; float landed = 0, lies = 0, swing = 0, step = 0; };                             // how many; and the worst of all: how far out he lands, how far out his feet lie, radians per second, metres per frame
static Throws throwsFrom(int style, u32 seed) {
  Throws t;
  for (float x = -4.5f; x <= 4.51f; x += 0.5f) for (float z = -4.5f; z <= 4.51f; z += 0.5f) for (int turn = 0; turn < 16; turn++) {
    const vec3 at = {x, 0, z}, dir = yawDir(float(turn) * PI / 8); if (length(at) > CIRCLE || length(at + dir * 1.1f) > CIRCLE) continue;
    Card c; const int who = turn & 1; c.style[who] = style; c.style[1 - who] = turn % kNumStyles; c.seed = seed + u32(turn); Versus v; v.begin(c); v.f[who].pos = at; v.f[1 - who].pos = at + dir * 1.1f; v.f[who].yaw = yawOf(dir); v.f[1 - who].yaw = wrapPi(yawOf(dir) + PI); v.heat[who] = 1;
    bool down = false;
    for (int i = 0; i < 200; i++) {
      Keys k[2]; if (i == 1) k[who].press = KEY_SIGNATURE;
      const Versus was = v; v.step(k[0], k[1]); if (v.f[who].state != P_SIGNATURE || was.f[who].state != P_SIGNATURE) { if (down) break; continue; }
      t.swing = maxf(t.swing, fabsf(wrapPi(v.anchorYaw - was.anchorYaw)) * HZ); for (int m = 0; m < 2; m++) t.step = maxf(t.step, length(v.f[m].pos - was.f[m].pos));
      for (int e = 0; e < v.numEv; e++) if (v.ev[e].type == E_LAND) { down = true; t.thrown++; t.landed = maxf(t.landed, length(flat(v.ev[e].pos))); t.lies = maxf(t.lies, length(flat(v.ev[e].pos) + yawDir(v.anchorYaw) * 0.6f)); }
    }
  }
  return t;
}

// A hail of blows, as fast as the buttons allow. From the moment the first one lands the other man does one thing and nothing else: how many more land before it helps him?
struct Thing { u32 key; bool at, low; };                                         // a button, with the stick at him, or to the body
static int hail(int style, int other, const Thing (&what)[3], bool handsUp, u32 seed) {
  Card c; c.style[0] = style; c.style[1] = other; c.seed = seed; Versus v; v.begin(c); int landed = -1, thrown = 0;
  for (int i = 0; i < 1100 && v.ending == END_NONE && v.f[1].state != S_DOWN; i++) {
    Keys k, l; const vec3 to = normalize(flat(v.f[1].pos - v.f[0].pos)); const Thing& t = what[thrown % 3]; if (v.gap() > 1.05f) k.move = to;
    if (v.gap() < 1.4f && i % 2 == 0) { k.press = t.key; k.low = t.low; k.move = t.at ? to : vec3{}; }
    if (landed >= 0 && handsUp) l.guard = true; else if (landed >= 0 && i % 5 == 0) l.press = i % 2 ? KEY_LEFT : KEY_RIGHT;
    v.step(k, l);
    for (int e = 0; e < v.numEv; e++) { const Event& x = v.ev[e]; thrown += x.type == E_SWING && x.who == 0; landed += x.type == E_HIT && x.who == 0; if (landed >= 0 && (x.type == E_BLOCK || (x.type == E_HIT && x.who == 1))) return landed; }
  }
  return landed;
}

struct Count { int fights = 0, ending[7] = {}; long steps = 0; double real = 0; int states[STATE_COUNT] = {}, events[(E_OVER + 1)] = {}, moves[MOVE_COUNT] = {}; Worst worst; double quiet = 0; };

static void fightOne(const Card& c, float one, float two, bool careful, Count& t) {                     // skill below 0: a fumbler
  Versus v, was; v.begin(c); Brain b[2]; b[0].begin(0, one, c.seed); b[1].begin(1, two, c.seed); Fumbler x(c.seed), y(c.seed + 5000); Watch n; double real = 0, heard = 0; Rng luck(c.seed * 31 + 7);
  while (v.phase != PH_OVER) {
    if (v.phase == PH_BREAK) v.nextRound();
    if (careful && v.tick % 59 == 7) { const int who = luck.i(2); const u32 button = 1u << luck.i(8); Keys how; how.guard = luck.i(2); how.low = luck.i(2); how.move = luck.i(3) ? yawDir(luck.range(-PI, PI)) : vec3{}; if (!obeys(v, who, button, how)) fail("a button that did nothing", v, who, button); }
    was = v; const Keys k[2] = {one < 0 ? x.play() : b[0].think(v), two < 0 ? y.play() : b[1].think(v)}; v.step(k[0], k[1]); t.steps++; real += 1.0 / HZ / double(v.timeScale); check(was, v, n, t.worst);
    for (const Fighter& f : v.f) { t.states[f.state]++; if (f.state == S_ATTACK && f.frame == f.hitFrame) t.moves[f.move]++; if (f.state == P_KNEE && f.frame == 14) t.moves[MV_KNEE]++; }
    for (int i = 0; i < v.numEv; i++) { t.events[v.ev[i].type]++; if (v.ev[i].type != E_SWING) { if (one >= 0 && two >= 0) t.quiet = fmax(t.quiet, real - heard); heard = real; } }
    if (v.tick > 60 * 60 * 12) { fail("a fight that never ends", v); break; }
  }
  t.fights++; t.ending[v.ending]++; t.real += real;
  if (v.ending == END_NONE) fail("no result", v);
  if ((v.winner < 0) != (v.ending == END_DRAW)) fail("no winner", v, v.winner);
  if (v.f[0].state == S_DOWN && v.hp[0] > 0 && v.ending != END_KO) fail("the bell rang over a man on the ground", v);
}

int main(int argc, char** argv) {
  const int n = argc > 1 ? atoi(argv[1]) : 1500; Count fair, wild;
  for (int i = 0; i < n; i++) {
    Card c; const int pair = i % (kNumStyles * kNumStyles); c.style[0] = pair / kNumStyles; c.style[1] = pair % kNumStyles; c.seed = u32(i + 1); if (i % 7 == 3) c.handicap[i & 1] = 0.6f; if (i % 11 == 5) c.rounds = 1;
    const float skill = float((i * 7) % 11) / 10, other = i % 3 ? skill : float((i * 3) % 11) / 10;
    if (i % 5 == 4) fightOne(c, i % 2 ? -1 : skill, i % 4 < 2 ? -1 : other, i < 400, wild); else fightOne(c, skill, other, i < 400, fair);
  }

  // The same seed and the same buttons give the same fight, and a copy taken at any moment plays on exactly like the original.
  for (u32 seed = 1; seed <= 60; seed++) {
    Card c; c.seed = seed; c.style[0] = int(seed) % kNumStyles; c.style[1] = int(seed / 3) % kNumStyles; Versus a, b, copy; a.begin(c); b.begin(c); Brain x[2], y[2], z[2]; for (int i = 0; i < 2; i++) { x[i].begin(i, 0.6f, seed); y[i].begin(i, 0.6f, seed); z[i] = x[i]; }
    const int when = 200 + int(seed * 7919 % 4000); bool copied = false; u32 rest = 1, again = 1;
    while (a.phase != PH_OVER) {
      if (a.phase == PH_BREAK) { a.nextRound(); b.nextRound(); }
      if (a.tick == when) { copy = a; z[0] = x[0]; z[1] = x[1]; copied = true; rest = 1; }
      Keys k0 = x[0].think(a), k1 = x[1].think(a); a.step(k0, k1); k0 = y[0].think(b); k1 = y[1].think(b); b.step(k0, k1); rest = fingerprint(a, rest);
      if (fingerprint(a) != fingerprint(b)) { fail("same buttons, different fight", a); break; }
    }
    while (copied && copy.phase != PH_OVER) { if (copy.phase == PH_BREAK) copy.nextRound(); const Keys k0 = z[0].think(copy), k1 = z[1].think(copy); copy.step(k0, k1); again = fingerprint(copy, again); }
    if (copied && rest != again) fail("a copy went its own way", copy);
  }

  printf("%-10s", "ending"); for (int i = 1; i < 7; i++) printf(" %s %.0f%%", endingName(Ending(i)), 100.0 * fair.ending[i] / fair.fights); printf("   %.0f s a fight, longest quiet %.1f s\n", fair.real / fair.fights, fair.quiet);
  for (const Count* t : {&fair, &wild}) printf("%-10s worst jump %.3f m, turn %.2f, seam %.2f m, overlap %.3f m, hold %.2f s, ground %.1f s, events %d\n", t == &fair ? "computers" : "fumblers", t->worst.jump, t->worst.turn, t->worst.seam, t->worst.overlap, t->worst.hold / 60.0, t->worst.ground / 60.0, t->worst.events);

  // Everything happens to somebody.
  for (int s = 0; s < STATE_COUNT; s++) if (n >= 1000 && !fair.states[s] && !wild.states[s] && s != S_WINDED && s != P_LATE) { failures++; printf("NEVER HAPPENED: %s\n", stateName(State(s))); }
  for (int m = MV_JAB; m < MOVE_COUNT; m++) if (n >= 1000 && !fair.moves[m] && m != MV_PAW && m != MV_WIDE_RIGHT) { failures++; printf("NEVER THROWN: %s\n", moveName(Move(m))); }
  for (int e = 0; e < (E_OVER + 1); e++) if (n >= 1000 && !fair.events[e] && e != E_READ && e != E_LAUGH && e != E_WINDED && e != E_LATE) { failures++; printf("NEVER HEARD: %s\n", eventName(Ev(e))); }
  for (int i = 1; i < 7; i++) if (n >= 1000 && !fair.ending[i]) { failures++; printf("NEVER ENDED: %s\n", endingName(Ending(i))); }

  // Is there an answer to everything? A third of a second is what a person needs.
  int least = 99, most = 0; for (int a = 0; a < kNumStyles; a++) for (int b = 0; b < kNumStyles; b++) { const int w = warning(a, b, u32(a * 14 + b + 1)); least = w < least ? w : least; most = w > most ? w : most; }
  printf("%-10s a takedown can be stuffed until %.2f to %.2f s after he drops\n", "sprawl", least / 60.0, most / 60.0); if (least < 20 || most > 30) { failures++; printf("OUT OF RANGE the sprawl's window\n"); }
  for (int a = 0; a < kNumStyles; a++) for (int near = 0; near < 2; near++) {
    const Signature& s = kStyles[a].sig; const float from = near ? 1.25f : s.reach * 0.93f + s.travel * 0.7f; int ways = 0; printf("%-10s %-14s from %.2f m:", near ? "" : kStyles[a].id, near ? "" : s.name, double(from));
    for (int w = NOTHING; w < ANSWERS; w++) {
      int ok = 0; for (int b = 0; b < kNumStyles; b++) for (u32 i = 0; i < 4; i++) ok += stops(a, b, Answer(w), from, i * 14 + u32(b) + 1, 18);
      const int part = ok * 100 / (kNumStyles * 4); printf(" %s %d%%", ANSWER[w], part); ways += w && part >= 60; if (!w && part > 15) { failures++; printf(" (MISSES A MAN WHO STANDS STILL)"); }
    }
    printf("\n"); if (ways < 1) { failures++; printf("NOBODY CAN STOP %s\n", s.name); }
  }
  for (int a = 0; a < kNumStyles; a++) if (kStyles[a].sig.grabs && kStyles[a].sig.sting != STING_SHOT) {
    const Throws t = throwsFrom(a, 1); const bool good = t.thrown > 1000 && t.lies < CIRCLE && t.swing < 2.3f && t.step < 0.105f; failures += !good;
    printf("%-10s %-14s thrown %d times from everywhere: lands at most %.2f m from the middle, lies out to %.2f m; turns %.2f a second, moves %.3f m a frame%s\n", kStyles[a].id, kStyles[a].sig.name, t.thrown, double(t.landed), double(t.lies), double(t.swing), double(t.step), good ? "" : " (AMONG THE FRONT ROW, OR A JUMP)");
  }
  // Nobody is nailed down by a hail of blows.
  static const Thing HAIL[][3] = {{{KEY_LEFT, false, false}, {KEY_LEFT, false, false}, {KEY_LEFT, false, false}}, {{KEY_LEFT, false, false}, {KEY_RIGHT, false, false}, {KEY_LEFT, false, false}}, {{KEY_LEFT, true, false}, {KEY_LEFT, true, false}, {KEY_LEFT, true, false}},
                                  {{KEY_LEFT, false, true}, {KEY_RIGHT, false, true}, {KEY_LEFT, false, true}}, {{KEY_LEFT, false, true}, {KEY_LEFT, true, false}, {KEY_RIGHT, false, false}}, {{KEY_RIGHT, true, false}, {KEY_RIGHT, true, false}, {KEY_RIGHT, true, false}}};
  int out[2] = {}; for (int a = 0; a < kNumStyles; a++) for (int b = 0; b < kNumStyles; b++) for (const auto& what : HAIL) for (int up = 0; up < 2; up++) { const int more = hail(a, b, what, up, u32(a * 14 + b + 1)); out[up] = more > out[up] ? more : out[up]; }
  const bool free = out[1] <= 4 && out[0] <= 10; failures += !free; printf("%-10s hands up, and at most %d more land before he has them on his arms; hitting back, at most %d before his own lands%s\n", "a hail", out[1], out[0], free ? "" : " (NAILED DOWN)");
  printf("%d fights, %ld steps checked. %s\n", fair.fights + wild.fights, fair.steps + wild.steps, failures ? "SOMETHING IS WRONG" : "all good");
  return failures ? 1 : 0;
}
