"""Big Thicket: the wild man of the East Texas woods. Hunched and broad, no neck, a crest on the skull. He has stood still so long that his face has gone to bark: lichen on the cheeks, a shelf of tree fungus for an eyebrow, a beard of Spanish moss. In his coat grow moss and twigs, and a bird has built on him."""
import numpy as np

import anatomy as an
import body as bd
import faces
import field as fd
import fur
import hide
import noise
import parts as pt
from noise import mix, soft, step

ID = "thicket"; PARTS = ("coat", "skin", "gum")
TILT = fd.turned(6, 0, 0).T; EYE = .0185; SHUT = 7.0


def bones():
    b = bd.Body(clav=(0.10, 1.60, 0.0), shoulder=0.255, upper=0.445, fore=0.43, thigh=(0.165, 0, 0), leg=0.335, calf=0.315, neck=(0, 0.105, 0.13), head=(0, 0.085, 0.13), spine=(0.17, 0.22, 0.235), hand=1.5, foot=1.5, fingers=.95)
    b.face(eye=on(b, .047, .016, .094), lip=on(b, 0, -.112, .19), cheek=on(b, .085, -.02, .09), brow=on(b, .10, .05, .08), nose=on(b, 0, -.025, .20)); return b


def on(b, x, y, z): return b["Head"] + (0, .06, .02) + TILT @ np.array([x, y, z], float)


def seen(b, p): return (p - b["Head"] - (0, .06, .02)) @ TILT


# ---------------------------------------------------------------- shape
def sculpt(b):
    f = fd.Field(PARTS); top = b["L Clavicle"][1]
    an.trunk(f, b, chest=(.305, .230), waist=(.275, .240), hips=(.250, .200), part="coat", k=.07, neck=.13)
    f.egg((0, 1.63, -.13), (.33, .24, .22), k=.10, turn=(-20, 0, 0), bone="Spine2", part="coat"); f.egg((0, 1.78, -.11), (.22, .13, .17), k=.10, turn=(-12, 0, 0), bone="Spine2", part="coat"); f.egg((0, 1.16, .14), (.235, .23, .155), k=.08, bone="Spine1", part="coat"); f.egg((0, .93, .11), (.215, .14, .14), k=.08, bone="Pelvis", part="coat")       # hump, belly
    f.cone((0, 1.66, .0), on(b, 0, .0, -.05), .175, .13, k=.08, bone="Neck", part="coat"); f.cone((0, 1.56, .10), on(b, 0, -.10, .02), .12, .085, k=.07, bone="Neck", part="coat")                                                                  # what there is of a neck
    for s, side in ((1, "L "), (-1, "R ")):
        an.arm(f, b, side, upper=.120, fore=.116, wrist=.064, part="coat", shoulder=1.12, k=.04); an.hand(f, b, side, thick=.0205, palm=.050, tip=.030, part="skin", k=.010); an.leg(f, b, side, thigh=.170, knee=.104, calf=.108, ankle=.074, part="coat", k=.05); an.foot(f, b, side, wide=.072, high=.058, toe=.0215, reach=.062, part="skin", splay=1.1)
        f.egg(b[side + "UpperArm"] + (s * -.02, .05, -.02), (.15, .13, .15), k=.07, bone=side + "Clavicle", part="coat")
    f.egg((0, top - .165, .195), (.13, .075, .03), k=.05, bone="Spine2", part="skin"); head(f, b); f.body = b; f.long_ones = np.array([i for i, n in enumerate(f.bone) if n and any(k in n for k in fur.LIMBS)]); return f


