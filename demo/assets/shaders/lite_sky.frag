// The sky. At night: glow over the horizon, dust above the lot, stars. With the sun up: blue above, bright at the horizon, thin high cloud.
in highp vec3 vRay; layout(location=0) out vec4 o; uniform mediump sampler2D uNoise; uniform highp float uStars, uTime;
#include "lite_surface.glsl"
void main() {
  highp vec3 d = normalize(vRay); highp float up = d.y;
#ifdef SUN
  vec3 c = skyAt(d, 0.0); highp float s = max(dot(d, uSun.xyz), 0.0);
  if (up > 0.0) { // thin cloud that the sun shines through
    highp vec2 p = d.xz / (up + 0.16) * 0.85 + uTime * 0.0012; float n = textureLod(uNoise, p * vec2(0.225, 0.52) + textureLod(uNoise, p * 0.42, 0.0).y * 0.22, 0.0).x, m = textureLod(uNoise, p * 1.32, 0.0).y, k = smoothstep(0.44, 0.80, n * 0.84 + m * 0.16) * smoothstep(0.0, 0.10, up);
    c = mix(c, uSunCol * (0.20 + 0.45 * pow(s, 5.0)) + skyAt(normalize(vec3(d.x, 0.10, d.z)), 0.0) * 0.62, k * 0.72 * uMore.w);
  }
  c += uSunCol * (1.6 * pow(s, 1400.0) + 26.0 * smoothstep(0.99988, 0.99994, s));
#else
  highp float az = atan(d.x, d.z); vec3 c = skyAt(d, textureLod(uNoise, vec2(az * 0.31831 + uTime * 0.0005, up * 0.9 - uTime * 0.0003), 0.0).x);
  if (up > 0.02 && uStars > 0.0) { highp float high = asin(up); highp vec2 q = vec2(az * cos(high), high) * 95.0, id = floor(q); highp float h = hash12(id); if (h > 0.90) { vec2 f = fract(q) - 0.5 - (vec2(hash12(id + 7.0), hash12(id + 13.0)) - 0.5) * 0.7; float m = (h - 0.90) * 10.0, m2 = m * m; c += vec3(0.9, 0.95, 1.1) * (exp(-dot(f, f) * 200.0) * (0.03 + 0.55 * m2 * m2 * m) * smoothstep(0.02, 0.25, up) * uStars * (0.85 + 0.15 * sin(uTime * (2.0 + h * 5.0) + h * 90.0))); } }
#endif
#ifndef SUN
  if (uMore.z > 0.0) { // the moon itself, where a place says it stands: half a degree wide, with its seas and a little light around it
    highp vec3 z = normalize(uMoonDir), x = normalize(cross(vec3(0.0, 1.0, 0.0), z)); highp vec2 q = vec2(dot(d, x), dot(d, cross(z, x))) / 0.0052; highp float r = length(q);
    if (dot(d, z) > 0.0) c += vec3(0.95, 0.97, 1.0) * (uMore.z * (0.85 * (1.0 - smoothstep(0.92, 1.04, r)) * (1.0 - 0.45 * smoothstep(0.45, 0.62, textureLod(uNoise, q * 0.2 + 0.3, 0.0).x)) + 0.030 / (1.0 + r * r * 0.12) + 0.006 * exp(-r * 0.055)));
  }
#endif
  o = develop(c, 0.0); o.a = 0.0;
}
