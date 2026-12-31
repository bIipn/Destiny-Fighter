#!/usr/bin/env python3
"""Builds the clips of Versus: the common set in assets/anim/vs/ and every fighter's own folder.

    python3 versus.py                   everything, and clips.txt
    python3 versus.py vs/hook tizon     only clips whose folder or name begins like this
    DF_DRAFT=1 python3 versus.py ...    a quick look: arms are not kept out of the body

The table below is the whole list. The clips of the story (boone, truck, scene, crowd) come from build.py.
"""

import importlib
import os
import sys
import time
import traceback
from functools import partial

from build import OUT
from styles import beast, common

WHO = "everett nathan jonathan billy boone truck tizon thicket chupa sabine lechuza jack pumpjack marfa".split()
FIGHTERS = {who: importlib.import_module("styles." + who) for who in WHO}  # each module makes that fighter's own clips
OWN = {"stance": (True, 30), "walk": (True, 30), "taunt": (False, 30), "win": (False, 30), "sig": (False, 60)}


def his_own(who, clip):
    """The function in his module that makes this clip, if he has one."""
    make = getattr(FIGHTERS[who], clip, None)
    return make if getattr(make, "__module__", "") == "styles." + who else None


# clip: (is it a loop, pictures a second, how to make it)
CLIPS = {
    "vs/hook": (False, 60, common.hook),
    "vs/overhand": (False, 60, common.overhand),
    "vs/upper": (False, 60, common.upper),
    "vs/body_l": (False, 60, common.body_l),
    "vs/body_r": (False, 60, common.body_r),
    "vs/low_kick": (False, 60, common.low_kick),
    "vs/body_kick": (False, 60, common.body_kick),
    "vs/high_kick": (False, 60, common.high_kick),
    "vs/hit_leg": (False, 60, common.hit_leg),
    "vs/fall_back": (False, 60, common.fall_back),
    "vs/fall_front": (False, 60, common.fall_front),
    "vs/lie_back": (True, 30, common.lie_back),
    "vs/lie_front": (True, 30, common.lie_front),
    "vs/rise_back": (False, 60, common.rise_back),
    "vs/rise_front": (False, 60, common.rise_front),
    "vs/win_1": (False, 30, common.win_1),
    "vs/win_2": (False, 30, common.win_2),
    "vs/win_3": (False, 30, common.win_3),
    "vs/win_4": (False, 30, common.win_4),
    **{f"{who}/{clip}": (*how, his_own(who, clip)) for who in WHO for clip, how in OWN.items() if his_own(who, clip)},
    # the creatures throw and take the common blows in their own posture, except where they have something better
    **{f"{who}/{clip}": (*how, his_own(who, clip) or partial(beast.make, his.way, clip)) for who, his in FIGHTERS.items() if hasattr(his, "way") for clip, how in beast.MOVES.items() if clip not in his.way.leave},
}


def listing():
    """clips.txt is simply what is there."""
    names = sorted(os.path.relpath(os.path.join(d, f), OUT) for d, _, fs in os.walk(OUT) for f in fs if f.endswith(".dfa"))
    with open(os.path.join(OUT, "clips.txt.tmp"), "w") as f:
        f.write("\n".join(names) + "\n")
    os.replace(os.path.join(OUT, "clips.txt.tmp"), os.path.join(OUT, "clips.txt"))
    return len(names)


def build(words):
    failed = []
    for clip, (loops, fps, make) in CLIPS.items():
        if words and not any("/" + w in "/" + clip for w in words):
            continue
        start = time.time()
        path = os.path.join(OUT, clip + ".dfa")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        try:
            m = make()
        except Exception:
            traceback.print_exc()
            failed.append(clip)
            continue  # keep the old file and carry on with the rest
        if not getattr(m, "touching", False) and not os.environ.get("DF_DRAFT"):
            m.off_body(wrap=loops)
        m.save(path, fps, loops)
        kind, events = "loop" if loops else "    ", " ".join(f"{e}@{t:.3f}" for t, e in m.events)
        print(f"{clip:26s} {m.seconds:5.2f} s {kind} {events}  ({time.time() - start:.1f} s to make)", flush=True)
    print(listing(), "clips listed", "FAILED: " + ", ".join(failed) if failed else "")
    return bool(failed)


if __name__ == "__main__":
    sys.exit(build(sys.argv[1:]))
