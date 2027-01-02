#include "asset/formats.h"
#include <cstdio>
#include <cstdlib>

#define P "Bip01 "
const char* const kBoneNames[NUM_BONES] = {
  "Bip01", P "Pelvis", P "Spine", P "Spine1", P "Spine2", P "Neck", P "Head",
  P "L Clavicle", P "L UpperArm", P "L Forearm", P "L Hand", P "R Clavicle", P "R UpperArm", P "R Forearm", P "R Hand",
  P "L Thigh", P "L Calf", P "L Foot", P "L Toe0", P "R Thigh", P "R Calf", P "R Foot", P "R Toe0",
  P "L Finger0", P "L Finger01", P "L Finger02", P "L Finger1", P "L Finger11", P "L Finger12", P "L Finger2", P "L Finger21",
  P "L Finger22", P "L Finger3", P "L Finger31", P "L Finger32", P "L Finger4", P "L Finger41", P "L Finger42",
  P "R Finger0", P "R Finger01", P "R Finger02", P "R Finger1", P "R Finger11", P "R Finger12", P "R Finger2", P "R Finger21",
  P "R Finger22", P "R Finger3", P "R Finger31", P "R Finger32", P "R Finger4", P "R Finger41", P "R Finger42",
  P "REye", P "LEye", P "MJaw", P "MBottomLip", P "MTongue", P "LMouthBottom", P "RMouthBottom", P "RMasseter", P "LMasseter",
  P "MUpperLip", P "RCaninus", P "LCaninus", P "REyeBlinkBottom", P "LEyeBlinkBottom", P "RUpperlip", P "LUpperlip",
  P "RMouthCorner", P "LMouthCorner", P "RCheek", P "LCheek", P "REyeBlinkTop", P "LEyeBlinkTop", P "RInnerEyebrow",
  P "LInnerEyebrow", P "MMiddleEyebrow", P "ROuterEyebrow", P "LOuterEyebrow", P "MNose",
};
#undef P

int boneIndex(const char* name) {
  for (int i = 0; i < NUM_BONES; i++) if (!strcmp(name, kBoneNames[i])) return i;
  return -1;
}

bool readFile(const char* path, std::vector<u8>& out) {
  FILE* f = fopen(path, "rb"); if (!f) return false;
  fseek(f, 0, SEEK_END); long n = ftell(f); fseek(f, 0, SEEK_SET);
  if (n < 0) { fclose(f); return false; }
  out.resize(size_t(n)); size_t got = n ? fread(out.data(), 1, size_t(n), f) : 0; fclose(f);
  return got == size_t(n);
}
bool writeFile(const char* path, const void* data, size_t size) {
  FILE* f = fopen(path, "wb"); if (!f) return false;
  bool ok = fwrite(data, 1, size, f) == size; return fclose(f) == 0 && ok;
}

namespace {
struct Reader {
  const u8 *p, *e; bool ok = true;
  void get(void* d, size_t n) { if (size_t(e - p) < n) { ok = false; memset(d, 0, n); p = e; return; } memcpy(d, p, n); p += n; }
  bool room(u64 n) { if (u64(e - p) < n) ok = false; return ok; }
};
struct Writer { std::vector<u8> b; void put(const void* d, size_t n) { const u8* s = (const u8*)d; b.insert(b.end(), s, s + n); } };
}

int Mesh::morph(const char* name) const { for (size_t i = 0; i < morphs.size(); i++) if (morphs[i].name == name) return int(i); return -1; }

