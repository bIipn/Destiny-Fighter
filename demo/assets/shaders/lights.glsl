// The ring of headlights. Each pickup is one light with two lamps and one shadow picture.
uniform int uNumLights;
uniform vec4 uL0[MAX_LIGHTS];      // position between the lamps, power
uniform vec4 uL1[MAX_LIGHTS];      // direction, half the distance between the lamps
uniform vec4 uL2[MAX_LIGHTS];      // the light's right, beam width (1 = normal; below 0 a round spotlight this wide)
uniform vec4 uL3[MAX_LIGHTS];      // colour, shadow slot (-1 = none)
uniform highp sampler2DShadow uShadow;
uniform vec4 uShadowGrid;          // columns, rows, 1/columns, 1/rows
uniform vec4 uShadowProj;          // tan half width, tan half height, depth A, depth B

// The sun, when it is up (uDay 1). Its shadows then use the same big picture: a sharp square around the fighters on the left, one for the whole lot on the right.
uniform int uDay; uniform vec3 uSunDir, uSunCol, uTop, uHorizon, uSoil; uniform float uFill; uniform mat4 uSunVP[2];
float sunTap(vec3 P, vec2 off, int k) { vec3 u = (uSunVP[k] * vec4(P, 1.0)).xyz * 0.5 + 0.5; u.xy += off; if (k == 1 && (u.x < 0.5 || u.x > 1.0 || u.y < 0.0 || u.y > 0.6667)) return 1.0;      // beyond the wide square: nothing in the way
  return texture(uShadow, vec3(u.xy, min(u.z, 1.0))); }
int sunSquare(vec3 P) { vec2 l = abs(((uSunVP[0] * vec4(P, 1.0)).xy + vec2(0.5, 0.333333)) / vec2(0.5, 0.666667)); return max(l.x, l.y) < 0.97 ? 0 : 1; }
vec2 spanOf(int i) { return uL2[i].w < 0.0 ? vec2(-uL2[i].w * 1.2) : uShadowProj.xy; }        // how far a lamp's shadow picture reaches to each side: a spotlight's is narrow, so it is sharp

vec3 toLight(int i, vec3 d) { vec3 f = uL1[i].xyz, r = uL2[i].xyz; return vec3(dot(d, r), dot(d, cross(f, r)), dot(d, f)); }   // x right, y up, z forward
// How bright the beam is in a direction: a hot centre and a wide soft spill.
float beam(vec3 q, float width) {
  if (q.z < 0.05) return 0.0;
  if (width < 0.0) { float r = length(q.xy) / (q.z * -width); return (1.0 - smoothstep(0.70, 1.0, r)) * (0.65 + 0.35 * exp(-r * r * 3.0)); }        // round, with a clear edge
  vec2 a = q.xy / q.z; vec2 e = abs(a) / uShadowProj.xy; float edge = (1.0 - smoothstep(0.8, 1.0, e.x)) * (1.0 - smoothstep(0.75, 1.0, e.y)); a.x /= width;
  float up = a.y > 0.0 ? 13.0 : 22.0;                                                                                      // light falls off faster toward the ground right in front
  return (exp(-a.x * a.x * 3.4 - a.y * a.y * up) + 0.30 * exp(-a.x * a.x * 1.2 - a.y * a.y * 4.0)) * edge;
}
float shadowTap(int i, vec3 q, vec2 off, float bias) {
  float slot = uL3[i].w; if (slot < 0.0) return 1.0;
  vec2 n = q.xy / (q.z * spanOf(i)) * 0.5 + 0.5 + off; vec2 tile = vec2(mod(slot, uShadowGrid.x), floor(slot / uShadowGrid.x + 0.001));
  vec2 uv = (tile + clamp(n, vec2(0.004), vec2(0.996))) * uShadowGrid.zw; return texture(uShadow, vec3(uv, uShadowProj.z + uShadowProj.w / (q.z - bias)));
}
