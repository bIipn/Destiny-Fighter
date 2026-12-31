// How bright a headlight is in a direction (a: right and up for every metre forward): a hot centre and a wide soft spill. Width below 0: a round spotlight this wide.
#define LAMP_TAN vec2(1.28, 0.64)
float round_(float r) { return (1.0 - smoothstep(0.70, 1.0, r)) * (0.65 + 0.35 * exp(-r * r * 3.0)); }
float beam(vec2 a, float width) {
  if (width < 0.0) return round_(length(a) / -width);
  vec2 e = abs(a) / LAMP_TAN; float edge = (1.0 - smoothstep(0.8, 1.0, e.x)) * (1.0 - smoothstep(0.75, 1.0, e.y)); a.x /= width; float up = a.y > 0.0 ? 13.0 : 22.0;
  return (exp(-a.x * a.x * 3.4 - a.y * a.y * up) + 0.30 * exp(-a.x * a.x * 1.2 - a.y * a.y * 4.0)) * edge;
}
// The same for a point as the lamp sees it: d from the lamp, f its direction, r its right
float beamAt(vec3 d, vec3 f, vec3 r, float width) { float z = dot(d, f); return z < 0.05 ? 0.0 : beam(vec2(dot(d, r), dot(d, cross(f, r))) / z, width); }
// The spotlight on the roof across the lot. It moves, so it is worked out on the spot instead of being kept in the lamp maps.
uniform highp vec4 uSpotAt, uSpotDir; uniform mediump vec3 uSpotCol;      // where, how strong (0 off); direction, how wide; colour
float spotAt(highp vec3 P) { highp vec3 d = P - uSpotAt.xyz; highp float z = dot(d, uSpotDir.xyz), r2 = dot(d, d); return z < 0.05 ? 0.0 : uSpotAt.w * round_(sqrt(max(r2 - z * z, 0.0)) / (z * uSpotDir.w)) / (r2 + 0.4); }
