// Do any two bodies hold on to each other properly? Runs every paired clip with a dozen pairs of sizes and measures hands, bodies, feet and jumps.
//   pairfit_test                                    all clips, all pairs: a table, and "all good" or what is wrong
//   pairfit_test --clip mount_loop --pair billy,truck --save <folder>      writes the two bodies and their fitted clips there, to look at with dfview
//       --say names every fault as it is found; --every 3 looks at the skin in every third picture
//   pairfit_test --table src/game/pairfit_people.inl                       measures boone.dfm and truck.dfm again: do this whenever their shape changes
// A pair is "who has Boone's part,who has Truck's part". A body is a model (billy) or a model stretched: boone:1.57:0.85 is Boone 1.57 m tall and 0.85 as thick.
// Everything is compared with Boone and Truck in the same picture of the same clip, in centimetres:
//   hands   how far palms that lie on the other man are away from his skin, or in it         depth   how much deeper the bodies cut into each other
//   ground  how much deeper the lowest skin goes into the ground, and soles that should stand on it       jump, slide   what moves too fast, and feet that should not move
//   worst join   where one clip ends and the next begins: how far the worst joint moves there, more than in the clips themselves (the game spreads it over a tenth of a second)
#include <algorithm>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <map>
#include <string>
#include "anim/skin.h"
#include "../src/game/pairfit.cpp"                                   // part of this program: the tests are not linked with the game

using namespace game; using std::string; using std::vector;
static string gRoot; static bool gSay = false;
static void die(const string& s) { fprintf(stderr, "pairfit_test: %s\n", s.c_str()); exit(1); }

// ---------------------------------------------------------------- bodies
static Mesh stretched(const Mesh& m, float height, float thick) {
  Mesh o = m; const float tall = m.bmax.y, k = height / tall; vector<xform> was(m.bindLocal.size()), is(was.size());
  for (size_t b = 0; b < was.size(); b++) { was[b] = inverse(m.invBind[b]); o.bindLocal[b].p = m.bindLocal[b].p * k; is[b] = m.parent[b] < 0 ? o.bindLocal[b] : is[size_t(m.parent[b])] * o.bindLocal[b]; }
  for (auto& v : o.verts) { vec3 p{v.pos[0], v.pos[1], v.pos[2]}, sum; float all = 0; for (int j = 0; j < 4; j++) if (v.weights[j]) { const size_t b = v.joints[j]; const bool head = b == B_HEAD || b >= B_FACE0, foot = b == B_L_FOOT || b == B_R_FOOT || b == B_L_TOE || b == B_R_TOE, hand = b == B_L_HAND || b == B_R_HAND || (b >= B_L_FINGER0 && b < B_FACE0); vec3 q = inverse(was[b]) * p; const float t = head || foot || hand ? 1.0f : thick; q = {q.x * k, q.y * k * t, q.z * k * t}; sum += (is[b] * q) * float(v.weights[j]); all += float(v.weights[j]); } p = sum * (1 / all); v.pos[0] = p.x; v.pos[1] = p.y; v.pos[2] = p.z; }
  float low = 1e9f; for (auto& v : o.verts) low = std::min(low, v.pos[1]); for (auto& v : o.verts) v.pos[1] -= low; o.bindLocal[0].p.y -= low; for (size_t b = 0; b < is.size(); b++) { is[b].p.y -= low; o.invBind[b] = inverse(is[b]); }
  o.bmin = {1e9f, 1e9f, 1e9f}; o.bmax = {-1e9f, -1e9f, -1e9f}; for (auto& v : o.verts) { vec3 p{v.pos[0], v.pos[1], v.pos[2]}; o.bmin = vmin(o.bmin, p); o.bmax = vmax(o.bmax, p); } o.morphs.clear(); return o;
}
static const Mesh& body(const string& spec) {
  static std::map<string, Mesh> have; auto it = have.find(spec); if (it != have.end()) return it->second; string name = spec; float h = 0, t = 1; size_t c = spec.find(':'); if (c != string::npos) { name = spec.substr(0, c); sscanf(spec.c_str() + c, ":%f:%f", &h, &t); }
  Mesh m; if (!loadMesh((gRoot + "characters/" + name + ".dfm").c_str(), m)) die("no body called " + name); return have[spec] = h > 0 ? stretched(m, h, t) : m;
}

