"""Jackalope: a black-tailed jackrabbit the size of a man, with a deer's antlers. One tine is broken, the velvet still hangs from them in shreds, one ear is split, and his nose has been broken more than once. Old tape round his paws."""
import numpy as np

import anatomy as an
import body as bd
import faces
import field as fd
import fur
import heads
import hide
import noise
import parts as pt
from noise import near, over, soft, step

ID = "jack"; PARTS = ("coat", "skin", "gum", "tape"); EYE = .0220; SHUT = 6.0
EARS = {"L ": [61, 62, 63], "R ": [64, 65, 66]}; TAIL = [55, 57]; SCUT = np.array([(0, .060, -.090), (0, .052, -.158), (0, -.070, -.190)])          # the tail, from its root to its tip, told from the hips


def bones():
    b = bd.Body(clav=(.078, 1.335, -.005), shoulder=.168, upper=.285, fore=.285, thigh=(.108, 0, 0), leg=.355, calf=.290, neck=(0, .115, .060), head=(0, .055, .085), spine=(.115, .150, .150), hand=1.12, foot=1.95, fingers=.92)
    F = frame(b); b.face(eye=F(.0365, .024, .034), lip=F(0, -.040, .118), cheek=F(.045, -.015, .050), brow=F(.045, .045, .030), nose=F(-.003, .004, .134))
    for s, x in (("L ", 1), ("R ", -1)): b.loose(EARS[s], ear_line(F, x)[:3], "Head")
    b.loose(TAIL, b["Pelvis"] + SCUT[:2], "Pelvis"); return b


def frame(b): return heads.Frame(b["Head"] + (0, .050, .010), nod=4, size=1.30)


def ear_line(F, s): return np.array([F(.030, .054, -.044), F(.066, .114, -.056), F(.098, .182, -.076), F(.118, .256, -.106)]) if s > 0 else np.array([F(-.030, .054, -.044), F(-.074, .104, -.054), F(-.124, .138, -.070), F(-.176, .134, -.092)])     # the right one hangs over


# ---------------------------------------------------------------- shape
def sculpt(b):
    f = fd.Field(PARTS); ct = dict(part="coat"); pe = b["Pelvis"]
    an.trunk(f, b, chest=(.168, .150), waist=(.126, .114), hips=(.138, .122), part="coat", k=.05, neck=.062, hump=.045, pecs=0); f.egg((0, b["Spine2"][1] - .02, .080), (.090, .15, .085), k=.06, bone="Spine2", **ct); f.egg((0, b["Spine"][1] + .02, .035), (.105, .13, .085), k=.06, bone="Spine", **ct)
    f.egg(pe + (0, .000, -.070), (.105, .100, .070), k=.08, bone="Pelvis", **ct); f.egg(pe + (.075, .085, -.005), (.072, .135, .095), k=.09, turn=(0, 0, 16), bone="Pelvis", both=True, **ct)
    for side in ("L ", "R "):
        s = 1 if side == "L " else -1; an.arm(f, b, side, upper=.067, fore=.056, wrist=.032, part="coat", shoulder=1.12, dry=.15, k=.028); an.leg(f, b, side, thigh=.132, knee=.056, calf=.060, ankle=.034, part="coat", dry=.10, k=.04, seat=.08); f.egg(b[side + "Thigh"] + (s * .022, -.075, -.015), (.082, .170, .128), k=.08, bone=side + "Thigh", **ct)
        X = b.R[bd.B[side + "Hand"]]; w = b[side + "Hand"]; x, y, z = X.T; f.cone(w - x * .030, w + x * .020, .0365, .0350, k=.006, flat=(1.0, 1.06), side=y, bone=side + "Forearm", part="tape"); f.slab(w + x * .058 + z * s * .004, (.034, .0205, .050), round=.018, k=.006, turn=np.stack([x, y, z]), bone=side + "Hand", part="tape")
    f.ends = {s: an.hand(f, b, s, thick=.0150, palm=.034, tip=.022, part="coat", dry=0, k=.008) for s in ("L ", "R ")}; f.toes = {s: an.paw(f, b, s, shank=.036, ball=.047, toe=.0175, reach=.088, spread=26, part="coat") for s in ("L ", "R ")}
    f.cone(b["Neck"] + (0, -.06, .02), frame(b)(0, -.010, -.030), .078, .058, k=.05, bone="Neck", **ct);
    f.egg(pe + (0, -.022, -.074), (.088, .088, .056), k=.08, bone="Pelvis", **ct); tail = dict(bone=bd.NAMES[TAIL[1]], **ct)          # the rump of an animal, closed below, and the tail that hangs over it
    f.cone(pe + SCUT[0], pe + SCUT[1], .034, .042, k=.03, bone=bd.NAMES[TAIL[0]], **ct); f.egg(pe + (0, .008, -.176), (.056, .074, .046), k=.03, turn=(12, 0, 0), **tail); f.cone(pe + (0, -.020, -.180), pe + SCUT[2], .042, .026, k=.045, **tail)
    head(f, b); f.body = b; f.head_turn = frame(b).T; f.long_ones = np.array([i for i, n in enumerate(f.bone) if n and any(k in n for k in fur.LIMBS)]); return f


