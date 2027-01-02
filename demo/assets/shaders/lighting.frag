// Light every pixel: twenty pickups, neon, the flare, bounce off pale gravel, then the dust in front of it all.
in vec2 vUv; in vec3 vRay; layout(location=0) out vec4 o;
uniform sampler2D uG0, uG1, uG2, uDepth, uHalf, uAo, uBeams; uniform vec2 uNearFar; uniform vec3 uEye; uniform float uFrame, uTime; uniform int uTaps;
uniform int uNumGlows; uniform vec4 uGlowPos[16]; uniform vec4 uGlowCol[16];      // position and radius; colour
uniform vec3 uSky, uBounce, uFlareDir, uFlareCol, uMoon, uMoonDir; uniform vec3 uRim; uniform vec4 uAir, uMore; uniform float uStars, uSsr; uniform sampler2D uOld; uniform mat4 uVPNow, uVPPrev;      // uRim: far lights low all round. uAir, uMore: see Night in shared.h. uOld: the last finished picture, which puddles mirror
#include "common.glsl"
#include "lights.glsl"

float ggxD(float nh, float a) { float a2 = a * a, d = nh * nh * (a2 - 1.0) + 1.0; return a2 / (PI * d * d); }
float smithV(float nl, float nv, float a) { float k = a * 0.5; return 0.25 / ((nl * (1.0 - k) + k) * (nv * (1.0 - k) + k)); }

vec3 dayGrad(vec3 d) { float up = max(d.y, 0.0); vec3 c = mix(uHorizon, uTop, 1.0 - exp(-up * 3.2)); float s = max(dot(d, uSunDir), 0.0); return c + uSunCol * (0.045 * pow(s, 6.0) + 0.12 * pow(s, 48.0)) * exp(-up * 1.2); }
vec3 daySky(vec3 d) {
  vec3 c = dayGrad(d); float s = max(dot(d, uSunDir), 0.0);
  if (d.y > 0.0) { // thin high cloud that the sun shines through
    vec2 p = d.xz / (d.y + 0.16) * 0.85 + uTime * 0.0012; float n = fbm(p * vec2(0.9, 2.1) + fbm(p * 1.7) * 0.9), m = fbm(p * 5.3 + 4.0), k = smoothstep(0.44, 0.80, n * 0.84 + m * 0.16) * smoothstep(0.0, 0.10, d.y);
    vec3 lit = uSunCol * (0.20 + 0.45 * pow(s, 5.0)) + dayGrad(vec3(d.x, 0.10, d.z)) * 0.62; c = mix(c, lit, k * 0.72 * uMore.w);
  }
  return c + uSunCol * (1.6 * pow(s, 1400.0) + 26.0 * smoothstep(0.99988, 0.99994, s));
}
// The moon itself, where a place says it stands: half a degree wide, with its seas and a little light around it.
vec3 moonDisc(vec3 d) {
  float m = dot(d, uMoonDir); if (uMore.z <= 0.0 || m < 0.9) return vec3(0.0); vec3 x = normalize(cross(vec3(0.0, 1.0, 0.0), uMoonDir)); vec2 q = vec2(dot(d, x), dot(d, cross(uMoonDir, x))) / 0.0052; float r = length(q);
  return vec3(0.95, 0.97, 1.0) * uMore.z * (0.85 * (1.0 - smoothstep(0.92, 1.04, r)) * (1.0 - 0.45 * smoothstep(0.42, 0.62, fbm(q * 1.3 + 7.0))) + 0.030 / (1.0 + r * r * 0.12) + 0.006 * exp(-r * 0.055));
}
vec3 sky(vec3 d) {
  if (uDay == 1) return daySky(d);
  float up = d.y; vec3 c = mix(uHorizon, uTop, smoothstep(-0.02, 0.5, up)); c += uRim * exp(-max(up, 0.0) * 14.0);                    // towns and rigs over the horizon
  float fl = max(dot(normalize(vec3(d.x, d.y * 0.55, d.z)), normalize(vec3(uFlareDir.x, 0.02, uFlareDir.z))), 0.0); c += uFlareCol * mix(0.016 * fl * fl * fl, 0.030 * pow(fl, 90.0) + 0.010 * pow(fl, 14.0), uMore.x) * exp(-max(up, 0.0) * 5.0);      // a fire, or the lights of a whole town
  float az = atan(d.x, d.z), veil = fbm(vec2(az * 2.6 + uTime * 0.004, up * 7.0 - uTime * 0.002)); c += (uBounce * 0.075 + uFlareCol * 0.0060 * (0.35 + 0.65 * fl)) * (exp(-max(up, 0.0) * 3.4) * (0.25 + 1.5 * veil * veil) * min(uMore.y, 1.5));   // dust over the lot, lit from below by the ring and from the side by the flare
  c += uMoon * (0.06 + 0.30 * exp(-max(up, 0.0) * 4.5)) + moonDisc(d);
  if (up > 0.02 && uStars > 0.0) { vec2 g = vec2(atan(d.x, d.z), asin(up)) * 95.0; g.x *= cos(asin(up)); vec2 id = floor(g); float h = hash12(id); if (h > 0.90) { vec2 f = fract(g) - 0.5 - (vec2(hash12(id + 7.0), hash12(id + 13.0)) - 0.5) * 0.7; float m = pow((h - 0.90) * 10.0, 5.0); c += vec3(0.9, 0.95, 1.1) * exp(-dot(f, f) * 260.0) * (0.03 + 0.55 * m) * smoothstep(0.02, 0.25, up) * uStars * (0.85 + 0.15 * sin(uTime * (2.0 + h * 5.0) + h * 90.0)); } }
  return c;
}

