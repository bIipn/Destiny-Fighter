# Headlights for the PS5

Everything that turns the game into an app for a PS5 that runs homebrew. How to put the finished app on the console is in [INSTALL.md](INSTALL.md).

**State:** it builds, it passes every check we can make on a PC, and it has never run on a real console. What that leaves open is listed [at the end](#not-proven-yet).

## This folder has its own licence

The free graphics library and tools for the PS5 are under the GNU General Public License, version 3 or later, and so is everything in this folder. It is kept apart for that reason: nothing outside of it uses PS5 code, and the game talks to it only through `src/platform/platform.h`. The finished PS5 program contains both, so whoever passes *that program* on must offer its whole source code. The PC version is not affected. A version sold for the PS5 would be made with Sony's own tools and none of this.

Who made what: [app/NOTICES.md](app/NOTICES.md). The licence texts are copied into the finished app.

## Building

```bash
platform/ps5/setup_toolchain.sh ~/ps5-toolchain      # once: about 1 GB, 5 to 60 minutes
platform/ps5/build.sh ~/ps5-toolchain                # the app, in demo/dist/ps5/PPSA99280/
```

Made for Ubuntu 24.04. The first script names the packages to install if something is missing; it downloads only pinned versions and checks each one. `PS5_ZIP=1` also makes `Headlights-PS5.zip`, to be unpacked onto a USB stick. `PS5_TESTPAGE=1` makes an app that is only the test page.

`build.sh` ends with `tools/check_app.py`, which takes the finished program apart again: headers, alignment, permissions, `param.json`, pictures, the file list, and each console function it asks for, compared one by one with a list from two apps that do run on consoles. Anything new is an error. It also makes sure that no folder names of the computer that built it end up in the program.

## What is in here

| | |
|---|---|
| `platform_ps5.cpp` | the game's `platform.h`, for the PS5 |
| `ps5_entry.cpp` | where the app begins: the start-up steps, the test page, looking after the log |
| `ps5_graphics.cpp`, `ps5_quick_gl.cpp` | opening OpenGL; faster ways for the slow OpenGL calls |
| `ps5_screen.cpp`, `ps5_text.cpp`, `ps5_font.h` | text on the TV without OpenGL |
| `ps5_pad.cpp`, `ps5_sound.cpp` | controller, rumble, light bar; the sound thread |
| `ps5_log.cpp`, `ps5_crash.cpp` | the log, and what it says after a crash |
| `ps5_heap.c`, `ps5_shims.c` | memory; small functions the console does not have |
| `ps5_console.h` | the console functions we call |
| `diagnostics.cpp` | the test page. Uses only the game's own interfaces, so it builds on a PC too |
| `app/`, `art/` | title, version, pictures of the home screen |
| `native/` | tells the linker how to lay out the program |
| `tools/`, `test/` | see below |

## How it starts

Thirteen steps: log, memory, game files, controller, sound, EGL, window, OpenGL context, functions, version, first picture, shader test, loading the game. Each is written to the log *before* it begins, and shown in small text on the TV from the first picture on, over the title picture (`art/start.jpg`). While the game loads, the last line counts the files and names the current one, and a bar at the bottom shows how much is left. So a photo or the log says where it stopped. The log goes to `/data/headlights.log` and to the app's own storage. The game itself never waits for a file: the log is kept in memory, and the first thread, which only keeps house, writes it down.

* A step that fails shows a page with the reason and the end of the log, drawn by the processor if OpenGL is not there.
* If the last start stopped halfway, the next one says where, tries again and opens the test page. A controller or sound step that killed the last start is left out.
* Holding L1 and R1 while it starts opens the test page. LEFT and RIGHT on that page choose the game's picture quality for this one start (`--low`, `--high`).
* Loading is over when the game logs a line that begins with `loading finished`, or after five smooth seconds.
* While the game runs, one line every half minute tells how fast it is: pictures a second, how many came late, our own work, and the waiting after it. Much work and little waiting means the processor is the limit. Little work and much waiting, with many late pictures, means the graphics chip is.
* While the PS menu is open, the game is told that the controller is not connected.

**Reading a crash:** `tools/where.py headlights.log` turns the numbers in it into function names. Each build keeps what that needs in `demo/dist/ps5/symbols/`, under the build's name, which is the first line of the log.

## Checking without a console

* `test/build_fake.sh <toolchain> <folder>` builds the same code against a **pretend console** (`test/fake_console.cpp`), which runs on a PC without a window: it makes pictures of the TV, records the sound and presses buttons by script.
* `test/run.sh <folder>` starts it nineteen times, nearly always with something else going wrong: no OpenGL, no context, a crash, a hang, no file can be written, files missing, no sound, no controller, a late controller, the console going to sleep and so on. It wants 3 GB of free memory.
* `test/gl_check.sh <folder>` proves that our faster OpenGL calls give the same result as the library's.
* `tools/make_art.sh <toolchain> <folder>` takes new photos of the game for the home screen.

## What is slow on the PS5

Measured by the makers of the graphics library, or read from its code. Each draw costs about 0.02 ms of processor time (instances are nearly free), and every change of framebuffer ends a batch. The game now has about 200 draws and 40 changes per picture, so roughly 4 of its 16.7 ms.

| On a PC free, here the processor copies pixels or waits | What we do |
|---|---|
| `glBlitFramebuffer` with depth | `ps5_quick_gl.cpp` draws it instead |
| clearing one of several colour targets | clears them together, by drawing |
| drawing into `GL_RGBA32F` | makes the target `GL_RGBA16F` |
| `glReadPixels`, `glFinish` | never while playing |
| `glTexSubImage2D`, `glBufferSubData` on something still in use | hand over new storage with `glBufferData`, or take turns between two |

There is no device-lost recovery: if the graphics chip stops answering for 30 seconds, the library ends the program. We write the log first.

## Not proven yet

Nobody has run this on a console, and most of what it stands on was tried by its makers on older firmware than 14.42:

1. **Starting at all.** The app template and its `libc.prx` were tested on firmware 6.02 and 12.70. On 14.42 it depends on kstuff and ShadowMountPlus; both name 14.42 in their code, though the release notes of ShadowMountPlus 1.7 end at 13.60.
2. **Graphics.** The library was tested on one console with firmware 6.02, and version 1.0.5 itself only on a PC. It talks to the graphics driver of the console directly, so this is the likeliest place for trouble.
3. **Speed.** Only estimates. If a picture takes longer than about 19 ms, the game turns its own quality down and logs it.
4. **Sound and controller** follow the PS5 version of SDL. Nobody has heard or felt ours yet.
5. **The log in `/data`** needs ShadowMountPlus or nexHEN to show that folder to the app. If they do not, it only exists in the app's own storage, and the test page can copy it to a USB stick, if the app may see that.
6. **Crash reports.** We ask the console to tell us about crashes. Whether it does so for homebrew on 14.42 is unknown.
7. **The page without OpenGL** uses the video output directly. It is our safety net, and also untried.
8. **Going to the home screen and back.** The game keeps its clock from jumping and goes on. Whether the graphics library survives a long pause is unknown; its makers promise nothing. Rest mode is best avoided.
9. **Memory.** The game's own memory starts at 512 MB, taken from the same gigabytes the graphics use (`ps5_heap.c`), and it needs about 200. Its pictures take about 1.5 GB, the graphics library 350 MB. The console should have about 12 GB for all of it; the log says how much there was.

If it fails, the first thing worth having is the log, the second a photo of the TV.
