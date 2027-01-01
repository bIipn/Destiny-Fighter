"""Tizon: a heap of burnt mesquite and slag that climbed out of a flare pit. Leaning, top heavy, a small low steer's head between the shoulders, one horn still standing and one broken off."""
import sys

import numpy as np
from scipy.spatial import cKDTree

import body as bd
import char
import cover
import faces
import field as fd
import noise
import parts as pt
from noise import mix, soft, step

ID = "tizon"; PICTURES = {"browhorn_head": "head"}; PARTS = ("core", "wood", "slag", "horn", "face")


def bones():
    b = bd.Body(clav=(0.12, 1.57, -0.04), shoulder=0.26, upper=0.35, fore=0.36, thigh=(0.175, 0, 0), leg=0.40, calf=0.36, neck=(0, 0.13, 0.11), head=(0, 0.04, 0.10), spine=(0.13, 0.17, 0.18), hand=1.5, foot=1.35)
    b.face(eye=on(b, *EYE[:3]), lip=on(b, 0, -.085, .29), cheek=on(b, .09, -.01, .14), brow=on(b, .10, .10, .11), nose=on(b, 0, .03, .30)); b.loose(LOOSE, np.array([.35, .955, .22]) + np.array([(0, 0, 0), (.012, -.105, .01), (.016, -.21, .014), (.018, -.315, .014)]), "Pelvis"); return b


TILT = fd.turned(20, 0, 0).T; HEAD = 1.27; BIG = HEAD / 1.17          # the head hangs, forehead first, like a bull that is about to come
SEAT = np.array([0, .085, .070])                 # where it sits on its bone: well in front of the chest, because everybody sees him from the side
LONG = 1.08                                      # a steer's muzzle is long: everything in front of the eyes is drawn out by this much
EYE = (.092, .050, .120, 40)                     # where the left eye sits in the head, and how far it looks to the side


def on(b, x, y, z):
    """A place on the head, told in head units: to his left, up, forward."""
    return b["Head"] + SEAT + TILT @ np.array([x, y, z if z < .12 else .12 + (z - .12) * LONG], float) * HEAD


def seen(b, p):
    """The other way round: which place on the head is this?"""
    q = (p - b["Head"] - SEAT) @ TILT / HEAD; q[..., 2] = np.where(q[..., 2] < .12, q[..., 2], .12 + (q[..., 2] - .12) / LONG); return q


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


CHIMNEY = np.array([(.36, 1.80, -.165), (.435, 1.945, -.180), (.500, 2.080, -.200)])          # the hollow in the stump: fire burnt it out from below


def heap(f, b):
    """What stands above the head: on his left the hollow stump of a tree, broken off and still burning inside like a chimney; on his right slag that ran down and froze."""
    for pts, r0, r1, sd, n in (([(.08, 1.38, -.17), (.24, 1.62, -.16), (.36, 1.80, -.165), (.455, 1.985, -.187)], .175, .152, 5, 9), ([(.42, 1.70, -.20), (.60, 1.74, -.29), (.74, 1.84, -.35)], .066, .030, 3, 7), ([(.33, 1.66, -.04), (.42, 1.76, .04), (.44, 1.81, .07)], .055, .030, 4, 6), ([(.16, 1.56, -.22), (.09, 1.68, -.31), (.07, 1.76, -.37)], .066, .036, 6, 6)):
        p, r = cover.branch(pts, r0, r1, sd, n, 0.05); f.line(p, r, k=.03, bone="Spine2", part="wood")
    f.line(CHIMNEY, [.062, .098, .150], k=.018, op=fd.CUT); r = np.random.default_rng(12); up = CHIMNEY[2] - CHIMNEY[1]; up /= np.linalg.norm(up); u = np.cross(up, (0, 0, 1.0)); u /= np.linalg.norm(u); w = np.cross(up, u); e = np.array([.448, 1.972, -.186])
    for i, a in enumerate(np.linspace(0, 6.283, 13)[:-1]):          # the rim: splinters, long at the back, short in front
        d = np.cos(a) * u + np.sin(a) * w; l = .035 + .085 * np.clip(.5 - .8 * d[2] - .3 * d[0], 0, 1) + r.uniform(0, .045); q = e + d * .122; f.cone(q - up * .05, q + up * l + d * r.uniform(-.004, .020), .034, .006, k=.010, flat=(1.0, .55), side=np.cross(up, d), bone="Spine2", part="wood")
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
        hoof(f, side, an, to)