def head(f, b):
    F = frame(b); T = F.turn; ct = dict(bone="Head", part="coat"); sk = dict(bone="Head", part="skin"); jw = dict(bone="Head+jaw", part="coat"); sd = F.way(1, 0, 0)
    f.egg(F(0, .028, -.016), (.050, .046, .068), k=.02, turn=T(), **ct); f.cone(F(0, .010, .022), F(0, -.014, .100), .046, .032, k=.022, flat=(.90, 1.08), side=sd, **ct); f.cone(F(0, .040, .030), F(-.002, .010, .116), .025, .0195, k=.020, flat=(1.0, .9), side=sd, **ct)                    # skull and a Roman nose
    f.egg(F(.031, -.018, .040), (.026, .036, .052), k=.022, turn=T(), both=True, **ct); f.egg(F(.030, -.042, .004), (.024, .030, .036), k=.024, turn=T(), both=True, **ct)                                                                                                                      # cheeks
    f.egg(F(.0145, -.0165, .112), (.0195, .0175, .0215), k=.010, turn=T(0, 12, 0), both=True, **ct); f.stroke([F(0, -.002, .136), F(0, -.016, .134), F(0, -.036, .122)], .0085, -.0075)                                                                                                         # split lip
    f.stroke([F(-.012, .030, .090), F(.006, .031, .082), F(.018, .022, .078)], .013, -.0045); f.egg(F(-.008, .026, .066), (.012, .008, .013), k=.012, turn=T(-20, 0, -12), **ct); f.egg(F(-.004, .0035, .127), (.0150, .0095, .0100), k=.006, turn=T(-20, 0, 10), **sk)                              # broken, and healed crooked
    for s in (1, -1): f.line([F(s * .004 - .004, .0030, .1365), F(s * .0100 - .004, .0055, .1330), F(s * .0135 - .004, .0095, .1260)], [.0022, .0034, .0016], k=.003, op=fd.CUT)
    for s in (1, -1):
        e = b["LEye" if s > 0 else "REye"]; f.egg(e - F.way(s * .003, 0, .004), EYE + .0085, k=.018, **ct); f.line([F(s * .015, .040, .060), F(s * .031, .048, .044), F(s * .046, .044, .016)], [.006, .0090, .007], k=.028, **ct); heads.rims(f, F, e, EYE, 2, 56, s, .54, .50, 1.10, 14, thick=.0026, fold=.0030, bag=.0026, duct=.026)
    f.cone(F(.030, -.046, .012), F(.010, -.051, .086), .0195, .0150, k=.018, both=True, **jw); f.egg(F(0, -.050, .096), (.0175, .0130, .0175), k=.012, turn=T(), **jw)
    f.line([F(-.030, -.030, .062), F(-.018, -.0345, .102), F(0, -.0350, .124), F(.018, -.0345, .102), F(.030, -.030, .062)], [.0016, .0034, .0040, .0034, .0016], k=.004, op=fd.CUT); f.egg(F(0, -.0355, .070), (.018, .0100, .044), k=.006, turn=T(), op=fd.CUT, part="gum")
    f.egg(F(0, -.0290, .108), (.0115, .0050, .0085), k=.004, turn=T(), bone="Head", part="gum"); f.egg(F(0, -.0435, .102), (.0100, .0045, .0080), k=.004, turn=T(), bone="Head+jaw", part="gum")
    for x, y, z in ((.012, -.012, .131), (.020, -.013, .125), (.026, -.016, .116), (.014, -.021, .130), (.022, -.022, .122), (.028, -.024, .112)): f.egg(F(x, y, z), .0030, k=.004, op=fd.PRESS, amount=-.0014, width=.0045, both=True)                                                                           # where the whiskers grow
    for s, side in ((1, "L "), (-1, "R ")):
        a = fd.curve(ear_line(F, s), 7); out = F.way(s * .50, .05, .82); up = F.way(0, 1, -.35); wd = np.cross(out, up); wd /= np.linalg.norm(wd); r = np.array([.020, .033, .042, .045, .041, .028, .008]); name = lambda i: bd.NAMES[EARS[side][min(i // 2, 2)]] if i else "Head"  # noqa: E731
        for i in range(6): f.cone(a[i], a[i + 1], r[i], r[i + 1], k=.010, flat=(1, .20), side=wd, bone=name(i), part="coat")
        for i in range(1, 5): f.cone(a[i] + out * .0105, a[i + 1] + out * .0100, r[i] * .74, r[i + 1] * .74, k=.007, flat=(1, .30), side=wd, op=fd.CUT, part="skin")
        f.line([a[0] - wd * .020, a[0] + out * .014, a[0] + wd * .020, a[1] + wd * .030], [.009, .010, .009, .006], k=.014, **ct)
        if s > 0: f.egg(a[4] + wd * .044, (.012, .017, .03), k=.004, op=fd.CUT); f.egg(a[5] - wd * .030, .009, k=.003, op=fd.CUT)
        else: f.line([a[6] + wd * .004, a[5] + wd * .004, a[4] - wd * .001, a[3] + wd * .004], [.013, .010, .0065, .0015], k=.003, op=fd.CUT); f.egg(a[3] - wd * .045, (.010, .012, .02), k=.004, op=fd.CUT)


# ---------------------------------------------------------------- surface
FROM = np.array([0, .0, .30]); HEAD = (.11, .15, .15)


def way(b, f, p, own): return fur.lie(b, f, p, own, frame(b).seen(p), HEAD, FROM)


def relief(f, p, M, own, fine):
    coat, skin, gum, tape = (M[:, i] for i in range(4)); b = f.body; big = soft(p * [1, .5, 1], 22, 2, seed=3); out = {"big": big}; q = f.local(p, own); wrap = np.abs(((q[:, 0] + .35 * q[:, 1]) / .021) % 1 - .5) * 2; h = coat * .0030 * big + tape * (.0016 * step(.0, .25, wrap) + .0008 * soft(p, 60, 2))
    if fine:
        d = way(b, f, p, own); s = hide.combed(p, d, .022, .0016, 5); s2 = hide.combed(p, d, .032, .0048, 8); l, net = hide.leather(p, 2, .7); weave = np.sin(q[:, 0] * 3600) * np.sin(q[:, 2] * 3600); h = h + coat * (.0013 * s2 + .0008 * s) + (skin + gum) * l * .8 + tape * .00010 * weave; out.update(hair=s, lock=s2, net=net, wrap=wrap, weave=weave)
    return h, out


# ---------------------------------------------------------------- colour
SAND, TICK, WHITE, INK, GREY = (.335, .262, .178), (.120, .088, .062), (.700, .640, .530), (.042, .036, .034), (.360, .335, .305)


def grizzled(p): return step(.05, .50, soft(p, 5, 2, seed=5) + .25 * soft(p, 17, 2, seed=6))          # where age has gone into his coat


def scut(b, p):
    """Which places belong to his tail: nothing else at the height of his hips reaches that far back."""
    q = p - b["Pelvis"]; return step(-.128, -.155, q[:, 2]) * step(.090, .066, np.abs(q[:, 0])) * step(-.145, -.105, q[:, 1]) * step(.170, .125, q[:, 1])


def markings(b, p, n):
    """The coat of a jackrabbit: sandy and grizzled above, white below, black on the nape, the rump and the ears. Gives how white and how black."""
    F = frame(b); q = F.seen(p); wob = .5 * soft(p, 12, 3, seed=21) + .9 * soft(p, 26, 2, seed=24); body_ = step(b["Pelvis"][1] - .10, b["Pelvis"][1] + .08, p[:, 1]) * step(b["Neck"][1] + .10, b["Neck"][1] - .02, p[:, 1]); wide = np.interp(p[:, 1], [b["Pelvis"][1] - .05, b["Spine1"][1], b["Neck"][1]], [.050, .064, .060]); white = step(.20, 1.0, n[:, 2] + .45 * wob) * step(1.75, .30, (np.abs(p[:, 0] + .018 * soft(p, 5, 2, seed=25)) + .040 * wob) / wide) * body_ * (.92 - .45 * step(.05, .55, soft(p, 9, 3, seed=26)))
    for s in ("L ", "R "): white = np.maximum(white, step(.15, .75, -n[:, 0] * (1 if s == "L " else -1) + wob * .4) * near(p, b.between(s + "Thigh", s + "Calf", .45), (.16, .26, .2)) * .55)
    h = near(q, (0, 0, .03), (.09, .09, .13)); white = np.maximum(white * (1 - h), h * (1.0 * near(q, (0, -.045, .07), (.05, .022, .09)) + .55 * near(q, (.038, .024, .034), (.026, .026, .03)) + .55 * near(q, (-.038, .024, .034), (.026, .026, .03)) + .5 * near(q, (0, -.02, .12), (.035, .018, .03))))
    h = p - b["Pelvis"]; tail = scut(b, p); wedge = tail * step(.014, -.014, np.abs(h[:, 0]) + .012 * wob - np.interp(h[:, 1], [-.060, .075], [.004, .038])); ears = step(.165, .200, q[:, 1] + .010 * wob * 2); black = np.clip(ears + near(q, (0, .02, -.11), (.045, .10, .05)) * .9 + wedge + .85 * step(1.35, .55, (np.abs(p[:, 0]) + .020 * wob) / np.interp(p[:, 1], [b["Pelvis"][1], b["Spine1"][1], b["Neck"][1]], [.030, .060, .022])) * step(-.25, -.70, n[:, 2]) * step(b["Pelvis"][1] - .02, b["Pelvis"][1] + .12, p[:, 1]), 0, 1); white = np.maximum(white, np.maximum(tail, .62 * near(h, (0, -.050, -.135), (.075, .105, .040)))); return np.clip(white, 0, 1), black


def bald(b, p, n): return np.clip(sum(near(p, b.at(s + "Hand", .10, .018), (.05, .05, .05)) * step(.0, .5, n @ b.R[bd.B[s + "Hand"]][:, 1]) for s in ("L ", "R ")), 0, 1)


def paint(k):
    p, b = k.p, k.body; coat, skin, gum, tape = (k.M[:, i] for i in range(4)); F = frame(b); q = F.seen(p); mid, fine_ = soft(p, 15, 3, seed=2), soft(p, 90, 2, seed=3); white, black = markings(b, p, k.n)
    col = np.array(SAND) * (.92 + .30 * k.hair + .28 * k.lock + .22 * mid)[:, None]; tick = step(.15, .75, k.lock + .5 * k.hair + .4 * mid); col = over(col, TICK, tick * .55); col = over(col, np.array(GREY) * (1 + .3 * k.hair)[:, None], grizzled(p) * .60); col = over(col, np.array(WHITE) * (.90 + .20 * k.hair + .16 * k.lock)[:, None], white * .92); col = over(col, np.array(INK) * (1 + .6 * k.hair)[:, None], black * .92); col = over(col, np.array(TICK) * (1 + .5 * k.hair)[:, None], .62 * near(q, (0, .044, .045), (.024, .030, .080)) + .40 * near(q, (.050, .002, .050), (.022, .014, .040)) + .40 * near(q, (-.050, .002, .050), (.022, .014, .040)))
    bare = np.array((.36, .235, .205)) * (1 + .3 * mid + .25 * fine_ - .45 * k.net)[:, None]; inner = np.clip(skin, 0, 1); ear = step(.075, .11, q[:, 1]) * inner; vein = step(.62, .95, noise.ridged(noise.warp(p, 20, .012, 4), 26, 2, .5, 6)); bare = over(bare, np.array((.40, .155, .130)), (.35 + .55 * vein) * ear); nose = near(q, (-.004, .004, .130), (.018, .013, .014)); bare = over(bare, (.115, .080, .078), nose * .85); lid = 1 - step(.0, .4, ear + nose); bare = over(bare, (.115, .078, .068), lid * .7); col = over(col, bare, inner); col = over(col, np.array((.38, .12, .11)) * (1 + .4 * fine_)[:, None], gum)
    pad = bald(b, p, k.n) * coat; col = over(col, np.array((.25, .185, .165)) * (1 + .4 * fine_)[:, None], pad * .8)
    # old scars: hair never grew back over them
    scar = np.zeros(len(p))
    for a, c, w in ((F(-.010, .040, .062), F(.014, .010, .112), .0035), (F(.040, -.004, .060), F(.030, -.040, .080), .0030), (b["Spine2"] + (.05, .06, .13), b["Spine2"] + (.11, -.06, .11), .006), (b.at("L UpperArm", .08, -.05, .03), b.at("L UpperArm", .19, -.05, .01), .006), (b.at("R Thigh", .12, .10, .02), b.at("R Thigh", .26, .09, .06), .008)): e = c - a; t = np.clip((p - a) @ e / (e @ e), 0, 1); d = np.linalg.norm(p - a - t[:, None] * e, axis=1) + .0016 * soft(p, 150, 2); scar = np.maximum(scar, 1 - step(w * .5, w * 1.3, d))
    col = over(col, np.array((.44, .295, .260)) * (1 + .3 * fine_)[:, None], scar * .85 * (1 - gum))
    cloth = np.array((.52, .49, .44)) * (1 + .18 * mid + .10 * k.weave)[:, None]; cloth = over(cloth, (.23, .185, .14), step(-.1, .5, mid + .4 * fine_) * .60); cloth = over(cloth, (.27, .070, .050), step(.22, .45, soft(p, 34, 3, seed=14)) * .65); cloth *= (.62 + .38 * step(0, .22, k.wrap))[:, None]; col = over(col, cloth, tape)
    dirt = np.clip(step(.10, .55, .40 - p[:, 1] * 2.2 + .45 * soft(p, 13, 3, seed=9)), 0, 1) * step(-.4, .3, k.lock + fine_); col = over(col, np.array((.30, .22, .145)) * (1 + .35 * fine_)[:, None], dirt * .62); col *= (.42 + .58 * step(.05, .62, k.ao))[:, None]
    flesh = np.clip(inner + gum + .8 * pad + scar, 0, 1); rough = noise.mix(.90, .55, flesh); rough = noise.mix(rough, .24, np.clip(nose * inner + gum + lid * inner * .7, 0, 1)); return {"colour": np.clip(col, .004, 1), "rough": np.clip(rough, .15, 1), "bare": np.where(flesh * (1 - tape) > .5, 1.0, .1)}


# ---------------------------------------------------------------- eyes, teeth, claws, antlers
def pieces(b, f):
    F = frame(b); out = heads.eyes(b, F, EYE, 2, 56, heads.iris((.13, .062, .022), (.50, .29, .095), ((.18, .10, .06), (.09, .05, .04)), .98, ("round", .52), .3), size=2.6); r = np.random.default_rng(4); ivory = heads.ivory((.70, .60, .40), (.36, .22, .10), (.55, .42, .25), .8); x = F.way(1, 0, 0)
    up = [pt.tooth(F(s * .0055, -.026, .1120), F(s * .0058, -.0465 if s > 0 else -.0400, .1130), .0145, .0085, x, blunt=.92, rings=5, sides=8, bend=-.12) for s in (1, -1)]; dn = [pt.tooth(F(s * .0048, -.047, .1050), F(s * .0050, -.0305, .1075), .0120, .0080, x, blunt=.9, rings=4, sides=8, bend=.1) for s in (1, -1)]
    out += [pt.Piece("teeth_up", *pt.join(up), "head", "Head", look=ivory, size=1.3), pt.Piece("teeth_low", *pt.join(dn), "head", "Head", jaw=1.0, look=ivory, size=1.3), heads.tongue(F, 0, -.042, .070, .014, 2.6, .40, 4)]; horn = heads.horny((.070, .055, .045), (.30, .245, .19))
    out += [pt.Piece(f"claw{s}{i}", *heads.claw(e - w * .006, w, u, .024 if i else .020, r_ * .52, .7), "head", f"{s}Finger{i}2", look=horn, size=.8) for s in f.ends for i, (e, w, u, r_) in f.ends[s].items()]
    for s in ("L ", "R "): out.append(pt.Piece(f"toes{s}", *pt.join([heads.claw(e - w * .008, w + (0, -.12, 0), u, .036, r_ * .50, .45) for e, w, u, r_ in f.toes[s]]), "head", s + "Toe0", look=horn, size=.8))
    return out + [antlers(F, r)]


def antlers(F, r):
    """Eight points once; the front tine on his right is broken off short."""
    out = []; beam = lambda s: fd.curve([F(s * .021, .058, .006), F(s * .031, .098, -.004), F(s * .058, .150, -.012), F(s * .082, .204, .004), F(s * .080, .244, .036), F(s * .060, .262, .070)], 15) + r.normal(size=(15, 3)) * .0016  # noqa: E731
    for s in (1, -1):
        q = beam(s); rad = np.interp(np.linspace(0, 1, 15), [0, .06, .14, .5, 1], [.0225, .0205, .0165, .0130, .0030]); out.append(pt.tube(q, rad, 9))
        for i, d, long in ((3, (s * .10, .55, .85), .070 if s > 0 else .026), (6, (s * .10, 1, .10), .115), (9, (-s * .05, 1, -.10), .105), (11, (-s * .10, 1, -.15), .062)):
            w = F.way(*d); w /= np.linalg.norm(w); t = np.linspace(0, 1, 6); bend = F.way(-s * .25, .3, -.2); p = q[i] + np.outer(t, w) * long * F.size + np.outer(t * t, bend) * long * .5; stump = s < 0 and i == 3; out.append(pt.tube(p, np.interp(t, [0, .8, 1], [rad[i] * .80, rad[i] * .70, .0050]) if stump else np.interp(t, [0, 1], [rad[i] * .80, .0014]), 7))
        ring = np.linspace(0, 2 * np.pi, 13); ax = q[1] - q[0]; ax /= np.linalg.norm(ax); u = np.cross(ax, (0, 0, 1.0)); u /= np.linalg.norm(u); v = np.cross(ax, u); out.append(pt.tube(q[0] + ax * .010 + (np.outer(np.cos(ring), u) + np.outer(np.sin(ring), v)) * .0225, .0062 * (1 + .3 * np.sin(ring * 5)), 5, cap=False))      # the burr round its foot
    def look(P, n, a): k = soft(P, 90, 3, seed=3); g = noise.ridged(P * [1, .35, 1], 120, 2, seed=5); tip = step(.60, .95, a[:, 0]); c = noise.mix(np.array((.225, .145, .085)), np.array((.62, .53, .40)), np.clip(tip + .25 * k + .15 * g, 0, 1)[:, None]) * (1 + .3 * g)[:, None]; blood = step(.12, .45, soft(P, 24, 3, seed=8)) * (1 - tip); c = over(c, (.17, .055, .040), blood * .7); return {"colour": np.clip(c, 0, 1), "rough": noise.mix(.62, .38, tip), "bare": np.full(len(P), .1), "height": .0010 * g * (1 - tip) + .0005 * k}  # noqa: E306
    return pt.Piece("antlers", *pt.join(out), "head", "Head", look=look, size=.85)


# ---------------------------------------------------------------- the coat
# no tuft is much darker than the coat under it: in the sharp picture of the console dark roots and tips look like the spots of a hyena
CELLS = (4, 2); SHORT = dict(count=230, clumps=7, wave=.030, waves=1.3, fray=.70, thick=1.35, early=.6, long=.55, start=.45)
STYLES = [dict(tones=((.285, .218, .150), (.420, .330, .225)), **SHORT), dict(tones=((.330, .256, .176), (.305, .234, .160)), **SHORT), dict(tones=((.420, .385, .345), (.310, .280, .245)), **SHORT), dict(tones=((.560, .500, .405), (.800, .745, .640)), **SHORT), dict(tones=((.035, .030, .028), (.082, .070, .062)), **SHORT), dict(tones=((.400, .335, .245), (.640, .565, .440)), **{**SHORT, "count": 170, "clumps": 5, "wave": .05}), dict(tones=((.080, .025, .020), (.20, .075, .055)), count=60, clumps=3, wave=.05, fray=.5, thick=7, long=.5, start=0), dict(tones=((.55, .53, .50), (.80, .78, .74)), count=9, clumps=7, wave=.02, fray=.3, thick=1.3, long=.6, start=0)]


def pelt(b, f, v, t, vn, w, count, long, wide, ruff, seed):
    """One layer of hair, none of it across his eyes."""
    F = frame(b); r = np.random.default_rng(seed); i, u, p = fur.scatter(v, t, w, count, seed); at = lambda a: np.einsum("ni,ni->n", a[t[i]], u); n = np.einsum("nij,ni->nj", vn[t[i]], u); n /= np.linalg.norm(n, axis=1, keepdims=True); d = way(b, f, p, np.maximum(f(p)[2], 0)); long, tuft = fur.around(p, d, at(long) * r.uniform(.75, 1.3, len(p)), (b["LEye"], b["REye"]), EYE * 1.3), at(ruff)  # noqa: E731
    ok = long > .011; p, n, d, long, tuft = p[ok], n[ok], d[ok], long[ok], tuft[ok]; m = len(p); white, black = markings(b, p, n); x = r.normal(size=m) * .10; tone = soft(p, 6, 2, seed=31) + x; q = F.seen(p); dark = .75 * near(q, (0, .044, .045), (.024, .030, .080)) + .5 * near(q, (.050, .002, .050), (.022, .014, .040)) + .5 * near(q, (-.050, .002, .050), (.022, .014, .040))
    cell = np.where(black + x > .5, 4, np.where(white + x > .5, np.where(tuft > .4, 5, 3), np.where(grizzled(p) + x > .62, 2, np.where(tone - dark - .30 * step(.1, -.7, n[:, 2]) - .15 * tuft < .02, 1, 0))))
    P, uv, N = fur.grow(f, p, n, d, long, r.uniform(*wide, m), r.uniform(.05, .18, m) + .32 * scut(b, p), r.uniform(.05, .20, m), cell, CELLS, seed, curl=.14, off=.004 if count > 1000 else .0015); return [dict(p=P, uv=uv, n=N, root=p, shade=(.80, .92, .98, 1), soft=(0, .04, .12, .24) if count > 1000 else (0, 0, .02, .04))]


def coat(b, f, v, t, vn):
    F = frame(b); q = F.seen(v); r = np.random.default_rng(2); M = f(v)[1]; ears = step(.070, .085, q[:, 1]); face = np.clip(1.5 * near(q, (0, -.005, .085), (.062, .060, .075)), 0, 1); paws = np.clip(sum(near(v, b.at(s + "Hand", .10), .085) + .8 * near(v, b[s + "Toe0"] + (0, 0, .05), (.07, .05, .09)) for s in ("L ", "R ")), 0, 1); w = M[:, 0] * (1 - .97 * ears) * (1 - .92 * paws) * step(.02, .06, v[:, 1]) * (1 - bald(b, v, vn))
    ruff = near(v, b["Neck"] + (0, -.06, .06), (.13, .12, .12)) + near(v, b["Neck"] + (0, -.02, -.05), (.10, .12, .10)); cheek = near(q, (.045, -.030, .010), (.035, .04, .04)) + near(q, (-.045, -.030, .010), (.035, .04, .04)); tail = scut(b, v); hip = sum(near(v, b[s + "Thigh"] + (0, -.08, -.02), (.16, .22, .18)) for s in ("L ", "R ")); shin = sum(near(v, b.between(s + "Calf", s + "Foot", .55), (.10, .20, .10)) for s in ("L ", "R ")); mane = np.clip(near(v, b["Neck"] + (0, -.05, -.06), (.17, .15, .12)) + sum(near(v, b[s + "UpperArm"] + (0, .02, -.02), (.12, .10, .12)) for s in ("L ", "R ")), 0, 1)
    out = pelt(b, f, v, t, vn, w * (1 - .93 * face) * (.55 + 1.1 * ruff + .7 * mane + .8 * cheek + 3.2 * tail + .5 * hip), 1940, .050 + .048 * ruff + .034 * mane + .012 * cheek + .030 * tail - .016 * hip - .024 * np.clip(shin, 0, 1) - .034 * near(q, (0, .0, .02), (.08, .09, .11)), (.026, .040), np.maximum(ruff, tail), 3)
    mouth = near(q, (0, -.020, .125), (.034, .024, .024)); out += pelt(b, f, v, t, vn, w * step(.25, .7, face) * (1 - np.clip(1.6 * mouth, 0, 1)), 420, np.full(len(v), .031), (.015, .022), ruff, 5)
    # shreds of velvet on the antlers, and whiskers
    a = np.array([F(s * x, y, z) for s in (1, -1) for x, y, z in ((.040, .118, -.008), (.060, .154, -.012), (.080, .200, .004), (.081, .234, .030))]); k = len(a); P, uv, N = fur.grow(f, a, np.tile([0, 0, 1.0], (k, 1)), np.tile([.2, -1.0, .3], (k, 1)), r.uniform(.05, .11, k), r.uniform(.012, .022, k), np.full(k, .15), np.full(k, .8), np.full(k, 6), CELLS, 8); out.append(dict(p=P, uv=uv, n=N, root=a, shade=(1, 1, 1, 1), soft=(0, .15, .3, .5)))
    s = np.repeat([1, -1], 5); y = np.tile(np.linspace(-.010, -.026, 5), 2); a = np.array([F(s_ * (.026 + .002 * (j % 3)), y_, .116) for j, (s_, y_) in enumerate(zip(s, y))]); d = np.array([F.way(s_ * .9, .18 + (y_ + .018) * 14, -.25) for s_, y_ in zip(s, y)]); P, uv, N = fur.grow(f, a, d / np.linalg.norm(d, axis=1, keepdims=True), d, r.uniform(.10, .16, 10), np.full(10, .030), np.full(10, .5), np.full(10, .06), np.full(10, 7), CELLS, 9); out.append(dict(p=P, uv=uv, n=N, root=a, shade=(1, 1, 1, 1), soft=(0, .02, .05, .1))); return out


# ---------------------------------------------------------------- how he moves
def rest(b, v, jaw): return faces.swing(v, step(.1, .9, jaw), frame(b)(0, -.022, .002), -SHUT)


def shapes(b, v, now, jaw, tags):
    F = frame(b); a = faces.Face(F, v, now, tags); a.jaw(step(.1, .9, jaw), F(0, -.022, .002), 21); a.eyes((b["LEye"], b["REye"]), EYE, 2, 56, .50, -.50, -.08)
    a.pair("BrowDown", ((.030, .050, .046), (.040, .026, .045), (-.003, -.010, .003))); a.pair("BrowOuterUp", ((.046, .046, .024), (.035, .03, .04), (.002, .009, 0))); a.pair("NoseSneer", ((.012, .006, .118), (.024, .022, .035), (.001, .006, -.002)), ((.018, -.018, .112), (.026, .020, .035), (.003, .008, 0))); a.pair("MouthSmile", ((.030, -.032, .070), (.028, .026, .035), (.006, .008, -.005))); a.pair("MouthFrown", ((.030, -.034, .070), (.028, .026, .035), (.002, -.008, -.001)))
    a.pair("MouthStretch", ((.028, -.036, .074), (.030, .026, .04), (.008, -.002, -.005))); a.pair("CheekSquint", ((.042, -.002, .045), (.030, .024, .035), (0, .007, .002))); a.pair("MouthUpperUp", ((.013, -.020, .118), (.022, .016, .03), (.002, .008, .001))); a.pair("MouthLowerDown", ((.010, -.044, .100), (.020, .014, .03), (.001, -.006, 0))); return a.out


def care(b, v):
    q = frame(b).seen(v); w = .55 + 4.0 * np.exp(-(np.linalg.norm((q - [0, -.005, .06]) / [.075, .075, .10], axis=1)) ** 4) + 1.6 * step(.05, .08, q[:, 1]) + 8 * sum(np.exp(-(np.linalg.norm(q - [s * .040, .024, .036], axis=1) / .032) ** 4) for s in (1, -1))
    for s in ("L ", "R "): w += 2.2 * np.exp(-(np.linalg.norm(v - b.at(s + "Hand", .10), axis=1) / .14) ** 4) + .8 * np.exp(-(np.linalg.norm(v - b[s + "Toe0"], axis=1) / .13) ** 4)
    return w


def sheets(b, c, bone): return np.where(np.char.startswith(bone.astype(str), "Head") | np.isin(bone.astype(str), [bd.NAMES[i] for e in EARS.values() for i in e]), "head", "body")


def finish(b, m, tags):
    """Light shines through his ears."""
    q = frame(b).seen(m.verts["pos"][:len(tags)].astype(float)); m.verts["color"][:len(tags), 2] = (step(.085, .115, q[:, 1]) * (tags == "skin") * 220).astype(np.uint8)


MATERIAL = {"body": "metal=0 flags=char", "head": "metal=0 flags=char,twoside"}; HAIR = "rough=0.8 metal=0 flags=char,alpha,twoside"; BIND = {"soft": .018, "rounds": 5, "much": .5}; PATCHES = {"body": 90, "head": 50}
RIG = "".join(f"chain ear_{s.strip().lower()} " + " ".join(map(str, e)) + " stiff=0.62 damp=0.30 heavy=0.25 reach=32\n" for s, e in EARS.items()) + "chain scut " + " ".join(map(str, TAIL)) + " stiff=0.7 damp=0.3 heavy=0.1 reach=22\n"
