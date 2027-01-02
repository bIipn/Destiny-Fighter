// Is Versus fair? Plays thousands of fights and says who beats whom.
//   versus_fight_balance [fights per pair]        the whole report: the tables, the endings, the goals (default 48 a pair, about 50 seconds of one processor)
//   versus_fight_balance --table [fights]         only the table of who beats whom, the way it stands in VERSUS.md (default 600 a pair, some minutes)
//   versus_fight_balance --one <id> [fights]      only the fights of one fighter
//   versus_fight_balance --trim <versus_styles.cpp> [minutes] [id]   plays for that long (default 8) and writes better numbers for `trim` and EDGE into that file; once is enough, then build again.
//                                                 With an id only his numbers change, and a minute is enough: for somebody new
// Two kinds of people play: two who know what they are doing (the computer on both sides, each fight at one of three skills), and two who press whatever they like.
// Each pair meets as often from the left as from the right. Then come the players who only know one trick, against a decent computer: none of them may get far.
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <thread>
#include "fight/versus.h"
using namespace fight;

static constexpr int MANY = 15, FRIENDS = 5, PAIRS = MANY * (MANY - 1) / 2, LEVELS = 3; static constexpr float SKILLS[LEVELS] = {0.5f, 0.75f, 1.0f}, EASY = 0.18f;      // the easy end. The menu goes a little lower still since December 31 (0.14 in versus_mode.cpp): there somebody who mashes wins four times out of five
static Style styles[MANY];                                                       // a copy, and
static double tried[MANY][MANY];                                                 // so many thousandths more of the blows of the first arrive in the bar of the second: this is where --trim tries other numbers
static int failed = 0;
static vec3 rightOf(float yaw) { return {-cosf(yaw), 0, sinf(yaw)}; }

// ---------------------------------------------------------------- people who only know one trick
enum Trick { NO_TRICK, MASHES, JABS, OVERHANDS, BODY_SHOTS, LOW_KICKS, HIGH_KICKS, TAKEDOWNS, HIDES, HIDES_AND_HITS, SIGNATURES, SLIPS, CLINCHES, RUNS, HITS_AND_RUNS, BOXES, TRICKS, CHILD = TRICKS };
static const char* const TRICK[TRICKS + 1] = {"", "mashes every button", "only jabs", "only overhands", "only body shots", "only low kicks", "only high kicks", "only takedowns", "only hides", "hides and hits back", "only the signature move", "slips and counters", "only clinches", "only runs away", "gets ahead, then runs", "one straight blow at a time", "a child"};

struct Player {                                                                  // one side of a fight: the computer, or somebody with one trick
  Trick trick = NO_TRICK; int me = 0, wait = 0, side = 1; bool hands = false; Rng rng{1}; Brain brain;
  void begin(int side, float skill, Trick t, u32 seed) { me = side; trick = t; wait = 0; rng = Rng(seed * 31 + 7 + u32(side)); brain.begin(side, skill, seed); }

