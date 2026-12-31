#!/usr/bin/env bash
# Tries the PS5 start-up on the pretend console: once as it should be, and once for everything we could think of that may go wrong.
#   test/run.sh <folder made by build_fake.sh> [name of one try]
# Pictures of the TV, the logs and a summary end up in <folder>/out/.
# SPDX-License-Identifier: GPL-3.0-or-later
set -uo pipefail
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd); demo=$(cd -- "$here/../.." && pwd); fake=$(cd -- "$1" && pwd); only=${2:-}; cd "$fake"; export LP_NUM_THREADS=2; bad=0

fresh() { rm -rf download0 data usb0; mkdir -p download0 data usb0; rm -f app0; ln -s "$demo/dist/ps5/PPSA99280" app0; }
# before <lines>: pretends that an earlier start of this very program left them in its log
before() { { echo '[   0.000] Headlights for PS5, build without a name, started some time ago'; printf '[   1.000] %s\n' "$@"; } > download0/headlights.log; }
# try <name> <what the log or the TV messages must contain, split by |> VAR=value ...
try() {
  local name=$1 want=$2 part ok=1; shift 2; rm -rf "out/$name"; mkdir -p "out/$name"
  { env FAKE_OUT="$fake/out/$name" FAKE_SPEED=0.15 "$@" timeout 280 nice -n 10 ./headlights-fake > "out/$name/console.txt" 2>&1; echo "exit $?" >> "out/$name/console.txt"; } 2> /dev/null      # one of them crashes on purpose
  cat data/headlights.log download0/headlights.log > "out/$name/log.txt" 2>/dev/null
  local IFS='|'; for part in $want; do grep -qF -- "$part" "out/$name/console.txt" "out/$name/log.txt" || { ok=0; echo "  $name: nowhere to be seen: $part"; }; done
  (( ok )) && echo "ok   $name" || { echo "FAIL $name"; bad=$((bad + 1)); }
}
wanted() { [[ -z $only || $only == "$1" ]]; }

wanted normal && { fresh; try normal 'all complete|1 connected|right colours|first picture drawn|start-up finished' FAKE_SIZE=640x360 FAKE_SECONDS=20 FAKE_SHOTS=7
  try again 'loaded fully|loading finished' FAKE_SHOTS=0.6 FAKE_SECONDS=4; }
wanted asleep && { fresh; try asleep 'the console is awake again|the app was asleep for 4 seconds|first picture drawn' FAKE_SIZE=640x360 DF_PICTURES=512 FAKE_ASLEEP=3-7 FAKE_SECONDS=20 FAKE_SHOTS=18; }
wanted testpage && { fresh; try testpage 'Opened because L1 and R1 were held|log copied to|test page closed' FAKE_BUTTONS='0-0.8:L1+R1+STICK,1.2-3:SQUARE+STICK,3.5-4.3:TRIANGLE,5.5-6.3:CROSS' FAKE_SHOTS=2.8,5 FAKE_SECONDS=9; }
wanted taps && { fresh; try taps 'log copied to|test page closed' FAKE_SPEED=1 FAKE_BUTTONS='0-2.5:L1+R1,6-6.009:TRIANGLE,9-9.009:CROSS' FAKE_SECONDS=14      # shorter than one picture takes
  try nohistory 'log copied to|test page closed' FAKE_BREAK=history FAKE_BUTTONS='0-0.8:L1+R1,2-2.5:TRIANGLE,3.5-4:CROSS' FAKE_SECONDS=7; }
