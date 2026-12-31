// The crowd: one picture, light worked out at the corners, and an edge of light from the lamps behind them. A little darker and softer than the fighters, so that those two stand out.
#include "lite_surface.glsl"
in vec3 vN; in highp vec2 vUv; in vec4 vCol; in vec3 vAmb; in highp vec4 vP; flat in vec4 vTint; in vec4 vLight; flat in float vLayer; layout(location=0) out vec4 o; uniform mediump sampler2DArray uAlb;      // vCol: baked shade, dust, what the ground throws up, how much of him is there
void main() {
  vec4 t = texture(uAlb, vec3(vUv, vLayer), 0.5); vec3 N = normalize(vN), V = normalize(uEye - vP.xyz);
#ifdef ALPHA
  if (!gl_FrontFacing) N = -N;
#endif
  float skin = t.a, edge = 1.0 - sat(dot(N, V)), ao = mix(1.0, vCol.x, 0.8); edge *= edge * edge; vec3 al = mix(t.rgb * mix(vTint.rgb, vec3(1.0), skin), vec3(0.52, 0.45, 0.36), vCol.y * (1.0 - 0.55 * skin) * 0.45), rim = al * 0.55 + 0.03;
  vec3 c = al * (vLight.rgb * mix(1.0, ao, 0.5) + (vAmb + ambient(N.y, uBounce * vCol.z)) * ao) + rim * (vLight.a * edge * mix(0.9, 0.35, skin));
#ifdef SUN
  float nl = dot(N, uSun.xyz), s = nl > -0.4 ? sunAt(vP.xyz + N * 0.035) : 0.0; c += uSunCol * s * (al * (sat((nl + 0.18) / 1.39) * mix(1.0, ao, 0.5)) + rim * (sat(nl + 0.45) * edge * 0.45));
#endif
#ifndef SUN
  c *= 0.82;                                                    // at night a little darker than they are: the fighters are what the eye should find
#endif
  o = develop(hazed(c, vP.w, V), vP.w);
#ifdef ALPHA
  o.a = sat((t.a - 0.5) / max(fwidth(t.a), 0.02) + 0.5) * vCol.w;
#elif defined(CUT)
  { float grain = ign(gl_FragCoord.xy); o.a = sat(vCol.w + (grain - 0.5) * 0.25); }      // fading: covers this many of the pixel's four samples
#endif
}
