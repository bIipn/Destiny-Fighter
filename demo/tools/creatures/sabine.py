"""Sabine Jack: an alligator as old as the bridge he lives under, who got tired of crawling. A back like a road of broken stone with duckweed in the ruts, a belly the colour of the river bottom, half a century of other people's fishing tackle round his middle, and round his neck the whitewall tyre from the landing stage, which he swam through as a young one and never got off again."""
import numpy as np
from scipy.spatial import cKDTree

import anatomy as an
import body as bd
import faces
import field as fd
import fur
import heads
import hide
import noise
import parts as pt
import weigh
from noise import near, over, soft, step

ID = "sabine"; PARTS = ("hide", "gum"); EYE = .0212; SHUT = 9.0
TAIL = [55, 57, 58, 59, 60, 61, 62]; LINES = ([63, 64], [65, 66])


def bones():
    b = bd.Body(clav=(.110, 1.615, -.01), shoulder=.215, upper=.315, fore=.320, thigh=(.135, -.01, 0), leg=.380, calf=.365, neck=(0, .125, .120), head=(0, .065, .115), spine=(.17, .210, .210), hand=1.36, foot=1.42, fingers=.95)
    F = frame(b); b.face(eye=F(.0455, .049, .010), lip=F(0, -.044, .200), cheek=F(.082, -.010, .0), brow=F(.056, .066, .000), nose=F(0, .030, .216)); b.loose(TAIL, tail_line(b)[::3][:7], "Pelvis"); return b


def frame(b): return heads.Frame(b["Head"] + (0, .040, .030), nod=8, size=1.55)


def tail_line(b): return b["Pelvis"] + fd.curve([(0, .035, -.085), (0, -.010, -.25), (.004, -.140, -.42), (.010, -.33, -.56), (.018, -.53, -.71), (.022, -.705, -.92), (.012, -.800, -1.16), (-.012, -.838, -1.42)], 22)


THICK = ([0, .10, .28, .5, .75, .92, 1], [.158, .141, .113, .081, .052, .032, .012])


