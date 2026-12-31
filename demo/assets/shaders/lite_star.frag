#include "lite_surface.glsl"
in vec2 vC; in vec3 vCol; layout(location=0) out vec4 o;
void main() {
  float r = length(vC), f = sat(1.0 - r), halo = f * f * f * 0.085 + exp(-r * r * 120.0) * 0.9, x = sat(1.0 - abs(vC.x)), streak = exp(-abs(vC.y) * 85.0) * x * x * sqrt(x) * 0.14, a = atan(vC.y, vC.x), rays = pow(abs(sin(a * 4.0 + 0.6)), 40.0) * f * f * f * f * f * 0.07;
  o = vec4(sqrt(film(vCol * (halo + streak + rays) * uExposure)), 0.0);
}
