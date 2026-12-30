// Half-size depth in metres, for the soft effects. Keeps the nearer pixel in a checkerboard so edges stay honest.
in vec2 vUv; in vec3 vRay; layout(location=0) out vec4 o; uniform sampler2D uDepth, uG1; uniform vec2 uNearFar;
#include "common.glsl"
void main() {
  ivec2 p = ivec2(gl_FragCoord.xy) * 2, lim = textureSize(uDepth, 0) - 1; float a = texelFetch(uDepth, min(p, lim), 0).r, b = texelFetch(uDepth, min(p + ivec2(1, 1), lim), 0).r; bool nearer = ((int(gl_FragCoord.x) + int(gl_FragCoord.y)) & 1) == 0;
  bool pickA = nearer ? a <= b : a > b; vec2 e = texelFetch(uG1, min(pickA ? p : p + ivec2(1, 1), lim), 0).xy; o = vec4(viewDepth(pickA ? a : b, uNearFar), e, 1.0);
}
