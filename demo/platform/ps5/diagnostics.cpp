// SPDX-License-Identifier: GPL-3.0-or-later
#include "diagnostics.h"
#include <atomic>
#include <cstdarg>
#include <cstdio>
#include <string>
#include <unordered_map>
#include <vector>
#include "anim/skin.h"
#include "asset/formats.h"
#include "asset/material.h"
#include "gfx/gpu.h"
#include "platform/platform.h"
#include "ps5_font.h"

namespace {
constexpr float PW = 1920, PH = 1080;                                      // everything is laid out on this page and scaled to the screen
constexpr vec4 kWhite{0.93f, 0.91f, 0.87f, 1}, kGrey{0.58f, 0.57f, 0.55f, 1}, kDim{0.34f, 0.33f, 0.32f, 1}, kGreen{0.47f, 0.84f, 0.51f, 1}, kAmber{1, 0.74f, 0.35f, 1}, kRed{1, 0.41f, 0.33f, 1};

// ---------------------------------------------------------------- text and boxes, all in one draw call
struct Flat {
  struct Corner { float x, y, u, v; float c[4]; }; std::vector<Corner> v; Shader shader; GLuint atlas = 0, vao = 0, vbo = 0;
  static constexpr int AW = 16 * 32, AH = 6 * 24 + 6 * 32 + 8;             // small letters on top, big ones below, a white strip at the bottom
  bool start() {
    Image im; im.w = AW; im.h = AH; im.px.assign(size_t(AW) * AH * 4, 255);
    for (int k = 0; k < 95; k++) for (int big = 0; big < 2; big++) {
      int gw = big ? 16 : 12, gh = big ? 32 : 24, ox = (k % 16) * gw, oy = (big ? 144 : 0) + (k / 16) * gh; const uint16_t* rows = big ? kFont16x32[k] : kFont12x24[k];
      for (int y = 0; y < gh; y++) for (int x = 0; x < gw; x++) im.px[(size_t(oy + y) * AW + size_t(ox + x)) * 4 + 3] = rows[y] & (0x8000 >> x) ? 255 : 0;
    }
    atlas = uploadTexture(im, TEX_CLAMP | TEX_NOMIP | TEX_NEAREST);
    glGenVertexArrays(1, &vao); glGenBuffers(1, &vbo); glBindVertexArray(vao); glBindBuffer(GL_ARRAY_BUFFER, vbo);
    for (GLuint i = 0; i < 2; i++) { glEnableVertexAttribArray(i); glVertexAttribPointer(i, 4, GL_FLOAT, GL_FALSE, sizeof(Corner), reinterpret_cast<void*>(size_t(i) * 16)); }
    return shader.source("test page text", "layout(location = 0) in vec4 aPosUv; layout(location = 1) in vec4 aColor; out vec2 vUv; out vec4 vColor;\nvoid main() { vUv = aPosUv.zw; vColor = aColor; gl_Position = vec4(aPosUv.x / 960.0 - 1.0, 1.0 - aPosUv.y / 540.0, 0.0, 1.0); }\n",
                         "in vec2 vUv; in vec4 vColor; uniform sampler2D uAtlas; out vec4 oColor;\nvoid main() { oColor = vec4(vColor.rgb, vColor.a * texture(uAtlas, vUv).a); }\n");
  }
  void quad(float x, float y, float w, float h, float u0, float v0, float u1, float v1, vec4 c) {
    Corner a{x, y, u0, v0, {c.x, c.y, c.z, c.w}}, b = a, d = a, e = a; b.x = x + w; b.u = u1; d.y = y + h; d.v = v1; e.x = x + w; e.u = u1; e.y = y + h; e.v = v1;
    for (const Corner& k : {a, b, d, d, b, e}) v.push_back(k);
  }
  void box(float x, float y, float w, float h, vec4 c) { float u = 0.5f, w1 = (AH - 4.0f) / AH; quad(x, y, w, h, u, w1, u, w1, c); }
  float text(float x, float y, const char* s, vec4 c, bool big = false) {
    float gw = big ? 16 : 12, gh = big ? 32 : 24;
    for (; *s; s++, x += gw) { int k = u8(*s) < 32 || u8(*s) > 126 ? '?' - 32 : *s - 32; if (k) quad(x, y, gw, gh, float(k % 16) * gw / AW, ((big ? 144 : 0) + float(k / 16) * gh) / AH, float(k % 16 + 1) * gw / AW, ((big ? 144 : 0) + float(k / 16 + 1) * gh) / AH, c); }
    return x;
  }
  float textf(float x, float y, vec4 c, const char* fmt, ...) __attribute__((format(printf, 5, 6))) { char s[300]; va_list a; va_start(a, fmt); vsnprintf(s, sizeof s, fmt, a); va_end(a); return text(x, y, s, c); }
  void log(float x, float y, float bottom, const char* s) {                 // the last lines that fit, long ones cut
    const char* end = s + strlen(s); while (end > s && end[-1] == '\n') end--;
    const char* p = end; for (int room = int((bottom - y) / 26); p > s && room; p--) if (p[-1] == '\n' && !--room) break;
    for (char row[145]; p < end; y += 26) { const char* e = p; while (e < end && *e != '\n') e++; snprintf(row, sizeof row, "%.*s", int(e - p), p); text(x, y, row, strstr(row, "FAILED") || strstr(row, "FATAL") || strstr(row, "CRASH") ? kRed : kGrey); p = e + 1; }
  }
  void draw() {
    if (v.empty()) return;
    glDisable(GL_DEPTH_TEST); glDisable(GL_CULL_FACE); glEnable(GL_BLEND); glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA); shader.use(); shader.tex("uAtlas", 0, atlas);
    glBindVertexArray(vao); glBindBuffer(GL_ARRAY_BUFFER, vbo); glBufferData(GL_ARRAY_BUFFER, GLsizeiptr(v.size() * sizeof(Corner)), v.data(), GL_STREAM_DRAW); glDrawArrays(GL_TRIANGLES, 0, GLsizei(v.size())); glDisable(GL_BLEND); v.clear();
  }
  void stop() { glDeleteTextures(1, &atlas); glDeleteBuffers(1, &vbo); glDeleteVertexArrays(1, &vao); if (shader.id) glDeleteProgram(shader.id); }
};

