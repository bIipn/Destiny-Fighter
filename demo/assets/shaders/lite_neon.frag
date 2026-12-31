#include "lite_common.glsl"
in vec2 vUv; in float vZ; flat in vec4 vGlow; layout(location=0) out vec4 o; uniform mediump sampler2DArray uAlb; uniform sampler2D uTex; uniform vec2 uPx; uniform float uBright;
void main() {
  if (4.0 / max(textureLod(uTex, gl_FragCoord.xy * uPx, 0.0).a, 0.004) - 4.0 < vZ * 0.96 - 0.3) discard;      // something stands in front of it
  o = vec4(sqrt(sat3(texture(uAlb, vec3(vUv, vGlow.w)).rgb * vGlow.rgb * (uExposure * uBright))), 0.0);
}
