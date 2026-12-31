#!/bin/bash
# fighters.sh [name...] : the four fighters of Versus mode, from nothing to finished files in assets/characters and assets/materials/fighters.txt.
# Without names it makes all four (everett, nathan, jonathan, billy), about five minutes each. Set these first if the defaults do not fit:
#   DF_EXT     the folder that holds a clone of https://github.com/microsoft/Microsoft-Rocketbox named rocketbox, normally ext beside this
#              repository (a clone made with --filter=blob:none is enough: git fetches what is missing)
#   CHAR_WORK  a folder for the original avatars, the anatomy data and half-finished files, normally assets_raw/characters (git leaves it alone)
#   CHAR_OUT   where the people go, normally assets/characters; the materials file is written beside it
#   DFPACK     the converter that is built together with the game
# Afterwards run tools/phone/build.sh (small models for the phone) and tools/portraits.sh (pictures for the menu).
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); rocketbox=${DF_EXT:-$here/../../../../ext}/rocketbox
export CHAR_WORK=${CHAR_WORK:-$here/../../assets_raw/characters} DFPACK=${DFPACK:-$here/../../build/dfpack} PYTHONDONTWRITEBYTECODE=1 NUMBA_NUM_THREADS=2 OMP_NUM_THREADS=2
mkdir -p "$CHAR_WORK/src" "$CHAR_WORK/raw"

# 1. The avatars whose skin, faces and picture layout we use (MIT licence).
for a in $(grep -ohE 'Male_Adult_[0-9]+|(Construction|Sports|Wood)_Male_[0-9]+' "$here/fighters.py" | sort -u); do
  case $a in *_Adult_*) d=Assets/Avatars/Adults/$a ;; *) d=Assets/Avatars/Professions/$a ;; esac
  [ -d "$CHAR_WORK/src/$d" ] && continue
  echo "fetching $a"; rm -rf "$CHAR_WORK/part"; mkdir -p "$CHAR_WORK/part" "$(dirname "$CHAR_WORK/src/$d")"
  git -C "$rocketbox" archive HEAD "$d" | tar x -C "$CHAR_WORK/part"; mv "$CHAR_WORK/part/$d" "$CHAR_WORK/src/$d"
done
rm -rf "$CHAR_WORK/part"

# 2. The MakeHuman anatomy: only its data folder, which is public domain (CC0). None of its programs are used.
anatomy=$CHAR_WORK/mpfb2
if [ -z "${CHAR_ANATOMY:-}" ] && [ ! -d "$anatomy/src/mpfb/data/targets" ]; then
  echo "fetching the anatomy data"; rm -rf "$anatomy"; git init -q "$anatomy"
  git -C "$anatomy" remote add origin https://github.com/makehumancommunity/mpfb2; git -C "$anatomy" sparse-checkout set src/mpfb/data
  git -C "$anatomy" fetch -q --depth 1 --filter=blob:none origin 894957c40086d0751655c05fd75554014d186503; git -C "$anatomy" checkout -q FETCH_HEAD
fi

# 3. Python with the few packages the scripts need.
if [ ! -x "$CHAR_WORK/py/bin/python" ]; then python3 -m venv "$CHAR_WORK/py"; "$CHAR_WORK/py/bin/pip" install -q -r "$here/requirements.txt"; fi

# 4. Build them, then check them.
cd "$here"; "$CHAR_WORK/py/bin/python" -W ignore fighters.py "$@"
"$CHAR_WORK/py/bin/python" -W ignore check_fighters.py ${CHAR_OUT:+"$CHAR_OUT"}
