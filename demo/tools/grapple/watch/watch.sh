#!/bin/bash
# watch.sh <folder> [arguments]: builds the game once more in that folder, with a watcher in it, and plays a fight without drawing it. In every picture in which two hold each other it looks for
# what bodies cannot do: jumps, feet that slide, hands that hold air, arms, legs and heads in the other one or in the ground, and somebody who stands still for too long. Examples:
#   watch.sh /tmp/w --from fight --bot good --seed 1                                     the story (bots: good, average, bad, shoots)
#   watch.sh /tmp/w --from match --fighters billy,tizon --bot average --seed 3           Versus
# With --tied 0.5 --tiedfrom 40 --seconds 70 --stills DIR it makes pictures instead, every half second while they hold each other: from the player's camera and from both sides.
set -e
here=$(cd "$(dirname "$0")" && pwd); demo=$(cd "$here/../../.." && pwd); to=$1; shift; mkdir -p "$to/tree" "$to/none"
cd "$to/tree"; rm -rf src; cp -r "$demo/src" "$demo/CMakeLists.txt" .; for d in assets platform shaders tests third_party tools; do [ -e $d ] || ln -s "$demo/$d" $d; done
cp "$here/holdwatch.inl" src/game/; patch -s -p1 < "$here/watch.patch"
[ -f build/build.ninja ] || cmake -G Ninja -S . -B build > /dev/null; ninja -C build -j${JOBS:-2} headlights | tail -1
export DF_ASSETS="$demo/assets/" DF_PICTURES=${DF_PICTURES:-512}
was=; for a in "$@"; do if [ "$was" = --stills ]; then mkdir -p "$a"; fi; was=$a; done
case " $* " in *" --stills "*) exec nice ./build/headlights --lite --warm 1 --crowd 6 --size 640x360 --skip "$@";; esac
exec nice ./build/headlights --lite --warm 1 --crowd 2 --size 320x150 --stills "$to/none" --at ${END:-400} --seconds ${END:-400} --skip --log --watch "$@"
