// dfview: preview pictures of characters, props and clips, drawn without a window.
//
//   dfview sheet out.png --char a.dfm [--clip a.dfa] [--at x,z,yawdeg] [--char b.dfm --clip b.dfa ...]
//       when:   --n 12 | --times 0,0.1,0.2   --from s --to s
//       layout: --cols 6 --cell 360x480 --title "text"
//       camera: --view 34|front|back|left|right|top|low|face|fighters   --yaw deg --pitch deg --dist m --target x,y,z --fov deg --follow
//       look:   --shape AA_VI_10_aa=0.8 (repeat)  --hide partOfMaterialName  --bones  --clay  --night  --noground
//   dfview turn  out.png --char a.dfm [--clip a.dfa --times 0]     eight angles and two close-ups
//   dfview check --char a.dfm --clip a.dfa                         foot height, foot slide and lowest point, in numbers
//
// Flags after a --char (--clip, --at, --shape, --hide) belong to that character. --mesh is the same as --char, for props.
// Asset folder: DF_ASSETS or ./assets. Materials: every materials/*.txt named in DF_MATERIALS (comma separated), else characters.txt and env.txt.
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <vector>
#include "anim/skin.h"
#include "asset/formats.h"
#include "asset/material.h"
#include "gfx/gpu.h"
#include "platform/platform.h"
#include "stb/stb_truetype.h"

using std::string; using std::vector;
[[noreturn]] static void die(const string& m) { fprintf(stderr, "dfview: %s\n", m.c_str()); exit(1); }
static vector<float> nums(const string& s) { vector<float> r; const char* p = s.c_str(); while (*p) { char* e; float v = strtof(p, &e); if (e == p) { p++; continue; } r.push_back(v); p = e; } return r; }

struct Actor { string meshPath, clipPath; Mesh mesh; Clip clip; bool hasClip = false; vec3 at; float yaw = 0; vector<float> morph; vector<string> hide; vector<std::pair<string, float>> shapes; };
struct View { float yaw = 30, pitch = 8, dist = 0, fov = 30; vec3 target{0, 0.95f, 0}; bool haveTarget = false, follow = false; string name = "34"; };

static const char* VS = R"(
layout(location=0) in vec3 aPos; layout(location=1) in vec3 aNrm; layout(location=2) in vec4 aTan; layout(location=3) in vec2 aUv; layout(location=4) in vec4 aCol;
uniform mat4 uVP; uniform float uFlat; uniform vec3 uKey; out vec3 P; out vec3 N; out vec4 T; out vec2 U; out vec4 C;
void main(){ vec3 p=aPos; if(uFlat>0.5){ p-=uKey*(max(p.y,0.0)/uKey.y); p.y=0.003; } P=p; N=aNrm; T=aTan; U=aUv; C=aCol; gl_Position=uVP*vec4(p,1.0); })";
static const char* FS = R"(
in vec3 P; in vec3 N; in vec4 T; in vec2 U; in vec4 C; out vec4 O;
uniform sampler2D uAlb,uNrm,uOrm; uniform int uMode; uniform vec3 uEye,uKey,uTint,uGlow; uniform float uRough,uMetal,uTile,uAlpha,uNight,uSkin;
vec3 tone(vec3 x){ x*=0.9; return clamp((x*(2.51*x+0.03))/(x*(2.43*x+0.59)+0.14),0.0,1.0); }
float ggx(float nh,float a){ float d=nh*nh*(a*a-1.0)+1.0; return a*a/(3.1416*d*d); }
vec3 light(vec3 n,vec3 v,vec3 l,vec3 c,vec3 al,float r,float m,float skin){
  float nl=dot(n,l); vec3 wrap=mix(vec3(0.0),vec3(0.35,0.12,0.06),skin); vec3 d=clamp((vec3(nl)+wrap)/(1.0+wrap),0.0,1.0); vec3 h=normalize(l+v); float nh=max(dot(n,h),0.0),vh=max(dot(v,h),0.0),nv=max(dot(n,v),0.001);
  vec3 f0=mix(vec3(0.04),al,m); vec3 F=f0+(1.0-f0)*pow(1.0-vh,5.0); float a=max(r*r,0.02); float k=a*0.5; float g=1.0/((max(nl,0.0)*(1.0-k)+k)*(nv*(1.0-k)+k)*4.0);
  return c*(al*(1.0-m)*d+ F*ggx(nh,a)*g*max(nl,0.0)*3.1416); }
