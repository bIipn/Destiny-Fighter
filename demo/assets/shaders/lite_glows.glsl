// Small lights (a bulb, a window, neon), the gas flare and the moon, for vertex shaders: what they give a surface that faces N.
uniform int uNumGlows; uniform vec4 uGlowPos[MAX_GLOWS]; uniform vec4 uGlowCol[MAX_GLOWS];      // position, how far it reaches; colour
vec3 smallLights(vec3 P, vec3 N) {
  vec3 sum = uFlareCol * sat(dot(N, uFlareDir) * 0.8 + 0.2) * 0.05; float m = sat(dot(N, uMoonDir) * 0.8 + 0.2); sum += uMoon * m * m;
  for (int i = 0; i < uNumGlows; i++) { vec3 d = uGlowPos[i].xyz - P; float r2 = dot(d, d), R = uGlowPos[i].w; if (r2 > R * R) continue; float w = 1.0 - r2 / (R * R); sum += uGlowCol[i].rgb * w * w / (r2 + 0.25) * sat((dot(N, d) * inversesqrt(r2) + 0.25) / 1.25); }
  return sum;
}
// What never moves was told once and for all what the small lights give it (see prepareWorld in lite_world.cpp): colour, and the fourth root of how bright.
uniform float uGlowK; vec3 toldGlow(vec4 a) { float m = a.a * a.a; return a.rgb * (m * m * uGlowK); }
