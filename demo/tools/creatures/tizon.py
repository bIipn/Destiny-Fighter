"""Tizon: a heap of burnt mesquite and slag that climbed out of a flare pit. Leaning, top heavy, a small low steer's head between the shoulders, one horn still standing and one broken off."""
import sys

import numpy as np

import body as bd
import char
import cover
import field as fd
from noise import mix, soft, step

ID = "tizon"; PARTS = ("core", "wood", "slag", "horn", "face")


def bones():
    b = bd.Body(clav=(0.12, 1.57, -0.04), shoulder=0.26, upper=0.35, fore=0.36, thigh=(0.175, 0, 0), leg=0.40, calf=0.36, neck=(0, 0.13, 0.11), head=(0, 0.04, 0.10), spine=(0.13, 0.17, 0.18), hand=1.5, foot=1.35)
    b.face(eye=on(b, .086, .062, .125), lip=on(b, 0, -.085, .33), cheek=on(b, .09, -.01, .15), brow=on(b, .10, .10, .11), nose=on(b, 0, .03, .37)); return b


TILT = fd.turned(24, 0, 0).T          # the head hangs, forehead first, like a bull that is about to come


def on(b, x, y, z): return b["Head"] + (0, .055, .02) + TILT @ np.array([x, y, z], float)


def torso(f, b):
    """The hot core, and round it the logs it was built from."""
    f.egg((0, 1.40, -0.06), (0.32, 0.28, 0.20), k=.08, bone="Spine2", part="core"); f.egg((0, 1.12, 0.02), (0.24, 0.24, 0.20), k=.08, bone="Spine1", part="core"); f.egg((0, 0.93, 0.0), (0.25, 0.14, 0.18), k=.06, bone="Pelvis", part="core")
    def log(points, r0, r1, bone, seed, n=8, wander=.04, k=.014): p, r = cover.branch(points, r0, r1, seed, n, wander); f.line(p, r, k=k, bone=bone, part="wood")  # noqa: E306
    # chest: two halves of a trunk leaning on each other, not quite level
    log([(.40, 1.66, .03), (.27, 1.52, .125), (.11, 1.30, .165), (.055, 1.20, .16)], .125, .085, "Spine2", 1); log([(-.40, 1.60, .04), (-.26, 1.47, .13), (-.115, 1.27, .16), (-.09, 1.16, .15)], .13, .095, "Spine2", 2)
    log([(.16, 1.64, .06), (.10, 1.50, .13), (.02, 1.34, .16)], .075, .05, "Spine2", 3); log([(-.18, 1.62, .06), (-.10, 1.47, .125), (-.035, 1.36, .15)], .07, .05, "Spine2", 4)
    # flanks and belly: the lower ends of the pile
    for s, sd in ((1, 11), (-1, 15)):
        log([(s * .38, 1.46, -.02), (s * .33, 1.22, .02), (s * .235, .97, .05)], .115, .08, "Spine1", sd); log([(s * .31, 1.42, -.17), (s * .27, 1.18, -.13), (s * .21, .92, -.09)], .115, .09, "Spine1", sd + 1)
        log([(s * .20, 1.25, .12), (s * .165, 1.05, .165), (s * .12, .86, .13)], .078, .07, "Spine1", sd + 2); log([(s * .27, 1.02, -.05), (s * .24, .90, .02), (s * .19, .80, .09)], .085, .06, "Pelvis", sd + 3)
    log([(.05, 1.22, .15), (.04, 1.06, .20), (.015, .86, .155)], .062, .07, "Spine1", 21); log([(-.06, 1.20, .16), (-.055, 1.04, .195), (-.075, .87, .15)], .058, .05, "Spine1", 22)
    for x, y, r, sd in ((-.06, 1.66, .115, 23), (.10, 1.60, .105, 24), (-.20, 1.62, .11, 25)): log([(x, y, -.20), (x * .8, 1.30, -.20), (x * .75, .98, -.13)], r, r * .8, "Spine2", sd)