// ---------------------------------------------------------------- the person
struct Person {
  struct Part { GLuint albedo, normal, orm; vec3 tint; bool cut, head; u32 first, count; };
  std::string name, note = "no character could be read"; Mesh mesh; Clip clip; bool moves = false, bad = true; std::vector<Part> parts; std::vector<Vertex> skin; std::vector<xform> bones; std::vector<GLuint> owned; Shader shader; GLuint vao = 0, vbo = 0, ibo = 0;
  GLuint picture(const std::string& file, u32 flags, GLuint none, int& missing) { if (file.empty()) return none; GLuint t = loadTexture((std::string(plat::assetRoot()) + file).c_str(), flags); if (!t) { missing++; return none; } owned.push_back(t); return t; }
  bool start() {
    double t0 = plat::seconds(); std::string root = plat::assetRoot();
    for (const char* n : {"boone", "truck", "lonnie"}) if (loadMesh((root + "characters/" + n + ".dfm").c_str(), mesh) && !mesh.verts.empty()) { name = n; break; }
    if (name.empty()) return false;
    moves = loadClip((root + "anim/" + name + "/stance.dfa").c_str(), clip) && !clip.frames.empty();
    std::unordered_map<std::string, MaterialDef> defs; bool haveMaterials = loadMaterials((root + "materials/characters.txt").c_str(), defs); double t1 = plat::seconds();
    GLuint grey = solidTexture(150, 140, 132, 255), flat = solidTexture(128, 128, 255, 255), dull = solidTexture(255, 190, 0, 255); for (GLuint t : {grey, flat, dull}) owned.push_back(t);
    int missing = 0;
    for (const Submesh& s : mesh.subs) {
      auto it = defs.find(s.material); MaterialDef d = it != defs.end() ? it->second : MaterialDef();
      parts.push_back({picture(d.albedo, TEX_SRGB, grey, missing), picture(d.normal, 0, flat, missing), picture(d.orm, 0, dull, missing), d.tint, (d.flags & MAT_ALPHA) != 0, s.material.find("head") != std::string::npos, s.first, s.count});
    }
    double t2 = plat::seconds();
    bool ok = shader.source("test page person",
      "layout(location = 0) in vec3 aPos; layout(location = 1) in vec3 aNormal; layout(location = 2) in vec4 aTangent; layout(location = 3) in vec2 aUv;\nuniform mat4 uViewProj; out vec3 vPos, vNormal; out vec4 vTangent; out vec2 vUv;\n"
      "void main() { vPos = aPos; vNormal = aNormal; vTangent = aTangent; vUv = aUv; gl_Position = uViewProj * vec4(aPos, 1.0); }\n",
      "in vec3 vPos, vNormal; in vec4 vTangent; in vec2 vUv; uniform sampler2D uAlbedo, uNormal, uOrm; uniform vec3 uTint, uEye, uLamp[2]; uniform float uCut; out vec4 oColor;\n"
      "void main() {\n"
      "  vec4 a = texture(uAlbedo, vUv); if (uCut > 0.5 && a.a < 0.5) discard;\n"
      "  vec3 orm = texture(uOrm, vUv).rgb, t = texture(uNormal, vUv).xyz * 2.0 - 1.0, n = normalize(vNormal), g = normalize(vTangent.xyz - n * dot(n, vTangent.xyz)), b = cross(n, g) * vTangent.w;\n"
      "  if (!gl_FrontFacing) n = -n;\n"
      "  n = normalize(g * t.x + b * t.y + n * t.z); vec3 v = normalize(uEye - vPos), base = a.rgb * uTint, c = base * (0.012 + 0.012 * n.y) * orm.r;\n"
      "  for (int i = 0; i < 2; i++) { vec3 d = uLamp[i] - vPos; float r = dot(d, d); vec3 l = d / sqrt(r), h = normalize(l + v); float gloss = mix(90.0, 6.0, orm.g);\n"
      "    c += (base + 0.045 * (gloss + 8.0) / 8.0 * pow(max(dot(n, h), 0.0), gloss)) * max(dot(n, l), 0.0) * (i == 0 ? vec3(1.0, 0.86, 0.66) * 13.0 : vec3(0.7, 0.85, 1.0) * 9.0) / r; }\n"
      "  c = c / (1.0 + c * 0.45); oColor = vec4(pow(c, vec3(1.0 / 2.2)), 1.0);\n}\n");
    double t3 = plat::seconds();
    glGenVertexArrays(1, &vao); glGenBuffers(1, &vbo); glGenBuffers(1, &ibo); glBindVertexArray(vao); glBindBuffer(GL_ARRAY_BUFFER, vbo); const int st = sizeof(Vertex);
    const struct { GLint n; size_t at; } a[] = {{3, offsetof(Vertex, pos)}, {3, offsetof(Vertex, normal)}, {4, offsetof(Vertex, tangent)}, {2, offsetof(Vertex, uv)}};
    for (GLuint i = 0; i < 4; i++) { glEnableVertexAttribArray(i); glVertexAttribPointer(i, a[i].n, GL_FLOAT, GL_FALSE, st, reinterpret_cast<void*>(a[i].at)); }
    glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, ibo); glBufferData(GL_ELEMENT_ARRAY_BUFFER, GLsizeiptr(mesh.indices.size() * 4), mesh.indices.data(), GL_STATIC_DRAW);
    char s[260]; snprintf(s, sizeof s, "%s, %d triangles, %d pictures%s%s%s; read in %.0f ms, pictures %.0f ms, shader %.1f ms", name.c_str(), int(mesh.indices.size() / 3), int(owned.size()) - 3, haveMaterials ? "" : ", NO MATERIAL LIST", missing ? ", SOME PICTURES MISSING" : "", ok ? "" : ", SHADER FAILED", (t1 - t0) * 1000, (t2 - t1) * 1000, (t3 - t2) * 1000);
    note = s; bad = !ok || missing || !haveMaterials; logf("test page: %s", s); bones.resize(NUM_BONES); return ok;
  }
  void draw(float time, int w, int h) {
    if (!shader.id || !vao) return;
    Pose p; bindPose(mesh, p); if (moves) { Pose c = p; sampleClip(clip, time, c); for (int b = NUM_BODY_BONES; b < NUM_BONES; b++) c.q[b] = p.q[b]; p = c; }      // clips only move the body, not the face
    xform at; at.p = {0, 0, 0}; at.q = axisAngle({0, 1, 0}, time * 0.5f); poseToWorld(mesh, p, at, 1, bones.data()); skinMesh(mesh, bones.data(), 1, nullptr, skin);
    // The person stands in the right third of the page.
    vec3 eye{0, 1.25f, 4.6f}; mat4 vp = perspective(30 * DEG, float(w) / float(h), 0.1f, 50) * lookAt(eye, {0, 0.98f, 0}, {0, 1, 0}); for (int i = 0; i < 4; i++) { vp.m[i * 4] += 0.52f * vp.m[i * 4 + 3]; vp.m[i * 4 + 1] += 0.06f * vp.m[i * 4 + 3]; }      // to the right, and his boots above the line
    vec3 lamps[2] = {{2.2f, 1.6f, 2.6f}, {-2.4f, 2.0f, -1.6f}};
    glEnable(GL_DEPTH_TEST); glDepthFunc(GL_LEQUAL); glDepthMask(GL_TRUE); glDisable(GL_CULL_FACE); glDisable(GL_BLEND); shader.use(); shader.m4("uViewProj", vp); shader.v3("uEye", eye); glUniform3fv(shader.loc("uLamp"), 2, &lamps[0].x);
    glBindVertexArray(vao); glBindBuffer(GL_ARRAY_BUFFER, vbo); glBufferData(GL_ARRAY_BUFFER, GLsizeiptr(skin.size() * sizeof(Vertex)), skin.data(), GL_STREAM_DRAW);
    for (const Part& k : parts) { shader.tex("uAlbedo", 0, k.albedo); shader.tex("uNormal", 1, k.normal); shader.tex("uOrm", 2, k.orm); shader.v3("uTint", k.tint); shader.f("uCut", k.cut ? 1.0f : 0.0f); glDrawElements(GL_TRIANGLES, GLsizei(k.count), GL_UNSIGNED_INT, reinterpret_cast<void*>(size_t(k.first) * 4)); }
  }
  void stop() { for (GLuint t : owned) glDeleteTextures(1, &t); if (vbo) glDeleteBuffers(1, &vbo); if (ibo) glDeleteBuffers(1, &ibo); if (vao) glDeleteVertexArrays(1, &vao); if (shader.id) glDeleteProgram(shader.id); }
};

