"""Big Thicket: a piece of the East Texas woods that got up and walked. No fur and no man inside: twisted grey trunks that grew together, a broken stump for a head with a bird's nest in it, two knotholes that do not match, a split for a mouth.
One shoulder is a whole stump with a branch still on it, the other hardly there. Palmetto grows on his back and hips, Spanish moss hangs from his arms in curtains, shelf mushrooms stand in rows, a yellow jessamine has climbed all the way up."""
import os

import cv2
import numpy as np

import anatomy as an
import body as bd
import cover
import faces
import field as fd
import fur
import noise
import parts as pt
import weigh
from noise import mix, near, soft, step

ID = "thicket"; PARTS = ("bark", "wood", "rot")
TILT = fd.turned(6, 0, 0).T; EYE = .0215; SHUT = 3.5
EYES = {"LEye": (.063, .034, .085), "REye": (-.066, -.006, .083)}          # one knothole sits higher than the other
SPINE = {"Pelvis": (0, .90), "Spine": (.95, 1.06), "Spine1": (1.12, 1.27), "Spine2": (1.34, 9)}          # which height of the trunk goes with which bone


def bones():
    b = bd.Body(clav=(0.10, 1.60, 0.0), shoulder=0.255, upper=0.445, fore=0.43, thigh=(0.165, 0, 0), leg=0.335, calf=0.315, neck=(0, 0.105, 0.13), head=(0, 0.085, 0.13), spine=(0.17, 0.22, 0.235), hand=1.5, foot=1.5, fingers=.95)
    b.face(eye=on(b, *EYES["LEye"]), lip=on(b, 0, -.115, .15), cheek=on(b, .085, -.04, .10), brow=on(b, .10, .07, .10), nose=on(b, 0, -.02, .15)); b.P[bd.B["REye"]] = on(b, *EYES["REye"]); return b


def on(b, x, y, z): return b["Head"] + (0, .06, .02) + TILT @ np.array([x, y, z], float)


def seen(b, p): return (p - b["Head"] - (0, .06, .02)) @ TILT


class Wood(fd.Field):
    """The trunks of the body run from the hips to the shoulders in one piece; here they learn to bend with the spine: each height follows its own bone."""
    def nearest(self, points, names):
        D = super().nearest(points, names); ids = [names.index(n) for n in SPINE if n in names]; d = D[:, ids].min(1); y = np.asarray(points)[:, 1]
        for i in ids: lo, hi = SPINE[names[i]]; D[:, i] = d + .42 * np.maximum(np.maximum(lo - y, y - hi), 0)
        return D


# ---------------------------------------------------------------- shape
def sculpt(b):
    f = Wood(PARTS); torso(f, b); heap(f)
    for side in ("L ", "R "): limb(f, b, side); hand(f, b, side); leg(f, b, side)
    head(f, b); scars(f, b); f.body = b; return f


def knob(f, c, r, axis=(0, 1.0, 0), k=.03, **o): c = np.asarray(c, float); f.egg(c, r, k=k, turn=fd.along(c, c + axis), **o)          # a swelling; its first radius runs along the grain


def torso(f, b):
    o = dict(part="bark"); up = (0, 1.0, .05)
    knob(f, (0, .90, .015), (.16, .205, .180), up, .08, bone="Pelvis", **o); knob(f, (0, 1.06, .03), (.17, .205, .195), up, .08, bone="Spine", **o); knob(f, (0, 1.24, .02), (.20, .225, .195), up, .08, bone="Spine1", **o); knob(f, (0, 1.42, -.03), (.21, .25, .185), up, .08, bone="Spine2", **o)
    r = np.random.default_rng(4); n = 9
    for i in range(n):          # trunks that wind round each other from the hips to the shoulders
        a0 = 2 * np.pi * (i + r.uniform(-.18, .18)) / n; turn = r.uniform(.75, 1.15); y = np.linspace(.80, 1.60, 7); t = np.linspace(0, 1, 7); a = a0 + turn * t; w = .205 + .055 * np.sin(np.pi * np.clip(t * .9 + .15, 0, 1)) + .015 * np.sin(5 * t + i); d = .165 + .050 * np.sin(np.pi * np.clip(t * .8 + .2, 0, 1)) + .012 * np.cos(4 * t + i)
        f.line(fd.curve(np.stack([w * np.sin(a) * (1 - .25 * t ** 4), y, .012 + d * np.cos(a) - .03 * t], 1), 14), np.interp(np.linspace(0, 1, 14), [0, .25, .7, 1], [.078, .070, .082, .060]) * r.uniform(.82, 1.16), k=.016, bone="Spine1", **o)
    for pts, r0, r1, sd in (([(.02, .86, .20), (-.05, 1.05, .235), (-.10, 1.26, .20), (-.02, 1.46, .16), (.02, 1.56, .19)], .060, .085, 1), ([(.24, 1.14, -.13), (.06, 1.42, -.235), (-.17, 1.66, -.20), (-.32, 1.80, -.12)], .078, .125, 2), ([(-.25, .98, -.10), (-.12, 1.22, -.215), (.10, 1.47, -.225), (.27, 1.60, -.09)], .070, .074, 3), ([(.10, .84, -.15), (.04, 1.10, -.21), (-.05, 1.36, -.235), (-.02, 1.60, -.16), (.0, 1.72, .02)], .070, .100, 5)):
        p, q = cover.branch(pts, r0, r1, sd, 12, .035); f.line(p, q, k=.016, bone="Spine1", **o)          # and the thicker ones that fell against his back and his belly
    for i, (a, low, r0) in enumerate(((24, .735, .046), (60, .64, .056), (98, .69, .050), (138, .61, .058), (163, .70, .044), (196, .59, .056), (228, .68, .050), (264, .62, .056), (303, .70, .048), (333, .66, .050))):          # torn off below: a skirt of root ends, so that nobody sees hips
        t = np.radians(a); ring = lambda q, y: np.array([.262 * q * np.sin(t), y, .015 + .212 * q * np.cos(t)]); p, q = cover.branch([ring(.84, .98), ring(1.02, .86), ring(1.10, (.86 + low) / 2), ring(1.04, low)], r0, .014, 11 + i, 9, .07); f.line(p, q, k=.014, bone="Pelvis" if 150 < a < 205 else "L Thigh" if a < 150 else "R Thigh", **o)  # noqa: E731, B023


BRANCH = np.array([(-.40, 1.79, -.06), (-.555, 1.885, .015), (-.670, 2.00, .035), (-.720, 2.12, -.005), (-.800, 2.215, -.025)]); THICK = [.048, .040, .031, .022, .011]
STUMP = np.array([(-.13, 1.44, -.10), (-.24, 1.64, -.115), (-.345, 1.82, -.105), (-.405, 1.965, -.095)])          # his right shoulder


def heap(f):
    """The high shoulder: a stump, broken off, hollow at the top. The low one has only the stub of a branch."""
    o = dict(part="bark", bone="Spine2"); f.line(fd.curve(STUMP, 10), np.interp(np.linspace(0, 1, 10), [0, .4, .8, 1], [.150, .162, .138, .146]), k=.03, **o)
    for a, h in ((20, .62), (150, .80), (265, .55)): t = np.radians(a); q = STUMP[1] + np.array([np.sin(t), 0, np.cos(t)]) * .10; f.line(fd.curve([q - (0, .20, 0), q, STUMP[2] * (1 - h) + STUMP[3] * h + np.array([np.sin(t + .5), 0, np.cos(t + .5)]) * .105], 8), [.045, .058, .064, .064, .060, .054, .046, .034], k=.014, **o)
    f.slab(STUMP[3] + (-.040, .165, .010), (.26, .140, .26), .004, .006, turn=(6, 0, 19), op=fd.CUT, part="wood"); f.egg(STUMP[3] + (-.012, .050, .004), (.102, .085, .102), k=.010, op=fd.CUT, part="wood"); f.line(fd.curve([(-.02, 1.60, .02), (-.05, 1.72, .06), (-.10, 1.80, .02), (-.22, 1.86, -.06)], 8), .052, k=.03, **o)
    q, w = fd.curve(BRANCH, 11, THICK); f.line(q[:8], w[:8] * 1.06, k=.020, **o)          # the living branch
    for a, h, r in ((-2.4, .13, .036), (-1.2, .07, .040), (.3, .16, .034), (2.2, .10, .038)): d = np.array([np.sin(a), 0, np.cos(a)]) * .112; f.line([STUMP[3] + d + (0, -.10, 0), STUMP[3] + d * 1.02 + (0, h * .4, 0), STUMP[3] + d * 1.08 + (0, h, 0)], [r, r * .72, .008], k=.006, **o)          # bark that stands higher than the break
    f.line([(.26, 1.56, -.05), (.335, 1.68, -.075), (.375, 1.755, -.095)], [.070, .050, .046], k=.03, **o); f.slab((.392, 1.79, -.105), (.09, .022, .09), .004, .004, turn=(12, 0, -28), op=fd.CUT, part="wood")          # the stub, sawn off