def head(f, b):
    P = lambda x, y, z: on(b, x, y, z); R = TILT.T; T = lambda *a: fd.turned(*a) @ R; sk = dict(bone="Head", part="skin"); ct = dict(bone="Head", part="coat"); jw = dict(bone="Head+jaw", part="skin")  # noqa: E731
    f.egg(P(0, .045, -.02), (.112, .100, .135), k=.03, turn=R, **ct); f.egg(P(0, .110, -.040), (.058, .118, .145), k=.06, turn=R, **ct); f.egg(P(0, .165, -.055), (.030, .075, .085), k=.05, turn=R, **ct)                 # skull and crest
    f.egg(P(.105, -.03, -.02), (.05, .085, .085), k=.04, turn=R, both=True, **ct); f.egg(P(0, .085, .075), (.085, .045, .045), k=.03, turn=R, **sk)
    f.line([P(-.112, .022, .066), P(-.062, .056, .110), P(0, .046, .122), P(.062, .058, .110), P(.112, .026, .066)], [.024, .031, .025, .029, .024], k=.026, **sk); f.egg(P(.060, .066, .096), (.040, .022, .030), k=.03, turn=T(-15, 20, -8), **sk)                                 # the brow, heavier on one side
    f.egg(P(0, -.02, .050), (.110, .085, .072), k=.03, turn=R, **sk); f.egg(P(.074, -.022, .074), (.046, .030, .040), k=.035, turn=T(0, 25, -10), both=True, **sk)                                                                              # face, cheek bones
    f.egg(P(.047, .018, .118), (.037, .025, .032), k=.014, turn=T(0, 14, 0), op=fd.CUT, both=True)
    for s in (1, -1):
        e = P(s * .047, .016, .094); f.egg(e, EYE + .0052, k=.010, **sk); f.egg(e + TILT @ [0, .013, .004], (.027, .0125, .020), k=.007, turn=T(-10, s * 14, 0), **sk); f.egg(e + TILT @ [0, -.0150, .003], (.027, .0105, .019), k=.007, turn=T(12, s * 14, 0), **sk)          # lids
        droop = .0 if s > 0 else -.0015; f.egg(e + TILT @ [s * .001, -.0005 + droop, .020], (.0215, .0088 if s > 0 else .0074, .018), k=.0025, turn=T(0, s * 14, s * -7), op=fd.CUT); f.egg(e, EYE + .0006, k=.001, op=fd.CUT)
        f.egg(P(s * .021, .008, .118), (.008, .007, .008), k=.008, op=fd.CUT)
    # a short, broad muzzle with a bear's leather nose
    f.cone(P(0, -.040, .05), P(0, -.060, .128), .074, .050, k=.035, flat=(1.14, .84), side=(1, 0, 0), **sk); f.cone(P(0, .036, .104), P(0, -.014, .164), .021, .021, k=.024, flat=(1.15, .8), side=(1, 0, 0), **sk)
    f.egg(P(0, -.030, .176), (.024, .029, .024), k=.012, turn=T(-26, 0, 0), **sk); f.egg(P(.019, -.036, .166), (.012, .014, .019), k=.008, turn=T(-10, 25, 0), both=True, **sk)
    f.egg(P(.0105, -.050, .186), (.0056, .0050, .0110), k=.004, turn=T(-52, 14, 16), op=fd.CUT, both=True); f.stroke([P(0, -.058, .186), P(0, -.074, .184), P(0, -.090, .180)], .0075, -.0030)
    f.egg(P(.034, -.070, .142), (.038, .031, .042), k=.024, turn=T(8, 30, -10), both=True, **sk); f.egg(P(.066, -.078, .108), (.034, .036, .046), k=.03, turn=T(8, 35, -18), both=True, **sk)                                                    # hanging lips
    f.cone(P(.098, -.055, .0), P(.045, -.140, .085), .048, .040, k=.03, both=True, **jw); f.egg(P(0, -.142, .120), (.062, .034, .048), k=.03, turn=R, **jw); f.line([P(-.080, -.118, .092), P(-.050, -.116, .148), P(0, -.115, .172), P(.050, -.116, .148), P(.080, -.118, .092)], [.011, .0125, .0130, .0125, .011], k=.014, **jw)
    f.line([P(-.086, -.110, .090), P(-.052, -.1050, .160), P(0, -.1015, .190), P(.052, -.1050, .160), P(.086, -.110, .090)], [.0030, .0050, .0058, .0050, .0030], k=.004, op=fd.CUT); f.egg(P(0, -.104, .105), (.062, .028, .068), k=.010, turn=R, op=fd.CUT, part="gum")
    f.line(arc(b, .0525, -.083, .100, .064), .0085, k=.006, bone="Head", part="gum"); f.line(arc(b, .0500, -.123, .096, .062), .0085, k=.006, bone="Head+jaw", part="gum")
    # what a long life has cut into it
    for s in (1, -1):
        q = lambda *a, s=s: [P(s * x, y, z) for x, y, z in a]  # noqa: E731
        f.stroke(q((.040, -.012, .128), (.060, -.036, .126), (.084, -.062, .108), (.100, -.095, .076)), .012, -.0050); f.stroke(q((.018, -.006, .130), (.040, -.016, .124), (.066, -.014, .110)), .007, -.0032); f.stroke(q((.022, -.012, .134), (.044, -.025, .127), (.072, -.022, .110)), .007, -.0026)
        f.stroke(q((.080, .014, .098), (.098, .020, .082), (.112, .030, .060)), .006, -.0026); f.stroke(q((.080, .008, .098), (.099, .006, .082), (.114, .008, .058)), .006, -.0026); f.stroke(q((.010, .040, .134), (.013, .060, .130), (.008, .080, .118)), .008, -.0038)
        for y in (.080, .094, .107): f.stroke(q((.0, y - .004, .124), (.030, y + .002, .118), (.066, y - .004, .100), (.088, y - .016, .078)), .0075, -.0026)
        for y, z in ((.006, .146), (-.004, .156), (.016, .134)): f.stroke(q((.0, y, z + .012), (.018, y - .002, z + .006), (.034, y - .012, z - .012)), .005, -.0022)           # snarl lines across the bridge
        for x, y in ((.030, -.060), (.044, -.064), (.058, -.070), (.038, -.076), (.052, -.082)): f.egg(P(s * x, y, .197 - x * x * 13), .0030, k=.004, op=fd.PRESS, amount=-.0012, width=.004)      # where whiskers grow
    f.egg(P(.122, .012, -.028), (.014, .038, .026), k=.012, turn=T(0, -24, -8), both=True, **sk); f.egg(P(.134, .012, -.018), (.010, .024, .016), k=.008, turn=T(0, -24, -8), op=fd.CUT, both=True)                                               # ears


def arc(b, wide, y, z, deep, n=9): t = np.radians(np.linspace(-82, 82, n)); return np.stack([on(b, wide * np.sin(a), y, z + deep * np.cos(a)) for a in t])


# ---------------------------------------------------------------- surface
def way(b, f, p, own):
    """Which way the hair lies: down the body, along the limbs, away from the face."""
    if not hasattr(f, "ways"):
        f.ways = np.tile([0, -1.0, -.15], (len(f.bone), 1))
        for i, n in enumerate(f.bone):
            n = (n or "").split("+")[0]
            if any(k in n for k in fur.LIMBS): f.ways[i] = b.R[bd.B[n]][:, 0]
    d = f.ways[own].copy(); q = seen(b, p); h = np.exp(-((q / [.16, .22, .20]) ** 2).sum(1) ** 2)[:, None]; r = q * [1.4, .8, -.2] + [0, .02, -.16]; r /= np.linalg.norm(r, axis=1, keepdims=True); d = d * (1 - h) + (r @ TILT.T) * h; return d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)


