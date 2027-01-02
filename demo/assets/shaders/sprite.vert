// Dust, spit, blood drops and sparks: little pictures that face the camera, lit by the headlights they float through.
#include "common.glsl"
#include "lights.glsl"
layout(location=0) in vec2 aCorner; layout(location=8) in vec4 iPos; layout(location=9) in vec4 iCol; layout(location=10) in vec4 iVel;      // position, size; colour, opacity; stretch direction, kind + turn
uniform mat4 uVP; uniform vec3 uEye, uCamR, uCamU; uniform float uFar; uniform vec2 uInvSize; out vec2 vC; out vec4 vCol; out float vZ; flat out float vKind; flat out float vSeed; out vec3 vLit;
void main() {
  float kind = floor(iVel.w), turn = fract(iVel.w) * 6.2832; vec3 r = uCamR, u = uCamU; vec2 c = vec2(aCorner.x * cos(turn) - aCorner.y * sin(turn), aCorner.x * sin(turn) + aCorner.y * cos(turn)); vec3 P = iPos.xyz, off;
  // a drop is never thinner than a pixel and a half: further away it gets bigger and more see-through instead of turning into a hard red square
  float away = dot(vec4(uVP[0][3], uVP[1][3], uVP[2][3], uVP[3][3]), vec4(P, 1.0)), least = 1.5 * away * uInvSize.y / length(vec3(uVP[0][1], uVP[1][1], uVP[2][1])), size = max(iPos.w, least), thin = iPos.w / size; bool runs = dot(iVel.xyz, iVel.xyz) > 1e-8;
  if (runs) { vec3 s = iVel.xyz, side = normalize(cross(s, uEye - P)); off = side * aCorner.x * size + s * aCorner.y * 0.5; } else off = (r * c.x + u * c.y) * size;
  P += off; gl_Position = uVP * vec4(P, 1.0); vC = aCorner; vCol = vec4(iCol.rgb, iCol.a * (runs ? thin : mix(thin, thin * thin, 0.6))); vZ = gl_Position.w; vKind = kind; vSeed = fract(iVel.w); vec3 V = normalize(uEye - P), sum = vec3(0.0);
  for (int i = 0; i < uNumLights; i++) { float pw = uL0[i].w; if (pw <= 0.0) continue; vec3 d = iPos.xyz - uL0[i].xyz, q = toLight(i, d); float b = beam(q, uL2[i].w); if (b < 0.01) continue; float r2 = dot(d, d), g = dot(d, V) / sqrt(r2); sum += uL3[i].rgb * pw * b / (r2 + 0.4) * (0.085 + 0.75 * pow(max(g, 0.0), 6.0)) * shadowTap(i, q, vec2(0.0), 0.05); }
  if (uDay == 1) sum += uSunCol * ((0.10 + 0.55 * pow(max(dot(-uSunDir, V), 0.0), 6.0)) * sunTap(iPos.xyz, vec2(0.0), sunSquare(iPos.xyz))) + mix(uHorizon, uTop, 0.5) * 0.30;
  vLit = sum + vec3(0.01);
}
