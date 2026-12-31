"""Chupacabra: the hairless blue dog of the Texas brush, up on its hind legs. Skin and bone, a back full of quills, needle teeth that no longer fit in its mouth, eyes like a goat, and round its neck the bell of the last goat."""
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

ID = "chupa"; PARTS = ("skin", "gum", "nose"); EYE = .0205; SHUT = 10.0
TAIL = [55, 57, 58, 59, 60]; BELL = [61, 62]


def bones():
    b = bd.Body(clav=(.060, 1.285, -.010), shoulder=.150, upper=.300, fore=.330, thigh=(.078, 0, 0), leg=.315, calf=.295, neck=(0, .120, .105), head=(0, .045, .125), spine=(.115, .145, .150), hand=1.28, foot=1.90, fingers=1.40)
    F = frame(b); b.face(eye=F(.0405, .013, .046), lip=F(0, -.062, .180), cheek=F(.055, -.018, .045), brow=F(.052, .035, .040), nose=F(0, 0, .19)); b.loose(TAIL, tail_line(b)[[0, 3, 6, 9, 12]], "Pelvis"); b.loose(BELL, bell_line(b), "Neck"); return b


def frame(b): return heads.Frame(b["Head"] + (0, .040, .012), nod=12, size=1.24)


def tail_line(b): p = b["Pelvis"]; return fd.curve(p + np.array([(0, .045, -.070), (0, .035, -.155), (.008, -.050, -.255), (.018, -.165, -.300), (.022, -.285, -.300), (.018, -.385, -.262)]), 16)


def bell_line(b): n = b["Neck"]; return n + np.array([(.004, -.060, .092), (.006, -.150, .108)])


# ---------------------------------------------------------------- shape
def sculpt(b):
    f = fd.Field(PARTS); sk = dict(part="skin"); top = b["L Clavicle"][1]; pe = b["Pelvis"]; s1, s2 = b["Spine1"], b["Spine2"]
    # a hound's trunk: deep keel, hardly any belly, a hump where the shoulder blades meet
    an.trunk(f, b, chest=(.132, .128), waist=(.088, .082), hips=(.092, .085), dry=1.0, k=.045, neck=.046, hump=.075, pecs=0)
    f.egg((0, s2[1] - .035, .060), (.070, .165, .095), k=.06, turn=(-8, 0, 0), bone="Spine2", **sk); f.egg((0, s1[1] - .03, .005), (.082, .13, .072), k=.05, bone="Spine1", **sk)
    an.ribs(f, b, (.128, .132), top - .060, s1[1] - .030, 9, .0065, .011, .085, front=1.0)
    f.line([(.022, pe[1] + .085, -.070), (.075, pe[1] + .088, -.045), (.106, pe[1] + .058, .012), (.092, pe[1] + .010, .064)], [.012, .015, .016, .010], k=.020, bone="Pelvis", both=True, **sk)                                               # hip bones
    for side in ("L ", "R "):
        s = 1 if side == "L " else -1; sh = b[side + "UpperArm"]; an.arm(f, b, side, upper=.047, fore=.039, wrist=.0205, dry=.85, k=.020, shoulder=1.10); an.leg(f, b, side, thigh=.080, knee=.036, calf=.044, ankle=.0215, dry=.75, k=.030, seat=.50); f.egg(b.between(side + "Thigh", side + "Calf", .30) + (s * .006, 0, -.012), (.046, .165, .092), k=.035, bone=side + "Thigh", **sk); f.egg(b.between(side + "Calf", side + "Foot", .24) + (0, 0, -.020), (.030, .085, .044), k=.025, bone=side + "Calf", **sk)
        f.egg(sh + (s * .004, .030, .004), .022, k=.020, bone=side + "Clavicle", **sk); f.cone(sh + (s * -.02, .034, -.035), (s * .035, top - .075, -.130), .022, .012, k=.024, bone=side + "Clavicle", **sk)                                 # point of the shoulder, shoulder blade
    line = tail_line(b); r = np.interp(np.linspace(0, 1, 16), [0, .15, .6, 1], [.032, .020, .0125, .0065])
    for j in range(5): i = slice(j * 3, j * 3 + 4 if j < 4 else 16); f.line(line[i], r[i], k=.012, bone=bd.NAMES[TAIL[j]] if j else "Pelvis", **sk)
    for q, w in zip(line[1:15], r[1:15]): f.egg(q + (0, w * .55, -w * .35), w * .62, k=.006, bone=bd.NAMES[TAIL[min(sum(q[1] < line[i, 1] for i in (3, 6, 9, 12)), 4)]], **sk)
    neck(f, b); y = np.linspace(pe[1] + .04, b["Neck"][1] + .06, 40); f.spine = f.meet(np.stack([0 * y, y, 0 * y - .5], 1), (0, 0, 1)); f.body = b
    for i in np.linspace(1, 38, 17).astype(int): f.egg(f.spine[i] + (0, 0, .004), (.0085, .0125, .0115), k=.012, bone=segment(b, f.spine[i, 1]), **sk)
    f.ends = {s: an.hand(f, b, s, thick=.0102, palm=.0225, tip=.030, dry=.95, knuckle=1.32, k=.006) for s in ("L ", "R ")}; f.toes = {s: an.paw(f, b, s, shank=.0225, ball=.033, toe=.0125, reach=.070) for s in ("L ", "R ")}
    head(f, b); f.long_ones = np.array([i for i, n in enumerate(f.bone) if n and any(k in n for k in ("Arm", "Forearm", "Thigh", "Calf", "Finger", "Neck"))]); return f


