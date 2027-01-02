// Blood and water in the air, see drop.glsl. Every headlight is worked out at the corners: there are never more than a few hundred of them.
#include "common.glsl"
#include "lights.glsl"
#define CORNERS
uniform float uExposure;
#include "drop.glsl"
uniform vec3 uEye;
void main() {
  place(uEye);
  for (int i = 0; i < uNumLights; i++) { float pw = uL0[i].w; if (pw <= 0.0) continue; vec3 d = gMiddle - uL0[i].xyz, q = toLight(i, d); float b = beam(q, uL2[i].w); if (b < 0.01) continue; float r2 = dot(d, d); shineOn(uL3[i].rgb * (pw * b / (r2 + 0.4) * shadowTap(i, q, vec2(0.0), 0.05)), -d / sqrt(r2)); }
  vec3 soft = vec3(0.012); if (uDay == 1) { shineOn(uSunCol * sunTap(gMiddle, vec2(0.0), sunSquare(gMiddle)), uSunDir); soft = mix(uHorizon, uTop, 0.5) * 0.35; } finish(soft);
}
