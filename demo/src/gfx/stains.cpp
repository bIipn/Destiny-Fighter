// What stays after a splash, for both renderers: specks, trickles and smears painted into skin and clothes, and drops that lie on the ground and on things.
#include "gfx/shared.h"

namespace gfx {
namespace {
struct DabInst { vec2 at, along, across; float part, who; vec4 amount; float shape, low, seed, free; };
struct SpotInst { vec3 at; float seed; vec3 along; float low; vec3 across; float much; };
Shader sDab, sSpot; GLuint gVaos[2], gBufs[2]; std::vector<DabInst> gDabs; std::vector<SpotInst> gSpots; int gPlaces = 0, gNext = 0, gSent = 0; bool gTouched = false, gFresh = false; float gFadeAt = 0;
DabInst inst(const Dab& d) { return {d.at, d.along, d.across, float(d.part), float(d.who), d.amount, float(d.shape), d.low, d.seed, 0}; }
void paint(const DabInst* d, size_t n, GLenum how) {
  gWounds.bind(); glDisable(GL_DEPTH_TEST); glDisable(GL_CULL_FACE); glEnable(GL_BLEND); glBlendEquation(how); glBlendFunc(how == GL_MAX ? GL_ONE : GL_ZERO, how == GL_MAX ? GL_ONE : GL_ONE_MINUS_SRC_COLOR); sDab.use(); sDab.v2("uTexel", {float(WOUND_PARTS) / float(gWounds.w), 2.0f / float(gWounds.h)});
  glBindVertexArray(gVaos[0]); glBindBuffer(GL_ARRAY_BUFFER, gBufs[0]); glBufferData(GL_ARRAY_BUFFER, GLsizeiptr(n * sizeof(DabInst)), d, GL_STREAM_DRAW); glDrawArraysInstanced(GL_TRIANGLE_STRIP, 0, 4, GLsizei(n)); glBlendEquation(GL_FUNC_ADD); glDisable(GL_BLEND); gTouched = true; gTime.draws++;
}
}

int bodyPart(const std::string& n) { const char* ends[] = {"_body", "_head", "_shorts"}; for (int i = 0; i < WOUND_PARTS; i++) { const size_t l = strlen(ends[i]); if (n.size() > l && n.compare(n.size() - l, l, ends[i]) == 0) return i; } return -1; }
bool initStains() {
  const int tile = gQ.lite ? 512 : 1024; gPlaces = gQ.lite ? 900 : 2400; gSpots.resize(size_t(gPlaces)); gWounds.create(tile * WOUND_PARTS, tile * 2, {GL_RGBA8});
  glBindTexture(GL_TEXTURE_2D, gWounds.color[0]); glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR_MIPMAP_LINEAR); glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAX_LEVEL, 3); clearWounds(-1); glGenVertexArrays(2, gVaos); glGenBuffers(2, gBufs);
  for (int i = 0; i < 2; i++) { glBindVertexArray(gVaos[i]); glBindBuffer(GL_ARRAY_BUFFER, gQuad); glEnableVertexAttribArray(0); glVertexAttribPointer(0, 2, GL_FLOAT, GL_FALSE, 8, nullptr); glBindBuffer(GL_ARRAY_BUFFER, gBufs[i]); glBufferData(GL_ARRAY_BUFFER, i ? GLsizeiptr(size_t(gPlaces) * sizeof(SpotInst)) : 64, nullptr, i ? GL_DYNAMIC_DRAW : GL_STREAM_DRAW); instanceAttribs(gBufs[i], i ? 3 : 4, i ? int(sizeof(SpotInst)) : int(sizeof(DabInst))); }
  glBindVertexArray(0); return sDab.load("dab") && sSpot.load("spot");
}

