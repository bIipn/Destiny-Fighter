// How far away things are, seen from a lamp or from the sun: for shadows. THINGS: everything that never moves. Otherwise people, each instance the next row.
#include "common.glsl"
uniform mat4 uSee;
#ifdef THINGS
layout(location=0) in vec4 aPos;
void main() { gl_Position = uSee * vec4(aPos.xyz, 1.0); }
#else
#include "lite_people.glsl"
layout(location=0) in vec3 aPos; layout(location=4) in uvec4 aJoints; layout(location=5) in vec4 aWeights; layout(location=6) in vec4 aCol; uniform vec3 uPosK, uPosB; uniform int uRow;
void main() { int row = uRow + gl_InstanceID; vec4 r0, r1, r2, p = vec4(aPos * uPosK + uPosB, 1.0); boneRows(row, aJoints, aWeights, r0, r1, r2); gl_Position = uSee * vec4(vec3(dot(r0, p), dot(r1, p), dot(r2, p)) + fact(1, row).xyz * (1.0 - aCol.a), 1.0); }
#endif
