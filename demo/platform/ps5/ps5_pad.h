// The controller: whoever is signed in, whenever it turns up.
// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include "platform/platform.h"

namespace ps5 {
bool padStart();                                   // false when the controller service itself is not there
void padRead(PadState& out);                       // call once per frame from the game thread
void padRumble(float low, float high, int ms);
void padLight(float r, float g, float b);
bool padHolding(u32 buttons);                      // reads the controller now: are all of these held?
void padStatus(char* out, size_t room);            // for the log and the test page
}