def segment(b, y): return next(n for n, h in (("Pelvis", b["Spine"][1]), ("Spine", b["Spine1"][1]), ("Spine1", b["Spine2"][1]), ("Spine2", b["Neck"][1] - .03), ("Neck", 9)) if y < h)


def neck(f, b):
    F = frame(b); n = b["Neck"]; o = dict(bone="Neck", part="skin"); f.cone(n + (0, -.05, .0), F(0, -.010, -.030), .050, .042, k=.035, **o); f.cone(n + (0, -.07, .040), F(0, -.045, .010), .018, .021, k=.024, **o)
    for s in (1, -1): f.cone(b["L Clavicle" if s > 0 else "R Clavicle"] + (0, .005, .040), F(.032 * s, -.026, -.030), .012, .013, k=.018, **o)
    for y, m in ((-.030, 1), (-.004, .8), (.022, .7)): f.stroke([n + (x * .044, y + .012 * abs(x), .036 - .030 * x * x) for x in np.linspace(-1.1, 1.1, 7)], .008, -.0030 * m)                                                                    # folds of the throat


def head(f, b):
    F = frame(b); T = F.turn; sk = dict(bone="Head", part="skin"); jw = dict(bone="Head+jaw", part="skin"); sd = F.way(1, 0, 0)
    f.egg(F(0, .018, -.012), (.054, .046, .070), k=.02, turn=T(), **sk); f.stroke([F(0, .052, .036), F(0, .064, .0), F(0, .058, -.050)], .016, .0055); f.egg(F(.045, .034, .010), (.014, .018, .026), k=.018, turn=T(0, 14, 0), op=fd.CUT, both=True)                       # skull, crest, sunken temples
    f.cone(F(0, -.012, .035), F(0, -.018, .172), .043, .0245, k=.022, flat=(.92, .90), side=sd, **sk); f.cone(F(0, .022, .050), F(0, .003, .176), .0190, .0140, k=.018, flat=(1.1, .8), side=sd, **sk); f.egg(F(.026, -.008, .112), (.009, .011, .034), k=.016, turn=T(0, 8, 0), op=fd.CUT, both=True)
    f.egg(F(.030, -.020, .030), (.031, .030, .056), k=.020, turn=T(0, -8, 0), both=True, **sk); f.egg(F(.043, -.040, -.002), (.018, .032, .030), k=.020, turn=T(), both=True, **sk); f.line([F(.050, -.020, -.010), F(.0555, -.017, .024), F(.046, -.014, .054), F(.030, -.010, .080)], [.010, .0110, .0095, .008], k=.028, both=True, **sk)                                                                                                                                     # cheek bones
    for s in (1, -1):
        e = b["LEye" if s > 0 else "REye"]; f.line([F(s * .056, .010, .010), F(s * .052, .033, .026), F(s * .034, .043, .048), F(s * .014, .029, .070)], [.007, .0100, .0105, .007], k=.022, **sk); heads.rims(f, F, e, EYE, 2, 34, s, .42, .46, 1.10, 13, duct=.030)
    f.egg(F(0, .002, .188), (.0165, .0122, .0135), k=.009, turn=T(-20), bone="Head", part="nose"); f.egg(F(.0092, .0010, .2025), (.0054, .0048, .0095), k=.003, turn=T(-6, 26, 12), op=fd.CUT, both=True); f.line([F(.0120, -.0010, .199), F(.0175, -.0040, .192), F(.0200, -.0035, .183)], [.0028, .0020, .0010], k=.002, op=fd.CUT, both=True); f.stroke([F(0, -.005, .206), F(0, -.019, .200)], .0050, -.0024)
    # the lips stand away from the teeth and never quite close
    f.line([F(-.046, -.038, .045), F(-.036, -.032, .100), F(-.022, -.030, .158), F(0, -.028, .183), F(.022, -.030, .158), F(.036, -.032, .100), F(.046, -.038, .045)], [.0065, .0072, .0066, .0060, .0066, .0072, .0065], k=.011, **sk)
    f.cone(F(.048, -.032, -.002), F(.040, -.066, .062), .018, .0165, k=.022, both=True, **jw); f.cone(F(.040, -.066, .062), F(.013, -.068, .168), .0165, .0120, k=.016, both=True, **jw); f.egg(F(0, -.070, .174), (.019, .0115, .019), k=.012, turn=T(), **jw); f.egg(F(0, -.070, .090), (.030, .009, .064), k=.016, turn=T(), **jw)
    f.line([F(-.045, -.049, .047), F(-.036, -.055, .100), F(-.020, -.057, .160), F(0, -.056, .186), F(.020, -.057, .160), F(.036, -.055, .100), F(.045, -.049, .047)], [.0050, .0062, .0062, .0064, .0062, .0062, .0050], k=.009, **jw)
    f.line([F(-.049, -.042, .041), F(-.038, -.042, .100), F(-.024, -.043, .162), F(0, -.042, .197), F(.024, -.043, .162), F(.038, -.042, .100), F(.049, -.042, .041)], [.0035, .0062, .0068, .0072, .0068, .0062, .0035], k=.003, op=fd.CUT); f.egg(F(0, -.043, .100), (.028, .015, .084), k=.006, turn=T(), op=fd.CUT, part="gum")
    f.line(gum(F, -.0325, 0), .0058, k=.004, bone="Head", part="gum"); f.line(gum(F, -.0550, 1), .0056, k=.004, bone="Head+jaw", part="gum")
    # ears laid back flat along the neck, like any dog that means it; the left one was bitten off half way
    for s in (1, -1):
        a = np.array([F(s * .044, .034, -.026), F(s * .064, .050, -.066), F(s * .080, .054, -.112), F(s * .088, .046, -.158)]); side = F.way(-.10 * s, .92, .30); out = F.way(s * .92, .12, -.10)
        for i in range(3): f.cone(a[i], a[i + 1], [.022, .031, .026][i], [.031, .026, .006][i], k=.012, flat=(1, .24), side=side, **sk)
        f.cone(a[0] * .4 + a[1] * .6 + out * .0095, a[2] * .6 + a[3] * .4 + out * .0080, .019, .011, k=.008, flat=(1, .34), side=side, op=fd.CUT); f.line([a[0] - side * .016, a[0] + out * .010, a[0] + side * .018], [.007, .008, .007], k=.014, **sk)
        for h, x, r in ((.0, .010, .030), (-.035, -.020, .017), (-.050, .032, .010)) if s > 0 else ((-.052, .034, .009), (-.034, -.030, .008), (-.012, .017, .007)): f.egg(a[3] - (a[3] - a[1]) / np.linalg.norm(a[3] - a[1]) * -h + side * x, r, k=.004, op=fd.CUT)
    for i in range(3): f.stroke([F((.010 + .012 * t), .014 - .010 * i - .006 * t, .130 - .020 * i - .010 * t) for t in (0, 1, 2)], .0048, -.0018, both=True)                                                                                             # the snarl across the bridge


