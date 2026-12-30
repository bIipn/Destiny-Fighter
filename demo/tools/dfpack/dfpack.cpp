// dfpack: turns source characters and motion files into the game's own formats.
//
//   dfpack char  in.fbx out.dfm [--facial f.fbx --morphs a,b,c] [--shape file] [--scale s] [--subdiv n] [--rename from=to]... [--drop material]... [--dropbones "Bone A,Bone B"]
//   dfpack anim  in.fbx out.dfa [--start s] [--end s] [--fps 30] [--loop] [--root] [--mirror] [--event name=time]... [--speed x] [--yaw deg]
//   dfpack bvh   in.bvh out.dfa  (same options, plus --nolock to leave the feet alone)
//   dfpack static in.fbx|in.obj out.dfm [--scale s] [--rename from=to]... [--drop material]... [--yaw deg] [--ground]     props and buildings
//   dfpack info  file.dfm|file.dfa
//
// Shape file, one bone per line:  <bone name without "Bip01 ">  length thickY thickZ     (# starts a comment)
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <map>
#include <string>
#include <unordered_map>
#include <vector>
#include "asset/formats.h"
#include "ufbx/ufbx.h"

using std::string; using std::vector;

struct Args {
  vector<string> pos; std::multimap<string, string> opt;
  static bool flag(const string& s) { return s == "--loop" || s == "--root" || s == "--mirror" || s == "--nolock" || s == "--ground"; }
  Args(int c, char** v) { for (int i = 2; i < c; i++) { string s = v[i]; if (s.rfind("--", 0) == 0) { if (flag(s) || i + 1 >= c) opt.emplace(s, ""); else opt.emplace(s, v[++i]); } else pos.push_back(s); } }
  bool has(const char* k) const { return opt.count(k) > 0; }
  string str(const char* k, const char* d = "") const { auto i = opt.find(k); return i == opt.end() ? d : i->second; }
  float num(const char* k, float d) const { auto i = opt.find(k); return i == opt.end() ? d : float(atof(i->second.c_str())); }
  vector<string> all(const char* k) const { vector<string> r; auto e = opt.equal_range(k); for (auto i = e.first; i != e.second; ++i) r.push_back(i->second); return r; }
};
static vector<string> split(const string& s, char c) { vector<string> r; string t; for (char ch : s) { if (ch == c) { if (!t.empty()) r.push_back(t); t.clear(); } else t += ch; } if (!t.empty()) r.push_back(t); return r; }
[[noreturn]] static void die(const string& m) { fprintf(stderr, "dfpack: %s\n", m.c_str()); exit(1); }

static vec3 V(ufbx_vec3 v) { return {float(v.x), float(v.y), float(v.z)}; }
static xform rigid(const ufbx_matrix& m) { return {fromMat3({{normalize(V(m.cols[0])), normalize(V(m.cols[1])), normalize(V(m.cols[2]))}}), V(m.cols[3])}; }

static ufbx_scene* loadFbx(const string& path) {
  ufbx_load_opts o = {}; o.target_axes = ufbx_axes_right_handed_y_up; o.target_unit_meters = 1; o.space_conversion = UFBX_SPACE_CONVERSION_MODIFY_GEOMETRY; o.generate_missing_normals = true; o.obj_axes = ufbx_axes_right_handed_y_up; o.obj_unit_meters = 1; o.obj_search_mtl_by_filename = true;
  ufbx_error e; ufbx_scene* s = ufbx_load_file(path.c_str(), &o, &e);
  if (!s) { char b[512]; ufbx_format_error(b, sizeof b, &e); die(path + ": " + b); }
  return s;
}

// The parent of each bone in our order, fixed by the Rocketbox rig.
static int parentOf(int b) {
  switch (b) {
    case B_ROOT: return -1; case B_PELVIS: return B_ROOT; case B_SPINE: return B_PELVIS; case B_SPINE1: return B_SPINE; case B_SPINE2: return B_SPINE1;
    case B_NECK: return B_SPINE2; case B_HEAD: return B_NECK; case B_L_CLAV: case B_R_CLAV: return B_NECK; case B_L_THIGH: case B_R_THIGH: return B_SPINE;
  }
  if (b < B_L_FINGER0) return b - 1;
  if (b < B_FACE0) { int k = (b - B_L_FINGER0) % 15, hand = b < B_R_FINGER0 ? B_L_HAND : B_R_HAND; return k % 3 == 0 ? hand : b - 1; }
  const char* n = kBoneNames[b] + 6;
  if (!strcmp(n, "MBottomLip") || !strcmp(n, "MTongue") || !strcmp(n, "LMouthBottom") || !strcmp(n, "RMouthBottom")) return boneIndex("Bip01 MJaw");
  return B_HEAD;
}

// ------------------------------------------------------------------ characters
static void computeTangents(Mesh& m) {
  vector<vec3> t(m.verts.size()), b(m.verts.size());
  for (size_t i = 0; i + 2 < m.indices.size(); i += 3) {
    u32 k[3] = {m.indices[i], m.indices[i + 1], m.indices[i + 2]}; const Vertex &A = m.verts[k[0]], &B = m.verts[k[1]], &C = m.verts[k[2]];
    vec3 e1{B.pos[0] - A.pos[0], B.pos[1] - A.pos[1], B.pos[2] - A.pos[2]}, e2{C.pos[0] - A.pos[0], C.pos[1] - A.pos[1], C.pos[2] - A.pos[2]};
    float u1 = B.uv[0] - A.uv[0], v1 = B.uv[1] - A.uv[1], u2 = C.uv[0] - A.uv[0], v2 = C.uv[1] - A.uv[1], d = u1 * v2 - u2 * v1;
    if (fabsf(d) < 1e-12f) continue;
    d = 1.0f / d; vec3 T = (e1 * v2 - e2 * v1) * d, Bi = (e2 * u1 - e1 * u2) * d; for (u32 j : k) { t[j] += T; b[j] += Bi; }
  }
  for (size_t i = 0; i < m.verts.size(); i++) {
    vec3 n{m.verts[i].normal[0], m.verts[i].normal[1], m.verts[i].normal[2]}, T = t[i] - n * dot(n, t[i]);
    if (length2(T) < 1e-12f) T = cross(n, fabsf(n.y) < 0.9f ? vec3{0, 1, 0} : vec3{1, 0, 0});
    T = normalize(T); float w = dot(cross(n, T), b[i]) < 0 ? -1.0f : 1.0f; float o[4] = {T.x, T.y, T.z, w}; memcpy(m.verts[i].tangent, o, 16);
  }
}