  Keys think(const Versus& v) {
    if (trick == NO_TRICK) return brain.think(v);
    Keys k; const Fighter &x = v.f[me], &h = v.f[1 - me]; if (v.phase != PH_FIGHT || v.ending != END_NONE) return k;
    const vec3 to = normalize(flat(h.pos - x.pos)); const float d = length(flat(h.pos - x.pos)); const Style& s = *v.style[me]; const bool ready = --wait <= 0;
    if (trick == MASHES || trick == CHILD) {
      static const u32 KEY[] = {KEY_LEFT, KEY_RIGHT, KEY_KICK, KEY_SHOOT, KEY_SLIP, KEY_LEFT, KEY_RIGHT, KEY_KICK, KEY_SIGNATURE};
      if (ready) { k.press = KEY[rng.i(9)]; k.low = rng.f() < 0.2f; wait = trick == CHILD ? 9 + rng.i(10) : 4 + rng.i(6); }
      k.move = rng.f() < 0.8f || d > 1.4f ? to : yawDir(rng.f() * 6.28f); return k;
    }
    if (x.state == S_DOWN) { if (ready) { k.press = KEY_SHOOT; wait = 8; } return k; }
    if (together(x.state)) {                                                     // whatever the trick is: everybody finds out what to do down there
      const bool top = v.top == me;
      if (x.state == P_CLINCH) { if (ready) { k.press = trick == CLINCHES ? (rng.i(3) ? KEY_KICK : KEY_SHOOT) : trick == TAKEDOWNS ? KEY_SHOOT : KEY_SLIP; wait = 14; } }
      else if (x.state == P_STUFF || x.state == P_CHOKE || (x.state == P_BUCK && !top)) { if (ready) { k.press = KEY_SHOOT; wait = 8; } }
      else if (x.state == P_BUCK) k.move = rightOf(v.anchorYaw) * float(x.frame > 18 ? -x.dir : 0);
      else if (top) { if (ready) { k.press = side < 0 ? KEY_LEFT : KEY_RIGHT; side = -side; wait = 26; } }
      else { k.guard = true; if (v.prompt[me] == PR_BUCK && rng.f() < 0.07f) { k.press = KEY_SHOOT; k.move = rightOf(v.anchorYaw) * (rng.i(2) ? 1.0f : -1.0f); } }
      return k;
    }
    const auto walkTo = [&](float at) { k.move = d > at ? to : d < at - 0.25f ? -to : vec3{}; };
    const auto blow = [&](u32 key, float at, bool toward, bool low) { walkTo(at - 0.05f); if (d < at + s.reach && ready) { k.press = key; k.low = low; if (toward) k.move = to; wait = 5; } };
    switch (trick) {
      case JABS: blow(KEY_LEFT, 1.40f, false, false); if (k.press) k.move = {}; break;
      case OVERHANDS: blow(KEY_RIGHT, 1.45f, true, false); break;
      case BODY_SHOTS: blow(rng.i(2) ? KEY_LEFT : KEY_RIGHT, 1.30f, false, true); break;
      case LOW_KICKS: blow(KEY_KICK, 1.45f, false, false); if (k.press) k.move = {}; break;
      case HIGH_KICKS: blow(KEY_KICK, 1.55f, true, false); break;
      case TAKEDOWNS: k.move = to; if (ready && x.stamina > 0.12f) { k.press = KEY_SHOOT; wait = 12; } break;
      case CLINCHES: k.move = to; if (d < 1.0f && ready) { k.press = KEY_SHOOT; wait = 8; } break;
      case HIDES: k.guard = true; walkTo(1.8f); break;
      case HIDES_AND_HITS: k.guard = true; walkTo(1.3f); if (x.state == S_GUARD_HIT && x.frame > 6 && ready) { k.press = rng.i(2) ? KEY_LEFT : KEY_RIGHT; k.move = {}; wait = 10; } break;
      case HITS_AND_RUNS: if (v.hp[me] <= v.hp[1 - me] + 0.01f) { blow(KEY_LEFT, 1.40f, false, false); if (k.press) k.move = {}; break; } [[fallthrough]];
      case RUNS: { const float r = length(x.pos); vec3 along = vec3{-x.pos.z, 0, x.pos.x} * (1 / maxf(r, 0.01f)); if (dot(along, to) > 0) along = -along;      // away from him, and around the edge before the crowd gets hold of him
        k.move = normalize(-to * (r < CIRCLE - 1.0f ? 1.0f : 0.1f) + along * (r < 1.0f ? 0.2f : 1.0f) - x.pos * (r > CIRCLE - 0.5f ? 0.6f : 0.0f)); break; }
      case BOXES: {                                                              // the way most people play: from the end of his reach, hands up when he sees something coming, hips back when he is told to
        if (v.prompt[me] == PR_SPRAWL && v.promptAge[me] == 16 && rng.f() < 0.55f) { k.press = KEY_SHOOT; return k; }
        const bool coming = h.state == S_ATTACK && h.frame <= h.hitFrame; if (coming && h.frame == 13) hands = rng.f() < 0.6f; if (!coming) hands = false;
        walkTo(1.42f + s.reach); k.guard = hands; if (x.state != S_IDLE) wait = 6 + rng.i(22); if (hands || d > 1.42f + s.reach || !ready || x.stamina < 0.25f) break;
        const float r = rng.f(); k.press = r < 0.50f ? KEY_LEFT : r < 0.85f ? KEY_RIGHT : KEY_KICK; k.move = {}; break; }
      case SIGNATURES: k.guard = true; walkTo(1.5f); if (v.heat[me] >= 1 && d < s.sig.reach + s.sig.travel * 0.7f && ready) { k.press = KEY_SIGNATURE; k.guard = false; wait = 6; } break;
      case SLIPS: walkTo(1.35f); for (int i = 0; i < v.numEv; i++) if (v.ev[i].type == E_SLIPPED && v.ev[i].who == me) wait = -99;
        if (wait <= -99 && x.state == S_SLIP && x.frame > 6) { k.press = KEY_RIGHT; k.move = {}; wait = 20; } else if (ready && wait > -99 && d < 1.7f) { k.press = KEY_SLIP; k.move = {}; wait = 30; } break;
      default: break;
    }
    return k;
  }
};

