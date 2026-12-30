// How the pieces of the phone renderer fit together: lite.cpp puts the picture together, lite_people.cpp draws people, lite_world.cpp trucks, icehouse and ground,
// lite_ground.cpp keeps the lamp maps and the shadows on the ground, lite_pictures.cpp reads the pictures that go on all of it.
#pragma once
#include <vector>
#include "gfx/lite.h"
#include "gfx/lite_mesh.h"

namespace gfx::lite {
using Defs = std::unordered_map<std::string, MaterialDef>;
constexpr float LOT = 14.0f, LOSS_SIZE = 8.0f;                  // the lamp maps reach this far from the middle, each way; the fighters' own shadow map is this wide, in metres
constexpr int MASK = 512, MAX_LAYERS = 6, LOSS = 512, CLOSE_LAMPS = 6, SHADOW_LAMPS = 3, SHADOW_TILE = 512;

// ---- what this picture looks at
struct View { const Frame* f = nullptr; float asp = 1, th = 1; vec3 eye, fwd, right, up, rayX, rayY, side[4], bounce; mat4 vp; int lines = 720; };      // side: the four sides of the view, pointing outward
bool inView(const View& v, vec3 middle, float r);
bool inView(const View& v, vec3 lo, vec3 hi);
struct Lamp { vec3 pos, dir, right, up, color; float power = 0, half = 0, width = 1; bool shadow = false; };                                             // one Light, ready to use
extern std::vector<Lamp> gLamps;
float reach(const Lamp& l, vec3 p);                             // light of one lamp at a point, shadows aside
void begin(Shader& s, const View& v, bool lamps);               // makes it the current shader and, once per picture, tells it about the camera, the air and all lamps
void rays(Shader& s, const View& v);                            // for passes over the whole screen
void glows(Shader& s, const View& v);
void drawn(int tris);                                           // counts one draw
#ifdef LITE_STATS                                               // for measuring: what each step costs, in the log
void step(const char* name);
#else
inline void step(const char*) {}
#endif

// ---- pictures
struct Pair { GLuint color = 0, relief = 0; };                  // colour with skin or cut-out in the fourth channel; normal, roughness and shade
struct Stack {                                                  // many pictures of one size behind one name
  int size = 256; bool color = true; GLuint id = 0; int used = 0, room = 0; std::vector<Image> waiting;
  int add(Image&& im); void finish();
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
struct Part { GLuint vao = 0; std::vector<Range> subs; Range group[3]; int count = 0; };                                              // group: what the crowd shader draws in one go. 0 large pictures, 1 small ones, 2 cut-outs
struct Skin { MaterialDef d; Pair pics; float layer = 0, half = -1; int group = 0; bool tinted = true, cut = false; };                                   // half: of the wound map, see Mat
struct Body { std::vector<Part> levels; Part shadow; vec3 posK, posB, eye; float uvK = 1; std::vector<Skin> skins; std::vector<Vertex> coarse; bool named = false, fighter = false; };      // coarse: the shadow body, three corners per triangle. named: has its own pictures and can be shown from close up
struct Someone { const xform* bones = nullptr; int who = 0, model = 0, row = 0, level = 0, mapped = 0; float dist = 0; bool close = false, fading = false, visible = false; vec3 middle, head; float pick[CLOSE_LAMPS][4]; };      // one person of this picture. mapped: which of the three shadow lamps count for them (bits)
extern GLuint gPeople; extern std::vector<Someone> gCast; extern std::unordered_map<int, Body> gBodies;
bool peopleInit();
void addPerson(int model, const SmallMesh& s, const Defs& defs);
void preparePeople(const View& v);
void peopleShadows();                                           // the fighters as the strongest lamps see them
void drawPeople(const View& v);
void peopleAttribs(int stride);

// ---- the world
bool worldInit();
void addThing(int model, SmallMesh&& s, const Defs& defs);
void prepareWorld();                                            // puts everything that never moves together, when it has changed
void drawWorld(const View& v);
void drawGround(const View& v);
struct Still { GLuint vao = 0; int count = 0, version = 0; }; const Still& stillShadows();                                                              // everything that never moves, as one coarse mesh for shadows

// ---- light and shadow on the ground
bool groundInit();
void lampMaps();
void closeShadows();
void groundLight(Shader& s);                                    // hands all of it to the ground shader
}  // namespace gfx::lite
