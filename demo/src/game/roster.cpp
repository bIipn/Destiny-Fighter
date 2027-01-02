#include "game/library.h"
#include "audio/audio.h"
#include "game/roster.h"
#include <cstdio>
#include "asset/formats.h"
#include "gfx/render.h"
#include "platform/platform.h"

namespace game {
const Entry kRoster[] = {
  {"everett", "EVERETT", "5'8\"   185 lb", "Power wrestler", "Strong as a gate post. Gets hold of you and up you go.", "Grabs you, lifts you and puts you down hard"},
  {"nathan", "NATHAN", "5'11\"   160 lb", "Long-range brawler", "All arms. Hits you from the next county.", "One huge looping right hand"},
  {"jonathan", "JONATHAN", "5'8\"   155 lb", "Pressure boxer", "Walks you down and goes to work on the body.", "Left hook to the liver, the same hand upstairs"},
  {"billy", "BILLY", "5'2\"   125 lb", "Counter-puncher", "Quickest hands in the lot. Good luck finding him.", "Goes under and comes up with three"},
  {"raul", "RAUL", "5'8\"   230 lb", "Infighter", "Built like a bank vault, and he dances better.", "A belly bump that takes you off your feet"},
  {"boone", "BOONE", "6'0\"   185 lb", "Wrestler with a jab", "Welder by day. Five hundred dollars richer by night.", "A double-leg nobody stuffs"},
  {"truck", "TRUCK", "6'6\"   280 lb", "Slugger", "Slow, sure, and heavier than he looks.", "The wide right that built the legend", true},
  {"tizon", "TIZÓN", "6'11\"   700 lb", "Brute", "Climbed out of a flare pit. Still smoking.", "Both fists into the ground, and it shakes", true, true, GORE_EMBERS},
  {"thicket", "BIG THICKET", "6'10\"   600 lb", "Grappler", "Nobody believes in him until he picks them up.", "Lifts you overhead and throws you", true, true},
  {"chupa", "CHUPACABRA", "5'6\"   120 lb", "Ambusher", "Every goat in the county knows this one.", "A leap from ten feet away", false, true},
  {"sabine", "SABINE JACK", "6'5\"   485 lb", "Swamp wrestler", "Older than the bridge and meaner than the heat.", "Spins, and the tail takes your legs", true, true},
  {"lechuza", "LA LECHUZA", "5'9\"   140 lb", "Diver", "If you heard her, she missed.", "A silent swoop, talons first", false, true},
  {"jack", "JACKALOPE", "5'11\"   190 lb", "Kicker", "Don't stand behind him. Don't stand in front, either.", "Both back feet at once", false, true},
  {"pumpjack", "PUMPJACK", "6'11\"   1,900 lb", "Machine", "Runs day and night. Never once asked why.", "One slow punch, straight through a guard", true, true, GORE_SPARKS},
  {"marfa", "MARFA", "6'1\"   weight unknown", "Trickster", "The lights over the desert. Now you know.", "Gone, and then behind you", false, true, GORE_LIGHTS},
};
const int kRosterSize = int(sizeof kRoster / sizeof kRoster[0]);
const char* const kStatNames[STATS] = {"POWER", "SPEED", "CHIN", "WIND", "WRESTLING"};

int rosterIndex(const char* id) { for (int i = 0; i < kRosterSize; i++) if (!strcmp(kRoster[i].id, id)) return i; return -1; }
static bool there(const std::string& p) { FILE* f = fopen((plat::assetRoot() + p).c_str(), "rb"); if (f) fclose(f); return f; }
static i8 known[64] = {}; static bool gComing = false;
void moreFiles(bool all) { gComing = !all; memset(known, 0, sizeof known); forgetMissing(); aud::moreFiles(); }
bool moreComing() { return gComing; }
bool available(int w) { if (w < 0 || w >= kRosterSize) return false; if (!known[w]) known[w] = there(gfx::phone() ? std::string("lite/") + kRoster[w].id + ".dfl" : std::string("characters/") + kRoster[w].id + ".dfm") && fight::styleIndex(kRoster[w].id) >= 0 ? 1 : -1; return known[w] > 0; }

Look lookOf(int w) { const Entry& e = kRoster[w]; Look l; l.id = e.id; l.spare = e.big ? "truck" : "boone"; l.heavy = e.big; l.beast = e.beast; l.versus = true; const int st = fight::styleIndex(e.id); l.vanish = st >= 0 && fight::kStyles[st].sig.vanish; l.temper = e.big || e.beast ? FACE_ANGRY : FACE_CALM; return l; }

const std::string& nameOf(int w) {
  static std::vector<std::string> names; if (names.empty()) {
    for (int i = 0; i < kRosterSize; i++) names.push_back(kRoster[i].name);
    std::vector<u8> d; const std::string p = std::string(plat::assetRoot()) + "private/names.txt"; FILE* f = fopen(p.c_str(), "rb"); if (f) fclose(f);
    if (f && readFile(p.c_str(), d)) { std::string s(d.begin(), d.end()), line; for (char c : s + "\n") { if (c != '\n' && c != '\r') { line += c; continue; } const size_t gap = line.find(' '); if (gap != std::string::npos && line[0] != '#') { const int i = rosterIndex(line.substr(0, gap).c_str()); size_t from = line.find_first_not_of(' ', gap); if (i >= 0 && from != std::string::npos) { std::string n = line.substr(from); for (char& k : n) if (k >= 'a' && k <= 'z') k = char(k - 32); names[size_t(i)] = n; } } line.clear(); } }
  }
  return names[size_t(w)];
}

float statOf(int w, int k) {
  auto of = [k](const fight::Style& s) { switch (k) { case 0: return s.power * 0.75f + s.kick * 0.25f; case 1: return s.speed * 0.7f + s.pace * 0.3f; case 2: return s.chin; case 3: return s.gas; default: return (s.shoot + s.sprawl + s.ground + s.escape) * 0.25f; } };
  const int me = fight::styleIndex(kRoster[w].id); if (me < 0) return 0.5f; float lo = 1e9f, hi = -1e9f; for (int i = 0; i < fight::kNumStyles; i++) { const float v = of(fight::kStyles[i]); lo = minf(lo, v); hi = maxf(hi, v); }
  return hi - lo < 1e-4f ? 0.6f : 0.22f + 0.78f * (of(fight::kStyles[me]) - lo) / (hi - lo);
}
}
