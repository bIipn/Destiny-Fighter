// Dust, spit, blood drops and sparks: small round pictures that face the camera, lit by the headlights they float through.
#include "lite_common.glsl"
#include "lite_lamps.glsl"
layout(location=0) in vec2 aCorner; layout(location=8) in vec4 iPos; layout(location=9) in vec4 iCol; layout(location=10) in vec4 iVel;      // position, size; colour, opacity; stretch direction, kind + turn
uniform mat4 uVP; uniform vec3 uCamR, uCamU; uniform float uLines; out vec2 vC; out vec4 vCol; out vec4 vP; flat out float vKind; flat out highp float vSeed; out vec3 vLit;
void main() {
  float kind = floor(iVel.w), turn = fract(iVel.w) * 6.2832; vec2 c = vec2(aCorner.x * cos(turn) - aCorner.y * sin(turn), aCorner.x * sin(turn) + aCorner.y * cos(turn)); vec3 P = iPos.xyz, off;
  // a drop is never thinner than a pixel and a half: further away it gets bigger and more see-through instead of turning into a hard square
  float away = dot(vec4(uVP[0][3], uVP[1][3], uVP[2][3], uVP[3][3]), vec4(P, 1.0)), least = 1.5 * away / (uLines * length(vec3(uVP[0][1], uVP[1][1], uVP[2][1]))), size = max(iPos.w, least), thin = iPos.w / size; bool runs = dot(iVel.xyz, iVel.xyz) > 1e-8;
  if (runs) { vec3 s = iVel.xyz; off = normalize(cross(s, uEye - P)) * aCorner.x * size + s * aCorner.y * 0.5; } else off = (uCamR * c.x + uCamU * c.y) * size;
  P += off; gl_Position = uVP * vec4(P, 1.0); vC = aCorner; vCol = vec4(iCol.rgb, iCol.a * (runs ? thin : mix(thin, thin * thin, 0.6)) * sat((away - 0.35) * 2.0)); vP = vec4(P, gl_Position.w); vKind = kind; vSeed = fract(iVel.w); vec3 V = normalize(uEye - P), sum = vec3(0.012), L;
  for (int i = 0; i < uNumLights; i++) { float E = reach(i, iPos.xyz, L), g = max(dot(-L, V), 0.0); g *= g; sum += uL3[i].rgb * E * (0.085 + 0.75 * g * g * g); }
  if (uSun.w > 0.5) { float g = max(dot(-uSun.xyz, V), 0.0); g *= g; sum += uSunCol * (0.10 + 0.55 * g * g * g) * 0.8 + mix(uHorizon, uTop, 0.5) * 0.30; }
  vLit = kind > 0.5 && iCol.a > 0.9 ? sum * 0.55 : sum;      // blood and grit let no light through
}
