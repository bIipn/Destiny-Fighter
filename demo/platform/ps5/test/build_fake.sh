#!/usr/bin/env bash
# Builds the pretend console (see fake_console.cpp) with the game inside:  test/build_fake.sh <toolchain folder> <folder for the results>
# SPDX-License-Identifier: GPL-3.0-or-later
set -euo pipefail
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd); demo=$(cd -- "$here/../.." && pwd); T=$(cd -- "$1" && pwd); mkdir -p "$2/obj"; out=$(cd -- "$2" && pwd)
{ echo '// Made by build_fake.sh'; grep -o 'X(PFNGL[A-Z0-9_]*PROC, *[A-Za-z0-9]*)' "$demo/src/gfx/gl.h" | sed -E 's/.*, *([A-Za-z0-9]+)\)/#define gl\1 df_gl\1/'; } > "$out/gl_names.h"
game=(); grep -qs 'int gameMain(' "$demo/src/game/main.cpp" || game=(-DDF_NO_GAME=1)
folders="-DPS5_APP0=\\\"$out/app0\\\" -DPS5_DOWNLOAD0=\\\"$out/download0\\\" -DPS5_DATA=\\\"$out/data\\\" -DPS5_USB=\\\"$out/usb\\\""
flags="-O2 -g1 -ffunction-sections -fno-omit-frame-pointer -Wall -Wextra -Wno-unused-parameter -Wno-missing-field-initializers -Wno-misleading-indentation -Wno-missing-braces -DDF_PS5=1 ${game[*]-} $folders -I$demo/src -I$demo/third_party -I$here"
mapfile -t sources < <(find "$demo/src" -name '*.cpp' ! -name platform_sdl.cpp ! -name headless_egl.cpp | sort); (( ${#game[@]} )) && mapfile -t sources < <(printf '%s\n' "${sources[@]}" | grep -v "^$demo/src/\(game\|fight\)/")
sources+=("$here"/*.cpp "$here"/*.c "$here/test/fake_console.cpp" "$demo/third_party/stb/stb_impl.c" "$T/src/native/app_cpp_runtime.cpp")
wraps="malloc calloc realloc free posix_memalign malloc_usable_size fopen printf vprintf fprintf vfprintf puts putchar fputs fputc fwrite fflush perror exit _Exit abort eglGetDisplay eglChooseConfig eglCreateWindowSurface eglCreateContext eglSwapBuffers eglGetProcAddress clock_gettime"
echo '{ local: *; };' > "$out/hidden.map"
{
  echo "rule c"; echo "  command = ccache clang-18 -std=gnu11 $flags -MD -MF \$out.d -c \$in -o \$out"; echo "  depfile = \$out.d"; echo "  deps = gcc"; echo "  description = \$in"
  echo "rule cpp"; echo "  command = ccache clang++-18 -std=c++20 -fno-exceptions -fno-rtti -include $out/gl_names.h $flags -MD -MF \$out.d -c \$in -o \$out"; echo "  depfile = \$out.d"; echo "  deps = gcc"; echo "  description = \$in"
  objects=(); for s in "${sources[@]}"; do o=$out/obj/$(echo "${s#/}" | tr / _).o; rule=cpp; [[ $s == *.c ]] && rule=c; echo "build $o: $rule $s"; objects+=("$o"); done
  echo "rule link"; echo "  command = clang++-18 -fuse-ld=lld-18 -static-libstdc++ -static-libgcc $(printf -- '-Wl,--wrap=%s ' $wraps) -Wl,--defsym=ps5_code_start=__executable_start -Wl,--defsym=ps5_code_end=etext -Wl,--version-script=$out/hidden.map -o \$out \$in -lEGL -lpthread -lm"; echo "  description = linking"
  echo "build $out/headlights-fake: link ${objects[*]}"
  # two more programs: the game itself and our quicker OpenGL calls, without the rest of the PS5 side (gl_check.sh and tools/make_art.sh use them)
  echo "rule plain"; echo "  command = clang++-18 -fuse-ld=lld-18 -Wl,--gc-sections -o \$out \$in -lEGL -lpthread -lm"; echo "  description = linking \$out"
  keep=(); for o in "${objects[@]}"; do case $o in *platform_ps5_ps5_quick_gl*) keep+=("$o");; *platform_ps5_*|*app_cpp_runtime*|*src_game_main*) ;; *) keep+=("$o");; esac; done
  echo "build $out/obj/gl_check.o: cpp $here/test/gl_check.cpp"; echo "build $out/gl-check: plain $out/obj/gl_check.o ${keep[*]}"
  echo "build $out/obj/photo.o: cpp $here/tools/photo.cpp"; echo "build $out/photo: plain $out/obj/photo.o $(printf '%s\n' "${keep[@]}" | grep -v ps5_quick_gl | tr '\n' ' ')"
} > "$out/build.ninja"
nice -n 10 ninja -C "$out" -j 2
