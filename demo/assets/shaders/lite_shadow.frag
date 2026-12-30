#include "common.glsl"
flat in int vLamp; in float vHigh; in vec3 vL; layout(location=0) out vec4 o;
#ifdef DOWN
void main() { o = vec4(0.0, 0.0, 0.0, exp(-max(vHigh - 0.012, 0.0) * 16.0)); }
#elif defined(CLOSE)
uniform vec4 uArea; uniform vec4 uMapSize; uniform vec4 uLampPw[8]; uniform mediump sampler2DArray uMask;      // power, layer and channel of each lamp in the lamp maps, 1 / the most light the map can hold
void main() {
  vec2 g = (gl_FragCoord.xy * uMapSize.xy * 2.0 - 1.0) / uArea.z + uArea.xy; vec4 k = uLampPw[vLamp]; vec4 m = texture(uMask, vec3(g / 28.0 + 0.5, k.y)); int c = int(k.z); float s = c == 0 ? m.x : c == 1 ? m.y : c == 2 ? m.z : m.w;
  vec3 d = vec3(g.x, 0.0, g.y) - vL; float r2 = dot(d, d); o = vec4(k.x * 0.5 * s * s * vL.y * inversesqrt(r2) / (r2 + 0.4) * k.w, 0.0, 0.0, 0.0);
}
#else
uniform float uStep;
void main() { o = vec4(vLamp == 0 ? uStep : 0.0, vLamp == 1 ? uStep : 0.0, vLamp == 2 ? uStep : 0.0, vLamp == 3 ? uStep : 0.0); }
#endif
