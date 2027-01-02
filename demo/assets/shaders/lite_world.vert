// Trucks, icehouse, brush and everything else that is not a person or the ground. All of it is one big mesh that already knows its colours, and how much of the beams of the lamps around it gets to each corner; lit at the corners.
#include "lite_common.glsl"
#include "lite_lamps.glsl"
#include "lite_glows.glsl"
#include "wind.glsl"
layout(location=0) in vec3 aPos; layout(location=1) in vec4 aNrm; layout(location=2) in vec4 aTan; layout(location=3) in vec2 aUv; layout(location=4) in vec4 aCol; layout(location=5) in vec4 aPaint; layout(location=6) in vec4 aMisc; layout(location=7) in vec4 aBeamA; layout(location=8) in vec4 aBeamB; layout(location=9) in vec4 aGlow;      // aCol: baked shade, clean, how firmly it is held in the wind, how much of a moving thing's tint applies. aPaint: colour (square root of a half). aMisc: layer, kind (0 plain, 1 glass, 2 lit, 3 painted: as it is), glow. aBeam: how much of eight beams gets here (square root)
uniform float uTime; uniform mat4 uVP; uniform vec4 uRow[3], uTint;      // where it is; tint and glow of a moving thing
uniform vec4 uFixAt[8], uFixCol[8];                 // the eight lamps aBeam is about: where they are; colour and strength
uniform int uNumNear; uniform int uNear[8]; uniform float uNearK[8];      // other lamps that count here, and how much
out vec3 vN; out vec4 vT; out vec2 vUv; out vec4 vCol; out vec4 vP; out vec4 vLight; out vec4 vToward; flat out vec4 vPaint; flat out vec4 vMisc;
void main() {
  vec4 p = vec4(aPos, 1.0); vec3 P = vec3(dot(uRow[0], p), dot(uRow[1], p), dot(uRow[2], p)), N = normalize(vec3(dot(uRow[0].xyz, aNrm.xyz), dot(uRow[1].xyz, aNrm.xyz), dot(uRow[2].xyz, aNrm.xyz)));
  P += wind(P, aCol.b, uTime); gl_Position = uVP * vec4(P, 1.0); vN = N; vT = vec4(dot(uRow[0].xyz, aTan.xyz), dot(uRow[1].xyz, aTan.xyz), dot(uRow[2].xyz, aTan.xyz), sign(aTan.w)); vUv = aUv; vP = vec4(P, gl_Position.w);
  float ring = exp(-dot(P.xz, P.xz) * 0.012); vCol = vec4(aCol.r, 1.0 - aCol.g, ring, ring * exp(-max(P.y, 0.0) * 0.35));      // the last two: how near to the middle of the ring, and what the pale ground throws up there
  vec3 paint = aPaint.rgb * aPaint.rgb * 2.0 * mix(vec3(1.0), uTint.rgb, aCol.a); vMisc = vec4(floor(aMisc.xy * 255.0 + 0.5), aMisc.z * aMisc.z * 32.0 * uTint.w, 0.0); vPaint = vec4(paint, 1.0);
  vec3 sum = vec3(0.0), D = vec3(0.0), V = normalize(uEye - P); float face = vMisc.y < 3.5 && dot(N, V) < 0.0 ? -1.0 : 1.0; N *= face;      // 4: paper and leaves, light goes through them
#define FIX(k, b) { vec3 d = uFixAt[k].xyz - P; float r2 = dot(d, d), E = (b) * (b) / (r2 + 0.4); vec3 L = d * inversesqrt(r2); sum += uFixCol[k].rgb * (E * max(dot(N, L), 0.0)); D += L * (E * uFixCol[k].w); }
  FIX(0, aBeamA.x) FIX(1, aBeamA.y) FIX(2, aBeamA.z) FIX(3, aBeamA.w) FIX(4, aBeamB.x) FIX(5, aBeamB.y) FIX(6, aBeamB.z) FIX(7, aBeamB.w)
  for (int k = 0; k < uNumNear; k++) { int i = uNear[k]; vec3 L; float E = reach(i, P, L) * uNearK[k], nl = max(dot(N, L), 0.0); vec3 C = uL3[i].rgb * E; sum += C * nl; D += L * E; }
  sum += smallLights(P, N) + toldGlow(aGlow);
  float dl = length(D); vToward = vec4(D / max(dl, 1e-4), dl); vLight = vec4(sum, 0.0);
}