def hoof(f, side, an, to):
    """Cloven, like a steer's: the shin runs forward into two claws of burnt horn with a split between them, flat underneath; two small ones hang behind."""
    d = to - an; d[1] = 0; d /= np.linalg.norm(d); w = np.array([d[2], 0, -d[0]]); up = np.array([0, 1.0, 0]); at = lambda ahead, across, high: np.array([an[0], 0, an[2]]) + d * ahead + w * across + up * high; foot, toe = dict(bone=side + "Foot"), dict(bone=side + "Toe0")  # noqa: E731
    f.egg(an + d * .005 - up * .005, (.100, .095, .110), k=.05, part="wood", **foot); f.cone(at(.015, 0, .150), at(.085, 0, .120), .094, .088, k=.04, part="wood", **foot); f.cone(at(.055, 0, .070), at(.120, 0, .100), .070, .078, k=.03, flat=(1, .9), side=d, part="core", **foot)
    for q in (-1, 1):
        f.cone(at(.105, q * .058, .128), at(.158, q * .068, .030), .062, .078, k=.010, flat=(1.42, .80), side=d, part="horn", **toe); f.egg(at(.190, q * .058, .016), (.056, .066, .124), k=.030, turn=np.stack([w, up, d]), part="horn", **toe)          # the wall, and its tip
        f.line([at(.040, q * .050, .150), at(.110, q * .066, .145), at(.180, q * .054, .116)], [.030, .032, .020], k=.016, part="wood", **foot)          # the ragged edge of the hide above it
        f.cone(at(-.075, q * .052, .120), at(-.118, q * .060, .066), .032, .019, k=.010, part="horn", **foot); f.egg(at(-.050, q * .036, .018), (.044, .034, .100), k=.03, turn=np.stack([w, up, d]), part="core", **foot)          # the small claws, and the heel under them
    f.slab(at(.255, 0, .03), (.0085, .100, .125), round=.004, k=.012, turn=np.stack([w, up, d]), op=fd.CUT); f.slab(at(.08, 0, -.104), (.30, .100, .40), round=.004, k=.006, turn=np.stack([w, up, d]), op=fd.CUT)          # the split, and the ground he stands on


def orbit(s, r, n=11):
    """A ring round one eye, in head units."""
    e = np.array([s * EYE[0], EYE[1], EYE[2]]); y = np.radians(s * EYE[3]); u, w = np.array([np.cos(y), 0, -np.sin(y)]), np.array([0, 1.0, 0]); t = np.linspace(0, 2 * np.pi, n); return e + r * (np.cos(t)[:, None] * u + 1.0 * np.sin(t)[:, None] * w), t


def head(f, b):
    """What the fire left of a steer's head: broad flat forehead, deep sockets, the open hole of the nose under two long bones, a jaw with its front teeth."""
    P = lambda x, y, z: on(b, x, y, z); R = TILT.T; put = dict(bone="Head", part="face"); jaw = dict(bone="Head+jaw", part="face")  # noqa: E731
    f.cone((0, 1.50, -.02), P(0, -.03, -.03), .17, .11, k=.05, bone="Neck", part="core")
    for s, sd in ((1, 81), (-1, 84)):       # the neck: roots that hold the head
        for x0, y0, z0, x1, y1, z1, r in ((.21, 1.60, .02, .085, -.02, -.02, .062), (.17, 1.46, .13, .06, -.085, .0, .055)): p, q = cover.branch([(s * x0, y0, z0), (np.array([s * x0, y0, z0]) + P(s * x1, y1, z1)) / 2 + (s * .02, -.01, .0), P(s * x1, y1, z1)], r, r * .8, sd + int(y0 * 10) % 3, 6, .03); f.line(p, q, k=.02, bone="Neck", part="wood")
    f.zoom = BIG
    f.egg(P(0, .026, .005), (.106, .100, .128), k=.04, turn=R, **put); f.slab(P(0, .092, .062), (.080, .016, .094), round=.02, k=.045, turn=fd.turned(20 - 10, 0, 0), **put)          # skull and flat forehead
    f.cone(P(-.10, .118, -.03), P(.10, .124, -.03), .056, .060, k=.05, **put)                                                                                                      # the ridge the horns grow from
    f.cone(P(0, .030, .10), P(0, .000, .222), .074, .044, k=.04, **put)                                                                                                            # the face, narrow in the middle
    f.line([P(.022, .092, .085), P(.023, .073, .165), P(.020, .049, .240), P(.014, .032, .292)], [.025, .022, .017, .006], k=.018, both=True, **put)                                 # two long nose bones, free at the tip
    f.line([P(.078, .000, .120), P(.062, -.016, .195), P(.052, -.024, .262), P(.030, -.036, .318)], [.032, .031, .023, .014], k=.022, both=True, **put); f.egg(P(0, -.043, .280), (.046, .013, .044), k=.018, turn=R, **put)      # upper jaw and the bare gum at its front
    f.egg(P(0, .004, .306), (.033, .027, .082), k=.010, turn=R, op=fd.CUT); f.egg(P(.030, .006, .286), (.020, .016, .040), k=.008, turn=fd.turned(20, 34, 0), op=fd.CUT, both=True)  # the hole of the nose
    for s in (1, -1): q, t = orbit(s, .036); f.line([P(*x) for x in q], .0135 + .0065 * np.clip(np.sin(t), 0, 1), k=.018, **put); f.egg(P(s * EYE[0], EYE[1], EYE[2]), (.027, .026, .038), k=.010, turn=fd.turned(20, s * EYE[3], 0), op=fd.CUT)    # rings of bone round the eyes
    f.line([P(.052, .094, .132), P(.090, .101, .112), P(.120, .088, .074)], [.013, .021, .015], k=.020, both=True, **put)                                                         # a frown
    f.line([P(.118, .018, .080), P(.104, -.006, .142), P(.076, -.012, .200)], [.017, .015, .008], k=.020, both=True, **put); f.egg(P(.120, .058, .010), (.022, .034, .036), k=.03, op=fd.PRESS, width=.03, amount=-.016, both=True)          # cheek bone, hollow temple
    f.line([P(.092, .010, .012), P(.092, -.070, .030), P(.076, -.100, .095), P(.050, -.108, .185), P(.030, -.104, .262)], [.022, .034, .029, .022, .019], k=.022, both=True, **jaw); f.egg(P(0, -.106, .262), (.046, .019, .034), k=.018, turn=R, **jaw); f.egg(P(0, -.092, .15), (.056, .018, .10), k=.02, turn=R, **jaw)          # lower jaw
    f.egg(P(.084, -.022, .040), (.034, .060, .066), k=.03, turn=R, both=True, **put); f.egg(P(.080, -.072, .060), (.030, .040, .064), k=.03, turn=R, both=True, **jaw)          # what is left of his hide: charred cheeks
    f.slab(P(0, -.066, .255), (.12, .0085, .150), round=.008, k=.008, turn=R, op=fd.CUT); f.egg(P(0, -.064, .185), (.050, .024, .110), k=.015, turn=R, op=fd.CUT)
    for x, y, z, u in ((.034, .064, .190, 1), (.050, .036, .200, .8), (.040, .100, .045, .7), (.010, .086, .150, .9)): f.stroke([P(x, y, z - .06), P(x * .92, y - .006, z), P(x * .84, y - .020, z + .05)], .006, -.0045 * u, both=True)      # splits that run with the bone
    for s in (1, -1): f.cone(P(s * .10, .02, -.02), P(s * .175, .005, -.045), .028, .017, k=.02, flat=(1.2, .6), side=(0, 1, 0), bone="Head", part="wood")          # what is left of the ears
    f.zoom = 1.0