// ---------------------------------------------------------------- measuring
struct Shape {                                                   // a posed body: its bones and its skin
  const Mesh* m = nullptr; vector<xform> bones = vector<xform>(NUM_BONES); vector<Vertex> skin;
  void set(const Mesh& mesh, Pose p, bool withSkin) { m = &mesh; xform at; p.hip *= 1 / mesh.bindLocal[0].p.y; poseToWorld(mesh, p, at, 1, bones.data()); if (withSkin) skinMesh(mesh, bones.data(), 1, nullptr, skin); }
};
static int owner(const Vertex& v) { int k = 0; for (int j = 1; j < 4; j++) if (v.weights[j] > v.weights[k]) k = j; return v.joints[k]; }
static bool loose(const string& n) { for (const char* w : {"hair", "beard", "eye", "teeth", "lash", "brow", "tongue", "tie"}) if (n.find(w) != string::npos) return true; return false; }
struct Outer { vector<int> v; float palm = 0.02f; };              // the skin that counts: no hair, no eyes, no tail or chain (they swing by themselves); and how thick the hand is under its bones
static const Outer& outer(const Mesh& m) { static std::map<const Mesh*, Outer> have; auto it = have.find(&m); if (it != have.end()) return it->second; vector<u8> use(m.verts.size(), 1); for (auto& s : m.subs) if (loose(s.material)) for (u32 i = 0; i < s.count; i++) use[m.indices[s.first + i]] = 0;
  for (size_t i = 0; i < use.size(); i++) { int b = owner(m.verts[i]); if (b < B_FACE0) continue; while (b >= B_FACE0) b = m.parent[size_t(b)]; if (b != B_HEAD) use[i] = 0; }
  Outer o; Build b; b.measure(m); o.palm = b.palm; for (size_t i = 0; i < use.size(); i++) if (use[i]) o.v.push_back(int(i)); return have[&m] = o; }