def gum(F, y, low): return np.array([F(x, y - (.003 if low else -.003) * (z < .1), z) for x, z in ((-.037, .052), (-.030, .098), (-.020, .150), (-.0100, .177), (0, .1815), (.0100, .177), (.020, .150), (.030, .098), (.037, .052))])


# ---------------------------------------------------------------- surface
def relief(f, p, M, own, fine):
    b = f.body; skin, gum_, nose = (M[:, i] for i in range(3)); big = soft(p, 20, 2, seed=3); vein = noise.ridged(noise.warp(p, 9, .03, 4), 13, 2, .5, 5); vein = step(.62, .97, vein); limbs = near(p, b.between("L Forearm", "L Hand", .5), .17) + near(p, b.between("R Forearm", "R Hand", .5), .17) + near(p, b.between("L Thigh", "L Calf", .6), .16) + near(p, b.between("R Thigh", "R Calf", .6), .16)
    q = f.local(p, own); fold = hide.rings(q, 38, 6, .25) * np.isin(own, f.long_ones); h = skin * (.0022 * big + .0016 * vein * np.clip(limbs, 0, 1) - .0022 * fold); out = {"big": big, "vein": vein * np.clip(limbs, .25, 1), "fold": fold}
    if fine: l, net = hide.leather(p, 2, .80); w = hide.warts(p, 95, 6, .10, .32); h = h + skin * (l * 1.25 + .0014 * w) + nose * (-.0006 * hide.creases(p, 420, 9, .30)) + gum_ * .0005 * soft(p, 200, 2); out.update(net=net, wart=w)
    return h, out