def horns(b):
    """The two horns: line and thickness. The left one still stands, the right one is a splintered stump."""
    q = b["Head"] + SEAT; return {"L": fd.curve(np.array([on(b, .080, .12, -.03), on(b, .165, .14, -.030), q + (.330, .175, .030), q + (.425, .235, .130), q + (.445, .345, .235), q + (.415, .475, .300), q + (.355, .590, .315)]), 30, np.array([.064, .062, .056, .048, .038, .026, .011])), "R": fd.curve(np.array([on(b, -.080, .12, -.03), on(b, -.165, .14, -.030), q + (-.300, .170, .030), q + (-.365, .195, .085)]), 11, np.array([.064, .062, .057, .052]))}


def sculpt(b):
    f = fd.Field(PARTS); torso(f, b); heap(f, b); arms(f, b); hands(f, b); legs(f, b); head(f, b)
    for s, (p, r) in horns(b).items(): f.line(p, r, k=.015, bone="Head", part="horn")
    e, d = p[-1], p[-1] - p[-2]; d /= np.linalg.norm(d); r = np.random.default_rng(9); f.egg(e + d * .035, .040, k=.012, op=fd.CUT)          # the broken one ends in splinters
    for i in range(9): t = i / 9 * 6.283; q = np.cross(d, (0, 1.0, .2)); q /= np.linalg.norm(q); u = q * np.cos(t) + np.cross(d, q) * np.sin(t); f.cone(e + u * .030 - d * .02, e + u * r.uniform(.026, .040) + d * r.uniform(.012, .062), .017, .003, k=.006, bone="Head", part="horn")
    f.body = b; f.face_ones = np.array([i for i, x in enumerate(f.part) if x == PARTS.index("face") or x == "face"]); return f


def HANDS(f): return [i for i, n in enumerate(f.bone) if n and ("Finger" in n or "Hand" in n)]


