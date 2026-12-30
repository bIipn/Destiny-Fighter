// Plays a scripted 40-second night at the Flare through the mixer without a sound device, writes it to a .wav and checks it.
//   audio_test [out.wav]          needs DF_ASSETS, or run it from the demo folder
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <ctime>
#include <vector>
#include "audio/audio.h"

static int gFailed = 0;
static void check(bool ok, const char* what, double value = 0) { printf("%s  %s (%.4g)\n", ok ? "ok  " : "FAIL", what, value); if (!ok) gFailed++; }

// Milliseconds of work this thread has really done, so a busy machine does not spoil the timing.
static double worked() { timespec t; clock_gettime(CLOCK_THREAD_CPUTIME_ID, &t); return double(t.tv_sec) * 1e3 + double(t.tv_nsec) * 1e-6; }

static void writeWav(const char* path, const std::vector<float>& s) {
  FILE* f = fopen(path, "wb"); if (!f) { printf("cannot write %s\n", path); return; }
  u32 bytes = u32(s.size() * 2), rate = 48000, byteRate = rate * 4, sixteen = 16, riff = 36 + bytes; u16 pcm = 1, ch = 2, align = 4, bits = 16;
  fwrite("RIFF", 1, 4, f); fwrite(&riff, 4, 1, f); fwrite("WAVEfmt ", 1, 8, f); fwrite(&sixteen, 4, 1, f); fwrite(&pcm, 2, 1, f); fwrite(&ch, 2, 1, f);
  fwrite(&rate, 4, 1, f); fwrite(&byteRate, 4, 1, f); fwrite(&align, 2, 1, f); fwrite(&bits, 2, 1, f); fwrite("data", 1, 4, f); fwrite(&bytes, 4, 1, f);
  std::vector<i16> out(s.size()); for (size_t i = 0; i < s.size(); i++) out[i] = i16(lrintf(clampf(s[i], -1, 1) * 32767));
  fwrite(out.data(), 2, out.size(), f); fclose(f);
}