// What a puddle mirrors: follow the reflected ray through the last picture. a: how sure we are that it hit something.
vec4 mirror(vec3 P, vec3 R, float jit) {
  float t = 0.05, last = 0.0;
  for (int i = 0; i < 30; i++) {
    float len = 0.05 + t * 0.17; last = t; t += len * (i == 0 ? jit + 0.3 : 1.0); vec3 S = P + R * t; vec4 c = uVPNow * vec4(S, 1.0); if (c.w < 0.1) break; vec2 u = c.xy / c.w * 0.5 + 0.5; if (u.x < 0.0 || u.y < 0.0 || u.x > 1.0 || u.y > 1.0) break;
    float d = c.w - textureLod(uHalf, u, 0.0).x;
    if (d > 0.0) {
      if (d > len * 1.5 + 0.35) continue;                  // passed behind something thin
      for (int k = 0; k < 5; k++) { float m = (last + t) * 0.5; c = uVPNow * vec4(P + R * m, 1.0); if (c.w - textureLod(uHalf, c.xy / c.w * 0.5 + 0.5, 0.0).x > 0.0) t = m; else last = m; }
      vec4 q = uVPPrev * vec4(P + R * t, 1.0); vec2 v = q.xy / q.w * 0.5 + 0.5, e = smoothstep(vec2(0.0), vec2(0.06), v) * smoothstep(vec2(0.0), vec2(0.06), 1.0 - v); return vec4(min(textureLod(uOld, v, 0.0).rgb, vec3(12.0)), e.x * e.y);
    }
    if (t > 40.0) break;
  }
  return vec4(0.0);
}