def wound(f, a, b_, count, off, r0, r1, bone, seed, turns=1.0, k=.013):
    """Roots or thin trunks that wind round a line from a to b_."""
    R = fd.along(a, b_); L = np.linalg.norm(b_ - a); g = np.random.default_rng(seed); t = np.linspace(-.05, 1.05, 10)
    for i in range(count): th = 6.283 * (i + g.uniform(-.2, .2)) / count + turns * 1.9 * t + .25 * np.sin(5 * t + i); w = off * (1 + .14 * np.sin(6 * t + 2 * i)); f.line(a + R[0] * (t * L)[:, None] + (R[1] * np.cos(th)[:, None] + R[2] * np.sin(th)[:, None]) * w[:, None], np.linspace(r0, r1, 10) * g.uniform(.80, 1.22) * (1 + .10 * np.sin(9 * t + i)), k=k, bone=bone, part="bark")


def limb(f, b, side):
    """An arm: roots wound round each other, a burl at the elbow. His right one is a club, the left one lean."""
    s = 1 if side == "L " else -1; m = 1.0 if s > 0 else 1.14; sh, el, wr = b[side + "UpperArm"], b[side + "Forearm"], b[side + "Hand"]; X, x = el - sh, wr - el
    f.cone(sh, el, .082 * m, .070 * m, k=.03, bone=side + "UpperArm", part="bark"); wound(f, sh, el, 4, .050 * m, .058 * m, .050 * m, side + "UpperArm", 20 + s, s * 1.0); knob(f, sh + (s * -.02, .015, -.01), (.115, .105, .115), X, .05, bone=side + "Clavicle", part="bark")
    f.cone(el, wr, .066 * m, .056, k=.03, bone=side + "Forearm", part="bark"); wound(f, el, wr - x * .06, 4, .046 * m, .050 * m, .040, side + "Forearm", 30 + s, s * -1.1); back = -X / np.linalg.norm(X) * .3 + x / np.linalg.norm(x) * -.3; knob(f, el + back * .10, (.095 * m, .088 * m, .092 * m), x, .03, bone=side + "Forearm", part="bark")
    if s < 0: knob(f, el + x * .56, (.150, .108, .112), x, .05, bone=side + "Forearm", part="bark"); knob(f, el + x * .40 + b.R[bd.B["R Forearm"]][:, 1] * -.07, (.07, .06, .06), x, .03, bone=side + "Forearm", part="bark")
    q = el + x * (.30 if s > 0 else .14) - b.R[bd.B[side + "Forearm"]][:, 1] * .05; d = np.array([s * .35, .25, -.9]); f.line([q, q + d * .07, q + d * .12], [.034, .026, .022], k=.016, bone=side + "Forearm", part="bark")          # a short broken twig


def hand(f, b, side):
    """A hand of knotted roots; every finger runs out into a thin root of its own."""
    r = np.random.default_rng(40 + (side == "L ")); ends = an.hand(f, b, side, thick=.0205, palm=.052, tip=.026, part="bark", k=.008, knuckle=1.28)
    for i, (e, d, back, q) in ends.items(): w = np.cross(d, back) * r.uniform(-.35, .35) - back * .22; f.line([e - d * .020, e + d * .016 + w * .012, e + d * .040 + w * .034], [q * .86, q * .58, q * .36], k=.006, bone=f"{side}Finger{i}2", part="bark")
    X = b.R[bd.B[side + "Hand"]]; c = b[side + "Hand"]
    for z in (-.03, .0, .032): f.line([c - X[:, 0] * .05 + X[:, 2] * z * .8 - X[:, 1] * .038, c + X[:, 0] * .04 + X[:, 2] * z * 1.2 - X[:, 1] * .050, c + X[:, 0] * .11 + X[:, 2] * z * 1.5 - X[:, 1] * .036], [.020, .019, .014], k=.010, bone=side + "Hand", part="bark")


def leg(f, b, side):
    """A leg like the foot of a cypress: it gets wider towards the ground and ends in roots."""
    s = 1 if side == "L " else -1; hp, kn, an_, to = (b[side + n] for n in ("Thigh", "Calf", "Foot", "Toe0")); X, x = kn - hp, an_ - kn; o = dict(part="bark")
    f.cone(hp, kn, .125, .088, k=.04, bone=side + "Thigh", **o); wound(f, hp + X * .04, kn - X * .03, 5, .070, .066, .052, side + "Thigh", 50 + s, s * .9); knob(f, kn + (0, .0, .045), (.085, .082, .070), X, .03, bone=side + "Calf", **o)
    f.cone(kn, an_, .078, .084, k=.03, bone=side + "Calf", **o); wound(f, kn, an_ + x * .05, 5, .052, .046, .058, side + "Calf", 60 + s, s * -.8)
    d = to - an_; d[1] = 0; reach = np.linalg.norm(d); d /= reach; e = np.cross((0, 1.0, 0), d) * s; c = np.array([an_[0], 0, an_[2]]); knob(f, c + (0, .085, 0) + d * .015, (.105, .112, .128), (0, 1.0, 0), .04, bone=side + "Foot", **o)
    for i, (a, l) in enumerate(((9, .370), (40, .235), (-24, .300), (-57, .200), (82, .290), (128, .185), (-108, .250), (172, .235), (-150, .150))):          # the roots he stands on, no two alike
        t = np.radians(a); w = d * np.cos(t) + e * np.sin(t); u = np.cross((0, 1.0, 0), w) * (.050 * np.sin(i * 2.1 + s)); q = [c + w * .01 + (0, .125, 0), c + w * l * .36 + u * .6 + (0, .058, 0), c + w * l * .68 - u * .7 + (0, .024, 0), c + w * l + u * 1.1 + (0, .008, 0)]; q, r = fd.curve(q, 9, [.052, .038, .024, .009]); r = r * (1 + .16 * np.sin(np.arange(9) * 2.3 + i)); cut = 5 if l > .24 and abs(a) < 60 else 9
        f.line(q[:cut + 1], r[:cut + 1], k=.016, bone=side + "Foot", **o)
        if cut < 9: f.line(q[cut - 1:], r[cut - 1:], k=.012, bone=side + "Toe0", **o)
        if l > .24: m = q[5]; g = w + u * (-14 if i % 2 else 14); f.line([m, m + g * .06 + (0, -.004, 0), (m + g * .115) * [1, 0, 1] + (0, .008, 0)], [.019, .014, .007], k=.012, bone=side + ("Toe0" if cut < 9 else "Foot"), **o)          # forked


def ring(b, name, wide, high, turn, z, n=12):
    """The swollen rim round a knothole."""
    x, y, _ = EYES[name]; a = np.linspace(0, 2 * np.pi, n); u, v = wide * np.cos(a) * (1 + .13 * np.sin(2 * a + wide * 90)), high * np.sin(a) * (1 + .15 * np.cos(3 * a + 1)); c, s = np.cos(np.radians(turn)), np.sin(np.radians(turn)); u, v = u * c - v * s, u * s + v * c; return [on(b, x + i, y + j, z - 1.9 * ((x + i) ** 2 - x * x)) for i, j in zip(u, v)]


def split(b, lift=0.0, out=0.0, wide=1.0):
    """The mouth: one crooked crack across the stump, level with the bark."""
    return [on(b, x * wide, y + lift, -.010 + np.sqrt(.1405 ** 2 - x * x) + out) for x, y in ((-.128, -.050), (-.100, -.082), (-.060, -.072), (-.026, -.108), (.018, -.096), (.052, -.122), (.090, -.090), (.122, -.106))]