struct Grid {                                                    // the skin in boxes of 6 cm, to find what is near
  static constexpr float S = 0.06f; std::map<long, vector<int>> box; const Shape* s = nullptr;
  static long key(int x, int y, int z) { return long(x + 512) * 1048576 + long(y + 512) * 1024 + long(z + 512); }
  void set(const Shape& sh) { s = &sh; box.clear(); for (int i : outer(*sh.m).v) { const float* p = sh.skin[size_t(i)].pos; box[key(int(floorf(p[0] / S)), int(floorf(p[1] / S)), int(floorf(p[2] / S)))].push_back(i); } }
  // Metres from the skin, below 0 inside; 9 if nothing is near. The same rule as in tools/grapple/flesh.py: of the 5 nearest points of the skin at least 4 must agree, and the way out must lead
  // straight back to the skin (a sleeve is open at the armpit and the cuff).
  float outside(vec3 p, int reach = 2) const {
    constexpr int N = 5; const int c[3] = {int(floorf(p.x / S)), int(floorf(p.y / S)), int(floorf(p.z / S))}; float d[N]; int k[N], n = 0;
    for (int x = -reach; x <= reach; x++) for (int y = -reach; y <= reach; y++) for (int z = -reach; z <= reach; z++) { auto it = box.find(key(c[0] + x, c[1] + y, c[2] + z)); if (it == box.end()) continue;
      for (int i : it->second) { const float* q = s->skin[size_t(i)].pos; const float l = length2(p - vec3{q[0], q[1], q[2]}); if (n == N && l >= d[N - 1]) continue; int j = n < N ? n++ : N - 1; for (; j > 0 && d[j - 1] > l; j--) { d[j] = d[j - 1]; k[j] = k[j - 1]; } d[j] = l; k[j] = i; } }
    if (n < N) return n ? sqrtf(d[0]) : 9; float side[N]; int in = 0; for (int j = 0; j < N; j++) { const Vertex& v = s->skin[size_t(k[j])]; side[j] = dot(p - vec3{v.pos[0], v.pos[1], v.pos[2]}, normalize(vec3{v.normal[0], v.normal[1], v.normal[2]})); in += side[j] < -0.001f && -side[j] > 0.85f * sqrtf(d[j]) - 0.012f; }
    std::sort(side, side + N); return in >= 4 ? -std::min(sqrtf(d[0]), -side[N / 2]) : sqrtf(d[0]); }
};
static vec3 palmOf(const Shape& s, int side) { const int H = side ? B_R_HAND : B_L_HAND, F = (side ? B_R_FINGER0 : B_L_FINGER0) + 6; const float mid = s.m->bindLocal[size_t(F)].p.x; return s.bones[size_t(H)] * vec3{mid * 0.75f, outer(*s.m).palm, 0}; }
static float lowest(const Shape& s, int* bone = nullptr) { float y = 9; for (int i : outer(*s.m).v) if (s.skin[size_t(i)].pos[1] < y) { y = s.skin[size_t(i)].pos[1]; if (bone) *bone = owner(s.m->verts[size_t(i)]); } return y; }
static float sole(const Shape& s, int side) { float y = 9; const int F = side ? B_R_FOOT : B_L_FOOT; for (int i : outer(*s.m).v) { int b = owner(s.m->verts[size_t(i)]); if (b == F || b == F + 1) y = std::min(y, s.skin[size_t(i)].pos[1]); } return y; }
static float inside(const Shape& a, const Grid& b, int* bone) {   // how deep a's skin is in b at the worst place
  float deep = 0; int c = 0; for (int i : outer(*a.m).v) { if (++c % 5) continue; const int o = owner(a.m->verts[size_t(i)]); if (o >= B_L_FINGER0 && o < B_FACE0) continue; const float* p = a.skin[size_t(i)].pos; const float d = b.outside({p[0], p[1], p[2]}, 1); if (-d > deep) { deep = -d; *bone = o; } } return deep; }

static const Clip& load(const string& n) { static std::map<string, Clip> have; auto it = have.find(n); if (it != have.end()) return it->second; Clip& c = have[n]; if (!loadClip((gRoot + "anim/" + n + ".dfa").c_str(), c)) die("no clip " + n); c.name = n; return c; }

// One number of the table: the worst value, in which picture, and how much is allowed. The limits are what one cannot see on a TV when it happens for a moment.
enum { OFF, IN, DEPTH, UNDER, SOLE, JUMP, SLIDE, NUMBERS };
const char* const kName[NUMBERS] = {"off", "in", "depth", "under", "sole", "jump", "slide"}; const float kLimit[NUMBERS] = {7, 7, 14, 6, 4, 9, 60};      // centimetres, and centimetres a second
struct Result { float v[NUMBERS] = {}; int at[NUMBERS] = {}; float learn = 0, time = 0;
  void take(int n, float metres, int f) { if (metres * 100 > v[n]) { v[n] = metres * 100; at[n] = f; } }
  bool good() const { for (int i = 0; i < NUMBERS; i++) if (v[i] > kLimit[i]) return false; return true; } };

static PairFit &theirs(const string& a, const string& b) { static PairFit fit; static string made; if (made != a + "," + b) { fit.create(body(a), 1, body(b), 1); made = a + "," + b; } return fit; }
static PairFit &originals() { static PairFit fit; if (!fit.ready()) fit.create(body("boone"), 1, body("truck"), 1); return fit; }

