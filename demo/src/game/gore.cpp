#include "game/gore.h"

namespace game {
using namespace fight;
namespace {
constexpr float GRAVITY = 9.81f;
float falls(float r) { return clampf(9.65f - 10.3f * expf(-1200 * r), 0.6f, 9.0f); }      // how fast a drop of this size falls in the end: that says how hard the air brakes it
vec3 flying(vec3 v, float r, float dt) { const float t = falls(r); v = v * (1 / (1 + GRAVITY / (t * t) * length(v) * dt)); v.y -= GRAVITY * dt; return v; }
// From the resting body to where it is now, and a direction back.
vec3 outOf(const Actor& a, int b, vec3 rest) { const xform &n = a.bones[size_t(b)], &i = a.mesh->invBind[size_t(b)]; return n.p + rotate(n.q, i * rest) * a.scale; }
vec3 turnOut(const Actor& a, int b, vec3 d) { return rotate(a.bones[size_t(b)].q, rotate(a.mesh->invBind[size_t(b)].q, d)); }
vec3 turnIn(const Actor& a, int b, vec3 d) { return rotate(conj(a.mesh->invBind[size_t(b)].q), rotate(conj(a.bones[size_t(b)].q), d)); }
bool straight(Move m) { return m == MV_JAB || m == MV_RIGHT || m == MV_PAW; }
// Which way a blow throws what it knocks loose: hooks sideways, uppercuts up and back, straight ones back and out to the side, an elbow on the ground down and to the side.
vec3 wayOf(Move m, vec3 way, float side, bool lying) {
  const vec3 across = rotate(yawQuat(yawOf(way)), {-side, 0, 0}), up{0, 1, 0}; if (lying) return normalize(across + up * 0.16f + way * 0.2f);
  switch (m) {
    case MV_HOOK: case MV_WIDE_RIGHT: case MV_HIGH_KICK: return normalize(across * 0.55f + way * 0.80f + up * 0.42f);
    case MV_OVERHAND: return normalize(across * 0.4f + way * 0.8f + up * 0.12f);
    case MV_UPPER: case MV_KNEE: return normalize(up + way * 0.62f + across * 0.18f);
    default: return normalize(across * 0.45f + up * 0.68f + way * 0.55f);      // his head is in the way: it goes out to the side and up
  }
}
struct BodyPart { int a, b; float r; };      // roughly what a man is made of, for asking whether a drop has reached him
const BodyPart kLimbs[] = {{B_HEAD, B_HEAD, 0.115f}, {B_NECK, B_HEAD, 0.07f}, {B_PELVIS, B_SPINE2, 0.17f}, {B_L_ARM, B_R_ARM, 0.11f}, {B_L_ARM, B_L_FORE, 0.06f}, {B_R_ARM, B_R_FORE, 0.06f}, {B_L_FORE, B_L_HAND, 0.055f}, {B_R_FORE, B_R_HAND, 0.055f}, {B_L_HAND, B_L_FINGER0 + 7, 0.06f}, {B_R_HAND, B_R_FINGER0 + 7, 0.06f}, {B_L_THIGH, B_L_CALF, 0.10f}, {B_R_THIGH, B_R_CALF, 0.10f}, {B_L_CALF, B_L_FOOT, 0.06f}, {B_R_CALF, B_R_FOOT, 0.06f}};
}

// ---------------------------------------------------------------- a fight begins, a round ends
void Blood::clean() { for (Mark& k : mark_) k.age = 99; beads_ = clouds_ = strings_ = jets_ = blows_ = 0; for (Man& m : man_) { for (Cut& c : m.cut) c.open = c.flow = c.next = 0; for (Run& r : m.run) r = Run(); for (float& o : m.out) o = 0; m.glove[0] = m.glove[1] = m.wet = m.taken = m.rest = 0; m.seen = false; if (m.a) m.a->sweat = 0; } worn_ = 0; gfx::clearWounds(-1); gfx::clearGround(); }
void Blood::begin(Actor* two, bool first, bool second, u32 seed) {
  clean(); seed_ = seed; count_ = 0;
  static const struct { int bone; vec3 off; } at[PLACES] = {{B_FACE0 + 26, {0.003f, 0.005f, 0.004f}}, {B_FACE0 + 25, {-0.003f, 0.005f, 0.004f}}, {B_FACE0 + 19, {0.006f, 0.012f, 0.004f}}, {B_FACE0 + 18, {-0.006f, 0.012f, 0.004f}}, {B_FACE0 + 27, {0.005f, -0.014f, 0}}, {B_FACE0 + 3, {0.010f, 0.002f, 0}}};      // face bones: outer brows, cheeks, nose, lower lip
  for (int i = 0; i < 2; i++) { Man& m = man_[i]; m.a = &two[i]; m.bleeds = (i ? second : first) && two[i].mesh; if (!m.bleeds) continue; m.skin.build(*two[i].mesh); for (int k = 0; k < PLACES; k++) m.cut[k].there = m.skin.near(two[i].restPoint(at[k].bone) + at[k].off, 0.03f, m.cut[k].on); if (!m.skin.near(two[i].restPoint(B_FACE0 + 27) + vec3{0.005f, -0.030f, -0.006f}, 0.03f, m.lip)) m.lip = m.cut[NOSE].on; }      // under the nose: what comes out of it goes on from there
}
void Blood::choose(int l) { level = l; if (l != BLOOD_OFF) return; beads_ = clouds_ = strings_ = jets_ = 0; for (int i = 0; i < 2; i++) { for (Run& r : man_[i].run) r.left = 0, r.drips = 0; for (int part = 0; part < 3; part++) gfx::wipe(i, part, 1); } gfx::clearGround(); }
void Blood::corner() {
  beads_ = clouds_ = strings_ = jets_ = blows_ = 0;
  for (int i = 0; i < 2; i++) { Man& m = man_[i]; if (!m.bleeds) continue; gfx::wipe(i, 1, 0.62f); gfx::wipe(i, 0, 0.45f); m.wet *= 0.75f; m.glove[0] = m.glove[1] = 0; for (Run& r : m.run) r.left = 0, r.drips = 0; for (Cut& c : m.cut) { c.flow *= 0.3f; c.next = r_.range(4, 9); } m.seen = false; }
}
void Blood::start(float k) {
  worn_ = k; for (Man& m : man_) { m.wet = k; if (!m.bleeds || level == BLOOD_OFF) continue; m.cut[NOSE].open = m.cut[NOSE].flow = k; if (k > 0.35f) m.cut[&m == man_ ? BROW_L : BROW_R].open = m.cut[&m == man_ ? BROW_L : BROW_R].flow = k * 0.9f; if (k > 0.6f) m.cut[LIP].open = m.cut[LIP].flow = k * 0.7f; }
  for (int i = 0; i < 2; i++) { Man &m = man_[i], &o = man_[1 - i]; if (!m.bleeds) continue; const vec3 c = m.a->chest(), f = yawDir(m.a->yaw), s{f.z, 0, -f.x}; if (o.bleeds) for (int n = 0; n < int(70 * k * k); n++) { Bead b{c + f * 0.5f + s * r_.range(-0.3f, 0.3f) + vec3{0, r_.range(-0.15f, 0.45f), 0}, f * r_.range(-5, -2) + s * r_.range(-1, 1) + vec3{0, r_.range(-1.5f, 0.8f), 0}, 0.0005f + 0.0018f * r_.f() * r_.f(), 1, 1, 1 - i}; for (int t = 0; t < 30 && !lands(b); t++) b.p += b.v * 0.01f; } }
  for (int n = 0; n < int(90 * k); n++) { const float a = r_.range(0, TAU), d = 1.4f * sqrtf(r_.f()); ground({{sinf(a) * d, 0, cosf(a) * d}, {r_.range(-2, 2), r_.range(-4, -2), r_.range(-2, 2)}, 0.0006f + 0.002f * r_.f() * r_.f(), 1, 1, 0}); }
  for (int t = 0; t < 260; t++) for (int i = 0; i < 2; i++) bleed(man_[i], i, 0.05f); beads_ = 0;
}

// ---------------------------------------------------------------- what the fight tells
void Blood::event(const Event& e, const Bout& f) {
  const int w = e.who, o = 1 - w; if (!man_[0].a || blows_ >= 4) return; const Fighter& him = f.f[o]; const u32 seed = seed_ * 31 + u32(++count_) * 7919;
  if (e.type == E_ELBOW) { if (e.power > 0.02f) blow_[blows_++] = {o, e.move, e.dir < 0 ? 1 : -1, e.power, him.head, yawDir(f.anchorYaw), true, seed}; return; }
  if (e.type != E_HIT || e.move == MV_BODY_L || e.move == MV_BODY_R || e.move == MV_BODY_KICK || e.move == MV_KNEE || e.move == MV_LOW_KICK || him.hurt == HURT_BODY) return;
  blow_[blows_++] = {o, e.move, e.dir, e.power, him.head, yawDir(man_[w].a->yaw), false, seed, him.state == S_DOWN || him.state == S_KO};
}
int Blood::pick(const Blow& b, float side) {
  const int brow = side < 0 ? BROW_L : BROW_R, cheek = side < 0 ? CHEEK_L : CHEEK_R; const float x = r_.f();
  if (b.lying) return x < 0.60f ? brow : x < 0.85f ? cheek : NOSE; if (b.move == MV_UPPER) return x < 0.5f ? LIP : NOSE; if (straight(b.move)) return x < 0.45f ? NOSE : x < 0.68f ? LIP : x < 0.90f ? brow : cheek; return x < 0.42f ? brow : x < 0.72f ? cheek : x < 0.88f ? NOSE : LIP;
}
void Blood::blow(const Blow& b) {
  Man& m = man_[b.to]; Actor& V = *m.a; if (!m.bleeds) return; r_ = Rng(b.seed); const float side = b.dir ? float(b.dir) : r_.f() < 0.5f ? 1.0f : -1.0f, worn = maxf(b.hurt, worn_), p = b.power; int at = pick(b, side); if (!m.cut[at].there) return;
  gfx::wound(b.to, V.model, m.cut[at].on.p, 0.052f, {0, 0.08f + 0.36f * p, 0, 0}, 5.3f * float(at) + 23.0f * float(b.to), 0);
  // He bleeds from one place. A second and a third open only late: until then every blow makes the first one worse.
  int worst = -1, open = 0; for (int i = 0; i < PLACES; i++) if (m.cut[i].open > 0) { open++; if (worst < 0 || m.cut[i].open > m.cut[worst].open) worst = i; }
  if (open > int(worn > 0.45f) + int(worn > 0.75f) && m.cut[at].open <= 0) at = worst; else if (!open && (at == CHEEK_L || at == CHEEK_R)) at = NOSE; Cut& c = m.cut[at]; if (!c.there) return;
  const vec3 w = wayOf(b.move, b.way, side, b.lying), turn = normalize(cross(b.way, w) + vec3{0, 0.001f, 0}); float flow = 0;
  if (level != BLOOD_OFF) {
    // Most blows only bruise him. Blood flies, and skin opens, when one is really hard, when it puts him down, or when his face has taken a whole row of them; and then not again for a while.
    m.taken += p * (b.lying ? 0.7f : 1); const bool hard = p > 0.87f || b.down, many = m.taken > lerpf(5.0f, 3.2f, sat(worn)) && p > 0.28f, flies = b.down || (m.rest <= 0 && ((hard && r_.f() < 0.75f) || many));
    float old = 0; for (const Cut& x : m.cut) old = maxf(old, x.flow); Cut& n = c;
    if (const float by = hard ? 0.22f + 0.6f * maxf(p - 0.75f, 0) : many ? 0.20f + 0.35f * p * worn : 0; by > 0) { if (n.open <= 0) specks(b.to, n, 3); else if (r_.f() < 0.4f) specks(b.to, n, 1); n.open = minf(n.open + by * (n.open > 0 ? 0.5f : 1), 1); n.flow = minf(n.flow + by * 1.1f, 1); n.next = minf(n.next, r_.range(0.10f, 0.35f)); }
    // What is on his face already leaves it on the far side, and from nose and mouth; between the glove and the head there is little room.
    for (int i = 0; i < PLACES; i++) { Cut& x = m.cut[i]; m.out[i] = 0; if (x.open <= 0) continue; const float at_ = i == BROW_L || i == CHEEK_L ? -1.0f : i == BROW_R || i == CHEEK_R ? 1.0f : 0; if (at_ * side >= 0) x.flow = minf(x.flow + (flies ? 0.30f : 0.12f) * p * x.open, 1); m.out[i] = x.flow * (straight(b.move) ? 1 : at_ * side > 0 ? 0.45f : 1.0f); flow = maxf(flow, m.out[i]); }
    if (flies || old > 0.4f) touch(b, old); if (flies) { m.taken = 0; m.rest = r_.range(6, 11); splash(b.to, w, turn, sat(maxf(p, 0.65f) * (0.55f + 0.85f * flow)), 1); }
  }
  const float water = sat((m.wet - 0.15f) * 1.2f) * sat(p * 1.3f - 0.2f); if (water > 0.08f) splash(b.to, normalize(w + vec3{0, 0.35f, 0}), turn, water, 0);
}
// A few lie near the cut, every one of another size, most of them round.
void Blood::specks(int who, const Cut& c, int n) {
  const float r[] = {0.0016f, 0.0005f, 0.0010f, 0.0007f}; const int from = r_.i(4);
  for (int i = 0; i < n; i++) { const float a = r_.range(0, TAU), far = r_.range(0.010f, 0.032f); const vec3 e = normalize(cross(c.on.n, vec3{0, 1, 0})), d = e * cosf(a) + cross(c.on.n, e) * sinf(a); Surface::Spot s; if (man_[who].skin.near(c.on.p + d * far, 0.03f, s)) drop(who, s, normalize(d * (i == 2 ? 1.0f : 0.15f) - s.n), r[(i + from) % 4], 2, r_.range(0.6f, 1.0f)); }
}
// What the glove takes with it, and what it leaves on his face.
void Blood::touch(const Blow& b, float flow) {
  Man &m = man_[b.to], &o = man_[1 - b.to]; if (b.move == MV_HIGH_KICK || b.move == MV_SIGNATURE) return; const vec3 face = source(b.to, NOSE); const int h = length2(o.hand[0] - face) < length2(o.hand[1] - face) ? 0 : 1; const float had = o.glove[h], much = minf(flow * 0.9f + had * 0.5f, 1); o.glove[h] = maxf(had, flow * 0.9f); if (much < 0.12f) return;
  const Cut* c = nullptr; for (const Cut& x : m.cut) if (x.open > 0 && (!c || x.flow > c->flow)) c = &x; const float side = b.dir ? float(-b.dir) : r_.range(-1, 1); Surface::Spot s;
  if (c && (!had || r_.f() < 0.35f)) {      // it drags some of it away from the cut, the way it slides off
    const vec3 across = normalize(cross(c->on.n, vec3{0, 1, 0})), d = normalize(across * -side + vec3{0, r_.range(-0.5f, 0.3f), 0}); const float l = r_.range(0.014f, 0.026f); if (m.skin.near(c->on.p + d * (l * 0.7f), 0.03f, s)) gfx::dab({b.to, s.part, s.uv, s.along(d * l), s.along(cross(s.n, d) * r_.range(0.008f, 0.014f)), {0.10f + 0.20f * much, 0, 1, 0}, gfx::DAB_SMEAR, 0, r_.range(0, 50)});
  }
  if (!o.bleeds || !o.a->mesh) return; const int hand = h ? B_R_HAND : B_L_HAND, tip = (h ? B_R_FINGER0 : B_L_FINGER0) + 6; const vec3 a = o.a->restPoint(hand), q = o.a->restPoint(tip), k = a + (q - a) * 1.25f;      // the knuckles
  if (o.skin.near(k + vec3{r_.range(-0.015f, 0.015f), r_.range(-0.01f, 0.02f), r_.range(-0.015f, 0.03f)}, 0.07f, s)) { const vec3 d = normalize(cross(s.n, vec3{0.3f, 1, 0.2f})), e = cross(s.n, d); gfx::dab({1 - b.to, s.part, s.uv, s.along(d * 0.026f), s.along(e * 0.020f), {0.20f + 0.45f * much, 0, 1, 0}, gfx::DAB_SMEAR, 0, r_.range(0, 50)}); }
}

// ---------------------------------------------------------------- into the air
vec3 Blood::source(int who, int place) const { const Man& m = man_[who]; if (place >= 0 && m.cut[place].there) return outOf(*m.a, m.cut[place].on.bone, m.cut[place].on.p); return m.a->headCenter(); }
vec3 Blood::cone(vec3 w, float s) { const vec3 a = normalize(cross(w, fabsf(w.y) < 0.9f ? vec3{0, 1, 0} : vec3{1, 0, 0})), b = cross(w, a); const float t = r_.range(0, TAU), k = s * sqrtf(r_.f()); return normalize(w + (a * cosf(t) + b * sinf(t)) * k); }
// Nothing flies through his head: what would, goes past the cheek.
vec3 Blood::leaves(int who, int place, vec3 w, float spread) { const Man& m = man_[who]; vec3 d = cone(w, spread); if (place < 0 || !m.cut[place].there) return d; const vec3 n = turnOut(*m.a, B_HEAD, place >= NOSE ? vec3{0, 0, 1} : m.cut[place].on.n); const float in = dot(d, n); return in < 0.30f ? normalize(d + n * ((0.30f - in) * 0.38f)) : d; }
void Blood::bead(vec3 p, vec3 v, float r, float blood, int from, float ahead) { if (beads_ >= int(sizeof bead_ / sizeof bead_[0])) bead_[0] = bead_[--beads_]; Bead& b = bead_[beads_++]; b = {p, v, r, 0, blood, from}; b.p += v * ahead; b.v = flying(v, r, ahead); }
void Blood::cloud(int who, vec3 at, vec3 w, float speed, float spread, float blood, float life) {
  if (clouds_ >= int(sizeof cloud_ / sizeof cloud_[0])) cloud_[0] = cloud_[--clouds_]; const float ahead = 0.016f;
  Cloud& c = cloud_[clouds_++]; c = {at, at, w * (speed * 0.30f), cone(w, 0.06f) * speed, 0.010f, speed * spread, 0, life, blood, r_.f(), 12, who}; c.a += c.va * ahead; c.b += c.vb * ahead; c.wide += c.grow * ahead;
}
// Strings. The first of a splash still hangs on the skin: its tip is the fastest part of it, so it gets longer and thinner towards the tip. The others have come off already and fly along, a fat drop ahead and a tail behind.
// Soon they are only pieces, then beads. The head turns meanwhile, so they are bent and never straight.
void Blood::string(int who, int place, vec3 w, vec3 turn, float speed, float thick, float snap, float blood, bool hangs) {
  if (strings_ >= int(sizeof string_ / sizeof string_[0])) return; const vec3 at = source(who, place);
  String& s = string_[strings_++]; s.n = 9; s.age = 0; s.snap = snap; s.blood = blood; s.from = who; s.place = place; s.hangs = hangs; s.cut = r_.next(); const float ahead = 0.016f, bow = hangs ? r_.range(0.8f, 1.6f) : r_.range(0.15f, 0.35f), slow = hangs ? 0.08f : r_.range(0.82f, 0.91f), kink = r_.range(0.20f, 0.42f), wave = r_.range(0, TAU);
  const vec3 about = normalize(turn * (r_.f() < 0.25f ? -1.0f : 1.0f) + cone(turn, 1) * 0.8f), off = normalize(cross(about, w) + about * r_.range(-0.8f, 0.8f));
  for (int i = 0; i < s.n; i++) { const float u = float(i) / float(s.n - 1); s.v[i] = rotate(fromRotVec(about * ((u - 0.6f) * bow)), w) * (speed * lerpf(slow, 1, u)) + off * (kink * sinf(wave + u * 4.2f)); s.p[i] = at + s.v[i] * ahead; }
  s.much = PI * thick * thick * (speed * (1 - slow) * 0.030f) / float(s.n - 1);                  // this thick when it is thirty milliseconds old
}
// How thick it is at each knot: the same blood on a longer way is thinner, and where it will break it gets a waist.
void Blood::String::radii(float* r) const {
  const float neck = smoothstepf(0.1f, 0.75f, age / snap);
  for (int k = 0; k < n; k++) { float l = 0; int m = 0; if (k) { l += length(p[k] - p[k - 1]); m++; } if (k < n - 1) { l += length(p[k + 1] - p[k]); m++; } r[k] = minf(sqrtf(much * float(m) / (PI * maxf(l, 0.002f))), 0.0035f) * share(k) * (waist(k) ? 1 - neck : 1 + 0.5f * neck) * (1 + 0.42f * sinf(float(k) * 2.4f + snap * 900)); }
}
float size(float q, float k) { return 0.0010f + (0.0036f + 0.0034f * k) * q * q * q * lerpf(q, 1, 0.25f); }      // many fine ones, a few as big as a pea. k: how hard the blow was
int Blood::opening(int who) { const Man& m = man_[who]; float all = 0; for (float o : m.out) all += o; all *= r_.f(); for (int i = 0; i < PLACES; i++) if ((all -= m.out[i]) < 0 && m.out[i] > 0) return i; return NOSE; }
// One blow's worth of blood, or of water off his hair and face.
void Blood::splash(int who, vec3 w, vec3 turn, float k, float blood) {
  const bool b = blood > 0.5f; const float speed = b ? 3.2f + 4.2f * k : 2.6f + 4.4f * k, spread = b ? 0.50f : 0.85f, life = b ? 0.045f : 0.030f, all = b ? 46 + 150 * k : 20 + 90 * k;
  if (jets_ < 6) jet_[jets_++] = {who, w, turn, speed, spread, all * 0.45f / life, 0, life, blood, k};
  // It tears into threads and every thread into a row of drops, so most of them lie along a few bent lines. Blood comes out of the cuts, water off his whole head.
  struct { vec3 d, off; float bow; int from; } row[8]; const int rows = 3 + int(k * 4.9f); auto off = [&] { return b ? cone(w, 1) * 0.006f : cone(w, 1.5f) * 0.11f; };
  for (int i = 0; i < rows; i++) { const int from = b ? opening(who) : -1; const vec3 o = off(); row[i] = {b ? leaves(who, from, w, spread) : normalize(w * 0.7f + o * 7.0f + cone(w, 1) * 0.3f), o, r_.range(0.25f, 1.0f), from}; }
  for (int i = 0; i < int(all * 0.55f); i++) {
    const float q = r_.f(), u = r_.f(); const bool in = r_.f() < 0.72f; const auto& t = row[i % rows]; const int from = in ? t.from : b ? opening(who) : -1; const vec3 d = in ? normalize(rotate(fromRotVec(turn * ((u - 0.6f) * t.bow)), t.d) + cone(w, 1) * 0.04f) : leaves(who, from, w, spread), at = source(who, from) + (in && !b ? t.off : off());
    bead(at, d * (speed * lerpf(0.25f, 1.3f, u) * (in ? 1 : 1 - 0.35f * q)), b ? size(q, k) : 0.0007f + 0.0020f * q * q * q, blood, who, r_.range(0.006f, 0.026f));
  }
  if (b) for (int i = 0, n = int(k * 4.4f + r_.f()); i < n; i++) { const int from = opening(who); string(who, from, leaves(who, from, w, 0.42f), turn, speed * (i ? r_.range(0.40f, 1.0f) : r_.range(0.28f, 0.38f)), i ? r_.range(0.0017f, 0.0028f) : 0.0027f, i ? r_.range(0.070f, 0.125f) : r_.range(0.045f, 0.065f), blood, !i); }
  for (int i = 0, n = (b ? 3 : 2) + int(k * 3.5f); i < n; i++) { const int from = b ? opening(who) : -1; const vec3 at = source(who, from) + cone(w, 1.0f) * (b ? 0 : 0.08f); cloud(who, at, leaves(who, from, w, b ? 0.30f : 0.6f), speed * r_.range(0.8f, 1.3f), r_.range(0.14f, 0.30f), blood, b ? r_.range(0.22f, 0.38f) : r_.range(0.16f, 0.26f)); }
}

// ---------------------------------------------------------------- where it lands
void Blood::drop(int who, const Surface::Spot& on, vec3 dir, float r, float speed, float much) {      // dir: on the resting body
  const bool cloth = on.part == 2; const float in = maxf(fabsf(dot(dir, on.n)), cloth ? 0.5f : 0.36f), wide = minf(r * (1.15f + 0.16f * speed), on.part == 1 ? 0.0030f : 0.0045f) * (cloth ? 1.5f : 1); vec3 t = dir - on.n * dot(dir, on.n); t = length(t) > 0.05f ? normalize(t) : normalize(cross(on.n, vec3{0.2f, 1, 0.1f}));
  gfx::dab({who, on.part, on.uv, on.along(t * (wide / in)), on.along(cross(on.n, t) * wide), {much, 0, cloth ? 0.3f : 1.0f, 0}, gfx::DAB_DROP, sat((1 / in - 1.3f) * 0.6f), r_.range(0, 90)});      // on cloth it spreads and goes dull
}
bool Blood::lands(Bead& b) {
  for (int i = 0; i < 2; i++) {
    Man& m = man_[i]; if (!m.bleeds || (b.from == i && b.age < 0.06f)) continue; const Actor& a = *m.a; if (length2(b.p - a.chest()) > 1.6f) continue;
    for (const BodyPart& l : kLimbs) {
      if (b.from == i && l.b == B_HEAD) continue;
      const vec3 p = l.a == B_HEAD ? a.headCenter() : a.bone(l.a), q = l.b == B_HEAD ? p : a.bone(l.b), d = q - p; const float u = sat(dot(b.p - p, d) / maxf(length2(d), 1e-6f)), R = l.r * a.scale; if (length2(b.p - p - d * u) > R * R) continue;
      const int bone = u > 0.5f && l.b < B_L_FINGER0 ? l.b : l.a; const vec3 in = turnIn(a, bone, normalize(b.v)); vec3 rest = a.bindPoint(bone, b.p); Surface::Spot s; for (int back = 0; back < 5; back++, rest -= in * 0.022f) { if (!m.skin.near(rest, 0.034f, s)) continue; if (dot(rest - s.p, s.n) > 0.012f && !back) break; if (dot(in, s.n) < 0 && b.blood > 0.5f && b.r > 0.0003f) drop(i, s, in, b.r, length(b.v), b.r > 0.0009f ? 1.0f : 0.75f); return true; }
    }
  }
  return false;
}
void Blood::ground(const Bead& b) {
  if (b.blood < 0.5f || b.r < 0.00045f || (b.r < 0.0010f && r_.f() < 0.6f) || fabsf(b.p.x) > 14 || fabsf(b.p.z) > 14) return; const bool thins = gfx::puddle(b.p.x, b.p.z, wet) > 0.5f; const float v = length(b.v), in = maxf(-b.v.y / maxf(v, 0.01f), 0.17f), wide = b.r * (1.6f + 0.35f * v); if (thins) { if (b.r > 0.001f) gfx::spot({{b.p.x, 0.004f, b.p.z}, {0, 0, wide * 2.2f}, {wide * r_.range(1.6f, 2.8f), 0, 0}, 0, 0.24f, r_.range(0, 90)}); return; } vec3 t{b.v.x, 0, b.v.z}; t = length(t) > 0.05f ? normalize(t) : vec3{1, 0, 0};
  gfx::spot({{b.p.x, 0.004f, b.p.z}, t * (wide / in), vec3{-t.z, 0, t.x} * wide, sat((1 / in - 1.10f) * 0.8f), 1, r_.range(0, 90)}); if (b.r > 0.0010f) mark_[marks_++ % 24] = {b.p, 0};
}

// A shoe that slides over a fresh spot drags it along, and a bleeding head on the ground leaves more every time it moves.
void Blood::tread(Man& m, float dt) {
  const Actor& a = *m.a; for (Mark& k : mark_) k.age += dt;
  for (int i = 0; i < 2; i++) {
    const vec3 p = lerp(a.bone(i ? B_R_FOOT : B_L_FOOT), a.bone(i ? B_R_TOE : B_L_TOE), 0.7f), d = p - m.foot[i]; const float l = sqrtf(d.x * d.x + d.z * d.z), v = l / maxf(dt, 0.001f); m.foot[i] = p; if (!m.seen || p.y > 0.07f * a.scale || v < 0.15f || v > 5) continue; const vec3 w = vec3{d.x, 0, d.z} * (1 / l);
    for (Mark& k : mark_) { if (k.age > 14 || length2(vec3{k.p.x - p.x, 0, k.p.z - p.z}) > 0.0075f) continue; const float far = r_.range(0.03f, 0.065f); gfx::spot({vec3{k.p.x, 0.004f, k.p.z} + w * (far * 0.7f), w * far, vec3{-w.z, 0, w.x} * r_.range(0.014f, 0.028f), 2, 0.8f, r_.range(0, 90)}); k.age = 99; }
  }
  const Cut* c = nullptr; for (const Cut& x : m.cut) if (x.flow > 0.12f && (!c || x.flow > c->flow)) c = &x; m.lies -= dt; if (!c || m.head.y > 0.34f || m.lies > 0 || level == BLOOD_OFF) return; m.lies = 0.55f;
  vec3 p = outOf(a, c->on.bone, c->on.p); p.y = 0.004f; if (gfx::puddle(p.x, p.z, wet) > 0.35f) return; const vec3 d = p - m.lay; const float l = length(d); m.lay = p; if (l > 0.05f && l < 0.4f) gfx::spot({p - d * 0.5f, d * 0.6f, normalize(vec3{-d.z, 0, d.x}) * r_.range(0.022f, 0.040f), 2, 0.9f, r_.range(0, 90)}); else if (r_.f() < 0.5f) gfx::spot({p + vec3{r_.range(-0.02f, 0.02f), 0, r_.range(-0.02f, 0.02f)}, {0, 0, r_.range(0.006f, 0.015f)}, {r_.range(0.006f, 0.013f), 0, 0}, 0, 1, r_.range(0, 90)});
}

// ---------------------------------------------------------------- what runs down his face
void Blood::bleed(Man& m, int who, float dt) {
  if (!m.bleeds || level == BLOOD_OFF) return; const Actor& a = *m.a;
  for (Cut& c : m.cut) {
    if (c.open <= 0 || !c.there) continue; c.flow *= expf(-dt / 24); c.next -= dt; if (c.next > 0 || c.flow < 0.06f) continue; c.next = lerpf(6.0f, 1.3f, c.flow) * r_.range(0.7f, 1.3f);
    for (Run& r : m.run) if (r.left <= 0 && r.drips <= 0) { r = Run(); r.on = &c == &m.cut[NOSE] ? m.lip : c.on; r.from = r.on.p; r.left = 0.025f + 0.20f * c.flow * r_.range(0.5f, 1.1f); r.wide = lerpf(0.0011f, 0.0021f, c.flow) * r_.range(0.8f, 1.25f); r.seed = float(23 * who + 11 * int(&c - m.cut) + r_.i(1 + int(c.open * 2.6f)) * 3); break; }      // a new trickle takes the wet way of the last one; only a bad cut has several
    const float R = 0.0025f + 0.0045f * c.open; const vec3 d = normalize(cross(c.on.n, vec3{r_.range(-0.3f, 0.3f), 1, 0})); const bool nose = &c == &m.cut[NOSE]; gfx::dab({who, c.on.part, c.on.uv, c.on.along(d * R * (nose ? 1.2f : 1.9f)), c.on.along(cross(c.on.n, d) * R * (nose ? 1.0f : 0.72f)), {0.95f, 0, 1, 0}, gfx::DAB_DROP, 0, 7.0f * float(&c - m.cut)});
  }
  const vec3 eye = a.restPoint(B_FACE0 + 1);
  for (Run& r : m.run) {
    if (r.drips > 0) { r.wait -= dt; if (r.wait > 0) continue; r.wait = r_.range(0.25f, 1.1f); r.drips--; bead(outOf(a, r.on.bone, r.on.p) + vec3{0, -0.004f, 0}, m.headV * 0.6f, r_.range(0.0016f, 0.0023f), 1, who, 0); beads_ > 0 ? void(bead_[beads_ - 1].age = 0.05f) : void(); continue; }
    if (r.left <= 0) continue; const vec3 n = r.on.n; vec3 t = turnIn(a, r.on.bone, {0, -1, 0}); const float under = dot(t, n); t -= n * under; const float s = length(t);
    if (under > 0.72f && r.left > 0.012f) { Surface::Spot below; const vec3 g = t + n * under; if (m.skin.near(r.on.p + g * 0.014f - n * 0.003f, 0.010f, below) && dot(g, below.n) < 0.6f) { r.on = below; r.from = below.p; continue; } }      // over the edge of the lip and on
    if (under > 0.72f || s < 0.2f) { if (under > 0.3f && r.left > 0.02f) { r.drips = 1 + int(r.left * 22); r.wait = r_.range(0.1f, 0.5f); } r.left = 0; continue; }
    t = t * (1 / s); t = normalize(t + cross(n, t) * (0.55f * noise1(r.gone * 70, int(r.seed)))); const vec3 e{eye.x * signf(r.on.p.x), eye.y, eye.z}, off = r.on.p - e; const float near = length(off); if (near < 0.024f) { const vec3 o = off - n * dot(off, n); t = normalize(t - normalize(o) * minf(dot(t, normalize(o)), 0.0f) + normalize(o) * (0.5f * (1 - near / 0.024f))); }
    const float go = (0.016f + 0.060f * expf(-r.gone * 9)) * (0.4f + 0.6f * s) * dt; Surface::Spot to; if (!m.skin.near(r.on.p + t * go, 0.016f, to)) { r.left = 0; continue; } r.gone += go; r.left -= go; r.on = to; const vec3 d = to.p - r.from; const float l = length(d); if (l < 0.0045f && r.left > 0) continue;
    if (l < 0.02f && l > 0.0005f) { const float w = r.wide * (0.75f + 0.5f * noise1(r.gone * 120, int(r.seed) + 9)) * (r.left <= 0 ? 1.35f : 1), thick = 0.62f + 0.25f * noise1(r.gone * 45, int(r.seed) + 5); Surface::Spot mid; if (m.skin.near(r.from + d * 0.5f, 0.016f, mid)) gfx::dab({who, mid.part, mid.uv, mid.along(d * 0.62f), mid.along(cross(mid.n, normalize(d)) * w), {thick, 0, 1, 0}, gfx::DAB_RUN, 0, r.seed}); if (r.left <= 0) gfx::dab({who, to.part, to.uv, to.along(normalize(d) * (r.wide * 2.1f)), to.along(cross(to.n, normalize(d)) * (r.wide * 1.35f)), {1, 0, 1, 0}, gfx::DAB_DROP, 0.1f, r.seed}); } r.from = to.p;      // it stops where a bead hangs
  }
}

// ---------------------------------------------------------------- every picture
void Blood::update(float dt, const Bout* f) {
  if (!man_[0].a) return; shutter_ = clampf(dt * 0.35f, 0, 0.006f);      // a short one, as when sport is filmed
  for (int i = 0; i < 2; i++) { Man& m = man_[i]; const Actor& a = *m.a; if (a.bones.empty()) return; const vec3 h = a.headCenter(); for (int k = 0; k < 2; k++) { const vec3 p = a.bone(k ? B_R_HAND : B_L_HAND); m.handV[k] = m.seen ? (p - m.hand[k]) * (1 / maxf(dt, 0.001f)) : vec3{}; if (length2(m.handV[k]) > 250) m.handV[k] = {}; m.hand[k] = p; } m.headV = m.seen ? (h - m.head) * (1 / maxf(dt, 0.004f)) : vec3{}; if (length2(m.headV) > 60) m.headV = m.headV * (7.7f / length(m.headV)); m.head = h; if (m.bleeds) tread(m, dt); m.seen = true; bleed(m, i, dt); }
  for (int i = 0; i < 2; i++) { Man& m = man_[i]; m.rest -= dt; if (f && f->phase == PH_FIGHT) m.wet = minf(m.wet + dt * (1.3f - 0.6f * f->f[i].stamina) / 190, 1); if (m.bleeds) m.a->sweat = m.wet; }      // dry at the bell, soaked in the third round
  for (int i = 0; i < blows_; i++) blow(blow_[i]); blows_ = 0;
  for (int i = 0; i < 2; i++) for (int k = 0; k < 2; k++) {      // a glove that has just been in blood throws some of it off when it swings: a short line of drops
    Man& m = man_[i]; const float v = length(m.handV[k]); float& on = m.glove[k]; on *= expf(-dt / 9); if (on < 0.15f || v < 5 || v > 25 || m.a->bones.empty()) continue; const vec3 tip = m.a->bone((k ? B_R_FINGER0 : B_L_FINGER0) + 6);
    for (int n = int(on * 260 * dt + r_.f()); n > 0; n--) { const float q = r_.f(), back = r_.range(0, dt); bead(tip - m.handV[k] * back, m.handV[k] * r_.range(0.55f, 0.95f) + cone({0, 1, 0}, 3) * 0.25f, 0.0006f + 0.0014f * q * q * q, 1, i, back); } on -= minf(on, 2.2f * dt);
  }
  for (int i = 0; i < jets_;) { Jet& j = jet_[i]; const float gone = minf(dt, j.life - j.age), n = j.rate * gone; const vec3 w = rotate(fromRotVec(j.turn * (-9 * j.age)), j.way), own = man_[j.who].headV * 0.5f; const bool b = j.blood > 0.5f; for (int k = int(n + r_.f()); k > 0; k--) { const float q = r_.f(); const int from = b ? opening(j.who) : -1; bead(source(j.who, from) + cone(w, 1) * (b ? 0.006f : 0.11f), leaves(j.who, from, w, j.spread) * (j.speed * r_.range(0.2f, 0.95f)) + own, b ? size(q, j.k) : 0.0007f + 0.0020f * q * q * q, j.blood, j.who, r_.range(0, gone)); } j.age += dt; if (j.age >= j.life) jet_[i] = jet_[--jets_]; else i++; }
  for (int i = 0; i < strings_;) {
    String& s = string_[i]; const vec3 pull = s.age < 0.05f ? man_[s.from].headV * dt : vec3{}; s.age += dt; for (int k = 0; k < s.n; k++) { const float u = 1 - float(k) / float(s.n - 1); s.v[k].y -= GRAVITY * dt; s.v[k] = s.v[k] * (1 - minf(1.2f * dt, 0.5f)); s.p[k] += s.v[k] * dt + pull * (u * u); }
    if (s.age < s.snap) { i++; continue; } for (int k = 0; k < s.n; k++) if (!s.waist(k)) { bead(s.p[k], s.v[k] + cone(s.v[k], 1) * 0.15f, powf(s.much * 1.3f * s.share(k) * s.share(k) * 0.2387f, 1.0f / 3), s.blood, s.from, 0); bead_[beads_ - 1].age = s.age; } string_[i] = string_[--strings_];
  }
  for (int i = 0; i < clouds_;) { Cloud& c = cloud_[i]; c.age += dt; const float brake = expf(-5.5f * dt); c.va = c.va * brake; c.vb = c.vb * brake; c.grow *= brake; c.va.y -= GRAVITY * 0.5f * dt; c.vb.y -= GRAVITY * 0.5f * dt; c.a += c.va * dt; c.b += c.vb * dt; c.wide += c.grow * dt; if (c.age > c.life) cloud_[i] = cloud_[--clouds_]; else i++; }
  for (int i = 0; i < beads_;) { Bead& b = bead_[i]; bool gone = false; const int n = length(b.v) * dt > 0.04f ? 2 : 1; for (int k = 0; k < n && !gone; k++) { const float s = dt / float(n); b.age += s; b.v = flying(b.v, b.r, s); b.p += b.v * s; if (b.p.y < 0.002f) { ground(b); gone = true; } else gone = b.age > 2 || (b.blood < 0.5f && b.age > 0.5f) || lands(b); } if (gone) bead_[i] = bead_[--beads_]; else i++; }
}

void Blood::submit(gfx::Frame& f) const {
  // From where a fight is watched a real drop is thinner than a point of the picture. An eye sees the glint of it all the same, and a lens draws it wider than it is: so does this, by up to a point, the big ones more than the spray.
  const float point = 2 * tanf(f.cam.fov * 0.5f) / 860; auto wider = [&](float r, vec3 p) { return point * length(p - f.cam.eye) * lerpf(0.22f, 0.88f, sat(r / 0.0021f)); };
  // What flies off him right before his own face looks like marks on it, so most of that is left out.
  auto over = [&](vec3 p, int from) { const vec3 to = man_[from].head - f.cam.eye, d = p - f.cam.eye; const float t = dot(d, to) / maxf(length2(to), 0.01f); return t < 1.02f && t > 0.05f && length2(d - to * t) < 0.0115f * t * t; };
  for (int i = 0; i < clouds_; i++) { const Cloud& c = cloud_[i]; gfx::Drop d; if (c.blood > 0.5f && over((c.a + c.b) * 0.5f, c.from)) continue; d.a = c.a; d.b = c.b; d.ra = c.wide * 0.35f; d.rb = c.wide; d.blood = c.blood; d.alpha = minf((1 - c.age / c.life) * 2.2f, 1); d.seed = c.seed; d.specks = float(c.rows); f.drops.push_back(d); }
  for (int i = 0; i < strings_; i++) {
    const String& s = string_[i]; float r[9]; s.radii(r);
    auto at = [&](int k, float u) { const vec3 a = s.p[k ? k - 1 : 0], b = s.p[k], c = s.p[k + 1], d = s.p[k + 2 < s.n ? k + 2 : k + 1]; return (b * 2.0f + (c - a) * u + (a * 2.0f - b * 5.0f + c * 4.0f - d) * (u * u) + (b * 3.0f - a - c * 3.0f + d) * (u * u * u)) * 0.5f; };
    for (int k = 0; k + 1 < s.n; k++) for (int h = 0; h < 2; h++) { gfx::Drop d; d.a = at(k, 0.5f * float(h)); d.b = at(k, 0.5f * float(h + 1)); d.ra = lerpf(r[k], r[k + 1], 0.5f * float(h)); d.rb = lerpf(r[k], r[k + 1], 0.5f * float(h + 1)); d.blood = s.blood; if (maxf(d.ra, d.rb) > 0.00012f) { const float more = 0.6f * wider(maxf(d.ra, d.rb), d.a); d.ra += more * sat(d.ra * 2000); d.rb += more * sat(d.rb * 2000); } if (maxf(d.ra, d.rb) > 0.00012f && ((s.hangs && k < 2) || !over(d.a, s.from))) f.drops.push_back(d); }
  }
  // Fast ones are streaks and only a veil, slow ones are round. What leaves him in lumps breaks up in the air within a tenth of a second.
  for (int i = 0; i < beads_; i++) {
    const Bead& b = bead_[i]; if (b.blood > 0.5f && fmodf(b.r * 4e6f, 1.0f) < 0.8f && over(b.p, b.from)) continue; const float v = length(b.v), r = lerpf(b.r, minf(b.r, 0.0021f), smoothstepf(0.04f, 0.14f, b.age)), l = minf(shutter_ * smoothstepf(1.5f, 6.5f, v), (r * 11 + 0.004f) / maxf(v, 0.1f)); const float h = fmodf(b.r * 7e5f, 1.0f), wobble = smoothstepf(0.0008f, 0.0020f, r) * (0.60f + 0.40f * sinf(b.age * 90 + h * 40)); const vec3 pear = normalize(vec3{h - 0.5f, 0.6f, fmodf(h * 7, 1.0f) - 0.5f} + b.v * 0.15f) * (r * 1.5f * wobble);      // a big one is never a ball: it swings between long and flat
    gfx::Drop d; d.a = b.p - b.v * l - pear; d.b = b.p; d.ra = r * lerpf(1, 0.6f, smoothstepf(0, 0.003f, l)) * (1 - 0.45f * wobble); d.rb = r * (1 - 0.12f * wobble); const float more = wider(r, b.p) * (b.blood > 0.5f ? 1.0f : 0.7f), streak = smoothstepf(1.5f, 6, v * l / (r + more)); d.ra = lerpf(d.ra + more, 0.20f * (r + more), streak); d.rb += more; d.seed = streak; d.blood = b.blood; d.alpha = powf(2 * (r + more) / (v * l + 2 * (r + more)), b.blood > 0.5f ? 0.22f : 0.33f); if (b.blood < 0.5f) d.alpha *= sat((0.5f - b.age) * 6); f.drops.push_back(d);
  }
}
}
