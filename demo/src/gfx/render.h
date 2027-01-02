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
  vec3 tint{1, 1, 1}, jiggle; float fade = 1, sweat = 0, dust = 0.35f, glow = 1, aura = 0; int wounds = -1; bool shadow = true;      // aura: a warm light that comes out of the skin
};
struct Prop { int model = -1; vec3 pos; quat rot; float scale = 1; vec3 tint{1, 1, 1}; float fade = 1, glow = 1; int light = -1; bool shadow = true; float liquid = -1e3f; };   // light: the headlights this pickup owns, which it must not block. liquid: how high in the world what is in a bottle stands
struct Light { vec3 pos, dir{0, 0, 1}, color{1, 1, 1}; float power = 0, width = 1, gap = 1.4f, spread = 1; bool shadow = true, moves = false; };           // width below 0: a round spotlight, -width metres wide to each side for every metre of distance. spread: 2 opens a headlight's beam twice as wide, both ways (a bare bulb, an open door). moves: it follows the fight, like the spotlight on the roof across the lot: nothing about it can be kept from one picture to the next, and it throws the shadows of people, not of things
vec3 rightOf(vec3 dir);                                        // a lamp's own right, which way ever it shines
struct Glow { vec3 pos, color; float radius = 3; int own = -1; };      // own: the key of the person who carries it. It lights everything but him
struct Sprite { vec3 pos; float size = 0.1f; vec3 color{1, 1, 1}; float alpha = 1; vec3 stretch; int kind = 0; float turn = 0; };            // kind 0: a puff of dust, 1: a drop or grain, 2: a flash that gives its own light, 3: a tongue of fire, 4: a soft shine round something bright
struct Drop { vec3 a; float ra = 0.001f; vec3 b; float rb = 0.001f; float blood = 1, alpha = 1, seed = 0, specks = 0; };      // something wet in the air, drawn sharp: a bead (a and b in one place), a streak, or a piece of a string that is thinner at one end. ra, rb: half its thickness. blood: 1, or 0 for water. specks above 0: no solid piece but a cloud of fine spray, this many rows long, and seed is a number of its own; of a solid piece seed says how much of a streak it is: 1 is thin and pale at the end it comes from
struct Camera { vec3 eye{0, 1.4f, 4}, at{0, 1.2f, 0}; float fov = 40 * DEG, roll = 0, focus = 4, aperture = 0; };
// sunPower 0 is night: stars, a moon, and the glow of something over the horizon (Frame::flareDir). Otherwise light from the sky (times fill), and a sun that casts shadows.
struct Sky {
  vec3 top{0.0016f, 0.0020f, 0.0042f}, horizon{0.0070f, 0.0078f, 0.0115f}, ground{0.34f, 0.29f, 0.22f};      // ground: what comes back up from it, by day; at night its colour only
  vec3 sunDir{0.4f, 0.35f, -0.85f}, sunColor{1, 0.85f, 0.65f}; float sunPower = 0, fill = 1;
  vec3 over{0.0045f, 0.0055f, 0.0090f}, rim{0.020f, 0.012f, 0.006f}, moonDir;      // night: what the dark sky gives everything that faces up; far lights low all round; where the moon is (nothing: opposite the glow)
  float haze = 1, clouds = 1, flame = 1;                        // how thick the air is; how much thin cloud there is by day; flame: the glow is a fire (1) or the light of a whole town (0)
};
struct Look { float exposure = 1, saturation = 1, vignette = 0.35f, grain = 0.035f, read = 0, hurt = 0, hurtR = -1, fade = 1, bars = 0, bloom = 0.05f, shutter = 0.5f, dust = 1, stars = 1, bounce = 1, moon = 1, wet = 0, blur = 0, glass = -1, distance = 1; vec2 glassAt{0.5f, 0.5f}; };     // wet: puddles, 0 to 1. hurt: red round the picture; hurtR: another amount for its right half. blur: extra smear for a heavy blow. glass: seconds since something hit the glass of the camera, and where; below 0: nothing did. distance: how much of their light the painted far views keep
struct Frame {
  Camera cam; Look look; Sky sky; float time = 0; bool cut = false;     // cut: the camera jumped, so don't blend with the last picture
  std::vector<Person> people; std::vector<Prop> props; std::vector<Light> lights; std::vector<Glow> glows; std::vector<Sprite> sprites; std::vector<Drop> drops;
  vec3 flareDir{0.5f, 0.06f, -0.86f}, flareColor{1.0f, 0.42f, 0.10f};
};

