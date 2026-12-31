// Two bodies holding on to each other, whatever their sizes. The paired clips were made for two particular men: Boone plays the _b clips, Truck the _t clips.
// This works out what two other bodies have to do so that a hand that lay on Truck's back lies on theirs, the man on top sits on the belly that is there, and all feet reach the ground.
// The work is done once for each clip and pair of bodies (learn); in the fight there is only a small turn to add to every bone.
#pragma once
#include <vector>
#include "asset/formats.h"

namespace game {
class Actor;

// A body in numbers: where its bones sit, and how thick it is around them.
struct Build {
  enum { PARTS = 14, ALONG = 6, AROUND = 16, CORNERS = 112, BOOT = 16, LIMBS = 8, EDGES = 14 };      // pelvis, three pieces of back, neck, head, upper arm and forearm (left, right), thigh and calf (left, right)
  vec3 at[NUM_BODY_BONES];                                     // each bone in the frame of the one it hangs on, in metres
  float from[PARTS] = {}, to[PARTS] = {};                      // the stretch of its bone that each part covers
  float girth[PARTS][ALONG][AROUND] = {};                      // from the bone to the skin, that far along it and in that direction around it
  struct Sole { vec3 foot, toes; float w = 1; } boot[2][BOOT]; // what sticks out of each foot, eight points of the foot and eight of the toes: seen from both, and how much of it goes with the foot
  struct Corner { int bone = 0; vec3 at; } corner[CORNERS];    // the same for pelvis, back, neck, head and collar bones, humps and horns too: what touches the ground first
  vec3 edge[LIMBS][EDGES];                                     // and for upper arm, forearm, thigh and calf: knees, elbows, and the plates and bracers on them
  vec3 tip[2][5];                                              // the end of each finger, claws included, seen from its last bone
  float palm = 0.02f;                                          // how far the palm is from the bones of the hand
  void measure(const Mesh& m, float scale = 1);
  float radius(int part, float share, float y, float z) const;
};

class PairFit {
 public:
  void create(const Actor& top, const Actor& other);           // top: whoever plays the _b clips
  void create(const Mesh& top, float topScale, const Mesh& other, float otherScale);
  bool ready() const { return ready_; }
  // About 30 milliseconds for each clip, once: call it for every paired clip while the fight loads. (pose does it by itself for a clip it does not know yet.) It knows a clip by where it is in memory: clips have to stay where they are.
  void learn(const Clip& top, const Clip& other);
  // Both clips at the same moment, in seconds. The poses have their hips in metres from the anchor, in its frame: what Actor::fitted wants. With the two original bodies they are the clips themselves.
  void pose(const Clip& top, const Clip& other, float t, Pose& outTop, Pose& outOther);

  enum { SITES = 34, RESTS = SITES + 4, JOINTS = 5, BONES = B_L_FINGER0 };
  struct Man;
 private:
  struct Trail;                                                // what a clip is about: who touches what, and when
  static const Trail& trail(const Clip& top, const Clip& other);
  struct Change { vec3 hip; quat turn[BONES]; };               // what one of the two does differently from the clip, at one moment
  struct Learnt { const Clip* clip; int n; std::vector<Change> at[2]; float swing[2][2][4]; };       // swing: to which side elbows and knees went out of the way at the beginning and at the end, for both men
  static void raise(Man* m, std::vector<Change>& at, bool loop);
  const Learnt& known(const Clip& top, const Clip& other);
  Build build_[2]; float legs_[2] = {1, 1}; bool same_ = true, ready_ = false; std::vector<Learnt> learnt_;
};
}
