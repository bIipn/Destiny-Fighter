// land <folder>: makes the mountains. Land is pushed up everywhere, rain cuts it down to the river; hard layers stand as cliffs, soft ones lie back as slopes.
// Writes near.land (16 km, a point every 4 m) and wide.land (130 km, a point every 64 m), each with the water that runs through every point (near.flow, wide.flow).
#include <cstring>
#include "land.h"

struct Carve { float talus = 0.80f, cliff = 2.6f, creep = 0.02f, k = 1, m = 0.45f, layers = 1, spring = 4e4f; int turn = 0; };      // talus, cliff: how steep soft and hard rock can stand; spring: how much land it takes to feed a stream
// One step of time. Water finds its way from every point to an outlet (fixed points): pits fill up first. Then each point is cut down toward the one below it.
static void carve(Grid& g, const std::vector<float>& lift, const std::vector<uint8_t>& out, std::vector<float>& area, float dt, const Carve& c) {
  const int n = g.n; const size_t N = size_t(n) * size_t(n); const int di[8] = {1, -1, 0, 0, 1, 1, -1, -1}, dj[8] = {0, 0, 1, -1, 1, -1, 1, -1}; const float dd[8] = {1, 1, 1, 1, 1.41421f, 1.41421f, 1.41421f, 1.41421f};
  float lo = 1e9f, hi = -1e9f; for (float q : g.h) { lo = std::min(lo, q); hi = std::max(hi, q); } const float bin = 0.5f; std::vector<std::vector<uint32_t>> pile(size_t((hi - lo) / bin) + 3); std::vector<uint8_t> seen(N, 0); std::vector<uint32_t> order, rec(N); order.reserve(N); std::vector<float> w = g.h;
  auto slot = [&](float q) { return std::min(pile.size() - 1, size_t(std::max((q - lo) / bin, 0.0f))); };
  for (size_t i = 0; i < N; i++) if (out[i]) { pile[slot(w[i])].push_back(uint32_t(i)); seen[i] = 1; rec[i] = uint32_t(i); }
  for (size_t b = 0; b < pile.size(); b++) for (size_t q = 0; q < pile[b].size(); q++) {
    const uint32_t p = pile[b][q]; order.push_back(p); const int i = int(p % uint32_t(n)), j = int(p / uint32_t(n));
    for (int k = 0; k < 8; k++) { const int a = i + di[k], e = j + dj[k]; if (a < 0 || e < 0 || a >= n || e >= n) continue; const size_t o = size_t(e) * size_t(n) + size_t(a); if (seen[o]) continue; seen[o] = 1; rec[o] = p; w[o] = std::max(w[o], w[p] + 1e-3f); pile[std::max(slot(w[o]), b)].push_back(uint32_t(o)); }
    if (b && pile[b].size() == q + 1) { std::vector<uint32_t>().swap(pile[b]); break; }
  }
  // the steepest way down instead of the way the flood came
  std::vector<uint32_t> rank(N); for (size_t q = 0; q < order.size(); q++) rank[order[q]] = uint32_t(q);
  for (size_t p = 0; p < N; p++) if (!out[p]) { const int i = int(p % size_t(n)), j = int(p / size_t(n)); float best = (w[p] - w[rec[p]]) / 1.41421f; for (int k = 0; k < 8; k++) { const int a = i + di[k], e = j + dj[k]; if (a < 0 || e < 0 || a >= n || e >= n) continue; const size_t o = size_t(e) * size_t(n) + size_t(a); const float s = (w[p] - w[o]) / dd[k] * (0.72f + 0.28f * rnd(int(o), c.turn, 3)); if (s > best && rank[o] < rank[p]) { best = s; rec[p] = uint32_t(o); } } }
  const float unit = g.cell * g.cell; area.assign(N, unit); for (size_t q = order.size(); q-- > 0;) { const uint32_t p = order[q]; if (rec[p] != p) area[rec[p]] += area[p]; }
  for (uint32_t p : order) if (!out[p]) {
    const int i = int(p % uint32_t(n)), j = int(p / uint32_t(n)), a = int(rec[p] % uint32_t(n)), e = int(rec[p] / uint32_t(n)); const float d = g.cell * (a != i && e != j ? 1.41421f : 1.0f), x = g.x0 + float(i) * g.cell, z = g.z0 + float(j) * g.cell, H = c.layers > 0 ? hard(layer(x, g.h[p], z)) * c.layers : 0;
    const float f = c.k * (1.35f - 1.08f * H) * dt * std::pow(std::max(area[p] - c.spring, 0.0f), c.m) / d; float h = (g.h[p] + dt * lift[p] + f * g.h[rec[p]]) / (1 + f); const float steep = lerp(c.talus * (1 + 0.22f * soft(x / (g.cell * 41), z / (g.cell * 41), 8)), c.cliff, H) * d; g.h[p] = std::min(h, g.h[rec[p]] + steep); if (g.h[p] < g.h[rec[p]]) g.h[p] = g.h[rec[p]] + 1e-3f;
  }
  if (c.creep > 0) { std::vector<float> s = g.h; for (int j = 1; j < n - 1; j++) for (int i = 1; i < n - 1; i++) { const size_t p = size_t(j) * size_t(n) + size_t(i); if (!out[p]) g.h[p] += c.creep * (s[p - 1] + s[p + 1] + s[p - size_t(n)] + s[p + size_t(n)] - 4 * s[p]); } }
}
static Grid finer(const Grid& g, int seed, float rough) { Grid f; f.n = g.n * 2; f.cell = g.cell / 2; f.x0 = g.x0; f.z0 = g.z0; f.h.resize(size_t(f.n) * size_t(f.n)); for (int j = 0; j < f.n; j++) for (int i = 0; i < f.n; i++) { const float x = f.x0 + float(i) * f.cell, z = f.z0 + float(j) * f.cell; f.h[size_t(j) * size_t(f.n) + size_t(i)] = g(x, z) + rough * f.cell * soft(x / (f.cell * 3.1f), z / (f.cell * 3.1f), seed); } return f; }

