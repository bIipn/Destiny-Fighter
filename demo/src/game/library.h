// Everything the game loads once: clips, people and the arena.
#pragma once
#include <string>
#include <vector>
#include "asset/formats.h"
#include "asset/scene.h"

namespace game {
const Clip* clip(const char* path);                              // "boone/jab". Never null: a missing clip is logged once and stands still
const Clip* clip(const char* path, const char* fallback);
bool hasClip(const char* path);

int person(const char* name);                                    // model number, loaded on first use; -1 if missing
const Mesh& meshOf(int model);

struct Arena { Scene scene; std::vector<int> models; bool ok = false; };
bool loadLibrary();                                               // clips.txt, materials, the arena
Arena& arena();
vec3 markPos(const char* name, vec3 fallback = {}); float markYaw(const char* name, float fallback = 0);
}
