// The lot from above, once per picture: what all lamps together give each spot of the ground, past everything that stands in their way. The ground itself then gets by with three reads instead of looking at twenty lamps.
in highp vec2 vUv;
layout(location=0) out vec4 oLight;                             // light on level ground, as a square root of a sixteenth
layout(location=1) out vec4 oWays;                              // the side it comes from (x, z), and the line it comes along (the same at twice the angle), for stones that lean
layout(location=2) out vec4 oRest;                              // how high the lamps stand, how much of them the camera sees shining on level gravel, how low the ground lies (water stands in the low spots)
#include "lite_common.glsl"
precision mediump float;
#include "lite_beam.glsl"
uniform mediump sampler2DArray uMask; uniform mediump sampler2D uPuddles;
uniform int uLayers; uniform float uLayerAt[6]; uniform highp vec4 uLx[6], uLz[6]; uniform vec4 uLy[6], uLp[6], uLr[6], uLg[6], uLb[6], uLs[6];      // four lamps at a time: which map, where, how strong, colour, and how much their shine matters from where the camera stands
const float A = 0.40, A2 = A * A, KA = A * 0.5;                 // how rough gravel is
void main() {
  highp vec2 P = (vUv - 0.5) * 28.0; vec3 V = normalize(uEye - vec3(P.x, 0.0, P.y)), light = vec3(0.0); vec4 ways = vec4(0.0); float all = 1e-4, level = 1e-5, shine = 0.0, gv = 0.25 * A2 / (max(V.y, 0.03) * (1.0 - KA) + KA);
  for (int k = 0; k < uLayers; k++) {
    vec4 m = textureLod(uMask, vec3(vUv, uLayerAt[k]), 0.0), x = uLx[k] - P.x, z = uLz[k] - P.y, r2 = x * x + z * z + uLy[k] * uLy[k], ir = inversesqrt(r2), y = uLy[k] * ir, E = uLp[k] * m * m / (r2 + 0.4), F = E * y; x *= ir; z *= ir;
    light += vec3(dot(F, uLr[k]), dot(F, uLg[k]), dot(F, uLb[k])); level += F.x + F.y + F.z + F.w; all += dot(E, 1.0 - y * y); ways += vec4(dot(E, x), dot(E, z), dot(E, x * x - z * z), 2.0 * dot(E, x * z));
    vec4 hx = x + V.x, hy = y + V.y, hz = z + V.z, h2 = hx * hx + hy * hy + hz * hz, d = hy * hy / h2 * (A2 - 1.0) + 1.0, f = 1.0 - 0.5 * sqrt(h2), f2 = f * f; shine += dot(F * uLs[k], min((0.04 + 0.96 * f2 * f2 * f) * gv / (d * d * (y * (1.0 - KA) + KA)), vec4(24.0)));
  }
  vec2 edge = 1.0 - smoothstep(vec2(11.5), vec2(14.0), abs(P)); float inside = edge.x * edge.y; light *= inside; shine *= inside * 0.5;
  if (uSpotAt.w > 0.0) { highp vec3 at = vec3(P.x, 0.0, P.y); vec3 L = normalize(uSpotAt.xyz - at); float E = spotAt(at), F = E * L.y; light += uSpotCol * F; level += F; all += E * (1.0 - L.y * L.y); ways += E * vec4(L.x, L.z, L.x * L.x - L.z * L.z, 2.0 * L.x * L.z); }
  float grain = ign(gl_FragCoord.xy) - 0.5; oLight = vec4(sqrt(light / 16.0) + grain / 1023.0, 1.0); oWays = ways / all * 0.5 + 0.5 + grain / 255.0; oRest = vec4(sqrt(level / all), sqrt(shine / 8.0), texture(uPuddles, P / 32.0 + 0.5).r, 1.0) + grain / 255.0;
}