def head(f, b):
    P = lambda x, y, z: on(b, x, y, z); o = dict(bone="Head", part="bark"); jw = dict(bone="Head+jaw", part="bark"); R = TILT.T  # noqa: E731
    f.line([(0, 1.44, .06), (0, 1.56, .12), P(0, -.13, -.02)], [.165, .160, .140], k=.04, bone="Neck", part="bark"); f.line(fd.curve([P(0, -.10, -.030), P(.004, .02, -.010), P(.012, .13, -.012), P(.020, .215, -.022)], 9), np.interp(np.linspace(0, 1, 9), [0, .4, .75, 1], [.138, .140, .136, .146]), k=.03, **o)
    for a, r0, w in ((-150, .040, .3), (-105, .046, -.2), (-62, .034, .25), (62, .038, -.3), (108, .048, .2), (165, .044, -.25), (12, .030, .35)):          # ribs of the old trunk
        t = np.radians(a); q = lambda y, rad, w_=0.0, t=t: P(rad * np.sin(t + w_), y, -.015 + rad * np.cos(t + w_)); f.line(fd.curve([q(-.12 if abs(a) > 90 else .075, .120), q(.05 if abs(a) > 90 else .13, .124, w * .5), q(.225, .128, w)], 8), np.linspace(r0, r0 * .62, 8), k=.012, **o)  # noqa: E731
    f.line(fd.curve([P(-.138, .032, .026), P(-.104, .050, .094), P(-.052, .054, .128), P(-.004, .078, .133), P(.050, .096, .125), P(.104, .082, .082), P(.136, .074, .024)], 12), np.interp(np.linspace(0, 1, 12), [0, .3, .5, .75, 1], [.014, .025, .013, .024, .013]), k=.024, **o)          # an overhang of bark, higher on one side
    f.line(ring(b, "LEye", .042, .045, 0, .111), .0135, k=.020, **o); f.line(ring(b, "REye", .050, .031, 24, .109), .0125, k=.020, **o)
    f.egg(P(.063, .034, .128), (.0310, .0335, .058), k=.006, turn=R, op=fd.CUT, part="rot"); f.egg(P(-.066, -.006, .126), (.0370, .0200, .058), k=.006, turn=fd.turned(0, 0, 24) @ R, op=fd.CUT, part="rot"); f.egg(P(.080, .062, .124), (.016, .024, .045), k=.010, turn=fd.turned(0, 0, -35) @ R, op=fd.CUT, part="rot")          # the two knotholes, neither of them round
    for n, e in EYES.items(): f.egg(P(*e), EYE + .001, k=.002, op=fd.CUT, part="rot")
    f.egg(P(0, -.168, .035), (.128, .074, .098), k=.03, turn=R, **jw); f.line(fd.curve([P(-.112, -.150, .048), P(-.050, -.158, .098), P(.030, -.166, .104), P(.110, -.152, .052)], 9), .030, k=.03, **jw); f.line(split(b, -.027, -.012, .97), .0135, k=.016, **jw); f.line(split(b, .027, -.012, .97), .0115, k=.022, **o)
    for x, w in ((-.075, .3), (-.022, -.2), (.040, .25), (.092, -.3)): f.line(fd.curve([P(x, -.125, -.018 + np.sqrt(.139 ** 2 - x * x)), P(x + w * .05, -.19, -.030 + np.sqrt(.130 ** 2 - x * x)), P(x + w * .10, -.265, -.05 + np.sqrt(.115 ** 2 - x * x))], 7), np.linspace(.026, .020, 7), k=.010, **jw)          # the trunk goes on below the split
    f.line(split(b, .0, .004), [.005, .012, .008, .016, .010, .0155, .009, .005], k=.004, op=fd.CUT, part="rot"); f.line(split(b, .0, -.018, .90), [.007, .014, .011, .018, .013, .018, .012, .007], k=.005, op=fd.CUT, part="rot"); f.line(split(b, .0, -.042, .74), [.009, .015, .013, .018, .014, .018, .013, .009], k=.006, op=fd.CUT, part="rot"); f.egg(P(0, -.096, .050), (.078, .020, .060), k=.010, turn=R, op=fd.CUT, part="rot")
    f.slab(P(.018, .365, -.018), (.30, .140, .30), .004, .006, turn=fd.turned(-7, 0, 13) @ R, op=fd.CUT, part="wood"); f.egg(P(.018, .235, -.018), (.108, .070, .108), k=.008, turn=R, op=fd.CUT, part="wood"); f.line([P(.118, .230, .060), P(.134, .165, .064), P(.118, .105, .084), P(.126, .070, .070)], [.024, .017, .010, .003], k=.004, op=fd.CUT, part="wood")          # broken off, hollow, and split down one side
    for a, h, r in ((-150, .335, .040), (-100, .285, .034), (-35, .245, .030), (150, .300, .038), (105, .262, .030)): t = np.radians(a); q = lambda y, rad, t=t: P(.012 + rad * np.sin(t), y, -.018 + rad * np.cos(t)); f.line([q(.12, .118), q(.215, .124), q(h, .130)], [r, r * .74, .007], k=.006, **o)          # noqa: E731


def scars(f, b):
    """Where the wood lies open: lightning has run down him from the high shoulder to the left hip, and across his back."""
    r = np.random.default_rng(9)
    for x, way, w in (([(-.27, 1.70), (-.205, 1.575), (-.215, 1.49), (-.12, 1.37), (-.13, 1.29), (-.02, 1.17), (.03, 1.12), (.045, 1.02), (.13, .92)], (0, 0, -1), 1.0), ([(-.20, 1.62), (-.13, 1.50), (-.15, 1.42), (-.03, 1.27), (-.05, 1.19), (.07, 1.05)], (0, 0, 1), .85)):
        x = np.array(x); s = f.meet(np.column_stack([x, np.full(len(x), -way[2] * .9)]), way, 1.2); f.line(fd.curve(s, 22), np.interp(np.linspace(0, 1, 22), [0, .2, .5, .8, 1], [.008, .026, .034, .024, .007]) * w * (1 + .35 * r.normal(size=22)).clip(.55, 1.5), k=.004, op=fd.CUT, part="wood")
    for c, d, h in ((b.between("L Thigh", "L Calf", .45) + (.10, 0, .03), (.9, .1, .3), .05), (np.array([.02, 1.20, -.27]), (.3, .2, -.9), .06), (b.between("R UpperArm", "R Forearm", .5) + (-.02, .07, -.03), (-.5, .7, -.4), .05)):          # branches that broke off long ago
        d = np.array(d) / np.linalg.norm(d); bone = "L Thigh" if c[1] < .8 else "Spine1" if c[2] < -.2 else "R UpperArm"; f.line([c - d * .05, c + d * h], [.048, .036], k=.016, bone=bone, part="bark"); f.egg(c + d * (h + .034), (.026, .06, .06), k=.004, turn=fd.along(c, c + d), op=fd.CUT, part="wood")


# ---------------------------------------------------------------- surface
def along_wood(f, p, own):
    """Every point as its own trunk sees it: how far along, and two ways across that slowly turn, so that the bark twists round the trunk."""
    q = f.local(p, own); a = q[:, 0] * np.where(own % 2 == 0, 2.8, -2.2) + own * .7; c, s = np.cos(a), np.sin(a); return np.stack([q[:, 0] + own * .371, q[:, 1] * c - q[:, 2] * s, q[:, 1] * s + q[:, 2] * c], 1)


