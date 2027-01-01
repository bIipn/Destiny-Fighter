// Reads the two tables and decodes every file they name.
#include "audio/bank.h"
#include <algorithm>
#include <cstdarg>
#include <cstdio>
#include <cstdlib>
#define STB_VORBIS_HEADER_ONLY
#include "stb/stb_vorbis.c"

// The game's log. Tools and tests that link only the sound code don't have one.
void logf(const char* format, ...) __attribute__((format(printf, 1, 2), weak));

namespace aud {
void note(const char* format, ...) {
  char text[512]; va_list a; va_start(a, format); vsnprintf(text, sizeof text, format, a); va_end(a);
  void (*log)(const char*, ...) = logf; if (log) log("%s", text); else fprintf(stderr, "%s\n", text);
}

bool readFile(const char* path, std::vector<char>& out) {
  FILE* f = fopen(path, "rb"); if (!f) return false;
  fseek(f, 0, SEEK_END); long size = ftell(f); fseek(f, 0, SEEK_SET);
  out.resize(size > 0 ? size_t(size) : 0);
  bool ok = size >= 0 && fread(out.data(), 1, out.size(), f) == out.size();
  fclose(f); return ok;
}

// ---- Ogg Vorbis to 16-bit samples

// One recording on its way from its file to samples, in as many pieces as one likes: a game that already runs does not stumble over it.
struct Decoder {
  std::vector<char> file, work = std::vector<char>(1 << 20); stb_vorbis* v = nullptr; i16* memory = nullptr; u32 total = 0, got = 0; int ch = 1; float rate = RATE;
  ~Decoder() { drop(); }
  void drop() { if (v) stb_vorbis_close(v); free(memory); v = nullptr; memory = nullptr; total = got = 0; }

  bool open(const char* path) {
    drop(); if (!readFile(path, file)) return false;
    int error = 0;
    for (;;) {                                                  // our own work memory, so decoding needs hardly any stack
      stb_vorbis_alloc mem{work.data(), int(work.size())};
      v = stb_vorbis_open_memory(reinterpret_cast<const u8*>(file.data()), int(file.size()), &error, &mem);
      if (v || error != VORBIS_outofmem || work.size() > (64u << 20)) break;
      work.resize(work.size() * 2);
    }
    if (!v) { note("sound: cannot decode %s (error %d)", path, error); return false; }
    stb_vorbis_info info = stb_vorbis_get_info(v); ch = info.channels > 1 ? 2 : 1; rate = float(info.sample_rate);
    total = stb_vorbis_stream_length_in_samples(v); if (total >= 8) memory = static_cast<i16*>(calloc(size_t(total) + 4, sizeof(i16) * size_t(ch)));
    if (!memory) drop();
    return memory != nullptr;
  }

  bool more(u32 frames) {                                       // false once it has reached the end
    i16* pcm = memory + ch; const u32 to = frames < total - got ? got + frames : total;
    while (got < to) {
      int n = stb_vorbis_get_samples_short_interleaved(v, ch, pcm + size_t(got) * ch, int((to - got) * ch));
      if (n <= 0) return false;
      got += u32(n);
    }
    return got < total;
  }

  Clip soFar() const { Clip c; c.pcm = memory + ch; c.frames = total; c.channels = ch; c.rate = rate; return c; }      // may be played while the rest comes in. The memory stays ours