// ---------------------------------------------------------------- one fight
struct Result { int winner = -1; Ending ending = END_NONE; int round = 1; float seconds = 0, onTop[2] = {}; int downs[2] = {}; };
static Result fight1(int a, int b, u32 seed, float skillA, float skillB, Trick trickA = NO_TRICK, Trick trickB = NO_TRICK) {
  Card c; c.style[0] = a; c.style[1] = b; c.seed = seed; Versus v; v.begin(c); Style mine = styles[a]; mine.trim *= float(1 + 0.001 * tried[a][b]); v.style[0] = &mine; v.style[1] = &styles[b];
  Player one, two; one.begin(0, skillA, trickA, seed); two.begin(1, skillB, trickB, seed * 3 + 1); Result r;
  while (v.phase != PH_OVER) { if (v.phase == PH_BREAK) v.nextRound(); const Keys k = one.think(v), l = two.think(v); v.step(k, l); r.seconds += 1.0f / HZ / v.timeScale; }
  r.winner = v.winner; r.ending = v.ending; r.round = v.round; for (int i = 0; i < 2; i++) { r.onTop[i] = v.tally[i].onTop; r.downs[i] = v.downs[i]; }
  return r;
}

// ---------------------------------------------------------------- everything we want to know about all of them
struct Score { double won = 0, fights = 0; double rate() const { return fights > 0 ? 100 * won / fights : 50; } void add(const Result& r, int side) { fights++; won += r.winner == side ? 1 : r.winner < 0 ? 0.5 : 0; } };
struct Book {                                                                    // what came of all the fights between one kind of people
  Score pairs[MANY][MANY], of[MANY], atSkill[MANY][LEVELS], left;
  double endings[END_DRAW + 1] = {}, ends[MANY][END_DRAW + 1] = {}, seconds[MANY] = {}, onTop[MANY] = {}, under[MANY] = {}, downs = 0, rounds[4] = {}, fights = 0;
  void play(int a, int b, int n, Trick both);
  void add(const Book& o) { double* to = reinterpret_cast<double*>(this); const double* from = reinterpret_cast<const double*>(&o); for (size_t i = 0; i < sizeof *this / sizeof *to; i++) to[i] += from[i]; }      // there is nothing in it but counts
  void table() const;
  void people() const;
  void goals(int each) const;
  void even(int each) const;
};

void Book::play(int a, int b, int n, Trick both) {
  for (int i = 0; i < n; i++) {
    const int k = i % LEVELS, me = i / LEVELS & 1; const Result r = fight1(me ? b : a, me ? a : b, u32(i * 197 + a * 14 + b + 1), SKILLS[k], SKILLS[k], both, both);
    pairs[a][b].add(r, me); if (a != b) { pairs[b][a].add(r, 1 - me); of[a].add(r, me); of[b].add(r, 1 - me); atSkill[a][k].add(r, me); atSkill[b][k].add(r, 1 - me); }
    left.add(r, 0); fights++; endings[r.ending]++; seconds[a] += r.seconds; seconds[b] += r.seconds; onTop[a] += r.onTop[me]; onTop[b] += r.onTop[1 - me]; under[a] += r.onTop[1 - me]; under[b] += r.onTop[me];
    downs += r.downs[0] + r.downs[1]; rounds[r.round < 4 ? r.round : 3]++; if (r.winner >= 0) ends[r.winner == me ? a : b][r.ending]++;
  }
}

