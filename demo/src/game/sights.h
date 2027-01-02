// What smokes and sparkles round a place: chimneys, kilns, fireworks. All of it is worked out from the clock alone, so nothing has to be kept or cleared, and any moment looks the same every time.
#pragma once
#include "asset/scene.h"
#include "gfx/render.h"

namespace game {
void sights(gfx::Frame& f, const Scene& s, int hour);          // smoke and sparks. It lights the smoke with the lamps of the last picture
void flashes(gfx::Frame& f, const Scene& s, int hour);         // what fireworks light up: one lamp for a moment, call it after the others are in
float turned(const SceneMove& m, float time);                  // how many turns something has made that only turns now and then
float starts(const SceneSparks& s, int n);                     // when the sparks go off for the nth time, in seconds on the game's clock
constexpr float FUSE = 1.6f;                                   // a rocket flies this long before it bursts
}
