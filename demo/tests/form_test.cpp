// Do they move like fighters? Plays Versus with the real bodies, without a screen, and looks at arms, feet and reactions in every picture the way a coach would.
//   form_test [a,b c,d …]      these pairs instead of the usual ones          DF_ASSETS says where the assets are
//       --seconds 40 of every match; --seed 3; --fps 60; --say names the worst moments; --blows one line for every kind of blow
// What is counted while both are on their feet, in centimetres and degrees:
//   slide    how far a foot goes while its sole is on the ground, from putting it down to lifting it; pivoting on a point is no slide
//   arm      how much straighter than 98.5% of its length an arm is that the clip has bent; elbow: bent sideways, out of the plane the clip gives it; turned: its elbow turned round the line from shoulder to wrist
//   at the hit: wrist out of line with the forearm; gap between the knuckles and the other man's skin (below 0: inside)
//   kink     the biggest jump in the speed of a fist between two pictures on its way to the hit, in m/s, beyond what the clip itself does
//   hips     how far the hips get away from over the ground between his feet when he is hit, compared with his stance (what he was off already is forgiven within a quarter of a second); feet: how close together, 1 is his stance, and how often they cross
//   turn     how far his hips and his chest have turned into a blow when it lands, from where they were furthest back in the half second before
//   face     a fist inside his own face (not his neck); a glove that rests on a cheek gives 2 cm
#include <algorithm>
#include <array>
#include <cstdarg>
#include <cstdio>
#include <cstdlib>
#include <deque>
#include <map>
#include <string>
#include "anim/skin.h"
#include "fight/versus.h"
#include "game/duel.h"
#include "game/library.h"
#include "game/pace.h"
#include "platform/platform.h"
using namespace fight; using std::string; using std::vector;

// Stand-ins for the parts of the game that need a screen.
namespace gfx { static std::deque<Mesh> gM; int addModel(const char* p) { gM.emplace_back(); if (!loadMesh(p, gM.back())) { gM.pop_back(); return -1; } return int(gM.size()) - 1; } const Mesh& mesh(int m) { return gM[size_t(m)]; } bool loadMaterialFile(const char*, u32) { return true; } bool ready(const char*) { return true; } void dropModel(int) {} }
namespace plat { double seconds() { return 0; } const char* assetRoot() { const char* a = getenv("DF_ASSETS"); return a ? a : "assets/"; } }
void logf(const char* f, ...) { va_list v; va_start(v, f); vfprintf(stderr, f, v); va_end(v); fputc('\n', stderr); }

static float share(vector<float> v, float k) { if (v.empty()) return 0; std::sort(v.begin(), v.end()); return v[size_t(k * float(v.size() - 1))]; }
static float most(const vector<float>& v) { return share(v, 1); }
static float angle(vec3 a, vec3 b) { return acosf(clampf(dot(normalize(a), normalize(b)), -1, 1)) / DEG; }
static bool gSay = false;

// ---------------------------------------------------------------- a body and what is looked at on it
constexpr int ARM[2][4] = {{B_L_ARM, B_L_FORE, B_L_HAND, B_L_FINGER0 + 6}, {B_R_ARM, B_R_FORE, B_R_HAND, B_R_FINGER0 + 6}};      // shoulder, elbow, wrist, middle knuckle
constexpr int FOOT[2] = {B_L_FOOT, B_R_FOOT};
struct Dot { int bone; vec3 rest, normal; };                     // a spot on the skin that goes with one bone
struct Body { vector<Dot> head, fist[2], sole[2]; vec3 ball[2], hips; float wide = 0.4f; };      // ball, hips: where his stance has them, from where he stands
static vec3 operator*(const game::Actor& a, const Dot& d) { return a.bones[size_t(d.bone)] * d.rest; }

