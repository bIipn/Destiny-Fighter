#include "common.glsl"
#include "skin.glsl"
layout(location=0) in vec3 aPos; layout(location=4) in uvec4 aJoints; layout(location=5) in vec4 aWeights;
layout(location=8) in vec4 iA;      // bone row, light, shadow slot, unused
uniform vec4 uL0[MAX_LIGHTS], uL1[MAX_LIGHTS], uL2[MAX_LIGHTS]; uniform vec4 uShadowGrid, uShadowProj; uniform vec2 uShadowRange; out vec3 vEdge;
uniform int uDay; uniform mat4 uSunVP[2];      // by day: two squares seen from the sun, see lights.glsl
void main() {
  vec4 r0, r1, r2; vec4 p = vec4(aPos, 1.0); boneRows(int(iA.x), aJoints, aWeights, r0, r1, r2); int i = int(iA.y); vec3 P = vec3(dot(r0, p), dot(r1, p), dot(r2, p));
  if (uDay == 1) { gl_Position = uSunVP[i] * vec4(P, 1.0); vEdge = vec3((gl_Position.xy + vec2(i == 0 ? 0.5 : -0.5, 0.333333)) / vec2(0.5, 0.666667), 1.0); return; }
  vec3 d = P - uL0[i].xyz, f = uL1[i].xyz, r = uL2[i].xyz;
  vec3 q = vec3(dot(d, r), dot(d, cross(f, r)), dot(d, f)); float n = uShadowRange.x, F = uShadowRange.y; vec4 c = vec4(q.xy / (uL2[i].w < 0.0 ? vec2(-uL2[i].w * 1.2) : uShadowProj.xy), ((F + n) * q.z - 2.0 * F * n) / (F - n), q.z); vEdge = vec3(c.xy, c.w);
  vec2 tile = vec2(mod(iA.z, uShadowGrid.x), floor(iA.z / uShadowGrid.x + 0.001)); c.xy = c.xy * uShadowGrid.zw + ((tile * 2.0 + 1.0) * uShadowGrid.zw - 1.0) * c.w; gl_Position = c;
}
