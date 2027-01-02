#include "common.glsl"
#include "splat.glsl"
in vec2 vP, vUv; flat in vec4 vAmount, vShape; flat in float vDots; layout(location=0) out vec4 o;      // vShape.x: 0 a drop, 1 a piece of a trickle, 2 a smear, 3 soaked into cloth, 4 all over, patchy, 5 all over
void main() {
  if (vUv.x < 0.0 || vUv.x > 1.0 || vUv.y < 0.0 || vUv.y > 1.0) discard; float r = length(vP), s = vShape.z;
  if (vShape.x > 3.5) { o = vAmount * (vShape.x < 4.5 ? 0.35 + 0.65 * smoothstep(0.35, 0.65, fbm(vUv * vec2(9.0, 5.0) + s)) : 1.0); return; }
  // blood is a height: half at the edge, and it rises for a dot and a half inward. How thick it is says how far it rises
  float rim = 1.2 * smoothstep(0.75, 1.28, max(abs(vP.x), abs(vP.y))), h;      // a smear has to fall off to nothing before its square ends, or a thin line shows around it
  if (vShape.x < 0.5) h = splat(vP, vShape.y, s) * vDots * 0.30;
  else if (vShape.x < 1.5) { float w = 1.0 - 0.40 * vnoise(vec2(vUv.y * 90.0, s)); h = (w - length(vec2(vP.x, max(abs(vP.y) - 1.0, 0.0) * 2.0))) * vDots * 0.30; }
  else if (vShape.x < 2.5) { float n = vnoise(vec2(vP.x * 7.0 + s, vP.y * 1.3 + s)) * 0.65 + vnoise(vec2(vP.x * 19.0 + s, vP.y * 2.6 - s)) * 0.35; h = (n - 0.30 - 0.50 * r * r) * 0.9 - rim; }
  else h = 0.55 - 0.65 * r + (fbm(vP * 2.2 + s) - 0.5) * 0.9 - rim;
  h = 0.5 + min(h, 0.5 * vAmount.r); if (h < 0.02) discard; o = vec4(h * step(0.001, vAmount.r), vAmount.g * sat(1.2 - r), vAmount.b * smoothstep(0.25, 0.5, h), vAmount.a * sat(1.2 - r));
}