static float toRiver(float x, float z) { float best = 1e18f; const auto& r = river(); for (size_t i = 0; i + 1 < r.size(); i++) { const float ax = r[i].x, az = r[i].z, bx = r[i + 1].x - ax, bz = r[i + 1].z - az, t = sat(((x - ax) * bx + (z - az) * bz) / (bx * bx + bz * bz)), dx = x - ax - bx * t, dz = z - az - bz * t; best = std::min(best, dx * dx + dz * dz); } return std::sqrt(best); }

// Bends a land a little in both directions: takes the straight lines out that a square grid leaves
static void bend(Grid& g, float big, float much, float small, float little, int seed) {
  Grid f = g; rows(g.n, 2, [&](int j) { for (int i = 0; i < g.n; i++) { const float x = g.x0 + float(i) * g.cell, z = g.z0 + float(j) * g.cell; f.h[size_t(j) * size_t(g.n) + size_t(i)] = g(x + much * soft(x / big, z / big, seed) + little * soft(x / small, z / small, seed + 1), z + much * soft(x / big, z / big, seed + 2) + little * soft(x / small, z / small, seed + 3)); } }); g.h.swap(f.h);
}
static void round(Grid& g, const std::vector<uint8_t>& out, float k, int times) { const int n = g.n; for (int t = 0; t < times; t++) { std::vector<float> s = g.h; for (int j = 1; j < n - 1; j++) for (int i = 1; i < n - 1; i++) { const size_t p = size_t(j) * size_t(n) + size_t(i); const float bow = s[p - 1] + s[p + 1] + s[p - size_t(n)] + s[p + size_t(n)] - 4 * s[p]; if (!out[p]) g.h[p] += k * (bow < 0 ? bow : 0.35f * bow); } } }
// The high land before the river came: a tilted plateau in folds. Left (-z) it stands high over the yard, on the right it is lower, far away lower still.
static float before(float x, float z) {
  const float left = smooth(500, -900, z), away = smooth(2600, 9000, x), fold = clouds(x / 2300 + 3, z / 2300, 3, 21), ridge = 1 - std::fabs(soft(x / 2900 + 0.35f * z / 2900, z / 5200, 23)) * 2.2f;
  return lerp(60, 250, left) * lerp(1, 0.55f, away) + 210 * fold + 130 * std::max(ridge, -0.3f) * lerp(0.5f, 1, left) - 60 * away + 16 * clouds(x / 300, z / 300, 3, 25);
}
static void nearLand(const std::string& to, int last) {
  Grid g; g.n = 512; g.cell = 32; g.x0 = -2900; g.z0 = -8192; g.h.assign(size_t(g.n) * size_t(g.n), 0); std::vector<float> area;
  for (int j = 0; j < g.n; j++) for (int i = 0; i < g.n; i++) g.h[size_t(j) * size_t(g.n) + size_t(i)] = before(g.x0 + float(i) * g.cell, g.z0 + float(j) * g.cell);
  const int steps[4] = {60, 22, 10, 4}; const float time[4] = {9.0f, 1.3f, 0.5f, 0.15f};    // how long the water works at each fineness
  for (int level = 0; level < 4; level++) {
    if (level) { bend(g, 900, 14, 210, 7, 70 + level * 5); g = finer(g, 40 + level, 0.10f); }
    std::vector<float> lift(g.h.size(), 0.0f); std::vector<uint8_t> out(g.h.size(), 0);
    rows(g.n, 2, [&](int j) { for (int i = 0; i < g.n; i++) { const float x = g.x0 + float(i) * g.cell, z = g.z0 + float(j) * g.cell, d = toRiver(x, z); const size_t p = size_t(j) * size_t(g.n) + size_t(i); if (d < std::max(g.cell * 0.75f, 46 + 30 * soft(x / 400, z / 400, 33))) { out[p] = 1; g.h[p] = BED; } } });
    Carve c; c.k = 1; c.creep = 0; c.talus = 0.72f; c.cliff = 2.3f; c.spring = 7e4f; for (int s = 0; s < steps[level]; s++) { c.turn = s + level * 100; carve(g, lift, out, area, time[level] / float(steps[level]), c); if (level < 2) round(g, out, 0.05f, 1); } round(g, out, 0.10f, level < 3 ? 2 : 1);
    float lo = 1e9f, hi = -1e9f; for (float q : g.h) { lo = std::min(lo, q); hi = std::max(hi, q); } printf("near, %d points: %.0f to %.0f m, yard %.0f m\n", g.n, double(lo), double(hi), double(g(0, 0))); fflush(stdout); if (level == last) break;
  }
  g.save(to + "/near.land"); g.h = area; g.save(to + "/near.flow");
}
static void wideLand(const std::string& to) {
  Grid g; g.n = 512; g.cell = 256; g.x0 = -12000; g.z0 = -65536; g.h.assign(size_t(g.n) * size_t(g.n), 0); std::vector<float> area;
  for (int j = 0; j < g.n; j++) for (int i = 0; i < g.n; i++) { const float x = g.x0 + float(i) * g.cell, z = g.z0 + float(j) * g.cell; g.h[size_t(j) * size_t(g.n) + size_t(i)] = -300 + 120 * clouds(x / 6000, z / 6000, 4, 6); }
  const int steps[3] = {70, 24, 10}; const float dts[3] = {9, 5, 2.6f};
  for (int level = 0; level < 3; level++) {
    if (level) g = finer(g, 60 + level, 0.06f);
    std::vector<float> lift(g.h.size()); std::vector<uint8_t> out(g.h.size(), 0);
    for (int j = 0; j < g.n; j++) for (int i = 0; i < g.n; i++) {
      const float x = g.x0 + float(i) * g.cell, z = g.z0 + float(j) * g.cell; const size_t p = size_t(j) * size_t(g.n) + size_t(i);
      // foothills, two long ranges in front, and the white one behind them, 36 to 52 km away
      const float wave = 5200 * soft(z / 21000, 0.5f, 71), r1 = std::exp(-std::pow((x - 17500 - wave * 0.5f) / 3600, 2.0f)), r2 = std::exp(-std::pow((x - 27000 + wave * 0.7f) / 4200, 2.0f)), r3 = std::exp(-std::pow((x - 43500 - wave * 0.8f) / 6800, 2.0f)), lumps = 1 + 0.50f * clouds(x / 9000, z / 9000, 3, 77), gap = 1 - 0.55f * std::exp(-std::pow((z - 900) / 3600, 2.0f));
      lift[p] = (3.0f + 15.0f * r1 * gap + 26.0f * r2 * gap + 205 * r3) * lumps; if (i == 0 || j == 0 || i == g.n - 1 || j == g.n - 1) { out[p] = 1; g.h[p] = std::min(g.h[p], -420.0f); }
      if (x > -11000 && x < 62000 && std::fabs(z - 400 - 2600 * std::sin(x / 9000)) < g.cell * 0.7f && x < 33000) { out[p] = 1; g.h[p] = -420 + std::max(x - 12000, 0.0f) * 0.011f; }
    }
    if (level) bend(g, 5200, 340, 1300, 110, 170 + level * 5);
    Carve c; c.layers = 0; c.talus = 1.10f; c.creep = 0.012f; c.k = 0.55f; c.m = 0.40f; c.spring = 1.2e6f; for (int s = 0; s < steps[level]; s++) { c.turn = s + level * 100; carve(g, lift, out, area, dts[level], c); }
    float lo = 1e9f, hi = -1e9f; for (float q : g.h) { lo = std::min(lo, q); hi = std::max(hi, q); } printf("wide, %d points: %.0f to %.0f m\n", g.n, double(lo), double(hi)); fflush(stdout);
  }
  g.save(to + "/wide.land"); g.h = area; g.save(to + "/wide.flow");
}
int main(int argc, char** argv) { const std::string to = argc > 1 ? argv[1] : "."; const int last = argc > 2 ? atoi(argv[2]) : 3; const bool wide = argc < 4 || argv[3][0] == 'w' || argv[3][0] == 'b', close = argc < 4 || argv[3][0] == 'n' || argv[3][0] == 'b'; if (close) nearLand(to, last); if (wide) wideLand(to); return 0; }
