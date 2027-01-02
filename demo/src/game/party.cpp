#include "game/party.h"
#include <algorithm>
#include <cstring>
#include "audio/audio.h"
#include "platform/platform.h"
#include "game/cash.h"
#include "game/library.h"

namespace game {
static const char *const kWho[] = {"everett", "nathan", "jonathan", "billy", "raul"}, *const kPiece[] = {"bottle", "cap", "hat", "shaker_l", "shaker_r", "fire"}, *const kWith[] = {"ruby", "della"};
static constexpr int kNeeds[] = {0, 1 << 0 | 1 << 1, 1 << 2 | 1 << 3 | 1 << 4, 1 << 5, 0};
static constexpr float COMES = 0.85f, GOES = 0.40f;            // seconds the bottle is in the air, from the people to him and from him to the camera
static constexpr vec3 CROWN{0, 0.178f, 0.020f};                // the top of his head from the joint of the head, on the resting body
static constexpr vec3 GOLD{1.0f, 0.66f, 0.07f}, FLAME{1.0f, 0.46f, 0.13f};
static int kindOf(const std::string& id) { int k = 0; while (k < 5 && id != kWho[k]) k++; return k; }

// Where a clip has somebody at this moment: x and z on the ground, and y the way he faces.
static vec3 track(const Clip& c, float t) {
  if (c.frames.empty()) return {}; const float d = c.duration(); if (c.loop() && d > 0) t -= floorf(t / d) * d; const float f = clampf(t * c.fps, 0, float(c.frames.size() - 1)); const size_t i = size_t(f), j = minf(float(i + 1), float(c.frames.size() - 1)); const float k = f - float(i), *a = c.frames[i].root, *b = c.frames[size_t(j)].root;
  return {lerpf(a[0], b[0], k), a[2] + wrapPi(b[2] - a[2]) * k, lerpf(a[1], b[1], k)};
}
static vec3 after(vec3 base, vec3 v) { const vec3 p = vec3{base.x, 0, base.z} + rotate(yawQuat(base.y), {v.x, 0, v.z}); return {p.x, base.y + v.y, p.z}; }
struct Way { float from, cycle; vec3 stride; };                 // a full stride out of the middle of the women's walk: when it begins, how long it takes, how far it carries them
static const Way kWay[2] = {{2.433f, 1.383f, {-1.097f, 0, 0.631f}}, {2.650f, 1.217f, {1.328f, 0, 0.598f}}};
static vec3 joins(const Clip& first, const Clip& then) { const vec3 e = track(first, first.duration()), l = track(then, 0); const float y = e.y - l.y; const vec3 p = vec3{e.x, 0, e.z} - rotate(yawQuat(y), {l.x, 0, l.z}); return {p.x, y, p.z}; }      // what the second clip has to be moved by to go on where the first one ends

// ---------------------------------------------------------------- getting it ready
static std::string piecePath(int i) { return std::string(plat::assetRoot()) + "props/party/" + kPiece[i] + ".dfm"; }
bool Party::have(int i) { if (piece_[i] >= 0) return true; if (tried_[i]) return false; tried_[i] = true; piece_[i] = gfx::addModel(piecePath(i).c_str()); return piece_[i] >= 0; }
void Party::expect(const std::string& one, const std::string& two) {
  const int a = kindOf(one), b = kindOf(two); int need = 0; for (int k : {a, b}) if (k < KINDS) need |= kNeeds[k];
  for (int i = 0; i < PIECES; i++) { if (need >> i & 1) { if (piece_[i] < 0 && !tried_[i]) { if (gfx::openAhead(piecePath(i).c_str()) == 2) have(i); return; } } else if (!who_) { if (piece_[i] >= 0) gfx::dropModel(piece_[i]); piece_[i] = -1; tried_[i] = false; } }
  for (const char* w : kWith) { if (a == EVERETT || b == EVERETT) { if (!fetch(w)) return; person(w); } else if (!who_) { for (Actor& x : with_) x = Actor(); release(w); } }
}
bool Party::begin(const Stage& s) {
  end(); const int k = kindOf(s.id); if (k == KINDS || !s.who || !s.who->ok()) return false;
  const Clip *p = findClip((s.id + "/party").c_str()), *l = findClip((s.id + "/party_loop").c_str()); if (!p || !l || p->duration() < 1 || l->duration() < 0.5f) return false;
  for (int i = 0; i < PIECES; i++) if (kNeeds[k] >> i & 1 && !have(i)) { logf("no party: props/party/%s is missing", kPiece[i]); return false; }
  if (k == EVERETT) for (int i = 0; i < 2; i++) { const std::string n = std::string("vs/") + kWith[i]; withParty_[i] = findClip(n.c_str()); withLoop_[i] = findClip((n + "_loop").c_str()); if (!withParty_[i] || !withLoop_[i] || !with_[i].create(kWith[i])) { logf("no party: %s is missing", kWith[i]); release(kWith[i]); return false; } }
  s_ = s; kind_ = Kind(k); who_ = s.who; party_ = p; loop_ = l; yaw_ = -90 * DEG; origin_ = hearth_ = {}; t_ = menuT_ = 0; looping_ = menu_ = own_ = false; for (vec3& b : base_) b = {}; cuts_.clear(); next_ = 0; heat_ = 0.7f;
  aura_ = 0; beer_ = AWAY; fill_ = fillTo_ = 1; foam_ = drip_ = clap_ = gone_ = 0; glass_ = -1; cap_ = Loose(); dark_ = burn_ = flare_ = spark_ = 0; gulps_ = 0; for (auto& e : p->events) gulps_ += !strcmp(e.name, "gulp"); gulps_ = gulps_ > 0 ? gulps_ : 1;
  if (kind_ == BILLY) {                                         // the fire burns in the middle of the ring, and that is the middle of the round he makes
    vec3 mid; int n = 0; for (const ClipFrame& f : l->frames) { mid += vec3{f.root[0], 0, f.root[1]}; n++; } mid = mid * (1.0f / float(n)); const vec3 b = joins(*p, *l); mid = vec3{b.x, 0, b.z} + rotate(yawQuat(b.y), mid); origin_ = -rotate(yawQuat(yaw_), mid);
  }
  Actor& a = *who_; a.vel = {}; a.plant = 0; a.hold = false; a.sink = 0; a.bend = {}; a.look = 0; a.watching = nullptr; a.fitted = nullptr; a.low = a.paced = false; a.fade = 1; a.face = FACE_JOY; a.faceK = 0.7f; for (float& f : a.fistK) f = 0; a.again(p, 0.02f); carry(a, 0, p, 0); a.snap();
  if (kind_ == EVERETT) for (int i = 0; i < 2; i++) { Actor& w = with_[i]; w.face = FACE_JOY; w.faceK = 0.8f; w.fade = 1; w.dust = 0; w.look = 0; w.again(withParty_[i], 0.02f); comeOn(i, 0); w.snap(); }
  cuts(); update(0); return true;
}
void Party::end() {
  for (int* h : {&hTune_, &hBed_}) hush(*h, 0.35f); if (!who_) return;
  who_->aura = 0; who_->jaw = 0; who_->faceK = 1; for (float& l : who_->lids) l = 0; who_ = nullptr; cuts_.clear(); beer_ = AWAY; glass_ = -1; aura_ = dark_ = 0; menu_ = own_ = false;
}
bool Party::skip() { if (!who_ || menu_) return false; settle(true); return true; }

// ---------------------------------------------------------------- where everybody is
vec3 Party::at(vec3 v) const { return origin_ + rotate(yawQuat(yaw_), v); }
vec3 Party::inside(vec3 e) const { const float far = (s_.rig->ring > 0 ? s_.rig->ring : 4.95f) - 0.15f, l = length(flat(e)); if (l > far) { e.x *= far / l; e.z *= far / l; } e.y = maxf(e.y, 0.22f); return e; }
void Party::carry(Actor& a, int i, const Clip* c, float t) const { const vec3 v = after(base_[i], track(*c, t)), p = at({v.x, 0, v.z}); a.pos = p; a.yaw = yaw_ + v.y; }
void Party::comeOn(int i, float dt) {                          // until their stride begins they walk that same stride again and again, further out: so they come through the people, and nobody stands waiting in the ring
  Actor& w = with_[i]; const Way& k = kWay[i]; const float t = who_->time; const int n = !looping_ && t < k.from ? int(ceilf((k.from - t) / k.cycle)) : 0; if (!looping_) w.time = t + float(n) * k.cycle - dt;
  carry(w, i + 1, looping_ ? withLoop_[i] : withParty_[i], w.time + dt); w.pos += at(k.stride * float(-n)) - at({});
}
void Party::before(float dt) {
  if (!who_) return; Actor& a = *who_;
  if (!looping_ && a.finished()) settle(false);
  const float high = kind_ == EVERETT && !looping_ ? maxf(a.bone(B_PELVIS).y - a.pos.y - 1.05f, 0) : 0;
  carry(a, 0, looping_ ? loop_ : party_, a.time + dt * a.speed); a.pos.y -= 0.17f * high;      // he rises a sixth less than in the clip: his head stays under the paper flags and the lamps that hang over the ring
  if (kind_ == EVERETT && !looping_) {                          // in the air he turns once round himself. We want his face all the way: what the clip turns is taken back while his soles are off the ground
    const vec3 to = cross(a.bone(B_L_ARM) - a.bone(B_R_ARM), vec3{0, 1, 0}); const float lift = mark("lift", 1.2f), land = mark("land", 6.4f), on = smoothstepf(lift + 0.1f, lift + 0.6f, a.time) * (1 - smoothstepf(land - 1.1f, land - 0.3f, a.time)), turned = atan2f(to.x, to.z) - a.yaw - back_; back_ = -on * atan2f(sinf(turned), cosf(turned)); a.yaw += back_;
  } else back_ = 0;
}
void Party::settle(bool jump) {                                // from here on he goes round in his loop, and the menu may come
  looping_ = menu_ = true; menuT_ = 0; base_[0] = joins(*party_, *loop_); who_->again(loop_, jump ? 0.02f : 0.25f); carry(*who_, 0, loop_, 0); if (jump) who_->snap();
  if (kind_ == EVERETT) { for (int i = 0; i < 2; i++) { base_[i + 1] = joins(*withParty_[i], *withLoop_[i]); with_[i].again(withLoop_[i], jump ? 0.02f : 0.25f); carry(with_[i], i + 1, withLoop_[i], 0); if (jump) with_[i].snap(); } }
  if (jump) { beer_ = AWAY; glass_ = -1; cap_.on = false; drip_ = foam_ = 0; if (kind_ != EVERETT) who_->face = FACE_JOY; for (float& l : who_->lids) l = 0; if (!own_ && kind_ == JONATHAN) { music(hTune_, "party_tune_j", 1); own_ = true; } if (!own_ && kind_ == RAUL) { music(hTune_, "party_tune_r", 1); own_ = true; } hush(hBed_, 0.4f); if (kind_ == BILLY) music(hBed_, "party_fire", 1); aura_ = 0; }
  s_.rig->shot(rest(!jump), 0.5f);
}

// ---------------------------------------------------------------- hands
// A thing in a closed fist: its +Y runs across the palm from the little finger to the thumb. The middle of what the fingers close round is found from the fingers themselves, so it fits however far they are closed.
xform Party::inFist(const Actor& a, int hand) const {
  const int f0 = hand ? B_R_FINGER0 : B_L_FINGER0; auto j = [&](int f, int k) { return a.bones[size_t(f0 + f * 3 + k)].p; }; const xform palm = place(a, LEFT_PALM + hand); const float s = hand ? 1.0f : -1.0f;
  vec3 mid; int n = 0; for (int f = 1; f <= 3; f++) {             // the circle through the three joints of a finger
    const vec3 p = j(f, 0), q = j(f, 1), r = j(f, 2) + (j(f, 2) - j(f, 1)) * 0.55f, u = q - p, v = r - p, w = cross(u, v); const float ww = dot(w, w); if (ww < 1e-10f) continue; const vec3 c = cross(w, u) * dot(v, v) + cross(v, w) * dot(u, u); const vec3 m = p + c * (0.5f / ww); if (length(m - p) < 0.060f * a.scale) { mid += m; n++; }
  }
  const quat q = palm.q * axisAngle({0, 0, 1}, -s * 90 * DEG); const vec3 fixed = palm * vec3{0, 0.018f * a.scale, 0.030f * a.scale}; return {q, n ? mid * (1.0f / float(n)) : fixed};
}
vec3 Party::lips() const { return who_->headCenter() + who_->faceDir() * 0.092f + vec3{0, -0.072f, 0}; }
xform Party::bottle() const {
  const xform in = inFist(*who_, 1); if (beer_ == COMING) { const float s = sat(1 - (mark("catch", 1.0f) - who_->time) / COMES), T = COMES; return {in.q * axisAngle({0.95f, 0.1f, 0.3f}, (1 - s) * 13.0f), lerp(from_.p, in.p, s) + vec3{0, 0.5f * 9.81f * s * (1 - s) * T * T, 0}}; }
  if (beer_ == THROWN) { const float s = sat(gone_ / GOES); const gfx::Camera& c = s_.rig->cam; const vec3 f = normalize(c.at - c.eye), r = normalize(cross(f, {0, 1, 0})), u = cross(r, f), lens = c.eye + f * 0.16f + r * ((hit_.x - 0.5f) * 0.14f) + u * ((0.5f - hit_.y) * 0.08f); return {axisAngle(r, -s * 11.0f) * from_.q, lerp(from_.p, lens, s) + vec3{0, 0.5f * 9.81f * s * (1 - s) * GOES * GOES, 0}}; }
  return in;
}
// The height of the beer in the world, for this much of it and the way the bottle is held: it stays level whatever he does.
float Party::beer(const xform& b) const {
  static constexpr float R[] = {0.026f, 0.027f, 0.027f, 0.027f, 0.027f, 0.026f, 0.019f, 0.0125f, 0.0115f}; struct P { float y, w; } p[9 * 7]; int n = 0; float all = 0;
  for (int i = 0; i < 9; i++) { const float y = -0.066f + 0.0235f * float(i), a = R[i] * R[i]; for (int k = 0; k < 7; k++) { const float t = float(k) * TAU / 6; const vec3 o = k == 6 ? vec3{0, y, 0} : vec3{cosf(t) * R[i] * 0.8f, y, sinf(t) * R[i] * 0.8f}; p[n++] = {(b * o).y, a}; all += a; } }
  std::sort(p, p + n, [](const P& x, const P& y) { return x.y < y.y; }); float left = fill_ * all; for (int i = 0; i < n; i++) { left -= p[i].w; if (left <= 0) return p[i].y; } return p[n - 1].y + 0.01f;
}
xform Party::hat() const {
  const Actor& a = *who_; const float t = mark("hat", 1.0f), k = looping_ ? 1 : smoothstepf(t - 0.22f, t + 0.02f, a.time); const quat h = a.headTurn(); const xform on{h * axisAngle({1, 0, 0}, -10 * DEG), a.bones[B_HEAD].p + rotate(h, CROWN * a.scale)}; if (k >= 1) return on;
  const float turn = smoothstepf(t * 0.35f, t * 0.95f, a.time); const vec3 l = a.bone(B_L_HAND), r = a.bone(B_R_HAND), x = normalize(l - r), up = normalize(lerp(a.faceDir(), vec3{0, 1, 0}, turn) + vec3{0, 0.02f, 0}), z = normalize(cross(x, up)), y = cross(z, x); const quat q = lookRot(z, y); const xform in{q, (l + r) * 0.5f + y * 0.10f};      // he holds it by the brim: first its top looks at us, then it turns up
  return {slerp(in.q, on.q, k), lerp(in.p, on.p, k)};
}
vec3 Party::under(const Actor& a) const { const vec3 p = a.bone(B_PELVIS); return {p.x, 0, p.z}; }
void Party::heel(const char* sound, float gain) { if (!got("step")) return; const int f = who_->footPos(0).y < who_->footPos(1).y ? 0 : 1; aud::play(sound, who_->footPos(f), gain * r_.range(0.85f, 1.1f), r_.range(0.95f, 1.06f)); }
void Party::music(int& h, const char* name, float gain) { hush(h, 0.1f); h = aud::loop(name, {}, gain, false); }
void Party::hush(int& h, float fade) { if (h) aud::stop(h, fade); h = 0; }

// ---------------------------------------------------------------- every frame
void Party::update(float dt) {
  if (!who_) return; Actor& a = *who_; t_ += dt; if (menu_) menuT_ += dt;
  if (kind_ == EVERETT) for (int i = 0; i < 2; i++) { comeOn(i, dt); with_[i].update(dt); }
  if (!looping_) while (next_ < cuts_.size() && a.time >= cuts_[next_].t) { s_.rig->shot(cuts_[next_].shot, cuts_[next_].hand); next_++; }
  switch (kind_) { case EVERETT: everett(dt); break; case NATHAN: nathan(dt); break; case JONATHAN: jonathan(dt); break; case BILLY: billy(dt); break; default: raul(dt); break; }
  if (cap_.on) { cap_.v.y -= 9.81f * dt; cap_.p += cap_.v * dt; cap_.q = axisAngle(cap_.axis, cap_.spin * dt) * cap_.q; if (cap_.p.y < 0.006f) { if (cap_.v.y < -0.5f) aud::play("party_clink", cap_.p, 0.5f, r_.range(0.95f, 1.1f)); cap_.p.y = 0.006f; cap_.v = {cap_.v.x * 0.45f, cap_.v.y * -0.32f, cap_.v.z * 0.45f}; cap_.spin *= 0.4f; if (fabsf(cap_.v.y) < 0.3f) cap_.on = false; } }
  if (glass_ >= 0) { glass_ += dt; if (glass_ > 3.6f) glass_ = -1; }
  if (looping_) heat_ += (0.45f - heat_) * damp(0.5f, dt);
}

void Party::everett(float dt) {
  Actor& a = *who_; const vec3 ground = under(a); const float t = a.time, glow = mark("glow", 0.6f), lift = mark("lift", 1.2f), top = mark("top", 3.6f), sink = mark("sink", 4.4f), land = mark("land", 6.4f), finger = mark("finger", 7.9f); own_ = !menu_ || menuT_ < 2;
  float to = 0; if (!looping_) to = t < glow ? 0 : t < lift ? 0.35f * smoothstepf(glow, lift, t) : t < top ? lerpf(0.35f, 1, smoothstepf(lift, top, t)) : t < sink ? 1 : t < land ? lerpf(1, 0.30f, smoothstepf(sink, land, t)) : 0.30f * (1 - smoothstepf(land, land + 0.5f, t)); aura_ = to * (1 + 0.11f * sinf(t_ * 2.9f)); a.aura = aura_;      // it breathes
 
  if (looping_) { a.face = FACE_GRIN; a.faceK = 0.8f; for (float& l : a.lids) l = 0; return; }
  const float shut = smoothstepf(lift + 0.5f, lift + 1.1f, t) * (1 - smoothstepf(sink - 0.3f, sink + 0.2f, t)); a.lids[0] = a.lids[1] = shut * 0.95f; a.face = t < land + 0.7f ? FACE_CALM : FACE_GRIN; a.faceK = 0.9f;
  if (t > finger + 1.1f && t < finger + 1.5f) a.lids[1] = smoothstepf(finger + 1.1f, finger + 1.2f, t) * (1 - smoothstepf(finger + 1.38f, finger + 1.5f, t));      // and a wink for the camera
  Actor& d = with_[1]; d.lids[0] = smoothstepf(finger + 0.42f, finger + 0.52f, t) * (1 - smoothstepf(finger + 0.72f, finger + 0.84f, t)); for (Actor& w : with_) { w.face = t > finger + 0.2f ? FACE_LAUGH : FACE_JOY; w.faceK = 0.7f; }
  if (got("glow")) { aud::play2d("party_swell", 1); s_.crowd->cheer(0, 0.1f); } if (got("lift")) { aud::play("crowd_gasp", s_.crowd->voiceAt(1), 1.2f); aud::play("crowd_gasp", s_.crowd->voiceAt(-1), 1.1f, 0.95f); }
  if (got("land")) { aud::play("step_heavy", ground, 0.9f); s_.crowd->cheer(0, 6); aud::play("crowd_roar", s_.crowd->voiceAt(0), 1.2f); s_.rig->shake(0.10f); for (int i = 0; i < 10; i++) { const float g = TAU * float(i) / 10; s_.fx->dust(ground + vec3{cosf(g), 0, sinf(g)} * 0.3f, vec3{cosf(g), 0.1f, sinf(g)} * 0.9f, 0.5f, 1); } }
  if (got("finger")) { aud::play("crowd_laugh", s_.crowd->voiceAt(1), 1.2f); aud::play("crowd_roar", s_.crowd->voiceAt(-1), 1.2f); }
  heat_ += ((t < land ? 0.25f : 0.95f) - heat_) * damp(t < land ? 1.5f : 6, dt);
  spark_ += dt * 34 * aura_; for (; spark_ > 1; spark_ -= 1) { const float g = r_.range(0, TAU), r = r_.range(0.25f, 0.75f); s_.fx->glints(ground + vec3{cosf(g) * r, a.bone(B_PELVIS).y + r_.range(-1.05f, 0.7f), sinf(g) * r}, {0, 1, 0}, 0.02f, 1, GOLD * (1.5f + aura_), -0.06f); }      // slow sparks go up with him
  if (t > glow + 0.3f && t < top && r_.f() < dt * 14) { const float g = r_.range(0, TAU); s_.fx->dust(ground + vec3{cosf(g), 0, sinf(g)} * r_.range(0.3f, 0.8f), {0, 0.5f, 0}, 0.35f, 1); }
}

void Party::nathan(float dt) {
  Actor& a = *who_; const float t = a.time, in = mark("catch", 1.0f), drink = mark("drink", 2.6f), empty = mark("empty", 6.2f), thrown = mark("throw", 8.0f);
  if (!looping_) {
    if (beer_ == AWAY && t > in - COMES && t < in) { beer_ = COMING; from_.p = at({-4.3f, 1.45f, 0.9f}); aud::play("whistle", from_.p, 0.8f); }
    if (beer_ == COMING && t >= in) { beer_ = HELD; aud::play("party_catch", a.bone(B_R_HAND), 1); s_.crowd->cheer(0, 1.2f); }
    a.face = t < drink - 0.25f ? FACE_JOY : t < empty + 0.9f ? FACE_REST : t < thrown - 0.45f ? FACE_GRIN : t < thrown + 0.15f ? FACE_EFFORT : t < thrown + 0.5f ? FACE_JOY : FACE_LAUGH; a.faceK = t < empty ? 0.75f : 0.85f; const float shut = smoothstepf(drink + 0.5f, drink + 1.0f, t) * (1 - smoothstepf(empty - 0.35f, empty - 0.1f, t)); a.lids[0] = a.lids[1] = shut * 0.85f; a.jaw = 0.10f * shut;
    const xform b = bottle(); const vec3 neck = b * vec3{0, 0.158f, 0};
    if (got("open")) { aud::play("party_psst", neck, 1.1f); cap_.on = true; cap_.p = neck; cap_.q = b.q; cap_.v = rotate(b.q, {0.5f, 2.6f, 0}) + at({0, 0, 0.5f}) - origin_; cap_.axis = normalize(vec3{0.3f, 0.2f, 1}); cap_.spin = 32; foam_ = 1; s_.fx->mist(neck, rotate(b.q, {0, 0.7f, 0}), 0.15f); s_.fx->drops(neck, rotate(b.q, {0, 0.6f, 0}), 0.05f, 7, false); }
    if (got("gulp")) { fillTo_ = maxf(fillTo_ - 0.94f / float(gulps_), 0.04f); aud::play("party_gulp", a.mouth(), 1.1f, r_.range(0.93f, 1.07f)); }
    if (got("empty")) { fillTo_ = 0; drip_ = 1.1f; aud::play("party_ahh", a.mouth(), 1); s_.crowd->cheer(0, 2); aud::play("crowd_cheer", s_.crowd->voiceAt(1), 1.1f); }
    if (t > drink && t < empty) { clap_ -= dt; if (clap_ <= 0) { const float k = sat((t - drink) / (empty - drink)); clap_ = lerpf(0.62f, 0.20f, k); aud::play2d("party_claps", lerpf(0.5f, 0.9f, k), lerpf(0.97f, 1.05f, k)); } heat_ += (lerpf(0.45f, 0.95f, sat((t - drink) / (empty - drink))) - heat_) * damp(3, dt); } else heat_ += (0.85f - heat_) * damp(2, dt);
    if (got("throw")) { from_ = b; beer_ = THROWN; gone_ = 0; aud::play("party_whoosh", a.headCenter(), 1); }
  }
  if (foam_ > 0) { foam_ = maxf(foam_ - dt * 0.9f, 0); }
  fill_ += clampf(fillTo_ - fill_, -dt * 0.55f, 0); if (drip_ > 0) { drip_ -= dt; if (beer_ == HELD && r_.f() < dt * 7 * sat(drip_)) s_.fx->drops(bottle() * vec3{0, 0.157f, 0}, {0, -0.2f, 0}, 0, 1, false); }
  if (beer_ == THROWN) { gone_ += dt; if (gone_ >= GOES) { beer_ = AWAY; glass_ = 0; aud::play2d("party_crack", 1.1f); aud::play2d("versus_win", 0.8f); s_.rig->shake(0.55f); s_.rig->kick(normalize(s_.rig->cam.eye - s_.rig->cam.at) * 0.06f + vec3{0, 0.03f, 0}); s_.rig->punch(0.9f); aud::play("crowd_laugh", s_.crowd->voiceAt(1), 1.2f); s_.crowd->cheer(0, 5); } }
}

void Party::jonathan(float dt) {
  Actor& a = *who_; const float t = a.time, hat = mark("hat", 1.0f), out = mark("shakers", 2.0f);
  if (!looping_) {
    const float down = 1 - smoothstepf(hat + 0.1f, hat + 0.4f, t); a.lids[0] = a.lids[1] = 0.45f * down; a.face = t < hat + 0.35f ? FACE_CALM : t < out + 1 ? FACE_GRIN : t < mark("end", 9.9f) - 0.2f ? FACE_JOY : FACE_LAUGH; a.faceK = t < hat + 0.35f ? 0.7f : t < out + 1 ? 0.55f : 0.8f; if (got("hat")) { aud::play("party_hat", a.headCenter(), 0.9f); s_.crowd->cheer(0, 1.5f); } if (got("shakers")) { aud::play("party_shake_l", a.bone(B_L_HAND), 0.6f); aud::play("party_shake_r", a.bone(B_R_HAND), 0.6f); aud::play("whistle", s_.crowd->voiceAt(1), 0.9f); }
    if (!own_ && t > 0.02f) { own_ = true; aud::play2d("party_intro_j", 1); } if (!hTune_ && t >= 3.0f) music(hTune_, "party_tune_j", 1);      // the tune has its first beat where he has his
    if (got("end")) { aud::play("party_roll", a.chest(), 1); s_.crowd->cheer(0, 5); aud::play("crowd_roar", s_.crowd->voiceAt(0), 1); heat_ = 0.95f; }
    heat_ += ((t > 3 ? 0.8f : 0.55f) - heat_) * damp(1.5f, dt);
  } else { a.face = FACE_JOY; a.faceK = 0.8f; }
  if (got("shake_l")) aud::play("party_shake_l", a.bone(B_L_HAND), r_.range(0.8f, 1.05f), r_.range(0.97f, 1.03f)); if (got("shake_r")) aud::play("party_shake_r", a.bone(B_R_HAND), r_.range(0.8f, 1.05f), r_.range(0.97f, 1.03f)); heel("party_heel", 0.8f);
}

void Party::billy(float dt) {
  Actor& a = *who_; own_ = true; if (!hBed_) music(hBed_, "party_fire", 1);
  dark_ += (1 - dark_) * damp(3.0f, dt); burn_ += (1 - burn_) * damp(2.2f, dt); flare_ = maxf(flare_ - dt * 1.6f, 0); a.face = FACE_CALM; a.faceK = 0.8f; const float up = looping_ ? -9 : a.time - mark("up", 8.7f); a.lids[0] = a.lids[1] = 0.9f * smoothstepf(-0.2f, 0.25f, up) * (1 - smoothstepf(1.0f, 1.5f, up)); heat_ += (0.28f - heat_) * damp(1.2f, dt);
  if (got("beat")) { aud::play("party_drum", at({0, 0.6f, -5.2f}), 1.25f, r_.range(0.985f, 1.015f)); flare_ = minf(flare_ + 0.16f, 1); } heel("step", 0.9f); if (got("toe")) { const int f = a.footPos(0).y < a.footPos(1).y ? 0 : 1; aud::play("step", a.footPos(f), 0.35f, 1.3f); }
  if (got("up")) { flare_ = 1; s_.crowd->cheer(0, 4); aud::play("crowd_roar", s_.crowd->voiceAt(0), 0.9f); heat_ = 0.9f; for (int i = 0; i < 26; i++) s_.fx->glints(origin_ + hearth_ + vec3{r_.range(-0.2f, 0.2f), 0.35f, r_.range(-0.2f, 0.2f)}, {0, 1, 0}, r_.range(0.1f, 0.5f), 1, FLAME * 2.2f, -0.10f); }
  const vec3 h = at(hearth_); spark_ += dt * (9 + 26 * flare_) * burn_; for (; spark_ > 1; spark_ -= 1) s_.fx->glints(h + vec3{r_.range(-0.16f, 0.16f), r_.range(0.25f, 0.7f), r_.range(-0.16f, 0.16f)}, {0, 1, 0}, r_.range(0, 0.25f), 1, FLAME * 2.0f, -0.09f);
}

void Party::raul(float dt) {
  Actor& a = *who_; const vec3 ground = under(a); const float t = a.time, jump = mark("jump", 6.5f), land = mark("land", 7.4f);
  if (!looping_) {
    a.face = t < 1.9f ? (t > 0.3f && t < 0.95f ? FACE_ROAR : FACE_JOY) : t < 5.5f ? FACE_LAUGH : t < jump - 0.9f ? FACE_WONDER : t < land + 0.1f ? FACE_EFFORT : t < land + 0.55f ? FACE_WONDER : FACE_LAUGH; a.faceK = t < 1.9f ? 0.9f : t < 5.5f ? 0.65f : t < jump - 0.9f ? 0.5f : 0.85f; if (!hTune_ && t >= 2.0f) { music(hTune_, "party_tune_r", 1); own_ = true; } if (got("jump")) { aud::play("party_whoosh", ground, 1, 0.8f); aud::play("crowd_gasp", s_.crowd->voiceAt(0), 1.3f); aud::play("step_heavy", ground, 1.1f); }
    if (got("land")) { aud::play("party_thump", ground, 1.2f); s_.rig->shake(0.45f); a.nudge({0, -1.1f, 0}); s_.crowd->cheer(0, 7); aud::play("crowd_roar", s_.crowd->voiceAt(1), 1.3f); aud::play("crowd_roar", s_.crowd->voiceAt(-1), 1.3f, 0.95f); aud::play2d("versus_win", 0.7f); heat_ = 1; for (int i = 0; i < 16; i++) { const float g = TAU * float(i) / 16; s_.fx->dust(ground + vec3{cosf(g), 0, sinf(g)} * 0.35f, vec3{cosf(g), 0.15f, sinf(g)} * 1.6f, 0.9f, 1); } }
    heat_ += ((t > land ? 1 : 0.7f) - heat_) * damp(1.5f, dt);
  } else { a.face = FACE_JOY; a.faceK = 0.9f; }
  if (got("slap")) { aud::play("party_slap", a.bone(B_SPINE), 1.1f, r_.range(0.96f, 1.05f)); a.nudge(a.faceDir() * -0.9f + vec3{0, 0.25f, 0}); } if (got("shake")) { const float s = int(t * 2.2f + 0.3f) % 2 ? 1.0f : -1.0f; a.nudge(rotate(yawQuat(a.yaw), {0.42f * s, 0.18f, 0})); } heel("step_heavy", 0.7f);
}

// ---------------------------------------------------------------- cameras
Shot Party::from(vec3 eye, vec3 to, float fov, vec3 eyeMove, vec3 atMove, float aperture) const { const quat q = yawQuat(yaw_); return fixed(inside(at(eye)), at(to), fov, rotate(q, eyeMove), rotate(q, atMove), aperture); }
void Party::cut(float t, Shot s, float hand) { cuts_.push_back({t, std::move(s), hand}); }
Shot Party::rest(bool ease) const {                            // behind the menu: he stands in the right half, clear of the words
  const gfx::Camera was = s_.rig->cam; const bool near = ease && length(was.eye - at({0, 1.2f, 3.2f})) < 1.7f; const bool three = kind_ == EVERETT, round = kind_ == BILLY; const vec3 eye = inside(at(three ? vec3{-0.30f, 1.38f, 3.5f} : round ? vec3{-0.8f, 0.85f, 4.8f} : vec3{-0.30f, 1.22f, 3.55f})); const vec3 offs = at(three ? vec3{-0.64f, 1.24f, 0} : round ? vec3{-0.92f, 0.85f, 0} : vec3{-0.50f, 1.12f, 0}); const float fov = (three ? 36 : round ? 38 : 33) * DEG;
  const vec3 side = at({1, 0, 0}) - origin_; return [=](gfx::Camera& c, float t) { const float k = near ? smooth01(t / 1.5f) : 1, sway = sinf(t * 0.21f) * 0.16f; c.eye = lerp(was.eye, eye + side * sway, k); c.at = lerp(was.at, offs + side * (sway * 0.4f), k); c.fov = lerpf(was.fov, fov, k); c.focus = length(c.eye - c.at); c.aperture = 0.003f; };
}
void Party::cuts() {
  auto add = [&](float t, Shot s, float hand = 0.6f) { cut(t, std::move(s), hand); };
  if (kind_ == EVERETT) {
    const float sink = mark("sink", 4.4f), land = mark("land", 6.4f), finger = mark("finger", 7.9f);
    add(0, [this](gfx::Camera& c, float t) { if (!who_) return; const float up = maxf(who_->bone(B_SPINE2).y - 1.30f, 0), k = smooth01(t / 4.5f); c.eye = inside(at({lerpf(0.55f, 0.15f, k), 0.36f + 0.42f * up, 4.65f})); c.at = at({0, 1.02f + 0.74f * up, 0}); c.fov = lerpf(39, 47, sat(up / 1.8f)) * DEG; c.focus = 4.6f; c.aperture = 0.002f; }, 0.5f);
    add((sink + land) * 0.5f + 0.15f, [this](gfx::Camera& c, float t) { if (!who_) return; const float up = maxf(who_->bone(B_SPINE2).y - 1.30f, 0); c.eye = inside(at({-0.35f + 0.03f * t, 1.32f, 3.75f - 0.06f * t})); c.at = at({0, 1.14f + 0.62f * up, 0}); c.fov = 35 * DEG; c.focus = 3.7f; c.aperture = 0.003f; }, 0.5f);
    add(finger - 0.42f, from({0.16f, 1.52f, 2.35f}, {0, 1.47f, 0}, 29, {-0.03f, 0, -0.03f}, {}, 0.005f));
  } else if (kind_ == NATHAN) {
    const float open = mark("open", 1.7f), drink = mark("drink", 2.6f), empty = mark("empty", 6.2f), thrown = mark("throw", 8.0f);
    add(0, from({0.35f, 1.20f, 4.2f}, {-0.35f, 1.28f, 0}, 34, {-0.10f, 0, -0.10f})); add(open - 0.38f, from({-0.45f, 1.42f, 1.75f}, {-0.10f, 1.36f, 0.12f}, 29, {0.03f, 0, -0.04f}, {}, 0.006f)); add(drink - 0.10f, from({-1.55f, 1.40f, 1.25f}, {-0.02f, 1.60f, 0.10f}, 27, {0.05f, 0.01f, 0.03f}, {}, 0.006f)); add(lerpf(drink, empty, 0.52f), from({1.35f, 1.05f, 2.35f}, {-0.05f, 1.45f, 0}, 33, {-0.12f, 0.02f, 0}));
    add(empty - 0.30f, from({-0.12f, 1.45f, 2.25f}, {-0.05f, 1.50f, 0}, 32, {0.02f, 0, -0.03f}, {}, 0.005f)); add(thrown - 0.75f, from({-0.25f, 1.24f, 3.35f}, {-0.40f, 1.22f, 0}, 34, {}, {}), 0.5f);
  } else if (kind_ == JONATHAN) {
    const float hat = mark("hat", 1.0f), out = mark("shakers", 2.0f), end = mark("end", 9.9f);
    add(0, from({0.25f, 1.45f, 2.60f}, {0, 1.38f, 0}, 32, {-0.05f, 0, -0.08f}, {}, 0.005f)); add((hat + out) * 0.5f, from({-0.9f, 0.95f, 3.1f}, {0, 1.15f, 0}, 36, {0.10f, 0, 0})); add(2.85f, from({0.3f, 0.62f, 4.25f}, {0, 1.0f, 0}, 37, {-0.16f, 0.02f, -0.05f})); add(5.0f, [this](gfx::Camera& c, float t) { if (!who_) return; const float g = lerpf(-0.95f, -0.35f, smooth01(t / 2.4f)); c.eye = inside(at({sinf(g) * 3.3f, 0.85f, cosf(g) * 3.3f})); c.at = at({0, 1.05f, 0}); c.fov = 38 * DEG; c.focus = 3.3f; c.aperture = 0.003f; });
    add(7.0f, from({0.35f, 1.50f, 2.05f}, {0, 1.48f, 0}, 34, {-0.10f, 0, 0}, {}, 0.005f)); add(end - 1.4f, from({-0.15f, 0.75f, 4.0f}, {0, 1.05f, 0}, 37, {0, 0.04f, -0.18f}));
  } else if (kind_ == BILLY) {
    const float up = mark("up", 9.9f);                          // outside his round, low and slow, with the fire between him and us, and then he comes past
    add(0, [this](gfx::Camera& c, float t) { const float g = -0.55f + 0.085f * t; c.eye = inside(at(vec3{sinf(g) * 4.35f, 0.55f + 0.015f * t, cosf(g) * 4.35f} + hearth_) ); c.at = at(hearth_ + vec3{0, 0.95f, 0}); c.fov = 44 * DEG; c.focus = 4.2f; c.aperture = 0.003f; }, 0.4f);
    add(up - 3.2f, [this](gfx::Camera& c, float t) { if (!who_) return; const vec3 p = who_->chest(); const float g = 0.35f - 0.05f * t; c.eye = inside(at(hearth_ + vec3{sinf(g) * 3.5f, 1.05f, cosf(g) * 3.5f})); c.at = lerp(at(hearth_ + vec3{0, 1.1f, 0}), p, 0.55f); c.fov = 36 * DEG; c.focus = length(p - c.eye); c.aperture = 0.005f; }, 0.5f);
    add(up - 0.25f, [this](gfx::Camera& c, float t) { const float g = -0.12f + 0.05f * t; c.eye = inside(at(hearth_ + vec3{sinf(g) * 4.6f, 0.42f, cosf(g) * 4.6f})); c.at = at(hearth_ + vec3{0, 1.15f, 0}); c.fov = 43 * DEG; c.focus = 4.5f; c.aperture = 0.002f; }, 0.4f);
  } else {
    const float jump = mark("jump", 6.5f), land = mark("land", 7.4f);
    add(0, from({0.35f, 1.15f, 3.1f}, {0, 1.12f, 0}, 34, {-0.08f, 0, -0.06f})); add(2.0f, from({-0.55f, 1.05f, 2.55f}, {0, 1.12f, 0}, 34, {0.10f, 0, 0}, {}, 0.004f)); add(lerpf(2.0f, jump, 0.55f), from({1.9f, 0.80f, 3.0f}, {0, 1.0f, 0}, 36, {-0.14f, 0, 0})); add(jump - 0.85f, from({1.15f, 0.55f, 4.55f}, {0, 1.24f, 0}, 37, {-0.05f, 0, 0}), 0.5f); add(land + 0.75f, from({-0.15f, 1.12f, 3.3f}, {-0.1f, 1.15f, 0}, 34, {0, 0, -0.06f}));
  }
}

// ---------------------------------------------------------------- showing it
void Party::submit(gfx::Frame& f) const {
  if (!who_) return; const Actor& a = *who_; auto prop = [&](int piece, const xform& x) -> gfx::Prop& { gfx::Prop p; p.model = piece_[piece]; p.pos = x.p; p.rot = x.q; p.fade = a.fade; f.props.push_back(p); return f.props.back(); };
  if (kind_ == EVERETT) for (int i = 0; i < 2; i++) with_[i].submit(f, 20 + i);
  if (kind_ == NATHAN && beer_ != AWAY) {
    const xform b = bottle(); gfx::Prop& p = prop(BOTTLE, b); p.liquid = beer(b); if (beer_ != THROWN && !cap_.on && a.time < mark("open", 1.7f)) prop(CAP, b * xform{{}, {0, 0.153f, 0}});
    if (foam_ > 0) for (int i = 0; i < 9; i++) { gfx::Sprite s; const float g = float(i) * 2.4f, k = float(i) / 9; s.pos = b * vec3{cosf(g) * 0.011f, 0.155f + 0.012f * (1 - k) * foam_ - 0.020f * k, sinf(g) * 0.011f}; s.size = 0.010f; s.color = {0.95f, 0.91f, 0.82f}; s.alpha = 0.85f * sat(foam_ * 2); s.kind = 1; f.sprites.push_back(s); }
  }
  if (kind_ == NATHAN && !looping_ && a.time > mark("drink", 2.6f) + 1.0f && a.time < mark("throw", 8.0f) + 0.8f) for (int i = -2; i <= 2; i++) { const vec3 l = lips(), r = rotate(a.bones[B_HEAD].q, {1, 0, 0}); gfx::Sprite s; s.pos = l + r * (0.0095f * float(i)) + vec3{0, 0.013f - 0.0016f * float(i * i), 0}; s.size = 0.0062f; s.color = {0.95f, 0.92f, 0.85f}; s.alpha = 0.55f; s.kind = 1; f.sprites.push_back(s); }      // foam on his lip
  if (cap_.on) prop(CAP, {cap_.q, cap_.p});
  if (kind_ == JONATHAN) { prop(HAT, hat()); if (looping_ || a.time > mark("shakers", 2.0f) - 0.28f) { prop(SHAKER_L, inFist(a, 0)); prop(SHAKER_R, inFist(a, 1)); } }
  if (kind_ == BILLY) { gfx::Prop& p = prop(FIRE, {yawQuat(0.4f), at(hearth_)}); p.glow = 0.5f + 0.9f * burn_ + 0.5f * flare_ + 0.25f * noise1(t_ * 6, 3); flames(f); }
  if (aura_ > 0.01f) { gfx::Sprite s; const vec3 c = a.bone(B_SPINE1); s.pos = c - normalize(f.cam.eye - c) * 0.35f; s.size = 1.9f; s.color = GOLD * 1.5f; s.alpha = aura_; s.kind = 4; f.sprites.push_back(s); }
}
void Party::flames(gfx::Frame& f) const {                      // tongues of fire: each one is born low, climbs, leans and goes out, and the next one takes its place
  const vec3 h = at(hearth_); const float k = burn_ * (1 + 0.22f * flare_); static constexpr struct { float x, z, tall, wide, power; } T[] = {{0, 0, 1.18f, 0.46f, 1}, {0.13f, 0.07f, 0.86f, 0.34f, 0.8f}, {-0.14f, 0.05f, 0.94f, 0.33f, 0.8f}, {0.03f, -0.15f, 0.90f, 0.38f, 0.8f}, {-0.05f, 0.17f, 0.62f, 0.30f, 0.7f}, {0.18f, -0.10f, 0.58f, 0.26f, 0.7f}, {-0.19f, -0.09f, 0.55f, 0.26f, 0.7f}};
  for (size_t i = 0; i < sizeof T / sizeof *T; i++) { const auto& c = T[i]; const int n = int(i); const float tall = c.tall * k * (1 + 0.10f * noise1(t_ * 2.1f, n + 20)); gfx::Sprite s; s.kind = 3; s.size = c.wide * (0.75f + 0.25f * k); s.stretch = vec3{0.09f * noise1(t_ * 1.3f, n + 80), 1, 0.09f * noise1(t_ * 1.2f, n + 120)} * tall; s.pos = h + vec3{c.x, 0.055f, c.z} + s.stretch * 0.5f; s.color = vec3{1, 1, 1} * (1.3f * c.power); s.alpha = minf(burn_ * 1.5f, 1); s.turn = 0.137f * float(i) + 0.05f; f.sprites.push_back(s); }
  gfx::Sprite s; s.pos = h + vec3{0, 0.45f, 0}; s.size = 1.35f * k; s.color = FLAME * 0.30f; s.alpha = 0.85f + 0.15f * noise1(t_ * 9, 7); s.kind = 4; f.sprites.push_back(s);
  for (int i = 0; i < 5; i++) { const float u = t_ * 0.28f + float(i) * 0.2f, w = u - floorf(u); gfx::Sprite m; m.pos = h + vec3{0.10f * noise1(t_ * 0.6f, i + 200) + 0.35f * w, 0.95f + 1.7f * w, 0.10f * noise1(t_ * 0.5f, i + 220) + 0.22f * w}; m.size = 0.16f + 0.42f * w; m.color = vec3{0.34f, 0.30f, 0.27f}; m.alpha = 0.16f * burn_ * smoothstepf(0, 0.2f, w) * (1 - w); m.kind = 0; m.turn = float(i) + t_ * 0.1f; f.sprites.push_back(m); }
}
void Party::light(gfx::Frame& f) const {
  if (!who_) return; auto glow = [&](vec3 p, vec3 c, float radius, int own) { gfx::Glow g; g.pos = p; g.color = c; g.radius = radius; g.own = own; f.glows.insert(f.glows.begin(), g); };
  if (dark_ > 0.01f) {                                          // the place goes down so that the fire does the work. By day it turns to dusk
    const float k = lerpf(1, s_.hour == 2 ? 0.16f : s_.hour == 1 ? 0.24f : 0.34f, dark_); const vec3 dusk = lerp(vec3{1, 1, 1}, s_.hour == 2 ? vec3{0.80f, 0.86f, 1.15f} : s_.hour == 1 ? vec3{0.85f, 0.88f, 1.10f} : vec3{1, 1, 1}, dark_); gfx::Sky& s = f.sky;
    for (auto& l : f.lights) l.power *= k; for (auto& g : f.glows) g.color = g.color * k; for (vec3* c : {&s.top, &s.horizon, &s.ground, &s.over, &s.rim}) *c = *c * dusk * k; s.sunPower *= k * 0.6f; f.flareColor = f.flareColor * k;
  }
  if (kind_ == BILLY && burn_ > 0.02f) { const vec3 h = at(hearth_); const float live = burn_ * (1 + 0.45f * flare_) * (0.86f + 0.16f * noise1(t_ * 8.3f, 1) + 0.10f * noise1(t_ * 19, 2)); glow(h + vec3{0.10f * noise1(t_ * 5, 5), 0.62f + 0.10f * noise1(t_ * 6, 6), 0.10f * noise1(t_ * 5, 8)}, FLAME * (6.5f * live), 10.0f, -1); glow(h + vec3{0, 0.16f, 0}, vec3{1, 0.34f, 0.08f} * (1.6f * live), 1.6f, -1); for (float x : {-3.1f, 3.1f}) glow(at({x, 2.4f, -3.2f}), FLAME * (1.9f * live), 6.0f, -1); glow(who_->chest() + at({0.3f, 0.45f, 1.9f}) - at({}), vec3{1, 0.70f, 0.46f} * (2.4f * dark_), 4.0f, -1); }      // two carry it to the first row; the last one is soft light on his side of the camera, so that he is no black shape when he passes before the flames
  if (aura_ > 0.01f) { const vec3 c = who_->bone(B_SPINE1); const float live = aura_ * (1 + 0.05f * noise1(t_ * 3, 9)); glow(c, GOLD * (7.5f * live * lerpf(0.45f, 1, sat((c.y - 1.45f) / 1.0f))), 12.0f, s_.key); glow({c.x, clampf(c.y - 1.2f, 0.5f, 1.3f), c.z}, GOLD * ((5.0f + 4.5f * sat((c.y - 1.5f) / 1.5f)) * live), 6.5f, s_.key); }
}
void Party::look(gfx::Look& l) const {
  if (!who_) return; if (glass_ >= 0) { l.glass = glass_; l.glassAt = hit_; } if (kind_ == EVERETT) l.exposure *= lerpf(1, 0.80f, looping_ ? 1 : smoothstepf(mark("sink", 4.4f) + 0.3f, mark("sink", 4.4f) + 1.1f, who_->time));      // pale skin and a white shirt in the lamps
  l.bloom += 0.035f * aura_; l.exposure *= lerpf(1, s_.hour == 2 ? 1.35f : 1.12f, dark_); l.vignette += 0.10f * aura_; l.distance = lerpf(1, s_.hour == 2 ? 0.10f : s_.hour == 1 ? 0.18f : 0.34f, dark_);
}
}
