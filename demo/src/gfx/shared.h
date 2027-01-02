// What the two renderers share: render.cpp draws the film-style picture for the PS5, lite.cpp the light and sharp one for phones.
// Everything here is made in render.cpp.
#pragma once
#include <deque>
#include <string>
#include <unordered_map>
#include <vector>
#include "asset/material.h"
#include "gfx/gpu.h"
#include "gfx/render.h"

namespace gfx {
constexpr int BONE_W = NUM_BONES * 3, GROUND_SIZE = 2048, WOUND_PARTS = 3;
constexpr float CAM_NEAR = 0.08f, CAM_FAR = 4000.0f, PUDDLE_SPAN = 32.0f;

struct Mat { MaterialDef d; GLuint alb = 0, nrm = 0, orm = 0, emis = 0; float head = 0, part = -1; };      // part: which third of the wound map it is painted on. 0 body, 1 head, 2 shorts, -1 not at all (hair, caps)
struct Model { Mesh mesh; GLuint vao = 0, shVao = 0, vbo = 0, ibo = 0, shIbo = 0, inst = 0, shInst = 0, face = 0; int shCount = 0; std::vector<int> mats; bool faceOn = false; vec3 center; float radius = 1; std::vector<vec3> faceD /* for every point: how far it moved, how its normal turned */; std::vector<u8> faceTouched; };
struct PropInst { float r0[4], r1[4], r2[4], tint[4], misc[4]; };                                // three rows of a matrix; colour and fade; misc[0]: glow
struct Scatter { int model; GLuint buf; int count; std::vector<Prop> at; };                      // at: the same pieces one by one, only kept for the phone renderer

extern Quality gQ;
extern std::deque<Model> gModels; int placeModel(Model&& m);     // its number
extern std::vector<Mat> gMats; int keepMaterial(Mat&& m); void dropMaterial(int i);      // its number, which is used again once it is dropped
extern GLuint gWhite, gFlat, gBones, gQuad;                     // plain white, a flat normal map, the bones of everyone in the picture, a square
extern GLuint gPuddles;                                         // how low the ground lies, one channel, PUDDLE_SPAN metres across around the middle: water stands where it is above mix(1, 0.56, wet), see prop.frag
extern bool gWater;                                             // the renderer in use draws puddles; if not, nothing splashes either
extern Target gWounds, gGround;                                 // painted on skin and clothes; painted on the ground
extern std::vector<Prop> gStatic; extern int gStaticVersion;    // what never moves, and a number that goes up when that list or the scattered stones change
extern std::vector<Scatter> gScatter;                           // pebbles and the like
extern std::vector<float> gBoneData;
extern Timing gTime;

// stains.cpp: what blood leaves behind
bool initStains(); void paintStains(float time); void clearSpots(); void drawSpots(const mat4& vp, int lines, vec3 stain);      // stain: what is left of a colour under blood, as a square root
// The sky after dark, as both renderers tell it to their shaders. By day only the first two lines of it count.
struct Night { vec3 moon, moonDir, soil; vec4 far, more; };      // soil: what the ground makes of the light it throws back. far: colour of the haze, how thick it is. more: how much the glow over the horizon is a fire, dust in the air, the moon's disc, clouds by day
Night nightOf(const Frame& f);
void vertexAttribs(bool person);
void instanceAttribs(GLuint buf, int n, int stride, bool fresh = true);          // n vec4 per instance, from location 8 on
void rows(const vec3& p, const quat& q, float s, float* r0, float* r1, float* r2);
vec3 eyeOf(const Model& m);                                     // the left eye of the resting body
void updateFace(Model& m, const float* weights);                // adds up the expressions and sends the result to the graphics card
std::vector<u32> lighten(const Mesh& m, float cell, const std::vector<int>& mats);      // fewer triangles: corners that fall in the same small cube are merged. mats: its materials; those that throw no shadow are left out
}  // namespace gfx
