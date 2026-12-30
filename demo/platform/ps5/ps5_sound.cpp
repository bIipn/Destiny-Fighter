// SPDX-License-Identifier: GPL-3.0-or-later
#include "ps5_sound.h"
#include <atomic>
#include <cstdio>
#include <immintrin.h>
#include <pthread.h>
#include "platform/platform.h"
#include "ps5_console.h"
#include "ps5_log.h"

namespace ps5 {
namespace {
constexpr int FRAMES = 256, RATE = 48000, BUFFERS = 4;                     // 5.3 ms a block: the smallest the console takes
alignas(256) i16 gOut[BUFFERS][FRAMES * 2]; alignas(64) float gMix[FRAMES * 2];
std::atomic<Mixer> gMixer{nullptr}; std::atomic<void*> gUser{nullptr}; std::atomic<bool> gMixing{false};
std::atomic<int> gState{0};                                                // 0 opening, 1 playing, -1 no sound
std::atomic<u64> gBlocks{0}; std::atomic<u32> gLate{0}; std::atomic<float> gWorst{0}; std::atomic<int> gHandle{-1}, gError{0};

int openPort() {
  int rc = sceAudioOutInit(); if (rc != 0) logf("sound: starting the service answered 0x%08x", unsigned(rc));       // "already started" is fine, so go on
  int h = sceAudioOutOpen(USER_SYSTEM, 0, 0, FRAMES, RATE, AUDIO_S16_STEREO); if (h > 0) return h;
  logf("sound: opening the output for the system user failed (0x%08x)", unsigned(h)); gError = h;
  int user = -1; if (sceUserServiceGetForegroundUser(&user) != 0) return -1;
  h = sceAudioOutOpen(user, 0, 0, FRAMES, RATE, AUDIO_S16_STEREO); if (h > 0) return h;
  logf("sound: opening it for the player failed too (0x%08x)", unsigned(h)); gError = h; return -1;
}

void* run(void*) {
  int h = openPort(); gHandle = h; if (h <= 0) { gState = -1; return nullptr; }
  gState = 1; _mm_setcsr(_mm_getcsr() | 0x8040);                           // treat vanishingly quiet numbers as zero: they are slow and inaudible
  u32 noise = 0x12345678; int which = 0, bad = 0;
  for (;;) {
    double t0 = seconds(); gMixing = true; Mixer mix = gMixer; bool have = mix != nullptr;
    if (have) mix(gMix, FRAMES, gUser);
    gMixing = false; float ms = float((seconds() - t0) * 1000); if (ms > gWorst) gWorst = ms; if (ms > 5.3f) gLate++;
    i16* out = gOut[which]; which = (which + 1) % BUFFERS;
    for (int i = 0; i < FRAMES * 2; i++) {
      float v = have ? gMix[i] * 32766.0f : 0; if (v != v) v = 0;           // never send a broken number to the speakers
      noise = noise * 1664525 + 1013904223; float n1 = float(noise >> 16) / 65536; noise = noise * 1664525 + 1013904223; float n2 = float(noise >> 16) / 65536;
      if (have) v += n1 - n2;                                              // a breath of noise hides the steps of 16-bit sound in quiet scenes
      v = clampf(v, -32768, 32767); out[i] = i16(_mm_cvtss_si32(_mm_set_ss(v)));
    }
    int rc = sceAudioOutOutput(h, out); gBlocks++;                         // waits here until there is room
    if (rc < 0 && ++bad <= 3) logf("sound: the console refused a block (0x%08x)", unsigned(rc));
    if (rc < 0) sceKernelUsleep(5000);
  }
}
}

bool soundStart(char* note, size_t room) {
  pthread_attr_t a; pthread_attr_init(&a); pthread_attr_setstacksize(&a, 1024 * 1024); pthread_attr_setdetachstate(&a, PTHREAD_CREATE_DETACHED);
  pthread_t t; int rc = pthread_create(&t, &a, run, nullptr); pthread_attr_destroy(&a);
  if (rc != 0) { snprintf(note, room, "no thread for sound (error %d)", rc); return false; }
  for (int i = 0; i < 100 && gState == 0; i++) sceKernelUsleep(5000);
  if (gState == 1) { snprintf(note, room, "48 kHz stereo, blocks of %d", FRAMES); return true; }
  if (gState == 0) snprintf(note, room, "the console is slow to answer; going on without waiting");
  else snprintf(note, room, "no output (0x%08x): the game will be silent", unsigned(gError.load()));
  return false;
}

void soundMixer(Mixer mix, void* user) {
  gMixer = nullptr; for (int i = 0; i < 200 && gMixing; i++) sceKernelUsleep(500);      // let a block that is being made finish
  gUser = user; gMixer = mix;
}
SoundStats soundStats(bool reset) { SoundStats s; s.blocks = gBlocks; s.worstMs = gWorst; s.late = gLate; s.open = gState == 1; if (reset) { gWorst = 0; gLate = 0; } return s; }
}