def furry(b, p, n, skin):
    """How much hair grows: none on the face, the palms, the fingers and the soles; thin on the chest."""
    q = seen(b, p); e = .10 * soft(p, 26, 2, seed=4); face = np.sqrt((q[:, 0] / .108) ** 2 + ((q[:, 1] + .028) / .135) ** 2) + e; bald = (1 - step(.90, 1.10, face)) * step(.0, .05, q[:, 2]); out = 1 - bald
    for s in ("L ", "R "):
        R = b.R[bd.B[s + "Hand"]]; h = (p - b[s + "Hand"]) @ R; palm = step(-.25, .15, n @ R[:, 1] + 3 * e) * step(-.02, .03, h[:, 0] + .15 * e); near = np.exp(-(np.linalg.norm((p - b[s + "Hand"]) / .30, axis=1) ** 6)); gone = np.maximum(palm, step(.085, .150, h[:, 0] + .3 * e)); out = np.where(near > .02, np.minimum(out, 1 - gone * near), out)
        a = b[s + "Foot"]; foot = np.exp(-(np.linalg.norm((p - a - (0, -.05, .08)) / [.16, .12, .24], axis=1)) ** 6); out = np.minimum(out, 1 - foot * np.maximum(step(.055, .02, p[:, 1] + .1 * e), step(.10, .15, (p - a) @ [0, 0, 1.0] + .3 * e)))
    chest = np.exp(-(((p - (0, b["L Clavicle"][1] - .165, .21)) / [.17, .10, .10]) ** 2).sum(1) ** 2); return np.clip(np.minimum(out, 1 - .85 * chest), 0, 1)


def gone(b, p):
    """Where his face has gone to bark: all of it, except round the eyes."""
    q = seen(b, p); return np.exp(-(np.linalg.norm((q - [0, -.02, .075]) / [.150, .165, .130], axis=1)) ** 6) * (1 - .8 * np.clip(sum(np.exp(-((q - [s * .047, .016, .11]) ** 2).sum(1) / .024 ** 2) for s in (1, -1)), 0, 1))


def relief(f, p, M, own, fine):
    coat, skin, gum = (M[:, i] for i in range(3)); b = f.body; big = soft(p * [1, .5, 1], 17, 2, seed=3); h = coat * .010 * big; out = {"big": big}
    if fine:
        d = way(b, f, p, own); s = hide.combed(p, d, .030, .0021, 5); s2 = hide.combed(p, d, .045, .0060, 8); l, net = hide.leather(p, 2, 1.25); q = f.local(p, own); ring = hide.rings(q, 70, 6, .25) * np.isin(own, f.long_ones); h = h + coat * (.0019 * s2 + .0010 * s) + (skin + gum) * (l * 1.15 - .0010 * ring); wood = gone(b, p) * skin; _, gap, plate, _ = noise.cells(noise.warp(p * [1, .40, 1], 26, .010, 4), 74, 6, .95); split = 1 - step(.0, .13, gap); grain = noise.ridged(p * [1, .16, 1], 210, 2, seed=12); f1, _, spot, _ = noise.cells(noise.warp(p, 60, .004, 9), 58, 17, .9); crust = step(.62, .34, f1) * (spot < .16 + .34 * step(.0, .5, soft(p, 10, 2, seed=18))) * np.clip(wood + .5 * skin, 0, 1)
        h = h + wood * (-.0042 * split + .0011 * grain + .0016 * (plate - .5)) + .0012 * crust * (.7 + .3 * soft(p, 260, 2, seed=19)); out.update(hair=s, lock=s2, net=net, ring=ring, wood=wood, split=split, plate=plate, grain=grain, crust=crust, spot=spot)
    return h, out


# ---------------------------------------------------------------- colour
BARK, SMOKE, EARTH, MOSS = np.array([.190, .142, .102]), np.array([.330, .315, .295]), np.array([.078, .057, .042]), np.array([.120, .132, .064])


def old(b, p): return step(-.35, .55, soft(p, 4.2, 2, seed=21) + 1.6 * (p[:, 1] - 1.62) / .4 - 1.1 * (p[:, 2] + .02) / .4 - .25)        # where the coat has gone grey: hump, crest, shoulders


def green(b, p): return step(.10, .55, soft(p, 5.5, 3, seed=22) + .75 * (p[:, 1] - 1.35) / .6 + .25 * (np.abs(p[:, 0]) - .25))                  # where moss has settled


def paint(k):
    p, n, b = k.p, k.N, k.body; coat, skin, gum = k.M[:, 0], k.M[:, 1], k.M[:, 2]; hair = furry(b, p, k.n, skin); mid, fine_ = soft(p, 14, 3, seed=2), soft(p, 70, 2, seed=3); up = n[:, 1]
    a = (.82 + .42 * k.hair + .35 * k.lock + .30 * mid)[:, None]; col = mix(EARTH, BARK, step(-.5, .5, k.lock + .5 * mid)[:, None]) * a; grey = old(b, p); col = mix(col, SMOKE * a, (grey * .75)[:, None]); g = green(b, p) * step(-.3, .4, fine_ + .4 * up); col = mix(col, MOSS * (1 + .5 * fine_ + .3 * k.hair)[:, None], (g * .8)[:, None])
    # bare skin: nearly black, warmer where it is thin, paler on the worn places
    q = seen(b, p); lips = np.exp(-(((q[:, 1] + .102) / .020) ** 2 + ((q[:, 0]) / .085) ** 2) ** 2) * step(.05, .10, q[:, 2]); base = np.array([.150, .120, .108]) * (1 + .35 * mid + .25 * fine_)[:, None]; pale = step(.0, .7, soft(p, 9, 3, seed=8) + .3 * up); base = mix(base, np.array([.300, .240, .212]), (pale * .55)[:, None]); base = mix(base, np.array([.235, .150, .138]), (lips * .6)[:, None])
    eye = sum(np.exp(-((q - [s * .047, .014, .11]) ** 2).sum(1) / .030 ** 2) for s in (1, -1)); base = mix(base, np.array([.17, .095, .085]), (np.clip(eye, 0, 1) * .55)[:, None]); base *= (1 - .55 * k.net - .30 * k.ring * (1 - k.net))[:, None]
    tree = mix(np.array([.150, .122, .098]), np.array([.300, .262, .215]), step(-.1, .9, k.plate + .5 * mid - .3 * k.grain)[:, None]) * (1 + .20 * fine_)[:, None]; tree = mix(tree, np.array([.040, .031, .025]), (k.split * .85)[:, None]); base = mix(base, tree, (k.wood * .92)[:, None]); lichen = mix(np.array([.355, .385, .300]), np.array([.420, .330, .110]), (step(.10, .06, k.spot) * .8)[:, None]) * (1 + .3 * fine_)[:, None]; base = mix(base, lichen, (k.crust * .85)[:, None]); creep = step(.05, .55, soft(p, 13, 3, seed=26) + 5.0 * (q[:, 1] - .055) + 1.8 * q[:, 0]) * k.wood; base = mix(base, MOSS * 1.15 * (1 + .5 * fine_)[:, None], (creep * .85)[:, None])
    palm = sum(np.exp(-(np.linalg.norm((p - b.at(s + "Hand", .11)) / .16, axis=1)) ** 4) * step(-.1, .5, k.n @ b.R[bd.B[s + "Hand"]][:, 1]) for s in ("L ", "R ")); base = mix(base, np.array([.205, .150, .128]) * (1 + .3 * mid)[:, None], (palm * .8)[:, None]); base = mix(base, np.array([.33, .105, .095]) * (1 + .4 * fine_)[:, None], gum[:, None])
    bare = 1 - step(.25, .6, hair + .25 * k.hair); bare = np.maximum(bare, gum); col = mix(col, base, bare[:, None])
    # dried mud on feet, shins and knuckles; dark, wet earth in the folds
    mud = step(.15, .55, .55 - p[:, 1] * 2.1 + .5 * soft(p, 11, 3, seed=9)) + .6 * sum(np.exp(-(np.linalg.norm((p - b.at(s + "Finger1", 0, -.02)) / .07, axis=1)) ** 2) for s in ("L ", "R ")) * step(.0, .4, fine_ + mid); mud = np.clip(mud, 0, 1) * step(-.35, .25, k.lock * coat + fine_); col = mix(col, np.array([.27, .20, .135]) * (1 + .35 * fine_)[:, None], (mud * .75)[:, None]); col *= (.42 + .58 * step(.05, .65, k.ao))[:, None]
    wet = np.clip(lips * .8 + gum, 0, 1); rough = mix(.88, .52 + .12 * mid + .34 * k.wood, bare); rough = mix(rough, .22, wet * bare); rough = mix(rough, .93, mud * .8); return {"colour": np.clip(col, .004, 1), "rough": np.clip(rough, .15, 1), "bare": np.where(bare > .5, 1.0, .1)}


