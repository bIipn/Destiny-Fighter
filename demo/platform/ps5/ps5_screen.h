// The last resort: a picture on the TV drawn by the processor, without OpenGL.
// Only possible while OpenGL does not own the TV: before it starts, or after it was closed down.
// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include "ps5_text.h"

namespace ps5 {
bool screenOpen();
void screenShow(const Canvas& c);
void screenClose();
}