// One round of Phong-tessellation refinement: rounder silhouettes, same texture layout, no cracks.
static void subdivide(Mesh& m) {
  struct Key { i32 x, y, z; bool operator<(const Key& o) const { return x != o.x ? x < o.x : y != o.y ? y < o.y : z < o.z; } };
  std::map<Key, vec3> weld; auto key = [](const Vertex& v) { return Key{i32(lroundf(v.pos[0] * 2e4f)), i32(lroundf(v.pos[1] * 2e4f)), i32(lroundf(v.pos[2] * 2e4f))}; };
  for (auto& v : m.verts) weld[key(v)] += vec3{v.normal[0], v.normal[1], v.normal[2]};
  vector<vec3> wn(m.verts.size()); for (size_t i = 0; i < wn.size(); i++) wn[i] = normalize(weld[key(m.verts[i])]);
  vector<std::unordered_map<u32, DfmMorphDelta>> md(m.morphs.size()); for (size_t k = 0; k < md.size(); k++) for (auto& d : m.morphs[k].deltas) md[k][d.vertex] = d;
  std::unordered_map<u64, u32> mid;
  auto midpoint = [&](u32 a, u32 b) {
    if (a > b) std::swap(a, b); u64 k = (u64(a) << 32) | b; auto it = mid.find(k); if (it != mid.end()) return it->second;
    Vertex A = m.verts[a], B = m.verts[b], v{}; vec3 pa{A.pos[0], A.pos[1], A.pos[2]}, pb{B.pos[0], B.pos[1], B.pos[2]}, c = (pa + pb) * 0.5f;
    vec3 qa = c - wn[a] * dot(c - pa, wn[a]), qb = c - wn[b] * dot(c - pb, wn[b]); vec3 p = lerp(c, (qa + qb) * 0.5f, 0.75f);
    vec3 n = normalize(vec3{A.normal[0] + B.normal[0], A.normal[1] + B.normal[1], A.normal[2] + B.normal[2]});
    memcpy(v.pos, &p, 12); memcpy(v.normal, &n, 12); v.uv[0] = (A.uv[0] + B.uv[0]) * 0.5f; v.uv[1] = (A.uv[1] + B.uv[1]) * 0.5f;
    float w[NUM_BONES] = {}; for (int i = 0; i < 4; i++) { w[A.joints[i]] += A.weights[i]; w[B.joints[i]] += B.weights[i]; }
    int total = 0; for (int i = 0; i < 4; i++) { int best = 0; for (int j = 1; j < NUM_BONES; j++) if (w[j] > w[best]) best = j; v.joints[i] = u8(best); v.weights[i] = u8(w[best] * 0.5f); total += v.weights[i]; w[best] = 0; }
    v.weights[0] = u8(v.weights[0] + 255 - total); for (int i = 0; i < 4; i++) v.color[i] = u8((A.color[i] + B.color[i]) / 2);
    u32 id = u32(m.verts.size()); m.verts.push_back(v); wn.push_back(normalize(wn[a] + wn[b])); mid[k] = id;
    for (size_t j = 0; j < md.size(); j++) {
      auto x = md[j].find(a), y = md[j].find(b); if (x == md[j].end() && y == md[j].end()) continue;
      DfmMorphDelta d{}; d.vertex = id; for (int i = 0; i < 3; i++) { if (x != md[j].end()) { d.dpos[i] += x->second.dpos[i] * 0.5f; d.dnrm[i] += x->second.dnrm[i] * 0.5f; } if (y != md[j].end()) { d.dpos[i] += y->second.dpos[i] * 0.5f; d.dnrm[i] += y->second.dnrm[i] * 0.5f; } }
      m.morphs[j].deltas.push_back(d); md[j][id] = d;
    }
    return id;
  };
  vector<u32> out; vector<Submesh> subs;
  for (auto& s : m.subs) {
    Submesh ns{s.material, u32(out.size()), 0};
    for (u32 i = s.first; i < s.first + s.count; i += 3) { u32 a = m.indices[i], b = m.indices[i + 1], c = m.indices[i + 2], ab = midpoint(a, b), bc = midpoint(b, c), ca = midpoint(c, a); u32 t[12] = {a, ab, ca, ab, b, bc, ca, bc, c, ab, bc, ca}; out.insert(out.end(), t, t + 12); }
    ns.count = u32(out.size()) - ns.first; subs.push_back(ns);
  }
  m.indices = out; m.subs = subs;
}

static void applyShape(Mesh& m, const string& file, float scale) {
  vector<vec3> S(NUM_BONES, vec3{1, 1, 1});
  if (!file.empty()) {
    FILE* f = fopen(file.c_str(), "r"); if (!f) die("cannot open shape " + file); char line[256];
    while (fgets(line, sizeof line, f)) {
      if (char* h = strchr(line, '#')) *h = 0;
      string s = line; while (!s.empty() && isspace((unsigned char)s.back())) s.pop_back(); if (s.empty()) continue;
      size_t cut = s.size(); for (int k = 0; k < 3; k++) { cut = s.find_last_of(" \t", cut - 1); if (cut == string::npos) die("bad shape line: " + s); while (cut > 0 && isspace((unsigned char)s[cut - 1])) cut--; }
      string name = s.substr(0, cut); vec3 v; if (sscanf(s.c_str() + cut, "%f %f %f", &v.x, &v.y, &v.z) != 3) die("bad shape line: " + s);
      int b = boneIndex(("Bip01 " + name).c_str()); if (b < 0) die("unknown bone in shape file: " + name);
      S[b] = v;
    }
    fclose(f);
  }
  vector<xform> oldW(NUM_BONES), newW(NUM_BONES);
  for (int i = 0; i < NUM_BONES; i++) {
    int p = m.parent[i]; oldW[i] = p < 0 ? m.bindLocal[i] : oldW[p] * m.bindLocal[i];
    if (p >= 0) m.bindLocal[i].p = m.bindLocal[i].p * S[p] * scale; else m.bindLocal[i].p = m.bindLocal[i].p * scale;
    newW[i] = p < 0 ? m.bindLocal[i] : newW[p] * m.bindLocal[i];
  }
  auto deform = [&](const Vertex& v, vec3 p, vec3 n, vec3& op, vec3& on) {
    op = {}; on = {}; for (int k = 0; k < 4; k++) { if (!v.weights[k]) continue; int b = v.joints[k]; float w = v.weights[k] / 255.0f; xform inv = inverse(oldW[b]);
      op += (newW[b] * ((inv * p) * S[b] * scale)) * w; vec3 ln = rotate(inv.q, n); on += rotate(newW[b].q, vec3{ln.x / S[b].x, ln.y / S[b].y, ln.z / S[b].z}) * w; }
    on = normalize(on);
  };
  vector<Vertex> src = m.verts;
  for (size_t i = 0; i < src.size(); i++) { vec3 p, n; deform(src[i], {src[i].pos[0], src[i].pos[1], src[i].pos[2]}, {src[i].normal[0], src[i].normal[1], src[i].normal[2]}, p, n); memcpy(m.verts[i].pos, &p, 12); memcpy(m.verts[i].normal, &n, 12); }
  for (auto& mo : m.morphs) for (auto& d : mo.deltas) { const Vertex& s = src[d.vertex]; vec3 p, n; deform(s, {s.pos[0] + d.dpos[0], s.pos[1] + d.dpos[1], s.pos[2] + d.dpos[2]}, {s.normal[0], s.normal[1], s.normal[2]}, p, n); const Vertex& b = m.verts[d.vertex]; vec3 e = p - vec3{b.pos[0], b.pos[1], b.pos[2]}; memcpy(d.dpos, &e, 12); }
  // Put the soles back on the ground.
  float lo = 1e9f; for (auto& v : m.verts) lo = minf(lo, v.pos[1]);
  for (auto& v : m.verts) v.pos[1] -= lo;
  m.bindLocal[0].p.y -= lo; for (auto& w : newW) w.p.y -= lo; for (int i = 0; i < NUM_BONES; i++) m.invBind[i] = inverse(newW[i]);
}