wanted twopads && { fresh; try twopads 'user 1eb6f120 is player 1|user 2b0b is player 2|player 1: SQUARE, 1 there|player 2: SQUARE, 2 there|rumble 255 0 on the second controller|player 2: away, 1 there' FAKE_SECOND=3-7 FAKE_BUTTONS='0-0.8:L1+R1,2-2.3:SQUARE' FAKE_BUTTONS2='5-5.3:SQUARE' FAKE_SECONDS=8; }
wanted quality && { fresh; try quality 'picture quality: high, chosen on the test page|first picture drawn' FAKE_SIZE=640x360 FAKE_BUTTONS='0-0.8:L1+R1,1.5-1.8:RIGHT,2.5-2.8:CROSS' FAKE_SECONDS=25; }
wanted late && { fresh; rm -r data; try late 'controller: connected|/data is there now' FAKE_SIZE=640x360 FAKE_PAD_AT=3 FAKE_DATA_AT=4 FAKE_SECONDS=12; }
wanted noegl && { fresh; try noegl 'FAILED after|plain page shown|closed normally' FAKE_BREAK=egl FAKE_BUTTONS=2:CROSS FAKE_SECONDS=8; }
wanted nocontext && { fresh; try nocontext 'eglCreateContext failed|plain page shown|closed normally' FAKE_BREAK=context FAKE_BUTTONS=2:CROSS FAKE_SECONDS=8; }
wanted crash && { fresh; try crash '*** CRASH: bad address|during step 8: OpenGL context|code:' FAKE_BREAK=crash FAKE_SECONDS=5
  try aftercrash 'did NOT finish loading|CRASHED|plain picture|plain page shown|Opened because the last start stopped at step 8|test page closed' FAKE_BUTTONS='1.5:CROSS,3-3.3:OPTIONS,5:CROSS' FAKE_SHOTS=0.8,2.5,4 FAKE_SECONDS=7; }
wanted latecrash && { fresh; try latecrash 'start-up finished|*** CRASH: bad address' FAKE_BREAK=latecrash FAKE_SIZE=640x360 FAKE_SECONDS=25
  try afterlatecrash 'loaded fully|CRASHED|loading finished' FAKE_BUTTONS=3:CROSS FAKE_SHOTS=1.5 FAKE_SECONDS=6; }
wanted plaincrash && { fresh; try nocontext2 'eglCreateContext failed|plain page opened|*** CRASH: bad address' FAKE_BREAK='context plaincrash' FAKE_SECONDS=6
  try afterplaincrash 'did NOT finish loading|plain page left out, because|headlights-before.log|test page opened' FAKE_BREAK=plaincrash FAKE_BUTTONS=4:CROSS FAKE_SECONDS=6; }
wanted small && { fresh; try small 'pictures no larger than 1024|half size|first picture drawn' FAKE_RAM=3 FAKE_SIZE=640x360 FAKE_SECONDS=6; }
wanted pictures && { fresh; try pictures 'resource-allocate-failed|out of picture memory|smaller pictures by itself|closed normally' FAKE_BREAK=pictures FAKE_BUTTONS=9:CROSS FAKE_SHOTS=5 FAKE_SECONDS=20
  try afterpictures 'pictures no larger than 1024, because an earlier start ran out of memory|first picture drawn' FAKE_SIZE=640x360 FAKE_SECONDS=6
  try stillsmaller 'pictures no larger than 1024, because an earlier start ran out of memory|loading finished' FAKE_SIZE=640x360 FAKE_BUTTONS=2-2.3:CROSS FAKE_SECONDS=8; }
wanted light && { fresh; before 'step 13 of 14: loading the game' 'start-up finished' 'too slow: only 19 pictures a second'
  try light 'because the full one was too slow|picture quality: light|phone renderer ready|first picture drawn' FAKE_SIZE=640x360 FAKE_SECONDS=8 FAKE_SHOTS=7
  try stilllight 'loaded fully|picture quality: light|phone renderer ready' FAKE_SIZE=640x360 FAKE_SECONDS=4
  fresh; before 'picture quality: light' 'step 13 of 14: loading the game' '*** CRASH: bad address'; try lightfails 'because the light one did not work|picture quality: normal|Another picture quality is chosen now' FAKE_BUTTONS=4:CROSS FAKE_SHOTS=3 FAKE_SECONDS=5; }
