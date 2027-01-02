// How the pieces of the phone renderer fit together: lite.cpp puts the picture together, lite_people.cpp draws people, lite_world.cpp trucks, icehouse and ground,
// lite_ground.cpp keeps the lamp maps, the shadows on the ground and the puddles, lite_sun.cpp the sun, lite_pictures.cpp reads the pictures that go on all of it.
#pragma once
#include <vector>
#include "gfx/lite.h"
#include "gfx/lite_mesh.h"

namespace gfx::lite {
using Defs = std::unordered_map<std::string, MaterialDef>;
constexpr float LOT = 14.0f, LOSS_SIZE = 8.0f;                  // the lamp maps reach this far from the middle, each way; the fighters' own shadow map is this wide, in metres
constexpr int MASK = 512, LIGHT = 384, MAX_LAYERS = 6, LOSS = 512, CLOSE_LAMPS = 6, FAR_LAMPS = 6, SHADOW_LAMPS = 3, SHADOW_TILE = 512;

// ---- what this picture looks at
struct View { const Frame* f = nullptr; float asp = 1, th = 1; vec3 eye, fwd, right, up, rayX, rayY, side[4], bounce; mat4 vp; int columns = 1280, lines = 720; vec2 use{1, 1}; };      // side: the four sides of the view, pointing outward. columns, lines: pixels; use: which part of the full-size pictures they fill
bool inView(const View& v, vec3 middle, float r);
bool inView(const View& v, vec3 lo, vec3 hi);
struct Lamp { vec3 pos, dir, right, up, color; float power = 0, half = 0, width = 1; bool shadow = false, moves = false; u64 key = 0; bool spot() const { return width < 0 && moves; } };      // one Light, ready to use. right, up: shorter than one metre where its beam is spread wider. key: changes when it moves. spot: the round spotlight, the only one that moves all the time
extern std::vector<Lamp> gLamps;
float reach(const Lamp& l, vec3 p);                             // light of one lamp at a point, shadows aside
void begin(Shader& s, const View& v, bool lamps);               // makes it the current shader and, once per picture, tells it about the camera, the air and all lamps
// Hair, grass, wire, whoever fades: soft edges come from the four samples of each pixel, so the order does not matter. Their alpha says how much of the pixel is covered,
// so it cannot say how far away they are, as it does for everything else (see develop in lite_surface.glsl). The blending puts that in: howFar before each draw.
void softEdges(bool on);
void howFar(const View& v, vec3 middle);
void rays(Shader& s, const View& v);                            // for passes over the whole screen
extern bool gSunny;                                             // is the sun up in this picture?
struct Shaders {                                                // one shader twice: for the night, and with the sun in it. The second one is only made when the sun first comes up
  Shader night, day; const char *name = "", *defines = "", *vert = nullptr;
  bool load(const char* n, const char* d = "", const char* v = nullptr) { name = n; defines = d; vert = v; return night.load(n, d, v); }
  Shader& now() { if (!gSunny) return night; if (!day.id) day.load(name, (std::string(defines) + "\n#define SUN").c_str(), vert); return day; }
};
void spotlight(Shader& s);                                      // for shaders that work the spotlight out by themselves
struct LastPicture { GLuint tex = 0; vec3 eye, x, y, z; vec2 use{1, 1}, px{1, 1}; bool ok = false; }; extern LastPicture gLast;      // the picture before this one, for the puddles: the camera it was taken with; which part of the texture it fills, the size of a pixel
void glows(Shader& s, const std::vector<Glow>& g);             // tells the shader about these small lights (see lite_glows.glsl)
void drawn(int tris);                                           // counts one draw
#ifdef LITE_STATS                                               // for measuring: what each step costs, in the log
void step(const char* name);
#else
inline void step(const char*) {}
#endif

// ---- pictures
struct Pair { GLuint color = 0, relief = 0; };                  // colour with skin or cut-out in the fourth channel; normal, roughness and shade
struct Stack {                                                  // many pictures of one size behind one name
  int size = 256; bool color = true; GLuint id = 0; int used = 0, room = 0; std::vector<std::pair<int, Image>> waiting; std::vector<int> spare;      // spare: layers nobody needs any more; they are filled again first
  int add(Image&& im); void drop(int layer); void finish();
};
enum Use { USE_PERSON, USE_WORLD, USE_GROUND };
struct Pictures { Image color, relief; };
Pictures readPictures(const MaterialDef& d, Use use, int size, int reliefSize);
Pair uploadPair(const Pictures& p);
Image crowdPicture(const Pictures& p, int size);                // one picture with the folds already shaded in
MaterialDef findMaterial(const Defs& defs, const std::string& name);
GLuint noisePicture();
extern GLuint gClouds;                                          // that picture

// ---- people
struct Part { GLuint vao = 0, buf[2] = {0, 0}; std::vector<Range> subs; Range group[3]; int count = 0; };                                              // group: what the crowd shader draws in one go. 0 large pictures, 1 small ones, 2 cut-outs
struct Skin { MaterialDef d; Pair pics; GLuint emis = 0; float layer = 0, part = -1; int group = 0; bool tinted = true, cut = false; };                                   // part: of the wound map, see Mat
struct Body { std::vector<Part> levels; Part shadow; vec3 posK, posB, eye; float uvK = 1; std::vector<Skin> skins; std::vector<Vertex> coarse; std::vector<u16> triangles; bool named = false, fighter = false; };      // coarse, triangles: the shadow body. named: has its own pictures and can be shown from close up
struct Someone { const xform* bones = nullptr; int who = 0, model = 0, row = 0, level = 0, mapped = 0; float dist = 0; bool close = false, fading = false, visible = false; vec3 middle, head; float foot = 0; float pick[CLOSE_LAMPS][4]; };      // one person of this picture. mapped: which of the three shadow lamps count for them (bits)
extern GLuint gPeople; extern std::vector<Someone> gCast; extern std::unordered_map<int, Body> gBodies;
bool peopleInit();
void addPerson(int model, const SmallMesh& s, const Defs& defs); void dropPerson(int model);
void preparePeople(const View& v);
void peopleShadows();                                           // the fighters as the strongest lamps see them
void drawPeople(const View& v);
void drawBody(Shader& s, const Someone& a, int copies);         // for shadows: this person and the next few of the same kind, as coarse as will do
float getsPast(const Lamp& l, vec3 p);                          // how much of a lamp reaches a point past everyone who stands in between
void peopleAttribs(int stride);

// ---- the world
bool worldInit();
void addThing(int model, SmallMesh&& s, const Defs& defs); void dropThing(int model);
void prepareWorld(const Frame& f);                              // puts everything that never moves together, when it has changed
void drawWorld(const View& v, bool sheer = false);             // sheer: only what one sees through, once everything else is there
void drawNeon(const View& v, GLuint scene, int w, int h, vec2 use);      // what shines all by itself, into the picture of what glows: scene is the finished picture, w and h the size of the small one
void drawGround(const View& v);
struct Still { GLuint vao = 0; int count = 0, version = 0; }; const Still& stillShadows();                                                              // everything that never moves, as one coarse mesh for shadows

// ---- light and shadow on the ground
bool groundInit();
void lampMaps();
void lotLight(const View& v);                                   // all lamps together, seen from above
void closeShadows();
void puddleMirror(const View& v, int w, int h);                 // what the puddles show. w, h: the picture's size at full sharpness
void groundLight(Shader& s, const View& v);                     // hands all of it to the ground shader

// ---- sunset and day
void sunShadows(const Frame& f);                                // the whole lot as the sun sees it; nothing at night
void sunLight(Shader& s, const Frame& f);
}  // namespace gfx::lite
