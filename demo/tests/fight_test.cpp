// Thousands of pretend fights, checked at every step:  fight_test [fights per bot] [--table]
// Leaves with an error if anything breaks a rule, if a fight can't be replayed, or if the fight has become too easy or too hard.
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <initializer_list>
#include "fight_bots.h"
using namespace fight;

static int failures = 0;
static void fail(const char* what, u32 seed, const Fight& f, double a = 0, double b = 0) {
  if (++failures <= 25) printf("FAIL %s  (seed %u, round %d, tick %d, Boone %s %d, Truck %s %d)  %.3f %.3f\n", what, seed, f.round, f.tick, stateName(f.f[0].state), f.f[0].frame, stateName(f.f[1].state), f.f[1].frame, a, b);
}

// ---------------------------------------------------------------- the rules every step must keep
struct Row { State s; int length; float b0, t0, b1, t1; };                     // where the header says the clips start and end, along the anchor's +Z
static const Row ROWS[] = {
  {P_SHOT, F_SHOT, 0, SHOT_DIST, SHOT_DRIVE, SHOT_DRIVE}, {P_STUFF, F_STUFF, 0, SHOT_DIST, 0, CHOKE_DIST}, {P_CHOKE, 0, 0, CHOKE_DIST, 0, CHOKE_DIST},
  {P_CHOKE_OUT, F_CHOKE_OUT, 0, CHOKE_DIST, -0.35f, 1.25f}, {P_CHOKE_FINISH, F_CHOKE_FINISH, 0, CHOKE_DIST, 0, CHOKE_DIST},
  {P_CLINCH_IN, F_CLINCH_IN, 0, 0.95f, 0, CLINCH_DIST}, {P_CLINCH, 0, 0, CLINCH_DIST, 0, CLINCH_DIST}, {P_CLINCH_OUT, F_CLINCH_OUT, 0, CLINCH_DIST, -0.55f, 0.85f},
  {P_ELBOW, F_ELBOW}, {P_BUCK, F_BUCK}, {P_SAVE, F_SAVE}, {P_THROWN, F_THROWN, 0, 0, -0.55f, 0.55f}, {P_GETUP, F_GETUP, -0.55f, 0.55f, -GETUP_DIST, GETUP_DIST},
  {P_RELEASE, F_RELEASE}, {P_LATE, F_LATE}, {P_KO_GROUND, F_KO_GROUND},
};
static const Row* rowOf(State s) { for (const Row& r : ROWS) if (r.s == s) return &r; return nullptr; }

static bool follows(State a, State b) {                                         // may b come straight after a?
  if (!together(a)) return !together(b) || b == P_SHOT || b == P_STUFF || b == P_CLINCH_IN;
  switch (a) {
    case P_SHOT: return b == P_MOUNT;
    case P_STUFF: return b == P_CHOKE;
    case P_CHOKE: return b == P_CHOKE_OUT || b == P_CHOKE_FINISH;
    case P_CLINCH_IN: return b == P_CLINCH;
    case P_CLINCH: return b == P_CLINCH_OUT;
    case P_CHOKE_OUT: case P_CLINCH_OUT: case P_GETUP: return b == S_IDLE;
    case P_MOUNT: case P_REST: return b == P_MOUNT || b == P_REST || b == P_ELBOW || b == P_BUCK;
    case P_ELBOW: return b == P_MOUNT || b == P_ELBOW || b == P_BUCK || b == P_TAP || b == P_KO_GROUND;
    case P_BUCK: return b == P_SAVE || b == P_THROWN;
    case P_SAVE: return b == P_MOUNT;
    case P_THROWN: return b == P_GETUP;
    case P_TAP: return b == P_RELEASE || b == P_LATE;
    default: return false;
  }
}

