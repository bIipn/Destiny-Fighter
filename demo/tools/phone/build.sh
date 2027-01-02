#!/usr/bin/env bash
# Makes the phone version's small meshes again (assets/lite) after characters or models of a place have changed. Only changed ones take time.
#   tools/phone/build.sh [folder for the tool]        default: demo/build-phone
set -euo pipefail
cd "$(dirname "$0")/../.."; out=${1:-build-phone}; mkdir -p "$out" assets/lite
cxx=${CXX:-clang++-18}; flags="-std=c++20 -O2 -Isrc -Itools/phone -Ithird_party"
if [ ! -x "$out/shrink" ] || [ -n "$(find tools/phone src/gfx/lite_mesh.* src/asset src/anim src/core -newer "$out/shrink" -name '*.*' | head -1)" ]; then
  $cxx $flags -w tools/phone/shrink.cpp tools/phone/meshoptimizer/*.cpp src/gfx/lite_mesh.cpp src/asset/{formats,scene,material}.cpp src/anim/*.cpp -o "$out/shrink"
fi
"$out/shrink" assets all "${@:2}"
