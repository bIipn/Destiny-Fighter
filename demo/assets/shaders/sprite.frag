#include "common.glsl"
#include "party_fire.glsl"
in vec2 vC; in vec4 vCol; in float vZ; flat in float vKind; flat in float vSeed; in vec3 vLit; layout(location=0) out vec4 o; uniform sampler2D uHalf; uniform float uTime; uniform vec2 uInvSize;
void main() {
  float r = length(vC), a; float sceneZ = textureLod(uHalf, gl_FragCoord.xy * uInvSize, 0.0).x; if (sceneZ < vZ - 0.02) discard;
  if (vKind > 2.5) { a = sat((sceneZ - vZ) * 9.0 + 0.2); if (vKind < 3.5) o = vec4(fireAt(vec2(vC.x, vC.y * 0.5 + 0.5), vSeed, uTime) * vCol.rgb * (vCol.a * a), 0.0); else { r = sat(1.0 - r); o = vec4(vCol.rgb * (r * r * (0.35 + 0.65 * r * r) * vCol.a), 0.0); } return; }      // a tongue of fire, or the shine round something bright
  if (vKind < 0.5) { a = pow(sat(1.0 - r), 1.5) * (0.45 + 0.9 * fbm(vC * 1.7 + vCol.a * 3.0 + vKind)); a *= sat((sceneZ - vZ) * 3.0) * sat((vZ - 0.35) * 2.0); }      // a puff
  else if (vKind > 1.5) { float an = atan(vC.y, vC.x), ray = 0.55 + 0.45 * cos(an * 7.0 + sin(an * 3.0) * 1.3); a = sat(1.0 - r / ray); a = a * a * 0.8 + 0.7 * pow(sat(1.0 - r * 2.2), 2.0); o = vec4(vCol.rgb * a * vCol.a, 0.0); return; }      // a flash: it only adds light
  else a = smoothstep(1.0, 0.30, r);                                                          // a drop or a grain: round, soft at the rim
  vec3 lit = vCol.rgb * vLit; if (vKind > 0.5) lit = lit * (0.55 + 0.6 * sat(0.6 + vC.y * 0.5 - vC.x * 0.3)) + vLit * 0.05 * smoothstep(0.35, 0.0, length(vC - vec2(-0.25, 0.35)));      // wet things catch a point of light
  o = vec4(lit, 1.0) * sat(a * vCol.a);
}
