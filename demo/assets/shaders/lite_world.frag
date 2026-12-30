#include "lite_surface.glsl"
in vec3 vN; in vec4 vT; in vec2 vUv; in vec4 vCol; in vec4 vP; in vec4 vLight; in vec4 vToward; flat in vec4 vPaint; flat in vec4 vMisc; layout(location=0) out vec4 o; uniform mediump sampler2DArray uAlb, uNrm;
void main() {
  vec3 uv = vec3(vUv, vMisc.x); vec4 t = texture(uAlb, uv);
#ifdef ALPHA
  vec4 q = vec4(0.5, 0.5, 0.9, 0.0);
#else
  vec4 q = texture(uNrm, uv);        // normal, roughness, metal
#endif
  vec3 P = vP.xyz, V = normalize(uEye - P), n = normalize(vN), al = t.rgb * vPaint.rgb; float rough = q.z, metal = q.w, ao = vCol.x;
  if (vMisc.y > 1.5 && vMisc.z > 0.05) { o = develop(al * vMisc.z, vP.w); return; }                        // a lamp that is on
  if (vMisc.y > 1.5) { al = t.rgb * 0.5; rough = 0.15; } else if (vMisc.y > 0.5) { rough = 0.06; al *= 0.25; }
  vec3 tt = normalize(vT.xyz - n * dot(vT.xyz, n) + 1e-5), b = cross(n, tt) * vT.w; vec2 xy = q.xy * 2.0 - 1.0; vec3 g = n; n = normalize(tt * xy.x - b * xy.y + n * sqrt(max(1.0 - dot(xy, xy), 0.05))); if (!gl_FrontFacing) { n = -n; g = -g; }
  al = mix(al, vec3(0.44, 0.37, 0.28), vCol.y * 0.85); rough = mix(rough, 0.95, vCol.y); metal *= 1.0 - vCol.y; rough = max(rough, 0.07);
  vec3 F0 = mix(vec3(0.04), al, metal), L = normalize(vToward.xyz + 1e-4), H = normalize(L + V); float nv = max(dot(n, V), 0.02), nl = max(dot(n, L), 0.0), a = rough * rough, relief = clamp(1.0 + 1.1 * (dot(n, L) - dot(g, L)), 0.25, 1.9);
  float f5 = 1.0 - max(dot(V, H), 0.0); f5 *= f5 * f5 * f5 * f5; vec3 col = vLight.rgb / max(luma(vLight.rgb), 1e-4), spec = (F0 + (1.0 - F0) * f5) * min(ggxD(max(dot(n, H), 0.0), a) * smithV(nl, nv, a), 24.0) * nl * vToward.w * mix(vec3(1.0), min(col, vec3(1.6)), 0.7) * (PI * 0.5);
  float ring = ringAt(P); vec3 up = uBounce * ring * exp(-max(P.y, 0.0) * 0.35), R = reflect(-V, n), env = mix(up * 1.1, uSky * 1.5 + uMoon * 0.35, smoothstep(-0.25, 0.35, R.y)) + uBounce * ring * 0.5 * exp(-R.y * R.y * 30.0) * (1.0 - rough);
  float e5 = 1.0 - nv; e5 *= e5; e5 *= e5 * (1.0 - nv); vec3 Fe = F0 + (max(vec3(1.0 - rough), F0) - F0) * e5;
  vec3 c = al * (1.0 - metal) * (vLight.rgb * relief + ambient(n.y, up)) * ao + spec * ao + env * Fe * ao; o = develop(hazed(c, vP.w), vP.w);
#ifdef ALPHA
  o.a = sat((t.a - 0.4) / max(fwidth(t.a), 0.02) + 0.5);
#endif
}