void main(){
  if(uMode==1){ O=vec4(uTint,1.0); return; }
  if(uMode==2){ vec2 g=abs(fract(P.xz*2.0+0.5)-0.5)/fwidth(P.xz*2.0); vec2 b=abs(fract(P.xz*0.5+0.5)-0.5)/fwidth(P.xz*0.5); float k=max(1.0-min(min(g.x,g.y),1.0),0.0)*0.05+max(1.0-min(min(b.x,b.y)*0.5,1.0),0.0)*0.1; vec3 c=mix(vec3(0.30),vec3(0.07),uNight); O=vec4(pow(c+k,vec3(1.0)),1.0); return; }
  vec4 t=texture(uAlb,U*uTile); if(uAlpha>0.5&&t.a<0.4) discard; vec3 al=t.rgb*uTint*C.r; vec3 orm=texture(uOrm,U*uTile).rgb; float r=clamp(orm.g*uRough,0.05,1.0),m=orm.b*uMetal;
  vec3 n=normalize(N); vec3 tt=normalize(T.xyz-n*dot(T.xyz,n)); vec3 bt=cross(n,tt)*T.w; vec3 tn=texture(uNrm,U*uTile).xyz*2.0-1.0; n=normalize(tt*tn.x-bt*tn.y+n*max(tn.z,0.05)); vec3 v=normalize(uEye-P); if(dot(N,v)<0.0) n=-n;
  float skin=uSkin; vec3 c=vec3(0.0);
  if(uNight<0.5){ c+=light(n,v,normalize(uKey),vec3(2.6,2.5,2.35),al,r,m,skin); c+=light(n,v,normalize(vec3(-uKey.x,0.5,-uKey.z)),vec3(1.1,1.2,1.5),al,r,m,skin); c+=al*(1.0-m)*mix(vec3(0.20,0.19,0.18),vec3(0.42,0.45,0.5),n.y*0.5+0.5)*orm.r; c+=mix(vec3(0.04),al,m)*0.35*orm.r; }
  else { for(int i=0;i<6;i++){ float a=float(i)*1.0472+0.35; vec3 lp=vec3(sin(a)*8.0,0.95,cos(a)*8.0); vec3 l=normalize(lp-P); float w=dot(normalize(vec3(l.x,0.0,l.z)),normalize(vec3(uEye.x-P.x,0.0,uEye.z-P.z))); c+=light(n,v,l,vec3(1.0,0.93,0.82)*mix(2.6,0.55,w*0.5+0.5),al,r,m,skin); } c+=al*mix(vec3(0.16,0.145,0.12),vec3(0.015,0.02,0.035),n.y*0.5+0.5)*orm.r; }
  c+=uGlow; O=vec4(pow(tone(c),vec3(1.0/2.2)),1.0); })";

struct GMat { MaterialDef d; GLuint alb = 0, nrm = 0, orm = 0; };
static std::unordered_map<string, MaterialDef> gDefs; static std::unordered_map<string, GMat> gMats; static GLuint gWhite, gFlat; static bool gClay = false;
static GMat& mat(const string& n) {
  auto it = gMats.find(n); if (it != gMats.end()) return it->second;
  GMat g; auto d = gDefs.find(n); string root = plat::assetRoot();
  if (d != gDefs.end()) { g.d = d->second; if (!g.d.albedo.empty()) g.alb = loadTexture((root + g.d.albedo).c_str(), TEX_SRGB); if (!g.d.normal.empty()) g.nrm = loadTexture((root + g.d.normal).c_str(), 0); if (!g.d.orm.empty()) g.orm = loadTexture((root + g.d.orm).c_str(), 0); }
  else { fprintf(stderr, "note: no material called '%s', drawing it as clay\n", n.c_str()); float h = 0; for (char c : n) h = fmodf(h * 1.7f + float(c) * 0.013f, 1.0f); g.d.tint = {0.45f + 0.25f * h, 0.45f, 0.70f - 0.25f * h}; g.d.rough = 0.7f; g.d.metal = 0; }
  return gMats[n] = g;
}

