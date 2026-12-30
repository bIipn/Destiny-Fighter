// Mouth shapes for a line being spoken. Each line has a small text file, visemes/<id>.txt:
//   <seconds> <shape> <strength 0 to 1>
// A shape lasts until the next row. Shapes are the last part of the names below: Sil PP FF TH DD KK CH SS nn RR aa E I O U
#include "audio/bank.h"
#include <cstdlib>

namespace aud {
const char* const kVisemes[15] = {"AA_VI_00_Sil", "AA_VI_01_PP", "AA_VI_02_FF", "AA_VI_03_TH", "AA_VI_04_DD", "AA_VI_05_KK", "AA_VI_06_CH", "AA_VI_07_SS",
                                  "AA_VI_08_nn", "AA_VI_09_RR", "AA_VI_10_aa", "AA_VI_11_E", "AA_VI_12_I", "AA_VI_13_O", "AA_VI_14_U"};

bool readMouth(const char* path, std::vector<MouthKey>& out) {
  std::vector<char> text; if (!readFile(path, text)) return false;
  text.push_back(0);
  for (char* row = text.data(); row && *row;) {
    char* end = strchr(row, '\n'); if (end) *end = 0;
    char* p = row; float t = strtof(row, &p);
    if (p != row && *row != '#') {
      while (*p == ' ') p++;
      char* name = p; while (*p && *p != ' ' && *p != '\r') p++;
      bool more = *p == ' '; *p = 0; float strength = more ? strtof(p + 1, nullptr) : 1;
      for (int i = 0; i < 15; i++) if (!strcmp(kVisemes[i] + 9, name)) { out.push_back({t, u8(i), sat(strength)}); break; }
    }
    row = end ? end + 1 : nullptr;
  }
  return true;
}

// Real lips never switch: they are always on the way from one shape to the next. Each change is spread over the time around it.
void mouthAt(const MouthKey* k, int count, float t, float* w) {
  for (int i = 0; i < 15; i++) w[i] = 0;
  if (count <= 0 || t < 0) return;
  int lo = 0, hi = count; while (hi - lo > 1) { int m = (lo + hi) / 2; if (k[m].t <= t) lo = m; else hi = m; }
  auto half = [&](int i) {                                          // half the time taken by the change at the start of key i
    float before = i > 0 ? k[i].t - k[i - 1].t : 0.12f, after = i + 1 < count ? k[i + 1].t - k[i].t : 0.12f;
    return clampf(0.45f * minf(before, after), 0.012f, 0.055f);
  };
  auto add = [&](int i, float share) { if (i >= 0 && i < count && k[i].shape) w[k[i].shape] += k[i].weight * share; else if (i >= 0 && i < count) w[0] += share; };
  float in = lo > 0 || t >= k[0].t ? smoothstepf(k[lo].t - half(lo), k[lo].t + half(lo), t) : 0;
  float out = lo + 1 < count ? smoothstepf(k[lo + 1].t - half(lo + 1), k[lo + 1].t + half(lo + 1), t) : 0;
  add(lo - 1, 1 - in); add(lo, in * (1 - out)); add(lo + 1, out);
}
}
