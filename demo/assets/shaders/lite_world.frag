#include "lite_surface.glsl"
in vec3 vN; in vec4 vT; in highp vec2 vUv; in vec4 vCol; in highp vec4 vP; in vec4 vLight; in vec4 vToward; flat in vec4 vPaint; flat in vec4 vMisc; layout(location=0) out vec4 o; uniform mediump sampler2DArray uAlb, uNrm; uniform highp float uLiquid; uniform mediump float uDistance;      // uLiquid: how high the beer stands in a bottle, in the world. uDistance: what the painted far views keep of their light
// What a smooth surface throws back from one direction. All of it exact: chrome and wet paint show every rounding error
vec3 shine(highp vec3 n, highp vec3 V, highp vec3 L, vec3 F0, float nl, float nv, float a) { highp vec3 h = normalize(L + V); return (F0 + (1.0 - F0) * fifth(1.0 - max(dot(V, h), 0.0))) * (min(ggxD(min(max(dot(n, h), 0.0), 1.0), a) * smithV(nl, nv, a), 24.0) * nl * PI * 0.5); }
void main() {
  highp vec3 uv = vec3(vUv, vMisc.x); vec4 t = texture(uAlb, uv);
#ifdef ALPHA
  vec4 q = vec4(0.5, 0.5, 0.9, 0.0);
#ifdef SHEER
  float cover = t.a;
#else
  float cover = sat((t.a - 0.4) / max(fwidth(t.a), 0.02) + 0.5);
#endif
#else
  vec4 q = texture(uNrm, uv);        // normal, roughness, metal
#endif
  vec3 al = t.rgb * vPaint.rgb; float rough = q.z, metal = q.w * (1.0 - vCol.y), ao = vCol.x; bool thin = vMisc.y > 3.5;
  if (uLiquid > -100.0 && vUv.y > 0.60) { float full = 1.0 - smoothstep(-0.0008, 0.0008, vP.y - uLiquid), froth = 1.0 - smoothstep(0.001, 0.007, abs(vP.y - uLiquid - 0.003)); al = mix(mix(al * vec3(1.75, 1.95, 2.3), al * vec3(0.50, 0.42, 0.36), full), vec3(0.50, 0.40, 0.24), froth * 0.5); }      // the glass is lighter where there is no beer behind it
  if (vMisc.y > 2.5 && !thin) { // painted far things: light and haze are in the picture already
    o = develop(al * vMisc.z * uDistance, vP.w);
#ifdef ALPHA
    o.a = cover;
#endif
    return;
  }
  if (vMisc.y > 1.5 && vMisc.z > 0.05 && !thin) { // a lamp that is on
    vec3 c = al * vMisc.z; float m = max(c.r, max(c.g, c.b)); o = develop(c * min((1.5 + 0.08 * m) / max(m, 1e-3), 1.0), vP.w);      // held back so that red stays red and does not burn out to white
#ifdef ALPHA
    o.a = cover;
#endif
    return;
  }
  if (vMisc.y > 1.5 && !thin) { al = t.rgb * 0.5; rough = 0.15; } else if (vMisc.y > 0.5 && !thin) { rough = 0.09; al *= 0.25; }
  highp vec3 V = normalize(uEye - vP.xyz), g = normalize(vN), n; vec3 b = cross(g, vT.xyz) * vT.w; vec2 xy = q.xy * 2.0 - 1.0; n = normalize(vT.xyz * xy.x - b * xy.y + g * sqrt(max(1.0 - dot(xy, xy), 0.05))); if (!gl_FrontFacing && !thin) { n = -n; g = -g; }
  al = mix(al, vec3(0.44, 0.37, 0.28), vCol.y * 0.85); rough = max(mix(rough, 0.95, vCol.y), 0.09);
  vec3 F0 = mix(vec3(0.04), al, metal), L = normalize(vToward.xyz + 1e-4), col = vLight.rgb / max(luma(vLight.rgb), 1e-3), up = uBounce * vCol.w; float nv = max(dot(n, V), 0.02), nl = max(dot(n, L), 0.0), a = rough * rough, relief = clamp(1.0 + 1.1 * (dot(n, L) - dot(g, L)), 0.25, 1.9); al *= 1.0 - metal;
  vec3 c = (al * (vLight.rgb * relief + ambient(n.y, up)) + shine(n, V, L, F0, nl, nv, a) * vToward.w * mix(vec3(1.0), min(col, vec3(1.6)), 0.7) + around(2.0 * nv * n.y - V.y, up, vCol.z, rough) * (F0 + max(vec3(1.0 - rough) - F0, 0.0) * fifth(1.0 - nv))) * ao;
#ifdef SUN
  float s1 = dot(n, uSun.xyz), s = s1 > 0.0 ? sunAt(vP.xyz + g * (0.05 + 0.08 * (1.0 - s1))) : 0.0; c += uSunCol * (s * mix(1.0, ao, 0.5)) * (al * max(s1, 0.0) + shine(n, V, uSun.xyz, F0, max(s1, 0.0), nv, a));
#endif
  o = develop(hazed(c, vP.w, V), vP.w);
#ifdef ALPHA
  o.a = cover;
#endif
}
