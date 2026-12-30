// Thousands of pretend fights, checked at every step:  fight_test [fights per bot]
// Leaves with an error if anything breaks a rule, if a fight can't be replayed, or if the fight has become too easy or too hard.
#include <atomic>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <deque>
#include <initializer_list>
#include <string>
#include <thread>
#include <vector>
#include "fight_bots.h"
using namespace fight;

static std::atomic<int> failures{0};
static void fail(const char* what, u32 seed, const Fight& f, double a = 0, double b = 0) {
  if (++failures > 25) return;
  const Fighter &x = f.f[BOONE], &y = f.f[TRUCK];
  printf("FAIL %s  (seed %u, round %d, tick %d, Boone %s %d, Truck %s %d)  %.3f %.3f\n", what, seed, f.round, f.tick, stateName(x.state), x.frame, stateName(y.state), y.frame, a, b);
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
    case P_CHOKE: return b == P_CHOKE_OUT;                                       // nobody loses the fight inside a hold: it always breaks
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
    case P_CHOKE: return HOLD_MOST - F_STUFF; case P_CLINCH: return HOLD_MOST - F_CLINCH_IN; case P_MOUNT: case P_REST: return 320; case P_TAP: return 82;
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
  for (float x : {f.read, f.base, f.choke, f.peel, f.energy}) if (!sane(x, 0, 1)) fail("the fight's numbers", seed, f, x);
  if (!sane(f.timeScale, 0.1f, 1) || !sane(f.mood, -1, 1) || !sane(f.clock, 0, ROUND_SECONDS)) fail("the fight's numbers", seed, f, f.timeScale, f.mood);
  if (f.numEv >= 32) fail("too many events", seed, f);
  w.events = f.numEv > w.events ? f.numEv : w.events;

  const Fighter &b = f.f[BOONE], &t = f.f[TRUCK]; const State s = b.state, old = was.f[BOONE].state; const bool tied = together(s);
  const bool same = s == t.state && b.frame == t.frame && b.length == t.length && b.dir == t.dir;
  if (tied != together(t.state) || (tied && !same)) fail("not tied up together", seed, f);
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
static u32 fingerprint(const Fight& f, u32 h = 1) {
  for (const Fighter& x : f.f) {
    for (int v : {int(x.state), int(x.move), x.frame, x.length}) h = mix(h, float(v));
    for (float v : {x.pos.x, x.pos.z, x.vel.x, x.vel.z, x.yaw, x.stamina, x.head, x.body, x.balance, x.breath}) h = mix(h, v);
  }
  for (int v : {int(f.phase), int(f.result), int(f.prompt), f.round, f.numEv}) h = mix(h, float(v));
  for (float v : {f.clock, f.anchor.x, f.anchor.z, f.read, f.timeScale, f.base, f.choke, f.peel, f.energy, f.mood}) h = mix(h, v);
  return h;
}

// ---------------------------------------------------------------- was that right hand fair?
// From the moment the back foot digs in, a man who does nothing but slip 0.28 s later must get away, whatever he was in the middle of.
static bool answerable(Fight f) {
  for (int i = 0; i < 90; i++) {
    Input in; if (i == 17) in.press = PRESS_SLIP;
    f.step(in);
    for (int e = 0; e < f.numEv; e++) { const Event& x = f.ev[e]; if (x.who == TRUCK && x.move == MV_WIDE_RIGHT && (x.type == E_HIT || x.type == E_BLOCK)) return false; }
    if (f.f[TRUCK].state != S_ATTACK) return true;
  }
  return true;
}

// ---------------------------------------------------------------- does he do what he is told?
// Press a button now. While it is remembered Boone must never stand there free without doing it, unless something bigger happens to him first.
static bool obeys(Fight f, u32 button, bool handsUp) {
  const bool wasTied = together(f.f[BOONE].state); Input in; in.press = button; in.guard = handsUp; int idle = 0;
  for (int i = 0; i < 10 && f.phase == PH_FIGHT; i++) {
    f.step(in); in.press = 0; const Fighter& b = f.f[BOONE];
    if (wasTied || together(b.state) || b.state == S_KO || f.f[TRUCK].state == S_KO) return true;
    if (b.frame <= i && (button == PRESS_SLIP ? b.state == S_SLIP : button != PRESS_SHOOT && b.state == S_ATTACK)) return true;
    idle += b.state == S_IDLE;
  }
  return idle < 2 || (button == PRESS_SHOOT && dot(f.f[BOONE].vel, f.f[TRUCK].pos - f.f[BOONE].pos) > 0);         // a shot from too far away: he has to be running in by now
}

struct Tally {
  int fights = 0, wins = 0, result[7] = {}, miss[6] = {}, round[4] = {}, late = 0, quiet = 0;
  int tells = 0, heard = 0, unfair = 0, shots = 0, takedowns = 0, thrown = 0, chokes = 0, escapes = 0;
  double real = 0, longestQuiet = 0, longestFight = 0; Worst worst; long steps = 0;
};

static void fightOne(const Skill& k, Setup s, Tally& t, bool careful) {
  Fight f, was; f.begin(s); Bot bot(k, s.seed); double heardAt = 0; bool scripted = false, told = !s.teach;
  Rng luck(s.seed * 31 + 5); const Corner advice = Corner(luck.i(4));
  while (f.phase != PH_OVER) {
    if (f.phase == PH_BREAK) f.nextRound(advice);
    if (careful && f.tick % 61 == 7) for (u32 button : {PRESS_JAB, PRESS_RIGHT, PRESS_SLIP, PRESS_SHOOT}) if (!obeys(f, button, f.tick & 1)) fail("a button that did nothing", s.seed, f, button);
    was = f; const Input in = bot.play(f); f.step(in); t.steps++;
    check(was, f, s.seed, t.worst);
    for (int i = 0; i < f.numEv; i++) {
      const Event& e = f.ev[i];
      if (e.type != E_SWING) { t.longestQuiet = fmax(t.longestQuiet, bot.now - heardAt); if (bot.now - heardAt > 8) t.quiet++; heardAt = bot.now; }
      if (e.type == E_TELL) { t.tells++; scripted = e.power < 0.3f; if (!scripted && careful && f.slipSpam < 3 && !answerable(f)) { t.unfair++; if (t.unfair < 3) printf("no answer to this right hand: %s, seed %u, tick %d: Boone %s %d of %d (hurt %d), %.2f m apart, stamina %.2f, the punch lands in %d frames\n", k.name, s.seed, f.tick, stateName(f.f[BOONE].state), f.f[BOONE].frame, f.f[BOONE].length, int(f.f[BOONE].hurt), double(length(flat(f.f[0].pos - f.f[1].pos))), double(f.f[BOONE].stamina), f.f[TRUCK].hitFrame - f.f[TRUCK].frame); } }
      else if (scripted && e.who == TRUCK && e.move == MV_WIDE_RIGHT && e.type != E_SWING) {
        scripted = false; if (e.type != E_HIT && !together(f.f[BOONE].state)) fail("the one punch that has to land missed", s.seed, f);
      }
      if (e.type == E_CHOKE) t.chokes++;
      if (e.type == E_CHOKE_OUT && e.who == BOONE) t.escapes++;
    }
    told |= f.prompt == PR_LISTEN || f.stats.takedowns > 0 || f.round > 1;
    if (f.tick > 60 * 60 * 12) { fail("a fight that never ends", s.seed, f); break; }
  }
  t.fights++; t.result[f.result]++; t.late += f.late; t.real += bot.now; t.longestFight = fmax(t.longestFight, bot.now);
  t.heard += f.stats.tellsHeard; t.shots += f.stats.shots; t.takedowns += f.stats.takedowns; t.thrown += f.stats.thrownOff;
  if (f.result == R_NONE) fail("no result", s.seed, f);
  if (!told && f.miss != MISS_EARLY_SHOT) fail("beaten before anybody told him to listen", s.seed, f);
  if (f.result < R_LOSE_KO) { t.wins++; t.round[f.round]++; } else t.miss[f.miss]++;
}

// The same seed and the same buttons give the same fight, and a copy taken at any moment plays on exactly like the original.
static void replays(u32 seed) {
  Setup s; s.seed = seed; const Skill& k = *ALL_BOTS[1 + seed % (sizeof ALL_BOTS / sizeof *ALL_BOTS - 1)];
  const int when = 200 + int(seed * 7919 % 4000); bool copied = false; u32 rest = 1, restOfCopy = 1;
  Fight a, b, copy; a.begin(s); b.begin(s); Bot forA(k, seed), forB(k, seed), forCopy = forA;
  while (a.phase != PH_OVER) {
    if (a.phase == PH_BREAK) { a.nextRound(C_MAKE_HIM_MISS); b.nextRound(C_MAKE_HIM_MISS); }
    if (a.tick == when) { copy = a; forCopy = forA; copied = true; rest = 1; }
    a.step(forA.play(a)); b.step(forB.play(b)); rest = fingerprint(a, rest);
    if (fingerprint(a) != fingerprint(b)) { fail("same buttons, different fight", seed, a); return; }
  }
  if (!copied) return;
  while (copy.phase != PH_OVER) {
    if (copy.phase == PH_BREAK) copy.nextRound(C_MAKE_HIM_MISS);
    copy.step(forCopy.play(copy)); restOfCopy = fingerprint(copy, restOfCopy);
  }
  if (rest != restOfCopy) fail("a copy went its own way", seed, copy);
}

// How often does he win if he comes out for round two with this instruction in his ear?
static double winsWith(const Skill& k, Corner advice, int n) {
  int wins = 0;
  for (int i = 1; i <= n; i++) {
    Setup s; s.seed = u32(i); s.teach = false; s.round = 2; Fight f; f.begin(s); f.advice = advice; Bot bot(k, s.seed);
    while (f.phase != PH_OVER) { if (f.phase == PH_BREAK) f.nextRound(advice); f.step(bot.play(f)); }
    wins += f.result < R_LOSE_KO;
  }
  return 100.0 * wins / n;
}

static void row(const char* name, const Tally& t) {
  const double n = t.fights / 100.0; const auto share = [](int part, int whole) { return whole ? 100.0 * part / whole : 0.0; };
  printf("%-14s %5.1f%% | tap %4.1f ko %4.1f dec %4.1f late %3.1f", name, t.wins / n, t.result[R_WIN_TAP] / n, t.result[R_WIN_KO] / n, t.result[R_WIN_DECISION] / n, t.late / n);
  printf(" | lost: ko %4.1f choke %4.1f dec %4.1f", t.result[R_LOSE_KO] / n, t.result[R_LOSE_CHOKE] / n, t.result[R_LOSE_DECISION] / n);
  printf(" | won in R1 %4.1f R2 %4.1f R3 %4.1f | %4.1f min (max %4.1f)\n", t.round[1] / n, t.round[2] / n, t.round[3] / n, t.real / t.fights / 60, t.longestFight / 60);
  printf("%22s| tells %.1f/min heard %2.0f%% unfair %d", "", t.tells / (t.real / 60), share(t.heard, t.tells), t.unfair);
  printf(" | shots %.1f land %2.0f%% thrown off %2.0f%%", double(t.shots) / t.fights, share(t.takedowns, t.shots), share(t.thrown, t.takedowns));
  printf(" | out of the choke %2.0f%% | longest quiet %.1fs, over 8s %.2f a fight\n%22s| lost to:", share(t.escapes, t.chokes), t.longestQuiet, double(t.quiet) / t.fights, "");
  for (int i = 0; i < 6; i++) printf(" %s %.1f", missName(Miss(i)), t.miss[i] / n);
  printf(" | worst jump %.3f m, turn %.2f, seam %.2f m, events %d\n", t.worst.jump, t.worst.turn, t.worst.seam, t.worst.events);
}

// Every row is a job of its own, so they are played side by side and printed in order.
struct Job { std::string name; Tally t; std::thread by; };
static std::deque<Job> jobs;
static Tally& many(const char* name, const Skill& k, int n, bool teach, bool tired, bool careful = true) {
  jobs.emplace_back(); Job& j = jobs.back(); j.name = name;
  j.by = std::thread([&j, k, n, teach, tired, careful] { for (int i = 0; i < n; i++) { Setup s; s.seed = u32(i + 1); s.teach = teach; s.truckTired = tired; fightOne(k, s, j.t, careful && i < 400); } });
  return j.t;
}
static void done() { for (Job& j : jobs) if (j.by.joinable()) { j.by.join(); row(j.name.c_str(), j.t); } fflush(stdout); }

static const char* const ADVICE[] = {"none", "stick him and move", "make him miss", "stay on top"};

static void want(const char* what, double x, double lo, double hi) {
  if (x >= lo && x <= hi) return;
  failures++; printf("OUT OF RANGE %s: %.1f, wanted %.0f to %.0f\n", what, x, lo, hi);
}

int main(int argc, char** argv) {
  const int n = argc > 1 && argv[1][0] != '-' ? atoi(argv[1]) : 1000;
  printf("with the lesson, first try\n");
  const Tally &idle = many("idle", IDLE_BOT, n / 10, true, false), &masher = many("masher", MASHER_BOT, n, true, false);
  const Tally &beginner = many("beginner", BEGINNER_BOT, n, true, false), &average = many("average", AVERAGE_BOT, n, true, false);
  const Tally &good = many("good", GOOD_BOT, n, true, false), &perfect = many("perfect", PERFECT_BOT, n / 2, true, false); done();
  printf("trying again, no lesson\n");
  const Tally &again = many("beginner", BEGINNER_BOT, n, false, false), &helped = many("beginner +help", BEGINNER_BOT, n, false, true);
  const Tally& averageAgain = many("average", AVERAGE_BOT, n, false, false); done();

  printf("other ways to play, and one-button tricks\n");
  const Tally &boxer = many("boxer", BOXER_BOT, n, true, false), &careful = many("careful", CAREFUL_BOT, n / 4, true, false);
  const Tally& dancer = many(DANCER_BOT.name, DANCER_BOT, n / 4, true, false);
  std::vector<const Tally*> tricks;
  for (const Skill& k : TRICKS) tricks.push_back(&many(k.name, k, n / 4, true, false, false));      // not checked for fairness: a man who ducks at nothing again and again gets timed, on purpose
  done();

  printf("Lonnie's advice, from round two on\n");
  double most[4] = {-99, -99, -99, -99}, least[4] = {99, 99, 99, 99};                      // the most and the least each instruction does for anybody, in points
  for (const Skill* k : {&BEGINNER_BOT, &AVERAGE_BOT, &BOXER_BOT, &CAREFUL_BOT}) {
    double wins[4]; std::thread by[4]; for (int c = 0; c < 4; c++) by[c] = std::thread([&wins, k, c, n] { wins[c] = winsWith(*k, Corner(c), n); });
    for (auto& t : by) t.join();
    printf("%-14s none %5.1f%%", k->name, wins[0]);
    for (int c = 1; c < 4; c++) { const double gain = wins[c] - wins[0]; most[c] = fmax(most[c], gain); least[c] = fmin(least[c], gain); printf(" | %s %+5.1f", ADVICE[c], gain); }
    printf("\n");
  }

  Tally all;
  const auto add = [&](const Tally& t) {
    for (int i = 0; i < 7; i++) all.result[i] += t.result[i];
    for (int i = 0; i < 6; i++) all.miss[i] += t.miss[i];
    all.steps += t.steps; all.unfair += t.unfair; all.longestQuiet = fmax(all.longestQuiet, t.longestQuiet);
  };
  for (const Tally* t : {&idle, &masher, &beginner, &average, &good, &perfect, &again, &helped, &averageAgain, &boxer, &careful, &dancer}) add(*t);
  for (const Tally* t : tricks) add(*t);
  const bool plenty = n >= 200;                                                             // with fewer fights the rare endings may not come up
  for (int i = 1; plenty && i < 7; i++) if (!all.result[i] && i != R_LOSE_CHOKE) { failures++; printf("NEVER HAPPENED: %s\n", resultName(Result(i))); }
  for (int i = 0; plenty && i < 6; i++) if (!all.miss[i]) { failures++; printf("NEVER HAPPENED: lost to %s\n", missName(Miss(i))); }
  const double chance = 177 / sqrt(double(n));                                              // how far apart two samples of n fights can be by luck alone (2.5 standard errors)
  for (int c = 1; plenty && c < 4; c++) { want(ADVICE[c], most[c], 2, 40); want(ADVICE[c], least[c], -1 - chance, 40); }      // good for somebody, bad for nobody
  for (u32 i = 1; i <= u32(n / 5); i++) replays(i);

  const auto pct = [](const Tally& t) { return 100.0 * t.wins / t.fights; };
  want("idle wins", pct(idle), 0, 0); want("masher wins", pct(masher), 0, 10); want("beginner wins", pct(beginner), 20, 35);
  want("average wins", pct(average), 60, 76); want("good wins", pct(good), 90, 100); want("beginner with help", pct(helped), 55, 76);
  want("boxer wins", pct(boxer), 25, 85); want("dancer wins", pct(dancer), 0, 5);
  for (const Tally* t : tricks) want("a one-button trick wins", pct(*t), 0, 35);
  want("average player out of the choke", 100.0 * average.escapes / average.chokes, 72, 90);
  want("average fight, in tenths of a minute", average.real / average.fights / 6, 20, 60);
  want("unfair right hands", all.unfair, 0, 0);
  want("longest nothing, in seconds", all.longestQuiet, 0, 10);
  printf("%ld steps checked. %s\n", all.steps, failures ? "SOMETHING IS WRONG" : "all good");
  return failures ? 1 : 0;
}
