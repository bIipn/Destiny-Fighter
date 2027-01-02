#!/bin/bash
# build.sh [all|people|pictures|models|scene|check] [names...]: makes the Twelve from nothing.
#   people    photographs our own crowd models for the flat people of the bowl (inside Blender, a minute or two)
#   pictures  the painted pictures: canvas, pads, cloth, boards, screens, the sheets of people
#   models    the models (needs Blender 4); with names only those
#   scene     scene.txt
#   check     counts what it costs and looks for what is missing
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
python=${BLENDER_PYTHON:-/usr/bin/python3.12} what=${1:-all}; shift || true
blend() { blender -b --factory-startup --python-exit-code 1 -P build.py -- "$@" | grep -v '^Blender\|^$'; }
photo() { blender -b --factory-startup --python-exit-code 1 -P people.py | grep -v '^Blender\|^Fra:\|^$'; }
case $what in
  all) photo; $python pictures.py; blend; $python scene.py; $python check.py ;;
  people) photo ;;
  pictures) $python pictures.py "$@" ;;
  models) blend "$@"; $python scene.py ;;
  scene) $python scene.py ;;
  check) $python check.py "$@" ;;
  *) echo "what is $what?"; exit 1 ;;
esac
