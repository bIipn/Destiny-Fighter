// Blood and water in the air, see drop.glsl.
#include "lite_common.glsl"
#include "lite_lamps.glsl"
#define CORNERS
#include "drop.glsl"
void main() {
  place(uEye); vec3 L; for (int i = 0; i < uNumLights; i++) { float E = reach(i, gMiddle, L); if (E > 0.002) shineOn(uL3[i].rgb * E, L); }
  vec3 soft = vec3(0.012); if (uSun.w > 0.5) { shineOn(uSunCol, uSun.xyz); soft = mix(uHorizon, uTop, 0.5) * 0.35; } finish(soft);
}
