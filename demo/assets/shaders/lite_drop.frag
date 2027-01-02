#include "lite_surface.glsl"
#include "drop.glsl"
layout(location=0) out vec4 o;
// A lamp seen through a drop of water is so bright that even a speck far smaller than a pixel lights it up: so water is weighed as light, before the film sees it.
void main() { vec4 c = wet(); o = vWhat.x > 0.5 ? vec4(sqrt(film(c.rgb * uExposure)) * c.a, c.a) : vec4(sqrt(film(c.rgb * (uExposure * c.a))), c.a * 0.6); }
