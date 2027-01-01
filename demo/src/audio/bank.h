// The sound bank: everything sounds.txt and voice.txt describe, decoded into memory and ready to play.
#pragma once
#include <memory>
#include <string>
#include <vector>
#include "audio/audio.h"

namespace aud {
constexpr int RATE = 48000;

enum Bus : u8 { BUS_FIGHT, BUS_BODY, BUS_CROWD, BUS_VOICE, BUS_WORLD, BUS_MUSIC, BUS_UI, BUS_COUNT };

// One decoded recording; pcm is null while its file is not there. pcm[-1] and the two frames past the end can be read safely, so the mixer never has to check.
struct Clip {
  i16* memory = nullptr; const i16* pcm = nullptr;
  u32 frames = 0; int channels = 1; float rate = RATE;
  float seconds() const { return float(frames) / rate; }
};

struct Sound {
  const char* name = ""; int first = 0, count = 0;             // clips [first, first + count)
  float gain = 1, nearD = 3, farD = 50, vary = 0, wet = 1;     // full volume inside nearD metres, silent past farD; wet is how much of it the lot echoes
  float late = 0;                                              // seconds it takes people to see what happened and open their mouths
  bool focus = false, loop = false, ring = false;              // ring: comes from several places around the circle at once
  Bus bus = BUS_WORLD; int last = -1;                          // last is the variation played most recently
};

struct MouthKey { float t; u8 shape; float weight; };          // from t until the next key, the mouth makes this shape
struct Spoken { Line line; int clip = -1; int firstKey = 0, keys = 0; bool loud = false; };

struct Decoder;
struct Bank {
  std::vector<Clip> clips; std::vector<Sound> sounds; std::vector<Spoken> lines; std::vector<MouthKey> mouth;
  Bank(); ~Bank(); Bank(Bank&&); Bank& operator=(Bank&&);
  bool load(const char* assetRoot, bool later = false);        // later: only the tables and how long everything is, so a phone has its menu sooner. fill() then takes in one recording after the other
  void clear();
  void look() { next = 0; }                                    // files have come in since: look for the missing ones again
  bool fill(u32 frames);                                       // takes in so much of one of them; false when there is nothing to do. The clips never move, so whatever plays plays on
  bool fetch(int clip, int line = -1);                         // somebody wants this one, or this line, now: if it is still only a file, its first half second comes in at once, and fill() stays ahead of whoever listens. True if it can be played
  bool waiting() const { return !gaps.empty() || !open.empty(); }
  int findSound(const char* name) const;                       // -1 if there is no such sound
  int findLine(const char* id) const;

 private:
  struct Gap { int clip, line; bool loop; std::string path; };   // a recording that is not in yet; line: whose it is, or -1
  struct Open { Gap g; std::unique_ptr<Decoder> d; };
  std::vector<Gap> gaps; size_t next = 0, turn = 0; std::vector<Open> open; std::unique_ptr<Decoder> spare;      // open: the ones being taken in; they have left the list, so look() may start over at any moment
  std::vector<i32> soundHash, lineHash; std::vector<char> soundText, voiceText;
  bool readSounds(const char* folder, Decoder& d, bool later); bool readLines(const char* folder, Decoder& d, bool later); void missed(size_t from, const char* what); bool begin(size_t gap); void take(const Gap& g, const Clip& c); void step(size_t i, u32 frames);
};

void note(const char* format, ...) __attribute__((format(printf, 1, 2)));   // to the game's log if there is one, else stderr
void mouthAt(const MouthKey* keys, int count, float t, float* weights15);  // mouth.cpp
bool readMouth(const char* path, std::vector<MouthKey>& out);              // mouth.cpp
bool readFile(const char* path, std::vector<char>& out);
}
