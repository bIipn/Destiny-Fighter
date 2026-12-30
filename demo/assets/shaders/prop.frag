#include "common.glsl"
#include "gout.glsl"
in vec3 vN; in vec4 vT; in vec2 vUv; in vec4 vCol; in vec4 vNow; in vec4 vPrev; in vec3 vP; flat in vec4 vTint; flat in vec4 vMisc;
uniform sampler2D uAlb, uNrm, uOrm, uGround; uniform vec3 uTint, uEye, uGlow; uniform float uRough, uMetal, uTile, uBump, uCut, uFrame, uGlowK; uniform int uKind;     // 0 plain, 1 ground, 2 glass, 3 lit
void main() {
  if (vTint.a < 0.999 && ignAt(gl_FragCoord.xy, uFrame) > vTint.a) discard;
  vec2 uv = vUv * uTile; vec4 t = texture(uAlb, uv); if (uCut > 0.5 && t.a < 0.4) discard;
  vec3 orm = texture(uOrm, uv).rgb, tn = texture(uNrm, uv).xyz * 2.0 - 1.0; vec3 paint = mix(vec3(1.0), vTint.rgb, vCol.b), al = t.rgb * uTint * paint; float rough = orm.g * uRough, metal = orm.b * uMetal, ao = orm.r * vCol.r, wet = 0.0; int id = ID_PLAIN; float glow = 0.0;
  if (uKind == 1) {
    // Ground: the same stones laid twice at different sizes and turns so no pattern repeats, then ruts, scuffs and blood.
    vec2 uv2 = mat2(0.788, 0.616, -0.616, 0.788) * uv * 0.63 + 0.37; float m = smoothstep(0.42, 0.58, vnoise(vP.xz * 0.9) * 0.65 + orm.r * 0.35); vec3 a2 = texture(uAlb, uv2).rgb * uTint * vTint.rgb, o2_ = texture(uOrm, uv2).rgb, n2 = texture(uNrm, uv2).xyz * 2.0 - 1.0; n2.xy = mat2(0.788, -0.616, 0.616, 0.788) * n2.xy;
    al = mix(al, a2, m); rough = mix(rough, o2_.g * uRough, m); ao = mix(orm.r, o2_.r, m) * vCol.r; tn = normalize(mix(tn, n2, m));
    float big = fbm(vP.xz * 0.22 + 3.0); al *= mix(0.72, 1.12, big); vec2 g = vP.xz / 10.0 + 0.5;
    if (g.x > 0.0 && g.x < 1.0 && g.y > 0.0 && g.y < 1.0) {
      vec4 d = texture(uGround, g); float sc = d.g; al = mix(al, al * 1.16 + 0.012, sc * 0.6); tn.xy *= 1.0 - 0.45 * sc; ao = mix(ao, 1.0, sc * 0.4);
      float bl = smoothstep(0.25, 0.55, d.r + (orm.r - 0.5) * 0.25); al = mix(al, vec3(0.085, 0.006, 0.005), bl * 0.9); rough = mix(rough, 0.35, bl * 0.8); wet = bl * 0.6;
    }
  }
  float dust = (1.0 - vCol.g) * (uKind == 1 ? 0.0 : 1.0); if (dust > 0.0) { dust *= 0.75 + 0.5 * fbm(vP.xy * 3.1 + vP.zz * 2.3); al = mix(al, vec3(0.44, 0.37, 0.28), sat(dust) * 0.85); rough = mix(rough, 0.95, sat(dust)); metal *= 1.0 - sat(dust); }
  vec3 n = bumpNormal(vN, vT, tn, uBump); if (dot(vN, uEye - vP) < 0.0) n = -n;
  if (uKind == 2) { rough = 0.06; al *= 0.25; }
  if (uKind == 3) { id = ID_GLOW; al = uGlow * vTint.rgb; float mx = max(max(al.r, al.g), max(al.b, 1e-3)); al /= mx; glow = uGlowK * mx * vMisc.x; if (glow < 0.05) { id = ID_PLAIN; al = t.rgb * 0.5; rough = 0.15; } else al *= t.rgb; }
  writeSurface(al, ao, n, rough, id, metal, wet, 0.0, glow, vNow, vPrev);
}
