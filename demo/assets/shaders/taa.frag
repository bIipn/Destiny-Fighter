// Steady the picture: blend with the last frame, following motion, rejecting what no longer fits.
in vec2 vUv; in vec3 vRay; layout(location=0) out vec4 o; uniform sampler2D uNow, uOld, uVel, uDepth; uniform vec2 uPx; uniform float uBlend;
#include "common.glsl"
vec3 toY(vec3 c) { return vec3(dot(c, vec3(0.25, 0.5, 0.25)), dot(c, vec3(0.5, 0.0, -0.5)), dot(c, vec3(-0.25, 0.5, -0.25))); }
vec3 fromY(vec3 c) { return vec3(c.x + c.y - c.z, c.x + c.z, c.x - c.y - c.z); }
vec3 squash(vec3 c) { return c / (1.0 + max(c.r, max(c.g, c.b))); }
vec3 unsquash(vec3 c) { return c / max(1.0 - max(c.r, max(c.g, c.b)), 1e-3); }
vec3 history(vec2 uv) {
  vec2 s = 1.0 / uPx, p = uv * s, c = floor(p - 0.5) + 0.5, f = p - c, w0 = f * (-0.5 + f * (1.0 - 0.5 * f)), w1 = 1.0 + f * f * (-2.5 + 1.5 * f), w2 = f * (0.5 + f * (2.0 - 1.5 * f)), w3 = f * f * (-0.5 + 0.5 * f), w12 = w1 + w2, t0 = (c - 1.0) * uPx, t3 = (c + 2.0) * uPx, t12 = (c + w2 / w12) * uPx;
  vec3 r = textureLod(uOld, vec2(t12.x, t0.y), 0.0).rgb * w12.x * w0.y + textureLod(uOld, vec2(t0.x, t12.y), 0.0).rgb * w0.x * w12.y + textureLod(uOld, t12, 0.0).rgb * w12.x * w12.y + textureLod(uOld, vec2(t3.x, t12.y), 0.0).rgb * w3.x * w12.y + textureLod(uOld, vec2(t12.x, t3.y), 0.0).rgb * w12.x * w3.y;
  float w = w12.x * w0.y + w0.x * w12.y + w12.x * w12.y + w3.x * w12.y + w12.x * w3.y; return max(r / w, vec3(0.0));
}
void main() {
  ivec2 p = ivec2(gl_FragCoord.xy), lim = textureSize(uNow, 0) - 1, best = p; float bd = 2.0; vec3 m1 = vec3(0.0), m2 = vec3(0.0), now = vec3(0.0), lo = vec3(1e9), hi = vec3(-1e9);
  for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) { ivec2 q = clamp(p + ivec2(x, y), ivec2(0), lim); float d = texelFetch(uDepth, q, 0).r; if (d < bd) { bd = d; best = q; } vec3 c = toY(squash(max(texelFetch(uNow, q, 0).rgb, vec3(0.0)))); m1 += c; m2 += c * c; lo = min(lo, c); hi = max(hi, c); if (x == 0 && y == 0) now = c; }
  vec2 old = vUv - texelFetch(uVel, best, 0).xy; if (uBlend >= 1.0 || old.x < 0.0 || old.y < 0.0 || old.x > 1.0 || old.y > 1.0) { o = vec4(unsquash(fromY(now)), 1.0); return; }
  m1 /= 9.0; vec3 sd = sqrt(max(m2 / 9.0 - m1 * m1, vec3(0.0))); lo = max(lo, m1 - sd * 1.35); hi = min(hi, m1 + sd * 1.35); vec3 h = toY(squash(history(old))), ce = (lo + hi) * 0.5, ex = (hi - lo) * 0.5 + 1e-4, dl = h - ce, u = abs(dl / ex); float m = max(u.x, max(u.y, u.z)); if (m > 1.0) h = ce + dl / m;
  float k = mix(uBlend, 0.22, sat(length((vUv - old) / uPx) * 0.03)); o = vec4(max(unsquash(fromY(mix(h, now, k))), vec3(0.0)), 1.0);
}
