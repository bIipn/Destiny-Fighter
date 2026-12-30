// The crowd: one picture, light worked out at the corners, and an edge of light from the lamps behind them.
#include "lite_common.glsl"
in vec3 vN; in vec2 vUv; in vec4 vCol; in vec3 vAmb; in vec4 vP; flat in vec4 vTint; in vec4 vLight; flat in float vLayer; layout(location=0) out vec4 o; uniform mediump sampler2DArray uAlb;
void main() {
#ifdef CUT
  if (vCol.w < 0.999 && ign(gl_FragCoord.xy) > vCol.w) discard;
#endif
  vec4 t = texture(uAlb, vec3(vUv, vLayer)); vec3 N = normalize(vN), V = uEye - vP.xyz; V = normalize(V); if (!gl_FrontFacing) N = -N; float skin = t.a, nv = sat(dot(N, V));
  vec3 al = t.rgb * mix(vTint.rgb, vec3(1.0), skin); al = mix(al, vec3(0.52, 0.45, 0.36), vCol.y * (1.0 - 0.55 * skin) * 0.45);
  vec3 up = uBounce * ringAt(vP.xyz) * exp(-max(vP.y, 0.0) * 0.35); float edge = (1.0 - nv); edge *= edge * edge; float ao = mix(1.0, vCol.x, 0.8);
  vec3 c = al * (vLight.rgb * mix(1.0, ao, 0.5) + (vAmb + ambient(N.y, up)) * ao) + mix(vec3(luma(vLight.rgb)), vLight.rgb, 0.7) * 0.0;
  c += (al * 0.55 + 0.03) * vLight.a * edge * mix(0.9, 0.35, skin);
#ifdef ALPHA
  o = develop(hazed(c, vP.w), vP.w); o.a = sat((t.a - 0.5) / max(fwidth(t.a), 0.02) + 0.5);
#else
  o = develop(hazed(c, vP.w), vP.w);
#endif
}
