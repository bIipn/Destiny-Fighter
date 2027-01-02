#!/bin/bash
# build.sh [all|view|pictures|models|scene|check] [names...]: makes the high yard of Zalbari from nothing.
#   view      the painted mountains (C++, about 20 minutes; leaves its work in $WORK, default /tmp/zalbari)
#   pictures  the painted pictures of stone, wood, cloth
#   models    the models (needs Blender 4); with names only those
#   scene     scene.txt and materials.txt
#   check     counts what it costs and looks for what is missing
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
python=${BLENDER_PYTHON:-/usr/bin/python3.12} work=${WORK:-/tmp/zalbari} what=${1:-all}; shift || true
blend() { blender -b --factory-startup --python-exit-code 1 -P build.py -- "$@" | grep -v '^Blender\|^$'; }
view() {
  mkdir -p "$work"; for p in land vista; do ${CXX:-clang++} -std=c++20 -O3 -march=native -ffast-math -w far/$p.cpp -o "$work/$p" -lpthread; done
  (cd "$work" && mkdir -p land view && ./land land 2 && ./vista land view "$($python "$OLDPWD/far.py")" 2); $python far.py "$work/view"
}
case $what in
  all) $python textures.py; $python paint.py; view; blend; $python scene.py; $python check.py ;;
  view) view ;;
  pictures) $python textures.py "$@"; $python paint.py "$@" ;;
  models) blend "$@"; $python scene.py ;;
  scene) $python scene.py ;;
  check) $python check.py "$@" ;;
  *) echo "what is $what?"; exit 1 ;;
esac
