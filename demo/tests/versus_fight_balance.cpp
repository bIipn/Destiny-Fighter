// Is Versus fair? Plays thousands of fights and says who beats whom.
//   versus_fight_balance [fights per pair]        the whole report (default 320 a pair, about half a minute)
//   versus_fight_balance --one <id> [fights]      only the fights of one fighter
//   versus_fight_balance --trim <versus_styles.cpp> [rounds]      finds the `trim` of every fighter that makes them all win equally often, and writes the numbers into that file
// Both sides are played by the computer, each fight at one of four skills, each pair as often from the left as from the right.
// Then come the players who only know one trick, against a decent computer: none of them may get far.
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include "fight/versus.h"
using namespace fight;

static constexpr int MANY = 14; static constexpr float SKILLS[] = {0.35f, 0.5f, 0.75f, 1.0f};
static Style styles[MANY];                                                       // a copy, so --trim can try other numbers
static int failed = 0;
static vec3 rightOf(float yaw) { return {-cosf(yaw), 0, sinf(yaw)}; }

// ---------------------------------------------------------------- people who only know one trick
enum Trick { NO_TRICK, MASHES, JABS, OVERHANDS, BODY_SHOTS, LOW_KICKS, HIGH_KICKS, TAKEDOWNS, HIDES, HIDES_AND_HITS, SIGNATURES, SLIPS, CLINCHES, TRICKS, CHILD = TRICKS };
static const char* const TRICK[TRICKS + 1] = {"", "mashes every button", "only jabs", "only overhands", "only body shots", "only low kicks", "only high kicks", "only takedowns", "only hides", "hides and hits back", "only the signature move", "slips and counters", "only clinches", "a child"};