# ---------------------------------------------------------------- colour
SLATE, NIGHT, PALE, SORE = (.172, .208, .256), (.066, .073, .096), (.400, .355, .320), (.400, .185, .150)


def under(b, p, n): return step(.15, .75, n[:, 2] * .8 + .25 * soft(p, 7, 2, seed=21)) * step(.30, .10, np.abs(p[:, 0]) - .02) * step(b["Pelvis"][1] - .05, b["Pelvis"][1] + .05, p[:, 1]) * step(b["Neck"][1] + .06, b["Neck"][1], p[:, 1])          # belly, breast and throat


def paint(k):
    p, n, b = k.p, k.N, k.body; skin, gum_, nose = k.M[:, 0], k.M[:, 1], k.M[:, 2]; F = frame(b); q = F.seen(p); mid, fine_ = soft(p, 15, 3, seed=2), soft(p, 80, 2, seed=3); big = soft(p, 6, 3, seed=5)
    col = np.tile(np.array(SLATE), (len(p), 1)) * (1 + .35 * mid + .25 * fine_)[:, None]; dark = step(-.15, .55, big + .55 * step(.0, -.12, p[:, 2]) - .15); spots = step(.10, .42, soft(p, 26, 3, seed=6)) * step(-.2, .4, big); col = over(col, NIGHT, np.clip(dark * .75 + spots * .55, 0, .92)); belly = under(b, p, k.n); col = over(col, np.array(PALE) * (1 + .3 * mid)[:, None], belly * .72)
    thin = near(q, (.075, .050, -.100), (.035, .05, .065)) + near(q, (-.075, .050, -.100), (.035, .05, .065)); inner = np.clip(thin * step(-.1, .6, n @ F.T[:, 0] * np.sign(q[:, 0])), 0, 1); col = over(col, np.array((.42, .27, .25)) * (1 + .3 * fine_)[:, None], inner * .75)
    # mange: raw pink patches with a dry, pale edge
    m = soft(noise.warp(p, 20, .02, 7), 9, 3, seed=8) + .25 * step(.5, 1, k.wart); sore = step(.27, .44, m); edge = step(.17, .27, m) * (1 - sore); col = over(col, np.array((.50, .47, .43)) * (1 + .4 * fine_)[:, None], edge * .70 * skin); col = over(col, np.array(SORE) * (1 + .5 * fine_ - .4 * k.net)[:, None], sore * .70 * skin)
    socket = near(q, (.0405, .013, .050), (.030, .026, .034)) + near(q, (-.0405, .013, .050), (.030, .026, .034)); col = over(col, (.090, .055, .060), np.clip(socket, 0, 1) * .72); mouth = near(q, (0, -.040, .13), (.050, .016, .11)); col = over(col, (.155, .070, .070), np.clip(mouth * 1.3, 0, 1) * .75)
    col *= (1 - .50 * k.net - .35 * k.fold + .18 * k.wart)[:, None]; col = over(col, np.array((.125, .115, .145)), k.vein * .45 * skin); col = over(col, np.array((.36, .115, .105)) * (1 + .4 * fine_)[:, None], gum_); col = over(col, np.array((.062, .048, .044)) * (1 + .5 * fine_ - .5 * k.net)[:, None], nose)
    ends = sum(near(p, b.at(s + "Finger2", .05), .11) for s in ("L ", "R ")); dirt = step(.10, .55, .42 - p[:, 1] * 1.9 + .45 * soft(p, 13, 3, seed=9)) + .8 * ends * step(-.1, .5, mid + .3); dirt = np.clip(dirt + .55 * step(.2, .9, n[:, 1] + .5 * soft(p, 10, 3, seed=19)), 0, 1); col = over(col, np.array((.29, .215, .145)) * (1 + .35 * fine_)[:, None], dirt * .68); col *= (.38 + .62 * step(.05, .62, k.ao))[:, None]
    wet = np.clip(gum_ + nose * .55 + mouth * .6 + socket * .35, 0, 1); rough = .66 + .12 * mid + .10 * k.net - .10 * sore + .20 * edge; rough = noise.mix(rough, .20, wet); rough = noise.mix(rough, .92, dirt * .8); return {"colour": np.clip(col, .004, 1) ** .78, "rough": np.clip(rough, .14, 1), "bare": np.where(nose > .5, .1, 1.0)}          # .78: the dark tones lifted, so that he does not turn into a black shape at night


