// Turns a 3840x2160 picture into the only kind of file the PS5's home screen takes for its backgrounds: DDS, compressed as BC7.
//   picture_to_dds <picture.png or .jpg> <pic0.dds>
// Every 4x4 pixels become two colours and sixteen steps between them (BC7 "mode 6"), which suits soft dark pictures best.
// SPDX-License-Identifier: GPL-3.0-or-later
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <vector>
#include "stb/stb_image.h"

namespace {
constexpr int W = 3840, H = 2160, STEPS[16] = {0, 4, 9, 13, 17, 21, 26, 30, 34, 38, 43, 47, 51, 55, 60, 64};
struct Block { int end[2][3]; uint8_t step[16]; long error; };             // the ends are 0..127; the lowest bit of each colour is always 1, which also makes the picture fully solid

int between(int a, int b, int step) { return ((64 - STEPS[step]) * (a * 2 + 1) + STEPS[step] * (b * 2 + 1) + 32) >> 6; }

void choose(Block& b, const uint8_t (*px)[3]) {                            // the best step for every pixel, and how wrong the block is
  int shade[16][3]; for (int s = 0; s < 16; s++) for (int c = 0; c < 3; c++) shade[s][c] = between(b.end[0][c], b.end[1][c], s);
  b.error = 0;
  for (int i = 0; i < 16; i++) {
    long best = 1L << 40; for (int s = 0; s < 16; s++) { long e = 0; for (int c = 0; c < 3; c++) { long d = shade[s][c] - px[i][c]; e += d * d; } if (e < best) { best = e; b.step[i] = uint8_t(s); } } b.error += best;
  }
}

Block encode(const uint8_t (*px)[3]) {
  float mid[3] = {}, axis[3] = {1, 1, 1}, spread[3][3] = {}; for (int i = 0; i < 16; i++) for (int c = 0; c < 3; c++) mid[c] += px[i][c] / 16.0f;
  for (int i = 0; i < 16; i++) for (int a = 0; a < 3; a++) for (int c = 0; c < 3; c++) spread[a][c] += (px[i][a] - mid[a]) * (px[i][c] - mid[c]);
  for (int k = 0; k < 8; k++) { float n[3] = {}, l = 1e-6f; for (int a = 0; a < 3; a++) for (int c = 0; c < 3; c++) n[a] += spread[a][c] * axis[c]; for (float v : n) l += v * v; l = sqrtf(l); if (l < 1e-2f) break; for (int a = 0; a < 3; a++) axis[a] = n[a] / l; }   // the direction in which the colours vary most
  float lo = 1e9f, hi = -1e9f, len = axis[0] * axis[0] + axis[1] * axis[1] + axis[2] * axis[2]; for (int i = 0; i < 16; i++) { float t = 0; for (int c = 0; c < 3; c++) t += (px[i][c] - mid[c]) * axis[c]; t /= len; lo = std::min(lo, t); hi = std::max(hi, t); }
  auto fit = [](float v) { return std::clamp(int(lrintf((v - 1) / 2)), 0, 127); };
  Block best; for (int c = 0; c < 3; c++) { best.end[0][c] = fit(mid[c] + axis[c] * lo); best.end[1][c] = fit(mid[c] + axis[c] * hi); } choose(best, px);
  for (int round = 0; round < 2 && best.error; round++) {                  // the ends that suit the chosen steps best
    float aa = 0, ab = 0, bb = 0, ax[3] = {}, bx[3] = {}; for (int i = 0; i < 16; i++) { float t = float(STEPS[best.step[i]]) / 64, s = 1 - t; aa += s * s; ab += s * t; bb += t * t; for (int c = 0; c < 3; c++) { ax[c] += s * px[i][c]; bx[c] += t * px[i][c]; } }
    float det = aa * bb - ab * ab; if (fabsf(det) < 1e-4f) break;
    Block b; for (int c = 0; c < 3; c++) { b.end[0][c] = fit((ax[c] * bb - bx[c] * ab) / det); b.end[1][c] = fit((bx[c] * aa - ax[c] * ab) / det); } choose(b, px); if (b.error < best.error) best = b; else break;
  }
  for (bool better = true; better && best.error > 8;) {                    // then feel around, one step at a time
    better = false; for (int e = 0; e < 2; e++) for (int c = 0; c < 3; c++) for (int d = -1; d <= 1; d += 2) { Block b = best; b.end[e][c] += d; if (b.end[e][c] < 0 || b.end[e][c] > 127) continue; choose(b, px); if (b.error < best.error) { best = b; better = true; } }
  }
  if (best.step[0] > 7) { std::swap(best.end[0], best.end[1]); for (uint8_t& s : best.step) s = uint8_t(15 - s); }                                                                    // the format wants the first step below 8
  return best;
}

struct Bits { uint8_t* out; int at = 0; void put(int v, int n) { for (int i = 0; i < n; i++, at++) if (v >> i & 1) out[at / 8] |= uint8_t(1 << (at % 8)); } };
void write(const Block& b, uint8_t* out) {
  Bits w{out}; w.put(64, 7); for (int c = 0; c < 3; c++) { w.put(b.end[0][c], 7); w.put(b.end[1][c], 7); } w.put(127, 7); w.put(127, 7); w.put(3, 2); w.put(b.step[0], 3); for (int i = 1; i < 16; i++) w.put(b.step[i], 4);
}
}

int main(int argc, char** argv) {
  int w = 0, h = 0, n = 0; uint8_t* px = argc == 3 ? stbi_load(argv[1], &w, &h, &n, 3) : nullptr; if (!px || w != W || h != H) { fprintf(stderr, "picture_to_dds <a 3840x2160 picture> <file.dds>\n"); return 1; }
  std::vector<uint8_t> file(148 + W * H, 0); const uint32_t head[] = {0x20534444, 124, 0xA1007, H, W, W * H, 0, 1}, format[] = {32, 4, 0x30315844}, tail[] = {98, 3, 0, 1, 0}, caps = 0x1000;
  memcpy(&file[0], head, sizeof head); memcpy(&file[76], format, sizeof format); memcpy(&file[108], &caps, 4); memcpy(&file[128], tail, sizeof tail);
  double error = 0; for (int y = 0; y < H; y += 4) for (int x = 0; x < W; x += 4) { uint8_t block[16][3]; for (int i = 0; i < 16; i++) memcpy(block[i], px + ((y + i / 4) * W + x + i % 4) * 3, 3); Block b = encode(block); error += double(b.error); write(b, &file[148 + size_t(y / 4 * (W / 4) + x / 4) * 16]); }
  FILE* f = fopen(argv[2], "wb"); bool ok = f && fwrite(file.data(), 1, file.size(), f) == file.size(); if (f) ok = !fclose(f) && ok; printf("%s: %.1f dB\n", argv[2], 10 * log10(255.0 * 255.0 / (error / (3.0 * W * H) + 1e-9))); return ok ? 0 : 1;
}