def relief(f, p, M, own, fine):
    bark, wood, rot = (M[:, i] for i in range(3)); g = along_wood(f, p, own); flute = noise.ridged(g * [.20, 1, 1], 12, 2, seed=3); lump = soft(p, 7, 2, seed=5); h = bark * (.0095 * flute + .008 * lump); out = {}
    if fine:
        w = noise.warp(g * [.19, 1, 1], 17, .013, 4); _, gap, plate, _ = noise.cells(w, 27, 6, .95); split_ = 1 - step(.02, .24, gap); _, gap2, chip, _ = noise.cells(noise.warp(g * [.52, 1, 1], 40, .005, 8), 74, 7, .95); crack = 1 - step(.0, .16, gap2); grain = noise.ridged(g * [.07, 1, 1], 190, 2, seed=12); fibre = noise.ridged(g * [.035, 1, 1], 85, 2, seed=14)
        f1, _, spot, _ = noise.cells(noise.warp(p, 40, .006, 9), 34, 17, .9); crust = step(.64, .40, f1 + .12 * soft(p, 150, 2, seed=20)) * (spot < .10 + .26 * step(.0, .5, soft(p, 6, 2, seed=18)))
        h = h + bark * (-.0100 * split_ - .0026 * crack * (1 - split_) + .0050 * (plate - .5) + .0013 * grain + .0011 * crust) + wood * (.0035 * fibre + .0012 * grain); out.update(split=split_, crack=crack, plate=plate, chip=chip, grain=grain, fibre=fibre, crust=crust, spot=spot)
    return h, out


# ---------------------------------------------------------------- colour
MOSS = (np.array([.150, .190, .075]), np.array([.390, .465, .205]))


def green(p, up): return step(.18, .62, .62 * up + .55 * soft(p, 4.5, 3, seed=22) + .10)          # where moss has settled: on top, and in patches


def paint(k):
    p = k.p; bark, wood, rot = (k.M[:, i] for i in range(3)); mid, fine_, tiny = soft(p, 9, 3, seed=2), soft(p, 70, 2, seed=3), soft(p, 210, 2, seed=33)
    tone = step(-.75, .85, 1.1 * (k.plate - .5) + .55 * mid + .40 * k.grain + .45 * (k.chip - .5)); col = mix(np.array([.265, .262, .245]), np.array([.600, .594, .555]), tone[:, None]) * (1 + .18 * fine_)[:, None]; col = mix(col, np.array([.470, .440, .375]), (step(.25, .7, soft(p, 5, 2, seed=28)) * .40)[:, None]); col = mix(col, np.array([.245, .236, .210]), (k.crack * .42)[:, None]); col = mix(col, np.array([.175, .166, .144]), (k.split * .66)[:, None])          # not black: from far away black furrows look like tufts of hair
    lichen = mix(np.array([.660, .710, .600]), np.array([.690, .560, .190]), (step(.045, .03, k.spot) * .9)[:, None]) * (1 + .25 * tiny)[:, None]; col = mix(col, lichen, (k.crust * (1 - k.split) * .85)[:, None])
    m = green(p, k.n[:, 1]) * step(-.45, .35, fine_ + .35 * k.N[:, 1] + .3 * k.split) * bark; col = mix(col, mix(*MOSS, step(-.6, .7, tiny + .5 * fine_)[:, None]), (m * .90)[:, None])
    fresh = mix(np.array([.500, .345, .190]), np.array([.880, .760, .540]), step(-.55, .75, k.fibre + .5 * mid + .25 * k.grain)[:, None]) * (1 + .15 * fine_)[:, None]; fresh = mix(fresh, np.array([.270, .190, .120]), (step(.25, .75, mid + .4 * fine_) * .5)[:, None]); col = mix(col, fresh, wood[:, None])
    dark = np.array([.075, .055, .040]) * (1 + .5 * fine_)[:, None]; col = mix(col, dark, rot[:, None])
    mud = np.clip(step(.20, .02, p[:, 1] + .06 * soft(p, 12, 2, seed=9)), 0, 1) * step(-.5, .3, fine_ + .3); col = mix(col, np.array([.400, .345, .265]) * (1 + .3 * fine_)[:, None], (mud * .65)[:, None]); col = col * (.62 + .38 * step(.05, .62, k.ao))[:, None]
    rough = mix(mix(.88, .95, m), .70, wood); rough = mix(rough, .30, rot); return {"colour": np.clip(col, .004, 1), "rough": np.clip(rough + .06 * fine_, .15, 1), "bare": np.full(len(p), .1), "ao": .45 + .55 * k.ao}          # the furrows are deep; without the .45 they turn black at night


# ---------------------------------------------------------------- what grows on him
def pieces(b, f):
    crown = rim(on(b, .018, .212, -.018), TILT @ [.10, 1.0, 0], .128, 21, (.030, .175), 21, lambda a: .40 + .60 * np.cos(a - 3.6)); stump = rim(STUMP[3] + (-.004, .012, .0), (-.30, .95, .03), .124, 18, (.035, .185), 22, lambda a: .42 + .58 * np.cos(a - .9))
    return eyes(b) + teeth(b) + nest(b) + [pt.Piece("crown", *crown, "head", "Head", look=torn, size=.8), pt.Piece("stump", *stump, "head", "Spine2", look=torn, size=.7)] + branches(b, f) + mushrooms(b, f) + [pt.Piece(f"stalk{i}", *g["stalk"], "head", g["bone"], look=bark, size=.35) for i, g in enumerate(palmetto(b, f))] + [vine(b, f)[0]]


def rim(c, up, rad, n, long, seed, tall):
    """The torn edge of a broken trunk: splinters in a ring, some short, some long."""
    r = np.random.default_rng(seed); up = np.asarray(up, float) / np.linalg.norm(up); x = np.cross(up, (0, 0, 1.0)); x /= np.linalg.norm(x); y = np.cross(up, x); out = []
    for i in range(n):
        a = 2 * np.pi * (i + r.uniform(-.25, .25)) / n; o = x * np.cos(a) + y * np.sin(a); l = long[0] + (long[1] - long[0]) * np.clip(tall(a) + r.uniform(-.22, .22), 0, 1); side = np.cross(up, o); lean = o * r.uniform(-.10, .16) + side * r.uniform(-.14, .14); q = c + o * rad - up * .035; out.append(pt.tube([q, q + up * .035, q + (up + lean) * (.035 + l * .55), q + (up + lean * 1.5) * (.035 + l)], [.024, .023, .015 * r.uniform(.8, 1.2), .0035], 5, True, .52, side))
    return pt.join(out)


def torn(P, n, a): k = soft(P * [1, .25, 1], 120, 3, seed=6); g = noise.ridged(P * [1, .08, 1], 260, 2, seed=5); t = step(.12, .55, a[:, 0] + .18 * k); c = mix(np.array([.330, .315, .280]), mix(np.array([.540, .390, .230]), np.array([.880, .760, .550]), step(-.4, .7, g + .5 * k)[:, None]), t[:, None]); return {"colour": c * (1 + .2 * k)[:, None], "rough": np.full(len(P), .78), "bare": np.full(len(P), .1), "height": .0009 * g}


def bark(P, n, a): k = soft(P, 90, 3, seed=3); g = noise.ridged(P, 140, 2, seed=4); c = mix(np.array([.250, .240, .215]), np.array([.600, .585, .530]), step(-.3, .6, k + .4 * n[:, 1])[:, None]) * (1 + .3 * g)[:, None]; m = step(.05, .5, soft(P, 26, 2, seed=7) + .35 * n[:, 1]); return {"colour": mix(c, MOSS[1] * (.75 + .4 * k)[:, None], (m * .6)[:, None]), "rough": np.full(len(P), .9), "bare": np.full(len(P), .1), "height": .0006 * g}


def eyes(b):
    def look(P, n, a):          # wet and black; only a drop of old resin, deep in the hole, gives the headlights back
        k = soft(P, 420, 2, seed=2); off = np.hypot(a[:, 0] * np.pi * a[:, 1] + .10, (a[:, 0] * np.pi * a[:, 2] - .12) * 1.7) + .10 * soft(P, 300, 2, seed=9); amber = step(.40, .16, off) * (.80 + .45 * k); c = mix(np.array([.030, .024, .018]), np.array([.780, .430, .110]), np.clip(amber, 0, 1)[:, None])
        return {"colour": np.clip(c, 0, 1), "rough": np.full(len(P), .05), "bare": np.full(len(P), .1), "glow": np.array((1.0, .56, .16)) * np.clip(amber, 0, 1)[:, None]}
    out = []
    for n, turn in (("LEye", 10), ("REye", -12)): v, t, a = pt.ball(b[n], EYE, 10, 16, front=TILT @ fd.turned(4, turn, 0).T @ np.array([0, 0, 1.0])); out.append(pt.Piece(n, v, t, a, "head", "Head", look=look, size=2.6))
    return out


