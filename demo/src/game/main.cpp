// Headlights: starts the game, or plays it by itself without a window and records what happens.
//   headlights [--window] [--size 1920x1080] [--low|--high] [--pictures 512]        --pictures: nothing bigger than this, for small graphics memories
//   headlights --capture out.mp4 [--bot good|average|bad|shoots] [--seed 3] [--seconds 60] [--from intro|fight|paused|corner|won|late|decision|failed|failed2|failed3|card|settings] [--size 960x540] [--fps 30]
//   headlights --stills folder --at 2,5.5,9 [...]            pictures at those seconds instead of a video
//   headlights --stills folder --eye x,y,z,x,y,z[,fov] --at 8 [...]   the same, from a place of your own
//   headlights --stills folder --portrait everett            the picture for his tile (tools/portraits.sh makes them all)
//   headlights --stills folder --postcard plaza --hour 1      the picture of a place for the screen where it is chosen (tools/postcards.sh makes them all)
//   headlights --stills folder --cuts 1.0 --seconds 90 [...]  one picture this long after every camera cut
// Versus: --from select|faceoff|match|result [--fighters everett,billy] [--alone]      the computer plays both sides; --alone: only the right one, and the left one stands still; --special: both start with their special move ready; --place plaza: where (assets/env/plaza)
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include "audio/audio.h"
#include "game/bot.h"
#include "game/game.h"
#include "game/roster.h"
#include "game/sharpness.h"
#include "gfx/gpu.h"
#include "platform/platform.h"
#ifdef __EMSCRIPTEN__
#include <emscripten/emscripten.h>
#endif