static vector<u8> gCanvas; static int gCW, gCH; static stbtt_fontinfo gFont; static vector<u8> gFontData; static bool gHaveFont = false;
static void text(int x, int y, float px, const string& s, u8 r, u8 g, u8 b) {
  if (!gHaveFont) return;
  float sc = stbtt_ScaleForPixelHeight(&gFont, px); int asc, de, lg; stbtt_GetFontVMetrics(&gFont, &asc, &de, &lg); float cx = float(x), by = y + asc * sc;
  for (char ch : s) { int w, h, ox, oy; u8* bm = stbtt_GetCodepointBitmap(&gFont, 0, sc, ch, &w, &h, &ox, &oy); for (int j = 0; j < h; j++) for (int i = 0; i < w; i++) { int X = int(cx) + ox + i, Y = int(by) + oy + j; if (X < 0 || Y < 0 || X >= gCW || Y >= gCH) continue; u8* p = &gCanvas[(size_t(Y) * gCW + X) * 4]; float a = bm[j * w + i] / 255.0f; p[0] = u8(p[0] * (1 - a) + r * a); p[1] = u8(p[1] * (1 - a) + g * a); p[2] = u8(p[2] * (1 - a) + b * a); } stbtt_FreeBitmap(bm, nullptr); int ad, lsb; stbtt_GetCodepointHMetrics(&gFont, ch, &ad, &lsb); cx += ad * sc; }
}