// ---------------------------------------------------------------- the two tones
struct Tones {
  std::atomic<int> ask[2] = {{0}, {0}}; std::atomic<u32> played{0}; float phase[2] = {0, 0}, loud[2] = {0, 0}; int left[2] = {0, 0};
  static void mix(float* out, int frames, void* user) {
    Tones& t = *static_cast<Tones*>(user);
    for (int c = 0; c < 2; c++) if (int n = t.ask[c].exchange(0)) t.left[c] = n;
    for (int i = 0; i < frames; i++) for (int c = 0; c < 2; c++) {
      if (t.left[c] > 0) t.left[c]--;
      t.loud[c] += ((t.left[c] > 0 ? 0.25f : 0.0f) - t.loud[c]) * 0.002f; t.phase[c] += TAU * (c ? 659.25f : 440.0f) / 48000; if (t.phase[c] > TAU) t.phase[c] -= TAU; out[i * 2 + c] = sinf(t.phase[c]) * t.loud[c];
    }
    t.played += u32(frames);
  }
};

void drawPad(Flat& f, const PadState& p, float x, float y) {
  static const struct { u32 bit; const char* name; } b[] = {{BTN_L1, "L1"}, {BTN_R1, "R1"}, {BTN_UP, "UP"}, {BTN_DOWN, "DOWN"}, {BTN_LEFT, "LEFT"}, {BTN_RIGHT, "RIGHT"}, {BTN_TRIANGLE, "TRIANGLE"}, {BTN_CIRCLE, "CIRCLE"}, {BTN_CROSS, "CROSS"}, {BTN_SQUARE, "SQUARE"}, {BTN_L3, "L3"}, {BTN_R3, "R3"}, {BTN_OPTIONS, "OPTIONS"}, {BTN_TOUCH, "TOUCHPAD"}};
  if (!p.connected) { f.text(x, y + 24, "no controller yet: press its PS button", kAmber); return; }
  const float sticks[2][2] = {{p.lx, p.ly}, {p.rx, p.ry}}, pull[2] = {p.l2, p.r2};
  for (int i = 0; i < 2; i++) { float bx = x + float(i) * 120; f.box(bx, y, 96, 96, {0.12f, 0.12f, 0.12f, 0.9f}); f.box(bx + 47, y, 2, 96, kDim); f.box(bx, y + 47, 96, 2, kDim); f.box(bx + 42 + sticks[i][0] * 42, y + 42 - sticks[i][1] * 42, 12, 12, kGreen); }
  for (int i = 0; i < 2; i++) { float bx = x + 250 + float(i) * 34; f.box(bx, y, 22, 96, {0.12f, 0.12f, 0.12f, 0.9f}); f.box(bx, y + 96 - 96 * pull[i], 22, 96 * pull[i], kAmber); }
  float tx = x + 330, ty = y; for (const auto& k : b) { bool on = p.buttons & k.bit; float w = float(strlen(k.name)) * 12 + 12; if (tx + w > x + 830) { tx = x + 330; ty += 34; } f.box(tx, ty, w, 28, on ? kGreen : vec4{0.12f, 0.12f, 0.12f, 0.9f}); f.text(tx + 6, ty + 2, k.name, on ? vec4{0, 0, 0, 1} : kGrey); tx += w + 6; }
}
}

