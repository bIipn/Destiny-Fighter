// Puts one lamp map together (four lamps, one per channel, as a square root). STILL: the beam times what the trucks and props let through. Otherwise: that, times what the crowd lets through right now.
in vec2 vUv; in vec3 vRay; layout(location=0) out vec4 o; uniform sampler2D uThrough; uniform vec4 uBulb[8]; uniform vec4 uBulbR[8];
#include "common.glsl"
#define LAMP_TAN vec2(1.28, 0.64)
#ifdef STILL
uniform vec4 uBulbF[8];
float beam(vec3 q, float width) {
  if (q.z < 0.05) return 0.0;
  vec2 a = q.xy / q.z, e = abs(a) / LAMP_TAN; float edge = (1.0 - smoothstep(0.8, 1.0, e.x)) * (1.0 - smoothstep(0.75, 1.0, e.y)); a.x /= width; float up = a.y > 0.0 ? 13.0 : 22.0;
  return (exp(-a.x * a.x * 3.4 - a.y * a.y * up) + 0.30 * exp(-a.x * a.x * 1.2 - a.y * a.y * 4.0)) * edge;
}
float one(int i, vec3 P) { vec3 d = P - uBulb[i].xyz, f = uBulbF[i].xyz, r = uBulbR[i].xyz; return beam(vec3(dot(d, r), dot(d, cross(f, r)), dot(d, f)), uBulbR[i].w); }
void main() { vec3 P = vec3((vUv.x - 0.5) * 28.0, 0.0, (vUv.y - 0.5) * 28.0); o = sqrt(vec4(one(0, P), one(1, P), one(2, P), one(3, P)) / 1.3 * texture(uThrough, vUv)); }
#else
uniform mediump sampler2DArray uStill; uniform float uLayer;
void main() {
  vec2 P = (vUv - 0.5) * 28.0; float far = 0.25 * (length(P - uBulb[0].xz) + length(P - uBulb[1].xz) + length(P - uBulb[2].xz) + length(P - uBulb[3].xz)), r = clamp((far - 2.5) * 0.024, 0.02, 0.30) / 28.0; vec4 s = texture(uThrough, vUv) * 0.2;
  for (int k = 0; k < 8; k++) { float a = float(k) * 0.7854 + 0.3, d = (k & 1) == 0 ? 1.0 : 0.55; s += texture(uThrough, vUv + vec2(cos(a), sin(a)) * r * d) * 0.1; }
  o = texture(uStill, vec3(vUv, uLayer)) * sqrt(s);
}
#endif
