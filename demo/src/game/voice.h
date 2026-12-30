// Who is talking. One important voice at a time, subtitles for all of them, and mouths that move.
#pragma once
#include <string>
#include <vector>
#include "audio/audio.h"
#include "game/actor.h"
#include "game/crowd.h"

namespace game {
class Voice {
 public:
  void attach(const char* speaker, Actor* a) { people_.push_back({speaker, a}); }
  void bind(Crowd* c) { crowd_ = c; }
  void reset();
  bool say(const char* id, int rank = 5, bool close = false);    // a higher rank cuts off a lower one. close: right in your ear, not across the lot
  bool group(const char* group, float rest, int rank = 3);       // any line from a group, but not again for `rest` seconds
  float left(const char* id) const;                              // seconds until this line ends
  bool talking(const char* speaker) const; bool quiet() const { return now_.empty(); }
  void hush();
  void update(float dt);
  struct Said { const aud::Line* line; int handle, rank; float t, gap; bool close; Actor* actor; vec3 at; float mouth[15]; };
  const std::vector<Said>& current() const { return now_; }
 private:
  void lips();                                                   // the list moves in memory as lines come and go, so hand the mouths out again after every change
  struct Person { std::string name; Actor* a; }; struct Rest { std::string g; float t; };
  std::vector<Person> people_; std::vector<Rest> rest_; std::vector<Said> now_; Crowd* crowd_ = nullptr;
};
}
