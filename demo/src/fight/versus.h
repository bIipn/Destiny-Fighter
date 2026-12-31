// The rules of Versus: two fighters with the same chances, each steered by a player or by the computer.
// No graphics, no sound, no clock of its own: call step() 60 times a second. The same inputs and seed always give the same fight.
#pragma once
#include "fight/bout.h"

namespace fight {

constexpr float VERSUS_CLOCK = 120, VERSUS_RATE = 1.5f;          // a round shows 2:00 and lasts 80 real seconds
constexpr int FALL = 72;                                         // frames of S_DOWN until he lies still: as long as the falling clip
constexpr int RISE = 66;                                         // frames of S_RISE

// ---------------------------------------------------------------- who is fighting. Numbers only: names, looks and voices are in src/game/roster.h
struct Combo { const char* name; Move move[5]; int n; };         // landing all of it, one after another, makes the last blow count for more

enum Sting : u8 { STING_NONE, STING_DOWN, STING_PUSH, STING_BODY, STING_LEGS, STING_SHOT };      // what a signature blow does besides hurting: knocks him down, throws him back, takes his wind, takes his legs away, goes straight into P_SHOT and nobody can stuff it
struct Signature {                                               // one per fighter, ready when `heat` is full
  const char* name;
  int hit[3], hits, length;                                      // frames on which it lands (up to three blows), and how long it takes
  float reach, travel, damage;                                   // reach of the blow; how far he comes in with it, metres; all of its damage together
  Sting sting; bool throughGuard, grabs, vanish;                 // grabs: P_SIGNATURE, with paired clips (see versus_styles.cpp for its frames). vanish: he is behind the other man when it lands
  bool wide, under;                                              // wide: slipping doesn't get you out of its way; stepping back does. under: he ducks as he comes in, so a straight goes over him
};

struct Style {
  const char* id;                                                // "everett": the same name as his model and his folder of clips
  float height, weight;                                          // metres, kilograms: weight moves people, and is hard to move
  float reach;                                                   // added to the reach of every blow, metres: short arms have to get closer
  float speed, pace;                                             // how quickly blows start and come back; how fast he walks. 1 is the middle
  float power, kick;                                             // damage with the hands, with the legs
  float chin, gas;                                               // what he can take; how quickly his wind comes back
  float shoot, sprawl;                                           // taking people down; not being taken down
  float ground, escape;                                          // hurting them from on top; getting out from underneath
  float trim;                                                    // the last few percent, set by the balance tool so that nobody has an easy fight
  Combo combo[4]; Signature sig;
  float likes[MOVE_COUNT];                                       // for the computer: how fond he is of each move
};
extern const Style kStyles[]; extern const int kNumStyles;
float edge(int style, int other);                                // what is left between two styles: how much of his blows arrives in the other man's bar, 1.03 is three percent more. Also set by the balance tool
int styleIndex(const char* id);                                  // -1 if there is nobody of that name

// ---------------------------------------------------------------- what the players do
enum Key : u32 {                                                 // set only in the step in which the button goes down
  KEY_LEFT = 1,                                                  // left hand: jab; hook when the stick points at him; to the body with `low`
  KEY_RIGHT = 2,                                                 // right hand: straight; overhand when the stick points at him; to the body with `low`; uppercut out of a slip
  KEY_KICK = 4,                                                  // low kick; high when the stick points at him; to the body with `low`. In the clinch: a knee
  KEY_SHOOT = 8,                                                 // takedown; clinch when they are chest to chest; sprawl when the other man shoots; peel, buck, get up: whatever gets him out of trouble
  KEY_SLIP = 16, KEY_SLIP_LEFT = 32, KEY_SLIP_RIGHT = 64,        // slip where the stick points, or to a side
  KEY_SIGNATURE = 128
};
struct Keys { vec3 move; bool guard = false, low = false; u32 press = 0; };      // move: where the stick points, in the world, length 0 to 1

// ---------------------------------------------------------------- the fight
struct Card { int style[2] = {0, 1}; int rounds = 3; u32 seed = 1; float handicap[2] = {1, 1}; };      // handicap: how much health each starts with
enum Ending : u8 { END_NONE, END_KO, END_STOPPED, END_TAP, END_CHOKE, END_DECISION, END_DRAW };        // STOPPED: knocked down once too often
struct Tally { int thrown = 0, landed = 0, kicks = 0, kicksLanded = 0, slips = 0, shots = 0, takedowns = 0, downs = 0, combos = 0; float damage = 0, onTop = 0; };      // downs: how often he knocked the other man down. onTop: seconds

struct Versus : Bout {
  // ---- read these, and everything in Bout, after step()
  Card card; const Style* style[2] = {}; Tally tally[2];
  Ending ending = END_NONE; int winner = -1;                     // when phase is PH_OVER. winner: 0, 1, or -1 for a draw
  int points[2] = {0, 0};                                        // rounds won so far
  float heat[2] = {0, 0};                                        // how close each man is to his signature move: 1 is ready
  int downs[2] = {0, 0}, count = 0; float up = 0;                // how often each has been knocked down; the count, 1 to 10, while somebody lies there; how far he has got himself up, 0 to 1
  Prompt prompt[2] = {PR_NONE, PR_NONE}; int promptDir[2] = {0, 0}, promptAge[2] = {0, 0};      // what each player ought to do right now, if it isn't plain. PR_LEAN: which way, -1 his own left
  int combo[2] = {-1, -1}, comboAt[2] = {0, 0};                  // the combination each man is in the middle of, and how many of its blows have landed

  void begin(const Card& c);
  void step(const Keys& one, const Keys& two);
  void nextRound();                                              // from PH_BREAK

  // ---- private to the rules (versus*.cpp)
#include "fight/versus_private.inl"
};

// ---------------------------------------------------------------- the computer
struct Brain {                                                   // plays one side the way a person would: it sees things late, gets tired of losing, and has favourite moves
  void begin(int side, float skill, u32 seed);                   // skill: 0 somebody's little brother, 0.5 a decent player, 1 hard to beat
  Keys think(const Versus& v);
  // ---- private
#include "fight/versus_brain.inl"
};

const char* endingName(Ending e);
}  // namespace fight
