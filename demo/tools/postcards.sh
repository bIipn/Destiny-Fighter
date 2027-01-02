#!/usr/bin/env bash
# The pictures of the places for the screen where one is chosen (assets/ui/places/<id>_<hour>.jpg), photographed in the game itself from the spot that the place's "view" line names.
# Also the one for "anywhere", put together from all of them. Run it again when a place has changed.
#   tools/postcards.sh [id …]        default: every place that is there. Needs build/headlights and python3 with Pillow.
set -euo pipefail
cd "$(dirname "$0")/.."; out=$(mktemp -d); trap 'rm -rf "${out:?}"' EXIT; mkdir -p assets/ui/places
all=$(sed -n 's/^  {"\([a-z]*\)", "THE .*/\1/p' src/game/places.cpp); [ $# -gt 0 ] || set -- $all
scene() { [ "$1" = lot ] && echo assets/env/scene.txt || echo "assets/env/$1/scene.txt"; }
for id in "$@"; do
  s=$(scene "$id"); [ -f "$s" ] || { echo "$id is not built yet"; continue; }
  if [ -x build/places_test ] && ! build/places_test "$id" > "$out/test.txt" 2>&1; then echo "$id is not whole, its old pictures stay:"; grep "$id:" "$out/test.txt" | head -5; exit 1; fi      # somebody may be building it right now
  rm -f assets/ui/places/"$id"_?.jpg
  for hour in 0 1 2; do
    word=$(echo night sunset day | cut -d' ' -f$((hour + 1))); grep -q '^hour' "$s" && ! grep -q "^hour *$word" "$s" && continue
    mkdir -p "$out/$id$hour"; DF_ASSETS=$PWD/assets/ DF_SAVE=$out/save build/headlights --stills "$out/$id$hour" --warm 10 --postcard "$id" --hour $hour > "$out/log.txt" 2>&1 || { tail -3 "$out/log.txt"; exit 1; }
    python3 -c "import sys; from PIL import Image; Image.open(sys.argv[1]).convert('RGB').resize((1280, 720), Image.LANCZOS).save(sys.argv[2], quality=86, optimize=True)" "$out/$id$hour"/*.png "assets/ui/places/${id}_$hour.jpg"; echo "$id $word"
  done
done
python3 - $all <<'P'
# "Anywhere": a slanted strip of every place, side by side.
import os, sys
from PIL import Image, ImageDraw
W, H, lean, line = 1280, 720, 152, 7
for hour in range(3):
    cards = [next((Image.open(p) for p in (f'assets/ui/places/{i}_{h}.jpg' for h in (hour, 0)) if os.path.exists(p)), None) for i in sys.argv[1:]]
    cards = [c for c in cards if c]; n = len(cards)
    if not n: continue
    out, step = Image.new('RGB', (W, H)), (W + lean) / n
    for k, c in enumerate(cards):
        x0, x1 = k * step, (k + 1) * step; mask = Image.new('L', (W * 2, H * 2)); q = lambda x, y: (2 * x, 2 * y)
        ImageDraw.Draw(mask).polygon([q(x0 + line / 2, 0), q(x1 - line / 2, 0), q(x1 - line / 2 - lean, H), q(x0 + line / 2 - lean, H)], fill=255)
        m = mask.resize((W, H), Image.LANCZOS); layer = Image.new('RGB', (W, H)); layer.paste(c, (round((x0 + x1 - lean) / 2 - W / 2), 0)); out.paste(layer, (0, 0), m)
    out.save(f'assets/ui/places/any_{hour}.jpg', quality=86, optimize=True)
P
