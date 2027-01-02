#include "common.glsl"
#include "splat.glsl"
in vec2 vP; flat in vec3 vWhat; layout(location=0) out vec4 o; uniform vec3 uStain;
void main() { float s = clamp(0.5 * (fwidth(vP.x) + fwidth(vP.y)), 0.01, 0.7), c = (vWhat.x > 1.5 ? smoothstep(-0.04, 0.26, smear(vP, vWhat.y)) * 0.70 : smoothstep(-s, s, splat(vP, vWhat.x, vWhat.y))) * vWhat.z; if (c < 0.01) discard; o = vec4(mix(vec3(1.0), uStain, c), 1.0); }
