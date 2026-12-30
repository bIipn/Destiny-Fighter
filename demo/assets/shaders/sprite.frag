#include "common.glsl"
in vec2 vC; in vec4 vCol; in float vZ; flat in float vKind; in vec3 vLit; layout(location=0) out vec4 o; uniform sampler2D uHalf; uniform vec2 uInvSize;
void main() {
  float r = length(vC), a; float sceneZ = textureLod(uHalf, gl_FragCoord.xy * uInvSize, 0.0).x; if (sceneZ < vZ - 0.02) discard;
  if (vKind < 0.5) { a = pow(sat(1.0 - r), 1.5) * (0.45 + 0.9 * fbm(vC * 1.7 + vCol.a * 3.0 + vKind)); a *= sat((sceneZ - vZ) * 3.0) * sat((vZ - 0.35) * 2.0); }      // a puff
  else a = smoothstep(1.0, 0.55, r);                                                                                                                                          // a drop or a grain
  o = vec4(vCol.rgb * vLit, 1.0) * sat(a * vCol.a); o.a = sat(a * vCol.a);
}
