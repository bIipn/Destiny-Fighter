#!/bin/bash
# build.sh [name...] : from the Microsoft Rocketbox avatars to the finished cast in assets/characters and assets/materials/characters.txt.
# Without names it makes all thirty people (about twenty-five minutes on two cores). Set these first if the defaults do not fit:
#   DF_EXT     the folder that holds a clone of https://github.com/microsoft/Microsoft-Rocketbox named rocketbox, normally ext beside this
#              repository (a clone made with --filter=blob:none is enough: git fetches what is missing)
#   CHAR_WORK  a folder for the original avatars and half-finished files, about 4 GB, normally assets_raw/characters (git leaves it alone)
#   CHAR_OUT   where the people go, normally assets/characters; the materials file is written beside it
#   DFPACK     the converter that is built together with the game
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); rocketbox=${DF_EXT:-$here/../../../../ext}/rocketbox
export CHAR_WORK=${CHAR_WORK:-$here/../../assets_raw/characters} DFPACK=${DFPACK:-$here/../../build/dfpack} PYTHONDONTWRITEBYTECODE=1 NUMBA_NUM_THREADS=2 OMP_NUM_THREADS=2
mkdir -p "$CHAR_WORK/src"

# 1. The avatars that the recipes mention, and no others.
for a in $(grep -ohE '(Female|Male)_Adult_[0-9]+|(Business|Construction|Delivery|Gardener|Medical|Police|Sports|Wood)_(Female|Male)_[0-9]+' "$here"/*.py | sort -u); do
  case $a in *_Adult_*) d=Assets/Avatars/Adults/$a ;; *) d=Assets/Avatars/Professions/$a ;; esac
  [ -d "$CHAR_WORK/src/$d" ] && continue
  echo "fetching $a"; rm -rf "$CHAR_WORK/part"; mkdir -p "$CHAR_WORK/part" "$(dirname "$CHAR_WORK/src/$d")"
  git -C "$rocketbox" archive HEAD "$d" | tar x -C "$CHAR_WORK/part"; mv "$CHAR_WORK/part/$d" "$CHAR_WORK/src/$d"
done
rm -rf "$CHAR_WORK/part"

# 2. Python with the few packages the scripts need.
if [ ! -x "$CHAR_WORK/py/bin/python" ]; then python3 -m venv "$CHAR_WORK/py"; "$CHAR_WORK/py/bin/pip" install -q -r "$here/requirements.txt"; fi

# 3. Build the people, then check them.
cd "$here"; "$CHAR_WORK/py/bin/python" people.py "$@"
"$CHAR_WORK/py/bin/python" check.py ${CHAR_OUT:+"$CHAR_OUT/.."}
