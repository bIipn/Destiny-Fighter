// The part that runs on the audio thread: voices, buses, the crowd bed, the Read and the master.
// The game thread only ever talks to it through send(), and only ever reads the atomics.
#pragma once
#include <atomic>
#include "audio/bank.h"
#include "audio/echo.h"
#include "audio/limiter.h"

namespace aud {
constexpr int SLOTS = 96, BLOCK = 256, BEDS = 3, SPOTS = 4;

struct Cmd {
  enum Op : u8 { START, STOP, GAIN, PITCH, MOVE, LISTENER, CROWD, FOCUS, MASTER } op = START;
  bool loop = false, world = true, focus = false; Bus bus = BUS_WORLD; int slot = 0; u32 id = 0;
  const Clip* clip = nullptr;                                   // START with no clip is a silence that lasts `time`
  vec3 pos, fwd, right; float gain = 1, pitch = 1, time = 0, nearD = 1, farD = 1, wet = 1;
  float from = 0, rise = 0, life = 0, fall = 0;                 // seconds: where in the recording to begin, how long to swell in, when to start leaving (0 = never), how long that takes
};

class Mixer {
 public:
  // ---- game thread
  bool send(const Cmd& c);                                      // false if the queue is full
  std::atomic<u32> finished[SLOTS] = {};                        // the id of the last sound that ended in this slot
  std::atomic<float> loudness[SLOTS] = {}, reached[SLOTS] = {}; // how loud it is right now; how many seconds into its recording it is
  void setBeds(const Clip* const* clips, const float* gains);   // before the first mix()
  void reset();                                                 // forget everything; only while nothing is mixing

  // ---- audio thread
  void mix(float* stereo, int frames);
  void pass(int frames);                                        // no sound device: time goes by and nothing is heard
  float limiterGain() const { return limiter.reduction; }

 private:
  struct Voice {
    bool on = false, loop = false, world = true, focus = false, fresh = true; Bus bus = BUS_WORLD; u32 id = 0; const Clip* clip = nullptr;
    double at = 0; int wait = 0; vec3 pos; float nearD = 1, farD = 1, wet = 1, pitch = 1;
    float gain = 1, gainTo = 1, gainStep = 0, fade = 1, fadeStep = 0, fall = 0; int life = 0;
    Heard ears; float dullL = 0, dullR = 0, lastL = 0, lastR = 0, peak = 0;
    float ring[64] = {}; u32 ringAt = 0;
  };
  static constexpr u32 QUEUE = 2048;
  Cmd queue[QUEUE]; std::atomic<u32> head{0}, tail{0};

  Voice voices[SLOTS], beds[BEDS * SPOTS]; float bedGain[BEDS] = {}; Ears ears;
  float bus[BUS_COUNT][2][BLOCK] = {}, close[2][BLOCK] = {}, echoIn[BLOCK] = {}, world[2][BLOCK] = {};
  float energy = 0, energyTo = 0, mood = 0, moodTo = 0, wander = 0;                      // the crowd
  float focus = 0, focusTo = 0, slam = 0, worldGain = 1, cutoff = 18000, ic[2][2] = {};  // the Read
  float volume = 1, volumeTo = 1, talk = 0, hit = 0, popL = 0, popR = 0;
  LotEcho echo; Limiter limiter;

  void take(); void apply(const Cmd& c); void block(float* stereo, int n);
  void crowdBed(int n); void render(Voice& v, int n); bool read(Voice& v, float* l, float* r, int n); float rateOf(const Voice& v) const;
  void sink(int n);
};
}