struct Player {                                                                  // one side of a fight: the computer, or somebody with one trick
  Trick trick = NO_TRICK; int me = 0, wait = 0, side = 1; Rng rng{1}; Brain brain;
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
static Result fight1(int a, int b, u32 seed, float skillA, float skillB, Trick trickA = NO_TRICK) {
  Card c; c.style[0] = a; c.style[1] = b; c.seed = seed; Versus v; v.begin(c); v.style[0] = &styles[a]; v.style[1] = &styles[b];
  Player one, two; one.begin(0, skillA, trickA, seed); two.begin(1, skillB, NO_TRICK, seed * 3 + 1); Result r;
  while (v.phase != PH_OVER) { if (v.phase == PH_BREAK) v.nextRound(); const Keys k = one.think(v), l = two.think(v); v.step(k, l); r.seconds += 1.0f / HZ / v.timeScale; }
  r.winner = v.winner; r.ending = v.ending; r.round = v.round; for (int i = 0; i < 2; i++) { r.onTop[i] = v.tally[i].onTop; r.downs[i] = v.downs[i]; }
  return r;
}

// ---------------------------------------------------------------- everything we want to know about all of them
struct Score { double won = 0, fights = 0; double rate() const { return fights > 0 ? 100 * won / fights : 50; } void add(const Result& r, int side) { fights++; won += r.winner == side ? 1 : r.winner < 0 ? 0.5 : 0; } };
static Score pairs[MANY][MANY], of[MANY], atSkill[MANY][4], left_;
static double endings[END_DRAW + 1], ends[MANY][END_DRAW + 1], seconds[MANY], onTop[MANY], under[MANY], downs, rounds[4], fights;

static void play(int a, int b, int n) {
  for (int i = 0; i < n; i++) {
    const bool swap = (i >> 2) & 1; const int k = i & 3; const Result r = fight1(swap ? b : a, swap ? a : b, u32(i * 197 + a * 14 + b + 1), SKILLS[k], SKILLS[k]); const int me = swap ? 1 : 0;
    pairs[a][b].add(r, me); if (a != b) { pairs[b][a].add(r, 1 - me); of[a].add(r, me); of[b].add(r, 1 - me); atSkill[a][k].add(r, me); atSkill[b][k].add(r, 1 - me); }
    left_.add(r, 0); fights++; endings[r.ending]++; seconds[a] += r.seconds; seconds[b] += r.seconds; onTop[a] += r.onTop[me]; onTop[b] += r.onTop[1 - me]; under[a] += r.onTop[1 - me]; under[b] += r.onTop[me];
    downs += r.downs[0] + r.downs[1]; rounds[r.round < 4 ? r.round : 3]++; if (r.winner >= 0) ends[r.winner == me ? a : b][r.ending]++;
  }
}

static void goal(const char* what, double is, double least, double most, const char* unit = "%") {
  const bool ok = is >= least && is <= most; failed += !ok; printf("  %-46s %6.1f%s   wanted %g to %g%s   %s\n", what, is, unit, least, most, unit, ok ? "yes" : "NO");
}

static void report(int each, int only) {
  for (int a = 0; a < MANY; a++) for (int b = a + 1; b < MANY; b++) if (only < 0 || a == only || b == only) play(a, b, each);
  printf("How often the fighter on the left beats the one above, in percent. %d fights a pair, a draw counts half.\n\n            ", each);
  for (int b = 0; b < MANY; b++) printf("%6.5s", styles[b].id);
  printf("     all\n");
  double worst = 0, worstFriends = 0; int wa = 0, wb = 0, outside = 0;
  for (int a = 0; a < MANY; a++) {
    if (only >= 0 && a != only) continue;
    printf("  %-10s", styles[a].id);
    for (int b = 0; b < MANY; b++) {
      if (a == b) { printf("     -"); continue; }
      const double p = pairs[a][b].rate(), off = fabs(p - 50); printf(off > 8 ? "%5.0f*" : "%5.0f ", p); if (a < b && off > 8) outside++; if (off > worst) worst = off, wa = a, wb = b; if (a < 4 && b < 4 && off > worstFriends) worstFriends = off;
    }
    printf("  %5.1f\n", of[a].rate());
  }
  if (only >= 0) return;
  printf("\n              wins by: ko  stopped  tap  choke  decision     a fight    on top  underneath    at skill"); for (float s : SKILLS) printf(" %5.2f", s);
  printf("\n");
  for (int a = 0; a < MANY; a++) {
    double w = 0; for (double e : ends[a]) w += e; if (w < 1) w = 1;
    printf("  %-14s %9.0f%% %6.0f%% %4.0f%% %4.0f%% %8.0f%%  %8.0f s  %7.0f%% %9.0f%%             ", styles[a].id, 100 * ends[a][END_KO] / w, 100 * ends[a][END_STOPPED] / w, 100 * ends[a][END_TAP] / w, 100 * ends[a][END_CHOKE] / w, 100 * ends[a][END_DECISION] / w,
           seconds[a] / of[a].fights, 100 * onTop[a] / seconds[a], 100 * under[a] / seconds[a]);
    for (int k = 0; k < 4; k++) printf(" %5.0f", atSkill[a][k].rate());
    printf("\n");
  }
  double all = 0, ground = 0; for (int a = 0; a < MANY; a++) { all += seconds[a]; ground += onTop[a]; }
  const double sure = 100 / sqrt(double(each));                                  // two standard deviations of one pair
  printf("\nThe goals\n"); char line[96]; snprintf(line, sizeof line, "the pair furthest from even: %s, %s", styles[wa].id, styles[wb].id);
  goal(line, 50 + worst, 50, 58 + sure * 0.5); printf("  %-46s %6d of 91      (chance alone moves a pair by up to %.0f)\n", "pairs outside 42 to 58", outside, sure);
  goal("the four friends against each other", 50 + worstFriends, 50, 54 + sure * 0.5); goal("the man on the left wins", left_.rate(), 49, 51);
  goal("knocked out or stopped on the feet", 100 * (endings[END_KO] + endings[END_STOPPED]) / fights, 38, 52); goal("on the ground or in a choke", 100 * (endings[END_TAP] + endings[END_CHOKE]) / fights, 14, 26);
  goal("by decision", 100 * endings[END_DECISION] / fights, 26, 44); goal("draws", 100 * endings[END_DRAW] / fights, 0, 2);
  goal("a fight lasts", all / fights / 2, 80, 220, " s"); goal("knockdowns in a fight", downs / fights, 1, 3, ""); goal("of the time on the ground", 100 * ground / (all / 2), 10, 30);
  printf("  over in round one %.0f%%, two %.0f%%, three %.0f%%\n", 100 * rounds[1] / fights, 100 * rounds[2] / fights, 100 * rounds[3] / fights);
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
  printf("\nThe goals\n"); goal("the best of these tricks", best, 0, 36); char line[96]; snprintf(line, sizeof line, "worst for anybody: %s, %s", styles[who].id, TRICK[what]); goal(line, most, 0, 55);
  Score child, ladder[3]; static const float STEP[3][2] = {{0.5f, 0.0f}, {0.75f, 0.5f}, {1.0f, 0.5f}};
  for (int i = 0; i < each * 14; i++) { child.add(fight1(i % MANY, (i / MANY + i * 3) % MANY, u32(i + 5), 0.5f, 0.0f, CHILD), 0); for (int k = 0; k < 3; k++) ladder[k].add(fight1(i % MANY, (i / MANY + i * 3) % MANY, u32(i + 7), STEP[k][0], STEP[k][1]), 0); }
  goal("a child who mashes beats skill 0", child.rate(), 55, 95); goal("skill 0.5 beats skill 0", ladder[0].rate(), 75, 100); goal("skill 0.75 beats skill 0.5", ladder[1].rate(), 58, 85); goal("skill 1 beats skill 0.5", ladder[2].rate(), 70, 95);
}

// ---------------------------------------------------------------- the last few percent
static bool writeTrims(const char* path) {
  FILE* in = fopen(path, "rb"); if (!in) return false;
  std::string s; char buf[4096]; size_t n; while ((n = fread(buf, 1, sizeof buf, in)) > 0) s.append(buf, n); fclose(in);
  for (const Style& st : styles) {
    const size_t at = s.find(std::string(".id = \"") + st.id + "\""), t = at == std::string::npos ? at : s.find(".trim = ", at), end = t == std::string::npos ? t : s.find(',', t); if (end == std::string::npos) return false;
    char num[16]; snprintf(num, sizeof num, "%.3ff", double(st.trim)); s.replace(t + 8, end - t - 8, num);
  }
  const std::string next = std::string(path) + ".new"; FILE* out = fopen(next.c_str(), "wb"); if (!out) return false;
  const bool ok = fwrite(s.data(), 1, s.size(), out) == s.size(); fclose(out); return ok && rename(next.c_str(), path) == 0;
}

static int trims(const char* path, int turns) {
  for (int t = 0; t < turns; t++) {
    memset(pairs, 0, sizeof pairs); memset(of, 0, sizeof of); const int each = t < turns / 2 ? 48 : 96; double off = 0;
    for (int a = 0; a < MANY; a++) for (int b = a + 1; b < MANY; b++) for (int i = 0; i < each; i++) { const bool swap = (i >> 2) & 1; const Result r = fight1(swap ? b : a, swap ? a : b, u32(i * 7919 + a * 14 + b + t * 104729 + 1), SKILLS[i & 3], SKILLS[i & 3]); of[a].add(r, swap); of[b].add(r, !swap); }
    double mean = 0; for (int a = 0; a < MANY; a++) { const double d = of[a].rate() - 50; if (fabs(d) > off) off = fabs(d); styles[a].trim *= float(exp(-d * (t < turns / 2 ? 0.0032 : 0.0020))); mean += log(double(styles[a].trim)) / MANY; }
    for (Style& s : styles) s.trim *= float(exp(-mean));
    printf("%2d: the furthest from even %.1f%%  ", t + 1, off); for (const Style& s : styles) printf(" %.3f", double(s.trim));
    printf("\n"); fflush(stdout);
  }
  if (!writeTrims(path)) { printf("can't write %s\n", path); return 1; }
  printf("written into %s\n", path); return 0;
}

int main(int argc, char** argv) {
  for (int i = 0; i < MANY && i < kNumStyles; i++) styles[i] = kStyles[i];
  if (argc > 2 && !strcmp(argv[1], "--trim")) return trims(argv[2], argc > 3 ? atoi(argv[3]) : 8);
  if (argc > 2 && !strcmp(argv[1], "--one")) { report(argc > 3 ? atoi(argv[3]) : 400, styleIndex(argv[2])); return 0; }
  const int each = argc > 1 ? atoi(argv[1]) : 320;
  report(each, -1); tricks(each >= 320 ? 56 : each / 6 + 4);
  printf("\n%s\n", failed ? "Not everything is as it should be." : "all good"); return 0;
}
