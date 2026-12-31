// The controller: whoever is signed in, whenever it turns up.
// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include "platform/platform.h"

namespace ps5 {
bool padStart();                                   // false when the controller service itself is not there
void padRead(PadState& out);                       // reads everybody's controller, and gives that of the person who last pressed something. Once per frame, from the game thread
int padBoth(PadState out[2]);                      // what padRead() last read for player one and player two; how many of them are there
void padRumble(float low, float high, int ms, int player = -1);       // player 0 or 1; -1: whoever pressed something last
void padLight(float r, float g, float b, int player = -1);            // -1: everybody
bool padHolding(u32 buttons);                      // reads the controller now: are all of these held?
void padStatus(char* out, size_t room);            // for the log and the test page
}
