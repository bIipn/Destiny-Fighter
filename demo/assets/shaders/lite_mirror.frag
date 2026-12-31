// The dots of lite_mirror.vert, and then (BLUR) all of them run together the way still water does it: more up and down than sideways.
layout(location=0) out vec4 o;
#ifdef BLUR
in vec2 vUv; uniform sampler2D uTex; uniform vec2 uPx, uUse;
void main() {
  vec4 sum = vec4(0.0); float all = 0.0;
  for (int i = 0; i < 7; i++) { float y = float(i - 3), w = exp(-y * y * 0.16); for (int k = 0; k < 2; k++) { vec4 t = textureLod(uTex, min(vUv * uUse + uPx * vec2(float(k) * 1.4 - 0.7, y * 1.5), uUse - uPx * 0.5), 0.0); sum += vec4(t.rgb, 1.0) * (t.a * w); all += w; } }
  o = vec4(sum.rgb / max(sum.a, 1e-3), min(sum.a / all * 1.35, 1.0));
}
#else
in vec4 vC;
void main() { o = vC; }
#endif