# ---------------------------------------------------------------- eyes, teeth, nails, wood
def pieces(b, f):
    out = eyes(b) + mouth(b); r = np.random.default_rng(5); claws = []
    for s in ("L ", "R "):
        for i in range(5):
            n = f"{s}Finger{i}2"; R = b.R[bd.B[n]]; e = b[n] + R[:, 0] * .030 * (1.12 if i in (0, 2, 3) else 1.0 if i == 1 else .88); v, t, a = nail(e - R[:, 0] * .015 - R[:, 1] * .012, R[:, 0], -R[:, 1], R[:, 2], .0165 * (1.15 if i == 0 else .9 if i == 4 else 1), .032, r); out.append(pt.Piece(f"nail{n}", v, t, a, "head", n, look=horny, size=.9))
        d = b[s + "Toe0"] - b[s + "Foot"]; d[1] = 0; d /= np.linalg.norm(d); inn = np.cross((0, 1.0, 0), d) * (-1 if s == "L " else 1)
        for i, z in enumerate((1, .92, .84, .74, .62)): at = inn * .072 * (.78 - 1.62 * i / 4) * 1.1; e = b[s + "Toe0"] + at * 1.08 + d * (.010 - .028 * i / 4 + .062 * z); e[1] = .0215 * (1.45 if i == 0 else 1.12 - .1 * i) * 1.75; v, t, a = nail(e - d * .012, d, np.array([0, 1.0, .15]), np.cross(d, (0, 1.0, 0)), .017 if i == 0 else .012, .026 if i == 0 else .019, r); claws.append((s, i, v, t, a))
    for s in ("L ", "R "): v, t, a = pt.join([c[2:] for c in claws if c[0] == s]); out.append(pt.Piece(f"toenails{s}", v, t, a, "head", s + "Toe0", look=horny, size=.8))
    return out + nest(b, f) + twigs(b, f)


def nail(c, x, y, z, wide, long, r):
    """A thick, chipped nail: long way x, outside y."""
    n, m = 5, 6; g = np.zeros((n, m, 3)); low = np.zeros((n, m, 3))
    for i in range(n):
        for j in range(m): u, w = i / (n - 1), j / (m - 1) * 2 - 1; chip = r.uniform(-.10, .06) if i == n - 1 else 0; g[i, j] = c + x * long * (u - .35 + chip) + z * w * wide * (.86 + .14 * np.sin(u * 3)) + y * (.0045 - .0085 * w * w * (wide / .014) + .0015 * np.sin(u * np.pi)); low[i, j] = g[i, j] - y * .0035 - x * (.0015 if i == n - 1 else 0)
    v, t, a = pt.sheet(g); v2, t2, a2 = pt.sheet(low); k = len(v); edge = [(i * m, (i + 1) * m) for i in range(n - 1)] + [((n - 1) * m + j, (n - 1) * m + j + 1) for j in range(m - 1)] + [((i + 1) * m + m - 1, i * m + m - 1) for i in range(n - 1)] + [(j + 1, j) for j in range(m - 1)]
    t = np.concatenate([t, t2[:, ::-1] + k, np.array([q for p, o in edge for q in ((p, p + k, o + k), (p, o + k, o))])]); v = np.concatenate([v, v2]); a = np.concatenate([a, a2]); mid = v.mean(0); fl = np.einsum("ij,ij->i", np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]), v[t].mean(1) - mid).sum(); return v, t if fl > 0 else t[:, ::-1], a


def horny(P, n, a): k = soft(P * [1, 1, 1], 240, 3); ridge = np.sin(a[:, 0] * 60 + 3 * k); c = mix(np.array([.115, .090, .070]), np.array([.36, .30, .22]), step(.45, 1.0, a[:, 1] + .25 * k)[:, None]) * (1 + .25 * k + .10 * ridge)[:, None]; return {"colour": c, "rough": .42 + .2 * k, "bare": np.full(len(P), .1), "height": .00025 * ridge + .0003 * k}


