// The glass of the camera after a bottle has hit it: a star of cracks, and beer that runs down. Both renderers use it in their last pass.
// uv: 0 to 1 over the picture, up is up. t: seconds since the blow. bend: how far the picture is pushed aside there; tint: what the beer does to it; light: what the edges of the glass and the wet throw back.
struct Lens { vec2 bend; vec3 tint; vec3 light; };
float rnd(float n) { return fract(sin(n * 12.9898 + 4.1) * 4375.5453); }
float bubble(vec2 p, float n) {       // one here and there among the froth: a thin bright rim and a glint
  vec2 c = floor(p), f = fract(p) - 0.5; float a = rnd(c.x + c.y * 57.0 + n), k = fract(a * 91.7), s = 0.12 + 0.34 * k * k; f = (f - (vec2(a, fract(a * 17.3)) - 0.5) * (1.0 - 2.0 * s)) / s; float d = length(f);
  return step(0.55, fract(a * 37.1)) * ((1.0 - smoothstep(0.86, 1.0, d)) * 0.45 * smoothstep(0.55, 0.95, d) + 0.7 * (1.0 - smoothstep(0.05, 0.24, length(f - vec2(-0.34, 0.40)))));
}
Lens lensAt(vec2 uv, float aspect, float t, vec2 hit, float pixel) {
  Lens L; L.bend = vec2(0.0); L.tint = vec3(1.0); L.light = vec3(0.0); float stays = 1.0 - smoothstep(2.6, 3.5, t); if (stays <= 0.0) return L;
  vec2 p = (uv - hit) * vec2(aspect, 1.0); float r = length(p), th = atan(p.y, p.x), thin = max(pixel * 0.9, 0.0007);
  // the star: long cracks out of one point, never quite straight, and short ones from one to the next. Every piece of glass shows the picture a little shifted
  float before = 9.0, behind = 9.0, piece = 0.0, line = 0.0, lit = 0.0;
  for (int i = 0; i < 17; i++) {
    float n = float(i), a = (n + 0.72 * rnd(n + 3.0)) / 17.0 * 6.28318, far = 0.09 + 0.62 * pow(rnd(n + 31.0), 2.2), d = th - a - (abs(fract(r * 5.3 + n * 0.37) - 0.5) - 0.25) * 0.16 - (abs(fract(r * 17.0 + n * 0.61) - 0.5) - 0.25) * 0.05;
    d -= 6.28318 * floor(d / 6.28318 + 0.5); if (d >= 0.0) { if (d < before) { before = d; piece = n; } } else if (-d < behind) behind = -d;
    float w = abs(d) * r, on = 1.0 - smoothstep(far * 0.35, far, r); line = max(line, (1.0 - smoothstep(thin * 0.5, thin * 2.0, w)) * on); lit = max(lit, (1.0 - smoothstep(0.0, 0.010, w)) * on * step(0.0, d) * (0.35 + 0.65 * vnoise(vec2(r * 60.0, n * 11.0))));
  }
  float chord = r * cos((before - behind) * 0.5), ring = 0.0;
  for (int k = 0; k < 4; k++) { float n = float(k), at = 0.022 + 0.058 * n + 0.046 * rnd(piece * 5.3 + n * 2.7), on = step(0.20 + 0.19 * n, rnd(piece * 11.7 + n * 3.9)); ring += step(at, chord); line = max(line, on * (1.0 - smoothstep(thin * 0.5, thin * 1.9, abs(chord - at))) * 0.85); }
  float near = 1.0 - smoothstep(0.02, 0.34, r), id = piece * 3.7 + ring * 1.9; L.bend += (vec2(rnd(id), rnd(id + 7.7)) - 0.5) * 0.030 * near;
  float crushed = (1.0 - smoothstep(0.004, 0.030, r + 0.012 * vnoise(p * 210.0))) * (0.45 + 0.55 * vnoise(p * 420.0));
  L.light += (line * 0.42 + lit * 0.07 + crushed * 0.5) * stays; L.tint *= 1.0 - 0.35 * stays * max(line, crushed * 0.6);
  // the beer: a splash that thins out, and runnels of it that find their way down
  float wet = 0.0; vec2 slope = vec2(0.0); float rough = vnoise(p * 13.0 + 5.0) * 0.13 + vnoise(p * 34.0) * 0.045, size = 0.33 * smoothstep(-0.02, 0.07, t), film = (1.0 - smoothstep(size - 0.05, size + 0.02, r + rough - 0.03)) * (1.0 - smoothstep(0.35, 2.1, t + 0.9 * (p.y + 0.15)));
  vec2 q = p * 21.0 + vec2(0.0, t * 1.6); slope += (vec2(vnoise(q + vec2(0.4, 0.0)) - vnoise(q - vec2(0.4, 0.0)), vnoise(q + vec2(0.0, 0.4)) - vnoise(q - vec2(0.0, 0.4)))) * film * 1.6; wet = max(wet, film * 0.8);
  for (int k = 0; k < 2; k++) {
    float wide = k == 0 ? 17.0 : 31.0, x = (uv.x - hit.x) * aspect * wide + 40.0, cell = floor(x), n = cell * 1.7 + float(k) * 50.0, off = (cell + 0.5 - 40.0) / wide; if (rnd(n) < abs(off) * 2.3 + 0.10) continue;
    float top = hit.y + 0.13 * (rnd(n + 1.0) - 0.35) * (1.0 - abs(off) * 2.0), start = 0.10 * rnd(n + 2.0), run = max(t - start, 0.0), way = (0.16 + 0.34 * rnd(n + 3.0)) * pow(run, 0.72) * (0.85 + 0.15 * sin(run * 5.0 + n)), down = top - uv.y; if (down < -0.02 || down > way + 0.03) continue;
    float path = (vnoise(vec2(uv.y * 9.0, n)) - 0.5) * 0.46, fx = (fract(x) - 0.5 - path) , half_ = (0.110 + 0.130 * vnoise(vec2(uv.y * 21.0, n + 9.0))) * (0.42 + 0.58 * smoothstep(way - 0.20, way - 0.01, down)), head = length(vec2(fx, (down - way) * wide * 0.50)) / 0.20, side = fx / half_;
    float body = (1.0 - smoothstep(0.6, 1.0, abs(side))) * smoothstep(0.0, 0.05 + 0.35 * way, down) * step(down, way), drop = 1.0 - smoothstep(0.75, 1.0, head); vec2 lean = mix(vec2(side, 0.0) * body, vec2(fx, -(down - way) * wide * 0.50) / 0.20 * drop, step(body, drop)); wet = max(wet, max(body * 0.75, drop)); slope += lean * 0.9;
  }
  wet *= stays; slope *= stays; L.bend -= slope * 0.022; L.tint *= mix(vec3(1.0), vec3(1.00, 0.60, 0.18), wet * 0.85); L.light += vec3(0.150, 0.066, 0.008) * wet * (0.45 + 0.75 * vnoise(p * 7.0 + 2.0)); L.light += (pow(max(dot(normalize(vec3(slope * 1.3, 1.0)), normalize(vec3(-0.55, 0.65, 0.62))), 0.0), 9.0) * 0.55 + 0.035) * smoothstep(0.02, 0.25, length(slope)) * stays;
  if (t < 1.5 && film > 0.0) {         // cream at the rim of the splash and in rags across it, thinning from the middle out
    mat2 m = mat2(0.80, 0.60, -0.60, 0.80); vec2 f = p * vec2(1.0, 0.8) + vec2(0.0, 0.05 * t); float rag = vnoise(m * f * 11.0 + 9.0) * 0.55 + vnoise(f * 27.0) * 0.30 + vnoise(m * f * 61.0) * 0.15, rim = smoothstep(size * 0.35, size * 0.95, r + rough), cream = smoothstep(0.50, 0.74, rag + 0.20 * rim - 0.30 * t + 0.06) * film;
    float grain = 0.55 * vnoise(m * f * 150.0) + 0.45 * vnoise(f * 260.0); L.tint *= 1.0 - 0.45 * cream; L.light += (vec3(0.50, 0.45, 0.35) * (0.62 + 0.55 * grain) * cream + vec3(0.55, 0.50, 0.40) * film * (0.35 + 0.65 * cream) * max(bubble(m * f * 46.0, 3.0), bubble(f * 83.0, 11.0))) * (1.0 - smoothstep(0.8, 1.5, t));
  } return L;
}
