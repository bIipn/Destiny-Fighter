#include "common.glsl"
in vec2 vC; layout(location=0) out vec4 o; uniform vec4 uAmount; uniform float uSeed; uniform int uShape;      // 0 smear, 1 splatter, 2 all of it: blood that gets paler with time
void main() {
  if (uShape == 2) { o = uAmount; return; }
  float r = length(vC), n = fbm(vC * 5.0 + uSeed), a;
  if (uShape == 1) { float s = 0.0; for (int i = 0; i < 14; i++) { float f = float(i); vec2 p = vec2(hash12(vec2(f, uSeed)), hash12(vec2(uSeed, f + 3.0))) * 2.0 - 1.0; p *= 0.8 * length(p); float R = mix(0.04, 0.24, pow(hash12(vec2(f + 9.0, uSeed)), 3.0)); s = max(s, smoothstep(R * 1.1, R * 0.3, length(vC - p) + (n - 0.5) * 0.06)); } a = s; }
  else a = sat((1.0 - r) * 1.6) * sat(n * 1.7 - 0.15);
  o = uAmount * a;
}