void dab(const Dab& d) { if (gDabs.size() < 1500) gDabs.push_back(inst(d)); }
void spot(const Spot& s) { gSpots[size_t(gNext % gPlaces)] = {s.at, s.seed, s.along, s.low, s.across, s.much}; gNext++; }
void clearSpots() { gNext = gSent = 0; }
void clearWounds(int who) { glBindFramebuffer(GL_FRAMEBUFFER, gWounds.fbo); glEnable(GL_SCISSOR_TEST); glScissor(0, who == 1 ? gWounds.h / 2 : 0, gWounds.w, who < 0 ? gWounds.h : gWounds.h / 2); glClearColor(0, 0, 0, 0); glClear(GL_COLOR_BUFFER_BIT); glDisable(GL_SCISSOR_TEST); gTouched = true; }
void wipe(int who, int part, float gone) { Dab d; d.who = who; d.part = part; d.at = {0.5f, 0.5f}; d.along = {0, 0.5f}; d.across = {0.5f, 0}; d.amount = {gone, 0, gone, gone}; d.shape = gone < 1 ? DAB_ALL_PATCHY : DAB_ALL; d.seed = float(gNext % 7); const DabInst i = inst(d); paint(&i, 1, GL_FUNC_ADD); }

// Before anything else of a picture is drawn. What was painted gets its smaller copies, so that a speck does not sparkle from further away.
void paintStains(float time) {
  if (!gDabs.empty()) { paint(gDabs.data(), gDabs.size(), GL_MAX); gDabs.clear(); gFresh = true; }
  if (time < gFadeAt || time > gFadeAt + 3) { if (gFresh) { DabInst all[2 * WOUND_PARTS]; for (int i = 0; i < 2 * WOUND_PARTS; i++) { Dab d; d.who = i / WOUND_PARTS; d.part = i % WOUND_PARTS; d.at = {0.5f, 0.5f}; d.along = {0, 0.5f}; d.across = {0.5f, 0}; d.amount = {0, 0, 0.09f, 0}; d.shape = DAB_ALL; all[i] = inst(d); } paint(all, 2 * WOUND_PARTS, GL_FUNC_ADD); } gFadeAt = time; }      // blood dries
  if (gTouched) { glActiveTexture(GL_TEXTURE0); glBindTexture(GL_TEXTURE_2D, gWounds.color[0]); glGenerateMipmap(GL_TEXTURE_2D); gTouched = false; }
}

// After the ground and everything that stands on it, into a picture of square roots.
void drawSpots(const mat4& vp, int lines, vec3 stain) {
  const int n = gNext < gPlaces ? gNext : gPlaces; if (!n) return; glBindVertexArray(gVaos[1]); glBindBuffer(GL_ARRAY_BUFFER, gBufs[1]);
  if (gNext - gSent >= gPlaces) gSent = gNext - gPlaces; for (; gSent < gNext; gSent++) { const int i = gSent % gPlaces; glBufferSubData(GL_ARRAY_BUFFER, GLintptr(size_t(i) * sizeof(SpotInst)), sizeof(SpotInst), &gSpots[size_t(i)]); }
  glEnable(GL_DEPTH_TEST); glDepthMask(GL_FALSE); glDisable(GL_CULL_FACE); glEnable(GL_POLYGON_OFFSET_FILL); glPolygonOffset(-1, -2); glEnable(GL_BLEND); glBlendEquation(GL_FUNC_ADD); glBlendFuncSeparate(GL_DST_COLOR, GL_ZERO, GL_ZERO, GL_ONE);
  sSpot.use(); sSpot.m4("uVP", vp); sSpot.f("uLines", float(lines)); sSpot.v3("uStain", stain); sSpot.v3("uRing", {float(n), float(gNext % gPlaces), float(gPlaces)}); glDrawArraysInstanced(GL_TRIANGLE_STRIP, 0, 4, n); glDisable(GL_BLEND); glDisable(GL_POLYGON_OFFSET_FILL); glDepthMask(GL_TRUE); gTime.draws++; gTime.tris += n * 2;
}
}  // namespace gfx
