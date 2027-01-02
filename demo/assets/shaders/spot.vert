// Drops that lie on the ground and on things: they only make darker what is there already. See splat.glsl.
#include "common.glsl"
#include "splat.glsl"
layout(location=0) in vec2 aCorner; layout(location=8) in vec4 iAt; layout(location=9) in vec4 iAlong; layout(location=10) in vec4 iAcross;      // where, and a number of its own; half its length, and how low it came in, 2 for a smear; half its width, and how much there is of it
uniform mat4 uVP; uniform float uLines; uniform vec3 uRing; out vec2 vP; flat out vec3 vWhat;      // uRing: how many there are, which place is next, how many places. The oldest fade before they are written over
void main() {
  float away = max(dot(vec4(uVP[0][3], uVP[1][3], uVP[2][3], uVP[3][3]), vec4(iAt.xyz, 1.0)), 0.05), px = 2.0 * away / (uLines * length(vec3(uVP[0][1], uVP[1][1], uVP[2][1]))), a = max(length(iAcross.xyz), 1e-5), b = max(length(iAlong.xyz), 1e-5), ga = max(0.6 * px / a, 1.0), gb = max(0.6 * px / b, 1.0);
  float age = uRing.y - 1.0 - float(gl_InstanceID); if (age < 0.0) age += uRing.z; vP = iAlong.w > 1.5 ? aCorner * 1.25 : splatCorner(aCorner, iAlong.w); vWhat = vec3(iAlong.w, iAt.w, iAcross.w / (ga * gb) * sat((uRing.z - age) / (0.15 * uRing.z))); gl_Position = uVP * vec4(iAt.xyz + iAcross.xyz * (vP.x * ga) + iAlong.xyz * (vP.y * gb), 1.0);
}