static int cmdChar(const Args& a) {
  if (a.pos.size() < 2) die("char needs in.fbx out.dfm");
  ufbx_scene* s = loadFbx(a.pos[0]); ufbx_mesh* mesh = nullptr; for (auto* x : s->meshes) if (x->skin_deformers.count && (!mesh || x->num_vertices > mesh->num_vertices)) mesh = x;
  if (!mesh) die("no skinned mesh in " + a.pos[0]);
  ufbx_node* inst = mesh->instances[0]; ufbx_skin_deformer* skin = mesh->skin_deformers[0]; ufbx_matrix g2w = inst->geometry_to_world, w2g = ufbx_matrix_invert(&g2w);
  // Rest pose of every bone in world space.
  vector<xform> bind(NUM_BONES); vector<bool> have(NUM_BONES, false); vector<int> clusterBone(skin->clusters.count, 0);
  for (auto* n : s->nodes) { int b = boneIndex(n->name.data); if (b >= 0) { bind[b] = rigid(n->node_to_world); have[b] = true; } }
  for (size_t i = 0; i < skin->clusters.count; i++) { auto* c = skin->clusters[i]; int b = c->bone_node ? boneIndex(c->bone_node->name.data) : -1; if (b < 0) die(string("unknown bone ") + (c->bone_node ? c->bone_node->name.data : "?")); clusterBone[i] = b;
    ufbx_matrix w2b = ufbx_matrix_mul(&c->geometry_to_bone, &w2g), b2w = ufbx_matrix_invert(&w2b); bind[b] = rigid(b2w); have[b] = true; }
  for (int i = 0; i < NUM_BONES; i++) if (!have[i]) { int p = parentOf(i); if (p < 0) die("no root bone"); bind[i] = bind[p]; fprintf(stderr, "note: %s missing, using its parent\n", kBoneNames[i]); }
  // Face +Z, feet centred on the origin.
  vec3 toe = flat(bind[B_L_TOE].p - bind[B_L_FOOT].p) + flat(bind[B_R_TOE].p - bind[B_R_FOOT].p); xform turn{yawQuat(-yawOf(toe)), {}}; vec3 mid = turn * ((bind[B_L_FOOT].p + bind[B_R_FOOT].p) * 0.5f); turn.p = {-mid.x, 0, -mid.z};
  for (auto& b : bind) b = turn * b;
  Mesh m; m.flags = DFM_SKINNED; m.parent.resize(NUM_BONES); m.bindLocal.resize(NUM_BONES); m.invBind.resize(NUM_BONES);
  for (int i = 0; i < NUM_BONES; i++) { int p = parentOf(i); m.parent[i] = p; m.bindLocal[i] = p < 0 ? bind[i] : inverse(bind[p]) * bind[i]; m.invBind[i] = inverse(bind[i]); }

  std::map<string, string> rename; for (auto& r : a.all("--rename")) { auto e = r.find('='); if (e != string::npos) rename[r.substr(0, e)] = r.substr(e + 1); }
  vector<string> drop = a.all("--drop"), dropBones; for (auto& r : a.all("--dropbones")) for (auto& b : split(r, ',')) dropBones.push_back("Bip01 " + b);
  vector<bool> kill(NUM_BONES, false); for (auto& b : dropBones) { int i = boneIndex(b.c_str()); if (i < 0) die("unknown bone " + b); kill[i] = true; }
  struct VK { u32 cp; float n[3], uv[2]; bool operator<(const VK& o) const { return memcmp(this, &o, sizeof(VK)) < 0; } };
  std::map<VK, u32> seen; vector<u32> cpOf; vector<uint32_t> tri(mesh->max_face_triangles * 3);
  for (size_t mi = 0; mi < mesh->material_parts.count; mi++) {
    auto& part = mesh->material_parts[mi]; string name = mi < mesh->materials.count ? mesh->materials[mi]->name.data : "default"; if (rename.count(name)) name = rename[name];
    bool skip = false; for (auto& d : drop) if (name.find(d) != string::npos) skip = true; if (skip) continue;
    Submesh sub{name, u32(m.indices.size()), 0};
    for (size_t fi = 0; fi < part.face_indices.count; fi++) {
      uint32_t nt = ufbx_triangulate_face(tri.data(), tri.size(), mesh, mesh->faces[part.face_indices[fi]]);
      for (uint32_t t = 0; t < nt * 3; t += 3) {
        u32 id[3]; bool dead = false;
        for (int c = 0; c < 3; c++) {
          uint32_t ix = tri[t + c]; u32 cp = mesh->vertex_indices[ix]; vec3 p = turn * V(ufbx_transform_position(&g2w, mesh->vertices[cp])); ufbx_vec3 nn = ufbx_get_vertex_vec3(&mesh->vertex_normal, ix); vec3 n = normalize(rotate(turn.q, V(ufbx_transform_direction(&g2w, nn))));
          ufbx_vec2 uv = mesh->vertex_uv.exists ? ufbx_get_vertex_vec2(&mesh->vertex_uv, ix) : ufbx_vec2{0, 0}; VK k; memset(&k, 0, sizeof k); k.cp = cp; memcpy(k.n, &n, 12); k.uv[0] = float(uv.x); k.uv[1] = 1.0f - float(uv.y);
          auto it = seen.find(k); if (it != seen.end()) { id[c] = it->second; } else {
            Vertex v{}; memcpy(v.pos, &p, 12); memcpy(v.normal, &n, 12); v.uv[0] = k.uv[0]; v.uv[1] = k.uv[1];
            auto sv = skin->vertices[cp]; float w[4] = {}; int b[4] = {}; uint32_t cnt = sv.num_weights < 4 ? sv.num_weights : 4; float sum = 0;
            for (uint32_t q = 0; q < cnt; q++) { auto sw = skin->weights[sv.weight_begin + q]; w[q] = float(sw.weight); b[q] = clusterBone[sw.cluster_index]; sum += w[q]; }
            if (sum <= 0) { w[0] = sum = 1; b[0] = B_PELVIS; }
            int total = 0; for (int q = 0; q < 4; q++) { v.joints[q] = u8(b[q]); v.weights[q] = u8(w[q] / sum * 255.0f + 0.5f); total += v.weights[q]; } v.weights[0] = u8(v.weights[0] + 255 - total);
            float hand = 0, head = 0; for (int q = 0; q < 4; q++) { int j = v.joints[q]; float ww = v.weights[q]; if (j == B_L_HAND || j == B_R_HAND || (j >= B_L_FINGER0 && j < B_FACE0)) hand += ww; if (j == B_HEAD || j >= B_FACE0) head += ww; }
            v.color[0] = 255; v.color[1] = u8(minf(hand, 255)); v.color[2] = u8(minf(head, 255)); v.color[3] = 255;
            id[c] = u32(m.verts.size()); m.verts.push_back(v); cpOf.push_back(cp); seen[k] = id[c];
          }
          if (kill[m.verts[id[c]].joints[0]]) dead = true;
        }
        if (!dead) for (u32 x : id) m.indices.push_back(x);
      }
    }
    sub.count = u32(m.indices.size()) - sub.first; if (sub.count) m.subs.push_back(sub);
  }
  // Face shapes come from the separate facial file; its points are in the same order.
  if (a.has("--facial")) {
    ufbx_scene* fs = loadFbx(a.str("--facial")); ufbx_mesh* fm = nullptr; for (auto* x : fs->meshes) if (x->blend_deformers.count) fm = x;
    if (!fm || fm->num_vertices != mesh->num_vertices) die("facial mesh does not match " + a.pos[0]);
    ufbx_matrix fg = fm->instances[0]->geometry_to_world; vec3 ft{}; // the facial file may face another way: find the yaw that lines the two meshes up
    float bestErr = 1e9f, bestYaw = 0; for (int q = 0; q < 4; q++) { xform r{yawQuat(q * PI * 0.5f), {}}; vec3 off{}; float err = 0; size_t st = fm->num_vertices / 200 + 1, n = 0; vector<vec3> A, B; for (size_t i = 0; i < fm->num_vertices; i += st) { A.push_back(r * V(ufbx_transform_position(&fg, fm->vertices[i]))); B.push_back(turn * V(ufbx_transform_position(&g2w, mesh->vertices[i]))); off += B.back() - A.back(); n++; } off *= 1.0f / n; for (size_t i = 0; i < n; i++) err += length(A[i] + off - B[i]); err /= n; if (err < bestErr) { bestErr = err; bestYaw = q * PI * 0.5f; ft = off; } }
    fprintf(stderr, "facial mesh lines up within %.4f m\n", bestErr); if (bestErr > 0.02f) die("facial mesh does not line up");
    quat fq = yawQuat(bestYaw); vector<vector<u32>> byCp(mesh->num_vertices); for (size_t i = 0; i < cpOf.size(); i++) byCp[cpOf[i]].push_back(u32(i));
    vector<string> want = split(a.str("--morphs"), ',');
    for (auto* ch : fm->blend_deformers[0]->channels) {
      string n = ch->name.data; size_t dt = n.rfind('.'); if (dt != string::npos) n = n.substr(dt + 1);
      if (!want.empty() && std::find(want.begin(), want.end(), n) == want.end()) continue;
      if (!ch->keyframes.count) continue;
      ufbx_blend_shape* sh = ch->keyframes[ch->keyframes.count - 1].shape; Morph mo; mo.name = n;
      for (size_t i = 0; i < sh->num_offsets; i++) { u32 cp = sh->offset_vertices[i]; vec3 d = rotate(fq, V(ufbx_transform_direction(&fg, sh->position_offsets[i]))); if (length(d) < 2e-5f) continue; for (u32 v : byCp[cp]) { DfmMorphDelta md{}; md.vertex = v; memcpy(md.dpos, &d, 12); mo.deltas.push_back(md); } }
      m.morphs.push_back(std::move(mo));
    }
  }
  applyShape(m, a.str("--shape"), a.num("--scale", 1.0f));
  for (int i = int(a.num("--subdiv", 0)); i > 0; i--) subdivide(m);
  computeTangents(m); if (!saveMesh(a.pos[1].c_str(), m)) die("cannot write " + a.pos[1]);
  vec3 lo{1e9f, 1e9f, 1e9f}, hi{-1e9f, -1e9f, -1e9f}; for (auto& v : m.verts) { vec3 p{v.pos[0], v.pos[1], v.pos[2]}; lo = vmin(lo, p); hi = vmax(hi, p); }
  printf("%s: %zu verts, %zu tris, %zu parts, %zu face shapes, height %.3f m, hip %.3f m\n", a.pos[1].c_str(), m.verts.size(), m.indices.size() / 3, m.subs.size(), m.morphs.size(), hi.y - lo.y, m.bindLocal[0].p.y);
  for (auto& x : m.subs) printf("  part %s: %u tris\n", x.material.c_str(), x.count / 3);
  return 0;
}