# ---------------------------------------------------------------- eyes, teeth, claws, quills and the bell
def pieces(b, f):
    # a goat's eyes, with a bar across: he has drunk from so many of them
    F = frame(b); amber = dict(dark=(.270, .150, .040), light=(.640, .430, .140), white=((.34, .20, .13), (.13, .060, .05)), edge=.80, pupil=("bar", .44, .150), veins=.8, shine=(.80, .60, .16)); out = heads.eyes(b, F, EYE, 2, 34, heads.iris(**amber), size=2.8)
    r = np.random.default_rng(4); up, dn = [], []; yel = heads.ivory((.70, .62, .42), (.30, .17, .085), (.52, .42, .28), .8)
    for low, y in ((0, -.0345), (1, -.0495)):
        line = fd.curve(gum(F, y, low), 60); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]; at = np.linspace(.012, s[-1] - .012, 23 if low else 24)
        for i, a in enumerate(at + r.normal(size=len(at)) * .0014):
            c = np.array([np.interp(a, s, line[:, j]) for j in range(3)]); e = np.array([np.interp(a + .003, s, line[:, j]) - np.interp(a - .003, s, line[:, j]) for j in range(3)]); e /= np.linalg.norm(e); mid = abs(a / s[-1] - .5); long = r.uniform(.011, .017) * (1.0 if mid > .26 else 1.25); fang = i in ((7, 15) if low else (8, 15)); long = r.uniform(.026, .034) if fang else long; o = F.way(0, 1 if low else -1, 0); out_ = np.cross(e, o); out_ *= np.sign(out_ @ (c - F(0, y, .08))); tip = c + o * long + out_ * (.35 * long + r.normal() * .002) + F.way(0, 0, 1) * long * .12 + e * r.normal() * .003
            (dn if low else up).append(pt.tooth(c - o * .003, tip, .0046 if fang else .0034, .0044 if fang else .0033, e, blunt=.05, rings=4, sides=5, bend=.2))
    out += [pt.Piece("teeth_up", *pt.join(up), "head", "Head", look=yel, size=1.2), pt.Piece("teeth_low", *pt.join(dn), "head", "Head", jaw=1.0, look=yel, size=1.2), heads.tongue(F, 0, -.050, .105, .017, 3.9, .36, 0)]
    horn = heads.horny((.030, .027, .026), (.21, .175, .14)); out += [pt.Piece(f"claw{s}{i}", *heads.claw(e - w * .005, w, u, .034 if i else .028, r_ * .74, .75), "head", f"{s}Finger{i}2", look=horn, size=.8) for s in f.ends for i, (e, w, u, r_) in f.ends[s].items()]
    for s in ("L ", "R "): out.append(pt.Piece(f"toes{s}", *pt.join([heads.claw(e - w * .004, w + (0, -.10, 0), u, .024, r_ * .60, .55) for e, w, u, r_ in f.toes[s]]), "head", s + "Toe0", look=horn, size=.8))
    return out + quills(b, f) + bell(b)


