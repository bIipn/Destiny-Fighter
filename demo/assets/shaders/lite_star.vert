// The glare around a lamp that points at you. Fades when something passes in front of it.
#include "common.glsl"
layout(location=0) in vec2 aCorner; layout(location=8) in vec4 iPos; layout(location=9) in vec4 iCol; uniform mat4 uVP; uniform sampler2D uTex; uniform vec2 uUse; uniform float uAspect; out vec2 vC; out vec3 vCol;
void main() {
  vec4 c = uVP * vec4(iPos.xyz, 1.0); vC = aCorner; vCol = vec3(0.0); if (c.w < 0.2) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; }
  vec2 uv = c.xy / c.w * 0.5 + 0.5; float vis = 0.0; for (int i = 0; i < 10; i++) { float a = float(i) * 2.39996, r = sqrt((float(i) + 0.5) / 10.0) * 0.10 / c.w; vec2 q = uv + vec2(cos(a) / uAspect, sin(a)) * r; if (q.x < 0.0 || q.y < 0.0 || q.x > 1.0 || q.y > 1.0) { vis += 0.5; continue; } float z = 4.0 / max(textureLod(uTex, q * uUse, 0.0).a, 0.004) - 4.0; vis += z > c.w * 0.95 - 0.4 ? 1.0 : 0.0; }
  vis /= 10.0; vis *= vis; vCol = iCol.rgb * vis; float s = iPos.w * (0.6 + 0.4 * vis); gl_Position = vec4(c.xy / c.w + aCorner * vec2(s / uAspect, s), 0.0, 1.0);
}
