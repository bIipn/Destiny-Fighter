// The dust that hangs in the headlight beams, as a small table: across and up the screen, and side by side for four distances. Haze is soft, so a few thousand spots do; lite_glow.frag reads them.
in vec2 vUv; in vec3 vRay; layout(location=0) out vec4 o;
#include "lite_common.glsl"
#include "lite_beam.glsl"
#include "lite_haze.glsl"
uniform highp vec3 uRayX, uRayY, uRayZ; uniform float uDust; uniform int uNumBeams; uniform vec4 uB0[10], uB1[10], uB2[10], uB3[10];      // the beams: place, power; direction; right, width; colour
void main() {
  float k = floor(vUv.x * 4.0); vec2 n = vec2(vUv.x * 4.0 - k, vUv.y) * 2.0 - 1.0; vec3 D = normalize(uRayX * n.x + uRayY * n.y + uRayZ), sum = vec3(0.0); float tMax = HAZE_FAR * (k + 1.0) * (k + 1.0) / 16.0;
  for (int i = 0; i < uNumBeams; i++) { // four looks at each beam, closer together where the light is strong
    vec3 L = uB0[i].xyz, f = uB1[i].xyz, r = uB2[i].xyz, u = cross(f, r), away = uEye - L; float delta = -dot(away, D); away += D * delta; float h = sqrt(dot(away, away) + 0.2), t0 = atan(-delta / h), t1 = atan((tMax - delta) / h), s = 0.0;
    for (int j = 0; j < 4; j++) {
      float t = h * tan(mix(t0, t1, (float(j) + 0.5) * 0.25)); vec3 P = uEye + D * (delta + t), e = P - L; float qz = dot(e, f); if (qz < 0.05) continue; float r2 = dot(e, e);
      s += beam(vec2(dot(e, r), dot(e, u)) / qz, uB2[i].w) / (r2 + 0.4) * (h * h + t * t) * (0.10 + 0.90 * exp(-max(P.y, 0.0) * 1.15)) * phase(dot(e, -D) * inversesqrt(r2));
    }
    sum += uB3[i].rgb * uB0[i].w * s * 0.25 * (t1 - t0) / h;
  }
  o = vec4(sqrt(sat3(sum * uDust)) + (ign(gl_FragCoord.xy) - 0.5) / 1023.0, 1.0);
}
