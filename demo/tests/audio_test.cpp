// Plays a scripted 40-second night at the Flare through the mixer without a sound device, writes it to a .wav and checks it.
//   audio_test [out.wav]          needs DF_ASSETS, or run it from the demo folder
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <ctime>
#include <filesystem>
#include <string>
#include <vector>
#include "audio/audio.h"
#include "audio/bank.h"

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

// How well a mouth keeps time with its voice: 1 = open exactly when it is loud, 0 = no connection, -1 = nothing recorded yet.
static double mouthFit(const char* id) {
  std::vector<double> open, loud; float buffer[480 * 2], w[15]; int h = aud::say(id, {}, 1, false); double top = 1e-6;
  while (aud::playing(h) && open.size() < 2000) {
    aud::mix(buffer, 480, nullptr); aud::mouth(h, w); double sum = 1e-9; for (float x : buffer) sum += double(x) * x;
    loud.push_back(sqrt(sum / 960)); top = std::max(top, loud.back()); open.push_back(w[10] + 0.8 * w[13] + 0.6 * w[11] + 0.4 * (w[12] + w[14] + w[9]) + 0.2 * (w[4] + w[5] + w[6] + w[8]));      // aa O E I U RR, and the tongue sounds
  }
  auto smooth = [](std::vector<double>& v) { std::vector<double> o = v; for (size_t i = 2; i + 2 < v.size(); i++) v[i] = (o[i - 2] + o[i - 1] + o[i] + o[i + 1] + o[i + 2]) / 5; };
  for (double& e : loud) e = 20 * log10(e / top + 1e-3);
  smooth(open); smooth(loud); double n = double(open.size()), a = 0, b = 0, aa = 0, bb = 0, ab = 0; for (size_t i = 0; i < open.size(); i++) { a += open[i]; b += loud[i]; aa += open[i] * open[i]; bb += loud[i] * loud[i]; ab += open[i] * loud[i]; }
  double spread = sqrt((aa - a * a / n) * (bb - b * b / n)); if (top < 1e-4) return -1; return n > 9 && spread > 0 ? (ab - a * b / n) / spread : 0;
}

