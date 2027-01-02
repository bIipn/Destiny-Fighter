// Do their joints bend only the way real ones do? Plays Versus with the real bodies, without a screen, and looks at every joint and at the skin over it.
//   joint_test [a,b c,d …]     these pairs instead of the usual ones          DF_ASSETS says where the assets are
//       --seconds 40 of every match; --seed 3; --say names the worst moments; --clip shows next to it what the clips alone do
// Every joint is taken apart against the resting body: a knee and an elbow have one hinge (fold), and what is left is a fault: side (bent out of the plane of the hinge) and screw (the shin turned about its own length).
//   hip      turned: the thigh turned about its own length (+ out); ankle: turned: the foot against the shin; out of line: where the knee points against where the toes point
//   trunk    fold: from hips to chest; neck: from chest to head; shoulder: how far the joint has come up and ahead, in centimetres
//   skin     share of the edges of the mesh that are pulled to more than 1.5 times or squeezed to less than 0.6 of their length, by part of the body
#include <algorithm>
#include <cstdarg>
#include <cstdio>
#include <cstdlib>
#include <cstring>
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

// ---------------------------------------------------------------- a joint taken apart
struct Limits { const char* name; float lo, hi; const char* unit; };
enum What { KNEE_FOLD, KNEE_SIDE, KNEE_SCREW, HIP_TURN, HIP_OUT, HIP_BACK, ANKLE_TURN, ANKLE_TIP, ANKLE_ROLL, KNEE_TOES, TRUNK, TRUNK_TURN, NECK, SHOULDER_UP, SHOULDER_AHEAD, ELBOW_SIDE, ELBOW_SCREW, WRIST_TURN, WHATS };
// What a healthy, warm athlete can do, and a bit more.
constexpr Limits LIMIT[WHATS] = {{"knee folds", -4, 140, "deg"}, {"knee bent sideways", -7, 7, "deg"}, {"shin screwed in the knee", -20, 20, "deg"}, {"thigh turned in the hip (+ out)", -38, 48, "deg"}, {"thigh out to the side", -28, 52, "deg"}, {"thigh back", -30, 120, "deg"}, {"foot turned on the shin", -24, 24, "deg"}, {"toes down (+) or up", -32, 58, "deg"}, {"foot rolled over", -24, 24, "deg"}, {"knee points another way than the toes", -35, 35, "deg"},
  {"hips to chest, all of it", 0, 50, "deg"}, {"chest turned on the hips", -45, 45, "deg"}, {"chest to head, all of it", 0, 62, "deg"}, {"shoulder joint up", -3, 7, "cm"}, {"shoulder joint ahead", -3, 8, "cm"}, {"elbow bent sideways", -10, 10, "deg"}, {"forearm screwed in the elbow", -35, 35, "deg"}, {"hand turned on the forearm", -85, 85, "deg"}};
static quat since(const Mesh& m, const xform* w, int b) { return w[b].q * m.invBind[size_t(b)].q; }      // turned from the resting body, in the world
static float about(quat q, vec3 axis) { return 2 * atan2f(q.x * axis.x + q.y * axis.y + q.z * axis.z, q.w); }
static float turned(float a) { return wrapPi(a) / DEG; }
static vec3 rest(const Mesh& m, int b) { return inverse(m.invBind[size_t(b)]).p; }
static quat restQ(const Mesh& m, int b) { return conj(m.invBind[size_t(b)].q); }

