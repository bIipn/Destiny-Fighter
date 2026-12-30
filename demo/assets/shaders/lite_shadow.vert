// Shadows thrown flat onto the ground by a lamp: every body or truck is pressed onto the ground along the lamp's rays. Three uses:
// CROWD: people (many lamps in one call, one instance per person, lamp and bulb). STILL: everything that never moves. CLOSE: the fighters, every picture. DOWN: straight down, for the dark under the shoes.
#include "common.glsl"
uniform vec4 uArea;                // middle x, z of the map, 1 / half its size, number of groups
#ifdef STILL
layout(location=0) in vec3 aPos; layout(location=1) in float aOwner;
uniform vec4 uBulb[8]; uniform vec4 uBulbR[8]; uniform float uOwner[8]; uniform int uSpots;      // the four lamps of this map (position, half gap; right), who they belong to, how many spots each lamp is made of
#else
#include "lite_people.glsl"
layout(location=0) in vec3 aPos; layout(location=4) in uvec4 aJoints; layout(location=5) in vec4 aWeights; layout(location=6) in vec4 aCol; uniform vec3 uPosK, uPosB;
#ifdef CROWD
layout(location=8) in vec4 iWho;   // row, lamp (0-3), side (-1, 1), group
uniform vec4 uBulb[8]; uniform vec4 uBulbR[8];
#else
uniform int uRow; uniform vec4 uBulb[8]; uniform vec4 uBulbR[8];
#endif
#endif
flat out int vLamp; out float vHigh; out vec3 vL;
void main() {
  vec3 V, L; float group = 0.0; vLamp = 0;
#ifdef STILL
  int lamp = gl_InstanceID / uSpots, spot = gl_InstanceID - lamp * uSpots; float t = float(spot / 2) * 2.39996, r = 0.13 * sqrt(float(spot / 2) + 0.3) / sqrt(float(uSpots) * 0.5); V = aPos; vLamp = lamp; group = float(gl_InstanceID);
  L = uBulb[lamp].xyz + uBulbR[lamp].xyz * (((spot & 1) == 0 ? -1.0 : 1.0) * uBulb[lamp].w + cos(t) * r) + vec3(0.0, sin(t) * r, 0.0); if (abs(aOwner - uOwner[lamp]) < 0.5) V = vec3(0.0, -1.0, 0.0);
#else
#ifdef CROWD
  int row = int(iWho.x); vLamp = int(iWho.y); group = iWho.w; L = uBulb[vLamp].xyz + uBulbR[vLamp].xyz * iWho.z * uBulb[vLamp].w;
#else
  int row = uRow; vLamp = gl_InstanceID / 2; group = float(gl_InstanceID); L = uBulb[vLamp].xyz + uBulbR[vLamp].xyz * ((gl_InstanceID & 1) == 0 ? -1.0 : 1.0) * uBulb[vLamp].w;
#endif
  vec4 r0, r1, r2, p = vec4(aPos * uPosK + uPosB, 1.0); boneRows(row, aJoints, aWeights, r0, r1, r2); V = vec3(dot(r0, p), dot(r1, p), dot(r2, p)) + fact(1, row).xyz * (1.0 - aCol.a);
#endif
  vHigh = V.y; vL = L;
#ifdef DOWN
  gl_Position = vec4((V.xz - uArea.xy) * uArea.z, 0.0, 1.0);
#else
  float h = L.y, w = h - max(V.y, 0.0); vec2 g = L.xz * w + (V.xz - L.xz) * h;      // where the ray through this corner meets the ground, times w
  gl_Position = vec4((g - uArea.xy * w) * uArea.z, w * (1.0 - 2.0 * (group + 1.0) / (uArea.w + 1.0)), w);
#endif
}
