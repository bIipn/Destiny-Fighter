// Watch one Versus fight in words:  versus_fight_watch [one] [other] [seed] [0.0..1.0, how well they play] [--skill 0..1] [--skills A B] [--mash] [--quiet]
// The computer plays both sides; with --mash they are two people who press whatever they like. Names are the fighters' ids (everett, nathan, ...). --quiet leaves out the misses, the blocks and the light ones.
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include "fight/versus.h"
using namespace fight;

// Somebody who has never played: a button three to six times a second, mostly walking at the other man.
struct Masher {
  int me = 0, wait = 0; Rng rng{1};
  Keys think(const Versus& v) {
    static const u32 KEY[] = {KEY_LEFT, KEY_RIGHT, KEY_KICK, KEY_SHOOT, KEY_SLIP, KEY_LEFT, KEY_RIGHT, KEY_KICK, KEY_SIGNATURE}; Keys k; if (v.phase != PH_FIGHT || v.ending != END_NONE) return k;
    if (--wait <= 0) { k.press = KEY[rng.i(9)]; k.low = rng.f() < 0.2f; wait = 9 + rng.i(10); }
    const vec3 to = flat(v.f[1 - me].pos - v.f[me].pos); k.move = rng.f() < 0.8f || length(to) > 1.4f ? normalize(to) : yawDir(rng.f() * 2 * PI); return k;
  }
};

static const char* sideOf(int dir) { return dir < 0 ? "left" : dir > 0 ? "right" : "front"; }

