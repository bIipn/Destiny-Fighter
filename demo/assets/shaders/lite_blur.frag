// The glow gets wider: each step halves the picture. With UP, the smaller picture is spread out and added to the one of the next size.
in highp vec2 vUv; in highp vec3 vRay; layout(location=0) out mediump vec4 o; uniform mediump sampler2D uTex, uOwn; uniform highp vec2 uPx, uUse, uOwnUse; uniform mediump float uGain;
mediump vec3 t(mediump vec2 d) { mediump vec3 c = textureLod(uTex, min(vUv * uUse + d * uPx, uUse - uPx * 0.5), 0.0).rgb; return c * c; }
void main() {
#ifdef UP
  mediump vec3 own = textureLod(uOwn, vUv * uOwnUse, 0.0).rgb, wide = (t(vec2(-1.0, 0.0)) + t(vec2(1.0, 0.0)) + t(vec2(0.0, -1.0)) + t(vec2(0.0, 1.0)) + 2.0 * (t(vec2(-0.5, -0.5)) + t(vec2(0.5, -0.5)) + t(vec2(-0.5, 0.5)) + t(vec2(0.5, 0.5)))) / 12.0; o = vec4(sqrt(own * own + wide * uGain), 1.0);
#else
  o = vec4(sqrt((t(vec2(0.0)) * 4.0 + t(vec2(-1.0, -1.0)) + t(vec2(1.0, -1.0)) + t(vec2(-1.0, 1.0)) + t(vec2(1.0, 1.0))) * 0.125), 1.0);
#endif
}
