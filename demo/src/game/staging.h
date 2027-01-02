// Short words for the people who set up scenes.
#pragma once
#include "game/actor.h"
#include "game/library.h"

namespace game {
inline vec3 M(const char* n, vec3 f = {}) { return markPos(n, f); }
inline void put(Actor& a, const char* mark, vec3 f, float yaw) { a.pos = M(mark, f); a.yaw = markYaw(mark, yaw); a.vel = {}; a.plant = 0; a.fade = 1; a.look = 0; a.watching = nullptr; a.face = FACE_REST; a.snap(); }
inline void face(Actor& a, vec3 at) { a.yaw = yawOf(at - a.pos); }
inline const Clip* C(const char* n, const char* f = "boone/stance") { return clip(n, f); }
inline void watch(Actor& a, const Actor& b, float k = 0.7f) { a.watching = &b; a.look = k; }
}