struct Looked { float v[WHATS][2]; };
static Looked look(const Mesh& m, const xform* w, float scale) {
  Looked o; constexpr int T[2] = {B_L_THIGH, B_R_THIGH}, A[2] = {B_L_ARM, B_R_ARM};
  const quat hips = since(m, w, B_PELVIS), chest = since(m, w, B_SPINE2), head = since(m, w, B_HEAD);
  for (int i = 0; i < 2; i++) {
    const float out = i ? -1.0f : 1.0f;       // + is away from the middle on both sides
    { const int t = T[i], c = t + 1, f = t + 2; const quat dt = since(m, w, t), dc = since(m, w, c), df = since(m, w, f); const vec3 along = normalize(rest(m, c) - rest(m, t)), shin = normalize(rest(m, f) - rest(m, c)), hinge = rotate(restQ(m, c), {0, 0, -1});
      const quat k = normalize(conj(dt) * dc); const float fold = about(k, hinge); const quat left = normalize(k * conj(axisAngle(hinge, fold))); const vec3 r = toRotVec(left.w < 0 ? quat{-left.x, -left.y, -left.z, -left.w} : left); const vec3 third = normalize(cross(hinge, shin));
      o.v[KNEE_FOLD][i] = turned(fold); o.v[KNEE_SIDE][i] = dot(r, third) / DEG; o.v[KNEE_SCREW][i] = dot(r, shin) / DEG;
      const quat h = normalize(conj(hips) * dt); const float roll = about(h, along); const vec3 way = rotate(h, along); o.v[HIP_TURN][i] = turned(roll) * -out; o.v[HIP_OUT][i] = asinf(clampf(way.x * out, -1, 1)) / DEG; o.v[HIP_BACK][i] = atan2f(way.z, -way.y) / DEG;
      const quat a = normalize(conj(dc) * df); const vec3 up{0, 1, 0}; const float yaw = about(a, up); const quat tip = normalize(conj(axisAngle(up, yaw)) * a); const vec3 tr = toRotVec(tip.w < 0 ? quat{-tip.x, -tip.y, -tip.z, -tip.w} : tip);
      o.v[ANKLE_TURN][i] = turned(yaw) * out; o.v[ANKLE_TIP][i] = tr.x / DEG; o.v[ANKLE_ROLL][i] = tr.z * out / DEG;
      const vec3 knee = flat(w[c].p - (w[t].p + w[f].p) * 0.5f), toes = flat(rotate(df, {0, 0, 1})); o.v[KNEE_TOES][i] = length(knee) > 0.05f * scale && length(toes) > 0.5f ? wrapPi(yawOf(knee) - yawOf(toes)) * out / DEG : 0; }
    { const int a = A[i], e = a + 1, h = a + 2; const quat da = since(m, w, a), de = since(m, w, e), dh = since(m, w, h); const vec3 fore = normalize(rest(m, h) - rest(m, e)), hinge = rotate(restQ(m, e), {0, 0, -1}); const quat k = normalize(conj(da) * de); const float fold = about(k, hinge); const quat left = normalize(k * conj(axisAngle(hinge, fold))); const vec3 r = toRotVec(left.w < 0 ? quat{-left.x, -left.y, -left.z, -left.w} : left);
      o.v[ELBOW_SIDE][i] = dot(r, normalize(cross(hinge, fore))) / DEG; o.v[ELBOW_SCREW][i] = dot(r, fore) / DEG; o.v[WRIST_TURN][i] = turned(about(normalize(conj(de) * dh), fore));
      const vec3 j = rotate(conj(chest), w[a].p - w[B_SPINE2].p) * (100 / scale) - (rest(m, a) - rest(m, B_SPINE2)) * 100.0f; o.v[SHOULDER_UP][i] = j.y; o.v[SHOULDER_AHEAD][i] = j.z; }
  }
  const quat t = normalize(conj(hips) * chest), n = normalize(conj(chest) * head); auto all = [](quat q) { return 2 * acosf(clampf(fabsf(q.w), 0, 1)) / DEG; };
  o.v[TRUNK][0] = o.v[TRUNK][1] = all(t); o.v[TRUNK_TURN][0] = o.v[TRUNK_TURN][1] = turned(about(t, {0, 1, 0})); o.v[NECK][0] = o.v[NECK][1] = all(n); return o;
}

