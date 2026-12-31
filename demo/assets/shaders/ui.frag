in vec2 vUv; in vec4 vCol; flat in vec4 vShape; layout(location=0) out vec4 o; uniform sampler2D uFont, uPic;
#include "common.glsl"
float cover(float d, float px) { return sat(0.5 - d / max(px, 1e-5)); }
float seg(vec2 p, vec2 a, vec2 b) { vec2 q = p - a, e = b - a; return length(q - e * sat(dot(q, e) / dot(e, e))); }
float roundBox(vec2 p, vec2 b, float r) { vec2 q = abs(p) - b + r; return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r; }
void main() {
  int k = int(vShape.x + 0.5); float a = 0.0; vec3 c = vCol.rgb;
  if (k == 0) { float d = texture(uFont, vUv).r, w = max(fwidth(d) * 0.7, 0.02); a = smoothstep(0.5 - w, 0.5 + w, d); }                                             // letters
  else if (k == 1) { float d = texture(uFont, vUv).r; a = smoothstep(0.02, 0.55, d); a *= a; }                                                                         // their soft shadow
  else if (k == 2) { float px = fwidth(vUv.x), d = roundBox(vUv, vShape.yz, vShape.w); a = cover(d, px); }                                                           // a panel
  else if (k == 3) { float d = roundBox(vUv, vShape.yz, min(vShape.y, vShape.z)); a = exp(-max(d, 0.0) * max(d, 0.0) / (vShape.w * vShape.w)); }                   // a glow around a panel
  else if (k == 4) { float px = fwidth(vUv.x), d = abs(roundBox(vUv, vShape.yz, vShape.w)) - 1.5; a = cover(d, px); }                                                // an outline
  else if (k == 5) {                                                                                                                                                    // pad symbols: 0 cross, 1 circle, 2 square, 3 triangle
    float px = fwidth(vUv.x), t = 0.095, d; vec2 p = vUv; int s = int(vShape.y + 0.5); float R = 0.40;
    if (s == 0) d = min(seg(p, vec2(-R, -R) * 0.82, vec2(R, R) * 0.82), seg(p, vec2(-R, R) * 0.82, vec2(R, -R) * 0.82)) - t;
    else if (s == 1) d = abs(length(p) - R * 0.98) - t; else if (s == 2) d = abs(roundBox(p, vec2(R * 0.84), 0.02)) - t;
    else { vec2 A = vec2(0.0, R * 1.02), B = vec2(-R * 1.0, -R * 0.66), C = vec2(R * 1.0, -R * 0.66); d = min(min(seg(p, A, B), seg(p, B, C)), seg(p, C, A)) - t; }
    a = cover(d, px);
  } else if (k == 6) { float px = fwidth(vUv.x), r = length(vUv), d = r - 1.0; a = cover(d, px) * mix(0.82, 1.0, smoothstep(0.80, 0.97, r)); c = mix(c, c + 0.16, smoothstep(0.86, 0.95, r)); }      // the round button behind them
  else if (k == 7) { float px = fwidth(vUv.x); vec2 q = vUv; float d = max(q.x - 0.5, max(-(q.x * 0.0 + 1.0), abs(q.y) - (0.5 - q.x) * 0.75)); a = cover(max(d, -0.35 - q.x), px); }                      // an arrowhead pointing along +x
  else if (k == 8) { float px = fwidth(vUv.x), r = length(vUv), an = atan(vUv.x, vUv.y); an = an < 0.0 ? an + 2.0 * PI : an; a = cover(abs(r - 0.92) - 0.08, px) * step(an, vShape.y * 2.0 * PI); }      // a ring that fills clockwise
  else if (k == 9) { vec2 p = (vUv * 2.0 - 1.0) * vShape.yz; a = cover(roundBox(p, vShape.yz, vShape.w), fwidth(p.x)); c = texture(uPic, vUv).rgb * vCol.rgb; }                                          // a picture
  else a = 1.0;
  a *= vCol.a; if (a <= 0.001) discard; o = vec4(c, a);
}