// Props and buildings: every mesh in the file becomes one mesh, split by material. Vertex colours are kept (red = baked shade).
static int cmdStatic(const Args& a) {
  if (a.pos.size() < 2) die("static needs in.fbx out.dfm");
  ufbx_scene* s = loadFbx(a.pos[0]); Mesh m; float scale = a.num("--scale", 1); xform turn{yawQuat(a.num("--yaw", 0) * DEG), {}};
  std::map<string, string> rename; for (auto& r : a.all("--rename")) { auto e = r.find('='); if (e != string::npos) rename[r.substr(0, e)] = r.substr(e + 1); }
  vector<string> drop = a.all("--drop"); std::map<string, vector<u32>> parts; vector<string> order;
  struct VK { float p[3], n[3], uv[2]; u8 c[4]; bool operator<(const VK& o) const { return memcmp(this, &o, sizeof(VK)) < 0; } };
  std::map<VK, u32> seen;
  for (auto* n : s->nodes) {
    ufbx_mesh* mesh = n->mesh; if (!mesh || !n->visible) continue;
    ufbx_matrix g = n->geometry_to_world; ufbx_matrix nm = ufbx_matrix_for_normals(&g); bool flip = ufbx_matrix_determinant(&g) < 0; vector<uint32_t> tri(mesh->max_face_triangles * 3);
    for (size_t mi = 0; mi < mesh->material_parts.count; mi++) {
      auto& part = mesh->material_parts[mi]; ufbx_material* mt = mi < n->materials.count ? n->materials[mi] : mi < mesh->materials.count ? mesh->materials[mi] : nullptr; string name = mt ? mt->name.data : "default"; if (rename.count(name)) name = rename[name];
      bool skip = false; for (auto& d : drop) if (name.find(d) != string::npos) skip = true;
      if (skip) continue;
      if (!parts.count(name)) order.push_back(name);
      auto& idx = parts[name];
      for (size_t fi = 0; fi < part.face_indices.count; fi++) {
        uint32_t nt = ufbx_triangulate_face(tri.data(), tri.size(), mesh, mesh->faces[part.face_indices[fi]]);
        for (uint32_t t = 0; t < nt * 3; t += 3) { u32 id[3]; for (int c = 0; c < 3; c++) {
          uint32_t ix = tri[t + c]; vec3 p = turn * (V(ufbx_transform_position(&g, mesh->vertices[mesh->vertex_indices[ix]])) * scale); vec3 nn = normalize(rotate(turn.q, V(ufbx_transform_direction(&nm, ufbx_get_vertex_vec3(&mesh->vertex_normal, ix)))));
          ufbx_vec2 uv = mesh->vertex_uv.exists ? ufbx_get_vertex_vec2(&mesh->vertex_uv, ix) : ufbx_vec2{0, 0}; ufbx_vec4 col = mesh->vertex_color.exists ? ufbx_get_vertex_vec4(&mesh->vertex_color, ix) : ufbx_vec4{1, 1, 1, 1};
          VK k; memset(&k, 0, sizeof k); memcpy(k.p, &p, 12); memcpy(k.n, &nn, 12); k.uv[0] = float(uv.x); k.uv[1] = 1 - float(uv.y); for (int q = 0; q < 4; q++) k.c[q] = u8(sat(float(col.v[q])) * 255 + 0.5f);
          auto it = seen.find(k); if (it != seen.end()) id[c] = it->second; else { Vertex v{}; memcpy(v.pos, k.p, 12); memcpy(v.normal, k.n, 12); memcpy(v.uv, k.uv, 8); memcpy(v.color, k.c, 4); id[c] = u32(m.verts.size()); m.verts.push_back(v); seen[k] = id[c]; } }
          if (flip) std::swap(id[1], id[2]);
          if (id[0] != id[1] && id[1] != id[2] && id[0] != id[2]) idx.insert(idx.end(), id, id + 3); }
      }
    }
  }
  if (m.verts.empty()) die("nothing to convert in " + a.pos[0]);
  if (a.has("--ground")) { float lo = 1e9f; for (auto& v : m.verts) lo = minf(lo, v.pos[1]); for (auto& v : m.verts) v.pos[1] -= lo; }
  for (auto& n : order) { Submesh sub{n, u32(m.indices.size()), u32(parts[n].size())}; m.indices.insert(m.indices.end(), parts[n].begin(), parts[n].end()); if (sub.count) m.subs.push_back(sub); }
  computeTangents(m); if (!saveMesh(a.pos[1].c_str(), m)) die("cannot write " + a.pos[1]);
  vec3 lo{1e9f, 1e9f, 1e9f}, hi{-1e9f, -1e9f, -1e9f}; for (auto& v : m.verts) { vec3 p{v.pos[0], v.pos[1], v.pos[2]}; lo = vmin(lo, p); hi = vmax(hi, p); }
  printf("%s: %zu verts, %zu tris, size %.2f x %.2f x %.2f m, y %.2f to %.2f\n", a.pos[1].c_str(), m.verts.size(), m.indices.size() / 3, hi.x - lo.x, hi.y - lo.y, hi.z - lo.z, lo.y, hi.y); for (auto& x : m.subs) printf("  part %s: %u tris\n", x.material.c_str(), x.count / 3);
  return 0;
}

