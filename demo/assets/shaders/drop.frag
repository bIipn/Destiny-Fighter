#include "common.glsl"
#include "drop.glsl"
layout(location=0) out vec4 o;
// Here the drop is laid over light, on the phone over the finished picture: a thin dark streak before a bright sky has to hide more here to look as dark as it does there. Before the night it makes no difference.
void main() { vec4 c = wet(); o = vec4(c.rgb * c.a, vWhat.x > 0.5 ? c.a * (2.0 - c.a) : c.a); }
