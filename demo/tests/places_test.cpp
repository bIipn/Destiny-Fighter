// Checks every place in assets/env against what PLACES.md asks of it, and says in plain words what is wrong.
//   places_test [id …]        from the folder demo/. Without names: all of them
#include <algorithm>
#include <cmath>
#include <cstdarg>
#include <cstdio>
#include <cstring>
#include <filesystem>
#include <map>
#include <set>
#include "asset/formats.h"
#include "asset/material.h"
#include "game/places.h"
#include "platform/platform.h"
namespace fs = std::filesystem;
using namespace game;

static int gWrong = 0, gHints = 0; static std::string gId;
static void wrong(const char* f, ...) { va_list a; va_start(a, f); printf("  %s: ", gId.c_str()); vprintf(f, a); printf("\n"); va_end(a); gWrong++; }
static void hint(const char* f, ...) { va_list a; va_start(a, f); printf("  (%s: ", gId.c_str()); vprintf(f, a); printf(")\n"); va_end(a); gHints++; }
static bool there(const std::string& p) { std::error_code e; return fs::exists(p, e); }
static double megabytes(const std::string& folder) { double n = 0; std::error_code e; for (auto& f : fs::recursive_directory_iterator(folder, e)) if (f.is_regular_file()) n += double(f.file_size()); return n / 1e6; }
static std::vector<std::string> words(const std::string& l) { std::vector<std::string> w; std::string t; for (char c : l + " ") { if (c != ' ' && c != '\t' && c != '\r') { t += c; continue; } if (!t.empty()) w.push_back(t); t.clear(); } return w; }

// Every sound in sounds.txt, and the recordings of it that are not there.
static std::map<std::string, std::string> sounds(const std::string& root) {
  std::map<std::string, std::string> out; std::vector<u8> d; if (!readFile((root + "audio/sounds.txt").c_str(), d)) return out; std::string l;
  for (u8 c : d) { if (c != '\n') { l += char(c); continue; } const auto w = words(l.substr(0, l.find('#'))); l.clear(); if (w.size() < 2) continue; out[w[0]]; for (auto& f : w) if (f.size() > 4 && f.compare(f.size() - 4, 4, ".ogg") == 0 && !there(root + "audio/" + f)) out[w[0]] = f; }
  return out;
}
// Cuts a triangle into small ones and calls `f` with points all over it, never more than `step` apart.
template <class F> static void points(vec3 a, vec3 b, vec3 c, float step, const F& f) {
  const float e[3] = {length(b - a), length(c - b), length(a - c)}; const int k = int(std::max_element(e, e + 3) - e); if (e[k] <= step) { f((a + b + c) * (1 / 3.0f)); f(a); return; }
  const vec3 p[3] = {a, b, c}; const vec3 u = p[k], v = p[(k + 1) % 3], w = p[(k + 2) % 3], m = (u + v) * 0.5f; points(u, m, w, step, f); points(m, v, w, step, f);
}
static float nearest(vec3 a, vec3 b, vec3 c) { auto seg = [](vec3 p, vec3 q) { p.y = q.y = 0; const vec3 d = q - p; const float l = dot(d, d), t = l > 0 ? clampf(-dot(p, d) / l, 0, 1) : 0; return length(p + d * t); }; auto side = [](vec3 p, vec3 q) { return p.x * q.z - p.z * q.x; };
  const float s0 = side(a, b), s1 = side(b, c), s2 = side(c, a); if ((s0 >= 0 && s1 >= 0 && s2 >= 0) || (s0 <= 0 && s1 <= 0 && s2 <= 0)) return 0; return minf(seg(a, b), minf(seg(b, c), seg(c, a))); }      // how close a triangle comes to the middle of the circle, seen from above

