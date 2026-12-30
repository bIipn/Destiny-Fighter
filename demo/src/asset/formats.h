// On-disk formats shared by the game and the asset tools. Little-endian, tightly packed.
#pragma once
#include <string>
#include <vector>
#include "core/math.h"

// ---------------------------------------------------------------- skeleton
// Every person uses this one bone order, so any clip plays on any character.
// Parents always come before children.
enum Bone : int {
  B_ROOT, B_PELVIS, B_SPINE, B_SPINE1, B_SPINE2, B_NECK, B_HEAD,
  B_L_CLAV, B_L_ARM, B_L_FORE, B_L_HAND, B_R_CLAV, B_R_ARM, B_R_FORE, B_R_HAND,
  B_L_THIGH, B_L_CALF, B_L_FOOT, B_L_TOE, B_R_THIGH, B_R_CALF, B_R_FOOT, B_R_TOE,
  B_L_FINGER0, B_R_FINGER0 = B_L_FINGER0 + 15,       // 15 finger bones per hand: 0,01,02, 1,11,12, ...
  B_FACE0 = B_R_FINGER0 + 15,                        // 28 face bones
  B_COUNT = B_FACE0 + 28
};
constexpr int NUM_BONES = B_COUNT;                   // 81
constexpr int NUM_BODY_BONES = B_FACE0;              // 53: what animation clips drive
extern const char* const kBoneNames[NUM_BONES];      // names as they appear in the source files
int boneIndex(const char* name);                     // -1 if unknown

// ---------------------------------------------------------------- .dfm mesh
constexpr u32 DFM_MAGIC = 0x314D4644;                // "DFM1"
enum DfmFlags : u32 { DFM_SKINNED = 1, DFM_MORPHS = 2 };
struct DfmHeader { u32 magic, flags, numVerts, numIndices, numSubmeshes, numBones, numMorphs, reserved; float bmin[3], bmax[3]; };
struct DfmSubmesh { char material[48]; u32 firstIndex, numIndices; };
struct DfmBone { char name[32]; i32 parent; float pos[3]; float rot[4]; float invBind[12]; };  // local bind; invBind is 3x4 row-major
struct Vertex { float pos[3]; float normal[3]; float tangent[4]; float uv[2]; u8 joints[4]; u8 weights[4]; u8 color[4]; };
static_assert(sizeof(Vertex) == 60, "vertex layout");
struct DfmMorphHeader { char name[32]; u32 count; };                 // followed by count DfmMorphDelta
struct DfmMorphDelta { u32 vertex; float dpos[3]; float dnrm[3]; };

struct Morph { std::string name; std::vector<DfmMorphDelta> deltas; };
struct Submesh { std::string material; u32 first = 0, count = 0; };
struct Mesh {
  u32 flags = 0; vec3 bmin, bmax;
  std::vector<Vertex> verts; std::vector<u32> indices; std::vector<Submesh> subs;
  std::vector<int> parent; std::vector<xform> bindLocal; std::vector<xform> invBind;   // rigid binds
  std::vector<Morph> morphs;
  bool skinned() const { return flags & DFM_SKINNED; }
  int morph(const char* name) const;                                  // -1 if missing
};
bool loadMesh(const char* path, Mesh& out);
bool saveMesh(const char* path, const Mesh& m);

// ---------------------------------------------------------------- .dfa clip
constexpr u32 DFA_MAGIC = 0x31414644;                // "DFA1"
enum DfaFlags : u32 { DFA_LOOP = 1, DFA_ROOT_MOTION = 2 };
struct DfaHeader { u32 magic, flags, numFrames, numEvents; float fps; float hipScale; u32 reserved[2]; };
struct DfaEvent { float time; char name[28]; };
// Then numEvents DfaEvent, then per frame:
//   float root[4]     ground track relative to frame 0: x, z, yaw, 0
//   float hip[3]      pelvis position relative to the ground track, for a character with the reference leg length
//   i16 rot[NUM_BODY_BONES][4]   local rotations, snorm quaternions (B_ROOT holds the hip-independent root rotation)
struct ClipFrame { float root[4]; float hip[3]; i16 rot[NUM_BODY_BONES][4]; };

struct Clip {
  std::string name; u32 flags = 0; float fps = 30; std::vector<ClipFrame> frames; std::vector<DfaEvent> events;
  float duration() const { return frames.size() > 1 ? float(frames.size() - 1) / fps : 0.0f; }
  bool loop() const { return flags & DFA_LOOP; }
  float eventTime(const char* name, float fallback = -1.0f) const;
};
bool loadClip(const char* path, Clip& out);
bool saveClip(const char* path, const Clip& c);

// The pelvis height every clip's hip track is stored for. Characters scale it by their own leg length.
constexpr float REF_HIP_HEIGHT = 1.0f;

// A pose: pelvis transform relative to the character's ground point, plus local rotations.
struct Pose { vec3 hip; vec3 root; quat q[NUM_BONES]; };              // root: x, z (in .x/.y) and yaw (in .z) of the ground track
void sampleClip(const Clip& c, float t, Pose& out);                   // t in seconds; wraps if looping, clamps otherwise
void blendPose(Pose& a, const Pose& b, float t);                      // a = lerp(a, b, t)
void blendPoseMask(Pose& a, const Pose& b, const float* weightPerBone, float t);
// Model-space bone transforms for a character standing at world transform `at`.
void poseToWorld(const Mesh& m, const Pose& p, const xform& at, float scale, xform* outBones);

// ---------------------------------------------------------------- files
bool readFile(const char* path, std::vector<u8>& out);
bool writeFile(const char* path, const void* data, size_t size);
