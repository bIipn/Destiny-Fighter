// Keeps the final mix under the ceiling without crackle. It looks two milliseconds ahead, so even a punch is turned down smoothly rather than chopped.
#pragma once
#include "audio/space.h"

namespace aud {
class Limiter {
  static constexpr int AHEAD = 96, RING = 128;
  float wait[RING][2] = {}, want[RING] = {}, held[RING] = {}; long long queue[RING] = {}; long long head = 0, tail = 0, n = 0;
  float eased = 1; double sum = 0; bool ready = false;
  static float knee(float x) { float a = fabsf(x); if (a < 0.75f) return x; float o = a - 0.75f; return (x < 0 ? -1.0f : 1.0f) * (0.75f + o / (1 + o * 0.45f)); }   // big hits get thick before they get turned down

 public:
  void clear() { *this = Limiter(); }
  float reduction = 1;                                                      // how hard it is working right now (1 = not at all)
  void run(float* stereo, int frames, float ceiling = 0.89f) {
    if (!ready) { for (float& h : held) h = 1; sum = AHEAD; ready = true; }
    const float letGo = onePole(1.4f);
    for (int i = 0; i < frames; i++, n++) {
      long long k = n & (RING - 1); float l = knee(stereo[i * 2]), r = knee(stereo[i * 2 + 1]); wait[k][0] = l; wait[k][1] = r;
      float peak = maxf(fabsf(l), fabsf(r)); want[k] = peak > ceiling ? ceiling / peak : 1;
      while (tail > head && want[queue[(tail - 1) & (RING - 1)] & (RING - 1)] >= want[k]) tail--;       // smallest gain wanted in the window
      queue[tail++ & (RING - 1)] = n;
      if (queue[head & (RING - 1)] <= n - AHEAD) head++;
      float least = want[queue[head & (RING - 1)] & (RING - 1)];
      eased = least < eased ? least : eased + (least - eased) * letGo;
      sum += double(eased) - double(held[(n - AHEAD) & (RING - 1)]); held[k] = eased;
      float g = minf(float(sum / AHEAD), 1); long long o = (n - AHEAD + 1) & (RING - 1);
      stereo[i * 2] = clampf(wait[o][0] * g, -ceiling, ceiling); stereo[i * 2 + 1] = clampf(wait[o][1] * g, -ceiling, ceiling); reduction = g;
    }
  }
};
}