def eyes(b):
    def look(P, n, a):
        r = a[:, 0] * np.pi; k = soft(P, 700, 3, seed=2); th = np.arctan2(a[:, 2], a[:, 1]); ray = .5 + .5 * np.sin(th * 23 + 5 * soft(P, 300, 2)) * step(.16, .30, r); iris = 1 - step(.50, .545, r); pupil = 1 - step(.17, .20, r); rim = np.exp(-((r - .50) / .055) ** 2)
        white = mix(np.array([.30, .20, .14]), np.array([.13, .075, .055]), step(.55, 1.1, r)[:, None]) * (1 + .3 * k)[:, None]; vein = noise.ridged(P, 260, 2, seed=6); white = mix(white, np.array([.36, .07, .045]), (step(.80, 1, vein) * .6)[:, None])
        amber = mix(np.array([.20, .085, .022]), np.array([.62, .30, .065]), (ray * .65 + .35 * step(.45, .25, r))[:, None]); c = mix(white, amber, iris[:, None]); c = mix(c, np.array([.03, .018, .012]), (np.clip(rim * .85, 0, 1) * iris)[:, None]); c = mix(c, np.array([.004, .004, .005]), pupil[:, None])
        return {"colour": np.clip(c, 0, 1), "rough": np.full(len(P), .07), "bare": np.full(len(P), .1), "ao": 1 - .45 * step(.7, 1.2, r), "glow": np.array((.90, .48, .11)) * (iris * (1 - pupil) * (.45 + .55 * ray) * step(.56, .20, r))[:, None]}          # headlights shine back out of them
    out = []
    for s, n in ((1, "LEye"), (-1, "REye")): front = TILT @ fd.turned(-4, s * 7, 0).T @ np.array([0, 0, 1.0]); v, t, a = pt.ball(b[n], EYE, 12, 18, front=front); out.append(pt.Piece(n, v, t, a, "head", "Head", look=look, size=2.6))
    return out


def mouth(b):
    def look(P, n, a): k = soft(P, 160, 3); stain = step(.35, .0, a[:, 0] + .2 * k); wear = step(.75, 1, a[:, 0]); c = mix(np.array([.62, .52, .35]), np.array([.20, .125, .065]), (stain * .85)[:, None]); c = mix(c, np.array([.36, .25, .15]), (wear * .6)[:, None]) * (1 + .3 * k)[:, None]; return {"colour": c, "rough": np.full(len(P), .24), "bare": np.full(len(P), .1), "height": .0003 * k}
    def wet(P, n, a): k = soft(P, 260, 3); mid = np.exp(-((a[:, 1] % 1 - .25) / .05) ** 2); c = np.array([.30, .105, .10]) * (1 + .35 * k - .25 * mid)[:, None]; return {"colour": c, "rough": np.full(len(P), .28), "bare": np.full(len(P), 1.0), "height": .0006 * k}  # noqa: E306
    r = np.random.default_rng(3); up, dn = [], []; P = lambda x, y, z: on(b, x, y, z)  # noqa: E731
    for i, th in enumerate(np.linspace(-70, 70, 12)):
        a = np.radians(th); side = TILT @ [np.cos(a), 0, -np.sin(a)]; dog = i in (2, 9); w = .0150 if 4 <= i <= 7 else .0135 if not dog else .0160; l = (.018 if not dog else .026) * r.uniform(.85, 1.1)
        if i != 7: up.append(pt.tooth(P(.0525 * np.sin(a), -.085, .098 + .062 * np.cos(a)), P(.0525 * np.sin(a), -.087 - l, .099 + .063 * np.cos(a)), w, .010, side, blunt=.80 if not dog else .30, rings=4, sides=7))
        dog = i in (1, 10); w = .0125 if 3 <= i <= 8 else .0135 if not dog else .0185; l = (.016 if not dog else (.036 if i == 10 else .027)) * r.uniform(.85, 1.1); q = (.0505 if not dog else .058) * np.sin(a), (.060 if not dog else .072) * np.cos(a)
        if i != 4: dn.append(pt.tooth(P(q[0], -.122, .094 + q[1]), P(q[0] * (1.06 if dog else 1), -.120 + l, .096 + q[1] * (1.03 if dog else 1)), w, .010 if not dog else .0155, side, blunt=.80 if not dog else .28, rings=5, sides=7))
    v, t, a = pt.ball(P(0, -.121, .092), .034, 7, 10, front=TILT @ [0, .1, 1.0], stretch=(1.05, .42, 1.5)); return [pt.Piece("teeth_up", *pt.join(up), "head", "Head", look=look, size=1.4), pt.Piece("teeth_low", *pt.join(dn), "head", "Head", jaw=1.0, look=look, size=1.4), pt.Piece("tongue", v, t, a, "head", "Head", jaw=1.0, look=wet, size=1.0)]


NEST = np.array([.215, 1.885, -.165])


def ground(f, x, z, y=2.3):
    """The highest point of the body above (x, z)."""
    r = np.arange(y, .9, -.004); q = np.stack([np.full(len(r), x), r, np.full(len(r), z)], 1); return q[int(np.argmax(f(q)[0] < 0))]


def bark(P, n, a): k = soft(P, 90, 3, seed=3); g = noise.ridged(P, 140, 2, seed=4); c = mix(np.array([.135, .098, .070]), np.array([.34, .29, .235]), step(-.2, .6, k + .4 * n[:, 1])[:, None]) * (1 + .35 * g)[:, None]; m = step(.15, .5, soft(P, 30, 2, seed=7) + .3 * n[:, 1]); return {"colour": mix(c, MOSS * 1.3 * (1 + .4 * k)[:, None], (m * .6)[:, None]), "rough": np.full(len(P), .9), "bare": np.full(len(P), .1), "height": .0006 * g}


