#!/bin/bash
# build.sh : makes everything in assets/env from nothing: paints the pictures, builds the models, places them, checks the result.
#   build.sh                    all of it (about 5 minutes; one core is enough)
#   build.sh pictures [name...] only pictures, for example: build.sh pictures caliche tracks
#   build.sh models [name...]   only models and the scene, for example: build.sh models icehouse scene
#   build.sh light [name...]    only the phone's own small trucks, in tools/env/light (part of "all", and of "models" without names)
#   build.sh check              counts triangles, draws and megabytes, and looks for things that are missing
# Needs Blender 4 and its Python packages:  sudo apt install blender python3-numpy python3-scipy python3-pil
# Nothing is downloaded: every shape and picture comes out of these scripts. fonts/ holds the lettering and its licences.
# The phone draws smaller copies of the models: run tools/phone/build.sh afterwards.
set -euo pipefail
cd "$(dirname "$0")"; what=${1:-all}; [ $# -gt 0 ] && shift
export PYTHONDONTWRITEBYTECODE=1
python=${BLENDER_PYTHON:-/usr/bin/python3.12}                          # the Python that Blender itself uses, so both see the same packages
blend() { blender -b --factory-startup -P build.py -- "$@" | grep -v '^Blender\|^$'; }
case $what in all|pictures|models|light|check) ;; *) sed -n '2,8p' "$0"; exit 1 ;; esac

if [[ $what == all || $what == pictures ]]; then "$python" textures.py "$@"; fi
if [[ $what == all || $what == models ]]; then blend "$@"; fi
if [[ $what == light || ( $what == @(all|models) && $# == 0 ) ]]; then blend light "$@"; fi
"$python" check.py
