#include "common.glsl"
#include "gout.glsl"
in vec3 vN; in vec4 vT; in vec2 vUv; in vec4 vCol; in vec4 vNow; in vec4 vPrev; in vec3 vP; in vec3 vBind; flat in vec4 vB; flat in vec4 vD; flat in float vFade; flat in float vWound;
uniform sampler2D uAlb, uNrm, uOrm, uWounds; uniform vec3 uTint, uEye, uFace; uniform sampler2D uEmis; uniform vec4 uGlow; uniform float uRough, uMetal, uBump, uCut, uFrame, uPart, uTintable;   // vB: the tint of his clothes; below zero: the same clothes in other colours, for the second of two who look alike. uPart: 0 body, 1 head, -1 neither; uFace: the left eye of the resting body
// The same clothes in other colours, for the second of two who look alike: strong colours change places, jeans go black, plain grey turns to rust.
vec3 otherColours(vec3 c) { float hi = max(max(c.r, c.g), c.b), lo = min(min(c.r, c.g), c.b); vec3 plain = c.b > c.r * 1.15 ? c * 0.30 : c * vec3(1.55, 0.72, 0.52), strong = mix(vec3(hi * 0.33), c.brg, 0.88) * 0.80; return mix(plain, strong, smoothstep(0.80, 0.90, (hi - lo) / max(hi, 0.001))); }
void main() {
  if (vFade < 0.999 && ignAt(gl_FragCoord.xy, uFrame) > vFade) discard;
  vec4 t = texture(uAlb, vUv); if (uCut > 0.5 && t.a < mix(0.25, 0.6, ignAt(gl_FragCoord.xy, uFrame + 3.0))) discard;
  vec3 orm = texture(uOrm, vUv).rgb; float hair = step(0.5, uCut), skin = hair > 0.5 ? 0.0 : orm.b; vec3 al = uTint * (vB.r < 0.0 ? mix(t.rgb, otherColours(t.rgb), uTintable * (1.0 - skin)) : t.rgb * mix(vec3(1.0), vB.rgb, uTintable * (1.0 - skin))); float rough = orm.g * uRough, wet = 0.0, ao = orm.r * mix(1.0, vCol.r, 0.8), k = uBump;
  vec3 tn = texture(uNrm, vUv).xyz * 2.0 - 1.0;
  // dust from the ground: heavier low down and on cloth
  float low = sat(1.0 - vBind.y / 1.1), dusty = vD.x * (1.0 - skin * 0.55) * (1.0 - hair * 0.8) * sat(low * 0.8 + 0.35) * sat(fbm(vBind.xz * 9.0 + vBind.y * 7.0) * 2.2 - 0.55); al = mix(al, vec3(0.52, 0.45, 0.36), dusty * 0.75); rough = mix(rough, 0.95, dusty);
  // sweat: forehead, nose, neck, collar
  float beads = vnoise(vBind.xy * 60.0), damp_ = vB.w * (1.0 - skin) * smoothstep(1.05, 1.45, vBind.y) * sat(fbm(vBind.xy * 14.0) * 2.4 - 0.5); wet = vB.w * skin * (0.45 + 0.55 * beads); al *= 1.0 - 0.45 * damp_; rough = mix(rough, 0.30, wet * 0.6 * skin);
  if (vWound > -0.5 && uPart > -0.5) {
    vec4 w = texture(uWounds, vec2((clamp(vUv.x, 0.0, 1.0) + uPart) * 0.5, (clamp(vUv.y, 0.0, 1.0) + vWound) * 0.5));
    float film = 1.0 - exp(-3.4 * w.r), bl = smoothstep(0.40, 0.95, w.r);                                                       // thin blood lets the skin through, thick blood is nearly black
    al = mix(al, al * vec3(0.72, 0.42, 0.47) + vec3(0.025, 0.0, 0.01), w.g * skin * 0.85); al *= mix(vec3(1.0), vec3(0.60, 0.085, 0.065), film); al = mix(al, vec3(0.105, 0.004, 0.005), bl * 0.85); rough = mix(rough, mix(0.45, 0.24, skin), film * 0.8); wet = max(wet, film * (0.25 + 0.6 * bl)); skin *= 1.0 - bl * 0.6; al = mix(al, vec3(0.50, 0.43, 0.34), w.a * 0.7 * (1.0 - bl)); rough = mix(rough, 0.9, w.a * 0.6 * (1.0 - bl));
  }
  vec3 n = bumpNormal(vN, vT, tn, k); vec3 v = normalize(uEye - vP); if (dot(vN, v) < 0.0) n = -n;
  // light shines through ears, a little through the nostrils, and hardly anywhere else
  vec3 fp = vec3(abs(vBind.x), vBind.yz - uFace.yz); float ear = smoothstep(uFace.x + 0.030, uFace.x + 0.044, fp.x) * smoothstep(0.075, 0.045, abs(fp.y + 0.015)), nose = smoothstep(0.030, 0.046, fp.z) * smoothstep(0.022, 0.008, fp.x) * smoothstep(0.050, 0.030, abs(fp.y + 0.036));
  float thin = skin * vCol.b * (0.03 + 0.55 * ear + 0.25 * nose); int id = skin > 0.4 ? ID_SKIN : ID_CLOTH; thin = max(thin, hair);      // on cloth this number says: it is hair
  // embers: light from inside. The colour goes into the surface, its strength next to it
  float glow = 0.0; if (uGlow.w > 0.0) { vec3 e = texture(uEmis, vUv).rgb * uGlow.rgb; if (vB.r < 0.0) e = e.brg; float mx = max(max(e.r, e.g), e.b), k = sat(mx * 3.0); if (mx > 0.002) { al = mix(al, e / mx, k); glow = uGlow.w * mx * vD.y; wet *= 1.0 - k; } }
  writeSurface(al, ao, n, rough, id, orm.b < 0.02 ? uMetal : 0.0, wet, thin, glow, vNow, vPrev);
}