def nest(b, f):
    """A bowl of twigs and dry grass behind his left shoulder, with three pale eggs."""
    r = np.random.default_rng(8); c = ground(f, NEST[0], NEST[2]) + (0, .012, 0); up = np.array([.22, .95, -.20]); up /= np.linalg.norm(up); x = np.cross(up, (0, 0, 1.0)); x /= np.linalg.norm(x); y = np.cross(up, x); out = []
    for i in range(46):
        t = r.uniform(0, 6.28); w = r.uniform(.7, 1.9); rad = r.uniform(.056, .092); h = r.uniform(-.028, .040) + (rad - .07) * .5; th = np.linspace(t, t + w, 5); q = c + (x * np.cos(th)[:, None] + y * np.sin(th)[:, None]) * (rad + r.normal(size=5) * .004)[:, None] + up * (h + r.normal(size=5) * .006 + np.linspace(-.01, .012, 5) * r.choice([-1, 1]))[:, None]; q[-1] += (q[-1] - c) * r.uniform(0, .45); out.append(pt.tube(q, np.linspace(1, .55, 5) * r.uniform(.0020, .0045), 4))
    v, t, a = pt.join(out); parts = [pt.Piece("nest", v, t, a, "head", "Spine2", look=bark, size=.55)]; eggs = [pt.ball(c + x * .024 * np.cos(q) + y * .024 * np.sin(q) + up * .012, .0165, 7, 9, front=x * np.cos(q + 1) + up * .5 + y * np.sin(q + 1), stretch=(.98, .98, 1.32)) for q in (.3, 2.4, 4.6)]; v, t, a = pt.join(eggs)
    def shell(P, n, a): k = soft(P, 330, 2, seed=5); spot = step(.36, .52, k) * step(-.3, .3, soft(P, 60, 2)); return {"colour": mix(np.array([.46, .60, .60]), np.array([.17, .115, .085]), (spot * .85)[:, None]), "rough": np.full(len(P), .42), "bare": np.full(len(P), .1)}  # noqa: E306
    return parts + [pt.Piece("eggs", v, t, a, "head", "Spine2", look=shell, size=.9)]


def shelf(at, o, w, tilt):
    """One bracket of tree fungus that stands out of a trunk at `at` towards o: its upper and its lower side."""
    g = np.zeros((6, 11, 3)); under = g.copy(); o = np.array(o, float); o /= np.linalg.norm(o); e = np.cross(o, (0, 1.0, 0)); e /= np.linalg.norm(e); u = np.cross(e, o)
    for i in range(6):
        for j in range(11): h = np.radians(j * 20 - 10); rad = w * (i / 5) * (1 + .10 * np.sin(h * 7 + tilt)); q = np.asarray(at) - o * .012 + e * np.cos(h) * rad + o * np.sin(h) * rad * .85 + u * (.012 * (i / 5) ** 2 + .004 * np.sin(h * 5 + i)) * w / .06; g[i, j] = q; under[i, j] = q - u * (.022 * (1 - i / 5) + .003) * w / .06
    v, t, a = pt.sheet(g); v2, _, a2 = pt.sheet(under); a, a2 = a[:, ::-1], a2[:, ::-1] * [.35, 1]; t = t if np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]).sum(0) @ u > 0 else t[:, ::-1]; return (v, t, a), (v2, t[:, ::-1], a2)


def twigs(b, f):
    """Dead twigs caught in his coat, and tree fungus on the right side of the hump, over his right eye and on that cheek."""
    r = np.random.default_rng(14); out = []
    for bone, at, d, l in (("Spine2", (-.12, 1.84, -.20), (-.35, .75, -.4), .20), ("Spine2", (.03, 1.88, -.17), (.25, .8, -.35), .16), ("L Clavicle", (.34, 1.72, -.08), (.7, .5, -.4), .17), ("R Clavicle", (-.36, 1.74, .03), (-.6, .7, .2), .13), ("Spine2", (-.24, 1.60, -.27), (-.4, -.1, -.9), .18), ("Spine1", (.16, 1.30, -.25), (.5, -.3, -.8), .14), ("Pelvis", (-.20, .95, -.17), (-.7, -.4, -.5), .15)):
        at, d = np.array(at), np.array(d) / np.linalg.norm(d); p = [at - d * .05, at + d * l * .35 + r.normal(size=3) * .012, at + d * l * .7 + r.normal(size=3) * .02, at + d * l + r.normal(size=3) * .025]; q = fd.curve(p, 7); parts = [pt.tube(q, np.linspace(.0068, .0025, 7), 5)]
        for j in (2, 4): e = d + r.normal(size=3) * .75; e /= np.linalg.norm(e); parts.append(pt.tube([q[j], q[j] + e * l * .16 + (0, .01, 0), q[j] + e * l * .34], [.0040, .0030, .0016], 4))
        v, t, a = pt.join(parts); out.append(pt.Piece(f"twig{len(out)}", v, t, a, "head", bone, look=bark, size=.55))
    def bands(P, n, a): k = soft(P, 80, 2); s = a[:, 0] * 6 + .6 * k; c = mix(np.array([.36, .22, .12]), np.array([.70, .60, .44]), step(-.2, .8, np.sin(s * 5.2))[:, None]); c = mix(c, np.array([.80, .74, .62]), step(.86, 1, a[:, 0])[:, None]); return {"colour": c * (1 + .2 * k)[:, None], "rough": np.full(len(P), .75), "bare": np.full(len(P), .1), "height": .0010 * np.sin(s * 5.2)}  # noqa: E306
    hump = [shelf((x, y, z), (-.62, .10, -.78), w, tilt) for x, y, z, w, tilt in ((-.235, 1.735, -.225, .060, 10), (-.200, 1.675, -.272, .075, -5), (-.262, 1.655, -.225, .048, 20), (-.225, 1.605, -.265, .056, 0))]; T = lambda *w: TILT @ np.array(w, float)  # noqa: E731
    face = [shelf(f.meet(on(b, x, y, .02), T(*o), .2, leave=True)[0], T(*o), w, tilt) for x, y, o, w, tilt in ((-.050, .056, (-.10, .10, 1), .040, 10), (-.076, .062, (-.45, .12, 1), .036, 40), (-.058, .078, (-.15, .25, 1), .030, 0), (-.070, .040, (-.70, .05, .8), .026, 25), (-.066, -.034, (-.60, .05, 1), .028, 15))]
    return out + [pt.Piece("fungus", *pt.join([q for x in hump for q in x]), "head", "Spine2", look=bands, size=.7), pt.Piece("brow", *pt.join([q for x in face for q in x]), "head", "Head", look=bands, size=.9)]


