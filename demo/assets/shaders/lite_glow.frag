// A small picture of what glows: the brightest spots of the scene, and dust hanging in the strongest beams.
in vec2 vUv; in vec3 vRay; layout(location=0) out vec4 o; uniform sampler2D uTex, uNoise; uniform vec2 uPx, uUse; uniform float uDust, uTime, uBright; uniform int uNumBeams; uniform vec4 uB0[10], uB1[10], uB2[10], uB3[10];
#include "lite_surface.glsl"
#include "lite_beam.glsl"
float phase(float c) { float a = 1.3844 - 1.24 * c; return mix(0.34, 0.6156 / (a * sqrt(a)), 0.66) * 0.0796; }
// The spotlight: where the view ray goes in and out of its cone, and five looks in between. Held back when it shines at the camera, or it would hide the fight
float cone(vec3 D, float tMax) {
  vec3 F = uSpotDir.xyz, e = uEye - uSpotAt.xyz; float w = uSpotDir.w, m = 1.0 + w * w, df = dot(D, F), ef = dot(e, F), A = 1.0 - m * df * df, B = dot(e, D) - m * ef * df, C = dot(e, e) - m * ef * ef, q = B * B - A * C, x0, x1, s = 0.0; if (q <= 0.0 || abs(A) < 1e-5) return 0.0; q = sqrt(q);
  if (A > 0.0) { x0 = (-B - q) / A; x1 = (-B + q) / A; if (ef + df * (x0 + x1) * 0.5 < 0.0) return 0.0; } else { float a = (-B - q) / A, b = (-B + q) / A; if (df > 0.0) { x0 = max(a, b); x1 = tMax; } else { x0 = 0.0; x1 = min(a, b); } }
  x0 = max(x0, 0.0); x1 = min(x1, tMax); if (x1 <= x0) return 0.0;
  for (int k = 0; k < 5; k++) { vec3 P = uEye + D * mix(x0, x1, (float(k) + 0.5) * 0.2), d = P - uSpotAt.xyz; float r2 = dot(d, d), z = dot(d, F); s += round_(sqrt(max(r2 - z * z, 0.0)) / max(z * w, 1e-3)) / (r2 + 0.6) * (0.35 + 0.65 * exp(-max(P.y, 0.0) * 1.15)) * (0.35 + 1.7 * smoothstep(0.30, 0.72, textureLod(uNoise, P.xz * 0.11 + P.y * 0.17 + uTime * 0.01, 0.0).y)) * min(phase(dot(d, -D) * inversesqrt(r2)), 0.055); }
  return s * (x1 - x0) * 0.2 * uSpotAt.w * 23.0;
}
void main() {
  vec2 uv = vUv * uUse; vec4 a = texture(uTex, uv + uPx * vec2(-1.0, -1.0)), b = texture(uTex, uv + uPx * vec2(1.0, -1.0)), c = texture(uTex, uv + uPx * vec2(-1.0, 1.0)), d = texture(uTex, uv + uPx * vec2(1.0, 1.0));
  vec3 m = 0.25 * (a.rgb * a.rgb + b.rgb * b.rgb + c.rgb * c.rgb + d.rgb * d.rgb); vec3 lit = uncurve(min(m, vec3(0.97))) * uBright;
  float z = 4.0 / max(0.25 * (a.a + b.a + c.a + d.a), 0.08) - 4.0, len = length(vRay), tMax = min(z * len, 30.0); vec3 D = vRay / len, sum = vec3(0.0);
  for (int i = 0; i < uNumBeams; i++) {
    vec3 L = uB0[i].xyz, f = uB1[i].xyz, r = uB2[i].xyz, u = cross(f, r); float delta = dot(L - uEye, D), h = max(length(uEye + D * delta - L), 0.05), t0 = atan(-delta / h), t1 = atan((tMax - delta) / h), s = 0.0;
    for (int k = 0; k < 4; k++) {
      float t = h * tan(mix(t0, t1, (float(k) + 0.5) * 0.25)); vec3 P = uEye + D * (delta + t), e = P - L; float qz = dot(e, f); if (qz < 0.05) continue; float r2 = dot(e, e);
      s += beam(vec2(dot(e, r), dot(e, u)) / qz, uB2[i].w) / (r2 + 0.4) * (h * h + t * t) * (0.10 + 0.90 * exp(-max(P.y, 0.0) * 1.15)) * phase(dot(e, -D) * inversesqrt(r2));
    }
    sum += uB3[i].rgb * uB0[i].w * s * 0.25 * (t1 - t0) / h;
  }
  if (uSun.w > 0.5) { // a low sun through the dust near the ground
    float k = 0.8 * D.y, e = exp(-0.8 * max(uEye.y, 0.0)), path = 0.12 * tMax + 0.88 * e * (abs(k) < 0.004 ? tMax : (1.0 - exp(-k * tMax)) / k); sum += uSunCol * (path * phase(dot(uSun.xyz, D)) * 0.45 * 0.40 * 3.2);
  }
  float az = atan(D.x, D.z), n = textureLod(uNoise, vec2(az * 0.6366 + uTime * 0.004, D.y * 1.1 - uTime * 0.006), 0.0).x; sum *= 0.25 + 2.0 * smoothstep(0.30, 0.76, n); if (uSpotAt.w > 0.0) sum += uSpotCol * cone(D, tMax); sum *= uDust;
  o = vec4(sqrt(sat3(lit + sum * uExposure)) + (ign(gl_FragCoord.xy) - 0.5) * 0.004, 1.0);
}
