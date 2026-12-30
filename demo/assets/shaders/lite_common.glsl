// Shared by all of the phone renderer's shaders. The look is the one of the big renderer; only the way it is worked out is cheaper.
#include "common.glsl"
uniform float uExposure; uniform vec3 uEye;
uniform vec3 uSky, uBounce, uFlareDir, uFlareCol, uMoon, uMoonDir;