static int longest(State s) {                                                    // more frames than this in one state means something is stuck
  switch (s) {
    case S_IDLE: return 1 << 30;
    case S_ATTACK: return 125; case S_SLIP: return 80; case S_GUARD_HIT: return 36; case S_HIT: return 72; case S_SHOVED: return 36;
    case S_TAUNT: return 84; case S_WINDED: return 120; case S_KO: return 151;
    case P_CHOKE: return 600; case P_CLINCH: return 331; case P_MOUNT: case P_REST: return 320; case P_TAP: return 82;
    default: return rowOf(s) ? rowOf(s)->length : 0;
  }
}

struct Worst { float jump = 0, turn = 0, seam = 0; int events = 0; };             // how smooth it all is at its worst

static bool sane(float x, float lo, float hi) { return std::isfinite(x) && x >= lo - 1e-4f && x <= hi + 1e-4f; }

static void check(const Fight& was, const Fight& f, u32 seed, Worst& w) {
  for (int i = 0; i < 2; i++) {
    const Fighter &x = f.f[i], &p = was.f[i];
    if (!sane(x.stamina, 0, 1) || !sane(x.head, 0, 1) || !sane(x.body, 0, 1) || !sane(x.balance, 0, 1) || !sane(x.breath, 0, 1)) fail("a fighter's numbers", seed, f, i);
    if (!sane(x.pos.x, -5, 5) || !sane(x.pos.y, 0, 0) || !sane(x.pos.z, -5, 5) || !sane(x.yaw, -PI, PI) || !sane(length(x.vel), 0, 6)) fail("a fighter's place", seed, f, i);
    if (length(x.pos) > CIRCLE + 1e-3f) fail("left the circle", seed, f, i, length(x.pos));
    if (x.frame < 0 || x.frame > longest(x.state) || (x.length && x.frame >= x.length)) fail("a state that lasts too long", seed, f, i, x.frame);
    w.jump = maxf(w.jump, length(x.pos - p.pos));
    if (length(x.pos - p.pos) > 0.105f && !(f.clock > was.clock)) fail("a man jumped", seed, f, i, length(x.pos - p.pos));
    if (together(x.state) == together(p.state)) w.turn = maxf(w.turn, fabsf(wrapPi(x.yaw - p.yaw)));
  }
  if (!sane(f.read, 0, 1) || !sane(f.timeScale, 0.2f, 1) || !sane(f.base, 0, 1) || !sane(f.choke, 0, 1) || !sane(f.energy, 0, 1) || !sane(f.mood, -1, 1) || !sane(f.clock, 0, ROUND_SECONDS)) fail("the fight's numbers", seed, f);
  if (f.numEv >= 32) fail("too many events", seed, f); w.events = f.numEv > w.events ? f.numEv : w.events;

  const Fighter &b = f.f[BOONE], &t = f.f[TRUCK]; const State s = b.state, old = was.f[BOONE].state; const bool tied = together(s);
  if (tied != together(t.state) || (tied && (s != t.state || b.frame != t.frame || b.length != t.length || b.dir != t.dir))) fail("not tied up together", seed, f);
  if (!tied && length(flat(b.pos - t.pos)) < 0.66f - 1e-3f) fail("standing inside each other", seed, f, length(flat(b.pos - t.pos)));
  if (f.phase == PH_BREAK || was.phase == PH_BREAK) return;

  const bool entered = tied && b.frame == 0;
  if ((entered || (tied != together(old))) && !follows(old, s)) fail("a move that can't follow", seed, f, old, s);
  if (!tied || f.phase != PH_FIGHT) return;
  const Row* r = rowOf(s); if (r && b.length != r->length) fail("wrong length", seed, f, b.length, r->length);
  if (!r) return;
  const vec3 z = yawDir(f.anchorYaw); const float bz = dot(b.pos - f.anchor, z), tz = dot(t.pos - f.anchor, z);
  if (entered && !together(old)) w.seam = maxf(w.seam, maxf(fabsf(bz - r->b0), fabsf(tz - r->t0)));                        // the game has to blend this much away
  if (entered && !together(old) && fabsf((tz - bz) - (r->t0 - r->b0)) > 0.50f) fail("tied up from too far off", seed, f, tz - bz, r->t0 - r->b0);
  if (r->length && b.frame == r->length - 1 && (fabsf(bz - r->b1) > 0.03f || fabsf(tz - r->t1) > 0.03f)) fail("ends in the wrong place", seed, f, bz - r->b1, tz - r->t1);
}