def heap(f, b):
    """What stands above the head: on his left the stump of a tree with snapped branches, on his right slag that ran down and froze."""
    for pts, r0, r1, sd, n in (([(.08, 1.38, -.17), (.24, 1.64, -.16), (.38, 1.84, -.16), (.455, 1.965, -.17)], .175, .135, 5, 9), ([(.36, 1.80, -.14), (.52, 1.93, -.09), (.57, 2.06, -.10)], .075, .040, 1, 7), ([(.27, 1.76, -.20), (.215, 1.93, -.27), (.24, 2.08, -.32)], .075, .038, 2, 7), ([(.42, 1.72, -.20), (.60, 1.78, -.28), (.69, 1.86, -.30)], .06, .03, 3, 7), ([(.33, 1.66, -.04), (.42, 1.79, .04), (.43, 1.87, .06)], .055, .026, 4, 6), ([(.16, 1.58, -.20), (.10, 1.76, -.25), (.11, 1.88, -.27)], .06, .034, 6, 6)):
        p, r = cover.branch(pts, r0, r1, sd, n, 0.05); f.line(p, r, k=.03, bone="Spine2", part="wood")
    for c, s, a in (((-.19, 1.68, -.12), (.19, .15, .18), 8), ((-.36, 1.72, -.10), (.15, .12, .16), -20), ((-.27, 1.81, -.16), (.12, .085, .12), 12), ((-.46, 1.64, -.05), (.12, .12, .14), -35), ((-.10, 1.75, -.12), (.10, .07, .11), 10), ((-.31, 1.60, .07), (.12, .10, .09), -10), ((-.38, 1.80, -.20), (.07, .06, .08), 0)): f.egg(c, s, k=.03, turn=(8, 15, a), bone="Spine2", part="slag")
    r = np.random.default_rng(4)
    for i in range(9): x = -.10 - .045 * i + r.normal() * .01; z = .10 + .02 * r.normal() - .009 * i; y = 1.60 + .05 * np.sin(i * 1.7); l = r.uniform(.07, .20); f.line([(x, y, z - .03), (x - .004, y - l * .6, z + .018), (x - .006, y - l, z + .014)], [.03, .021, .026], k=.022, bone="Spine2", part="slag")


def arms(f, b):
    for s, side in ((1, "L "), (-1, "R ")):
        sh, el, wr = b[side + "UpperArm"], b[side + "Forearm"], b[side + "Hand"]; X = b.R[bd.B[side + "Forearm"]][:, 0]; back = b.R[bd.B[side + "Forearm"]][:, 1]
        f.egg(sh + (s * .02, .01, 0), (.13, .13, .14), k=.05, bone=side + "UpperArm", part="core"); f.cone(sh, el, .095, .085, k=.04, bone=side + "UpperArm", part="core"); f.cone(el, wr, .095, .08, k=.04, bone=side + "Forearm", part="core")
        cover.strands(f, sh, el, .088, .078, 4, .074, side + "UpperArm", "wood", 31 + s, twist=s * 75, side=(0, 0, 1), over=(.10, .03)); cover.strands(f, el, wr, .088, .092, 5, .066, side + "Forearm", "wood", 41 + s, twist=-s * 95, side=(0, 0, 1), over=(.16, .02), swell=.3)
        f.egg(el + back * .055, (.075, .07, .08), k=.03, bone=side + "Forearm", part="slag"); p, r = cover.branch([el + back * .05 - X * .02, el + back * .13 - X * .07, el + back * .17 - X * .14], .045, .016, 50 + s, 5); f.line(p, r, k=.02, bone=side + "Forearm", part="wood")
        # shoulder caps: a burl with stubs, and a boulder of slag
        if s > 0: f.egg(sh + (.03, .045, .0), (.165, .15, .165), k=.02, turn=(0, 0, -25), bone="L Clavicle", part="wood"); f.egg(sh + (.09, -.03, .09), (.08, .09, .07), k=.03, bone="L Clavicle", part="wood")
        else:
            for c, r in (((-.02, .06, .0), .165), ((-.11, .0, .05), .11), ((-.09, .01, -.08), .11), ((.0, .09, .09), .09), ((-.12, .09, -.01), .07)): f.egg(sh + c, (r, r * .86, r), k=.03, turn=(0, 0, 25), bone="R Clavicle", part="slag")


def hands(f, b):
    """Three thick fingers and a thumb, in blocks like coal."""
    for s, side in ((1, "L "), (-1, "R ")):
        X, Y, Z = b.R[bd.B[side + "Hand"]].T; w = b[side + "Hand"]; part = "wood" if s > 0 else "slag"; frame = np.stack([X, Y, Z])
        f.slab(w + X * .07, (.095, .034, .078), round=.03, k=.03, turn=frame, bone=side + "Hand", part="core")
        for q, r, l in ((-.055, .040, .165), (.0, .046, .175), (.055, .042, .165)): f.cone(w + Z * q * .8 - X * .02 - Y * .018, w + X * l * .82 + Z * q * 1.1 - Y * .014, r, r * .92, k=.012, bone=side + "Hand", part=part)
        for fi, r in ((0, .037), (1, .036), (2, .038), (4, .036)):
            j = [b[f"{side}Finger{fi}"], b[f"{side}Finger{fi}1"], b[f"{side}Finger{fi}2"]]; x = b.R[bd.B[f"{side}Finger{fi}2"]][:, 0]; j.append(j[2] + x * .045); start = w + X * .02 if fi == 0 else j[0] - X * .02; f.cone(start, j[0], r, r * .95, k=.015, bone=side + "Hand" if fi else side + "Finger0", part=part)
            for g in range(3): bone = f"{side}Finger{fi}{g if g else ''}"; u = r * (1 - .1 * g); f.cone(j[g], j[g + 1], u, u * .93, k=.006, flat=(.95, 1.05), side=b.R[bd.B[bone]][:, 1], bone=bone, part=part)


