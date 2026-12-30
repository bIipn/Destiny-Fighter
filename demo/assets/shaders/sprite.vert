// Dust, spit, blood drops and sparks: little pictures that face the camera, lit by the headlights they float through.
#include "common.glsl"
#include "lights.glsl"
layout(location=0) in vec2 aCorner; layout(location=8) in vec4 iPos; layout(location=9) in vec4 iCol; layout(location=10) in vec4 iVel;      // position, size; colour, opacity; stretch direction, kind + turn
uniform mat4 uVP; uniform vec3 uEye, uCamR, uCamU; uniform float uFar; out vec2 vC; out vec4 vCol; out float vZ; flat out float vKind; out vec3 vLit;
void main() {
  float kind = floor(iVel.w), turn = fract(iVel.w) * 6.2832; vec3 r = uCamR, u = uCamU; vec2 c = vec2(aCorner.x * cos(turn) - aCorner.y * sin(turn), aCorner.x * sin(turn) + aCorner.y * cos(turn)); vec3 P = iPos.xyz, off;
  if (dot(iVel.xyz, iVel.xyz) > 1e-8) { vec3 s = iVel.xyz, side = normalize(cross(s, uEye - P)); off = side * aCorner.x * iPos.w + s * aCorner.y * 0.5; } else off = (r * c.x + u * c.y) * iPos.w;
  P += off; gl_Position = uVP * vec4(P, 1.0); vC = aCorner; vCol = iCol; vZ = gl_Position.w; vKind = kind; vec3 V = normalize(uEye - P), sum = vec3(0.0);
  for (int i = 0; i < uNumLights; i++) { float pw = uL0[i].w; if (pw <= 0.0) continue; vec3 d = iPos.xyz - uL0[i].xyz, q = toLight(i, d); float b = beam(q, uL2[i].w); if (b < 0.01) continue; float r2 = dot(d, d), g = dot(d, V) / sqrt(r2); sum += uL3[i].rgb * pw * b / (r2 + 0.4) * (0.085 + 0.75 * pow(max(g, 0.0), 6.0)) * shadowTap(i, q, vec2(0.0), 0.05); }
  vLit = sum + vec3(0.01);
}
