// The ring of headlights, for vertex shaders. Each pickup is one light with two lamps.
#include "lite_beam.glsl"
uniform int uNumLights;
uniform vec4 uL0[MAX_LIGHTS];      // position between the lamps, power
uniform vec4 uL1[MAX_LIGHTS];      // direction, half the distance between the lamps
uniform vec4 uL2[MAX_LIGHTS];      // the light's right, beam width
uniform vec4 uL3[MAX_LIGHTS];      // colour
// Light of one lamp at a point, without shadows; L: the way to it
float reach(int i, vec3 P, out vec3 L) { vec3 d = P - uL0[i].xyz; float r2 = dot(d, d); L = -d * inversesqrt(r2); return uL0[i].w * beamAt(d, uL1[i].xyz, uL2[i].xyz, uL2[i].w) / (r2 + 0.4); }
