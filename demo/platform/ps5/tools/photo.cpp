// Takes photos of the game's ring of headlights, for the pictures on the PS5's home screen.
//   photo <picture.png> <width> <height> title                       the title page, without the line about the button
//   photo <picture.png> <width> <height> <x y z> <x y z> <angle>     without words: where the camera is, what it looks at, how wide it sees
// SPDX-License-Identifier: GPL-3.0-or-later
#include <cstring>
#include "no_console.h"

int main(int argc, char** argv) {
  bool title = argc == 5 && !strcmp(argv[4], "title"); if (!title && argc != 11) { printf("photo <picture.png> <width> <height> title | <camera x y z> <look at x y z> <angle>\n"); return 2; }
  int w = atoi(argv[2]), h = atoi(argv[3]); if (!plat::headlessContext(64, 64) || !loadGL(plat::eglProc) || !gfx::init({1, 2048, 12, 8, 16, true}) || !ui::init()) return 1;
  static game::Game g; if (!g.create(26)) return 1;
  Target t; t.create(w, h, {GL_RGBA8}); constexpr int FRAMES = 200, SHOWN = 8;                                  // only the last ones are drawn: enough for the smoothing over time to settle
  for (int i = 0; i < FRAMES; i++) {
    PadState p; g.frame(p, 1 / 60.0f); if (i < FRAMES - SHOWN) continue;
    if (!title) { float v[7]; for (int k = 0; k < 7; k++) v[k] = float(atof(argv[4 + k])); auto& c = g.rig.cam; c.eye = {v[0], v[1], v[2]}; c.at = c.eye + normalize(vec3{v[3], v[4], v[5]} - c.eye) * 0.2f; c.fov = v[6] * DEG; c.roll = 0; c.aperture = 0; }   // close by, or the game makes the people between the camera and its aim see-through
    float was = g.modeT; g.modeT = title ? 2.6f : 0; g.draw(w, h, t.fbo); g.modeT = was; glFinish();             // the words come and go with this clock: at 0 there are none, at 2.6 all but the last
    printf("%d of %d\n", i - (FRAMES - SHOWN) + 1, SHOWN); fflush(stdout);
  }
  std::vector<u8> px(size_t(w * h) * 4); glBindFramebuffer(GL_FRAMEBUFFER, t.fbo); glReadPixels(0, 0, w, h, GL_RGBA, GL_UNSIGNED_BYTE, px.data()); for (size_t i = 3; i < px.size(); i += 4) px[i] = 255;
  return savePng(argv[1], w, h, px.data(), true) ? 0 : 1;
}
