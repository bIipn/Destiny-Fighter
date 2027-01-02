// The phone renderer: the same night as render.cpp draws, made light and sharp. Chosen with Quality::lite before init(); render.cpp then hands everything over to it.
// It draws lite.cpp (the picture, glow and film), lite_people, lite_world, lite_ground (lamp maps, the fighters' shadows, puddles) and lite_sun; small models come from assets/lite, made by tools/phone/build.sh.
// What makes it faster. The savings were measured on a processor (a software renderer, 1280x576), not on a phone:
//   Quality::scale    0.6 to 1, may change at any time: 0.8 saves about a quarter of the time, 0.6 about half
//   Quality::extras   false: no glow, no dust in the beams, no mirrored people in the puddles (the lamps still shine in them), no smear; saves little, about 4%
// Built with -DLITE_STATS it writes down what every step costs.
#pragma once
#include <string>
#include <unordered_map>
#include "gfx/shared.h"

namespace gfx::lite {
bool init();
int  addModel(const char* path, const std::unordered_map<std::string, MaterialDef>& defs);
void dropModel(int model);
std::vector<std::string> materialsOf(const char* model);        // the names of its materials, without reading all of it
void draw(const Frame& f, int w, int h, GLuint target);
}
