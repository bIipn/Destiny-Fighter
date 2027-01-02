// Pale crushed rock under twenty pairs of headlights. What they give each spot is ready in small pictures of the lot (lite_lot.frag). Water stands in the low spots.
#include "lite_surface.glsl"
#define LOT 14.0
in vec3 vN; in vec4 vT; in highp vec2 vUv; in float vShade; in highp vec4 vP; in vec3 vGlow; flat in vec3 vPaint; layout(location=0) out vec4 o;
uniform mediump sampler2D uAlb, uNrm, uMarks, uNoise, uLoss, uMirror, uLot, uWays, uRest;
uniform highp vec4 uLossAt, uMirrorUv; uniform float uKind, uBump, uWet, uTwice; uniform highp float uTime; uniform vec2 uAcross, uAhead;      // uTwice 0: its picture lies there once, paving or mats. uLossAt: middle and size of the fighters' shadow map. uKind: 0 ground, 1 loose stones, 2 painted on the ground. uMirrorUv: from pixels to places in what the water shows (lite_mirror.frag), and how far that goes. uAcross, uAhead: the camera's right and forward on the ground
void main() {
  highp vec2 at = vP.xz, g = at / (2.0 * LOT) + 0.5; vec3 V = normalize(uEye - vP.xyz); vec4 t = texture(uAlb, vUv), q = texture(uNrm, vUv, 0.6), rest = texture(uRest, g); vec3 al = t.rgb * vPaint; float ao = q.w, ao1 = ao, pool = 0.0, shiny = 1.0; vec2 xy = q.xy * 2.0 - 1.0;
  if (uKind != 1.0) {
    vec4 nz = texture(uNoise, at * 0.055 + 0.31);
#ifndef PAINTED
    // the same stones laid twice at different sizes and turns, so that no pattern repeats; then scuffs and blood
    highp vec2 uv2 = mat2(0.788, 0.616, -0.616, 0.788) * vUv * 0.63 + 0.37; vec4 a2 = texture(uAlb, uv2), q2 = texture(uNrm, uv2, 0.6); vec2 n2 = mat2(0.788, -0.616, 0.616, 0.788) * (q2.xy * 2.0 - 1.0);
    float m = uTwice * smoothstep(0.42, 0.58, nz.z * 0.65 + ao * 0.35); al = mix(al, a2.rgb * vPaint, m); xy = mix(xy, n2, m); ao = mix(ao, q2.w, m); al *= mix(0.72, 1.12, nz.x);
    vec4 d = texture(uMarks, at / 10.0 + 0.5) * step(max(abs(at.x), abs(at.y)), 4.98); al = mix(al, al * 1.16 + 0.012, d.g * 0.6); xy *= 1.0 - 0.45 * d.g; ao = mix(ao, 1.0, d.g * 0.4);
    float bl = smoothstep(0.04, 0.85, d.r + (ao1 - 0.5) * 0.25 * d.r); al = mix(al, vec3(0.17, 0.010, 0.008), bl * 0.90); xy *= 1.0 - 0.45 * bl; ao = mix(ao, 1.0, bl * 0.3); shiny = 1.0 - 0.70 * bl;      // blood soaks in from a soft edge: dark, the stones still show in it, and only a little shine
#endif
    if (uWet > 0.0) { // water: stones stick out near the edge, and the ground around it is dark and damp
      float level = mix(1.0, 0.56, uWet), damp_ = smoothstep(level - 0.30, level - 0.02, rest.z + (nz.x - 0.5) * 0.16); pool = smoothstep(level, level + 0.035, rest.z + (ao1 - 0.62) * 0.11 + (texture(uNoise, at * 0.109).w - 0.5) * 0.045);
      al *= mix(1.0, 0.50, damp_); shiny *= 1.0 + 1.2 * damp_; al = mix(al, al * vec3(0.42, 0.36, 0.30), pool); ao = mix(ao, 1.0, pool); xy *= 1.0 - pool; shiny *= 1.0 - pool;
    }
  }
  ao *= vShade; xy *= uBump * (1.0 - 0.5 * smoothstep(3.0, 14.0, vP.w)); vec3 n = normalize(vN), b = cross(n, vT.xyz) * vT.w; n = normalize(vT.xyz * xy.x - b * xy.y + n * sqrt(max(1.0 - dot(xy, xy), 0.05)));
  // the ring of lamps. e: how high they stand; a stone that leans toward them catches many times what level ground gets, one that leans away nothing
  vec3 sum = texture(uLot, g).rgb; sum *= sum * 16.0; vec4 w = texture(uWays, g) * 2.0 - 1.0; float e = max(rest.x * rest.x, 0.10), y = n.y * e, to = dot(n.xz, w.xy), line = 0.5 * (dot(n.xz, n.xz) + (n.x * n.x - n.z * n.z) * w.z + 2.0 * n.x * n.z * w.w);
  float lit = 0.5 * (y + to + sqrt(max(y * (y + 2.0 * to) + 0.85 * line, 0.0))); vec2 away = -normalize(V.xz + 1e-3); vec3 spec = sum * (rest.y * rest.y * 8.0 * shiny / max(luma(sum), 1e-3) * min(max(n.y * e + dot(n.xz, away), 0.0) / e, 1.9) * exp(-7.0 * dot(n.xz, n.xz))); sum *= lit * (0.15 + 0.85 * sat(lit + 2.0 * ao * ao - 1.0)) / e;
#ifdef SUN
  { float nl = dot(n, uSun.xyz), s = nl > 0.0 ? sunAt(vP.xyz + vec3(0.0, 0.02, 0.0)) * (0.15 + 0.85 * sat(nl + 2.0 * ao * ao - 1.0)) : 0.0, a = mix(0.45, 0.10, pool), nv = max(dot(n, V), 0.03); vec3 h = normalize(uSun.xyz + V); sum += uSunCol * (max(nl, 0.0) * s); spec += uSunCol * (s * nl * min((0.04 + 0.96 * fifth(1.0 - max(dot(V, h), 0.0))) * ggxD(max(dot(n, h), 0.0), a) * smithV(max(nl, 0.0), nv, a), 24.0) * PI * 0.5); }
#endif
  // the fighters: which part of the light they take away here, softer the further it falls, and the dark where they touch the ground
  float dry = 1.0; { highp vec2 l = (at - uLossAt.xy) / uLossAt.z; if (max(abs(l.x), abs(l.y)) < 0.5) {
    float near = textureLod(uLoss, l + 0.5, 4.0).a; vec4 gone = textureLod(uLoss, l + 0.5, mix(2.6, 0.5, sat(near * 3.0))); float touch = 1.0 - mix(0.92, 0.62, uSun.w) * sat(max(near * mix(4.4, 3.0, uSun.w), gone.a * 2.5 - 1.5)); vec2 rim = 1.0 - smoothstep(vec2(0.40), vec2(0.5), abs(l)); vec3 keep = 1.0 - gone.rgb * (rim.x * rim.y); keep *= keep;
    sum *= keep * touch; spec *= keep * touch; ao *= touch; dry = luma(keep); } }
  float ring = ringAt(vP.xyz); vec3 up = uBounce * ring, c = al * (sum + (vGlow + ambient(n.y, up)) * ao) + spec;
#ifdef SUN
  { float f = 1.0 - max(dot(n, V), 0.0); f *= f; c += around(2.0 * dot(n, V) * n.y - V.y, up, ring, 0.8) * ((0.04 + 0.16 * f * f) * ao * (1.0 - pool)); }
#endif
  if (pool > 0.02) { // standing water shows what is behind it, upside down and a little unsteady
    vec2 rip = (textureLod(uNoise, at * 0.625 + uTime * vec2(0.027, 0.019), 0.0).zy - 0.5) * 0.020 + (textureLod(uNoise, at * 0.203 - uTime * vec2(0.005, 0.0066), 0.0).ww - 0.5) * vec2(0.006, -0.006);
    vec3 m = textureLod(uMirror, clamp(gl_FragCoord.xy * uMirrorUv.xy + vec2(dot(rip, uAcross), dot(rip, uAhead)) * uMirrorUv.zw * 0.7, vec2(0.0), uMirrorUv.zw), 0.0).rgb; c += m * m * (4.0 * mix(1.0, dry, 0.5) * smoothstep(0.15, 0.7, pool));
  }
  o = develop(hazed(c, vP.w, V), vP.w);
#ifdef PAINTED
  o.a = t.a * (1.0 - pool);
#endif
}
