// One tongue of a fire on a card. p.x runs from -1 to 1 across, p.y from 0 at its foot to 1 at its tip. Gives the light that comes out of it.
vec3 fireAt(vec2 p, float seed, float t) {
  float y = p.y; vec2 q = vec2(p.x * 0.62 + seed * 37.0, y * 1.15 - t * 1.25); float big = vnoise(q * 1.5), mid = vnoise(q * 3.7 + vec2(3.1, -t * 0.9)), fine = vnoise(q * 9.0 + vec2(9.2, -t * 2.1));
  float x = p.x + (big - 0.5) * 1.05 * y + (mid - 0.5) * 0.50 * y * (1.2 - 0.4 * y), wide = 0.60 * pow(max(1.0 - y, 0.0), 0.72) * smoothstep(-0.10, 0.16, y) + 0.02, body = 1.0 - abs(x) / wide;      // the air pushes it about, more the higher it gets
  float h = sat((body * (1.10 - 0.30 * y) + 0.30 - (0.56 * mid + 0.30 * fine + 0.14 * big) * (0.45 + 1.05 * y)) * 1.45) * smoothstep(0.0, 0.14, y) * (1.0 - smoothstep(0.86, 1.0, y));      // and the noise eats holes into it
  vec3 c = mix(vec3(0.85, 0.085, 0.010), vec3(1.0, 0.33, 0.045), smoothstep(0.05, 0.50, h)); c = mix(c, vec3(1.0, 0.56, 0.13), smoothstep(0.55, 1.0, h)); return c * (h * h * (0.35 + 1.15 * h));
}
