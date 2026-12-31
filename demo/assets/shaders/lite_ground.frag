// Pale crushed rock under twenty pairs of headlights. How much of each lamp gets to each spot is ready in a stack of small maps (one lamp per channel), so all of them cost six reads. Water stands in the low spots.
#include "lite_surface.glsl"
#include "lite_beam.glsl"
#define LOT 14.0
in vec3 vN; in vec4 vT; in vec2 vUv; in float vShade; in vec4 vP; in vec3 vGlow; flat in vec3 vPaint; layout(location=0) out vec4 o;
uniform sampler2D uAlb, uNrm, uMarks, uNoise, uLoss, uPuddles, uMirror; uniform mediump sampler2DArray uMask;
uniform int uLayers; uniform float uLayerAt[6]; uniform vec4 uLx[6], uLy[6], uLz[6], uLp[6], uLr[6], uLg[6], uLb[6], uLs[6];      // four lamps at a time: where, how strong, colour, and how much their shine matters from where the camera stands
uniform vec4 uLossAt, uFeet[2]; uniform float uKind, uBump;                                      // uLossAt: middle and size of the fighters' shadow map, the most light it can hold. uFeet: x, z of both feet of both men. uKind: 0 ground, 1 loose stones, 2 painted on the ground
uniform float uWet, uTime, uMirrorOn; uniform vec4 uMirrorUv; uniform vec2 uAcross, uAhead;       // uMirror: what the water mirrors, see lite_mirror.vert; uMirrorUv: from pixels to places in it, and how far it goes. uAcross, uAhead: the camera's right and forward on the ground
uniform int uShines; uniform vec4 uShineAt[12], uShineOf[12]; uniform vec3 uShineCol[12];           // single bulbs the water mirrors: where, and in which layer of the lamp maps; which channel there; colour and strength

