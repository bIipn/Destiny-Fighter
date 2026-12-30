// The way the memory is laid out and the order of the calls follow src/demo_renderer.cpp of ps5-native-app-boilerplate
// (Copyright (C) 2026 BlackBearReloaded, GPL-3.0-or-later), which is known to work on consoles.
// SPDX-License-Identifier: GPL-3.0-or-later
#include "ps5_screen.h"
#include "platform/platform.h"
#include "ps5_console.h"

namespace ps5 {
namespace {
constexpr size_t FRAME = 0x1000000, POOL = FRAME * 2, ALIGN = 0x200000;
constexpr int MEMORY_TYPE = 3, PROTECTION = 0x33;                          // processor and picture chip may both read and write
constexpr uint64_t RGBA8_SRGB = 0x8000000022000000ull;
int gVideo = -1, gBack = 0; int64_t gPhysical = 0; u8* gMemory = nullptr;

// The TV picture is stored in tiles of 128 x 128 pixels, and the pixels inside a tile are shuffled in a fixed pattern:
// the position inside the tile is one number made from x, mixed (exclusive or) with one made from y.
u32 insideX(u32 x) { return ((x << 2) & 0xc) ^ ((x << 5) & 0x380) ^ ((x << 4) & 0x400) ^ ((x << 6) & 0x800) ^ ((x << 9) & 0xa000); }
u32 insideY(u32 y) { return ((y << 4) & 0x70) ^ ((y << 5) & 0xf00) ^ ((y << 9) & 0x1000) ^ ((y << 8) & 0x4000); }
void flushCache(const u8* p, size_t n) { for (const u8* e = p + n; p < e; p += 64) __asm__ volatile("clflush (%0)" : : "r"(p) : "memory"); __asm__ volatile("mfence" ::: "memory"); }
bool failed(const char* what, int code) { logf("plain screen: %s failed (0x%08x)", what, unsigned(code)); return false; }
}

bool screenOpen() {
  if (gVideo >= 0) return true;
  sceSystemServiceHideSplashScreen();
  int video = sceVideoOutOpen(USER_SYSTEM, 0, 0, nullptr); for (int i = 0; video < 0 && i < 4; i++) { sceKernelUsleep(500000); video = sceVideoOutOpen(USER_SYSTEM, 0, 0, nullptr); }
  if (video < 0) return failed("opening the TV output", video);
  int rc; void* address = nullptr;
  if (!gMemory) {
    if ((rc = sceKernelAllocateDirectMemory(0, sceKernelGetDirectMemorySize(), POOL, ALIGN, MEMORY_TYPE, &gPhysical)) < 0) { sceVideoOutClose(video); return failed("asking for picture memory", rc); }
    if ((rc = sceKernelMapDirectMemory(&address, POOL, PROTECTION, 0, gPhysical, ALIGN)) < 0) { sceVideoOutClose(video); return failed("mapping picture memory", rc); }
    gMemory = static_cast<u8*>(address);
  }
  for (size_t i = 0; i < POOL; i += 4) *reinterpret_cast<u32*>(gMemory + i) = BLACK;
  flushCache(gMemory, POOL);
  SceVideoBuffer buffers[2] = {{gMemory, nullptr, {nullptr, nullptr}}, {gMemory + FRAME, nullptr, {nullptr, nullptr}}}; SceVideoAttribute attribute = {};
  sceVideoOutSetFlipRate(video, 0); sceVideoOutSetBufferAttribute2(&attribute, RGBA8_SRGB, 0, u32(Canvas::W), u32(Canvas::H), 0, 0, 0);
  if ((rc = sceVideoOutRegisterBuffers2(video, 0, 0, buffers, 2, &attribute, 0, nullptr)) < 0) { sceVideoOutClose(video); return failed("registering the picture", rc); }
  gVideo = video; gBack = 0; return true;
}

void screenShow(const Canvas& c) {
  if (gVideo < 0 || c.px.empty()) return;
  u8* to = gMemory + size_t(gBack) * FRAME; const u32* from = c.px.data(); constexpr u32 w = u32(Canvas::W), h = u32(Canvas::H), tilesPerRow = (w + 127) / 128;
  static u32 column[w]; for (u32 x = 0; x < w; x++) column[x] = insideX(x);
  for (u32 y = 0; y < h; y++) {
    const u32 row = insideY(y), firstTile = y / 128 * tilesPerRow;
    for (u32 x = 0; x < w; x++) *reinterpret_cast<u32*>(to + (size_t(firstTile + x / 128) << 16) + (column[x] ^ row)) = *from++;
  }
  flushCache(to, FRAME);
  int rc = sceVideoOutSubmitFlip(gVideo, gBack, 1, 1); if (rc < 0) failed("showing the picture", rc);
  sceVideoOutWaitVblank(gVideo); sceVideoOutWaitVblank(gVideo); gBack ^= 1;
}

void screenClose() { if (gVideo >= 0) { sceVideoOutClose(gVideo); gVideo = -1; } }
}
