// PC (and browser) version of platform.h, built on SDL2.
#include <SDL.h>
#include <cstdio>
#include <cstdlib>
#include <string>
#include "gfx/gl.h"
#include "platform/platform.h"
#ifdef __EMSCRIPTEN__
#include <emscripten/emscripten.h>
#include <emscripten/html5.h>
static PadState gThumbs; static u32 gTapped = 0; static float gTapX = -1, gTapY = -1; static bool gTouchLast = true;       // thumbs on the glass: the page draws the buttons and calls these
extern "C" EMSCRIPTEN_KEEPALIVE void webPad(float lx, float ly, int buttons, int on) { gTapped |= u32(buttons) & ~gThumbs.buttons; gThumbs = PadState(); gThumbs.lx = lx; gThumbs.ly = ly; gThumbs.buttons = u32(buttons); gThumbs.connected = on != 0; gTouchLast = true; }
extern "C" EMSCRIPTEN_KEEPALIVE void webTap(float x, float y) { gTapX = x; gTapY = y; gTouchLast = true; gThumbs.connected = true; }
#endif

static FILE* gLog = nullptr;
void logf(const char* fmt, ...) {
  char b[2048]; va_list a; va_start(a, fmt); vsnprintf(b, sizeof b, fmt, a); va_end(a);
  fprintf(stderr, "%s\n", b); if (gLog) { fprintf(gLog, "%s\n", b); fflush(gLog); }
}

