// The winner's own celebration. Once it is decided the ring is his for ten seconds: what he does is in his clip, and everything round it is here: what he holds, who joins him, light, fire, cameras, sound, his face.
// He has one if assets/anim/<id>/party.dfa is there. All of it runs on the marks in that clip; party_loop.dfa goes on behind the menu.
#pragma once
#include <string>
#include <vector>
#include "game/camera.h"
#include "game/crowd.h"
#include "game/fx.h"

namespace game {
class Party {
 public:
  struct Stage { Actor* who = nullptr; int key = 0; std::string id; CameraRig* rig = nullptr; Crowd* crowd = nullptr; Fx* fx = nullptr; int hour = 0; };
  void expect(const std::string& one, const std::string& two);  // call it every frame while these two are at it: what their celebrations need is fetched a little at a time, and given back once nobody here needs it
  bool begin(const Stage& s);                                   // false: he has none, or something for it is missing
  void end();                                                   // nothing of it is left
  bool on() const { return who_; }
  bool settled() const { return who_ && menu_; }                // he goes on in his loop, and the menu may come
  float since() const { return menuT_; }                        // for how long it has been like that
  bool skip();                                                  // true: it was still going on, and now he is in his loop
  bool sings() const { return who_ && own_; }                   // he has a tune of his own: the menu's stays silent
  float heat() const { return heat_; }                          // how loud the people are, 0 to 1

  void before(float dt);                                        // before everybody moves: the clip takes him along
  void update(float dt);                                        // after everybody has moved
  void submit(gfx::Frame& f) const;
  void light(gfx::Frame& f) const;                              // after the lamps of the place
  void look(gfx::Look& l) const;
 private:
  enum Kind { EVERETT, NATHAN, JONATHAN, BILLY, RAUL, KINDS };
  enum Piece { BOTTLE, CAP, HAT, SHAKER_L, SHAKER_R, FIRE, PIECES };
  struct Cut { float t; Shot shot; float hand; };
  struct Loose { bool on = false; vec3 p, v, axis{1, 0, 0}; quat q; float spin = 0; };      // something in the air by itself
  vec3 at(vec3 v) const;                                        // from his own ground to the world: +Z is where the camera is, +X the right of the picture
  vec3 inside(vec3 eye) const;                                  // no further out than the people stand
  bool got(const char* e) const { return who_->crossed(e); }
  float mark(const char* name, float otherwise) const { return party_->eventTime(name, otherwise); }
  void comeOn(int i, float dt);
  void carry(Actor& a, int i, const Clip* c, float t) const;    // he is where the clip has him
  void cut(float t, Shot s, float hand = 0.6f); Shot from(vec3 eye, vec3 at, float fov, vec3 eyeMove = {}, vec3 atMove = {}, float aperture = 0.003f) const; Shot rest(bool ease) const; void cuts();
  void settle(bool jump); bool have(int piece); vec3 under(const Actor& a) const;      // under: the ground below him, wherever the clip has taken him
  xform inFist(const Actor& a, int hand) const; xform hat() const; xform bottle() const; float beer(const xform& at) const; vec3 lips() const;
  void everett(float dt); void nathan(float dt); void jonathan(float dt); void billy(float dt); void raul(float dt); void heel(const char* sound, float gain);
  void flames(gfx::Frame& f) const; void music(int& h, const char* name, float gain); static void hush(int& h, float fade);

  Stage s_; Actor* who_ = nullptr; Kind kind_ = EVERETT; const Clip *party_ = nullptr, *loop_ = nullptr; vec3 origin_, base_[3]; float yaw_ = 0, t_ = 0, heat_ = 0.6f, menuT_ = 0; bool looping_ = false, menu_ = false, own_ = false; std::vector<Cut> cuts_; size_t next_ = 0;
  float back_ = 0; Actor with_[2]; const Clip *withParty_[2] = {nullptr, nullptr}, *withLoop_[2] = {nullptr, nullptr}; int piece_[PIECES] = {-1, -1, -1, -1, -1, -1}; bool tried_[PIECES] = {};
  float aura_ = 0;                                              // Everett's light
  enum { AWAY, COMING, HELD, THROWN }; int beer_ = AWAY, gulps_ = 1; float fill_ = 1, fillTo_ = 1, foam_ = 0, drip_ = 0, clap_ = 0, glass_ = -1, gone_ = 0; Loose cap_; xform from_; vec2 hit_{0.43f, 0.47f};      // Nathan's bottle. glass_: seconds since it hit the camera
  float dark_ = 0, burn_ = 0, flare_ = 0, spark_ = 0; vec3 hearth_;      // Billy: how far the place has gone dark, how high the fire burns
  int hTune_ = 0, hBed_ = 0; Rng r_{11};
};
}