def relief(f, p, M, own, fine):
    """How far the skin stands out or goes in at each point, and what the painter wants to know about it."""
    q = f.local(p, own); hd = np.isin(own, f.face_ones); q[hd] = seen(f.body, p[hd]) @ np.array([[0, 1, 0], [0, 0, 1], [.40, 0, 0.0]]); own = np.where(hd, 0, own); wood, slg, face, hrn, core = (M[:, PARTS.index(n)] for n in ("wood", "slag", "face", "horn", "core")); near = np.where(np.isin(own, HANDS(f)), .62, 1.0)[:, None]; calm = .45 + .75 * step(-.35, .35, soft(p, 3.1, 2, seed=77))
    h1, crack, idn = char.crust(q / near, .046, .085, 5, own, .009); h0, split, plate = char.crust(q / near, .125, .34, 3, own, .020); h = (wood * .020 * near[:, 0] * calm + face * .0065) * h1 + wood * .013 * near[:, 0] * h0; s1, pit = char.slag(p, 7); h = h + slg * .013 * s1 + core * .012 * soft(p, 14, 2); out = {"crack": np.maximum(crack * calm, split * wood), "block": idn, "pit": pit, "split": split * wood, "plate": plate}
    if fine: h2, c2, i2 = char.crust(q / near, .017, .026, 9, own, .004); h = h + (wood * .0035 + face * .0030) * h2 + (wood + face) * .0012 * soft(q * [1, 6, 6], 60, 3) + slg * .0012 * soft(p, 90, 3) + hrn * np.where(p[:, 1] < .30, .0007 * np.sin(p[:, 1] * 340 + 5 * soft(p, 11, 3, seed=32)) + .0042 * soft(p * [26, 2.5, 26], 1, 3, seed=31), .0016 * soft(q * [3.2, 1, 1], 26, 2) + .0008 * soft(q * [1, 7, 7], 60, 2)); out.update(small=c2, tiny=i2, grain=soft(q * [1, 7, 7], 40, 3, seed=3), along=q[:, 0])
    return h, out


# ---------------------------------------------------------------- colour
def fire(t):
    """The colour of heat: 0 out, dull red, orange, yellow white at 1."""
    x = [0, .18, .42, .70, 1]; return np.stack([np.interp(t, x, c) for c in ((0, .20, .74, 1, 1), (0, .026, .23, .54, .84), (0, .003, .028, .11, .42))], 1)


def warmth(b, p):
    """Where the fire still sits: chest and belly, fists, throat; the legs and the back are nearly out."""
    at = lambda c, r: np.exp(-(((p - c) / r) ** 2).sum(1))  # noqa: E731
    w = 1.0 * at((0, 1.33, .12), (.26, .26, .30)) + .55 * at((.42, 1.92, -.17), (.20, .18, .22)) + .55 * at((-.22, 1.62, .08), (.25, .12, .16)) + .7 * at(b["Head"] + (0, -.02, .16), (.16, .14, .22)) + .30 * at((0, .95, .1), (.25, .22, .25)) + .80 * at((.10, 1.42, -.26), (.13, .24, .16)) + .55 * at((-.16, 1.10, -.22), (.12, .16, .16))
    for s in ("L ", "R "): w = w + .85 * at(b[s + "Hand"] + b.R[bd.B[s + "Hand"]][:, 0] * .08, .17) + .45 * at(b.between(s + "Forearm", s + "Hand", .5), .17) + .30 * at(b[s + "UpperArm"], .16) + .25 * at(b[s + "Calf"], .14)
    return np.clip(w, 0, 1)


