// The arena layout, read from env/scene.txt (format in CONTRACTS.md).
#pragma once
#include <string>
#include <vector>
#include "core/math.h"

enum SeatKind { SEAT_STAND, SEAT_HOOD, SEAT_BED, SEAT_ROOF, SEAT_TAILGATE };
enum LampKind { LAMP_WARM, LAMP_WHITE, LAMP_LED };
struct SceneMesh { std::string name, file; vec3 lamp{0.7f, 0.9f, 2.6f}; bool hasLamp = false; };
struct ScenePut { int mesh; vec3 pos; float yaw = 0, scale = 1; vec3 tint{1, 1, 1}; int on = 0; };                // on: bolted to this pickup, counted from 1, and gone when it is
struct SceneTruck { int mesh; vec3 pos; float yaw = 0; vec3 tint{1, 1, 1}; int lamp = LAMP_WARM; float power = 1; };
struct SceneSeat { int kind; vec3 pos; float yaw = 0; };
struct SceneMark { std::string name; vec3 pos; float yaw = 0; };
struct SceneGlow { vec3 pos, color; float radius = 3; };
struct Scene {
  std::vector<SceneMesh> meshes; std::vector<ScenePut> puts; std::vector<SceneTruck> trucks; std::vector<SceneSeat> seats; std::vector<SceneMark> marks; std::vector<SceneGlow> glows; vec3 flare{170, 14, -245};
  const SceneMark* mark(const char* name) const;
};
bool loadScene(const char* path, Scene& out);