bool loadMesh(const char* path, Mesh& m) {
  std::vector<u8> d; if (!readFile(path, d)) return false;
  Reader r{d.data(), d.data() + d.size()}; DfmHeader h; r.get(&h, sizeof h);
  if (!r.ok || h.magic != DFM_MAGIC || h.numBones > 256 || h.numSubmeshes > 1024) return false;
  m = Mesh(); m.flags = h.flags; m.bmin = {h.bmin[0], h.bmin[1], h.bmin[2]}; m.bmax = {h.bmax[0], h.bmax[1], h.bmax[2]};
  for (u32 i = 0; i < h.numSubmeshes; i++) { DfmSubmesh s; r.get(&s, sizeof s); s.material[47] = 0; m.subs.push_back({s.material, s.firstIndex, s.numIndices}); }
  for (u32 i = 0; i < h.numBones; i++) {
    DfmBone b; r.get(&b, sizeof b); m.parent.push_back(b.parent);
    m.bindLocal.push_back({{b.rot[0], b.rot[1], b.rot[2], b.rot[3]}, {b.pos[0], b.pos[1], b.pos[2]}});
    const float* v = b.invBind; mat3 rm{{{v[0], v[4], v[8]}, {v[1], v[5], v[9]}, {v[2], v[6], v[10]}}};
    m.invBind.push_back({fromMat3(rm), {v[3], v[7], v[11]}});
  }
  if (!r.room(u64(h.numVerts) * sizeof(Vertex) + u64(h.numIndices) * 4)) return false;
  m.verts.resize(h.numVerts); if (h.numVerts) r.get(m.verts.data(), h.numVerts * sizeof(Vertex));
  m.indices.resize(h.numIndices); if (h.numIndices) r.get(m.indices.data(), size_t(h.numIndices) * 4);
  for (u32 i = 0; i < h.numMorphs && r.ok; i++) {
    DfmMorphHeader mh; r.get(&mh, sizeof mh); mh.name[31] = 0; if (!r.room(u64(mh.count) * sizeof(DfmMorphDelta))) return false;
    Morph mo; mo.name = mh.name; mo.deltas.resize(mh.count); if (mh.count) r.get(mo.deltas.data(), mh.count * sizeof(DfmMorphDelta));
    m.morphs.push_back(std::move(mo));
  }
  for (u32 i : m.indices) if (i >= h.numVerts) return false;
  return r.ok;
}

bool saveMesh(const char* path, const Mesh& m) {
  Writer w; DfmHeader h{}; h.magic = DFM_MAGIC; h.flags = m.flags | (m.morphs.empty() ? 0u : u32(DFM_MORPHS));
  h.numVerts = u32(m.verts.size()); h.numIndices = u32(m.indices.size()); h.numSubmeshes = u32(m.subs.size()); h.numBones = u32(m.parent.size()); h.numMorphs = u32(m.morphs.size());
  vec3 lo{1e9f, 1e9f, 1e9f}, hi{-1e9f, -1e9f, -1e9f};
  for (auto& v : m.verts) { vec3 p{v.pos[0], v.pos[1], v.pos[2]}; lo = vmin(lo, p); hi = vmax(hi, p); }
  memcpy(h.bmin, &lo, 12); memcpy(h.bmax, &hi, 12); w.put(&h, sizeof h);
  for (auto& s : m.subs) { DfmSubmesh d{}; snprintf(d.material, sizeof d.material, "%s", s.material.c_str()); d.firstIndex = s.first; d.numIndices = s.count; w.put(&d, sizeof d); }
  for (size_t i = 0; i < m.parent.size(); i++) {
    DfmBone b{}; snprintf(b.name, sizeof b.name, "%s", i < size_t(NUM_BONES) ? kBoneNames[i] : "extra"); b.parent = m.parent[i];
    memcpy(b.pos, &m.bindLocal[i].p, 12); memcpy(b.rot, &m.bindLocal[i].q, 16);
    mat3 r = toMat3(m.invBind[i].q); vec3 t = m.invBind[i].p;
    for (int row = 0; row < 3; row++) { for (int c = 0; c < 3; c++) b.invBind[row * 4 + c] = r.c[c][row]; b.invBind[row * 4 + 3] = t[row]; }
    w.put(&b, sizeof b);
  }
  w.put(m.verts.data(), m.verts.size() * sizeof(Vertex)); w.put(m.indices.data(), m.indices.size() * 4);
  for (auto& mo : m.morphs) { DfmMorphHeader mh{}; snprintf(mh.name, sizeof mh.name, "%s", mo.name.c_str()); mh.count = u32(mo.deltas.size()); w.put(&mh, sizeof mh); w.put(mo.deltas.data(), mo.deltas.size() * sizeof(DfmMorphDelta)); }
  return writeFile(path, w.b.data(), w.b.size());
}

float Clip::eventTime(const char* n, float fallback) const { for (auto& e : events) if (!strcmp(e.name, n)) return e.time; return fallback; }

