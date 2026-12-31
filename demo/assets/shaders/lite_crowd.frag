// The crowd: one picture, light worked out at the corners, and an edge of light from the lamps behind them.
#include "lite_surface.glsl"
in vec3 vN; in vec2 vUv; in vec4 vCol; in vec3 vAmb; in vec4 vP; flat in vec4 vTint; in vec4 vLight; flat in float vLayer; layout(location=0) out vec4 o; uniform mediump sampler2DArray uAlb;
void main() {
  vec4 t = texture(uAlb, vec3(vUv, vLayer)); vec3 N = normalize(vN), V = uEye - vP.xyz; V = normalize(V);
#ifdef ALPHA
  if (!gl_FrontFacing) N = -N;
#endif
  float skin = t.a, nv = sat(dot(N, V));
  vec3 al = t.rgb * mix(vTint.rgb, vec3(1.0), skin); al = mix(al, vec3(0.52, 0.45, 0.36), vCol.y * (1.0 - 0.55 * skin) * 0.45);
  vec3 up = uBounce * ringAt(vP.xyz) * exp(-max(vP.y, 0.0) * 0.35); float edge = (1.0 - nv); edge *= edge * edge; float ao = mix(1.0, vCol.x, 0.8);
  vec3 c = al * (vLight.rgb * mix(1.0, ao, 0.5) + (vAmb + ambient(N.y, up)) * ao);
  c += (al * 0.55 + 0.03) * vLight.a * edge * mix(0.9, 0.35, skin);
  if (uSun.w > 0.5) { float nl = dot(N, uSun.xyz), s = nl > -0.4 ? sunAt(vP.xyz + N * 0.035) : 0.0; c += uSunCol * (s * (al * (sat((nl + 0.18) / 1.39) * mix(1.0, ao, 0.5)) + (al * 0.55 + 0.03) * (sat(nl + 0.45) * edge * 0.45))); }
  o = develop(hazed(c, vP.w, V), vP.w);
#ifdef ALPHA
  o.a = sat((t.a - 0.5) / max(fwidth(t.a), 0.02) + 0.5) * vCol.w;
#elif defined(CUT)
  o.a = sat(vCol.w + (ign(gl_FragCoord.xy) - 0.5) * 0.25);      // fading: covers this many of the pixel's four samples
#endif
}
