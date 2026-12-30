// CPU skinning for tools and for faces.
#pragma once
#include <vector>
#include "asset/formats.h"
// world: one transform per bone from poseToWorld(). morphs: one weight per mesh morph, or null.
void skinMesh(const Mesh& m, const xform* world, float scale, const float* morphs, std::vector<Vertex>& out);
void bindPose(const Mesh& m, Pose& out);          // the character's rest pose, standing on the origin