static Result measure(const string& clip, const string& a, const string& b, int every) {
  using Clock = std::chrono::steady_clock; auto ms = [](Clock::time_point t) { return std::chrono::duration<float, std::milli>(Clock::now() - t).count(); };
  const Mesh &A = body(a), &B = body(b), &Boone = body("boone"), &Truck = body("truck"); PairFit &fit = theirs(a, b), &plain = originals();
  const Clip &cb = load(clip + "_b"), &ct = load(clip + "_t"); Result r; auto t0 = Clock::now(); fit.learn(cb, ct); r.learn = ms(t0); const int n = int(cb.frames.size()); Shape s[2], w[2]; vector<xform> last[2], lastW[2]; const Mesh* M[2] = {&A, &B}; const Mesh* W[2] = {&Boone, &Truck}; const char* kWho[2] = {"top", "other"};
  for (int f = 0; f < n; f++) {
    Pose p[2], q[2]; const float t = float(f) / cb.fps; t0 = Clock::now(); fit.pose(cb, ct, t, p[0], p[1]); r.time += ms(t0) / float(n); plain.pose(cb, ct, t, q[0], q[1]);
    const bool full = f % every == 0; for (int i = 0; i < 2; i++) { s[i].set(*M[i], p[i], full); w[i].set(*W[i], q[i], full); }
    for (int i = 0; i < 2; i++) {
      if (!last[i].empty()) for (int k = 0; k < B_L_FINGER0; k++) { const float v = length(s[i].bones[size_t(k)].p - last[i][size_t(k)].p), u = length(w[i].bones[size_t(k)].p - lastW[i][size_t(k)].p), more = v - u * 1.6f; if (gSay && more > 0.03f) printf("    frame %d %s bone %d: %.1f cm (was %.1f)\n", f, kWho[i], k, v * 100, u * 100); r.take(JUMP, more, f); }
      for (int e = 0; e < 2; e++) if (!last[i].empty()) { const size_t F = size_t(e ? B_R_FOOT : B_L_FOOT); if (length(w[i].bones[F].p - lastW[i][F].p) < 0.0008f && w[i].bones[F].p.y < 0.16f) { const float v = length(flat(s[i].bones[F].p - last[i][F].p)) * 60; if (gSay && v > 0.2f) printf("    frame %d %s foot of the %s slides at %.2f m/s\n", f, e ? "right" : "left", kWho[i], v); r.take(SLIDE, v, f); } }
      last[i] = s[i].bones; lastW[i] = w[i].bones; }
    if (!full) continue;
    Grid g[2], gw[2]; for (int i = 0; i < 2; i++) { g[i].set(s[i]); gw[i].set(w[i]); }
    for (int i = 0; i < 2; i++) {
      for (int e = 0; e < 2; e++) {      // a palm that lies on him is within 3.5 cm of his skin. (Beside an open sleeve it counts as inside, at any distance: that is a hand in the air, and it may be anywhere.)
        const float was = gw[1 - i].outside(palmOf(w[i], e)); if (was < 0.035f && palmOf(w[i], e).y > 0.12f) { const float is = g[1 - i].outside(palmOf(s[i], e), 5), off = is - std::max(was, 0.0f), in = std::min(was, 0.0f) - is; if (gSay && std::max(off, in) > 0.03f) printf("    frame %d %s hand of the %s: %.1f cm %s\n", f, e ? "right" : "left", kWho[i], std::max(off, in) * 100, off > in ? "away" : "in"); if (was > -0.035f) r.take(OFF, off, f); r.take(IN, in, f); }
        const float wasF = sole(w[i], e), isF = sole(s[i], e); if (wasF < 0.012f) { if (gSay && fabsf(isF - wasF) > 0.02f) printf("    frame %d %s foot of the %s: %.1f cm %s the ground\n", f, e ? "right" : "left", kWho[i], fabsf(isF) * 100, isF > 0 ? "above" : "under"); r.take(SOLE, fabsf(isF - wasF), f); } }
      { int bone = 0; const float down = std::min(0.0f, lowest(w[i])) - lowest(s[i], &bone); if (gSay && down > 0.03f) printf("    frame %d %s bone %d: %.1f cm under the ground\n", f, kWho[i], bone, down * 100); r.take(UNDER, down, f); }
      { int bone = 0, was = 0; const float more = inside(s[i], g[1 - i], &bone) - std::max(inside(w[i], gw[1 - i], &was), 0.02f); if (gSay && more > 0.03f) printf("    frame %d %s bone %d: %.1f cm deeper in the other than it was\n", f, kWho[i], bone, more * 100); r.take(DEPTH, more, f); } }
  }
  return r;
}