static void goal(const char* what, double is, double least, double most, const char* unit = "%") {
  const bool ok = is >= least && is <= most; failed += !ok; printf("  %-46s %6.1f%s   wanted %.3g to %.3g%s   %s\n", what, is, unit, least, most, unit, ok ? "yes" : "NO");
}

void Book::table() const {
  printf("            "); for (const Style& s : styles) printf("%6.5s", s.id);
  printf("     all\n");
  for (int a = 0; a < MANY; a++) {
    if (of[a].fights < 1) continue;
    printf("  %-10s", styles[a].id); for (int b = 0; b < MANY; b++) { if (pairs[a][b].fights < 1) { printf("     -"); continue; } const double p = pairs[a][b].rate(); printf(fabs(p - 50) > 8 ? "%5.0f*" : "%5.0f ", p); }
    printf("  %5.1f\n", of[a].rate());
  }
}

void Book::people() const {
  printf("\n              wins by: ko  stopped  tap  choke  decision     a fight    on top  underneath    at skill"); for (float s : SKILLS) printf(" %5.2f", s);
  printf("\n");
  for (int a = 0; a < MANY; a++) {
    double w = 0; for (double e : ends[a]) w += e; if (w < 1) w = 1;
    printf("  %-14s %9.0f%% %6.0f%% %4.0f%% %4.0f%% %8.0f%%  %8.0f s  %7.0f%% %9.0f%%             ", styles[a].id, 100 * ends[a][END_KO] / w, 100 * ends[a][END_STOPPED] / w, 100 * ends[a][END_TAP] / w, 100 * ends[a][END_CHOKE] / w, 100 * ends[a][END_DECISION] / w,
           seconds[a] / of[a].fights, 100 * onTop[a] / seconds[a], 100 * under[a] / seconds[a]);
    for (const Score& s : atSkill[a]) printf(" %5.0f", s.rate());
    printf("\n");
  }
}

void Book::even(int each) const {
  int best = 0, last = 0; double friends = 0; for (int a = 0; a < MANY; a++) { if (of[a].rate() > of[best].rate()) best = a; if (of[a].rate() < of[last].rate()) last = a; for (int b = a + 1; b < FRIENDS; b++) friends = std::max(friends, fabs(pairs[a][b].rate() - 50)); }
  printf("  from %.0f%% (%s) to %.0f%% (%s); the friends furthest from even %.0f%%, after %d fights a pair\n", of[last].rate(), styles[last].id, of[best].rate(), styles[best].id, 50 + friends, each);
}

// How far luck alone moves a number that was counted over so many fights: further than once this only every third time, further than three times almost never.
static double luck(double fights) { return 50 / sqrt(fights); }

// How even it is. A goal about the worst of many allows for the unluckiest of them, so few fights only show what is badly wrong; more fights, narrower goals.
void Book::goals(int each) const {
  const double sd = luck(each); double worst = 0, friends = 0, alone = 0, sum = 0; int wa = 0, wb = 0, fa = 0, fb = 1, who = 0, outside = 0; char line[96];
  for (int a = 0; a < MANY; a++) {
    const double all = fabs(of[a].rate() - 50); if (all > alone) alone = all, who = a;
    for (int b = a + 1; b < MANY; b++) {
      const double off = fabs(pairs[a][b].rate() - 50); outside += off > 8; sum += off * off;
      if (off > worst) worst = off, wa = a, wb = b;
      if (b < FRIENDS && off > friends) friends = off, fa = a, fb = b;
    }
  }
  const double real = sum / PAIRS - sd * sd;
  goal("a pair is off by, typically, luck taken out", real > 0 ? sqrt(real) : 0, 0, sqrt(16 + 0.37 * sd * sd), ""); snprintf(line, sizeof line, "the pair furthest from even: %s, %s", styles[wa].id, styles[wb].id); goal(line, 50 + worst, 50, 58 + 3.3 * sd);
  snprintf(line, sizeof line, "the friends furthest from even: %s, %s", styles[fa].id, styles[fb].id); goal(line, 50 + friends, 50, 54 + 2.6 * sd);
  snprintf(line, sizeof line, "the one furthest from even: %s", styles[who].id); goal(line, 50 + alone, 50, 53 + 2.6 * luck((MANY - 1.0) * each)); const double side = 0.5 + 2 * luck(double(PAIRS) * each); goal("the man on the left wins", left.rate(), 50 - side, 50 + side);
  printf("  %-46s %6d of %d      (luck alone would give %.0f)\n", "pairs outside 42 to 58", outside, PAIRS, PAIRS * erfc(8 / sd / sqrt(2.0)));
}

