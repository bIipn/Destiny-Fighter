// Watch one fight in words:  fight_watch [bot] [seed] [--free] [--tired] [--round N] [--advice 1..3] [--quiet]
// Bots: idle masher beginner average good perfect boxer careful "only dances", and the tricks in fight_bots.h.
// --free skips the lesson, --tired is the assist after three losses, --quiet leaves out the misses and the blocks.
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include "fight_bots.h"
using namespace fight;

static const char* NAME[2] = {"Boone", "Truck"};
static void clockAt(const Fight& f, double real) { printf("%5.1fs  R%d %d:%02d  ", real, f.round, int(f.clock) / 60, int(f.clock) % 60); }
static const char* sideOf(int dir) { return dir < 0 ? "left" : dir > 0 ? "right" : "front"; }

int main(int argc, char** argv) {
  const Skill* bot = &AVERAGE_BOT; Setup s; Corner advice = C_NONE; bool quiet = false;
  for (int i = 1; i < argc; i++) {
    const char* a = argv[i]; bool known = false;
    for (const Skill* k : ALL_BOTS) if (!strcmp(a, k->name)) { bot = k; known = true; }
    for (const Skill& k : TRICKS) if (!strcmp(a, k.name)) { bot = &k; known = true; }
    if (known) continue;
    if (!strcmp(a, "--free")) s.teach = false; else if (!strcmp(a, "--tired")) s.truckTired = true; else if (!strcmp(a, "--quiet")) quiet = true;
    else if (!strcmp(a, "--round") && i + 1 < argc) s.round = atoi(argv[++i]); else if (!strcmp(a, "--advice") && i + 1 < argc) advice = Corner(atoi(argv[++i]));
    else s.seed = u32(strtoul(a, nullptr, 10));
  }
  Fight f; f.begin(s); Bot player(*bot, s.seed); Prompt asked = PR_NONE; double lastLine = 0, quietest = 0;
  printf("%s, seed %u%s%s\n", bot->name, s.seed, s.teach ? "" : ", no lesson", s.truckTired ? ", Truck pulled a double" : "");
  while (f.phase != PH_OVER) {
    if (f.phase == PH_BREAK) { printf("            -- Lonnie, a sweating can and a minute of advice (%d) --\n", advice); f.nextRound(advice); }
    f.step(player.play(f));
    const Fighter &b = f.f[BOONE], &t = f.f[TRUCK]; const float d = length(flat(t.pos - b.pos)); const double real = player.now;
    if (f.prompt != asked && f.prompt != PR_NONE) {
      const char* side = f.prompt != PR_LEAN ? "" : f.promptDir < 0 ? " left" : " right";
      clockAt(f, real); printf("%42s[ %s%s ]\n", "", promptName(f.prompt), side);
    }
    asked = f.prompt;
    for (int i = 0; i < f.numEv; i++) {
      const Event& e = f.ev[i]; const char *who = NAME[e.who], *other = NAME[1 - e.who];
      if (e.type == E_SWING || (quiet && (e.type == E_WHIFF || e.type == E_BLOCK || e.type == E_SQUEEZE))) continue;
      quietest = maxf(float(quietest), float(real - lastLine)); lastLine = real; clockAt(f, real);
      switch (e.type) {
        case E_HIT: printf("%s's %s lands (%.2f, at %.2f m)%s", who, moveName(e.move), e.power, d, e.power >= 0.88f && e.who == BOONE ? " COUNTER" : ""); break;
        case E_BLOCK: printf("%s's %s thuds into his arms", who, moveName(e.move)); break;
        case E_WHIFF: printf("%s's %s hits nothing (%.2f m)", who, moveName(e.move), d); break;
        case E_TELL: printf("crunch: the back foot digs in (%.2f), %d frames, %.2f m", e.power, t.hitFrame, d); break;
        case E_READ: printf("... the lot goes quiet (%.2f)", e.power); break;
        case E_SLIPPED: printf("SLIPPED IT, %s", sideOf(e.dir)); break;
        case E_LAUGH: printf("Truck laughs it off"); break;
        case E_WINDED: printf("Truck: hands on his knees"); break;
        case E_SHOVE: printf("the crowd shoves %s back in", who); break;
        case E_SHOT: printf("Boone shoots from %.2f m", d); break;
        case E_LAND: printf("TAKEDOWN. 280 pounds meets caliche"); break;
        case E_STUFFED: printf("stuffed: Truck lies on him"); break;
        case E_CHOKE: printf("he's got the neck (%.2f)", f.choke); break;
        case E_SQUEEZE: printf("  squeezes (%.2f)", f.choke); break;
        case E_CHOKE_OUT: printf(e.who == TRUCK ? "Truck lets go and shoves him off" : "Boone pops his head out"); break;
        case E_CLINCH: printf("%s", e.power > 0.5f ? "chest to chest, leaning" : "Truck grabs hold"); break;
        case E_CLINCH_OUT: printf("%s breaks it   Boone: stamina %.2f", who, b.stamina); break;
        case E_MOUNT: printf("on top. base %.2f, Truck: head %.2f stamina %.2f", f.base, t.head, t.stamina); break;
        case E_BUCK: printf("  Truck bucks, throwing him %s", sideOf(e.dir)); break;
        case E_SAVE: printf("  %s   base %.2f", e.power > 0.5f ? "rides it" : "barely stays on", f.base); break;
        case E_THROWN: printf("  THROWN OFF"); break;
        case E_GETUP: printf("both scramble up"); break;
        case E_ELBOW: printf("  %s elbow (%.2f)   Truck: head %.2f stamina %.2f", sideOf(e.dir), e.power, t.head, t.stamina); break;
        case E_TAP: printf("  slap"); break;
        case E_LET_GO: printf("Boone lets go"); break;
        case E_LATE: printf("AN ELBOW AFTER THE TAP. The lot turns (mood %.2f)", f.mood); break;
        case E_KO: printf("%s IS OUT", who); break;
        case E_CHOKED: printf("Boone's arms drop. Asleep"); break;
        default: printf("%s", eventName(e.type)); break;
      }
      if (e.type == E_HIT || e.type == E_BLOCK) printf("   %s: head %.2f stamina %.2f", other, f.f[1 - e.who].head, f.f[1 - e.who].stamina);
      printf("\n");
    }
  }
  const Stats& x = f.stats;
  printf("\n%s%s after %.0f real seconds (%.0f of fighting), round %d", resultName(f.result), f.late ? ", late" : "", player.now, x.seconds, f.round);
  if (f.result >= R_LOSE_KO) printf(". Lonnie: %s", missName(f.miss));
  printf("\njabs %d/%d  rights %d/%d  slips %d  tells heard %d missed %d  shots %d takedowns %d  elbows %d  thrown off %d  taken %d  longest quiet spell %.1fs\n",
         x.jabsLanded, x.jabs, x.rightsLanded, x.rights, x.slips, x.tellsHeard, x.tellsMissed, x.shots, x.takedowns, x.elbows, x.thrownOff, x.taken, quietest);
  return 0;
}
