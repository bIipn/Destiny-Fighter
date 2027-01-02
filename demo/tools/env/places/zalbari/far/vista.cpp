// vista <folder with the land> <folder for the pictures> [px per degree=20.48] [samples=3] [only=layer]
// Paints the view from the yard: the land of land.cpp with its trees, terraces, road, hamlet and lake, in the true light and air of three hours.
// The view is cut into layers by distance. Each is one strip right round the yard; layer N starts behind layer N-1, so nothing is missing when they shift against each other.
// Writes <layer>_<hour>.raw (float red green blue, row 0 on top) and <layer>.edge (for every column: how high the layer reaches, in degrees). views.txt tells sizes and angles,
// lights.txt the windows of the hamlet that are lit at night, road.txt the road as it is seen (both in degrees).
#include <cstdlib>
#include <cstring>
#include <queue>
#include "land.h"

constexpr float DEG = 0.01745329f, EYE = 1.5f;
struct Hour { const char* name; V sun, sunCol, top, horizon, ground, sky; float air, low; V shade, warm; float warmFrom, warmTo; };   // sky: what falls into the shade; air, low: haze per kilometre, and what lies in the gorge; shade, warm: colour of near and of far haze
static const Hour HOURS[3] = {
  {"night", {-0.46f, 0.50f, 0.62f}, {0.050f, 0.066f, 0.100f}, {0.0036f, 0.0052f, 0.0110f}, {0.0120f, 0.0150f, 0.0230f}, {0.20f, 0.20f, 0.20f}, {0.0060f, 0.0084f, 0.0140f}, 0.017f, 0.16f, {0.0085f, 0.0115f, 0.0190f}, {0.0120f, 0.0150f, 0.0230f}, 3000, 20000},
  {"sunset", {0.27f, 0.165f, 0.94f}, {4.1f, 1.95f, 0.72f}, {0.085f, 0.17f, 0.42f}, {0.92f, 0.60f, 0.40f}, {0.34f, 0.29f, 0.22f}, {0.235f, 0.300f, 0.440f}, 0.017f, 0.13f, {0.235f, 0.275f, 0.385f}, {0.86f, 0.56f, 0.40f}, 3500, 22000},
  {"day", {0.30f, 0.66f, -0.69f}, {3.1f, 2.9f, 2.55f}, {0.11f, 0.26f, 0.62f}, {0.60f, 0.74f, 0.92f}, {0.34f, 0.29f, 0.22f}, {0.36f, 0.50f, 0.74f}, 0.019f, 0.11f, {0.44f, 0.58f, 0.80f}, {0.60f, 0.74f, 0.92f}, 3000, 24000}};
struct Layer { const char* name; float from, to, a0, a1, e0, e1; };
static const Layer LAYERS[] = {{"near", 420, 2100, -130, 130, -13, 17.5f}, {"mid", 2100, 6500, -130, 130, -10.5f, 11.0f}, {"far", 6500, 95000, -130, 130, -3, 10.5f}};

static Grid nearG, wideG, nearF; static std::vector<float> shadowN[3], shadowW[3], openN, openW; static int SS = 3; static float PX = 20.48f;
struct Box { float x, z, w, d, h, turn, y; int id; }; static std::vector<Box> houses; struct Way { P2 a, b; float ya, yb; }; static std::vector<Way> road;
struct Cells { static constexpr int N = 128; static constexpr float S = 64, X = -2000, Z = -4096; std::vector<std::vector<int>> in = std::vector<std::vector<int>>(size_t(N) * size_t(N)); static int of(float q, float o) { return std::clamp(int((q - o) / S), 0, N - 1); } void put(int id, float x0, float z0, float x1, float z1) { for (int j = of(z0, Z); j <= of(z1, Z); j++) for (int i = of(x0, X); i <= of(x1, X); i++) in[size_t(j * N + i)].push_back(id); } const std::vector<int>& at(float x, float z) const { return in[size_t(of(z, Z) * N + of(x, X))]; } }; static Cells houseAt, roadAt;   // which houses and which pieces of road lie in every square of 64 m

// our own mountain: the yard stands on its shoulder
static float raiseNear(float x, float z) { static float up = -1e9f; if (up < -1e8f) up = -6 - nearG(0, 0); return up * std::exp(-(x * x + z * z) / (620.0f * 620.0f)); }
static float land(float x, float z) { const float e = std::min({x - nearG.x0, z - nearG.z0, nearG.x0 + float(nearG.n) * nearG.cell - x, nearG.z0 + float(nearG.n) * nearG.cell - z}), t = smooth(60, 1500, e); if (t <= 0) return wideG(x, z); const float h = nearG(x, z) + raiseNear(x, z); return t >= 1 ? h : lerp(wideG(x, z), h, t); }
static float slopeAt(float x, float z, float s) { const float a = land(x + s, z) - land(x - s, z), b = land(x, z + s) - land(x, z - s); return std::sqrt(a * a + b * b) / (2 * s); }

