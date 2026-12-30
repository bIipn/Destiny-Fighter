// Where a sound sits: how loud and how dull it is from here, and how it reaches each ear.
#pragma once
#include "core/math.h"

namespace aud {
struct Ears { vec3 pos, fwd{0, 0, 1}, right{-1, 0, 0}; };

struct Heard { float left = 0, right = 0, echo = 0;     // loudness in each ear, and how much goes to the lot's echo
               float dullL = 1, dullR = 1;              // one-pole low-pass strength for each ear (1 = open)
               float lateL = 0, lateR = 0; };           // extra delay for each ear, in samples

inline float onePole(float hz, float rate = 48000) { return hz >= 17000 ? 1.0f : 1.0f - expf(-TAU * hz / rate); }
inline float decibels(float db) { return powf(10.0f, db * 0.05f); }

// Full volume inside nearD, then falling with distance, fading to nothing at farD.
inline float distanceGain(float d, float nearD, float farD) {
  if (d <= nearD) return 1;
  if (d >= farD) return 0;
  return nearD / d * smooth01((farD - d) / (0.35f * farD));
}

// close: 0 = a sound out in the lot, 1 = inside your own head (the Read).
inline Heard hear(const Ears& e, vec3 p, float nearD, float farD, float wet, float close) {
  Heard h; vec3 to = p - e.pos; float d = length(to); vec3 dir = d > 0.05f ? to * (1.0f / d) : e.fwd;
  float beside = clampf(dot(dir, e.right), -1, 1) * sat(d / 0.7f) * (1 - 0.6f * close), ahead = dot(dir, e.fwd);
  float g = lerpf(distanceGain(d, nearD, farD), 1, 0.85f * close * (d < farD ? 1.0f : 0.0f));
  float a = (beside * 0.86f + 1) * (PI * 0.25f);                                            // equal power, never fully in one ear
  h.left = g * cosf(a); h.right = g * sinf(a);
  h.echo = wet * (1 - close) * sqrtf(g) * lerpf(0.35f, 1.0f, sat(d / 14));                  // far things are mostly echo
  float arrival = 0.0875f / 343.0f * 48000.0f * (asinf(fabsf(beside)) + fabsf(beside));     // about 31 samples from ear to ear
  (beside > 0 ? h.lateL : h.lateR) = arrival;
  float air = 1.0f / (24000.0f / (1 + d / 35)), back = ahead < 0 ? -ahead * (1 - close) / 9000.0f : 0;
  float shade = powf(fabsf(beside), 1.4f) / 2600.0f;                                        // the head shades the far ear
  float nearEar = sqrtf(air * air + back * back), farEar = sqrtf(air * air + back * back + shade * shade);
  h.dullL = onePole(1.0f / (beside > 0 ? farEar : nearEar)); h.dullR = onePole(1.0f / (beside > 0 ? nearEar : farEar));
  return h;
}
}
