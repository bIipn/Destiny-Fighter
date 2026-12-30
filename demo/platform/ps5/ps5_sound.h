// Sound: one thread that asks for 256 samples at a time and hands them to the console.
// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include "core/math.h"

namespace ps5 {
using Mixer = void (*)(float* interleaved, int frames, void* user);
bool soundStart(char* note, size_t room);          // opens the output and starts playing silence; waits for half a second at most
void soundMixer(Mixer mix, void* user);            // who fills the samples from now on; null for silence. Returns once the old one is no longer being used
struct SoundStats { u64 blocks = 0; float worstMs = 0; u32 late = 0; bool open = false; };
SoundStats soundStats(bool reset = false);
}
