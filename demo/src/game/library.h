// Everything the game loads once: clips and people.
#pragma once
#include <string>
#include <vector>
#include "asset/formats.h"

namespace game {
const Clip* clip(const char* path);                              // "boone/jab". Never null: a missing clip is logged once and stands still
const Clip* clip(const char* path, const char* fallback);
const Clip* findClip(const char* path);                          // null if there is none, and no word about it
void forgetMissing();                                            // more files have come in: look again for clips that were not there

int person(const char* name);                                    // model number, loaded on first use; -1 if missing
bool fetch(const char* name);                                    // get him ready without holding up the game: call it every frame until it says true, then person() is quick
void release(const char* name);                                  // gives his memory back. Nobody may be using him
const Mesh& meshOf(int model);

bool loadLibrary();                                               // clips.txt and the materials
}