bool init(const Quality& q);
void setQuality(const Quality& q);
void setExtras(bool on);                                       // glow, beams, mirrors, motion blur and depth of field: the player can switch them off, whatever the quality
bool phone();                                                  // drawing with the phone renderer: it takes the small meshes in assets/lite
bool loadMaterialFile(const char* path, u32 flags = 0);        // before addModel(). flags: MatFlags that all of them get
bool loadMaterialFolder(const char* folder);                   // the materials.txt of a place, "env/plaza/": names of pictures without a slash lie in that folder
int  addModel(const char* path);                               // -1 if it cannot be read
bool ready(const char* prefix);                                // the pictures of all materials whose names begin like this: starts opening them, puts one a frame on the graphics card, true once addModel() will be quick
int openAhead(const char* model);                              // the same for one model file, one small piece of work for each call. 0: nothing to do but wait, 1: call again, 2: addModel() will be quick
void dropModel(int model);                                     // gives its memory back; the number may be used again
const Mesh& mesh(int model);
void setStatic(const std::vector<Prop>& props);                // things that never move: drawn every frame, shadows kept
void scatter(int model, const std::vector<vec4>& at);          // many small copies: position and size; turned at random
void clearScatter();

enum { WOUND_BLOOD = 1, WOUND_BRUISE = 2, WOUND_SWEAT = 4, WOUND_DIRT = 8 };
void wound(int who, int model, vec3 bindPos, float radius, vec4 amount, float seed, float drip = 0);     // amount: blood, bruise, sweat, dirt; bindPos on the body at rest
void clearWounds(int who);
int bodyPart(const std::string& material);                     // which part of a person something is, by the name of its material: 0 body, 1 head, 2 shorts, -1 what nothing is painted on (hair, caps)
enum DabShape { DAB_DROP, DAB_RUN, DAB_SMEAR, DAB_SOAK, DAB_ALL_PATCHY, DAB_ALL };
struct Dab { int who = 0, part = 0; vec2 at, along, across; vec4 amount; int shape = DAB_DROP; float low = 0, seed = 0; };      // something small painted into him. part: 0 body, 1 head, 2 shorts; at: on the picture of that part, along and across: half its size there; amount: blood, bruise, freshness, dirt; low: how flat a drop came in, which gives it a tail
void dab(const Dab& d);
void wipe(int who, int part, float gone);                      // somebody goes over him with a towel: this much of blood and dirt comes off
struct Spot { vec3 at, along, across; float low = 0, much = 1, seed = 0; };      // a drop that has landed on the ground or on a thing: half its length the way it flew, half its width. low 2: not a drop but a smear
void spot(const Spot& s);
void groundMark(float x, float z, float halfW, float halfL, float turn, vec4 amount, int shape, float seed);  // amount: blood, scuff; shape 0 smear, 1 splatter
void clearGround();
float puddle(float x, float z, float wet);                     // how deep the water stands there, 0 to 1: the same puddles the picture shows

void draw(const Frame& f, int w, int h, GLuint target = 0);
void blank(int w, int h, GLuint target = 0);                   // a black picture, for a screen that shows nothing of the world
mat4 viewProj(const Camera& c, float aspect);                  // without the anti-alias wobble: for putting text over things in the world
struct Timing { float ms = 0; int draws = 0, tris = 0, w = 0, h = 0; }; const Timing& timing();
}
