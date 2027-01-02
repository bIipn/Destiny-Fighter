// Shared by all of the phone renderer's shaders. The look is the one of the big renderer; only the way it is worked out is cheaper.
// mediump: half the digits, which is plenty for colours, light and directions, and phones do two such sums for the price of one. What a vertex and a pixel shader are both told has to say here which of the two it is.
#include "common.glsl"
uniform mediump float uExposure; uniform highp vec3 uEye;
mediump vec3 curve(mediump vec3 c) { return (c * (c + 0.0245786) - 0.000090537) / (c * (0.983729 * c + 0.4329510) + 0.238081); }                  // from light to film, and back again
mediump vec3 uncurve(mediump vec3 v) { mediump vec3 A = 1.0 - 0.983729 * v, B = 0.0245786 - 0.432951 * v; return (sqrt(B * B + 4.0 * A * (0.238081 * v + 0.00009)) - B) / (2.0 * A); }
uniform mediump vec3 uSky, uBounce, uFlareDir, uFlareCol, uMoon, uMoonDir, uRim; uniform mediump vec4 uMore;      // uRim: far lights low all round at night. uMore: see Night in shared.h
uniform mediump vec4 uSun, uFar; uniform mediump vec3 uSunCol, uTop, uHorizon, uOver, uUnder;      // uSun: the way to the sun, and 1 when it is up; at night the rest of this is black, but for uTop, uHorizon: the sky. uOver, uUnder: what it sheds on things from above and, off the ground, from below. uFar: colour of the haze, how thick it is