// ---------------------------------------------------------------- the skin
enum Part { P_LEGS, P_SHORTS, P_TRUNK, P_SHOULDERS, P_NECK, P_ARMS, PARTS }; static const char* const PART[PARTS] = {"legs", "shorts", "trunk", "shoulders", "neck", "arms"};
struct Edge { u32 a, b; float len; int part; };
struct Skin { vector<Edge> edges; vector<u32> used; float all[PARTS] = {}; };
static const Skin& skinOf(const string& id, const Mesh& m) {
  static std::map<string, Skin> have; auto it = have.find(id); if (it != have.end()) return it->second; Skin s; vector<u64> seen; vector<u8> cloth(m.verts.size(), 0);
  for (auto& sub : m.subs) { bool no = false; for (const char* w : {"hair", "beard", "eye", "teeth", "lash", "brow", "tongue", "glove", "boot", "shoe", "cap", "hat", "chain"}) no = no || sub.material.find(w) != string::npos; if (no) continue; const bool c = sub.material.find("shorts") != string::npos || sub.material.find("jean") != string::npos;
    for (u32 i = 0; i < sub.count; i += 3) for (int k = 0; k < 3; k++) { u32 a = m.indices[sub.first + i + u32(k)], b = m.indices[sub.first + i + u32((k + 1) % 3)]; cloth[a] = cloth[b] = c; if (a > b) std::swap(a, b); seen.push_back(u64(a) << 32 | b); } }
  std::sort(seen.begin(), seen.end()); seen.erase(std::unique(seen.begin(), seen.end()), seen.end()); auto main = [&](u32 v) { const Vertex& x = m.verts[v]; int k = 0; for (int j = 1; j < 4; j++) if (x.weights[j] > x.weights[k]) k = j; return int(x.joints[k]); };
  for (u64 e : seen) { const u32 a = u32(e >> 32), b = u32(e); const Vertex &p = m.verts[a], &q = m.verts[b]; const float l = length(vec3{p.pos[0] - q.pos[0], p.pos[1] - q.pos[1], p.pos[2] - q.pos[2]}); if (l < 0.002f) continue; const int j = main(a); int part = -1;
    if (cloth[a]) part = P_SHORTS; else if ((j >= B_L_THIGH && j <= B_L_CALF) || (j >= B_R_THIGH && j <= B_R_CALF)) part = P_LEGS; else if (j == B_PELVIS || j == B_SPINE || j == B_SPINE1 || j == B_SPINE2) part = P_TRUNK; else if (j == B_L_CLAV || j == B_R_CLAV) part = P_SHOULDERS; else if (j == B_NECK) part = P_NECK; else if (j == B_L_ARM || j == B_L_FORE || j == B_R_ARM || j == B_R_FORE) part = P_ARMS; if (part < 0) continue;
    s.edges.push_back({a, b, l, part}); s.all[part] += l; }
  vector<u8> use(m.verts.size(), 0); for (auto& e : s.edges) use[e.a] = use[e.b] = 1; for (u32 v = 0; v < use.size(); v++) if (use[v]) s.used.push_back(v); return have[id] = s;
}
static void pulled(const Skin& s, const Mesh& m, const xform* w, float scale, float* bad) {
  static vector<vec3> at; at.resize(m.verts.size()); xform go[NUM_BONES]; for (int b = 0; b < NUM_BONES; b++) { go[b].q = w[b].q * m.invBind[size_t(b)].q; go[b].p = w[b].p + rotate(w[b].q, m.invBind[size_t(b)].p) * scale; }
  for (u32 v : s.used) { const Vertex& x = m.verts[v]; const vec3 p = vec3{x.pos[0], x.pos[1], x.pos[2]} * scale; vec3 o; for (int k = 0; k < 4; k++) if (x.weights[k]) o += (rotate(go[x.joints[k]].q, p) + go[x.joints[k]].p) * (x.weights[k] / 255.0f); at[v] = o; }
  for (int p = 0; p < PARTS; p++) bad[p] = 0; for (auto& e : s.edges) { const float r = length(at[e.a] - at[e.b]) / (e.len * scale); if (r > 1.5f || r < 0.6f) bad[e.part] += e.len; } for (int p = 0; p < PARTS; p++) bad[p] = s.all[p] > 0 ? 100 * bad[p] / s.all[p] : 0;
}

// ---------------------------------------------------------------- what comes out of it
static float share(vector<float> v, float k) { if (v.empty()) return 0; std::sort(v.begin(), v.end()); return v[size_t(k * float(v.size() - 1))]; }
struct Worst { float over = 0, v = 0, t = 0; string what; };
struct Marks { vector<float> v[WHATS], clip[WHATS], skin[PARTS]; Worst worst[WHATS], pull[PARTS]; };
static bool standing(State s) { return s == S_IDLE || s == S_ATTACK || s == S_HIT || s == S_GUARD_HIT || s == S_SLIP; }

