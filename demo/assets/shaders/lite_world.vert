// Trucks, icehouse, brush and everything else that is not a person or the ground. All of it is one big mesh that already knows its colours; lit at the corners.
#include "lite_common.glsl"
#include "lite_lamps.glsl"
#include "lite_glows.glsl"
layout(location=0) in vec3 aPos; layout(location=1) in vec4 aNrm; layout(location=2) in vec4 aTan; layout(location=3) in vec2 aUv; layout(location=4) in vec4 aCol; layout(location=5) in vec4 aPaint; layout(location=6) in vec4 aMisc;      // aCol: baked shade, clean, -, how much of a moving thing's tint applies. aPaint: colour (square root of a half). aMisc: layer, kind (0 plain, 1 glass, 2 lit), glow
uniform mat4 uVP; uniform vec4 uRow[3], uTint;      // where it is; tint and glow of a moving thing
uniform int uNumNear; uniform int uNear[8]; uniform float uNearK[8];      // the lamps that count here, and how much
out vec3 vN; out vec4 vT; out vec2 vUv; out vec4 vCol; out vec4 vP; out vec4 vLight; out vec4 vToward; flat out vec4 vPaint; flat out vec4 vMisc;
void main() {
  vec4 p = vec4(aPos, 1.0); vec3 P = vec3(dot(uRow[0], p), dot(uRow[1], p), dot(uRow[2], p)), N = normalize(vec3(dot(uRow[0].xyz, aNrm.xyz), dot(uRow[1].xyz, aNrm.xyz), dot(uRow[2].xyz, aNrm.xyz)));
  gl_Position = uVP * vec4(P, 1.0); vN = N; vT = vec4(dot(uRow[0].xyz, aTan.xyz), dot(uRow[1].xyz, aTan.xyz), dot(uRow[2].xyz, aTan.xyz), sign(aTan.w)); vUv = aUv; vP = vec4(P, gl_Position.w);
  float dust = (1.0 - aCol.g) * (0.75 + 0.5 * vnoise(P.xy * 3.1 + P.zz * 2.3)); float ring = exp(-dot(P.xz, P.xz) * 0.012); vCol = vec4(aCol.r, sat(dust), ring, ring * exp(-max(P.y, 0.0) * 0.35));      // the last two: how near to the middle of the ring, and what the pale ground throws up there
  vec3 paint = aPaint.rgb * aPaint.rgb * 2.0 * mix(vec3(1.0), uTint.rgb, aCol.a); vMisc = vec4(floor(aMisc.xy * 255.0 + 0.5), aMisc.z * aMisc.z * 32.0 * uTint.w, 0.0); vPaint = vec4(paint, 1.0);
  vec3 sum = vec3(0.0), D = vec3(0.0), V = normalize(uEye - P); float face = dot(N, V) < 0.0 ? -1.0 : 1.0; N *= face;
  for (int k = 0; k < uNumNear; k++) { int i = uNear[k]; vec3 L; float E = reach(i, P, L) * uNearK[k], nl = max(dot(N, L), 0.0); vec3 C = uL3[i].rgb * E; sum += C * nl; D += L * E; }
  sum += smallLights(P, N);
  float dl = length(D); vToward = vec4(D / max(dl, 1e-4), dl); vLight = vec4(sum, 0.0);
}
