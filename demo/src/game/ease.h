// Ways of getting somewhere without a jolt.
#pragma once
#include "core/math.h"

namespace game {
inline vec3 clampLen(vec3 v, float m) { const float l = length(v); return l > m ? v * (m / l) : v; }
// A spring that settles without overshoot; `life` is about how long half of the way takes.
inline void settle(vec3& x, vec3& v, float life, float dt) { const float y = 1.386294f / (life + 1e-5f); const vec3 j = v + x * y; const float e = expf(-y * dt); x = (x + j * dt) * e; v = (v - j * (y * dt)) * e; }
inline void settle(float& x, float& v, float to, float life, float dt) { const float y = 1.386294f / (life + 1e-5f), d = x - to, j = v + d * y, e = expf(-y * dt); x = to + (d + j * dt) * e; v = (v - j * (y * dt)) * e; }
inline void settleTo(vec3& x, vec3& v, vec3 to, float life, float dt) { x -= to; settle(x, v, life, dt); x += to; }
// There as soon as it can without a jolt: a spring that goes along with what it follows, up to a speed of `most`.
inline void follow(vec3& x, vec3& v, vec3& was, vec3 to, float quick, float dt, float most = 2.5f) { const vec3 go = clampLen((to - was) * (1 / maxf(dt, 1e-3f)), most), d = x - to + go * dt, w = v - go, j = w + d * quick; const float e = expf(-quick * dt); x = to + (d + j * dt) * e; v = go + (w - j * (quick * dt)) * e; was = to; }
// As it is for most of the way, then slower and slower, and never past `most`.
inline float soften(float x, float most) { const float a = fabsf(x) / most; return a < 0.6f ? x : (x < 0 ? -most : most) * (0.6f + 0.4f * tanhf((a - 0.6f) / 0.4f)); }
inline vec3 soften(vec3 v, float most) { const float l = length(v); return l < 0.6f * most ? v : v * (soften(l, most) / l); }
// From 0 to 1 and still at both ends.
inline float glide(float u) { u = sat(u); return u * u * u * (u * (u * 6 - 15) + 10); }
}
