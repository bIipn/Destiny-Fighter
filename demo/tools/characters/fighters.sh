#!/bin/bash
# fighters.sh [name...] : the five fighters of Versus mode and the two women of Everett's party, from nothing to finished files in assets/characters and assets/materials/fighters.txt.
# Without names it makes all seven (everett, nathan, jonathan, billy, raul, ruby, della), three to five minutes each. Set these first if the defaults do not fit:
#   DF_EXT     the folder that holds a clone of https://github.com/microsoft/Microsoft-Rocketbox named rocketbox, normally ext beside this
#              repository (a clone made with --filter=blob:none is enough: git fetches what is missing)
#   CHAR_WORK  a folder for the original avatars, the anatomy data and half-finished files, normally assets_raw/characters (git leaves it alone)
#   CHAR_OUT   where the people go, normally assets/characters; the materials file is written beside it
#   DFPACK     the converter that is built together with the game
# Afterwards run tools/phone/build.sh (small models for the phone, which draws nothing else: without this step it goes on showing the old man) and
# tools/portraits.sh everett nathan jonathan billy (pictures for the menu).
#
# Where to change what: who a man is stands in fighters.py (his line of numbers, one function for his face, one for his body and clothes). Hairlines, sideburns,
# beards and moustaches are drawn in whiskers.py; chest, back, belly and the place where neck and chest meet in torso.py; the shorts in shorts.py.
# Each man has his own hairline (EVERETT, NATHAN, JONATHAN, BILLY in whiskers.py); faded() is a barber's fade at the sides, carve() in torso.py the shade between
# the muscles, LINING in shorts.py the dark inside of the legs. Judge skin tones in the game, at night in the headlights: they come out two shades lighter there
# than in a viewer. And look at shorts in the console renderer with bent hips: it shows both sides of the cloth, the phone only the outside.
# To try a face or a body quickly, build half a man into another folder:  DRAFT=face CHAR_OUT=/some/folder/characters fighters.sh nathan  (or DRAFT=body).
# check_fighters.py looks at the finished files: bones, height, size, skin that tears in the moves, and whether the seam between neck and chest could be seen.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); rocketbox=${DF_EXT:-$here/../../../../ext}/rocketbox
export CHAR_WORK=${CHAR_WORK:-$here/../../assets_raw/characters} DFPACK=${DFPACK:-$here/../../build/dfpack} PYTHONDONTWRITEBYTECODE=1 NUMBA_NUM_THREADS=2 OMP_NUM_THREADS=2
mkdir -p "$CHAR_WORK/src" "$CHAR_WORK/raw"

# 1. The avatars whose skin, faces and picture layout we use (MIT licence).
for a in $(grep -ohE '(Fem|M)ale_Adult_[0-9]+|Female_Party_[0-9]+|(Construction|Sports|Wood)_Male_[0-9]+' "$here/fighters.py" "$here/partners.py" | sort -u); do
  case $a in *_Adult_*|*_Party_*) d=Assets/Avatars/Adults/$a ;; *) d=Assets/Avatars/Professions/$a ;; esac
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

# 4. Build them, then check them (half a man would not pass).
cd "$here"; "$CHAR_WORK/py/bin/python" -W ignore fighters.py "$@"
[ -n "${DRAFT:-}" ] || "$CHAR_WORK/py/bin/python" -W ignore check_fighters.py ${CHAR_OUT:+"$CHAR_OUT"}
