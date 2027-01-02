// Something small painted into a man's skin or clothes, straight into his wound map.
#include "common.glsl"
#include "splat.glsl"
layout(location=0) in vec2 aCorner; layout(location=8) in vec4 iAt; layout(location=9) in vec4 iAcross; layout(location=10) in vec4 iAmount; layout(location=11) in vec4 iShape;      // where on his own picture, and half the length; half the width, which part of him, which man; blood, bruise, freshness, dirt; what it is, how low it came in, a number of its own
uniform vec2 uTexel; out vec2 vP, vUv; flat out vec4 vAmount, vShape; flat out float vDots;      // vDots: half its width in dots of the picture
void main() {
  float a = max(length(iAcross.xy / uTexel), 0.01), b = max(length(iAt.zw / uTexel), 0.01), ga = max(0.75 / a, 1.0), gb = max(0.75 / b, 1.0), drop = iShape.x < 0.5 ? 1.0 : 0.0; vec2 rim = vec2(1.0) + vec2(1.7 / (a * ga), 1.7 / (b * gb)) * (iShape.x < 1.5 ? 1.0 : 0.0);      // never thinner than a dot, and room around it for the slope of its edge
  vP = mix(aCorner, splatCorner(aCorner, iShape.y), drop) * rim; if (iShape.x > 1.5) vP *= 1.3; vAmount = iAmount; vShape = iShape; vDots = min(a * ga, b * gb);
  vUv = iAt.xy + iAcross.xy * (vP.x * ga) + iAt.zw * (vP.y * gb); gl_Position = vec4((vUv + iAcross.zw) * vec2(2.0 / 3.0, 1.0) - 1.0, 0.0, 1.0);
}