struct Cover { float field = 0, trees = 0, grass = 0; };                 // what grows here, by the lie of the land. Kept on a grid of 16 m
static Grid field, woods, steepN, steepW;
static float steepAt(float x, float z) { return (nearG.inside(x, z, 20) ? steepN : steepW).flat(x, z); }
// Woods: in hollows, where water gathers, and on the slopes that look north (toward -X, toward us)
static float woodsBy(float x, float z, float h, float s, float more) { return sat(0.10f + more + 0.85f * clouds(x / 420, z / 420, 3, 300) + 0.34f * clouds(x / 75, z / 75, 3, 310)) * (1 - smooth(0.62f, 1.05f, s)) * (1 - 0.85f * smooth(300, 760, h)) * smooth(WATER + 3, WATER + 12, h); }
static float woodsAt(float x, float z, float h) { return nearG.inside(x, z, 20) ? woods.flat(x, z) : woodsBy(x, z, h, steepAt(x, z), 0.30f * (wideG.flat(x + 60, z) - wideG.flat(x - 60, z)) / 60); }
static void plant() {
  steepW = wideG; rows(wideG.n, 3, [&](int j) { for (int i = 0; i < wideG.n; i++) steepW.h[size_t(j) * size_t(wideG.n) + size_t(i)] = std::hypot(wideG.at(i + 1, j) - wideG.at(i - 1, j), wideG.at(i, j + 1) - wideG.at(i, j - 1)) / (2 * wideG.cell); });
  for (Grid* g : {&field, &woods, &steepN}) { g->n = nearG.n * int(nearG.cell) / 16; g->cell = 16; g->x0 = nearG.x0; g->z0 = nearG.z0; g->h.assign(size_t(g->n) * size_t(g->n), 0); }
  rows(field.n, 3, [&](int j) { for (int i = 0; i < field.n; i++) {
    const float x = field.x0 + float(i) * 16, z = field.z0 + float(j) * 16, h = land(x, z), s = slopeAt(x, z, 24), wet = std::log(std::max(nearF.flat(x, z), 1.0f) / 2000.0f), hollow = (land(x + 60, z) + land(x - 60, z) + land(x, z + 60) + land(x, z - 60)) / 4 - h; const size_t p = size_t(j) * size_t(field.n) + size_t(i);
    const float patch = clouds(x / 420, z / 420, 3, 300); steepN.h[p] = s;
    field.h[p] = smooth(0.14f, 0.24f, s) * (1 - smooth(0.62f, 0.80f, s)) * (1 - smooth(20, 130, h)) * smooth(WATER + 14, WATER + 40, h) * smooth(-0.10f, 0.12f, patch);
    const float shade = (land(x - 20, z) - land(x + 20, z)) / 40;       // above 0: it looks south
    woods.h[p] = woodsBy(x, z, h, s, 0.026f * hollow + 0.07f * wet - 0.60f * shade);
  } });
}
struct Tree { float h = 0, x = 0, z = 0, r = 1; int id = 0; };            // crown height over the ground at a point
static Tree treeAt(float x, float z, float cell, float density, float size) {
  Tree best; const float u = x / cell, v = z / cell; const int i = int(std::floor(u)), j = int(std::floor(v));
  for (int b = -1; b <= 1; b++) for (int a = -1; a <= 1; a++) { const int p = i + a, q = j + b; if (rnd(p, q, 41) > density) continue; const float cx = (float(p) + 0.15f + 0.7f * rnd(p, q, 42)) * cell, cz = (float(q) + 0.15f + 0.7f * rnd(p, q, 43)) * cell, r = size * (0.55f + 0.75f * rnd(p, q, 44)), dx = x - cx, dz = z - cz, d2 = (dx * dx + dz * dz) / (r * r); if (d2 >= 1) continue;
    const float tall = r * (1.35f + 0.9f * rnd(p, q, 45)), h = tall * (0.30f + 0.70f * std::sqrt(1 - d2)) * (1 + 0.16f * soft(x * 1.3f, z * 1.3f, 46)); if (h > best.h) { best.h = h; best.x = cx; best.z = cz; best.r = r; best.id = int(hash(p, q, 47) & 1023); } }
  return best;
}
// Ridges with gullies between them, 0 to 1: what rain and frost make of a high mountain
static float ridges(float x, float z, int octaves, int s) { float sum = 0, a = 1, all = 0, w = 1; for (int i = 0; i < octaves; i++) { float q = 1 - std::fabs(soft(x, z, s + i * 17)); q *= q; sum += a * q * w; all += a; w = sat(q * 1.5f); a *= 0.55f; const float X = x * 1.66f - z * 1.15f + 3.7f, Z = x * 1.15f + z * 1.66f + 9.1f; x = X; z = Z; } return sum / all; }
enum { GROUND, ROCK, WALL, TREE, ROAD, HOUSE, ROOF, LAKE };
static float bedOf(float x, float s, float z) { return s / 11.5f + 0.9f * soft(x / 260, z / 260, 404) + 0.45f * soft(x / 66, z / 66, 405); }      // counts the beds of rock, each about a storey or two thick
struct Top { float h = 0, base = 0, stratum = 0, hardness = 0, fieldK = 0, riser = 0; int kind = GROUND, id = 0; Tree tree; };
static float roadSide(float x, float z, float& y) { float best = 1e9f; for (int i : roadAt.at(x, z)) { const Way& w = road[size_t(i)]; const float bx = w.b.x - w.a.x, bz = w.b.z - w.a.z, t = sat(((x - w.a.x) * bx + (z - w.a.z) * bz) / (bx * bx + bz * bz + 1e-6f)), dx = x - w.a.x - bx * t, dz = z - w.a.z - bz * t, d = std::sqrt(dx * dx + dz * dz); if (d < best) { best = d; y = lerp(w.ya, w.yb, t); } } return best; }
// The land with everything on it. r: how far away we look, so that far things are not worked out finer than they are seen
static Top top(float x, float z, float r) {
  Top t; float h = land(x, z); t.base = h; if (r > 6500 && x > 9000) { const float k = smooth(-400, 420, h) * smooth(9000, 12500, x), warp = 420 * soft(x / 1900, z / 1900, 399), wrap = 420 * soft(x / 1900, z / 1900, 398); h += k * (r < 32000 ? 620 * (ridges((x + warp) / 1250, (z + wrap) / 1250, 6, 401) - 0.40f) : 640 * (ridges((x + warp) / 3100, (z + wrap) / 3100, 6, 405) - 0.42f)); } if (r > 12000) { t.h = h; return t; }
  if (x < 9000) { const float st = smooth(0.30f, 0.80f, steepAt(x, z)), high = smooth(150, 700, h); if (st > 0 || high > 0) h += st * 15 * (ridges(x / 120, z / 120, 3, 430) - 0.42f) + high * 260 * (ridges(x / 1150, z / 1150, 5, 431) - 0.56f); }
  const float s = layer(x, h, z); t.stratum = s; t.hardness = hard(s);
  if (r < 7000) { const float rough = 1 - 0.6f * smooth(2500, 7000, r); h += rough * (3.2f * clouds(x / 62, z / 62, 3, 402) + 2.6f * t.hardness * clouds(x / 17, z / 17, 3, 403)); // ledges: hard beds a few metres thick stick out
    const float bed = bedOf(x, s, z), f = bed - std::floor(bed), q = rnd(int(std::floor(bed)), 9, 406); h += rough * (0.3f + 3.0f * q * q * t.hardness) * (smooth(0.0f, 0.18f, f) - f); }
  if (h < WATER) { t.h = WATER; t.kind = LAKE; return t; }
  if (r < 5200) {
    const float k = field(x, z); t.fieldK = k;
    if (k > 0.35f) { const float T = 3.1f + 1.3f * rnd(int(std::floor(x / 340)), int(std::floor(z / 340)), 411), q = (h + 2.2f * soft(x / 130, z / 130, 412)) / T, f = q - std::floor(q), flat = (std::floor(q) + smooth(0.80f, 0.97f, f)) * T - 2.2f * soft(x / 130, z / 130, 412), a = smooth(0.35f, 0.5f, k); h = lerp(h, flat, a); if (f > 0.80f && a > 0.5f) { t.kind = WALL; t.riser = 1; } }
    if (!road.empty() && r < 4200) { float y = 0; const float d = roadSide(x, z, y); if (d < 16) { const float a = 1 - smooth(3.4f, 11, d); h = lerp(h, y, a); if (d < 2.7f) t.kind = ROAD; else if (d < 7 && h > y + 0.4f) t.kind = ROCK; } }
    for (int i : houseAt.at(x, z)) { const Box& b = houses[size_t(i)]; const float dx = x - b.x, dz = z - b.z; if (dx * dx + dz * dz > 200) continue; const float c = std::cos(b.turn), q = std::sin(b.turn), u = dx * c + dz * q, v = -dx * q + dz * c; if (std::fabs(u) < b.w / 2 && std::fabs(v) < b.d / 2 && b.y + b.h > h) { h = b.y + b.h + 0.25f * (std::fabs(u) > b.w / 2 - 0.3f || std::fabs(v) > b.d / 2 - 0.3f); t.kind = HOUSE; t.id = b.id; } }
  }
  if (t.kind != ROAD && t.kind != HOUSE && r < 5200) { const float w = woodsAt(x, z, t.base), k = smooth(0.35f, 0.5f, t.fieldK); Tree a = k > 0.5f ? treeAt(x, z, 7.2f, 0.42f, 2.3f) : treeAt(x, z, 7.5f, w * 1.05f, 2.9f); if (k <= 0.5f && a.h <= 0) { a = treeAt(x + 311, z + 97, 4.1f, 0.008f + 0.75f * w, 1.05f); if (a.h > 0) { a.h *= 0.62f; a.x -= 311; a.z -= 97; } } if (a.h > 0) { h += a.h; t.kind = TREE; t.tree = a; } }
  else if (r >= 5200 && r < 9000) { const float w = woodsAt(x, z, t.base); h += 4 * w * (0.5f + 0.5f * soft(x / 14, z / 14, 420)); if (rnd(int(std::floor(x / 9)), int(std::floor(z / 9)), 421) < w) t.kind = TREE; }
  t.h = h; return t;
}

