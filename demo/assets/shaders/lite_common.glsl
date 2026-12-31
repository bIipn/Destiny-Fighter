// Shared by all of the phone renderer's shaders. The look is the one of the big renderer; only the way it is worked out is cheaper.
#include "common.glsl"
uniform float uExposure; uniform vec3 uEye;
vec3 curve(vec3 c) { return (c * (c + 0.0245786) - 0.000090537) / (c * (0.983729 * c + 0.4329510) + 0.238081); }                  // from light to film, and back again
vec3 uncurve(vec3 v) { vec3 A = 1.0 - 0.983729 * v, B = 0.0245786 - 0.432951 * v; return (sqrt(B * B + 4.0 * A * (0.238081 * v + 0.00009)) - B) / (2.0 * A); }
uniform vec3 uSky, uBounce, uFlareDir, uFlareCol, uMoon, uMoonDir;
uniform vec4 uSun, uFar; uniform vec3 uSunCol, uTop, uHorizon, uOver, uUnder;      // uSun: the way to the sun, and 1 when it is up; at night the rest of this is black. uTop, uHorizon: the sky. uOver, uUnder: what it sheds on things from above and, off the ground, from below. uFar: colour of the haze, how thick it is
