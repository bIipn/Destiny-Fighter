#!/usr/bin/env python3
"""Looks at a fighter's moves the way a coach does, in numbers.

    python3 form.py everett nathan            all their moves, one line each
    python3 form.py everett/jab               one of them
    DF_ANIM_OUT=<folder> python3 form.py ...  clips that lie somewhere else
    python3 form.py --words                   what every number means

A number outside of what a good fighter does is marked with < or > and the limit it breaks. Lengths are in centimetres, angles
in degrees, speeds in metres a second. The limits are a coach's, widened where recorded boxers showed that they were too narrow.
"""

import os
import sys

import numpy as np

from motion import ARM, B, DEG, FINGERS_OF, LEG, NUM_BONES, Clip, Motion, fk, qrot, unit
from sources import DEMO, rig

OUT = os.environ.get("DF_ANIM_OUT", os.path.join(DEMO, "assets", "anim"))
ORDER = """stance stance_tired guard guard_hit walk step_f step_b step_l step_r jab right hook overhand upper body_l body_r low_kick body_kick high_kick
slip_l slip_r slip_b hit_l hit_r hit_f hit_heavy_l hit_heavy_r hit_body hit_leg shoved stagger""".split()
HAND = dict(jab="L", right="R", hook="L", overhand="R", upper="R", body_l="L", body_r="R")
KNUCKLES = {s: [B[f"{s} Finger{i}{j}"] for i in "1234" for j in ("", "1")] for s in "LR"}
WORDS = """hips       how high his hips are, in percent of his hips when he stands upright
lean       how far his back leans toward the other man; side: toward his left
long wide  from foot to foot, front to back and sideways, in percent of his height
rear lead  the rear fist: how far its skin is from the jaw. The lead fist: how far in front of the chin; up: how far above the chin
arm        the elbow at the hit (180 is straight); bow: how far the fist strays from the straight way; off: the other fist from his own jaw
wrist      how far the first two knuckles are off the line of the forearm at the hit; fast: the fist's best speed just before it; high: height of the knuckles; far: how far out they are
heel foot  the rear heel, how far it is up at the hit, and how far that foot has turned in on its ball
pelvis chest  how far they have turned into the blow; order: by how many thousandths of a second the hips lead the shoulders, or the shoulders the fist, whichever is less
across     in a hook: how far his forearm lies across his front when it lands (0: it points at the other man, and it is a slap); aside: the same for the way the fist flies
elbow      its height above the shoulder; dip: how far the knees give before the blow goes up; drop: how much lower he is at the hit
stand      how far the standing foot has turned out at the hit; knee: the kicking one; hip: how much higher that side of it is
head       how far it is off the line (or back) when the blow would arrive; eyes: how far they leave the other man
neck       how far the head gives against the chest; first: by how many thousandths the head is ahead of the chest
knees      how much more they bend; over: how far the hips get away from the middle of his feet
go bob near  the way of one step; how much the head goes up and down; the nearest the feet come, in percent of his stance
slide      the furthest a foot creeps while it stands; deep: a hand or forearm inside the rest of him; snap: the fastest elbow, degrees a second / 100
in out     how far the worst joint is from his stance when the move begins and when it ends"""