// Shade of the mountains: over every point, how high one must stand to see the sun. Swept across the grid from the side the sun is on.
static void sweep(const Grid& g, V sun, std::vector<float>& out, bool isNear) {
  const int n = g.n; out.assign(size_t(n) * size_t(n), -1e6f); const bool alongX = std::fabs(sun.x) > std::fabs(sun.z); const float major = alongX ? sun.x : sun.z, minor = alongX ? sun.z : sun.x, side = minor / std::fabs(major), fall = g.cell * sun.y / std::fabs(major); const int dir = major > 0 ? 1 : -1;
  auto H = [&](int i, int j) { const float x = g.x0 + float(i) * g.cell, z = g.z0 + float(j) * g.cell; return g.at(i, j) + (isNear ? raiseNear(x, z) : 0); };
  for (int q = 1; q < n; q++) { const int m = dir > 0 ? n - 1 - q : q; for (int k = 0; k < n; k++) { const float f = float(k) + side; const int a = std::clamp(int(std::floor(f)), 0, n - 2); const float t = sat(f - float(a)); auto at = [&](int w) { const int i = alongX ? m + dir : w, j = alongX ? w : m + dir; return std::max(H(i, j), out[size_t(j) * size_t(n) + size_t(i)]); }; const int i = alongX ? m : k, j = alongX ? k : m; out[size_t(j) * size_t(n) + size_t(i)] = lerp(at(a), at(a + 1), t) - fall; } }
}
static float look(const std::vector<float>& v, const Grid& g, float x, float z) { const float u = std::clamp((x - g.x0) / g.cell, 0.0f, float(g.n) - 1.01f), w = std::clamp((z - g.z0) / g.cell, 0.0f, float(g.n) - 1.01f); const int i = int(u), j = int(w); const float a = u - float(i), b = w - float(j); const size_t n = size_t(g.n), p = size_t(j) * n + size_t(i); return lerp(lerp(v[p], v[p + 1], a), lerp(v[p + n], v[p + n + 1], a), b); }
// How much of the sky a point sees: the horizon in twelve directions, worked out on a coarse grid
static Grid openGrid(const Grid& g, float cell, bool isNear) {
  Grid o; o.cell = cell; o.x0 = g.x0; o.z0 = g.z0; o.n = int(float(g.n) * g.cell / cell); o.h.resize(size_t(o.n) * size_t(o.n));
  rows(o.n, 3, [&](int j) { for (int i = 0; i < o.n; i++) { const float x = o.x0 + float(i) * cell, z = o.z0 + float(j) * cell, h = g.flat(x, z) + (isNear ? raiseNear(x, z) : 0); float sum = 0; for (int k = 0; k < 12; k++) { const float a = (float(k) + 0.5f) * 0.5235988f, cx = std::cos(a), cz = std::sin(a); float m = 0; for (float d = cell * 1.2f; d < cell * 60; d *= 1.45f) { const float X = x + cx * d, Z = z + cz * d; if (!g.inside(X, Z)) break; m = std::max(m, (g.flat(X, Z) + (isNear ? raiseNear(X, Z) : 0) - h) / d); } sum += 1 / (1 + m * m); } o.h[size_t(j) * size_t(o.n) + size_t(i)] = sum / 12; } }); return o;
}
static Grid skyN, skyW;
static float sunlit(int hour, float x, float y, float z) { const float e = std::min({x - nearG.x0, z - nearG.z0, nearG.x0 + float(nearG.n) * nearG.cell - x, nearG.z0 + float(nearG.n) * nearG.cell - z}); float lit = 1; if (wideG.inside(x, z)) { const float s = look(shadowW[hour], wideG, x, z); lit = smooth(-25, 55, y - s); } if (e > 200) { const float s = look(shadowN[hour], nearG, x, z); lit = std::min(e > 1500 ? 1.0f : lit, smooth(-2.5f, 6, y - s)); } return lit; }

