#include "common.glsl"
in vec3 vP; layout(location=0) out vec4 o; uniform vec3 uAt; uniform float uRadius, uSeed, uDrip; uniform vec4 uAmount;     // blood, bruise, sweat, dirt
void main() {
  vec3 d = vP - uAt; if (uDrip > 0.0 && d.y < 0.0) { d.y /= 1.0 + uDrip; d.x += (vnoise(vec2(vP.y * 40.0, uSeed)) - 0.5) * 0.012; } float n = fbm(vP.xy * 46.0 + uSeed) * 0.7 + fbm(vP.zy * 90.0 + uSeed * 2.0) * 0.3, r = length(d) / uRadius;
  float soft = sat(1.0 - r), spot = sat((1.0 - r) * 1.5 + (n - 0.5) * 1.6); if (r > 1.25) discard; o = vec4(uAmount.r * spot, uAmount.g * soft * (0.65 + 0.5 * n), uAmount.b * soft, uAmount.a * sat(soft * 1.4 + (n - 0.5)));
}