# ---------------------------------------------------------------- how he moves
def hinge(b): return on(b, 0, -.045, .0)


def rest(b, v, jaw): return faces.swing(v, step(.1, .9, jaw), hinge(b), -SHUT)


def shapes(b, v, now, jaw, tags):
    skin = (tags == "skin").astype(float); k = step(.1, .9, jaw); P = lambda x, y, z: on(b, x, y, z); T = TILT; out = {"AK_25_JawOpen": faces.swing(now, k, hinge(b), 26.0) - now}  # noqa: E731
    def pair(name, no, spots): out[f"AK_{no:02d}_{name}Left"] = faces.push(v, spots, skin); out[f"AK_{no + 1:02d}_{name}Right"] = faces.push(v, faces.mirrored(spots), skin)  # noqa: E306
    pair("BrowDown", 1, [(P(.040, .055, .125), (.060, .045, .06), T @ [-.006, -.015, .004]), (P(.085, .045, .095), (.05, .04, .06), T @ [-.002, -.010, .002])]); pair("BrowOuterUp", 4, [(P(.080, .055, .10), (.055, .05, .06), T @ [0, .013, 0])]); pair("NoseSneer", 50, [(P(.034, -.036, .135), (.035, .035, .05), T @ [.004, .010, -.002]), (P(.030, -.075, .145), (.045, .03, .05), T @ [.002, .010, .002])])
    pair("MouthSmile", 44, [(P(.080, -.105, .09), (.050, .045, .06), T @ [.012, .013, -.006])]); pair("MouthFrown", 30, [(P(.080, -.108, .09), (.050, .045, .06), T @ [.004, -.013, -.002])]); pair("MouthStretch", 46, [(P(.075, -.108, .095), (.055, .04, .06), T @ [.014, -.004, -.006])]); pair("CheekSquint", 7, [(P(.070, -.018, .11), (.05, .032, .05), T @ [0, .010, .002])]); pair("MouthPress", 36, [(P(.045, -.090, .145), (.05, .022, .05), T @ [0, -.004, -.004]), (P(.045, -.118, .14), (.05, .022, .05), T @ [0, .004, -.004])]); pair("MouthUpperUp", 48, [(P(.035, -.090, .15), (.045, .026, .05), T @ [0, .011, .003])]); pair("MouthLowerDown", 34, [(P(.035, -.118, .145), (.045, .026, .05), T @ [0, -.010, .003])])
    out["AK_03_BrowInnerUp"] = faces.push(v, [(P(0, .055, .125), (.05, .045, .06), T @ [0, .013, 0])], skin)
    for s, side, no in ((1, "Left", 9), (-1, "Right", 10)):
        e = b["LEye" if s > 0 else "REye"]; fr = (TILT @ fd.turned(-2, s * 14, 0).T).T; near = np.linalg.norm(v - e, axis=1) < .06; d = np.zeros_like(v); d[near] = faces.lids(v[near], e, EYE, fr, .46, -.46, -.18, side=1.15) * skin[near, None]; out[f"AK_{no:02d}_EyeBlink{side}"] = d; out[f"AK_{no + 10:02d}_EyeSquint{side}"] = d * .42; out[f"AK_{no + 12:02d}_EyeWide{side}"] = -.22 * d
    return out


def care(b, v):
    q = seen(b, v); face = np.exp(-(np.linalg.norm((q - [0, -.03, .10]) / [.13, .15, .11], axis=1)) ** 4); eye = sum(np.exp(-(np.linalg.norm(q - [s * .047, .016, .11], axis=1) / .042) ** 4) for s in (1, -1)); w = .55 + 6 * face + 14 * eye
    for s in ("L ", "R "): w += 2.6 * np.exp(-(np.linalg.norm(v - b.at(s + "Hand", .14), axis=1) / .19) ** 4) + 1.6 * np.exp(-(np.linalg.norm(v - b[s + "Toe0"], axis=1) / .15) ** 4)
    return w


def sheets(b, c, bone): return np.where(np.char.startswith(bone.astype(str), "Head"), "head", "body")


# ---------------------------------------------------------------- the coat
CELLS = (4, 2)
FUR = dict(count=210, fray=.62, thick=1.45, early=.60); STYLES = [dict(tones=((.105, .076, .054), (.255, .188, .134)), clumps=6, wave=.035, waves=1.6, **FUR), dict(tones=((.080, .058, .042), (.190, .138, .098)), clumps=7, wave=.045, waves=1.4, **FUR), dict(tones=((.125, .094, .068), (.315, .245, .180)), clumps=6, wave=.055, waves=1.7, long=.6, **FUR), dict(tones=((.170, .156, .140), (.420, .400, .370)), clumps=6, wave=.040, waves=1.5, **FUR), dict(tones=((.125, .105, .088), (.320, .285, .250)), clumps=7, wave=.050, waves=1.6, **FUR),
          dict(tones=((.150, .162, .118), (.390, .405, .330)), count=80, clumps=4, wave=.10, waves=2.2, curly=.030, thick=1.9, fray=.6, long=.55, early=.35), dict(tones=((.060, .072, .034), (.185, .202, .098)), count=230, clumps=8, wave=.06, curly=.012, thick=1.7, fray=.65, long=.45), dict(tones=((.110, .108, .066), (.285, .280, .180)), count=120, clumps=6, wave=.10, curly=.016, thick=1.9, fray=.6, long=.5)]          # five of hair, then Spanish moss, green moss, dry moss


