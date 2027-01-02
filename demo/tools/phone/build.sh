#!/usr/bin/env bash
# Makes the phone version's small meshes again (assets/lite) after characters or models of a place have changed. Only changed ones take time.
#   tools/phone/build.sh [folder for the tool]        default: demo/build-phone
set -euo pipefail
cd "$(dirname "$0")/../.."; out=${1:-build-phone}; mkdir -p "$out" assets/lite
cxx=${CXX:-clang++-18}; flags="-std=c++20 -O2 -Isrc -Itools/phone -Ithird_party"
# made again when what it is made from has changed: by what is in the files, not by their dates (an older file copied in is a change too)
sources=$(find tools/phone src/gfx/lite_mesh.* src/asset src/anim src/core -type f -name '*.*' ! -name build.sh | sort | xargs cat | sha1sum | cut -c1-40)
if [ ! -x "$out/shrink" ] || [ "$(cat "$out/shrink.made-from" 2>/dev/null)" != "$sources" ]; then
  $cxx $flags -w tools/phone/shrink.cpp tools/phone/meshoptimizer/*.cpp src/gfx/lite_mesh.cpp src/asset/{formats,scene,material}.cpp src/anim/*.cpp -o "$out/shrink"; echo "$sources" > "$out/shrink.made-from"
fi
"$out/shrink" assets all "${@:2}"
