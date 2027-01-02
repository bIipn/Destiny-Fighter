// Neon tubes and far lamps once more, straight into the small picture of what glows: in the big one they are held back, so that their colours do not burn out to white.
// Drawn a little thicker than they are, and that much weaker, so that no tube falls between two pixels.
#include "common.glsl"
#include "wind.glsl"
layout(location=0) in vec3 aPos; layout(location=1) in vec4 aNrm; layout(location=3) in vec2 aUv; layout(location=4) in vec4 aCol; layout(location=5) in vec4 aPaint; layout(location=6) in vec4 aMisc; uniform mat4 uVP; uniform vec4 uRow[3]; uniform float uDot, uTime, uShine; out vec2 vUv; out float vZ; flat out vec4 vGlow;      // uDot: how wide a pixel of that picture is, one metre away
void main() {
  vec4 p = vec4(aPos, 1.0); vec3 P = vec3(dot(uRow[0], p), dot(uRow[1], p), dot(uRow[2], p)), N = normalize(vec3(dot(uRow[0].xyz, aNrm.xyz), dot(uRow[1].xyz, aNrm.xyz), dot(uRow[2].xyz, aNrm.xyz))); P += wind(P, aCol.b, uTime);
  float e = (uVP * vec4(P, 1.0)).w * uDot * 0.6; gl_Position = uVP * vec4(P + N * e, 1.0); vZ = gl_Position.w; vUv = aUv;
  vGlow = vec4(aPaint.rgb * aPaint.rgb * (aMisc.z * aMisc.z * 64.0 * uShine * 0.014 / (0.014 + max(e, 0.0))), floor(aMisc.x * 255.0 + 0.5));
}
