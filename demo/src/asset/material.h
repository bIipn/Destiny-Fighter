// materials.txt: one material per line.
//   name  albedo=file normal=file orm=file emissive=file tint=r,g,b rough=0.8 metal=0 glow=r,g,b glowk=20 tile=1 bump=1 flags=char,alpha,twoside
// ORM textures: red = ambient occlusion, green = roughness, blue = metal (for flags=char, blue = bare skin; what isn't skin takes `metal`, which people must ask for).
// People glow where `emissive` has colour, glowk times as bright as white paper; `glow` tints it.
#pragma once
#include <string>
#include <unordered_map>
#include <vector>
#include "core/math.h"

enum MatFlags : u32 { MAT_CHAR = 1, MAT_ALPHA = 2, MAT_TWOSIDE = 4, MAT_GROUND = 8, MAT_GLASS = 16, MAT_NOSHADOW = 32, MAT_FIGHTER = 64 };       // FIGHTER: one of the two who fight, always drawn the best way there is
struct MaterialDef {
  std::string name, albedo, normal, orm, emissive;     // paths are relative to the asset folder
  vec3 tint{1, 1, 1}, glow{0, 0, 0}; float glowK = 0, rough = 1, metal = 1, tile = 1, bump = 1; u32 flags = 0;
};
bool loadMaterials(const char* path, std::unordered_map<std::string, MaterialDef>& out);   // adds to `out`
