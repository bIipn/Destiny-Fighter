// Text, panels and button icons on a 1920 x 1080 page that is scaled and centred on any screen.
#pragma once
#include "core/math.h"
#include "gfx/gl.h"
#include "platform/platform.h"

namespace ui {
enum Font { HEAD, BOLD, TEXT };                                       // extra-bold condensed, semi-bold condensed, plain
enum Align { LEFT, CENTER, RIGHT };
constexpr float W = 1920, H = 1080;

bool init();                                                          // reads assets/fonts
void begin(int width, int height);
void end(GLuint target = 0);
float left(); float right();                                          // the visible edges of the page on this screen (wider or narrower than 0..1920)

float width(Font f, float size, const char* s, float track = 0);
void text(Font f, float size, float x, float y, const char* s, vec4 color, Align a = LEFT, float track = 0, float shadow = 0.7f);      // y is the baseline
float paragraph(Font f, float size, float x, float y, float maxWidth, const char* s, vec4 color, Align a = LEFT, float lead = 1.22f, float shadow = 0.7f);   // wraps; returns the height used
void panel(float x, float y, float w, float h, vec4 color, float radius = 0);
void outline(float x, float y, float w, float h, vec4 color, float radius = 0);
void glow(float x, float y, float w, float h, vec4 color, float soft);
void ring(float x, float y, float r, float amount, vec4 color);
void arrow(float x, float y, float size, float angle, vec4 color);    // angle: 0 right, 90 degrees up
float button(Btn b, PadKind pad, float x, float y, float size, float alpha = 1);           // centred on x, y. Returns its width
float stick(PadKind pad, float x, float y, float size, vec2 dir, float alpha = 1);         // a stick (or the movement keys) pushed toward dir
void fade(vec4 color);                                                // the whole screen
GLuint image(const char* path);                                        // a picture from the assets folder, loaded once; 0 if there is none
void forget(const char* path);                                         // gives the memory of a picture back
void picture(GLuint image, float x, float y, float w, float h, vec4 tint = {1, 1, 1, 1}, float radius = 0, bool mirrored = false);
}
