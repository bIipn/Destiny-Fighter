#include "lite_surface.glsl"
in vec2 vC; in vec4 vCol; in vec4 vP; flat in float vKind; in vec3 vLit; layout(location=0) out vec4 o; uniform sampler2D uNoise;
void main() {
  float r = length(vC), a; if (r > 1.0) { o = vec4(0.0); return; }
  if (vKind < 0.5) { a = 1.0 - r; a = a * sqrt(a) * (0.25 + 1.5 * texture(uNoise, vC * 0.21 + vCol.a * 0.7).x) * sat(vP.y * 5.0 + 0.15); }                                    // a puff; it thins out where it meets the ground
  else if (vKind > 1.5) { float an = atan(vC.y, vC.x), ray = 0.55 + 0.45 * cos(an * 7.0 + sin(an * 3.0) * 1.3); a = sat(1.0 - r / ray); a = a * a * 0.8 + 0.7 * pow(sat(1.0 - r * 2.2), 2.0); o = vec4(sqrt(film(vCol.rgb * a * vCol.a * uExposure)), 0.0); return; }      // a flash: it only adds light
  else a = smoothstep(1.0, 0.30, r);                                                          // a drop or a grain: round, soft at the rim
  vec3 lit = vCol.rgb * vLit; if (vKind > 0.5) lit = lit * (0.55 + 0.6 * sat(0.6 + vC.y * 0.5 - vC.x * 0.3)) + vLit * 0.05 * smoothstep(0.35, 0.0, length(vC - vec2(-0.25, 0.35)));      // wet things catch a point of light
  a = sat(a * vCol.a); o = vec4(sqrt(film(lit * uExposure)) * a, a);
}
