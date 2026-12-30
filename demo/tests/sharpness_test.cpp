// Plays the sharpness control against made-up phones: how sharp and how fast does each one end up?
#include <cstdio>
#include "game/sharpness.h"
using namespace game;
int main() {
  struct Phone { const char* name; float cpu, gpu, film, hz; float wantFps, wantScale; };       // milliseconds for the program, for a full picture, for the film effects; how often the screen changes
  const Phone all[] = {{"new phone", 4, 9, 2, 60, 59, 0.99f}, {"new phone, 120 a second", 4, 9, 2, 120, 59, 0.99f}, {"a little too slow", 5, 17, 3, 60, 54, 0.80f}, {"half as fast as it should be", 6, 30, 4, 60, 50, 0.60f}, {"old", 9, 60, 6, 60, 22, 0.60f}, {"saves its battery: 30 a second", 5, 9, 2, 30, 29, 0.99f}, {"busy program, quick graphics", 24, 8, 2, 60, 29, 0.99f}};
  int bad = 0;
  for (auto& p : all) {
    Sharpness s; float t = 0, fps = 0, scale = 0, low = 1; int n = 0, changes = 0; Rng r(5); float owed = 0;
    while (t < 90) {
      const float work = maxf(p.cpu, p.gpu * s.scale * s.scale + (s.film ? p.film : 0)) * 0.001f * r.range(0.94f, 1.08f), beat = 1 / p.hz; owed += work; float dt = maxf(beat, ceilf(work / beat - 0.02f) * beat); if (work < beat) owed = 0;
      t += dt; if (s.step(dt)) changes++; if (t > 45) { fps += 1 / dt; scale += s.scale; low = minf(low, s.scale); n++; } }
    fps /= float(n); scale /= float(n); const bool ok = fps >= p.wantFps && scale >= p.wantScale - 0.01f; bad += !ok; printf("%-32s %5.1f a second, %3.0f%% sharp (least %3.0f%%), film %s, %d changes%s\n", p.name, double(fps), double(scale * 100), double(low * 100), s.film ? "on " : "off", changes, ok ? "" : "   <<< not good enough");
  }
  printf(bad ? "%d phones not good enough\n" : "all good\n", bad); return bad != 0;
}
