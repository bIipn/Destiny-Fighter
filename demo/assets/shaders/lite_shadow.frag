#include "common.glsl"
flat in int vLamp; flat in vec4 vL; in float vHigh; layout(location=0) out vec4 o;
#ifdef DOWN
void main() { o = vec4(0.0, 0.0, 0.0, exp(-max(vHigh - 0.012, 0.0) * 3.5)); }
#elif defined(CLOSE)
#include "lite_beam.glsl"
uniform vec4 uArea, uLampPw[8]; uniform vec3 uLampCol[8]; uniform float uPixel; uniform mediump sampler2DArray uMask; uniform mediump sampler2D uLot;      // uLampPw: power, layer (-1: the spotlight, which is in no map) and channel of each lamp in the lamp maps. uLot: all light on level ground, see lite_lot.frag
void main() { // which part of the light there, colour by colour, is this lamp's: that part is gone where its shadow falls
  vec2 g = (gl_FragCoord.xy * uPixel * 2.0 - 1.0) / uArea.z + uArea.xy, u = g / 28.0 + 0.5; vec4 k = uLampPw[vLamp], m = textureLod(uMask, vec3(u, max(k.y, 0.0)), 0.0); int c = int(k.z); float s = c == 0 ? m.x : c == 1 ? m.y : c == 2 ? m.z : m.w; vec3 all = textureLod(uLot, u, 0.0).rgb;
  vec3 P = vec3(g.x, 0.0, g.y), d = P - vL.xyz; float r2 = dot(d, d), E = k.y < 0.0 ? spotAt(P) : k.x * s * s / (r2 + 0.4); o = vec4(uLampCol[vLamp] * (E * vL.w * vL.y * inversesqrt(r2)) / max(all * all * 16.0, vec3(1e-3)), 0.0);
}
#else
#ifdef CROWD
#define STEP 1.0
#else
uniform float uStep;
#define STEP uStep
#endif
void main() { o = vec4(vLamp == 0 ? STEP : 0.0, vLamp == 1 ? STEP : 0.0, vLamp == 2 ? STEP : 0.0, vLamp == 3 ? STEP : 0.0); }
#endif
