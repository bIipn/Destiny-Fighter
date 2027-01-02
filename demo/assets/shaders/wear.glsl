// What a fight does to a man's skin, hair and clothes, for both renderers: sweat, bruises, dirt and blood.
// How late sweat gets to a place: brow and temples first, then neck, chest, shoulders and back, last the arms and legs. at: on the resting body; eyes: how high its eyes are.
float drySpell(highp vec3 at, highp float eyes) { return clamp((1.0 + 0.03 / eyes - at.y / eyes) * 1.15, 0.0, 0.60) + 0.20 * smoothstep(0.15, 0.34, abs(at.x) / eyes); }
#ifndef CORNERS
// A few hundred beads and now and then one that runs. much: how wet he is, 0 to 1; cloth, hair: what this is; size: how many metres his picture is wide and high. bump: added to the normal map
void sweat(float much, float late, highp vec3 at, highp float eyes, highp vec2 uv, highp float size, float cloth, float hair, highp float time, inout vec3 al, inout float rough, inout float wet, inout vec2 bump) {
  float on = smoothstep(late, late + 0.40, much * 1.05), skin = (1.0 - cloth) * (1.0 - hair), soak = on * (0.35 + 0.65 * much); al *= 1.0 - 0.50 * soak * hair; rough = mix(rough, 0.34, soak * hair * 0.8);      // wet hair is darker, and lies closer
  float deep = 0.60 * eyes - at.y, grain = vnoise(vec2(at.x + at.z, at.y) * 26.0) - 0.5, damp_ = cloth * (deep > -0.02 * eyes ? smoothstep(0.0, 0.25, much * 0.95 - 0.16 - deep * 4.2 + grain * 0.30) : much * smoothstep(0.64, 0.88, at.y / eyes) * sat(grain * 2.4 + 0.5)); al *= 1.0 - 0.42 * damp_;      // his waistband is soaked first, and a shirt at the collar
  if (on * skin < 0.01) return;
  highp vec2 q = uv * (size / 0.0044); float px = max(fwidth(q.x), fwidth(q.y)), patchy = vnoise(vec2(at.x + at.z, at.y) * 55.0), film = on * (0.30 + 0.70 * smoothstep(0.25, 0.75, patchy + on * 0.35 - 0.1)); al *= 1.0 - 0.10 * on * skin; rough = mix(rough, 0.34, film * 0.75 * skin); wet = max(wet, film * 0.85 * skin);
  if (px < 0.8) {      // close enough to see beads
    highp vec2 c = floor(q); highp float h = hash12(c + 3.7); float g = fract(h * 57.31), k = fract(h * 913.7), r = 0.10 + 0.30 * g * g * g; vec2 d = (fract(q) - 0.5 - (vec2(fract(h * 7.13), k) - 0.5) * (0.94 - 2.0 * r)) / r; float in_ = dot(d, d);
    if (h < 0.62 * on && in_ < 1.0) { float there = smoothstep(0.9, 2.2, r / px) * skin; bump += vec2(d.x, -d.y) * (0.85 * there); rough = mix(rough, 0.22, there); wet = mix(wet, 1.0, there); }
  }
  if (size < 1.0) return;      // on the head the beads are enough: a lane would draw rings around brow and cheekbone
  // the ones that run
  highp float side = at.x < 0.0 ? -0.8 : 0.8, turn = at.x + at.z * side, lane = floor(turn / 0.019), h = hash12(vec2(lane, 5.0)), g = hash12(vec2(lane, 11.0)); if (h > 0.55 * on) return;
  highp float go = fract(time * (0.035 + 0.05 * g) + g * 9.0), head = eyes * (1.05 - 0.42 * fract(h * 31.0)) - go * 0.34, up = at.y - head, x = turn - (lane + 0.5) * 0.019 - (vnoise(vec2(at.y * 46.0, lane)) - 0.5) * 0.009, wide = up < 0.0 ? 0.0016 : 0.0009, seen = fwidth(turn) * 0.8;
  if (up < -0.0022 || up > 0.14) return; float tail = (1.0 - smoothstep(0.03, 0.14, up)) * smoothstep(0.0, 0.06, go) * smoothstep(1.0, 0.85, go) * skin, w = max(wide, seen); x /= w; tail *= min(wide / w, 1.0); if (abs(x) < 1.0) {
    highp vec3 ax = dFdx(at), ay = dFdy(at), way = ay * (ax.x + ax.z * side) - ax * (ay.x + ay.z * side); tail *= smoothstep(0.78, 0.95, abs(way.y) / max(length(way), 1e-9));      // water runs down: where the lane bends around a brow or an ear there is none
    bump.x += x * 0.9 * tail; rough = mix(rough, 0.20, tail); wet = mix(wet, 1.0, tail); }
}
// Bruises, dirt and blood. w: his wound map; slope: how its blood rises to the right and upward; soft: how much it changes from one pixel to the next.
// Blood is kept as a height there, half is the edge of a drop: so its edges stay sharp however close the camera comes. Thin, it lets the skin through; thick, it is nearly black; it dries from wet red to dull brown.
void wounds(vec4 w, vec2 slope, float soft, inout vec3 al, inout float rough, inout float wet, inout float skin, inout vec2 bump) {
  float e = clamp(soft * 0.75, 0.025, 0.40), on = smoothstep(0.5 - e, 0.5 + e, w.r), deep = smoothstep(0.10, 0.36, w.r - 0.5), fresh = w.b;
  al = mix(al, al * vec3(0.72, 0.42, 0.47) + vec3(0.025, 0.0, 0.01), w.g * skin * 0.85); al = mix(al, vec3(0.50, 0.43, 0.34), w.a * 0.7); rough = mix(rough, 0.9, w.a * 0.6);
  float t = max(w.r - 0.5, 0.0); vec3 thin = al * exp(-mix(vec3(5.5, 21.0, 24.0), vec3(3.2, 26.0, 31.0), fresh) * t) + vec3(0.10, 0.002, 0.002) * t, thick = mix(vec3(0.060, 0.009, 0.006), vec3(0.100, 0.0045, 0.0045), fresh); al = mix(al, mix(thin, thick, deep), on);
  rough = mix(rough, mix(0.62, 0.20, fresh), on); wet = mix(wet, max(wet * 0.5, 0.08 + 0.85 * fresh), on); bump += vec2(-slope.x, slope.y) * (on * (0.5 + 1.1 * fresh)); skin *= 1.0 - 0.75 * on * deep;
}
#endif
