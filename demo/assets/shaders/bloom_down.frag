in vec2 vUv; in vec3 vRay; layout(location=0) out vec4 o; uniform sampler2D uTex; uniform vec2 uPx; uniform float uFirst;
vec3 t(vec2 d) { vec3 c = textureLod(uTex, vUv + d * uPx, 0.0).rgb; return uFirst > 0.5 ? c / (1.0 + max(c.r, max(c.g, c.b)) * 0.06) : c; }
void main() { vec3 s = t(vec2(0)) * 0.125 + (t(vec2(-1, -1)) + t(vec2(1, -1)) + t(vec2(-1, 1)) + t(vec2(1, 1))) * 0.125 + (t(vec2(-2, 0)) + t(vec2(2, 0)) + t(vec2(0, -2)) + t(vec2(0, 2))) * 0.0625 + (t(vec2(-2, -2)) + t(vec2(2, -2)) + t(vec2(-2, 2)) + t(vec2(2, 2))) * 0.03125; o = vec4(max(s, vec3(0.0)), 1.0); }