// One clip ends and the next begins: how far does the worst joint of a body move there, more than in the clips themselves? (The game lets such a difference melt away in about a tenth of a second.)
struct Join { const char *from, *to; float ahead; };            // ahead: so much further on along +Z is the second clip's anchor
const Join kJoin[] = {{"shot", "mount_loop", 1.90f}, {"slam", "mount_loop", 0.60f}, {"everett/sig", "mount_loop", 0.60f}, {"stuff", "choke_loop", 0}, {"clinch_in", "clinch_loop", 0}, {"knee_l", "clinch_loop", 0}, {"knee_r", "clinch_loop", 0}, {"elbow_l", "mount_loop", 0}, {"elbow_r", "mount_loop", 0},
  {"buck_l", "save_l", 0}, {"buck_r", "save_r", 0}, {"buck_l", "thrown_l", 0}, {"buck_r", "thrown_r", 0}, {"save_l", "mount_loop", 0}, {"save_r", "mount_loop", 0}, {"thrown_l", "getup_l", 0}, {"thrown_r", "getup_r", 0}};
static float joint(const Join& j, const string& a, const string& b) {
  auto file = [](const string& n) { return strchr(n.c_str(), '/') ? n : "pair/" + n; }; const Mesh* m[2][2] = {{&body(a), &body(b)}, {&body("boone"), &body("truck")}}; const Clip *one[2] = {&load(file(j.from) + "_b"), &load(file(j.from) + "_t")}, *two[2] = {&load(file(j.to) + "_b"), &load(file(j.to) + "_t")}; vector<xform> x[2][2][2];
  for (int k = 0; k < 2; k++) for (int e = 0; e < 2; e++) { Pose p[2]; const Clip** c = e ? two : one; (k ? originals() : theirs(a, b)).pose(*c[0], *c[1], e ? 0 : c[0]->duration(), p[0], p[1]); for (int i = 0; i < 2; i++) { Shape s; s.set(*m[k][i], p[i], false); x[k][e][i] = s.bones; } }
  float worst = 0; int man = 0, bone = 0; for (int i = 0; i < 2; i++) for (size_t q = 0; q < B_L_FINGER0; q++) { auto off = [&](int k) { return length(x[k][1][i][q].p + vec3{0, 0, j.ahead} - x[k][0][i][q].p); }; if (const float v = off(0) - off(1); v > worst) { worst = v; man = i; bone = int(q); } }
  if (gSay && worst > 0.03f) printf("    from %s to %s: %s bone %d by %.1f cm\n", j.from, j.to, man ? "other" : "top", bone, worst * 100); return worst * 100;
}

