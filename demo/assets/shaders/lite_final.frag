// The look of the film, on the finished picture: glow, vignette, colour, grain, the Read, a heavy blow. BLUR: for the tenth of a second after a big hit.
#include "lite_common.glsl"
#ifdef GLASS
#include "party_lens.glsl"
uniform highp float uGlass; uniform highp vec2 uGlassAt;
#endif
precision mediump float;
in highp vec2 vUv; in highp vec3 vRay; layout(location=0) out vec4 o; uniform mediump sampler2D uTex, uGlow; uniform highp vec2 uUse, uGlowUse, uPx; uniform highp float uTime; uniform vec2 uHurt; uniform float uSaturation, uVignette, uGrain, uRead, uFade, uBars, uAspect, uPunch, uSharp, uLift;
// Red round the picture: a blow has just landed, or he is close to going down. It comes in from all four sides, thicker in the corners, never quite even.
// uHurt: how much on the left half and on the right half. Two players share a picture, so each has his own side.
float hurt() { return mix(uHurt.x, uHurt.y, smoothstep(0.40, 0.60, vUv.x)); }
vec3 bleed(vec3 c, float k) {
  if (k < 0.004) return c; vec2 b = (0.5 - abs(vUv - 0.5)) * vec2(uAspect, 1.0); float d = b.x * b.y / (b.x + b.y + 0.0001);
  float a = k * exp(-d / (mix(0.030, 0.088, k) * (0.72 + 0.56 * vnoise(vUv * vec2(uAspect, 1.0) * 4.0 + uTime * 0.12)))); c = mix(c, c * vec3(1.10, 0.32, 0.28), min(a * 1.4, 1.0)); return c + vec3(0.36, 0.010, 0.007) * a * (0.35 + 0.65 * a);
}
void main() {
  highp vec2 p = vUv - 0.5; float r2 = dot(p * vec2(1.0, 1.0 / uAspect), p * vec2(1.0, 1.0 / uAspect)); highp vec2 lim = uUse - uPx * 0.6, at = vUv;
#ifdef GLASS
  Lens glass = lensAt(vUv, uAspect, uGlass, uGlassAt, uPx.y); at = clamp(at + glass.bend, 0.0, 1.0);
#endif
  vec3 c = textureLod(uTex, min(at * uUse, lim), 0.0).rgb;
#ifdef BLUR
  { vec3 s = c; float w = 1.0, j = ign(gl_FragCoord.xy); for (int i = 0; i < 7; i++) { float t = (float(i) + j) / 7.0; s += textureLod(uTex, min((vUv - p * (t * 0.085 * uPunch)) * uUse, lim), 0.0).rgb; w += 1.0; } c = mix(c, s / w, smoothstep(0.004, 0.06, r2)); }
#endif
  if (uSharp > 0.0) { highp vec2 u = min(at * uUse, lim); vec3 b = (textureLod(uTex, u + vec2(uPx.x, 0.0), 0.0).rgb + textureLod(uTex, u - vec2(uPx.x, 0.0), 0.0).rgb + textureLod(uTex, u + vec2(0.0, uPx.y), 0.0).rgb + textureLod(uTex, u - vec2(0.0, uPx.y), 0.0).rgb) * 0.25; c = max(c + clamp((c - b) * uSharp, -0.06, 0.06), vec3(0.0)); }
  vec3 g = textureLod(uGlow, vUv * uGlowUse, 0.0).rgb; c = uncurve(min(c * c, vec3(0.99))) * uLift + g * g;      // back to light, so that the glow adds up like light
  float v = 1.0 - (uVignette + 0.9 * uRead) * smoothstep(0.05, 0.42, r2 * (1.0 + 0.6 * uRead)); c = sat3(curve(c * max(v, 0.0)));
#ifdef GLASS
  c = sat3(c * glass.tint + glass.light * vec3(0.96, 0.98, 1.0));
#endif
  float l = luma(c); c *= mix(vec3(0.93, 0.99, 1.08), vec3(1.05, 1.0, 0.93), smoothstep(0.05, 0.65, l)); c = mix(vec3(l), c, uSaturation * mix(1.0, 0.25, uRead)); c = bleed(c, hurt());
  c = pow(sat3(c), vec3(1.0 / 2.2)); c = mix(c, c * c * (3.0 - 2.0 * c), 0.30); float n = hash12(gl_FragCoord.xy + fract(uTime) * 531.7) - 0.5; c += n * (uGrain * 0.7 * (1.0 - 0.6 * l) + 0.004); c *= uFade; float bar = uBars * 0.5 * (1.0 - uAspect / 2.35); if (vUv.y < bar || vUv.y > 1.0 - bar) c = vec3(0.0);
  o = vec4(c, 1.0);
}
