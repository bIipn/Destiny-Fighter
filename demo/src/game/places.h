// The places to fight in. One of them stands at a time: its scene and its models. PLACES.md tells how a place is made.
#pragma once
#include <string>
#include <vector>
#include "asset/scene.h"

namespace game {
struct Place { std::string id, title, where; u32 hours = AT_ANY_HOUR; };      // id: the name of its folders in assets/env and tools/env/places. hours: when it can be visited, see hourBit()
constexpr int ANY = -1;                                         // chosen by luck
constexpr int LOT = 0;                                          // the back lot of the Flare: the story plays here, and it stands in for any place that is missing
int placeCount();
const Place& placeAt(int i);
int placeIndex(const char* id);                                 // -1 if nobody knows it. A folder in assets/env that is not in the list works too: tests and tools use that
int hourAt(int place, int wish);                                // the hour it will be there: the one wished for, if the place has it
bool placeHere(int i);                                          // its files are there: the web page fetches some places while the game already runs
bool placeOffered(int i);                                       // it can be chosen: it is here, or its postcard is, and then the rest can be fetched
std::string postcard(int i, int hour);                          // the picture of it that stands for it while it is chosen: tools/postcards.sh takes them. i may be ANY

struct Arena { Scene scene; std::vector<int> models; int place = -1, hour = 0; bool ok = false; };      // models: one number for each mesh, -1 if this hour does without it
Arena& arena();
void beginPlace(int i, int hour);                               // takes away what the new place, or the new hour, does not need
bool stepPlace(double seconds);                                 // brings what is missing, for about this long, so that a picture can be drawn in between. True: it stands
bool loadPlace(int i, int hour);                                // both, until it stands
int arenaModel(const char* name);                               // a model named in scene.txt; -1 if there is none
vec3 markPos(const char* name, vec3 fallback = {}); float markYaw(const char* name, float fallback = 0);
}