static V skyAt(const Hour& H, V d) { const float up = std::max(d.y, 0.0f), s = std::max(dot(d, norm(H.sun)), 0.0f); V c = mix(H.horizon, H.top, 1 - std::exp(-up * 3.2f)); return c + H.sunCol * ((0.045f * std::pow(s, 6.0f) + 0.12f * std::pow(s, 48.0f)) * std::exp(-up * 1.2f) * (H.name[0] == 'n' ? 0.0f : 1.0f)); }
static V air(const Hour& H, V c, V d, float r, float y) {
  const float km = r / 1000, dh = (y - EYE) / 1900, k = std::fabs(dh) < 1e-3f ? 1 : (1 - std::exp(-dh)) / dh; float t = H.air * km * k; const float low = smooth(40, -420, y) * smooth(900, 5500, r); t += H.low * low * (0.5f + 0.5f * smooth(800, 5000, r)); const float a = 1 - std::exp(-t); const V warm = mix(H.warm, skyAt(H, norm({d.x, 0.03f, d.z})), 0.85f); return mix(c, mix(H.shade, warm, smooth(H.warmFrom, H.warmTo, r)), a);
}
static V rgb(float r, float g, float b) { auto f = [](float v) { v /= 255; return v <= 0.04045f ? v / 12.92f : std::pow((v + 0.055f) / 1.055f, 2.4f); }; return {f(r), f(g), f(b)}; }

