#!/usr/bin/env bash
# Builds Headlights for the PS5 and puts a folder that is ready to copy in demo/dist/ps5/.
#
#   platform/ps5/build.sh <toolchain folder>        made once with setup_toolchain.sh; PS5_TOOLCHAIN works as well
#
# PS5_BUILD   where the in-between files go (default: demo/build-ps5)
# PS5_JOBS    how many files to compile at once (default: 2)
# PS5_TESTPAGE=1   leaves the game out and makes the test page the whole program
# PS5_ZIP=1   also makes demo/dist/ps5/Headlights-PS5.zip, which only has to be unpacked onto a USB stick
# SPDX-License-Identifier: GPL-3.0-or-later
set -euo pipefail
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd); demo=$(cd -- "$here/../.." && pwd)
T=${1:-${PS5_TOOLCHAIN:-}}; [[ -n $T && -x $T/host/ps5-native-tool ]] || { echo "usage: build.sh <toolchain folder>   (make one with $here/setup_toolchain.sh)" >&2; exit 2; }
T=$(cd -- "$T" && pwd); sdk=$T/sdk; gl=$T/opengl/sdk; native=$T/src/native; out=${PS5_BUILD:-$demo/build-ps5}; mkdir -p "$out/obj"; out=$(cd -- "$out" && pwd)
clang=$(command -v clang-18); cache=$(command -v ccache || true)
title=$(python3 -I -c 'import json,sys; print(json.load(open(sys.argv[1]))["titleId"])' "$here/app/param.json"); app=$demo/dist/ps5/$title