// ------------------------------------------------------------------ motion
// World-space body motion: one rotation per body bone and the root position, before it becomes a clip.
struct Motion { float fps = 30; float hipHeight = 1; vector<vec3> root; vector<vector<quat>> world; vec3 rootFwd; };

static int mirrorBone(int b) {
  if (b >= B_L_CLAV && b <= B_L_HAND) return b + 4;
  if (b >= B_R_CLAV && b <= B_R_HAND) return b - 4;
  if (b >= B_L_THIGH && b <= B_L_TOE) return b + 4;
  if (b >= B_R_THIGH && b <= B_R_TOE) return b - 4;
  if (b >= B_L_FINGER0 && b < B_R_FINGER0) return b + 15;
  if (b >= B_R_FINGER0 && b < B_FACE0) return b - 15;
  return b;
}

static Clip toClip(Motion mo, const Args& a, const vector<quat>& bindWorld) {
  int n = int(mo.root.size()); if (n < 1) die("empty motion");
  if (a.has("--mirror")) {
    // Reflect across the character's own left-right plane, relative to the rest pose.
    auto flip = [](quat q) { return quat{q.x, -q.y, -q.z, q.w}; };
    for (int f = 0; f < n; f++) { mo.root[f].x = -mo.root[f].x; vector<quat> w(NUM_BODY_BONES); for (int b = 0; b < NUM_BODY_BONES; b++) { int s = mirrorBone(b); quat d = mo.world[f][s] * conj(bindWorld[s]); w[b] = flip(d) * bindWorld[b]; } mo.world[f] = w; }
  }
  vector<float> yaw(n), gx(n), gz(n); vec3 fl = rotate(conj(bindWorld[B_ROOT]), {0, 0, 1});
  for (int f = 0; f < n; f++) { yaw[f] = yawOf(flat(rotate(mo.world[f][B_ROOT], fl))); if (f) yaw[f] = yaw[f - 1] + wrapPi(yaw[f] - yaw[f - 1]); gx[f] = mo.root[f].x; gz[f] = mo.root[f].z; }
  float y0 = yaw[0], x0 = gx[0], z0 = gz[0]; bool rootMotion = a.has("--root");
  if (rootMotion) { auto smooth = [&](vector<float>& v) { vector<float> o(v); int r = int(mo.fps * 0.25f); for (int i = 0; i < n; i++) { float s = 0, w = 0; for (int k = -r; k <= r; k++) { int j = i + k; j = j < 0 ? 0 : j >= n ? n - 1 : j; float ww = 1.0f - fabsf(float(k)) / (r + 1); s += v[j] * ww; w += ww; } o[i] = s / w; } v = o; }; smooth(yaw); smooth(gx); smooth(gz); y0 = yaw[0]; x0 = gx[0]; z0 = gz[0]; }
  Clip c; c.fps = mo.fps; c.flags = (a.has("--loop") ? DFA_LOOP : 0) | (rootMotion ? DFA_ROOT_MOTION : 0); c.frames.resize(n); float off = a.num("--yaw", 0) * DEG; xform base = inverse(xform{yawQuat(y0 - off), {x0, 0, z0}});
  for (int f = 0; f < n; f++) {
    ClipFrame& o = c.frames[f]; xform g = rootMotion ? base * xform{yawQuat(yaw[f] - off), {gx[f], 0, gz[f]}} : xform{}; o.root[0] = g.p.x; o.root[1] = g.p.z; o.root[2] = rootMotion ? yaw[f] - y0 : 0; o.root[3] = 0;
    xform local = inverse(g) * base * xform{mo.world[f][B_ROOT], mo.root[f]}; vec3 h = local.p * (1.0f / mo.hipHeight); memcpy(o.hip, &h, 12);
    quat space = conj(g.q) * base.q;
    for (int b = 0; b < NUM_BODY_BONES; b++) { int p = parentOf(b); quat q = p < 0 ? space * mo.world[f][b] : conj(mo.world[f][p]) * mo.world[f][b]; q = normalize(q); if (f) { const i16* pr = c.frames[f - 1].rot[b]; if (q.x * pr[0] + q.y * pr[1] + q.z * pr[2] + q.w * pr[3] < 0) q = {-q.x, -q.y, -q.z, -q.w}; } o.rot[b][0] = i16(lroundf(q.x * 32767)); o.rot[b][1] = i16(lroundf(q.y * 32767)); o.rot[b][2] = i16(lroundf(q.z * 32767)); o.rot[b][3] = i16(lroundf(q.w * 32767)); }
  }
  // Make loops meet: spread the end-to-start difference over the last part of the clip.
  if (a.has("--loop") && n > 8) {
    int k = int(minf(mo.fps * 0.4f, n * 0.35f)); ClipFrame first = c.frames[0];
    for (int i = 0; i <= k; i++) { ClipFrame& o = c.frames[n - 1 - k + i]; float t = smooth01(float(i) / k); for (int j = 0; j < 3; j++) o.hip[j] = lerpf(o.hip[j], first.hip[j], t);
      for (int b = 0; b < NUM_BODY_BONES; b++) { quat p{o.rot[b][0] / 32767.f, o.rot[b][1] / 32767.f, o.rot[b][2] / 32767.f, o.rot[b][3] / 32767.f}, q{first.rot[b][0] / 32767.f, first.rot[b][1] / 32767.f, first.rot[b][2] / 32767.f, first.rot[b][3] / 32767.f}; quat r = nlerp(p, q, t); o.rot[b][0] = i16(lroundf(r.x * 32767)); o.rot[b][1] = i16(lroundf(r.y * 32767)); o.rot[b][2] = i16(lroundf(r.z * 32767)); o.rot[b][3] = i16(lroundf(r.w * 32767)); } }
  }
  float sp = a.num("--speed", 1.0f); c.fps *= sp;
  for (auto& e : a.all("--event")) { auto k = e.find('='); if (k == string::npos) die("event needs name=time"); DfaEvent ev{}; snprintf(ev.name, sizeof ev.name, "%s", e.substr(0, k).c_str()); ev.time = float(atof(e.c_str() + k + 1)); c.events.push_back(ev); }
  return c;
}

