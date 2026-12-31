// A small picture of what glows: the brightest spots of the scene, and the dust that hangs in the light.
in highp vec2 vUv; in highp vec3 vRay; layout(location=0) out vec4 o;
#include "lite_surface.glsl"
#include "lite_beam.glsl"
#include "lite_haze.glsl"
uniform mediump sampler2D uTex, uNoise, uHaze; uniform highp vec2 uPx, uUse; uniform highp float uTime; uniform float uDust, uBright;      // uDust: how much dust, times the exposure
// The spotlight: where the view ray goes in and out of its cone, and five looks in between. Held back when it shines at the camera, or it would hide the fight
float cone(highp vec3 D, float tMax) {
  highp vec3 F = uSpotDir.xyz, e = uEye - uSpotAt.xyz; highp float w = uSpotDir.w, m = 1.0 + w * w, df = dot(D, F), ef = dot(e, F), A = 1.0 - m * df * df, B = dot(e, D) - m * ef * df, C = dot(e, e) - m * ef * ef, q = B * B - A * C, x0, x1, s = 0.0; if (q <= 0.0 || abs(A) < 1e-5) return 0.0; q = sqrt(q);
  if (A > 0.0) { x0 = (-B - q) / A; x1 = (-B + q) / A; if (ef + df * (x0 + x1) * 0.5 < 0.0) return 0.0; } else { highp float a = (-B - q) / A, b = (-B + q) / A; if (df > 0.0) { x0 = max(a, b); x1 = tMax; } else { x0 = 0.0; x1 = min(a, b); } }
  x0 = max(x0, 0.0); x1 = min(x1, tMax); if (x1 <= x0) return 0.0;
  for (int k = 0; k < 5; k++) { highp vec3 P = uEye + D * mix(x0, x1, (float(k) + 0.5) * 0.2), d = P - uSpotAt.xyz; highp float r2 = dot(d, d), z = dot(d, F); s += round_(sqrt(max(r2 - z * z, 0.0)) / max(z * w, 1e-3)) / (r2 + 0.6) * (0.35 + 0.65 * exp(-max(P.y, 0.0) * 1.15)) * (0.35 + 1.7 * smoothstep(0.30, 0.72, textureLod(uNoise, P.xz * 0.11 + P.y * 0.17 + uTime * 0.01, 0.0).y)) * min(phase(dot(d, -D) * inversesqrt(r2)), 0.055); }
  return s * (x1 - x0) * 0.2 * uSpotAt.w * 23.0;
}
void main() {
  highp vec2 uv = vUv * uUse; vec4 a = texture(uTex, uv + uPx * vec2(-1.0, -1.0)), b = texture(uTex, uv + uPx * vec2(1.0, -1.0)), c = texture(uTex, uv + uPx * vec2(-1.0, 1.0)), d = texture(uTex, uv + uPx * vec2(1.0, 1.0));
  vec3 m = 0.25 * (a.rgb * a.rgb + b.rgb * b.rgb + c.rgb * c.rgb + d.rgb * d.rgb); vec3 lit = uncurve(min(m, vec3(0.97))) * uBright;
  float z = 4.0 / max(0.25 * (a.a + b.a + c.a + d.a), 0.08) - 4.0, len = length(vRay), tMax = min(z * len, HAZE_FAR); highp vec3 D = vRay / len; vec3 air; if (D.y < 0.0) tMax = min(tMax, max(uEye.y, 0.0) / -D.y + 0.1);      // no dust under the ground
  { // what hangs in the beams between here and there: from a small table for four distances (lite_haze.frag)
    float k = 4.0 * sqrt(tMax / HAZE_FAR) - 1.0, i = clamp(floor(k), 0.0, 2.0), w = k - i; highp float x = clamp(vUv.x, 0.008, 0.992); vec3 p = textureLod(uHaze, vec2((i + x) * 0.25, vUv.y), 0.0).rgb, q = textureLod(uHaze, vec2((i + 1.0 + x) * 0.25, vUv.y), 0.0).rgb; p *= p; q *= q; air = w < 0.0 ? p * (1.0 + w) : mix(p, q, w);
  }
  if (uSun.w > 0.5) { // a low sun through the dust near the ground
    float k = 0.8 * D.y, e = exp(-0.8 * max(uEye.y, 0.0)), path = 0.12 * tMax + 0.88 * e * (abs(k) < 0.004 ? tMax : (1.0 - exp(-k * tMax)) / k); air += uSunCol * (path * phase(dot(uSun.xyz, D)) * 0.576 * uDust);
  }
  highp float az = atan(D.x, D.z); float n = textureLod(uNoise, vec2(az * 0.6366 + uTime * 0.004, D.y * 1.1 - uTime * 0.006), 0.0).x; air *= 0.25 + 2.0 * smoothstep(0.30, 0.76, n); if (uSpotAt.w > 0.0) air += uSpotCol * (cone(D, tMax) * uDust);
  o = vec4(sqrt(sat3(lit + air)) + (ign(gl_FragCoord.xy) - 0.5) * 0.004, 1.0);
}
