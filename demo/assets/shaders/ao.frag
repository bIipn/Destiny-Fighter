// Soft contact shade: how much of the sky each point can see.
in vec2 vUv; in vec3 vRay; layout(location=0) out vec4 o; uniform sampler2D uHalf; uniform vec3 uEye; uniform float uFrame, uRadius, uPixelScale; uniform int uSamples; uniform vec3 uRayX, uRayY, uRayZ;
#include "common.glsl"
vec3 posAt(vec2 uv, float z) { vec2 n = uv * 2.0 - 1.0; return (uRayX * n.x + uRayY * n.y + uRayZ) * z; }
void main() {
  vec4 h = texelFetch(uHalf, ivec2(gl_FragCoord.xy), 0); if (h.x > 60.0) { o = vec4(1.0); return; }
  vec3 P = posAt(vUv, h.x), N = octDecode(h.yz); float j = ignAt(gl_FragCoord.xy, uFrame), sum = 0.0; float r = clamp(uRadius * uPixelScale / h.x, 3.0, 90.0); vec2 px = 1.0 / vec2(textureSize(uHalf, 0));
  for (int i = 0; i < uSamples; i++) {
    float f = (float(i) + j) / float(uSamples), a = (float(i) * 2.39996 + j * 6.2832); vec2 uv = vUv + vec2(cos(a), sin(a)) * f * r * px; vec4 s = textureLod(uHalf, clamp(uv, vec2(0.001), vec2(0.999)), 0.0); vec3 v = posAt(uv, s.x) - P; float d2 = dot(v, v);
    sum += max(dot(v, N) - 0.008 * h.x * 0.15 - 0.004, 0.0) / (d2 + 0.003) * max(0.0, 1.0 - d2 / (uRadius * uRadius * 2.2)) * 0.35;
  }
  o = vec4(pow(sat(1.0 - sum * 1.9 / float(uSamples) * 1.0), 1.3), 0.0, 0.0, 1.0);
}
