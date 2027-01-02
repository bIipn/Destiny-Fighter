// One place to fight in, read from its scene.txt: what stands where, how it is lit, who may watch, what it sounds like (all lines are explained in PLACES.md).
#pragma once
#include <string>
#include <vector>
#include "core/math.h"

enum SeatKind { SEAT_STAND, SEAT_HOOD, SEAT_BED, SEAT_ROOF, SEAT_TAILGATE };
enum LampKind { LAMP_WARM, LAMP_WHITE, LAMP_LED };
enum MoveKind { MOVE_SPIN, MOVE_SWAY, MOVE_BLINK, MOVE_RIDE };
enum SparksKind { SPARKS_WHEEL, SPARKS_FOUNTAIN, SPARKS_BURST };
enum GroundKind { UNDER_DIRT, UNDER_STONE, UNDER_WOOD, UNDER_CARPET };
constexpr u32 AT_ANY_HOUR = 7; inline u32 hourBit(int hour) { return 1u << hour; }      // night 1, sunset 2, day 4: "hours=ns" is night and sunset

struct SceneMesh { std::string name, file; vec3 lamp{0.7f, 0.9f, 2.6f}; bool hasLamp = false; int phone = 0; };                            // phone: how many triangles its small copy may have, 0 if nobody said
struct ScenePut { int mesh; vec3 pos; float yaw = 0, scale = 1; vec3 tint{1, 1, 1}; int on = 0; u32 hours = AT_ANY_HOUR; };                // on: bolted to this pickup, counted from 1, and gone when it is
struct SceneTruck { int mesh; vec3 pos; float yaw = 0; vec3 tint{1, 1, 1}; int lamp = LAMP_WARM; float power = 1; };
struct SceneSeat { int kind; vec3 pos; float yaw = 0; bool calm = false; std::string who; vec3 tint{0, 0, 0}; };      // calm: watches quietly all evening. who: only this one stands here. tint: the colour of the clothes, 0 as they are
struct SceneMark { std::string name; vec3 pos; float yaw = 0; };
struct SceneGlow { vec3 pos, color; float radius = 3; u32 hours = AT_ANY_HOUR; };
struct SceneLight { vec3 pos, dir{0, 0, 1}, color{1, 1, 1}; float power = 0, width = 1, spread = 1, gap = 0, flicker = 0.018f; bool shadow = true; u32 hours = AT_ANY_HOUR; };
struct SceneMove { int mesh; int kind = MOVE_SPIN; vec3 axis{0, 0, 1}; float much = 0, seconds = 1, phase = 0, every = 0, lasts = 8; bool burn = false; };      // axis: what it turns about, or how far it rides. much: turns a second, or degrees. every: it only turns now and then, for as long as lasts says, like a firework wheel. burn: it is only there at all while it burns
struct SceneSmoke { vec3 pos; float size = 1, rate = 1, rise = 1; vec3 color{1, 1, 1}; u32 hours = AT_ANY_HOUR; };
struct SceneSparks { vec3 pos; int kind = SPARKS_FOUNTAIN; float rate = 1, size = 0, every = 0, lasts = 8, phase = 0; vec3 color{1, 0.8f, 0.5f}, axis; u32 hours = AT_ANY_HOUR; std::string sound; };      // size: how wide the wheel is, how high the fountain goes, how wide the burst opens; 0: as usual. axis: what the wheel turns about; nothing: it faces the circle. every: seconds from one to the next; 0 goes on all the time. lasts: how long it burns
struct SceneScatter { int mesh; int count; float radius; };
struct SceneSound { std::vector<std::string> names; vec3 pos; bool placed = false; float every = 0, gain = 1; u32 hours = AT_ANY_HOUR; };      // every 0: a loop. placed: it comes from one spot
struct SceneUnder { int kind = UNDER_DIRT; float dust = 1, gravel = 1, wet = 0.62f; };      // what is under the feet
// The sky and how strong everything is at one hour. What a place does not say stays as it is on the lot.
struct SceneHour {
  bool told = false; vec3 top, horizon, ground{0.34f, 0.29f, 0.22f}, sun{0, 1, 0}, sunColor{1, 1, 1}, glowColor, glowDir{0, 0.06f, -1}, moonDir{0, 0.95f, 1};
  float sunPower = 0, fill = 1, lamps = 1, glows = 1, moon = 1, stars = 1, clouds = 1, haze = 1, beams = 1, exposure = 1;      // beams: how well one sees the lamps' light in the air
};
struct Scene {
  std::string title, where; std::vector<SceneMesh> meshes; std::vector<ScenePut> puts; std::vector<SceneTruck> trucks; std::vector<SceneSeat> seats; std::vector<SceneMark> marks; std::vector<SceneGlow> glows; vec3 flare{170, 14, -245}; bool hasFlare = false;
  std::vector<SceneLight> lights; std::vector<SceneMove> moves; std::vector<SceneSmoke> smokes; std::vector<SceneSparks> sparks; std::vector<SceneScatter> scatters; std::vector<SceneSound> sounds; std::vector<std::string> people; SceneUnder under; SceneHour hour[3]; struct { vec3 eye{-4.7f, 1.5f, 0.6f}, at{4, 2.1f, -0.4f}; float fov = 48; } view; float ring = 0; int odd = 0;      // view: the best look at it, for its postcard. ring: how far out the camera may go here; 0: as far as everywhere. odd: lines nobody understood
  Scene();
  const SceneMark* mark(const char* name) const;
  u32 hours() const;                                            // the hours this place can be at
};
bool loadScene(const char* path, Scene& out);