// A fingerprint of everything other people can see. (The bytes themselves hold padding.)
static u32 mix(u32 h, float x) { u32 v; memcpy(&v, &x, 4); return (h ^ v) * 16777619u; }
static u32 print(const Fight& f, u32 h) {
  for (const Fighter& x : f.f) for (float v : {float(x.state), float(x.move), float(x.frame), float(x.length), x.pos.x, x.pos.z, x.vel.x, x.vel.z, x.yaw, x.stamina, x.head, x.body, x.balance, x.breath}) h = mix(h, v);
  for (float v : {float(f.phase), float(f.result), float(f.round), f.clock, f.anchor.x, f.anchor.z, f.read, f.timeScale, f.base, f.choke, f.energy, f.mood, float(f.prompt), float(f.numEv)}) h = mix(h, v);
  return h;
}

// ---------------------------------------------------------------- was that right hand fair?
// From the moment the back foot digs in, a man who does nothing but slip 0.28 s later must get away, whatever he was in the middle of.
static bool answerable(Fight f) {
  for (int i = 0; i < 90; i++) {
    Input in; if (i == 17) in.press = PRESS_SLIP;
    f.step(in);
    for (int e = 0; e < f.numEv; e++) if (f.ev[e].who == TRUCK && f.ev[e].move == MV_WIDE_RIGHT) { if (f.ev[e].type == E_HIT || f.ev[e].type == E_BLOCK) return false; }
    if (f.f[TRUCK].state != S_ATTACK) return true;
  }
  return true;
}

struct Tally {
  int fights = 0, wins = 0, result[7] = {}, miss[6] = {}, round[4] = {}, late = 0, tells = 0, heard = 0, unfair = 0, shots = 0, takedowns = 0, thrown = 0, chokes = 0, escapes = 0, stamina = 0, quiet = 0;
  double real = 0, longestQuiet = 0, longestFight = 0; Worst worst; long steps = 0;
};

static void fightOne(const Skill& k, Setup s, Tally& t, bool careful) {
  Fight f, was; f.begin(s); Bot bot(k, s.seed); double heardAt = 0; bool scripted = false, told = !s.teach;
  Rng luck(s.seed * 31 + 5); const Corner advice = Corner(luck.i(4));
  while (f.phase != PH_OVER) {
    if (f.phase == PH_BREAK) f.nextRound(advice);
    was = f; const Input in = bot.play(f); f.step(in); t.steps++;
    check(was, f, s.seed, t.worst);
    for (int i = 0; i < f.numEv; i++) {
      const Event& e = f.ev[i];
      if (e.type != E_SWING) { t.longestQuiet = fmax(t.longestQuiet, bot.now - heardAt); if (bot.now - heardAt > 8) t.quiet++; heardAt = bot.now; }
      if (e.type == E_TELL) { t.tells++; scripted = e.power < 0.3f; if (!scripted && careful && !answerable(f)) t.unfair++; }
      else if (scripted && e.who == TRUCK && e.move == MV_WIDE_RIGHT && e.type != E_SWING) { scripted = false; if (e.type != E_HIT && !together(f.f[BOONE].state)) fail("the one punch that has to land missed", s.seed, f); }
      if (e.type == E_CHOKE) t.chokes++;
      if (e.type == E_CHOKE_OUT) t.escapes++;
    }
    told |= f.prompt == PR_LISTEN || f.stats.takedowns > 0 || f.round > 1;
    if (f.tick > 60 * 60 * 12) { fail("a fight that never ends", s.seed, f); break; }
  }
  t.fights++; t.result[f.result]++; t.heard += f.stats.tellsHeard; t.shots += f.stats.shots; t.takedowns += f.stats.takedowns; t.thrown += f.stats.thrownOff; t.real += bot.now; t.longestFight = fmax(t.longestFight, bot.now); t.late += f.late;
  if (f.result == R_NONE) fail("no result", s.seed, f);
  if (!told && f.miss != MISS_EARLY_SHOT) fail("beaten before anybody told him to listen", s.seed, f);
  if (f.result < R_LOSE_KO) { t.wins++; t.round[f.round]++; } else t.miss[f.miss]++;
}

