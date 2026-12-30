// The sound of the lot: a few quick slaps off truck doors, one off the cinderblock wall, and a thin tail. Outdoors, so it is short and never lush.
#pragma once
#include "audio/space.h"

namespace aud {
class LotEcho {
  static constexpr int LINE = 16384, TAIL = 4096, TAPS = 11;
  struct Tap { float ms, gain, side, hz; };
  static constexpr Tap kTaps[TAPS] = {
    {13.1f, 0.30f, -0.6f, 5200}, {19.7f, 0.26f, 0.7f, 4800}, {26.3f, 0.24f, 0.1f, 4600}, {33.9f, 0.22f, -0.8f, 4200}, {41.3f, 0.20f, 0.5f, 4000}, {52.7f, 0.16f, -0.2f, 3600},     // trucks
    {81.0f, 0.34f, -0.45f, 3000}, {88.4f, 0.22f, -0.3f, 2600},                                                                                                                // the icehouse wall
    {124.0f, 0.12f, 0.6f, 2200}, {167.0f, 0.10f, -0.5f, 1800}, {231.0f, 0.06f, 0.2f, 1400}};                                                                                  // back again
  static constexpr u32 kTail[4] = {1259, 1613, 1987, 2411};
  float line[LINE] = {}, tapState[TAPS] = {}, tail[4][TAIL] = {}, damp[4] = {}, low = 0;
  float tapPole[TAPS] = {}, tapL[TAPS] = {}, tapR[TAPS] = {}, back[4] = {}; u32 tapAt[TAPS] = {}, w = 0; bool ready = false;

  void prepare() {
    for (int i = 0; i < TAPS; i++) {
      float a = (kTaps[i].side + 1) * PI * 0.25f; tapAt[i] = u32(kTaps[i].ms * 48); tapPole[i] = onePole(kTaps[i].hz);
      tapL[i] = kTaps[i].gain * cosf(a); tapR[i] = kTaps[i].gain * sinf(a);
    }
    for (int i = 0; i < 4; i++) back[i] = powf(10.0f, -3.0f * float(kTail[i]) / (0.75f * 48000));     // gone in three quarters of a second
    ready = true;
  }

 public:
  void clear() { memset(line, 0, sizeof line); memset(tapState, 0, sizeof tapState); memset(tail, 0, sizeof tail); memset(damp, 0, sizeof damp); low = 0; }
  void add(const float* in, float* outL, float* outR, int n) {
    if (!ready) prepare();
    const float hp = onePole(180), dampK = onePole(3200);
    for (int i = 0; i < n; i++, w++) {
      low += hp * (in[i] - low) + 1e-20f; line[w & (LINE - 1)] = in[i] - low;
      float l = 0, r = 0;
      for (int t = 0; t < TAPS; t++) { tapState[t] += tapPole[t] * (line[(w - tapAt[t]) & (LINE - 1)] - tapState[t]); l += tapState[t] * tapL[t]; r += tapState[t] * tapR[t]; }
      float d[4], sum = 0; for (int k = 0; k < 4; k++) { damp[k] += dampK * (tail[k][(w - kTail[k]) & (TAIL - 1)] - damp[k]); d[k] = damp[k] * back[k]; sum += d[k]; }
      float feed = (l + r) * 0.30f; for (int k = 0; k < 4; k++) tail[k][w & (TAIL - 1)] = feed * (k & 1 ? -1.0f : 1.0f) + d[k] - 0.5f * sum + 1e-20f;
      outL[i] += l + 0.42f * (d[0] + d[2]); outR[i] += r + 0.42f * (d[1] + d[3]);
    }
  }
};
}
