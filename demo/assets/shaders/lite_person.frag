// The fighters, and whoever stands close to the camera. Six lamps per pixel, the first three with shadows; the rest arrives as soft light.
#include "lite_surface.glsl"
in vec3 vN; in vec2 vUv; in vec4 vCol; in vec3 vAmb; in vec4 vP; flat in vec4 vTint; in vec4 vT; in vec3 vBind; in vec4 vE0; in vec2 vE1; flat in vec4 vFacts; layout(location=0) out vec4 o;
uniform sampler2D uAlb, uNrm, uWounds, uNoise, uEmis; uniform highp sampler2DShadow uShadow; uniform vec4 uMat, uGlow;      // uMat: bump, which half of the wound map (-1 none), can be tinted, metal. uGlow: light from inside, its colour and strength
uniform vec3 uTint, uFace, uLampAt[6], uLampCol[6]; uniform mat4 uShMat[3]; uniform vec4 uShOn;               // uShOn: how strongly each of the three shadows counts
float shade(int i, vec3 P, float on) {
  if (on <= 0.0) return 1.0;
  vec4 q = uShMat[i] * vec4(P, 1.0); vec3 s = q.xyz / q.w; vec2 d = vec2(1.9 / 1536.0, 1.9 / 512.0); float v = 0.0;
  v += texture(uShadow, vec3(s.xy + d * vec2(-0.9, -0.4), s.z)); v += texture(uShadow, vec3(s.xy + d * vec2(0.4, -0.9), s.z)); v += texture(uShadow, vec3(s.xy + d * vec2(0.9, 0.4), s.z)); v += texture(uShadow, vec3(s.xy + d * vec2(-0.4, 0.9), s.z));
  return mix(1.0, v * 0.25, on);
}
vec3 gN, gV, gAl, gF0, gD, gS; float gNv, gA, gSkin, gWet, gWetA, gAo, gFuzz, gEdge, gThin;
void lamp(vec3 L, vec3 C, float sh) {
  float nl = dot(gN, L); vec3 H = normalize(L + gV); float n2 = max(nl, 0.0), nh = max(dot(gN, H), 0.0), vh = max(dot(gV, H), 0.0), micro = sat(abs(nl) + 2.0 * gAo * gAo - 1.0), lit = sh * mix(1.0, micro, 0.85), f5 = fifth(1.0 - vh);
  vec3 wrap = vec3(0.30, 0.10, 0.05), dw = sat3((vec3(nl) + wrap) / ((1.0 + wrap) * (1.0 + wrap))); float cl = sat((nl + 0.18) / 1.39) * lit;
  float back = sat(dot(gV, -L)); gD += C * mix(vec3(cl), dw * mix(sh, lit, 0.82), gSkin); gD += C * vec3(0.75, 0.16, 0.06) * gThin * back * back * back * 0.9 * sh;
  gS += C * gFuzz * gEdge * sat(nl + 0.45) * 0.55 * gAl * sh;
  float s = ggxD(nh, gA) * smithV(n2, gNv, gA); s = mix(s, s * 0.75 + 0.5 * ggxD(nh, 0.5) * smithV(n2, gNv, 0.5), gSkin);
  vec3 sp = (gF0 + (1.0 - gF0) * f5) * s; sp += vec3(0.04 + 0.96 * f5) * ggxD(nh, gWetA) * smithV(n2, gNv, gWetA) * gWet; gS += C * min(sp, vec3(24.0)) * n2 * lit * (PI * 0.5);
}
// The same clothes in other colours, for the second of two who look alike: strong colours change places, jeans go black, plain grey turns to rust.
vec3 otherColours(vec3 c) { float hi = max(max(c.r, c.g), c.b), lo = min(min(c.r, c.g), c.b); vec3 plain = c.b > c.r * 1.15 ? c * 0.30 : c * vec3(1.55, 0.72, 0.52), strong = mix(vec3(hi * 0.33), c.brg, 0.88) * 0.80; return mix(plain, strong, smoothstep(0.80, 0.90, (hi - lo) / max(hi, 0.001))); }
void main() {
  vec4 t = texture(uAlb, vUv), q = texture(uNrm, vUv); vec3 P = vP.xyz; gV = normalize(uEye - P);
#ifdef ALPHA
  float skin = 0.0;
#else
  float skin = t.a;
#endif
  vec3 al = uTint * (vTint.r < 0.0 ? mix(t.rgb, otherColours(t.rgb), uMat.z * (1.0 - skin)) : t.rgb * mix(vec3(1.0), vTint.rgb, uMat.z * (1.0 - skin))); float rough = q.z, wet = 0.0; gAo = q.w * mix(1.0, vCol.r, 0.8);
  // dust from the ground: heavier low down and on cloth. Sweat: forehead, nose, neck, collar
  vec4 n0 = texture(uNoise, vec2(vBind.x + vBind.z, vBind.y) * 0.55), n1 = texture(uNoise, vec2(vBind.x - vBind.z * 0.6, vBind.y) * 3.7);
  float low = sat(1.0 - vBind.y / 1.1), dusty = vFacts.y * (1.0 - skin * 0.55) * sat(low * 0.8 + 0.35) * sat(n0.x * 2.2 - 0.55); al = mix(al, vec3(0.52, 0.45, 0.36), dusty * 0.75); rough = mix(rough, 0.95, dusty);
  float damp_ = vTint.w * (1.0 - skin) * smoothstep(1.05, 1.45, vBind.y) * sat(n0.y * 2.4 - 0.5); wet = vTint.w * skin * (0.45 + 0.55 * n1.z); al *= 1.0 - 0.45 * damp_; rough = mix(rough, 0.30, wet * 0.6);
  if (vFacts.x > -0.5 && uMat.y > -0.5) {
    vec4 w = texture(uWounds, vec2((clamp(vUv.x, 0.0, 1.0) + uMat.y) * 0.5, (clamp(vUv.y, 0.0, 1.0) + vFacts.x) * 0.5)); float blood = 1.0 - exp(-3.4 * w.r), bl = smoothstep(0.40, 0.95, w.r);
    al = mix(al, al * vec3(0.72, 0.42, 0.47) + vec3(0.025, 0.0, 0.01), w.g * skin * 0.85); al *= mix(vec3(1.0), vec3(0.60, 0.085, 0.065), blood); al = mix(al, vec3(0.105, 0.004, 0.005), bl * 0.85); rough = mix(rough, mix(0.45, 0.24, skin), blood * 0.8);
    wet = max(wet, blood * (0.25 + 0.6 * bl)); skin *= 1.0 - bl * 0.6; al = mix(al, vec3(0.50, 0.43, 0.34), w.a * 0.7 * (1.0 - bl)); rough = mix(rough, 0.9, w.a * 0.6 * (1.0 - bl));
  }
  vec3 n = normalize(vN), tt = normalize(vT.xyz - n * dot(vT.xyz, n)), b = cross(n, tt) * vT.w; vec2 xy = q.xy * 2.0 - 1.0; vec3 g = n; n = normalize(tt * xy.x * uMat.x - b * xy.y * uMat.x + n * sqrt(max(1.0 - dot(xy, xy), 0.05)));
#ifdef ALPHA
  if (!gl_FrontFacing) { n = -n; g = -g; }
#endif
  vec3 fp = vec3(abs(vBind.x), vBind.yz - uFace.yz); float ear = smoothstep(uFace.x + 0.030, uFace.x + 0.044, fp.x) * smoothstep(0.075, 0.045, abs(fp.y + 0.015));
  gN = n; gNv = max(dot(n, gV), 0.02); gAl = al; gSkin = step(0.4, skin); rough = max(rough, 0.09); gA = rough * rough; gF0 = vec3(mix(0.04, 0.032, gSkin)); float metal = uMat.w * (1.0 - gSkin); gF0 = mix(gF0, al, metal); al *= 1.0 - metal; gAl = al; gWet = wet; gWetA = mix(0.05, 0.12, gSkin); gFuzz = mix(0.9, 0.28, gSkin) * (1.0 - metal); gEdge = 1.0 - gNv; gEdge *= gEdge * gEdge; gThin = skin * vCol.b * (0.03 + 0.55 * ear); gD = gS = vec3(0.0);
  vec3 Ps = P + g * 0.022;
  lamp(normalize(uLampAt[0] - P), uLampCol[0] * vE0.x, shade(0, Ps, uShOn.x)); lamp(normalize(uLampAt[1] - P), uLampCol[1] * vE0.y, shade(1, Ps, uShOn.y)); lamp(normalize(uLampAt[2] - P), uLampCol[2] * vE0.z, shade(2, Ps, uShOn.z));
  lamp(normalize(uLampAt[3] - P), uLampCol[3] * vE0.w, 1.0); lamp(normalize(uLampAt[4] - P), uLampCol[4] * vE1.x, 1.0); lamp(normalize(uLampAt[5] - P), uLampCol[5] * vE1.y, 1.0);
  if (uSun.w > 0.5) { float nl = dot(n, uSun.xyz); lamp(uSun.xyz, uSunCol, nl > -0.35 ? sunAt(P + g * (0.014 + 0.022 * (1.0 - sat(nl)))) : 0.0); }
  float ring = ringAt(P); vec3 up = uBounce * ring * exp(-max(P.y, 0.0) * 0.35), aoC = mix(vec3(gAo), pow(vec3(gAo), vec3(0.75, 1.0, 1.1)), gSkin), R = reflect(-gV, n);
  vec3 env = around(R, up, ring, rough) + vAmb * 0.35; float f5 = fifth(1.0 - gNv); vec3 Fe = gF0 + (max(vec3(1.0 - rough), gF0) - gF0) * f5;
  vec3 c = al * (gD + (vAmb + ambient(n.y, up)) * aoC) + gS + vAmb * gFuzz * gEdge * 0.35 * al + env * Fe * gAo * mix(1.0, 1.6, wet); if (uGlow.w > 0.0) { vec3 e = texture(uEmis, vUv).rgb * uGlow.rgb; c += (vTint.r < 0.0 ? e.brg : e) * uGlow.w; } o = develop(hazed(c, vP.w, gV), vP.w);
#ifdef ALPHA
  o.a = sat((t.a - 0.45) / max(fwidth(t.a), 0.02) + 0.5) * (vFacts.z < 0.999 ? sat(vFacts.z + (ign(gl_FragCoord.xy) - 0.5) * 0.25) : 1.0);
#elif defined(CUT)
  o.a = sat(vFacts.z + (ign(gl_FragCoord.xy) - 0.5) * 0.25);      // fading: covers this many of the pixel's four samples
#endif
}