// The night, as a list of moments. Each runs once, at its time.
struct Moment { float t; void (*go)(); };
static const vec3 kBoone{0, 1.5f, -0.7f}, kTruck{0, 1.6f, 0.7f}, kLonnie{-3.2f, 1.6f, -4.4f}, kPhone{4.8f, 1.0f, -5.2f};
static int gNight, gPhone, gBreathT, gBreathB, gHeart, gLine;
static float gCrowd = 0, gMoodNow = 0;
static const Moment kScript[] = {
  {0.0f, [] { gNight = aud::loop("night", {}, 1, false); aud::loop("flare", {60, 8, 90}); aud::loop("neon", {9, 3, -9}); gPhone = aud::loop("conjunto_phone", kPhone); }},
  {2.0f, [] { gCrowd = 0.15f; }}, {4.0f, [] { gCrowd = 0.35f; gLine = aud::say("in_13", kLonnie); }},
  {6.0f, [] { gMoodNow = 0.5f; }}, {9.0f, [] { aud::play("step", kBoone); }}, {9.5f, [] { aud::play("step_heavy", kTruck); }}, {10.0f, [] { aud::play("step", kBoone); }}, {10.6f, [] { aud::play("scuff", kBoone); }},
  {11.2f, [] { aud::play("swing_light", kBoone); aud::play("effort_boone", kBoone); }}, {11.3f, [] { aud::play("punch_light", kTruck); }}, {12.0f, [] { aud::play("punch_light", kTruck); aud::play("cloth", kBoone); gCrowd = 0.5f; }},
  {12.8f, [] { aud::say("tr_laugh_1", kTruck); }}, {13.6f, [] { aud::play("step_heavy", kTruck); }}, {14.2f, [] { aud::play("punch_body", kTruck); aud::play("grunt_truck", kTruck); }},
  {15.0f, [] { aud::play("swing_heavy", kTruck); aud::play("effort_truck", kTruck); }}, {15.25f, [] { aud::play("punch_heavy", kBoone); aud::play("hurt_boone", kBoone); aud::play("ring", {}); aud::play("crowd_ooh", {}); gCrowd = 0.8f; gMoodNow = -0.7f; }},
  {17.0f, [] { aud::say("cr_06", {2, 1.6f, 6}); }}, {18.3f, [] { aud::play("spit", kBoone); }},
  {19.0f, [] { aud::play2d("read_in"); aud::focus(1); gBreathT = aud::loop("breath_truck", kTruck); gBreathB = aud::loop("breath_hard", kBoone, 0.6f); gHeart = aud::loop("heart", {}, 1, false); }},
  {21.6f, [] { aud::play("crunch", {0.2f, 0, 1.1f}); }}, {22.5f, [] { aud::play("swing_heavy", kTruck); }}, {22.7f, [] { aud::focus(0); aud::play2d("read_out"); aud::stop(gHeart, 0.3f); gCrowd = 0.9f; gMoodNow = 0.8f; }},
  {23.0f, [] { aud::play("grab", kTruck); aud::say("co_shoot_1", kLonnie); }}, {23.6f, [] { aud::play("bodyfall_heavy", {0, 0, 1.4f}); aud::play("hurt_truck", kTruck); aud::play("crowd_cheer", {}); gCrowd = 1; }},
  {24.4f, [] { aud::say("co_takedown_1", kLonnie); }}, {27.0f, [] { aud::play("elbow", kTruck); }}, {27.7f, [] { aud::play("elbow", kTruck); aud::play("whistle", {5, 1.6f, 4}); }}, {28.4f, [] { aud::play("elbow", kTruck); }},
  {29.2f, [] { aud::play("slap_gravel", {0, 0, 1}); }}, {29.6f, [] { aud::play("slap_gravel", {0, 0, 1}); aud::say("tr_tap_1", kTruck); }}, {30.6f, [] { aud::play("crowd_cheer", {}); aud::play("truck_horn", {-7, 1, 3}); }},
  {33.0f, [] { gCrowd = 0.5f; aud::play("bell", kLonnie); }}, {35.0f, [] { gCrowd = 0.2f; aud::say("ou_07", {-1, 1.5f, -1}, 1, false); }}, {37.5f, [] { gCrowd = 0; aud::stop(gPhone, 1); }}, {38.5f, [] { aud::master(0); }},
};

// A click is a corner in the wave far sharper than everything around it.
static int countClicks(const std::vector<float>& s, std::vector<float>& where) {
  int found = 0; const size_t n = s.size() / 2;
  for (int c = 0; c < 2; c++) for (size_t i = 64; i + 64 < n; i++) {
    auto bend = [&](size_t k) { return fabsf(s[(k + 1) * 2 + c] - 2 * s[k * 2 + c] + s[(k - 1) * 2 + c]); };
    float here = bend(i); if (here < 0.05f) continue;
    float around = 0; for (size_t k = i - 40; k <= i + 40; k++) if (k + 2 < i || k > i + 2) around = std::max(around, bend(k));
    if (here > around * 6) { found++; where.push_back(float(i) / 48000); i += 64; }
  }
  return found;
}

