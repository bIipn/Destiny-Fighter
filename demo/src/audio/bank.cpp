// Reads the two tables and decodes every file they name.
#include "audio/bank.h"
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

struct Decoder { std::vector<char> file, work = std::vector<char>(1 << 20); };

static bool decode(const char* path, bool loop, Decoder& d, Clip& c) {
  if (!readFile(path, d.file)) return false;
  int error = 0; stb_vorbis* v = nullptr;
  for (;;) {                                                    // our own work memory, so decoding needs hardly any stack
    stb_vorbis_alloc mem{d.work.data(), int(d.work.size())};
    v = stb_vorbis_open_memory(reinterpret_cast<const u8*>(d.file.data()), int(d.file.size()), &error, &mem);
    if (v || error != VORBIS_outofmem || d.work.size() > (64u << 20)) break;
    d.work.resize(d.work.size() * 2);
  }
  if (!v) { note("sound: cannot decode %s (error %d)", path, error); return false; }
  stb_vorbis_info info = stb_vorbis_get_info(v);
  u32 total = stb_vorbis_stream_length_in_samples(v); int ch = info.channels > 1 ? 2 : 1;
  i16* m = static_cast<i16*>(calloc(size_t(total) + 4, sizeof(i16) * size_t(ch)));
  if (!m || total < 8) { free(m); stb_vorbis_close(v); return false; }
  i16* pcm = m + ch; u32 got = 0;
  while (got < total) {
    int n = stb_vorbis_get_samples_short_interleaved(v, ch, pcm + size_t(got) * ch, int((total - got) * ch));
    if (n <= 0) break;
    got += u32(n);
  }
  stb_vorbis_close(v);
  if (loop && got > 64) {                                       // blend the last moments into the first, so the seam cannot click
    u32 blend = u32(0.03f * float(info.sample_rate)); if (blend > got / 4) blend = got / 4;
    u32 keep = got - blend;
    for (u32 i = 0; i < blend * u32(ch); i++) { float t = (float(i / u32(ch)) + 0.5f) / float(blend); pcm[i] = i16(lrintf(float(pcm[keep * u32(ch) + i]) * (1 - t) + float(pcm[i]) * t)); }
    got = keep;
    for (int k = 0; k < ch; k++) { pcm[k - ch] = pcm[(got - 1) * u32(ch) + u32(k)]; pcm[got * u32(ch) + u32(k)] = pcm[k]; pcm[(got + 1) * u32(ch) + u32(k)] = pcm[ch + k]; }
  } else for (int k = 0; k < 2 * ch; k++) if (got * u32(ch) + u32(k) < (total + 3) * u32(ch)) pcm[got * u32(ch) + u32(k)] = 0;
  c.memory = m; c.pcm = pcm; c.frames = got; c.channels = ch; c.rate = float(info.sample_rate);
  return true;
}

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

bool Bank::readSounds(const char* folder) {
  char path[640]; snprintf(path, sizeof path, "%ssounds.txt", folder);
  if (!readFile(path, soundText)) { note("sound: %s is missing", path); return false; }
  soundText.push_back(0); char* at = soundText.data(); Decoder d; int missing = 0;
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
    for (const char* f : files) { Clip c; snprintf(path, sizeof path, "%s%s", folder, f); if (decode(path, s.loop, d, c)) { clips.push_back(c); s.count++; } else { missing++; note("sound: no file %s for %s", f, s.name); } }
    sounds.push_back(s);
  }
  buildHash(soundHash, int(sounds.size()), [&](int i) { return sounds[size_t(i)].name; });
  if (missing) note("sound: %d files missing", missing);
  return !sounds.empty();
}

// Said like this, a line is hollered across the lot. The same list as FAR in tools/audio/finish.py, which makes these recordings louder.
static const char* const kLoud[] = {"holler", "hype", "scream", "rowdy", "jeer", "arguing", "desperate", "furious", "laughing", "thrilled", "betrayed", "everybody", "joy", "heartbroken", "amazed"};

// id | speaker | group | how to say it | text. The fourth part is for whoever records the line; the game skips it.
bool Bank::readLines(const char* folder) {
  char path[640]; snprintf(path, sizeof path, "%svoice.txt", folder);
  if (!readFile(path, voiceText)) { note("sound: %s is missing", path); return false; }
  voiceText.push_back(0); char* at = voiceText.data(); Decoder d; int silent = 0;
  while (char* row = nextRow(at)) {
    row = trim(row); if (!*row || *row == '#') continue;
    char* part[5] = {}; int n = 0; part[n++] = row;
    for (char* c = row; *c && n < 5; c++) if (*c == '|') { *c = 0; part[n++] = c + 1; }
    if (n < 4) continue;
    for (int i = 0; i < n; i++) part[i] = trim(part[i]);
    Spoken s; s.line = {part[0], part[1], part[2], part[n - 1], 0};
    if (n == 5) for (const char* w : kLoud) s.loud |= strstr(part[3], w) != nullptr;
    Clip c; snprintf(path, sizeof path, "%svoice/%s.ogg", folder, part[0]);
    if (decode(path, false, d, c)) { s.clip = int(clips.size()); clips.push_back(c); s.line.seconds = c.seconds(); }
    else { int letters = int(strlen(s.line.text)); s.line.seconds = 0.5f + 0.062f * float(letters); silent++; }     // about how long it takes to say
    snprintf(path, sizeof path, "%svisemes/%s.txt", folder, part[0]);
    s.firstKey = int(mouth.size()); readMouth(path, mouth); s.keys = int(mouth.size()) - s.firstKey;
    lines.push_back(s);
  }
  buildHash(lineHash, int(lines.size()), [&](int i) { return lines[size_t(i)].line.id; });
  if (silent) note("sound: %d of %d lines have no recording yet", silent, int(lines.size()));
  return !lines.empty();
}

bool Bank::load(const char* root) {
  clear(); char folder[512]; size_t n = root ? strlen(root) : 0;
  snprintf(folder, sizeof folder, "%s%saudio/", n ? root : "", n && root[n - 1] != '/' ? "/" : "");
  bool a = readSounds(folder), b = readLines(folder); return a && b;
}
void Bank::clear() { for (Clip& c : clips) free(c.memory); *this = Bank(); }
}
