// Something wet in the air, for both renderers: a bead, a streak, a piece of a string that is thinner at one end, or a cloud of specks.
// It is drawn on a flat piece that faces the camera. What it looks like comes from how thick it is at each spot: blood lets a little red through at the edges and in thin strings and is nearly black where it is thick; water is clear, and a lamp behind it lights it up.
#ifdef CORNERS
layout(location=0) in vec2 aCorner; layout(location=8) in vec4 iOne; layout(location=9) in vec4 iTwo; layout(location=10) in vec4 iWhat;      // one end and half its thickness, the other end and its; 1 blood to 0 water, how much there is of it, a number of its own, rows of specks (0: one solid piece)
uniform mat4 uVP; uniform float uLines;
out highp vec2 vAt; flat out highp vec4 vForm; flat out vec4 vWhat; flat out vec3 vFront, vBack, vShine; flat out vec2 vHot; flat out float vMist;      // vAt, vForm: all in millimetres on the flat piece; across and along; half thickness at each end, length, one pixel
vec3 gSide, gAlong, gMiddle, gToEye, gFront, gBack, gShine; vec2 gHot; float gMost;
void place(vec3 eye) {
  vec3 A = iOne.xyz, B = iTwo.xyz; gMiddle = (A + B) * 0.5; gToEye = normalize(eye - gMiddle); vec3 s = B - A; s -= gToEye * dot(s, gToEye); float len = length(s);
  gAlong = len > 1e-5 ? s / len : normalize(cross(gToEye, abs(gToEye.y) < 0.9 ? vec3(0.0, 1.0, 0.0) : vec3(1.0, 0.0, 0.0))); gSide = cross(gAlong, gToEye);
  float away = dot(vec4(uVP[0][3], uVP[1][3], uVP[2][3], uVP[3][3]), vec4(gMiddle, 1.0)), px = 2.0 * max(away, 0.05) / (uLines * length(vec3(uVP[0][1], uVP[1][1], uVP[2][1])));
  // never thinner than a pixel and a half: further away it gets more see-through instead
  float ra = max(iOne.w, 0.75 * px), rb = max(iTwo.w, 0.75 * px), thin = iWhat.w > 0.0 ? 1.0 : (iOne.w + iTwo.w) / (ra + rb), wide = max(ra, rb) + 0.5 * px, along = aCorner.y < 0.0 ? -ra - 0.5 * px : len + rb + 0.5 * px;
  thin = mix(thin * thin, thin, sat(len / (4.0 * max(ra, rb)))); vec3 P = A - gToEye * dot(A - gMiddle, gToEye) + gAlong * along + gSide * (aCorner.x * wide); gl_Position = uVP * vec4(P, 1.0);
  vAt = vec2(aCorner.x * wide, along) * 1000.0; vForm = vec4(ra, rb, len, px) * 1000.0; vWhat = vec4(iWhat.x, iWhat.y * thin * sat((away - 0.30) * 3.0), iWhat.z, iWhat.w); gFront = gBack = gShine = vec3(0.0); gHot = vec2(0.0); gMost = 0.0;
}
// One light: E how strong it is there, L the way to it.
void shineOn(vec3 E, vec3 L) {
  float g = dot(L, gToEye); gFront += E * (0.25 + 0.25 * g); float b = max(-g, 0.0); b *= b; gBack += E * (0.05 + 0.95 * b * b); vec3 H = normalize(L + gToEye); float e = 1.0 - max(dot(H, gToEye), 0.0), e2 = e * e; vec3 f = E * (0.045 + 0.95 * e2 * e2 * e); float m = f.r + f.g + f.b; gShine += f; if (m > gMost) { gMost = m; gHot = vec2(dot(H, gSide), dot(H, gAlong)); }
}
// However strong the lamp, on film blood stays darker than the skin beside it: past this much light (times the exposure) it hardly gets brighter.
vec3 tame(vec3 c, float most) { float x = max(c.r, max(c.g, c.b)) * uExposure / most; return c / sqrt(1.0 + x * x); }
void finish(vec3 soft) { float b = iWhat.x; vFront = tame(gFront + soft, mix(3.0, 1.3, b)); vBack = tame(gBack + soft * 0.6, mix(6.0, 1.2, b)); vShine = tame(gShine, mix(1.2, 0.5, b)); vHot = gHot; vec3 c = (vFront + vBack) * uExposure; vMist = sat(0.5 * max(c.r, max(c.g, c.b))); }      // a mist shows by the light it throws: against a bright sky it must not look like smoke
#else
in highp vec2 vAt; flat in highp vec4 vForm; flat in vec4 vWhat; flat in vec3 vFront, vBack, vShine; flat in vec2 vHot; flat in float vMist;
// Its colour, and how much of what lies behind it covers.
vec4 wet() {
  highp float t = clamp(vAt.y / max(vForm.z, 0.001), 0.0, 1.0), r = mix(vForm.x, vForm.y, t); highp vec2 d = vec2(vAt.x, vAt.y - t * vForm.z); float much = vWhat.y, px = vForm.w, real = r; vec4 rest = vec4(0.0);
  if (vWhat.w > 0.0) {      // a cloud: one speck somewhere in each field, sharp and small, drawn out a little the way it flies
    highp vec2 field = vec2(r / 3.0, vForm.z / vWhat.w), g = vec2(vAt.x / field.x + 3.0, vAt.y / field.y); if (g.x < 0.0 || g.x > 6.0 || g.y < 0.0 || g.y > vWhat.w) return vec4(0.0);
    vec2 c = floor(g); float h1 = hash12(c + vWhat.z * 37.0), h2 = hash12(c + vWhat.z * 61.0 + 9.0), h3 = hash12(c + vWhat.z * 83.0 + 21.0); float puff = vWhat.y * mix(0.012, 0.34 * (0.25 + 0.75 * vMist), vWhat.x) * sat(1.0 - abs(g.x / 3.0 - 1.0)) * sat(g.y / vWhat.w * 5.0) * sat((1.0 - g.y / vWhat.w) * 2.0); vec4 mist = vec4(mix(vec3(0.5), vec3(0.13, 0.0105, 0.0085), vWhat.x) * (vFront + vBack), puff); if (h3 < 0.25) return mist; rest = mist;
    d = (g - c - vec2(0.2 + 0.6 * h1, 0.2 + 0.6 * h2)) * field; real = 0.25 + 1.1 * h3 * h3 * h3; d.y *= 0.55; r = max(real, 0.75 * px); much *= real * real / (r * r) * (1.0 - 0.5 * abs(g.x / 3.0 - 1.0));
  }
  float q = length(d) / r, cover = clamp((1.0 - q) * r / px + 0.5, 0.0, 1.0) * much; if (cover <= 0.003) return rest;
  float h = sqrt(max(1.0 - q * q, 0.0)); if (vWhat.w == 0.0) { cover *= mix(1.0, (0.25 + 0.75 * t) * (0.35 + 0.65 * h), vWhat.z); h = mix(h, 1.0, 0.75 * vWhat.z); }      // so fast that it is only a veil: no round shape to be seen, and the way it came is fading
  vec2 n = d / r, a = n - vHot, b = n + vHot * 0.62; float thick = 2.0 * real * max(h, 0.12);
  float glint = exp(-22.0 * (a.x * a.x + 0.35 * a.y * a.y)) * mix(2.0, 0.5, sat(vForm.z / (8.0 * r))) * smoothstep(0.7, 2.2, r / px); vec3 through = exp(-vec3(0.95, 8.0, 10.0) * thick);
  vec3 blood = vec3(mix(0.40, 0.26, smoothstep(1.0, 4.0, r / px)), 0.0115, 0.0092) * vFront * (0.5 + 0.5 * h) + through * vBack * vec3(0.34, 0.12, 0.09) + vShine * 0.10, water = vBack * (0.12 + 2.6 * exp(-7.0 * dot(b, b))) * vec3(0.96, 1.0, 1.0) + vFront * 0.05;
  float body = mix(0.16 + 0.20 * q * q, 0.97 - 0.45 * exp(-thick * 2.2), vWhat.x), lift = mix(0.55 * exp(-7.0 * dot(b, b)), 0.0, vWhat.x); vec3 c = mix(water, blood, vWhat.x);
  float all = clamp(max(body, lift) + glint * 0.5, 0.0, 1.0) * cover; c += vShine * glint; if (rest.a > 0.0) c = mix(max(c, rest.rgb * (1.6 - vWhat.x)), rest.rgb, rest.a * (1.0 - all)); return vec4(c, max(all, rest.a));
}
#endif
