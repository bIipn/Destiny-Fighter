#include "asset/scene.h"
#include <cstdio>
#include <cstdlib>
#include "asset/formats.h"
#include "platform/platform.h"

Scene::Scene() {                                                // the lot's three hours, and everybody else's until they say otherwise
  hour[0].top = {0.0016f, 0.0020f, 0.0042f}; hour[0].horizon = {0.0070f, 0.0078f, 0.0115f};
  SceneHour& e = hour[1]; e.top = {0.080f, 0.150f, 0.360f}; e.horizon = {1.02f, 0.50f, 0.20f}; e.sun = {-0.80f, 0.330f, -0.52f}; e.sunColor = {1.0f, 0.55f, 0.25f}; e.sunPower = 3.6f; e.fill = 0.62f; e.lamps = 0.36f; e.glows = 0.8f;
  SceneHour& d = hour[2]; d.top = {0.13f, 0.30f, 0.68f}; d.horizon = {0.66f, 0.78f, 0.92f}; d.sun = {0.42f, 0.78f, 0.46f}; d.sunColor = {1.0f, 0.95f, 0.86f}; d.sunPower = 3.2f; d.fill = 0.9f; d.lamps = 0.05f; d.glows = 0.25f;
}
const SceneMark* Scene::mark(const char* n) const { for (auto& m : marks) if (m.name == n) return &m; return nullptr; }
u32 Scene::hours() const { u32 all = 0; for (int i = 0; i < 3; i++) if (hour[i].told) all |= hourBit(i); return all ? all : AT_ANY_HOUR; }

static std::vector<std::string> words(const std::string& line) {      // "in quotes" is one word
  std::vector<std::string> w; std::string t; bool quoted = false, any = false;
  for (char c : line + " ") { if (c == '"') { quoted = !quoted; any = true; } else if (!quoted && (c == ' ' || c == '\t' || c == '\r')) { if (!t.empty() || any) w.push_back(t); t.clear(); any = false; } else t += c; }
  return w;
}
static std::vector<std::string> split(const std::string& list) { std::vector<std::string> out; std::string t; for (char c : list + ",") { if (c != ',') { t += c; continue; } if (!t.empty()) out.push_back(t); t.clear(); } return out; }