static void paint(float az, float el, float r, V out[3]) {
  const V d = norm({std::cos(az * DEG), std::tan(el * DEG), std::sin(az * DEG)}); const float x = d.x / std::hypot(d.x, d.z) * r, z = d.z / std::hypot(d.x, d.z) * r, bend = r * r / 14.8e6f, y = EYE + r * std::tan(el * DEG) + bend;
  const Top t = top(x, z, r); const float e = std::max(0.35f, r * 0.0008f); const float hx = top(x + e, z, r).h - top(x - e, z, r).h, hz = top(x, z + e, r).h - top(x, z - e, r).h; V n = norm({-hx, 2 * e, -hz}); const float E = std::max(12.0f, r * 0.004f); const V N = norm({-(land(x + E, z) - land(x - E, z)), 2 * E, -(land(x, z + E) - land(x, z - E))}); const bool wide = r > 12000;
  const float steep = 1 - N.y, big = clouds(x / 700, z / 700, 3, 500), fine = clouds(x / 23, z / 23, 3, 501), h = t.base; V a; float open = 1, leaf = 0;
  if (wide) { const float flat = 0.45f * n.y + 0.55f * N.y, snow = smooth(1850 + 500 * big - 900 * (N.y - 0.75f), 2450 + 500 * big - 900 * (N.y - 0.75f), h) * smooth(0.46f, 0.60f, flat + 0.05f * clouds(x / 420, z / 420, 3, 502)); const V rock = mix(rgb(112, 104, 96), rgb(86, 84, 84), sat(0.5f + big)), green = mix(rgb(104, 104, 70), rgb(76, 84, 58), sat(0.5f + 1.4f * big)); a = mix(mix(green, rock, smooth(0.16f, 0.40f, 1 - flat + h / 9000)), {0.84f, 0.86f, 0.90f}, snow); n = norm(mix(n, N, 0.25f)); }
  else {
    const int bed = int(std::floor(bedOf(x, t.stratum, z))); const float tone = rnd(bed, 1, 510), tone2 = rnd(int(std::floor(t.stratum / 41)), 2, 511);
    V rock = mix(mix(rgb(152, 140, 120), rgb(124, 118, 109), tone), mix(rgb(146, 118, 90), rgb(102, 98, 93), tone2), 0.45f); rock = rock * (0.86f + 0.22f * fine + 0.10f * t.hardness); const float drip = soft((x + z) / 7, y / 60, 512); rock = rock * (1 - 0.30f * sat(drip) * smooth(0.25f, 0.5f, steep)); const float crack = std::fabs(soft((x * 0.7f + z) / 9 + 31.0f * float(bed), (z * 0.7f - x) / 9, 513)); rock = rock * (1 - 0.42f * (1 - smooth(0.0f, 0.16f, crack)) * smooth(0.15f, 0.4f, steep));
    V dry = mix(rgb(134, 124, 80), rgb(108, 108, 66), sat(0.5f + big)), lush = mix(rgb(74, 88, 46), rgb(92, 102, 56), sat(0.5f + fine)), earth = rgb(122, 104, 78); const float wet = woodsAt(x, z, h); V turf = mix(dry, lush, sat(0.42f + wet * 1.1f + 0.5f * big)); turf = mix(turf, earth, smooth(0.16f, 0.60f, fine + 0.25f * steep)); const float bush = smooth(0.16f, 0.30f, clouds(x / 9, z / 9, 2, 514) + 0.15f * wet) * (1 - smooth(0.45f, 0.75f, steep)); rock = mix(rock, rgb(70, 80, 46), 0.8f * bush); turf = mix(turf, rgb(70, 82, 44), 0.6f * bush); a = mix(turf, rock, std::max(smooth(0.20f, 0.33f, steep + 0.05f * fine), 0.85f * t.hardness * smooth(0.10f, 0.2f, steep)));
    if (t.fieldK > 0.35f) a = mix(a, mix(lush, dry, rnd(int(std::floor((t.base + 2.2f * soft(x / 130, z / 130, 412)) / 3.6f)), int(std::floor((x + z) / 60)), 520)), smooth(0.35f, 0.5f, t.fieldK) * 0.8f);
    if (t.kind == WALL) a = rgb(142, 130, 112) * (0.8f + 0.3f * fine); else if (t.kind == ROAD) a = rgb(188, 176, 154) * (0.95f + 0.1f * fine); else if (t.kind == ROCK) a = rock;
    if (t.kind == TREE) { const float w = float(t.tree.id) / 1023; a = mix(rgb(48, 64, 34), rgb(92, 96, 48), w * w); if (t.fieldK > 0.4f) a = mix(rgb(88, 104, 52), rgb(128, 118, 54), w); leaf = 1; if (r < 5200) { const float q = std::hypot(x - t.tree.x, z - t.tree.z) / std::max(t.tree.r, 0.1f); open = 0.45f + 0.55f * sat((y - t.base) / (t.tree.r * 1.6f)) * (1.1f - 0.3f * q); } }
    if (t.kind == HOUSE) { const bool wall = n.y < 0.6f; const float c = rnd(t.id, 7, 530); a = wall ? mix(rgb(168, 150, 122), rgb(206, 196, 176), c * c) : mix(rgb(150, 136, 114), rgb(168, 160, 148), c); if (wall) { const float u = std::fabs(n.x) > std::fabs(n.z) ? z : x; const float fu = u / 2.3f - std::floor(u / 2.3f), fy = (y - t.base) / 2.8f - std::floor((y - t.base) / 2.8f); if (fu > 0.32f && fu < 0.62f && fy > 0.35f && fy < 0.78f) { a = rgb(44, 42, 42); open = -1 - rnd(int(std::floor(u / 2.3f)) + t.id * 31, int(std::floor((y - t.base) / 2.8f)), 531); } } }
    else if (r < 5200 && t.kind != LAKE) { const float q = top(x + 2.5f, z, r).h + top(x - 2.5f, z, r).h + top(x, z + 2.5f, r).h + top(x, z - 2.5f, r).h - 4 * t.h; open *= 1 - 0.30f * sat(q / 14); }
    if (t.kind == LAKE) { a = rgb(74, 138, 136); n = {0, 1, 0}; }
  }
  const float glowWin = open < 0 ? -open - 1 : 0; if (open < 0) open = 1; const float sky = (wide ? skyW : nearG.inside(x, z, 20) ? skyN : skyW).flat(x, z);
  for (int k = 0; k < 3; k++) {
    const Hour& H = HOURS[k]; const V S = norm(H.sun); float lit = sunlit(k, x, std::max(y, t.h) + 1.5f, z); if (!wide && r < 5200 && lit > 0) { float block = 0; const float l = std::hypot(S.x, S.z); for (int q = 1; q <= 7; q++) { const float w = float(q) * float(q) * 0.55f + 0.9f, up = y + w * S.y / l + 0.25f; block = std::max(block, sat((top(x + S.x / l * w, z + S.z / l * w, r).h - up) / 1.2f)); } lit *= 1 - 0.92f * block; }
    const float nl = std::max(dot(n, S), 0.0f), wrap = leaf > 0 ? sat((dot(n, S) + 0.35f) / 1.35f) : nl, amb = (0.55f + 0.45f * n.y) * sky * open; const V ov = H.sky, back = (H.sunCol * std::max(S.y, 0.04f) * 0.7f + ov * 0.7f) * H.ground; V c = a * (H.sunCol * (wrap * lit) + ov * amb + back * (0.35f * (1 - 0.5f * n.y) * open)); if (leaf > 0) c = c + a * H.sunCol * (0.16f * lit * std::pow(sat(dot(d, S)), 2.0f));
    if (t.kind == LAKE && !wide) { const V m = norm({d.x + 0.02f * soft(x / 9, z / 9, 540), std::fabs(d.y) + 0.02f, d.z}); const float f = 0.04f + 0.96f * std::pow(1 - sat(std::fabs(d.y)), 5.0f); c = mix(a * (ov * 1.0f + H.sunCol * (0.5f * S.y * lit)), mix(skyAt(H, m), H.shade, 0.35f), sat(f * 0.75f)); }
    if (glowWin > 0 && k == 0 && glowWin > 0.45f) c = V{1.0f, 0.55f, 0.20f} * (0.35f + 0.6f * glowWin); if (glowWin > 0.78f && k == 1) c = c + V{0.9f, 0.45f, 0.16f} * 0.45f;
    out[k] = air(H, c, d, r, y);
  }
}

