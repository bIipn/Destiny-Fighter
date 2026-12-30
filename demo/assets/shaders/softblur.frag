// Small blur that respects depth edges. Used on the beams and the contact shade.
in vec2 vUv; in vec3 vRay; layout(location=0) out vec4 o; uniform sampler2D uTex, uHalf; uniform vec2 uDir;
void main() {
  ivec2 p = ivec2(gl_FragCoord.xy), lim = textureSize(uTex, 0) - 1; float z = texelFetch(uHalf, p, 0).x; vec4 s = vec4(0.0); float w = 0.0;
  for (int i = -3; i <= 3; i++) { ivec2 q = clamp(p + ivec2(uDir) * i, ivec2(0), lim); float d = texelFetch(uHalf, q, 0).x, k = exp(-float(i * i) * 0.16) * exp(-abs(d - z) * 6.0 / (0.3 + z * 0.12)); s += texelFetch(uTex, q, 0) * k; w += k; }
  o = s / w;
}
