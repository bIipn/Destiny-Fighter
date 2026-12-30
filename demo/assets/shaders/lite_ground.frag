// Pale crushed rock under twenty pairs of headlights. How much of each lamp gets to each spot is ready in a stack of small maps (one lamp per channel), so all of them cost six reads.
#include "lite_common.glsl"
#define LOT 14.0
in vec3 vN; in vec4 vT; in vec2 vUv; in float vShade; in vec4 vP; in vec3 vGlow; flat in vec3 vPaint; layout(location=0) out vec4 o;
uniform sampler2D uAlb, uNrm, uMarks, uNoise, uLoss; uniform mediump sampler2DArray uMask;
uniform int uLayers; uniform vec4 uLx[6], uLy[6], uLz[6], uLp[6], uLr[6], uLg[6], uLb[6];         // four lamps at a time: where, how strong, colour
uniform vec4 uSoft[2], uSoftCol[2];                                                              // the film crew's two soft lamps: position and power; colour
uniform vec4 uLossAt, uFeet[2]; uniform float uKind, uBump, uRough;                              // uLossAt: middle and size of the fighters' shadow map. uKind: 0 ground, 1 loose stones, 2 tyre tracks
void main() {
  vec3 P = vP.xyz, V = normalize(uEye - P); vec4 t = texture(uAlb, vUv), q = texture(uNrm, vUv), nz = texture(uNoise, P.xz * 0.055 + 0.31); vec3 al = t.rgb * vPaint; float rough = q.z, ao = q.w, wet = 0.0, scuff = 0.0; vec2 xy = q.xy * 2.0 - 1.0;
  if (uKind < 0.5) {
    // the same stones laid twice at different sizes and turns, so that no pattern repeats; then scuffs and blood
    vec2 uv2 = mat2(0.788, 0.616, -0.616, 0.788) * vUv * 0.63 + 0.37; vec4 a2 = texture(uAlb, uv2), q2 = texture(uNrm, uv2); vec2 n2 = mat2(0.788, -0.616, 0.616, 0.788) * (q2.xy * 2.0 - 1.0);
    float m = smoothstep(0.42, 0.58, texture(uNoise, P.xz * 0.11).z * 0.65 + ao * 0.35); al = mix(al, a2.rgb * vPaint, m); rough = mix(rough, q2.z, m); xy = mix(xy, n2, m); float ao1 = ao; ao = mix(ao, q2.w, m); al *= mix(0.72, 1.12, nz.x);
    vec2 g = P.xz / 10.0 + 0.5; vec4 d = texture(uMarks, g) * step(abs(P.x), 4.98) * step(abs(P.z), 4.98); scuff = d.g; al = mix(al, al * 1.16 + 0.012, scuff * 0.6); xy *= 1.0 - 0.45 * scuff; ao = mix(ao, 1.0, scuff * 0.4);
    float bl = smoothstep(0.25, 0.55, d.r + (ao1 - 0.5) * 0.25); al = mix(al, vec3(0.085, 0.006, 0.005), bl * 0.9); rough = mix(rough, 0.35, bl * 0.8); wet = bl * 0.6;
  }
  ao *= vShade; rough = max(rough * uRough, 0.2);
  vec3 n = normalize(vN), tt = normalize(vT.xyz - n * dot(vT.xyz, n) + 1e-5), b = cross(n, tt) * vT.w; n = normalize(tt * xy.x * uBump - b * xy.y * uBump + n * sqrt(max(1.0 - dot(xy, xy), 0.05)));
  vec3 sum = vec3(0.0), D = vec3(0.0); float flatE = 1e-4, all = 1e-4; vec2 g = P.xz / (2.0 * LOT) + 0.5; vec2 edge = smoothstep(vec2(LOT), vec2(LOT - 2.5), abs(P.xz)); float inside = edge.x * edge.y;
  if (inside > 0.0) for (int k = 0; k < uLayers; k++) {
    vec4 m = texture(uMask, vec3(g, float(k))); m *= m; vec4 dx = uLx[k] - P.x, dy = uLy[k] - P.y, dz = uLz[k] - P.z, r2 = dx * dx + dy * dy + dz * dz, inv = inversesqrt(r2), E = uLp[k] * m / (r2 + 0.4) * inv, nl = max(dx * n.x + dy * n.y + dz * n.z, vec4(0.0)) * E;
    sum += vec3(dot(nl, uLr[k]), dot(nl, uLg[k]), dot(nl, uLb[k])); flatE += dot(E, dy); D += vec3(dot(E, dx), dot(E, dy), dot(E, dz)); all += dot(E, r2 * inv);
  }
  sum *= inside; D *= inside;
  { // the fighters' own shadows: which part of the light they take away here. The further from the feet, the softer
    vec2 l = (P.xz - uLossAt.xy) / uLossAt.z; if (max(abs(l.x), abs(l.y)) < 0.5) {
      float far = min(min(length(P.xz - uFeet[0].xy), length(P.xz - uFeet[0].zw)), min(length(P.xz - uFeet[1].xy), length(P.xz - uFeet[1].zw))), lod = clamp(far * 1.15 - 0.1, 0.0, 3.2); vec4 s = textureLod(uLoss, l + 0.5, lod); vec2 rim = smoothstep(vec2(0.5), vec2(0.40), abs(l));
      float keep = 1.0 - sat(s.r * uLossAt.w / flatE) * rim.x * rim.y; sum *= keep; D *= keep; float touch = 1.0 - 0.75 * textureLod(uLoss, l + 0.5, 1.0).a; ao *= touch; sum *= 0.35 + 0.65 * touch; }
  }
  for (int i = 0; i < 2; i++) if (uSoft[i].w > 0.0) { vec3 d = uSoft[i].xyz - P; float r2 = dot(d, d); vec3 L = d * inversesqrt(r2); float E = uSoft[i].w / (r2 + 0.4); sum += uSoftCol[i].rgb * E * max(dot(n, L), 0.0); D += L * E * 0.5; }
  // one shine for all lamps together, from where most of the light comes
  float dl = length(D), a = rough * rough, nv = max(dot(n, V), 0.03); vec3 L = D / max(dl, 1e-4), H = normalize(L + V); float n2 = max(dot(n, L), 0.0), f5 = 1.0 - max(dot(V, H), 0.0); f5 *= f5 * f5 * f5 * f5;
  float s = (0.04 + 0.96 * f5) * min(ggxD(max(dot(n, H), 0.0), a) * smithV(n2, nv, a), 8.0) + wet * (0.04 + 0.96 * f5) * min(ggxD(max(dot(n, H), 0.0), 0.05) * smithV(n2, nv, 0.05), 24.0);
  float ring = ringAt(P); vec3 up = uBounce * ring, c = al * (sum * mix(1.0, ao, 0.35) + (vGlow + ambient(n.y, up)) * ao) + s * n2 * dl * (PI * 0.5) * ao * vec3(1.0, 0.95, 0.88);
  o = develop(hazed(c, vP.w), vP.w); if (uKind > 1.5) o.a = t.a;
}
