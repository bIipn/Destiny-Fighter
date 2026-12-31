// How does the fight feel? Plays whole fights with the real bodies and measures what a player would see:
// do they ever freeze, does a hit show, do moves join smoothly, do feet stay put, do they face each other, do arms go through bodies?
//   feel_test [fights] [pictures a second] [player]        DF_ASSETS says where the assets are
#include <algorithm>
#include <cstdarg>
#include <cstdio>
#include <cstdlib>
#include <deque>
#include <map>
#include "fight_bots.h"
#include "game/duel.h"
#include "game/pace.h"
#include "game/touch.h"
#include "platform/platform.h"
using namespace fight;

// Stand-ins for the parts of the game that need a screen.
namespace gfx { static std::deque<Mesh> gM; int addModel(const char* p) { gM.emplace_back(); if (!loadMesh(p, gM.back())) { gM.pop_back(); return -1; } return int(gM.size()) - 1; } const Mesh& mesh(int m) { return gM[size_t(m)]; } bool loadMaterialFile(const char*, u32) { return true; } bool ready(const char*) { return true; } void dropModel(int) {} }
namespace plat { double seconds() { return 0; } const char* assetRoot() { const char* a = getenv("DF_ASSETS"); return a ? a : "assets/"; } }
void logf(const char* f, ...) { va_list v; va_start(v, f); vfprintf(stderr, f, v); va_end(v); fputc('\n', stderr); }

static float share(std::vector<float> v, float k) { if (v.empty()) return 0; std::sort(v.begin(), v.end()); return v[size_t(k * float(v.size() - 1))]; }
static float mean(const std::vector<float>& v) { double s = 0; for (float x : v) s += x; return v.empty() ? 0 : float(s / double(v.size())); }
static float DT_MS(float scale) { return 1000.0f / 60.0f / scale; }
static const int KEY[] = {B_HEAD, B_SPINE2, B_PELVIS, B_L_FORE, B_R_FORE, B_L_HAND, B_R_HAND, B_L_CALF, B_R_CALF, B_L_FOOT, B_R_FOOT};

struct Watch { float t, angle = 0, move = 0, back = 0; vec3 head, dir, hips; quat q; int who; bool elbow; Move m; bool heavy; State from; };

