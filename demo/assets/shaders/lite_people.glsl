// Everyone in the picture, one row each: 81 bones of three pixels, then what else is known about them.
uniform highp sampler2D uPeople;
vec4 fact(int x, int row) { return texelFetch(uPeople, ivec2(243 + x, row), 0); }      // 0: tint, sweat. 1: belly shake, wound map (-1 none). 2: dust, fade, height of the lower foot, -. 3-5: soft light for red, green, blue. 6-11: for the crowd, the lamps that matter most: number (-1 no more), how strong it is at the feet, the chest and the head
void boneRows(int row, uvec4 j, vec4 w, out vec4 r0, out vec4 r1, out vec4 r2) {
  r0 = r1 = r2 = vec4(0.0);
  for (int k = 0; k < 4; k++) { if (w[k] <= 0.0) continue; int x = int(j[k]) * 3; r0 += texelFetch(uPeople, ivec2(x, row), 0) * w[k]; r1 += texelFetch(uPeople, ivec2(x + 1, row), 0) * w[k]; r2 += texelFetch(uPeople, ivec2(x + 2, row), 0) * w[k]; }
}
