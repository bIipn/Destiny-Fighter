// Some OpenGL calls cost nothing on a PC but make the PS5's graphics library stop, wait for the graphics chip and move
// millions of pixels with the processor. The game may use them freely all the same: it gets our own versions of them,
// which end in the same picture by a quicker road. README.md says how these were found.
// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once

namespace ps5 {
void* quickFunction(const char* name);             // our version of this OpenGL function, or null when the library's own is fine
}
