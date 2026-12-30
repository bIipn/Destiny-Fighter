#!/usr/bin/env bash
# Runs the finished PS5 program on this PC, with the real graphics driver and the real shader compiler inside it (see real_driver.c).
#   test/real.sh <folder build.sh used, with headlights-symbols.elf> <folder for the results> [gigabytes of memory to pretend, one run each: 12 3 2]
#   REAL_QUALITY=light test/real.sh ...      as if "light" (or "low", or "high") had been chosen on the test page of an earlier start
# It shows no picture. It tells whether the shaders compile, what the driver complains about, how much memory it takes and how long loading takes.
# SPDX-License-Identifier: GPL-3.0-or-later
set -uo pipefail
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd); app=$(cd -- "$here/../.." && pwd)/dist/ps5/PPSA99280; elf=$(cd -- "$1" && pwd)/headlights-symbols.elf; mkdir -p "$2"; out=$(cd -- "$2" && pwd); shift 2; bad=0
clang-18 -std=gnu11 -O2 -g1 -Wall -o "$out/real_driver" "$here/test/real_driver.c" -lm -lpthread || exit 2
for ram in "${@:-12 3 2}"; do for gb in $ram; do
  dir=$out/$gb-gb; rm -rf "$dir"; mkdir -p "$dir"/{download0,data}
  [[ -n ${REAL_QUALITY:-} ]] && { echo "[   0.000] Headlights for PS5, $(grep -aoEm1 'build [0-9]{8}-[0-9]{6},' "$elf") started earlier"; printf '[   1.000] %s\n' "picture quality: $REAL_QUALITY" 'step 13 of 14: loading the game' 'start-up finished' 'closed normally'; } > "$dir/download0/headlights.log"
  REAL_RAM=$gb REAL_SECONDS=${REAL_SECONDS:-60} timeout 600 nice -n 10 "$out/real_driver" "$elf" "$app" "$dir" > "$dir/console.txt" 2>&1; log=$dir/data/headlights.log
  echo "== with $gb GB: $(grep -o 'pictures no larger than [0-9]*' "$log" || echo 'pictures in full size'), $(grep -o 'loading finished.*' "$log" || echo 'NOT loaded')"
  grep '^\[pc\]' "$dir/console.txt" | grep -v 'starting$'; grep -E 'FAILED|FATAL|CRASH|gl(, number [0-9]+ of this kind)?: ' "$log" | sort -t']' -k2 -u | head -n 12
  grep -q 'start-up finished' "$log" && ! grep -qE 'CRASH|FATAL|FAILED' "$log" || { echo "FAIL $gb GB"; bad=1; }
done; done
exit $bad