# what is good: for each move, number: (least, most)
STANDS = dict(hips=(87, 95), lean=(4, 16), side=(-8, 8), long=(22, 31), wide=(11, 19), rear=(0, 10), lead=(13, 32), up=(-3, 14))
ALL = dict(slide=(0, 1.5), deep=(0, 1.5), snap=(0, 22))
ENDS = {"in": (0, 3), "out": (0, 4)}
BLOW = dict(wrist=(0, 15), off=(0, 12), fast=(5.5, 14), order=(-9, 200), **ENDS)
WANT = {
    "stance": STANDS, "stance_tired": dict(hips=(82, 95), lean=(4, 28), rear=(0, 22)), "guard": dict(STANDS, rear=(0, 7), lead=(3, 22)), "guard_hit": ENDS,
    "walk": dict(near=(60, 400), bob=(0, 5), rear=(0, 14)),
    **{f"step_{d}": dict(go=(28, 52), bob=(0, 3), near=(70, 200), rear=(0, 12), **ENDS) for d in "fblr"},
    "jab": dict(BLOW, arm=(163, 180), bow=(0, 7)), "right": dict(BLOW, arm=(160, 180), bow=(0, 8), heel=(15, 75), foot=(25, 75), pelvis=(30, 65), chest=(45, 95)),
    "hook": dict(BLOW, arm=(75, 125), across=(40, 100), aside=(50, 130), elbow=(-12, 8), pelvis=(20, 80), chest=(30, 110)), "overhand": dict(BLOW, arm=(115, 180), heel=(10, 75), pelvis=(25, 70), chest=(40, 100)),
    "upper": dict(BLOW, arm=(60, 125), dip=(2, 20), pelvis=(20, 65), chest=(30, 95)),
    "body_l": dict(BLOW, arm=(75, 125), across=(25, 100), aside=(40, 130), drop=(4, 25), pelvis=(10, 80)), "body_r": dict(BLOW, arm=(75, 180), across=(25, 100), aside=(40, 130), drop=(4, 25), pelvis=(20, 75)),
    **{k: dict(stand=(30, 120), knee=(115, 180), hip=(0, 40), pelvis=(40, 130), off=(0, 16), **ENDS) for k in ("low_kick", "body_kick", "high_kick")},
    **{f"slip_{d}": dict(head=(14, 27), eyes=(0, 32), rear=(0, 16), **ENDS) for d in "lrb"},
    **{f"hit_{d}": dict(neck=(8, 70), first=(0, 150), knees=(2, 60), over=(0, 9), **ENDS) for d in ("l", "r", "f", "heavy_l", "heavy_r")},
    "hit_body": dict(knees=(5, 70), over=(0, 10), **ENDS), "hit_leg": dict(knees=(8, 80), over=(0, 12), **ENDS), "shoved": dict(over=(0, 20), **ENDS), "stagger": dict(over=(0, 24), **ENDS),
}
OF = {  # and who is different on purpose
    "everett": dict(stance=dict(hips=(84, 89), lean=(8, 24), lead=(13, 36)), guard=dict(hips=(82, 90), lean=(8, 28)), stance_tired=dict(hips=(78, 90), lean=(8, 34))),
    "nathan": dict(stance=dict(lead=(20, 52), up=(-16, 12))),
}


def angle(a, b):
    return np.arccos(np.clip(np.sum(unit(a) * unit(b), -1), -1, 1)) / DEG


class Look:
    """A clip on his body, and what there is to see in it."""

    def __init__(self, path, who):
        c = Clip.load(path)
        r = self.rig = rig(who)
        m = self.m = Motion(r, c.fps, c.hip * r.H, c.rot, c.root)
        self.P, self.Q = m.world()
        self.far = fk(r.mesh, c.hip, c.rot, c.root)[0]  # with the way he goes
        self.events, self.loop, self.fps, self.tall = {k: t for t, k in reversed(c.events)}, c.loop, c.fps, r.P[B["Head"], 1] * 1.13
        self.chin, self.eye = m.on_head((0, -0.02, 0.10)), m.on_head((0, 0.10, 0.09))
        self.jaw = [self.chin, m.on_head((0.06, 0, 0.05)), m.on_head((-0.06, 0, 0.05))]
        self.fist = {s: self.P[:, KNUCKLES[s]].mean(1) for s in "LR"}
        self.middle = np.mean([self.P[:, LEG[s][k]] for s in "LR" for k in (2, 3)], 0)
        self.feet, self.low = m.feet(), m.lowest()

    def to_jaw(self, s):
        """From the skin of a fist to his jaw."""
        return np.min([np.linalg.norm(self.fist[s] - j, axis=1) for j in self.jaw], 0) * 100 - 4.5

    def yaw(self, bone):
        f = self.m._face(self.Q, B[bone])
        return np.unwrap(np.arctan2(f[:, 0], f[:, 2])) / DEG

    def back(self):
        """How his back leans: toward the other man, and toward his left."""
        v = self.P[:, B["Neck"]] - self.P[:, [B["L Thigh"], B["R Thigh"]]].mean(1)
        return np.arctan2(v[:, 2], v[:, 1]) / DEG, np.arctan2(v[:, 0], v[:, 1]) / DEG

    def bent(self, bones):
        """The angle in an elbow or a knee: 180 is straight."""
        a, b, c = (self.P[:, k] for k in bones)
        return 180 - angle(b - a, c - b)

    def speed(self, p):
        return np.linalg.norm(np.gradient(p, axis=0), axis=-1) * self.fps

    def slide(self):
        """How far a foot creeps while it stands: on its ball or on its heel, whichever holds still. In a loop also across the seam."""
        worst = 0
        for s in "LR":
            foot, toe = LEG[s][2:]
            sole = np.concatenate([p for b, p in self.rig.sole[s] if b == foot])
            ahead = qrot(self.rig.Q[foot], sole) @ (self.rig.P[toe] - self.rig.P[foot])
            heel = self.far[:, foot] + qrot(self.Q[:, foot], np.broadcast_to(sole[np.argmin(ahead)], (self.m.n, 3)))
            down = np.r_[self.low[s] < 0.012, False]
            runs, a = [], None
            for i, d in enumerate(down):
                if d and a is None:
                    a = i
                elif not d and a is not None:
                    runs, a = runs + [(a, i)], None
            for a, b in runs:
                if b - a >= 0.07 * self.fps:
                    worst = max(worst, min(np.hypot(*np.ptp(p[a:b][:, [0, 2]], 0)) for p in (self.far[:, toe], heel)))
        return worst * 100

    def deep(self):
        """How far a hand or a forearm is inside the rest of him, his other arm included."""
        m, worst = self.m, 0
        look = np.arange(0, m.n, max(1, round(self.fps / 30)))
        for s in "LR":
            rest = m._posed(m._skin_of([b for b in range(NUM_BONES) if b not in ARM[s][1:] + FINGERS_OF[s]], 0.035), look)
            for part in (m._skin_of([ARM[s][2]], 0.025), m._skin_of([ARM[s][3]] + FINGERS_OF[s], 0.02)):
                worst = max([worst, *self._stuck(part, rest, look)])
        return worst * 100

    def _stuck(self, part, rest, look):
        for v, at, out in zip(self.m._posed(part, look)[0], *rest):
            near = np.all((at > v.min(0) - 0.16) & (at < v.max(0) + 0.16), axis=1)
            if near.any():
                gap = (v**2).sum(1)[:, None] - 2 * v @ at[near].T + (at[near] ** 2).sum(1)
                j = gap.argmin(1)
                yield np.where(gap.min(1) < 0.16**2, np.sum((at[near][j] - v) * out[near][j], -1), 0).max()


