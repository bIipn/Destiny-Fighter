#include "common.glsl"
in vec3 vP; layout(location=0) out vec4 o; uniform vec3 uAt; uniform float uRadius, uSeed, uDrip; uniform vec4 uAmount, uEye;     // blood, bruise, sweat, dirt; where the left eye is (the right one mirrors it) and how big
void main() {
  vec3 d = vP - uAt; float n = fbm(vP.xy * 46.0 + uSeed) * 0.7 + fbm(vP.zy * 90.0 + uSeed * 2.0) * 0.3, r = length(d) / uRadius, soft = sat(1.0 - r);
  float wet = 0.45 * sat(soft * 1.3 + (n - 0.62) * 1.9) + 0.75 * smoothstep(0.62, 0.92, soft + (n - 0.5) * 0.5);                 // a thin smear with a thicker heart
  if (uDrip > 0.0 && d.y < 0.004 && length(d) < uRadius + uDrip * 1.3) {                                                          // one trickle finds its way down and ends in a bead; the same cut always runs the same way
    float turn = atan(vP.x, vP.z) - atan(uAt.x, uAt.z); turn -= 6.28318 * floor(turn / 6.28318 + 0.5); float side = turn * length(vP.xz), down = max(-d.y, 0.0), t = sat(down / uDrip), out_ = uAt.x < 0.0 ? -1.0 : 1.0;
    float path = out_ * 0.10 * down + (vnoise(vec2(down * 58.0, uSeed)) - vnoise(vec2(0.0, uSeed))) * 0.0055 + (vnoise(vec2(down * 190.0, uSeed + 7.0)) - 0.5) * 0.0016, x = side - path;
    float w = mix(0.0025, 0.0011, sqrt(t)) * (0.65 + 0.7 * vnoise(vec2(vP.y * 160.0, uSeed + 3.0))), thick = 0.42 + 0.5 * vnoise(vec2(down * 85.0, uSeed + 11.0));
    wet = max(wet, thick * smoothstep(w * 1.25, w * 0.35, abs(x)) * step(down, uDrip)); wet = max(wet, 0.9 * smoothstep(0.0025, 0.0012, length(vec2(x, (down - uDrip) * 0.7))));
    wet = max(wet, 0.10 * smoothstep(w * 4.5, w, abs(x)) * smoothstep(1.0, 0.7, t));                                                // a stain either side, where it has already been
  } else if (r > 1.25) discard;
  wet *= smoothstep(uEye.w, uEye.w * 1.25, length(vec3(abs(vP.x) - uEye.x, vP.yz - uEye.yz)));                                   // never on the eyes themselves
  o = vec4(uAmount.r * wet, uAmount.g * soft * (0.65 + 0.5 * n), uAmount.b * soft, uAmount.a * sat(soft * 1.4 + (n - 0.5)));
}
