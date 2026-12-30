// OpenGL on the TV: starting it step by step, showing a page of plain text with it, and closing it down again.
// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include "ps5_text.h"

namespace ps5 {
bool graphicsStart(int width, int height);         // the start-up steps from "graphics library" to "shader test". Safe to call again
bool graphicsRunning();
void graphicsStop();                               // gives the TV back
bool graphicsSwap();                               // shows the finished picture
bool graphicsShow(const Canvas& c);                // a page of plain text, whatever state the game left OpenGL in
bool graphicsLoading(bool on, double bytes = 0);   // while this is on, the start-up page stays on the TV and says how far the game is with its files (so many bytes in all). Returns what it was before
void graphicsReading(const char* file);            // the game opens this file
void graphicsSize(int& w, int& h);
void* graphicsFunction(const char* name);
}
