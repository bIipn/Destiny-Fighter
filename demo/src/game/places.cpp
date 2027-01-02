#include "game/places.h"
#include <cstdio>
#include <cstring>
#include "gfx/render.h"
#include "platform/platform.h"

namespace game {
namespace {
std::vector<Place> gPlaces = {
  {"lot", "THE FLARE STACK ICEHOUSE", "Sorrel County, Texas"},
  {"plaza", "THE PLAZA", "Tierra Quemada, Jalisco, Mexico"},
  {"zalbari", "THE HIGH YARD", "Zalbari, Dagestan, Russia"},
  {"twelve", "THE TWELVE", "Silver Mesa Arena, Neon Basin, Nevada", hourBit(0)},
};
Arena gArena; std::vector<bool> gNeeded; size_t gNext = 0;      // gNext: the mesh that comes next
std::string folder(int i) { return i == LOT ? "env/" : "env/" + gPlaces[size_t(i)].id + "/"; }
std::string root() { return plat::assetRoot(); }
bool there(const std::string& p) { FILE* f = fopen((root() + p).c_str(), "rb"); if (f) fclose(f); return f; }

// What one hour of a place takes. The lot keeps everything: the story holds some of it in its hands.
std::vector<bool> needed(const Scene& s, int place, int hour) {
  std::vector<bool> n(s.meshes.size(), place == LOT); const u32 now = hourBit(hour);
  for (auto& p : s.puts) if (p.hours & now) n[size_t(p.mesh)] = true; for (auto& t : s.trucks) n[size_t(t.mesh)] = true; for (auto& c : s.scatters) n[size_t(c.mesh)] = true; return n;
}
}  // namespace

int placeCount() { return int(gPlaces.size()); }
const Place& placeAt(int i) { return gPlaces[size_t(i >= 0 && i < placeCount() ? i : LOT)]; }
int placeIndex(const char* id) {
  for (int i = 0; i < placeCount(); i++) if (gPlaces[size_t(i)].id == id) return i; if (!*id || !there(std::string("env/") + id + "/scene.txt")) return -1;
  Scene s; loadScene((root() + "env/" + id + "/scene.txt").c_str(), s); gPlaces.push_back({id, s.title.empty() ? id : s.title, s.where, s.hours()}); return placeCount() - 1;
}
int hourAt(int i, int wish) { const u32 can = placeAt(i).hours; for (int k = 0; k < 3; k++) if (can & hourBit((wish + k) % 3)) return (wish + k) % 3; return wish; }
bool placeHere(int i) { return i >= 0 && i < placeCount() && there(folder(i) + "scene.txt"); }
bool placeOffered(int i) { return placeHere(i) || there(postcard(i, hourAt(i, 0))); }
std::string postcard(int i, int hour) { return "ui/places/" + (i == ANY ? std::string("any") : placeAt(i).id) + "_" + std::to_string(hour) + ".jpg"; }

Arena& arena() { return gArena; }
void beginPlace(int i, int hour) {
  Arena& A = gArena; if (!placeHere(i)) { logf("no files for %s: the lot it is", placeAt(i).id.c_str()); i = LOT; }
  if (i != A.place) {                                           // everything goes
    gfx::setStatic({}); gfx::clearScatter(); for (int m : A.models) gfx::dropModel(m); A = Arena(); A.place = i;
    if (i != LOT) gfx::loadMaterialFolder(folder(i).c_str()); A.ok = loadScene((root() + folder(i) + "scene.txt").c_str(), A.scene); A.models.assign(A.scene.meshes.size(), -1);
  }
  hour = hourAt(i, hour);
  A.hour = hour; gNext = 0; gNeeded = needed(A.scene, i, hour); for (size_t m = 0; m < A.models.size(); m++) if (!gNeeded[m] && A.models[m] >= 0) { gfx::setStatic({}); gfx::dropModel(A.models[m]); A.models[m] = -1; }
}
bool stepPlace(double seconds) {
  Arena& A = gArena; const double t0 = plat::seconds();
  for (; gNext < A.models.size(); gNext++) {
    if (!gNeeded[gNext] || A.models[gNext] >= 0) continue; const std::string file = root() + folder(A.place) + A.scene.meshes[gNext].file;
    for (;;) { const int k = gfx::openAhead(file.c_str()); if (k == 2) break; if ((!k && !OPENS_ALONE) || plat::seconds() - t0 > seconds) return false; }
    A.models[gNext] = gfx::addModel(file.c_str()); if (plat::seconds() - t0 > seconds) { gNext++; return gNext >= A.models.size(); }
  }
  return true;
}
bool loadPlace(int i, int hour) {
  const double t0 = plat::seconds(); beginPlace(i, hour); Arena& A = gArena; int n = 0;
  for (; gNext < A.models.size(); gNext++) if (gNeeded[gNext] && A.models[gNext] < 0) { A.models[gNext] = gfx::addModel((root() + folder(A.place) + A.scene.meshes[gNext].file).c_str()); n++; }
  logf("%s: %s, %d models, %.1f s", placeAt(A.place).id.c_str(), A.ok ? "ready" : "MISSING", n, plat::seconds() - t0); return A.ok;
}
int arenaModel(const char* n) { for (size_t i = 0; i < gArena.scene.meshes.size(); i++) if (gArena.scene.meshes[i].name == n) return gArena.models[i]; return -1; }
vec3 markPos(const char* n, vec3 f) { const SceneMark* m = gArena.scene.mark(n); return m ? m->pos : f; }
float markYaw(const char* n, float f) { const SceneMark* m = gArena.scene.mark(n); return m ? m->yaw : f; }
}
