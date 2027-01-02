// A drop that has landed, seen from above: how far inside its edge p is, in halves of its width; below zero outside. p: across and along the way it flew, in halves of its own width and length. low: 0 it came straight down and is round with a ragged rim; 1 it came in flat and has a tail that points onward. Smaller ones lie around it, or ahead.
float splat(vec2 p, float low, float seed) {
  float r = length(p); vec2 d = p / max(r, 0.001); float rag = (vnoise(d * 1.9 + seed) - 0.5) * 0.36 + (vnoise(d * 5.0 + seed * 1.7) - 0.5) * 0.22, c = 1.0 + rag * (1.0 - 0.6 * low) - r;
  float t = (p.y - 0.45) / (1.7 * low + 0.001); if (t > 0.0 && t < 1.0) c = max(c, 0.66 * pow(1.0 - t, 1.5) - abs(p.x));
  for (int i = 0; i < 4; i++) { float f = float(i), h = hash12(vec2(f + 1.0, seed)), g = hash12(vec2(seed, f + 7.0)), w = mix(h * 6.2832, (h - 0.5) * 0.6, low), far = 1.25 + 0.5 * g + 1.5 * low * (0.4 + 0.6 * h); c = max(c, 0.04 + 0.15 * g * g - length(p - vec2(sin(w), cos(w)) * far)); }
  return c;
}
// The corners of the piece it is drawn on.
vec2 splatCorner(vec2 c, float low) { return mix(mix(vec2(-1.95), vec2(-1.45, -1.30), low), mix(vec2(1.95), vec2(1.45, 3.45), low), c * 0.5 + 0.5); }
// What a shoe or a shoulder drags along with it: streaks that thin out the way it went (up).
float smear(vec2 p, float seed) { p.x += 0.5 * (vnoise(vec2(p.y * 0.9, seed)) - 0.5); float n = vnoise(vec2(p.x * 1.7 + seed, p.y * 0.8 + seed)) * 0.50 + vnoise(vec2(p.x * 4.3 + seed, p.y * 1.3 - seed)) * 0.30 + vnoise(p * 7.0 + seed) * 0.20; return n - 0.30 - 0.42 * p.x * p.x - 0.13 * (p.y + 1.0) - 0.6 * smoothstep(0.55, 1.25, abs(p.y)); }
