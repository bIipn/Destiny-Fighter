#include "common.glsl"
#include "gout.glsl"
in vec3 vN; in vec4 vT; in vec2 vUv; in vec4 vCol; in vec4 vNow; in vec4 vPrev; in vec3 vP; flat in vec4 vTint; flat in vec4 vMisc;
uniform sampler2D uAlb, uNrm, uOrm, uGround, uPuddles; uniform vec3 uTint, uEye, uGlow; uniform float uRough, uMetal, uTile, uBump, uCut, uFrame, uGlowK, uWet, uTime, uTwice, uThin; uniform int uKind;     // 0 plain, 1 ground, 2 glass, 3 lit, 4 painted: shown as it is. uTwice 0: a ground whose picture lies there once, paving or mats
void main() {
  if (vTint.a < 0.999 && ignAt(gl_FragCoord.xy, uFrame) > vTint.a) discard;
  vec2 uv = vUv * uTile; vec4 t = texture(uAlb, uv); if (uCut > 0.5 && t.a < (uCut > 1.5 ? 0.01 + 0.99 * ignAt(gl_FragCoord.xy, uFrame + 5.0) : 0.4)) discard;      // 2: a wire fence, haze. It stands in some of the pictures and not in others, and sTaa makes one veil of them
  vec3 orm = texture(uOrm, uv).rgb, tn = texture(uNrm, uv).xyz * 2.0 - 1.0; vec3 paint = mix(vec3(1.0), vTint.rgb, vCol.b), al = t.rgb * uTint * paint; float rough = orm.g * uRough, metal = orm.b * uMetal, ao = orm.r * vCol.r, wet = 0.0, pool = 0.0; int id = ID_PLAIN; float glow = 0.0;
  if (uKind == 1) {
    // Ground: the same stones laid twice at different sizes and turns so no pattern repeats, then ruts, scuffs and blood.
    vec2 uv2 = mat2(0.788, 0.616, -0.616, 0.788) * uv * 0.63 + 0.37; float m = uTwice * smoothstep(0.42, 0.58, vnoise(vP.xz * 0.9) * 0.65 + orm.r * 0.35); vec3 a2 = texture(uAlb, uv2).rgb * uTint * paint, o2_ = texture(uOrm, uv2).rgb, n2 = texture(uNrm, uv2).xyz * 2.0 - 1.0; n2.xy = mat2(0.788, -0.616, 0.616, 0.788) * n2.xy;
    al = mix(al, a2, m); rough = mix(rough, o2_.g * uRough, m); ao = mix(orm.r, o2_.r, m) * vCol.r; tn = normalize(mix(tn, n2, m));
    float big = fbm(vP.xz * 0.22 + 3.0); al *= mix(0.72, 1.12, big); vec2 g = vP.xz / 10.0 + 0.5;
    if (g.x > 0.0 && g.x < 1.0 && g.y > 0.0 && g.y < 1.0) {
      vec4 d = texture(uGround, g); float sc = d.g; al = mix(al, al * 1.16 + 0.012, sc * 0.6); tn.xy *= 1.0 - 0.45 * sc; ao = mix(ao, 1.0, sc * 0.4);
      float bl = smoothstep(0.04, 0.85, d.r + (orm.r - 0.5) * 0.25 * d.r); al = mix(al, vec3(0.24, 0.014, 0.008), bl * 0.9); tn.xy *= 1.0 - 0.6 * bl; rough = mix(rough, 0.95, bl);      // it soaks into the gravel: a dark stain. Wet and smooth it threw the headlights back as white glitter
    }
    if (uWet > 0.0) {
      // Water: it stands in the low spots, stones stick out near the edge, and the ground around it is dark and damp.
      float low = texture(uPuddles, vP.xz / 32.0 + 0.5).r, level = mix(1.0, 0.56, uWet), damp_ = smoothstep(level - 0.30, level - 0.02, low + (big - 0.5) * 0.16); pool = smoothstep(level, level + 0.035, low + (orm.r - 0.62) * 0.11 + (vnoise(vP.xz * 7.0) - 0.5) * 0.045);
      al *= mix(1.0, 0.50, damp_); rough = mix(rough, rough * 0.55, damp_); al = mix(al, al * vec3(0.42, 0.36, 0.30), pool); rough = mix(rough, 0.05, pool); wet = max(wet, pool); ao = mix(ao, 1.0, pool);
    }
  }
  float dust = (1.0 - vCol.g) * (uKind == 1 ? 0.0 : 1.0); if (dust > 0.0) { dust *= 0.75 + 0.5 * fbm(vP.xy * 3.1 + vP.zz * 2.3); al = mix(al, vec3(0.44, 0.37, 0.28), sat(dust) * 0.85); rough = mix(rough, 0.95, sat(dust)); metal *= 1.0 - sat(dust); }
  if (vMisc.y > -100.0) { float full = 1.0 - smoothstep(-0.0008, 0.0008, vP.y - vMisc.y), froth = 1.0 - smoothstep(0.001, 0.007, abs(vP.y - vMisc.y - 0.003)); vec3 glass = mix(al * vec3(1.75, 1.95, 2.3), al * vec3(0.50, 0.42, 0.36), full); al = mix(al, mix(glass, vec3(0.50, 0.40, 0.24), froth * 0.5), step(0.60, vUv.y)); }      // a bottle: the glass is lighter where there is no beer behind it
  vec3 n = bumpNormal(vN, vT, tn, uBump); if (uThin < 0.5 && !gl_FrontFacing) n = -n;      // uThin: paper and leaves, light goes through them
  if (pool > 0.0) { vec2 w = vP.xz * 5.0 + uTime * vec2(0.22, 0.15), w2 = vP.xz * 13.0 - uTime * vec2(0.3, 0.42); vec2 rip = vec2(vnoise(w) - vnoise(w + vec2(0.35, 0.0)), vnoise(w) - vnoise(w + vec2(0.0, 0.35))) * 0.030 + vec2(vnoise(w2) - 0.5, vnoise(w2 + 9.0) - 0.5) * 0.006; n = normalize(mix(n, vec3(rip.x, 1.0, rip.y), pool)); }
  if (uKind == 2) { rough = 0.06; al *= 0.25; }
  if (uKind == 3) { id = ID_GLOW; al = uGlow * paint; float mx = max(max(al.r, al.g), max(al.b, 1e-3)); al /= mx; glow = uGlowK * mx * vMisc.x; if (glow < 0.05) { id = ID_PLAIN; al = t.rgb * 0.5; rough = 0.15; } else al *= t.rgb; }
  if (uKind == 4) { // how bright it is takes two steps: the coarse one that lamps have, and a fine one
    float k = uGlowK * max(max(uGlow.r, uGlow.g), uGlow.b); glow = exp2(ceil(log2(1.0 + k) * 25.5 - 0.01) / 25.5) - 1.0; writeSurface(t.rgb * uGlow * (uGlowK / max(k, 1e-5)), 1.0, n, 1.0, ID_GLOW, k / max(glow, 1e-5), 0.0, 1.0, glow, vNow, vPrev); return;
  }
  writeSurface(al, ao, n, rough, id, metal, wet, 0.0, glow, vNow, vPrev);
}