int main(int argc, char** argv) {
  Card c; float skill[2] = {0.5f, 0.5f}; bool quiet = false, mash = false; int named = 0;
  for (int i = 1; i < argc; i++) {
    const char* a = argv[i]; const int s = styleIndex(a);
    if (s >= 0) { c.style[named & 1] = s; if (!named) c.style[1] = s; named++; }
    else if (!strcmp(a, "--quiet")) quiet = true;
    else if (!strcmp(a, "--mash")) mash = true;
    else if (!strcmp(a, "--skill") && i + 1 < argc) skill[0] = skill[1] = float(atof(argv[++i]));
    else if (!strcmp(a, "--skills") && i + 2 < argc) { skill[0] = float(atof(argv[++i])); skill[1] = float(atof(argv[++i])); }
    else if (strchr(a, '.')) skill[0] = skill[1] = float(atof(a));                                                           // 0.5 is how well they play, 5 is which fight
    else c.seed = u32(strtoul(a, nullptr, 10));
  }
  Versus v; v.begin(c); Brain b[2]; b[0].begin(0, skill[0], c.seed); b[1].begin(1, skill[1], c.seed); Masher m[2] = {{0, 0, Rng(c.seed * 31 + 7)}, {1, 0, Rng(c.seed * 93 + 8)}}; double real = 0; Prompt asked[2] = {PR_NONE, PR_NONE};
  const char* const name[2] = {v.style[0]->id, c.style[0] == c.style[1] ? "the other one" : v.style[1]->id};
  printf("%s against %s, seed %u\n", name[0], name[1], c.seed);
  while (v.phase != PH_OVER) {
    if (v.phase == PH_BREAK) { printf("            -- a minute on an upturned bucket. Rounds %d : %d --\n", v.points[0], v.points[1]); v.nextRound(); }
    const Keys k[2] = {mash ? m[0].think(v) : b[0].think(v), mash ? m[1].think(v) : b[1].think(v)}; v.step(k[0], k[1]); real += 1.0 / HZ / double(v.timeScale);
    const float d = length(flat(v.f[1].pos - v.f[0].pos));
    const auto clockAt = [&] { printf("%5.1fs  R%d %d:%02d  ", real, v.round, int(v.clock) / 60, int(v.clock) % 60); };
    for (int i = 0; i < 2; i++) { if (v.prompt[i] != asked[i] && v.prompt[i] != PR_NONE && !quiet) { clockAt(); printf("%50s[ %s: %s%s ]\n", "", name[i], promptName(v.prompt[i]), v.prompt[i] != PR_LEAN ? "" : v.promptDir[i] < 0 ? " left" : " right"); } asked[i] = v.prompt[i]; }
    for (int i = 0; i < v.numEv; i++) {
      const Event& e = v.ev[i]; const int w = e.who, o = 1 - w; const char *who = name[w], *other = name[o];
      if (e.type == E_SWING || e.type == E_PEEL || e.type == E_COUNT || (quiet && (e.type == E_WHIFF || e.type == E_BLOCK || e.type == E_SQUEEZE || e.type == E_TELL || (e.type == E_HIT && e.power < 0.6f)))) { if (e.type == E_COUNT) { if (e.dir == 1) { clockAt(); printf("  "); } printf("%d%s", e.dir, "... "); fflush(stdout); } continue; }
      clockAt();
      switch (e.type) {
        case E_HIT: printf("%s's %s lands (%.2f, %.2f m)   %s: health %.2f wind %.2f%s", who, moveName(e.move), e.power, d, other, v.hp[o], v.f[o].stamina, v.f[o].state == S_ATTACK ? "   and he walks through it" : ""); break;
        case E_BLOCK: printf("%s's %s on the arms   %s: health %.2f wind %.2f", who, moveName(e.move), other, v.hp[o], v.f[o].stamina); break;
        case E_WHIFF: printf("%s's %s hits nothing (%.2f m)", who, e.move ? moveName(e.move) : "shot", d); break;
        case E_TELL: printf("%s drops his hips", who); break;
        case E_SLIPPED: printf("%s SLIPS IT", who); break;
        case E_SHOVE: printf("the crowd shoves %s back in", who); break;
        case E_SHOT: printf("%s shoots", who); break;
        case E_LAND: printf("%s HITS THE GROUND   health %.2f", who, v.hp[w]); break;
        case E_STUFFED: printf("stuffed: %s has his hips back", who); break;
        case E_CHOKE: printf("%s has the neck", who); break;
        case E_SQUEEZE: printf("  %s squeezes (%.2f), pulled out %.2f", who, v.choke, v.peel); break;
        case E_CHOKE_OUT: printf("%s %s", who, w == v.top ? "pops his head out" : "throws him off"); break;
        case E_CLINCH: printf("chest to chest"); break;
        case E_CLINCH_OUT: printf("they break"); break;
        case E_MOUNT: printf("%s on top   %s: health %.2f wind %.2f", who, other, v.hp[o], v.f[o].stamina); break;
        case E_BUCK: printf("  %s bucks, throwing him %s", who, sideOf(e.dir)); break;
        case E_SAVE: printf("  %s %s   balance %.2f", who, e.power > 0.5f ? "rides it" : "barely stays on", v.f[w].balance); break;
        case E_THROWN: printf("  %s THROWS HIM OFF", who); break;
        case E_ELBOW: printf("  %s elbow (%.2f)   %s: health %.2f%s", sideOf(e.dir), e.power, other, v.hp[o], v.f[o].guard ? ", covered up" : ""); break;
        case E_COMBO: printf("*** %s: %s ***", who, v.style[w]->combo[e.dir].name); break;
        case E_HEAT: printf("%s is ready for %s", who, v.style[w]->sig.name); break;
        case E_SIGNATURE: printf(">>> %s: %s (%.2f m)", who, v.style[w]->sig.name, d); break;
        case E_DOWN: printf("%s IS DOWN (%d)", who, v.downs[w]); break;
        case E_RISE: printf("%s%s gets up   health %.2f", e.power > 0.5f ? "\n                   " : "", who, v.hp[w]); break;
        case E_KO: printf("%s IS OUT", who); break;
        case E_BREAK_UP: printf("Lonnie breaks it up"); break;
        default: printf("%s (%s)", eventName(e.type), who); break;
      }
      printf("\n");
    }
  }
  printf("\n%s%s%s after %.0f real seconds, round %d. Rounds %d : %d\n", v.winner >= 0 ? name[v.winner] : "nobody", v.winner >= 0 ? " wins: " : ": ", endingName(v.ending), real, v.round, v.points[0], v.points[1]);
  for (int i = 0; i < 2; i++) { const Tally& t = v.tally[i]; printf("%-14s landed %d of %d, kicks %d of %d, slips %d, takedowns %d of %d, combinations %d, knocked him down %d, damage %.2f, on top %.0f s\n", name[i], t.landed, t.thrown, t.kicksLanded, t.kicks, t.slips, t.takedowns, t.shots, t.combos, t.downs, t.damage, t.onTop); }
  return 0;
}
