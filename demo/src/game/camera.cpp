#include "game/camera.h"

namespace game {
using namespace fight;
namespace { constexpr float RING = 4.95f; vec3 spot(vec3 mid, float az, float d) { return flat(mid) + yawDir(az) * d; } }

void CameraRig::startFight(const Duel& d, const Bout& f, bool sq) { square_ = sq; side_ = 1; lift_ = 0; float line = yawOf(flat(f.f[1].pos - f.f[0].pos)); az_ = line + (sq ? -90 * DEG : PI + 55 * DEG); azV_ = 0; line_ = line; lineV_ = 0; mid_ = (d.a[0].bone(B_SPINE) + d.a[1].bone(B_SPINE)) * 0.5f; dist_ = 3.4f; high_ = 1.40f; aim_ = sq ? 2.6f : 1.05f; fov_ = 40 * DEG; focus_ = 3.4f; ap_ = 0.005f; cut = true; started_ = true; fight(d, f, 1 / 60.0f); cut = true; }

void CameraRig::fight(const Duel& d, const Bout& f, float dt) {
  if (!started_) { startFight(d, f, square_); return; }
  if (dt > 0.04f) { fight(d, f, dt * 0.5f); fight(d, f, dt * 0.5f); return; }          // a slow machine: take it in smaller bites
  if (square_) { square(d, f, dt); return; }
  const Fighter &b = f.f[BOONE], &t = f.f[TRUCK]; bool tied = together(b.state), ground = tied && b.state != P_CLINCH && b.state != P_CLINCH_IN && b.state != P_CLINCH_OUT && b.state != P_GETUP, choke = b.state == P_STUFF || b.state == P_CHOKE || b.state == P_CHOKE_OUT || b.state == P_CHOKE_FINISH; bool down = b.state == S_KO || t.state == S_KO;
  const float fell = down ? sat((1.50f - d.a[b.state == S_KO ? 0 : 1].headCenter().y) / 0.9f) : 0;                 // it goes down with him, not before him
  vec3 pb = d.a[0].bone(B_SPINE), pt = d.a[1].bone(B_SPINE), mid = (pb + pt) * 0.5f; float line = tied ? f.anchorYaw : yawOf(flat(t.pos - b.pos));
  if (down) mid = lerp(mid, b.state == S_KO ? pb : pt, 0.7f);
  mid_ += (mid - mid_) * damp(tied ? 5.0f : 4.0f, dt);
  // go round with them as they circle, a little behind
  float spin = clampf(wrapPi(line - line_) / maxf(dt, 1e-3f), -2.2f, 2.2f); line_ = line; lineV_ += (spin - lineV_) * damp(4.5f, dt);
  // where to stand: beside Boone's shoulder on the feet, in front of him on the ground, always inside the ring of people
  float ideal = choke ? 78 * DEG : ground ? 122 * DEG : 60 * DEG, wantD = choke ? 3.15f : ground ? 2.75f : lerpf(lerpf(3.35f, 4.1f, sat((length(flat(t.pos - b.pos)) - 1.2f) / 2.2f)), b.state == S_KO ? 3.5f : 2.7f, fell); wantD *= 1 - 0.13f * f.read;
  float best = 1e9f, bestAz = az_, bestSide = side_;
  for (int s = -1; s <= 1; s += 2) for (int k = 0; k < 20; k++) {
    float phi = (30 + k * 6) * DEG, az = line + PI + phi * float(s), out = maxf(length(spot(mid_, az, wantD)) - RING, 0), turn = wrapPi(az - az_); float slack = maxf(fabsf(phi - ideal) - 9 * DEG, 0);
    float cost = out * out * 7 + slack * slack * 9 + turn * turn * 0.9f + (float(s) != side_ ? 0.35f : 0); if (cost < best) { best = cost; bestAz = az; bestSide = float(s); }
  }
  side_ = bestSide; float w = ground && b.state == P_SHOT ? 2.7f : 2.5f, da = wrapPi(bestAz - az_); azV_ += (da * w * w - azV_ * 2 * w) * dt; azV_ = clampf(azV_, -2.6f, 2.6f); az_ += (azV_ + lineV_ * 0.84f) * dt;
  float room = wantD; while (room > 2.2f && length(spot(mid_, az_, room)) > RING) room -= 0.05f; dist_ += (room - dist_) * damp(3.2f, dt); high_ += ((choke ? 1.15f : ground ? 0.98f : lerpf(1.40f, 0.62f, fell)) - high_) * damp(2.6f, dt); aim_ += ((choke ? 0.80f : ground ? 0.42f : lerpf(1.06f, 0.25f, fell)) - aim_) * damp(3.2f, dt); fov_ += (((room < wantD - 0.3f ? 46 : 40) - 3.5f * f.read) * DEG - fov_) * damp(2.2f, dt);
  eye_ = spot(mid_, az_, dist_); eye_.y = high_; at_ = {mid_.x, aim_, mid_.z};
  { // heads stay clear of the clock at the top of the screen
    const vec3 F = normalize(at_ - eye_), U = cross(normalize(cross(F, {0, 1, 0})), F); const float half = tanf(fov_ * 0.5f); float over = 0;
    for (int w = 0; w < 2; w++) { const vec3 h = d.a[w].headCenter() + vec3{0, 0.15f, 0} - eye_; const float z = dot(h, F); if (z > 0.5f) over = maxf(over, dot(h, U) / z - 0.72f * half); }
    lift_ += (minf(over * dist_, 0.60f) - lift_) * damp(8, dt); at_.y += lift_;
  }
  float want = length(d.a[f.read > 0.4f ? 1 : 0].bone(B_HEAD) - eye_); want = lerpf(want, length(d.a[1].bone(B_HEAD) - eye_), 0.5f); focus_ += (want - focus_) * damp(6, dt); ap_ += ((0.0045f + 0.013f * f.read) - ap_) * damp(4, dt);
  cam.eye = eye_; cam.at = at_; cam.fov = fov_; cam.roll = 0; cam.focus = focus_; cam.aperture = ap_; finish(dt, 1);
}

// Two players share this picture: always from the side, the first of them on the left, both of them whole, and nothing that jumps, because their sticks steer by it.
void CameraRig::square(const Duel& d, const Bout& f, float dt) {
  const Fighter &a = f.f[0], &b = f.f[1]; const State s = a.state; const bool tied = together(s); auto lies = [](const Fighter& x) { return x.state == S_KO || x.state == S_DOWN; };
  const bool ground = s >= P_MOUNT && s <= P_KO_GROUND && s != P_GETUP && s != P_RELEASE, neck = s == P_STUFF || s == P_CHOKE || s == P_CHOKE_FINISH;
  const vec3 pa = d.a[0].bone(B_SPINE), pb = d.a[1].bone(B_SPINE), line = tied ? yawDir(f.anchorYaw) * (f.top ? -1.0f : 1.0f) : flat(b.pos - a.pos), mid = lerp(pa, pb, lies(a) == lies(b) ? 0.5f : lies(a) ? 0.38f : 0.62f);
  mid_ += (mid - mid_) * damp(4.5f, dt); if (length(line) > 0.15f) line_ = yawOf(line);
  // round with them, but not for every little step
  const float off = wrapPi(line_ - 90 * DEG - az_), slack = maxf(fabsf(off) - 5 * DEG, 0) * (off < 0 ? -1.0f : 1.0f), w = fabsf(off) > 1.4f ? 3.4f : 2.5f; azV_ += (slack * w * w - azV_ * 2 * w) * dt; azV_ = clampf(azV_, -3.0f, 3.0f); az_ += azV_ * dt;
  // how much of the lot has to fit: heads under the bars at the top, feet on the picture, and room for a kick on both sides
  auto top = [&](const Actor& x) { const float head = x.headCenter().y + 0.16f; return tied ? maxf(head, maxf(x.bone(B_PELVIS).y + 0.24f, maxf(x.footPos(0).y, x.footPos(1).y) + 0.16f)) : head; };      // a man who is being thrown may have his feet above his head
  const float tall = maxf(maxf(top(d.a[0]), top(d.a[1])), 1.0f), apart = fabsf(dot(pb - pa, yawDir(line_))), show = ground ? 1.75f : maxf(tall / (neck ? 0.80f : 0.755f), (apart + 1.75f) / 1.72f);
  aim_ += (show - aim_) * damp(show > aim_ ? (s == P_SIGNATURE || s == P_SLAM ? 9.0f : 5.0f) : 2.4f, dt); high_ += ((ground ? 1.00f : 1.42f) - high_) * damp(2.6f, dt);
  float room = aim_ / (2 * tanf(17 * DEG)); while (room > 2.3f && length(spot(mid_, az_, room)) > (ring > 0 ? ring : RING + 0.75f)) room -= 0.05f; dist_ += (room - dist_) * damp(4, dt); fov_ = clampf(2 * atanf(aim_ * 0.5f / dist_), 26 * DEG, 58 * DEG);       // people standing in the way step out of the picture
  eye_ = spot(mid_, az_, dist_); eye_.y = high_; at_ = {mid_.x, aim_ * 0.445f, mid_.z}; focus_ += (dist_ - focus_) * damp(6, dt); cam.eye = eye_; cam.at = at_; cam.fov = fov_; cam.roll = 0; cam.focus = focus_; cam.aperture = 0.0028f; finish(dt, 0.6f);
}

void CameraRig::finish(float dt, float hand) {   // a person is holding it
  t_ += dt; shake_ = maxf(shake_ - dt * 2.8f, 0); punch_ = maxf(punch_ - dt * 3.2f, 0); kick_.step({}, 5.0f, 0.45f, dt); cam.eye += kick_.x * 0.5f; cam.at += kick_.x; cam.fov *= 1 - 0.085f * punched(); float s = shake_ * sqrtf(shake_); auto n = [&](float r, int k) { return noise1(t_ * r, k); }; vec3 f = normalize(cam.at - cam.eye), r = normalize(cross(f, {0, 1, 0})), u = cross(r, f);
  cam.eye += (r * n(0.33f, 1) + u * n(0.41f, 2)) * (0.014f * hand) + (r * n(19, 3) + u * n(23, 4)) * (0.035f * s); cam.at += (r * n(0.5f, 5) + u * n(0.45f, 6)) * (0.010f * hand) + (r * n(17, 7) + u * n(21, 8)) * (0.085f * s); cam.roll += (n(0.23f, 9) * 0.0035f * hand + n(15, 10) * 0.030f * s);
}

void CameraRig::shot(Shot s, float hand) { shot_ = std::move(s); shotT_ = 0; hand_ = hand; cut = true; started_ = false; shake_ = punch_ = 0; kick_ = Spring3(); }
void CameraRig::scene(float dt) { if (!shot_) return; cam.roll = 0; cam.aperture = 0.006f; shot_(cam, shotT_); shotT_ += dt; finish(dt, hand_); }

vec3 CameraRig::toWorld(vec2 s) const { vec3 f = normalize(flat(cam.at - cam.eye)), r = cross(f, {0, 1, 0}); vec3 d = r * s.x + f * s.y; float l = length(d); return l > 1 ? d * (1 / l) : d; }
vec2 CameraRig::toScreen(vec3 d) const { vec3 f = normalize(flat(cam.at - cam.eye)), r = cross(f, {0, 1, 0}); return normalize(vec2{dot(d, r), dot(d, f)}); }

// How far to follow this time, given how far it would go in a sixtieth of a second: the same drift at any number of pictures a second.
static float follow(float& last, float t, float k) { float dt = clampf(t - last, 0, 0.25f); last = t; return 1 - powf(1 - k, dt * 60); }

constexpr float UP = 0.24f;      // faces sit above the middle, by this much of half the picture's height
Shot closeUp(const Actor& a, float ang, float dist, float high, float fov, float drift) {
  const Actor* p = &a; vec3 h0; float az = 0, last = 0; bool set = false;
  return [=](gfx::Camera& c, float t) mutable {
    vec3 h = p->headCenter(); if (!set) { h0 = h; set = true; vec3 f = p->faceDir(); float off = length(flat(f)) > 0.35f ? wrapPi(yawOf(f) - p->yaw) : 0; az = p->yaw + ang + (fabsf(off) > 1.0f ? off : 0.4f * off); }      // some moves turn a man right round: go by his face, not by where he stands
    h0 = lerp(h0, h, follow(last, t, 0.06f)); const float d = dist - drift * t; c.at = h0 + vec3{0, -0.03f - UP * tanf(fov * DEG * 0.5f) * d, 0}; c.eye = h0 + yawDir(az) * d + vec3{0, high - 0.03f, 0}; c.fov = fov * DEG; c.focus = length(h - c.eye) - 0.06f; c.aperture = 0.011f;
  };
}
Shot both(const Actor& a, const Actor& b, float ang, float fov, float room, float high) {
  const Actor *p = &a, *q = &b; vec3 ha, hb, dir; float dist = 0, last = 0; bool set = false;
  return [=](gfx::Camera& c, float t) mutable {
    vec3 x = p->headCenter(), y = q->headCenter(); if (!set) { ha = x; hb = y; vec3 l = flat(y - x); l = length(l) > 0.08f ? normalize(l) : yawDir(p->yaw); dir = rotate(yawQuat(ang), cross(l, {0, 1, 0})); }
    const float k = follow(last, t, 0.07f); ha = lerp(ha, x, k); hb = lerp(hb, y, k); vec3 mid = (ha + hb) * 0.5f, d = hb - ha; float th = tanf(fov * DEG * 0.5f), side = fabsf(dot(d, cross(dir, {0, 1, 0}))) * 0.5f + room, up = fabsf(d.y) * 0.5f + room * 0.8f;
    float need = maxf(side / (th * 1.70f), up / (th * 0.72f)) + fabsf(dot(d, dir)) * 0.5f; dist = set ? lerpf(dist, need, k * 0.7f) : need; set = true;                  // the black bars leave about three quarters of the height
    c.at = mid + vec3{0, -0.05f - 0.5f * UP * th * dist, 0}; c.eye = mid + dir * dist + vec3{0, high, 0}; c.eye.y = maxf(c.eye.y, 0.30f); c.fov = fov * DEG; c.focus = minf(length(x - c.eye), length(y - c.eye)); c.aperture = 0.007f;
  };
}
Shot over(const Actor& from, const Actor& to, float side, float fov, float back) {
  const Actor *a = &from, *b = &to; vec3 ha, hb; float last = 0; bool set = false;
  return [=](gfx::Camera& c, float t) mutable { vec3 x = a->headCenter(), y = b->headCenter(); if (!set) { ha = x; hb = y; set = true; } const float k = follow(last, t, 0.05f); ha = lerp(ha, x, k); hb = lerp(hb, y, k); vec3 d = normalize(flat(hb - ha)), r = cross(d, {0, 1, 0}); c.eye = ha - d * back + r * (0.42f * side) + vec3{0, 0.05f, 0}; c.at = hb + vec3{0, -0.06f - UP * tanf(fov * DEG * 0.5f) * (back + length(flat(hb - ha))), 0} + r * (-0.05f * side); c.fov = fov * DEG; c.focus = length(y - c.eye) - 0.06f; c.aperture = 0.010f; };
}
Shot fixed(vec3 eye, vec3 at, float fov, vec3 em, vec3 am, float ap) { return [=](gfx::Camera& c, float t) { c.eye = eye + em * t; c.at = at + am * t; c.fov = fov * DEG; c.focus = length(c.at - c.eye); c.aperture = ap; }; }
}  // namespace game
