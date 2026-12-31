# Headlights for the PS5

Everything that turns the game into an app for a PS5 that runs homebrew. How to put the finished app on the console is in [INSTALL.md](INSTALL.md).

**State:** it builds, it passes every check we can make on a PC, and it has never run on a real console. What that leaves open is listed [at the end](#not-proven-yet).

## This folder has its own licence

The free graphics library and tools for the PS5 are under the GNU General Public License, version 3 or later, and so is everything in this folder. It is kept apart for that reason: nothing outside of it uses PS5 code, and the game talks to it only through `src/platform/platform.h`. The finished PS5 program contains both, so whoever passes *that program* on must offer its whole source code. The version for the browser is not affected. A version sold for the PS5 would be made with Sony's own tools and none of this.

Who made what: [app/NOTICES.md](app/NOTICES.md). The licence texts are copied into the finished app.

## Building

```bash
platform/ps5/setup_toolchain.sh ~/ps5-toolchain      # once: about 1 GB, 5 to 60 minutes
tools/phone/build.sh                                 # after every change to a person or the arena: the small meshes for the light picture
PS5_ZIP=1 platform/ps5/build.sh ~/ps5-toolchain      # the app, in demo/dist/ps5/PPSA99280/, and Headlights-PS5.zip next to it
```

Made for Ubuntu 24.04. The first script names the packages to install if something is missing; it downloads only pinned versions and checks each one. The zip is what the player gets: it holds the guide as a web page and the folder that goes onto a USB stick. `PS5_TESTPAGE=1` makes an app that is only the test page.

`build.sh` ends with `tools/check_app.py`, which takes the finished program apart again: headers, alignment, permissions, `param.json`, pictures, the file list, and each console function it asks for, compared one by one with a list from apps that do run on consoles. Anything new is an error, and there is no zip then: one function the console does not have would keep the whole app from starting. Write such a function into `ps5_shims.c` instead. The check also makes sure that no folder names of the computer that built it end up in the program.

## What is in here

| | |
|---|---|
| `platform_ps5.cpp` | the game's `platform.h`, for the PS5; the error page; watching speed, memory and black pictures |
| `ps5_entry.cpp` | where the app begins: the start-up steps, picture quality, the test page, looking after the log |
| `ps5_graphics.cpp`, `ps5_quick_gl.cpp` | opening OpenGL, the starting page; faster ways for the slow OpenGL calls |
| `ps5_screen.cpp`, `ps5_text.cpp`, `ps5_font.h` | the plain page: text on the TV without OpenGL |
| `ps5_pad.cpp`, `ps5_sound.cpp` | controller, rumble, light bar; the sound thread |
| `ps5_log.cpp`, `ps5_crash.cpp` | the log, what the one before it tells, and what it says after a crash |
| `ps5_heap.c`, `ps5_shims.c` | memory; small functions the console does not have |
| `ps5_console.h` | the console functions we call |
| `diagnostics.cpp` | the test page. Uses only the game's own interfaces |
| `app/`, `art/` | title, version, pictures of the home screen |
| `native/` | tells the linker how to lay out the program |
| `tools/`, `test/` | see below |

## How it starts

Fourteen steps: log, memory, game files, controller, sound, EGL, window, OpenGL context, functions, version, first picture, shader test, loading the game, first pictures of the game. Each is written to the log *before* it begins, and shown in small text on the TV from the first picture on, over the title picture (`art/start.jpg`). After a good start the list stays away, and only the picture and the bar at the bottom show. So a photo or the log says where it stopped. The log goes to `/data/headlights.log` and to the app's own storage; the one before it is kept as `headlights-before.log`. The game itself never waits for a file: the log is kept in memory, and the first thread, which only keeps house, writes it down.

**When something goes wrong,** the person in front of the TV reads in plain words what happened, which file to send and which button to press:

* A step that fails, or `plat::fatal`, shows a page with the reason and the end of the log. OpenGL draws it if it can, otherwise the plain page does, which copies pixels straight into the TV's picture.
* The next start reads the log of the last one. If that one crashed or stopped halfway, it says so, shows the end of that log, and opens the test page before the game. A controller or sound step that killed the last start is left out, and so is the plain page. All this only counts if it was the same build: a new one gets a fresh start.
* A game that shows only black for 20 seconds says so itself. If the TV stays black although the log is happy, **L2 and R2** held at the start bring the plain page.
* A step that hangs brings a message in the corner.
* **L1 and R1** held at the start open the test page: picture, sound, controller, speed, all fourteen steps, and with OPTIONS the log of the last start.

**Picture quality.** *normal* and *high* are the full picture, *low* the same with smaller textures, and *light* is the phone's renderer (`src/gfx/lite*.cpp`): the same night with a fraction of the work. The test page chooses, and the choice stays. By itself the app changes to the other renderer when the last start of the same build died, hung or stayed black while showing its first pictures, and to *light* when the full picture ran below 26 pictures a second for a minute.

**Memory.** The driver silently leaves out what it has no memory for, and a missing drawing target means a black TV. So the start asks how much there is and makes the textures smaller to suit: the full picture takes 3.0 GB besides the game's own 512 MB, 1.5 GB with textures up to 1024 pixels wide, 0.9 GB up to 512; *light* takes 1.3 GB. If the driver still runs out, a page says so and the next start takes a size less.

**Speed.** One line every half minute: pictures a second, how many came late, and how long the processor worked on each. Close to 16 ms or more means that the processor is the limit; much less, and still many late pictures, means that the graphics chip is. The pause page of the game shows the pictures a second as well.

**Controllers.** Each belongs to a signed-in person. `plat::pump` gives the one of whoever last pressed something. For two players, call `plat::pads(PadState out[2])` after it: player one and player two keep their controllers, also when one of them goes away for a while, and `rumble2` and `lightbar2` reach one of them.

Two things the game has to do: log a line that begins with `loading finished` when it is loaded, and stop when `PadState::connected` is false, which is also the case while the PS menu is open.

**Reading a crash:** `tools/where.py headlights.log` turns the numbers in it into function names. Each build keeps what that needs in `demo/dist/ps5/symbols/`, under the build's name, which is in the first line of the log. The last eight stay there, and those of every zip for good, in `given/`: do not delete it while somebody has that zip.

## Checking without a console

* `test/build_fake.sh <toolchain> <folder>` builds the same code against a **pretend console** (`test/fake_console.cpp`), which runs on a PC without a window: it makes pictures of the TV, records the sound and presses buttons by script.
* `test/run.sh <folder>` starts it more than thirty times, nearly always with something else going wrong: no OpenGL, no context, a crash early or late, a hang, too little memory, a black picture, no file can be written, files missing, no sound, no controller, a late controller, the console going to sleep and so on. It wants 3 GB of free memory and half an hour or more; with a name behind the folder it does only that one.
* `test/real.sh <build folder> <results folder>` runs the **finished PS5 program** on the PC (`test/real_driver.c` loads it and stands in for the console), with the real graphics driver and the real shader compiler in it. It shows no picture, but it does tell whether every shader compiles, what the driver complains about, and what memory, loading and each picture cost.
* `test/gl_check.sh <folder>` proves that our faster OpenGL calls give the same result as the library's.
* `tools/make_art.sh <toolchain> <folder>` takes new photos of the game for the home screen.

## What is slow on the PS5

Measured with `test/real.sh`, by the makers of the graphics library, or read from its code. Per picture, the full one has 160 draws in 34 batches with 7.2 million corners and costs the processor of our PC 8.5 ms. The light one has 120 draws in 37 batches with 0.8 million corners and costs it 9 ms: it spares the graphics chip and the memory, not the processor. About half of the time is the driver handing every vertex and index buffer to the chip again, every time: fewer and smaller meshes help more than fewer draws. The full one spends another tenth on looking through its index lists.

| Free on a PC; here the processor copies pixels, or waits | What we do |
|---|---|
| `glBlitFramebuffer` with depth | `ps5_quick_gl.cpp` draws it instead |
| clearing one of several colour targets | clears each on its own |
| clearing depth with several samples per pixel | draws it instead |
| drawing into `GL_RGBA32F` | makes the target `GL_RGBA16F` |
| copying a finished page into the window | draws it as a texture |
| corner positions as 16-bit integers, which *light* uses for people | nothing yet: the library turns them into floats anew for every draw, about a twentieth of the processor's time. It reads floats, half floats (two or four), 10-10-10-2 and four bytes as they are |
| `glReadPixels`, `glFinish` | never while playing, except three small looks at whether the picture is black |
| `glTexSubImage2D`, `glBufferSubData` on something still in use | hand over new storage with `glBufferData`, or take turns between two |

There is no device-lost recovery: if the graphics chip stops answering for 30 seconds, the library ends the program. We write the log first.

## Not proven yet

Nobody has run this on a console, and most of what it stands on was tried by its makers on older firmware than 14.42:

1. **Starting at all.** The app template and its `libc.prx` were tested on firmware 6.02 and 12.70. On 14.42 it depends on kstuff and ShadowMountPlus; both name 14.42 in their code, though the release notes of ShadowMountPlus 1.7 end at 13.60.
2. **Graphics.** The library was tested on one console with firmware 6.02, and version 1.0.5 itself only on a PC. It talks to the graphics driver of the console directly, so this is the likeliest place for trouble. Pictures with several samples per pixel, which *light* uses, are its newest part.
3. **Speed.** Only estimates. If a picture takes longer than about 19 ms, the game turns its own quality down and logs it. How long loading takes is a guess too: 22 seconds on our busy PC, 10 for *light*.
4. **Sound and controller** follow the PS5 version of SDL and the app template. Nobody has heard or felt ours yet. The controller is asked for everything it did since the last picture (`scePadRead`), so that quick presses count at any speed; if the console refuses that, only for its present state.
5. **The log in `/data`** needs ShadowMountPlus or nexHEN to show that folder to the app. If they do not, it only exists in the app's own storage, and the test page can copy it to a USB stick, if the app may see that.
6. **Crash reports.** We ask the console to tell us about crashes. Whether it does so for homebrew on 14.42 is unknown.
7. **The plain page** uses the video output directly. It is our safety net, and also untried.
8. **Memory.** The console should have about 12 GB for the game. The question how much is free, and the 512 MB we take for ourselves (`ps5_heap.c`), are untried as well.
9. **Going to the home screen and back.** The game keeps its clock from jumping and goes on. Whether the graphics library survives a long pause is unknown; its makers promise nothing. Rest mode is best avoided.

If it fails, the first thing worth having is the log, the second a photo of the TV.
