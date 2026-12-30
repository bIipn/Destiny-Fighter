// Renders still pictures of the arena at night without a window, to judge and tune the lighting.
//   night <out.png> [--cam x,y,z,tx,ty,tz,fov] [--size WxH] [--frames N] [--time t] [--hits] [--read k] [--crowd N]
#include <cstdio>
#include <cstdlib>
#include <string>
#include <vector>
#include "asset/scene.h"
#include "gfx/render.h"
#include "platform/platform.h"

int main(int argc, char** argv) {
  std::string out = argc > 1 ? argv[1] : "night.png"; float c[7] = {3.6f, 1.35f, 0.2f, 0, 1.12f, 0, 40}; int W = 1280, H = 720, frames = 24, crowd = 0; float time = 1.0f, read = 0; bool hits = false; std::string chars[2] = {"characters/boone.dfm", "characters/truck.dfm"}, clips[2]; std::string scenePath = "env/scene.txt"; float ap = 0;
  for (int i = 2; i < argc; i++) {
    std::string a = argv[i]; auto next = [&] { return i + 1 < argc ? argv[++i] : (char*)""; };
    if (a == "--cam") sscanf(next(), "%f,%f,%f,%f,%f,%f,%f", c, c + 1, c + 2, c + 3, c + 4, c + 5, c + 6); else if (a == "--size") sscanf(next(), "%dx%d", &W, &H); else if (a == "--frames") frames = atoi(next()); else if (a == "--time") time = strtof(next(), nullptr); else if (a == "--hits") hits = true;
    else if (a == "--read") read = strtof(next(), nullptr); else if (a == "--crowd") crowd = atoi(next()); else if (a == "--a") chars[0] = next(); else if (a == "--b") chars[1] = next(); else if (a == "--clipa") clips[0] = next(); else if (a == "--clipb") clips[1] = next(); else if (a == "--aperture") ap = strtof(next(), nullptr);
  }
  if (!plat::headlessContext(W, H)) { printf("no graphics here\n"); return 1; }
  if (!gfx::init({})) return 1;
  std::string root = plat::assetRoot(); gfx::loadMaterialFile((root + "materials/env.txt").c_str()); gfx::loadMaterialFile((root + "materials/characters.txt").c_str());
  Scene s; if (!loadScene((root + scenePath).c_str(), s)) return 1;
  std::vector<int> em; for (auto& m : s.meshes) em.push_back(gfx::addModel((root + "env/" + m.file).c_str()));
  std::vector<gfx::Prop> st; for (auto& p : s.puts) st.push_back({em[size_t(p.mesh)], p.pos, yawQuat(p.yaw), p.scale, p.tint});
  gfx::Frame f; Rng rng(5);
  for (auto& t : s.trucks) {
    gfx::Prop p{em[size_t(t.mesh)], t.pos, yawQuat(t.yaw), 1, t.tint}; p.light = int(f.lights.size()); st.push_back(p); vec3 l = s.meshes[size_t(t.mesh)].lamp; gfx::Light L; L.pos = t.pos + rotate(yawQuat(t.yaw), {0, l.y, l.z}); L.dir = normalize(rotate(yawQuat(t.yaw), {0, -0.02f, 1})); L.gap = fabsf(l.x) * 2;
    L.color = t.lamp == LAMP_LED ? vec3{0.86f, 0.94f, 1.12f} : t.lamp == LAMP_WHITE ? vec3{1.0f, 0.97f, 0.90f} : vec3{1.0f, 0.80f, 0.56f}; L.power = t.power * 26; f.lights.push_back(L);
  }
  gfx::setStatic(st); for (auto& g : s.glows) f.glows.push_back({g.pos, g.color, g.radius});
  f.cam.eye = {c[0], c[1], c[2]}; f.cam.at = {c[3], c[4], c[5]}; f.cam.fov = c[6] * DEG; f.cam.aperture = ap; f.cam.focus = length(f.cam.at - f.cam.eye); f.look.read = read;
  // the angle cheat: front light down, back light up
  vec3 view = normalize(flat(f.cam.at - f.cam.eye)); for (auto& l : f.lights) { float k = dot(flat(l.dir), view); l.power *= k > 0 ? lerpf(1.0f, 0.24f, smoothstepf(0.0f, 0.9f, k)) : lerpf(1.0f, 1.45f, smoothstepf(0.0f, 0.9f, -k)); }
  Target pic; pic.create(W, H, {GL_RGBA8});
  int cm[2]; Clip cl[2]; Pose ps[2]; std::vector<xform> bones[2]; for (int i = 0; i < 2; i++) { cm[i] = gfx::addModel((root + chars[i]).c_str()); if (!clips[i].empty()) loadClip(clips[i].c_str(), cl[i]); bones[i].resize(NUM_BONES); if (cm[i] < 0) return 1; }
  if (hits) { gfx::wound(0, cm[0], {0.03f, 1.62f, 0.10f}, 0.05f, {0.9f, 0.6f, 0, 0}, 3, 1.6f); gfx::wound(1, cm[1], {-0.05f, 1.72f, 0.10f}, 0.06f, {0.6f, 0.9f, 0, 0}, 5, 1); gfx::groundMark(0.4f, 0.5f, 0.30f, 0.36f, 0.4f, {0.9f, 0, 0, 0}, 1, 4); gfx::groundMark(0, 0, 1.4f, 1.2f, 0.4f, {0, 0.7f, 0, 0}, 0, 4); }
  std::vector<std::vector<xform>> cb(static_cast<size_t>(crowd)); std::vector<int> cw; std::vector<vec3> cp; std::vector<float> cy; for (int i = 0; i < crowd; i++) { float a = rng.range(0, TAU), r = rng.range(5.4f, 6.6f); cp.push_back({sinf(a) * r, 0, cosf(a) * r}); cy.push_back(a + PI + rng.range(-0.3f, 0.3f)); cw.push_back(cm[rng.i(2)]); cb[size_t(i)].resize(NUM_BONES); }
  for (int fr = 0; fr < frames; fr++) {
    f.time = time + fr / 60.0f; f.cut = fr == 0; f.people.clear();
    for (int i = 0; i < 2; i++) { if (cl[i].frames.empty()) for (auto& q : ps[i].q) q = {}; else sampleClip(cl[i], f.time, ps[i]); const Mesh& m = gfx::mesh(cm[i]); if (cl[i].frames.empty()) for (int b = 0; b < NUM_BONES; b++) ps[i].q[b] = m.bindLocal[size_t(b)].q, ps[i].hip = {0, 1, 0}; else for (int b = NUM_BODY_BONES; b < NUM_BONES; b++) ps[i].q[b] = m.bindLocal[size_t(b)].q; poseToWorld(m, ps[i], {yawQuat(i ? PI : 0), {0, 0, i ? 0.55f : -0.55f}}, 1, bones[i].data()); gfx::Person p; p.model = cm[i]; p.key = i; p.bones = bones[i].data(); p.sweat = 0.55f; p.wounds = i; f.people.push_back(p); }
    for (int i = 0; i < crowd; i++) { const Mesh& m = gfx::mesh(cw[size_t(i)]); Pose q = ps[cw[size_t(i)] == cm[0] ? 0 : 1]; poseToWorld(m, q, {yawQuat(cy[size_t(i)]), cp[size_t(i)]}, 1, cb[size_t(i)].data()); gfx::Person p; p.model = cw[size_t(i)]; p.key = 100 + i; p.bones = cb[size_t(i)].data(); f.people.push_back(p); }
    f.sprites.clear(); Rng sr(9); for (int i = 0; i < 60; i++) { gfx::Sprite q; q.pos = {sr.range(-2, 2), sr.range(0.02f, 0.6f), sr.range(-2, 2)}; q.size = sr.range(0.10f, 0.45f); q.color = {0.75f, 0.66f, 0.52f}; q.alpha = 0.05f; q.turn = sr.f(); f.sprites.push_back(q); }
    gfx::draw(f, W, H, pic.fbo); if (fr < 2 || fr == frames - 1) { glFinish(); auto& t = gfx::timing(); printf("frame %d: %.0f ms, %d draws, %dk triangles\n", fr, t.ms, t.draws, t.tris / 1000); }
  }
  glCheck("night"); std::vector<u8> px(size_t(W) * size_t(H) * 4); glBindFramebuffer(GL_FRAMEBUFFER, pic.fbo); glReadPixels(0, 0, W, H, GL_RGBA, GL_UNSIGNED_BYTE, px.data()); for (size_t i = 3; i < px.size(); i += 4) px[i] = 255;
  return savePng(out.c_str(), W, H, px.data(), true) ? 0 : 1;
}