def teeth(b):
    """No teeth: splinters of the split, above and below."""
    r = np.random.default_rng(3); up, dn = [], []; top, low = fd.curve(split(b, .014, -.018, .92), 40), fd.curve(split(b, -.016, -.018, .90), 40)
    for line, n, way, out in ((top, 9, -1, up), (low, 7, 1, dn)):
        for i in range(n): j = int(np.clip((i + .5 + r.uniform(-.3, .3)) / n * 39, 1, 38)); q = line[j]; d = TILT @ np.array([r.uniform(-.6, .6), way, r.uniform(-.05, .15)]); l = .008 + .030 * r.random() ** 2; side = line[j + 1] - line[j - 1]; out.append(pt.tube([q - d * .012, q + d * l * .5, q + d * l], [.0070 * r.uniform(.6, 1.3), .0046, .0012], 4, True, .6, side / np.linalg.norm(side)))
    return [pt.Piece("splinters_up", *pt.join(up), "head", "Head", look=torn, size=1.2), pt.Piece("splinters_low", *pt.join(dn), "head", "Head", jaw=1.0, look=torn, size=1.2)]


def nest(b):
    """A bowl of twigs and dry grass in the hollow of the crown, with three pale eggs."""
    r = np.random.default_rng(8); up = TILT @ np.array([.04, 1.0, .10]); up /= np.linalg.norm(up); c = on(b, .018, .212, -.018); x = np.cross(up, (0, 0, 1.0)); x /= np.linalg.norm(x); y = np.cross(up, x); out = []
    for i in range(40):
        t = r.uniform(0, 6.28); w = r.uniform(.7, 1.9); rad = r.uniform(.060, .104); h = r.uniform(-.024, .042) + (rad - .07) * .6; th = np.linspace(t, t + w, 5); q = c + (x * np.cos(th)[:, None] + y * np.sin(th)[:, None]) * (rad + r.normal(size=5) * .005)[:, None] + up * (h + r.normal(size=5) * .006 + np.linspace(-.01, .012, 5) * r.choice([-1, 1]))[:, None]; q[-1] += (q[-1] - c) * r.uniform(0, .55); out.append(pt.tube(q, np.linspace(1, .55, 5) * r.uniform(.0026, .0050), 4))
    def straw(P, n, a): k = soft(P, 120, 2, seed=4); return {"colour": mix(np.array([.235, .185, .120]), np.array([.560, .480, .330]), step(-.4, .5, k)[:, None]), "rough": np.full(len(P), .85), "bare": np.full(len(P), .1)}  # noqa: E306
    def shell(P, n, a): k = soft(P, 330, 2, seed=5); spot = step(.36, .52, k) * step(-.3, .3, soft(P, 60, 2)); return {"colour": mix(np.array([.50, .64, .63]), np.array([.17, .115, .085]), (spot * .85)[:, None]), "rough": np.full(len(P), .42), "bare": np.full(len(P), .1)}  # noqa: E306
    eggs = [pt.ball(c + x * .026 * np.cos(q) + y * .026 * np.sin(q) + up * .014, .0185, 6, 9, front=x * np.cos(q + 1) + up * .5 + y * np.sin(q + 1), stretch=(.98, .98, 1.32)) for q in (.3, 2.4, 4.6)]; return [pt.Piece("nest", *pt.join(out), "head", "Head", look=straw, size=.5), pt.Piece("eggs", *pt.join(eggs), "head", "Head", look=shell, size=.8)]


def branches(b, f):
    """The branch that still grows out of his right shoulder, forked, and dead twigs elsewhere."""
    r = np.random.default_rng(14); q, w = fd.curve(BRANCH, 11, THICK); parts = [pt.tube(q, w, 6)]
    for j, d, l in ((3, (-.55, -.10, .75), .24), (4, (-.9, .15, -.45), .26), (6, (.35, .85, .45), .22), (7, (-.95, .20, .30), .23), (8, (.25, .75, -.60), .20), (9, (-.75, .15, .55), .15)): d = np.array(d) / np.linalg.norm(d); e = [q[j] - d * .01, q[j] + d * l * .4 + r.normal(size=3) * .012, q[j] + d * l * .75 + (0, .02, 0) + r.normal(size=3) * .015, q[j] + d * l + (0, .045, 0)]; parts.append(pt.tube(fd.curve(e, 6), np.linspace(.0135, .0055, 6), 4)); m = fd.curve(e, 6)[3]; g = d + r.normal(size=3) * .7; parts.append(pt.tube([m, m + g / np.linalg.norm(g) * l * .22, m + g / np.linalg.norm(g) * l * .42 + (0, .01, 0)], [.0080, .0065, .0045], 4))
    out = [pt.Piece("branch", *pt.join(parts), "head", "Spine2", look=bark, size=.6)]
    for i, (bone, at, d, l) in enumerate((("Spine2", (.355, 1.70, -.09), (.75, .45, -.5), .17), ("L Forearm", b.between("L Forearm", "L Hand", .28) + (.02, .04, -.05), (.55, .55, -.62), .16), ("R UpperArm", b.between("R UpperArm", "R Forearm", .62) + (-.03, .06, -.05), (-.55, .5, -.65), .17), ("Head", on(b, -.085, .235, -.06), (-.55, .75, -.35), .19))):
        at, d = np.asarray(at, float), np.array(d) / np.linalg.norm(d); p = fd.curve([at - d * .06, at + d * l * .4 + r.normal(size=3) * .012, at + d * l + r.normal(size=3) * .02], 6); t = [pt.tube(p, np.linspace(.0125, .0050, 6), 5)]
        for j in (2, 4): e = d + r.normal(size=3) * .75; e /= np.linalg.norm(e); t.append(pt.tube([p[j], p[j] + e * l * .2 + (0, .01, 0), p[j] + e * l * .42], [.0080, .0062, .0042], 4))
        out.append(pt.Piece(f"twig{i}", *pt.join(t), "head", bone, look=bark, size=.5))
    return out


def shelf(at, o, w, tilt):
    """One shelf mushroom that stands out of a trunk at `at` towards o: its upper and its lower side."""
    n, m = 5, 9; g = np.zeros((n, m, 3)); under = g.copy(); o = np.array(o, float); o /= np.linalg.norm(o); e = np.cross(o, (0, 1.0, 0)); e /= np.linalg.norm(e); u = np.cross(e, o)
    for i in range(n):
        for j in range(m): h = np.radians(j * 200 / (m - 1) - 10); rad = w * (i / (n - 1)) * (1 + .12 * np.sin(h * 7 + tilt)); q = np.asarray(at) - o * .014 + e * np.cos(h) * rad + o * np.sin(h) * rad * .85 + u * (.012 * (i / (n - 1)) ** 2 + .004 * np.sin(h * 5 + i)) * w / .06; g[i, j] = q; under[i, j] = q - u * (.024 * (1 - i / (n - 1)) + .004) * w / .06
    v, t, a = pt.sheet(g); v2, _, a2 = pt.sheet(under); a, a2 = a[:, ::-1], a2[:, ::-1] * [.35, 1]; t = t if np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]).sum(0) @ u > 0 else t[:, ::-1]; return (v, t, a), (v2, t[:, ::-1], a2)


