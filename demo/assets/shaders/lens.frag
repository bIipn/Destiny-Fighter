// Camera lens: things out of focus go soft in discs, fast things streak.
in vec2 vUv; in vec3 vRay; layout(location=0) out vec4 o; uniform sampler2D uTex, uHalf, uVel; uniform vec2 uPx; uniform float uFocus, uAperture, uShutter, uFrame, uMaxBlur;
#include "common.glsl"
float coc(float z) { return clamp(uAperture * abs(z - uFocus) / max(z, 0.1), 0.0, uMaxBlur); }
void main() {
  vec3 c = textureLod(uTex, vUv, 0.0).rgb; float z = textureLod(uHalf, vUv, 0.0).x, j = ignAt(gl_FragCoord.xy, uFrame); float asp = uPx.y / uPx.x, soft = 0.0;
  if (uAperture > 0.0) {
    float cz = coc(z), R = 0.0; for (int i = 0; i < 6; i++) { float a = float(i) * 1.0472; R = max(R, coc(textureLod(uHalf, vUv + vec2(cos(a), sin(a) * asp) * uMaxBlur * 0.6, 0.0).x)); } R = max(R * 0.8, cz);
    if (R > uPx.x * 0.7) { vec3 s = c; float w = 1.0; for (int i = 0; i < 28; i++) { float r = sqrt((float(i) + 0.5) / 28.0) * R, a = float(i) * 2.39996 + j * 6.2832; vec2 q = vUv + vec2(cos(a), sin(a) * asp) * r; float zq = textureLod(uHalf, q, 0.0).x, cq = coc(zq); float k = zq > z + 0.15 ? min(cq, cz * 1.2) : cq; k = smoothstep(r * 0.75, r * 1.05 + 1e-5, k + 1e-5); vec3 t = textureLod(uTex, q, 0.0).rgb; s += min(t, vec3(30.0)) * k; w += k; } c = s / w; soft = sat((R / uPx.x - 0.7) * 0.5); }
  }
  if (uShutter > 0.0) {
    vec2 v = texelFetch(uVel, ivec2(gl_FragCoord.xy), 0).xy; float best = dot(v, v); for (int i = 0; i < 8; i++) { float a = float(i) * 0.7854 + j; vec2 q = textureLod(uVel, vUv + vec2(cos(a), sin(a) * asp) * 0.012, 0.0).xy; if (dot(q, q) > best * 1.5) { best = dot(q, q); v = q; } }
    v *= uShutter; float l = length(v / uPx); if (l > 1.2) { v *= min(1.0, 48.0 / l); vec3 s = c; float w = 1.0; for (int i = 0; i < 9; i++) { float t = (float(i) + j) / 9.0 - 0.5; vec2 q = vUv + v * t; vec2 vq = textureLod(uVel, q, 0.0).xy * uShutter; float zq = textureLod(uHalf, q, 0.0).x, k = zq < z + 0.3 ? sat(length(vq / uPx) / max(l * abs(t) * 2.0, 0.5)) : 1.0; s += textureLod(uTex, q, 0.0).rgb * k; w += k; } c = s / w; }
  }
  o = vec4(c, soft);          // the film pass smooths what the lens left grainy
}