using namespace game;
#ifdef __EMSCRIPTEN__
extern "C" EMSCRIPTEN_KEEPALIVE void webMore(int all) { moreFiles(all != 0); }      // the page fetches the fighters of Versus while the game already runs: more of them are in; all: that was the last lot
#endif
namespace {
struct Args { std::string face, capture, stills, bot = "average", from; std::vector<float> at; int w = 0, h = 0, seed = 3, fps = 30, crowd = 26, warm = 14, hour = -1; float seconds = 60, cuts = 0, gore = 0; bool window = false, skip = false, log = false, touch = false, alone = false, special = false, postcard = false; std::string one, two, portrait, place, likes; int quality = 1, winner = -1; std::vector<float> eye, hurt; };

bool gLite = false;                                              // --lite: the phone renderer, see gfx/lite.h
Args parse(int argc, char** argv) {
  Args a; for (int i = 1; i < argc; i++) {
    std::string s = argv[i]; auto next = [&]() -> const char* { return i + 1 < argc ? argv[++i] : ""; };
    if (s == "--capture") a.capture = next(); else if (s == "--stills") a.stills = next(); else if (s == "--bot") a.bot = next(); else if (s == "--from") a.from = next(); else if (s == "--hour") a.hour = atoi(next()); else if (s == "--winner") a.winner = atoi(next()); else if (s == "--party") a.likes = next(); else if (s == "--place") a.place = next(); else if (s == "--eye" || s == "--hurt") { std::vector<float>& to = s == "--eye" ? a.eye : a.hurt; const char* p = next(); while (*p) { char* e; to.push_back(strtof(p, &e)); if (e == p) break; p = *e == ',' ? e + 1 : e; } } else if (s == "--seed") a.seed = atoi(next()); else if (s == "--fps") a.fps = atoi(next()); else if (s == "--seconds") a.seconds = strtof(next(), nullptr); else if (s == "--crowd") a.crowd = atoi(next()); else if (s == "--warm") a.warm = atoi(next()); else if (s == "--cuts") a.cuts = strtof(next(), nullptr); else if (s == "--gore") a.gore = strtof(next(), nullptr); else if (s == "--face") a.face = next(); else if (s == "--size") sscanf(next(), "%dx%d", &a.w, &a.h);
    else if (s == "--window") a.window = true; else if (s == "--skip") a.skip = true; else if (s == "--log") a.log = true; else if (s == "--touch") a.touch = true; else if (s == "--alone") a.alone = true; else if (s == "--special") a.special = true; else if (s == "--portrait") { a.portrait = a.one = next(); a.two = "truck"; a.from = "select"; a.w = 1320; a.h = 744; if (a.at.empty()) a.at = {1.5f}; } else if (s == "--postcard") { a.postcard = true; a.place = next(); a.from = "match"; if (!a.w) { a.w = 1600; a.h = 900; } if (a.at.empty()) a.at = {2.2f}; } else if (s == "--fighters") { const std::string f = next(); const size_t c = f.find(','); a.one = f.substr(0, c); a.two = c == std::string::npos ? "" : f.substr(c + 1); } else if (s == "--low") { a.quality = 0; if (!gMostPixels) gMostPixels = 1024; } else if (s == "--pictures") gMostPixels = atoi(next()); else if (s == "--high") a.quality = 2; else if (s == "--lite") gLite = true; else if (s == "--quality") a.quality = atoi(next()); else if (s == "--at") { const char* p = next(); while (*p) { char* e; a.at.push_back(strtof(p, &e)); if (e == p) break; p = *e == ',' ? e + 1 : e; } }
  } return a;
}
gfx::Quality quality(int q) { gfx::Quality x; if (gLite) {} else if (q <= -1) x = {0.66f, 512, 3, 2, 4, false}; else if (q == 0) x = {0.80f, 1024, 4, 3, 5, true}; else if (q == 2) x = {1, 2048, 8, 6, 12, true, 4320}; 
  x.lite = gLite; return x;
}

void holdUp(Game& g, bool touch) {                              // two seconds in, somebody presses pause: the real menu, not only its darkness
  PadState p; p.connected = true; p.touch = touch; for (int i = 0; i < 150; i++) g.frame(p, 1 / 60.0f); p.buttons = BTN_OPTIONS; g.frame(p, 1 / 60.0f); p.buttons = 0; g.frame(p, 1 / 60.0f);
}
bool jump(Game& g, const std::string& to, const Args& a) {
  if (a.hour >= 0) g.everyHour(a.hour); if (!a.place.empty()) g.setPlace(a.place.c_str());
  if (!a.one.empty()) g.pickFighters(a.one.c_str(), a.two.empty() ? "truck" : a.two.c_str()); if (to == "settings") { g.paused = false; PadState p; p.connected = true; for (int i = 0; i < 90; i++) g.frame(p, 1 / 60.0f); for (u32 b : {BTN_DOWN, BTN_DOWN, BTN_CROSS}) { p.buttons = b; g.frame(p, 1 / 60.0f); p.buttons = 0; g.frame(p, 1 / 60.0f); } return true; }
  g.demo = !a.alone; g.winner = a.winner; g.likes = a.likes; g.special = a.special; g.gore = a.gore; if (to == "select") { g.go(Mode::Select); return true; } if (to == "where") { g.go(Mode::Where); return true; } if (to == "faceoff") { g.go(Mode::FaceOff); return true; } if (to == "match" || to == "waiting") { g.go(Mode::Match); if (to == "waiting") holdUp(g, a.touch); return true; } if (to == "result") { g.playOut(); return true; } g.demo = false;
  if (to.empty() || to == "title") return true; if (to == "intro") g.go(Mode::Intro); else if (to == "fight") g.go(Mode::Fight); else if (to == "won") g.forceResult(fight::R_WIN_TAP, false); else if (to == "late") g.forceResult(fight::R_WIN_TAP, true); else if (to == "decision") g.forceResult(fight::R_WIN_DECISION, false); else if (to == "failed") g.forceResult(fight::R_LOSE_KO, false); else if (to == "failed2" || to == "failed3") { g.losses = to[6] - '1'; g.forceResult(fight::R_LOSE_KO, false); } else if (to == "paused") { g.go(Mode::Fight); holdUp(g, a.touch); }
  else if (to == "corner") { g.go(Mode::Fight); g.go(Mode::Corner); } else if (to == "card") { g.forceResult(fight::R_WIN_TAP, false); g.go(Mode::Card); } else { logf("no such place: %s", to.c_str()); return false; } return true;
}

struct Wav { FILE* f = nullptr; u32 n = 0; bool open(const char* p) { f = fopen(p, "wb"); if (f) { u8 z[44] = {}; fwrite(z, 1, 44, f); } return f; } void put(const float* s, int frames) { std::vector<i16> o(size_t(frames) * 2); for (size_t i = 0; i < o.size(); i++) o[i] = i16(clampf(s[i], -1, 1) * 32767); fwrite(o.data(), 2, o.size(), f); n += u32(o.size() * 2); }
  void close() { u8 h[44] = {'R', 'I', 'F', 'F', 0, 0, 0, 0, 'W', 'A', 'V', 'E', 'f', 'm', 't', ' ', 16, 0, 0, 0, 1, 0, 2, 0}; auto w = [&](int at, u32 v) { memcpy(h + at, &v, 4); }; w(4, n + 36); w(24, 48000); w(28, 48000 * 4); h[32] = 4; h[34] = 16; memcpy(h + 36, "data", 4); w(40, n); fseek(f, 0, SEEK_SET); fwrite(h, 1, 44, f); fclose(f); } };

#if defined(__linux__) && !defined(DF_PS5) && !defined(__EMSCRIPTEN__)
int record(const Args& a) {
  int W = a.w ? a.w : 960, H = a.h ? a.h : 540; if (!plat::headlessContext(W, H)) { printf("no graphics here\n"); return 1; }
  bool pics = !a.stills.empty(); if (!gfx::init(quality(a.quality)) || !ui::init()) return 1; bool sound = aud::init(plat::assetRoot()); if (!sound) printf("no sound tables: recording without sound\n");
  Game g; g.seed = a.seed; g.botCorner = true; if (pics) g.forStills(); if (!g.create(a.crowd)) return 1; if (!jump(g, a.from, a)) return 1; if (!pics) g.arrive();      // a film runs faster than the clock, and would be over before its place stands
  for (size_t i = 0; i < 2 && i < a.hurt.size(); i++) g.fight.f[i].head = a.hurt[i];      // --hurt 0.8,0.5: how beaten up Boone and Truck start
  Bot bot(a.bot.c_str(), a.seed); bot.skipScenes = a.skip; Target pic; pic.create(W, H, {GL_RGBA8}); std::vector<u8> px(size_t(W) * size_t(H) * 4); std::vector<float> snd(1600); Wav wav; std::string wp = a.capture + ".wav"; FILE* ff = nullptr;
  if (!pics) { if (!wav.open(wp.c_str())) return 1; char cmd[1024]; snprintf(cmd, sizeof cmd, "ffmpeg -y -loglevel error -f rawvideo -pix_fmt rgba -s %dx%d -r %d -i - -vf vflip -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p '%s.tmp.mp4'", W, H, a.fps, a.capture.c_str()); ff = popen(cmd, "w"); if (!ff) return 1; }
  float end = a.seconds; if (pics && !a.cuts) { end = 0; for (float t : a.at) end = maxf(end, t); } int total = int(end * 60 + 0.5f), every = a.fps >= 60 ? 1 : a.fps >= 30 ? 2 : 4, warm = a.warm, lastCut = 0, cutFr = 0; double t0 = plat::seconds(), drawS = 0; int drawn = 0, mostDraws = 0, mostTris = 0; Mode last = g.mode; int lastState = -1;
  for (int fr = 0; fr <= total && !g.quit; fr++) {
    PadState p = bot.play(g, 1 / 60.0f); p.touch = a.touch; g.frame(p, 1 / 60.0f); if (a.postcard) g.postcard(); if (sound) aud::mix(snd.data(), 800, nullptr); if (!pics) { if (!sound) std::fill(snd.begin(), snd.end(), 0.0f); wav.put(snd.data(), 800); }
    if (a.log && g.mode == Mode::Match) { static int seen = -1; if (g.match.tick != seen) { seen = g.match.tick; for (int e = 0; e < g.match.numEv; e++) { const auto& E = g.match.ev[e]; printf("%7.2f    %-14s who %d %-10s dir %d power %.2f   bars %.2f %.2f heat %.2f %.2f\n", fr / 60.0f, fight::eventName(E.type), E.who, fight::moveName(E.move), E.dir, E.power, g.match.hp[0], g.match.hp[1], g.match.heat[0], g.match.heat[1]); } } }
    if (a.log) { if (g.mode != last) { printf("%7.2f  mode %d\n", fr / 60.0f, int(g.mode)); last = g.mode; } if (g.mode == Mode::Fight) { int st = int(g.fight.f[0].state) * 100 + int(g.fight.f[1].state); if (st != lastState) { lastState = st; printf("%7.2f  %-14s %-14s prompt %s\n", fr / 60.0f, fight::stateName(g.fight.f[0].state), fight::stateName(g.fight.f[1].state), fight::promptName(g.fight.prompt)); } static int lastTick = -1; bool fresh = g.fight.tick != lastTick; lastTick = g.fight.tick; for (int e = 0; fresh && e < g.fight.numEv; e++) printf("%7.2f    %s who %d move %d dir %d power %.2f apart %.2f\n", fr / 60.0f, fight::eventName(g.fight.ev[e].type), g.fight.ev[e].who, g.fight.ev[e].move, g.fight.ev[e].dir, g.fight.ev[e].power, length(flat(g.fight.f[1].pos - g.fight.f[0].pos))); } }
    bool draw = pics ? false : fr % every == 0; int shot = -1; if (g.director.shots != lastCut) { lastCut = g.director.shots; cutFr = fr; if (a.log) printf("%7.2f  cut %d\n", fr / 60.0f, lastCut); } if (a.cuts > 0 && g.mode != Mode::Fight) { int n = cutFr + int(a.cuts * 60); if (fr > n - warm && fr <= n) draw = true; if (fr == n) shot = 0; } if (pics) for (size_t i = 0; i < a.at.size(); i++) { int n = int(a.at[i] * 60 + 0.5f); if (fr > n - warm && fr <= n) draw = true; if (fr == n) shot = int(i); } if (!draw) continue;
    if (!a.portrait.empty()) g.portrait();
    if (a.eye.size() >= 6) { g.rig.cam.eye = {a.eye[0], a.eye[1], a.eye[2]}; g.rig.cam.at = {a.eye[3], a.eye[4], a.eye[5]}; if (a.eye.size() > 6) g.rig.cam.fov = a.eye[6] * DEG; } 
    if (!a.portrait.empty()) g.portrait(); if (!a.face.empty()) { int i = 0; float side = 0, far = 0.9f; sscanf(a.face.c_str(), "%d,%f,%f", &i, &side, &far); g.faceCam(i & 1, side * DEG, far); } double d0 = plat::seconds(); g.draw(W, H, pic.fbo); glBindFramebuffer(GL_FRAMEBUFFER, pic.fbo); if (!pics || shot >= 0) glReadPixels(0, 0, W, H, GL_RGBA, GL_UNSIGNED_BYTE, px.data()); drawS += plat::seconds() - d0; drawn++; mostDraws = std::max(mostDraws, gfx::timing().draws); mostTris = std::max(mostTris, gfx::timing().tris);
    if (shot >= 0) { for (size_t i = 3; i < px.size(); i += 4) px[i] = 255; char n[600]; snprintf(n, sizeof n, "%s/%06.2f.png", a.stills.c_str(), fr / 60.0f); savePng(n, W, H, px.data(), true); } else if (ff) fwrite(px.data(), 1, px.size(), ff); if (drawn % 150 == 0) { printf("%5.1f s of %5.1f, %.0f ms a picture\n", fr / 60.0f, end, drawS / drawn * 1000); fflush(stdout); }
  }
  glCheck("record"); if (ff) { pclose(ff); wav.close(); char cmd[2048]; snprintf(cmd, sizeof cmd, "ffmpeg -y -loglevel error -i '%s.tmp.mp4' -i '%s' -c:v copy -c:a aac -b:a 160k -shortest -movflags +faststart '%s' && rm -f '%s.tmp.mp4' '%s'", a.capture.c_str(), wp.c_str(), a.capture.c_str(), a.capture.c_str(), wp.c_str()); if (system(cmd) != 0) { printf("putting sound and picture together failed\n"); return 1; } }
  printf("done: %d pictures, %.0f ms each, %.0f s in all; busiest picture: %d draws, %.2f million triangles\n", drawn, drawn ? drawS / drawn * 1000 : 0, plat::seconds() - t0, mostDraws, mostTris * 1e-6); aud::shutdown(); return 0;
}
#endif

// The game as people play it.
struct Live {
  Args a; Game g; PadState pad[2]; Sharpness sharp; int q = 1; double last = 0; float slow = 0, warm = 4, rate = 60, told = 0; int thumbs = -1; std::string wanted;
  bool start() {
    double t0 = plat::seconds(); PlatformConfig c; c.fullscreen = !a.window; if (a.w) { c.width = a.w; c.height = a.h; } if (!plat::init(c)) return false;
    q = a.quality; if (!gfx::init(quality(q)) || !ui::init()) { plat::fatal("The graphics did not start. See headlights.log."); return false; }
    bool sound = aud::init(plat::assetRoot(), gLite); if (!sound) logf("no sound tables, playing silent");      // a phone unpacks its sounds while the game runs
    g.seed = a.seed == 3 ? int(plat::seconds() * 1000) % 9973 + 1 : a.seed;
#if defined(DF_PS5) || defined(__EMSCRIPTEN__)
    g.canQuit = false;
#endif
    if (!g.create(a.crowd)) { plat::fatal("Some of the game's files are missing. See headlights.log."); return false; }
    g.keep = 4; if (!jump(g, a.from, a)) return false;
    if (a.from != "match" && a.from != "faceoff") g.demo = false;
    if (sound) plat::startAudio(aud::mix, nullptr);
    last = plat::seconds(); logf("loading finished in %.1f s", last - t0); return true;
  }
  bool frame() {                                               // false when it is time to go home
    if (g.quit || !plat::pump(pad[0])) return false; plat::pads(pad);
    double now = plat::seconds(); float dt = clampf(float(now - last), 1 / 240.0f, 1 / 8.0f); last = now; g.frame(pad[0], dt, &pad[1]); int w, h; plat::drawableSize(w, h); if (w > 0 && h > 0) g.draw(w, h, 0); plat::swap();
#ifdef __EMSCRIPTEN__
    if (int n = g.thumbs(); n != thumbs) { thumbs = n; EM_ASM({ if (Module.onThumbs) Module.onThumbs($0); }, n); }      // the page draws the buttons
    if (const std::string w = g.waitsFor(); w != wanted) { wanted = w; EM_ASM({ if (Module.onWant) Module.onWant(UTF8ToString($0)); }, w.c_str()); }      // and brings the place somebody is waiting for
#endif
    // For the pause screen: how fast it really runs, and at what size.
    if (!g.paused) { rate += (1 / dt - rate) * minf(dt * 0.7f, 1); if ((told -= dt) < 0) { told = 0.5f; char b[96]; const gfx::Timing& t = gfx::timing(); snprintf(b, sizeof b, "%.0f pictures a second at %d x %d", rate, t.w, t.h); g.speed = b; } }
    if (gLite) { // a phone: the picture gets a little softer or sharper as it goes along
      if (!g.paused && sharp.step(dt)) { gfx::Quality x = quality(q); x.scale *= sharp.scale; x.extras = sharp.film; gfx::setQuality(x); logf("sharpness %.0f%%%s", sharp.scale * 100, sharp.film ? "" : ", no film effects"); }
      return true;
    }
    // Too slow for this machine? Take one step down and stay there.
    if (warm > 0) { warm -= dt; return true; }
    slow += (dt - slow) * 0.02f; if (slow > 1 / 52.0f && q > -1) { q--; logf("%.1f ms a frame: quality down to %d", slow * 1000, q); gfx::setQuality(quality(q)); warm = 3; slow = 0; }
    return true;
  }
  void stop() { logf("bye"); plat::stopAudio(); aud::shutdown(); plat::shutdown(); }
};
}

int gameMain(int argc, char** argv) {
  Args a = parse(argc, argv);
#if defined(__linux__) && !defined(DF_PS5) && !defined(__EMSCRIPTEN__)
  if (!a.capture.empty() || !a.stills.empty()) return record(a);
#endif
  static Live live; live.a = a; if (!live.start()) return 1;
#if defined(__EMSCRIPTEN__)
  emscripten_set_main_loop([] { if (!live.frame()) { emscripten_cancel_main_loop(); live.stop(); } }, 0, false);      // the browser calls us once per picture
#else
  while (live.frame()) {}
  live.stop();
#endif
  return 0;
}

#if !defined(DF_PS5)
#if defined(_WIN32)
#include <SDL.h>
#endif
int main(int argc, char** argv) { return gameMain(argc, argv); }
#endif
