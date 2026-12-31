#include "gfx/lite_parts.h"
#include "platform/platform.h"

namespace gfx::lite {
namespace {
constexpr int SUN = 2048; constexpr float AROUND = 24.0f, TALL = 5.0f;      // the picture's size; how far from the middle of the lot, and how high, things still throw shadows in it, in metres
Shader sThings, sPeople; GLuint gMap = 0, gFbo = 0, gNone = 0; mat4 gSee, gSeeUv;

GLuint depthPicture(int size) {
  GLuint t; glGenTextures(1, &t); glBindTexture(GL_TEXTURE_2D, t); glTexImage2D(GL_TEXTURE_2D, 0, GL_DEPTH_COMPONENT24, size, size, 0, GL_DEPTH_COMPONENT, GL_UNSIGNED_INT, nullptr);
  for (GLenum p : {GL_TEXTURE_MIN_FILTER, GL_TEXTURE_MAG_FILTER}) glTexParameteri(GL_TEXTURE_2D, p, GL_LINEAR); for (GLenum p : {GL_TEXTURE_WRAP_S, GL_TEXTURE_WRAP_T}) glTexParameteri(GL_TEXTURE_2D, p, GL_CLAMP_TO_EDGE); glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_COMPARE_MODE, GL_COMPARE_REF_TO_TEXTURE); glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_COMPARE_FUNC, GL_LEQUAL); return t;
}
bool make() {                                                   // only made when the sun comes up: the night needs none of it
  if (gFbo) return true;
  if (!sThings.load("lite_depth", "#define THINGS") || !sPeople.load("lite_depth")) return false;
  gMap = depthPicture(SUN); glGenFramebuffers(1, &gFbo); glBindFramebuffer(GL_FRAMEBUFFER, gFbo); glFramebufferTexture2D(GL_FRAMEBUFFER, GL_DEPTH_ATTACHMENT, GL_TEXTURE_2D, gMap, 0); GLenum none = GL_NONE; glDrawBuffers(1, &none); glReadBuffer(GL_NONE);
  if (glCheckFramebufferStatus(GL_FRAMEBUFFER) != GL_FRAMEBUFFER_COMPLETE) logf("the sun's shadow picture is not usable"); return true;
}
}  // namespace

void sunShadows(const Frame& f) {
  if (!gNone) gNone = depthPicture(1);
  if (f.sky.sunPower <= 0 || !make()) return;
  // the lot as the sun sees it: a flat view that just holds the ground and everything up to TALL
  vec3 z = normalize(f.sky.sunDir), x = normalize(cross(vec3{0, 1, 0}, z)), y = cross(z, x); float lean = maxf(z.y, 0.05f), half = AROUND * lean + TALL * 0.5f * y.y + 0.3f, mid = TALL * 0.5f * y.y, deep = AROUND * sqrtf(1 - lean * lean) + TALL;
  mat4 m; vec3 a = x * (1 / AROUND), b = y * (1 / half), c = z * (-1 / deep); for (int i = 0; i < 3; i++) { m.m[i * 4] = a[i]; m.m[i * 4 + 1] = b[i]; m.m[i * 4 + 2] = c[i]; m.m[i * 4 + 3] = 0; } m.m[12] = 0; m.m[13] = -mid / half; m.m[14] = 0; m.m[15] = 1; gSee = m;
  mat4 to; to.m[0] = to.m[5] = to.m[10] = to.m[12] = to.m[13] = to.m[14] = 0.5f; gSeeUv = to * gSee;
  glBindFramebuffer(GL_FRAMEBUFFER, gFbo); glViewport(0, 0, SUN, SUN); glEnable(GL_DEPTH_TEST); glDepthFunc(GL_LEQUAL); glDepthMask(GL_TRUE); glDisable(GL_BLEND); glClear(GL_DEPTH_BUFFER_BIT);
  if (const Still& st = stillShadows(); st.count) { glDisable(GL_CULL_FACE); glEnable(GL_POLYGON_OFFSET_FILL); glPolygonOffset(2, 8); sThings.use(); sThings.m4("uSee", gSee); glBindVertexArray(st.vao); glDrawArrays(GL_TRIANGLES, 0, st.count); drawn(st.count / 3); glDisable(GL_POLYGON_OFFSET_FILL); }
  glEnable(GL_CULL_FACE); glCullFace(GL_FRONT); sPeople.use(); sPeople.tex("uPeople", 0, gPeople); sPeople.m4("uSee", gSee);
  for (size_t i = 0; i < gCast.size();) {                       // everyone of one kind stands next to each other in the list: one call for all of them
    const Someone& s = gCast[i]; size_t e = i + 1; while (e < gCast.size() && gCast[e].model == s.model) e++;
    if (length(flat(s.middle)) < AROUND + 8) drawBody(sPeople, s, int(e - i)); i = e;
  }
  glCullFace(GL_BACK);
}

void sunLight(Shader& s, const Frame& f) {
  const Sky& k = f.sky; bool up = k.sunPower > 0; vec3 none, sun = up ? k.sunColor * k.sunPower : none, dir = normalize(k.sunDir), over = up ? lerp(k.horizon, k.top, 0.60f) * k.fill : none, under = (sun * maxf(dir.y, 0.04f) + over * 0.7f) * k.ground;
  s.v4("uSun", V4(dir, up ? 1.0f : 0.0f)); s.v3("uSunCol", sun); s.v3("uTop", up ? k.top : none); s.v3("uHorizon", up ? k.horizon : none); s.v3("uOver", over); s.v3("uUnder", up ? under : none); s.m4("uSunVP", gSeeUv); s.tex("uSunMap", 8, up && gMap ? gMap : gNone);
  s.v4("uFar", up ? V4(lerp(k.horizon, k.top, 0.04f), 0.0022f) : V4(vec3{0.006f, 0.0065f, 0.009f} + f.flareColor * 0.004f + vec3{0.55f, 0.72f, 1.0f} * (0.024f * f.look.moon * 0.18f), 0.0035f));
}
}  // namespace gfx::lite
