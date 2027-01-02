// Blood and sweat: what flies when a face is hit, where it lands and stays, how a cut runs and dries, and how a man gets wet over the rounds.
// It is only there to be looked at: the rules of the fight never ask it anything. The same blow makes the same splash on every machine, because its random numbers start from the moment of the blow.
#pragma once
#include "fight/bout.h"
#include "game/actor.h"
#include "game/surface.h"

namespace game {
enum BloodLevel { BLOOD_ON, BLOOD_OFF };

class Blood {
 public:
  int level = BLOOD_ON;                                       // the player's choice. Off: sweat and bruises stay
  void choose(int l);
  float wet = 1;                                               // how much water stands on the lot
  void begin(Actor* two, bool first, bool second, u32 seed);   // a new fight: clean and dry. first, second: is there blood in him? Creatures have something else
  void clean();                                                // nobody has fought yet
  void start(float k);                                         // tools: as if the fight had gone on for a while already, 0 to 1
  void corner();                                               // between two rounds: somebody goes over their faces with a towel
  void event(const fight::Event& e, const fight::Bout& f);
  void update(float dt, const fight::Bout* f);                 // dt: how much of the fight went by. f: nothing when nobody fights
  void submit(gfx::Frame& f) const;

 private:
  enum Place { BROW_L, BROW_R, CHEEK_L, CHEEK_R, NOSE, LIP, PLACES };                          // where faces open: his own left and right
  struct Cut { Surface::Spot on; bool there = false; float open = 0, flow = 0, next = 0; };    // open: how bad it is; flow: how much comes out of it now; next: seconds until something runs down again
  struct Run { Surface::Spot on; vec3 from; float left = 0, gone = 0, wide = 0, seed = 0, wait = 0; int drips = 0; };      // a trickle on its way down. left: how far it still gets; drips: it hangs on his chin and lets go of this many drops
  struct Man { Actor* a = nullptr; Surface skin; Cut cut[PLACES]; Surface::Spot lip; Run run[12]; bool bleeds = true; float glove[2] = {0, 0}, wet = 0, out[PLACES] = {}; vec3 hand[2], handV[2], foot[2], lay, head, headV; float lies = 0, taken = 0, rest = 0; bool seen = false; } man_[2];      // out: how much of what flies off him now comes from each of his cuts; taken: what his face has taken since blood last flew; rest: seconds until it can fly again
  struct Blow { int to; fight::Move move; int dir; float power, hurt; vec3 way; bool lying; u32 seed; bool down = false; };      // way: where the man who throws it is heading
  struct Jet { int who; vec3 way, turn; float speed, spread, rate, age, life, blood, k; };      // a cut that is being hit: it goes on for a moment while the head is already moving. turn: the axis the head turns around
  struct Bead { vec3 p, v; float r, age, blood; int from; };                                    // from: whose it is
  struct Cloud { vec3 a, b, va, vb; float wide, grow, age, life, blood, seed; int rows, from; };
  struct Mark { vec3 p; float age = 99; };                                                     // a fresh spot on the ground that a shoe can still smear
  struct String { vec3 p[9], v[9]; float much, age, snap, blood; int n, from, place; u32 cut; bool hangs;      // much: how much blood there is between two knots. snap: when it is only beads
    bool waist(int k) const { static const u32 at[4] = {1u << 3 | 1u << 6, 1u << 2 | 1u << 5 | 1u << 7, 1u << 3 | 1u << 5 | 1u << 7, 1u << 2 | 1u << 4 | 1u << 6}; return at[cut & 3] >> k & 1; } float share(int k) const { const float u = float(k) / float(n - 1); return hangs ? lerpf(1.5f, 0.45f, u) : lerpf(0.35f, 1.5f, u); } void radii(float* r) const; };      // waist: the knots where it breaks

  void blow(const Blow& b); void splash(int who, vec3 way, vec3 turn, float k, float blood); void touch(const Blow& b, float flow); void specks(int who, const Cut& c, int n); int pick(const Blow& b, float side);
  void bead(vec3 p, vec3 v, float r, float blood, int from, float ahead); void string(int who, int place, vec3 way, vec3 turn, float speed, float thick, float snap, float blood, bool hangs); void cloud(int who, vec3 at, vec3 way, float speed, float spread, float blood, float life);
  vec3 source(int who, int place) const; int opening(int who); vec3 leaves(int who, int place, vec3 way, float spread); vec3 cone(vec3 way, float spread); bool lands(Bead& b); void ground(const Bead& b); void bleed(Man& m, int who, float dt); void tread(Man& m, float dt); void drop(int who, const Surface::Spot& on, vec3 dir, float r, float speed, float much);
  Bead bead_[380]; Cloud cloud_[24]; String string_[10]; Jet jet_[6]; Blow blow_[4]; Mark mark_[24]; int marks_ = 0, beads_ = 0, clouds_ = 0, strings_ = 0, jets_ = 0, blows_ = 0; float shutter_ = 0.008f, worn_ = 0; u32 seed_ = 1, count_ = 0; Rng r_{11};
};
}