static int finishClip(const Clip& c, const string& out) { if (!saveClip(out.c_str(), c)) die("cannot write " + out); printf("%s: %zu frames, %.2f s%s%s\n", out.c_str(), c.frames.size(), c.duration(), c.loop() ? ", loops" : "", (c.flags & DFA_ROOT_MOTION) ? ", moves" : ""); return 0; }

// The reference character defines the rest pose that motion is expressed against.
static Mesh gRef; static vector<xform> gRefW;
static void loadRef(const Args& a) {
  string p = a.str("--ref"); if (p.empty()) if (const char* e = getenv("DF_REF")) p = e;
  if (p.empty()) die("motion needs --ref character.dfm (or DF_REF)");
  if (!loadMesh(p.c_str(), gRef) || gRef.parent.size() < size_t(NUM_BONES)) die("cannot load reference " + p);
  gRefW.resize(NUM_BONES); for (int i = 0; i < NUM_BONES; i++) gRefW[i] = gRef.parent[i] < 0 ? gRef.bindLocal[i] : gRefW[gRef.parent[i]] * gRef.bindLocal[i];
}
static vector<quat> refRot() { vector<quat> r; for (auto& w : gRefW) r.push_back(w.q); return r; }

static int cmdAnim(const Args& a) {
  if (a.pos.size() < 2) die("anim needs in.fbx out.dfa");
  loadRef(a); ufbx_scene* s = loadFbx(a.pos[0]); vector<ufbx_node*> nodes(NUM_BODY_BONES, nullptr); for (auto* n : s->nodes) { int b = boneIndex(n->name.data); if (b >= 0 && b < NUM_BODY_BONES) nodes[b] = n; }
  if (!nodes[B_ROOT]) die("no Bip01 in " + a.pos[0]);
  Motion mo; mo.fps = a.num("--fps", 30); double t0 = s->anim->time_begin + a.num("--start", 0), t1 = a.has("--end") ? s->anim->time_begin + a.num("--end", 0) : s->anim->time_end; if (t1 > s->anim->time_end) t1 = s->anim->time_end;
  int n = int((t1 - t0) * mo.fps + 0.5) + 1; mo.hipHeight = gRef.bindLocal[0].p.y; quat turn{}; bool first = true;
  for (int f = 0; f < n; f++) {
    ufbx_evaluate_opts o = {}; ufbx_error e; ufbx_scene* st = ufbx_evaluate_scene(s, s->anim, t0 + f / double(mo.fps), &o, &e); if (!st) die("cannot evaluate animation");
    vector<quat> w(NUM_BODY_BONES); vec3 root{};
    for (int b = 0; b < NUM_BODY_BONES; b++) { if (nodes[b]) { xform x = rigid(st->nodes[nodes[b]->typed_id]->node_to_world); w[b] = x.q; if (b == B_ROOT) root = x.p; } else { int p = parentOf(b); w[b] = w[p] * gRef.bindLocal[b].q; } }
    if (first) { vec3 fl = rotate(conj(gRefW[B_ROOT].q), {0, 0, 1}); turn = yawQuat(-yawOf(flat(rotate(w[B_ROOT], fl)))); first = false; }
    for (auto& q : w) q = turn * q; mo.root.push_back(rotate(turn, root)); mo.world.push_back(w); ufbx_free_scene(st);
  }
  return finishClip(toClip(mo, a, refRot()), a.pos[1]);
}