// The hamlet: on the nose of the long spur that stands in the gorge, house over house on the side that looks at us.
static void village() {
  const float cx = 1690, cz = 440; for (int i = 0; i < 4000 && houses.size() < 120; i++) {
    const float x = cx + 100 * (rnd(i, 1, 600) + rnd(i, 2, 600) - 1), z = cz + 135 * (rnd(i, 3, 600) + rnd(i, 4, 600) - 1), s = slopeAt(x, z, 9); if (s > 1.25f || land(x, z) < -175) continue; bool free = true; for (const Box& b : houses) if (std::hypot(b.x - x, b.z - z) < 8.3f) free = false; if (!free) continue;
    Box b; b.x = x; b.z = z; b.w = 7.5f + 3 * rnd(i, 5, 600); b.d = 9 + 5 * rnd(i, 6, 600); b.h = 3 + 3 * float(rnd(i, 7, 600) > 0.35f); const float gx = land(x + 8, z) - land(x - 8, z), gz = land(x, z + 8) - land(x, z - 8); b.turn = std::atan2(gz, gx) + 0.25f * (rnd(i, 8, 600) - 0.5f); b.y = land(x, z) + 0.9f; b.id = int(houses.size()); houseAt.put(b.id, x - 15, z - 15, x + 15, z + 15); houses.push_back(b); }
}
// A road as people build it: the cheapest way from a to b when steep pieces, slopes at its side and every turn cost something. Found on a grid of 10 m with 16 directions.
static void layRoad(P2 from, P2 to) {
  constexpr int N = 460, D = 16; constexpr float C = 10, X = -300, Z = -2300; static const int dx[D] = {1, 2, 1, 1, 0, -1, -1, -2, -1, -2, -1, -1, 0, 1, 1, 2}, dz[D] = {0, 1, 1, 2, 1, 2, 1, 1, 0, -1, -1, -2, -1, -2, -1, -1};
  std::vector<float> h(size_t(N) * N), side(size_t(N) * N); rows(N, 3, [&](int j) { for (int i = 0; i < N; i++) { const float x = X + float(i) * C, z = Z + float(j) * C; h[size_t(j) * N + size_t(i)] = land(x, z); side[size_t(j) * N + size_t(i)] = slopeAt(x, z, 10); } });
  auto cell = [&](P2 p) { return std::clamp(int((p.z - Z) / C), 0, N - 1) * N + std::clamp(int((p.x - X) / C), 0, N - 1); }; const int a = cell(from), b = cell(to); std::vector<float> cost(size_t(N) * N * D, 1e18f); std::vector<int> back(cost.size(), -1);
  using Node = std::pair<float, int>; std::priority_queue<Node, std::vector<Node>, std::greater<Node>> open; for (int d = 0; d < D; d++) { cost[size_t(a) * D + size_t(d)] = 0; open.push({0, a * D + d}); } int end = -1;
  while (!open.empty()) { const auto [c, s] = open.top(); open.pop(); if (c > cost[size_t(s)]) continue; const int p = s / D, d = s % D, i = p % N, j = p / N; if (p == b) { end = s; break; }
    for (int k = 0; k < D; k++) { const int u = i + dx[k], v = j + dz[k]; if (u < 1 || v < 1 || u >= N - 1 || v >= N - 1) continue; const int q = v * N + u; const float L = C * std::sqrt(float(dx[k] * dx[k] + dz[k] * dz[k])), g = std::fabs(h[size_t(q)] - h[size_t(p)]) / L, S = side[size_t(q)]; if (h[size_t(q)] < WATER + 5 || S > 1.9f || g > 0.42f) continue; int t = std::abs(k - d); t = std::min(t, D - t);
      const float w = L * (1 + (g > 0.09f ? 9 * (g - 0.09f) / 0.05f * (g - 0.09f) / 0.05f : 0) + 2.2f * S * S) + 5.5f * float(t * t) * 0.35f; const size_t n = size_t(q) * D + size_t(k); if (c + w < cost[n]) { cost[n] = c + w; back[n] = s; open.push({c + w, int(n)}); } } }
  if (end < 0) { printf("no way for the road\n"); return; } std::vector<P2> w; for (int s = end; s >= 0; s = back[size_t(s)]) { const int p = s / D; w.push_back({X + float(p % N) * C, Z + float(p / N) * C}); }
  for (int t = 0; t < 3; t++) { std::vector<P2> q{w[0]}; for (size_t i = 0; i + 1 < w.size(); i++) { q.push_back({w[i].x * 0.75f + w[i + 1].x * 0.25f, w[i].z * 0.75f + w[i + 1].z * 0.25f}); q.push_back({w[i].x * 0.25f + w[i + 1].x * 0.75f, w[i].z * 0.25f + w[i + 1].z * 0.75f}); } q.push_back(w.back()); w.swap(q); }
  std::vector<float> y(w.size()); for (size_t i = 0; i < w.size(); i++) y[i] = land(w[i].x, w[i].z); for (int t = 0; t < 60; t++) for (size_t i = 1; i + 1 < w.size(); i++) y[i] = 0.25f * (y[i - 1] + y[i + 1]) + 0.5f * y[i];
  float length = 0; for (size_t i = 0; i + 1 < w.size(); i++) { roadAt.put(int(road.size()), std::min(w[i].x, w[i + 1].x) - 18, std::min(w[i].z, w[i + 1].z) - 18, std::max(w[i].x, w[i + 1].x) + 18, std::max(w[i].z, w[i + 1].z) + 18); road.push_back({w[i], w[i + 1], y[i], y[i + 1]}); length += std::hypot(w[i + 1].x - w[i].x, w[i + 1].z - w[i].z); } printf("road of %.0f m\n", double(length));
}
// Is a point seen from the yard, and where?
static bool seen(float x, float y, float z, float& az, float& el) { const float r = std::hypot(x, z), bend = 1 / 14.8e6f; az = std::atan2(z, x) / DEG; el = std::atan2(y - r * r * bend - EYE, r) / DEG; for (float q = 420; q < r - 9; q += 6) if (std::atan2(top(x / r * q, z / r * q, q).h - q * q * bend - EYE, q) / DEG > el) return false; return true; }
static void lights(const std::string& to) {
  FILE* f = fopen((to + "/lights.txt").c_str(), "w"); for (const Box& b : houses) for (int k = 0; k < 2; k++) { if (rnd(b.id, k, 700) > (k ? 0.35f : 0.75f)) continue; const float r = std::hypot(b.x, b.z), ux = -b.x / r, uz = -b.z / r, s = (rnd(b.id, k, 701) - 0.5f) * 5; float az, el; if (seen(b.x + ux * (b.d / 2 + 1.2f) - uz * s, b.y + (b.h > 4 && rnd(b.id, k, 702) > 0.5f ? 4.4f : 1.6f), b.z + uz * (b.d / 2 + 1.2f) + ux * s, az, el)) fprintf(f, "%.4f %.4f %.3f\n", double(az), double(el), double(rnd(b.id, k, 703))); } fclose(f);
  f = fopen((to + "/road.txt").c_str(), "w"); for (size_t i = 0; i < road.size(); i += 2) { float az, el; const Way& w = road[i]; const bool is = seen(w.a.x, w.ya + 2.5f, w.a.z, az, el); fprintf(f, "%.3f %.3f %d %.0f\n", double(az), double(el), is, double(std::hypot(w.a.x, w.a.z))); } fclose(f);
}