// ---------------------------------------------------------------- writing
static void table(const string& path) {
  string o = "// Boone and Truck in numbers, a tenth of a millimetre to one. Written by pairfit_test --table: do not change by hand.\n";
  for (const char* n : {"boone", "truck"}) {
    Build b; b.measure(body(n)); char s[64]; auto put = [&](float v) { snprintf(s, sizeof s, "%d,", int(lroundf(v * 10000))); o += s; };
    o += string("const short k") + (n[0] == 'b' ? "Boone" : "Truck") + "[] = {"; for (auto& v : b.at) { put(v.x); put(v.y); put(v.z); } o += "\n  "; for (int p = 0; p < Build::PARTS; p++) { put(b.from[p]); put(b.to[p]); } for (auto& f : b.boot) for (auto& v : f) { put(v.foot.x); put(v.foot.y); put(v.foot.z); put(v.toes.x); put(v.toes.y); put(v.toes.z); put(v.w); } for (auto& l : b.edge) for (auto& v : l) { put(v.x); put(v.y); put(v.z); } put(b.palm);
    for (auto& p : b.girth) { o += "\n  "; for (auto& r : p) for (float v : r) put(v); } o.back() = '}'; o += ";\n"; }
  o += "Build read(const short* p) { Build b; auto get = [&] { return float(*p++) * 1e-4f; }; for (auto& v : b.at) { v.x = get(); v.y = get(); v.z = get(); } for (int i = 0; i < Build::PARTS; i++) { b.from[i] = get(); b.to[i] = get(); } for (auto& f : b.boot) for (auto& v : f) { for (vec3* p : {&v.foot, &v.toes}) { p->x = get(); p->y = get(); p->z = get(); } v.w = get(); } for (auto& l : b.edge) for (auto& v : l) { v.x = get(); v.y = get(); v.z = get(); } b.palm = get(); for (auto& q : b.girth) for (auto& r : q) for (float& v : r) v = get(); return b; }\n"
       "const Build& boone() { static const Build b = read(kBoone); return b; }\nconst Build& truck() { static const Build b = read(kTruck); return b; }\n";
  if (!writeFile(path.c_str(), o.data(), o.size())) die("cannot write " + path);
}
static void save(const string& folder, const string& clip, const string& a, const string& b) {
  PairFit fit; const Mesh *m[2] = {&body(a), &body(b)}; fit.create(*m[0], 1, *m[1], 1); const Clip *c[2] = {&load(clip + "_b"), &load(clip + "_t")}; Clip o[2] = {*c[0], *c[1]}; string flatName = clip; std::replace(flatName.begin(), flatName.end(), '/', '_');
  for (size_t f = 0; f < c[0]->frames.size(); f++) { Pose p[2]; fit.pose(*c[0], *c[1], float(f) / c[0]->fps, p[0], p[1]); for (int i = 0; i < 2; i++) { ClipFrame& k = o[i].frames[f]; const float h = m[i]->bindLocal[0].p.y; for (int j = 0; j < 3; j++) k.hip[j] = p[i].hip[j] / h; for (int q = 0; q < NUM_BODY_BONES; q++) { const quat r = p[i].q[q]; const float v[4] = {r.x, r.y, r.z, r.w}; for (int j = 0; j < 4; j++) k.rot[q][j] = i16(lroundf(clampf(v[j], -1, 1) * 32767)); } } }
  for (int i = 0; i < 2; i++) { saveClip((folder + "/" + flatName + (i ? "_t" : "_b") + ".dfa").c_str(), o[i]); saveMesh((folder + (i ? "/other.dfm" : "/top.dfm")).c_str(), *m[i]); }
}

