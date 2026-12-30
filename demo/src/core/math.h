// Small math library. Meters, Y up, right-handed. Column vectors, column-major matrices.
// Yaw 0 faces +Z; positive yaw turns toward +X.
#pragma once
#include <cmath>
#include <cstdint>
#include <cstring>

using u8 = uint8_t; using u16 = uint16_t; using u32 = uint32_t; using u64 = uint64_t;
using i8 = int8_t;  using i16 = int16_t;  using i32 = int32_t;  using i64 = int64_t;

constexpr float PI = 3.14159265358979f;
constexpr float TAU = 6.28318530717959f;
constexpr float DEG = PI / 180.0f;

inline float clampf(float x, float a, float b) { return x < a ? a : (x > b ? b : x); }
inline float sat(float x) { return clampf(x, 0.0f, 1.0f); }
inline float lerpf(float a, float b, float t) { return a + (b - a) * t; }
inline float minf(float a, float b) { return a < b ? a : b; }
inline float maxf(float a, float b) { return a > b ? a : b; }
inline float smooth01(float t) { t = sat(t); return t * t * (3.0f - 2.0f * t); }
inline float smoothstepf(float a, float b, float x) { return smooth01((x - a) / (b - a)); }
inline float signf(float x) { return x < 0 ? -1.0f : 1.0f; }
inline float wrapPi(float a) { a = fmodf(a + PI, TAU); if (a < 0) a += TAU; return a - PI; }
// Frame-rate independent smoothing: fraction to move toward the target this step.
inline float damp(float rate, float dt) { return 1.0f - expf(-rate * dt); }

struct vec2 { float x = 0, y = 0; };
struct vec3 { float x = 0, y = 0, z = 0; float& operator[](int i) { return (&x)[i]; } float operator[](int i) const { return (&x)[i]; } };
struct vec4 { float x = 0, y = 0, z = 0, w = 0; float& operator[](int i) { return (&x)[i]; } float operator[](int i) const { return (&x)[i]; } };

inline vec2 operator+(vec2 a, vec2 b) { return {a.x + b.x, a.y + b.y}; }
inline vec2 operator-(vec2 a, vec2 b) { return {a.x - b.x, a.y - b.y}; }
inline vec2 operator*(vec2 a, float s) { return {a.x * s, a.y * s}; }
inline float dot(vec2 a, vec2 b) { return a.x * b.x + a.y * b.y; }
inline float length(vec2 a) { return sqrtf(dot(a, a)); }
inline vec2 normalize(vec2 a) { float l = length(a); return l > 1e-8f ? a * (1.0f / l) : vec2{0, 0}; }
inline vec2 lerp(vec2 a, vec2 b, float t) { return a + (b - a) * t; }