bool loadScene(const char* path, Scene& s) {
  std::vector<u8> d; if (!readFile(path, d)) return false;
  s = Scene(); std::string all(d.begin(), d.end()); size_t i = 0; int ln = 0;
  auto meshIdx = [&](const std::string& n) { for (size_t k = 0; k < s.meshes.size(); k++) if (s.meshes[k].name == n) return int(k); return -1; };
  while (i < all.size()) {
    size_t e = all.find('\n', i); if (e == std::string::npos) e = all.size();
    std::string line = all.substr(i, e - i); i = e + 1; ln++; size_t h = line.find('#'); if (h != std::string::npos) line.resize(h);
    const std::vector<std::string> w = words(line); if (w.empty()) continue;
    auto num = [&](size_t k) { return k < w.size() ? strtof(w[k].c_str(), nullptr) : 0.0f; };
    auto at = [&](size_t k) { return vec3{num(k), num(k + 1), num(k + 2)}; };
    auto opt = [&](const char* key) -> std::string { std::string k = std::string(key) + "="; for (auto& x : w) if (x.rfind(k, 0) == 0) return x.substr(k.size()); return ""; };
    auto val = [&](const char* key, float& to) { const std::string v = opt(key); if (!v.empty()) to = strtof(v.c_str(), nullptr); };
    auto tri = [&](const char* key, vec3& to) { const std::string v = opt(key); return !v.empty() && sscanf(v.c_str(), "%f,%f,%f", &to.x, &to.y, &to.z) == 3; };
    auto hours = [&](u32& to) { const std::string v = opt("hours"); if (v.empty()) return; to = 0; for (char c : v) to |= c == 'n' ? 1u : c == 's' ? 2u : c == 'd' ? 4u : 0u; };
    const std::string &k = w[0], what = w.size() > 1 ? w[1] : ""; bool ok = true;
    if (k == "mesh" && w.size() >= 3) { SceneMesh m; m.name = what; m.file = w[2]; m.phone = atoi(opt("phone").c_str()); s.meshes.push_back(m); }
    else if (k == "lamp") { int m = meshIdx(what); if (m >= 0) { s.meshes[size_t(m)].lamp = at(2); s.meshes[size_t(m)].hasLamp = true; } else ok = false; }
    else if (k == "put") { ScenePut p; p.mesh = meshIdx(what); p.pos = at(2); p.yaw = num(5) * DEG; val("scale", p.scale); tri("tint", p.tint); p.on = atoi(opt("on").c_str()); hours(p.hours); if (p.mesh >= 0) s.puts.push_back(p); else ok = false; }
    else if (k == "truck") { SceneTruck p; p.mesh = meshIdx(what); p.pos = at(2); p.yaw = num(5) * DEG; tri("tint", p.tint); const std::string l = opt("lamp"); p.lamp = l == "led" ? LAMP_LED : l == "white" ? LAMP_WHITE : LAMP_WARM; val("power", p.power); if (p.mesh >= 0) s.trucks.push_back(p); else ok = false; }
    else if (k == "seat" && w.size() >= 6) { SceneSeat a; a.kind = what == "hood" ? SEAT_HOOD : what == "bed" ? SEAT_BED : what == "roof" ? SEAT_ROOF : what == "tailgate" ? SEAT_TAILGATE : SEAT_STAND; a.pos = at(2); a.yaw = num(5) * DEG; a.calm = opt("calm") == "1"; a.who = opt("who"); tri("tint", a.tint); s.seats.push_back(a); }
    else if (k == "mark" && w.size() >= 6) { SceneMark m; m.name = what; m.pos = at(2); m.yaw = num(5) * DEG; s.marks.push_back(m); }
    else if (k == "glow" && w.size() >= 8) { SceneGlow g; g.pos = at(1); g.color = at(4); g.radius = num(7); hours(g.hours); s.glows.push_back(g); }
    else if (k == "flare" && w.size() >= 4) { s.flare = at(1); s.hasFlare = true; }
    else if (k == "title" && w.size() >= 3) { s.title = what; s.where = w[2]; }
    else if (k == "hour" && (what == "night" || what == "sunset" || what == "day")) {
      SceneHour& H = s.hour[what == "night" ? 0 : what == "sunset" ? 1 : 2]; H.told = true; tri("top", H.top); tri("horizon", H.horizon); tri("ground", H.ground); tri("sun", H.sun); tri("suncolor", H.sunColor); tri("glowcolor", H.glowColor); tri("glowdir", H.glowDir); tri("moondir", H.moonDir);
      val("sunpower", H.sunPower); val("fill", H.fill); val("lamps", H.lamps); val("glows", H.glows); val("moon", H.moon); val("stars", H.stars); val("clouds", H.clouds); val("haze", H.haze); val("beams", H.beams); val("exposure", H.exposure);
    }
    else if (k == "light" && w.size() >= 12) { SceneLight l; l.pos = at(1); l.dir = normalize(at(4) - l.pos); l.color = at(7); l.power = num(10); l.width = num(11); val("spread", l.spread); val("gap", l.gap); val("flicker", l.flicker); l.shadow = opt("shadow") != "0"; hours(l.hours); s.lights.push_back(l); }
    else if (k == "move" && w.size() >= 4) {
      SceneMove m; m.mesh = meshIdx(what); const std::string& how = w[2]; val("phase", m.phase); val("every", m.every); val("lasts", m.lasts); m.burn = opt("burn") == "1" && m.every > 0;
      if (how == "spin") { m.kind = MOVE_SPIN; m.axis = normalize(at(3)); m.much = num(6); } else if (how == "sway") { m.kind = MOVE_SWAY; m.much = num(3); m.seconds = num(4); } else if (how == "blink") { m.kind = MOVE_BLINK; m.seconds = num(3); } else if (how == "ride") { m.kind = MOVE_RIDE; m.axis = at(3); m.seconds = num(6); } else ok = false;
      if (m.seconds <= 0) m.seconds = 1; if (m.mesh < 0) ok = false; if (ok) s.moves.push_back(m);
    }
    else if (k == "smoke" && w.size() >= 10) { SceneSmoke m; m.pos = at(1); m.size = num(4); m.rate = num(5); m.rise = num(6); m.color = at(7); hours(m.hours); s.smokes.push_back(m); }
    else if (k == "sparks" && w.size() >= 9) { SceneSparks m; m.pos = at(1); m.kind = w[4] == "wheel" ? SPARKS_WHEEL : w[4] == "burst" ? SPARKS_BURST : SPARKS_FOUNTAIN; m.rate = num(5); m.color = at(6); val("every", m.every); val("lasts", m.lasts); val("phase", m.phase); val("size", m.size); tri("axis", m.axis); m.sound = opt("sound"); if (m.kind == SPARKS_BURST && m.every <= 0) m.every = 7; hours(m.hours); s.sparks.push_back(m); }
    else if (k == "people") for (size_t n = 1; n < w.size(); n++) s.people.push_back(w[n]);
    else if (k == "under") { s.under.kind = what == "stone" ? UNDER_STONE : what == "wood" ? UNDER_WOOD : what == "carpet" ? UNDER_CARPET : UNDER_DIRT; if (s.under.kind != UNDER_DIRT) s.under.gravel = s.under.wet = 0; val("dust", s.under.dust); val("gravel", s.under.gravel); val("wet", s.under.wet); }
    else if (k == "scatter" && w.size() >= 4) { SceneScatter c; c.mesh = meshIdx(what); c.count = int(num(2)); c.radius = num(3); if (c.mesh >= 0) s.scatters.push_back(c); else ok = false; }
    else if (k == "sounds") {                                   // a bed that goes on all the time, far sounds now and then, or both in one line
      for (int far = 0; far < 2; far++) { SceneSound a; a.names = split(opt(far ? "far" : "bed")); if (a.names.empty()) continue; a.every = far ? 20 : 0; if (far) val("every", a.every); val("gain", a.gain); a.placed = tri("at", a.pos); hours(a.hours); s.sounds.push_back(a); }
    }
    else if (k == "source" && w.size() >= 5) { SceneSound a; a.names = {what}; a.pos = at(2); a.placed = true; val("every", a.every); val("gain", a.gain); hours(a.hours); s.sounds.push_back(a); }
    else if (k == "ring" && w.size() >= 2) s.ring = num(1);
    else if (k == "view" && w.size() >= 7) { s.view.eye = at(1); s.view.at = at(4); if (w.size() > 7) s.view.fov = num(7); }
    else ok = false;
    if (!ok) { s.odd++; logf("%s, line %d not understood: %s", path, ln, line.c_str()); }
  }
  return true;
}