int main(int n, char** v) {
  const char* r = getenv("DF_ASSETS"); gRoot = r ? r : "assets"; if (gRoot.back() != '/') gRoot += '/'; string clips, pairs, folder, tab; int every = 6;
  for (int i = 1; i < n; i++) { const string a = v[i]; auto next = [&] { if (i + 1 >= n) die(a + " needs a value"); return string(v[++i]); }; if (a == "--clip") clips = next(); else if (a == "--pair") pairs = next(); else if (a == "--save") folder = next(); else if (a == "--table") tab = next(); else if (a == "--every") every = atoi(next().c_str()); else if (a == "--say") gSay = true; else die("what is " + a + "?"); }
  if (!tab.empty()) { table(tab); return 0; }
  auto split = [](const string& s, char c) { vector<string> o; string w; for (char x : s + c) if (x == c) { if (!w.empty()) o.push_back(w); w.clear(); } else w += x; return o; };
  vector<string> names = split(clips, ','); if (names.empty()) for (const char* c : {"shot", "stuff", "choke_loop", "choke_out", "choke_finish", "clinch_in", "clinch_loop", "clinch_out", "knee_l", "knee_r", "slam", "mount_loop", "rest_loop", "elbow_l", "elbow_r", "buck_l", "buck_r", "save_l", "save_r", "thrown_l", "thrown_r", "getup_l", "getup_r", "tap_loop", "release", "late", "ko_ground", "everett/sig", "thicket/sig"}) names.push_back(c);
  // Boone and Truck themselves, the smallest and the biggest people both ways round, thin and long, thick and short, and two giants
  vector<string> who = split(pairs, ' '); if (who.empty()) for (const char* p : {"boone,truck", "truck,boone", "billy,truck", "truck,billy", "everett,billy", "nathan,everett", "jonathan,nathan", "billy,tizon", "tizon,billy", "everett,thicket", "thicket,nathan", "tizon,thicket", "boone:1.57:0.85,truck:2.1:1.35", "truck:1.65:1.2,boone:2.05:0.85"}) who.push_back(p);
  printf("%-31s %-12s | %5s %5s | %5s | %5s %5s | %5s %5s | %5s %5s\n", "centimetres worse than in the", "", "hands", "", "depth", "groun", "d", "jump", "slide", "learn", "pose");
  printf("%-31s %-12s | %5s %5s | %5s | %5s %5s | %5s %5s | %5s %5s\n", "clip itself, at the worst", "clip", "off", "in", "", "under", "sole", "", "/s", "ms", "ms"); int bad = 0, done = 0;
  for (auto& p : who) { const size_t c = p.find(','); const string a = p.substr(0, c), b = p.substr(c + 1); Result all; string late; float join = 0; const Join* at = nullptr;
    for (auto& name : names) {
      if (const size_t own = name.find('/'); own != string::npos && clips.empty() && a.substr(0, a.find(':')) != name.substr(0, own)) continue;      // a throw of his own: nobody else does it
      const string file = name.find('/') == string::npos ? "pair/" + name : name; if (!folder.empty()) { save(folder, file, a, b); continue; }
      const Result r = measure(file, a, b, every); for (int i = 0; i < NUMBERS; i++) if (r.v[i] > all.v[i]) { all.v[i] = r.v[i]; all.at[i] = r.at[i]; } all.learn += r.learn; all.time += r.time / float(names.size()); done++;
      if (!r.good()) { bad++; late += "  " + name + ":"; for (int i = 0; i < NUMBERS; i++) if (r.v[i] > kLimit[i]) { char w[64]; snprintf(w, sizeof w, " %s %.0f (picture %d)", kName[i], r.v[i], r.at[i]); late += w; } late += "\n"; }
      if (names.size() < 6 || !clips.empty()) printf("%-31s %-12s | %5.1f %5.1f | %5.1f | %5.1f %5.1f | %5.1f %5.0f | %5.0f %5.3f\n", p.c_str(), name.c_str(), r.v[OFF], r.v[IN], r.v[DEPTH], r.v[UNDER], r.v[SOLE], r.v[JUMP], r.v[SLIDE], r.learn, r.time); fflush(stdout); }
    if (folder.empty()) for (const Join& j : kJoin) { auto has = [&](const char* n) { return std::find(names.begin(), names.end(), n) != names.end(); }; if (has(j.from) && has(j.to)) if (const float v = joint(j, a, b); v > join) { join = v; at = &j; } }
    if (at) { char w[96]; snprintf(w, sizeof w, "  worst join: %s to %s %.1f\n", at->from, at->to, join); late += w; }
    if (folder.empty()) { printf("%-31s %-12s | %5.1f %5.1f | %5.1f | %5.1f %5.1f | %5.1f %5.0f | %5.0f %5.3f\n%s", p.c_str(), "all", all.v[OFF], all.v[IN], all.v[DEPTH], all.v[UNDER], all.v[SOLE], all.v[JUMP], all.v[SLIDE], all.learn, all.time, late.c_str()); fflush(stdout); } }
  if (folder.empty()) { if (bad) printf("%d of %d are over the limits\n", bad, done); else printf("all good\n"); }
  return bad ? 1 : 0;
}
