// Shadows thrown flat onto the ground by a lamp: every body or truck is pressed onto the ground along the lamp's rays.
// STILL: everything that never moves, each lamp made of many small spots. CROWD: people further away, one instance per person, lamp and bulb. CLOSE: the fighters, every picture. DOWN: straight down, for the dark under the shoes.
#include "common.glsl"
uniform vec4 uArea;                                 // middle x, z of the map, 1 / half its size, how much nearer each shadow is than the one before (STEP16 in lite_ground.cpp)
uniform vec4 uBulb[8]; uniform vec4 uBulbR[8];      // the lamps: position, half the distance between the two bulbs; right, beam width
flat out int vLamp; flat out vec4 vL; out float vHigh;          // vL: the bulb, and which part of its lamp's light it gives
#ifdef STILL
layout(location=0) in vec4 aPos;                    // and the number of the lamp that belongs to it: a truck does not block its own headlights
uniform float uOwner[4]; uniform int uSpots;
#else
#include "lite_people.glsl"
layout(location=0) in vec3 aPos; layout(location=4) in uvec4 aJoints; layout(location=5) in vec4 aWeights;
#ifdef CROWD
layout(location=6) in vec4 aCol; layout(location=8) in vec4 iWho; uniform vec3 uPosK, uPosB;      // iWho: row, lamp (0 or 1), side (-1 or 1)
#else
layout(location=6) in uvec4 aWho; uniform int uRows[4]; uniform vec3 uWhich[16];                  // which of the people close by, and how much of him shakes. uWhich: for each shadow its lamp, the side of the bulb, its part of the light
#endif
#endif
void main() {
  vec3 V, L = vec3(0.0, 1.0, 0.0); float before = 0.0, part = 1.0; vLamp = 0;
#ifdef STILL
  int lamp = gl_InstanceID / uSpots, spot = gl_InstanceID - lamp * uSpots, ring = spot / 2; float t = float(ring) * 2.39996, r = 0.13 * sqrt((float(ring) + 0.3) / (float(uSpots) * 0.5));
  L = uBulb[lamp].xyz + uBulbR[lamp].xyz * (((spot & 1) == 0 ? -1.0 : 1.0) * uBulb[lamp].w + cos(t) * r) + vec3(0.0, sin(t) * r, 0.0); V = abs(aPos.w - uOwner[lamp]) < 0.5 ? vec3(0.0, -1.0, 0.0) : aPos.xyz; vLamp = lamp; before = float(gl_InstanceID);
#else
#ifdef CROWD
  int row = int(iWho.x), lamp = int(iWho.y); vec4 p = vec4(aPos * uPosK + uPosB, 1.0); float shake = 1.0 - aCol.a; L = uBulb[lamp].xyz + uBulbR[lamp].xyz * iWho.z * uBulb[lamp].w; vLamp = lamp * 2 + (iWho.z > 0.0 ? 1 : 0);
#else
  int row = uRows[aWho.x]; vec4 p = vec4(aPos, 1.0); float shake = float(aWho.y) / 255.0;
#ifdef CLOSE
  vec3 one = uWhich[gl_InstanceID]; vLamp = int(one.x); part = one.z; before = float(gl_InstanceID); L = uBulb[vLamp].xyz + uBulbR[vLamp].xyz * one.y * uBulb[vLamp].w;
#endif
#endif
  vec4 r0, r1, r2; boneRows(row, aJoints, aWeights, r0, r1, r2); V = vec3(dot(r0, p), dot(r1, p), dot(r2, p)) + fact(1, row).xyz * shake;
#endif
  vHigh = V.y; vL = vec4(L, part);
#ifdef DOWN
  gl_Position = vec4((V.xz - uArea.xy) * uArea.z, 0.0, 1.0);
#else
  float h = L.y, w = h - max(V.y, 0.0); vec2 g = L.xz * w + (V.xz - L.xz) * h;      // where the ray through this corner meets the ground, times w
  gl_Position = vec4((g - uArea.xy * w) * uArea.z, w * (1.0 - (before + 1.0) * uArea.w), w);
#endif
}
