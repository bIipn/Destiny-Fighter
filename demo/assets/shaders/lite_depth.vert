// The fighters as the three strongest lamps see them: for shadows on themselves and on each other.
#include "common.glsl"
#include "lite_people.glsl"
layout(location=0) in vec3 aPos; layout(location=4) in uvec4 aJoints; layout(location=5) in vec4 aWeights; layout(location=6) in vec4 aCol; uniform vec3 uPosK, uPosB; uniform int uRow; uniform mat4 uSee;
void main() { vec4 r0, r1, r2, p = vec4(aPos * uPosK + uPosB, 1.0); boneRows(uRow, aJoints, aWeights, r0, r1, r2); gl_Position = uSee * vec4(vec3(dot(r0, p), dot(r1, p), dot(r2, p)) + fact(1, uRow).xyz * (1.0 - aCol.a), 1.0); }