def quills(b, f):
    """A row of quills from the nape to the tail, shorter ones beside it."""
    r = np.random.default_rng(7); out = {}; crown = f.meet([frame(b)(0, .20, z) for z in (.030, .005, -.020, -.045)], -frame(b).T[:, 1]); nape = np.concatenate([f.spine[2:], crown[::-1]]); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(nape, axis=0), axis=1))]; s /= s[-1]
    def look(P, n, a): k = soft(P, 200, 2); band = step(.35, .5, a[:, 0]) * (1 - step(.62, .75, a[:, 0])); c = noise.mix(np.array((.055, .050, .052)), np.array((.62, .56, .45)), band[:, None] * .85); return {"colour": c * (1 + .3 * k)[:, None], "rough": np.full(len(P), .36), "bare": np.full(len(P), .1)}  # noqa: E306
    for i in range(54):
        mid = i < 24; t = (i + .5) / 27.6 if mid else r.random() * .88; at = np.array([np.interp(t, s, nape[:, j]) for j in range(3)]); a, c = (np.array([np.interp(np.clip(t + d, 0, 1), s, nape[:, j]) for j in range(3)]) for d in (-.03, .03)); up = (c - a) / np.linalg.norm(c - a); out_ = np.cross((1.0, 0, 0), up); out_ *= -np.sign(out_[2] - out_[1] * .6); side = 0 if mid else r.choice([-1, 1]) * r.uniform(.016, .040); long = np.interp(t, [0, .25, .62, .85, 1], [.045, .085, .165, .130, .060]) * r.uniform(.82, 1.15) * (1 if mid else r.uniform(.38, .66)); way = out_ - up * r.uniform(.45, .75) + np.array([side * 9 + r.normal() * .10, 0, 0]); way /= np.linalg.norm(way)
        root = at + (side, 0, 0) - out_ * (.003 + 6 * side * side); q = root + np.outer(np.linspace(0, 1, 4), way) * long - np.outer(np.linspace(0, 1, 4) ** 2, up) * long * .22; bone = "Head" if t > .86 else segment(b, at[1]); out.setdefault(bone, []).append(pt.tube(q, np.array([.0046, .0042, .0026, .0005]) * (1 if mid else .72), 5))
    return [pt.Piece(f"quills{n}", *pt.join(x), "head", n, look=look, size=.6) for n, x in out.items()]


def bell(b):
    """A goat's bell of folded sheet iron on a loop of fence wire. Somebody stuffed a rag into it, or he did."""
    a, e = bell_line(b); d = e - a; L = np.linalg.norm(d); d /= L; x = np.array([1.0, 0, 0]); z = np.cross(x, d); rows = []; n = b["Neck"]
    def ring(t, w, h): th = np.linspace(0, 2 * np.pi, 15)[:-1]; e_ = 2 / 3.2; return a + d * t + np.outer(np.sign(np.cos(th)) * np.abs(np.cos(th)) ** e_ * w, x) + np.outer(np.sign(np.sin(th)) * np.abs(np.sin(th)) ** e_ * h, z)  # noqa: E306
    for t, w, h in ((.018, .004, .003), (.018, .017, .010), (.024, .020, .0125), (.055, .025, .0165), (.090, .0300, .0205), (.092, .0275, .0180), (.060, .022, .0135)): rows.append(ring(t, w, h))
    m = 14; v = np.concatenate(rows); f = np.array([q for i in range(6) for j in range(m) for q in ((i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m), (i * m + j, (i + 1) * m + (j + 1) % m, (i + 1) * m + j))]); fl = np.einsum("ij,ij->i", np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])[:140], v[f[:140, 0]] - (a + d * .05)).sum(); f = f if fl > 0 else f[:, ::-1]; num = np.stack([np.repeat(np.arange(7) / 6, m), np.tile(np.arange(m) / m, 7), np.zeros(7 * m)], 1); solid = (v, f, num)
    eye = pt.link(a + d * .012, d, x, .026, .018, .0022, 5, 10); r = np.random.default_rng(9); rag = [pt.sheet(np.array([[a + d * (.075 + .035 * i / 4 + .008 * r.random()) + x * ((j / 3 - .5) * .030 * (1 - .1 * i) + .004 * r.normal()) + z * (.006 * np.sin(j * 2 + i) + s) for j in range(4)] for i in range(5)])) for s in (-.006, .005)]; rag = [(v_, t_, np.column_stack([a_, a_[:, 0] * 0])) for v_, t_, a_ in rag]
    turns = np.radians(np.linspace(0, 360, 21)); loop = np.stack([n + np.array([.058 * np.sin(t), -.022 - .035 * np.cos(t), .020 + .066 * np.cos(t)]) for t in turns]); wire = [pt.tube(loop + np.stack([.003 * np.sin(turns * 9 + s), .003 * np.cos(turns * 9 + s), 0 * turns], 1), .0019, 4, cap=False) for s in (0, 3.14)]
    def iron(P, n_, a_): k = soft(P, 90, 3, seed=2); ru = step(-.2, .45, soft(P, 40, 3, seed=5)); c = noise.mix(np.array((.33, .30, .26)), np.array((.33, .145, .060)), ru[:, None] * .85) * (1 + .4 * k)[:, None]; c = over(c, (.045, .035, .03), step(.75, .9, a_[:, 0]) * (a_[:, 3] < .5)); return {"colour": c, "rough": noise.mix(.42, .85, ru), "bare": np.full(len(P), .1), "height": .0006 * k}  # noqa: E306
    def cloth(P, n_, a_): k = soft(P, 60, 3); w = np.sin(P[:, 0] * 2400) * np.sin(P[:, 1] * 2400); return {"colour": np.array((.36, .10, .085)) * (1 + .4 * k + .12 * w)[:, None], "rough": np.full(len(P), .95), "bare": np.full(len(P), .1), "height": .0002 * w}  # noqa: E306
    return [pt.Piece("bell", *pt.join([solid, eye]), "head", bd.NAMES[BELL[0]], look=iron, size=1.5), pt.Piece("rag", *pt.join(rag), "head", bd.NAMES[BELL[0]], look=cloth, size=1.1), pt.Piece("wire", *pt.join(wire), "head", "Neck", look=iron, size=.7)]