struct Rend {
  Shader sh; GLuint vao = 0, vbo = 0, ibo = 0, lvao = 0, lvbo = 0; GLuint msFbo = 0, msCol = 0, msDep = 0; Target out; int w, h; bool night = false, ground = true, bones = false;
  static const int SS = 2;
  void init(int cw, int ch) {
    w = cw; h = ch; if (!sh.source("dfview", VS, FS)) die("shader failed"); glGenVertexArrays(1, &vao); glGenBuffers(1, &vbo); glGenBuffers(1, &ibo); glGenVertexArrays(1, &lvao); glGenBuffers(1, &lvbo);
    out.create(w * SS, h * SS, {GL_RGBA8}, true); gWhite = solidTexture(255, 255, 255, 255); gFlat = solidTexture(128, 128, 255, 255);
  }
  void attribs() {
    const int st = sizeof(Vertex); glEnableVertexAttribArray(0); glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, st, (void*)offsetof(Vertex, pos)); glEnableVertexAttribArray(1); glVertexAttribPointer(1, 3, GL_FLOAT, GL_FALSE, st, (void*)offsetof(Vertex, normal)); glEnableVertexAttribArray(2); glVertexAttribPointer(2, 4, GL_FLOAT, GL_FALSE, st, (void*)offsetof(Vertex, tangent));
    glEnableVertexAttribArray(3); glVertexAttribPointer(3, 2, GL_FLOAT, GL_FALSE, st, (void*)offsetof(Vertex, uv)); glEnableVertexAttribArray(4); glVertexAttribPointer(4, 4, GL_UNSIGNED_BYTE, GL_TRUE, st, (void*)offsetof(Vertex, color));
  }
  void frame(vector<Actor>& as, float t, const View& v, int px, int py) {
    vector<vector<Vertex>> sk(as.size()); vector<vector<xform>> W(as.size()); vec3 mid{}; int cnt = 0; vec3 headP{0, 1.6f, 0};
    for (size_t i = 0; i < as.size(); i++) {
      Actor& a = as[i]; xform at{yawQuat(a.yaw * DEG), a.at};
      if (a.mesh.skinned()) {
        Pose p; bindPose(a.mesh, p); if (a.hasClip) { Pose c = p; sampleClip(a.clip, t, c); for (int b = NUM_BODY_BONES; b < NUM_BONES; b++) c.q[b] = p.q[b]; p = c; }
        W[i].resize(NUM_BONES); xform g = at * xform{yawQuat(p.root.z), {p.root.x, 0, p.root.y}}; poseToWorld(a.mesh, p, g, 1.0f, W[i].data()); skinMesh(a.mesh, W[i].data(), 1.0f, a.morph.empty() ? nullptr : a.morph.data(), sk[i]); mid += W[i][B_PELVIS].p; cnt++; if (i == 0) headP = W[i][B_HEAD].p + rotate(W[i][B_HEAD].q, a.mesh.invBind[B_HEAD].q.w == 0 ? vec3{} : vec3{}) + vec3{0, 0.08f, 0};
      } else { sk[i] = a.mesh.verts; for (auto& x : sk[i]) { vec3 q = at * vec3{x.pos[0], x.pos[1], x.pos[2]}, n = rotate(at.q, {x.normal[0], x.normal[1], x.normal[2]}), tt = rotate(at.q, {x.tangent[0], x.tangent[1], x.tangent[2]}); memcpy(x.pos, &q, 12); memcpy(x.normal, &n, 12); memcpy(x.tangent, &tt, 12); } }
    }
    vec3 tgt = v.target; if (cnt) mid *= 1.0f / cnt; if (v.name == "face" && !v.haveTarget) tgt = headP; else if (v.follow && cnt) tgt = {mid.x, v.haveTarget ? v.target.y : tgt.y, mid.z}; else if (!v.haveTarget && cnt && !v.follow) { tgt.x = 0; for (auto& a : as) { tgt.x += a.at.x / as.size(); tgt.z += a.at.z / as.size(); } }
    float dist = v.dist; if (dist <= 0) { vec3 lo{1e9f, 1e9f, 1e9f}, hi{-1e9f, -1e9f, -1e9f}; for (auto& s : sk) for (auto& x : s) { vec3 q{x.pos[0], x.pos[1], x.pos[2]}; lo = vmin(lo, q); hi = vmax(hi, q); } float r = cnt ? 1.15f : length(hi - lo) * 0.55f; if (!cnt && !v.haveTarget) tgt = (lo + hi) * 0.5f; dist = r / tanf(v.fov * 0.5f * DEG); if (float(w) / h < 0.62f) dist *= 0.62f * h / w; }
    float ya = v.yaw * DEG, pi = v.pitch * DEG; vec3 dir{sinf(ya) * cosf(pi), sinf(pi), cosf(ya) * cosf(pi)}, eye = tgt + dir * dist; mat4 vp = perspective(v.fov * DEG, float(w) / h, 0.05f, 200) * lookAt(eye, tgt, fabsf(v.pitch) > 85 ? vec3{0, 0, -1} : vec3{0, 1, 0});
    vec3 key = normalize(rotate(yawQuat(ya + 0.65f), vec3{0, 1.15f, 1.0f})); out.bind(); glEnable(GL_DEPTH_TEST); glDepthFunc(GL_LEQUAL); glDepthMask(GL_TRUE); float bg = night ? 0.02f : 0.36f; glClearColor(bg, bg, bg * 1.05f, 1); glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT);
    sh.use(); sh.m4("uVP", vp); sh.v3("uEye", eye); sh.v3("uKey", key); sh.f("uNight", night ? 1.0f : 0.0f); sh.f("uFlat", 0);
    glBindVertexArray(vao); glBindBuffer(GL_ARRAY_BUFFER, vbo); glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, ibo);
    if (ground) { Vertex q[4] = {}; float R = 12; vec3 c = flat(tgt); float xy[4][2] = {{-R, -R}, {R, -R}, {-R, R}, {R, R}}; for (int i = 0; i < 4; i++) { q[i].pos[0] = c.x + xy[i][0]; q[i].pos[2] = c.z + xy[i][1]; q[i].normal[1] = 1; } glBufferData(GL_ARRAY_BUFFER, sizeof q, q, GL_STREAM_DRAW); attribs(); sh.i("uMode", 2); glDrawArrays(GL_TRIANGLE_STRIP, 0, 4); }
    for (int pass = ground && !night ? 0 : 1; pass < 2; pass++) for (size_t i = 0; i < as.size(); i++) {
      Actor& a = as[i]; glBufferData(GL_ARRAY_BUFFER, GLsizeiptr(sk[i].size() * sizeof(Vertex)), sk[i].data(), GL_STREAM_DRAW); glBufferData(GL_ELEMENT_ARRAY_BUFFER, GLsizeiptr(a.mesh.indices.size() * 4), a.mesh.indices.data(), GL_STREAM_DRAW); attribs();
      for (auto& s : a.mesh.subs) {
        bool hid = false; for (auto& hh : a.hide) if (s.material.find(hh) != string::npos) hid = true;
        if (hid) continue;
        GMat& m = mat(s.material);
        if (pass == 0) { sh.f("uFlat", 1); sh.i("uMode", 1); sh.v3("uTint", {0.17f, 0.17f, 0.18f}); }
        else {
          sh.f("uFlat", 0); sh.i("uMode", 0); sh.v3("uTint", gClay ? vec3{0.6f, 0.57f, 0.53f} : m.d.tint); sh.v3("uGlow", gClay ? vec3{} : m.d.glow); sh.f("uRough", m.d.rough); sh.f("uMetal", gClay ? 0 : m.d.metal); sh.f("uTile", m.d.tile); sh.f("uAlpha", m.d.flags & MAT_ALPHA ? 1.0f : 0.0f); sh.f("uSkin", s.material.find("head") != string::npos ? 1.0f : 0.0f);
          sh.tex("uAlb", 0, gClay || !m.alb ? gWhite : m.alb); sh.tex("uNrm", 1, m.nrm ? m.nrm : gFlat); sh.tex("uOrm", 2, m.orm ? m.orm : gWhite); if (!m.orm) { sh.f("uMetal", gClay ? 0 : m.d.metal); }
        }
        glDrawElements(GL_TRIANGLES, GLsizei(s.count), GL_UNSIGNED_INT, (void*)(size_t(s.first) * 4));
      }
    }
    if (bones) {
      glDisable(GL_DEPTH_TEST); sh.f("uFlat", 0); sh.i("uMode", 1);
      for (size_t i = 0; i < as.size(); i++) { if (W[i].empty()) continue; vector<Vertex> l; for (int b = 1; b < NUM_BODY_BONES; b++) { Vertex p{}, q{}; memcpy(p.pos, &W[i][as[i].mesh.parent[b]].p, 12); memcpy(q.pos, &W[i][b].p, 12); l.push_back(p); l.push_back(q); } glBufferData(GL_ARRAY_BUFFER, GLsizeiptr(l.size() * sizeof(Vertex)), l.data(), GL_STREAM_DRAW); attribs(); sh.v3("uTint", i ? vec3{0.2f, 0.8f, 1} : vec3{1, 0.8f, 0.1f}); glDrawArrays(GL_LINES, 0, GLsizei(l.size())); }
      glEnable(GL_DEPTH_TEST);
    }
    vector<u8> px4(size_t(w) * SS * h * SS * 4); glBindFramebuffer(GL_FRAMEBUFFER, out.fbo); glReadBuffer(GL_COLOR_ATTACHMENT0); glPixelStorei(GL_PACK_ALIGNMENT, 1); glReadPixels(0, 0, w * SS, h * SS, GL_RGBA, GL_UNSIGNED_BYTE, px4.data()); glCheck("dfview");
    for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) { int s[3] = {}; for (int j = 0; j < SS; j++) for (int i = 0; i < SS; i++) { const u8* p = &px4[(size_t((h - 1 - y) * SS + j) * w * SS + x * SS + i) * 4]; for (int k = 0; k < 3; k++) s[k] += p[k]; } u8* o = &gCanvas[(size_t(py + y) * gCW + px + x) * 4]; for (int k = 0; k < 3; k++) o[k] = u8(s[k] / (SS * SS)); o[3] = 255; }
  }
};