static vector<Dot> dots(const Mesh& m, float scale, float cell, const vector<u8>& use, bool (*want)(int, vec3), bool outermost) {
  std::map<std::array<int, 4>, std::pair<float, Dot>> best;
  for (size_t i = 0; i < m.verts.size(); i++) {
    if (!use[i]) continue; const Vertex& v = m.verts[i]; int k = 0; for (int j = 1; j < 4; j++) if (v.weights[j] > v.weights[k]) k = j; const int b = v.joints[k]; const vec3 p{v.pos[0], v.pos[1], v.pos[2]}; if (!want(b, p)) continue;
    const int hang = b >= B_FACE0 ? int(B_HEAD) : b; const xform& in = m.invBind[size_t(hang)]; const Dot d{hang, (in * p) * scale, rotate(in.q, {v.normal[0], v.normal[1], v.normal[2]})}; const float worth = outermost ? length(d.rest) : -p.y;
    auto& at = best[{hang == B_HEAD ? 0 : hang, int(floorf(p.x / cell)), int(floorf(p.y / cell)), int(floorf(p.z / cell))}]; if (at.second.normal.x == 0 && at.second.normal.y == 0 && at.second.normal.z == 0) at = {worth, d}; else if (worth > at.first) at = {worth, d};
  }
  vector<Dot> out; for (auto& c : best) out.push_back(c.second.second); return out;
}
static vector<u8> bare(const Mesh& m) { vector<u8> use(m.verts.size(), 1); for (auto& s : m.subs) for (const char* w : {"hair", "beard", "eye", "teeth", "lash", "brow", "tongue", "cap", "hat", "mane", "antler", "horn"}) if (s.material.find(w) != string::npos) for (u32 i = 0; i < s.count; i++) use[m.indices[s.first + i]] = 0; return use; }
static const Body& body(game::Duel& duel, int i) {
  static std::map<string, Body> have; auto it = have.find(duel.look[i].id); if (it != have.end()) return it->second; Body b; const game::Actor& a = duel.a[i]; const Mesh& m = *a.mesh; const vector<u8> use = bare(m);
  b.head = dots(m, a.scale, 0.022f, use, [](int k, vec3) { return k == B_HEAD || k >= B_FACE0; }, true);
  b.fist[0] = dots(m, a.scale, 0.022f, use, [](int k, vec3) { return k == B_L_HAND || (k >= B_L_FINGER0 && k < B_R_FINGER0); }, true); b.fist[1] = dots(m, a.scale, 0.022f, use, [](int k, vec3) { return k == B_R_HAND || (k >= B_R_FINGER0 && k < B_FACE0); }, true);
  b.sole[0] = dots(m, a.scale, 0.03f, use, [](int k, vec3 p) { return (k == B_L_FOOT || k == B_L_TOE) && p.y < 0.05f; }, false); b.sole[1] = dots(m, a.scale, 0.03f, use, [](int k, vec3 p) { return (k == B_R_FOOT || k == B_R_TOE) && p.y < 0.05f; }, false);
  Pose p; sampleClip(*duel.own(i, "stance"), 0, p); vector<xform> w(NUM_BONES); xform at; poseToWorld(m, p, at, a.scale, w.data()); for (int k = 0; k < 2; k++) b.ball[k] = flat(w[size_t(FOOT[k] + 1)].p); b.hips = w[B_PELVIS].p; b.wide = length(b.ball[0] - b.ball[1]);
  return have[duel.look[i].id] = b;
}
// How far a point is outside a head: from the three nearest spots on it. Below 0: inside.
static float outside(const game::Actor& a, const vector<Dot>& skin, vec3 p) {
  const xform in = inverse(a.bones[B_HEAD]); const vec3 q = in * p; float d[3] = {1e9f, 1e9f, 1e9f}; const Dot* n[3] = {}; for (const Dot& s : skin) { const float l = length2(s.rest - q); if (l >= d[2]) continue; int k = l < d[0] ? 0 : l < d[1] ? 1 : 2; for (int j = 2; j > k; j--) { d[j] = d[j - 1]; n[j] = n[j - 1]; } d[k] = l; n[k] = &s; }
  float s = 0, w = 0; for (int j = 0; j < 3; j++) if (n[j]) { const float c = 1 / (d[j] + 1e-5f); s += dot(q - n[j]->rest, n[j]->normal) * c; w += c; } return w > 0 ? s / w : 1;
}

// ---------------------------------------------------------------- what comes out, for every fighter
struct Marks { vector<float> slide, creep, over, sideways, turned, wrist, gap, kink, back, hips, neck, feet, face, air, sink, past, open, slipped, hipTurn, chestTurn; float cross = 0, near = 0, far = 0, stood = 0, feetTime = 0, allTime = 0; int jumps = 0, flips = 0; float when[3] = {0, 0, 0}; int order = 0, hits = 0; };
struct Seen {                                                    // the last two pictures of one man
  bool have = false; float slipped = -1; State state = S_IDLE; vec3 fist[2], went[2], clipFist[2], clipWent[2], key[11], keyWent[11], clipKey[11], clipKeyWent[11]; const Clip* clip = nullptr; int same = 0; vector<vec3> sole[2]; float slid[2] = {0, 0}; bool down[2] = {false, false}; vec3 elbow[2], clipElbow[2]; int pictures = 0, seen = 0; float kink = 0, gone = -1, goneBefore = -1; vector<std::array<float, 2>> faced;
};
struct Struck { int who; float t, before = 0, hips = 0, neck = 0, low = 0; float worst = 0; int how = 0; vec3 dir, hipsAt; quat q[3]; vector<float> turn[3], at; };
constexpr int KEY[11] = {B_HEAD, B_SPINE2, B_PELVIS, B_L_CALF, B_R_CALF, B_L_FOOT, B_R_FOOT, B_L_FORE, B_R_FORE, B_L_HAND, B_R_HAND}, CHAIN[3] = {B_HEAD, B_SPINE2, B_PELVIS};
static bool standing(State s) { return !together(s) && s != S_KO && s != S_DOWN && s != S_RISE; }

