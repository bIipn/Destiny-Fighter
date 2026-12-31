#include "game/library.h"
#include <memory>
#include <unordered_map>
#include "asset/material.h"
#include "gfx/render.h"
#include "platform/platform.h"

namespace game {
namespace {
std::unordered_map<std::string, std::unique_ptr<Clip>> gClips; std::unordered_map<std::string, int> gPeople; Arena gArena; Clip gStill;
std::string root() { return plat::assetRoot(); }
}

const Clip* findClip(const char* p) {
  auto it = gClips.find(p); if (it != gClips.end()) return it->second.get();
  auto c = std::make_unique<Clip>(); if (!loadClip((root() + "anim/" + p + ".dfa").c_str(), *c) || c->frames.empty()) { gClips[p] = nullptr; return nullptr; }
  c->name = p; return (gClips[p] = std::move(c)).get();
}
void forgetMissing() { for (auto it = gClips.begin(); it != gClips.end();) it = it->second ? std::next(it) : gClips.erase(it); }
const Clip* clip(const char* p) { const bool known = gClips.find(p) != gClips.end(); if (const Clip* c = findClip(p)) return c; if (!known) logf("clip missing: %s", p); return &gStill; }
const Clip* clip(const char* p, const char* fallback) { const Clip* c = findClip(p); return c ? c : clip(fallback); }

int person(const char* n) { auto it = gPeople.find(n); if (it != gPeople.end()) return it->second; return gPeople[n] = gfx::addModel((root() + "characters/" + n + ".dfm").c_str()); }
bool fetch(const char* n) { if (gPeople.count(n)) return true; return gfx::ready((std::string(n) + "_").c_str()); }
void release(const char* n) { auto it = gPeople.find(n); if (it == gPeople.end()) return; gfx::dropModel(it->second); gPeople.erase(it); }
const Mesh& meshOf(int m) { return gfx::mesh(m); }

bool loadLibrary() {
  double t0 = plat::seconds(); gStill.name = "still"; gStill.frames.resize(1); gStill.flags = DFA_LOOP; for (auto& f : gStill.frames) { memset(&f, 0, sizeof f); f.hip[1] = 1; for (auto& q : f.rot) q[3] = 32767; }
  gfx::loadMaterialFile((root() + "materials/characters.txt").c_str()); gfx::loadMaterialFile((root() + "materials/env.txt").c_str()); for (const char* more : {"materials/fighters.txt", "materials/creatures.txt"}) gfx::loadMaterialFile((root() + more).c_str(), MAT_FIGHTER);
  std::vector<u8> list; if (readFile((root() + "anim/clips.txt").c_str(), list)) { std::string s(list.begin(), list.end()), w; for (char ch : s + "\n") { if (ch == '\n' || ch == '\r' || ch == ' ') { if (!w.empty() && w[0] != '#') { size_t dot = w.rfind(".dfa"); if (dot != std::string::npos) w.resize(dot); clip(w.c_str()); } w.clear(); } else w += ch; } }
  gArena.ok = loadScene((root() + "env/scene.txt").c_str(), gArena.scene); for (auto& m : gArena.scene.meshes) gArena.models.push_back(gfx::addModel((root() + "env/" + m.file).c_str()));
  logf("library: %d clips, arena %s, %.1f s", int(gClips.size()), gArena.ok ? "ready" : "MISSING", plat::seconds() - t0); return gArena.ok;
}
Arena& arena() { return gArena; }
int arenaModel(const char* n) { for (size_t i = 0; i < gArena.scene.meshes.size(); i++) if (gArena.scene.meshes[i].name == n) return gArena.models[i]; return -1; }
vec3 markPos(const char* n, vec3 f) { const SceneMark* m = gArena.scene.mark(n); return m ? m->pos : f; }
float markYaw(const char* n, float f) { const SceneMark* m = gArena.scene.mark(n); return m ? m->yaw : f; }
}