// The same seed and the same buttons give the same fight, and a copy taken at any moment plays on exactly like the original.
static void replays(u32 seed) {
  Setup s; s.seed = seed; const Skill& k = *ALL_BOTS[1 + seed % 7];
  Fight a, copy; a.begin(s); Bot bot(k, seed), botCopy = bot; u32 h1 = 1, h2 = 1; const int when = 200 + int(seed * 7919 % 4000); bool copied = false; Fight b; b.begin(s); Bot second(k, seed); u32 h3 = 1;
  while (a.phase != PH_OVER) {
    if (a.phase == PH_BREAK) { a.nextRound(C_MAKE_HIM_MISS); b.nextRound(C_MAKE_HIM_MISS); }
    if (a.tick == when) { copy = a; botCopy = bot; copied = true; h1 = h2 = 1; }
    a.step(bot.play(a)); h1 = print(a, h1); b.step(second.play(b)); h3 = print(b, h3);
    if (print(a, 1) != print(b, 1)) { fail("same buttons, different fight", seed, a); return; }
  }
  if (!copied) return;
  while (copy.phase != PH_OVER) { if (copy.phase == PH_BREAK) copy.nextRound(C_MAKE_HIM_MISS); copy.step(botCopy.play(copy)); h2 = print(copy, h2); }
  if (h1 != h2) fail("a copy went its own way", seed, copy);
}

static void row(const char* name, const Tally& t) {
  const double n = t.fights / 100.0;
  printf("%-14s %5.1f%% | tap %4.1f ko %4.1f dec %4.1f late %3.1f | ko %4.1f choke %4.1f dec %4.1f | R1 %4.1f R2 %4.1f R3 %4.1f | %4.1f min (max %4.1f) | heard %2.0f%% unfair %d | tells %.1f/min | shots %.1f land %2.0f%% thrown %2.0f%% | out of choke %2.0f%% | quiet %.1fs, over 8s %.2f\n", name, t.wins / n,
         t.result[R_WIN_TAP] / n, t.result[R_WIN_KO] / n, t.result[R_WIN_DECISION] / n, t.late / n, t.result[R_LOSE_KO] / n, t.result[R_LOSE_CHOKE] / n, t.result[R_LOSE_DECISION] / n,
         t.round[1] / n, t.round[2] / n, t.round[3] / n, t.real / t.fights / 60, t.longestFight / 60, 100.0 * t.heard / (t.tells ? t.tells : 1), t.unfair, t.tells / (t.real / 60), double(t.shots) / t.fights,
         100.0 * t.takedowns / (t.shots ? t.shots : 1), 100.0 * t.thrown / (t.takedowns ? t.takedowns : 1), 100.0 * t.escapes / (t.chokes ? t.chokes : 1), t.longestQuiet, double(t.quiet) / t.fights);
  printf("%-14s        | lost to:", ""); for (int i = 0; i < 6; i++) printf(" %s %.1f", missName(Miss(i)), t.miss[i] / n); printf("   | worst jump %.3f m, turn %.2f, seam %.2f m, events %d\n", t.worst.jump, t.worst.turn, t.worst.seam, t.worst.events);
}

