// The dots of lite_mirror.vert, and then (WATER) what the puddles show the camera: all of those run together the way still water does it, more up and down than sideways, the sky where there are none, and the lamps as long streaks.
layout(location=0) out vec4 o;
#ifdef WATER
in vec2 vUv; in highp vec3 vRay;
#include "lite_surface.glsl"
uniform mediump sampler2D uTex, uPuddles; uniform mediump sampler2DArray uMask; uniform highp vec2 uPx, uUse; uniform float uDots, uWet;      // uDots: 0 if there is no last picture to mirror
uniform int uShines; uniform highp vec4 uShineAt[12]; uniform vec4 uShineOf[12]; uniform vec3 uShineCol[12];                                           // single bulbs the water mirrors: where, and in which layer of the lamp maps (-1: in none); which channel there; colour and strength
void main() {
  o = vec4(0.0); if (vRay.y > -0.002) return; highp vec3 P = uEye - vRay * (uEye.y / vRay.y); if (max(abs(P.x), abs(P.z)) > 16.0 || textureLod(uPuddles, P.xz / 32.0 + 0.5, 0.0).r < mix(1.0, 0.56, uWet) - 0.12) return;      // no water here
  vec4 sum = vec4(0.0); float all = 0.0;
  for (int i = 0; i < 7; i++) { float y = float(i - 3), w = exp(-y * y * 0.16); for (int k = 0; k < 2; k++) { vec4 t = textureLod(uTex, min(vUv * uUse + uPx * vec2(float(k) * 1.4 - 0.7, y * 1.5), uUse - uPx * 0.5), 0.0); sum += vec4(t.rgb, 1.0) * (t.a * w); all += w; } }
  sum.rgb /= max(sum.a, 1e-3); highp vec3 V = normalize(-vRay); float seen = min(sum.a / all * 1.35, 1.0) * uDots, nv = max(V.y, 0.03), f = 1.0 - nv; f *= f; f = 0.09 + 0.91 * f * f; vec3 c = mix(skyAt(vec3(-V.x, max(V.y, 0.01), -V.z), 0.5), sum.rgb * sum.rgb * 4.0, seen) * f;
  for (int i = 0; i < uShines; i++) {
    highp vec3 l = uShineAt[i].xyz - P; highp float r2 = dot(l, l); l *= inversesqrt(r2); highp vec3 h = normalize(l + V); float got = min((0.04 + 0.96 * fifth(1.0 - max(dot(V, h), 0.0))) * ggxD(h.y, 0.035) * smithV(l.y, nv, 0.035), 24.0) * l.y * PI * 0.5; if (got < 0.01) continue;
    if (uShineAt[i].w > -0.5) { float lit = dot(textureLod(uMask, vec3(P.xz / 28.0 + 0.5, uShineAt[i].w), 0.0), uShineOf[i]); got *= lit * lit / (r2 + 0.4); } c += uShineCol[i] * got;
  }
  o = vec4(sqrt(c * 0.25), 1.0);
}
#else
in vec4 vC;
void main() { o = vC; }
#endif
