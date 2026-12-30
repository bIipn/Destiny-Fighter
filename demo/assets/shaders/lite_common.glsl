// Shared by the phone renderer's shaders. The look (beam, film curve, sky) is the one of the big renderer; only the way it is worked out is cheaper.
#include "common.glsl"
#define LAMP_TAN vec2(1.28, 0.64)
uniform float uExposure; uniform vec3 uEye;
uniform vec3 uSky, uBounce, uFlareDir, uFlareCol, uMoon, uMoonDir;

vec3 film(vec3 c) {
  c = mat3(0.59719, 0.07600, 0.02840, 0.35458, 0.90834, 0.13383, 0.04823, 0.01566, 0.83777) * c; c = max(c, vec3(0.0)); c = (c * (c + 0.0245786) - 0.000090537) / (c * (0.983729 * c + 0.4329510) + 0.238081);
  return sat3(mat3(1.60475, -0.10208, -0.00327, -0.53108, 1.10813, -0.07276, -0.07367, -0.00605, 1.07602) * c);
}
// What every surface writes: the finished colour as a square root, so eight bits are enough, and how far away it is (1 at the eye, 0 for the sky).
vec4 develop(vec3 c, float z) { return vec4(sqrt(film(c * uExposure)) + (ign(gl_FragCoord.xy) - 0.5) * 0.0045, 1.0 / (1.0 + 0.25 * z)); }
vec3 hazed(vec3 c, float z) { return mix(vec3(0.006, 0.0065, 0.009) + uFlareCol * 0.004 + uMoon * 0.18, c, exp(-z * 0.0035)); }
float ggxD(float nh, float a) { float a2 = a * a, d = nh * nh * (a2 - 1.0) + 1.0; return a2 / (PI * d * d); }
float smithV(float nl, float nv, float a) { float k = a * 0.5; return 0.25 / ((nl * (1.0 - k) + k) * (nv * (1.0 - k) + k)); }
// Light that comes from everywhere: dark sky above, light thrown up by the pale gravel below, strongest inside the ring.
float ringAt(vec3 P) { return exp(-dot(P.xz, P.xz) * 0.012); }
vec3 ambient(float ny, vec3 up) { return mix(up, uSky, sat(ny * 0.5 + 0.5)) + up * 0.16; }