def paint(k):
    p, up = k.p, k.N[:, 1]; wood, slg, face, hrn, core = (k.part(x) for x in ("wood", "slag", "face", "horn", "core")); hot = warmth(k.body, p); big, mid = soft(p, 3.5, 3, seed=1), soft(p, 17, 3, seed=2); open_ = k.ao
    char_ = np.array([.092, .088, .089]) * (1 + .30 * mid + .5 * (k.block - .5) + 1.1 * (k.plate - .5))[:, None]; brown = np.array([.30, .185, .11]) * (1 + .5 * k.grain)[:, None]; col = mix(char_, brown, (step(.12, .5, big + .35 * (k.block - .5) - .5 * hot) * .75 * wood)[:, None])
    # ash: pale on what looks up, on the edges of the blocks, and in patches
    edge = step(.05, .35, k.crack) * (1 - step(.45, .8, k.crack)); ash = np.clip(step(.05, .9, up + .5 * mid + .3 * big) * .55 + edge * .5 * step(-.2, .4, big + mid) + .35 * step(.1, .6, soft(p, 7, 3, seed=5)) * step(.3, .9, k.plate), 0, 1) * (wood + .5 * core); col = mix(col, np.array([.60, .585, .56]) * (1 + .25 * mid)[:, None], (np.clip(ash, 0, .92) * (1 - .8 * k.crack))[:, None])
    # the head: bone burnt through, warm grey and blue grey, black where the fire licked last
    top = seen(k.body, p); pale = np.clip(step(-.05, .80, .70 * up + .55 * mid + .40 * big + .55 * step(.70, .98, open_) + .17) * (1 - .80 * step(.050, .085, np.abs(top[:, 0])) * step(.12, .06, top[:, 2])) * (1 - .65 * step(-.05, -.09, top[:, 1])), 0, .95); burnt = mix(np.array([.80, .735, .610]), np.array([.600, .605, .590]), step(-.15, .30, soft(p, 7, 2, seed=21))[:, None]) * (1 + .22 * k.grain + .25 * (k.block - .5))[:, None]; col = mix(col, mix(np.array([.200, .178, .160]), burnt, pale[:, None]), face[:, None])
    glass = np.array([.125, .140, .150]) * (1 + .5 * mid)[:, None]; rust = np.array([.34, .165, .075]) * (1 + .5 * soft(p, 40, 2, seed=8))[:, None]; stone = mix(glass, rust, (step(.0, .5, soft(p * [1, .35, 1], 9, 3, seed=9) + .4 * (1 - open_)) * .8)[:, None]); stone = mix(stone, np.array([.50, .49, .47]), (step(.35, 1, up + .6 * mid) * .5)[:, None]); col = mix(col, stone, slg[:, None])
    bone = mix(np.array([.62, .555, .440]), np.array([.17, .150, .135]), step(-.25, .55, soft(p, 9, 3, seed=11) + .8 * step(.24, .40, k.along) + .5 * (1 - step(0, .10, k.along)) - .1)[:, None]) * (1 + .35 * k.grain)[:, None]
    low = p[:, 1] < .30; streak = soft(p * [26, 2.5, 26], 1, 3, seed=31); ring = np.sin(p[:, 1] * 340 + 5 * soft(p, 11, 3, seed=32)); t = np.clip(step(.135, .012, p[:, 1]) * .60 + .46 * streak + .30 * mid + .025 * ring, 0, 1)          # hooves: black where the fire came down over them, worn grey horn toward the ground
    bone = np.where(low[:, None], mix(np.array([.075, .068, .064]), np.array([.40, .345, .27]), t[:, None]), bone); col = mix(col, bone, hrn[:, None]); col = mix(col, np.array([.05, .045, .045]), core[:, None])
    col *= (.45 + .55 * step(.05, .6, open_))[:, None] * (1 - .55 * k.small * (wood + .6 * face))[:, None]
    # heat: it shows in the deep cracks and between the logs, brightest where the fire sits
    flick = .55 + .45 * step(-.3, .35, soft(p, 8, 2, seed=12)); deep = 1 - step(.18, .62, open_); t = (wood * np.maximum(np.maximum(k.crack ** 3 * .95, k.split ** 2), deep * .42) + face * k.crack ** 3 * .45 + slg * step(.55, .95, deep) * .5 + core * (.42 + .45 * deep)) * step(.22, .85, hot + .25 * big) * flick * (.55 + .6 * hot)
    f = lambda c, r: np.exp(-(((p - c) / r) ** 2).sum(1))  # noqa: E731
    split = np.abs(p[:, 0] - .010 * np.sin(p[:, 1] * 95) - .006 * soft(p, 45, 1)); t = np.maximum(t, face * (1 - step(.0015, .0070, split)) * f(on(k.body, 0, .11, .05), (.05, .09, .09)) * .85); shut = 1 - step(.25, .62, open_)          # one split down the forehead
    for q, r, much in ((on(k.body, 0, -.05, .16), (.070, .040, .12), 1.2), (on(k.body, 0, .006, .235), (.050, .036, .070), 1.0), (k.body["LEye"], .034, .8), (k.body["REye"], .034, .8)): t = np.maximum(t, np.clip(f(q, r) * much, 0, 1) * shut * .92 * (face + core))          # mouth, nose, and round the eyes
    for q in CHIMNEY[:2]: t = np.maximum(t, np.clip(f(q, .115) * 1.7, 0, 1) * (1 - step(.30, .70, open_)) * .95 * wood)          # and down in the hollow stump
    t = np.clip(t, 0, 1)
    rough = mix(mix(.92, .97, ash), .34 + .3 * step(0, .6, mid), slg); rough = mix(rough, .55, hrn); return {"colour": col, "rough": np.clip(rough, .2, 1), "bare": np.full(len(p), .1), "glow": fire(t)}


# ---------------------------------------------------------------- what hangs on him
def around(f, height, gap, turns, axis=(0, 0)):
    """Points round the body, `gap` away from its skin. turns: angles in degrees, 0 is in front, 90 his left."""
    out = []
    for i, a in enumerate(np.radians(turns)): d = np.array([np.sin(a), 0, np.cos(a)]); y = height(np.degrees(a)) if callable(height) else height; r = np.arange(.62, .05, -.006); p = np.stack([axis[0] + d[0] * r, np.full(len(r), y), axis[1] + d[2] * r], 1); e = f(p)[0]; j = int(np.argmax(e < gap)); out.append(p[j])
    return np.array(out)


LEATHER = {"hem": .40}
LOOSE = [55, 57, 58, 59]


