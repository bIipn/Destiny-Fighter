in vec2 vUv; in vec3 vRay; layout(location=0) out vec4 o; uniform sampler2D uTex; uniform vec2 uPx; uniform float uGain;
vec3 t(vec2 d) { return textureLod(uTex, vUv + d * uPx, 0.0).rgb; }
void main() { vec3 s = t(vec2(0)) * 4.0 + (t(vec2(-1, 0)) + t(vec2(1, 0)) + t(vec2(0, -1)) + t(vec2(0, 1))) * 2.0 + t(vec2(-1, -1)) + t(vec2(1, -1)) + t(vec2(-1, 1)) + t(vec2(1, 1)); o = vec4(s / 16.0 * uGain, 1.0); }
