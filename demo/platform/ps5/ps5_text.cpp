// SPDX-License-Identifier: GPL-3.0-or-later
#include "ps5_text.h"
#include <cstdarg>
#include <cstdio>
#include "ps5_font.h"
#include "ps5_log.h"
#include "stb/stb_image.h"

namespace ps5 {
bool Canvas::ready() { if (px.empty()) { px.reserve(size_t(W) * H); if (px.capacity() < size_t(W) * H) return false; px.resize(size_t(W) * H, BLACK); } return true; }
void Canvas::clear(u32 color) { if (ready()) for (u32& p : px) p = color; }
void Canvas::rect(int x, int y, int w, int h, u32 color) {
  int x1 = x + w > W ? W : x + w, y1 = y + h > H ? H : y + h; if (x < 0) x = 0; if (y < 0) y = 0;
  for (int j = y; j < y1; j++) for (int i = x; i < x1; i++) px[size_t(j) * W + size_t(i)] = color;
}
int Canvas::text(int x, int y, const char* s, u32 color, bool big) {
  const int gw = big ? 16 : 12, gh = big ? 32 : 24;
  for (; *s && *s != '\n'; s++, x += gw) {
    int k = u8(*s) < 32 || u8(*s) > 126 ? '?' - 32 : *s - 32; const uint16_t* rows = big ? kFont16x32[k] : kFont12x24[k];
    if (x < 0 || y < 0 || x + gw > W || y + gh > H) continue;
    for (int j = 0; j < gh; j++) for (int i = 0; i < gw; i++) if (rows[j] & (0x8000 >> i)) px[size_t(y + j) * W + size_t(x + i)] = color;
  }
  return x;
}
int Canvas::textf(int x, int y, u32 color, bool big, const char* fmt, ...) { char s[256]; va_list a; va_start(a, fmt); vsnprintf(s, sizeof s, fmt, a); va_end(a); return text(x, y, s, color, big); }

int Canvas::paragraph(int x, int y, int right, int bottom, const char* s, u32 color, bool big) {
  const int gw = big ? 16 : 12, gh = big ? 36 : 27, room = (right - x) / gw; char line[200];
  while (*s && y + gh <= bottom) {
    int n = 0, space = -1; while (s[n] && s[n] != '\n' && n < room && n < int(sizeof line) - 1) { if (s[n] == ' ') space = n; n++; }
    if (s[n] && s[n] != '\n' && space > 0) n = space;                      // break at a space when the line is too long
    memcpy(line, s, size_t(n)); line[n] = 0; text(x, y, line, color, big); y += gh; s += n; while (*s == ' ') s++; if (*s == '\n') s++;
  }
  return y;
}

bool loadBackdrop(Canvas& c, const char* jpg) {
  int w = 0, h = 0, n = 0; stbi_uc* px = stbi_load(jpg, &w, &h, &n, 4); if (!px) return false;
  bool fits = w == c.W && h == c.H && c.ready(); if (fits) memcpy(c.px.data(), px, c.px.size() * 4);
  stbi_image_free(px); return fits;
}

namespace {
void lay(Canvas& c, const Canvas& backdrop) { if (backdrop.px.empty()) c.clear(); else c.px = backdrop.px; }
void line(Canvas& c, float done) { if (done < 0) return; const int w = c.W - 2 * c.LEFT, at = c.H - c.TOP - 4; c.rect(c.LEFT, at, w, 4, rgb(40, 38, 34)); c.rect(c.LEFT, at, int(float(w) * minf(done, 1)), 4, AMBER); }
void step(Canvas& c, int i, int y) {
  static const char* const mark[] = {"[    ]", "[ .. ]", "[ ok ]", "[ !! ]", "[FAIL]"}; static const u32 color[] = {DIM, AMBER, GREEN, AMBER, RED}; const Step& s = steps()[i];
  c.text(c.LEFT, y, mark[s.state], color[s.state]); c.textf(c.LEFT + 96, y, s.state == WAITING ? DIM : GREY, false, "%2d %s", i + 1, s.name);
  if (s.state > RUNNING) c.textf(c.LEFT + 480, y, DIM, false, "%8.1f ms", double(s.ms));
  c.text(c.LEFT + 640, y, s.note, s.state == FAILED ? RED : s.state == WARNING ? AMBER : GREY);
}
}

void drawChecklist(Canvas& c, const char* title, const Canvas& backdrop, float done) {
  if (!c.ready()) return;
  lay(c, backdrop); int y = c.TOP;
  if (!backdrop.px.empty()) for (int j = 0; j < 560; j++) {                // the upper half carries the text, so it is made darker
    const u32 k = u32(256 * (0.45f + 0.55f * smoothstepf(440, 560, float(j)))); for (u32 *p = &c.px[size_t(j) * c.W], *e = p + c.W; p < e; p++) *p = rgb((*p & 255) * k >> 8, (*p >> 8 & 255) * k >> 8, (*p >> 16 & 255) * k >> 8);
  }
  c.text(c.LEFT, y, title, WHITE); y += 38;
  for (int i = 0; i < S_COUNT; i++, y += 28) step(c, i, y);
  line(c, done);
}

void drawQuiet(Canvas& c, const Canvas& backdrop, float done) {
  if (!c.ready()) return;
  lay(c, backdrop); int y = c.TOP; for (int i = 0; i < S_COUNT; i++) if (steps()[i].state >= WARNING) { step(c, i, y); y += 28; }
  line(c, done);
}

void drawReport(Canvas& c, const char* title, const char* message, const char* log, const char* footer) {
  if (!c.ready()) return;
  c.clear(); int y = c.TOP; c.text(c.LEFT, y, title, AMBER, true); y += 48; y = c.paragraph(c.LEFT, y, c.W - c.LEFT, c.H / 2, message, WHITE, true) + 16;
  const int bottom = c.H - c.TOP - 40; c.rect(c.LEFT, y, c.W - 2 * c.LEFT, 2, DIM); y += 14;
  // Only the last lines that fit, newest at the bottom, long lines cut: easy to read in a photo.
  int room = (bottom - y) / 26, lines = 0; const char* end = log + strlen(log); while (end > log && end[-1] == '\n') end--;
  const char* p = end; while (p > log && lines < room) { p--; if (*p == '\n' && ++lines == room) { p++; break; } }
  for (; p < end && y + 24 <= bottom; y += 26) {
    const char* e = static_cast<const char*>(memchr(p, '\n', size_t(end - p))); if (!e) e = end; char line[145]; size_t n = size_t(e - p) < sizeof line - 1 ? size_t(e - p) : sizeof line - 1;
    memcpy(line, p, n); line[n] = 0; bool bad = strstr(line, "FAILED") || strstr(line, "FATAL") || strstr(line, "CRASH") || strstr(line, "error"); c.text(c.LEFT, y, line, bad ? RED : GREY); p = e + 1;
  }
  if (footer) c.text(c.LEFT, c.H - c.TOP - 28, footer, AMBER);
}
}
