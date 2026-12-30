// Puts a lamp map together (four lamps, one per channel, as a square root). STILL: the beam times what the trucks and props let through.
// Otherwise: that, times what the crowd lets through right now, for two of the lamps (their left and right bulbs are the four channels of uThrough).
in vec2 vUv; in vec3 vRay; layout(location=0) out vec4 o; uniform sampler2D uThrough; uniform vec4 uBulb[4]; uniform vec4 uBulbR[4];
#include "common.glsl"
#include "lite_beam.glsl"
#ifdef STILL
uniform vec4 uBulbF[4];
float one(int i, vec3 P) { return beamAt(P - uBulb[i].xyz, uBulbF[i].xyz, uBulbR[i].xyz, uBulbR[i].w); }
void main() { vec3 P = vec3((vUv.x - 0.5) * 28.0, 0.0, (vUv.y - 0.5) * 28.0); o = sqrt(vec4(one(0, P), one(1, P), one(2, P), one(3, P)) / 1.3 * texture(uThrough, vUv)); }
#else
uniform mediump sampler2DArray uStill; uniform float uLayer;
void main() {
  vec2 P = (vUv - 0.5) * 28.0; float far = 0.5 * (length(P - uBulb[0].xz) + length(P - uBulb[1].xz)), r = clamp((far - 2.5) * 0.024, 0.02, 0.30) / 28.0; vec4 s = texture(uThrough, vUv) * 0.2;
  for (int k = 0; k < 8; k++) { float a = float(k) * 0.7854 + 0.3, d = (k & 1) == 0 ? 1.0 : 0.55; s += texture(uThrough, vUv + vec2(cos(a), sin(a)) * r * d) * 0.1; }
  vec2 two = 0.5 * (s.xz + s.yw); o = texture(uStill, vec3(vUv, uLayer)) * sqrt(two.xyxy);
}
#endif
