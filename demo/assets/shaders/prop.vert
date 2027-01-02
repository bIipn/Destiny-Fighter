#include "common.glsl"
#include "wind.glsl"
layout(location=0) in vec3 aPos; layout(location=1) in vec3 aNrm; layout(location=2) in vec4 aTan; layout(location=3) in vec2 aUv; layout(location=6) in vec4 aCol;
layout(location=8) in vec4 iR0; layout(location=9) in vec4 iR1; layout(location=10) in vec4 iR2;     // where it is, three rows
layout(location=11) in vec4 iTint;  // tint, fade
layout(location=12) in vec4 iMisc;  // glow, random, unused, unused
uniform mat4 uVP, uVPNow, uVPPrev; uniform float uTime, uBefore;      // uBefore: the time of the last picture
out vec3 vN; out vec4 vT; out vec2 vUv; out vec4 vCol; out vec4 vNow; out vec4 vPrev; out vec3 vP; flat out vec4 vTint; flat out vec4 vMisc;
void main() {
  vec4 p = vec4(aPos, 1.0); vec3 P = vec3(dot(iR0, p), dot(iR1, p), dot(iR2, p)), last = P + wind(P, aCol.a, uBefore); P += wind(P, aCol.a, uTime); vN = vec3(dot(iR0.xyz, aNrm), dot(iR1.xyz, aNrm), dot(iR2.xyz, aNrm)); vT = vec4(dot(iR0.xyz, aTan.xyz), dot(iR1.xyz, aTan.xyz), dot(iR2.xyz, aTan.xyz), aTan.w);
  vUv = aUv; vCol = aCol; vP = P; vTint = iTint; vMisc = iMisc; vNow = uVPNow * vec4(P, 1.0); vPrev = uVPPrev * vec4(last, 1.0); gl_Position = uVP * vec4(P, 1.0);
}
