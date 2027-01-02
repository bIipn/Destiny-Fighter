// The game's side of the sound: names, handles, the lines people say, and the single voices that lift out of the crowd.
#include "audio/audio.h"
#include "audio/mixer.h"
#include <chrono>

namespace aud {
// Both are made on first use, so they add nothing to the size of the program, and never torn down, so nothing can go away under the audio thread at exit.
static Bank& bank() { static Bank* b = new Bank; return *b; }
static Mixer& mixer() { static Mixer* m = new Mixer; return *m; }
static std::atomic<bool> gReady{false}, gMixing{false}; static std::atomic<u32> gMixes{0};

struct Slot { u32 id = 0; bool loop = false, focus = false; int spoken = -1; float gain = 1, pitch = 1; const Clip* clip = nullptr; };      // gain and pitch: what 1 means for this sound
static Slot gSlots[SLOTS]; static u32 gNext = 1; static Rng gRng(7);
static bool gFull = false;

// ---- Handles. A handle is a slot number plus a number that is never reused, so an old handle can't touch a new sound.

static constexpr u32 ID_MASK = 0xFFFFFF;
static int handle(int slot) { return int(gSlots[slot].id << 7 | u32(slot)); }
static bool slotFree(int i) { return gSlots[i].id == mixer().finished[i].load(std::memory_order_acquire); }
static int slotOf(int h) { int s = h & 127; return h > 0 && s < SLOTS && gSlots[s].id == u32(h) >> 7 && !slotFree(s) ? s : -1; }
static bool send(const Cmd& c) {
  bool ok = mixer().send(c); if (!ok && !gFull) { gFull = true; note("sound: too many commands at once; some were dropped"); }
  return ok;
}

static int freeSlot() {
  int best = -1; float least = 1e9f;
  for (int i = 0; i < SLOTS; i++) {
    if (slotFree(i)) return i;
    const Slot& s = gSlots[i]; if (s.loop || s.focus || s.spoken >= 0) continue;                 // never cut a loop, a line or a sound that belongs to the Read
    float loud = mixer().loudness[i].load(std::memory_order_relaxed) + (gNext - s.id < 8 ? 1.0f : 0.0f); if (loud < least) { least = loud; best = i; }
  }
  return best;
}

static int start(const Clip* clip, Cmd c, int spoken, float ownGain = 1, float ownPitch = 1) {
  if (!gReady.load(std::memory_order_acquire)) return 0;
  int i = freeSlot(); if (i < 0) return 0;
  Slot& s = gSlots[i]; u32 old = s.id; s.id = gNext; c.slot = i; c.id = gNext; c.clip = clip; c.op = Cmd::START;
  if (!send(c)) { s.id = old; return 0; }
  mixer().reached[i].store(0, std::memory_order_relaxed);
  gNext = (gNext + 1) & ID_MASK; if (!gNext) gNext = 1;
  s.loop = c.loop && c.life <= 0; s.focus = c.focus; s.spoken = spoken; s.gain = ownGain; s.pitch = ownPitch; s.clip = clip; return handle(i);
}

static const Clip* pickClip(Sound& s) {                             // a variation, but not the one we just heard
  const Clip* c = &bank().clips[size_t(s.first)]; int have = 0; for (int i = 0; i < s.count; i++) have += c[i].pcm && i != s.last;
  if (!have && s.last >= 0 && s.last < s.count && c[s.last].pcm) return c + s.last;               // the only one there is
  if (!have) { if (s.count && bank().waiting()) for (int i = 0, from = gRng.i(s.count); i < s.count; i++) { int k = (from + i) % s.count; if (bank().fetch(s.first + k)) { s.last = k; return c + k; } } return nullptr; }      // none yet: one of them now, if its file is there
  int k = gRng.i(have); for (int i = 0; i < s.count; i++) if (c[i].pcm && i != s.last && k-- == 0) { s.last = i; return c + i; }
  return nullptr;
}

static int startSound(Sound& s, vec3 pos, float g, float p, bool world, bool loop, float delay = 0) {
  const Clip* clip = pickClip(s); if (!clip) return 0;
  Cmd c; if (s.loop && !loop) { loop = true; c.from = gRng.f() * clip->seconds(); c.rise = 0.2f; c.life = 5; c.fall = 7; }      // something endless, asked for once: it swells up and dies away again
  c.pos = pos; c.world = world; c.loop = loop; c.focus = s.focus; c.bus = s.bus; c.nearD = s.nearD; c.farD = s.farD; c.wet = s.wet; c.time = delay + s.late * gRng.range(0.85f, 1.2f);
  float ownGain = s.gain * (s.vary > 0 && !loop ? decibels(gRng.range(-22, 14) * s.vary) : 1), ownPitch = loop ? 1 : 1 + gRng.range(-s.vary, s.vary);
  c.gain = ownGain * g; c.pitch = ownPitch * p; return start(clip, c, -1, ownGain, ownPitch);
}

// A whole-lot reaction: a few different groups of people around the circle, not quite together.
static int startRing(Sound& s, float g, float p) {
  int first = 0; float turn = gRng.f() * TAU;
  for (int k = 0; k < 4; k++) {
    float a = turn + (k + gRng.range(-0.25f, 0.25f)) * TAU / 4, r = gRng.range(5.6f, 7.5f);
    int h = startSound(s, {sinf(a) * r, 1.6f, cosf(a) * r}, g * gRng.range(0.45f, 0.7f), p * gRng.range(0.95f, 1.06f), true, false, k ? gRng.range(0.02f, 0.22f) : 0); if (!first) first = h;
  }
  return first;
}
static bool ofTheLot(const Sound& s) { return s.ring || (s.loop && s.bus == BUS_CROWD); }

static char gUnder[16] = "", gShouts[40] = ""; static bool gLot = true;
void place(const char* under, const char* shouts) { snprintf(gUnder, sizeof gUnder, "%s", under); snprintf(gShouts, sizeof gShouts, "%s", shouts ? shouts : ""); gLot = !shouts; }

static Sound* sound(const char* name) {
  if (!gReady.load(std::memory_order_acquire)) return nullptr;
  int i = -1; if (gUnder[0] && name) { char own[64]; snprintf(own, sizeof own, "%s%s", name, gUnder); i = bank().findSound(own); } if (i < 0) i = bank().findSound(name); if (i >= 0) return &bank().sounds[size_t(i)];
  static u32 told[32]; static int numTold = 0; u32 h = 0; for (const char* c = name ? name : ""; *c; c++) h = h * 31 + u8(*c);      // say so once per name, not sixty times a second
  for (int k = 0; k < numTold; k++) if (told[k] == h) return nullptr;
  if (numTold < 32) { told[numTold++] = h; note("sound: nothing is called %s", name ? name : "(null)"); }
  return nullptr;
}

int play(const char* name, vec3 pos, float g, float p) { Sound* s = sound(name); return !s ? 0 : ofTheLot(*s) ? startRing(*s, g, p) : startSound(*s, pos, g, p, true, false); }
int play2d(const char* name, float g, float p) { Sound* s = sound(name); return !s ? 0 : ofTheLot(*s) ? startRing(*s, g, p) : startSound(*s, {}, g, p, false, false); }
int loop(const char* name, vec3 pos, float g, bool world) { Sound* s = sound(name); return s ? startSound(*s, pos, g, 1, world, true) : 0; }

static Cmd to(int slot, Cmd::Op op) { Cmd c; c.op = op; c.slot = slot; c.id = gSlots[slot].id; return c; }
void move(int h, vec3 pos) { int i = slotOf(h); if (i >= 0) { Cmd c = to(i, Cmd::MOVE); c.pos = pos; send(c); } }
void gain(int h, float g, float seconds) { int i = slotOf(h); if (i >= 0) { Cmd c = to(i, Cmd::GAIN); c.gain = gSlots[i].gain * g; c.time = seconds; send(c); } }
void pitch(int h, float p) { int i = slotOf(h); if (i >= 0) { Cmd c = to(i, Cmd::PITCH); c.pitch = clampf(gSlots[i].pitch * p, 0.1f, 8); send(c); } }

// Nobody breaks off in the middle of a word. Seconds from now until whoever talks in this slot comes to a pause, at most 0.7: the end of a sentence if there is one that near, else the end of a word.
static float lastWord(int slot) {
  const Clip* c = gSlots[slot].clip; if (gSlots[slot].spoken < 0 || !c || !c->pcm || c->channels != 1) return 0;
  constexpr int MOST = 70, LONG = 12; float loud[MOST], top = 0; const u32 hop = u32(c->rate) / 100, from = u32(maxf(mixer().reached[slot].load(std::memory_order_relaxed), 0) * c->rate); int n = 0;
  for (; n < MOST && from + u32(n + 1) * hop <= c->frames; n++) { const i16* p = c->pcm + from + u32(n) * hop; float e = 0; for (u32 k = 0; k < hop; k += 2) e += float(p[k]) * float(p[k]); loud[n] = e; top = maxf(top, e); }
  int best = 0; float least = 1e9f;
  for (int i = 0; i <= n; i++) {
    int still = 0; while (still < LONG && (i + still >= n ? n < MOST : loud[i + still] < top * 0.006f)) still++;      // hundredths of a second of silence from here on; past the end of the line there is nothing but silence
    float price = float(i) - 6 * float(still) + (still || i >= n ? 0 : 60 * sqrtf(sqrtf(loud[i] / (top + 1)))); if (price < least) { least = price; best = i; }
  }
  return float(best) * 0.01f;
}

void stop(int h, float fade) { int i = slotOf(h); if (i >= 0) { Cmd c = to(i, Cmd::STOP); c.time = fade; c.life = lastWord(i); send(c); } }
bool playing(int h) { return slotOf(h) >= 0; }

static vec3 gEar;                                                    // where the camera is
void listener(vec3 pos, vec3 forward, vec3 up) {
  gEar = pos; if (!gReady) return;
  Cmd c; c.op = Cmd::LISTENER; c.pos = pos; c.fwd = normalize(forward); c.right = normalize(cross(c.fwd, up));
  if (length2(c.right) < 0.5f) c.right = {-1, 0, 0};
  send(c);
}

// ---- The lines people say

const Line* line(const char* id) { int i = bank().findLine(id); return i >= 0 ? &bank().lines[size_t(i)].line : nullptr; }

const Line* pick(const char* group) {
  static struct { u32 key; int last; } recent[32]; static int numRecent = 0;
  u32 key = 0; for (const char* c = group ? group : ""; *c; c++) key = key * 31 + u8(*c);
  int slot = 0; while (slot < numRecent && recent[slot].key != key) slot++;
  if (slot == numRecent) { if (numRecent < 32) { recent[numRecent++] = {key, -1}; } else slot = 31; }
  int choice = -1, seen = 0;
  for (int i = 0; i < int(bank().lines.size()); i++) if (!strcmp(bank().lines[size_t(i)].line.group, group ? group : "") && (i != recent[slot].last)) if (gRng.i(++seen) == 0) choice = i;
  if (choice < 0) choice = recent[slot].last >= 0 && recent[slot].last < int(bank().lines.size()) ? recent[slot].last : -1;      // a group of one
  recent[slot].last = choice; return choice >= 0 ? &bank().lines[size_t(choice)].line : nullptr;
}

int say(const char* id, vec3 pos, float g, bool world) {
  if (!gReady) return 0;
  int k = bank().findLine(id); if (k < 0) { note("sound: there is no line %s", id ? id : "(null)"); return 0; }
  const Spoken& s = bank().lines[size_t(k)]; if (s.clip < 0) bank().fetch(-1, k);
  float busy = 0;                                                     // one mouth each: the next line waits for the last word of the one before
  for (int i = 0; i < SLOTS; i++) if (gSlots[i].spoken >= 0 && !slotFree(i) && !strcmp(bank().lines[size_t(gSlots[i].spoken)].line.speaker, s.line.speaker)) { busy = maxf(busy, lastWord(i) + 0.1f); stop(handle(i), 0.05f); }
  Cmd c; c.time = busy; c.pos = pos; c.world = world; c.bus = BUS_VOICE; c.gain = g; c.nearD = s.loud ? 7.0f : 4.5f; c.farD = s.loud ? 90.0f : 45.0f; c.wet = s.loud ? 1.0f : 0.45f;
  if (s.clip < 0) c.time = s.line.seconds;                          // not recorded yet: hold the silence so scenes keep their timing
  return start(s.clip >= 0 ? &bank().clips[size_t(s.clip)] : nullptr, c, k);
}

void mouth(int h, float* w) {
  for (int i = 0; i < 15; i++) w[i] = 0;
  int i = slotOf(h); if (i < 0 || gSlots[i].spoken < 0) return;
  const Spoken& s = bank().lines[size_t(gSlots[i].spoken)]; float t = mixer().reached[i].load(std::memory_order_relaxed);
  if (t <= 0) { w[0] = 1; return; }                                  // it has not begun
  if (s.keys > 0) { mouthAt(&bank().mouth[size_t(s.firstKey)], s.keys, t, w); return; }
  float open = s.clip >= 0 ? sat(mixer().loudness[i].load(std::memory_order_relaxed) * 5) : sat(0.4f + 0.5f * noise1(t * 7));       // no mouth shapes made for it: just open and close
  if (s.clip < 0 && t > s.line.seconds - 0.2f) open = 0;
  float wide = 0.5f + 0.5f * noise1(t * 4, 3); w[10] = open * (1 - 0.6f * wide); w[11] = open * 0.6f * wide; w[0] = 1 - open;
}

// ---- The crowd, the Read, the master volume, the pause

static float gEnergy = 0, gMood = 0, gFocus = 0; static bool gPaused = false;
void crowd(float energy, float mood) { gEnergy = sat(energy); gMood = clampf(mood, -1, 1); if (gReady) { Cmd c; c.op = Cmd::CROWD; c.gain = gEnergy; c.pitch = gMood; c.wet = gLot ? 1.0f : 0.3f; send(c); } }      // the beds were made for the lot, and their talk is Texan
void focus(float amount) { amount = sat(amount); if (gReady && amount != gFocus) { Cmd c; c.op = Cmd::FOCUS; c.gain = amount; if (send(c)) gFocus = amount; } }
void master(float volume) { if (gReady) { Cmd c; c.op = Cmd::MASTER; c.gain = sat(volume); send(c); } }
void pause(bool on) { if (gReady && on != gPaused) { Cmd c; c.op = Cmd::PAUSE; c.gain = on ? 1.0f : 0.0f; if (send(c)) gPaused = on; } }

// Single people lifting out of the bed: how often each kind is heard per second, for a quiet lot and a wild one.
struct Lone { const char* name; float quiet, wild, power; int side; float wait; };
static Lone gLone[] = {{"shout_rig", 0.07f, 1.5f, 1.6f, 1, 1}, {"shout_frac", 0.07f, 1.5f, 1.6f, -1, 2}, {"tailgate", 0.0f, 0.45f, 2.0f, 0, 5},
                       {"clap", 0.03f, 1.3f, 1.8f, 0, 3}, {"whistle", 0.0f, 0.22f, 2.2f, 0, 6}, {"laugh_one", 0.09f, 0.10f, 1.0f, 0, 2}, {"bottle", 0.10f, 0.05f, 1.0f, 0, 4}};      // the first three belong to the lot

static void lonePeople(float dt) {
  if (gEnergy < 0.02f || gFocus > 0.4f) return;
  for (Lone& k : gLone) {
    float rate = k.quiet + (k.wild - k.quiet) * powf(gEnergy, k.power); if (k.side) rate *= 1 + 0.7f * gMood * k.side;
    k.wait -= dt * rate; if (k.wait > 0) continue;
    k.wait = -logf(1 - 0.98f * gRng.f());                            // like real people: sometimes two at once, sometimes a long gap
    const int which = int(&k - gLone); if (!gLot && which == 2) continue; int i = bank().findSound(!gLot && which < 2 ? gShouts : k.name); if (i < 0) continue;
    float a = 0; vec3 p; int tries = 0;
    do { a = k.side ? (k.side > 0 ? PI : 0) + gRng.range(-1.35f, 1.35f) : gRng.f() * TAU; float r = gRng.range(5.4f, 8.5f); p = {sinf(a) * r, 1.6f, cosf(a) * r}; } while (length(p - gEar) < 2.5f && ++tries < 4);
    startSound(bank().sounds[size_t(i)], p, gRng.range(0.45f, 1.0f) * lerpf(0.6f, 1, gEnergy), gRng.range(0.95f, 1.06f), true, false);
  }
}

// ---- Life and death

bool init(const char* assetRoot, bool later) {
  shutdown(); bool ok = bank().load(assetRoot, later);
  static const char* const beds[BEDS] = {"crowd_murmur", "crowd_excited", "crowd_roar"}; const Clip* clips[BEDS] = {}; float gains[BEDS] = {};
  for (int b = 0; b < BEDS; b++) { int i = bank().findSound(beds[b]); if (i >= 0 && bank().sounds[size_t(i)].count && bank().fetch(bank().sounds[size_t(i)].first)) { clips[b] = &bank().clips[size_t(bank().sounds[size_t(i)].first)]; gains[b] = bank().sounds[size_t(i)].gain; } }
  mixer().setBeds(clips, gains); gReady.store(true, std::memory_order_release); return ok;
}

void shutdown() {
  if (!gReady.exchange(false)) return;
  while (gMixing.load()) {}                                          // let the last buffer finish: at most a few milliseconds
  mixer().reset(); for (Slot& s : gSlots) s = Slot();
  bank().clear(); gEnergy = gMood = gFocus = 0; gPaused = false;
}

void mix(float* stereo, int frames, void*) {
  if (gMixing.exchange(true)) { memset(stereo, 0, size_t(frames) * 8); return; }
  if (gReady.load(std::memory_order_acquire)) mixer().mix(stereo, frames); else memset(stereo, 0, size_t(frames) * 8);
  gMixes.fetch_add(1, std::memory_order_relaxed); gMixing.store(false);
}

void update(float dt) {
  if (!gReady) return;
  static u32 seen = 0; static float idle = 0;                        // with no sound device nobody calls mix(), but lines still have to end
  u32 now = gMixes.load(std::memory_order_relaxed); idle = now == seen ? idle + dt : 0; seen = now;
  if (idle > 0.5f && !gMixing.exchange(true)) { mixer().pass(int(dt * RATE)); gMixing.store(false); }
  if (!gPaused) lonePeople(dt);
  for (auto from = std::chrono::steady_clock::now(); bank().fill(RATE / 5) && std::chrono::steady_clock::now() - from < std::chrono::milliseconds(3);) {}      // recordings that come in late, a little of them with every picture
}
void moreFiles() { if (gReady) bank().look(); }
}