# ---------------------------------------------------------------- the few hairs he has left
CELLS = (4, 1); STYLES = [dict(tones=((.055, .052, .055), (.15, .145, .15)), count=16, clumps=8, wave=.05, fray=.5, thick=1.6, long=.4), dict(tones=((.10, .095, .09), (.34, .32, .29)), count=14, clumps=8, wave=.06, fray=.6, thick=1.5, long=.4), dict(tones=((.06, .055, .055), (.22, .20, .19)), count=22, clumps=7, wave=.08, fray=.6, thick=1.6, long=.4), dict(tones=((.05, .045, .045), (.12, .11, .11)), count=34, clumps=6, wave=.05, fray=.5, thick=1.7, long=.5)]


def coat(b, f, v, t, vn):
    F = frame(b); q = F.seen(v); r = np.random.default_rng(3); line = tail_line(b); ridge = np.exp(-(v[:, 0] / .045) ** 2) * step(.05, -.05, v[:, 2] - np.interp(v[:, 1], f.spine[:, 1], f.spine[:, 2]) - .03) * step(b["Pelvis"][1], b["Pelvis"][1] + .1, v[:, 1]); tip = near(v, line[-1], .075) + near(v, line[-5], .07); ears = near(q, (.050, .040, -.035), (.030, .03, .03)) + near(q, (-.050, .040, -.035), (.030, .03, .03)); chin = near(q, (0, -.075, .15), (.03, .02, .06)) * .8; arms = sum(near(v, b.between(s + "Forearm", s + "Hand", .4), .13) * step(0, .8, -vn @ b.R[bd.B[s + "Forearm"]][:, 1]) for s in ("L ", "R ")); tufts = step(.05, .35, soft(v, 9, 2, seed=15)) * step(-.3, .3, soft(v, 5, 2, seed=16)) * step(b["L Calf"][1], b["Pelvis"][1], v[:, 1]); w = np.clip(ridge + 1.6 * tip + ears + chin + .5 * arms + .45 * tufts + .02, 0, 2) * (f(v)[1][:, 0] > .5)
    i, u, p = fur.scatter(v, t, w, 760, 5); m = len(p); n = np.einsum("nij,ni->nj", vn[t[i]], u); n /= np.linalg.norm(n, axis=1, keepdims=True); tp = np.einsum("ni,ni->n", tip[t[i]], u); rg = np.einsum("ni,ni->n", ridge[t[i]], u); d = np.tile([0, -1.0, -.4], (m, 1)); d[tp > .3] = line[-1] - line[-5]; h = np.linalg.norm(F.seen(p), axis=1) < .16; d[h] = (F.seen(p[h]) * [1, 1, -.3] + [0, 0, -.1]) @ F.T.T
    long = (.045 + .035 * rg + .060 * np.minimum(tp, 1)) * r.uniform(.7, 1.3, m); P, uv, N = fur.grow(f, p, n, d, long, r.uniform(.022, .034, m), r.uniform(.25, .6, m), r.uniform(.05, .3, m), np.where(tp > .3, 3, r.integers(0, 3, m)), CELLS, 5); return [dict(p=P, uv=uv, n=N, root=p, shade=(.8, .9, 1, 1), soft=(0, .06, .16, .3))]


