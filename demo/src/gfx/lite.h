// The phone renderer: the same night as render.cpp draws, made light and sharp. Chosen with Quality::lite before init(); render.cpp then hands everything over to it.
#pragma once
#include <string>
#include <unordered_map>
#include "gfx/shared.h"

namespace gfx::lite {
bool init();
int  addModel(const char* path, const std::unordered_map<std::string, MaterialDef>& defs);
void draw(const Frame& f, int w, int h, GLuint target);
}