def legs(f, b):
    for s, side in ((1, "L "), (-1, "R ")):
        hp, kn, an, to = b[side + "Thigh"], b[side + "Calf"], b[side + "Foot"], b[side + "Toe0"]; fw = (0, 0, 1)
        f.cone(hp, kn, .13, .09, k=.05, bone=side + "Thigh", part="core"); f.cone(kn, an, .09, .08, k=.04, bone=side + "Calf", part="core")
        cover.strands(f, hp, kn, .115, .080, 5, .082, side + "Thigh", "wood", 61 + s, twist=s * 55, side=fw, over=(.05, .04)); cover.strands(f, kn, an, .080, .090, 5, .066, side + "Calf", "wood", 71 + s, twist=-s * 60, side=fw, over=(.02, .06), swell=.3)
        f.egg(kn + (0, .015, .085), (.082, .095, .065), k=.02, bone=side + "Calf", part="slag"); f.egg(kn + (s * .035, .09, .085), (.06, .05, .05), k=.02, bone=side + "Thigh", part="slag")
        d = to - an; d[1] = 0; d /= np.linalg.norm(d); a = np.array([an[0], .058, an[2]]); sd = np.array([d[2], 0, -d[0]]); down = np.array([0, 1.0, 0])
        f.cone(a - d * .06, a + d * .12, .08, .07, k=.04, flat=(1.35, .8), side=sd, bone=side + "Foot", part="slag"); f.egg(an + (0, -.02, 0), (.11, .10, .12), k=.05, bone=side + "Foot", part="slag")
        for i, (q, l) in enumerate(((-.095, .24), (-.03, .30), (.045, .285), (.11, .21), (-.10, -.12), (.09, -.13))): f.line(np.stack([an + d * .05 * np.sign(l) + sd * q * .5 - down * .05, a + d * l * .55 + sd * q * 1.05 + down * .012, a + d * l * .85 + sd * q * 1.3 - down * .012, a + d * l + sd * q * 1.45 - down * .035]), [.062, .054, .040, .022], k=.02, bone=side + ("Toe0" if l > 0 else "Foot"), part="wood")


def head(f, b):
    P = lambda x, y, z: on(b, x, y, z); R = TILT.T; put = dict(bone="Head", part="face")  # noqa: E731
    f.cone((0, 1.50, -.02), P(0, -.03, -.03), .17, .11, k=.05, bone="Neck", part="core")
    for s, sd in ((1, 81), (-1, 84)):       # the neck: roots that hold the head
        for x0, y0, z0, x1, y1, z1, r in ((.21, 1.60, .02, .085, -.02, -.02, .062), (.17, 1.46, .13, .06, -.085, .03, .055)): p, q = cover.branch([(s * x0, y0, z0), (np.array([s * x0, y0, z0]) + P(s * x1, y1, z1)) / 2 + (s * .02, -.01, .0), P(s * x1, y1, z1)], r, r * .8, sd + int(y0 * 10) % 3, 6, .03); f.line(p, q, k=.02, bone="Neck", part="wood")
    f.egg(P(0, .03, .03), (.115, .095, .14), k=.03, turn=R, **put); f.slab(P(0, .085, .085), (.088, .022, .115), round=.02, k=.03, turn=fd.turned(24 - 9, 0, 0), **put)          # skull and flat forehead
    f.cone(P(-.10, .115, -.03), P(.10, .12, -.03), .052, .055, k=.03, **put)                                                                                                  # the ridge the horns grow from
    f.cone(P(0, .022, .12), P(0, .002, .30), .092, .070, k=.035, flat=(1.02, .92), side=(1, 0, 0), **put); f.egg(P(0, .010, .335), (.082, .054, .045), k=.02, turn=R, **put)      # snout and nose pad
    f.cone(P(0, .083, .15), P(0, .055, .30), .026, .018, k=.03, **put)
    f.egg(P(.098, .092, .105), (.050, .026, .062), k=.014, turn=fd.turned(24, 28, 16), both=True, **put); f.egg(P(.094, .012, .115), (.036, .032, .085), k=.02, turn=fd.turned(24, 18, 0), both=True, **put)   # brow and cheek bone
    f.egg(P(.100, .055, .128), (.034, .024, .040), k=.012, turn=fd.turned(24, 32, 0), op=fd.CUT, both=True)                                                                       # eye hollow
    f.egg(P(.050, .020, .372), (.017, .014, .026), k=.008, turn=fd.turned(24, 30, 35), op=fd.CUT, both=True); f.stroke([P(.075, .034, .345), P(.082, .004, .33), P(.066, -.02, .345)], .016, -.008, both=True)
    f.cone(P(.088, -.052, .03), P(.050, -.088, .26), .050, .042, k=.03, both=True, **put); f.egg(P(0, -.088, .285), (.070, .036, .050), k=.03, turn=R, **put); f.egg(P(0, -.06, .12), (.07, .05, .12), k=.03, turn=R, **put)        # jaw
    f.slab(P(0, -.048, .27), (.095, .0095, .125), round=.009, k=.010, turn=R, op=fd.CUT); f.egg(P(0, -.050, .20), (.055, .034, .12), k=.02, turn=R, op=fd.CUT)
    for s in (1, -1): f.cone(P(s * .10, .02, -.02), P(s * .175, .005, -.045), .028, .017, k=.02, flat=(1.2, .6), side=(0, 1, 0), bone="Head", part="wood")          # what is left of the ears


