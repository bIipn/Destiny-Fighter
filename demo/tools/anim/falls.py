#!/usr/bin/env python3
"""The knockdowns of Versus, simulated (see physics.py). They are quicker than the knockouts of the story: a man is on his back
and lying still a second and a fifth after the blow.

    python3 falls.py [words]       run them again and store them as takes/<name>.dfa (needs MuJoCo: pip install mujoco)
"""

import sys
from knocks import drop, shaken
from physics import store


def going(legs=0.03, by=0.08, trunk=0.12, arms=0.03):
    """The knees go first, before he knows it; his back and his neck hang on a little longer, his arms do nothing useful."""
    return {
        "all": [(0, 1), (0.02, 0.5), (by, legs + 0.02), (0.4, legs), (3, legs)],
        "neck": [(0, 1), (0.03, 0.35), (0.35, 0.22), (0.7, 0.10), (3, 0.05)],
        "trunk": [(0, 1), (0.06, 0.7), (0.25, trunk), (0.7, trunk * 0.6), (3, 0.04)],
        "arms": [(0, 1), (0.05, 0.4), (0.2, arms), (0.8, arms), (3, 0.01)],
        "wrists": [(0, 1), (0.1, 0.15), (3, 0.06)],
    }


def fall_back():
    """Knocked off his heels: he sits down on nothing, his back follows, his head comes last."""
    return drop("boone", going(), (-14, 6, -30), (4, 0, -92), (0.08, 0.05, 0.10), length=0.09, seconds=1.7)


def fall_front():
    """Out from under himself: onto his knees, and on down onto his chest and his face."""
    return drop("boone", going(0.05, 0.16, 0.22), (-16, 0, 8), (0, 0, 62), (0.06, -0.1, 0.06), length=0.12, seconds=1.9)


def hit_leg():
    """Kicked on the outside of his front thigh: that side of him drops, his shoulders go the way the kick came from, and his arms
    come out to catch him. He is still upright, more or less."""
    e = 0.62
    hips = {
        "x": [(0, 0), (0.12, -0.07), (0.30, -0.05), (e, 0)],
        "y": [(0, 0), (0.07, -0.05), (0.18, -0.17), (0.34, -0.10), (e, 0)],
        "z": [(0, 0), (0.18, -0.05), (0.36, -0.06), (e, 0)],
        "tilt": [(0, 0), (0.12, -13), (0.26, -9), (0.45, 3), (e, 0)],
        "turn": [(0, 0), (0.12, -16), (0.30, -10), (e, 0)],
        "nod": [(0, 0), (0.18, 12), (0.36, 7), (e, 0)],
    }
    blows = [("chest", 0.0, 0.08, (15, 0, 8), (0.05, 0.05, 0))]
    return shaken("boone", e, blows, hips, soft=0.30, neck=0.35, arms=[(0, 1), (0.03, 0.12), (0.22, 0.10), (0.42, 0.9), (e, 1.1)], back=0.6)


FALLS = {"vs_fall_back": fall_back, "vs_fall_front": fall_front, "vs_hit_leg": hit_leg}

if __name__ == "__main__":
    for name, make in FALLS.items():
        if not sys.argv[1:] or any(w in name for w in sys.argv[1:]):
            m = make()
            store(name, m)
            print(f"{name:22s} {m.seconds:4.2f} s", flush=True)