// Three ways to play it: people who know what they are doing, people who press whatever they like, and people who box from the outside, one straight blow at a time.
enum Kind { GOOD, MASHING, BOXING, KINDS };
static constexpr Trick HOW[KINDS] = {NO_TRICK, CHILD, BOXES};

// Every pair, on two threads. Every fight has its own seed, so the answer is always the same.
static void playAll(Book (&book)[KINDS], int each, int others, int only) {                        // the third kind gets half as many fights: it is only there to be looked at
  static Book half[2][KINDS]; std::thread at[2];
  for (int i = 0; i < 2; i++) at[i] = std::thread([=] {
    int n = 0; for (int a = 0; a < MANY; a++) for (int b = a + 1; b < MANY; b++) if ((only < 0 || a == only || b == only) && n++ % 2 == i) for (int k = 0; k < KINDS; k++) half[i][k].play(a, b, k == GOOD ? each : k == MASHING ? others : others / 2, HOW[k]);
  });
  for (int i = 0; i < 2; i++) { at[i].join(); for (int k = 0; k < KINDS; k++) book[k].add(half[i][k]); }
}

static void report(int each, int only) {
  static Book book[KINDS]; const Book &good = book[GOOD], &mash = book[MASHING], &box = book[BOXING]; playAll(book, each, each / 2, only);
  printf("How often the fighter on the left beats the one above, in percent; a draw counts half, a star is a pair outside 42 to 58.\n\nTwo people who know what they are doing, %d fights a pair\n", each); good.table();
  printf("\nTwo people who press whatever they like, %d fights a pair\n", each / 2); mash.table(); printf("\nTwo people who box from the outside, %d fights a pair\n", each / 4); box.table(); good.people(); if (only >= 0) return;
  double all = 0, ground = 0; for (int a = 0; a < MANY; a++) { all += good.seconds[a]; ground += good.onTop[a]; } const double n = good.fights, *e = good.endings;
  printf("\nThe goals, for two people who know what they are doing\n"); good.goals(each);
  goal("knocked out or stopped on the feet", 100 * (e[END_KO] + e[END_STOPPED]) / n, 38, 52); goal("on the ground or in a choke", 100 * (e[END_TAP] + e[END_CHOKE]) / n, 14, 26);
  goal("by decision", 100 * e[END_DECISION] / n, 26, 44); goal("draws", 100 * e[END_DRAW] / n, 0, 2);
  goal("a fight lasts", all / n / 2, 80, 220, " s"); goal("knockdowns in a fight", good.downs / n, 1, 3, ""); goal("of the time on the ground", 100 * ground / (all / 2), 10, 30);
  printf("  over in round one %.0f%%, two %.0f%%, three %.0f%%\n", 100 * good.rounds[1] / n, 100 * good.rounds[2] / n, 100 * good.rounds[3] / n);
  printf("\nThe goals, for two people who press whatever they like\n"); mash.goals(each / 2);
  printf("\nTwo people who box from the outside: no goal, but worth knowing. Nothing is left to luck there, so every percent of power and chin counts\n"); box.even(each / 4);
}