def look(clip, x, home):
    """All the numbers of one move."""
    v, hit, n = {}, x.events.get("hit"), x.m.n
    P, i = x.P, x.m.frame(hit) if hit else 0
    lean, side = x.back()
    hips = P[:, B["Pelvis"], 1]
    knee = {s: x.bent(LEG[s][:3]) for s in "LR"}
    if clip in ("stance", "stance_tired", "guard"):
        ball = {s: P[:, LEG[s][3]] for s in "LR"}
        v["hips"] = hips.mean() / x.rig.P[B["Pelvis"], 1] * 100
        v["lean"], v["side"] = lean.mean(), side.mean()
        v["long"], v["wide"] = ((ball["L"] - ball["R"])[:, k].mean() / x.tall * 100 for k in (2, 0))
        v["rear"] = x.to_jaw("R").mean()
        v["lead"], v["up"] = (((x.fist["L"] - x.chin)[:, k]).mean() * 100 for k in (2, 1))
    if clip in HAND:
        s, o = HAND[clip], "LR"["RL".index(HAND[clip])]
        _, up, el, ha = ARM[s]
        v["arm"] = x.bent(ARM[s][1:])[i]
        way = x.fist[s][: i + 1] - x.fist[s][0]
        d = unit(way[-1])
        v["bow"] = np.linalg.norm(way - np.outer(way @ d, d), axis=1).max() * 100
        v["off"] = x.to_jaw(o)[i]
        v["wrist"] = angle(P[i, ha] - P[i, el], P[i, [B[f"{s} Finger{k}"] for k in "12"]].mean(0) - P[i, ha])
        v["fast"] = x.speed(x.fist[s])[max(0, i - int(0.1 * x.fps)) : i + 1].max()
        v["high"], v["far"] = x.fist[s][i, 1] * 100, x.fist[s][i, 2] * 100
        sign = 1 if s == "R" else -1  # a right turns him to his left
        turn = {b: sign * x.yaw(b) for b in ("Pelvis", "Spine2")}
        start = {b: int(np.argmin(t[: i + 1])) for b, t in turn.items()}
        v["pelvis"], v["chest"] = (turn[b][i] - turn[b][start[b]] for b in ("Pelvis", "Spine2"))
        half = lambda y: np.argmax(y >= y[0] + 0.5 * (y[-1] - y[0])) / x.fps * 1000
        t = [start[b] / x.fps * 1000 + half(turn[b][start[b] : i + 1]) for b in ("Pelvis", "Spine2")] + [half(way @ d)]
        v["order"] = min(t[1] - t[0], t[2] - t[1])
        if clip in ("hook", "body_l") or v["arm"] < 120 and clip == "body_r":  # round blows: the chest carries the fist, so only hips and chest have an order
            v["order"] = t[1] - t[0]
            arm, fly = unit(P[i, ha] - P[i, el]), unit(x.fist[s][i] - x.fist[s][i - 3])
            v["across"], v["aside"] = (np.arctan2(sign * k[0], k[2]) / DEG for k in (arm, fly))
        if s == "R":
            f = x.feet["R"]
            v["heel"], v["foot"] = f.pitch[i], (f.yaw[i] - f.yaw[0]) / DEG
        if clip == "hook":
            v["elbow"] = (P[i, el, 1] - P[i, up, 1]) * 100
        if clip == "upper":
            v["dip"] = (hips[0] - hips[: i + 1].min()) * 100
        if clip.startswith("body"):
            v["drop"] = (hips[0] - hips[i]) * 100
    if clip.endswith("kick"):
        v["stand"] = (x.feet["L"].yaw[i] - x.feet["L"].yaw[0]) / DEG
        v["knee"], v["hip"] = knee["R"][i], (P[i, B["R Thigh"], 1] - P[i, B["L Thigh"], 1]) * 100
        v["pelvis"], v["off"] = x.yaw("Pelvis")[i] - x.yaw("Pelvis")[0], x.to_jaw("L")[i]
        shin = P[i, B["R Calf"]] * 0.28 + P[i, B["R Foot"]] * 0.72
        v["high"], v["far"] = shin[1] * 100, shin[2] * 100
    if clip.startswith("slip"):
        d = (x.eye - x.eye[0]) * 100
        k = slice(x.m.frame(0.05), x.m.frame(0.25) + 1)
        v["head"] = (d[k, 0] * (1 if clip[-1] == "l" else -1) if clip[-1] != "b" else -d[k, 2]).max()
        face = x.m._face(x.Q, B["Head"])
        v["eyes"] = angle(face, face * 0 + [0, 0, 1.0]).max()
        v["rear"] = x.to_jaw("R").max()
    if clip.startswith("hit_"):
        against = angle(x.m._face(x.Q, B["Head"]), x.m._face(x.Q, B["Spine2"]))
        v["neck"] = np.abs(against - against[0]).max()
        t = [np.argmax(x.speed(P[:, B[b]])[: int(0.3 * x.fps)]) / x.fps * 1000 for b in ("Head", "Spine2")]
        v["first"] = t[1] - t[0]
        v["knees"] = max((knee[s][0] - knee[s]).max() for s in "LR")
    if clip.startswith("hit_") or clip in ("shoved", "stagger"):
        d = (P[:, B["Pelvis"]] - x.middle)[:, [0, 2]]
        v["over"] = np.linalg.norm(d - d[0], axis=1).max() * 100
    if clip.startswith("step") or clip == "walk":
        v["go"] = np.hypot(*(x.m.root[-1] - x.m.root[0])[:2]) * 100
        v["bob"] = np.ptp(x.eye[:, 1]) * 100
        gap = lambda l: np.linalg.norm((l.P[:, LEG["L"][3]] - l.P[:, LEG["R"][3]])[:, [0, 2]], axis=1)
        v["near"] = gap(x).min() / gap(home).mean() * 100
        v["rear"] = x.to_jaw("R").max()
    v["slide"], v["deep"] = x.slide(), x.deep()
    v["snap"] = max(np.abs(np.gradient(x.bent(ARM[s][1:]))).max() for s in "LR") * x.fps / 100
    if not x.loop or clip.startswith("step"):
        joints = [b for s in "LR" for b in ARM[s][1:] + LEG[s][1:]] + [B["Head"], B["Pelvis"]]
        ends = lambda k: np.linalg.norm(P[k, joints] - home.P[0, joints], axis=1).max() * 100
        v["in"], v["out"] = ends(0), ends(-1)
    return v