void main() {
  ivec2 px = ivec2(gl_FragCoord.xy); float dz = texelFetch(uDepth, px, 0).r; vec3 beams; float occ = 1.0;
  float z = viewDepth(dz, uNearFar);
  { // bring the half-size effects up to full size, trusting neighbours at a similar depth
    vec2 hs = vec2(textureSize(uHalf, 0)), f = vUv * hs - 0.5; ivec2 b = ivec2(floor(f)); vec2 fr = f - vec2(b); vec3 bs = vec3(0.0); float as = 0.0, w = 0.0; ivec2 lim = ivec2(hs) - 1;
    for (int i = 0; i < 4; i++) { ivec2 q = clamp(b + ivec2(i & 1, i >> 1), ivec2(0), lim); float k = ((i & 1) == 1 ? fr.x : 1.0 - fr.x) * ((i >> 1) == 1 ? fr.y : 1.0 - fr.y) + 0.02; k /= 0.02 + abs(texelFetch(uHalf, q, 0).x - z) / (z * 0.05 + 0.05); bs += texelFetch(uBeams, q, 0).rgb * k; as += texelFetch(uAo, q, 0).r * k; w += k; }
    beams = bs / w; occ = as / w;
  }
  if (dz >= 1.0) { o = vec4(sky(normalize(vRay)) + beams, 1.0); return; }
  vec4 g0 = texelFetch(uG0, px, 0), g1 = texelFetch(uG1, px, 0), g2 = texelFetch(uG2, px, 0); vec3 al = g0.rgb * g0.rgb, N = octDecode(g1.xy), P = uEye + vRay * z, V = normalize(-vRay); float rough = max(g1.z, 0.07), metal = g2.x, wet = g2.y, thin = g2.z; int id = int(g1.w * 3.0 + 0.5); float wetA = id == ID_SKIN ? 0.12 : 0.035;
  float glow = exp2(g2.w * 10.0) - 1.0; if (id == ID_GLOW) { o = vec4(al * (thin > 0.5 ? glow * metal : glow) + beams, 1.0); return; }      // thin: painted, see prop.frag
  float ao = min(g0.a, 1.0) * occ, nv = max(dot(N, V), 0.02), a = rough * rough, noise = ignAt(gl_FragCoord.xy, uFrame + 11.0) * 6.2832; vec3 F0 = mix(vec3(id == ID_SKIN ? 0.032 : 0.04), al, metal), diff = al * (1.0 - metal), sumD = vec3(0.0), sumS = vec3(0.0); float cs = cos(noise), sn = sin(noise);
  float fuzz = id == ID_CLOTH ? mix(0.9, 0.22, thin) : id == ID_SKIN ? 0.28 : 0.0,      // cloth fibres catch the light at the edges; dark hair must stay dark
     edge = pow(1.0 - nv, 3.0);
  for (int i = 0; i < uNumLights; i++) {
    float pw = uL0[i].w; if (pw <= 0.0) continue;
    vec3 d = P - uL0[i].xyz, q = toLight(i, d); float bm = beam(q, uL2[i].w); float r2 = dot(d, d), E = pw * bm / (r2 + 0.4); if (E < 0.0015) continue;
    vec3 L = -d / sqrt(r2); float nl = dot(N, L); float lim = id == ID_SKIN ? -0.35 : id == ID_CLOTH ? -0.18 : 0.0; if (nl <= lim) continue;
    // shadow: a few taps on a small turning disc; the two lamps make the edge wider sideways
    vec3 qs = toLight(i, d + N * (0.012 + 0.02 * (1.0 - sat(nl)))); float sh = 0.0, spread = 0.0016 + 0.0012 * sat(q.z * 0.1);
    for (int k = 0; k < uTaps; k++) { float f = sqrt((float(k) + 0.5) / float(uTaps)), th = float(k) * 2.39996; vec2 c = vec2(cos(th), sin(th)) * f; c = vec2(c.x * cs - c.y * sn, c.x * sn + c.y * cs); sh += shadowTap(i, qs, c * vec2(spread * 1.9, spread * 2.0), 0.02); }
    sh /= float(uTaps); if (sh <= 0.001 && id != ID_SKIN) continue;
    float micro = sat(abs(nl) + 2.0 * ao * ao - 1.0); vec3 C = uL3[i].rgb * E; float lit = sh * mix(1.0, micro, 0.85);
    if (id == ID_SKIN) { vec3 wrap = vec3(0.30, 0.10, 0.05); vec3 dw = sat3((vec3(nl) + wrap) / ((1.0 + wrap) * (1.0 + wrap))); sumD += C * dw * mix(sh, lit, 0.82); sumD += C * vec3(0.75, 0.16, 0.06) * thin * pow(sat(dot(V, -L)), 3.0) * 0.9 * sh; }
    else if (id == ID_CLOTH) sumD += C * sat((nl + 0.18) / 1.39) * lit;
    else sumD += C * max(nl, 0.0) * lit;
    sumS += C * fuzz * edge * sat(nl + 0.45) * 0.55 * al * sh;                                        // light caught in cloth fibres and fine hair at the edges
    if (nl > 0.0) for (int k = 0; k < 2; k++) {                                                       // one highlight per lamp
      vec3 l2 = normalize(uL0[i].xyz + uL2[i].xyz * uL1[i].w * (k == 0 ? -1.0 : 1.0) - P), H = normalize(l2 + V); float n2 = max(dot(N, l2), 0.0), nh = max(dot(N, H), 0.0), vh = max(dot(V, H), 0.0); vec3 F = F0 + (1.0 - F0) * pow(1.0 - vh, 5.0);
      float s = ggxD(nh, a) * smithV(n2, nv, a); if (id == ID_SKIN) s = s * 0.75 + 0.5 * ggxD(nh, 0.50) * smithV(n2, nv, 0.50);
      vec3 sp = F * s; if (wet > 0.01) sp += vec3(0.04 + 0.96 * pow(1.0 - vh, 5.0)) * ggxD(nh, wetA) * smithV(n2, nv, wetA) * wet; sumS += C * 0.5 * min(sp, vec3(24.0)) * n2 * lit * PI * 0.5;
    }
  }
  if (uDay == 1) {
    vec3 L = uSunDir, C = uSunCol; float nl = dot(N, L), sh = 0.0;
    if (nl > -0.35) { int k = sunSquare(P); vec3 Q = P + N * (k == 0 ? 0.012 + 0.020 * (1.0 - sat(nl)) : 0.05 + 0.08 * (1.0 - sat(nl))); vec2 R = vec2(1.0, 1.3333) * (k == 0 ? 0.00075 : 0.00045); for (int t = 0; t < uTaps + 4; t++) { float f = sqrt((float(t) + 0.5) / float(uTaps + 4)), th = float(t) * 2.39996; vec2 c = vec2(cos(th), sin(th)) * f; sh += sunTap(Q, vec2(c.x * cs - c.y * sn, c.x * sn + c.y * cs) * R, k); } sh /= float(uTaps + 4); }
    float micro = sat(abs(nl) + 2.0 * ao * ao - 1.0), lit = sh * mix(1.0, micro, 0.85);
    if (id == ID_SKIN) { vec3 wrap = vec3(0.30, 0.10, 0.05); vec3 dw = sat3((vec3(nl) + wrap) / ((1.0 + wrap) * (1.0 + wrap))); sumD += C * dw * mix(sh, lit, 0.82); sumD += C * vec3(0.75, 0.16, 0.06) * thin * pow(sat(dot(V, -L)), 3.0) * 0.9 * sh; }
    else if (id == ID_CLOTH) sumD += C * sat((nl + 0.18) / 1.39) * lit;
    else sumD += C * max(nl, 0.0) * lit;
    sumS += C * fuzz * edge * sat(nl + 0.45) * 0.55 * al * sh;
    if (nl > 0.0) { vec3 H = normalize(L + V); float nh = max(dot(N, H), 0.0), vh = max(dot(V, H), 0.0); vec3 F = F0 + (1.0 - F0) * pow(1.0 - vh, 5.0); float s = ggxD(nh, a) * smithV(nl, nv, a); if (id == ID_SKIN) s = s * 0.75 + 0.5 * ggxD(nh, 0.50) * smithV(nl, nv, 0.50); vec3 sp = F * s; if (wet > 0.01) sp += vec3(0.04 + 0.96 * pow(1.0 - vh, 5.0)) * ggxD(nh, wetA) * smithV(nl, nv, wetA) * wet; sumS += C * min(sp, vec3(24.0)) * nl * lit * PI * 0.5; }
  }
  for (int i = 0; i < uNumGlows; i++) {                                                               // neon, bulbs, phones
    vec3 d = uGlowPos[i].xyz - P; float r2 = dot(d, d), R = uGlowPos[i].w; if (r2 > R * R) continue;
    float w = 1.0 - r2 / (R * R), dist = sqrt(r2), nl = dot(N, d) / dist; vec3 C = uGlowCol[i].rgb * w * w / (r2 + 0.25); sumD += C * sat((nl + 0.25) / 1.25) * ao; vec3 H = normalize(d / dist + V); sumS += C * (F0 + (1.0 - F0) * pow(1.0 - max(dot(V, H), 0.0), 5.0)) * ggxD(max(dot(N, H), 0.0), max(a, 0.05)) * 0.2 * sat(nl);
  }
  { float nl = sat(dot(N, uFlareDir) * 0.8 + 0.2); sumD += uFlareCol * nl * 0.05; sumS += uFlareCol * edge * 0.035 * nl; }
  { // the moon stands opposite the flare: too weak to notice in the ring, but it gives roofs, bonnets and hats an edge out in the dark
    float nl = dot(N, uMoonDir), w = sat(nl * 0.8 + 0.2), n2 = max(nl, 0.0), am = max(a, 0.06); vec3 H = normalize(uMoonDir + V); sumD += uMoon * w * w * mix(ao, 1.0, 0.25);
    sumS += uMoon * ((F0 + (1.0 - F0) * pow(1.0 - max(dot(V, H), 0.0), 5.0)) * ggxD(max(dot(N, H), 0.0), am) * smithV(n2, nv, am) * n2 * PI + edge * fuzz * 0.5 * sat(nl + 0.3)); }
  // everything else: dark sky above, light thrown up by the bright gravel below, strongest inside the ring
  float ring = exp(-dot(P.xz, P.xz) * 0.012); vec3 up = uBounce * ring * exp(-max(P.y, 0.0) * 0.35), amb = mix(up, uSky, sat(N.y * 0.5 + 0.5)) + up * 0.16; vec3 aoC = id == ID_SKIN ? pow(vec3(ao), vec3(0.75, 1.0, 1.1)) : vec3(ao);
  vec3 R = reflect(-V, N); vec3 env = mix(up * 1.1, uSky * 1.5 + uMoon * 0.35, smoothstep(-0.25, 0.35, R.y)); env += uBounce * ring * 0.5 * exp(-R.y * R.y * 30.0) * (1.0 - rough); vec3 Fe = F0 + (max(vec3(1.0 - rough), F0) - F0) * pow(1.0 - nv, 5.0);
  if (uDay == 1) { vec3 ov = mix(uHorizon, uTop, 0.60) * uFill, gd = (uSunCol * max(uSunDir.y, 0.04) + ov * 0.7) * uSoil; amb += mix(gd * 0.75, ov, sat(N.y * 0.5 + 0.5)); env += mix(gd, dayGrad(normalize(R + vec3(0.0, 0.02, 0.0))), smoothstep(-0.10, 0.10, R.y)); }
  vec3 mir = env * Fe * ao * mix(1.0, 1.6, wet);
  if (id == ID_SKIN && wet > 0.02) { float h = max(dot(N, normalize(2.0 * V + vec3(0.0, 0.9, 0.0))), 0.0); h *= h; h *= h; h *= h; mir += (sumD + amb) * (wet * h * h * (0.25 + 0.75 * h * h) * 0.13); }      // the soft light shines on wet skin too: a broad gleam from above the camera
  if (uSsr > 0.0 && id == ID_PLAIN && wet > 0.15 && N.y > 0.9) {                                       // standing water: a mirror, more so toward the horizon
    vec3 Rw = reflect(-V, normalize(mix(vec3(0.0, 1.0, 0.0), N, 0.55))); Rw.y = max(Rw.y, 0.01); vec4 m = mirror(P, Rw, ign(gl_FragCoord.xy + mod(uFrame, 8.0) * 3.7)); vec3 back = sky(normalize(Rw)); float f = 0.09 + 0.91 * pow(1.0 - nv, 4.0); mir = mix(mir, mix(back, m.rgb, m.a) * f, smoothstep(0.15, 0.7, wet));
  }
  vec3 c = diff * (sumD + amb * aoC) + sumS + mir; if (glow > 0.01) c += al * glow;
  float haze = 1.0 - exp(-z * uAir.w); vec3 far = uDay == 1 ? dayGrad(normalize(vec3(vRay.x, max(vRay.y, 0.0) * 0.3 + 0.01, vRay.z))) : uAir.rgb; c = mix(c, far, haze); o = vec4(c + beams, 1.0);
}
