// Paper flags, leaves and cloth: corners that the model leaves loose (the fourth part of their colour below 1) swing by up to 12 cm, in gusts that run over the place.
vec3 wind(vec3 P, float hold, float t) {
  if (hold > 0.998) return vec3(0.0);
  float gust = 0.55 + 0.45 * sin(t * 0.61 + P.x * 0.21 + P.z * 0.16), a = t * 3.1 + P.x * 1.9 + P.z * 1.3, b = t * 5.3 + P.z * 2.7 - P.x * 0.8 + P.y * 1.7;
  return vec3(0.75 * sin(a) + 0.35 * sin(b), 0.28 * sin(b * 0.9 + 1.0), 0.75 * sin(a * 0.87 + 2.0) + 0.35 * cos(b)) * (0.12 * (1.0 - hold) * gust);
}
