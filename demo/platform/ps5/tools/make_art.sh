#!/usr/bin/env bash
# Takes new photos of the game and makes the pictures of the PS5's home screen from them (platform/ps5/art/).  Runs on a PC,
# without a graphics card if need be: about half an hour then.  Do it again when the look of the game has changed.
#
#   tools/make_art.sh <toolchain folder> <folder for the in-between files>
#
# SPDX-License-Identifier: GPL-3.0-or-later
set -euo pipefail
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd); demo=$(cd -- "$here/../.." && pwd); mkdir -p "$2"; out=$(cd -- "$2" && pwd)
"$here/test/build_fake.sh" "$1" "$out"; export DF_ASSETS=$demo/assets LP_NUM_THREADS=${LP_NUM_THREADS:-2}
photo() { local f=$out/$1.png; shift; nice -n 10 "$out/photo" "$f.part.png" "$@" > "$f.txt" 2>&1 || { tail -5 "$f.txt"; exit 1; }; mv "$f.part.png" "$f"; echo "$f"; }
photo ring 1024 1024   0 8.5 10.5   0 0 0.6   50
photo wide 2560 1440   -4.6 5.2 7.9   -2.4 0.8 -1.0   52
photo title 2560 1440  title
python3 "$here/tools/make_art.py" "$out" "$demo/assets/fonts" "$here/art"; ls -l "$here/art"