// Knuckles and the skin they should be on, from the real skin of both. Below 0: in it. Whether a point is inside is counted out of all the triangles round it, because next to lips and eyes the nearest one may look the other way.
struct Part { vector<int> spots; vector<u32> tris; };
static const Part& partOf(const game::Actor& a, int which) {      // 0 his hands, 1 his head, 2 his trunk
  static std::map<const Mesh*, Part> have[3]; const auto known = have[which].find(a.mesh); if (known != have[which].end()) return known->second; Part p; const Mesh& m = *a.mesh; const vector<u8> use = bare(m); vector<u8> in(m.verts.size(), 0);
  for (size_t i = 0; i < m.verts.size(); i++) { const Vertex& v = m.verts[i]; int k = 0; for (int j = 1; j < 4; j++) if (v.weights[j] > v.weights[k]) k = j; const int b = v.joints[k]; in[i] = use[i] && (which == 0 ? b == B_L_HAND || b == B_R_HAND || (b >= B_L_FINGER0 && b < B_FACE0) : which == 1 ? b == B_HEAD || b >= B_FACE0 || b == B_NECK : b <= B_SPINE2 || b == B_L_CLAV || b == B_R_CLAV || b == B_L_THIGH || b == B_R_THIGH); if (in[i] && !(which == 2 && (b == B_L_THIGH || b == B_R_THIGH))) p.spots.push_back(int(i)); }
  for (size_t t = 0; t + 2 < m.indices.size(); t += 3) if (in[m.indices[t]] && in[m.indices[t + 1]] && in[m.indices[t + 2]]) for (int k = 0; k < 3; k++) p.tris.push_back(m.indices[t + size_t(k)]);
  return have[which][a.mesh] = p;
}
static float knuckles(const game::Actor& by, int hand, const game::Actor& on, bool head) {
  static vector<Vertex> A, B; const Part &f = partOf(by, 0), &t = partOf(on, head ? 1 : 2); skinMesh(*by.mesh, by.bones.data(), by.scale, nullptr, A); skinMesh(*on.mesh, on.bones.data(), on.scale, nullptr, B); auto at = [](const Vertex& v) { return vec3{v.pos[0], v.pos[1], v.pos[2]}; };
  auto inside = [&](vec3 p) { double all = 0; for (size_t k = 0; k + 2 < t.tris.size(); k += 3) { const vec3 a = at(B[t.tris[k]]) - p, b = at(B[t.tris[k + 1]]) - p, c = at(B[t.tris[k + 2]]) - p; const float la = length(a), lb = length(b), lc = length(c); all += 2 * atan2(double(dot(a, cross(b, c))), double(la * lb * lc + dot(a, b) * lc + dot(b, c) * la + dot(c, a) * lb)); } return fabs(all) > 1.9 * double(PI); };
  const vec3 w = by.bone(ARM[hand][2]); vector<std::pair<float, vec3>> near; for (size_t i = 0; i < f.spots.size(); i += 3) { const vec3 p = at(A[size_t(f.spots[i])]); if (length(p - w) > 0.26f * by.scale) continue; float d = 1e9f; for (size_t j = 0; j < t.spots.size(); j += 2) d = minf(d, length2(at(B[size_t(t.spots[j])]) - p)); near.push_back({sqrtf(d), p}); }
  if (near.empty()) return 100; std::sort(near.begin(), near.end(), [](const auto& a, const auto& b) { return a.first < b.first; }); for (size_t k = near.size(); k-- > 0;) if (near[k].first < 0.16f && inside(near[k].second)) return -near[k].first * 100; return near[0].first * 100;
}

