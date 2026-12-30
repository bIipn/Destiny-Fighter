// Light every pixel: twenty pickups, neon, the flare, bounce off pale gravel, then the dust in front of it all.
in vec2 vUv; in vec3 vRay; layout(location=0) out vec4 o;
uniform sampler2D uG0, uG1, uG2, uDepth, uHalf, uAo, uBeams; uniform vec2 uNearFar; uniform vec3 uEye; uniform float uFrame, uTime; uniform int uTaps;
uniform int uNumGlows; uniform vec4 uGlowPos[16]; uniform vec4 uGlowCol[16];      // position and radius; colour
uniform vec3 uSky, uBounce, uFlareDir, uFlareCol, uMoon, uMoonDir; uniform float uStars;
#include "common.glsl"
#include "lights.glsl"

float ggxD(float nh, float a) { float a2 = a * a, d = nh * nh * (a2 - 1.0) + 1.0; return a2 / (PI * d * d); }
float smithV(float nl, float nv, float a) { float k = a * 0.5; return 0.25 / ((nl * (1.0 - k) + k) * (nv * (1.0 - k) + k)); }

vec3 sky(vec3 d) {
  float up = d.y; vec3 c = mix(vec3(0.0070, 0.0078, 0.0115), vec3(0.0016, 0.0020, 0.0042), smoothstep(-0.02, 0.5, up)); c += vec3(0.020, 0.012, 0.006) * exp(-max(up, 0.0) * 14.0);                    // towns and rigs over the horizon
  float fl = max(dot(normalize(vec3(d.x, d.y * 0.55, d.z)), normalize(vec3(uFlareDir.x, 0.02, uFlareDir.z))), 0.0); c += uFlareCol * (0.030 * pow(fl, 90.0) + 0.010 * pow(fl, 14.0)) * exp(-max(up, 0.0) * 5.0);
  float az = atan(d.x, d.z), veil = fbm(vec2(az * 2.6 + uTime * 0.004, up * 7.0 - uTime * 0.002)); c += (uBounce * 0.075 + uFlareCol * 0.0060 * (0.35 + 0.65 * fl)) * exp(-max(up, 0.0) * 3.4) * (0.25 + 1.5 * veil * veil);   // dust over the lot, lit from below by the ring and from the side by the flare
  c += uMoon * (0.06 + 0.30 * exp(-max(up, 0.0) * 4.5));
  if (up > 0.02 && uStars > 0.0) { vec2 g = vec2(atan(d.x, d.z), asin(up)) * 95.0; g.x *= cos(asin(up)); vec2 id = floor(g); float h = hash12(id); if (h > 0.90) { vec2 f = fract(g) - 0.5 - (vec2(hash12(id + 7.0), hash12(id + 13.0)) - 0.5) * 0.7; float m = pow((h - 0.90) * 10.0, 5.0); c += vec3(0.9, 0.95, 1.1) * exp(-dot(f, f) * 260.0) * (0.03 + 0.55 * m) * smoothstep(0.02, 0.25, up) * uStars * (0.85 + 0.15 * sin(uTime * (2.0 + h * 5.0) + h * 90.0)); } }
  return c;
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
  vec4 g0 = texelFetch(uG0, px, 0), g1 = texelFetch(uG1, px, 0), g2 = texelFetch(uG2, px, 0); vec3 al = g0.rgb * g0.rgb, N = octDecode(g1.xy), P = uEye + vRay * z, V = normalize(-vRay); float rough = max(g1.z, 0.07), metal = g2.x, wet = g2.y, thin = g2.z; int id = int(g1.w * 3.0 + 0.5);
  float glow = exp2(g2.w * 10.0) - 1.0; if (id == ID_GLOW) { o = vec4(al * glow + beams, 1.0); return; }
  float ao = min(g0.a, 1.0) * occ, nv = max(dot(N, V), 0.02), a = rough * rough, noise = ignAt(gl_FragCoord.xy, uFrame + 11.0) * 6.2832; vec3 F0 = mix(vec3(id == ID_SKIN ? 0.032 : 0.04), al, metal), diff = al * (1.0 - metal), sumD = vec3(0.0), sumS = vec3(0.0); float cs = cos(noise), sn = sin(noise);
  float fuzz = id == ID_CLOTH ? 0.9 : id == ID_SKIN ? 0.28 : 0.0, edge = pow(1.0 - nv, 3.0);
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
      vec3 sp = F * s; if (wet > 0.01) sp += vec3(0.04 + 0.96 * pow(1.0 - vh, 5.0)) * ggxD(nh, 0.035) * smithV(n2, nv, 0.035) * wet; sumS += C * 0.5 * min(sp, vec3(24.0)) * n2 * lit * PI * 0.5;
    }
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
  vec3 c = diff * (sumD + amb * aoC) + sumS + env * Fe * ao * mix(1.0, 1.6, wet); if (glow > 0.01) c += al * glow;
  float haze = 1.0 - exp(-z * 0.0035); c = mix(c, vec3(0.006, 0.0065, 0.009) + uFlareCol * 0.004 + uMoon * 0.18, haze); o = vec4(c + beams, 1.0);
}