void runDiagnostics(const DiagnosticsHost& host) {
  Flat flat; Person person; Tones tones; bool text = flat.start(), body = person.start(); if (!text) logf("test page: the text shader failed"); if (!body) logf("test page: no person to draw");
  plat::startAudio(Tones::mix, &tones); plat::lightbar(0.9f, 0.55f, 0.2f);
  const char* version = reinterpret_cast<const char*>(glGetString(GL_VERSION)); const char* renderer = reinterpret_cast<const char*>(glGetString(GL_RENDERER)); PadState pad; u32 before = ~0u; char said[160] = ""; const bool haveLast = host.lastLog && *host.lastLog; bool reading = false;
  constexpr int KEEP = 180; float gap[KEEP] = {}, work[KEEP] = {}; int n = 0; double t0 = plat::seconds(), last = t0; float shown[4] = {}; int chime = 0;
  for (int frame = 0; !host.frames || frame < host.frames; frame++) {
    if (!plat::pump(pad)) break;
    const double own = host.ownTime ? host.ownTime() : 0; double now = plat::seconds(); float time = host.frames ? 0.9f : float(now - t0); u32 pressed = (pad.buttons & ~before) | pad.tapped; before = pad.buttons; if (host.tick) host.tick();
    if (chime == 0 && time > 0.5f) { tones.ask[0] = 24000; chime = 1; } else if (chime == 1 && time > 1.3f) { tones.ask[1] = 24000; chime = 2; }       // once by itself, left then right
    if (pressed & BTN_SQUARE) tones.ask[0] = 48000;
    if (pressed & BTN_CIRCLE) tones.ask[1] = 48000;
    if ((pressed & BTN_TRIANGLE) && host.copyLog) { char where[100] = ""; bool ok = host.copyLog(where, sizeof where); snprintf(said, sizeof said, ok ? "The log is now at %s" : "The log was not copied: %s", where); }
    if (host.choices && host.choice) { if ((pressed & BTN_RIGHT) && host.choices[*host.choice + 1]) ++*host.choice; if ((pressed & BTN_LEFT) && *host.choice > 0) --*host.choice; }
    if ((pressed & BTN_OPTIONS) && haveLast) reading = !reading;
    if ((pressed & BTN_CROSS) && frame > 10) break;
    if (pad.l2 > 0.05f || pad.r2 > 0.05f) plat::rumble(pad.l2, pad.r2, 120);

    int w = 0, h = 0; plat::drawableSize(w, h); glBindFramebuffer(GL_FRAMEBUFFER, host.target); glViewport(0, 0, w, h); glDisable(GL_SCISSOR_TEST); glColorMask(GL_TRUE, GL_TRUE, GL_TRUE, GL_TRUE); glDepthMask(GL_TRUE);
    glClearColor(0.012f, 0.012f, 0.016f, 1); glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT); if (!reading) person.draw(time, w, h);

    float x = 96, y = 60; flat.text(x, y, "HEADLIGHTS  test page", kWhite, true); y += 40; flat.text(x, y, host.why, kAmber); y += 40; char line[200];
    if (reading) { flat.text(x, y, "The end of the log of the last start:", kWhite); flat.log(x, y + 40, PH - 160, host.lastLog); }
    else {
      for (int i = 0; host.line && host.line(i, line, sizeof line); i++, y += 27) flat.text(x, y, line, strstr(line, "!!") ? kAmber : kGrey);
      y += 10; flat.textf(x, y, kGrey, "OpenGL        %.70s", version ? version : "?"); y += 27; flat.textf(x, y, kGrey, "graphics      %.70s", renderer ? renderer : "?"); y += 27; flat.textf(x, y, person.bad ? kRed : kGrey, "person        %s", person.note.c_str()); y += 27;
      flat.textf(x, y, shown[0] > 17.5f || shown[0] <= 0 ? kAmber : kGrey, "picture       %.1f a second, %.2f ms each, slowest %.1f ms; the processor's part %.2f ms", shown[0] > 0 ? double(1000 / shown[0]) : 0.0, double(shown[0]), double(shown[1]), double(shown[2])); y += 34;
      for (int i = 0; i < KEEP; i++) { float g = minf(gap[(n + i) % KEEP] * 1.6f, 64); flat.box(x + float(i) * 4, y + 64 - g, 3, g, gap[(n + i) % KEEP] > 18 ? kAmber : kDim); } flat.box(x, y + 64 - 16.67f * 1.6f, KEEP * 4, 1, kGreen); flat.text(x + KEEP * 4 + 12, y + 26, "16.7 ms", kGreen); y += 84;
      drawPad(flat, pad, x, y); y += 114;
      for (int i = 0; host.step && host.step(i, line, sizeof line); i++, y += 25) flat.text(x, y, line, strstr(line, "FAIL") ? kRed : strstr(line, "!!") ? kAmber : kDim);
    }
    y = PH - 118; if (said[0]) flat.text(x, y - 34, said, kGreen);
    flat.box(x - 10, y - 6, PW - 2 * x + 20, 2, kDim); flat.textf(x, y + 4, kGrey, "SQUARE left speaker    CIRCLE right speaker    L2 / R2 rumble    TRIANGLE copy the log to a USB stick%s", !haveLast ? "" : reading ? "    OPTIONS back" : "    OPTIONS the last start");
    if (!host.mayPlay) flat.text(x, y + 34, "This page is all there is in this build. Close it with the PS button.", kAmber);
    else { float end = flat.text(x, y + 34, "CROSS play the game", kAmber); if (host.choices && host.choice) flat.textf(end + 48, y + 34, kAmber, "LEFT / RIGHT picture quality: %s", host.choices[*host.choice]); }
    flat.draw(); glCheck("test page");
    if (!host.frames) plat::swap();
    const float mine = host.ownTime ? float((host.ownTime() - own) * 1000) : 0;
    double after = plat::seconds(); gap[n] = float((after - last) * 1000); work[n] = mine; last = after; n = (n + 1) % KEEP;
    if (frame % 30 == 29) { float g = 0, top = 0, own = 0; int c = frame + 1 < KEEP ? frame + 1 : KEEP; for (int i = 0; i < c; i++) { g += gap[i]; own += work[i]; top = maxf(top, frame + 1 < KEEP && i < 3 ? 0 : gap[i]); } shown[0] = g / float(c); shown[1] = top; shown[2] = own / float(c); }
    if (frame == 300) logf("test page: %.2f ms a picture, slowest %.1f ms, the processor's part %.2f ms, sound %s", double(shown[0]), double(shown[1]), double(shown[2]), tones.played > 48000 ? "running" : "NOT RUNNING");
  }
  plat::stopAudio(); plat::rumble(0, 0, 0); flat.stop(); person.stop(); glBindVertexArray(0); glUseProgram(0); glDisable(GL_DEPTH_TEST);
}