def mushrooms(b, f):
    """Chicken of the woods, in rows like steps: up the high shoulder, on the club of his right arm, on his left thigh, over one eye."""
    def bands(P, n, a): k = soft(P, 80, 2); s = a[:, 0] * 6 + .6 * k; c = mix(np.array([.640, .215, .040]), np.array([.900, .480, .120]), step(-.4, .8, np.sin(s * 4.2) + .5 * k)[:, None]); c = mix(c, np.array([.930, .800, .520]), step(.80, .98, a[:, 0])[:, None]); return {"colour": c * (1 + .15 * k)[:, None], "rough": np.full(len(P), .62), "bare": np.full(len(P), .3), "height": .0009 * np.sin(s * 4.2)}  # noqa: E306
    def row(bone, starts, way, sizes, size=.7):
        s = f.meet(np.array(starts, float), way, 1.2); o = -np.asarray(way, float); return pt.Piece("shelves_" + bone.replace(" ", "") + str(len(starts)), *pt.join([q for i, (p, w) in enumerate(zip(s, sizes)) for q in shelf(p, o + np.array([.12 * np.sin(i * 2.3), .10, .12 * np.cos(i * 1.7)]), w, i * 9)]), "head", bone, look=bands, size=size)
    fa = lambda t, d: b.between("R Forearm", "R Hand", t) + np.array(d) * .5  # noqa: E731
    out = [row("Spine2", [(-.200, 1.62, 1), (-.262, 1.70, 1), (-.300, 1.785, 1), (-.352, 1.865, 1), (-.330, 1.655, 1)], (0, 0, -1), (.060, .078, .070, .052, .046)), row("Spine2", [(-1.2, 1.60, -.10), (-1.2, 1.685, -.15), (-1.2, 1.76, -.07), (-1.2, 1.83, -.14)], (1, 0, 0), (.062, .082, .066, .052)), row("Spine2", [(-.10, 1.57, -1), (-.17, 1.65, -1), (-.215, 1.735, -1)], (0, 0, 1), (.066, .082, .058)),
           row("R Forearm", [fa(t, (-.70, .35, -.62)) for t in (.40, .54, .68, .60)], (.70, -.35, .62), (.050, .062, .050, .034)), row("L Thigh", [(1.0, y, z) for y, z in ((.72, .03), (.66, .06), (.60, .02))], (-1, 0, 0), (.058, .066, .046)), row("Spine1", [(.11, y, 1) for y in (1.30, 1.23)], (0, 0, -1), (.050, .040))]
    T = lambda *w: TILT @ np.array(w, float); at = [on(b, x, y, .5) for x, y in ((.045, .112), (.082, .104), (.108, .128))]; s = f.meet(np.array(at), T(0, 0, -1), .6); return out + [pt.Piece("shelves_brow", *pt.join([q for p, w, x in zip(s, (.034, .040, .030), (.0, .35, .8)) for q in shelf(p, T(x, .10, 1), w, x * 30)]), "head", "Head", look=bands, size=.9)]  # noqa: E731


FANS = [("Spine2", (.10, 1.60, -1), (0, 0, 1), (.62, .78, -.16), (.55, -.28, .78), .40), ("Spine2", (-.08, 1.50, -1), (0, 0, 1), (-.58, .70, -.34), (-.70, -.25, .66), .34), ("Spine1", (.20, 1.27, -1), (0, 0, 1), (.93, .30, -.20), (.30, -.10, .95), .36), ("Spine1", (-.21, 1.20, -1), (0, 0, 1), (-.92, .26, -.26), (-.40, .30, .86), .34), ("Pelvis", (1, .90, -.06), (-1, 0, 0), (.95, .10, -.22), (.30, .72, .62), .34), ("Pelvis", (-1, .92, -.05), (1, 0, 0), (-.93, .22, -.26), (-.34, .66, .66), .34),
        ("Pelvis", (.03, .90, -1), (0, 0, 1), (.20, .62, -.70), (.92, .10, .36), .20), ("Spine2", (.21, 2.4, -.10), (0, -1, 0), (.55, .80, -.22), (.25, .35, .90), .36), ("L Thigh", (1, .64, -.04), (-1, 0, 0), (.88, .30, -.30), (.45, .80, .45), .22), ("Spine1", (-1, 1.15, .02), (1, 0, 0), (-.80, .45, -.30), (-.35, .60, .72), .26), ("Pelvis", (-.10, .86, 1), (0, 0, -1), (-.35, -.35, .86), (.10, .92, .36), .21)]


def palmetto(b, f):
    """The fans: bone, where they stand (a ray from outside), the way they reach, the way they face, length of a blade. Gives stalk and blades of each."""
    if hasattr(f, "fans"): return f.fans
    r = np.random.default_rng(31); f.fans = []; T = np.array([0, .34, .67, 1.0]); drop = falling(b)
    for bone, start, way, reach, face, L in FANS:
        p = f.meet(np.array(start, float), way, 1.4)[0]; a = np.array(reach, float); a /= np.linalg.norm(a); m = np.array(face, float); m -= a * (m @ a); m /= np.linalg.norm(m); s = np.cross(m, a); g = drop(bone); c = p + a * L * .38 + g * .02; n = 15; fi = np.radians(np.linspace(-112, 112, n) + r.normal(size=n) * 4); d = a * np.cos(fi)[:, None] + s * np.sin(fi)[:, None] + m * .10; d /= np.linalg.norm(d, axis=1, keepdims=True); l = L * (1 - .22 * np.abs(fi) / 2) * r.uniform(.84, 1.08, n)
        sag = r.uniform(.10, .30, n); P = c + d[:, None] * (l[:, None] * T)[..., None] + g * (l * sag)[:, None, None] * (T ** 2)[None, :, None]; tw = r.normal(size=n) * .30; X = np.cross(m, d); X = X * np.cos(tw)[:, None] + m * np.sin(tw)[:, None]; w = np.array([.30, .95, .95, .55]) * (L * .056) * r.uniform(.85, 1.15, n)[:, None]; N = np.cross(d, X); N *= np.sign((N @ m))[:, None]
        f.fans.append(dict(bone=bone, stalk=pt.tube(fd.curve([p - a * .03, (p + c) / 2 - g * .015, c + a * .01], 5), [.0095, .0085, .0080, .0075, .0065], 4), blades=(P, X, w, N, np.where(r.random(n) < .24, 1, 0)), root=np.repeat(p[None], n, 0)))
    return f.fans


def vine(b, f):
    """A yellow jessamine: from the left hip round his back and up over the chest. Gives the stem and the places where leaves stand."""
    if hasattr(f, "stem"): return f.stem
    t = np.linspace(0, 1, 44); q = f.round(.84 + .60 * t + .02 * np.sin(t * 19), 60 + 455 * t, .010, (0, 0)); q = np.stack([np.convolve(np.pad(q[:, i], 2, mode="edge"), [.1, .2, .4, .2, .1], "valid") for i in range(3)], 1); v, tri, a = pt.tube(q, .0085 * (1 - .35 * t), 5); f.stem = pt.Piece("vine", v, tri, a, "head", weigh.carried(f, v), look=bark, size=.4), q; return f.stem


# ---------------------------------------------------------------- how he moves
def hinge(b): return on(b, 0, -.055, -.02)


def rest(b, v, jaw): return np.maximum(faces.swing(v, step(.1, .9, jaw), hinge(b), -SHUT), [-9, -.012, -9])          # no root goes deeper into the ground than this


def shapes(b, v, now, jaw, tags):
    skin = (tags == "skin").astype(float); every = np.where(np.isin(tags, ["skin", "splinters_up", "splinters_low"]), 1.0, 0); k = step(.1, .9, jaw); P = lambda x, y, z: on(b, x, y, z); T = TILT; out = {"AK_25_JawOpen": faces.swing(now, k, hinge(b), 21.0) - now}  # noqa: E731
    def pair(name, no, spots): out[f"AK_{no:02d}_{name}Left"] = faces.push(v, spots, every); out[f"AK_{no + 1:02d}_{name}Right"] = faces.push(v, faces.mirrored(spots), every)  # noqa: E306
    pair("BrowDown", 1, [(P(.060, .085, .130), (.075, .045, .07), T @ [-.004, -.016, .004])]); pair("BrowOuterUp", 4, [(P(.090, .085, .11), (.065, .05, .07), T @ [0, .014, 0])]); pair("NoseSneer", 50, [(P(.045, -.068, .135), (.055, .040, .06), T @ [.002, .012, .002])])
    pair("MouthSmile", 44, [(P(.100, -.100, .09), (.055, .045, .07), T @ [.010, .015, -.004])]); pair("MouthFrown", 30, [(P(.100, -.100, .09), (.055, .045, .07), T @ [.002, -.015, -.002])]); pair("MouthStretch", 46, [(P(.090, -.110, .10), (.06, .04, .07), T @ [.013, -.005, -.004])]); pair("CheekSquint", 7, [(P(.070, -.020, .12), (.055, .034, .06), T @ [0, .011, .002])]); pair("MouthPress", 36, [(P(.050, -.072, .140), (.055, .026, .06), T @ [0, -.006, 0]), (P(.050, -.130, .13), (.055, .026, .06), T @ [0, .006, 0])]); pair("MouthUpperUp", 48, [(P(.040, -.070, .145), (.05, .030, .06), T @ [0, .011, .003])]); pair("MouthLowerDown", 34, [(P(.040, -.132, .135), (.05, .030, .06), T @ [0, -.010, .003])])
    out["AK_03_BrowInnerUp"] = faces.push(v, [(P(0, .080, .145), (.06, .045, .07), T @ [0, .014, 0])], every)
    for n, side, no, h in (("LEye", "Left", 9, .040), ("REye", "Right", 10, .028)):          # a knothole closes like a wound in the bark: the rim grows over it
        e = np.array(EYES[n]) + (0, 0, .034); shut = [(on(b, *(e + (0, h, 0))), (.056, .036, .05), T @ [0, -.030, .009]), (on(b, *(e - (0, h, 0))), (.056, .030, .05), T @ [0, .020, .009])]; d = faces.push(v, shut, skin); out[f"AK_{no:02d}_EyeBlink{side}"] = d; out[f"AK_{no + 10:02d}_EyeSquint{side}"] = d * .42; out[f"AK_{no + 12:02d}_EyeWide{side}"] = -.18 * d
    return out


