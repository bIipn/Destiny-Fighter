// The test page: one screen that shows whether picture, controller, sound and speed are all right.
// Uses only the game's own interfaces (platform.h, gpu.h, formats.h), so it also builds and runs on a PC.
// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include "core/math.h"
#include "gfx/gl.h"

struct DiagnosticsHost {                           // what only the platform knows; everything may be left out
  const char* why = "";                            // shown under the title
  bool (*line)(int i, char* out, size_t room) = nullptr;       // facts for the list at the top; false when there are no more
  bool (*step)(int i, char* out, size_t room) = nullptr;       // the start-up checklist, for the lower half
  bool (*copyLog)(char* where, size_t room) = nullptr;         // copies the log somewhere the person can take it from
  const char* lastLog = "";                        // the end of the log of the start before this one
  void (*tick)() = nullptr;                        // called every picture
  double (*ownTime)() = nullptr;                   // seconds the processor has worked for this thread, without the waiting
  bool mayPlay = true;                             // is there a game to go on to?
  const char* const* choices = nullptr; int* choice = nullptr;  // picture quality for the game: names with a null at the end, and which one is chosen
  GLuint target = 0; int frames = 0;               // for tests: draw here, and stop after this many pictures (0: until a button)
};
void runDiagnostics(const DiagnosticsHost& host);  // returns when the person wants to go on