# ---------------------------------------------------------------- what goes in
game=1; { [[ ${PS5_TESTPAGE:-0} == 0 ]] && grep -qs 'int gameMain(' "$demo/src/game/main.cpp"; } || game=0
mapfile -t sources < <(find "$demo/src" -name '*.cpp' ! -name platform_sdl.cpp ! -name headless_egl.cpp | sort)
(( ! game )) || python3 -I "$demo/tools/phone/missing.py" "$demo/assets"                # the light picture draws the phone's models
if (( ! game )); then echo "No game inside: this build only has the test page."; mapfile -t sources < <(printf '%s\n' "${sources[@]}" | grep -v "^$demo/src/\(game\|fight\)/"); fi
sources+=("$here"/*.cpp "$here"/*.c "$demo/third_party/stb/stb_impl.c" "$native/app_crt.cpp" "$native/app_cpp_runtime.cpp")

# The game names its OpenGL function pointers like the functions themselves (glClear ...). Here the real functions are linked
# in too, so our copies get a df_ in front.
{ echo '// Made by build.sh from src/gfx/gl.h.'; grep -o 'X(PFNGL[A-Z0-9_]*PROC, *[A-Za-z0-9]*)' "$demo/src/gfx/gl.h" | sed -E 's/.*, *([A-Za-z0-9]+)\)/#define gl\1 df_gl\1/'; } > "$out/gl_names.h.new"
cmp -s "$out/gl_names.h.new" "$out/gl_names.h" || cp "$out/gl_names.h.new" "$out/gl_names.h"; rm -f "$out/gl_names.h.new"

build=$(date -u +%Y%m%d-%H%M%S)                                              # the name of this build: in the log, and on the file with its symbols

# ---------------------------------------------------------------- how to compile it
target="-target x86_64-sie-ps5 -fvisibility-nodllstorageclass=default -isysroot $sdk -isystem $sdk/target/include/c++/v1 -isystem $sdk/target/include -fno-stack-protector -fno-plt -femulated-tls"
common="-O2 -g1 -ffile-prefix-map=$out=build -ffile-prefix-map=$T=toolchain -ffile-prefix-map=$demo/= -ffunction-sections -fdata-sections -fno-omit-frame-pointer -Wall -Wextra -Wno-unused-parameter -Wno-missing-field-initializers -Wno-misleading-indentation -Wno-missing-braces -Wframe-larger-than=262144"
defines="-DDF_PS5=1"; (( game )) || defines+=" -DDF_NO_GAME=1"
include="-I$gl/include -I$demo/src -I$demo/third_party -I$here"
wraps="malloc calloc realloc free posix_memalign malloc_usable_size fopen printf vprintf fprintf vfprintf puts putchar fputs fputc fwrite fflush perror exit _Exit abort"
{
  echo "# Made by build.sh"; echo "builddir = $out"
  echo "rule c"; echo "  command = $cache $clang $target -std=c11 $common \$flags -MD -MF \$out.d -c \$in -o \$out"; echo "  depfile = \$out.d"; echo "  deps = gcc"; echo "  description = \$in"
  echo "rule cpp"; echo "  command = $cache $clang $target -std=c++20 -fno-exceptions -fno-rtti $common \$flags -MD -MF \$out.d -c \$in -o \$out"; echo "  depfile = \$out.d"; echo "  deps = gcc"; echo "  description = \$in"
  objects=()
  for s in "${sources[@]}"; do
    case $s in "$demo"/*) name=${s#"$demo"/};; *) name=toolchain/${s##*/};; esac
    flags="$defines $include"; rule=cpp; [[ $s == *.c ]] && rule=c
    case $s in *.cpp) [[ $s == "$native"/* ]] && flags="" || flags+=" -include $out/gl_names.h";; "$demo"/third_party/*) flags+=" -w";; esac
    [[ $s != */ps5_log.cpp ]] || flags+=" -DPS5_BUILD_NAME=\\\"$build\\\" -DPS5_TITLE=\\\"$title\\\""
    echo "build $out/obj/$name.o: $rule $s | $out/gl_names.h"; echo "  flags = $flags"; objects+=("$out/obj/$name.o")
  done
  echo "rule link"
  echo "  command = $sdk/bin/prospero-lld -L$sdk/target/lib -L$out -T $here/native/ps5-pie.ld --eh-frame-hdr $(printf -- '--wrap=%s ' $wraps)--version-script $native/app-symbols.map -e _start -Map $out/headlights.map -o \$out \$in $out/libraries.a --as-needed $sdk/target/lib/*.so"
  echo "  description = linking"
  echo "build $out/headlights-symbols.elf: link ${objects[*]} | $out/libraries.a $out/base.ld $here/native/ps5-pie.ld"
  echo "default $out/headlights-symbols.elf"
} > "$out/build.ninja"
cp "$native/ps5-pie.ld" "$out/base.ld"
runtime=$("$clang" --print-resource-dir)/lib/linux/libclang_rt.builtins-x86_64.a; [[ -s $runtime ]] || { echo "missing $runtime (Ubuntu package libclang-rt-18-dev)" >&2; exit 2; }
printf 'SEARCH_DIR("%s")\nSEARCH_DIR("%s")\nEXTERN(ps5_agc_gate2_run)\nGROUP (\n  "%s"\n  "%s"\n  "%s"\n  "%s"\n  "%s"\n)\n' "$sdk/target/lib" "$gl/lib" "$gl/lib/libPS5OpenGL.a" "$sdk/target/lib/libunwind.a" "$sdk/target/lib/libc++abi.a" "$sdk/target/lib/libc++.a" "$runtime" > "$out/libraries.a"
nice -n 10 ninja -C "$out" -j "${PS5_JOBS:-2}"

# None of our own files may define a function called gl...: it would hide the real one inside the graphics library.
clash=$(find "$out/obj" -name '*.o' -print0 | xargs -0 llvm-nm-18 --defined-only 2>/dev/null | grep -E ' [A-Z] gl[A-Z]' || true); [[ -z $clash ]] || { echo "name clash with the graphics library:"; echo "$clash"; exit 1; }

# ---------------------------------------------------------------- turn it into a PS5 program
tool=$T/host/ps5-native-tool; strip=$out/headlights.elf; llvm-strip-18 --strip-debug "$out/headlights-symbols.elf" -o "$strip"
"$tool" link --in "$strip" --out "$out/eboot.elf" --stub-dir "$sdk/target/lib" --module-sdk 0x02000009 --companion-sdk 0x08050001 --file-name eboot.elf

