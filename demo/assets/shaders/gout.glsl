// What every solid thing writes: colour, surface direction, material and motion.
layout(location=0) out vec4 o0;     // colour (square root), baked shade
layout(location=1) out vec4 o1;     // normal, roughness, kind
layout(location=2) out vec4 o2;     // metal, wetness, thinness, glow
layout(location=3) out vec4 o3;     // motion on screen
void writeSurface(vec3 albedo, float ao, vec3 n, float rough, int id, float metal, float wet, float thin, float glow, vec4 now, vec4 prev) {
  o0 = vec4(sqrt(sat3(albedo)), sat(ao)); o1 = vec4(octEncode(n), sat(rough), float(id) / 3.0); o2 = vec4(metal, wet, thin, sat(log2(1.0 + glow) / 10.0)); o3 = vec4((now.xy / now.w - prev.xy / prev.w) * 0.5, 0.0, 0.0);
}
vec3 bumpNormal(vec3 N, vec4 T, vec3 t, float k) { vec3 n = normalize(N); vec3 tt = normalize(T.xyz - n * dot(T.xyz, n)); vec3 b = cross(n, tt) * T.w; return normalize(tt * t.x * k - b * t.y * k + n * max(t.z, 0.05)); }
