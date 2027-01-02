// What the two programs of the distance share: soft noise, and how the land is laid out. Metres; x and z as in the game, height 0 is the yard.
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <string>
#include <thread>
#include <vector>

inline float sat(float x) { return x < 0 ? 0 : x > 1 ? 1 : x; }
inline float lerp(float a, float b, float t) { return a + (b - a) * t; }
inline float smooth(float a, float b, float x) { float t = sat((x - a) / (b - a)); return t * t * (3 - 2 * t); }
struct V { float x = 0, y = 0, z = 0; };
inline V operator+(V a, V b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; }
inline V operator-(V a, V b) { return {a.x - b.x, a.y - b.y, a.z - b.z}; }
inline V operator*(V a, float k) { return {a.x * k, a.y * k, a.z * k}; }
inline V operator*(V a, V b) { return {a.x * b.x, a.y * b.y, a.z * b.z}; }
inline float dot(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
inline V norm(V a) { return a * (1 / std::sqrt(std::max(dot(a, a), 1e-20f))); }
inline V mix(V a, V b, float t) { return a + (b - a) * t; }

inline uint32_t hash(int x, int y, int s) { uint32_t h = uint32_t(x) * 374761393u + uint32_t(y) * 668265263u + uint32_t(s) * 2147483647u; h = (h ^ (h >> 13)) * 1274126177u; h ^= h >> 16; h *= 2246822519u; return h ^ (h >> 13); }
inline float rnd(int x, int y, int s) { return float(hash(x, y, s) & 0xffffff) / 16777216.0f; }
// Soft hills between -1 and 1
inline float soft(float x, float y, int s) {
  const float fx = std::floor(x), fy = std::floor(y); const int i = int(fx), j = int(fy); const float u = x - fx, v = y - fy, a = u * u * u * (u * (u * 6 - 15) + 10), b = v * v * v * (v * (v * 6 - 15) + 10);
  auto g = [&](int p, int q, float dx, float dy) { const float t = rnd(p, q, s) * 6.2831853f; return std::cos(t) * dx + std::sin(t) * dy; };
  return 1.5f * lerp(lerp(g(i, j, u, v), g(i + 1, j, u - 1, v), a), lerp(g(i, j + 1, u, v - 1), g(i + 1, j + 1, u - 1, v - 1), a), b);
}
inline float clouds(float x, float y, int octaves, int s, float gain = 0.5f) { float sum = 0, a = 1, all = 0; for (int i = 0; i < octaves; i++) { sum += a * soft(x, y, s + i * 17); all += a; a *= gain; const float X = x * 1.62f - y * 1.18f + 7.3f, Y = x * 1.18f + y * 1.62f + 3.1f; x = X; y = Y; } return sum / all; }

// The river: a wide bow round the foot of our mountain, then away toward +X in bends, so that one spur after the other steps into the view.
struct P2 { float x, z; };
inline const std::vector<P2>& river() {
  static std::vector<P2> fine; if (!fine.empty()) return fine;
  const std::vector<P2> p = {{-9000, 5200}, {-4200, 3300}, {-1700, 2300}, {-500, 1650}, {300, 1050}, {760, 420}, {1150, -160}, {1750, -300}, {2400, 180}, {3000, 480}, {3750, 220}, {4500, -260}, {5400, -330}, {6300, 120}, {7200, 420}, {8300, 150}, {9500, -420}, {11000, -300}, {13500, 350}, {17000, 200}};
  for (size_t i = 1; i + 2 < p.size(); i++) for (int k = 0; k < 40; k++) { const float t = float(k) / 40, a = ((-t + 2) * t - 1) * t / 2, b = ((3 * t - 5) * t * t + 2) / 2, c = ((-3 * t + 4) * t + 1) * t / 2, d = (t - 1) * t * t / 2; fine.push_back({p[i - 1].x * a + p[i].x * b + p[i + 1].x * c + p[i + 2].x * d, p[i - 1].z * a + p[i].z * b + p[i + 1].z * c + p[i + 2].z * d}); }
  return fine;
}
constexpr float BED = -520, WATER = -438;                        // the river's bed, and the level of the lake behind the dam
// Where a height lies in the pile of rock layers: they lean a little, and they are not quite even
inline float layer(float x, float h, float z) { return h + 0.055f * x - 0.085f * z + 26 * soft(x / 1900, z / 1900, 91) + 7 * soft(x / 420, z / 420, 92); }
// 0: soft marl, 1: hard limestone that stands as a cliff. Beds of very different thickness, from the river up: marl, limestone, marl, limestone ...
inline float hard(float s) {
  static const float bed[12] = {70, 90, 52, 17, 84, 52, 40, 118, 60, 22, 48, 62}; float f = s + 560; f -= 715 * std::floor(f / 715);
  for (int k = 0; k < 12; k++) { if (f < bed[k]) return k & 1 ? std::min(smooth(0, 5, f), 1 - smooth(bed[k] - 4, bed[k], f)) : 0; f -= bed[k]; } return 0;
}

struct Grid {
  int n = 0; float cell = 1, x0 = 0, z0 = 0; std::vector<float> h;
  float at(int i, int j) const { i = i < 0 ? 0 : i >= n ? n - 1 : i; j = j < 0 ? 0 : j >= n ? n - 1 : j; return h[size_t(j) * size_t(n) + size_t(i)]; }
  float flat(float x, float z) const { const float u = (x - x0) / cell, v = (z - z0) / cell, fu = std::floor(u), fv = std::floor(v); const int i = int(fu), j = int(fv); const float a = u - fu, b = v - fv; return lerp(lerp(at(i, j), at(i + 1, j), a), lerp(at(i, j + 1), at(i + 1, j + 1), a), b); }
  // smooth between the points, so that no facets show
  float operator()(float x, float z) const {
    const float u = (x - x0) / cell, v = (z - z0) / cell, fu = std::floor(u), fv = std::floor(v); const int i = int(fu), j = int(fv); const float a = u - fu, b = v - fv; float r[4];
    auto cub = [](float p0, float p1, float p2, float p3, float t) { return p1 + 0.5f * t * (p2 - p0 + t * (2 * p0 - 5 * p1 + 4 * p2 - p3 + t * (3 * (p1 - p2) + p3 - p0))); };
    for (int k = 0; k < 4; k++) r[k] = cub(at(i - 1, j + k - 1), at(i, j + k - 1), at(i + 1, j + k - 1), at(i + 2, j + k - 1), a); return cub(r[0], r[1], r[2], r[3], b);
  }
  bool inside(float x, float z, float edge = 0) const { const float u = (x - x0) / cell, v = (z - z0) / cell; return u > 2 + edge && v > 2 + edge && u < float(n) - 3 - edge && v < float(n) - 3 - edge; }
  bool save(const std::string& p) const { FILE* f = fopen(p.c_str(), "wb"); if (!f) return false; fwrite(&n, 4, 1, f); fwrite(&cell, 4, 3, f); fwrite(h.data(), 4, h.size(), f); fclose(f); return true; }
  bool load(const std::string& p) { FILE* f = fopen(p.c_str(), "rb"); if (!f) return false; bool ok = fread(&n, 4, 1, f) == 1 && fread(&cell, 4, 3, f) == 3; if (ok) { h.resize(size_t(n) * size_t(n)); ok = fread(h.data(), 4, h.size(), f) == h.size(); } fclose(f); return ok; }
};
template <class F> void rows(int n, int threads, F f) { std::vector<std::thread> t; for (int k = 0; k < threads; k++) t.emplace_back([=] { for (int j = k; j < n; j += threads) f(j); }); for (auto& q : t) q.join(); }