static Tally many(const char* name, const Skill& k, int n, bool teach, bool tired, bool careful = true) {
  Tally t; for (int i = 0; i < n; i++) { Setup s; s.seed = u32(i + 1); s.teach = teach; s.truckTired = tired; fightOne(k, s, t, careful && i < 400); }
  row(name, t); return t;
}

static void want(const char* what, double x, double lo, double hi) { if (x < lo || x > hi) { failures++; printf("OUT OF RANGE %s: %.1f, wanted %.0f to %.0f\n", what, x, lo, hi); } }

int main(int argc, char** argv) {
  const int n = argc > 1 && argv[1][0] != '-' ? atoi(argv[1]) : 1000;
  printf("with the lesson, first try\n");
  const Tally idle = many("idle", IDLE_BOT, n / 10, true, false), masher = many("masher", MASHER_BOT, n, true, false), beginner = many("beginner", BEGINNER_BOT, n, true, false);
  const Tally average = many("average", AVERAGE_BOT, n, true, false), good = many("good", GOOD_BOT, n, true, false), perfect = many("perfect", PERFECT_BOT, n / 2, true, false);
  printf("trying again, no lesson\n");
  const Tally again = many("beginner", BEGINNER_BOT, n, false, false), helped = many("beginner +help", BEGINNER_BOT, n, false, true), averageAgain = many("average", AVERAGE_BOT, n, false, false);

  printf("other ways to play, and one-button tricks\n");
  const Tally boxer = many("boxer", BOXER_BOT, n, true, false), dancer = many(DANCER_BOT.name, DANCER_BOT, n / 4, true, false);
  Tally tricks[sizeof TRICKS / sizeof TRICKS[0]]; int which = 0; for (const Skill& k : TRICKS) tricks[which++] = many(k.name, k, n / 4, true, false, false);            // ducking at nothing again and again gets a man timed: that is on purpose, so it isn't checked for fairness

  Tally all; const auto add = [&](const Tally& t) { for (int i = 0; i < 7; i++) all.result[i] += t.result[i]; for (int i = 0; i < 6; i++) all.miss[i] += t.miss[i]; all.steps += t.steps; all.unfair += t.unfair; all.longestQuiet = fmax(all.longestQuiet, t.longestQuiet); };
  for (const Tally* t : {&idle, &masher, &beginner, &average, &good, &perfect, &again, &helped, &averageAgain, &boxer, &dancer}) add(*t);
  for (const Tally& t : tricks) add(t);
  for (int i = 1; i < 7; i++) if (!all.result[i]) { failures++; printf("NEVER HAPPENED: %s\n", resultName(Result(i))); }
  for (int i = 0; i < 6; i++) if (!all.miss[i]) { failures++; printf("NEVER HAPPENED: lost to %s\n", missName(Miss(i))); }
  for (u32 i = 1; i <= u32(n / 5); i++) replays(i);

  const auto pct = [](const Tally& t) { return 100.0 * t.wins / t.fights; };
  want("idle wins", pct(idle), 0, 0); want("masher wins", pct(masher), 0, 10); want("beginner wins", pct(beginner), 20, 35); want("average wins", pct(average), 55, 70); want("good wins", pct(good), 90, 100);
  want("beginner with help", pct(helped), 52, 70); want("average fight, minutes x10", average.real / average.fights / 6, 20, 60); want("unfair right hands", all.unfair, 0, 0);
  want("boxer wins", pct(boxer), 25, 85); want("dancer wins", pct(dancer), 0, 5); for (const Tally& t : tricks) want("a one-button trick wins", pct(t), 0, 35);
  want("average player out of the choke", 100.0 * average.escapes / average.chokes, 72, 90);
  want("longest nothing, in seconds", all.longestQuiet, 0, 10);
  printf("%ld steps checked. %s\n", all.steps, failures ? "SOMETHING IS WRONG" : "all good");
  return failures ? 1 : 0;
}
