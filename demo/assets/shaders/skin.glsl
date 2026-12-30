// Bones live in a picture: three pixels per bone, one row per person per frame.
uniform highp sampler2D uBones;
void boneRows(int row, uvec4 j, vec4 w, out vec4 r0, out vec4 r1, out vec4 r2) {
  r0 = r1 = r2 = vec4(0.0);
  for (int k = 0; k < 4; k++) { if (w[k] <= 0.0) continue; int x = int(j[k]) * 3; r0 += texelFetch(uBones, ivec2(x, row), 0) * w[k]; r1 += texelFetch(uBones, ivec2(x + 1, row), 0) * w[k]; r2 += texelFetch(uBones, ivec2(x + 2, row), 0) * w[k]; }
}
