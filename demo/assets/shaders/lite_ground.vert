// The lot, the desert floor, the loose stones on it, and wear and tyre prints painted over it (PAINTED).
#include "lite_common.glsl"
#include "lite_lamps.glsl"
#include "lite_glows.glsl"
layout(location=0) in vec3 aPos; layout(location=1) in vec4 aNrm; layout(location=2) in vec4 aTan; layout(location=3) in vec2 aUv; layout(location=4) in vec4 aCol; layout(location=5) in vec4 aPaint; layout(location=9) in vec4 aGlow;
uniform mat4 uVP; uniform int uNumNear; uniform int uNear[4];      // the lamps without shadows: they are not in the lamp maps
out vec3 vN; out vec4 vT; out vec2 vUv; out float vShade; out vec4 vP; out vec3 vGlow; flat out vec3 vPaint;
void main() {
  gl_Position = uVP * vec4(aPos, 1.0); vN = aNrm.xyz; vT = vec4(aTan.xyz, sign(aTan.w)); vUv = aUv; vP = vec4(aPos, gl_Position.w); vShade = aCol.r; vPaint = aPaint.rgb * aPaint.rgb * 2.0;
  vGlow = smallLights(aPos, aNrm.xyz) + toldGlow(aGlow); for (int k = 0; k < uNumNear; k++) { vec3 L; float E = reach(uNear[k], aPos, L); vGlow += uL3[uNear[k]].rgb * E * max(dot(aNrm.xyz, L), 0.0); }
}
