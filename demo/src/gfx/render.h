// The night renderer. The game fills in a Frame (who stands where, which lights are on, where the camera is) and calls draw().
#pragma once
#include <string>
#include <vector>
#include "asset/formats.h"
#include "gfx/gpu.h"

namespace gfx {
constexpr int MAX_LIGHTS = 24, MAX_GLOWS = 16, MAX_PEOPLE = 80;

struct Quality { float scale = 1; int shadowTile = 1024, shadowTaps = 6, beamSteps = 4, aoSamples = 8; bool lens = true; int mostLines = 1440; bool lite = false, extras = true; };      // mostLines: on a sharper screen than this the picture is drawn at this height and enlarged. lite: the phone renderer. extras: glow, beams and motion blur (the player can turn them off)

struct Person {
  int model = -1, key = 0;                                     // key: the same person keeps the same key from frame to frame
  const xform* bones = nullptr; float scale = 1;               // 81 world transforms from poseToWorld()
  const float* morphs = nullptr;                               // face shapes: one weight per shape in the mesh
  vec3 tint{1, 1, 1}, jiggle; float fade = 1, sweat = 0, dust = 0.35f, glow = 1; int wounds = -1; bool shadow = true;
};
struct Prop { int model = -1; vec3 pos; quat rot; float scale = 1; vec3 tint{1, 1, 1}; float fade = 1, glow = 1; int light = -1; bool shadow = true; };   // light: the headlights this pickup owns, which it must not block
struct Light { vec3 pos, dir{0, 0, 1}, color{1, 1, 1}; float power = 0, width = 1, gap = 1.4f; bool shadow = true; };           // width below 0: a round spotlight, -width metres wide to each side for every metre of distance. It is the only light that moves; it throws the shadows of people, not of things
struct Glow { vec3 pos, color; float radius = 3; int own = -1; };      // own: the key of the person who carries it. It lights everything but him
struct Sprite { vec3 pos; float size = 0.1f; vec3 color{1, 1, 1}; float alpha = 1; vec3 stretch; int kind = 0; float turn = 0; };            // kind 0: a puff of dust, 1: a drop or grain, 2: a flash that gives its own light
struct Camera { vec3 eye{0, 1.4f, 4}, at{0, 1.2f, 0}; float fov = 40 * DEG, roll = 0, focus = 4, aperture = 0; };
struct Sky { vec3 top, horizon, ground; vec3 sunDir{0.4f, 0.35f, -0.85f}, sunColor{1, 0.85f, 0.65f}; float sunPower = 0, fill = 1; };      // sunPower 0 is night: the renderer's own dark sky with stars and a moon, and none of this is used. Otherwise: light from the sky (times fill), and a sun that casts shadows
struct Look { float exposure = 1, saturation = 1, vignette = 0.35f, grain = 0.035f, read = 0, hurt = 0, hurtR = -1, fade = 1, bars = 0, bloom = 0.05f, shutter = 0.5f, dust = 1, stars = 1, bounce = 1, moon = 1, wet = 0, blur = 0; };     // wet: puddles, 0 to 1. hurt: red round the picture; hurtR: another amount for its right half. blur: extra smear for a heavy blow
struct Frame {
  Camera cam; Look look; Sky sky; float time = 0; bool cut = false;     // cut: the camera jumped, so don't blend with the last picture
  std::vector<Person> people; std::vector<Prop> props; std::vector<Light> lights; std::vector<Glow> glows; std::vector<Sprite> sprites;
  vec3 flareDir{0.5f, 0.06f, -0.86f}, flareColor{1.0f, 0.42f, 0.10f};
};

bool init(const Quality& q);
void setQuality(const Quality& q);
void setExtras(bool on);                                       // glow, beams, mirrors, motion blur and depth of field: the player can switch them off, whatever the quality
bool phone();                                                  // drawing with the phone renderer: it takes the small meshes in assets/lite
bool loadMaterialFile(const char* path, u32 flags = 0);        // before addModel(). flags: MatFlags that all of them get
int  addModel(const char* path);                               // -1 if it cannot be read
bool ready(const char* prefix);                                // the pictures of all materials whose names begin like this: starts opening them, puts one a frame on the graphics card, true once addModel() will be quick
void dropModel(int model);                                     // gives its memory back; the number may be used again
const Mesh& mesh(int model);
void setStatic(const std::vector<Prop>& props);                // things that never move: drawn every frame, shadows kept
void scatter(int model, const std::vector<vec4>& at);          // many small copies: position and size; turned at random
void clearScatter();

enum { WOUND_BLOOD = 1, WOUND_BRUISE = 2, WOUND_SWEAT = 4, WOUND_DIRT = 8 };
void wound(int who, int model, vec3 bindPos, float radius, vec4 amount, float seed, float drip = 0);     // amount: blood, bruise, sweat, dirt; bindPos on the body at rest
void clearWounds(int who);
void groundMark(float x, float z, float halfW, float halfL, float turn, vec4 amount, int shape, float seed);  // amount: blood, scuff; shape 0 smear, 1 splatter
void clearGround();
float puddle(float x, float z, float wet);                     // how deep the water stands there, 0 to 1: the same puddles the picture shows

void draw(const Frame& f, int w, int h, GLuint target = 0);
mat4 viewProj(const Camera& c, float aspect);                  // without the anti-alias wobble: for putting text over things in the world
struct Timing { float ms = 0; int draws = 0, tris = 0, w = 0, h = 0; }; const Timing& timing();
}
