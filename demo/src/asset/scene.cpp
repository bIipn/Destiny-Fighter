#include "asset/scene.h"
#include <cstdio>
#include <cstdlib>
#include "asset/formats.h"
#include "platform/platform.h"

const SceneMark* Scene::mark(const char* n) const { for (auto& m : marks) if (m.name == n) return &m; return nullptr; }

bool loadScene(const char* path, Scene& s) {
  std::vector<u8> d; if (!readFile(path, d)) return false;
  s = Scene(); std::string all(d.begin(), d.end()); size_t i = 0; int ln = 0;
  auto meshIdx = [&](const std::string& n) { for (size_t k = 0; k < s.meshes.size(); k++) if (s.meshes[k].name == n) return int(k); return -1; };
  while (i < all.size()) {
    size_t e = all.find('\n', i); if (e == std::string::npos) e = all.size();
    std::string line = all.substr(i, e - i); i = e + 1; ln++; size_t h = line.find('#'); if (h != std::string::npos) line.resize(h);
    std::vector<std::string> w; std::string t; for (char c : line + " ") { if (c == ' ' || c == '\t' || c == '\r') { if (!t.empty()) w.push_back(t); t.clear(); } else t += c; }
    if (w.empty()) continue;
    auto num = [&](size_t k) { return k < w.size() ? strtof(w[k].c_str(), nullptr) : 0.0f; };
    auto opt = [&](const char* key) -> std::string { std::string k = std::string(key) + "="; for (auto& x : w) if (x.rfind(k, 0) == 0) return x.substr(k.size()); return ""; };
    auto rgb = [&](const std::string& v) { vec3 c{1, 1, 1}; if (!v.empty()) sscanf(v.c_str(), "%f,%f,%f", &c.x, &c.y, &c.z); return c; };
    const std::string& k = w[0]; bool ok = true;
    if (k == "mesh" && w.size() >= 3) { SceneMesh m; m.name = w[1]; m.file = w[2]; s.meshes.push_back(m); }
    else if (k == "lamp") { int m = meshIdx(w.size() > 1 ? w[1] : ""); if (m >= 0) { s.meshes[size_t(m)].lamp = {num(2), num(3), num(4)}; s.meshes[size_t(m)].hasLamp = true; } else ok = false; }
    else if (k == "put") { ScenePut p; p.mesh = meshIdx(w.size() > 1 ? w[1] : ""); p.pos = {num(2), num(3), num(4)}; p.yaw = num(5) * DEG; std::string sc = opt("scale"); if (!sc.empty()) p.scale = strtof(sc.c_str(), nullptr); p.tint = rgb(opt("tint")); p.on = atoi(opt("on").c_str()); if (p.mesh >= 0) s.puts.push_back(p); else ok = false; }
    else if (k == "truck") { SceneTruck p; p.mesh = meshIdx(w.size() > 1 ? w[1] : ""); p.pos = {num(2), num(3), num(4)}; p.yaw = num(5) * DEG; p.tint = rgb(opt("tint")); std::string l = opt("lamp"), pw = opt("power"); p.lamp = l == "led" ? LAMP_LED : l == "white" ? LAMP_WHITE : LAMP_WARM; if (!pw.empty()) p.power = strtof(pw.c_str(), nullptr); if (p.mesh >= 0) s.trucks.push_back(p); else ok = false; }
    else if (k == "seat" && w.size() >= 6) { SceneSeat a; a.kind = w[1] == "hood" ? SEAT_HOOD : w[1] == "bed" ? SEAT_BED : w[1] == "roof" ? SEAT_ROOF : w[1] == "tailgate" ? SEAT_TAILGATE : SEAT_STAND; a.pos = {num(2), num(3), num(4)}; a.yaw = num(5) * DEG; s.seats.push_back(a); }
    else if (k == "mark" && w.size() >= 6) { SceneMark m; m.name = w[1]; m.pos = {num(2), num(3), num(4)}; m.yaw = num(5) * DEG; s.marks.push_back(m); }
    else if (k == "glow" && w.size() >= 8) { SceneGlow g; g.pos = {num(1), num(2), num(3)}; g.color = {num(4), num(5), num(6)}; g.radius = num(7); s.glows.push_back(g); }
    else if (k == "flare" && w.size() >= 4) s.flare = {num(1), num(2), num(3)};
    else ok = false;
    if (!ok) logf("scene line %d not understood: %s", ln, line.c_str());
  }
  return true;
}
