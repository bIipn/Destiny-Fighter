#include "lite_surface.glsl"
#include "party_fire.glsl"
in vec2 vC; in vec4 vCol; in highp vec4 vP; flat in float vKind; flat in highp float vSeed; in vec3 vLit; layout(location=0) out vec4 o; uniform mediump sampler2D uNoise; uniform highp float uTime;
void main() {
  float r = length(vC), a; if (vKind > 2.5 && vKind < 3.5) { o = vec4(sqrt(film(fireAt(vec2(vC.x, vC.y * 0.5 + 0.5), vSeed, uTime) * vCol.rgb * (vCol.a * uExposure))), 0.0); return; }      // a tongue of fire
  if (r > 1.0) { o = vec4(0.0); return; }
  if (vKind > 3.5) { r = 1.0 - r; o = vec4(sqrt(film(vCol.rgb * (r * r * (0.35 + 0.65 * r * r) * vCol.a * 0.35 * uExposure))), 0.0); return; }      // the shine round something bright
  if (vKind < 0.5) { a = 1.0 - r; a = a * sqrt(a) * (0.25 + 1.5 * texture(uNoise, vC * 0.21 + vCol.a * 0.7).x) * sat(vP.y * 5.0 + 0.15); }                                    // a puff; it thins out where it meets the ground
  else if (vKind > 1.5) { a = 1.0 - r; a = a * a * a * 0.35; o = vec4(sqrt(film(vCol.rgb * a * vCol.a * uExposure)), 0.0); return; }      // a flash: it only adds light. Soft and faint, for here nothing averages it away over several pictures
  else a = 1.0 - smoothstep(0.30, 1.0, r);                                                          // a drop or a grain: round, soft at the rim
  vec3 lit = vCol.rgb * vLit; if (vKind > 0.5) lit = lit * (0.55 + 0.6 * sat(0.6 + vC.y * 0.5 - vC.x * 0.3)) + vLit * 0.05 * (1.0 - smoothstep(0.0, 0.35, length(vC - vec2(-0.25, 0.35))));      // wet things catch a point of light
  a = sat(a * vCol.a); o = vec4(sqrt(film(lit * uExposure)) * a, a);
}
