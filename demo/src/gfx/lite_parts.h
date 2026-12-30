// How the pieces of the phone renderer fit together: lite.cpp puts the picture together, lite_people.cpp draws people, lite_world.cpp trucks, icehouse and ground,
// lite_ground.cpp keeps the lamp maps and the shadows on the ground, lite_pictures.cpp reads the pictures that go on all of it.
#pragma once
#include <vector>
#include "gfx/lite.h"
#include "gfx/lite_mesh.h"

namespace gfx::lite {
constexpr float LOT = 14.0f;                                    // the lamp maps reach this far from the middle, each way
constexpr int MASK = 512, MAX_LAYERS = 6, LOSS = 512, ROW = 256, CLOSE_LAMPS = 6, SHADOW_TILE = 512;
constexpr float LOSS_SIZE = 8.0f;

// ---- what this picture looks like
struct View { const Frame* f = nullptr; float asp = 1, th = 1; vec3 eye, fwd, right, up, rayX, rayY, out[4], bounce; mat4 vp; int lines = 720; };      // out: the four sides of the view, pointing outward
bool inView(const View& v, vec3 middle, float r);
bool inView(const View& v, vec3 lo, vec3 hi);
struct Lamp { vec3 pos, dir, right, up, color; float power = 0, half = 0, width = 1; bool shadow = false; int channel = -1; };                       // one Light, ready to use. channel: its place in the lamp maps
extern std::vector<Lamp> gLamps;
float reach(const Lamp& l, vec3 p);                             // light of one lamp at a point, shadows aside
void common(Shader& s, const View& v);                          // what every surface shader wants to know
void lamps(Shader& s, bool color = true);
void screen(Shader& s, const View& v);
void drawn(int tris);                                           // counts one draw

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
Image crowdPicture(const Pictures& p, int size, bool cut);      // one picture with the folds already shaded in
MaterialDef findMaterial(const std::unordered_map<std::string, MaterialDef>& defs, const std::string& name);
GLuint noisePicture();

// ---- people
struct Part { GLuint vao = 0, vbo = 0, ibo = 0; std::vector<Range> subs; int count = 0; };
struct Body { std::vector<Part> levels; Part shadow; vec3 posK, posB; float uvK = 1; std::vector<int> mats; std::vector<float> layer; std::vector<u8> cut; std::vector<Pair> pics; std::vector<MaterialDef> defs; bool close = false; };
struct Someone { int who = 0, row = 0, level = 0; float dist = 0; bool close = false, fading = false, visible = false; vec3 middle; int pick[CLOSE_LAMPS] = {}; vec3 pickVis[CLOSE_LAMPS]; };      // one person of the frame
extern GLuint gPeople; extern std::vector<Someone> gCast; extern std::unordered_map<int, Body> gBodies;
bool peopleInit();
void addPerson(int model, SmallMesh& s, const std::unordered_map<std::string, MaterialDef>& defs);
void preparePeople(const View& v);
void peopleShadows(const View& v);                              // the fighters as the strongest lamps see them
void drawPeople(const View& v, bool cut);

// ---- the world
bool worldInit();
void addThing(int model, SmallMesh&& s, const std::unordered_map<std::string, MaterialDef>& defs);
void prepareWorld(const View& v);
void drawWorld(const View& v, bool cut);
void drawGround(const View& v);
struct Still { GLuint vao = 0; int count = 0; int version = 0; }; const Still& stillShadows();                    // everything that never moves, as one coarse mesh

// ---- light and shadow on the ground
bool groundInit();
void lampMaps(const View& v);
void closeShadows(const View& v);
void groundLight(Shader& s);                                    // hands the maps to the ground shader
}  // namespace gfx::lite