float shine1(vec3 n, vec3 V, vec3 l, float nv, float a) { vec3 h = normalize(l + V); float nl = max(dot(n, l), 0.0); return min((0.04 + 0.96 * fifth(1.0 - max(dot(V, h), 0.0))) * ggxD(max(dot(n, h), 0.0), a) * smithV(nl, nv, a), 24.0) * nl * PI * 0.5; }
void main() {
  vec3 P = vP.xyz, V = normalize(uEye - P); vec4 t = texture(uAlb, vUv), q = texture(uNrm, vUv); vec3 al = t.rgb * vPaint; float rough = q.z, ao = q.w, ao1 = ao, pool = 0.0; vec2 xy = q.xy * 2.0 - 1.0;
  if (uKind != 1.0) {
    vec4 nz = texture(uNoise, P.xz * 0.055 + 0.31);
#ifndef PAINTED
    // the same stones laid twice at different sizes and turns, so that no pattern repeats; then scuffs and blood
    vec2 uv2 = mat2(0.788, 0.616, -0.616, 0.788) * vUv * 0.63 + 0.37; vec4 a2 = texture(uAlb, uv2), q2 = texture(uNrm, uv2); vec2 n2 = mat2(0.788, -0.616, 0.616, 0.788) * (q2.xy * 2.0 - 1.0);
    float m = smoothstep(0.42, 0.58, nz.z * 0.65 + ao * 0.35); al = mix(al, a2.rgb * vPaint, m); rough = mix(rough, q2.z, m); xy = mix(xy, n2, m); ao = mix(ao, q2.w, m); al *= mix(0.72, 1.12, nz.x);
    vec2 g = P.xz / 10.0 + 0.5; vec4 d = texture(uMarks, g) * step(abs(P.x), 4.98) * step(abs(P.z), 4.98); float scuff = d.g; al = mix(al, al * 1.16 + 0.012, scuff * 0.6); xy *= 1.0 - 0.45 * scuff; ao = mix(ao, 1.0, scuff * 0.4);
    float bl = smoothstep(0.25, 0.55, d.r + (ao1 - 0.5) * 0.25); al = mix(al, vec3(0.085, 0.006, 0.005), bl * 0.9); rough = mix(rough, 0.30, bl * 0.8);
#endif
    if (uWet > 0.0) { // water: stones stick out near the edge, and the ground around it is dark and damp
      float low = texture(uPuddles, P.xz / 32.0 + 0.5).r, level = mix(1.0, 0.56, uWet), damp_ = smoothstep(level - 0.30, level - 0.02, low + (nz.x - 0.5) * 0.16); pool = smoothstep(level, level + 0.035, low + (ao1 - 0.62) * 0.11 + (texture(uNoise, P.xz * 0.109).w - 0.5) * 0.045);
      al *= mix(1.0, 0.50, damp_); rough *= mix(1.0, 0.55, damp_); al = mix(al, al * vec3(0.42, 0.36, 0.30), pool); ao = mix(ao, 1.0, pool);
    }
  }
  ao *= vShade; rough = max(rough, 0.2);
  vec3 n = normalize(vN), tt = normalize(vT.xyz - n * dot(vT.xyz, n) + 1e-5), b = cross(n, tt) * vT.w; n = normalize(tt * xy.x * uBump - b * xy.y * uBump + n * sqrt(max(1.0 - dot(xy, xy), 0.05)));
  if (pool > 0.0) { vec2 rip = (textureLod(uNoise, P.xz * 0.625 + uTime * vec2(0.027, 0.019), 0.0).zy - 0.5) * 0.020 + (textureLod(uNoise, P.xz * 0.203 - uTime * vec2(0.005, 0.0066), 0.0).ww - 0.5) * vec2(0.006, -0.006); n = normalize(mix(n, vec3(rip.x, 1.0, rip.y), pool)); }
  // the ring of lamps: light on the stones, and the shine of those the camera looks toward
  vec3 sum = vec3(0.0), spec = vec3(0.0); float flatE = 1e-4, a = rough * rough, a2 = a * a, ka = a * 0.5, nv = max(dot(n, V), 0.03), gv = 0.25 * a2 / (PI * (nv * (1.0 - ka) + ka)), deep = 2.0 * ao * ao - 1.0; vec2 g = P.xz / (2.0 * LOT) + 0.5, edge = smoothstep(vec2(LOT), vec2(LOT - 2.5), abs(P.xz)); float inside = edge.x * edge.y;
  if (inside > 0.0) for (int k = 0; k < uLayers; k++) {
    vec4 m = textureLod(uMask, vec3(g, uLayerAt[k]), 0.0), dx = uLx[k] - P.x, dy = uLy[k] - P.y, dz = uLz[k] - P.z, r2 = dx * dx + dy * dy + dz * dz, ir = inversesqrt(r2), E = uLp[k] * m * m / (r2 + 0.4), nd = (dx * n.x + dy * n.y + dz * n.z) * ir, nl = max(nd, vec4(0.0)); flatE += dot(E, dy * ir);
    E *= nl * (0.15 + 0.85 * clamp(abs(nd) + deep, 0.0, 1.0)); sum += vec3(dot(E, uLr[k]), dot(E, uLg[k]), dot(E, uLb[k]));
    if (uLs[k].x + uLs[k].y + uLs[k].z + uLs[k].w > 0.0) {
      vec4 hx = dx * ir + V.x, hy = dy * ir + V.y, hz = dz * ir + V.z, h2 = hx * hx + hy * hy + hz * hz, nh = hx * n.x + hy * n.y + hz * n.z, d = nh * nh / h2 * (a2 - 1.0) + 1.0, f = 1.0 - 0.5 * sqrt(h2), f2 = f * f;
      E *= uLs[k] * min((0.04 + 0.96 * f2 * f2 * f) * gv / (d * d * (nl * (1.0 - ka) + ka)), vec4(24.0)); spec += vec3(dot(E, uLr[k]), dot(E, uLg[k]), dot(E, uLb[k]));
    }
  }
  sum *= inside; spec *= inside * (1.0 - pool) * PI * 0.5; float shiny = mix(a, 0.035, pool), keep = 1.0;
  if (uSpotAt.w > 0.0) { vec3 l = normalize(uSpotAt.xyz - P); float E = spotAt(P), nl = dot(n, l), lit = 0.15 + 0.85 * sat(abs(nl) + deep); flatE += E * l.y; E *= lit; sum += uSpotCol * (E * max(nl, 0.0)); spec += uSpotCol * (E * shine1(n, V, l, nv, shiny)); }
  if (uSun.w > 0.5) { float nl = dot(n, uSun.xyz), s = nl > 0.0 ? sunAt(P + vec3(0.0, 0.02, 0.0)) * (0.15 + 0.85 * sat(nl + deep)) : 0.0; sum += uSunCol * (max(nl, 0.0) * s); if (s > 0.0) spec += uSunCol * (s * shine1(n, V, uSun.xyz, nv, shiny)); }
  { // the fighters' own shadows: which part of the light they take away here. The further from the feet, the softer
    vec2 l = (P.xz - uLossAt.xy) / uLossAt.z; if (max(abs(l.x), abs(l.y)) < 0.5) {
      float far = min(min(length(P.xz - uFeet[0].xy), length(P.xz - uFeet[0].zw)), min(length(P.xz - uFeet[1].xy), length(P.xz - uFeet[1].zw))), lod = clamp(far * 1.15 - 0.1, 0.0, 3.2); vec4 s = textureLod(uLoss, l + 0.5, lod); vec2 rim = smoothstep(vec2(0.5), vec2(0.40), abs(l));
      keep = 1.0 - sat(s.r * uLossAt.w / flatE) * rim.x * rim.y; float touch = 1.0 - 0.75 * textureLod(uLoss, l + 0.5, 1.0).a; sum *= keep * (0.35 + 0.65 * touch); spec *= keep; ao *= touch; }
  }
  float ring = ringAt(P); vec3 up = uBounce * ring, c = al * (sum + (vGlow + ambient(n.y, up)) * ao) + spec;
  if (uSun.w > 0.5) { float f = 1.0 - nv; f *= f; c += around(reflect(-V, n), up, ring, rough) * ((0.04 + max(0.96 - rough, 0.0) * f * f) * ao * (1.0 - pool)); }
  if (pool > 0.02) { // standing water: a mirror, more so toward the horizon. n is the slope of the ripples here
    vec3 R = reflect(-V, normalize(vec3(n.x * 0.55, 1.0, n.z * 0.55))); R.y = max(R.y, 0.01); vec2 u = gl_FragCoord.xy * uMirrorUv.xy + vec2(dot(n.xz, uAcross), dot(n.xz, uAhead)) * uMirrorUv.zw * 0.7; vec4 m = textureLod(uMirror, clamp(u, vec2(0.0), uMirrorUv.zw), 0.0); m.a *= uMirrorOn; float f = 1.0 - nv; f *= f; f = 0.09 + 0.91 * f * f; vec3 shine = vec3(0.0);
    for (int i = 0; i < uShines; i++) { vec3 l = uShineAt[i].xyz - P; float r2 = dot(l, l), got = shine1(n, V, l * inversesqrt(r2), nv, 0.035); if (got < 0.01) continue; if (uShineAt[i].w > -0.5) { float lit = dot(textureLod(uMask, vec3(g, uShineAt[i].w), 0.0), uShineOf[i]); got *= lit * lit * inside / (r2 + 0.4); } shine += uShineCol[i] * got; }
    c += (mix(skyAt(normalize(R), 0.5), m.rgb * m.rgb * 4.0, m.a) * f + shine * keep) * smoothstep(0.15, 0.7, pool);
  }
  o = develop(hazed(c, vP.w, V), vP.w);
#ifdef PAINTED
  o.a = t.a * (1.0 - pool);
#endif
}