// Lets through 300 to 4000 Hz, where words live.
struct Words {
  double z[2][2] = {};
  double pass(double x, double (&m)[2], double hz, bool high) {
    double w = 2 * 3.14159265 * hz / 48000, c = cos(w), s = sin(w) / 1.4142, d = 1 + s, e = (high ? 1 + c : 1 - c) / 2 / d, y = e * x + m[0];
    m[0] = (high ? -2 : 2) * e * x + 2 * c / d * y + m[1]; m[1] = e * x - (1 - s) / d * y; return y;
  }
  float operator()(float x) { return float(pass(pass(x, z[0], 300, true), z[1], 4000, false)); }
};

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
  aud::stop(hum, 0); heard(0.5f); int roar = aud::play("crowd_roar", {}); double swell = heard(3); heard(12); double after = heard(1); check(swell > 1e-5 && after < 1e-9 && !aud::playing(roar), "the endless roar, asked for once, dies away by itself", after);

  // People have to see a blow before they can answer it.
  double soonest = 1e9; for (int i = 0; i < 6; i++) { aud::play("crowd_ooh", {}); double ms = 0; for (float most = 0; most < 1e-3f && ms < 2000; ms++) { aud::mix(buffer, 48, nullptr); most = 0; for (int k = 0; k < 96; k++) most = maxf(most, fabsf(buffer[k])); } soonest = std::min(soonest, ms); heard(4); }
  check(soonest > 100 && soonest < 400, "the crowd answers a blow no sooner than this many ms", soonest);

  // Every line in voice.txt: is the mouth open when the voice is loud?
  std::vector<double> fits; char row[512], id[64]; snprintf(row, sizeof row, "%s/audio/voice.txt", env ? env : "assets");
  if (FILE* f = fopen(row, "r")) { while (fgets(row, sizeof row, f)) if (sscanf(row, "%63[a-z0-9_]", id) == 1) { double fit = mouthFit(id); if (fit > -1) fits.push_back(fit); } fclose(f); }
  std::sort(fits.begin(), fits.end()); fits.resize(std::max(fits.size(), size_t(1))); double usual = fits[fits.size() / 2], poor = fits[fits.size() / 10];
  check(usual > 0.4, "mouths open on the loud moments, usual match", usual); check(poor > 0.3, "and nine lines in ten match better than", poor);

  // Lonnie against the wildest crowd. Each line is played alone and again in the crowd: what the first cannot explain of the second is the crowd.
  static const char* const kShouts[] = {"co_circle_1", "co_jab_1", "co_guard_1", "co_ate_2", "co_shoot_1", "co_early_1", "co_takedown_1", "co_base_1", "co_elbow_1", "co_letgo_1", "co_gassed_1", "co_ten_1"};
  constexpr int LINE = 3 * 48000 / 256 * 256; std::vector<float> alone, crowded; double calm = 0, after2 = 0; std::vector<double> over;
  for (int wild = 0; wild < 2; wild++) {
    aud::shutdown(); aud::init(env ? env : "assets/"); aud::listener({3.6f, 1.5f, 0}, {-1, 0, 0}, {0, 1, 0}); aud::crowd(float(wild), float(wild)); heard(3); calm = heard(1); Words words[2];
    for (const char* line : kShouts) { aud::say(line, kLonnie); for (int i = 0; i < LINE; i += 256) { aud::mix(buffer, 256, nullptr); for (int k = 0; k < 512; k++) (wild ? crowded : alone).push_back(words[k & 1](buffer[k])); } }
    heard(4); after2 = heard(1);
  }
  for (size_t at = 0; at < alone.size(); at += LINE * 2) {
    struct Bit { double one, both, all; }; std::vector<Bit> bits; double most = 0, voice = 0, rest = 1e-12;
    for (size_t i = at; i + 4800 <= at + LINE * 2; i += 4800) { Bit b{}; for (size_t k = i; k < i + 4800; k++) { b.one += double(alone[k]) * alone[k]; b.both += double(alone[k]) * crowded[k]; b.all += double(crowded[k]) * crowded[k]; } bits.push_back(b); most = std::max(most, b.one); }
    for (const Bit& b : bits) if (b.one > most * 0.03) { double his = b.both * b.both / b.one; voice += his; rest += b.all - his; }
    over.push_back(10 * log10(voice / rest));
  }
  std::sort(over.begin(), over.end()); check(over[over.size() / 2] > 11, "over the wildest crowd a line usually stands out by this many dB", over[over.size() / 2]); check(over[0] > 9, "and never by less than", over[0]); check(fabs(10 * log10(after2 / calm)) < 2, "and afterwards the crowd is as loud as before, dB", 10 * log10(after2 / calm));

  // Somebody who is cut off finishes the word first, or the sentence if it is nearly over, and one person never says two things at once.
  aud::shutdown(); aud::init(env ? env : "assets/"); int cuts = 0, clean = 0, twice = 0; double longestWord = 0;
  for (const char* line : kShouts) for (float at : {0.25f, 0.55f, 0.85f, 1.15f}) {
    std::vector<double> loud; auto listen = [&] { aud::mix(buffer, 480, nullptr); double e = 0; for (int k = 0; k < 960; k++) e += double(buffer[k]) * buffer[k]; loud.push_back(e); };
    int said = aud::say(line, {}, 1, false); for (int i = 0; i < int(at * 100); i++) listen();
    aud::stop(said, 0); int more = 0; while (aud::playing(said) && more < 300) { listen(); more++; }
    double top = 0; for (size_t i = loud.size() > 60 ? loud.size() - 60 : 0; i < loud.size(); i++) top = std::max(top, loud[i]);
    cuts++; clean += loud.size() > 1 && loud[loud.size() - 2] < top * 0.1; longestWord = std::max(longestWord, more * 0.01); heard(1.2f);
  }
  check(clean > cuts * 85 / 100, "cut off, people stop at the end of a word, times in a hundred", 100.0 * clean / cuts); check(longestWord < 0.8, "and it takes no longer than, seconds", longestWord);
  for (float at : {0.2f, 0.5f}) { int one = aud::say("co_ate_2", {}, 1, false); heard(at); aud::stop(one, 0.1f); int two = aud::say("co_base_1", {}, 1, false); float w[15]; while (aud::playing(one)) { heard(0.011f); aud::mouth(two, w); float open = 0; for (int k = 1; k < 15; k++) open += w[k]; twice += open > 0.2f; } check(aud::playing(two), "the next line of the same person waits for it"); heard(4); }
  check(twice == 0, "so nobody ever says two things at once", twice); int never = aud::say("co_jab_1", {}, 1, false); aud::stop(never); heard(0.02f); check(!aud::playing(never), "and a line taken back at once is never heard");

  // The pause: everything but the menu stops where it is and goes on from there.
  aud::shutdown(); aud::init(env ? env : "assets/"); aud::crowd(0.8f, 0); aud::loop("conjunto_phone", kPhone); int said = aud::say("in_13", kLonnie); const float whole = aud::line("in_13")->seconds; float w0[15], w1[15]; double before = heard(2);
  auto loudest = [&](float seconds, std::vector<float>* keep = nullptr) { float m = 0; for (int i = 0; i < int(seconds * 48000 / 256); i++) { aud::mix(buffer, 256, nullptr); aud::update(256.0f / 48000); for (int k = 0; k < 512; k++) m = maxf(m, fabsf(buffer[k])); if (keep) keep->insert(keep->end(), buffer, buffer + 512); } return m; };
  std::vector<float> edges; aud::pause(true); loudest(0.1f, &edges); aud::mouth(said, w0); float quiet = loudest(3, &edges); aud::mouth(said, w1); bool same15 = true; for (int k = 0; k < 15; k++) same15 &= w0[k] == w1[k];
  check(before > 1e-4 && quiet < 1e-4f, "a pause is silent", quiet); check(aud::playing(said) && same15, "and a line that waits still counts as playing, its mouth held still");
  aud::play2d("ui_pick"); check(loudest(0.3f) > 0.02f, "the menu can still be heard"); int gone = aud::play("punch_heavy", kTruck); aud::stop(gone, 0.2f); loudest(0.1f); check(!aud::playing(gone), "a sound stopped during a pause is gone at once");
  aud::pause(false); loudest(0.1f, &edges); check(loudest(0.5f, &edges) > 0.05f, "then the lot comes back"); float t = 2 + 0.06f + 0.6f; while (aud::playing(said) && t < 60) { loudest(0.016f); t += 3 * 256.0f / 48000; } check(fabsf(t - whole) < 0.1f, "and the line ends later by just the pause, seconds off", t - whole);
  where.clear(); check(countClicks(edges, where) == 0, "with no click at either edge");

  // Blows belong on the fight bus. Anything without a bus counts as part of the place, and the place goes quiet whenever somebody talks.
  snprintf(row, sizeof row, "%s/audio/sounds.txt", env ? env : "assets"); int astray = 0;
  if (FILE* f = fopen(row, "r")) { char all[4096]; while (fgets(all, sizeof all, f)) for (const char* blow : {"punch_", "kick_", "elbow", "knee", "slam", "bodyfall", "slap_gravel", "crunch"}) if (!strncmp(all, blow, strlen(blow)) && !strstr(all, "bus=fight")) { astray++; printf("      %.*s has no bus=fight\n", int(strcspn(all, " ")), all); } fclose(f); }
  check(astray == 0, "every blow is on the fight bus", astray);

  // Flood it: far more sounds than there are voices, with nobody listening to the result.
  for (int i = 0; i < 400; i++) aud::play("punch_light", {float(i % 7) - 3, 1, float(i % 5) - 2});
  double worst = 0; for (int i = 0; i < 20; i++) { double t = worked(); aud::mix(buffer, CHUNK, nullptr); worst = std::max(worst, worked() - t); } check(worst < 4, "worst mix with every voice busy, ms", worst);
  // No sound device: time still passes.
  int h = aud::say("in_03", {}, 1, false); check(aud::playing(h), "a line plays"); for (int i = 0; i < 60 * 8; i++) aud::update(1.0f / 60); check(!aud::playing(h), "and ends even if nobody ever calls mix()");
  h = aud::say("in_03", {}, 1, false); aud::pause(true); for (int i = 0; i < 60 * 8; i++) aud::update(1.0f / 60); bool waits = aud::playing(h); aud::pause(false); for (int i = 0; i < 60 * 8; i++) aud::update(1.0f / 60); check(waits && !aud::playing(h), "though not while it is paused");
  aud::shutdown(); check(!aud::playing(h) && aud::play("step", {}) == 0, "after shutdown everything is quiet"); aud::mix(buffer, CHUNK, nullptr); check(buffer[0] == 0 && buffer[1023] == 0, "and mix() gives silence");

  // A web page brings most recordings of Versus while the game already runs. Here everything comes late: first only the tables are there.
  namespace fs = std::filesystem; std::error_code no; const fs::path real = fs::absolute(env ? env : "assets") / "audio", page = fs::absolute("audio_test_late") / "audio"; static const char* const folders[] = {"sfx", "music", "voice", "places", "party"};
  fs::create_directories(page, no); for (const char* d : folders) fs::remove(page / d, no);      // links of an earlier run
  for (const char* t : {"sounds.txt", "voice.txt"}) fs::copy_file(real / t, page / t, fs::copy_options::overwrite_existing, no);
  if (!fs::exists(page / "visemes")) fs::create_directory_symlink(real / "visemes", page / "visemes", no);
  check(aud::init((page.parent_path().string() + "/").c_str()), "the tables are enough to start"); const float guess = aud::line("in_13")->seconds; check(!aud::play("punch_heavy", {}) && !aud::loop("title_theme", {}), "nothing plays before its file is there"); check(aud::playing(aud::say("in_13", {})), "but a line still takes its time");
  for (const char* d : folders) fs::create_directory_symlink(real / d, page / d, no);
  double longest = 0; int steps = 0, idle = 0; for (aud::moreFiles(); idle < 120 && steps < 60 * 240; steps++) { const double t = worked(); aud::update(1.0f / 60); const double ms = worked() - t; longest = std::max(longest, ms); idle = ms < 0.03 ? idle + 1 : 0; if (steps % 4 == 0) aud::mix(buffer, CHUNK, nullptr); }
  check(aud::play("punch_heavy", {}) && aud::loop("title_theme", {}), "and afterwards it does, all of it in this many pictures", steps); check(longest < 25, "with no picture held up longer than, ms", longest); check(fabsf(aud::line("in_13")->seconds - guess) > 1e-4f, "a line learns its true length", aud::line("in_13")->seconds); aud::shutdown();

  // The page says "more files are in" after every pack, also while a recording is just being taken in. Each must still end up under its own name.
  for (const char* d : folders) fs::remove(page / d, no);
  { aud::Bank whole_, late_; whole_.load(((real.parent_path()).string() + "/").c_str()); late_.load((page.parent_path().string() + "/").c_str()); fs::create_directory_symlink(real / "voice", page / "voice", no);
    int turns = 0, wrong = 0; for (late_.look(); late_.fill(48000 / 50) && turns < 400000; turns++) { if (turns == 900) for (const char* d : {"sfx", "music", "places", "party"}) fs::create_directory_symlink(real / d, page / d, no); if (turns % 113 == 5) late_.look(); }
    check(whole_.clips.size() == late_.clips.size() && !whole_.clips.empty(), "as many recordings as without a wait", double(late_.clips.size())); for (size_t i = 0; i < std::min(whole_.clips.size(), late_.clips.size()); i++) wrong += whole_.clips[i].seconds() != late_.clips[i].seconds();
    check(!wrong, "recordings under a wrong name", wrong); whole_.clear(); late_.clear(); }
  fs::remove_all(page.parent_path(), no);                      // only links and two copied tables: the recordings themselves stay where they are

  printf(gFailed ? "%d checks failed\n" : "all good\n", gFailed); return gFailed ? 1 : 0;
}