# ---------------------------------------------------------------- shape
def sculpt(b):
    f = fd.Field(PARTS); sk = dict(part="hide"); s0, s2 = b["Spine"], b["Spine2"]; F = frame(b)
    an.trunk(f, b, chest=(.228, .196), waist=(.236, .206), hips=(.226, .190), part="hide", k=.075, neck=.127, hump=.090, pecs=0); f.egg((0, s0[1] + .01, .095), (.200, .20, .172), k=.09, bone="Spine", **sk); f.egg((0, s2[1] - .05, .042), (.196, .20, .154), k=.09, bone="Spine2", **sk); f.egg((0, s2[1] + .06, -.090), (.196, .18, .128), k=.09, bone="Spine2", **sk)
    f.cone(b["Neck"] + (0, -.09, -.02), F(0, -.006, -.035), .175, .126, k=.08, bone="Neck", **sk); f.egg(F(0, -.066, -.060), (.088, .050, .070), k=.05, turn=F.turn(), bone="Neck", **sk)                                                                                       # bull neck and wattle
    for side in ("L ", "R "):
        s = 1 if side == "L " else -1; an.arm(f, b, side, upper=.080, fore=.074, wrist=.053, part="hide", shoulder=.92, dry=.0, k=.045); an.leg(f, b, side, thigh=.135, knee=.078, calf=.080, ankle=.056, part="hide", dry=.05, k=.045, seat=.75); f.egg(b[side + "Thigh"] + (s * -.010, -.05, .01), (.124, .185, .142), k=.10, bone=side + "Thigh", **sk)
    f.ends = {s: an.hand(f, b, s, thick=.0190, palm=.043, tip=.024, part="hide", k=.011, knuckle=1.05) for s in ("L ", "R ")}; f.toes = {s: an.foot(f, b, s, wide=.074, high=.052, toes=(.95, 1.10, 1.05, .85), toe=.0170, reach=.092, part="hide", splay=1.15, heel=1.15) for s in ("L ", "R ")}
    for s in ("L ", "R "): [f.egg((b[f"{s}Finger{i}1"] + b[f"{s}Finger{j}1"] + b[f"{s}Finger{i}"] + b[f"{s}Finger{j}"]) / 4, (.030, .0050, .020), k=.010, turn=b.R[bd.B[s + "Hand"]].T, bone=s + "Hand", **sk) for i, j in ((1, 2), (2, 3), (3, 4))]                                    # webs
    q = tail_line(b); t = np.linspace(0, 1, 22); r = np.interp(t, *THICK); f.tail = q, t, r; name = lambda i: bd.NAMES[TAIL[min(i // 3, 6)]] if i > 1 else "Pelvis"  # noqa: E731
    for i in range(21): flat = 1 - .30 * step(.1, .8, t[i]); f.cone(q[i], q[i + 1], r[i], r[i + 1], k=.03, flat=(flat, 1.04), side=(1, 0, 0), bone=name(i), **sk)
    # the crest of the tail: two rows of teeth that run into one
    s = .10
    while s < .97:
        at, e, up, rad = along_tail(f, s); one = s > .52; h = .30 * rad + .024
        for x in ((0,) if one else (-1, 1)): a = at + up * rad * (.88 if one else .80) + np.array([x * rad * .42, 0, 0]); f.cone(a - e * rad * .10, a + up * h + e * h * .55 + np.array([x * .010, 0, 0]), .60 * h + .006, .0045, k=.012, flat=(1, .42), side=e, bone=name(int(s * 21)), **sk)
        s += .030 + .034 * rad / .13
    head(f, b)
    for x, y, z, m in ((.030, .030, -.098, 1.15), (.066, .010, -.098, .95), (.034, .020, -.140, 1.2), (.074, -.006, -.142, 1), (.036, -.010, -.182, 1.0)):      # the big plates on his neck
        for s in (1, -1): n = F.way(s * x * 7, .85, -.42); n /= np.linalg.norm(n); p = f.meet(F(s * x, y, z) + n * .15, -n, .3)[0]; f.cone(p - n * .006, p + n * .018 * m - F.way(0, 0, .012), .026 * m, .006, k=.012, flat=(1, .72), side=F.way(0, .3, 1), bone="Neck", **sk)
    f.body = b; f.zone = np.array([zone(n) for n in f.bone]); f.long_ones = np.array([i for i, n in enumerate(f.bone) if n and any(k in n for k in fur.LIMBS)]); f.head_turn = F.T; f.at_tail = cKDTree(np.stack([along_tail(f, x)[0] for x in np.linspace(0, 1, 400)])); return f


def zone(n):
    """0 trunk and neck, 1 tail, 2 arms and legs, 3 head."""
    n = (n or "").split("+")[0]; return 3 if n == "Head" else 1 if n in [bd.NAMES[i] for i in TAIL] else 2 if any(k in n for k in fur.LIMBS) else 0


def along_tail(f, s):
    """The middle of the tail at s (0..1), the way it runs there, which side is its top, and how thick it is."""
    q, t, r = f.tail; at = np.array([np.interp(s, t, q[:, j]) for j in range(3)]); e = np.array([np.interp(min(s + .03, 1), t, q[:, j]) - np.interp(max(s - .03, 0), t, q[:, j]) for j in range(3)]); e /= np.linalg.norm(e); up = np.cross((1.0, 0, 0), e); up *= np.sign(up[1] - up[2]); return at, e, up / np.linalg.norm(up), np.interp(s, t, r)


SNOUT = ((.083, .000), (.083, .055), (.0835, .100), (.0755, .130), (.0785, .168), (.0660, .204), (.0370, .224), (0, .230))


def edge(F, y, inn=0.0, back=0.0):
    """The line of his lips from one corner of the mouth round the snout to the other."""
    p = [(x - inn, z - back * min(1, i / 4)) for i, (x, z) in enumerate(SNOUT[:-1])]; return fd.curve([F(-x, y, z) for x, z in p] + [F(0, y, SNOUT[-1][1] - back)] + [F(x, y, z) for x, z in p[::-1]], 61)


def head(f, b):
    F = frame(b); T = F.turn; sk = dict(bone="Head", part="hide"); jw = dict(bone="Head+jaw", part="hide"); sd = F.way(1, 0, 0); f.zoom = F.size / 1.22
    f.egg(F(0, .012, -.030), (.094, .046, .074), k=.03, turn=T(), **sk); f.slab(F(0, .044, -.036), (.058, .012, .040), round=.012, k=.018, turn=T(4), **sk); f.cone(F(0, .008, .020), F(0, .002, .168), .079, .068, k=.03, flat=(1, .62), side=sd, **sk); f.egg(F(0, .003, .172), (.068, .038, .052), k=.02, turn=T(), **sk)
    f.line([F(-.056, .038, -.074), F(0, .046, -.082), F(.056, .038, -.074)], [.012, .010, .012], k=.014, **sk)                                                                                                                                                                         # back of the skull
    for s in (1, -1):
        f.line([F(s * .038, .038, .034), F(s * .034, .036, .070), F(s * .024, .033, .115), F(s * .014, .030, .160)], [.014, .0110, .0080, .0060], k=.022, **sk); f.line([F(s * .080, .000, -.030), F(s * .087, .001, .028), F(s * .080, .000, .085)], [.020, .018, .014], k=.026, **sk)      # ridges in front of the eyes, cheeks
        e = b["LEye" if s > 0 else "REye"]; f.egg(F(s * .042, .044, .002), (.030, .025, .040), k=.020, turn=T(0, s * 14, 0), **sk); f.zoom, big = 1.0, f.zoom; f.egg(e, EYE + .0062, k=.014, **sk); heads.rims(f, F, e, EYE, -8, 52, s, .50, .42, 1.08, 14, thick=.0034, fold=.0044, bag=.0038, duct=.018, part="hide"); f.zoom = big; f.line([F(s * .036, .064, .026), F(s * .046, .0700, .008), F(s * .054, .062, -.014)], [.0045, .0070, .0050], k=.020, **sk)
        f.stroke([F(s * .0060, .040, .204), F(s * .0135, .0415, .211), F(s * .0210, .037, .206)], .0060, -.0060); f.egg(F(s * .066, -.022, -.050), (.040, .046, .054), k=.030, turn=T(), **sk)                                                                                        # nostrils on top, jowls
    f.egg(F(0, .022, .203), (.032, .0175, .024), k=.012, turn=T(-8), **sk)
    # lips that run in waves over the big teeth; a piece of the right one is gone
    f.line(edge(F, -.0135, .002), .0098 + .0030 * np.sin(np.linspace(0, 1, 61) * 41) ** 2, k=.012, **sk); f.egg(F(-.083, -.012, .146), (.0150, .0165, .0150), k=.006, turn=T(0, 0, 14), op=fd.CUT)
    for pts, w, m in SCARS: f.stroke([F(*x) for x in pts], w, -m)
    f.cone(F(.074, -.038, -.050), F(.068, -.042, .080), .036, .0275, k=.024, both=True, **jw); f.cone(F(.068, -.042, .080), F(.048, -.039, .172), .0275, .0205, k=.020, both=True, **jw); f.egg(F(0, -.039, .182), (.054, .0185, .034), k=.018, turn=T(), **jw); f.egg(F(0, -.050, .060), (.070, .016, .120), k=.024, turn=T(), **jw)
    f.line(edge(F, -.0225, -.006), .0046, k=.003, op=fd.CUT); f.egg(F(0, -.0225, .085), (.066, .0130, .122), k=.005, turn=T(), op=fd.CUT, part="gum"); f.line(edge(F, -.0165, .0135, .012), .0060, k=.006, bone="Head", part="gum"); f.line(edge(F, -.0285, .0165, .018), .0060, k=.006, bone="Head+jaw", part="gum"); f.zoom = 1.0


SCARS = ((((-.068, .012, .176), (-.052, .024, .142), (-.036, .038, .100), (-.038, .048, .064)), .0085, .0060), (((-.040, .024, .188), (-.024, .034, .154), (-.016, .036, .120)), .0070, .0045), (((.080, .004, .128), (.046, .028, .110), (.006, .036, .100)), .0075, .0050))


# ---------------------------------------------------------------- surface
def squares(u, v, seed, cut=.86):
    """Plates in rows: how high each place on its plate is (0 in the ruts), the place on the plate across and along, and a number for each."""
    i, j = np.round(u), np.round(v); a, c = u - i, v - j; k = np.stack([i * 3.71 + 2.3, j * 5.13 + 1.7, 0 * i + seed], 1); n = soft(k, 1.0, 1, seed=seed); d = (np.abs(a * 2) ** 3 + np.abs(c * 2) ** 3) ** (1 / 3) + .16 * soft(np.stack([u * 2.3, v * 2.3, 0 * u], 1), 1, 2, seed=seed + 1); return 1 - step(cut - .20, cut + .06, d), a, c, np.clip(.5 + n, 0, 1)


def places(f, p, own):
    """Where on the animal a point is: its zone, how far round from the middle of the back (radians), and how far along."""
    b = f.body; q = frame(b).seen(p); z = np.where((f.zone[own] == 0) & (q[:, 1] > -.050 - .30 * np.minimum(q[:, 2], 0)) & (q[:, 2] > -.075), 3, f.zone[own]); mid = np.interp(p[:, 1], [b[n][1] for n in ("Pelvis", "Spine", "Spine1", "Spine2", "Neck", "Head")], [b[n][2] + d for n, d in (("Pelvis", .0), ("Spine", .02), ("Spine1", .01), ("Spine2", .0), ("Neck", -.01), ("Head", -.05))]); th = np.arctan2(p[:, 0], -(p[:, 2] - mid)); al = p[:, 1].copy(); t = z == 1
    if t.any():
        i = f.at_tail.query(p[t])[1] / 399; at, e, up, _ = (np.array(x) for x in zip(*[along_tail(f, x) for x in np.linspace(0, 1, 400)])); j = np.round(i * 399).astype(int); d = p[t] - at[j]; th[t] = np.arctan2(d[:, 0], (d * up[j]).sum(1)); al[t] = -i * 1.75 + b["Pelvis"][1] - .02
    return z, th, al


def relief(f, p, M, own, fine):
    b = f.body; F = frame(b); z, th, al = places(f, p, own); tail, limb_, skull = (z == 1).astype(float), (z == 2).astype(float), (z == 3).astype(float); body_ = 1 - tail - limb_ - skull; hide_, gum_ = M[:, 0], M[:, 1]; a = np.abs(th); big = soft(p, 15, 3, seed=3)
    # the road: plates with a keel, in rows across the back and round the tail
    w1, w2 = soft(p, 7, 2, seed=41), soft(p, 7, 2, seed=42); neck_ = step(b["Neck"][1] + .10, b["Neck"][1] + .02, p[:, 1]); pl, u, v, idn = squares(th / .29 + .30 * w1, al / .062 + .35 * w2 + .10 * np.sin(np.round(th / .29) * 2.1), 5, .92); keel = np.exp(-(u / .15) ** 2) * (1 - .9 * np.abs(v + .12)) * pl; road = (body_ * neck_ * step(1.42, 1.12, a + .12 * big) + tail * step(1.9, 1.5, a)) * hide_; high = np.where(idn < .16, .25, .55 + .7 * idn); plates = road * (.0050 * pl + .0125 * keel * step(1.5, .5, a)) * high
    # the belly: flat plates like tiles
    row = al / .0245 + .60 * w2; q2, _, _, id2 = squares(p[:, 0] / .0290 + .55 * w1 + .5 * (np.round(row) % 2), row, 9, .99); worn = step(-.15, .55, soft(p, 8, 3, seed=47)); belly = np.clip(body_ * step(2.02, 2.62, a + .26 * soft(p, 7, 3, seed=46)) + tail * step(2.1, 2.6, a), 0, 1) * hide_; tiles = belly * .0017 * q2 * (1 - .65 * worn)
    # everywhere else: beads, bigger on the outside of arms and legs
    f1, gap, idb, _ = noise.cells(noise.warp(p, 12, .006, 7), 46, 8, .75); bead = np.sqrt(np.clip(1 - (f1 / .62) ** 2, 0, 1)); rest_ = np.clip(1 - road - belly, 0, 1) * (1 - skull) * hide_; beads = rest_ * bead * (.0020 + .0022 * step(.5, .9, idb))
    fold = hide.rings(f.local(p, own), 24, 6, .25) * limb_ * np.isin(own, f.long_ones); s = F.seen(p); bone_ = skull * hide_; crack = 1 - step(.0, .085, noise.cells(noise.warp(p, 30, .008, 4), 52, 6, .95)[1]); lump = soft(p, 60, 3, seed=12)
    calm = 1 - np.clip(1.4 * sum(near(s, (x * .050, .049, .016), (.022, .022, .024)) for x in (1, -1)), 0, 1); h = plates + tiles + beads - .0045 * fold + bone_ * calm * (.0026 * lump - .0013 * crack) + .0020 * big * hide_ * calm; out = dict(big=big, road=road, belly=belly, worn=worn, plate=pl, keel=keel, idn=idn, tile=q2, id2=id2, bead=bead * rest_, fold=fold, crack=crack * bone_, bone=bone_, around=a, head=s)
    if fine: l, net = hide.leather(p, 2, 1.0); g = noise.ridged(p * [1, .4, 1], 150, 2, seed=14); pit = hide.pores(p, 190, 15, .45) * bone_; h = h + hide_ * (l * 1.1 + .0004 * g * road) - .0010 * pit + gum_ * .0005 * soft(p, 180, 2); w, idw = weed(b, p, out); h = h + .0011 * w; out.update(net=net, weed=w, leaf=idw, pit=pit, grain=g)
    return h, out


def weed(b, p, o):
    """Duckweed: tiny round leaves, thick in the ruts of the back and on the shoulders."""
    f1, _, idn, _ = noise.cells(p, 270, 21, .8); high = step(b["Pelvis"][1] - .45, b["Spine1"][1], p[:, 1]); much = soft(p, 9, 3, seed=22) + .55 * o["road"] * (1 - .8 * o["plate"]) + .42 * high * step(2.0, 1.0, o["around"]) + .30 * o["bone"] * step(.0, .03, o["head"][:, 1]) + .50 * np.exp(-((p[:, 1] - b["Spine"][1] - .20 - .05 * soft(p, 5, 2, seed=23)) / .055) ** 2) * (1 - o["bone"]) - .62; return (idn < np.clip(much * 2.6, 0, .92)) * np.sqrt(np.clip(1 - (f1 / .50) ** 2, 0, 1)), idn


# ---------------------------------------------------------------- colour
def shaded(b, p, n):
    """The undersides of his arms and the insides of his legs, where the sun never came: as pale as the belly."""
    out = np.zeros(len(p))
    for side in ("L ", "R "):
        s = 1 if side == "L " else -1; out = np.maximum(out, step(-.1, .6, -n[:, 0] * s + .45 * n[:, 2] + .3 * soft(p, 10, 2, seed=44)) * near(p, b.between(side + "Thigh", side + "Calf", .30), (.16, .30, .20))); m = b.between(side + "UpperArm", side + "Forearm", .55); out = np.maximum(out, step(.0, .7, -n[:, 1] * .8 - n[:, 0] * s * .4 + .3 * soft(p, 10, 2, seed=45)) * near(p, m, (.22, .24, .16)))
    return out


def paint(k):
    p, b = k.p, k.body; hide_, gum_ = k.M[:, 0], k.M[:, 1]; q = k.head; mid, fine_ = soft(p, 14, 3, seed=2), soft(p, 80, 2, seed=3); big = soft(p, 5, 3, seed=5); a = k.around
    col = np.array((.140, .136, .092)) * (1 + .35 * mid + .25 * fine_)[:, None]; flank = step(1.0, 1.7, a) * (1 - k.bone); col = over(col, np.array((.225, .205, .140)) * (1 + .3 * mid)[:, None], flank * (.55 + .3 * mid)); col = over(col, np.array((.062, .062, .048)), step(.05, .5, big) * .50 * (1 - k.belly)); col = over(col, np.array((.170, .155, .110)) * (1 + .3 * mid)[:, None], k.bone * .60)
    worn = np.clip(k.keel * k.road * 1.3 + step(.3, .9, k.bead) * .35 + k.bone * step(.1, .5, soft(p, 60, 3, seed=12)) * .4, 0, 1); col = over(col, np.array((.300, .280, .220)) * (1 + .4 * fine_)[:, None], worn * step(-.35, .35, mid + .2) * .60)
    pale = np.array((.365, .345, .265)) * (1 + .20 * mid + .12 * fine_)[:, None]; pale = over(pale, (.175, .165, .105), step(-.25, .45, big + .5 * mid) * .70); pale = over(pale, (.330, .245, .200), step(.35, .75, soft(p, 11, 3, seed=48)) * .35); chin = k.bone * step(-.026, -.046, q[:, 1]) + (1 - k.bone) * near(q, (0, -.10, -.03), (.09, .06, .10)); inner = shaded(b, p, k.n) * (1 - k.bone) * (1 - k.road); each = (.80 + .34 * k.id2)[:, None]; col = over(col, pale * each, np.clip(k.belly * (.62 + .22 * k.worn) + chin * .70 + inner * .55, 0, 1))
    rut = np.clip(k.road * (1 - k.plate) + k.belly * (1 - k.tile) * (.95 - .5 * k.worn) + k.crack * .9 + .35 * k.net + .5 * k.fold, 0, 1); col *= (1 - .55 * rut)[:, None]; col = over(col, np.array((.085, .105, .032)), k.road * (1 - .7 * k.plate) * step(-.2, .3, mid) * .6)
    # scars where the skin never got its colour back
    scar = np.zeros(len(p)); F = frame(b)
    for pts, w in (*(([F(*x) for x in q_], w_ * .75) for q_, w_, _ in SCARS), ((b["Spine1"] + (.08, .10, .20), b["Spine1"] + (.02, .03, .215), b["Spine1"] + (-.06, -.07, .21)), .008), ((b.at("L UpperArm", .06, .0, .08), b.at("L UpperArm", .17, .03, .07), b.at("L UpperArm", .26, .05, .05)), .008)):
        for g, h in zip(pts[:-1], pts[1:]): e = h - g; t = np.clip((p - g) @ e / (e @ e), 0, 1); scar = np.maximum(scar, 1 - step(w * .5, w * 1.35, np.linalg.norm(p - g - t[:, None] * e, axis=1) + .002 * soft(p, 120, 2)))
    lip = near(q, (-.080, -.008, .146), (.014, .014, .016)); col = over(col, np.array((.46, .335, .285)) * (1 + .35 * fine_)[:, None], np.clip(scar + lip, 0, 1) * .72 * hide_); lids = sum(near(q, (s * .048, .050, .014), (.017, .017, .017)) for s in (1, -1)); col = over(col, (.045, .038, .028), np.clip(lids, 0, 1) * .75 * hide_)
    col = over(col, np.array((.47, .300, .240)) * (1 + .3 * fine_ + .2 * mid)[:, None], gum_); mud = np.clip(step(.10, .60, .40 - p[:, 1] * 1.5 + .5 * soft(p, 9, 3, seed=9)) + .55 * step(.25, .6, soft(p, 7, 3, seed=10)) * rut + .75 * k.belly * step(.02, .50, soft(p * [1, .45, 1], 10, 3, seed=49) + .55 * (b["Spine1"][1] - p[:, 1])), 0, 1); col = over(col, np.array((.265, .215, .150)) * (1 + .35 * fine_)[:, None], mud * .72 * hide_)
    leaf = np.stack([.235 + .16 * k.leaf, .385 + .16 * k.leaf, .050 + .03 * k.leaf], 1); col = over(col, leaf, step(.15, .5, k.weed) * .95); col *= (.42 + .58 * step(.05, .62, k.ao))[:, None]; col[:, 0] *= 1 + .05 * mid
    wet = np.clip(gum_ + (.42 * step(-.05, .55, big + .2) + .45 * k.belly) * (1 - mud) + .6 * lids, 0, 1); rough = noise.mix(.66 + .12 * mid + .10 * rut, .32 + .06 * fine_, wet); rough = noise.mix(rough, .94, mud * .85); rough = noise.mix(rough, .40, step(.15, .5, k.weed)); return {"colour": np.clip(col, .004, 1) ** .78, "rough": np.clip(rough, .14, 1), "bare": np.ones(len(p))}          # .78: the dark tones lifted, so that he does not turn into a black shape at night


# ---------------------------------------------------------------- eyes, teeth, claws, and what the river hung on him
def pieces(b, f):
    F = frame(b); out = heads.eyes(b, F, EYE, -8, 52, heads.iris((.17, .135, .025), (.66, .57, .17), ((.26, .20, .08), (.10, .075, .045)), .98, ("slit", .105, .74), .25, shine=(.95, .50, .12)), size=2.8); r = np.random.default_rng(4); up, dn = [], []; ivory = heads.ivory((.68, .58, .37), (.24, .15, .075), (.50, .38, .22), .9)
    for low, line, n in ((0, edge(F, -.0170, .0060, .003), 36), (1, edge(F, -.0270, .0145, .014), 34)):
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
        for i, a in enumerate(np.linspace(.020, s[-1] - .020, n)):
            if (low, i) in ((0, 9), (0, 22), (1, 13), (1, 27), (0, 27)): continue
            c, e = (np.array([np.interp(a, s, line[:, j]) for j in range(3)]), np.array([np.interp(a + .004, s, line[:, j]) - np.interp(a - .004, s, line[:, j]) for j in range(3)])); e /= np.linalg.norm(e); u = abs(a / s[-1] - .5) * 2; big = 1.55 if (i in (8, 27, 14, 21) if not low else i in (7, 26, 15, 18)) else 1.0; long = r.uniform(.0095, .0140) * big * ((1 if big > 1 else .50) if low else 1) * (1.1 - .35 * step(.55, 1, u)); o = F.way(0, 1 if low else -1, 0); side = np.cross(e, o); side *= np.sign(side @ (c - F(0, 0, .10))); wide = .0088 * big ** .8 * (.8 if low else 1) * r.uniform(.9, 1.15)
            (dn if low else up).append(pt.tooth(c - o * .004, c + o * long * F.size + side * long * (.16 if low else .30) + e * r.normal() * .0015, wide, wide * .92, e, blunt=r.uniform(.16, .42), rings=4, sides=6, bend=.10))
    out += [pt.Piece("teeth_up", *pt.join(up), "head", "Head", look=ivory, size=1.3), pt.Piece("teeth_low", *pt.join(dn), "head", "Head", jaw=1.0, look=ivory, size=1.3), heads.tongue(F, 0, -.034, .072, .050, 1.8, .22, 0)]; horn = heads.horny((.040, .036, .028), (.27, .23, .165))
    out += [pt.Piece(f"claw{s}{i}", *heads.claw(e - w * .007, w, u, .036 if i else .030, r_ * .72, .62), "head", f"{s}Finger{i}2", look=horn, size=.8) for s in f.ends for i, (e, w, u, r_) in f.ends[s].items() if i < 4]
    for s in ("L ", "R "): out.append(pt.Piece(f"toes{s}", *pt.join([heads.claw(e - w * .006, w + (0, -.12, 0), u, .040, r_ * .68, .5) for e, w, u, r_ in f.toes[s][:3]]), "head", s + "Toe0", look=horn, size=.8))
    return out + tackle(b, f) + tyre(b, f)


def hook(at, way, side, size, thick=.0021):
    """A fish hook: straight shank from its eye, round bend, point. Gives points, faces, numbers."""
    way, side = way / np.linalg.norm(way), side - way * (side @ way) / (way @ way); side = side / np.linalg.norm(side); t = np.linspace(0, np.pi * 1.12, 7); L = size; r = size * .30; bend = [at + way * (L * .72 + r * np.sin(a)) + side * (r - r * np.cos(a)) for a in t]; return pt.tube(np.array([at, at + way * L * .36, *bend, bend[-1] - way * L * .16]), np.array([1, 1, 1, 1, 1.05, 1.1, 1.05, 1, .8, .25]) * thick, 5)


def rust(P, n, a): k = soft(P, 90, 3, seed=2); ru = step(-.35, .3, soft(P, 60, 3, seed=5)); c = noise.mix(np.array((.32, .30, .27)), np.array((.36, .150, .055)), ru[:, None]) * (1 + .4 * k)[:, None]; return {"colour": c, "rough": noise.mix(.38, .85, ru), "bare": np.full(len(P), .1), "height": .0004 * k}


def cord(P, n, a): k = soft(P, 70, 3, seed=2); w = np.sin(a[:, 1] * 6.283 * 3 + a[:, 2] * 420); c = np.array((.175, .150, .105)) * (1 + .5 * k + .30 * w)[:, None]; c = over(c, (.11, .15, .04), step(.1, .5, soft(P, 25, 2, seed=8)) * .6); return {"colour": np.clip(c, 0, 1), "rough": np.full(len(P), .85), "bare": np.full(len(P), .1), "height": .0006 * w}


def enamel(top, low, spots=None, chip=.30):
    """A painted lure: dark back, light belly, spots, and paint that has come off."""
    def look(P, n, a):
        k = soft(P, 120, 3, seed=4); c = noise.mix(np.array(top), np.array(low), step(-.35, .25, -a[:, 2] + .1 * k)[:, None])
        if spots: c = over(c, spots, step(.30, .36, soft(P, 260, 1, seed=9)))
        off = step(chip, chip + .05, soft(P, 95, 3, seed=6)); c = over(c, (.50, .40, .27), off); c *= (1 + .15 * k)[:, None]; return {"colour": np.clip(c, 0, 1), "rough": noise.mix(.22, .75, off), "bare": np.full(len(P), .1), "height": -.0004 * off}
    return look


def lure(at, way, side, long, fat):
    """The body of a wooden plug, lying along `way`; `side` is its back."""
    v, t, a = pt.ball(at, fat, 8, 10, front=way, up=side, stretch=(.72, 1.0, long / fat)); return v, t, a


def tackle(b, f):
    out = []; r = np.random.default_rng(8); y = b["Spine"][1]; turns = np.linspace(20, 20 + 360 * 4, 121); wob = lambda t: y + .055 + .050 * np.sin(np.radians(t * .25 + 30)) + .034 * np.sin(np.radians(t)) * np.where(t % 720 < 360, 1, -1) + .006 * soft(np.stack([t * .021, 0 * t, 0 * t], 1), 1, 2)  # noqa: E731
    line = f.round(wob(turns), turns, .0050); skin = lambda v: weigh.carried(f, v)  # noqa: E731
    v, t, a = pt.tube(line, .0066, 5, cap=False); out.append(pt.Piece("rope", v, t, a, "head", skin(v), look=cord, size=.75)); knot = f.round(y + .05, [-22], .010)[0]; v, t, a = pt.join([pt.ball(knot, .015, 6, 8)] + [pt.tube(fd.curve([knot, knot + (dx, -.06, .012), knot + (dx * 1.7, -.13, .004)], 6), .0058, 5) for dx in (-.02, .025)]); out.append(pt.Piece("knot", v, t, np.column_stack([a[:, 0], a[:, 1], a[:, 2]]), "head", skin(v), look=cord, size=.8))
    # short lines with hooks, some of them stuck in his hide
    cords, hooks = [], []
    for g in (-68, -44, 4, 31, 58, 84, 118, 152, 201, 236, 268):
        i = int(np.argmin(np.abs(turns - (g % 360) - 360 * r.integers(0, 4)))); s = line[i]; o = np.array([np.sin(np.radians(g)), 0, np.cos(np.radians(g))]); d = r.uniform(.05, .12); m = f.round(s[1] - d * .5, [g + r.normal() * 5], .010)[0]; e = f.round(s[1] - d, [g + r.normal() * 9], .008)[0]; cords.append(pt.tube(fd.curve([s, m, e], 5), .0021, 4, cap=False)); hooks.append(hook(e + o * .003, e - m + o * .006, np.cross(e - m, o) * r.choice([-1, 1]) + o * .4 * np.linalg.norm(e - m), r.uniform(.030, .046)))
    for n, x, l, z in (("snoods", cords, cord, .6), ("hooks", hooks, rust, .8)): v, t, a = pt.join(x); out.append(pt.Piece(n, v, t, a, "head", skin(v), look=l, size=z))
    # lures that nobody dared to ask back
    for i, (g, h, long, fat, tilt, look) in enumerate(((-32, -.075, .046, .0135, 35, enamel((.42, .035, .025), (.72, .66, .52), (.04, .03, .03))), (66, .012, .040, .0120, -55, enamel((.10, .17, .055), (.66, .62, .20), (.03, .05, .02))), (140, -.045, .050, .0125, 80, enamel((.09, .10, .13), (.60, .60, .58))))):
        c = f.round(y + .05 + h, [g], fat * .9)[0]; o = np.array([np.sin(np.radians(g)), 0, np.cos(np.radians(g))]); x = np.cross((0, 1.0, 0), o); w = x * np.cos(np.radians(tilt)) + np.array([0, 1.0, 0]) * np.sin(np.radians(tilt)); body_ = lure(c, w, o, long, fat); out.append(pt.Piece(f"lure{i}", *body_, "head", skin(body_[0]), look=look, size=1.5)); trio = pt.join([hook(c - w * long * u, -w * .4 - np.array([0, 1.0, 0]) + o * .1, x * np.cos(q) + o * np.sin(q), .024, .0015) for u in (-.45, .85) for q in (.3, 2.4, 4.5)]); out.append(pt.Piece(f"trio{i}", *trio, "head", skin(trio[0]), look=rust, size=.8))
    return out + floats(b, f, y)


def floats(b, f, y):
    """Two of them hang free: a cork float and a big spoon."""
    out = []
    for i, (g, bones_, long) in enumerate(((47, LINES[0], .17), (-62, LINES[1], .15))):
        o = np.array([np.sin(np.radians(g)), 0, np.cos(np.radians(g))]); a = f.round(y + .035, [g], .012)[0]; m = np.maximum.reduce([a, a]) + o * .014 - (0, long * .5, 0); e = a + o * .020 - (0, long, 0); b.loose(bones_, [a, m], "Pelvis"); one, two = (bd.NAMES[x] for x in bones_)
        out += [pt.Piece(f"line{i}a", *pt.tube(np.array([a, m]), .0021, 4, cap=False), "head", one, look=cord, size=.6), pt.Piece(f"line{i}b", *pt.tube(np.array([m, e]), .0021, 4, cap=False), "head", two, look=cord, size=.6)]
        if i == 0: v, t, q = pt.ball(e - (0, .024, 0), .024, 9, 12, front=(0, -1, 0), up=o); out.append(pt.Piece("float", v, t, np.column_stack([q[:, 0], q[:, 1], np.where(q[:, 0] < .5, 1.0, -1.0)]), "head", two, look=enamel((.50, .045, .030), (.70, .66, .56), None, .22), size=1.4))
        else:
            v, t, q = pt.ball(e - (0, .030, 0), .015, 7, 10, front=(0, -1, 0), up=o, stretch=(1.0, .22, 2.3)); out.append(pt.Piece("spoon", v, t, q, "head", two, look=lambda P, n, a: {"colour": np.array((.55, .47, .30)) * (1 + .4 * soft(P, 90, 3))[:, None], "rough": np.full(len(P), .28), "bare": np.full(len(P), .1)}, size=1.3)); trio = pt.join([hook(e - (0, .064, 0), np.array([0, -1.0, 0]) + o * .1, np.array([np.cos(q_), 0, np.sin(q_)]), .030, .0017) for q_ in (.3, 2.4, 4.5)]); out.append(pt.Piece("spoonhooks", *trio, "head", two, look=rust, size=.8))
    return out


TYRE = dict(at=(0, .004, .020), axis=(0, .80, .60), inner=.168, outer=.262, half=.056)


def on_tyre(b, turn, r, h):
    """A place on the tyre. turn: 0 in front, 90 his left (radians); r: metres from its middle; h: up along its axle. Also gives the way out from the axle."""
    c = b["Neck"] + TYRE["at"]; x = np.array(TYRE["axis"]) / np.linalg.norm(TYRE["axis"]); fw = np.cross((1.0, 0, 0), x); turn = np.asarray(turn, float); o = np.sin(turn)[..., None] * np.array([1.0, 0, 0]) + np.cos(turn)[..., None] * fw; return c + o * np.asarray(r, float)[..., None] + x * np.asarray(h, float)[..., None], o


def tyre(b, f):
    """The old tyre round his neck: worn tread, a whitewall gone yellow, river mussels on it, and the rope it used to hang from."""
    n = 44; g = np.linspace(0, 2 * np.pi, n + 1); i, o, h = TYRE["inner"], TYRE["outer"], TYRE["half"]; cut = np.array([(i, -.62), (i + .010, -.86), (i + .034, -1.04), (i + .060, -1.02), (o - .014, -.90), (o - .002, -.66), (o + .003, 0), (o - .002, .66), (o - .014, .90), (i + .060, 1.02), (i + .034, 1.04), (i + .010, .86), (i, .62)]); dent = 1 - .045 * np.exp(-((g - 2.3) / .5) ** 2) - .035 * np.exp(-((g - 5.4) / .4) ** 2)
    P = np.stack([on_tyre(b, g, c * (.35 + .65 * dent) + .003 * np.sin(3 * g), w * h * (1 + .05 * np.sin(2 * g + 1)))[0] for c, w in cut]); v, t, a = pt.sheet(P); a = np.column_stack([a[:, 0], a[:, 1], np.repeat(cut[:, 0], n + 1)]); q = v[t]; out_ = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); ring = q.mean(1) - on_tyre(b, np.repeat(0.0, 1), np.zeros(1), np.zeros(1))[0]; ax = np.array(TYRE["axis"]) / np.linalg.norm(TYRE["axis"]); rad = ring - (ring @ ax)[:, None] * ax; mid = rad / np.linalg.norm(rad, axis=1, keepdims=True) * (i + .040)
    if (out_ * (ring - mid)).sum() < 0: t = t[:, ::-1]
    bone = np.zeros((1, 81)); bone[0, bd.B["Spine2"]], bone[0, bd.B["Neck"]] = .55, .45; hang = lambda x: np.repeat(bone, len(x), 0); r = np.random.default_rng(12)  # noqa: E731

    def rubber(P, N, a):
        u, w, rr = a[:, 0] * 2 * np.pi, a[:, 1] * 2 - 1, a[:, 2]; k, fine = soft(P, 22, 3, seed=2), soft(P, 160, 2, seed=3); tread = step(.50, .56, np.abs(w)) * 0 + (rr > o - .010); z = np.abs(((u * 34 / (2 * np.pi) + .30 * np.abs(((w * 5) % 2) - 1)) % 1) - .5) * 2; groove = tread * np.maximum(step(.72, .86, z), step(.10, .04, np.abs(np.abs(w) - .17)))
        c = np.array((.105, .102, .098)) * (1 + .35 * k + .3 * fine)[:, None]; wall = step(i + .030, i + .034, rr) * step(o - .036, o - .040, rr) * (1 - tread); white = np.array((.66, .615, .49)) * (1 + .14 * fine)[:, None]; crack = step(.72, .92, noise.ridged(P, 85, 2, seed=6)); c = noise.mix(c, white, (wall * (1 - .85 * step(.05, .45, k)) * (1 - .6 * crack))[:, None])
        mud = np.clip(step(-.15, .55, k + .5 * N[:, 1] - .10) * .75 + groove * .85, 0, .92); c = noise.mix(c, np.array((.355, .285, .180)) * (1 + .3 * fine)[:, None], (mud * (1 - .55 * wall))[:, None]); c = noise.mix(c, np.array((.150, .215, .055)) * (1 + .5 * fine)[:, None], (step(.10, .50, soft(P, 13, 2, seed=8) + .25 * N[:, 1]) * .75)[:, None])
        return {"colour": np.clip(c, 0, 1), "rough": np.clip(.70 + .2 * mud - .25 * step(.2, .6, soft(P, 9, 2, seed=9)), .2, 1), "bare": np.full(len(P), .1), "height": -.0055 * groove - .0012 * crack * wall + .0008 * fine}

    def shell(P, N, a): k = soft(P, 90, 2, seed=5); ring_ = np.sin(a[:, 0] * 34 + 3 * k); c = noise.mix(np.array((.480, .415, .310)), np.array((.205, .150, .095)), step(-.2, .6, ring_)[:, None]); return {"colour": c * (1 + .25 * k)[:, None], "rough": np.full(len(P), .45), "bare": np.full(len(P), .1), "height": .0005 * ring_}
    shells = []
    for turn, side, count in ((.55, .5, 7), (-.9, -.2, 5), (2.6, .6, 6), (4.2, .1, 5), (1.7, -.3, 4)):          # mussels sit in clusters
        for _ in range(count): p_, d = on_tyre(b, turn + r.normal() * .16, o + .002, np.clip(side + r.normal() * .4, -.9, .9) * h); up = np.cross(d, r.normal(size=3)); up = up / np.linalg.norm(up) + d * r.uniform(.15, .75); up /= np.linalg.norm(up); w_ = r.uniform(.0110, .0165); shells.append(pt.ball(p_ + up * w_ * .7 + d * w_ * .25, w_, 5, 7, front=up, up=d, stretch=(.85, .62, 1.45)))          # half open, lying against each other
    p0, d0 = on_tyre(b, -.62, o, 0); loop = [on_tyre(b, -.62 + .05 * np.sin(q), i + .046 + (.066) * np.cos(q), (h + .016) * np.sin(q))[0] for q in np.linspace(0, 2 * np.pi, 11)]; tail = [p0 + d0 * .020, p0 + d0 * .032 + (0, -.07, 0)] + [f.meet(np.array([[p0[0] * k_, p0[1] - y_, .60]]), (0, 0, -1), .7)[0] + (0, 0, .016) for y_, k_ in ((.16, .95), (.26, .84), (.36, .88), (.46, .80))]; line = fd.curve(tail, 16)
    rope = [pt.tube(np.array(loop), .0125, 7), pt.ball(p0 + d0 * .022, .024, 7, 9), pt.tube(line, .0125, 7)] + [pt.tube([line[-1], line[-1] + (x, -.035, .004), line[-1] + (x * 2.1, -.075, .002)], [.0052, .0040, .0020], 4) for x in (-.014, -.004, .006, .016)]; rope = pt.join(rope)
    return [pt.Piece("tyre", v, t, a, "head", hang(v), look=rubber, size=.62), pt.Piece("mussels", *pt.join(shells), "head", hang(pt.join(shells)[0]), look=shell, size=.8), pt.Piece("mooring", *rope, "head", hang(rope[0]), look=cord, size=.6)]


# ---------------------------------------------------------------- weed that hangs from him
CELLS = (3, 1); STYLES = [dict(tones=((.085, .115, .032), (.250, .315, .085)), count=70, clumps=6, wave=.09, waves=2.2, fray=.6, thick=2.0, long=.35), dict(tones=((.130, .122, .058), (.330, .305, .150)), count=46, clumps=5, wave=.12, waves=2.6, fray=.7, thick=1.8, long=.35), dict(tones=((.165, .250, .050), (.400, .530, .105)), count=60, clumps=8, wave=.10, waves=3.0, fray=.8, thick=2.4, long=.3)]


def coat(b, f, v, t, vn):
    r = np.random.default_rng(6); own = np.maximum(f(v)[2], 0); z, th, _ = places(f, v, own); y = b["Spine"][1]; a = np.abs(th); belt = np.exp(-((v[:, 1] - y - .05) / .055) ** 2) * (z == 0); w = 1.0 * belt + .55 * (z == 0) * step(1.6, .8, a) * step(y, y + .3, v[:, 1]) * step(-.1, .4, soft(v, 6, 2, seed=30)) + .7 * (z == 1) * step(1.0, .4, a) * step(-.1, .4, soft(v, 6, 2, seed=31)) + .8 * sum(near(v, b[s + "UpperArm"] + (0, .05, 0), (.12, .10, .12)) for s in ("L ", "R ")) * step(.0, .4, soft(v, 8, 2, seed=32)); w = np.where(z == 3, .25 * near(frame(b).seen(v), (0, -.05, .05), (.06, .02, .12)), w) * (f(v)[1][:, 0] > .5)
    i, u, p = fur.scatter(v, t, np.clip(w, 0, 2), 330, 5); m = len(p); n = np.einsum("nij,ni->nj", vn[t[i]], u); n /= np.linalg.norm(n, axis=1, keepdims=True); P, uv, N = fur.grow(f, p, n, np.tile([0, -1.0, 0], (m, 1)), r.uniform(.07, .19, m), r.uniform(.018, .034, m), r.uniform(.02, .2, m), r.uniform(.5, .95, m), r.choice(3, m, p=(.45, .30, .25)), CELLS, 5, curl=.2, off=.008); out = [dict(p=P, uv=uv, n=N, root=p, shade=(.8, .95, 1, 1), soft=(0, .10, .24, .42))]
    m = 34; g = np.r_[r.uniform(-1.5, 1.5, 24), r.uniform(1.9, 4.4, 10)]; q, o = on_tyre(b, g, np.full(m, TYRE["outer"] + .002), r.uniform(-.8, .3, m) * TYRE["half"]); t_ = np.array([0, .34, .67, 1.0]); long = r.uniform(.07, .20, m); P = q[:, None] + o[:, None] * (.012 + .020 * np.sin(np.pi * t_ * .8))[None, :, None] + np.array([0, -1.0, 0]) * (long[:, None] * t_)[..., None]; x = np.cross(o, (0, 1.0, 0)); x /= np.linalg.norm(x, axis=1, keepdims=True); w = r.uniform(.024, .050, m)[:, None, None, None]; p = P[:, :, None] + x[:, None, None] * w * np.array([-.5, .5])[None, None, :, None]; c = r.choice(3, m, p=(.4, .3, .3)); uv = np.zeros((m, 4, 2, 2)); uv[..., 0] = ((c[:, None] + np.array([.03, .97])) / CELLS[0])[:, None]; uv[..., 1] = (.01 + .98 * t_)[None, :, None]
    out.append(dict(p=p, uv=uv, n=np.broadcast_to(o[:, None, None], p.shape).copy(), root=q, bone=("Spine2", "Spine2"), shade=(.8, .95, 1, 1), soft=(0, .10, .24, .42))); return out


# ---------------------------------------------------------------- how he moves
def hinge(b): return frame(b)(0, -.016, -.052)


def rest(b, v, jaw): return faces.swing(v, step(.1, .9, jaw), hinge(b), -SHUT)


def shapes(b, v, now, jaw, tags):
    skin = np.where(tags == "skin", "skin", tags); F = frame(b); a = faces.Face(F, v, now, skin); a.jaw(step(.1, .9, jaw), hinge(b), 30); a.eyes((b["LEye"], b["REye"]), EYE, -8, 52, .52, -.44, -.04)
    a.pair("BrowDown", ((.040, .066, .010), (.032, .022, .036), (.002, -.0085, .004))); a.pair("BrowOuterUp", ((.046, .066, .0), (.032, .024, .036), (.001, .008, 0))); a.pair("NoseSneer", ((.018, .026, .225), (.030, .026, .05), (.001, .006, -.004)), ((.056, -.008, .150), (.024, .020, .07), (.003, .009, 0))); a.pair("MouthSmile", ((.064, -.024, .010), (.034, .034, .05), (.007, .012, -.008))); a.pair("MouthFrown", ((.064, -.026, .010), (.034, .034, .05), (.002, -.009, 0)))
    a.pair("MouthStretch", ((.062, -.028, .015), (.034, .034, .05), (.009, -.003, -.005))); a.pair("CheekSquint", ((.062, .012, .030), (.030, .024, .04), (0, .006, .001))); a.pair("MouthUpperUp", ((.048, -.010, .200), (.032, .020, .06), (.003, .008, 0))); a.pair("MouthLowerDown", ((.040, -.034, .190), (.030, .018, .06), (.002, -.007, 0))); return a.out


def care(b, v):
    q = frame(b).seen(v); w = .75 + 3.6 * np.exp(-(np.linalg.norm((q - [0, .0, .10]) / [.09, .08, .20], axis=1)) ** 4) + 8 * sum(np.exp(-(np.linalg.norm(q - [s * .048, .050, .014], axis=1) / .030) ** 4) for s in (1, -1))
    for s in ("L ", "R "): w += 1.6 * np.exp(-(np.linalg.norm(v - b.at(s + "Hand", .12), axis=1) / .16) ** 4)
    return w


def sheets(b, c, bone): return np.where(np.char.startswith(bone.astype(str), "Head"), "head", "body")


MATERIAL = {"body": "metal=0 flags=char", "head": "glowk=6 metal=0 flags=char,twoside"}; HAIR = "rough=0.55 metal=0 flags=char,alpha,twoside"; BIND = {"soft": .024, "rounds": 7, "much": .55}; PATCHES = {"body": 100, "head": 46}
RIG = "chain tail " + " ".join(map(str, TAIL)) + " stiff=0.52 damp=0.45 heavy=0.75 reach=24\n" + "".join(f"chain line{i} " + " ".join(map(str, x)) + " stiff=0.02 damp=0.14 heavy=1.3 reach=85\n" for i, x in enumerate(LINES))