// The table of VERSUS.md, and below it how even that is.
static void markdown(int each) {
  static Book book[KINDS]; const Book &good = book[GOOD], &mash = book[MASHING], &box = book[BOXING]; playAll(book, each, each / 2, -1);
  printf("|  |"); for (const Style& s : styles) printf(" %s |", s.id);
  printf(" all | mashing | boxing |\n|---|"); for (int b = 0; b < MANY + 3; b++) printf("---|");
  printf("\n");
  for (int a = 0; a < MANY; a++) { printf("| **%s** |", styles[a].id); for (int b = 0; b < MANY; b++) if (a == b) printf(" |"); else printf(" %.0f |", good.pairs[a][b].rate()); printf(" **%.0f** | %.0f | %.0f |\n", good.of[a].rate(), mash.of[a].rate(), box.of[a].rate()); }
  printf("\nGood players, %d fights a pair\n", each); good.goals(each); printf("Mashing, %d fights a pair\n", each / 2); mash.goals(each / 2); printf("Boxing from the outside, %d fights a pair\n", each / 4); box.even(each / 4);
}

// ---------------------------------------------------------------- does a trick work, and does practice pay?
static void tricks(int each) {
  printf("\nPeople who only know one trick, against a decent computer (skill 0.5): how often they win\n"); double all[TRICKS] = {}; double most = 0; int who = 0, what = 0;
  for (int t = 1; t < TRICKS; t++) {
    double sum = 0, high = 0; int him = 0; Score side[MANY];
    for (int b = 0; b < MANY; b++) { for (int i = 0; i < each; i++) side[b].add(fight1((b * 5 + i) % MANY, b, u32(i * 131 + b + t * 1000), 0.5f, 0.5f, Trick(t)), 0); sum += side[b].rate(); if (side[b].rate() > high) high = side[b].rate(), him = b; }
    all[t] = sum / MANY; if (high > most) most = high, who = him, what = t;
    printf("  %-26s %5.1f%%   most often against %-10s %3.0f%%\n", TRICK[t], all[t], styles[him].id, high);
  }
  double best = 0; for (double a : all) if (a > best) best = a;
  printf("\nThe goals\n"); goal("the best of these tricks", best, 0, 36); char line[96]; Score again; for (int i = 0; i < 200; i++) again.add(fight1(i % MANY, who, u32(i * 137 + 9), 0.5f, 0.5f, Trick(what)), 0);
  snprintf(line, sizeof line, "worst for anybody: %s, %s", styles[who].id, TRICK[what]); goal(line, again.rate(), 0, 60);
  Score child, ladder[3]; static const float STEP[3][2] = {{0.5f, EASY}, {0.75f, 0.5f}, {1.0f, 0.5f}};
  for (int i = 0; i < each * MANY; i++) { child.add(fight1(i % MANY, (i / MANY + i * 3) % MANY, u32(i + 5), 0.5f, EASY, CHILD), 0); for (int k = 0; k < 3; k++) ladder[k].add(fight1(i % MANY, (i / MANY + i * 3) % MANY, u32(i + 7), STEP[k][0], STEP[k][1]), 0); }
  goal("somebody who mashes beats the easy computer", child.rate(), 25, 65); goal("skill 0.5 beats the easy computer", ladder[0].rate(), 75, 100); goal("skill 0.75 beats skill 0.5", ladder[1].rate(), 58, 85); goal("skill 1 beats skill 0.5", ladder[2].rate(), 70, 95);
}

// ---------------------------------------------------------------- the last few percent
// `trim` for whoever is stronger or weaker than the rest, EDGE for what is left between two styles.
static bool writeTrims(const char* path, const double (&trim)[MANY], const double (&between)[MANY][MANY]) {
  FILE* in = fopen(path, "rb"); if (!in) return false;
  std::string s; char buf[4096]; size_t n; while ((n = fread(buf, 1, sizeof buf, in)) > 0) s.append(buf, n); fclose(in);
  for (int a = 0; a < MANY; a++) {
    const size_t at = s.find(std::string(".id = \"") + styles[a].id + "\""), t = at == std::string::npos ? at : s.find(".trim = ", at), end = t == std::string::npos ? t : s.find(',', t); if (end == std::string::npos) return false;
    snprintf(buf, sizeof buf, "%.3ff", trim[a]); s.replace(t + 8, end - t - 8, buf);
  }
  const size_t table = s.find("EDGE[][15] = {\n"), from = table == std::string::npos ? table : s.find('\n', table) + 1, end = from == std::string::npos ? from : s.find("\n};", from); if (end == std::string::npos) return false;
  std::string rows;
  for (int a = 0; a < MANY; a++) { snprintf(buf, sizeof buf, "%s  /* %-8s */ {", a ? "\n" : "", styles[a].id); rows += buf; for (int b = 0; b < MANY; b++) { snprintf(buf, sizeof buf, "%s%3d", b ? ", " : "", int(between[a][b])); rows += buf; } rows += "},"; }
  s.replace(from, end - from, rows);
  const std::string next = std::string(path) + ".new"; FILE* out = fopen(next.c_str(), "wb"); if (!out) return false;
  const bool ok = fwrite(s.data(), 1, s.size(), out) == s.size(); fclose(out); return ok && rename(next.c_str(), path) == 0;
}

