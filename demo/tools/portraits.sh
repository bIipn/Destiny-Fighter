#!/usr/bin/env bash
# The pictures on the tiles of the fighter screen (assets/ui/<id>.jpg), photographed in the game itself. Run it again when somebody's looks have changed.
#   tools/portraits.sh [id …]        default: everybody who has a body. Needs build/headlights and python3 with Pillow.
set -euo pipefail
cd "$(dirname "$0")/.."; out=$(mktemp -d); mkdir -p assets/ui
[ $# -gt 0 ] || set -- $(sed -n 's/^  {"\([a-z]*\)", ".*/\1/p' src/game/roster.cpp)
for id in "$@"; do
  [ -f "assets/characters/$id.dfm" ] || { echo "$id has no body yet"; continue; }
  mkdir -p "$out/$id"; DF_ASSETS=$PWD/assets/ DF_PICTURES=1024 build/headlights --stills "$out/$id" --warm 10 --portrait "$id" > "$out/$id/log.txt" 2>&1 || { tail -3 "$out/$id/log.txt"; exit 1; }
  python3 -c "import sys; from PIL import Image; im = Image.open(sys.argv[1]).convert('RGB').crop((360, 0, 960, 744)); im.resize((300, 372), Image.LANCZOS).save(sys.argv[2], quality=88)" "$(ls "$out/$id"/*.png | head -1)" "assets/ui/$id.jpg"; echo "$id"
done
