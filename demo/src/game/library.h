// Everything the game loads once: clips, people and the arena.
#pragma once
#include <string>
#include <vector>
#include "asset/formats.h"
#include "asset/scene.h"

namespace game {
const Clip* clip(const char* path);                              // "boone/jab". Never null: a missing clip is logged once and stands still
const Clip* clip(const char* path, const char* fallback);
const Clip* findClip(const char* path);                          // null if there is none, and no word about it
void forgetMissing();                                            // more files have come in: look again for clips that were not there

int person(const char* name);                                    // model number, loaded on first use; -1 if missing
bool fetch(const char* name);                                    // get him ready without holding up the game: call it every frame until it says true, then person() is quick
void release(const char* name);                                  // gives his memory back. Nobody may be using him
const Mesh& meshOf(int model);

struct Arena { Scene scene; std::vector<int> models; bool ok = false; };
bool loadLibrary();                                               // clips.txt, materials, the arena
Arena& arena();
int arenaModel(const char* name);                                 // a model named in scene.txt; -1 if there is none
vec3 markPos(const char* name, vec3 fallback = {}); float markYaw(const char* name, float fallback = 0);
}
