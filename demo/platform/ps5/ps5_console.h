// The console functions we call, declared once. The kit only ships the names, not headers, so the
// types here were taken from open-source homebrew (see README.md). Nothing in here is firmware-specific.
// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <cstddef>
#include <cstdint>

// Where things live as the app sees them. The PC test points these at ordinary folders.
#ifndef PS5_APP0
#define PS5_APP0 "/app0"              // our own folder, read-only
#define PS5_DOWNLOAD0 "/download0"    // our private store, writable (needs downloadDataSize in param.json)
#define PS5_DATA "/data"              // the console's shared data folder; nexHEN and ShadowMountPlus make it visible to us
#define PS5_USB "/mnt/usb"            // + a digit: a USB stick, made visible the same way
#endif

struct ScePadTouch { uint16_t x, y; uint8_t finger, pad[3]; };
struct ScePadData {                                   // 120 bytes
  uint32_t buttons;
  struct { uint8_t x, y; } left, right;               // 0..255, about 128 in the middle, down is positive
  struct { uint8_t l2, r2; } trigger; uint16_t pad0;
  float quat[4], gyro[3], accel[3];
  struct { uint8_t fingers, pad1[3]; uint32_t pad2; ScePadTouch touch[2]; } touch;
  uint8_t connected, pad3[3]; uint64_t timestamp;
  uint8_t extension[16], count, unknown[15];
};
static_assert(sizeof(ScePadData) == 120 && offsetof(ScePadData, connected) == 76, "controller data layout");
struct ScePadColor { uint8_t r, g, b, a; };
struct ScePadVibration { uint8_t large, small; };

enum : uint32_t {
  PAD_L3 = 0x2, PAD_R3 = 0x4, PAD_OPTIONS = 0x8, PAD_UP = 0x10, PAD_RIGHT = 0x20, PAD_DOWN = 0x40, PAD_LEFT = 0x80,
  PAD_L2 = 0x100, PAD_R2 = 0x200, PAD_L1 = 0x400, PAD_R1 = 0x800, PAD_TRIANGLE = 0x1000, PAD_CIRCLE = 0x2000,
  PAD_CROSS = 0x4000, PAD_SQUARE = 0x8000, PAD_TOUCH = 0x100000,
  PAD_TAKEN = 0x80000000                              // the system menu has the controller right now
};

struct SceVideoBuffer { void *data, *metadata, *reserved[2]; };
struct SceVideoAttribute { uint8_t bytes[80]; };
struct SceNotification { uint8_t head[45]; char message[3075]; };

extern "C" {
// Threads, memory, messages (libkernel)
int sceKernelUsleep(uint32_t microseconds);
int64_t sceKernelGetDirectMemorySize(void);
int32_t sceKernelAllocateDirectMemory(int64_t from, int64_t to, size_t size, size_t align, int type, int64_t* physical);
int32_t sceKernelMapDirectMemory(void** address, size_t size, int protection, int flags, int64_t physical, size_t align);
int32_t sceKernelReleaseDirectMemory(int64_t physical, size_t size);
int sceKernelSendNotificationRequest(uint32_t device, SceNotification* request, size_t size, int blocking);

// The app itself
int sceSystemServiceHideSplashScreen(void);
int sceSystemServiceLoadExec(const char* path, const char** args);        // path "exit" closes the app cleanly

// Who is playing, and their controller
int sceUserServiceInitialize(void* params);
int sceUserServiceGetLoginUserIdList(int users[4]);                        // -1 = empty place
int sceUserServiceGetForegroundUser(int* user);
int scePadInit(void);
int scePadOpen(int user, int type, int index, void* params);
int scePadGetHandle(int user, int type, int index);
int scePadClose(int handle);
int scePadRead(int handle, ScePadData* data, int most);
int scePadReadState(int handle, ScePadData* data);
int scePadSetVibrationMode(int handle, int mode);
int scePadSetVibration(int handle, const ScePadVibration* v);
int scePadSetLightBar(int handle, const ScePadColor* c);

// Sound
int32_t sceAudioOutInit(void);
int32_t sceAudioOutOpen(int32_t user, int32_t port, int32_t index, uint32_t frames, uint32_t rate, uint32_t format);
int32_t sceAudioOutOutput(int32_t handle, const void* samples);            // waits until the block before this one has played
int32_t sceAudioOutClose(int32_t handle);

// Picture without OpenGL
int sceVideoOutOpen(int32_t user, int32_t bus, int32_t index, const void* params);
int sceVideoOutClose(int32_t handle);
int sceVideoOutSetFlipRate(int32_t handle, int32_t rate);
int sceVideoOutSubmitFlip(int32_t handle, int32_t buffer, uint32_t mode, int64_t argument);
int sceVideoOutWaitVblank(int32_t handle);
void sceVideoOutSetBufferAttribute2(SceVideoAttribute* a, uint64_t format, uint32_t tiling, uint32_t w, uint32_t h, uint64_t option, uint32_t dcc, uint64_t clear);
int sceVideoOutRegisterBuffers2(int32_t handle, int32_t set, int32_t first, SceVideoBuffer* buffers, int32_t count, SceVideoAttribute* a, int32_t category, void* option);
}

enum { USER_SYSTEM = 0xFF, USER_ALREADY_STARTED = int(0x80960003), AUDIO_S16_STEREO = 1, AUDIO_FLOAT_STEREO = 4 };