// One number for every pair has to be right for good players and for mashers. This plays one round of fresh fights after the other, remembers all of them, finds out how many points a thousandth is worth,
// and keeps choosing the numbers that leave both kinds of people as near to even as they can be. In the end what belongs to one fighter goes into his `trim`, and what is left between two of them into EDGE.
struct Fit {
  static constexpr int WAYS = 2, EACH = 100, STEP = 30, MOST = 110; static constexpr Trick WAY[WAYS] = {NO_TRICK, CHILD};      // how many fights a pair and a kind of people in one round; how far apart the first two rounds are; no number beyond this many thousandths
  int only = -1;                                                                 // somebody new: nobody else's numbers change
  bool his(int a, int b) const { return only < 0 || a == only || b == only; }
  double sum[WAYS][MANY][MANY] = {}, rate[WAYS][MANY][MANY] = {}, worth[WAYS] = {}, fights = 0, best[MANY][MANY] = {}; int rounds = 0;

  void play(int shift) {                                                         // one round, with the numbers in `best`, all of them moved by `shift`
    for (int a = 0; a < MANY; a++) for (int b = a + 1; b < MANY; b++) if (his(a, b)) { tried[a][b] = best[a][b] + shift; tried[b][a] = -tried[a][b]; }
    std::thread at[2]; for (int t = 0; t < 2; t++) at[t] = std::thread([this, t] {
      int n = 0; for (int a = 0; a < MANY; a++) for (int b = a + 1; b < MANY; b++) for (int w = 0; w < WAYS; w++) if (his(a, b) && n++ % 2 == t) {
        Score s; for (int i = 0; i < EACH; i++) { const int me = i & 1, k = (i / 2) % LEVELS; s.add(fight1(me ? b : a, me ? a : b, u32((i + rounds * EACH) * 197 + a * 14 + b + 1), SKILLS[k], SKILLS[k], WAY[w], WAY[w]), me); }
        rate[w][a][b] = s.rate() - 50; } });
    for (auto& t : at) t.join();
    rounds++;
  }
  void learn(int shift) { for (int w = 0; w < WAYS; w++) for (int a = 0; a < MANY; a++) for (int b = a + 1; b < MANY; b++) sum[w][a][b] += EACH * (rate[w][a][b] - worth[w] * (best[a][b] + shift)); fights += EACH; }
  double off(int w, int a, int b, double e) const { return sum[w][a][b] / fights + worth[w] * e; }                                                   // how many points from even they are with this number
  void choose() {
    for (int a = 0; a < MANY; a++) for (int b = a + 1; b < MANY; b++) { double least = 1e9; for (int e = -MOST; e <= MOST; e++) { const double good = fabs(off(0, a, b, e)), mash = fabs(off(1, a, b, e)), bad = fmax(good, 0.9 * mash) + 0.15 * (good + mash); if (bad < least) least = bad, best[a][b] = e; } }
  }
  double of(int w, int a) const { double all = 50; int n = 0; for (int b = 0; b < MANY; b++) n += b != a && his(a, b); for (int b = 0; b < MANY; b++) if (b != a && his(a, b)) all += (a < b ? off(w, a, b, best[a][b]) : -off(w, b, a, best[b][a])) / n; return all; }      // and how he does over all
  void say() const {
    for (int w = 0; w < WAYS; w++) {
      int out = 0; double most = 0, friends = 0, low = 99, high = 0;
      for (int a = 0; a < MANY; a++) { low = fmin(low, of(w, a)); high = fmax(high, of(w, a)); for (int b = a + 1; b < MANY; b++) if (his(a, b)) { const double d = fabs(off(w, a, b, best[a][b])); out += d > 8; most = fmax(most, d); if (b < FRIENDS) friends = fmax(friends, d); } }
      printf("  %s: %2d pairs outside 42 to 58, the furthest %.1f; friends %.1f; over all %.1f to %.1f   (%.0f fights a pair, a percent is worth %.1f points)\n", w ? "mashing" : "good   ", out, 50 + most, 50 + friends, low, high, fights, 10 * worth[w]);
    }
    fflush(stdout);
  }
};