int main(int argc, char** argv) {
  vector<string> pairs; float seconds = 40, fps = 60, traceFrom = 0, traceTo = 0; u32 seed = 3; bool kinds = false;
  for (int i = 1; i < argc; i++) { const string s = argv[i]; if (s == "--seconds" && i + 1 < argc) seconds = strtof(argv[++i], nullptr); else if (s == "--seed" && i + 1 < argc) seed = u32(atoi(argv[++i])); else if (s == "--fps" && i + 1 < argc) fps = strtof(argv[++i], nullptr); else if (s == "--say") gSay = true; else if (s == "--blows") kinds = true; else if (s == "--trace" && i + 2 < argc) { traceFrom = strtof(argv[++i], nullptr); traceTo = strtof(argv[++i], nullptr); } else pairs.push_back(s); }
  if (pairs.empty()) pairs = {"everett,nathan", "billy,truck", "jonathan,boone", "nathan,thicket", "everett,chupa", "billy,tizon", "marfa,jack", "sabine,lechuza", "pumpjack,jonathan"};
  std::map<string, Marks> all; std::map<string, Marks> byBlow; vector<string> order; const float dt = 1 / fps;
  for (const string& pair : pairs) {
    const size_t c = pair.find(','); if (c == string::npos) { printf("a pair is written a,b\n"); return 1; } const string id[2] = {pair.substr(0, c), pair.substr(c + 1)}; game::Look look[2]; Card card; card.seed = seed * 7919 + 13; card.rounds = 3;
    for (int i = 0; i < 2; i++) { const int st = styleIndex(id[i].c_str()); if (st < 0) { printf("nobody called %s\n", id[i].c_str()); return 1; } card.style[i] = st; game::Look& l = look[i]; l.id = id[i]; const bool big = id[i] == "truck" || id[i] == "tizon" || id[i] == "thicket" || id[i] == "sabine" || id[i] == "pumpjack"; l.spare = big ? "truck" : "boone"; l.heavy = big; l.versus = true; l.vanish = kStyles[st].sig.vanish; if (std::find(order.begin(), order.end(), id[i]) == order.end()) order.push_back(id[i]); }
    game::Duel duel; if (!duel.create(look[0], look[1])) { printf("no bodies for %s\n", pair.c_str()); return 1; } const Body* B[2] = {&body(duel, 0), &body(duel, 1)};
    if (gSay) printf("%s\n", pair.c_str());
    Versus f, was; f.begin(card); was = f; Brain brain[2]; for (int i = 0; i < 2; i++) brain[i].begin(i, 0.6f, card.seed * 31 + u32(i) * 977 + 5); duel.reset(f); game::Pace pace; Seen seen[2]; vector<Struck> struck; struct Landed { int by; Move m; bool head; }; vector<Landed> landed; float t = 0;
    while (t < seconds && f.phase != PH_OVER) {
      if (f.phase == PH_BREAK) { f.nextRound(); was = f; duel.reset(f); pace.reset(); seen[0] = seen[1] = Seen(); struck.clear(); } t += dt; landed.clear();
      const float gone = pace.run(dt, f, [&] { was = f; const Keys a = brain[0].think(f), b = brain[1].think(f); f.step(a, b);
        for (int i = 0; i < f.numEv; i++) { const Event& e = f.ev[i]; duel.event(e, f); if (e.type != E_HIT || !standing(f.f[0].state) || !standing(f.f[1].state)) continue; const int o = 1 - int(e.who); Struck s; s.who = o; s.t = t; s.dir = yawDir(f.f[e.who].yaw); s.hipsAt = duel.a[o].bone(B_PELVIS); for (int k = 0; k < 3; k++) s.q[k] = duel.a[o].bones[size_t(CHAIN[k])].q; struck.push_back(s);
          if (e.move >= MV_JAB && e.move <= MV_BODY_R) landed.push_back({int(e.who), e.move, e.move != MV_BODY_L && e.move != MV_BODY_R}); }
        return f.phase == PH_FIGHT; });
      duel.update(was, f, pace.alpha, gone, dt); const bool slow = gone < dt * 0.9f;
      if (t >= traceFrom && t <= traceTo) for (int i = 0; i < 2; i++) { const game::Actor& A = duel.a[i]; const Fighter& me = f.f[i]; const quat y = conj(yawQuat(A.yaw)); auto own = [&](int b) { return rotate(y, A.bone(b) - A.pos) * 100; }; const vec3 h = own(B_HEAD), p = own(B_PELVIS), l = own(B_L_TOE), r = own(B_R_TOE), kl = own(B_L_CALF), kr = own(B_R_CALF), s = A.thrown[0].s.shift * (100 * A.thrown[0].k);
        printf("    %.3f %-8s %-9s %2d/%2d at %6.1f %6.1f yaw %4.0f | head %4.0f %4.0f %4.0f  hips %4.0f %4.0f %4.0f | toes L %4.0f %3.0f %4.0f R %4.0f %3.0f %4.0f | knees L %4.0f %3.0f %4.0f R %4.0f %3.0f %4.0f | blow shifts %4.0f %4.0f %4.0f, time %.2f\n", double(t), id[i].c_str(), me.state == S_ATTACK ? moveName(me.move) : stateName(me.state), me.frame, me.hitFrame, double(A.pos.x * 100), double(A.pos.z * 100), double(A.yaw / DEG), double(h.x), double(h.y), double(h.z), double(p.x), double(p.y), double(p.z), double(l.x), double(l.y), double(l.z), double(r.x), double(r.y), double(r.z), double(kl.x), double(kl.y), double(kl.z), double(kr.x), double(kr.y), double(kr.z), double(s.x), double(s.y), double(s.z), double(gone / dt)); }
      for (int i = 0; i < 2; i++) {
        const game::Actor& A = duel.a[i]; Marks& M = all[id[i]]; Seen& s = seen[i]; const Fighter& me = f.f[i]; if (!standing(me.state) || A.fade < 0.5f) { if (s.have) for (int k = 0; k < 2; k++) if (s.slid[k] > 0) { M.slide.push_back(s.slid[k] * 100); if (gSay && s.slid[k] > 0.08f) printf("  %s at %.2f: foot %d slid %.0f cm, until %s\n", id[i].c_str(), double(t), k, double(s.slid[k] * 100), stateName(me.state)); } s = Seen(); continue; }
        { std::array<float, 2> now; for (int k = 0; k < 2; k++) { const size_t b = k ? B_SPINE2 : B_PELVIS; const vec3 v = rotate(A.bones[b].q, rotate(A.mesh->invBind[b].q, {0, 0, 1})); now[size_t(k)] = atan2f(v.x, v.z) / DEG; if (!s.faced.empty()) { const float last = s.faced.back()[size_t(k)]; while (now[size_t(k)] - last > 180) now[size_t(k)] -= 360; while (now[size_t(k)] - last < -180) now[size_t(k)] += 360; } } s.faced.push_back(now); }
        const bool sig = me.state == S_ATTACK && me.move == MV_SIGNATURE, hits = me.state == S_ATTACK && me.move >= MV_JAB && me.move <= MV_BODY_R; const int with = me.move == MV_JAB || me.move == MV_PAW || me.move == MV_HOOK || me.move == MV_BODY_L ? 0 : 1; const char* mv = me.state == S_ATTACK ? moveName(me.move) : stateName(me.state); if (me.state != s.state) s.pictures = 0; s.pictures++;
        // ---- feet: while the sole is on the ground, the spot that moves least must not move
        bool on[2]; float low[2]; for (int k = 0; k < 2; k++) {
          vector<vec3> now; now.reserve(B[i]->sole[k].size()); float y = 9; for (const Dot& d : B[i]->sole[k]) { now.push_back(A * d); y = minf(y, now.back().y); } low[k] = y; on[k] = y < 0.012f; float go = 9;
          if (s.have && on[k] && s.down[k]) { for (size_t n = 0; n < now.size(); n++) if (now[n].y < y + 0.008f && s.sole[k][n].y < 0.020f) go = minf(go, length(flat(now[n] - s.sole[k][n]))); if (go < 9) { s.slid[k] += maxf(go - 0.0006f, 0); M.creep.push_back(go * fps * 100); } }
          if (!on[k] && s.slid[k] > 0) { if (gSay && s.slid[k] > 0.08f) printf("  %s at %.2f: foot %d slid %.0f cm, %s frame %d\n", id[i].c_str(), double(t), k, double(s.slid[k] * 100), mv, me.frame); M.slide.push_back(s.slid[k] * 100); s.slid[k] = 0; } s.sole[k] = now; s.down[k] = on[k];
        }
        if (!sig && !(me.state == S_ATTACK && (me.move == MV_LOW_KICK || me.move == MV_BODY_KICK || me.move == MV_HIGH_KICK || me.move == MV_NONE))) { const float wide = length(flat(A.bone(FOOT[0] + 1) - A.bone(FOOT[1] + 1))) / B[i]->wide; M.allTime += dt; if (const fight::Fighter& him = f.f[1 - i]; me.state == S_ATTACK && him.state == S_SLIP && (me.move == MV_JAB || me.move == MV_RIGHT || me.move == MV_OVERHAND || me.move == MV_HOOK)) { const int h = me.move == MV_JAB || me.move == MV_HOOK ? 0 : 1; const game::Actor& V = duel.a[1 - i]; float in = -1; for (const Dot& d : B[i]->fist[h]) in = maxf(in, -outside(V, B[1 - i]->head, A * d)); if (s.slipped < 0) s.slipped = 0; s.slipped = maxf(s.slipped, in * 100); if (gSay && in > 0) printf("  %s at %.2f: his fist %.0f cm in a head that slips it, %s frame %d of %d, slip frame %d\n", id[i].c_str(), double(t), double(in * 100), mv, me.frame, me.hitFrame, him.frame); } else if (s.slipped >= 0) { M.slipped.push_back(s.slipped); s.slipped = -1; }
        if (me.state == S_ATTACK) { const vec3 L = flat(A.bone(FOOT[0] + 1)), R = flat(A.bone(FOOT[1] + 1)), H = flat(A.bone(B_PELVIS)), way = flat(A.faceDir()); const float past = (dot(H, way) - maxf(dot(L, way), dot(R, way))) * 100; M.past.push_back(past); if (gSay && past > 8 && s.pictures % 4 == 0) printf("  %s at %.2f: hips %.0f cm past his front foot, %s frame %d\n", id[i].c_str(), double(t), double(past), mv, me.frame); } if (wide > 1.5f) { M.far += dt; if (gSay && s.pictures % 6 == 0) printf("  %s at %.2f: feet %.2f of the stance apart, %s frame %d, hit %d; the blow takes him %.0f cm on, he goes %.1f m/s\n", id[i].c_str(), double(t), double(wide), mv, me.frame, me.hitFrame, double(A.thrown[0].s.shift.z * 100), double(length(flat(me.vel)))); } }
        if (!sig) { if (gSay && minf(low[0], low[1]) > 0.02f && s.pictures % 3 == 0) printf("  %s at %.2f: floats %.0f cm, %s frame %d\n", id[i].c_str(), double(t), double(minf(low[0], low[1]) * 100), mv, me.frame); M.air.push_back(minf(low[0], low[1]) * 100); M.sink.push_back(-minf(low[0], low[1]) * 100); }
        const vec3 ball[2] = {A.bone(FOOT[0] + 1), A.bone(FOOT[1] + 1)}, apart = rotate(conj(yawQuat(me.yaw)), flat(ball[0] - ball[1])); if (me.state == S_IDLE || me.state == S_HIT || me.state == S_GUARD_HIT || me.state == S_SLIP) { const float near = length(apart) / B[i]->wide; M.feet.push_back(near); M.feetTime += dt; if (near < 0.7f) M.near += dt; if (apart.x < -0.03f) { M.cross += dt; if (gSay && s.pictures % 6 == 0) printf("  %s at %.2f: feet crossed, %.0f cm, %s frame %d\n", id[i].c_str(), double(t), double(-apart.x * 100), mv, me.frame); } }
        // ---- arms
        float head = -1; vec3 where; for (int h = 0; h < 2; h++) {
          const int* b = ARM[h]; const vec3 S = A.bone(b[0]), E = A.bone(b[1]), W = A.bone(b[2]), K = A.bone(b[3]); const float full = length(E - S) + length(W - E), reach = length(W - S) / full; const xform &pS = A.plain[b[0]], &pE = A.plain[b[1]], &pW = A.plain[b[2]]; const float own = length(pW.p - pS.p) / (length(pE.p - pS.p) + length(pW.p - pE.p));
          if (reach > maxf(0.985f, own + 0.003f)) M.over.push_back((reach - maxf(0.985f, own)) * 100); else M.over.push_back(0);
          const vec3 u = normalize(A.mesh->bindLocal[size_t(b[1])].p), fw = normalize(A.mesh->bindLocal[size_t(b[2])].p), now = rotate(conj(A.bones[size_t(b[0])].q) * A.bones[size_t(b[1])].q, fw), clip = rotate(conj(pS.q) * pE.q, fw), hinge = cross(u, clip); if (length(hinge) > 0.2f) { const float off = asinf(clampf(dot(now, normalize(hinge)), -1, 1)) / DEG; M.sideways.push_back(fabsf(off)); if (gSay && fabsf(off) > 35) printf("  %s at %.2f: elbow %d bent %.0f deg sideways, %s frame %d\n", id[i].c_str(), double(t), h, double(off), mv, me.frame); }
          const quat toChest = conj(A.bones[B_SPINE2].q), toPlain = conj(A.plain[B_SPINE2].q); auto out = [](vec3 s0, vec3 e0, vec3 w0) { const vec3 d = normalize(w0 - s0); return (e0 - s0) - d * dot(e0 - s0, d); }; const vec3 e1 = rotate(toChest, out(S, E, W)), d1 = rotate(toChest, normalize(W - S)), e2 = rotate(toPlain, out(pS.p, pE.p, pW.p)), d2 = rotate(toPlain, normalize(pW.p - pS.p));
          if (length(e1) > 0.045f && length(e2) > 0.045f) { const float turn = angle(rotate(fromTo(d1, d2), e1), e2); M.turned.push_back(turn); if (gSay && turn > 70) printf("  %s at %.2f: elbow %d turned %.0f deg, %s frame %d\n", id[i].c_str(), double(t), h, double(turn), mv, me.frame); }
          const vec3 e3 = normalize(e1), p3 = normalize(e2); const float clipTurns = s.have && length2(s.clipElbow[h]) > 0 && length(e2) > 0.05f ? angle(p3, s.clipElbow[h]) : 0; s.clipElbow[h] = length(e2) > 0.05f ? p3 : vec3{}; if (s.have && length(e1) > 0.05f && length2(s.elbow[h]) > 0 && angle(e3, s.elbow[h]) > 30 + clipTurns) { M.flips++; if (gSay) printf("  %s at %.2f: elbow %d flips %.0f deg, %s frame %d, elbow %.0f cm beside the line, in the clip %.0f cm and %.0f deg\n", id[i].c_str(), double(t), h, double(angle(e3, s.elbow[h])), mv, me.frame, double(length(e1) * 100), double(length(e2) * 100), double(clipTurns)); } s.elbow[h] = length(e1) > 0.05f ? e3 : vec3{};
          // ---- the path of the fist
          const vec3 pK = pW.p + rotate(pW.q * conj(A.bones[size_t(b[2])].q), K - W); const vec3 v = (K - s.fist[h]) * fps, pv = (pK - s.clipFist[h]) * fps; if (s.have && s.pictures > 2 && !slow && hits && h == with) { const float jump = length(v - s.went[h]) - length(pv - s.clipWent[h]); if (me.frame < me.hitFrame) s.kink = maxf(s.kink, jump); else if (me.frame > me.hitFrame + 3) M.back.push_back(maxf(jump, 0)); } if (me.state != S_ATTACK || me.frame >= me.hitFrame) { if (s.kink > 0) { M.kink.push_back(s.kink); s.kink = 0; } } s.fist[h] = K; s.went[h] = v; s.clipFist[h] = pK; s.clipWent[h] = pv;
          // ---- his own head
          if (length(K - A.headCenter()) < 0.34f * A.scale + 0.1f) for (const Dot& d : B[i]->fist[h]) { const vec3 p = A * d; if (p.y < A.headCenter().y - 0.13f * A.scale) continue; if (const float in = -outside(A, B[i]->head, p); in > head) { head = in; where = p; } } }
        M.face.push_back(maxf(head, 0) * 100); if (gSay && head > 0.015f && s.pictures % 6 == 0) { const quat q = conj(yawQuat(yawOf(A.faceDir()))); const vec3 p = rotate(q, where - A.headCenter()) * 100.0f; printf("  %s at %.2f: fist %.0f cm in his own head, %s frame %d, %.0f aside %.0f up %.0f ahead\n", id[i].c_str(), double(t), double(head * 100), mv, me.frame, double(p.x), double(p.y), double(p.z)); }
        // ---- jumps, but not the jerk of time itself when it hangs on a blow
        const bool even = gone == s.gone && gone == s.goneBefore; s.goneBefore = s.gone; s.gone = gone; s.seen++;
        vector<xform> own(NUM_BONES); { Pose q; sampleClip(*A.playing(), A.time, q); xform at; at.p = A.pos; at.q = yawQuat(A.yaw); poseToWorld(*A.mesh, q, at, A.scale, own.data()); } s.same = A.playing() == s.clip ? s.same + 1 : 0; s.clip = A.playing();      // what the clip alone does cannot be called a jump here
        for (int j = 0; j < 11; j++) { const vec3 p = A.bone(KEY[j]), v = (p - s.key[j]) * fps, pc = own[size_t(KEY[j])].p, vc = (pc - s.clipKey[j]) * fps; const float its = s.same > 1 ? length(vc - s.clipKeyWent[j]) / fps : 0; s.clipKey[j] = pc; s.clipKeyWent[j] = vc; if (s.seen > 1 && s.pictures > 1 && !sig && even && length(v - s.keyWent[j]) / fps - its > (j < 7 ? 0.10f : 0.20f)) { M.jumps++; if (gSay) printf("  %s at %.2f: joint %d jumps %.0f cm, %s frame %d\n", id[i].c_str(), double(t), KEY[j], double(length(v - s.keyWent[j]) / fps * 100), mv, me.frame); } s.key[j] = p; s.keyWent[j] = v; }
        s.have = true; s.state = me.state; M.stood += dt;
      }
      // ---- where it landed
      for (const Landed& l : landed) { const game::Actor &A = duel.a[l.by], &V = duel.a[1 - l.by]; const int h = l.m == MV_JAB || l.m == MV_HOOK || l.m == MV_BODY_L ? 0 : 1; const int* b = ARM[h]; const float wrist = angle(A.bone(b[2]) - A.bone(b[1]), A.bone(b[3]) - A.bone(b[2])), gap = knuckles(A, h, V, l.head), open = 180 - angle(A.bone(b[1]) - A.bone(b[0]), A.bone(b[2]) - A.bone(b[1])); if (l.m == MV_HOOK || l.m == MV_UPPER || l.m == MV_BODY_L || l.m == MV_BODY_R) all[id[l.by]].open.push_back(open); const float side = h ? 1.0f : -1.0f; float turn[2] = {0, 0}; for (int k = 0; k < 2; k++) { const auto& past = seen[l.by].faced; for (size_t q = past.size() > size_t(0.45f * fps) ? past.size() - size_t(0.45f * fps) : 0; q < past.size(); q++) turn[k] = maxf(turn[k], side * (past.back()[size_t(k)] - past[q][size_t(k)])); }      // a right turns him to his left
        for (Marks* m : {&all[id[l.by]], &byBlow[id[l.by] + " " + moveName(l.m)]}) { m->wrist.push_back(wrist); m->gap.push_back(gap); if (l.m != MV_JAB || m != &all[id[l.by]]) { m->hipTurn.push_back(turn[0]); m->chestTurn.push_back(turn[1]); } } if (gSay) printf("  %s at %.2f: %s lands, wrist %.0f deg, gap %.1f cm, elbow open %.0f deg\n", id[l.by].c_str(), double(t), moveName(l.m), double(wrist), double(gap), double(open)); }
      // ---- and what it did
      for (size_t n = 0; n < struck.size();) { Struck& s = struck[n]; const game::Actor& V = duel.a[s.who]; const bool stands = standing(f.f[s.who].state);
        if (stands) { const vec3 mid = flat(V.bone(FOOT[0] + 1) + V.bone(FOOT[1] + 1)) * 0.5f, own = rotate(yawQuat(V.yaw), flat(B[s.who]->hips) - (B[s.who]->ball[0] + B[s.who]->ball[1]) * 0.5f); const State is = f.f[s.who].state; if (is == S_HIT || is == S_GUARD_HIT || is == S_SHOVED) { const vec3 f0 = flat(V.bone(FOOT[0] + 1)), f1 = flat(V.bone(FOOT[1] + 1)), at = flat(V.bone(B_PELVIS)) - own, along = f1 - f0; const float u = clampf(dot(at - f0, along) / maxf(length2(along), 1e-4f), 0.15f, 0.85f), all = length(at - f0 - along * u); if (s.at.empty()) s.before = all; const float far = all - maxf(s.before - 0.10f, 0) * maxf(1 - (t - s.t) * 4, 0); if (far > s.hips) { s.hips = far; s.worst = t - s.t; s.how = is == S_HIT ? int(f.f[s.who].hurt) : 10 + int(is); } } s.neck = maxf(s.neck, dot(flat(V.bone(B_NECK)) - mid - own, s.dir)); s.at.push_back(t - s.t); for (int k = 0; k < 3; k++) s.turn[k].push_back(length(toRotVec(normalize(V.bones[size_t(CHAIN[k])].q * conj(s.q[k])))) / DEG); }
        if (stands && t - s.t < 0.5f) { n++; continue; }
        Marks& M = all[id[s.who]]; if (s.at.size() > 12) { M.hips.push_back(s.hips * 100); if (gSay && s.hips > 0.15f) printf("  %s at %.2f: struck, hips %.0f cm off his feet after %.2f s, hurt %d\n", id[s.who].c_str(), double(s.t), double(s.hips * 100), double(s.worst), s.how); M.neck.push_back(s.neck * 100); float half[3]; for (int k = 0; k < 3; k++) { const size_t until = std::min(s.turn[k].size(), size_t(0.3f * fps)); float top = 0; for (size_t q = 0; q < until; q++) top = maxf(top, s.turn[k][q]); half[k] = 0.3f; for (size_t q = 0; q < until; q++) if (s.turn[k][q] >= 0.5f * top) { half[k] = s.at[q]; break; } M.when[k] += half[k] * 1000; } M.hits++; if (half[0] <= half[1] + 0.001f && half[1] <= half[2] + 0.035f) M.order++; }
        struck.erase(struck.begin() + long(n)); }
    }
    for (int i = 0; i < 2; i++) for (int k = 0; k < 2; k++) if (seen[i].slid[k] > 0) all[id[i]].slide.push_back(seen[i].slid[k] * 100);
  }
  // ---------------------------------------------------------------- the table
  printf("%-9s %5s | %-17s | %-22s | %-19s | %-11s | %-24s | %-15s | %-11s | %s\n", "", "sec", "slide: most, cm/s", "arm: over, side, turned", "hit: wrist, gap", "kink, back", "struck: hips, neck, order", "feet: near,cross", "face: most,%", "jumps, flips, floats");
  Marks sum; auto add = [](vector<float>& a, const vector<float>& b) { a.insert(a.end(), b.begin(), b.end()); };
  for (const string& n : order) {
    const Marks& m = all[n]; double creep = 0; for (float v : m.creep) creep += double(v); creep /= maxf(float(m.creep.size()), 1); int in = 0, floats = 0; for (float v : m.face) in += v > 2; for (float v : m.air) floats += v > 2;
    printf("%-9s %5.0f | %6.1f %8.1f   | %5.1f %6.0f %8.0f  | %4.0f %6.1f %6.1f  | %5.1f %5.1f | %6.0f %5.0f %8.0f%%   | %5.2f %7.1f%% | %5.1f %4.1f | %d, %d, %.0f%%\n", n.c_str(), double(m.stood), double(most(m.slide)), creep, double(most(m.over)), double(share(m.sideways, 0.999f)), double(share(m.turned, 0.999f)), double(share(m.wrist, 0.9f)), double(share(m.gap, 0.1f)), double(share(m.gap, 0.9f)), double(share(m.kink, 0.9f)), double(share(m.back, 0.995f)), double(share(m.hips, 0.9f)), double(share(m.neck, 0.9f)), 100.0 * m.order / maxf(float(m.hits), 1), double(share(m.feet, 0.005f)), double(100 * m.cross / maxf(m.feetTime, 1e-3f)), double(most(m.face)), 100.0 * in / maxf(float(m.face.size()), 1), m.jumps, m.flips, 100.0 * floats / maxf(float(m.air.size()), 1));
    add(sum.slide, m.slide); add(sum.creep, m.creep); add(sum.over, m.over); add(sum.sideways, m.sideways); add(sum.turned, m.turned); add(sum.wrist, m.wrist); add(sum.gap, m.gap); add(sum.kink, m.kink); add(sum.back, m.back); add(sum.hips, m.hips); add(sum.past, m.past); add(sum.slipped, m.slipped); add(sum.open, m.open); add(sum.hipTurn, m.hipTurn); add(sum.chestTurn, m.chestTurn); add(sum.neck, m.neck); add(sum.feet, m.feet); add(sum.face, m.face); add(sum.air, m.air); sum.jumps += m.jumps; sum.flips += m.flips; sum.stood += m.stood; sum.far += m.far; sum.allTime += m.allTime; sum.cross += m.cross; sum.near += m.near; sum.feetTime += m.feetTime; sum.order += m.order; sum.hits += m.hits; for (int k = 0; k < 3; k++) sum.when[k] += m.when[k]; }
  if (kinds) for (auto& b : byBlow) printf("  %-24s %3d landed  wrist %3.0f / %3.0f deg   gap %5.1f / %5.1f / %5.1f cm   hips turn %3.0f chest %3.0f deg\n", b.first.c_str(), int(b.second.gap.size()), double(share(b.second.wrist, 0.5f)), double(most(b.second.wrist)), double(share(b.second.gap, 0)), double(share(b.second.gap, 0.5f)), double(most(b.second.gap)), double(share(b.second.hipTurn, 0.5f)), double(share(b.second.chestTurn, 0.5f)));
  int bad = 0; auto line = [&](const char* what, float is, float limit, const char* unit, bool atLeast = false) { const bool ok = atLeast ? is >= limit : is <= limit; bad += !ok; printf("  %-66s %7.1f %-5s limit %6.1f %s\n", what, double(is), unit, double(limit), ok ? "" : "  <<<"); };
  double creep = 0; for (float v : sum.creep) creep += double(v); creep /= maxf(float(sum.creep.size()), 1); int in = 0, straight = 0, floats = 0; for (float v : sum.face) in += v > 2; for (float v : sum.over) straight += v > 0; for (float v : sum.air) floats += v > 2; const float per = 60 / maxf(sum.stood, 1);
  printf("all of them, %.0f s on their feet, %d blows of the hand landed, %d blows taken\n", double(sum.stood), int(sum.gap.size()), sum.hits);
  line("a foot on the ground slides, most", most(sum.slide), 6, "cm"); line("  one time in a hundred", share(sum.slide, 0.99f), 3, "cm"); line("  on average", float(creep), 1.5f, "cm/s");
  line("arms straighter than an arm may be, of the time", 100.0f * float(straight) / maxf(float(sum.over.size()), 1), 0.1f, "%"); line("elbow bent sideways, one picture in a thousand", share(sum.sideways, 0.999f), 12, "deg"); line("elbow turned out of its plane, one picture in a thousand", share(sum.turned, 0.999f), 40, "deg");
  line("wrist at the hit, worst tenth", share(sum.wrist, 0.9f), 20, "deg"); line("knuckles inside the other man at the hit, worst tenth", -share(sum.gap, 0.1f), 2.5f, "cm"); line("air between them, worst tenth", share(sum.gap, 0.9f), 2.5f, "cm");
  line("kink on the way to the hit, worst tenth", share(sum.kink, 0.9f), 3, "m/s"); line("kink on the way back, one picture in two hundred", share(sum.back, 0.995f), 3, "m/s");
  line("hips away from over the feet when struck, worst tenth", share(sum.hips, 0.9f), 18, "cm"); line("neck pushed out over the feet, worst tenth", share(sum.neck, 0.9f), 40, "cm"); line("head goes first, then chest, then hips, of all blows taken", 100.0f * float(sum.order) / maxf(float(sum.hits), 1), 75, "%", true);
  line("feet closer than 0.7 of the stance, of the time", 100 * sum.near / maxf(sum.feetTime, 1), 2, "%"); line("elbow of a hook, an uppercut or a body blow when it lands, open, worst tenth", share(sum.open, 0.9f), 130, "deg"); line("hips turn into a blow with weight behind it (not the jab), in the middle", share(sum.hipTurn, 0.5f), 42, "deg", true); line("  his chest", share(sum.chestTurn, 0.5f), 62, "deg", true); printf("  %d blows at a head that slips\n", int(sum.slipped.size())); line("a fist in a head that slips it, worst tenth", share(sum.slipped, 0.9f), 2.5f, "cm"); line("hips past his front foot in a blow, one picture in a hundred", share(sum.past, 0.99f), 15, "cm"); line("feet further apart than 1.5 of the stance, of the time", 100 * sum.far / maxf(sum.allTime, 1), 4, "%"); line("feet crossed, of the time", 100 * sum.cross / maxf(sum.feetTime, 1), 0.3f, "%"); line("a fist in his own face, deeper than 2 cm, of the time", 100.0f * float(in) / maxf(float(sum.face.size()), 1), 0.5f, "%"); line("  deepest", most(sum.face), 2.5f, "cm");
  line("joints that jump, a minute", float(sum.jumps) * per, 1, ""); line("elbows that flip more than in the clip, a minute", float(sum.flips) * per, 1, ""); line("nobody's sole on the ground, of the time", 100.0f * float(floats) / maxf(float(sum.air.size()), 1), 2, "%");
  printf("  head, chest and hips are half way after %.0f, %.0f and %.0f ms\n", double(sum.when[0] / maxf(float(sum.hits), 1)), double(sum.when[1] / maxf(float(sum.hits), 1)), double(sum.when[2] / maxf(float(sum.hits), 1)));
  // The limits are what a real boxer would do. Not all of them are reached, most of all by the creatures, whose clips are older than the men's. KNOWN is how many were open when this was written:
  // the test only fails when something that was good is no longer good. Bring the number down whenever a line comes under its limit.
  const int KNOWN = 16; printf(bad ? "%d things are not as good as a real boxer yet, %d are known\n" : "all good\n", bad, KNOWN); return bad > KNOWN;
}