def care(b, v):
    q = seen(b, v); w = .75 + 4.5 * np.exp(-(np.linalg.norm((q - [0, -.03, .11]) / [.14, .15, .10], axis=1)) ** 4)
    for s in ("L ", "R "): w += 2.2 * np.exp(-(np.linalg.norm(v - b.at(s + "Hand", .14), axis=1) / .19) ** 4) + .9 * np.exp(-(np.linalg.norm(v - b[s + "Foot"] - (0, -.09, .08), axis=1) / .24) ** 4)
    return w


def sheets(b, c, bone): return np.where(np.char.startswith(bone.astype(str), "Head"), "head", "body")


# ---------------------------------------------------------------- leaves and moss: flat strips, each with a picture of its own
def painted(shape):
    """Turns a drawing in the unit square (x across, y from the root to the tip) into what fur.locks wants."""
    def draw(C, A, Z, r, over):
        H, W = A.shape
        def fill(points, colour, height=.6, line=0): q = np.round(np.asarray(points, float) * [W, H] * 8).astype(np.int32).reshape(-1, 1, 2); [cv2.fillPoly(x, [q], y, cv2.LINE_AA, 3) if not line else cv2.polylines(x, [q], False, y, max(int(line * W), 1), cv2.LINE_AA, 3) for x, y in ((C, [float(c) for c in colour]), (A, 1.0), (Z, float(height)))]  # noqa: E306
        shape(fill, r)
    return draw


def blade(dry):
    def shape(fill, r):
        t = np.linspace(0, 1, 30); w = np.where(t < .30, .20 + .26 * step(0, .30, t), .46 * (1 - np.clip((t - .30) / .70, 0, 1) ** 2.4)) + .012; a, m, z = ((.380, .305, .180), (.620, .525, .340), (.430, .320, .190)) if dry else ((.120, .165, .062), (.300, .390, .160), (.500, .420, .220))
        for i in range(29):
            c = mix(np.array(a), np.array(m), step(0, .45, t[i])) if t[i] < .8 else mix(np.array(m), np.array(z), step(.80, .97, t[i]))
            for s, k in ((-1, 1.18), (1, .80)): fill([(.5, t[i]), (.5 + s * w[i], t[i]), (.5 + s * w[i + 1], t[i + 1] + .004), (.5, t[i + 1] + .004)], c * k, .5 + .3 * (s < 0))
        for j in np.linspace(-.86, .86, 11): fill(np.column_stack([.5 + j * w, t])[1:-2], np.array(m) * (1.25 if j < 0 else .55), .75 if j < 0 else .3, .012)
        fill(np.column_stack([.5 + 0 * t, t])[:-1], np.array(m) * 1.5, .95, .022)
    return painted(shape)


def fern(fill, r):
    for i in range(19):
        y = .05 + .90 * i / 19; l = .46 * np.sin(np.pi * (.16 + .80 * i / 19)) ** .8
        for s in (-1, 1): h = y + (.012 if s > 0 else 0); a = np.linspace(0, np.pi, 8); fill([(.5 + s * l * (1 - np.cos(q)) / 2, h + .055 * (1 - np.cos(q)) / 2 - .017 * np.sin(q) * z) for z in (1, -1) for q in (a if z > 0 else a[::-1])], np.array([.220, .300, .115]) * r.uniform(.7, 1.5), r.uniform(.4, .8))
    fill([(.5, 0), (.5, .97)], (.20, .15, .08), .9, .025)


def leaves(flowers):
    def shape(fill, r):
        fill([(.5, 0), (.46, .3), (.54, .6), (.5, .95)], (.19, .13, .08), .5, .03)
        for i in range(9):
            y, s = .06 + .092 * i, 1 if i % 2 else -1; l = .44 * r.uniform(.75, 1.05); a = np.linspace(0, np.pi, 9); c = np.array([.150, .250, .090]) * r.uniform(.75, 1.45); q = [(.5 + s * l * (1 - np.cos(v)) / 2, y + .085 * (1 - np.cos(v)) / 2 - z * .034 * np.sin(v) ** .8) for z in (1, -1) for v in (a if z > 0 else a[::-1])]; fill(q, c, r.uniform(.45, .8)); fill([(.5, y), (.5 + s * l * .9, y + .078)], c * 1.7, .9, .012)
        for x, y in ((.30, .30), (.68, .55), (.38, .80)) if flowers else ():
            for k in range(5): a = np.radians(72 * k + 20 * y); c = np.array([x + .115 * np.cos(a), y + .058 * np.sin(a)]); fill([c + (.105 * np.cos(v), .052 * np.sin(v)) for v in np.linspace(0, 6.28, 12)], np.array([.960, .720, .090]) * r.uniform(.82, 1.05), .85)
            fill([(x + .07 * np.cos(v), y + .034 * np.sin(v)) for v in np.linspace(0, 6.28, 10)], (.800, .420, .030), .5)
    return painted(shape)


def peel(fill, r):
    x = np.linspace(.08, .92, 15); e = .62 + .30 * r.random(15); e[r.integers(15)] = .97; fill([(.10, 0), (.90, 0)] + [(q, h) for q, h in zip(x[::-1], e)], (.400, .390, .355), .5)
    for i in range(46): q = r.uniform(.10, .90); h = np.interp(q, x, e[::-1]) * r.uniform(.6, 1); g = r.uniform(.0, .3); fill([(q, g), (q + r.normal() * .03, (g + h) / 2), (q + r.normal() * .03, h)], np.array([.450, .440, .400]) * r.uniform(.40, 1.50), r.uniform(.2, .9), r.uniform(.012, .035))


CELLS = (4, 2); WEB = dict(waves=2.4, fray=.50, early=.30, start=.12)
STYLES = [dict(tones=((.085, .118, .042), (.215, .285, .110)), draw=blade(False)), dict(tones=((.300, .235, .130), (.520, .430, .265)), draw=blade(True)), dict(tones=((.285, .315, .245), (.600, .635, .535)), count=170, clumps=5, wave=.10, curly=.050, thick=2.7, long=.45, **WEB), dict(tones=((.225, .255, .180), (.490, .530, .405)), count=140, clumps=4, wave=.12, curly=.060, thick=2.9, long=.55, **WEB),
          dict(tones=((.110, .150, .057), (.200, .260, .100)), draw=painted(fern)), dict(tones=((.105, .185, .062), (.140, .230, .080)), draw=leaves(False)), dict(tones=((.200, .190, .170), (.300, .290, .258)), draw=painted(peel)), dict(tones=((.105, .185, .062), (.500, .400, .080)), draw=leaves(True))]


def falling(b):
    """What is down for a thing on each bone once he stands in his stance, seen from the body at rest: so moss hangs straight in the game and not only here."""
    path = os.path.join(bd.ROOT, "assets/anim/thicket/stance.dfa"); m = b.mesh()
    if not os.path.exists(path): return lambda bone: np.array([0, -1.0, 0])
    c = bd.dfio.Clip.load(path); _, Q = bd.dfio.fk(m, c.hip[30:31], c.rot[30:31]); R = bd.dfio.to_mat(np.asarray(Q)[0]); return lambda bone: b.R[bd.B[bone]] @ R[bd.B[bone]].T @ np.array([0, -1.0, 0])