bool loadClip(const char* path, Clip& c) {
  std::vector<u8> d; if (!readFile(path, d)) return false;
  Reader r{d.data(), d.data() + d.size()}; DfaHeader h; r.get(&h, sizeof h);
  if (!r.ok || h.magic != DFA_MAGIC || h.numFrames == 0 || h.numEvents > 4096) return false;
  c = Clip(); const char* s = strrchr(path, '/'); c.name = s ? s + 1 : path; size_t dt = c.name.rfind('.'); if (dt != std::string::npos) c.name.resize(dt);
  c.flags = h.flags; c.fps = h.fps > 0 ? h.fps : 30;
  c.events.resize(h.numEvents); for (auto& e : c.events) { r.get(&e, sizeof e); e.name[27] = 0; }
  if (!r.room(u64(h.numFrames) * sizeof(ClipFrame))) return false;
  c.frames.resize(h.numFrames); r.get(c.frames.data(), h.numFrames * sizeof(ClipFrame)); return r.ok;
}
bool saveClip(const char* path, const Clip& c) {
  Writer w; DfaHeader h{}; h.magic = DFA_MAGIC; h.flags = c.flags; h.numFrames = u32(c.frames.size()); h.numEvents = u32(c.events.size()); h.fps = c.fps; h.hipScale = 1;
  w.put(&h, sizeof h); for (auto& e : c.events) w.put(&e, sizeof e); w.put(c.frames.data(), c.frames.size() * sizeof(ClipFrame));
  return writeFile(path, w.b.data(), w.b.size());
}

static quat unpackQ(const i16* s) { const float k = 1.0f / 32767.0f; return {s[0] * k, s[1] * k, s[2] * k, s[3] * k}; }

void sampleClip(const Clip& c, float t, Pose& o) {
  int n = int(c.frames.size()); if (!n) return;      // a clip that could not be read: whoever asked keeps his pose
  float f = t * c.fps, laps = 0;
  if (n < 2) f = 0;
  else if (c.loop()) { float len = float(n - 1); laps = floorf(f / len); f -= laps * len; }
  f = clampf(f, 0, float(n - 1)); int i0 = int(f), i1 = i0 + 1 < n ? i0 + 1 : i0; float u = f - i0;
  const ClipFrame &a = c.frames[i0], &b = c.frames[i1];
  o.root = {lerpf(a.root[0], b.root[0], u), lerpf(a.root[1], b.root[1], u), a.root[2] + wrapPi(b.root[2] - a.root[2]) * u};
  if (laps != 0 && (c.flags & DFA_ROOT_MOTION)) { const ClipFrame& e = c.frames[n - 1]; o.root.x += laps * e.root[0]; o.root.y += laps * e.root[1]; }
  o.hip = {lerpf(a.hip[0], b.hip[0], u), lerpf(a.hip[1], b.hip[1], u), lerpf(a.hip[2], b.hip[2], u)};
  for (int i = 0; i < NUM_BODY_BONES; i++) o.q[i] = nlerp(unpackQ(a.rot[i]), unpackQ(b.rot[i]), u);
}

void blendPose(Pose& a, const Pose& b, float t) {
  if (t <= 0) return;
  if (t >= 1) { a = b; return; }
  a.hip = lerp(a.hip, b.hip, t); a.root = lerp(a.root, b.root, t); for (int i = 0; i < NUM_BONES; i++) a.q[i] = nlerp(a.q[i], b.q[i], t);
}
void blendPoseMask(Pose& a, const Pose& b, const float* w, float t) {
  a.hip = lerp(a.hip, b.hip, t * w[0]); for (int i = 0; i < NUM_BONES; i++) if (w[i] * t > 0) a.q[i] = nlerp(a.q[i], b.q[i], w[i] * t);
}

void poseToWorld(const Mesh& m, const Pose& p, const xform& at, float scale, xform* W) {
  // bindLocal[0].p.y is the pelvis height of this character's bind pose.
  float hipH = m.bindLocal.empty() ? 1.0f : m.bindLocal[0].p.y;
  int n = int(m.parent.size()); if (n > NUM_BONES) n = NUM_BONES;
  for (int i = 0; i < n; i++) {
    if (m.parent[i] < 0) W[i] = at * xform{p.q[i], p.hip * (hipH * scale)};
    else W[i] = W[m.parent[i]] * xform{p.q[i], m.bindLocal[i].p * scale};
  }
}
