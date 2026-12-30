// The night sky: glow over the horizon, dust above the lot, stars.
in vec2 vUv; in vec3 vRay; layout(location=0) out vec4 o; uniform float uStars, uTime; uniform sampler2D uNoise;
#include "lite_common.glsl"
void main() {
  vec3 d = normalize(vRay); float up = d.y, low = max(up, 0.0), az = atan(d.x, d.z); vec3 c = mix(vec3(0.0070, 0.0078, 0.0115), vec3(0.0016, 0.0020, 0.0042), smoothstep(-0.02, 0.5, up)) + vec3(0.020, 0.012, 0.006) * exp(-low * 14.0);
  float fl = max(dot(normalize(vec3(d.x, d.y * 0.55, d.z)), normalize(vec3(uFlareDir.x, 0.02, uFlareDir.z))), 0.0); c += uFlareCol * (0.030 * pow(fl, 90.0) + 0.010 * pow(fl, 14.0)) * exp(-low * 5.0);
  float veil = texture(uNoise, vec2(az * 0.31831 + uTime * 0.0005, up * 0.9 - uTime * 0.0003)).x; c += (uBounce * 0.075 + uFlareCol * 0.0060 * (0.35 + 0.65 * fl)) * exp(-low * 3.4) * (0.25 + 1.5 * veil * veil); c += uMoon * (0.06 + 0.30 * exp(-low * 4.5));
  if (up > 0.02 && uStars > 0.0) { vec2 g = vec2(az, asin(up)) * 95.0; g.x *= cos(asin(up)); vec2 id = floor(g); float h = hash12(id); if (h > 0.90) { vec2 f = fract(g) - 0.5 - (vec2(hash12(id + 7.0), hash12(id + 13.0)) - 0.5) * 0.7; float m = pow((h - 0.90) * 10.0, 5.0); c += vec3(0.9, 0.95, 1.1) * exp(-dot(f, f) * 200.0) * (0.03 + 0.55 * m) * smoothstep(0.02, 0.25, up) * uStars * (0.85 + 0.15 * sin(uTime * (2.0 + h * 5.0) + h * 90.0)); } }
  o = develop(c, 1e6); o.a = 0.0;
}
