// People. NEAR: the fighters and whoever stands close to the camera, lit per pixel. Otherwise the crowd, lit per corner, everyone of one model in one call.
#include "lite_common.glsl"
#include "lite_lamps.glsl"
#include "lite_people.glsl"
#ifdef NEAR
#define CORNERS
#include "wear.glsl"
#endif
layout(location=0) in vec3 aPos; layout(location=1) in vec4 aNrm; layout(location=2) in vec4 aTan; layout(location=3) in vec2 aUv; layout(location=4) in uvec4 aJoints; layout(location=5) in vec4 aWeights; layout(location=6) in vec4 aCol; layout(location=7) in vec3 aFace; layout(location=12) in vec3 aFaceN; layout(location=9) in float aPart;
uniform mat4 uVP; uniform vec3 uPosK, uPosB; uniform float uUvK; uniform int uRow;
out vec3 vN; out vec2 vUv; out vec4 vCol; out vec3 vAmb; out vec4 vP; flat out vec4 vTint;
#ifdef NEAR
uniform vec4 uPick[6];             // for the lamps that matter most to this person: number, how much gets past the crowd at the feet, the chest and the head
uniform vec3 uFace;                // the left eye of the resting body
out vec4 vT; out vec3 vBind; out vec4 vE0; out vec3 vE1; flat out vec4 vFacts;
#else
uniform float uLayer[12];         // which picture each material uses
out vec4 vLight; flat out float vLayer;
#endif
void main() {
  int row = uRow + gl_InstanceID; vec4 r0, r1, r2, p = vec4(aPos * uPosK + uPosB + aFace, 1.0), f0 = fact(0, row), f1 = fact(1, row), f2 = fact(2, row);
  boneRows(row, aJoints, aWeights, r0, r1, r2); vec3 P = vec3(dot(r0, p), dot(r1, p), dot(r2, p)) + f1.xyz * (1.0 - aCol.a), n0 = aNrm.xyz + aFaceN, N = normalize(vec3(dot(r0.xyz, n0), dot(r1.xyz, n0), dot(r2.xyz, n0)));
  gl_Position = uVP * vec4(P, 1.0); vN = N; vUv = aUv * uUvK; vP = vec4(P, gl_Position.w); vTint = f0;
  vAmb = max(vec3(dot(fact(3, row), vec4(1.0, N)), dot(fact(4, row), vec4(1.0, N)), dot(fact(5, row), vec4(1.0, N))), vec3(0.0));
  float ring = exp(-dot(P.xz, P.xz) * 0.012), up = ring * exp(-max(P.y, 0.0) * 0.35);      // how near to the middle of the ring, and what the pale ground throws up there
#ifdef NEAR
  vT = vec4(dot(r0.xyz, aTan.xyz), dot(r1.xyz, aTan.xyz), dot(r2.xyz, aTan.xyz), sign(aTan.w)); vBind = p.xyz; float ear = smoothstep(uFace.x + 0.030, uFace.x + 0.044, abs(p.x)) * (1.0 - smoothstep(0.045, 0.075, abs(p.y - uFace.y + 0.015))); vCol = vec4(aCol.r, up, aCol.b * (0.04 + 0.70 * ear), ring); vFacts = vec4(f1.w, f2.xyz);
  float E[6]; vec3 L; float h = P.y - f2.z, low = sat(h / 0.9), high = sat((h - 0.9) / 0.75);
  for (int i = 0; i < 6; i++) E[i] = uPick[i].x < 0.0 ? 0.0 : reach(int(uPick[i].x), P, L) * mix(mix(uPick[i].y, uPick[i].z, low), uPick[i].w, high);
  vE0 = vec4(E[0], E[1], E[2], E[3]); vE1 = vec3(E[4], E[5], drySpell(p.xyz, uFace.y));
#else
  int part = int(aPart + 0.5); vLayer = uLayer[part]; float low = sat(1.0 - p.y / 1.1); vCol = vec4(aCol.r, f2.x * sat(low * 0.8 + 0.35), up, f2.y);
  vec3 sum = vec3(0.0); float rim = 0.0;
  float h = P.y - f2.z, foot = sat(h / 0.9), head = sat((h - 0.9) / 0.75);
  for (int k = 0; k < 6; k++) { vec4 f = fact(6 + k, row); if (f.x < 0.0) break; int i = int(f.x); vec3 L = normalize(uL0[i].xyz - P); float E = mix(mix(f.y, f.z, foot), f.w, head), nl = dot(N, L); sum += uL3[i].rgb * (E * sat((nl + 0.18) / 1.39)); rim += E * sat(nl + 0.45); }
  vLight = vec4(sum, rim);
#endif
}