def coat(b, f, v, t, vn):
    """All the strips: where they grow, how long they are, which way they lie and which picture they carry. Under fur, longer locks over it, and Spanish moss that hangs from his arms and shoulders."""
    grow_ = furry(b, v, vn, None); head_ = np.exp(-(np.linalg.norm(seen(b, v) / [.16, .22, .20], axis=1)) ** 6); under = step(-.95, -.55, vn[:, 1]); w = grow_ ** 2 * (.35 + .65 * under) * (1 + 1.6 * head_) * step(.12, .22, v[:, 1]); r = np.random.default_rng(2); out = []
    for n, over, seed in ((1780, False, 3), (700, True, 4)):
        i, u, p = fur.scatter(v, t, w * (.25 + step(1.15, 1.6, v[:, 1]) + .5 * step(-.05, -.2, v[:, 2])) if over else w, n, seed); at = lambda x: np.einsum("ni...,ni->n...", x[t[i]], u); nn = at(vn); nn /= np.linalg.norm(nn, axis=1, keepdims=True); own = np.maximum(f(p)[2], 0); g, h = at(grow_), at(head_); m = len(p); q = seen(b, p)  # noqa: E731
        fore = np.exp(-(np.linalg.norm((q - [0, .095, .095]) / [.085, .050, .060], axis=1)) ** 4)          # above the brow the hair is short and lies flat
        long = (.145 + .075 * step(1.0, 1.7, p[:, 1]) + .03 * step(0, -.2, p[:, 2])) * r.uniform(.55, 1.40, m) * (.40 + .60 * g) * (1.30 if over else 1); long = (long * (1 - h) + h * (.070 + .05 * step(.05, -.10, q[:, 2])) * r.uniform(.8, 1.2, m)) * (1 - .55 * fore); wide = r.uniform(.026, .048, m) * (1 - .30 * h)
        grey, moss = old(b, p), green(b, p); tone = soft(p, 4.5, 2, seed=31) + r.normal(size=m) * .13; x = .5 + .9 * soft(p, 7, 2, seed=32) + r.normal(size=m) * .15; cell = np.where(x < grey * .95, np.where(tone < .12, 3, 4), np.where(tone < -.10, 1, np.where(tone < .16, 0, 2))); cell = np.where(.5 + .8 * soft(p, 9, 2, seed=33) + r.normal(size=m) * .18 < moss * (.52 if over else .38), np.where(tone < .05, 6, 7), cell)
        P, uv, N = fur.grow(f, p, nn, way(b, f, p, own), long, wide, r.uniform(.10, .30, m) * (1.5 if over else 1) * (1 - .8 * fore), r.uniform(.25, .55, m) if over else r.uniform(.12, .34, m), cell, CELLS, seed, twist=.45); out.append(dict(p=P, uv=uv, n=N, root=p, shade=(.62, .84, .96, 1.0) if over else (.42, .72, .92, 1.0), soft=(0, .06, .16, .30)))
    arms = sum(np.exp(-(np.linalg.norm((v - b.between(s + a, s + c, x)) / r_, axis=1)) ** 4) for s in ("L ", "R ") for a, c, x, r_ in (("Forearm", "Hand", .40, .20), ("UpperArm", "Forearm", .55, .20))); low = step(.1, -.7, vn[:, 1]); back = np.exp(-(np.linalg.norm((v - b["Spine2"] - (0, .10, -.20)) / [.34, .20, .16], axis=1)) ** 4) * .35
    i, u, p = fur.scatter(v, t, arms * low + back + 1e-6, 74, 6); nn = np.einsum("nij,ni->nj", vn[t[i]], u); m = len(p); P, uv, N = fur.grow(f, p, nn, np.tile([0, -1.0, -.05], (m, 1)), r.uniform(.16, .36, m), r.uniform(.050, .085, m), np.full(m, .15), np.full(m, .95), np.full(m, 5), CELLS, 7, curl=.05, twist=.6); return out + [dict(p=P, uv=uv, n=N, root=p, shade=(.7, .85, 1, 1), soft=(0, .16, .40, .75))] + beard(b, f, v, t, vn)


def beard(b, f, v, t, vn):
    """Spanish moss instead of a beard: it hangs from the jaw and the cheeks, and from above the mouth like a moustache."""
    q = seen(b, v); x, y, z = np.abs(q[:, 0]), q[:, 1], q[:, 2]; r = np.random.default_rng(12); out = []; chin = step(-.095, -.120, y) * step(.0, .05, z) + .8 * step(.052, .075, x) * step(-.015, -.055, y) * step(.015, .05, z) * step(-.13, -.10, y); lip = step(.016, .026, x) * step(.075, .060, x) * step(-.050, -.060, y) * step(-.092, -.082, y) * step(.10, .125, z); brow = step(.030, .050, q[:, 0]) * step(.045, .060, y) * step(.100, .085, y) * step(.03, .07, z)
    for w, n, long, wide, fall, lift, cells, seed in ((chin, 86, (.10, .25), (.034, .058), .92, .30, (5, 5, 7), 41), (lip, 26, (.055, .105), (.022, .036), .80, .45, (5, 7), 42), (brow, 16, (.045, .085), (.020, .032), .60, .60, (6, 7, 5), 43)):
        i, u, p = fur.scatter(v, t, w + 1e-9, n, seed); nn = np.einsum("nij,ni->nj", vn[t[i]], u); nn /= np.linalg.norm(nn, axis=1, keepdims=True); m = len(p); side = seen(b, p)[:, :1] * [[3.0, 0, 0]]; flow = np.array([0, -1.0, .10]) + side @ TILT.T; P, uv, N = fur.grow(f, p, nn, flow, r.uniform(*long, m), r.uniform(*wide, m), np.full(m, lift), np.full(m, fall), r.choice(cells, m), CELLS, seed, curl=.08, off=.003, twist=.5); out.append(dict(p=P, uv=uv, n=N, root=p, shade=(.62, .84, 1, 1), soft=(0, .06, .16, .30)))
    return out


MATERIAL = {"body": "metal=0 flags=char", "head": "glowk=6 metal=0 flags=char"}; HAIR = "rough=0.82 metal=0 flags=char,alpha,twoside"; SCALE = {}; BIND = {"soft": .030, "rounds": 8, "much": .6}
