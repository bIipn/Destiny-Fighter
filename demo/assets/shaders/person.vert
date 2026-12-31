#include "common.glsl"
#include "skin.glsl"
layout(location=0) in vec3 aPos; layout(location=1) in vec3 aNrm; layout(location=2) in vec4 aTan; layout(location=3) in vec2 aUv; layout(location=4) in uvec4 aJoints; layout(location=5) in vec4 aWeights; layout(location=6) in vec4 aCol; layout(location=7) in vec3 aFace; layout(location=12) in vec3 aFaceN;
layout(location=8) in vec4 iA;      // bone row now, bone row last frame, fade, scale
layout(location=9) in vec4 iB;      // tint, sweat
layout(location=10) in vec4 iC;     // jiggle offset, wound map (-1 none)
layout(location=11) in vec4 iD;     // dust on clothes, glow, unused, unused
uniform mat4 uVP, uVPNow, uVPPrev;
out vec3 vN; out vec4 vT; out vec2 vUv; out vec4 vCol; out vec4 vNow; out vec4 vPrev; out vec3 vP; out vec3 vBind; flat out vec4 vB; flat out vec4 vD; flat out float vFade; flat out float vWound;
void main() {
  vec4 r0, r1, r2; vec4 p = vec4(aPos + aFace, 1.0); vec3 jig = iC.xyz * (1.0 - aCol.a);
  boneRows(int(iA.x), aJoints, aWeights, r0, r1, r2); vec3 P = vec3(dot(r0, p), dot(r1, p), dot(r2, p)) + jig;
  mat3 R = mat3(vec3(r0.x, r1.x, r2.x), vec3(r0.y, r1.y, r2.y), vec3(r0.z, r1.z, r2.z)); vN = R * (aNrm + aFaceN); vT = vec4(R * aTan.xyz, aTan.w);
  boneRows(int(iA.y), aJoints, aWeights, r0, r1, r2); vec3 Q = vec3(dot(r0, p), dot(r1, p), dot(r2, p)) + jig;
  vUv = aUv; vCol = aCol; vP = P; vBind = aPos; vB = iB; vD = iD; vFade = iA.z; vWound = iC.w; vNow = uVPNow * vec4(P, 1.0); vPrev = uVPPrev * vec4(Q, 1.0); gl_Position = uVP * vec4(P, 1.0);
}
