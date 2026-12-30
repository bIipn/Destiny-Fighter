// The ring of headlights, for vertex shaders. Each pickup is one light with two lamps.
uniform int uNumLights;
uniform vec4 uL0[MAX_LIGHTS];      // position between the lamps, power
uniform vec4 uL1[MAX_LIGHTS];      // direction, half the distance between the lamps
uniform vec4 uL2[MAX_LIGHTS];      // the light's right, beam width (1 = normal)
uniform vec4 uL3[MAX_LIGHTS];      // colour
// How bright the beam is in a direction: a hot centre and a wide soft spill.
float beam(vec3 q, float width) {
  if (q.z < 0.05) return 0.0;
  vec2 a = q.xy / q.z, e = abs(a) / LAMP_TAN; float edge = (1.0 - smoothstep(0.8, 1.0, e.x)) * (1.0 - smoothstep(0.75, 1.0, e.y)); a.x /= width; float up = a.y > 0.0 ? 13.0 : 22.0;
  return (exp(-a.x * a.x * 3.4 - a.y * a.y * up) + 0.30 * exp(-a.x * a.x * 1.2 - a.y * a.y * 4.0)) * edge;
}
// Light of one lamp at a point, without shadows; L: the way to it
float reach(int i, vec3 P, out vec3 L) {
  vec3 d = P - uL0[i].xyz, f = uL1[i].xyz, r = uL2[i].xyz; float r2 = dot(d, d); L = -d * inversesqrt(r2);
  return uL0[i].w * beam(vec3(dot(d, r), dot(d, cross(f, r)), dot(d, f)), uL2[i].w) / (r2 + 0.4);
}
