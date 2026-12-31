// Neon tubes and far lamps once more, straight into the small picture of what glows: in the big one they are held back, so that their colours do not burn out to white.
// Drawn a little thicker than they are, and that much weaker, so that no tube falls between two pixels.
#include "common.glsl"
layout(location=0) in vec3 aPos; layout(location=1) in vec4 aNrm; layout(location=3) in vec2 aUv; layout(location=5) in vec4 aPaint; layout(location=6) in vec4 aMisc; uniform mat4 uVP; uniform float uDot; out vec2 vUv; out float vZ; flat out vec4 vGlow;      // uDot: how wide a pixel of that picture is, one metre away
void main() {
  float e = (uVP * vec4(aPos, 1.0)).w * uDot * 0.6; gl_Position = uVP * vec4(aPos + aNrm.xyz * e, 1.0); vZ = gl_Position.w; vUv = aUv;
  vGlow = vec4(aPaint.rgb * aPaint.rgb * (aMisc.z * aMisc.z * 64.0 * 0.014 / (0.014 + max(e, 0.0))), floor(aMisc.x * 255.0 + 0.5));
}