namespace plat {
static SDL_Window* gWin = nullptr; static SDL_GLContext gCtx = nullptr; static SDL_AudioDeviceID gAudio = 0;
static SDL_GameController* gPads[2] = {}; static PadState gLast[2]; static u32 gQuick[2] = {};      // two controllers; gQuick: buttons that went down since the last look, even if they are up again
static std::string gAssets, gSave; static bool gHeadless = false, gKeyboardLast = true; static int gW = 1920, gH = 1080;
static void (*gMix)(float*, int, void*) = nullptr; static void* gMixUser = nullptr;

static bool exists(const std::string& p) { FILE* f = fopen(p.c_str(), "rb"); if (f) fclose(f); return f != nullptr; }
static void findFolders() {
  if (!gAssets.empty()) return;
  const char* env = getenv("DF_ASSETS"); std::string base; if (char* b = SDL_GetBasePath()) { base = b; SDL_free(b); }
  const std::string tries[] = {env ? std::string(env) + "/" : "", base + "assets/", "assets/", "demo/assets/", base + "../assets/"};
  for (auto& t : tries) if (!t.empty() && exists(t + "shaders/common.glsl")) { gAssets = t; break; }
  if (gAssets.empty()) gAssets = env ? std::string(env) + "/" : "assets/";
  if (const char* s = getenv("DF_SAVE")) gSave = std::string(s) + "/"; else if (char* p = SDL_GetPrefPath("DestinyFighter", "Headlights")) { gSave = p; SDL_free(p); } else gSave = "./";
}
const char* assetRoot() { findFolders(); return gAssets.c_str(); }
const char* saveRoot() { findFolders(); return gSave.c_str(); }
void* glProc(const char* n) { return SDL_GL_GetProcAddress(n); }
double seconds() { static u64 t0 = SDL_GetPerformanceCounter(); return double(SDL_GetPerformanceCounter() - t0) / double(SDL_GetPerformanceFrequency()); }

static SDL_JoystickID idOf(SDL_GameController* p) { return SDL_JoystickInstanceID(SDL_GameControllerGetJoystick(p)); }
static void openPads() {
  for (int i = 0; i < SDL_NumJoysticks(); i++) {
    if (!SDL_IsGameController(i)) continue; bool known = false; for (auto* p : gPads) known = known || (p && idOf(p) == SDL_JoystickGetDeviceInstanceID(i));
    for (auto*& p : gPads) if (!known && !p) { p = SDL_GameControllerOpen(i); known = true; if (p) logf("controller %d: %s", int(&p - gPads) + 1, SDL_GameControllerName(p)); }
  }
}

bool init(const PlatformConfig& c) {
  findFolders(); if (!gLog) gLog = fopen((gSave + "headlights.log").c_str(), "w");
  gHeadless = c.headless; gW = c.width; gH = c.height; logf("assets: %s", gAssets.c_str());
#if defined(__linux__) && !defined(__EMSCRIPTEN__)
  if (gHeadless) { SDL_Init(SDL_INIT_TIMER); return headlessContext(gW, gH); }
#endif
  if (SDL_Init(SDL_INIT_VIDEO | SDL_INIT_AUDIO | SDL_INIT_GAMECONTROLLER | SDL_INIT_TIMER) != 0) { logf("SDL did not start: %s", SDL_GetError()); return false; }
#ifdef __EMSCRIPTEN__
  SDL_GL_SetAttribute(SDL_GL_CONTEXT_PROFILE_MASK, SDL_GL_CONTEXT_PROFILE_ES); SDL_GL_SetAttribute(SDL_GL_CONTEXT_MAJOR_VERSION, 3); SDL_GL_SetAttribute(SDL_GL_CONTEXT_MINOR_VERSION, 0);
#else
  SDL_GL_SetAttribute(SDL_GL_CONTEXT_PROFILE_MASK, SDL_GL_CONTEXT_PROFILE_CORE); SDL_GL_SetAttribute(SDL_GL_CONTEXT_MAJOR_VERSION, 3); SDL_GL_SetAttribute(SDL_GL_CONTEXT_MINOR_VERSION, 3);
#endif
  SDL_GL_SetAttribute(SDL_GL_DOUBLEBUFFER, 1); SDL_GL_SetAttribute(SDL_GL_DEPTH_SIZE, 0);
  u32 fl = SDL_WINDOW_OPENGL | SDL_WINDOW_RESIZABLE | SDL_WINDOW_ALLOW_HIGHDPI | (c.fullscreen ? SDL_WINDOW_FULLSCREEN_DESKTOP : 0);
  gWin = SDL_CreateWindow(c.title, SDL_WINDOWPOS_CENTERED, SDL_WINDOWPOS_CENTERED, c.width, c.height, fl);
  if (!gWin) { logf("no window: %s", SDL_GetError()); return false; }
  gCtx = SDL_GL_CreateContext(gWin); if (!gCtx) { logf("no OpenGL 3.3: %s", SDL_GetError()); return false; }
  if (c.vsync && SDL_GL_SetSwapInterval(-1) != 0) SDL_GL_SetSwapInterval(1);
  if (!c.vsync) SDL_GL_SetSwapInterval(0);
#ifdef __EMSCRIPTEN__
  { EMSCRIPTEN_WEBGL_CONTEXT_HANDLE x = emscripten_webgl_get_current_context(); for (const char* n : {"EXT_color_buffer_float", "EXT_color_buffer_half_float", "OES_texture_float_linear"}) logf("%s: %s", n, emscripten_webgl_enable_extension(x, n) ? "yes" : "no"); }
  bool ok = loadGL();
#else
  bool ok = loadGL(glProc);
#endif
  if (ok) logf("graphics: %s", (const char*)glGetString(GL_RENDERER));
  SDL_GameControllerEventState(SDL_ENABLE); openPads(); return ok;
}

void shutdown() {
  stopAudio(); for (auto*& p : gPads) { if (p) SDL_GameControllerClose(p); p = nullptr; }
  if (gCtx) SDL_GL_DeleteContext(gCtx);
  if (gWin) SDL_DestroyWindow(gWin);
  gCtx = nullptr; gWin = nullptr; SDL_Quit(); if (gLog) fclose(gLog);
  gLog = nullptr;
}

static void deadzone(float& x, float& y) { float l = sqrtf(x * x + y * y); if (l < 0.18f) { x = y = 0; return; } float k = minf(1, (l - 0.18f) / 0.78f) / l; x *= k; y *= k; }
static const struct { SDL_GameControllerButton b; u32 m; } kMap[] = {{SDL_CONTROLLER_BUTTON_A, BTN_CROSS}, {SDL_CONTROLLER_BUTTON_B, BTN_CIRCLE}, {SDL_CONTROLLER_BUTTON_X, BTN_SQUARE}, {SDL_CONTROLLER_BUTTON_Y, BTN_TRIANGLE},
  {SDL_CONTROLLER_BUTTON_LEFTSHOULDER, BTN_L1}, {SDL_CONTROLLER_BUTTON_RIGHTSHOULDER, BTN_R1}, {SDL_CONTROLLER_BUTTON_LEFTSTICK, BTN_L3}, {SDL_CONTROLLER_BUTTON_RIGHTSTICK, BTN_R3}, {SDL_CONTROLLER_BUTTON_DPAD_UP, BTN_UP}, {SDL_CONTROLLER_BUTTON_DPAD_DOWN, BTN_DOWN},
  {SDL_CONTROLLER_BUTTON_DPAD_LEFT, BTN_LEFT}, {SDL_CONTROLLER_BUTTON_DPAD_RIGHT, BTN_RIGHT}, {SDL_CONTROLLER_BUTTON_START, BTN_OPTIONS}, {SDL_CONTROLLER_BUTTON_BACK, BTN_CREATE}, {SDL_CONTROLLER_BUTTON_TOUCHPAD, BTN_TOUCH}};

// Adds what one controller is doing to p.
static void look(int i, PadState& p) {
  SDL_GameController* c = gPads[i]; if (!c) return; auto axis = [&](SDL_GameControllerAxis a) { return clampf(SDL_GameControllerGetAxis(c, a) / 32000.0f, -1, 1); };
  p.connected = true; float lx = axis(SDL_CONTROLLER_AXIS_LEFTX), ly = -axis(SDL_CONTROLLER_AXIS_LEFTY), rx = axis(SDL_CONTROLLER_AXIS_RIGHTX), ry = -axis(SDL_CONTROLLER_AXIS_RIGHTY); deadzone(lx, ly); deadzone(rx, ry);
  if (lx != 0 || ly != 0) { p.lx = lx; p.ly = ly; }
  if (rx != 0 || ry != 0) { p.rx = rx; p.ry = ry; }
  p.l2 = maxf(p.l2, axis(SDL_CONTROLLER_AXIS_TRIGGERLEFT)); p.r2 = maxf(p.r2, axis(SDL_CONTROLLER_AXIS_TRIGGERRIGHT)); if (p.l2 > 0.5f) p.buttons |= BTN_L2;
  if (p.r2 > 0.5f) p.buttons |= BTN_R2;
  for (auto& m : kMap) if (SDL_GameControllerGetButton(c, m.b)) p.buttons |= m.m;
  p.tapped |= gQuick[i]; gQuick[i] = 0; const SDL_GameControllerType t = SDL_GameControllerGetType(c);
  p.kind = (t == SDL_CONTROLLER_TYPE_PS3 || t == SDL_CONTROLLER_TYPE_PS4 || t == SDL_CONTROLLER_TYPE_PS5) ? PadKind::PlayStation : (t == SDL_CONTROLLER_TYPE_XBOX360 || t == SDL_CONTROLLER_TYPE_XBOXONE) ? PadKind::Xbox : PadKind::Other;
}

bool pump(PadState& p) {
  p = PadState(); if (gHeadless) return true;
  SDL_Event e; bool run = true;
  while (SDL_PollEvent(&e)) {
    if (e.type == SDL_QUIT) run = false;
    if (e.type == SDL_KEYDOWN) { gKeyboardLast = true; if ((e.key.keysym.sym == SDLK_RETURN && (e.key.keysym.mod & KMOD_ALT)) || e.key.keysym.sym == SDLK_F11) { bool fs = SDL_GetWindowFlags(gWin) & SDL_WINDOW_FULLSCREEN_DESKTOP; SDL_SetWindowFullscreen(gWin, fs ? 0 : SDL_WINDOW_FULLSCREEN_DESKTOP); } }
    if (e.type == SDL_CONTROLLERBUTTONDOWN) { gKeyboardLast = false; for (int i = 0; i < 2; i++) if (gPads[i] && idOf(gPads[i]) == e.cbutton.which) for (auto& m : kMap) if (m.b == e.cbutton.button) gQuick[i] |= m.m; }
#ifdef __EMSCRIPTEN__
    if (e.type == SDL_CONTROLLERBUTTONDOWN || e.type == SDL_KEYDOWN) gTouchLast = false;
#endif
    if (e.type == SDL_CONTROLLERAXISMOTION && abs(e.caxis.value) > 12000) gKeyboardLast = false;
    if (e.type == SDL_CONTROLLERDEVICEADDED) openPads();
    if (e.type == SDL_CONTROLLERDEVICEREMOVED) for (auto*& c : gPads) if (c && idOf(c) == e.cdevice.which) { SDL_GameControllerClose(c); c = nullptr; if (&c == gPads) gKeyboardLast = true; openPads(); }
  }
  const u8* k = SDL_GetKeyboardState(nullptr); auto key = [&](int s, u32 b) { if (k[s]) p.buttons |= b; };
  if (k[SDL_SCANCODE_D]) p.lx += 1;
  if (k[SDL_SCANCODE_A]) p.lx -= 1;
  if (k[SDL_SCANCODE_W]) p.ly += 1;
  if (k[SDL_SCANCODE_S]) p.ly -= 1;
  float l = sqrtf(p.lx * p.lx + p.ly * p.ly); if (l > 1) { p.lx /= l; p.ly /= l; }
  key(SDL_SCANCODE_J, BTN_SQUARE); key(SDL_SCANCODE_K, BTN_TRIANGLE); key(SDL_SCANCODE_L, BTN_CIRCLE); key(SDL_SCANCODE_SPACE, BTN_CROSS); key(SDL_SCANCODE_RETURN, BTN_CROSS);
  key(SDL_SCANCODE_LSHIFT, BTN_R2); key(SDL_SCANCODE_Q, BTN_L1); key(SDL_SCANCODE_E, BTN_R1); key(SDL_SCANCODE_C, BTN_L2); key(SDL_SCANCODE_ESCAPE, BTN_OPTIONS); key(SDL_SCANCODE_TAB, BTN_CREATE);
  key(SDL_SCANCODE_UP, BTN_UP); key(SDL_SCANCODE_DOWN, BTN_DOWN); key(SDL_SCANCODE_LEFT, BTN_LEFT); key(SDL_SCANCODE_RIGHT, BTN_RIGHT);
  if (k[SDL_SCANCODE_LSHIFT]) p.r2 = 1;
  look(0, p);
  if (gKeyboardLast) p.kind = PadKind::Keyboard;
#ifdef __EMSCRIPTEN__
  if (gThumbs.connected) { p.connected = true; p.touch = gTouchLast; p.tapX = gTapX; p.tapY = gTapY; gTapX = gTapY = -1; if (gThumbs.lx != 0 || gThumbs.ly != 0) { p.lx = gThumbs.lx; p.ly = gThumbs.ly; } p.buttons |= gThumbs.buttons; p.tapped |= gTapped; gTapped = 0; if (p.buttons & BTN_R2) p.r2 = 1; if (gKeyboardLast) p.kind = PadKind::PlayStation; }
#endif
  gLast[0] = p; return run;
}
int pads(PadState out[2]) { gLast[1] = PadState(); look(1, gLast[1]); out[0] = gLast[0]; out[1] = gLast[1]; return int(out[0].connected) + int(out[1].connected); }

void swap() { if (gWin) SDL_GL_SwapWindow(gWin); }
void drawableSize(int& w, int& h) {
#ifdef __EMSCRIPTEN__
  emscripten_get_canvas_element_size("#canvas", &w, &h); return;                   // the page picks the size
#endif
  if (gWin) SDL_GL_GetDrawableSize(gWin, &w, &h); else { w = gW; h = gH; }
}

static void SDLCALL audioThunk(void*, u8* out, int bytes) { int frames = bytes / 8; if (gMix) gMix(reinterpret_cast<float*>(out), frames, gMixUser); else memset(out, 0, size_t(bytes)); }
bool startAudio(void (*mix)(float*, int, void*), void* user) {
  if (gHeadless) return false;
  gMix = mix; gMixUser = user; SDL_AudioSpec want{}, got{}; want.freq = 48000; want.format = AUDIO_F32SYS; want.channels = 2; want.samples = 512; want.callback = audioThunk;
  gAudio = SDL_OpenAudioDevice(nullptr, 0, &want, &got, 0); if (!gAudio) { logf("no sound: %s", SDL_GetError()); return false; }
  SDL_PauseAudioDevice(gAudio, 0); return true;
}
void stopAudio() { if (gAudio) SDL_CloseAudioDevice(gAudio); gAudio = 0; gMix = nullptr; }
void rumble2(int who, float lo, float hi, int ms) { if (who == 0) rumble(lo, hi, ms); else if (gPads[1]) SDL_GameControllerRumble(gPads[1], u16(sat(lo) * 65535), u16(sat(hi) * 65535), u32(ms)); }
void rumble(float lo, float hi, int ms) { if (gPads[0]) SDL_GameControllerRumble(gPads[0], u16(sat(lo) * 65535), u16(sat(hi) * 65535), u32(ms));
#ifdef __EMSCRIPTEN__
  else if (gThumbs.connected) EM_ASM({ if (navigator.vibrate) navigator.vibrate($0); }, minf(float(ms), 200) * minf(maxf(lo, hi) + 0.2f, 1));      // Android phones; iPhones have no such thing
#endif
}
void lightbar(float r, float g, float b) { lightbar2(0, r, g, b); }
void lightbar2(int who, float r, float g, float b) { if (gPads[who]) SDL_GameControllerSetLED(gPads[who], u8(sat(r) * 255), u8(sat(g) * 255), u8(sat(b) * 255)); }
void fatal(const char* m) { logf("FATAL: %s", m); if (!gHeadless) SDL_ShowSimpleMessageBox(SDL_MESSAGEBOX_ERROR, "Headlights", m, gWin); }
}
