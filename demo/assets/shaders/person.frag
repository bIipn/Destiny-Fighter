#include "common.glsl"
#include "gout.glsl"
#include "wear.glsl"
in vec3 vN; in vec4 vT; in vec2 vUv; in vec4 vCol; in vec4 vNow; in vec4 vPrev; in vec3 vP; in vec3 vBind; flat in vec4 vB; flat in vec4 vD; flat in float vFade; flat in float vWound;
uniform sampler2D uAlb, uNrm, uOrm, uWounds; uniform vec3 uTint, uEye, uFace; uniform sampler2D uEmis; uniform vec4 uGlow; uniform float uTime, uRough, uMetal, uBump, uCut, uFrame, uPart, uTintable;   // vB: the tint of his clothes; below zero: the same clothes in other colours, for the second of two who look alike. uPart: 0 body, 1 head, -1 neither; uFace: the left eye of the resting body
// The same clothes in other colours, for the second of two who look alike: strong colours change places, jeans go black, plain grey turns to rust.
vec3 otherColours(vec3 c) { float hi = max(max(c.r, c.g), c.b), lo = min(min(c.r, c.g), c.b); vec3 plain = c.b > c.r * 1.15 ? c * 0.30 : c * vec3(1.55, 0.72, 0.52), strong = mix(vec3(hi * 0.33), c.brg, 0.88) * 0.80; return mix(plain, strong, smoothstep(0.80, 0.90, (hi - lo) / max(hi, 0.001))); }
void main() {
  if (vFade < 0.999 && ignAt(gl_FragCoord.xy, uFrame) > vFade) discard;
  vec4 t = texture(uAlb, vUv); if (uCut > 0.5 && t.a < mix(0.25, 0.6, ignAt(gl_FragCoord.xy, uFrame + 3.0))) discard;
  vec3 orm = texture(uOrm, vUv).rgb; float hair = step(0.5, uCut), skin = hair > 0.5 ? 0.0 : orm.b; vec3 al = uTint * (vB.r < 0.0 ? mix(t.rgb, otherColours(t.rgb), uTintable * (1.0 - skin)) : t.rgb * mix(vec3(1.0), vB.rgb, uTintable * (1.0 - skin))); float rough = orm.g * uRough, wet = 0.0, ao = orm.r * mix(1.0, vCol.r, 0.8), k = uBump;
  vec3 tn = texture(uNrm, vUv).xyz * 2.0 - 1.0;
  // dust from the ground: heavier low down and on cloth
  float low = sat(1.0 - vBind.y / 1.1), dusty = vD.x * (1.0 - skin * 0.55) * (1.0 - hair * 0.8) * sat(low * 0.8 + 0.35) * sat(fbm(vBind.xz * 9.0 + vBind.y * 7.0) * 2.2 - 0.55); al = mix(al, vec3(0.52, 0.45, 0.36), dusty * 0.75); rough = mix(rough, 0.95, dusty);
  vec2 bump = vec2(0.0); sweat(vB.w, drySpell(vBind, uFace.y), vBind, uFace.y, vUv, uPart < 0.5 ? 1.60 : uPart < 1.5 ? 0.60 : 0.72, hair > 0.5 ? 0.0 : 1.0 - skin, hair, uTime, al, rough, wet, bump);
  if (vWound > -0.5 && uPart > -0.5) {
    vec2 at = vec2((clamp(vUv.x, 0.0, 1.0) + uPart) / 3.0, (clamp(vUv.y, 0.0, 1.0) + vWound) * 0.5), dot_ = 1.0 / vec2(textureSize(uWounds, 0)); vec4 w = texture(uWounds, at);
    wounds(w, vec2(texture(uWounds, at + vec2(dot_.x, 0.0)).r, texture(uWounds, at + vec2(0.0, dot_.y)).r) - w.r, fwidth(w.r), al, rough, wet, skin, bump);
  }
  tn.xy = tn.xy * k + bump; k = 1.0;
  vec3 n = bumpNormal(vN, vT, tn, k); vec3 v = normalize(uEye - vP); if (!gl_FrontFacing) n = -n;
  // light shines through ears, a little through the nostrils, and hardly anywhere else
  vec3 fp = vec3(abs(vBind.x), vBind.yz - uFace.yz); float ear = smoothstep(uFace.x + 0.030, uFace.x + 0.044, fp.x) * smoothstep(0.075, 0.045, abs(fp.y + 0.015)), nose = smoothstep(0.030, 0.046, fp.z) * smoothstep(0.022, 0.008, fp.x) * smoothstep(0.050, 0.030, abs(fp.y + 0.036));
  float thin = skin * vCol.b * (0.03 + 0.55 * ear + 0.25 * nose); int id = skin > 0.4 ? ID_SKIN : ID_CLOTH; thin = max(thin, hair);      // on cloth this number says: it is hair
  // embers: light from inside. The colour goes into the surface, its strength next to it
  float glow = 0.0; if (uGlow.w > 0.0) { vec3 e = texture(uEmis, vUv).rgb * uGlow.rgb; if (vB.r < 0.0) e = e.brg; float mx = max(max(e.r, e.g), e.b), k = sat(mx * 3.0); if (mx > 0.002) { al = mix(al, e / mx, k); glow = uGlow.w * mx * vD.y; wet *= 1.0 - k; } }
  if (vD.z > 0.0) { float e = 1.0 - sat(dot(n, normalize(uEye - vP))); e *= e * sqrt(e); al = mix(al, al * 0.45 + vec3(0.60, 0.33, 0.025), vD.z * (0.34 + 0.62 * e)); glow = max(glow, vD.z * (0.20 + 3.2 * e)); wet *= 1.0 - 0.6 * vD.z; }      // a warm light that comes out of him, strongest along his outline
  writeSurface(al, ao, n, rough, id, orm.b < 0.02 ? uMetal : 0.0, wet, thin, glow, vNow, vPrev);
}