static void check(int place, const std::map<std::string, std::string>& sound) {
  const std::string root = plat::assetRoot(), id = gId = placeAt(place).id; const bool lot = place == LOT; const std::string dir = root + (lot ? "env/" : "env/" + id + "/"), small = root + "lite/" + (lot ? "" : id + "/"); Scene s;
  if (!loadScene((dir + "scene.txt").c_str(), s)) { wrong("there is no scene.txt"); return; } if (s.odd) wrong("%d lines of scene.txt are not understood (named above)", s.odd); if (!lot && (s.title.empty() || s.where.empty())) wrong("it needs a line: title \"NAME\" \"town, country\"");
  if (!lot && !(s.hours() & 7)) wrong("it has no hour: at least one line hour night|sunset|day"); std::unordered_map<std::string, MaterialDef> mats; loadMaterials((root + "materials/env.txt").c_str(), mats); const size_t shared = mats.size(); if (!lot) { if (!loadMaterials((dir + "materials.txt").c_str(), mats) || mats.size() == shared) wrong("there is no materials.txt, or nothing in it"); }
  std::vector<Mesh> mesh(s.meshes.size()); std::set<std::string> said, pictures; const std::string letters = id == "zalbari" ? "zb_" : id == "twelve" ? "tw_" : id.substr(0, 2) + "_";
  for (size_t m = 0; m < s.meshes.size(); m++) {
    const std::string& f = s.meshes[m].file; if (!there(dir + f) || !loadMesh((dir + f).c_str(), mesh[m])) { wrong("the model %s is missing (%s)", s.meshes[m].name.c_str(), f.c_str()); continue; } if (!there(small + f.substr(0, f.size() - 1) + "l")) hint("no phone copy of %s yet: tools/phone/build.sh", f.c_str());
    for (auto& u : mesh[m].subs) { auto it = mats.find(u.material); if (it == mats.end()) { if (said.insert(u.material).second) wrong("the material %s is in no materials.txt (model %s)", u.material.c_str(), s.meshes[m].name.c_str()); continue; } if (!lot) for (auto& p : {it->second.albedo, it->second.normal, it->second.orm, it->second.emissive}) if (!p.empty()) { pictures.insert(p); if (!there(root + (p.find('/') == std::string::npos ? "env/" + id + "/" : "") + p) && said.insert(p).second) wrong("the picture %s is missing (material %s)", p.c_str(), u.material.c_str()); } }
  }
  if (!lot) for (auto& [n, d] : mats) if ((d.flags & MAT_OWN) && n.compare(0, letters.size(), letters) != 0) wrong("the name of the material %s must begin with %s, so that places never mix", n.c_str(), letters.c_str());

  int most[4] = {};                                             // triangles, draws, lamps, glows at the busiest hour
  for (int h = 0; h < 3; h++) {
    const u32 now = hourBit(h); if (!(s.hours() & now)) continue; long tris = 0; std::set<std::pair<int, std::string>> draws; auto add = [&](int m, int n) { tris += long(mesh[size_t(m)].indices.size() / 3) * n; for (auto& u : mesh[size_t(m)].subs) draws.insert({m, u.material}); };
    for (auto& p : s.puts) if (p.hours & now) add(p.mesh, 1); for (auto& t : s.trucks) add(t.mesh, 1); for (auto& c : s.scatters) add(c.mesh, c.count); const int lamps = int(s.trucks.size()) + int(std::count_if(s.lights.begin(), s.lights.end(), [&](const SceneLight& l) { return l.hours & now; })), glows = int(std::count_if(s.glows.begin(), s.glows.end(), [&](const SceneGlow& g) { return g.hours & now; }));
    const int n[4] = {int(tris), int(draws.size()), lamps, glows}; for (int k = 0; k < 4; k++) most[k] = std::max(most[k], n[k]); static const char* const hour[] = {"at night", "at sunset", "by day"};
    if (!lot) { if (tris > 900000) wrong("%ld triangles %s, 900000 are allowed", tris, hour[h]); if (draws.size() > 120) wrong("%d draws %s, 120 are allowed: join models that are always there together, or share materials", int(draws.size()), hour[h]); if (lamps > 20) wrong("%d lamps %s, 20 are allowed", lamps, hour[h]); if (glows > 15) wrong("%d glows %s, 15 are allowed", glows, hour[h]); if (!there(root + postcard(place, h))) hint("no postcard %s yet: tools/postcards.sh", hour[h]); }
  }
  const double big = lot ? 0 : megabytes(dir), little = lot || !there(small) ? 0 : megabytes(small); if (big > 28) wrong("its files take %.1f MB, 28 are allowed", big); if (little > 5.5) wrong("its phone copies take %.1f MB, 5.5 are allowed", little);

  if (!lot) { // the circle: flat ground without holes, and nothing that the camera or a man could run into
    const float ring = s.ring > 0 ? s.ring : 5.7f, free = ring + 0.35f; constexpr int N = 66; constexpr float CELL = 0.2f; std::vector<bool> ground(N * N); std::set<int> bad, bumpy;
    for (auto& p : s.puts) {
      const Mesh& M = mesh[size_t(p.mesh)]; auto at = [&](u32 i) { const Vertex& v = M.verts[i]; return p.pos + rotate(yawQuat(p.yaw), vec3{v.pos[0], v.pos[1], v.pos[2]} * p.scale); };
      for (auto& u : M.subs) { const auto it = mats.find(u.material); const bool floor = it != mats.end() && (it->second.flags & (MAT_GROUND | MAT_LAID));
        for (u32 k = u.first; k + 2 < u.first + u.count; k += 3) {
          const vec3 a = at(M.indices[k]), b = at(M.indices[k + 1]), c = at(M.indices[k + 2]); const float low = minf(a.y, minf(b.y, c.y)), high = maxf(a.y, maxf(b.y, c.y)), from = nearest(a, b, c); if (from > 6.5f) continue;
          if (high > 0.25f && low < 3.0f && from < free && !bad.count(p.mesh)) points(a, b, c, 0.15f, [&](vec3 q) { const float d = length(flat(q)); if (q.y > 0.25f && q.y < 3.0f && d < free && bad.insert(p.mesh).second) wrong("%s stands in the way at %.1f, %.1f, %.1f (x, y, z), %.2f m from the middle: things higher than 0.25 m stay outside %.2f m", s.meshes[size_t(p.mesh)].name.c_str(), q.x, q.y, q.z, d, free); });
          if (!floor || high > 0.25f) continue; if (maxf(high, -low) > 0.065f && from < 6.4f && bumpy.insert(p.mesh).second) wrong("the ground %s is not flat: %.0f cm high at %.1f, %.1f", s.meshes[size_t(p.mesh)].name.c_str(), (high > -low ? high : low) * 100, a.x, a.z);
          auto cell = [](float v) { return std::clamp(int((v + N * CELL / 2) / CELL), 0, N - 1); }; const float area = (b.x - a.x) * (c.z - a.z) - (b.z - a.z) * (c.x - a.x); if (fabsf(area) < 1e-7f) continue;
          for (int z = cell(minf(a.z, minf(b.z, c.z))); z <= cell(maxf(a.z, maxf(b.z, c.z))); z++) for (int x = cell(minf(a.x, minf(b.x, c.x))); x <= cell(maxf(a.x, maxf(b.x, c.x))); x++) { const float px = (float(x) + 0.5f) * CELL - N * CELL / 2, pz = (float(z) + 0.5f) * CELL - N * CELL / 2, l1 = ((b.x - px) * (c.z - pz) - (b.z - pz) * (c.x - px)) / area, l2 = ((c.x - px) * (a.z - pz) - (c.z - pz) * (a.x - px)) / area; if (l1 > -0.01f && l2 > -0.01f && l1 + l2 < 1.01f) ground[size_t(z * N + x)] = true; }
        } }
    }
    int holes = 0; vec3 hole; for (int z = 0; z < N; z++) for (int x = 0; x < N; x++) { const vec3 p{(float(x) + 0.5f) * CELL - N * CELL / 2, 0, (float(z) + 0.5f) * CELL - N * CELL / 2}; if (length(p) < 6.3f && !ground[size_t(z * N + x)]) { holes++; hole = p; } } if (holes) wrong("there is no ground under %.1f m2 of the circle, for example at %.1f, %.1f (a material with the flag ground or floor)", holes * CELL * CELL, hole.x, hole.z);
    if (const float d = length(flat(s.view.eye)); d > ring + 3 || s.view.eye.y < 0.1f) wrong("the line view: the camera stands %.1f m from the middle at height %.1f", d, s.view.eye.y);
  }

  const size_t seats = s.seats.size(); if (seats < 26) wrong("%d places for the people who watch, 26 come", int(seats)); else if (seats < 40) hint("%d places for the people who watch, 40 to 60 would be good", int(seats)); int close = 0; for (auto& a : s.seats) close += length(flat(a.pos)) < 5.55f; if (close && !lot) wrong("%d people stand closer than 5.55 m: the men would fall over them", close);
  for (size_t i = 0; i < s.seats.size() && !lot; i++) for (size_t j = i + 1; j < s.seats.size(); j++) if (length(s.seats[i].pos - s.seats[j].pos) < 0.42f) { wrong("two people stand in each other at %.1f, %.1f", s.seats[i].pos.x, s.seats[i].pos.z); break; }
  for (auto& n : s.people) { if (!there(root + "characters/" + n + ".dfm")) wrong("nobody is called %s (assets/characters)", n.c_str()); else if (!there(root + "lite/" + n + ".dfl")) hint("no phone copy of %s yet", n.c_str()); } if (!s.people.empty() && s.people.size() < 8) hint("only %d different people watch", int(s.people.size()));
  std::set<std::string> asked; auto heard = [&](const std::string& n) { if (!asked.insert(n).second) return; auto it = sound.find(n); if (it == sound.end()) wrong("the sound %s is not in audio/sounds.txt: nothing will be heard", n.c_str()); else if (!it->second.empty()) wrong("the recording %s of the sound %s is missing", it->second.c_str(), n.c_str()); };
  for (auto& a : s.sounds) for (auto& n : a.names) heard(n); for (auto& k : s.sparks) if (!k.sound.empty()) heard(k.sound); if (!lot && s.sounds.empty()) hint("it is silent: no line sounds or source yet");
  printf("%-8s %7d triangles, %3d draws, %2d lamps, %2d glows, %2d to watch%s\n", id.c_str(), most[0], most[1], most[2], most[3], int(seats), lot ? "" : (", " + std::to_string(big).substr(0, 4) + " MB, for the phone " + std::to_string(little).substr(0, 3) + " MB").c_str());
}

int main(int argc, char** argv) {
  const auto sound = sounds(plat::assetRoot()); if (sound.empty()) { printf("audio/sounds.txt is missing\n"); return 1; } std::vector<int> all; if (argc > 1) for (int i = 1; i < argc; i++) all.push_back(placeIndex(argv[i])); else for (int i = 0; i < placeCount(); i++) { if (placeHere(i)) all.push_back(i); else printf("%-8s not built yet\n", placeAt(i).id.c_str()); }
  for (int i : all) { if (i < 0) { printf("no such place\n"); return 1; } check(i, sound); } printf("%s: %d things wrong, %d hints\n", gWrong ? "NOT GOOD" : "all good", gWrong, gHints); return gWrong ? 1 : 0;
}