  Clip close(bool loop) {
    i16* pcm = memory + ch;
    if (loop && got > 64) {                                     // blend the last moments into the first, so the seam cannot click
      u32 blend = u32(0.03f * rate); if (blend > got / 4) blend = got / 4;
      u32 keep = got - blend;
      for (u32 i = 0; i < blend * u32(ch); i++) { float t = (float(i / u32(ch)) + 0.5f) / float(blend); pcm[i] = i16(lrintf(float(pcm[keep * u32(ch) + i]) * (1 - t) + float(pcm[i]) * t)); }
      got = keep;
      for (int k = 0; k < ch; k++) { pcm[k - ch] = pcm[(got - 1) * u32(ch) + u32(k)]; pcm[got * u32(ch) + u32(k)] = pcm[k]; pcm[(got + 1) * u32(ch) + u32(k)] = pcm[ch + k]; }
    } else for (int k = 0; k < 2 * ch; k++) if (got * u32(ch) + u32(k) < (total + 3) * u32(ch)) pcm[got * u32(ch) + u32(k)] = 0;
    Clip c; c.memory = memory; c.pcm = pcm; c.frames = got; c.channels = ch; c.rate = rate; memory = nullptr; drop(); return c;
  }
};

static bool decode(const char* path, bool loop, Decoder& d, Clip& c) { if (!d.open(path)) return false; while (d.more(1u << 30)) {} c = d.close(loop); return true; }

// How long a recording is, without unpacking it: its last page counts the samples up to there.
static float lengthOf(const std::vector<char>& f) {
  u32 rate = 0; if (f.size() > 58 && !memcmp(&f[29], "vorbis", 6)) memcpy(&rate, &f[40], 4);
  if (rate) for (size_t i = f.size() - 14; i-- > 0;) if (!memcmp(&f[i], "OggS", 4)) { i64 n; memcpy(&n, &f[i + 6], 8); return float(n) / float(rate); }
  return 0;
}

Bank::Bank() = default; Bank::~Bank() = default; Bank::Bank(Bank&&) = default; Bank& Bank::operator=(Bank&&) = default;

// ---- Names to numbers

static u32 hashText(const char* s) { u32 h = 2166136261u; for (; *s; s++) h = (h ^ u8(*s)) * 16777619u; return h; }

template <class Name> static void buildHash(std::vector<i32>& table, int count, Name name) {
  size_t size = 16; while (size < size_t(count) * 2) size *= 2;
  table.assign(size, -1);
  for (int i = 0; i < count; i++) { size_t k = hashText(name(i)) & (size - 1); while (table[k] >= 0) k = (k + 1) & (size - 1); table[k] = i; }
}
template <class Name> static int find(const std::vector<i32>& table, const char* s, Name name) {
  if (table.empty() || !s) return -1;
  for (size_t k = hashText(s) & (table.size() - 1); table[k] >= 0; k = (k + 1) & (table.size() - 1)) if (!strcmp(name(table[k]), s)) return table[k];
  return -1;
}
int Bank::findSound(const char* s) const { return find(soundHash, s, [&](int i) { return sounds[size_t(i)].name; }); }
int Bank::findLine(const char* s) const { return find(lineHash, s, [&](int i) { return lines[size_t(i)].line.id; }); }

// ---- The tables

static char* trim(char* s) { while (*s == ' ' || *s == '\t') s++; char* e = s + strlen(s); while (e > s && (e[-1] == ' ' || e[-1] == '\t' || e[-1] == '\r')) *--e = 0; return s; }
static char* nextRow(char*& at) { if (!at || !*at) return nullptr; char* row = at; char* end = strchr(at, '\n'); if (end) { *end = 0; at = end + 1; } else at = row + strlen(row); return row; }

static Bus busOf(const char* s) {
  static const char* const names[BUS_COUNT] = {"fight", "body", "crowd", "voice", "world", "music", "ui"};
  for (int i = 0; i < BUS_COUNT; i++) if (!strcmp(s, names[i])) return Bus(i);
  return BUS_WORLD;
}

// Says which files were not there, but not all two hundred when a page has only fetched the first half.
void Bank::missed(size_t from, const char* what) {
  for (size_t i = from; i < gaps.size() && i < from + 6; i++) note("sound: no file %s", gaps[i].path.c_str());
  if (gaps.size() > from) note("sound: %d %s missing", int(gaps.size() - from), what);
}

bool Bank::readSounds(const char* folder, Decoder& d, bool later) {
  char path[640]; snprintf(path, sizeof path, "%ssounds.txt", folder);
  if (!readFile(path, soundText)) { note("sound: %s is missing", path); return false; }
  soundText.push_back(0); char* at = soundText.data();
  while (char* row = nextRow(at)) {
    row = trim(row); if (!*row || *row == '#') continue;
    Sound s; std::vector<const char*> files; char* save = nullptr;
    for (char* w = strtok_r(row, " \t", &save); w; w = strtok_r(nullptr, " \t", &save)) {
      if (!*s.name) { s.name = w; continue; }
      char* eq = strchr(w, '=');
      if (!eq) { if (!strcmp(w, "focus")) s.focus = true; else if (!strcmp(w, "loop")) s.loop = true; else if (!strcmp(w, "ring")) s.ring = true; else files.push_back(w); continue; }
      *eq = 0; const char* v = eq + 1; float f = float(atof(v));
      if (!strcmp(w, "gain")) s.gain = f; else if (!strcmp(w, "near")) s.nearD = maxf(f, 0.1f); else if (!strcmp(w, "far")) s.farD = f;
      else if (!strcmp(w, "vary")) s.vary = f; else if (!strcmp(w, "wet")) s.wet = f; else if (!strcmp(w, "late")) s.late = f; else if (!strcmp(w, "bus")) s.bus = busOf(v);
      else note("sound: %s has an option I don't know: %s", s.name, w);
    }
    s.first = int(clips.size());
    for (const char* f : files) { Clip c; snprintf(path, sizeof path, "%s%s", folder, f); if (later || !decode(path, s.loop, d, c)) gaps.push_back({int(clips.size()), -1, s.loop, path}); clips.push_back(c); s.count++; }
    sounds.push_back(s);
  }
  buildHash(soundHash, int(sounds.size()), [&](int i) { return sounds[size_t(i)].name; });
  if (!later) missed(0, "files");
  return !sounds.empty();
}

// Said like this, a line is hollered across the lot. The same list as FAR in tools/audio/finish.py, which makes these recordings louder.
static const char* const kLoud[] = {"holler", "hype", "scream", "rowdy", "jeer", "arguing", "desperate", "furious", "laughing", "thrilled", "betrayed", "everybody", "joy", "heartbroken", "amazed"};

// id | speaker | group | how to say it | text. The fourth part is for whoever records the line; the game skips it.
bool Bank::readLines(const char* folder, Decoder& d, bool later) {
  char path[640]; snprintf(path, sizeof path, "%svoice.txt", folder);
  if (!readFile(path, voiceText)) { note("sound: %s is missing", path); return false; }
  voiceText.push_back(0); char* at = voiceText.data(); const size_t before = gaps.size(); std::vector<char> file;
  while (char* row = nextRow(at)) {
    row = trim(row); if (!*row || *row == '#') continue;
    char* part[5] = {}; int n = 0; part[n++] = row;
    for (char* c = row; *c && n < 5; c++) if (*c == '|') { *c = 0; part[n++] = c + 1; }
    if (n < 4) continue;
    for (int i = 0; i < n; i++) part[i] = trim(part[i]);
    Spoken s; s.line = {part[0], part[1], part[2], part[n - 1], 0};
    if (n == 5) for (const char* w : kLoud) s.loud |= strstr(part[3], w) != nullptr;
    Clip c; snprintf(path, sizeof path, "%svoice/%s.ogg", folder, part[0]);
    if (!later && decode(path, false, d, c)) { s.clip = int(clips.size()); s.line.seconds = c.seconds(); }
    else { int letters = int(strlen(s.line.text)); s.line.seconds = later && readFile(path, file) ? lengthOf(file) : 0; if (s.line.seconds <= 0) s.line.seconds = 0.5f + 0.062f * float(letters); gaps.push_back({int(clips.size()), int(lines.size()), false, path}); }     // about how long it takes to say
    clips.push_back(c);
    snprintf(path, sizeof path, "%svisemes/%s.txt", folder, part[0]);
    s.firstKey = int(mouth.size()); readMouth(path, mouth); s.keys = int(mouth.size()) - s.firstKey;
    lines.push_back(s);
  }
  buildHash(lineHash, int(lines.size()), [&](int i) { return lines[size_t(i)].line.id; });
  if (!later) missed(before, "lines have no recording yet, they are");
  return !lines.empty();
}

bool Bank::load(const char* root, bool later) {
  clear(); char folder[512]; size_t n = root ? strlen(root) : 0;
  snprintf(folder, sizeof folder, "%s%saudio/", n ? root : "", n && root[n - 1] != '/' ? "/" : "");
  Decoder d; bool a = readSounds(folder, d, later), b = readLines(folder, d, later); next = later ? 0 : gaps.size();
  if (later) std::stable_sort(gaps.begin(), gaps.end(), [](const Gap& x, const Gap& y) { auto rank = [](const Gap& g) { return g.line >= 0 ? 0 : g.path.find("/music/") != std::string::npos ? 1 : 2; }; return rank(x) < rank(y); });      // the lines first, in the order of the story, and the music: they take longest
  return a && b;
}
bool Bank::begin(size_t i) {
  auto d = spare ? std::move(spare) : std::make_unique<Decoder>(); if (!d->open(gaps[i].path.c_str())) { spare = std::move(d); return false; }
  open.push_back({std::move(gaps[i]), std::move(d)}); gaps.erase(gaps.begin() + long(i)); if (next > i) next--; return true;
}
void Bank::take(const Gap& g, const Clip& c) { clips[size_t(g.clip)] = c; if (g.line >= 0) { Spoken& s = lines[size_t(g.line)]; s.line.seconds = c.seconds(); s.clip = g.clip; } }
void Bank::step(size_t i, u32 frames) { Open& o = open[i]; if (o.d->more(frames)) return; take(o.g, o.d->close(o.g.loop)); spare = std::move(o.d); open.erase(open.begin() + long(i)); }

bool Bank::fill(u32 frames) {
  if (!open.empty()) { step(turn++ % open.size(), frames); return true; }
  if (next >= gaps.size()) { spare.reset(); return false; }
  for (int k = 0; k < 8 && next < gaps.size() && !begin(next); k++) next++;
  return true;
}
bool Bank::fetch(int clip, int line) {
  if (clip >= 0 && clips[size_t(clip)].pcm) return true;
  auto wanted = [&](const Gap& g) { return g.clip == clip || (line >= 0 && g.line == line); };
  for (size_t i = 0; i < gaps.size(); i++) if (wanted(gaps[i])) { if (!begin(i)) return false; break; }
  for (size_t i = 0; i < open.size(); i++) if (wanted(open[i].g)) { take(open[i].g, open[i].d->soFar()); step(i, RATE / 2); return true; }
  return false;
}
void Bank::clear() { for (Clip& c : clips) free(c.memory); *this = Bank(); }
}
