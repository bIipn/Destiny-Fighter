// Everything the game needs from the machine it runs on.
// PC: platform_sdl.cpp.  PS5: platform/ps5/ (kept separate, its libraries carry their own licence).
#pragma once
#include <cstdarg>
#include "core/math.h"

enum Btn : u32 {
  BTN_CROSS = 1, BTN_CIRCLE = 2, BTN_SQUARE = 4, BTN_TRIANGLE = 8, BTN_L1 = 16, BTN_R1 = 32, BTN_L3 = 64, BTN_R3 = 128,
  BTN_UP = 256, BTN_DOWN = 512, BTN_LEFT = 1024, BTN_RIGHT = 2048, BTN_OPTIONS = 4096, BTN_CREATE = 8192, BTN_TOUCH = 16384,
  BTN_L2 = 32768, BTN_R2 = 65536              // also set when the trigger is pulled past halfway
};
enum class PadKind { Keyboard, PlayStation, Xbox, Other };
struct PadState { float lx = 0, ly = 0, rx = 0, ry = 0, l2 = 0, r2 = 0; u32 buttons = 0, tapped = 0; bool connected = false; PadKind kind = PadKind::Keyboard; bool touch = false; float tapX = -1, tapY = -1; };   // sticks: right and up are positive. tapped: buttons that went down since the last look, even if they are up again. touch: thumbs on glass; tap: where a finger just came down beside the buttons, 0 to 1 from the top left, or -1

struct PlatformConfig { const char* title = "Headlights"; int width = 1920, height = 1080; bool fullscreen = false, headless = false, vsync = true; };

namespace plat {
bool init(const PlatformConfig& cfg);          // window, GL 3.3 core context, controller, log file
void shutdown();
bool pump(PadState& pad);                      // the first controller, or whatever else steers. False when the player wants to quit
int  pads(PadState out[2]);                    // after pump(): both controllers, and how many there are
void swap();
void drawableSize(int& w, int& h);
double seconds();                              // monotonic clock
void* glProc(const char* name);
const char* assetRoot();                       // ends with '/'
const char* saveRoot();                        // ends with '/'; log and settings go here
// Sound: 48 kHz stereo float, called from the audio thread.
bool startAudio(void (*mix)(float* interleaved, int frames, void* user), void* user);
void stopAudio();
void rumble(float low, float high, int ms);
void rumble2(int who, float low, float high, int ms);      // who: 0 or 1
void lightbar(float r, float g, float b);
void lightbar2(int who, float r, float g, float b);
// Last-resort message for when graphics cannot start. Must not need OpenGL.
void fatal(const char* message);
bool headlessContext(int w, int h);            // Linux tools only
}
void logf(const char* fmt, ...) __attribute__((format(printf, 1, 2)));