int main(int argc, char** argv) {
  const char* env = getenv("DF_ASSETS");
  double t0 = worked(); bool ok = aud::init(env ? env : "assets/"); check(ok, "tables found, loaded in this many ms", worked() - t0); if (!ok) return 1;

  constexpr int CHUNK = 512; const int chunks = 40 * 48000 / CHUNK; std::vector<float> all; float buffer[CHUNK * 2]; std::vector<double> cost; size_t next = 0; const size_t moments = sizeof kScript / sizeof *kScript;
  float mouthMost = 0;
  for (int i = 0; i < chunks; i++) {
    float t = float(i) * CHUNK / 48000, turn = 0.35f * sinf(t * 0.3f);
    for (; next < moments && kScript[next].t <= t; next++) kScript[next].go();
    aud::listener({3.6f * cosf(turn), 1.7f, 3.6f * sinf(turn)}, {-cosf(turn), 0, -sinf(turn)}, {0, 1, 0}); aud::crowd(gCrowd, gMoodNow); aud::update(float(CHUNK) / 48000);
    float w[15]; aud::mouth(gLine, w); for (int k = 1; k < 15; k++) mouthMost = maxf(mouthMost, w[k]);
    double a = worked(); aud::mix(buffer, CHUNK, nullptr); cost.push_back(worked() - a); all.insert(all.end(), buffer, buffer + CHUNK * 2);
  }
  writeWav(argc > 1 ? argv[1] : "audio_test.wav", all);

  float peak = 0; bool sane = true; double power = 0; for (float x : all) { if (!std::isfinite(x)) sane = false; peak = maxf(peak, fabsf(x)); power += double(x) * x; }
  std::sort(cost.begin(), cost.end()); std::vector<float> where; int clicks = countClicks(all, where);
  check(sane, "every sample is a real number"); check(peak <= 0.9f, "never above the ceiling", peak); check(peak > 0.1f, "and not silent", peak); check(power / double(all.size()) > 1e-5, "loud enough to hear (average power)", power / double(all.size()));
  check(cost[cost.size() / 2] < 1.0, "a 512-frame mix usually takes this many ms", cost[cost.size() / 2]); check(cost[cost.size() * 99 / 100] < 2.0, "and rarely more than", cost[cost.size() * 99 / 100]);
  check(clicks == 0, "clicks", clicks); for (float t : where) printf("      click near %.3f s\n", t);
  float tail = 0; for (size_t i = all.size() - 9600; i < all.size(); i++) tail = maxf(tail, fabsf(all[i])); check(tail < 0.001f, "master(0) really is silence", tail);
  check(mouthMost > 0.3f, "Lonnie's mouth moves", mouthMost); check(!aud::playing(gLine), "his line ended"); check(!aud::playing(0) && !aud::playing(-5) && !aud::playing(123456), "nonsense handles are harmless");
  const aud::Line* a = aud::pick("coach_circle"); const aud::Line* b = aud::pick("coach_circle"); check(a && b && a != b, "pick() never repeats itself"); check(aud::play("no_such_sound", {}) == 0, "an unknown name returns 0");

  // The game starts its loops silent and turns them up when it needs them.
  auto heard = [&](float seconds) { double sum = 0; int n = int(seconds * 48000 / CHUNK); for (int i = 0; i < n; i++) { aud::mix(buffer, CHUNK, nullptr); for (float x : buffer) sum += double(x) * x; } return sum / (double(n) * CHUNK * 2); };
  aud::shutdown(); aud::init(env ? env : "assets/"); int hum = aud::loop("neon", {}, 0, false); double silent = heard(0.5f); aud::gain(hum, 0.5f, 0.1f); heard(0.5f); double up = heard(1); check(silent < 1e-9 && up > 1e-8, "a loop that starts silent can be turned up", up);
  aud::stop(hum, 0); heard(0.2f); hum = aud::loop("neon", {}, 0.5f, false); heard(0.5f); double begun = heard(1); aud::gain(hum, 0.5f); heard(0.5f); double same = heard(1); check(fabs(same / begun - 1) < 0.2 && fabs(up / begun - 1) < 0.2, "and gain() means the same however the loop began", same / begun);

  // Flood it: far more sounds than there are voices, with nobody listening to the result.
  for (int i = 0; i < 400; i++) aud::play("punch_light", {float(i % 7) - 3, 1, float(i % 5) - 2});
  double worst = 0; for (int i = 0; i < 20; i++) { double t = worked(); aud::mix(buffer, CHUNK, nullptr); worst = std::max(worst, worked() - t); } check(worst < 4, "worst mix with every voice busy, ms", worst);
  // No sound device: time still passes.
  int h = aud::say("in_03", {}, 1, false); check(aud::playing(h), "a line plays"); for (int i = 0; i < 60 * 8; i++) aud::update(1.0f / 60); check(!aud::playing(h), "and ends even if nobody ever calls mix()");
  aud::shutdown(); check(!aud::playing(h) && aud::play("step", {}) == 0, "after shutdown everything is quiet"); aud::mix(buffer, CHUNK, nullptr); check(buffer[0] == 0 && buffer[1023] == 0, "and mix() gives silence");
  printf(gFailed ? "%d checks failed\n" : "all good\n", gFailed); return gFailed ? 1 : 0;
}
