#!/usr/bin/env python3
"""Finds the places in the recorded takes that are worth using, seen on the body of the fighter who will use them.

    python3 find.py blows nathan 13_17 15_13      every punch: in which second the fist is out, where it flies, how the man stands
    python3 find.py slips nathan 13_18 77_09      the head leaves the line and comes back, the hands stay up, the feet stay where they are
    python3 find.py stand nathan 13_17 14_02      a moment for guard=, and quiet seconds for waiting()

An m behind a take means mirrored: this man stands with his right foot in front. Write it into the fighter's file the same way:
def jab(): return blow(me, "jab", "15_13", 13.37, "m"). Good boxers are in 13_17, 13_18, 14_01, 14_02, 14_03, 15_13 and 17_10.
"""

import sys

import numpy as np

from motion import ARM, B, LEG, blur, unit
from sources import take

SHOWN = 12  # so many lines of each kind


class Seen:
    """A take on his body: where his head, his hips, his fists and the balls of his feet are, and which way he looks."""

    def __init__(self, name, mirror, who, fps):
        m = take("cmu/" + name, who, fps=fps)
        m = m.mirror() if mirror else m
        P, Q = m.world()
        face = m._face(Q, B["Head"])
        yaw = blur(np.unwrap(np.arctan2(face[:, 0], face[:, 2])), fps // 4)
        self.left, self.ahead = np.stack([np.cos(yaw), 0 * yaw, -np.sin(yaw)], -1), np.stack([np.sin(yaw), 0 * yaw, np.cos(yaw)], -1)
        self.name, self.n, self.fps, self.P = name + (" m" if mirror else ""), m.n, fps, P
        self.chin, self.hips = m.on_head((0, -0.02, 0.10)), P[:, B["Pelvis"]]
        self.fist = {s: P[:, [B[f"{s} Finger{i}"] for i in "1234"]].mean(1) for s in "LR"}
        self.ball = {s: P[:, LEG[s][3]] for s in "LR"}
        self.up, self.tall = m.rig.P[B["Pelvis"], 1], m.rig.P[B["Head"], 1] * 1.13
        self.gap = {s: np.linalg.norm(self.fist[s] - self.chin, axis=1) for s in "LR"}

    def stance(self, i):
        """From foot to foot, front to back and sideways, in parts of his height."""
        d = self.ball["L"][i] - self.ball["R"][i]
        return d @ self.ahead[i] / self.tall, d @ self.left[i] / self.tall

    def wander(self, a, b):
        return max(np.ptp(self.ball[s][a:b, [0, 2]], axis=0).max() for s in "LR")


def blows(t):
    for s, o in ("LR", "RL"):
        v = np.linalg.norm(np.gradient(blur(t.fist[s] - t.hips, 1), axis=0), axis=1) * t.fps
        shoulder, elbow, wrist = (t.P[:, ARM[s][k]] for k in (1, 2, 3))
        for i in range(40, t.n - 40):
            if v[i] < 4.5 or v[i] < v[i - 12:i + 18].max():
                continue
            slow = np.flatnonzero(v[i:i + 12] < 0.35 * v[i])
            j = i + (slow[0] if len(slow) else 8)  # the fist is out: it has lost most of its speed
            fly = unit(t.fist[s][i] - t.fist[s][i - 6])
            x, y, z = fly @ t.left[j], fly[1], fly @ t.ahead[j]
            arm = np.degrees(np.arccos(np.clip(unit(shoulder[j] - elbow[j]) @ unit(wrist[j] - elbow[j]), -1, 1)))
            long, wide = t.stance(j)
            reach, high = (t.fist[s][j] - t.chin[j]) @ t.ahead[j], t.fist[s][j, 1] / t.tall
            if long < 0.06 or reach < 0.05:
                continue
            kind = "from below" if y > 0.55 else "to the body" if high < 0.72 else "straight" if z > 0.8 and arm > 130 else "round" if abs(x) > 0.5 else "others"
            yield (f"{kind}, {'left' if s == 'L' else 'right'}", -v[i], f"{t.name:8s} {j / t.fps:7.2f}   {v[i]:4.1f} m/s   flies left {x:5.2f} up {y:5.2f} ahead {z:5.2f}   arm {arm:3.0f}   high {high:.2f}   "
                   f"the other fist {t.gap[o][j] * 100:2.0f} cm from the chin   feet {long:.2f} {wide:.2f}   hips {t.hips[j, 1] / t.up:.2f}")


def slips(t):
    i, far = 20, 36 * t.fps // 60
    while i < t.n - far:
        way = t.chin[i:i + far] - t.chin[i]
        side, back = way @ t.left[i], way @ t.ahead[i]
        first = slice(0, 20 * t.fps // 60)
        k = int(np.argmax(np.maximum(np.abs(side[first]), np.maximum(-way[first, 1], -back[first]))))
        off, hands = max(abs(side[k]), -way[k, 1], -back[k]), max(t.gap[s][i:i + far].max() for s in "LR")
        home = k + int(np.argmin(np.linalg.norm(way[k:], axis=1)))
        if t.stance(i)[0] > 0.06 and off > 0.11 and hands < 0.45 and t.wander(i, i + far) < 0.12 and np.linalg.norm(way[home]) < 0.10:
            kind = "down" if -way[k, 1] == off else "back" if -back[k] == off else "to his left" if side[k] > 0 else "to his right"
            yield kind, -off, f"{t.name:8s} {i / t.fps:6.2f} {(i + k) / t.fps:6.2f} {(i + home) / t.fps:6.2f}   left {side[k] * 100:4.0f} up {way[k, 1] * 100:4.0f} ahead {back[k] * 100:4.0f} cm   hands within {hands * 100:2.0f} cm of the chin"
            i += 20
        i += 3


def stand(t):
    for kind, seconds, near, room in (("guard: a moment with both hands up", 0.4, 0.34, 0.06), ("waiting: seconds in which he only lives", 2.5, 0.60, 0.45)):
        n, last = int(seconds * t.fps), -t.n
        for i in range(0, t.n - n, t.fps // 6):
            hands, feet = max(t.gap[s][i:i + n].max() for s in "LR"), t.wander(i, i + n)
            long, wide = t.stance(i + n // 2)
            if hands < near and long > 0.06 and feet < room and i > last + 1.5 * n:
                last = i
                yield kind, feet + 0.3 * hands, (f"{t.name:8s} {i / t.fps:6.2f} {(i + n) / t.fps:6.2f}   feet wander {feet * 100:3.0f} cm   hands within {hands * 100:2.0f} cm of the chin   feet {long:.2f} {wide:.2f}   "
                                                 f"hips {t.hips[i:i + n, 1].mean() / t.up:.2f}")


if __name__ == "__main__":
    if len(sys.argv) < 4 or sys.argv[1] not in ("blows", "slips", "stand"):
        sys.exit(__doc__)
    what, who, names = globals()[sys.argv[1]], sys.argv[2], sys.argv[3:]
    found = {}
    for name in names:
        for mirror in (False, True):
            for kind, rank, line in what(Seen(name, mirror, who, 120 if what is blows else 60)):
                found.setdefault(kind, []).append((rank, line))
    for kind in sorted(found):
        print(f"{kind}: {len(found[kind])}")
        for _, line in sorted(found[kind])[:SHOWN]:
            print("   " + line)