// ---- BVH motion capture (CMU skeleton)
struct BvhJoint { string name; int parent; vec3 offset; vector<int> chan; int first = 0; vec3 end; bool hasEnd = false; };
struct Bvh { vector<BvhJoint> j; float dt = 1 / 120.0f; int frames = 0, chans = 0; vector<float> data; int find(const char* n) const { for (size_t i = 0; i < j.size(); i++) if (j[i].name == n) return int(i); return -1; } };
static Bvh loadBvh(const string& path) {
  vector<u8> d; if (!readFile(path.c_str(), d)) die("cannot read " + path); d.push_back(0); Bvh b; char* p = (char*)d.data(); vector<int> stack; int cur = -1; bool inEnd = false;
  auto tok = [&]() -> string { while (*p && isspace((unsigned char)*p)) p++; char* s = p; while (*p && !isspace((unsigned char)*p)) p++; return string(s, p); };
  for (;;) {
    string t = tok(); if (t.empty()) die("bad BVH " + path);
    if (t == "ROOT" || t == "JOINT") { BvhJoint j; j.name = tok(); j.parent = stack.empty() ? -1 : stack.back(); b.j.push_back(j); cur = int(b.j.size()) - 1; }
    else if (t == "End") { tok(); inEnd = true; } else if (t == "{") { if (!inEnd) stack.push_back(cur); } else if (t == "}") { if (inEnd) inEnd = false; else stack.pop_back(); }
    else if (t == "OFFSET") { vec3 o; o.x = float(atof(tok().c_str())); o.y = float(atof(tok().c_str())); o.z = float(atof(tok().c_str())); if (inEnd) { b.j[stack.back()].end = o; b.j[stack.back()].hasEnd = true; } else b.j[cur].offset = o; }
    else if (t == "CHANNELS") { int n = atoi(tok().c_str()); b.j[cur].first = b.chans; for (int i = 0; i < n; i++) { string c = tok(); int k = (c[0] == 'X' ? 0 : c[0] == 'Y' ? 1 : 2) + (c.find("rot") != string::npos ? 3 : 0); b.j[cur].chan.push_back(k); } b.chans += n; }
    else if (t == "MOTION") break;
  }
  tok(); b.frames = atoi(tok().c_str()); tok(); tok(); b.dt = float(atof(tok().c_str())); b.data.resize(size_t(b.frames) * b.chans); for (auto& v : b.data) { while (*p && isspace((unsigned char)*p)) p++; v = strtof(p, &p); }
  return b;
}
static void bvhPose(const Bvh& b, int f, vector<xform>& w) {
  w.resize(b.j.size()); const float* d = &b.data[size_t(f) * b.chans];
  for (size_t i = 0; i < b.j.size(); i++) { const BvhJoint& j = b.j[i]; xform l{{}, j.offset}; for (size_t c = 0; c < j.chan.size(); c++) { float v = d[j.first + c]; int k = j.chan[c]; if (k < 3) { if (j.parent < 0) l.p[k] = v; } else { vec3 ax{}; ax[k - 3] = 1; l.q = l.q * axisAngle(ax, v * DEG); } } w[i] = j.parent < 0 ? l : w[j.parent] * l; }
}
struct MapEntry { int bone; const char* src; const char* toward; int boneToward; };   // toward: joints whose direction aligns the rest poses
static const MapEntry kCmu[] = {
  {B_ROOT, "Hips", nullptr, -1}, {B_PELVIS, "Hips", nullptr, -1}, {B_SPINE, "LowerBack", nullptr, -1}, {B_SPINE1, "Spine", nullptr, -1}, {B_SPINE2, "Spine1", nullptr, -1}, {B_NECK, "Neck", nullptr, -1}, {B_HEAD, "Head", nullptr, -1},
  {B_L_CLAV, "LeftShoulder", "LeftArm", B_L_ARM}, {B_L_ARM, "LeftArm", "LeftForeArm", B_L_FORE}, {B_L_FORE, "LeftForeArm", "LeftHand", B_L_HAND}, {B_L_HAND, "LeftHand", "LeftFingerBase", B_L_FINGER0 + 6},
  {B_R_CLAV, "RightShoulder", "RightArm", B_R_ARM}, {B_R_ARM, "RightArm", "RightForeArm", B_R_FORE}, {B_R_FORE, "RightForeArm", "RightHand", B_R_HAND}, {B_R_HAND, "RightHand", "RightFingerBase", B_R_FINGER0 + 6},
  {B_L_THIGH, "LeftUpLeg", "LeftLeg", B_L_CALF}, {B_L_CALF, "LeftLeg", "LeftFoot", B_L_FOOT}, {B_L_FOOT, "LeftFoot", "LeftToeBase", B_L_TOE}, {B_L_TOE, "LeftToeBase", nullptr, -1},
  {B_R_THIGH, "RightUpLeg", "RightLeg", B_R_CALF}, {B_R_CALF, "RightLeg", "RightFoot", B_R_FOOT}, {B_R_FOOT, "RightFoot", "RightToeBase", B_R_TOE}, {B_R_TOE, "RightToeBase", nullptr, -1},
};

// Move a leg so its ankle reaches `target`, keeping the knee pointing the way it already does.
static void legIK(vector<xform>& W, int thigh, vec3 target) {
  int calf = thigh + 1, foot = thigh + 2; vec3 h = W[thigh].p, k = W[calf].p, f = W[foot].p; float a = length(k - h), b = length(f - k), d = clampf(length(target - h), 0.05f, (a + b) * 0.999f); vec3 dir = normalize(target - h);
  vec3 pole = k - h; pole = pole - dir * dot(pole, dir); if (length2(pole) < 1e-8f) pole = rotate(W[B_ROOT].q, {0, 0, 1}); pole = normalize(pole);
  float ca = clampf((a * a + d * d - b * b) / (2 * a * d), -1, 1); vec3 nk = h + dir * (a * ca) + pole * (a * sqrtf(maxf(0, 1 - ca * ca))), nf = h + dir * d;
  quat r1 = fromTo(normalize(k - h), normalize(nk - h)); W[thigh].q = normalize(r1 * W[thigh].q); quat r2 = fromTo(normalize(rotate(r1, f - k)), normalize(nf - nk)) * r1; W[calf].q = normalize(r2 * W[calf].q); W[calf].p = nk; W[foot].p = nf;
}

