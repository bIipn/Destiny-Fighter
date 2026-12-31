// The whole game, from the main menu to the end card: the story's fight, and Versus.
#pragma once
#include "fight/fight.h"
#include "game/camera.h"
#include "game/crowd.h"
#include "game/director.h"
#include "game/duel.h"
#include "game/fx.h"
#include "game/hud.h"
#include "game/pace.h"
#include "game/roster.h"
#include "game/voice.h"
#include "game/world.h"

namespace game {
enum class Mode { Title, Intro, Fight, Corner, Won, Failed, Card, Select, FaceOff, Match, Result };      // from Select on: Versus
struct Cast { Actor lonnie, strother, wyatt, ofelia, driver, kid; };

class Game {
 public:
  bool create(int crowd);
  void frame(const PadState& pad, float dt, const PadState* second = nullptr);      // think. second: the other player's controller
  void draw(int w, int h, GLuint target = 0);                  // show
  void go(Mode m);
  bool quit = false; Mode mode = Mode::Title; bool paused = false; bool canQuit = true; std::string speed;      // speed: how fast it runs, in words, for the pause screen
  fight::Fight fight, before; int losses = 0;
  Director director; CameraRig rig; float modeT = 0;
  void forStills() { hud_.still = crowd_.atOnce = true; }
  void setHour(int h) { world_.hour = h; }                     // tools
  bool botCorner = false;                                      // tools: pick for the player
  int seed = 1; void forceResult(fight::Result r, bool late);  // tools: jump to an ending
  int thumbs() const;                                          // which buttons a phone shows on the glass: 0 none (menus take taps), 1 only pause. The story: 2 on his feet, 3 on top of Truck, 4 held: pull. Versus: 5 on his feet, 6 the same with the signature move ready, 7 on top, 8 held or underneath: pull, 9 knocked down
  // Versus
  fight::Versus match, matchBefore; int level = 1, keep = 4;   // level: how good the computer is, 0 to 2. keep: how many fighters may stay in memory at once
  bool demo = false, special = false; void pickFighters(const char* one, const char* two); void playOut(); void portrait(); bool bare = false;      // bare: one fighter and nothing written over him. tools: special: both start with their special move ready; the computer plays both; choose the two; jump to the result
  bool versusMode() const;

 private:
  // game.cpp
  bool storyDuel(); void startFight(bool fromBell); void stepFight(const PadState& pad, float dt); void event(const fight::Event& e); void overFight(float dt); void coach(float dt); void shout(); void ambience(float dt); void placeCorner(); void people(float dt); void pauseMenu(const PadState& pad, float dt); void stepSounds(); void settings(bool save); void openPause(); void namePause(); void titleMenu(const PadState& pad, u32 pressed, float dt); void bleed(int who, int side, float blood, float bruise);
  // versus_mode.cpp
  void selectScene(); void stepSelect(const PadState* pad, const u32* pressed, float dt); void faceOff(); void startMatch(); void stepMatch(const PadState* pad, float dt); void matchEvent(const fight::Event& e); void resultScene(); void stepResult(const PadState* pad, const u32* pressed, float dt); void versusAir(float dt);
  void seat(int side, int roster); void pose(int side, bool hello); void studio(gfx::Frame& f); void shine(gfx::Frame& f); void roundCall(); void breaths(bool on); void nextLight(); void nextLevel(); void say(const std::string& id); void calls(); const Entry& who(int side) const; fight::Keys keysOf(int side, const PadState& pad, u32 pressed);
  FighterScreen screen_; fight::Brain brain_[2]; bool human_[2] = {true, false}, flick_[2] = {false, false}; int score_[2] = {0, 0}, hVs_[2] = {0, 0}, hTheme_ = 0; u32 latched2_ = 0, was2_ = 0; bool there2_ = false; float hurtOf_[2] = {0, 0}, lowOf_[2] = {0, 0}, startT_ = -1; std::vector<std::string> says_, guests_, notes_; std::vector<int> does_;
  // scenes.cpp
  void intro(); void cornerScene(); void wonScene(); void payoff(); void failScene(); void titleScene(); void stage(); void walk(Actor& a, vec3 to, float seconds, const char* clipName);
  void hold(const Actor& a, int hand, const char* model, vec3 off = {}, float turn = 0);      // something in a hand (0 left, 1 right) until the next stage(). off: along the palm toward the thumb, toward the finger tips, out of the palm
  struct Held { const Actor* who; int hand, model; vec3 off; float turn; }; std::vector<Held> held_; float rollT_ = -1, winTo_ = 0;
  Duel duel_; Cast cast_; Crowd crowd_; Fx fx_; World world_; Voice voice_; Hud hud_; Menu menu_, pause_; gfx::Frame frame_; Rng rng_{3};
  fight::Fight bell_; bool haveBell_ = false, assist_ = false, learned_ = false, duelOn_ = false, tapped_ = false, rumble_ = true, effects_ = true, cornerPick_ = false; fight::Corner advice_ = fight::C_NONE;
  int bled_[2][8]{};                                          // how often each cut on each fighter has opened
  float aside_[6] = {1, 1, 1, 1, 1, 1};                        // the cast in a fight: whoever gets between the camera and the two of them goes, like the crowd does
  Pace pace_; float dt_ = 1 / 60.0f, energy_ = 0.2f, mood_ = 0, read_ = 0, hurt_ = 0, low_ = 0, beat_ = 0, dark_ = 1, over_ = 0, idleT_ = 0, noiseT_ = 1, cornerT_ = 0, pickT_ = 0, time_ = 0, bars_ = 0, skip_ = 0, exposure_ = 1, still_ = 0, place_ = -1, tape_ = -1, title_ = 0, musicK_ = 0, helpT_ = -1; u32 latched_ = 0, was_ = 0; bool there_ = false; std::string why_, tip_;
  struct Walk { Actor* a; vec3 from, to; float t, dur; }; std::vector<Walk> walks_; int hTruck2_ = 0, hNight_ = 0, hFlare_ = 0, hNeon_ = 0, hMusic_ = 0, hBreath_ = 0, hTruck_ = 0, hHeart_ = 0, hTitle_ = 0; std::vector<int> hIdle_;
};
}
