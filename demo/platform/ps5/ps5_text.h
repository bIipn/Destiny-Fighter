// Plain text drawn into a picture in memory. Used wherever the game's own drawing cannot be trusted yet:
// the start-up checklist, the error screen and the test page. Plain C++, so it also runs on a PC.
// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <vector>
#include "core/math.h"

namespace ps5 {
constexpr u32 rgb(u32 r, u32 g, u32 b, u32 a = 255) { return r | g << 8 | b << 16 | a << 24; }
constexpr u32 WHITE = rgb(236, 232, 222), GREY = rgb(140, 138, 132), DIM = rgb(84, 83, 80), GREEN = rgb(120, 214, 130), AMBER = rgb(255, 190, 90), RED = rgb(255, 104, 84), BLACK = rgb(0, 0, 0);

struct Canvas {
  static constexpr int W = 1920, H = 1080, LEFT = 96, TOP = 60;            // the text keeps clear of the edges some TVs cut off
  std::vector<u32> px;                                                      // bytes in the order red, green, blue, alpha; top row first
  bool ready();                                                             // asks for the memory (8 MB) the first time; false when there is none
  void clear(u32 color = BLACK);
  void rect(int x, int y, int w, int h, u32 color);
  int text(int x, int y, const char* s, u32 color, bool big = false);       // small letters are 12 x 24, big ones 16 x 32. Returns the x after the text
  int textf(int x, int y, u32 color, bool big, const char* fmt, ...) __attribute__((format(printf, 6, 7)));
  int paragraph(int x, int y, int right, int bottom, const char* s, u32 color, bool big = false);          // wraps; returns the y below it
};

// The ready-made pages. The first two are drawn over the picture the console shows while it opens the app, if that can be read, otherwise on black.
// done: how far loading is, from 0 to 1, as a line at the bottom; less than 0 for no line.
bool loadBackdrop(Canvas& c, const char* jpg);
void drawChecklist(Canvas& c, const char* title, const Canvas& backdrop, float done = -1);      // every start-up step, for a photo
void drawQuiet(Canvas& c, const Canvas& backdrop, float done = -1);                             // only the picture and the line, and whatever is not as it should be
void drawReport(Canvas& c, const char* title, const char* message, const char* log, const char* footer);   // the end of the log fills the lower part
}
