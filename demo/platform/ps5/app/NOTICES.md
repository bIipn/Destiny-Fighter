# Whose work is in this app

Headlights itself is listed in `THIRD_PARTY.md` next to this file. The program for the PS5 also contains the parts below. Because some of them are under the GNU General Public License, version 3 or later (`LICENSE.txt`), **the finished PS5 program is under that licence as a whole**: whoever passes it on must also offer its complete source code.

| Part | Where from | Licence |
|---|---|---|
| Graphics library | [PS5 OpenGL](https://github.com/BlackBearRevived/ps5-opengl) 1.0.5, © 2026 BlackBearReloaded | GPL-3.0-or-later |
| inside it: Mesa 26.2.8 | [mesa3d.org](https://www.mesa3d.org), many authors | mostly MIT, details in `LICENSES/Mesa-*.txt` |
| inside it: shader compiler | [OpenGNM PSBC](https://github.com/PS4-OpenGNM/opengnm-psbc), [OpenGNM](https://github.com/PS4-OpenGNM/opengnm) | MIT |
| Start-up code, program converter, `libc.prx` | [ps5-native-app-boilerplate](https://github.com/BlackBearRevived/ps5-native-app-boilerplate), © 2026 BlackBearReloaded | GPL-3.0-or-later |
| Pieces of the order in which graphics start, and small stand-in functions | [ps5-yamagi-quake2](https://github.com/BlackBearRevived/ps5-yamagi-quake2), © 2026 BlackBearReloaded | GPL-3.0-or-later |
| Lists of the console's functions, C headers | [ps5-payload-dev SDK](https://github.com/ps5-payload-dev/sdk), © John Törnblom and contributors | GPL-3.0-or-later |
| Shape of the controller data | [SDL for PS5](https://github.com/ps5-payload-dev/SDL), © Sam Lantinga and contributors | zlib |
| C++ library and compiler support | [LLVM](https://github.com/llvm/llvm-project) 18.1.8 | Apache-2.0 with LLVM exception |
| Letters on the start-up page | [Spleen](https://github.com/fcambus/spleen) 2.3.0, © Frederic Cambus | BSD-2-Clause |