def horns(b):
    """The two horns: line and thickness. The left one still stands, the right one is a splintered stump."""
    q = b["Head"]; return {"L": fd.curve(np.array([on(b, .085, .12, -.03), on(b, .165, .15, -.035), q + (.285, .20, .06), q + (.365, .29, .09), q + (.375, .405, .085), q + (.335, .50, .05)]), 24, np.array([.056, .054, .046, .037, .025, .012])), "R": fd.curve(np.array([on(b, -.085, .12, -.03), on(b, -.16, .145, -.035), q + (-.245, .175, .045)]), 9, np.array([.056, .053, .047]))}


def sculpt(b):
    f = fd.Field(PARTS); torso(f, b); heap(f, b); arms(f, b); hands(f, b); legs(f, b); head(f, b)
    for s, (p, r) in horns(b).items(): f.line(p, r, k=.015, bone="Head", part="horn")
    return f


def relief(f, p, M, own, fine):
    """How far the skin stands out or goes in at each point, and what the painter wants to know about it."""
    q = f.local(p, own); wood, slg, face, hrn, core = (M[:, PARTS.index(n)] for n in ("wood", "slag", "face", "horn", "core")); near = np.where(np.isin(own, HANDS(f)), .62, 1.0)[:, None]
    h1, crack, idn = char.crust(q / near, .046, .085, 5, own, .009); h = (wood * .020 * near[:, 0] + face * .006) * h1; s1, pit = char.slag(p, 7); h = h + slg * .013 * s1 + core * .012 * soft(p, 14, 2); out = {"crack": crack, "block": idn, "pit": pit}
    if fine: h2, c2, i2 = char.crust(q / near, .017, .026, 9, own, .004); h = h + (wood * .0035 + face * .0035) * h2 + (wood + face) * .0012 * soft(q * [1, 6, 6], 60, 3) + slg * .0012 * soft(p, 90, 3) + hrn * (.0016 * soft(q * [3.2, 1, 1], 26, 2) + .0008 * soft(q * [1, 7, 7], 60, 2)); out.update(small=c2)
    return h, out


def HANDS(f): return [i for i, n in enumerate(f.bone) if n and ("Finger" in n or "Hand" in n)]


if __name__ == "__main__":
    import look
    import surface as sf
    b = bones(); f = sculpt(b); lo, hi = f.box(); print(len(f.rows), "shapes", np.round(lo, 2), np.round(hi, 2)); step_ = float(sys.argv[2]) if len(sys.argv) > 2 else 0.008; rough = len(sys.argv) > 3
    def shape(p): d, M, own = f(p); return d if rough else d - relief(f, p, M, np.maximum(own, 0), False)[0]  # noqa: E306
    v, t = sf.skin(shape, lo, hi, step_); v, t = sf.biggest(v, t); print(len(t), "triangles", np.round(v.min(0), 2), np.round(v.max(0), 2))
    look.clay(v, t, sys.argv[1], sides=("front", "34", "right", "back"), size=(560, 620)); look.clay(v, t, sys.argv[1].replace(".png", "_head.png"), sides=("front", "34", "right"), size=(520, 520), centre=b["Head"] + (0, .06, .12), tall=.72)
