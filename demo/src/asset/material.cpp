#include "asset/material.h"
#include <cstdio>
#include <cstdlib>
#include "asset/formats.h"

static vec3 parse3(const std::string& s) { vec3 v; if (sscanf(s.c_str(), "%f,%f,%f", &v.x, &v.y, &v.z) == 1) v = {v.x, v.x, v.x}; return v; }

bool loadMaterials(const char* path, std::unordered_map<std::string, MaterialDef>& out) {
  std::vector<u8> d; if (!readFile(path, d)) return false;
  std::string all(d.begin(), d.end()); size_t i = 0;
  while (i < all.size()) {
    size_t e = all.find('\n', i); if (e == std::string::npos) e = all.size();
    std::string line = all.substr(i, e - i); i = e + 1; size_t h = line.find('#'); if (h != std::string::npos) line.resize(h);
    std::vector<std::string> w; std::string t; for (char c : line + " ") { if (c == ' ' || c == '\t' || c == '\r') { if (!t.empty()) w.push_back(t); t.clear(); } else t += c; }
    if (w.empty()) continue;
    MaterialDef m; m.name = w[0]; bool hasOrm = false;
    for (size_t k = 1; k < w.size(); k++) {
      size_t q = w[k].find('='); if (q == std::string::npos) continue; std::string a = w[k].substr(0, q), b = w[k].substr(q + 1);
      if (a == "albedo") m.albedo = b; else if (a == "normal") m.normal = b; else if (a == "orm") { m.orm = b; hasOrm = true; } else if (a == "emissive") m.emissive = b;
      else if (a == "tint") m.tint = parse3(b); else if (a == "glow") m.glow = parse3(b); else if (a == "glowk") m.glowK = strtof(b.c_str(), nullptr);
      else if (a == "rough") m.rough = strtof(b.c_str(), nullptr); else if (a == "metal") m.metal = strtof(b.c_str(), nullptr); else if (a == "tile") m.tile = strtof(b.c_str(), nullptr); else if (a == "bump") m.bump = strtof(b.c_str(), nullptr);
      else if (a == "flags") {
        if (b.find("char") != std::string::npos) m.flags |= MAT_CHAR;
        if (b.find("alpha") != std::string::npos) m.flags |= MAT_ALPHA;
        if (b.find("twoside") != std::string::npos) m.flags |= MAT_TWOSIDE;
        if (b.find("ground") != std::string::npos) m.flags |= MAT_GROUND;
        if (b.find("glass") != std::string::npos) m.flags |= MAT_GLASS;
        if (b.find("noshadow") != std::string::npos) m.flags |= MAT_NOSHADOW;
        if (b.find("floor") != std::string::npos) m.flags |= MAT_GROUND | MAT_LAID;
        if (b.find("laid") != std::string::npos) m.flags |= MAT_LAID;
        if (b.find("painted") != std::string::npos) m.flags |= MAT_PAINTED | MAT_NOSHADOW;
        if (b.find("large") != std::string::npos) m.flags |= MAT_LARGE;
        if (b.find("thin") != std::string::npos) m.flags |= MAT_THIN;
        if (b.find("sheer") != std::string::npos) m.flags |= MAT_SHEER | MAT_ALPHA | MAT_NOSHADOW;
      }
    }
    if (!hasOrm && line.find("metal=") == std::string::npos) m.metal = 0;   // plain materials are not metal unless they say so
    if ((m.flags & MAT_CHAR) && line.find("metal=") == std::string::npos) m.metal = 0;
    if (!hasOrm && line.find("rough=") == std::string::npos) m.rough = 0.8f;
    out[m.name] = m;
  }
  return true;
}
