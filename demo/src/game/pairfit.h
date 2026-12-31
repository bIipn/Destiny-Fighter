// Two bodies holding on to each other, whatever their sizes. The paired clips were made for Boone's part on Boone's body and Truck's part on Truck's.
// This works out what two other bodies have to do so that a hand that lay on Truck's back lies on theirs, the man on top sits on the belly that is there, and all feet reach the ground.
#pragma once
#include "asset/formats.h"

namespace game {
class Actor;

// A body in numbers: where its bones sit, and how thick it is around them.
struct Build {
  enum { PARTS = 14, ALONG = 6, AROUND = 16 };                 // pelvis, three pieces of back, neck, head, upper arm and forearm (left, right), thigh and calf (left, right)
  vec3 at[NUM_BODY_BONES];                                     // each bone in the frame of the one it hangs on, in metres
  float from[PARTS] = {}, to[PARTS] = {};                      // the stretch of its bone that each part covers
  float girth[PARTS][ALONG][AROUND] = {};                      // from the bone to the skin, that far along it and in that direction around it
  vec3 sole[2][3];                                             // heel, ball and tip of each boot, in the frame of the foot
  float palm = 0.02f;                                          // how far the palm is from the bones of the hand
  void measure(const Mesh& m, float scale = 1);
  float radius(int part, float share, float y, float z) const;
};

class PairFit {
 public:
  void create(const Actor& top, const Actor& other);           // top: whoever plays the _b clips. Some milliseconds; nothing after this allocates
  void create(const Mesh& top, float topScale, const Mesh& other, float otherScale);
  bool ready() const { return ready_; }
  // Both clips at the same moment. The poses have their hips in metres from the anchor, in its frame: what Actor::fitted wants. With the two original bodies they are the clips themselves.
  void pose(const Clip& top, const Clip& other, float t, Pose& outTop, Pose& outOther);

 private:
  struct Spot { int n = 0, bone[3] = {0, 0, 0}; vec3 at[3]; float w[3] = {0, 0, 0}, gap = 9; };       // a place on or near a body, told from the nearest of its bones
  struct Hand { Spot palm, along, across, elbow; float palmK = 0, elbowK = 0; };
  struct Leg { Spot knee, foot; float kneeK = 0, footK = 0; };
  struct Man { const Build* ref; Build real; Pose in; xform R[NUM_BODY_BONES], X[NUM_BODY_BONES]; quat q[NUM_BODY_BONES]; float legs = 1, height = 0, lying = 0; Hand hand[2]; Leg leg[2]; } man_[2];
  bool ready_ = false, same_ = true;
  void look(Man& m, const Man& o); void trunk(); void legs(Man& m, const Man& o); void arms(Man& m, const Man& o); void clasp(Man& m);
  void stand(Man& m);
};
}