int main(int argc, char** argv) {
  const int fights = argc > 1 ? atoi(argv[1]) : 12; const float fps = argc > 2 ? strtof(argv[2], nullptr) : 60; Skill who = AVERAGE_BOT; if (argc > 3 && !strcmp(argv[3], "idle")) who = IDLE_BOT; if (argc > 3 && !strcmp(argv[3], "masher")) who = MASHER_BOT; if (argc > 3 && !strcmp(argv[3], "good")) who = GOOD_BOT; if (argc > 3 && !strcmp(argv[3], "shoots")) who = TRICKS[3];
  const bool tellJumps = getenv("FEEL_JUMPS") != nullptr, tellHits = getenv("FEEL_HITS") != nullptr;           // print every one of them
  game::Duel duel; if (!duel.create()) { printf("no fighters\n"); return 1; }
  game::Skin skin[2]; for (int i = 0; i < 2; i++) skin[i].create(duel.a[i]); printf("skin points: %d and %d; arms %.3f %.3f %.3f %.3f | %.3f %.3f %.3f %.3f\n", int(skin[0].points.size()), int(skin[1].points.size()), double(skin[0].arm[0]), double(skin[0].arm[2]), double(skin[0].arm[4]), double(skin[0].arm[6]), double(skin[1].arm[0]), double(skin[1].arm[2]), double(skin[1].arm[4]), double(skin[1].arm[6]));

  std::vector<float> holds, clinches, moving, angles[4], shoves[4], pops, facing[2], arms, calm, slide[2], stops; std::map<int, std::vector<float>> clip, stateMotion; double played = 0, still = 0, longest = 0, lone[2] = {0, 0}; int landed = 0, bigPops = 0; std::map<std::string, int> popAt; std::map<int, std::vector<float>> trunks; std::map<std::string, std::vector<float>> slideIn; int tick = 0;
  for (int k = 0; k < fights; k++) {
    Fight f, was; Setup s; s.seed = u32(k * 31 + 5); s.teach = k % 3 == 0; s.round = k % 3 + 1; f.begin(s); was = f; duel.reset(f); ::Bot bot(who, u32(k + 1)); game::Pace pace; float t = 0, frozen = 0, hold = -1, clinch = -1, lastHit = -9; vec3 old[2][16], vel[2][16]; bool first = true; std::vector<Watch> watch; vec3 feet[2][2];
    while (f.phase == PH_FIGHT && t < 200) {
      const float dt = 1 / fps; t += dt; played += dt; bool struck = false;
      const float gone = pace.run(dt, f, [&] {
        was = f; Input in = bot.play(f); f.step(in); if (f.timeScale < 0.45f && f.read < 0.5f) stops.push_back(DT_MS(f.timeScale));
        for (int i = 0; i < f.numEv; i++) { const Event& e = f.ev[i]; duel.event(e, f); if (e.type == E_HIT || e.type == E_ELBOW) { int o = 1 - int(e.who); Watch w; w.t = t; w.who = o; w.elbow = e.type == E_ELBOW; w.m = e.move; w.head = duel.a[o].headCenter(); w.dir = duel.a[o].faceDir(); w.hips = duel.a[o].bone(B_PELVIS); w.q = duel.a[o].bones[B_HEAD].q; w.heavy = e.power > 0.45f; w.from = was.f[o].state; watch.push_back(w); landed++; struck = true; lastHit = t; } }
        return f.phase == PH_FIGHT;
      });
      duel.update(was, f, pace.alpha, gone, dt);
      for (int i = 0; i < 2; i++) skin[i].update(duel.a[i]);
      const State now = f.f[BOONE].state; const bool tied = together(now);
      // ---- frozen?
      if (now == P_STUFF && hold < 0) hold = t; if (hold >= 0 && now != P_STUFF && now != P_CHOKE) { holds.push_back(t - hold); hold = -1; }
      if (now == P_CLINCH_IN && clinch < 0) clinch = t; if (clinch >= 0 && now != P_CLINCH_IN && now != P_CLINCH) { clinches.push_back(t - clinch); clinch = -1; }
      if (!first) {
        float both = 0; for (int i = 0; i < 2; i++) { float sum = 0; for (int j = 0; j < 11; j++) { vec3 p = duel.a[i].bone(KEY[j]), v = (p - old[i][j]) * fps; sum += length(v); vec3 rel = v - (duel.a[i].bone(B_PELVIS) - old[i][2]) * fps, dv = v - vel[i][j]; vel[i][j] = v; (void)rel; float jump = length(dv) / fps; pops.push_back(jump); const bool hand = KEY[j] == B_L_HAND || KEY[j] == B_R_HAND || KEY[j] == B_L_FORE || KEY[j] == B_R_FORE; if (jump > 0.10f && !hand) { if (tellJumps) printf("jump k%d t%.2f %s %s frame %d was %s joint %d %.2f m\n", k, double(t), i ? "Truck" : "Boone", stateName(f.f[i].state), f.f[i].frame, stateName(was.f[i].state), KEY[j], double(jump)); bigPops++; popAt[std::string(i ? "Truck " : "Boone ") + stateName(f.f[i].state) + (f.f[i].state == S_ATTACK ? std::string(" ") + moveName(f.f[i].move) : "")]++; } } both += sum / 22; }
        moving.push_back(both); stateMotion[now].push_back(both); if (both < 0.06f && f.f[BOONE].state != S_KO && f.f[TRUCK].state != S_KO) { frozen += dt; still += dt; longest = std::max(longest, double(frozen)); } else { if (frozen > 0.35f && getenv("FEEL_STILL")) printf("still for %.2f s, now %s and %s\n", frozen, stateName(State(now)), stateName(f.f[1].state)); frozen = 0; }
        // ---- feet
        for (int i = 0; i < 2; i++) for (int j = 0; j < 2; j++) { vec3 p = duel.a[i].footPos(j); bool down = p.y < 0.105f * duel.a[i].scale && feet[i][j].y < 0.105f * duel.a[i].scale; if (down && f.f[i].state != S_KO) { float v = length(flat(p - feet[i][j])) * fps; if (v < 6) { slide[tied].push_back(v); slideIn[std::string(i ? "Truck " : "Boone ") + stateName(f.f[i].state)].push_back(v); } lone[tied] += dt; } }
      }
      first = false; for (int i = 0; i < 2; i++) { for (int j = 0; j < 11; j++) old[i][j] = duel.a[i].bone(KEY[j]); for (int j = 0; j < 2; j++) feet[i][j] = duel.a[i].footPos(j); }
      // ---- does a hit show?
      for (auto& w : watch) { if (t - w.t > 0.30f) continue; const game::Actor& a = duel.a[w.who]; w.angle = maxf(w.angle, length(toRotVec(normalize(a.bones[B_HEAD].q * conj(w.q)))) / DEG); w.move = maxf(w.move, length((a.headCenter() - w.head) - (a.bone(B_PELVIS) - w.hips))); w.back = maxf(w.back, length(flat(a.bone(B_PELVIS) - w.hips))); }
      if (!struck && t - lastHit > 1.0f && !tied && k % 4 == 0) { static quat q0; static float t0 = -1; static float ang = 0; if (t0 < 0 || t < t0 || t - t0 > 0.30f) { if (t0 >= 0 && t > t0) calm.push_back(ang); t0 = t; q0 = duel.a[1].bones[B_HEAD].q; ang = 0; } ang = maxf(ang, length(toRotVec(normalize(duel.a[1].bones[B_HEAD].q * conj(q0)))) / DEG); }
      // ---- facing each other
      if (!tied) for (int i = 0; i < 2; i++) if (f.f[i].state == S_IDLE || f.f[i].state == S_ATTACK) { vec3 to = flat(duel.a[1 - i].bone(B_PELVIS) - duel.a[i].bone(B_PELVIS)); facing[i].push_back(fabsf(wrapPi(yawOf(to) - duel.a[i].yaw)) / DEG); }
      // ---- arms through bodies
      if (length(flat(duel.a[0].bone(B_PELVIS) - duel.a[1].bone(B_PELVIS))) < 1.5f) { float deep = 0; for (int i = 0; i < 2; i++) for (int side = 0; side < 2; side++) for (int j = 0; j < 7; j++) deep = maxf(deep, skin[i].arm[j] - skin[1 - i].outside(armPoint(duel.a[i], side, j))); deep = minf(deep, 0.4f); arms.push_back(deep * 100); clip[now].push_back(deep * 100);
        if (++tick % 6 == 0) { float in = 0; for (int j = 0; j < skin[0].torso; j += 3) in = maxf(in, -skin[1].outside(skin[0].at[size_t(j)], nullptr, true)); trunks[now].push_back(minf(in, 0.4f) * 100); } }
    }
    for (auto& w : watch) { int c = w.elbow ? 3 : w.who == BOONE ? 0 : w.m == MV_JAB ? 1 : 2; angles[c].push_back(w.angle); shoves[c].push_back(w.back * 100); if (tellHits) printf("blow fight %d at %.2f %s by %s: head %.0f deg, %.0f cm from the hips, pushed %.0f cm, he was in %s\n", k, double(w.t), w.elbow ? "elbow" : moveName(Move(w.m)), w.who == BOONE ? "Truck" : "Boone", double(w.angle), double(w.move * 100), double(w.back * 100), stateName(State(w.from))); }
  }
  auto line = [](const char* n, const std::vector<float>& v, const char* unit) { printf("  %-34s %5d  middle %6.2f  worst tenth %6.2f / %6.2f  most %6.2f %s\n", n, int(v.size()), double(share(v, 0.5f)), double(share(v, 0.1f)), double(share(v, 0.9f)), double(share(v, 1)), unit); };
  printf("%d fights, %.0f s played at %.0f pictures a second, player: %s\n", fights, played, double(fps), who.name);
  printf("1 FREEZING\n"); line("held by the neck", holds, "s"); line("clinch", clinches, "s"); printf("  no visible movement: %.1f s in all, longest %.2f s\n", still, longest); for (auto& m : stateMotion) if (together(State(m.first))) printf("    %-16s average joint speed %.2f m/s, calmest tenth %.2f\n", stateName(State(m.first)), double(mean(m.second)), double(share(m.second, 0.1f)));
  printf("2 HITS THAT SHOW (%d landed)\n", landed); line("head turn, just standing", calm, "deg"); const char* nm[4] = {"Boone is hit", "Truck takes a jab", "Truck takes a right hand", "Truck takes an elbow"}; for (int c = 0; c < 4; c++) { line(nm[c], angles[c], "deg"); line("   pushed back", shoves[c], "cm"); } line("pause on impact", stops, "ms");
  printf("3 JOINS AND FEET\n  head, hips or feet jump over 10 cm in one picture: %d (%.2f a second)\n", bigPops, bigPops / played); std::vector<std::pair<int, std::string>> pp; for (auto& p : popAt) pp.push_back({p.second, p.first}); std::sort(pp.rbegin(), pp.rend()); for (size_t i = 0; i < pp.size() && i < 9; i++) printf("    %4d  %s\n", pp[i].first, pp[i].second.c_str());
  for (int c = 0; c < 2; c++) { double cm = 0; int bad = 0; for (float v : slide[c]) { cm += v / fps * 100; if (v > 0.25f) bad++; } printf("  planted feet slide %s: %.1f cm a second, sliding %.1f%% of the time\n", c ? "tied up" : "on the feet", cm / maxf(float(lone[c]), 0.01f), slide[c].empty() ? 0.0 : 100.0 * bad / double(slide[c].size())); }
  { std::vector<std::pair<float, std::string>> r; for (auto& c : slideIn) { float cm = 0; for (float v : c.second) cm += v / fps * 100; char b[96]; snprintf(b, sizeof b, "%-20s %5.1f cm a second over %.1f s", c.first.c_str(), double(mean(c.second) * 100), double(c.second.size()) / double(fps)); r.push_back({cm, b}); } std::sort(r.rbegin(), r.rend()); for (size_t i = 0; i < r.size() && i < 10; i++) printf("    %6.0f cm  %s\n", double(r[i].first), r[i].second.c_str()); }
  line("Boone faces Truck", facing[0], "deg off"); line("Truck faces Boone", facing[1], "deg off");
  printf("4 ARMS THROUGH BODIES\n"); line("deepest arm", arms, "cm"); { int n = 0; for (float a : arms) if (a > 2.5f) n++; printf("  deeper than 2.5 cm: %.1f%% of the time they are close\n", arms.empty() ? 0.0 : 100.0 * n / double(arms.size())); } for (auto& c : clip) if (c.second.size() > 20) printf("    %-16s middle %5.1f  worst tenth %5.1f  most %5.1f cm\n", stateName(State(c.first)), double(share(c.second, 0.5f)), double(share(c.second, 0.9f)), double(share(c.second, 1)));
  printf("  chest and belly inside the other man\n"); for (auto& c : trunks) if (c.second.size() > 5) printf("    %-16s middle %5.1f  worst tenth %5.1f  most %5.1f cm\n", stateName(State(c.first)), double(share(c.second, 0.5f)), double(share(c.second, 0.9f)), double(share(c.second, 1)));
  return 0;
}