static int cmdBvh(const Args& a) {
  if (a.pos.size() < 2) die("bvh needs in.bvh out.dfa");
  loadRef(a); Bvh b = loadBvh(a.pos[0]); vector<xform> S0; bvhPose(b, 0, S0); int hips = b.find("Hips"); if (hips < 0) die("not a CMU skeleton");
  // Line the reference character up with the capture's T-pose (its first frame).
  vector<quat> T(NUM_BODY_BONES); for (int i = 0; i < NUM_BODY_BONES; i++) T[i] = gRefW[i].q;
  vector<int> src(NUM_BODY_BONES, -1); for (auto& m : kCmu) { src[m.bone] = b.find(m.src); if (src[m.bone] < 0) die(string("capture has no joint ") + m.src); if (!m.toward) continue; int to = b.find(m.toward); if (to < 0) continue; vec3 ds = normalize(S0[to].p - S0[src[m.bone]].p), dt = normalize(gRefW[m.boneToward].p - gRefW[m.bone].p); if (length2(ds) < 0.5f) continue; T[m.bone] = fromTo(dt, ds) * gRefW[m.bone].q; }
  auto drop = [&](const char* n) { return S0[b.find(n)].p; }; float srcLeg = length(drop("LeftUpLeg") - drop("LeftLeg")) + length(drop("LeftLeg") - drop("LeftFoot")); float refLeg = length(gRefW[B_L_THIGH].p - gRefW[B_L_CALF].p) + length(gRefW[B_L_CALF].p - gRefW[B_L_FOOT].p), k = refLeg / srcLeg;
  Motion mo; mo.fps = a.num("--fps", 30); mo.hipHeight = gRef.bindLocal[0].p.y; float t0 = a.num("--start", b.dt), t1 = a.has("--end") ? a.num("--end", 0) : (b.frames - 1) * b.dt; int n = int((t1 - t0) * mo.fps + 0.5f) + 1;
  // Floor height of the capture: the lowest the ankles normally get.
  vector<float> ank; for (int f = 1; f < b.frames; f += 8) { vector<xform> w; bvhPose(b, f, w); ank.push_back(minf(w[b.find("LeftFoot")].p.y, w[b.find("RightFoot")].p.y)); } std::sort(ank.begin(), ank.end()); float floorY = ank[ank.size() / 20] * k, refAnkle = minf(gRefW[B_L_FOOT].p.y, gRefW[B_R_FOOT].p.y);
  vec3 hipOff = rotate(conj(S0[hips].q), S0[hips].p - (drop("LeftUpLeg") + drop("RightUpLeg")) * 0.5f) * k; vec3 refHip = gRefW[B_ROOT].p - (gRefW[B_L_THIGH].p + gRefW[B_R_THIGH].p) * 0.5f;
  vector<vector<xform>> all(n); quat turn{}; vec3 fl = rotate(conj(gRefW[B_ROOT].q), {0, 0, 1});
  for (int f = 0; f < n; f++) {
    float sf = clampf((t0 + f / mo.fps) / b.dt, 1, float(b.frames - 1)); int i0 = int(sf), i1 = i0 + 1 < b.frames ? i0 + 1 : i0; float u = sf - i0; vector<xform> A, B; bvhPose(b, i0, A); bvhPose(b, i1, B);
    vector<xform> W(NUM_BODY_BONES); auto srcQ = [&](int j) { return nlerp(A[j].q, B[j].q, u); }; vec3 hp = lerp(A[hips].p, B[hips].p, u) * k;
    for (int i = 0; i < NUM_BODY_BONES; i++) { int p = parentOf(i); W[i].q = src[i] >= 0 ? normalize(srcQ(src[i]) * conj(S0[src[i]].q) * T[i]) : W[p].q * gRef.bindLocal[i].q; }
    quat hr = srcQ(hips) * conj(S0[hips].q); vec3 root = hp - rotate(srcQ(hips), hipOff) + rotate(hr, refHip); root.y += refAnkle - floorY; if (f == 0) turn = yawQuat(-yawOf(flat(rotate(W[B_ROOT].q, fl))));
    for (auto& w : W) w.q = turn * w.q; W[B_ROOT].p = rotate(turn, root); for (int i = 1; i < NUM_BODY_BONES; i++) W[i].p = W[parentOf(i)].p + rotate(W[parentOf(i)].q, gRef.bindLocal[i].p); all[f] = W;
  }
  if (!a.has("--nolock")) for (int foot : {int(B_L_FOOT), int(B_R_FOOT)}) {
    // Find the stretches where the foot is planted and hold it still there.
    vector<vec3> pos(n); for (int f = 0; f < n; f++) pos[f] = all[f][foot].p; vector<bool> down(n); for (int f = 0; f < n; f++) { int g = f > 0 ? f - 1 : f, h = f + 1 < n ? f + 1 : f; float v = length(pos[h] - pos[g]) * mo.fps / float(h - g > 0 ? h - g : 1); down[f] = v < 0.45f && pos[f].y < refAnkle + 0.09f; }
    vector<vec3> off(n); int f = 0; while (f < n) { if (!down[f]) { f++; continue; } int g = f; vec3 avg{}; while (g < n && down[g]) avg += pos[g++]; avg *= 1.0f / (g - f); if (avg.y < refAnkle + 0.05f) avg.y = refAnkle; if (g - f >= 3) for (int i = f; i < g; i++) off[i] = avg - pos[i]; f = g; }
    vector<vec3> sm(n); int r = 3; for (int i = 0; i < n; i++) { vec3 s{}; float w = 0; for (int q = -r; q <= r; q++) { int j = i + q; if (j < 0 || j >= n) continue; float ww = 1.0f - fabsf(float(q)) / (r + 1); s += off[j] * ww; w += ww; } sm[i] = s * (1.0f / w); }
    for (int i = 0; i < n; i++) { quat fq = all[i][foot].q, tq = all[i][foot + 1].q; vec3 t = pos[i] + sm[i]; if (t.y < refAnkle - 0.01f) t.y = refAnkle - 0.01f; legIK(all[i], foot - 2, t); all[i][foot].q = fq; all[i][foot + 1].q = tq; }
  }
  for (auto& W : all) { mo.root.push_back(W[B_ROOT].p); vector<quat> q; for (auto& w : W) q.push_back(w.q); mo.world.push_back(q); }
  return finishClip(toClip(mo, a, refRot()), a.pos[1]);
}

static int cmdInfo(const Args& a) {
  if (a.pos.empty()) die("info needs a file"); Mesh m; Clip c;
  if (loadMesh(a.pos[0].c_str(), m)) { printf("mesh: %zu verts, %zu tris, %zu bones, %zu face shapes, bounds (%.2f %.2f %.2f)-(%.2f %.2f %.2f)\n", m.verts.size(), m.indices.size() / 3, m.parent.size(), m.morphs.size(), m.bmin.x, m.bmin.y, m.bmin.z, m.bmax.x, m.bmax.y, m.bmax.z); for (auto& s : m.subs) printf("  part %s: %u tris\n", s.material.c_str(), s.count / 3); for (auto& x : m.morphs) printf("  shape %s: %zu points\n", x.name.c_str(), x.deltas.size()); return 0; }
  if (loadClip(a.pos[0].c_str(), c)) { printf("clip: %zu frames at %.1f fps = %.2f s%s%s\n", c.frames.size(), c.fps, c.duration(), c.loop() ? ", loops" : "", (c.flags & DFA_ROOT_MOTION) ? ", moves" : ""); for (auto& e : c.events) printf("  event %s at %.3f\n", e.name, e.time); const ClipFrame& l = c.frames.back(); printf("  ends at x %.2f z %.2f yaw %.0f deg\n", l.root[0], l.root[1], l.root[2] / DEG); return 0; }
  die("not a mesh or clip: " + a.pos[0]);
}

int main(int c, char** v) {
  string cmd = c > 1 ? v[1] : ""; Args a(c, v);
  if (cmd == "char") return cmdChar(a);
  if (cmd == "static") return cmdStatic(a);
  if (cmd == "anim") return cmdAnim(a);
  if (cmd == "bvh") return cmdBvh(a);
  if (cmd == "info") return cmdInfo(a);
  fprintf(stderr, "usage: dfpack char|static|anim|bvh|info ... (see the top of dfpack.cpp)\n"); return 1;
}
