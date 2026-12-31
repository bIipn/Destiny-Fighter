#!/usr/bin/env python3
"""Measures the finished clips: feet that slide or sink, loops that pop, joints that jerk.

    python3 check.py [words]      only clips whose path contains one of these words

The clips in pair/ have a check of their own, in tools/grapple.

slide   how fast a standing foot drifts, average and worst, in metres a second (aim: under 0.05 on average)
low     the deepest any skin goes below the ground, in millimetres (aim: under 10)
pop     how far a loop's last frame is from its first (mm), and how much speed jumps there compared with its normal change
"""

import os
import sys
from motion import B, LEG, N, Clip, Motion, fk, np, qrot, skin
from sources import CHARACTERS, DEMO, rig

OUT = os.environ.get("DF_ANIM_OUT", os.path.join(DEMO, "assets", "anim"))
CAST = ("truck", "lonnie", "strother", "wyatt", "ofelia")  # the people of scene/ with a body of their own


def body_for(name):
    """Whose body a clip is measured on: the fighter's whose folder it lies in, or Boone's."""
    folder = name.split("/")[0]
    if os.path.exists(os.path.join(CHARACTERS, folder + ".dfm")):
        return folder
    return next((who for who in CAST if who in name), "boone")


def measure(path, who, step=6):
    r = rig(who)
    c = Clip.load(path)
    m = Motion(r, c.fps, c.hip * r.H, c.rot, c.root)
    P, Q = fk(r.mesh, c.hip, c.rot, c.root)
    low = m.lowest()
    slides = []
    for s in "LR":
        foot, toe = LEG[s][2:]
        sole = np.concatenate([p for b, p in r.sole[s] if b == foot])
        ahead = qrot(r.Q[foot], sole) @ (r.P[toe] - r.P[foot])
        heel = P[:, foot] + qrot(Q[:, foot], np.broadcast_to(sole[np.argmin(ahead)], (m.n, 3)))
        speed = [
            np.linalg.norm(np.diff(p[:, [0, 2]], axis=0), axis=1) * c.fps for p in (P[:, toe], heel)
        ]  # it may roll over its heel or turn on its ball
        down = (low[s][1:] < 0.012) & (low[s][:-1] < 0.012)
        slides.append(np.minimum(*speed)[down])
    slide = np.concatenate(slides)
    body = m._skin_of(range(N))  # without a tail or a chain: those swing by themselves
    depth = min(skin(body, P, Q, i)[:, 1].min() for i in list(range(0, m.n, step)) + [m.n - 1])
    out = dict(
        slide=slide.mean() if len(slide) else 0,
        worst=np.percentile(slide, 98) if len(slide) else 0,
        down=len(slide) / max(1, 2 * (m.n - 1)),
        depth=-depth * 1000,
        seconds=c.seconds,
        loop=c.loop,
        events=c.events,
    )
    if c.loop and m.n > 4:
        body = [B[b] for b in ("Pelvis", "Head", "L Hand", "R Hand", "L Forearm", "R Forearm", "L Foot", "R Foot")]
        p, _ = m.world()
        p = p[:, body]
        v = np.diff(p, axis=0) * c.fps
        out["gap"] = np.linalg.norm(p[-1] - p[0], axis=-1).max() * 1000
        out["jump"] = np.linalg.norm(v[0] - v[-1], axis=-1).max() / max(
            np.percentile(np.linalg.norm(np.diff(v, axis=0), axis=-1).max(1), 95), 0.02
        )
    return out


if __name__ == "__main__":
    words = sys.argv[1:]
    bad = 0
    print(f"{'clip':28s}  sec   slide avg/worst  on ground   low mm   pop mm  jump")
    for d, _, files in sorted(os.walk(OUT)):
        for f in sorted(files):
            name = os.path.relpath(os.path.join(d, f), OUT)[:-4]
            if not f.endswith(".dfa") or name.startswith("pair/") or (words and not any(w in name for w in words)):
                continue
            m = measure(os.path.join(d, f), body_for(name))
            flags = []
            if m["slide"] > 0.05:
                flags.append("SLIDES")
            if m["depth"] > 10:
                flags.append("SINKS")
            if m.get("gap", 0) > 2 or m.get("jump", 0) > 2:
                flags.append("POPS")
            bad += bool(flags)
            feet = f"{m['slide']:5.3f} / {m['worst']:5.3f}   {m['down'] * 100:5.0f} %   {m['depth']:6.1f}"
            seam = f"{m['gap']:6.1f}  {m['jump']:5.1f}" if "gap" in m else " " * 13
            events = " ".join(f"{e}@{t:.2f}" for t, e in m["events"])
            print(f"{name:28s} {m['seconds']:5.2f}   {feet}  {seam}", events, " ".join(flags))
    print(bad, "clips to look at")
