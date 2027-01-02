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

import numpy as np

from build import CLIPS as STORY, OUT
from motion import ease
from styles import beast, common, striker
from styles.kit import close

WHO = "everett nathan jonathan billy raul boone truck tizon thicket chupa sabine lechuza jack pumpjack marfa".split()
FIGHTERS = {who: importlib.import_module("styles." + who) for who in WHO}  # each module makes that fighter's own clips
FRIENDS = "everett nathan jonathan billy raul".split()
BEASTS = "tizon thicket chupa sabine lechuza jack pumpjack marfa".split()
THICK = "tizon thicket chupa sabine lechuza jack pumpjack".split()  # a hump, a long face, or a lot of him
SPARE = ("hook", "overhand", "upper", "body_l", "body_r", "low_kick", "body_kick", "high_kick")  # Boone's blows lie in vs/, for everybody who has none of his own
OWN = {"stance": (True, 30), "walk": (True, 30), "taunt": (False, 30), "win": (False, 30), "sig": (False, 60)}


def his_own(who, clip):
    """The function in his module that makes this clip, if he has one."""
    make = getattr(FIGHTERS[who], clip, None)
    return make if getattr(make, "__module__", "") == "styles." + who else None


def encore(his):
    """The winner stands in front on the last screen for as long as somebody reads it. So he does not freeze in his last pose:
    he holds it, breathing and looking round (holding() in his module, if he has something of his own to do there), goes back
    to how he began, one foot after the other, and starts again."""
    m = his.win()
    end, hold, back = m.seconds, 2.6, 0.9
    m = m.pick([*range(m.n), *[m.n - 1] * round((hold + back) * m.fps)])
    begin, t = m.pick([0] * m.n), m.t - end
    here, there = m.feet(), begin.feet()
    m.mix(begin, ease((t - hold) / back))
    w = ease(t / 0.6) * (1 - ease((t - hold + 0.4) / 0.5))
    a = 2 * np.pi * t / 1.3  # one breath
    m.move(0.016 * w * np.sin(a / 2), 0.006 * w * np.sin(a)).torso(nod=-2.0 * w * np.sin(a), tilt=1.5 * w * np.sin(a / 2 + 0.5), turn=3 * w * np.sin(a / 2 - 0.4), eyes=0.6)
    m.bend("Head", turn=9 * w * np.sin(a / 2 - 0.8))
    if hasattr(his, "holding"):
        his.holding(m, t, w)
    for s, late in (("L", 0.0), ("R", 0.45)):
        step = np.clip((t - hold - late * back) / (0.55 * back), 0, 1)
        here[s] = here[s].mix(there[s], ease(step))
        here[s].lift = here[s].lift + 0.05 * his.home.k * np.sin(np.pi * step)
    return close(m.set_feet(here))


# clip: (is it a loop, pictures a second, how to make it)
CLIPS = {
    **{f"vs/{clip}": (False, 60, getattr(FIGHTERS["boone"], clip)) for clip in SPARE},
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
    **{f"{who}/win": (True, 30, partial(encore, his)) for who, his in FIGHTERS.items() if who not in ("boone", "truck")},
    # the fighters of striker.py: everything they do is a recorded man's, set into their own stance
    **{f"{who}/{clip}": (*how, his_own(who, clip) or partial(striker.make, his.me, clip)) for who, his in FIGHTERS.items() if hasattr(his, "me") for clip, how in striker.MOVES.items()},
    # Boone and Truck keep the clips of the story (build.py); what they have from striker.py beside them
    **{f"{who}/{clip}": (*how, his_own(who, clip)) for who in ("boone", "truck") for clip, how in striker.MOVES.items() if clip not in OWN and his_own(who, clip) and f"{who}/{clip}" not in STORY and not (who == "boone" and clip in SPARE)},
    # the creatures throw and take the common blows in their own posture, except where they have something better
    **{f"{who}/{clip}": (*how, his_own(who, clip) or partial(beast.make, his.way, clip)) for who, his in FIGHTERS.items() if hasattr(his, "way") for clip, how in beast.MOVES.items() if clip not in his.way.leave},
    # everybody gets up into his own stance; and the thick ones also fall and lie in their own way, or half of them would be under the ground
    **{f"{who}/{clip}": (*how, partial(beast.down, his.way, clip)) for who, his in FIGHTERS.items() if hasattr(his, "way") for clip, how in beast.DOWN.items() if who in THICK or clip.startswith("rise")},
    **{f"raul/{clip}": (*how, partial(beast.down, beast.Way(FIGHTERS["raul"].me, FIGHTERS["raul"].me), clip)) for clip, how in beast.DOWN.items()},  # and so does Raul
    **{f"raul/sig_{side}": (False, 60, getattr(FIGHTERS["raul"], f"sig_{side}")) for side in "bt"},  # his bump, for the two of them, on Boone's body and on Truck's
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
        who, what = clip.split("/")
        if who in FRIENDS and what != "sig_t":
            striker.collarbones(m, hold=what in striker.TIMES)
        if who in (*FRIENDS, "boone", "truck", "vs") and not what.startswith(("rise", "sig", "fall", "lie")):
            m.natural(kicks=what.endswith("kick"))  # no joint of a man goes further than one does
        if who in FRIENDS and what in ("taunt", "win"):
            m.calm_wrists(twist=88, bend=75, wrap=loops)
        if not getattr(m, "touching", False) and not os.environ.get("DF_DRAFT"):
            m.off_body(wrap=loops)
        if who in BEASTS and clip not in ("jack/sig", "thicket/sig_b"):  # he comes down on his hands there; and that one is the man he throws
            m.calm_wrists(bend=150 if who == "lechuza" else 100, wrap=loops)  # her hands are the ends of folded wings
        m.save(path, fps, loops)
        kind, events = "loop" if loops else "    ", " ".join(f"{e}@{t:.3f}" for t, e in m.events)
        print(f"{clip:26s} {m.seconds:5.2f} s {kind} {events}  ({time.time() - start:.1f} s to make)", flush=True)
    print(listing(), "clips listed", "FAILED: " + ", ".join(failed) if failed else "")
    return bool(failed)


if __name__ == "__main__":
    sys.exit(build(sys.argv[1:]))