int main(int argc, char** argv) {
  vector<string> pairs; float seconds = 40; u32 seed = 3; bool say = false, clips = false;
  for (int i = 1; i < argc; i++) { const string s = argv[i]; if (s == "--seconds" && i + 1 < argc) seconds = strtof(argv[++i], nullptr); else if (s == "--seed" && i + 1 < argc) seed = u32(atoi(argv[++i])); else if (s == "--say") say = true; else if (s == "--clip") clips = true; else pairs.push_back(s); }
  if (pairs.empty()) pairs = {"everett,nathan", "jonathan,billy", "boone,truck"};
  std::map<string, Marks> all; vector<string> order; const float dt = 1 / 60.0f;
  for (const string& pair : pairs) {
    const size_t c = pair.find(','); if (c == string::npos) { printf("a pair is written a,b\n"); return 1; } const string id[2] = {pair.substr(0, c), pair.substr(c + 1)}; game::Look lk[2]; Card card; card.seed = seed * 7919 + 13; card.rounds = 3;
    for (int i = 0; i < 2; i++) { const int st = styleIndex(id[i].c_str()); if (st < 0) { printf("nobody called %s\n", id[i].c_str()); return 1; } card.style[i] = st; game::Look& l = lk[i]; l.id = id[i]; const bool big = id[i] == "truck" || id[i] == "tizon" || id[i] == "thicket" || id[i] == "sabine" || id[i] == "pumpjack"; l.spare = big ? "truck" : "boone"; l.heavy = big; l.versus = true; l.vanish = kStyles[st].sig.vanish; if (std::find(order.begin(), order.end(), id[i]) == order.end()) order.push_back(id[i]); }
    game::Duel duel; if (!duel.create(lk[0], lk[1])) { printf("no bodies for %s\n", pair.c_str()); return 1; }
    Versus f, was; f.begin(card); was = f; Brain brain[2]; for (int i = 0; i < 2; i++) brain[i].begin(i, 0.6f, card.seed * 31 + u32(i) * 977 + 5); duel.reset(f); game::Pace pace; float t = 0; int n = 0;
    while (t < seconds && f.phase != PH_OVER) {
      if (f.phase == PH_BREAK) { f.nextRound(); was = f; duel.reset(f); pace.reset(); } t += dt; n++;
      const float gone = pace.run(dt, f, [&] { was = f; const Keys a = brain[0].think(f), b = brain[1].think(f); f.step(a, b); for (int i = 0; i < f.numEv; i++) duel.event(f.ev[i], f); return f.phase == PH_FIGHT; }); duel.update(was, f, pace.alpha, gone, dt);
      for (int i = 0; i < 2; i++) {
        const game::Actor& A = duel.a[i]; const Fighter& me = f.f[i]; if (!standing(me.state) || A.fade < 0.5f || t < 1.2f) continue; if (me.state == S_ATTACK && me.move == MV_SIGNATURE) continue;
        Marks& M = all[id[i]]; const string mv = string(me.state == S_ATTACK ? moveName(me.move) : stateName(me.state)) + " " + std::to_string(me.frame); const Looked o = look(*A.mesh, A.bones.data(), A.scale);
        for (int k = 0; k < WHATS; k++) for (int h = 0; h < (k == TRUNK || k == TRUNK_TURN || k == NECK ? 1 : 2); h++) { const float v = o.v[k][h], over = maxf(v - LIMIT[k].hi, LIMIT[k].lo - v); M.v[k].push_back(v); if (over > M.worst[k].over) M.worst[k] = {over, v, t, id[1 - i] + (h ? " right " : " left ") + mv}; }
        if (clips) { vector<xform> w(A.bones); for (int b = 0; b <= B_R_TOE; b++) w[size_t(b)] = A.plain[b]; const Looked p = look(*A.mesh, w.data(), A.scale); for (int k = 0; k < WHATS; k++) for (int h = 0; h < 2; h++) M.clip[k].push_back(p.v[k][h]); }
        if (n % 4 == 0) { float bad[PARTS]; pulled(skinOf(id[i], *A.mesh), *A.mesh, A.bones.data(), A.scale, bad); for (int p = 0; p < PARTS; p++) { M.skin[p].push_back(bad[p]); if (bad[p] > M.pull[p].over) M.pull[p] = {bad[p], bad[p], t, mv}; } }
      }
    }
  }
  int wrong = 0; auto outside = [](const vector<float>& v, const Limits& l) { size_t n = 0; for (float x : v) n += x < l.lo || x > l.hi; return v.empty() ? 0.0f : 100.0f * float(n) / float(v.size()); };
  for (const string& who : order) {
    Marks& M = all[who]; printf("%s\n", who.c_str());
    for (int k = 0; k < WHATS; k++) { const Limits& l = LIMIT[k]; const float off = outside(M.v[k], l); const bool bad = off > 1.0f || M.worst[k].over > 0.6f * (l.hi - l.lo); wrong += bad; printf("  %s %-38s%5.0f %5.0f %5.0f %5.0f %5.0f %-4s out of range %5.1f %% of the time", bad ? "!" : " ", l.name, double(share(M.v[k], 0.01f)), double(share(M.v[k], 0.05f)), double(share(M.v[k], 0.5f)), double(share(M.v[k], 0.95f)), double(share(M.v[k], 0.99f)), l.unit, double(off)); if (clips) printf(" (clips alone %5.1f: %4.0f to %4.0f)", double(outside(M.clip[k], l)), double(share(M.clip[k], 0.01f)), double(share(M.clip[k], 0.99f))); if (say && M.worst[k].over > 0) printf("   worst %.0f at %.2f against %s", double(M.worst[k].v), double(M.worst[k].t), M.worst[k].what.c_str()); printf("\n"); }
    for (int p = 0; p < PARTS; p++) if (!M.skin[p].empty()) { printf("    skin %-12s middle %4.1f  one in ten %4.1f  one in a hundred %4.1f %%", PART[p], double(share(M.skin[p], 0.5f)), double(share(M.skin[p], 0.9f)), double(share(M.skin[p], 0.99f))); if (say) printf("   worst %.1f at %.2f, %s", double(M.pull[p].v), double(M.pull[p].t), M.pull[p].what.c_str()); printf("\n"); }
  }
  printf("%d joints out of range\n", wrong); return 0;
}
