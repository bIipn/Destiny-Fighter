// The look of the film: exposure, tone curve, colour, vignette, grain, and the Read.
in vec2 vUv; in vec3 vRay; layout(location=0) out vec4 o; uniform sampler2D uTex, uBloom; uniform float uExposure, uBloomK, uSaturation, uVignette, uGrain, uRead, uFade, uTime, uBars, uAspect, uPunch; uniform vec2 uPx, uHurt, uGlassAt; uniform float uGlass;      // uGlass: seconds since something hit the glass of the camera, below 0: nothing did
#include "common.glsl"
#include "party_lens.glsl"
vec3 curve(vec3 x) { x = max(x, vec3(0.0)); vec3 a = x * (x + 0.0245786) - 0.000090537, b = x * (0.983729 * x + 0.4329510) + 0.238081; return a / b; }
vec3 film(vec3 c) {
  c = mat3(0.59719, 0.07600, 0.02840, 0.35458, 0.90834, 0.13383, 0.04823, 0.01566, 0.83777) * c; c = curve(c);
  return sat3(mat3(1.60475, -0.10208, -0.00327, -0.53108, 1.10813, -0.07276, -0.07367, -0.00605, 1.07602) * c);
}
// Red round the picture: a blow has just landed, or he is close to going down. It comes in from all four sides, thicker in the corners, never quite even.
// uHurt: how much on the left half and on the right half. Two players share a picture, so each has his own side.
float hurt() { return mix(uHurt.x, uHurt.y, smoothstep(0.40, 0.60, vUv.x)); }
vec3 bleed(vec3 c, float k) {
  if (k < 0.004) return c; vec2 b = (0.5 - abs(vUv - 0.5)) * vec2(uAspect, 1.0); float d = b.x * b.y / (b.x + b.y + 0.0001);
  float a = k * exp(-d / (mix(0.030, 0.088, k) * (0.72 + 0.56 * vnoise(vUv * vec2(uAspect, 1.0) * 4.0 + uTime * 0.12)))); c = mix(c, c * vec3(1.10, 0.32, 0.28), min(a * 1.4, 1.0)); return c + vec3(0.36, 0.010, 0.007) * a * (0.35 + 0.65 * a);
}
void main() {
  vec2 p = vUv - 0.5; float r2 = dot(p * vec2(1.0, 1.0 / uAspect), p * vec2(1.0, 1.0 / uAspect)); vec2 ca = p * r2 * (0.004 + 0.012 * uRead + 0.02 * hurt()), at = vUv; vec3 c; Lens glass; if (uGlass >= 0.0) { glass = lensAt(vUv, uAspect, uGlass, uGlassAt, uPx.y); at += glass.bend; }
  c.r = textureLod(uTex, at - ca, 0.0).r; c.g = textureLod(uTex, at, 0.0).g; c.b = textureLod(uTex, at + ca, 0.0).b;
  if (uPunch > 0.01) {        // a heavy hit: for a moment everything but the middle rushes outward
    vec3 s = c; float w = 1.0, j = hash12(gl_FragCoord.xy + fract(uTime) * 113.0); for (int i = 0; i < 9; i++) { float t = (float(i) + j) / 9.0; s += textureLod(uTex, vUv - p * (t * 0.085 * uPunch), 0.0).rgb; w += 1.0; } c = mix(c, s / w, smoothstep(0.004, 0.06, r2));
  }
  { // sharpen what is in focus, smooth the grain left in what is not
    vec4 q0 = textureLod(uTex, at + vec2(uPx.x, 0), 0.0), q1 = textureLod(uTex, at - vec2(uPx.x, 0), 0.0), q2 = textureLod(uTex, at + vec2(0, uPx.y), 0.0), q3 = textureLod(uTex, at - vec2(0, uPx.y), 0.0); vec3 b = (q0.rgb + q1.rgb + q2.rgb + q3.rgb) * 0.25; float soft = min(min(q0.a, q1.a), min(q2.a, q3.a));
    if (soft > 0.01) { vec3 k = textureLod(uTex, at + uPx * vec2(1.5, 1.5), 0.0).rgb + textureLod(uTex, at + uPx * vec2(-1.5, 1.5), 0.0).rgb + textureLod(uTex, at + uPx * vec2(1.5, -1.5), 0.0).rgb + textureLod(uTex, at - uPx * vec2(1.5, 1.5), 0.0).rgb; c = mix(c, (c * 2.0 + b * 4.0 + k * 1.5) / 12.0, soft); }
    vec3 d = c - b; c = max(c + clamp(d * 0.35, -0.25 * c, 0.35 * c) * (1.0 - soft), vec3(0.0));
  }
  c += textureLod(uBloom, vUv, 0.0).rgb * uBloomK; c *= uExposure; c *= 1.0 - (uVignette + 0.9 * uRead) * smoothstep(0.05, 0.42, r2 * (1.0 + 0.6 * uRead));
  c = film(c); if (uGlass >= 0.0) c = c * glass.tint + glass.light * vec3(0.96, 0.98, 1.0); float l = luma(c); vec3 cool = vec3(0.93, 0.99, 1.08), warm = vec3(1.05, 1.0, 0.93); c *= mix(cool, warm, smoothstep(0.05, 0.65, l)); float s = uSaturation * mix(1.0, 0.25, uRead); c = mix(vec3(l), c, s); c = bleed(c, hurt());
  c = pow(sat3(c), vec3(1.0 / 2.2)); c = mix(c, c * c * (3.0 - 2.0 * c), 0.30); float g = hash12(gl_FragCoord.xy + fract(uTime) * 531.7) - 0.5; c += g * uGrain * (1.0 - 0.6 * l) + (hash12(gl_FragCoord.yx + fract(uTime * 1.3) * 97.0) - 0.5) / 255.0; c *= uFade; float bar = uBars * 0.5 * (1.0 - uAspect / 2.35); if (vUv.y < bar || vUv.y > 1.0 - bar) c = vec3(0.0);
  o = vec4(c, 1.0);
}