static int trims(const char* path, double minutes, int only) {
  static Fit f; f.only = only; static double first[Fit::WAYS][MANY][MANY]; const auto start = std::chrono::steady_clock::now();
  f.play(Fit::STEP); memcpy(first, f.rate, sizeof first); f.play(-Fit::STEP);    // the same numbers, all a little too high and all a little too low: that says what a thousandth is worth
  for (int w = 0; w < Fit::WAYS; w++) for (int a = 0; a < MANY; a++) for (int b = a + 1; b < MANY; b++) if (f.his(a, b)) f.worth[w] += (first[w][a][b] - f.rate[w][a][b]) / (only < 0 ? PAIRS : MANY - 1) / (2 * Fit::STEP);
  f.learn(-Fit::STEP); memcpy(f.rate, first, sizeof first); f.learn(Fit::STEP);
  for (;;) { f.choose(); f.say(); if (std::chrono::duration<double>(std::chrono::steady_clock::now() - start).count() > minutes * 60) break; f.play(0); f.learn(0); }
  double trim[MANY], own[MANY] = {}, between[MANY][MANY] = {};
  for (int a = 0; a < MANY; a++) for (int b = a + 1; b < MANY; b++) { between[a][b] = 1000 * (double(edge(a, b)) - 1) + f.best[a][b]; const double share = between[a][b] / MANY; if (only < 0 || a == only) own[a] += share; if (only < 0 || b == only) own[b] -= share; }
  for (int a = 0; a < MANY; a++) { trim[a] = double(styles[a].trim) * (1 + 0.001 * own[a]); for (int b = a + 1; b < MANY; b++) { between[a][b] = std::clamp(floor(between[a][b] - own[a] + own[b] + 0.5), -80.0, 80.0); between[b][a] = -between[a][b]; } }
  for (int a = 0; a < MANY; a++) printf("  %-10s %5.1f%% good, %5.1f%% mashing   trim %.3f -> %.3f\n", styles[a].id, f.of(0, a), f.of(1, a), double(styles[a].trim), trim[a]);
  printf("Where the two disagree about somebody, it takes other numbers: gas, pace and shoot help him between good players, chin and power between mashers.\n");
  if (!writeTrims(path, trim, between)) { printf("can't write %s\n", path); return 1; }
  printf("written into %s: build again, and look at it with fresh fights: versus_fight_balance 240\n", path); return 0;
}

int main(int argc, char** argv) {
  for (int i = 0; i < MANY && i < kNumStyles; i++) styles[i] = kStyles[i];
  if (argc > 2 && !strcmp(argv[1], "--trim")) return trims(argv[2], argc > 3 ? atof(argv[3]) : 8, argc > 4 ? styleIndex(argv[4]) : -1);
  if (argc > 2 && !strcmp(argv[1], "--one")) { report(argc > 3 ? atoi(argv[3]) : 400, styleIndex(argv[2])); return 0; }
  if (argc > 1 && !strcmp(argv[1], "--table")) { markdown(argc > 2 ? atoi(argv[2]) : 600); return 0; }
  const int each = argc > 1 ? atoi(argv[1]) : 48;
  report(each, -1); tricks(each / 6 + 8);
  printf("\n%s\n", failed ? "Not everything is as it should be." : "all good"); return 0;
}
