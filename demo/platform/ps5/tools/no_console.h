// The little the game needs from a machine, for small programs on a PC that have neither a window nor a PS5.
// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <cstdarg>
#include <cstdio>
#include <cstdlib>
#include <ctime>
#include <string>
#include "game/game.h"
#include "gfx/gpu.h"
#include "platform/platform.h"
#undef DF_PS5
#include "platform/headless_egl.cpp"                                       // a context without a window

void logf(const char* fmt, ...) { va_list a; va_start(a, fmt); vprintf(fmt, a); va_end(a); putchar('\n'); }
namespace plat {
bool init(const PlatformConfig&) { return true; }
void shutdown() {}
bool pump(PadState&) { return true; }
void swap() {}
void drawableSize(int& w, int& h) { w = 1920; h = 1080; }
double seconds() { timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return double(t.tv_sec) + double(t.tv_nsec) * 1e-9; }
void* glProc(const char* n) { return eglProc(n); }
const char* assetRoot() { static std::string p = std::string(getenv("DF_ASSETS") ? getenv("DF_ASSETS") : "assets") + "/"; return p.c_str(); }
const char* saveRoot() { return "./"; }
bool startAudio(void (*)(float*, int, void*), void*) { return false; }
void stopAudio() {}
void rumble(float, float, int) {}
void rumble2(int, float, float, int) {}
void lightbar2(int, float, float, float) {}
void lightbar(float, float, float) {}
void fatal(const char* m) { printf("%s\n", m); exit(1); }
}