# ---------------------------------------------------------------- how he moves
def rest(b, v, jaw): return faces.swing(v, step(.1, .9, jaw), frame(b)(0, -.030, .004), -SHUT)


def shapes(b, v, now, jaw, tags):
    F = frame(b); a = faces.Face(F, v, now, tags); a.jaw(step(.1, .9, jaw), F(0, -.030, .004), 30); a.eyes((b["LEye"], b["REye"]), EYE, 2, 34, .44, -.48, -.14)
    a.pair("BrowDown", ((.034, .040, .058), (.040, .030, .04), (-.004, -.010, .003))); a.pair("BrowOuterUp", ((.052, .034, .038), (.035, .03, .04), (.002, .009, 0))); a.pair("NoseSneer", ((.018, -.010, .150), (.026, .026, .05), (.001, .007, -.003)), ((.024, -.030, .120), (.03, .02, .06), (.003, .007, 0)))
    a.pair("MouthSmile", ((.044, -.040, .060), (.032, .03, .045), (.006, .010, -.006))); a.pair("MouthFrown", ((.044, -.044, .060), (.032, .03, .045), (.002, -.009, -.002))); a.pair("MouthStretch", ((.042, -.044, .070), (.034, .03, .05), (.008, -.003, -.006))); a.pair("CheekSquint", ((.052, -.016, .045), (.032, .022, .035), (0, .006, .001))); a.pair("MouthUpperUp", ((.020, -.028, .165), (.028, .016, .05), (.002, .008, 0))); a.pair("MouthLowerDown", ((.020, -.054, .165), (.028, .016, .05), (.002, -.007, 0))); return a.out


def care(b, v):
    q = frame(b).seen(v); w = .7 + 4.5 * np.exp(-(np.linalg.norm((q - [0, .01, .08]) / [.09, .09, .16], axis=1)) ** 4) + 2.2 * np.exp(-(np.linalg.norm((q - [0, .05, -.09]) / [.11, .05, .08], axis=1)) ** 4) + 9 * sum(np.exp(-(np.linalg.norm(q - [s * .042, .014, .052], axis=1) / .034) ** 4) for s in (1, -1))
    for s in ("L ", "R "): w += 2.6 * np.exp(-(np.linalg.norm(v - b.at(s + "Hand", .12), axis=1) / .17) ** 4) + 1.4 * np.exp(-(np.linalg.norm(v - b[s + "Toe0"], axis=1) / .12) ** 4)
    return w


def sheets(b, c, bone): return np.where(np.char.startswith(bone.astype(str), "Head"), "head", "body")


def finish(b, m, tags):
    """Light shines through his ears."""
    q = frame(b).seen(m.verts["pos"][:len(tags)].astype(float)); thin = np.clip(near(q, (.078, .050, -.110), (.035, .05, .06)) + near(q, (-.078, .050, -.110), (.035, .05, .06)), 0, 1) * (tags == "skin"); m.verts["color"][:len(tags), 2] = (thin * 210).astype(np.uint8)


MATERIAL = {"body": "metal=0 flags=char", "head": "glowk=6 metal=0 flags=char,twoside"}; HAIR = "rough=0.7 metal=0 flags=char,alpha,twoside"; BIND = {"soft": .014, "rounds": 4, "much": .5}; PATCHES = {"body": 90, "head": 46}
RIG = "chain tail " + " ".join(map(str, TAIL)) + " stiff=0.42 damp=0.35 heavy=0.35 reach=38\nchain bell " + " ".join(map(str, BELL)) + " stiff=0.03 damp=0.12 heavy=1.5 reach=80\n"