def strips(P, X, w, cell):
    """Strips from their middle lines: points (n, 4, 2, 3) and their places in the picture."""
    v = np.stack([P - X * w[..., None] / 2, P + X * w[..., None] / 2], 2); n = len(P); cx, cy = cell % CELLS[0], cell // CELLS[0]; u = np.stack([(cx + .03) / CELLS[0], (cx + .97) / CELLS[0]], 1); t = (cy[:, None] + .01 + .98 * np.array([0, .34, .67, 1.0])) / CELLS[1]; uv = np.zeros((n, 4, 2, 2)); uv[..., 0] = u[:, None]; uv[..., 1] = t[:, :, None]; return v, uv


def coat(b, f, v, t, vn):
    """Everything flat that grows on him or hangs from him."""
    out = []; r = np.random.default_rng(2); drop = falling(b); names = sorted({x for x in f.bone if x}); mine = np.array([n.split("+")[0] for n in names])[f.nearest(v, names).argmin(1)]
    for g in palmetto(b, f): P, X, w, N, cell = g["blades"]; p, uv = strips(P, np.repeat(X[:, None], 4, 1), w, cell); out.append(dict(p=p, uv=uv, n=np.broadcast_to(N[:, None, None], p.shape).copy(), root=g["root"], bone=g["bone"], shade=(.62, .85, 1, 1), soft=(0, .03, .08, .16)))

    def grow(mask, count, long, wide, cells, seed, bone=None, lift=.2, fall=.9, flow=None, shade=(.62, .84, .96, 1), soft_=(0, .10, .28, .55), curl=.08, twist=.5):
        i, u, p = fur.scatter(v, t, mask + 1e-9, count, seed); nn = np.einsum("nij,ni->nj", vn[t[i]], u); nn /= np.linalg.norm(nn, axis=1, keepdims=True); m = len(p); g = drop(bone) if bone else np.array([0, -1.0, 0]); way = np.tile(g if flow is None else np.asarray(flow, float), (m, 1)) if flow is None or np.ndim(flow) == 1 else flow(p, nn)
        P, uv, N = fur.grow(f, p, nn, way, r.uniform(*long, m), r.uniform(*wide, m), np.full(m, lift), np.full(m, fall), r.choice(cells, m), CELLS, seed, curl=curl, off=.010, thick_end=.95, up=g, twist=twist, calm=.55); out.append(dict(p=P, uv=uv, n=N, root=p, shade=shade, soft=soft_))
    for bone, count, long in (("L Forearm", 17, (.16, .34)), ("R Forearm", 21, (.18, .40)), ("L UpperArm", 15, (.16, .36)), ("R UpperArm", 15, (.14, .30)), ("L Thigh", 6, (.10, .20)), ("R Thigh", 8, (.12, .22))): grow((mine == bone) * step(.35, .75, vn @ drop(bone)), count, long, (.055, .115), (2, 2, 3), 60 + count, bone)          # curtains under the arms and thighs
    body = np.isin(mine, list(SPINE)); grow(body * step(.05, .45, vn @ drop("Spine2")) * step(1.25, 1.45, v[:, 1]), 18, (.14, .30), (.060, .120), (2, 3), 71, "Spine2"); grow(body * step(1.62, 1.75, v[:, 1]) * step(-.10, -.22, v[:, 0]) * step(.3, -.3, vn[:, 1]) * step(-.02, -.10, v[:, 2]), 20, (.18, .38), (.070, .130), (2, 2, 3), 72, "Spine2", lift=.35); grow(body * step(-.5, -.8, vn[:, 2]) * step(1.05, 1.25, v[:, 1]), 14, (.16, .34), (.070, .120), (2, 3), 73, "Spine2", lift=.25);           # from his ribs, the high shoulder and his back
    q, w = fd.curve(BRANCH, 30, THICK); m = 9; i = np.linspace(8, 28, m).astype(int); g = drop("Spine2"); L = r.uniform(.09, .20, m); T = np.array([0, .34, .67, 1.0]); P = (q[i] - g * -.006)[:, None] + g * (L[:, None] * T)[..., None] + (r.normal(size=(m, 1, 3)) * .05 * T[None, :, None] ** 2); a = r.uniform(0, 3.14, m); X = np.stack([np.cos(a), 0 * a, np.sin(a)], 1); p, uv = strips(P, np.repeat(X[:, None], 4, 1), r.uniform(.07, .13, m)[:, None] * np.array([.7, 1, 1, .85]), r.choice([2, 2, 3], m)); out.append(dict(p=p, uv=uv, n=np.broadcast_to(np.cross(X, g)[:, None, None], p.shape).copy(), root=q[i], bone="Spine2", shade=(.75, .9, 1, 1), soft=(0, .14, .36, .70)))          # and from the branch: short, or it hangs in front of his face when he stands on the left
    top = step(.25, .75, vn[:, 1]) * (green(v, vn[:, 1]) * .8 + .2) * step(.30, .55, v[:, 1]) * (1 - step(.05, .40, near(seen(b, v), (0, -.03, .14), (.20, .17, .15)))); grow(top * (1 + 1.5 * (v[:, 1] > 1.5)), 190, (.055, .135), (.028, .050), (4, 4, 5), 81, lift=.62, fall=.16, flow=lambda p, n: n * [1, .3, 1] + r.normal(size=n.shape) * .8, soft_=(0, .02, .05, .10), curl=.5)          # ferns on everything that lies flat
    away = lambda p, n: np.stack([b.R[bd.B[x]][:, 0] if any(k in x for k in fur.LIMBS) else np.array([0, -1.0, 0]) for x in mine[_nearest(v, p)]])  # noqa: E731
    head_ = np.isin(mine, ["Head", "Neck"]); hands = np.array([("Hand" in x) or ("Finger" in x) or ("Toe" in x) or ("Foot" in x) for x in mine]); grow((~hands) * (1 - .92 * head_) * step(.10, .20, v[:, 1]), 120, (.070, .150), (.026, .050), (6,), 91, lift=.06, fall=.03, flow=away, shade=(.45, .8, 1, 1), soft_=(0, 0, .01, .02), curl=.10, twist=.30)          # bark that peels
    stem = vine(b, f)[1]; i = np.arange(1, len(stem) - 1); d = stem[i + 1] - stem[i - 1]; d /= np.linalg.norm(d, axis=1, keepdims=True); o = stem[i] * [1, 0, 1]; o /= np.linalg.norm(o, axis=1, keepdims=True); m = len(i); s = np.cross(d, o); k = r.uniform(-1, 1, m)[:, None]; way = o * .55 + s * k + d * .35; way /= np.linalg.norm(way, axis=1, keepdims=True); L = r.uniform(.09, .17, m); P = stem[i][:, None] + way[:, None] * (L[:, None] * T)[..., None] + np.array([0, -1.0, 0]) * (L * .35)[:, None, None] * (T ** 2)[None, :, None]; X = np.cross(o, way); X /= np.linalg.norm(X, axis=1, keepdims=True); p, uv = strips(P, np.repeat(X[:, None], 4, 1), np.repeat(r.uniform(.055, .085, m)[:, None], 4, 1), np.where(r.random(m) < .42, 7, 5)); N = o + (0, .4, 0); out.append(dict(p=p, uv=uv, n=np.broadcast_to((N / np.linalg.norm(N, axis=1, keepdims=True))[:, None, None], p.shape).copy(), root=stem[i], shade=(.7, .9, 1, 1), soft=(0, .03, .08, .16)))          # the jessamine and its flowers
    for g in out: g["p"] = np.maximum(g["p"], [-9, -.004, -9])          # nothing reaches into the ground
    return out


def _nearest(v, p):
    from scipy.spatial import cKDTree
    return cKDTree(v).query(p)[1]


MATERIAL = {"body": "metal=0 flags=char", "head": "glowk=9 metal=0 flags=char,twoside"}; HAIR = "rough=0.8 metal=0 flags=char,alpha,twoside"; SCALE = {}; BIND = {"soft": .028, "rounds": 6, "much": .6}
