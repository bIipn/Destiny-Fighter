#!/usr/bin/env bash
# Builds the browser version and puts everything a web page needs in one folder.
#   platform/web/build.sh [folder]        default: demo/dist/web
# Needs Emscripten (emcc on the PATH). Open the folder through any small web server, for example:  python3 -m http.server -d dist/web
set -euo pipefail
cd "$(dirname "$0")/../.."; out=${1:-dist/web}; mkdir -p "$out"
command -v emcc >/dev/null || { echo "Emscripten is missing: https://emscripten.org/docs/getting_started/downloads.html"; exit 1; }
python3 tools/phone/missing.py assets
[ -f build-web/build.ninja ] || emcmake cmake -G Ninja -S . -B build-web -DCMAKE_BUILD_TYPE=Release -DDF_TOOLS=OFF
ninja -C build-web headlights & python3 platform/web/pack.py assets "$out" & wait %1 && wait %2
cp platform/web/index.html platform/web/poster.jpg build-web/headlights.js build-web/headlights.wasm "$out/"
python3 platform/web/credits.py "$out"
for f in "$out"/pack*.bin; do grep -q "\"$(basename "$f")\"" "$out/packs.json" || rm "$f"; done      # left over from a bigger build
du -ch "$out"/* | tail -n 1