int main(int argc, char** argv) {
  if (argc < 3) return 1; const std::string from = argv[1], to = argv[2]; if (argc > 3) PX = float(atof(argv[3])); if (argc > 4) SS = atoi(argv[4]); const std::string only = argc > 5 ? argv[5] : "";
  if (!nearG.load(from + "/near.land") || !wideG.load(from + "/wide.land") || !nearF.load(from + "/near.flow")) { printf("no land in %s\n", from.c_str()); return 1; }
  for (int j = 0; j < wideG.n; j++) for (int i = 0; i < wideG.n; i++) { float& h = wideG.h[size_t(j) * size_t(wideG.n) + size_t(i)]; h *= lerp(1, 1.34f, smooth(22000, 38000, wideG.x0 + float(i) * wideG.cell)); if (h > 3900) h = 3900 + (h - 3900) * 0.46f; }      // the white range stands a little higher than the rain left it, but without needles
  plant(); skyN = openGrid(nearG, 32, true); skyW = openGrid(wideG, 256, false); for (int k = 0; k < 3; k++) { sweep(nearG, HOURS[k].sun, shadowN[k], true); sweep(wideG, HOURS[k].sun, shadowW[k], false); } village(); layRoad({1800, 530}, {1400, 120}); layRoad({2640, -1180}, {3000, -120}); lights(to); printf("yard %.0f m, %zu houses\n", double(land(0, 0)), houses.size()); fflush(stdout);
  FILE* list = fopen((to + "/views.txt").c_str(), only.empty() ? "w" : "a");
  for (const Layer& L : LAYERS) {
    if (!only.empty() && only != L.name) continue; const int W = int(std::lround((L.a1 - L.a0) * PX)), Hh = int(std::lround((L.e1 - L.e0) * PX)); std::vector<float> pic[3], edge(size_t(W), 0); for (auto& p : pic) p.assign(size_t(W) * size_t(Hh) * 4, 0);
    rows(W, 3, [&](int u) {
      const int n = Hh * SS; std::vector<float> hit(size_t(n), 0.0f); float reach = 0;
      for (int s = 0; s < SS; s++) {
        const float az = L.a0 + (float(u) + (float(s) + 0.5f) / float(SS)) / PX, cx = std::cos(az * DEG), cz = std::sin(az * DEG); std::fill(hit.begin(), hit.end(), 0.0f); int k = 0; float last = -90, lr = L.from;
        for (float r = L.from; r < L.to && k < n; r += std::max(0.3f, r * 0.0005f)) { const float x = cx * r, z = cz * r; const float h = top(x, z, r).h - r * r / 14.8e6f, e = std::atan2(h - EYE, r) / DEG; while (k < n) { const float ek = L.e0 + (float(k) + 0.5f) / (PX * float(SS)); if (ek > e) break; const float t = last > -89 ? sat((ek - last) / (e - last)) : 1; hit[size_t(k++)] = lerp(lr, r, t); } last = e; lr = r; }
        reach += float(k);
        for (int q = 0; q < k; q++) { V c[3]; const float el = L.e0 + (float(q) + 0.5f) / (PX * float(SS)); paint(az, el, hit[size_t(q)], c); const size_t o = (size_t(Hh - 1 - q / SS) * size_t(W) + size_t(u)) * 4; for (int m = 0; m < 3; m++) { float* p = &pic[m][o]; p[0] += c[m].x; p[1] += c[m].y; p[2] += c[m].z; p[3] += 1; } }
      }
      edge[size_t(u)] = L.e0 + reach / float(SS) / float(SS) / PX;
    });
    for (int m = 0; m < 3; m++) {
      for (int u = 0; u < W; u++) { float keep[3] = {0, 0, 0}; bool any = false; for (int v = Hh - 1; v >= 0; v--) { float* p = &pic[m][(size_t(v) * size_t(W) + size_t(u)) * 4]; if (p[3] > 0) { for (int c = 0; c < 3; c++) p[c] /= p[3]; for (int c = 0; c < 3; c++) keep[c] = p[c]; any = true; } else if (any) for (int c = 0; c < 3; c++) p[c] = keep[c]; } }
      FILE* f = fopen((to + "/" + L.name + "_" + HOURS[m].name + ".raw").c_str(), "wb"); std::vector<float> row(size_t(W) * 3); for (int v = 0; v < Hh; v++) { for (int u = 0; u < W; u++) for (int c = 0; c < 3; c++) row[size_t(u) * 3 + size_t(c)] = pic[m][(size_t(v) * size_t(W) + size_t(u)) * 4 + size_t(c)]; fwrite(row.data(), 4, row.size(), f); } fclose(f);
    }
    FILE* f = fopen((to + "/" + L.name + ".edge").c_str(), "wb"); fwrite(edge.data(), 4, edge.size(), f); fclose(f); fprintf(list, "%s %d %d %g %g %g %g\n", L.name, W, Hh, double(L.a0), double(L.a1), double(L.e0), double(L.e1)); printf("%s: %d x %d\n", L.name, W, Hh); fflush(stdout);
  }
  fclose(list); return 0;
}
