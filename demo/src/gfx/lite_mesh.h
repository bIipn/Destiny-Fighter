// The small meshes the phone version draws. tools/phone/shrink makes them from the big ones: one file per model, assets/lite/<name>.dfl.
// Each file holds the model at a few sizes, a very small one for shadows, and the skeleton and expressions that go with it.
#pragma once
#include <string>
#include <vector>
#include "asset/formats.h"

namespace gfx::lite {
constexpr u32 DFL_MAGIC = 0x314C4644, DFL_VERSION = 4;            // "DFL1"; the version goes up when the format or the shrinking changes
struct SmallVertex { i16 pos[3]; i16 part; u32 normal, tangent; i16 uv[2]; u8 color[4]; u8 joints[4], weights[4]; };      // part: which material of the model. Things that do not bend stop after the colour
constexpr int STRIDE_BENDS = 32, STRIDE_STIFF = 24;
static_assert(sizeof(SmallVertex) == STRIDE_BENDS, "small vertex layout");

struct Range { u32 first = 0, count = 0; };
struct Level { u32 numVerts = 0; std::vector<u8> verts; std::vector<u16> indices; std::vector<Range> subs; };                // subs: one per material of the model, count 0 where nothing is left
struct SmallMesh {
  u32 flags = 0, stamp = 0; vec3 bmin, bmax, posK, posB; float uvK = 1;      // position = stored * posK + posB, uv = stored * uvK. stamp: which big mesh this was made from
  std::vector<std::string> materials; std::vector<Level> levels; Level shadow;
  std::vector<int> parent; std::vector<xform> bindLocal, invBind; std::vector<Morph> morphs;                                 // expressions move the vertices of level 0
  int stride() const { return flags & DFM_SKINNED ? STRIDE_BENDS : STRIDE_STIFF; }
};
bool loadSmall(const char* path, SmallMesh& out);
bool saveSmall(const char* path, const SmallMesh& m);
u32 stampOf(const char* path);                                                // of a big mesh file; 0 if it is not there

// Turns chosen triangles of a big mesh into one level. idx[i]: the triangles of submesh i, as vertices of the big mesh.
void startSmall(const Mesh& big, SmallMesh& out);
Level makeLevel(const Mesh& big, const SmallMesh& to, const std::vector<std::vector<u32>>& idx, std::vector<u32>* order = nullptr);      // order: which big vertex each small one came from
void addMorphs(const Mesh& big, const std::vector<u32>& order, SmallMesh& out);
Vertex unpack(const SmallMesh& m, const Level& l, size_t i);
u32 packDir(vec3 v, float w);                                                // a direction in four bytes; w: which way the third axis of the surface goes
inline vec3 unpackDir(u32 d) { auto part = [&](int at) { return float(i32(d << (22 - at)) >> 22) / 511.0f; }; return {part(0), part(10), part(20)}; }
}  // namespace gfx::lite
