// Shared helpers. Everything here must be valid in GLSL 3.30 and GLSL ES 3.00.
#define PI 3.14159265359
#define MAX_LIGHTS 24
#define MAX_GLOWS 16
#define ID_PLAIN 0
#define ID_SKIN 1
#define ID_CLOTH 2
#define ID_GLOW 3
float sat(float x) { return clamp(x, 0.0, 1.0); }
vec3 sat3(vec3 x) { return clamp(x, vec3(0.0), vec3(1.0)); }
float luma(vec3 c) { return dot(c, vec3(0.2126, 0.7152, 0.0722)); }
vec2 octWrap(vec2 v) { return (1.0 - abs(v.yx)) * vec2(v.x >= 0.0 ? 1.0 : -1.0, v.y >= 0.0 ? 1.0 : -1.0); }
vec2 octEncode(vec3 n) { n /= abs(n.x) + abs(n.y) + abs(n.z); vec2 e = n.z >= 0.0 ? n.xy : octWrap(n.xy); return e * 0.5 + 0.5; }
vec3 octDecode(vec2 e) { e = e * 2.0 - 1.0; vec3 n = vec3(e, 1.0 - abs(e.x) - abs(e.y)); float t = max(-n.z, 0.0); n.x += n.x >= 0.0 ? -t : t; n.y += n.y >= 0.0 ? -t : t; return normalize(n); }
float ign(vec2 p) { return fract(52.9829189 * fract(dot(p, vec2(0.06711056, 0.00583715)))); }          // screen noise that averages out nicely
float ignAt(vec2 p, float frame) { return ign(p + 5.588238 * mod(frame, 64.0)); }
float hash12(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float vnoise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(hash12(i), hash12(i + vec2(1, 0)), f.x), mix(hash12(i + vec2(0, 1)), hash12(i + vec2(1, 1)), f.x), f.y); }
float fbm(vec2 p) { float s = 0.0, a = 0.5; for (int i = 0; i < 4; i++) { s += a * vnoise(p); p = p * 2.03 + 17.1; a *= 0.5; } return s; }
// Depth buffer value to metres in front of the camera.  uNearFar = (near, far)
float viewDepth(float d, vec2 nf) { return 2.0 * nf.x * nf.y / (nf.y + nf.x - (d * 2.0 - 1.0) * (nf.y - nf.x)); }