static void setView(View& v, const string& n) {
  v.name = n;
  if (n == "front") { v.yaw = 0; v.pitch = 4; } else if (n == "back") { v.yaw = 180; v.pitch = 4; } else if (n == "left") { v.yaw = 90; v.pitch = 4; } else if (n == "right") { v.yaw = -90; v.pitch = 4; } else if (n == "top") { v.yaw = 0; v.pitch = 89; } else if (n == "low") { v.yaw = 35; v.pitch = -6; v.target.y = 1.1f; }
  else if (n == "face") { v.yaw = 18; v.pitch = 2; v.dist = 1.15f; v.fov = 22; } else if (n == "fighters") { v.yaw = -90; v.pitch = 5; v.dist = 4.2f; v.fov = 40; v.follow = true; } else { v.yaw = 30; v.pitch = 8; }
}

static int check(vector<Actor>& as) {
  for (auto& a : as) {
    if (!a.hasClip) continue;
    Pose p; vector<xform> W(NUM_BONES); vector<Vertex> sk; vec3 pl, pr; float worst = 0, maxSlide = 0, slideSum = 0; int n = int(a.clip.frames.size()), slideN = 0; printf("%s on %s: %d frames, %.2f s\n   time  hip.y  toeL.y toeR.y  slideL slideR (m/s when planted)  lowest\n", a.clipPath.c_str(), a.meshPath.c_str(), n, a.clip.duration());
    Pose bp; bindPose(a.mesh, bp); poseToWorld(a.mesh, bp, {}, 1, W.data()); float toe0 = minf(W[B_L_TOE].p.y, W[B_R_TOE].p.y);
    for (int f = 0; f < n; f++) {
      Pose c = bp; sampleClip(a.clip, f / a.clip.fps, c); for (int b = NUM_BODY_BONES; b < NUM_BONES; b++) c.q[b] = bp.q[b]; p = c; xform g{yawQuat(p.root.z), {p.root.x, 0, p.root.y}}; poseToWorld(a.mesh, p, g, 1, W.data()); skinMesh(a.mesh, W.data(), 1, nullptr, sk); float lo = 1e9f; for (auto& v : sk) lo = minf(lo, v.pos[1]);
      vec3 l = W[B_L_TOE].p, r = W[B_R_TOE].p; float sl = 0, sr = 0; if (f) { if (l.y < toe0 + 0.03f && pl.y < toe0 + 0.03f) { sl = length(flat(l - pl)) * a.clip.fps; slideSum += sl; slideN++; } if (r.y < toe0 + 0.03f && pr.y < toe0 + 0.03f) { sr = length(flat(r - pr)) * a.clip.fps; slideSum += sr; slideN++; } } pl = l; pr = r; worst = minf(worst, lo); maxSlide = maxf(maxSlide, maxf(sl, sr));
      int step = n > 40 ? n / 30 : 1; if (f % step == 0) printf("  %5.2f  %5.3f  %6.3f %6.3f  %5.2f %5.2f  %6.3f\n", f / a.clip.fps, W[B_PELVIS].p.y, l.y, r.y, sl, sr, lo);
    }
    printf("  deepest ground cut %.3f m, average planted-foot slide %.3f m/s, worst %.3f m/s\n", worst, slideN ? slideSum / slideN : 0, maxSlide);
  }
  return 0;
}

