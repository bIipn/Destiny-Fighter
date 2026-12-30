// The lot, the desert floor and the loose stones on it.
#include "lite_common.glsl"
layout(location=0) in vec3 aPos; layout(location=1) in vec4 aNrm; layout(location=2) in vec4 aTan; layout(location=3) in vec2 aUv; layout(location=4) in vec4 aCol; layout(location=5) in vec4 aPaint;
uniform mat4 uVP; uniform int uNumGlows; uniform vec4 uGlowPos[MAX_GLOWS]; uniform vec4 uGlowCol[MAX_GLOWS];
out vec3 vN; out vec4 vT; out vec2 vUv; out float vShade; out vec4 vP; out vec3 vGlow; flat out vec3 vPaint;
void main() {
  gl_Position = uVP * vec4(aPos, 1.0); vN = aNrm.xyz; vT = vec4(aTan.xyz, sign(aTan.w)); vUv = aUv; vP = vec4(aPos, gl_Position.w); vShade = aCol.r; vPaint = aPaint.rgb * aPaint.rgb * 2.0; vec3 sum = vec3(0.0), N = aNrm.xyz;
  for (int i = 0; i < uNumGlows; i++) { vec3 d = uGlowPos[i].xyz - aPos; float r2 = dot(d, d), R = uGlowPos[i].w; if (r2 > R * R) continue; float w = 1.0 - r2 / (R * R); sum += uGlowCol[i].rgb * w * w / (r2 + 0.25) * sat((dot(N, d) / sqrt(r2) + 0.25) / 1.25); }
  sum += uFlareCol * sat(dot(N, uFlareDir) * 0.8 + 0.2) * 0.05; float m = sat(dot(N, uMoonDir) * 0.8 + 0.2); vGlow = sum + uMoon * m * m;
}
