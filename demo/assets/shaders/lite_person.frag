// The fighters, and whoever stands close to the camera. Six lamps per pixel, the first three with shadows; the rest arrives as soft light.
#include "lite_surface.glsl"
in vec3 vN; in highp vec2 vUv; in vec4 vCol; in vec3 vAmb; in highp vec4 vP; flat in vec4 vTint; in vec4 vT; in highp vec3 vBind; in vec4 vE0; in vec2 vE1; flat in vec4 vFacts; layout(location=0) out vec4 o;      // vCol: baked shade, what the ground throws up, how much light from behind comes through (ears), how near to the ring's middle
uniform mediump sampler2D uAlb, uNrm, uWounds, uNoise, uEmis; uniform mediump sampler2DShadow uShadow; uniform vec4 uMat, uGlow;      // uMat: bump, which half of the wound map (-1 none), can be tinted, metal. uGlow: light from inside, its colour and strength
uniform vec3 uTint, uLampCol[6]; uniform highp vec3 uLampAt[6]; uniform highp mat4 uShMat[3]; uniform vec3 uShOn;               // uShOn: how strongly each of the three shadows counts
float shade(int i, highp vec3 P, float on) {
  highp vec4 q = uShMat[i] * vec4(P, 1.0); highp vec3 s = q.xyz / q.w; const highp vec2 d = vec2(1.9 / 1536.0, 1.9 / 512.0);
  return mix(1.0, 0.25 * (texture(uShadow, vec3(s.xy + d * vec2(-0.9, -0.4), s.z)) + texture(uShadow, vec3(s.xy + d * vec2(0.4, -0.9), s.z)) + texture(uShadow, vec3(s.xy + d * vec2(0.9, 0.4), s.z)) + texture(uShadow, vec3(s.xy + d * vec2(-0.4, 0.9), s.z))), on);
}
// What one lamp adds. gWrap: how far light creeps round an edge, colour by colour. gA2: roughness of the surface and of the sweat or blood on it, both squared twice; gShine: how strong those two shine. gEar: how much light comes through from behind
vec3 gN, gV, gWrap, gD, gS; vec2 gA2, gShine; float gNv, gDeep, gFuzz, gEar;
void lamp(vec3 L, vec3 C, bool through) {
  float nl = dot(gN, L), vl = dot(gV, L), lit = 0.15 + 0.85 * sat(abs(nl) + gDeep); highp float s = nl + gNv, nh2 = min(s * s / (2.01 + 2.0 * vl), 1.0); highp vec2 d = nh2 * (gA2 - 1.0) + 1.0;
  vec3 k = max(nl + gWrap, 0.0) * lit + gFuzz * max(nl + 0.45, 0.0); if (through) { float t = max(-vl, 0.0); k += vec3(0.68, 0.14, 0.055) * (gEar * t * t * t); }
  gD += C * k; gS += C * (max(nl, 0.0) * lit * min(dot(gShine, gA2 / (d * d)) / max(1.0 + vl, 0.16), 24.0));
}
// The same clothes in other colours, for the second of two who look alike: strong colours change places, jeans go black, plain grey turns to rust.
vec3 otherColours(vec3 c) { float hi = max(max(c.r, c.g), c.b), lo = min(min(c.r, c.g), c.b); vec3 plain = c.b > c.r * 1.15 ? c * 0.30 : c * vec3(1.55, 0.72, 0.52), strong = mix(vec3(hi * 0.33), c.brg, 0.88) * 0.80; return mix(plain, strong, smoothstep(0.80, 0.90, (hi - lo) / max(hi, 0.001))); }
void main() {
  // what stands in the way of the first three lamps, before anything else: phones have room for few numbers at a time
  vec3 g = normalize(vN); highp vec3 P = vP.xyz + g * 0.022; vec3 sh = vE0.xyz; sh.x *= shade(0, P, uShOn.x); sh.y *= shade(1, P, uShOn.y); sh.z *= shade(2, P, uShOn.z);
  vec4 t = texture(uAlb, vUv), q = texture(uNrm, vUv);
#ifdef ALPHA
  float skin = 0.0;
#else
  float skin = t.a;
#endif
  vec3 al = t.rgb; float cloth = uMat.z * (1.0 - skin); if (vTint.r < 0.0) al = mix(al, otherColours(al), cloth); else al *= mix(vec3(1.0), vTint.rgb, cloth); al *= uTint; float rough = q.z, wet = 0.0, ao = q.w * mix(1.0, vCol.r, 0.8), low = vBind.y;
  // dust from the ground: heavier low down and on cloth. Sweat: forehead, nose, neck, collar
  vec4 n0 = texture(uNoise, vec2(vBind.x + vBind.z, vBind.y) * 0.55); float n1 = texture(uNoise, vec2(vBind.x - vBind.z * 0.6, vBind.y) * 3.7).z;
  float dusty = vFacts.y * (1.0 - skin * 0.55) * sat(sat(1.0 - low / 1.1) * 0.8 + 0.35) * sat(n0.x * 2.2 - 0.55); al = mix(al, vec3(0.52, 0.45, 0.36), dusty * 0.75); rough = mix(rough, 0.95, dusty);
  al *= 1.0 - 0.45 * vTint.w * (1.0 - skin) * smoothstep(1.05, 1.45, low) * sat(n0.y * 2.4 - 0.5); wet = vTint.w * skin * (0.45 + 0.55 * n1); rough = mix(rough, 0.30, wet * 0.6);
  if (vFacts.x > -0.5 && uMat.y > -0.5) {
    vec4 w = texture(uWounds, vec2((clamp(vUv.x, 0.0, 1.0) + uMat.y) * 0.5, (clamp(vUv.y, 0.0, 1.0) + vFacts.x) * 0.5)); float blood = 1.0 - exp(-3.4 * w.r), bl = smoothstep(0.40, 0.95, w.r), dirt = w.a * (1.0 - bl);
    al = mix(al, al * vec3(0.72, 0.42, 0.47) + vec3(0.025, 0.0, 0.01), w.g * skin * 0.85); al *= mix(vec3(1.0), vec3(0.60, 0.085, 0.065), blood); al = mix(al, vec3(0.105, 0.004, 0.005), bl * 0.85); rough = mix(rough, mix(0.45, 0.24, skin), blood * 0.8);
    wet = max(wet, blood * (0.25 + 0.6 * bl)); skin *= 1.0 - bl * 0.6; al = mix(al, vec3(0.50, 0.43, 0.34), dirt * 0.7); rough = mix(rough, 0.9, dirt * 0.6);
  }
  vec3 b = cross(g, vT.xyz) * vT.w, V = normalize(uEye - vP.xyz); vec2 xy = q.xy * 2.0 - 1.0; vec3 n = normalize(vT.xyz * (xy.x * uMat.x) - b * (xy.y * uMat.x) + g * sqrt(max(1.0 - dot(xy, xy), 0.05)));
#ifdef ALPHA
  if (!gl_FrontFacing) { n = -n; g = -g; }
#endif
  float bare = step(0.4, skin), metal = uMat.w * (1.0 - bare), nv = dot(n, V), edge = 1.0 - max(nv, 0.02), e2 = edge * edge, e4 = e2 * e2, a = max(rough * rough, 0.03), f0 = mix(mix(0.04, 0.032, bare), 0.9, metal), w = mix(0.05, 0.12, bare), wide = a + 0.10 * bare;
  gN = n; gV = V; gNv = nv; gDeep = 2.0 * ao * ao - 1.0; gWrap = mix(vec3(0.18), vec3(0.30, 0.10, 0.05), bare); vec3 over = (1.0 + gWrap) * (1.0 + gWrap); gFuzz = mix(0.70, 0.19, bare) * (1.0 - metal) * e4; gA2 = vec2(wide * wide, w * w); gShine = vec2(f0 / (4.0 * wide + 2.0) * (1.0 + 0.25 * bare), 0.04 / (4.0 * w + 2.0) * wet);
  // the soft light first: what comes from all around, and its shine
  vec3 up = uBounce * vCol.g; gD = ((vAmb + ambient(n.y, up)) * mix(vec3(ao), vec3(sqrt(ao) * sqrt(sqrt(ao)), ao, ao), bare)) * over + vAmb * (gFuzz * 0.6); gS = (around(2.0 * nv * n.y - V.y, up, vCol.a, rough) + vAmb * 0.35) * ((f0 + max(1.0 - rough - f0, 0.0) * e4 * edge) * ao * (1.0 + 0.6 * wet));
  vec3 tint = mix(vec3(1.0), al, metal); al *= (1.0 - metal) / over; gEar = skin * vCol.b;
  lamp(normalize(uLampAt[0] - P), uLampCol[0] * sh.x, true); lamp(normalize(uLampAt[1] - P), uLampCol[1] * sh.y, true); lamp(normalize(uLampAt[2] - P), uLampCol[2] * sh.z, true);
  lamp(normalize(uLampAt[3] - P), uLampCol[3] * vE0.w, false); lamp(normalize(uLampAt[4] - P), uLampCol[4] * vE1.x, false); lamp(normalize(uLampAt[5] - P), uLampCol[5] * vE1.y, false);
#ifdef SUN
  { float nl = dot(n, uSun.xyz); lamp(uSun.xyz, uSunCol * (nl > -0.35 ? sunAt(vP.xyz + g * (0.014 + 0.022 * (1.0 - sat(nl)))) : 0.0), true); }
#endif
  vec3 c = al * gD + gS * tint; if (uGlow.w > 0.0) { vec3 e = texture(uEmis, vUv).rgb * uGlow.rgb; c += (vTint.r < 0.0 ? e.brg : e) * uGlow.w; } o = develop(hazed(c, vP.w, V), vP.w);
#ifdef ALPHA
  o.a = sat((t.a - 0.45) / max(fwidth(t.a), 0.02) + 0.5);
#endif
#if defined(ALPHA) || defined(CUT)
  if (vFacts.z < 0.999) { float grain = ign(gl_FragCoord.xy); grain = sat(vFacts.z + (grain - 0.5) * 0.25);      // fading: covers this many of the pixel's four samples
#ifdef ALPHA
    o.a *= grain;
#else
    o.a = grain;
#endif
  }
#endif
}