int main(int c, char** v) {
  if (c < 3) { fprintf(stderr, "usage: dfview sheet|turn out.png --char x.dfm [--clip y.dfa] ... (see the top of dfview.cpp)\n"); return 1; }
  string cmd = v[1], outPath; vector<Actor> as; View view; int n = 12, cols = 6, cw = 360, ch = 480; vector<float> times; float from = 0, to = -1; string title; Rend r; bool haveN = false;
  for (int i = 2; i < c; i++) {
    string a = v[i]; auto next = [&]() -> string { if (i + 1 >= c) die("missing value after " + a); return v[++i]; }; auto cur = [&]() -> Actor& { if (as.empty()) die(a + " needs a --char first"); return as.back(); };
    if (a == "--char" || a == "--mesh") { Actor x; x.meshPath = next(); if (!loadMesh(x.meshPath.c_str(), x.mesh)) die("cannot load " + x.meshPath); as.push_back(std::move(x)); }
    else if (a == "--clip") { Actor& x = cur(); x.clipPath = next(); if (!loadClip(x.clipPath.c_str(), x.clip)) die("cannot load " + x.clipPath); x.hasClip = true; }
    else if (a == "--at") { auto q = nums(next()); if (q.size() < 2) die("--at needs x,z[,yaw]"); cur().at = {q[0], 0, q[1]}; if (q.size() > 2) cur().yaw = q[2]; }
    else if (a == "--shape") { string s = next(); size_t e = s.find('='); cur().shapes.push_back({s.substr(0, e), e == string::npos ? 1.0f : strtof(s.c_str() + e + 1, nullptr)}); }
    else if (a == "--hide") cur().hide.push_back(next());
    else if (a == "--n") { n = atoi(next().c_str()); haveN = true; } else if (a == "--times") times = nums(next()); else if (a == "--from") from = strtof(next().c_str(), nullptr); else if (a == "--to") to = strtof(next().c_str(), nullptr);
    else if (a == "--cols") cols = atoi(next().c_str()); else if (a == "--cell") { auto q = nums(next()); if (q.size() < 2) die("--cell needs WxH"); cw = int(q[0]); ch = int(fabsf(q[1])); } else if (a == "--title") title = next();
    else if (a == "--view") setView(view, next()); else if (a == "--yaw") view.yaw = strtof(next().c_str(), nullptr); else if (a == "--pitch") view.pitch = strtof(next().c_str(), nullptr); else if (a == "--dist") view.dist = strtof(next().c_str(), nullptr); else if (a == "--fov") view.fov = strtof(next().c_str(), nullptr);
    else if (a == "--target") { auto q = nums(next()); if (q.size() < 3) die("--target needs x,y,z"); view.target = {q[0], q[1], q[2]}; view.haveTarget = true; } else if (a == "--follow") view.follow = true;
    else if (a == "--bones") r.bones = true; else if (a == "--clay") gClay = true; else if (a == "--night") r.night = true; else if (a == "--noground") r.ground = false;
    else if (a.rfind("--", 0) == 0) die("unknown option " + a); else outPath = a;
  }
  if (as.empty()) die("nothing to show: add --char");
  for (auto& a : as) { a.morph.assign(a.mesh.morphs.size(), 0); for (auto& s : a.shapes) { int k = a.mesh.morph(s.first.c_str()); if (k < 0) fprintf(stderr, "note: %s has no face shape %s\n", a.meshPath.c_str(), s.first.c_str()); else a.morph[size_t(k)] = s.second; } }
  if (cmd == "check") return check(as);
  if (outPath.empty()) die("which file should the picture go to?");
  if (!plat::headlessContext(cw, ch)) die("no OpenGL here");
  string mats = getenv("DF_MATERIALS") ? getenv("DF_MATERIALS") : ""; string root = plat::assetRoot();
  if (mats.empty()) { loadMaterials((root + "materials/characters.txt").c_str(), gDefs); loadMaterials((root + "materials/env.txt").c_str(), gDefs); } else { string s; for (char x : mats + ",") if (x == ',') { if (!s.empty() && !loadMaterials(s.c_str(), gDefs)) fprintf(stderr, "note: cannot read %s\n", s.c_str()); s.clear(); } else s += x; }
  if (readFile("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", gFontData)) gHaveFont = stbtt_InitFont(&gFont, gFontData.data(), 0) != 0;
  float len = 0; for (auto& a : as) if (a.hasClip) len = maxf(len, a.clip.duration());
  struct Cell { View v; float t; string label; }; vector<Cell> cells;
  if (cmd == "turn") {
    if (!haveN) cols = 5;
    float t = times.empty() ? 0 : times[0]; for (int i = 0; i < 8; i++) { View q = view; q.yaw = i * 45.0f; q.pitch = 4; cells.push_back({q, t, std::to_string(i * 45) + " deg"}); if (i == 3 || i == 7) { View f = view; setView(f, "face"); f.yaw = i == 3 ? 0 : 65; cells.push_back({f, t, "face"}); } }
  } else {
    if (times.empty()) { if (len <= 0) n = haveN ? n : 1; float e = to >= 0 ? to : len; for (int i = 0; i < n; i++) times.push_back(n > 1 ? from + (e - from) * i / float(n - 1) : from); }
    for (float t : times) { char b[64]; snprintf(b, sizeof b, "%.2f s", t); cells.push_back({view, t, len > 0 ? b : ""}); }
  }
  int nc = int(cells.size()); if (nc < cols) cols = nc;
  int rows = (nc + cols - 1) / cols, top = title.empty() ? 0 : 34; gCW = cols * cw; gCH = rows * ch + top; gCanvas.assign(size_t(gCW) * gCH * 4, 255); for (size_t i = 0; i < gCanvas.size(); i++) if (i % 4 != 3) gCanvas[i] = 24;
  r.init(cw, ch);
  for (int i = 0; i < nc; i++) { int px = (i % cols) * cw, py = (i / cols) * ch + top; r.frame(as, cells[i].t, cells[i].v, px, py); text(px + 8, py + 6, 18, cells[i].label, 255, 230, 120); for (int y = 0; y < ch; y++) { u8* p = &gCanvas[(size_t(py + y) * gCW + px) * 4]; p[0] = p[1] = p[2] = 24; } }
  text(10, 7, 22, title, 255, 255, 255); if (!savePng(outPath.c_str(), gCW, gCH, gCanvas.data(), false)) die("cannot write " + outPath);
  printf("%s: %d pictures, %dx%d\n", outPath.c_str(), nc, gCW, gCH); return 0;
}