inline vec3 operator+(vec3 a, vec3 b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; }
inline vec3 operator-(vec3 a, vec3 b) { return {a.x - b.x, a.y - b.y, a.z - b.z}; }
inline vec3 operator-(vec3 a) { return {-a.x, -a.y, -a.z}; }
inline vec3 operator*(vec3 a, float s) { return {a.x * s, a.y * s, a.z * s}; }
inline vec3 operator*(float s, vec3 a) { return a * s; }
inline vec3 operator*(vec3 a, vec3 b) { return {a.x * b.x, a.y * b.y, a.z * b.z}; }
inline vec3& operator+=(vec3& a, vec3 b) { a = a + b; return a; }
inline vec3& operator-=(vec3& a, vec3 b) { a = a - b; return a; }
inline vec3& operator*=(vec3& a, float s) { a = a * s; return a; }
inline float dot(vec3 a, vec3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
inline vec3 cross(vec3 a, vec3 b) { return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; }
inline float length2(vec3 a) { return dot(a, a); }
inline float length(vec3 a) { return sqrtf(dot(a, a)); }
inline vec3 normalize(vec3 a) { float l = length(a); return l > 1e-8f ? a * (1.0f / l) : vec3{0, 0, 0}; }
inline vec3 lerp(vec3 a, vec3 b, float t) { return a + (b - a) * t; }
inline vec3 vmin(vec3 a, vec3 b) { return {minf(a.x, b.x), minf(a.y, b.y), minf(a.z, b.z)}; }
inline vec3 vmax(vec3 a, vec3 b) { return {maxf(a.x, b.x), maxf(a.y, b.y), maxf(a.z, b.z)}; }
inline vec3 flat(vec3 a) { return {a.x, 0, a.z}; }
inline vec3 yawDir(float yaw) { return {sinf(yaw), 0, cosf(yaw)}; }
inline float yawOf(vec3 d) { return atan2f(d.x, d.z); }
inline vec4 V4(vec3 a, float w) { return {a.x, a.y, a.z, w}; }
inline vec3 xyz(vec4 a) { return {a.x, a.y, a.z}; }

struct quat { float x = 0, y = 0, z = 0, w = 1; };
inline quat operator*(quat a, quat b) {
  return {a.w * b.x + a.x * b.w + a.y * b.z - a.z * b.y,
          a.w * b.y - a.x * b.z + a.y * b.w + a.z * b.x,
          a.w * b.z + a.x * b.y - a.y * b.x + a.z * b.w,
          a.w * b.w - a.x * b.x - a.y * b.y - a.z * b.z};
}
inline quat conj(quat q) { return {-q.x, -q.y, -q.z, q.w}; }
inline float dot(quat a, quat b) { return a.x * b.x + a.y * b.y + a.z * b.z + a.w * b.w; }
inline quat normalize(quat q) {
  float l = sqrtf(dot(q, q)); if (l < 1e-12f) return {0, 0, 0, 1};
  l = 1.0f / l; return {q.x * l, q.y * l, q.z * l, q.w * l};
}
inline vec3 rotate(quat q, vec3 v) { vec3 u{q.x, q.y, q.z}; vec3 t = cross(u, v) * 2.0f; return v + t * q.w + cross(u, t); }
inline quat axisAngle(vec3 axis, float a) { axis = normalize(axis); float s = sinf(a * 0.5f); return {axis.x * s, axis.y * s, axis.z * s, cosf(a * 0.5f)}; }
inline quat yawQuat(float yaw) { return {0, sinf(yaw * 0.5f), 0, cosf(yaw * 0.5f)}; }
inline quat nlerp(quat a, quat b, float t) {
  float s = dot(a, b) < 0 ? -1.0f : 1.0f;
  return normalize(quat{lerpf(a.x, b.x * s, t), lerpf(a.y, b.y * s, t), lerpf(a.z, b.z * s, t), lerpf(a.w, b.w * s, t)});
}
inline quat slerp(quat a, quat b, float t) {
  float d = dot(a, b); if (d < 0) { b = {-b.x, -b.y, -b.z, -b.w}; d = -d; }
  if (d > 0.9995f) return nlerp(a, b, t);
  float th = acosf(d), s = 1.0f / sinf(th), ka = sinf((1 - t) * th) * s, kb = sinf(t * th) * s;
  return {a.x * ka + b.x * kb, a.y * ka + b.y * kb, a.z * ka + b.z * kb, a.w * ka + b.w * kb};
}
// Shortest rotation taking unit vector a to unit vector b.
inline quat fromTo(vec3 a, vec3 b) {
  float d = dot(a, b);
  if (d < -0.99999f) { vec3 ax = cross({1, 0, 0}, a); if (length2(ax) < 1e-6f) ax = cross({0, 1, 0}, a); return axisAngle(ax, PI); }
  vec3 c = cross(a, b); return normalize(quat{c.x, c.y, c.z, 1.0f + d});
}
inline vec3 toRotVec(quat q) {
  if (q.w < 0) q = {-q.x, -q.y, -q.z, -q.w};
  vec3 v{q.x, q.y, q.z}; float s = length(v); if (s < 1e-6f) return v * 2.0f;
  return v * (2.0f * atan2f(s, q.w) / s);
}
inline quat fromRotVec(vec3 r) { float a = length(r); return a < 1e-7f ? quat{} : axisAngle(r, a); }
inline quat scaleRot(quat q, float s) { return fromRotVec(toRotVec(q) * s); }

struct mat3 { vec3 c[3]; };
inline vec3 operator*(const mat3& m, vec3 v) { return m.c[0] * v.x + m.c[1] * v.y + m.c[2] * v.z; }
inline mat3 toMat3(quat q) {
  float x2 = q.x + q.x, y2 = q.y + q.y, z2 = q.z + q.z, xx = q.x * x2, yy = q.y * y2, zz = q.z * z2;
  float xy = q.x * y2, xz = q.x * z2, yz = q.y * z2, wx = q.w * x2, wy = q.w * y2, wz = q.w * z2;
  return {{{1 - yy - zz, xy + wz, xz - wy}, {xy - wz, 1 - xx - zz, yz + wx}, {xz + wy, yz - wx, 1 - xx - yy}}};
}
inline quat fromMat3(const mat3& m) {
  float m00 = m.c[0].x, m11 = m.c[1].y, m22 = m.c[2].z, t = m00 + m11 + m22; quat q;
  if (t > 0) { float s = sqrtf(t + 1) * 2; q = {(m.c[1].z - m.c[2].y) / s, (m.c[2].x - m.c[0].z) / s, (m.c[0].y - m.c[1].x) / s, 0.25f * s}; }
  else if (m00 > m11 && m00 > m22) { float s = sqrtf(1 + m00 - m11 - m22) * 2; q = {0.25f * s, (m.c[1].x + m.c[0].y) / s, (m.c[2].x + m.c[0].z) / s, (m.c[1].z - m.c[2].y) / s}; }
  else if (m11 > m22) { float s = sqrtf(1 + m11 - m00 - m22) * 2; q = {(m.c[1].x + m.c[0].y) / s, 0.25f * s, (m.c[2].y + m.c[1].z) / s, (m.c[2].x - m.c[0].z) / s}; }
  else { float s = sqrtf(1 + m22 - m00 - m11) * 2; q = {(m.c[2].x + m.c[0].z) / s, (m.c[2].y + m.c[1].z) / s, 0.25f * s, (m.c[0].y - m.c[1].x) / s}; }
  return normalize(q);
}
// Rotation whose +Z is fwd and whose +Y is as close to up as possible.
inline quat lookRot(vec3 fwd, vec3 up = {0, 1, 0}) {
  vec3 z = normalize(fwd), x = cross(up, z); if (length2(x) < 1e-8f) x = cross({1, 0, 0}, z);
  x = normalize(x); return fromMat3({{x, cross(z, x), z}});
}

// Rigid transform (rotation + translation).
struct xform { quat q; vec3 p; };
inline xform operator*(const xform& a, const xform& b) { return {a.q * b.q, a.p + rotate(a.q, b.p)}; }
inline vec3 operator*(const xform& a, vec3 v) { return a.p + rotate(a.q, v); }
inline xform inverse(const xform& a) { quat i = conj(a.q); return {i, rotate(i, -a.p)}; }

struct mat4 { float m[16] = {1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1}; };
inline mat4 operator*(const mat4& a, const mat4& b) {
  mat4 r; for (int c = 0; c < 4; c++) for (int i = 0; i < 4; i++) {
    float s = 0; for (int k = 0; k < 4; k++) s += a.m[k * 4 + i] * b.m[c * 4 + k]; r.m[c * 4 + i] = s; }
  return r;
}
inline vec4 operator*(const mat4& a, vec4 v) {
  vec4 r; for (int i = 0; i < 4; i++) r[i] = a.m[i] * v.x + a.m[4 + i] * v.y + a.m[8 + i] * v.z + a.m[12 + i] * v.w; return r;
}
inline mat4 toMat4(const xform& x, float s = 1.0f) {
  mat3 r = toMat3(x.q); mat4 o; for (int c = 0; c < 3; c++) { o.m[c * 4] = r.c[c].x * s; o.m[c * 4 + 1] = r.c[c].y * s; o.m[c * 4 + 2] = r.c[c].z * s; o.m[c * 4 + 3] = 0; }
  o.m[12] = x.p.x; o.m[13] = x.p.y; o.m[14] = x.p.z; o.m[15] = 1; return o;
}
inline mat4 perspective(float fovy, float aspect, float n, float f) {
  float t = 1.0f / tanf(fovy * 0.5f); mat4 r; memset(r.m, 0, sizeof r.m);
  r.m[0] = t / aspect; r.m[5] = t; r.m[10] = (f + n) / (n - f); r.m[11] = -1; r.m[14] = 2 * f * n / (n - f); return r;
}
inline mat4 ortho(float l, float rr, float b, float t, float n, float f) {
  mat4 r; r.m[0] = 2 / (rr - l); r.m[5] = 2 / (t - b); r.m[10] = -2 / (f - n);
  r.m[12] = -(rr + l) / (rr - l); r.m[13] = -(t + b) / (t - b); r.m[14] = -(f + n) / (f - n); return r;
}
inline mat4 lookAt(vec3 eye, vec3 at, vec3 up = {0, 1, 0}) {
  vec3 f = normalize(at - eye), s = normalize(cross(f, up)), u = cross(s, f); mat4 r;
  r.m[0] = s.x; r.m[4] = s.y; r.m[8] = s.z; r.m[1] = u.x; r.m[5] = u.y; r.m[9] = u.z; r.m[2] = -f.x; r.m[6] = -f.y; r.m[10] = -f.z;
  r.m[12] = -dot(s, eye); r.m[13] = -dot(u, eye); r.m[14] = dot(f, eye); r.m[3] = r.m[7] = r.m[11] = 0; r.m[15] = 1; return r;
}
inline mat4 inverse(const mat4& a) {
  const float* m = a.m; float inv[16];
  inv[0] = m[5]*m[10]*m[15]-m[5]*m[11]*m[14]-m[9]*m[6]*m[15]+m[9]*m[7]*m[14]+m[13]*m[6]*m[11]-m[13]*m[7]*m[10];
  inv[4] = -m[4]*m[10]*m[15]+m[4]*m[11]*m[14]+m[8]*m[6]*m[15]-m[8]*m[7]*m[14]-m[12]*m[6]*m[11]+m[12]*m[7]*m[10];
  inv[8] = m[4]*m[9]*m[15]-m[4]*m[11]*m[13]-m[8]*m[5]*m[15]+m[8]*m[7]*m[13]+m[12]*m[5]*m[11]-m[12]*m[7]*m[9];
  inv[12] = -m[4]*m[9]*m[14]+m[4]*m[10]*m[13]+m[8]*m[5]*m[14]-m[8]*m[6]*m[13]-m[12]*m[5]*m[10]+m[12]*m[6]*m[9];
  inv[1] = -m[1]*m[10]*m[15]+m[1]*m[11]*m[14]+m[9]*m[2]*m[15]-m[9]*m[3]*m[14]-m[13]*m[2]*m[11]+m[13]*m[3]*m[10];
  inv[5] = m[0]*m[10]*m[15]-m[0]*m[11]*m[14]-m[8]*m[2]*m[15]+m[8]*m[3]*m[14]+m[12]*m[2]*m[11]-m[12]*m[3]*m[10];
  inv[9] = -m[0]*m[9]*m[15]+m[0]*m[11]*m[13]+m[8]*m[1]*m[15]-m[8]*m[3]*m[13]-m[12]*m[1]*m[11]+m[12]*m[3]*m[9];
  inv[13] = m[0]*m[9]*m[14]-m[0]*m[10]*m[13]-m[8]*m[1]*m[14]+m[8]*m[2]*m[13]+m[12]*m[1]*m[10]-m[12]*m[2]*m[9];
  inv[2] = m[1]*m[6]*m[15]-m[1]*m[7]*m[14]-m[5]*m[2]*m[15]+m[5]*m[3]*m[14]+m[13]*m[2]*m[7]-m[13]*m[3]*m[6];
  inv[6] = -m[0]*m[6]*m[15]+m[0]*m[7]*m[14]+m[4]*m[2]*m[15]-m[4]*m[3]*m[14]-m[12]*m[2]*m[7]+m[12]*m[3]*m[6];
  inv[10] = m[0]*m[5]*m[15]-m[0]*m[7]*m[13]-m[4]*m[1]*m[15]+m[4]*m[3]*m[13]+m[12]*m[1]*m[7]-m[12]*m[3]*m[5];
  inv[14] = -m[0]*m[5]*m[14]+m[0]*m[6]*m[13]+m[4]*m[1]*m[14]-m[4]*m[2]*m[13]-m[12]*m[1]*m[6]+m[12]*m[2]*m[5];
  inv[3] = -m[1]*m[6]*m[11]+m[1]*m[7]*m[10]+m[5]*m[2]*m[11]-m[5]*m[3]*m[10]-m[9]*m[2]*m[7]+m[9]*m[3]*m[6];
  inv[7] = m[0]*m[6]*m[11]-m[0]*m[7]*m[10]-m[4]*m[2]*m[11]+m[4]*m[3]*m[10]+m[8]*m[2]*m[7]-m[8]*m[3]*m[6];
  inv[11] = -m[0]*m[5]*m[11]+m[0]*m[7]*m[9]+m[4]*m[1]*m[11]-m[4]*m[3]*m[9]-m[8]*m[1]*m[7]+m[8]*m[3]*m[5];
  inv[15] = m[0]*m[5]*m[10]-m[0]*m[6]*m[9]-m[4]*m[1]*m[10]+m[4]*m[2]*m[9]+m[8]*m[1]*m[6]-m[8]*m[2]*m[5];
  float d = m[0]*inv[0]+m[1]*inv[4]+m[2]*inv[8]+m[3]*inv[12]; d = d != 0 ? 1.0f / d : 0.0f;
  mat4 r; for (int i = 0; i < 16; i++) r.m[i] = inv[i] * d; return r;
}

// Deterministic random numbers.
struct Rng {
  u32 s = 0x9E3779B9u;
  explicit Rng(u32 seed = 1) : s(seed * 2654435761u + 0x9E3779B9u) { if (!s) s = 1; }
  u32 next() { s ^= s << 13; s ^= s >> 17; s ^= s << 5; return s; }
  float f() { return (next() >> 8) * (1.0f / 16777216.0f); }
  float range(float a, float b) { return a + (b - a) * f(); }
  int i(int n) { return n > 0 ? int(next() % u32(n)) : 0; }
};
// Smooth 1D noise in [-1, 1]; good for handheld camera and idle motion.
inline float hash1(i32 n) { u32 x = u32(n) * 374761393u + 668265263u; x = (x ^ (x >> 13)) * 1274126177u; x ^= x >> 16; return (x & 0xFFFFFF) * (2.0f / 16777215.0f) - 1.0f; }
inline float noise1(float t, int seed = 0) { float f = floorf(t); i32 i = i32(f); float u = smooth01(t - f); return lerpf(hash1(i + seed * 7919), hash1(i + 1 + seed * 7919), u); }

// Critically damped-ish spring, used for hit reactions and the camera.
struct Spring3 {
  vec3 x, v;
  void step(vec3 target, float freq, float damping, float dt) {
    float w = TAU * freq; int n = 1 + int(dt * 240.0f); float h = dt / n;
    for (int i = 0; i < n; i++) { vec3 a = (target - x) * (w * w) - v * (2.0f * damping * w); v += a * h; x += v * h; }
  }
};
struct Spring1 {
  float x = 0, v = 0;
  void step(float target, float freq, float damping, float dt) {
    float w = TAU * freq; int n = 1 + int(dt * 240.0f); float h = dt / n;
    for (int i = 0; i < n; i++) { float a = (target - x) * (w * w) - v * (2.0f * damping * w); v += a * h; x += v * h; }
  }
};
