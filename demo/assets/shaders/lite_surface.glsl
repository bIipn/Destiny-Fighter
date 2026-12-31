// For everything that puts colour on the screen: film curve, haze, shine, sun, and the light that comes from all around.
// SUN: the same for sunset and day. It is a shader of its own (see Shaders in lite_parts.h), so that the night does not have to carry it along.
#include "lite_common.glsl"
precision mediump float;                                        // from here on: places in the world and very fine sums say highp
#define sat(x) clamp(x, 0.0, 1.0)
#define sat3(x) clamp(x, 0.0, 1.0)
#define luma(c) dot(c, vec3(0.2126, 0.7152, 0.0722))
vec3 film(vec3 c) {
  c = mat3(0.59719, 0.07600, 0.02840, 0.35458, 0.90834, 0.13383, 0.04823, 0.01566, 0.83777) * clamp(c, 0.0, 60.0); c = curve(c);
  return sat(mat3(1.60475, -0.10208, -0.00327, -0.53108, 1.10813, -0.07276, -0.07367, -0.00605, 1.07602) * c);
}
// What every surface writes: the finished colour as a square root, so eight bits are enough, and how far away it is (1 at the eye, 0 for the sky).
vec4 develop(vec3 c, float z) { float grain = ign(gl_FragCoord.xy); return vec4(sqrt(film(c * uExposure)) + (grain - 0.5) * 0.0045, 1.0 / (1.0 + 0.25 * z)); }
float ggxD(highp float nh, float a) { highp float a2 = a * a, d = nh * nh * (a2 - 1.0) + 1.0; return a2 / (PI * d * d); }
float smithV(float nl, float nv, float a) { float k = a * 0.5; return 0.25 / ((nl * (1.0 - k) + k) * (nv * (1.0 - k) + k)); }
float fifth(float x) { float y = x * x; return y * y * x; }
// Air: things far away take on the colour of the sky behind them, warmer toward the sun. V: the way to the eye
vec3 hazed(vec3 c, float z, vec3 V) {
  vec3 air = uFar.rgb;
#ifdef SUN
  float s = max(-dot(V, uSun.xyz), 0.0); s *= s * s; air += uSunCol * (0.045 * s * s);
#endif
  return mix(air, c, exp(-z * uFar.w));
}
// Light that comes from everywhere. At night a dark sky above and what the pale gravel throws up from below (up), strongest inside the ring.
float ringAt(highp vec3 P) { return exp(-dot(P.xz, P.xz) * 0.012); }
#ifdef SUN
uniform highp sampler2DShadow uSunMap; uniform highp mat4 uSunVP;
// How much of the sun gets to P. away: how far off the surface to look, so that nothing shades itself
float sunAt(highp vec3 P) {
  highp vec3 q = (uSunVP * vec4(P, 1.0)).xyz; if (max(abs(q.x - 0.5), abs(q.y - 0.5)) > 0.497) return 1.0; const highp float d = 1.15 / 2048.0;
  return 0.25 * (textureLod(uSunMap, vec3(q.xy + vec2(-0.9, -0.4) * d, q.z), 0.0) + textureLod(uSunMap, vec3(q.xy + vec2(0.4, -0.9) * d, q.z), 0.0) + textureLod(uSunMap, vec3(q.xy + vec2(0.9, 0.4) * d, q.z), 0.0) + textureLod(uSunMap, vec3(q.xy + vec2(-0.4, 0.9) * d, q.z), 0.0));
}
vec3 ambient(float ny, vec3 up) { return mix(up + uUnder * 0.75, uSky + uOver, sat(ny * 0.5 + 0.5)) + up * 0.16; }
#else
vec3 ambient(float ny, vec3 up) { return mix(up, uSky, sat(ny * 0.5 + 0.5)) + up * 0.16; }
#endif
// What a shiny thing sees in a direction that goes up by y
vec3 around(float y, vec3 up, float ring, float rough) {
  vec3 c = mix(up * 1.1, uSky * 1.5 + uMoon * 0.35, smoothstep(-0.25, 0.35, y)) + uBounce * (ring * 0.5 * exp(-y * y * 30.0) * (1.0 - rough));
#ifdef SUN
  c += mix(uUnder, mix(uHorizon, uTop, 1.0 - exp(-max(y, 0.0) * 3.2)), smoothstep(-0.10, 0.10, y));
#endif
  return c;
}
// The sky without stars and clouds. veil: dust over the lot, 0 to 1
vec3 skyAt(vec3 d, float veil) {
  float low = max(d.y, 0.0);
#ifdef SUN
  float s = max(dot(d, uSun.xyz), 0.0), s3 = s * s * s; vec3 c = mix(uHorizon, uTop, 1.0 - exp(-low * 3.2)) + uSunCol * ((0.045 * s3 * s3 + 0.12 * pow(s, 48.0)) * exp(-low * 1.2)); return mix(c, uSunCol * (0.20 + 0.45 * s3 * s * s) + mix(uHorizon, uTop, 0.27) * 0.62, veil * 0.72);
#else
  vec3 c = mix(vec3(0.0070, 0.0078, 0.0115), vec3(0.0016, 0.0020, 0.0042), smoothstep(-0.02, 0.5, d.y)) + vec3(0.020, 0.012, 0.006) * exp(-low * 14.0);
  float fl = max(dot(normalize(vec3(d.x, d.y * 0.55, d.z)), normalize(vec3(uFlareDir.x, 0.02, uFlareDir.z))), 0.0), f2 = fl * fl, f4 = f2 * f2, f14 = f4 * f4 * f4 * f2; c += uFlareCol * ((0.030 * pow(fl, 90.0) + 0.010 * f14) * exp(-low * 5.0));
  return c + (uBounce * 0.075 + uFlareCol * 0.0060 * (0.35 + 0.65 * fl)) * (exp(-low * 3.4) * (0.25 + 1.5 * veil * veil)) + uMoon * (0.06 + 0.30 * exp(-low * 4.5));
#endif
}
