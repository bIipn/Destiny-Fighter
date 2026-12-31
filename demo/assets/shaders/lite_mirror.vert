// What the puddles mirror. Every few pixels of the last picture become a dot: back to where it was in the world, then through the water, then to where the camera sees it now.
#include "lite_common.glsl"
uniform mat4 uVP; uniform sampler2D uOld; uniform vec3 uOldEye, uOldX, uOldY, uOldZ; uniform vec2 uOldUse, uOldPx; uniform vec2 uGrid; uniform float uDot, uDay;      // uOld: colour as the film shows it (square root), and in alpha how far away it is
out vec4 vC;
void main() {
  vec2 u = (vec2(gl_VertexID % int(uGrid.x), gl_VertexID / int(uGrid.x)) + 0.5) / uGrid; gl_Position = vec4(3.0, 3.0, 3.0, 1.0); gl_PointSize = uDot; vC = vec4(0.0);
  vec4 a = textureLod(uOld, u * uOldUse + uOldPx * vec2(-1.0, -1.0), 0.0), b = textureLod(uOld, u * uOldUse + uOldPx * vec2(1.0, -1.0), 0.0), c = textureLod(uOld, u * uOldUse + uOldPx * vec2(-1.0, 1.0), 0.0), d = textureLod(uOld, u * uOldUse + uOldPx * vec2(1.0, 1.0), 0.0);
  float near = max(max(a.a, b.a), max(c.a, d.a)), z = 4.0 / max(near, 0.006) - 4.0; if (near < 0.004 && uDay < 0.5) return;      // the night sky is worked out in the ground shader
  vec2 s = u * 2.0 - 1.0; vec3 P = uOldEye + (uOldX * s.x + uOldY * s.y + uOldZ) * z; if (P.y < 0.03) return;      // the ground does not mirror itself
  gl_Position = uVP * vec4(P.x, -P.y, P.z, 1.0); vec3 q = min((a.rgb * a.rgb + b.rgb * b.rgb + c.rgb * c.rgb + d.rgb * d.rgb) * 0.25, vec3(0.97)); vec2 e = smoothstep(vec2(0.0), vec2(0.07), u) * smoothstep(vec2(0.0), vec2(0.07), 1.0 - u);
  vC = vec4(sqrt(min(uncurve(q) / uExposure, vec3(4.0)) * 0.25), e.x * e.y);
}
