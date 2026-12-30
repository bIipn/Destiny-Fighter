#!/usr/bin/env bash
# Are the quicker OpenGL calls of the PS5 side right, and what does one picture of the game ask of the graphics library?
#   test/gl_check.sh <folder made by build_fake.sh>
# SPDX-License-Identifier: GPL-3.0-or-later
set -uo pipefail
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd); out=$(cd -- "$1" && pwd); export DF_ASSETS=$here/../../assets LP_NUM_THREADS=2; cd "$out"
run() { nice -n 10 ./gl-check "$@"; }
run calls | grep -v '^  shader' || exit 1
run picture plain plain.png > plain.txt && run picture quick quick.png > quick.txt && run compare plain.png quick.png || { echo "BAD  see plain.txt and quick.txt in $out"; exit 1; }
run frame > frame.txt; sed -n '/^one picture/,$p' frame.txt | head -40
