// A small picture of what glows: the brightest spots of the scene, and dust hanging in the strongest beams.
in vec2 vUv; in vec3 vRay; layout(location=0) out vec4 o; uniform sampler2D uTex, uNoise; uniform vec2 uPx, uUse; uniform float uDust, uTime; uniform int uNumBeams; uniform vec4 uB0[10], uB1[10], uB2[10], uB3[10];
#include "lite_common.glsl"
float beam(vec2 a, float width) { vec2 e = abs(a) / LAMP_TAN; float edge = (1.0 - smoothstep(0.8, 1.0, e.x)) * (1.0 - smoothstep(0.75, 1.0, e.y)); a.x /= width; float up = a.y > 0.0 ? 13.0 : 22.0; return (exp(-a.x * a.x * 3.4 - a.y * a.y * up) + 0.30 * exp(-a.x * a.x * 1.2 - a.y * a.y * 4.0)) * edge; }
float phase(float c) { float a = 1.3844 - 1.24 * c; return mix(0.34, 0.6156 / (a * sqrt(a)), 0.66) * 0.0796; }
void main() {
  vec2 uv = vUv * uUse; vec4 a = texture(uTex, uv + uPx * vec2(-1.0, -1.0)), b = texture(uTex, uv + uPx * vec2(1.0, -1.0)), c = texture(uTex, uv + uPx * vec2(-1.0, 1.0)), d = texture(uTex, uv + uPx * vec2(1.0, 1.0));
  vec3 m = 0.25 * (a.rgb * a.rgb + b.rgb * b.rgb + c.rgb * c.rgb + d.rgb * d.rgb); float l = max(m.r, max(m.g, m.b)); vec3 lit = m * smoothstep(0.45, 1.0, l) * 0.55;
  float z = 4.0 / max(0.25 * (a.a + b.a + c.a + d.a), 0.08) - 4.0, len = length(vRay), tMax = min(z * len, 30.0); vec3 D = vRay / len, sum = vec3(0.0);
  for (int i = 0; i < uNumBeams; i++) {
    vec3 L = uB0[i].xyz, f = uB1[i].xyz, r = uB2[i].xyz, u = cross(f, r); float delta = dot(L - uEye, D), h = max(length(uEye + D * delta - L), 0.05), t0 = atan(-delta / h), t1 = atan((tMax - delta) / h), s = 0.0;
    for (int k = 0; k < 4; k++) {
      float t = h * tan(mix(t0, t1, (float(k) + 0.5) * 0.25)); vec3 P = uEye + D * (delta + t), e = P - L; float qz = dot(e, f); if (qz < 0.05) continue; float r2 = dot(e, e);
      s += beam(vec2(dot(e, r), dot(e, u)) / qz, uB2[i].w) / (r2 + 0.4) * (h * h + t * t) * (0.10 + 0.90 * exp(-max(P.y, 0.0) * 1.15)) * phase(dot(e, -D) * inversesqrt(r2));
    }
    sum += uB3[i].rgb * uB0[i].w * s * 0.25 * (t1 - t0) / h;
  }
  float az = atan(D.x, D.z), n = texture(uNoise, vec2(az * 0.6366 + uTime * 0.004, D.y * 1.1 - uTime * 0.006)).x; sum *= uDust * (0.35 + 1.15 * n);
  o = vec4(sqrt(sat3(lit + film(sum * uExposure))), 1.0);
}
