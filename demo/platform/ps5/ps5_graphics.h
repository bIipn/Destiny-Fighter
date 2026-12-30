// OpenGL on the TV: starting it step by step, showing a page of plain text with it, and closing it down again.
// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include "ps5_text.h"

namespace ps5 {
bool graphicsStart(int width, int height);         // the start-up steps from "graphics library" to "shader test". Safe to call again
bool graphicsRunning();
void graphicsStop();                               // gives the TV back
bool graphicsSwap();                               // shows the finished picture
bool graphicsShow(const Canvas& c);                // a page of plain text, whatever state the game left OpenGL in; it is left as it was
bool graphicsLook(int& brightest, float& average); // how bright is the picture that is about to be shown? From 0 to 255. Waits for the graphics chip. False when that cannot be trusted
void graphicsPage();                               // brings the start-up page up to date, if it is on the TV
bool graphicsLoading(bool on, double bytes = 0);   // while this is on, the start-up page stays on the TV and says how far the game is with its files (so many bytes in all). Returns what it was before
void graphicsReading(const char* file);            // the game opens this file
void graphicsSize(int& w, int& h);
void* graphicsFunction(const char* name);
}
extern "C" int ps5_no_chip;                        // test/real_driver.c sets this: there is no graphics chip, so do not compare what it drew
