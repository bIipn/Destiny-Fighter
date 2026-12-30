// Dust hanging in the headlights. For every lamp, sample the view ray where that lamp matters most.
in vec2 vUv; in vec3 vRay; layout(location=0) out vec4 o; uniform sampler2D uHalf; uniform highp sampler3D uNoise; uniform vec3 uEye; uniform float uFrame, uTime, uDust; uniform int uSteps;
#include "common.glsl"
#include "lights.glsl"
float phase(float c) { float g = 0.62, a = 1.0 + g * g - 2.0 * g * c; float f = (1.0 - g * g) / (a * sqrt(a)); return mix(0.34, f, 0.66) * 0.0796; }
// The spotlight is a thin cone: find where the view ray goes in and out of it, and look only there.
float cone(int i, vec3 D, float tMax, float j) {
  vec3 F = uL1[i].xyz, e = uEye - uL0[i].xyz; float w = -uL2[i].w, m = 1.0 + w * w, df = dot(D, F), ef = dot(e, F), A = 1.0 - m * df * df, B = dot(e, D) - m * ef * df, C = dot(e, e) - m * ef * ef, q = B * B - A * C, x0, x1; if (q <= 0.0 || abs(A) < 1e-5) return 0.0; q = sqrt(q);
  if (A > 0.0) { x0 = (-B - q) / A; x1 = (-B + q) / A; if (ef + df * (x0 + x1) * 0.5 < 0.0) return 0.0; } else { float a = (-B - q) / A, b = (-B + q) / A; if (df > 0.0) { x0 = max(a, b); x1 = tMax; } else { x0 = 0.0; x1 = min(a, b); } }
  x0 = max(x0, 0.0); x1 = min(x1, tMax); if (x1 <= x0) return 0.0; float s = 0.0; int n = uSteps + 2;
  for (int k = 0; k < n; k++) {
    vec3 P = uEye + D * mix(x0, x1, (float(k) + j) / float(n)), d = P - uL0[i].xyz, l = toLight(i, d), u = P * 0.55 + vec3(uTime * 0.05, -uTime * 0.012, uTime * 0.03); float r2 = dot(d, d);
    s += beam(l, uL2[i].w) / (r2 + 0.6) * (0.35 + 0.65 * exp(-max(P.y, 0.0) * 1.15)) * (0.35 + 1.7 * smoothstep(0.34, 0.86, textureLod(uNoise, u, 0.0).r)) * min(phase(dot(d, -D) / sqrt(r2)), 0.055) * shadowTap(i, l, vec2(0.0), 0.03);      // held back when it shines at the camera, or it would hide the fight
  }
  return s * (x1 - x0) / float(n) * uL0[i].w * 21.0;
}
void main() {
  float len = length(vRay); vec3 D = vRay / len; float tMax = min(texelFetch(uHalf, ivec2(gl_FragCoord.xy), 0).x * len, 30.0), j = ignAt(gl_FragCoord.xy, uFrame); vec3 sum = vec3(0.0);
  for (int i = 0; i < uNumLights; i++) {
    float pw = uL0[i].w; if (pw <= 0.0) continue; if (uL2[i].w < 0.0) { sum += uL3[i].rgb * cone(i, D, tMax, j); continue; }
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
  if (uDay == 1) {            // a low sun through the dust, with the shadows of everyone standing in it
    float n = float(uSteps * 3), s = 0.0; for (int k = 0; k < uSteps * 3; k++) { float x = tMax * (float(k) + j) / n; vec3 P = uEye + D * x, w = P * 0.35 + vec3(uTime * 0.05, -uTime * 0.012, uTime * 0.03); s += sunTap(P, vec2(0.0), sunSquare(P)) * (0.12 + 0.88 * exp(-max(P.y, 0.0) * 0.8)) * (0.25 + 1.6 * smoothstep(0.38, 0.84, textureLod(uNoise, w, 0.0).r)); }
    sum += uSunCol * (s * tMax / n * phase(dot(uSunDir, D)) * 0.45);
  }
  o = vec4(sum * uDust, 1.0);
}