def pieces(b, f):
    out = []; steel = lambda P, n, a: iron(P, n, a)  # noqa: E731
    # the chain of a drilling rig, twice round his middle, and its end hanging down with a hook
    turns = np.linspace(0, 360, 73); belt = around(f, lambda a: 1.005 + .018 * np.sin(np.radians(a * 2 + 40)) - .03 * np.cos(np.radians(a)), .020, turns); low = around(f, lambda a: .945 + .03 * np.sin(np.radians(a + 200)) - .035 * np.cos(np.radians(a)), .026, turns)
    v, t, a = pt.join([x[:3] for x in (pt.chain(belt, .078, .054, .0125, sides=6, steps=10), pt.chain(low, .078, .054, .0125, sides=6, steps=10, roll=20))]); out.append(pt.Piece("belt", v, t, a, "gear", "Pelvis", look=steel, copies=(len(v) // 60, 6)))
    line = loose_line(b, f); v, t, a = pt.chain(np.vstack([line[0] + (0, .03, -.01), line[:-1]]), .078, .054, .0125, sides=6, steps=10); w = np.zeros((len(v), 81)); s = np.clip((line[0][1] - v[:, 1]) / (line[0][1] - line[-1][1]) * len(LOOSE), 0, len(LOOSE) - 1e-6); w[np.arange(len(v)), np.array(LOOSE)[s.astype(int)]] = 1; out.append(pt.Piece("end", v, t, a, "gear", w, look=steel, copies=(len(v) // 60, 3)))
    h = line[-2]; c = fd.curve(h + np.array([(0, .03, 0), (.0, -.01, 0), (.012, -.05, .02), (.012, -.10, .015), (.012, -.115, -.03), (.012, -.085, -.055), (.012, -.06, -.05)]), 14); v, t, a = pt.tube(c, np.interp(np.linspace(0, 1, 14), [0, .3, .7, 1], [.011, .016, .017, .006]), 7); w = np.zeros((len(v), 81)); w[:, LOOSE[-1]] = 1; out.append(pt.Piece("hook", v, t, a, "gear", w, look=steel, size=.9))
    out.append(apron(b, f))
    out += eyes(b); out += teeth(b); return out


def loose_line(b, f): p = around(f, .955, .05, [52])[0]; return p + np.array([(0, 0, 0), (.012, -.105, .01), (.016, -.21, .014), (.018, -.315, .014), (.018, -.42, .012)])


def apron(b, f):
    """Leather from the belt to the knees, stiff, scorched, with a hem the fire has eaten."""
    turns = np.linspace(-78, 78, 27); rows = 15; top = around(f, .985, .012, turns); r = np.random.default_rng(6); low = around(f, .84, .022, turns); grid = []
    for i in range(rows):
        t = i / (rows - 1); y = .985 - t * (.985 - .42); out = np.stack([np.sin(np.radians(turns)), np.zeros(27), np.cos(np.radians(turns))], 1); rad = np.maximum(np.linalg.norm(top[:, [0, 2]], axis=1), np.linalg.norm(low[:, [0, 2]], axis=1) * min(1, .5 + t * 3)); rad = rad + .035 * t + .016 * t * np.sin(np.radians(turns * 7 + 25)) + .010 * t * np.sin(np.radians(turns * 13)); grid.append(out * rad[:, None] + [0, y, 0])
    g = np.array(grid); eat = .13 * np.abs(noise.soft(np.stack([turns * .09, turns * 0, turns * 0], 1), 1, 3, seed=4)) + .05 * r.random(27) + .10 * np.abs(turns / 78) ** 3; g[:, :, 1] += np.linspace(0, 1, rows)[:, None] ** 2 * eat; v, t, a = pt.sheet(g); down = a[:, 1]; w = np.zeros((len(v), 81)); side = step(-.75, .75, v[:, 0] / .16); th = step(.12, .75, down) * .92; w[:, 1] = 1 - th; w[:, bd.B["L Thigh"]] = th * side; w[:, bd.B["R Thigh"]] = th * (1 - side); return pt.Piece("apron", v, t, a, "gear", w, look=leather, size=1.0)


def iron(P, n, a):
    k = soft(P, 60, 3, seed=2); r = step(-.1, .45, soft(P, 26, 3, seed=5) + .25 * (1 - a[:, 2])); c = mix(np.array([.36, .345, .33]) * (1 + .35 * k)[:, None], np.array([.30, .135, .055]) * (1 + .6 * k)[:, None], (r * .85)[:, None]); worn = step(.80, 1, a[:, 2]) * step(-.3, .3, k); c = mix(c, np.array([.60, .58, .55]), (worn * .7)[:, None]); return {"colour": c, "rough": mix(.42, .85, r) - .1 * worn, "bare": np.where(r > .55, .1, 0.0), "height": .0006 * k + .0008 * r}


def leather(P, n, a):
    u, d = a[:, 0], a[:, 1]; k = soft(P, 30, 4, seed=3); wide = soft(P, 6, 3, seed=9); fold = noise.ridged(P * [1, .25, 1], 14, 3, seed=6); burn = np.clip(step(.45, 1.0, d + .35 * wide + .25 * k) + step(.35, .8, wide) * .5, 0, 1); c = mix(np.array([.235, .135, .080]) * (1 + .45 * k + .25 * fold)[:, None], np.array([.050, .042, .040]) * (1 + .5 * k)[:, None], burn[:, None]); worn = step(.25, .7, fold) * (1 - burn) * step(-.2, .4, wide); c = mix(c, np.array([.40, .27, .17]), (worn * .55)[:, None])
    edge = step(.965, 1, d + .03 * k) + 0.0; seam = np.exp(-((np.minimum(u, 1 - u) - .035) / .004) ** 2) + np.exp(-((d - .05) / .006) ** 2); grey = step(.2, .6, k + .3 * wide) * burn * .35; c = mix(c, np.array([.45, .435, .42]), grey[:, None]); return {"colour": c * (1 - .4 * seam)[:, None], "rough": mix(.62, .95, burn), "bare": np.full(len(P), .1), "height": .0010 * k + .0022 * fold - .0012 * seam, "glow": fire(np.clip(edge * step(.0, .5, wide + k) * .75, 0, 1))}


def eyes(b):
    def look(P, n, a):      # a coal with a slit across it, like cattle have
        r = a[:, 0] * np.pi; slit = np.exp(-(a[:, 2] / .16) ** 4) * (np.abs(a[:, 1]) < .52); ring = 1 - step(.38, .74, r); k = soft(P, 220, 2); t = np.clip(ring * (.80 + .35 * k) * (1 - .93 * slit) + (1 - ring) * .28 * step(0, .4, k), 0, 1); return {"colour": np.tile([.06, .05, .045], (len(P), 1)), "rough": np.full(len(P), .15), "bare": np.full(len(P), .1), "glow": fire(t)}
    out = []
    for s, n in ((1, "LEye"), (-1, "REye")): front = TILT @ fd.turned(-4, s * EYE[3], 0).T @ np.array([0, 0, 1.0]); v, t, a = pt.ball(b[n], .0225, 9, 14, front=front); out.append(pt.Piece(n, v, t, a, "head", "Head", look=look, size=1.6))
    return out


def teeth(b):
    def look(P, n, a): k = soft(P, 130, 3); c = mix(np.array([.13, .11, .10]), np.array([.52, .47, .38]), (step(.25, .8, a[:, 0] + .3 * k) * .8)[:, None]); return {"colour": c * (1 + .3 * k)[:, None], "rough": np.full(len(P), .5), "bare": np.full(len(P), .1), "height": .0005 * k, "glow": fire(np.clip(1 - a[:, 0] * 2.6, 0, 1) * .7)}
    r = np.random.default_rng(3); up, dn = [], []
    for s in (1, -1):
        for i, z in enumerate(np.linspace(.105, .205, 6)):
            x = .064 - .10 * (z - .105); up.append(pt.tooth(on(b, s * x, -.028, z), on(b, s * x, -.060 - r.uniform(0, .006), z), r.uniform(.025, .029), .021, (0, 0, 1.0), blunt=.9, rings=3, sides=6))
            if (s, i) != (1, 2): dn.append(pt.tooth(on(b, s * (x - .006), -.100, z + .008), on(b, s * (x - .006), -.070 + r.uniform(-.004, .004), z + .008), r.uniform(.025, .029), .021, (0, 0, 1.0), blunt=.9, rings=3, sides=6))
    for i, th in enumerate(np.linspace(-72, 72, 8)):
        if i == 5: continue            # one is gone
        a = np.radians(th + r.uniform(-5, 5)); x, z = np.sin(a), np.cos(a); l = r.uniform(.034, .046); dn.append(pt.tooth(on(b, .034 * x, -.100, .258 + .022 * z), on(b, .047 * x, -.100 + l, .272 + .040 * z), r.uniform(.019, .023), .012, on(b, np.cos(a), 0, -np.sin(a)) - on(b, 0, 0, 0), blunt=.8, rings=4, sides=6))
    return [pt.Piece("teeth_up", *pt.join(up), "head", "Head", look=look, size=1.3), pt.Piece("teeth_low", *pt.join(dn), "head", "Head", jaw=1.0, look=look, size=1.3)]


# ---------------------------------------------------------------- how he moves
SHUT = 9.0         # he was sculpted with the mouth this many degrees open


def hinge(b): return on(b, 0, -.035, .0)


def rest(b, v, jaw): return faces.swing(v, step(.1, .9, jaw), hinge(b), -SHUT)


def shapes(b, v, now, jaw, tags):
    skin = (tags == "skin").astype(float); k = step(.1, .9, jaw); P = lambda x, y, z: on(b, x, y, z); out = {"AK_25_JawOpen": faces.swing(now, k, hinge(b), 24.0) - now}; T = TILT  # noqa: E731
    def pair(name, no, spots): out[f"AK_{no:02d}_{name}Left"] = faces.push(v, spots, skin); out[f"AK_{no + 1:02d}_{name}Right"] = faces.push(v, faces.mirrored(spots), skin)  # noqa: E306
    pair("BrowDown", 1, [(P(.090, .092, .125), (.055, .034, .07), T @ [-.005, -.017, .006])]); pair("NoseSneer", 50, [(P(.060, -.016, .20), (.045, .040, .09), T @ [.004, .012, -.003]), (P(.018, .040, .27), (.03, .03, .05), T @ [.002, .006, -.002])]); pair("MouthSmile", 44, [(P(.090, -.045, .10), (.045, .045, .07), T @ [.010, .012, -.014])])
    pair("MouthFrown", 30, [(P(.090, -.045, .10), (.045, .045, .07), T @ [.003, -.012, -.003])]); pair("CheekSquint", 7, [(P(.108, .006, .115), (.05, .034, .06), T @ [0, .012, .003])]); pair("BrowOuterUp", 4, [(P(.112, .088, .090), (.05, .04, .06), T @ [0, .013, 0])])
    for side, other, no in (("Left", 1, 9), ("Right", -1, 10)):          # no lids are left: the coal itself closes to a glowing line, and the brow comes down on it
        n = "LEye" if other > 0 else "REye"; d = -.86 * ((v - b[n]) @ T[:, 1])[:, None] * T[:, 1] * (tags == n)[:, None]; brow = [(P(.090, .086, .125), (.045, .030, .06), T @ [0, -.009, .002])]; brow = faces.push(v, brow if other > 0 else faces.mirrored(brow), skin); out[f"AK_{no:02d}_EyeBlink{side}"] = d + brow; out[f"AK_{no + 10:02d}_EyeSquint{side}"] = (d + brow) * .5
    return out


def finish(b, m, tags):
    """The horns get a name of their own, with the word "brow" in it: they are thin, and must not count as a thick head when somebody holds on to him (pairfit.cpp leaves brows out)."""
    k = next(i for i, x in enumerate(m.subs) if x[0] == ID + "_head"); _, first, n = m.subs[k]; tri = m.indices[first:first + n].reshape(-1, 3); p = m.verts["pos"][tri].mean(1).astype(float); out = np.zeros(len(tri), bool)
    for q, r in horns(b).values(): d, i = cKDTree(q).query(p); out |= (d < np.maximum(r[i] * 1.5, .03)) & (np.abs(p[:, 0]) > .15) & (p[:, 1] > 1.2)
    m.indices[first:first + n] = np.concatenate([tri[~out], tri[out]]).reshape(-1); cut = int((~out).sum()) * 3; m.subs[k:k + 1] = [[ID + "_head", first, cut], [ID + "_browhorn_head", first + cut, n - cut]]


def care(b, v): h = on(b, 0, 0, .13); w = 1 + 3.2 * np.exp(-(np.linalg.norm(v - h, axis=1) / .27) ** 4); [w.__iadd__(1.2 * np.exp(-(np.linalg.norm(v - b.at(s + "Hand", .10), axis=1) / .17) ** 4)) for s in ("L ", "R ")]; return w


def sheets(b, c, bone): return np.where(np.char.startswith(bone.astype(str), "Head"), "head", "body")


MATERIAL = {"body": "glowk=7 metal=0 flags=char", "head": "glowk=5 metal=0 flags=char", "gear": "glowk=5 metal=0.25 flags=char,twoside"}; SCALE = {"gear": .5}; CRUMBS = 0.002; BIND = {"soft": .022, "rounds": 3, "much": .5}
RIG = "# the loose end of the chain\nchain end " + " ".join(map(str, LOOSE)) + " stiff=0.05 damp=0.25 heavy=1.6 reach=70\n"


if __name__ == "__main__":
    import look
    import surface as sf
    b = bones(); f = sculpt(b); lo, hi = f.box(); print(len(f.rows), "shapes", np.round(lo, 2), np.round(hi, 2)); step_ = float(sys.argv[2]) if len(sys.argv) > 2 else 0.008; rough = len(sys.argv) > 3
    def shape(p): d, M, own = f(p); return d if rough else d - relief(f, p, M, np.maximum(own, 0), False)[0]  # noqa: E306
    v, t = sf.skin(shape, lo, hi, step_); v, t = sf.biggest(v, t); print(len(t), "triangles", np.round(v.min(0), 2), np.round(v.max(0), 2))
    look.clay(v, t, sys.argv[1], sides=("front", "34", "right", "back"), size=(560, 620)); look.clay(v, t, sys.argv[1].replace(".png", "_head.png"), sides=("front", "34", "right"), size=(520, 520), centre=b["Head"] + (0, .06, .12), tall=.72)
