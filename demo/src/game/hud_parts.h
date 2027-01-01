// The look all the screens share: a handful of colours and small helpers.
#pragma once
#include <cstdio>
#include <cstring>
#include "game/hud.h"

namespace game {
const vec4 PAPER{0.95f, 0.93f, 0.88f, 1}, AMBER{0.98f, 0.76f, 0.36f, 1}, TEAL{0.42f, 0.80f, 0.86f, 1}, RED{0.86f, 0.20f, 0.13f, 1}, GREEN{0.30f, 0.66f, 0.28f, 1}, DIM{0.66f, 0.65f, 0.62f, 1}, SOFT{0.82f, 0.80f, 0.76f, 1};      // SOFT: what is DIM on a TV, on the small glass of a phone in a lit room
inline const vec4& mine(int side) { return side ? TEAL : AMBER; }                       // player one is amber, player two is blue-green: on the screens, over the bars and on the lights of the controllers
inline vec4 A(vec4 c, float a) { c.w *= a; return c; }
inline vec4 mix4(vec4 a, vec4 b, float t) { return {lerpf(a.x, b.x, t), lerpf(a.y, b.y, t), lerpf(a.z, b.z, t), lerpf(a.w, b.w, t)}; }
inline float ease(float t) { return smooth01(t); }
inline float fit(ui::Font f, float size, const char* s, float room, float track = 0) { const float w = ui::width(f, size, s, track); return w > room ? size * room / w : size; }      // the size at which it goes into this much room
inline vec4 onPage(float x0, float y0, float x1, float y1) { const float l = ui::left(), w = ui::right() - l; return {(x0 - l) / w, y0 / ui::H, (x1 - l) / w, y1 / ui::H}; }              // a place on the page, the way taps are told
inline void spot(const Menu& m, size_t i, float x0, float y0, float x1, float y1) { if (m.box.size() != m.items.size()) m.box.assign(m.items.size(), {}); if (i < m.box.size()) m.box[i] = onPage(x0, y0, x1, y1); }      // where an item is, kept for fingers
inline bool inside(const vec4& b, float x, float y) { return x >= 0 && x > b.x && x < b.z && y > b.y && y < b.w; }
}