def check(who, clips=None, show=True):
    """A line for each of his moves. Returns how many numbers there are to judge, and how many are good."""
    path = lambda c: os.path.join(OUT, who, c + ".dfa")
    body = "boone" if who == "vs" else who  # the spare set is measured on Boone, from his stance
    home = Look(os.path.join(OUT, body, "stance.dfa"), body)
    good = total = 0
    for clip in clips or ORDER:
        if not os.path.exists(path(clip)):
            if show:
                print(f"{who}/{clip:13s} is missing")
            continue
        v = look(clip, Look(path(clip), body), home)
        want = {**ALL, **WANT.get(clip, {}), **OF.get(who, {}).get(clip, {})}
        bad = {k: ("<", want[k][0]) if v[k] < want[k][0] else (">", want[k][1]) for k in v if k in want and not want[k][0] <= v[k] <= want[k][1]}
        judged = sum(k in want for k in v)
        good, total = good + judged - len(bad), total + judged
        if show:
            say = lambda k: f"{k} {v[k]:.0f}" + ("{}{:g}".format(*bad[k]) if k in bad else "") if abs(v[k]) >= 10 else f"{k} {v[k]:.1f}" + ("{}{:g}".format(*bad[k]) if k in bad else "")
            print(f"{who}/{clip:13s} {judged - len(bad):2d}/{judged:<2d} " + "  ".join(say(k) for k in v), flush=True)
    return good, total


if __name__ == "__main__":
    if "--words" in sys.argv:
        sys.exit(print(WORDS))
    for word in sys.argv[1:] or ["everett", "nathan", "jonathan", "billy"]:
        who, _, clip = word.partition("/")
        good, total = check(who, [c for c in ORDER if c.startswith(clip)] if clip else None)
        print(f"{who}: {good} of {total} numbers are good\n")
