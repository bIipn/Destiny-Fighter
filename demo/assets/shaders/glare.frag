#include "common.glsl"
in vec2 vC; in vec3 vCol; layout(location=0) out vec4 o;
void main() {
  float r = length(vC); if (r > 1.0) discard;
  float halo = pow(1.0 - r, 3.0) * 0.16 + exp(-r * r * 90.0) * 0.9, streak = exp(-abs(vC.y) * 75.0) * pow(sat(1.0 - abs(vC.x)), 2.5) * 0.30, a = atan(vC.y, vC.x), rays = pow(abs(sin(a * 4.0 + 0.6)), 40.0) * pow(1.0 - r, 5.0) * 0.20 + pow(abs(sin(a * 7.0 + 1.9)), 60.0) * pow(1.0 - r, 6.0) * 0.10;
  o = vec4(vCol * (halo + streak + rays), 0.0);
}