wanted plainpage && { fresh; before 'picture quality: normal' 'step 13 of 14: loading the game' 'start-up finished'; try plainpage 'plain page asked for|plain page shown|picture quality: light, because nothing was to be seen|phone renderer ready' FAKE_BUTTONS='0-1:L2+R2,2-2.3:CROSS' FAKE_SHOTS=1.5 FAKE_SIZE=640x360 FAKE_SECONDS=5; }
wanted black && { fresh; before 'step 13 of 14: loading the game' 'start-up finished' 'too slow: only 19 pictures a second'      # the light picture, because only a window of full size is looked at
  try black 'a look at the picture|completely black' FAKE_BREAK=black FAKE_SPEED=1 DF_PICTURES=512 FAKE_BUTTONS=80:CROSS FAKE_SHOTS=75 FAKE_SECONDS=85
  try afterblack 'because the light one did not work|picture quality: normal|Another picture quality is chosen now' FAKE_BUTTONS=4:CROSS FAKE_SHOTS=3 FAKE_SECONDS=5; }
wanted hang && { fresh; try hang 'is taking very long' FAKE_BREAK=hang FAKE_SECONDS=20; }
wanted nofile && { fresh; rm -r data download0; try nofile 'MESSAGE ON THE TV (3120): Headlights: graphics library (EGL)|MESSAGE ON THE TV (3120): Headlights: sound' FAKE_SIZE=640x360 FAKE_SECONDS=6; }
wanted halfcopied && { fresh; rm app0; mkdir -p app0/assets; ln -s "$demo"/dist/ps5/PPSA99280/assets/* app0/assets/; rm app0/assets/files.list; { cat "$demo/dist/ps5/PPSA99280/assets/files.list"; echo '12345 assets/characters/not_copied.dfm'; } > app0/assets/files.list
  try halfcopied 'missing: assets/characters/not_copied.dfm|FAILED after|FATAL|loading finished' FAKE_BUTTONS=3:CROSS FAKE_SHOTS=1.5 FAKE_SECONDS=8; rm -r app0; }
wanted textfiles && { fresh; rm app0; mkdir -p app0/assets; ln -s "$demo"/dist/ps5/PPSA99280/assets/* app0/assets/; rm app0/assets/files.list; { cat "$demo/dist/ps5/PPSA99280/assets/files.list"; echo '12345 assets/refused.txt'; } > app0/assets/files.list
  try textfiles 'missing: assets/refused.txt|Transfer type > Binary' FAKE_BUTTONS=3:CROSS FAKE_SHOTS=1.5 FAKE_SECONDS=6; rm -r app0; }
wanted nosound && { fresh; try nosound 'the game will be silent|first picture drawn' FAKE_BREAK=sound FAKE_SIZE=640x360 FAKE_SECONDS=8; }
wanted secondport && { fresh; try secondport 'opening the output for the system user failed|48 kHz stereo' FAKE_BREAK=port FAKE_SIZE=640x360 FAKE_SECONDS=4; }
wanted nomemory && { fresh; try nomemory '512 MB for the game|first picture drawn' FAKE_BREAK=memory FAKE_SIZE=640x360 FAKE_SECONDS=8; }
wanted nopad && { fresh; try nopad 'the controller service did not start|first picture drawn' FAKE_BREAK=pad FAKE_SIZE=640x360 FAKE_SECONDS=8; }
wanted swapfails && { fresh; try swapfails "The PS5 stopped showing the game's pictures|plain page shown|cannot go on without a picture|closed normally" FAKE_BREAK=swap FAKE_SIZE=640x360 FAKE_BUTTONS=16:CROSS FAKE_SECONDS=25; }
wanted nothing && { fresh; try nothing 'FAILED after|plain screen: opening the TV output failed|plain page: not possible|MESSAGE ON THE TV' FAKE_BREAK='egl video' FAKE_BUTTONS=6:CROSS FAKE_SECONDS=8; }
(( bad )) && echo "$bad failed" || echo "all as expected"; exit $(( bad > 0 ))