# ---------------------------------------------------------------- the folder to copy
stage=$out/stage/$title; rm -rf -- "$out/stage"; mkdir -p "$stage/sce_sys" "$stage/sce_module"
"$tool" self --sign --in "$out/eboot.elf" --out "$stage/eboot.bin" --magic 0x1D3D154F
cp "$T/host/libc.prx" "$stage/sce_module/libc.prx"; cp "$here/app/param.json" "$here/art/icon0.png" "$stage/sce_sys/"; cp "$here/art/start.jpg" "$stage/"
dds=$out/picture_to_dds; [[ $dds -nt $here/tools/picture_to_dds.cpp ]] || { "$clang" -O2 -w -I"$demo/third_party" -c "$demo/third_party/stb/stb_impl.c" -o "$out/stb_host.o"; clang++-18 -std=c++20 -O2 -I"$demo/third_party" "$here/tools/picture_to_dds.cpp" "$out/stb_host.o" -o "$dds"; }
for n in pic0 pic1; do [[ $out/$n.dds -nt $here/art/$n.jpg && $out/$n.dds -nt $dds ]] || "$dds" "$here/art/$n.jpg" "$out/$n.dds"; cp "$out/$n.dds" "$stage/sce_sys/"; done
cp -rL "$demo/assets" "$stage/assets"; find "$stage/assets" -name '.*' -type f -delete
# whoever is still being worked on (assets/workshop.txt) stays at home: without his model he is not on the fighter screen
{ grep -v '^#' "$stage/assets/workshop.txt" 2>/dev/null || true; } | while read -r who; do [ -z "$who" ] || find "$stage/assets" -type f \( -name "$who.*" -o -name "${who}_*" -o -name "*_$who.*" -o -name "*_${who}_*" -o -path "*/anim/$who/*" \) -delete; done
# The app checks this list when it starts, because copying over a network often leaves files out.
(cd "$stage" && find assets -type f ! -name files.list -printf '%s %p\n' | LC_ALL=C sort -k2 > "$out/files.list" && mv "$out/files.list" assets/files.list)
# Everyone's licences travel with the program.
cp "$here/app/NOTICES.md" "$demo/THIRD_PARTY.md" "$stage/"; cp "$T/opengl/LICENSE" "$stage/LICENSE.txt"; mkdir "$stage/LICENSES"
for n in OpenGNM-PSBC OpenGNM SPIRV-Headers Vulkan-Headers SDL2; do cp "$T/opengl/LICENSES/$n.txt" "$stage/LICENSES/"; done
for n in MIT Apache-2.0 BSL-1.0 SGI-B-2.0; do cp "$T/opengl/LICENSES/Mesa/$n" "$stage/LICENSES/Mesa-$n.txt"; done
cp "$T/src/llvm/libcxx/LICENSE.TXT" "$stage/LICENSES/LLVM.txt"; sed -n '/^\/\/ Copyright/,/^\/\/ SPDX/s/^\/\/ \{0,1\}//p' "$here/ps5_font.h" > "$stage/LICENSES/Spleen.txt"
chmod -R 0777 "$stage"                                                      # the console refuses to start files that not everyone may open (CE-107750-0)
rm -rf -- "$app.old"; mkdir -p "${app%/*}"; [[ ! -e $app ]] || mv "$app" "$app.old"; mv "$stage" "$app"; rm -rf -- "$app.old"
keep=${app%/*}/symbols; mkdir -p "$keep"; gzip -1 -c "$out/headlights-symbols.elf" > "$keep/$build.elf.gz"; ls -1 "$keep"/*.elf.gz | sort -r | tail -n +9 | xargs -r rm -f    # tools/where.py needs them to read a crash report
python3 -I "$here/tools/check_app.py" "$app" "$T"
echo "Ready to copy: $app ($(du -sh "$app" | cut -f1)), build $build"
# A zip goes to somebody, so what it takes to read its crash report is kept for good, not only for the last eight builds.
if [[ ${PS5_ZIP:-0} != 0 ]]; then python3 -I "$here/tools/make_zip.py" "$app" "$here/INSTALL.md" "${app%/*}/Headlights-PS5.zip"; mkdir -p "$keep/given"; mv "$keep/$build.elf.gz" "$keep/given/"; fi
