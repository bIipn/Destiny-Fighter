// Dust hanging in the headlights. For every lamp, sample the view ray where that lamp matters most.
in vec2 vUv; in vec3 vRay; layout(location=0) out vec4 o; uniform sampler2D uHalf; uniform highp sampler3D uNoise; uniform vec3 uEye; uniform float uFrame, uTime, uDust; uniform int uSteps;
#include "common.glsl"
#include "lights.glsl"
float phase(float c) { float g = 0.62, a = 1.0 + g * g - 2.0 * g * c; float f = (1.0 - g * g) / (a * sqrt(a)); return mix(0.34, f, 0.66) * 0.0796; }
void main() {
  float len = length(vRay); vec3 D = vRay / len; float tMax = min(texelFetch(uHalf, ivec2(gl_FragCoord.xy), 0).x * len, 30.0), j = ignAt(gl_FragCoord.xy, uFrame); vec3 sum = vec3(0.0);
  for (int i = 0; i < uNumLights; i++) {
    float pw = uL0[i].w; if (pw <= 0.0) continue;
    vec3 L = uL0[i].xyz; float delta = dot(L - uEye, D), h = max(length(uEye + D * delta - L), 0.05), a = atan(-delta / h), b = atan((tMax - delta) / h); float s = 0.0;
    for (int k = 0; k < uSteps; k++) {
      float xi = (float(k) + fract(j + float(i) * 0.618)) / float(uSteps), t = h * tan(mix(a, b, xi)), x = delta + t; if (x < 0.0) continue;
      vec3 P = uEye + D * x, d = P - L; vec3 q = toLight(i, d); float bm = beam(q, uL2[i].w); if (bm < 0.004) continue;
      float r2 = dot(d, d); float inv = (b - a) * (h * h + t * t) / h; vec3 w = P * 0.35 + vec3(uTime * 0.05, -uTime * 0.012, uTime * 0.03); float n = textureLod(uNoise, w, 0.0).r * 0.65 + textureLod(uNoise, w * 3.1 + 0.4, 0.0).r * 0.35;
      float dens = (0.10 + 0.90 * exp(-max(P.y, 0.0) * 1.15)) * (0.10 + 2.3 * smoothstep(0.38, 0.84, n)); float c = dot(d, -D) / sqrt(r2);
      s += bm * pw / (r2 + 0.4) * inv * dens * phase(c) * shadowTap(i, q, vec2(0.0), 0.03);
    }
    sum += uL3[i].rgb * s / float(uSteps);
  }
  o = vec4(sum * uDust, 1.0);
}
