"""La Lechuza: the witch who turned into an owl and never quite finished. The pale heart of a face, eyes like wet coal, a cloak that grew out of her own arms; and still the black shawl, the silver charms and the grey braid of the woman she was."""
import numpy as np

import anatomy as an
import body as bd
import faces
import feathers as fe
import field as fd
import fur
import heads
import hide
import noise
import parts as pt
import weigh
from noise import near, over, soft, step

ID = "lechuza"; PARTS = ("down", "scale", "beak", "gum"); EYE = .0262; SHUT = 0.0
TAIL = [55, 57]; BRAID = [58, 59, 60, 61]; END = [62, 63, 64]


def bones():
    b = bd.Body(clav=(.070, 1.305, -.012), shoulder=.150, upper=.295, fore=.315, thigh=(.086, 0, 0), leg=.315, calf=.300, neck=(0, .105, .085), head=(0, .050, .085), spine=(.112, .145, .150), hand=1.18, foot=1.95, fingers=1.25)
    F = frame(b); b.face(eye=F(.0365, .010, .0245), lip=F(0, -.052, .036), cheek=F(.066, -.040, .030), brow=F(.044, .058, .044), nose=F(0, -.020, .052)); b.loose(TAIL, b["Pelvis"] + np.array([(0, .030, -.085), (0, -.085, -.165)]), "Pelvis"); b.loose(BRAID, braid_line(b)[:4], "Head"); return b


def frame(b): return heads.Frame(b["Head"] + (0, .050, .020), nod=6, size=1.52)


def braid_line(b): F = frame(b); return np.array([F(-.022, .030, -.085), F(-.030, -.050, -.118), F(-.034, -.130, -.128), F(-.030, -.205, -.130), F(-.026, -.275, -.128)])


# ---------------------------------------------------------------- shape
def sculpt(b):
    f = fd.Field(PARTS); dn, sc = dict(part="down"), dict(part="scale"); pe, s2, ne = b["Pelvis"], b["Spine2"], b["Neck"]; F = frame(b)
    an.trunk(f, b, chest=(.150, .140), waist=(.128, .118), hips=(.118, .108), part="down", k=.05, neck=.072, hump=.080, pecs=0); f.egg((0, s2[1] - .035, .070), (.118, .180, .100), k=.07, bone="Spine2", **dn); f.egg((0, b["Spine"][1] + .02, .040), (.112, .15, .095), k=.07, bone="Spine", **dn); f.cone(ne + (0, -.05, .0), F(0, -.010, -.030), .100, .078, k=.06, bone="Neck", **dn); f.cone(pe + (0, .02, -.06), pe + (0, -.085, -.150), .070, .034, k=.05, flat=(1.3, .6), side=(1, 0, 0), bone=bd.NAMES[TAIL[0]], **dn)
    for side in ("L ", "R "):
        s = 1 if side == "L " else -1; an.arm(f, b, side, upper=.054, fore=.043, wrist=.0225, part="down", shoulder=1.0, dry=.35, k=.028); th, kn, an_ = b[side + "Thigh"], b[side + "Calf"], b[side + "Foot"]
        f.cone(th, kn, .096, .058, k=.05, bone=side + "Thigh", **dn); f.egg(b.between(side + "Thigh", side + "Calf", .35) + (s * .010, 0, -.022), (.078, .170, .100), k=.05, bone=side + "Thigh", **dn); f.cone(kn, kn * .55 + an_ * .45, .060, .036, k=.04, bone=side + "Calf", **dn); f.cone(kn * .55 + an_ * .45, an_, .0235, .0205, k=.012, bone=side + "Calf", **sc)
    f.ends = {s: an.hand(f, b, s, thick=.0112, palm=.0235, tip=.030, part="scale", dry=.85, knuckle=1.32, k=.006) for s in ("L ", "R ")}; f.toes = {s: talons(f, b, s) for s in ("L ", "R ")}
    head(f, b); f.body = b; f.head_turn = F.T; f.long_ones = np.array([i for i, n in enumerate(f.bone) if n and any(k in n for k in fur.LIMBS)]); return f


def talons(f, b, side):
    """Three toes in front and one behind, knuckles like an old hand."""
    s = 1 if side == "L " else -1; e = an.paw(f, b, side, shank=.0205, ball=.0270, toes=3, toe=.0135, reach=.098, spread=62, part="scale", k=.008); a, to = b[side + "Foot"], b[side + "Toe0"]; d = to - a; d[1] = 0; d /= np.linalg.norm(d); g = lambda p, h: np.array([p[0], h, p[2]]); m, z = g(to - d * .060 + (s * .006, 0, 0), .028), g(to - d * .098 + (s * .010, 0, 0), .0140)  # noqa: E731
    f.cone(g(to, .030), m, .0165, .0135, k=.010, bone=side + "Toe0", part="scale"); f.cone(m, z, .0135, .0118, k=.006, bone=side + "Toe0", part="scale"); return e + [(z, -d, np.array([0, 1.0, 0]), .0120)]


HEART = ((0, .050, .046), (.022, .074, .042), (.050, .083, .034), (.078, .066, .024), (.095, .032, .017), (.094, -.006, .016), (.078, -.042, .018), (.048, -.072, .022), (0, -.090, .028))


def head(f, b):
    F = frame(b); T = F.turn; dn = dict(bone="Head", part="down"); jw = dict(bone="Head+jaw", part="down"); f.zoom = 1.08
    f.egg(F(0, .022, -.022), (.098, .098, .094), k=.03, turn=T(), **dn); f.egg(F(0, .058, -.030), (.066, .058, .076), k=.03, turn=T(), **dn)
    for s in (1, -1): f.egg(F(s * .036, -.006, .002), (.092, .134, .048), k=.022, turn=T(4, s * 10, 0), **dn)
    for s in (1, -1): f.egg(F(s * .044, .002, .089), (.066, .100, .088), k=.016, turn=T(0, s * 10, 0), op=fd.CUT)                                                                                       # the dish that gathers sound
    rim = fd.curve([F(-x, y, z) for x, y, z in HEART[:0:-1]] + [F(x, y, z) for x, y, z in HEART], 41); wob = .0115 + .0022 * np.sin(np.linspace(0, 1, 41) * 47) + .0020 * np.sin(np.linspace(0, 1, 41) * 17 + 1); f.line(rim, wob, k=.014, **dn)
    f.line([F(0, .056, .037), F(0, .030, .034), F(0, .004, .035)], [.0130, .0125, .0145], k=.024, **dn)                                                                                              # the ridge between her eyes
    for s in (1, -1):
        e = b["LEye" if s > 0 else "REye"]; f.egg(e, EYE + .0060, k=.016, **dn); f.zoom = 1.0; heads.rims(f, F, e, EYE, 0, 16, s, .60, .56, 1.02, 12, thick=.0030, fold=.0042, bag=.0036, duct=.020, part="scale"); f.zoom = 1.08
        f.line([F(s * .010, .030, .032), F(s * .034, .044, .029), F(s * .062, .051, .020)], [.0060, .0085, .0060], k=.030, **dn); f.stroke([F(s * .016, -.010, .044), F(s * .026, -.036, .036), F(s * .026, -.058, .034)], .0085, -.0040)
    f.line([F(0, .002, .036), F(0, -.016, .049), F(0, -.034, .053)], [.0135, .0125, .0095], k=.005, bone="Head", part="beak"); f.egg(F(0, -.022, .036), (.0115, .0160, .0190), k=.006, turn=T(), bone="Head", part="beak"); f.line([F(0, -.030, .054), F(0, -.046, .052), F(.0005, -.058, .0455)], [.0092, .0066, .0022], k=.004, bone="Head", part="beak")
    for s in (1, -1): f.egg(F(s * .0072, -.006, .0430), (.0024, .0040, .0030), k=.002, turn=T(-30), op=fd.CUT)
    f.line([F(0, -.034, .022), F(0, -.042, .036), F(0, -.046, .0450)], [.0100, .0080, .0032], k=.006, bone="Head+jaw", part="beak"); f.egg(F(0, -.056, .020), (.032, .020, .026), k=.018, turn=T(), **jw); f.egg(F(0, -.0355, .026), (.0125, .0042, .0270), k=.003, turn=T(14), op=fd.CUT, part="gum"); f.zoom = 1.0


# ---------------------------------------------------------------- surface
SIZE = (.12, .13, .13); FROM = np.array([0, -.01, .30])


def way(b, f, p, own): return fur.lie(b, f, p, own, frame(b).seen(p), SIZE, FROM)


def dish(q):
    """1 inside the heart of the face."""
    a = np.arctan2(np.abs(q[:, 0]), q[:, 1] - .0); r = np.hypot(q[:, 0], q[:, 1]); edge_ = np.interp(a, [np.arctan2(x, y) for x, y, _ in HEART], [np.hypot(x, y) for x, y, _ in HEART]); return 1 - step(.93, 1.02, r / edge_ + 1.2 * step(.012, -.010, q[:, 2])), r / edge_


def relief(f, p, M, own, fine):
    b = f.body; F = frame(b); q = F.seen(p); down_, scale_, beak_ = M[:, 0], M[:, 1], M[:, 2]; face, rim = dish(q); face, big = face * down_, soft(p, 16, 3, seed=3); d = way(b, f, p, own); x = np.cross(d, (0, 0, 1.0)) + 1e-6; x /= np.linalg.norm(x, axis=1, keepdims=True); L = f.local(p, own)
    long_ = np.isin(own, f.long_ones); u = np.where(long_[:, None], L, np.stack([-p[:, 1], np.arctan2(p[:, 0], -p[:, 2]) * .13, 0 * big], 1)); tile, lip, idn = hide.scales(u, .036, .026, 4, .8, .45); sc, groove, ids = hide.scales(L, .0135, .0120, 9, .3, .4); tile = tile * (1 - face)
    h = down_ * (.0050 * tile * (1 - face) + .0022 * big * (1 - face)) + scale_ * (.0014 * sc) + beak_ * .0004 * soft(p, 90, 2); out = dict(big=big, tile=tile, lip=lip * (1 - face), idn=idn, face=face, rim=rim, scale=sc, groove=groove, ids=ids, head=q)
    if fine:
        ray = np.zeros_like(p)
        for s in (1, -1): e = q - [s * .036, .010, .030]; e[:, 2] = 0; ray += (e / (np.linalg.norm(e, axis=1, keepdims=True) + 1e-6)) * (np.sign(q[:, :1] * s) > 0)
        ray = noise.mix(d, ray @ F.T.T, np.clip(face, 0, 1)[:, None]); ray /= np.linalg.norm(ray, axis=1, keepdims=True) + 1e-9; g = hide.combed(p, ray, .016, .0013, 5); g2 = hide.combed(p, ray, .024, .0034, 8); l, net = hide.leather(p, 2, .8); h = h + down_ * (.0007 * g + .0011 * g2 * (1 - .4 * face)) + scale_ * l * .6 + (1 - down_ - scale_ - beak_) * .0004 * soft(p, 200, 2); out.update(barb=g, tuft=g2, net=net)
    return h, out


# ---------------------------------------------------------------- colour
CREAM, GOLD, ASH, COAL = np.array((.56, .485, .370)), np.array((.300, .215, .120)), np.array((.215, .195, .170)), np.array((.070, .058, .048))


def kinds(b, p, n):
    """How pale (breast, trousers, chin) and how dark (shoulders, nape, forearms) her feathers are."""
    wob = .35 * soft(p, 7, 3, seed=21); trunk_ = step(b["Neck"][1] + .10, b["Neck"][1] - .02, p[:, 1]); arm = np.clip((np.abs(p[:, 0]) - .175) / .05, 0, 1); pale = step(-.15, .55, n[:, 2] + wob - .25 * step(.09, .17, np.abs(p[:, 0]))) * trunk_ * (1 - arm); leg = step(b["Pelvis"][1] - .02, b["Pelvis"][1] - .16, p[:, 1]) * (1 - arm); out = step(.02, .16, np.abs(p[:, 0]) - .06) + step(.0, -.7, n[:, 2]); pale = np.maximum(pale, leg * (.95 - .80 * step(.10, .75, .55 * out + .9 * soft(p, 6, 3, seed=33) + .15))); dark = np.clip(step(.05, .85, .5 * soft(p, 4, 2, seed=5) + .40 * arm + .40 * step(.1, -.5, n[:, 2])), 0, 1) * (1 - pale); return pale, dark


def paint(k):
    p, b = k.p, k.body; down_, scale_, beak_, gum = (k.M[:, i] for i in range(4)); q = k.head; mid, fine_ = soft(p, 15, 3, seed=2), soft(p, 90, 2, seed=3); pale, dark = kinds(b, p, k.n); br = (.92 + .26 * k.barb + .22 * k.tuft)[:, None]
    col = noise.mix(GOLD, ASH, step(-.2, .4, soft(p, 9, 2, seed=8) + .3 * mid)[:, None]) * br; col = over(col, COAL * 1.6 * br, dark * .75); col = over(col, np.array((.44, .40, .33)) * br, k.lip * (1 - pale) * .55); f1, _, ids, _ = noise.cells(p, 42, 12, .8); col = over(col, CREAM * br, pale); col = over(col, COAL * 1.5, (1 - step(.12, .22, f1)) * (ids < .55) * (.35 + .55 * pale)); col *= (1 - .42 * step(.35, 0, k.tile) * (1 - k.face))[:, None]
    white = np.array((.70, .640, .545)) * (.90 + .22 * k.barb + .20 * k.tuft + .10 * mid)[:, None]; col = over(col, white, k.face); eyes = sum(near(q, (s * .036, .010, .036), (.027, .025, .04)) for s in (1, -1)); tear = sum(near(q, (s * .020, -.006, .042), (.011, .018, .03)) + .8 * near(q, (s * .024, -.034, .038), (.007, .026, .03)) for s in (1, -1)); col = over(col, np.array((.27, .150, .075)) * br, np.clip(.9 * eyes + tear * (1 + .4 * mid), 0, 1) * .85 * down_ * step(.0, .02, q[:, 2])); col = over(col, (.055, .036, .028), np.clip(step(.35, .8, eyes) + .5 * tear, 0, 1) * .85 * down_)
    ring_ = np.exp(-((k.rim - 1.02) / .075) ** 2) * step(-.03, .0, q[:, 2]) * down_; col = over(col, np.array((.30, .180, .090)) * br, ring_ * .85); col = over(col, COAL, ring_ * step(.2, .5, soft(p, 75, 1, seed=6)) * .75)
    hidec = np.array((.120, .092, .072)) * (1 + .35 * mid + .25 * fine_)[:, None]; hidec = over(hidec, np.array((.290, .235, .170)) * (1 + .3 * fine_)[:, None], step(.35, .75, k.scale) * .60); hidec *= (1 - .55 * np.clip(k.groove + .4 * k.net, 0, 1))[:, None]; lid = near(q, (.036, .010, .04), (.04, .04, .04)) + near(q, (-.036, .010, .04), (.04, .04, .04)); hidec = over(hidec, (.085, .052, .046), np.clip(lid, 0, 1) * .85); col = over(col, hidec, scale_)
    horn = noise.mix(np.array((.42, .355, .255)), np.array((.075, .060, .050)), step(-.022, -.050, q[:, 1] + .004 * mid)[:, None]) * (1 + .25 * fine_)[:, None]; col = over(col, horn, beak_); col = over(col, np.array((.42, .165, .150)) * (1 + .4 * fine_)[:, None], gum)
    dirt = np.clip(step(.08, .55, .30 - p[:, 1] * 2.4 + .45 * soft(p, 13, 3, seed=9)), 0, 1); col = over(col, np.array((.27, .205, .140)) * (1 + .35 * fine_)[:, None], dirt * .6); blood = near(q, (.004, -.052, .049), (.012, .018, .014)) * step(-.1, .4, mid) * beak_; col = over(col, (.12, .020, .015), blood * .7); col *= (.42 + .58 * step(.05, .62, k.ao))[:, None]
    rough = noise.mix(.88, .52 - .1 * fine_, scale_); rough = noise.mix(rough, .30, beak_); rough = noise.mix(rough, .22, np.clip(gum + scale_ * lid, 0, 1)); return {"colour": np.clip(col, .004, 1), "rough": np.clip(rough, .15, 1), "bare": np.where(scale_ + gum > .5, 1.0, .1)}


# ---------------------------------------------------------------- eyes, claws, shawl, silver, braid
def pieces(b, f):
    F = frame(b); dark = heads.iris((.010, .006, .005), (.050, .024, .012), ((.055, .030, .022), (.03, .018, .014)), .98, ("round", .60), .15); out = heads.eyes(b, F, EYE, 0, 16, dark, size=1.6); horn = heads.horny((.030, .027, .026), (.16, .14, .12)); out.append(heads.tongue(F, 0, -.040, .024, .0085, 2.5, .40, -10))
    out += [pt.Piece(f"claw{s}{i}", *heads.claw(e - w * .006, w, u, .040 if i else .032, r_ * .60, .62), "head", f"{s}Finger{i}2", look=horn, size=.8) for s in f.ends for i, (e, w, u, r_) in f.ends[s].items()]
    for s in ("L ", "R "): out.append(pt.Piece(f"talons{s}", *pt.join([heads.claw(e - w * .007, w + (0, -.06, 0), u, .052, r_ * .70, .72) for e, w, u, r_ in f.toes[s]]), "head", s + "Toe0", look=horn, size=1.0))
    return out + shawl(b, f) + rags(b, f) + braid(b, f) + earring(b)


def wool(P, n, a):
    k = soft(P, 45, 3, seed=2); w = np.sin(a[:, 0] * 900) * np.sin(a[:, 1] * 420); stripe = step(.55, .8, np.abs(np.sin(a[:, 1] * 21))) * step(.45, .55, a[:, 1]); c = np.array((.048, .042, .044)) * (1 + .5 * k + .25 * w)[:, None]; c = over(c, (.155, .040, .038), stripe * .55 * step(-.4, .2, k)); c = over(c, (.17, .145, .115), step(.05, .5, k + .5 * a[:, 1] - .2) * .45); return {"colour": np.clip(c, 0, 1), "rough": np.full(len(P), .95), "bare": np.full(len(P), .1), "height": .0007 * w}


def hem(a): return np.interp(np.degrees(a), [-180, -140, -90, -45, -12, 0, 12, 45, 90, 140, 180], [-50, -36, -6, -22, -44, -50, -40, -24, -6, -36, -50])


def shawl(b, f):
    """What is left of the shawl she was married in, or buried in: round the neck, over both shoulders, one end hanging."""
    r = np.random.default_rng(5); C = b["Neck"] + (0, -.050, .004); A = np.radians(np.linspace(-180, 180, 53)); t = np.linspace(0, 1, 13); q = np.stack([np.sin(A) * 2.2, np.cos(A) * 2.2, 0 * A], 1); rag = hem(A) + 9 * soft(q, 1.6, 3, seed=3) - 7 * np.maximum(soft(q, 5, 1, seed=4), 0); rag[-1] = rag[0]; top = np.interp(np.abs(np.degrees(A)), [0, 40, 80, 130, 180], [-15, -9, 12, 30, 34]); E = np.radians(top + (rag - top) * t[:, None]); D = np.stack([np.sin(A) * np.cos(E), np.sin(E), np.cos(A) * np.cos(E)], -1); p = f.meet((C + 0 * D).reshape(-1, 3), D.reshape(-1, 3), .6, leave=True).reshape(D.shape)
    fold = np.sin(A * 11 + 2.2 * soft(q, 1.5, 2, seed=6) * 6) * .5 + .5; gap = .015 + .016 * t[:, None] * fold + .006 * soft(np.stack([q[:, 0] * 1.0 + 0 * t[:, None], q[:, 1] + t[:, None] * 2, 0 * E], -1).reshape(-1, 3), 1.4, 2, seed=7).reshape(E.shape); g = p + D * gap[..., None]; g[:, -1] = g[:, 0]; v, tr, a = pt.sheet(g); f.hem = g[-1], D[-1]
    inner = pt.sheet(g - D * .0035); both = pt.join([(v, tr, a), (inner[0], inner[1][:, ::-1], inner[2])]); out = [pt.Piece("shawl", *both, "body", weigh.carried(f, both[0], .05), look=wool, size=.62)]
    # the end that hangs over her left breast
    top = f.meet(C, (.30, -.20, 1.0), .6, leave=True)[0] + (0, 0, .034); d = np.array([.05, -1.0, .10]); d /= np.linalg.norm(d); x = np.array([1.0, 0, -.25]); x /= np.linalg.norm(x); z = np.cross(x, d); L = .36; rows = np.linspace(0, 1, 10); g = np.array([[top + d * L * t_ * (1 + .10 * np.sin(j * 2.1)) + x * (j / 6 - .5) * (.085 + .055 * t_) + z * (.012 * np.sin(j * 1.9 + t_ * 2) * (.4 + t_)) - (0, 0, .030 * np.sin(t_ * 3.1)) for j in range(7)] for t_ in rows]); b.loose(END, [g[0, 3], g[3, 3], g[6, 3]], "Spine2"); w = np.zeros((70, 81))
    for i, t_ in enumerate(np.repeat(rows, 7)): h = np.clip(t_ * 3, 0, 2); j = int(min(h, 1)); w[i, END[j]], w[i, END[j + 1]] = 1 - (h - j), h - j
    s = pt.sheet(g); back = pt.sheet(g - z * .003); one = pt.join([s, (back[0], back[1][:, ::-1], back[2])]); out.append(pt.Piece("end", *one, "body", np.concatenate([w, w]), look=wool, size=.62)); f.end = g[-1], w[-7:]
    return out + charms(f, g, w, r)


def silver(P, n, a): k = soft(P, 160, 3, seed=2); t = step(-.1, .4, k); return {"colour": noise.mix(np.array((.62, .60, .56)), np.array((.16, .14, .12)), t[:, None]), "rough": noise.mix(.22, .6, t), "bare": np.full(len(P), .1), "height": .0004 * k}


SHAPES = {"heart": [(0, -1), (.55, -.35), (.95, .25), (.85, .75), (.45, .95), (0, .60), (-.45, .95), (-.85, .75), (-.95, .25), (-.55, -.35)], "leg": [(-.30, 1), (.30, 1), (.24, -.35), (.70, -.72), (.66, -1), (-.28, -1), (-.20, -.3)], "eye": [(-1, 0), (-.5, .42), (0, .55), (.5, .42), (1, 0), (.5, -.42), (0, -.55), (-.5, -.42)], "coin": [(np.cos(t) * .8, np.sin(t) * .8) for t in np.linspace(0, 6.283, 11)[:-1]]}


def plate(c, x, y, outline, size, thick=.0022):
    """A little flat shape of metal: its outline, front, back and edge."""
    o = np.array(outline) * size / 2; z = np.cross(x, y); n = len(o); q = c + o[:, :1] * x + o[:, 1:] * y; v = np.concatenate([[c + z * thick * .9], q + z * thick * .4, q - z * thick * .4, [c - z * thick * .5]]); f = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)] + [(1 + i, 1 + n + i, 1 + (i + 1) % n) for i in range(n)] + [(1 + (i + 1) % n, 1 + n + i, 1 + n + (i + 1) % n) for i in range(n)] + [(2 * n + 1, 1 + n + (i + 1) % n, 1 + n + i) for i in range(n)]; f = np.array(f); up = np.cross(v[f[0, 1]] - v[f[0, 0]], v[f[0, 2]] - v[f[0, 0]]) @ z; return v, f if up > 0 else f[:, ::-1], np.zeros((len(v), 3))


def charms(f, g, w, r):
    """Milagros: little silver hearts, legs and eyes that people pin to a saint when they ask for something. Nobody dares to say who pinned them to her."""
    names = list(SHAPES); a, W = [], []; line, way_ = f.hem; near_ = [i for i in range(len(line)) if abs(i - 26) in (3, 5, 8, 10, 13)]
    for j, i in enumerate(near_): c = line[i] + way_[i] * .007 - (0, .010 + .006 * (j % 2), 0); y = np.array([.12 * r.normal(), 1.0, 0]); y /= np.linalg.norm(y); x = np.cross(y, way_[i] * [1, .1, 1]); x /= np.linalg.norm(x); q = plate(c, x, y, SHAPES[names[j % 4]], r.uniform(.026, .036)); a.append(q); W.append(np.repeat(weigh.carried(f, line[i:i + 1], .05), len(q[0]), 0))
    for j, (row_, col_) in enumerate(((2, 2), (3, 4), (5, 3), (6, 1), (7, 5))): x = g[row_, 6] - g[row_, 0]; x /= np.linalg.norm(x); y = g[row_ - 1, col_] - g[row_, col_]; y -= x * (x @ y); y /= np.linalg.norm(y); q = plate(g[row_, col_] + np.cross(x, y) * .006, x, y, SHAPES[names[(j + 1) % 4]], r.uniform(.026, .038)); a.append(q); W.append(np.repeat(w[row_ * 7 + col_][None], len(q[0]), 0))
    return [pt.Piece("charms", *pt.join(a), "head", np.concatenate(W), look=silver, size=1.5)]


def braid(b, f):
    """Her own hair, grey, plaited as she did it every evening."""
    q = fd.curve(braid_line(b), 31); s = np.linspace(0, 1, 31); x = np.array([1.0, 0, 0]); z = np.array([0, 0, 1.0]); wide = np.interp(s, [0, .06, .8, .86, 1], [.010, .0125, .0095, .005, .011]); a = []
    for j in range(3): t = s * 34 + j * 2.094; a.append(pt.tube(q + np.outer(np.sin(t) * wide * .85, x) + np.outer(np.sin(2 * t) * wide * .42, z), wide * np.interp(s, [0, .84, .86, 1], [.72, .72, .60, .35]), 6))
    band = pt.tube(fd.curve([q[25] + (0, .008, 0), q[25], q[25] - (0, .008, 0)], 4), np.array([.0085, .0100, .0100, .0085]), 8); v, t, n = pt.join(a); h = np.clip(np.interp(v @ (q[-1] - q[0]), np.sort(q @ (q[-1] - q[0])), s) * 4 - .3, 0, 2.999); w = np.zeros((len(v), 81)); i = h.astype(int); w[np.arange(len(v)), np.array(BRAID)[i]] = 1 - (h - i); w[np.arange(len(v)), np.array(BRAID)[np.minimum(i + 1, 3)]] += h - i
    def hair(P, n_, a_): k = soft(P * [6, 1, 6], 60, 3, seed=2); g = np.sin(a_[:, 1] * 6.283 * 9 + a_[:, 2] * 260); return {"colour": np.array((.33, .315, .295)) * (1 + .40 * k + .28 * g)[:, None], "rough": np.full(len(P), .6), "bare": np.full(len(P), .1), "height": .0007 * g}  # noqa: E306
    def ribbon(P, n_, a_): return {"colour": np.full((len(P), 3), (.16, .022, .026)), "rough": np.full(len(P), .7), "bare": np.full(len(P), .1)}  # noqa: E306
    return [pt.Piece("braid", v, t, n, "head", w, look=hair, size=.9), pt.Piece("ribbon", *band, "head", bd.NAMES[BRAID[3]], look=ribbon, size=.7)]


def earring(b): F = frame(b); c = F(.092, -.034, .022); t = np.linspace(0, 6.283, 17); return [pt.Piece("earring", *pt.tube(np.stack([c + F.way(0, -1, 0) * .021 * (1 - np.cos(a)) + F.way(.35, 0, .94) * .021 * np.sin(a) for a in t]), .0021, 6, cap=False), "head", "Head", look=silver, size=1.4)]


# ---------------------------------------------------------------- feathers
CELLS = (4, 2)
STYLES = [dict(tones=((.47, .405, .300), (.600, .535, .430)), dark=(.10, .070, .050), spot=.85, feather=fe.fine(2), down=.60, cuts=5, rim=.30, tip=.66),
          dict(tones=((.265, .185, .100), (.390, .275, .145)), dark=(.120, .105, .095), bars=4, loose=1, strong=.38, spot=.7, fleck=.17, edge=(.50, .43, .32), rim=.45, feather=fe.fine(3), cuts=5, tip=.66),
          dict(tones=((.165, .145, .122), (.265, .235, .200)), dark=(.050, .042, .038), spot=.9, bars=4, loose=1, strong=.35, edge=(.48, .435, .37), rim=.50, fleck=.18, feather=fe.fine(4), cuts=5, tip=.66),
          dict(tones=((.345, .265, .170), (.270, .208, .135)), dark=(.075, .060, .050), bars=6, strong=.9, edge=(.48, .43, .34), rim=.35, feather=[(.52, .0, .985, .40, 0)], narrow=.42, tip=.18, rake=.85, cuts=9, thick=1.2, fleck=.08),
          dict(tones=((.300, .235, .155), (.235, .185, .125)), dark=(.070, .058, .050), bars=5, strong=.8, edge=(.52, .47, .39), rim=.55, feather=[(.50, .0, .985, .43, 0)], narrow=.80, tip=.26, cuts=6, thick=1.2, fleck=.10),
          dict(tones=((.42, .38, .32), (.56, .51, .44)), count=150, clumps=7, wave=.05, waves=1.4, fray=.6, thick=1.2, early=.7, long=.6, start=.3),
          dict(tones=((.25, .155, .080), (.35, .230, .120)), dark=(.06, .045, .035), spot=.9, edge=(.09, .06, .04), rim=.6, feather=fe.fine(7, .066), cuts=4, tip=.62),
          dict(tones=((.045, .040, .042), (.075, .066, .064)), count=26, clumps=9, wave=.035, waves=2, fray=.35, thick=3.4, long=.6, start=0)]


def coat(b, f, v, t, vn):
    F = frame(b); q = F.seen(v); r = np.random.default_rng(2); M = f(v)[1]; face, _ = dish(q); C = b["Neck"] + (0, -.050, .004); d = v - C; el = np.degrees(np.arctan2(d[:, 1], np.hypot(d[:, 0], d[:, 2]))); under = step(-6, 6, el - hem(np.arctan2(d[:, 0], d[:, 2]))) * step(.36, .30, np.linalg.norm(d, axis=1)) * step(30, 22, el); skull = near(q, (0, .02, -.02), (.10, .11, .10))
    w = M[:, 0] * (1 - .985 * np.clip(face, 0, 1)) * (1 - .93 * under) * (.85 + .5 * step(.1, -.5, vn[:, 2]) + 7.5 * skull); i, u, p = fur.scatter(v, t, w, 1530, 3); m = len(p); n = np.einsum("nij,ni->nj", vn[t[i]], u); n /= np.linalg.norm(n, axis=1, keepdims=True); at = lambda a: np.einsum("ni,ni->n", a[t[i]], u); s = at(skull); o = np.maximum(f(p)[2], 0); pale, dark = kinds(b, p, n); x = r.normal(size=m) * .07  # noqa: E731
    long = (.098 + .050 * step(.0, -.6, n[:, 2]) * step(b["Pelvis"][1], b["Spine2"][1], p[:, 1]) + .020 * step(b["Pelvis"][1], b["L Calf"][1], p[:, 1])) * r.uniform(.88, 1.15, m) * (1 - .60 * s); wide = r.uniform(.058, .074, m) * (1 - .54 * s); cell = np.where(pale + x > .5, 0, np.where(dark + x > .5, 2, 1)); low = step(.02, .20, p[:, 1] - np.percentile(p[:, 1], .5)); long *= .36 + .64 * low; wide *= .62 + .38 * low; lay = way(b, f, p, o); long = fur.around(p, lay, long, (b["LEye"], b["REye"]), EYE * 1.5); ok = long > .02
    P, uv, N = fur.grow(f, p[ok], n[ok], lay[ok], long[ok], wide[ok], (r.uniform(.05, .14, m) * (1 - .6 * s))[ok], r.uniform(.03, .12, m)[ok], cell[ok], CELLS, 3, curl=.09, off=.005, thick_end=1.0, twist=.14, calm=.72); out = [dict(p=P, uv=uv, n=N, root=p[ok], shade=(.72, .90, .98, 1), soft=(0, .04, .10, .18))]
    return out + ruff(b, f) + wings(b, f) + fringe(f)


def ruff(b, f):
    """Stiff little feathers round the heart of her face, and thin grey hair on top."""
    F = frame(b); r = np.random.default_rng(4); rim = fd.curve([F(-x, y, z) for x, y, z in HEART[:0:-1]] + [F(x, y, z) for x, y, z in HEART], 96); mid = F(0, .0, .03); o = rim - mid; o /= np.linalg.norm(o, axis=1, keepdims=True); back = F.way(0, 0, -1); m = len(rim); d = o * .75 + back * .55; k = np.linalg.norm(o * .5 - back * .8, axis=1, keepdims=True)
    P, uv, N = fur.grow(f, rim, (o * .5 - back * .8) / k, d, r.uniform(.036, .048, m), r.uniform(.026, .034, m), np.full(m, .10), np.full(m, .02), np.full(m, 6), CELLS, 6, curl=.10, off=.003, thick_end=1.0, twist=.1, calm=.6); out = [dict(p=P, uv=uv, n=N, root=rim, shade=(.75, .9, 1, 1), soft=(0, .02, .05, .08))]
    a = np.array([F(r.normal() * .034, .10, r.uniform(-.075, .015)) for _ in range(34)]); a = f.meet(a, -F.T[:, 1], .2); m = len(a); P, uv, N = fur.grow(f, a, np.tile(F.T[:, 1], (m, 1)), np.tile(back, (m, 1)) + r.normal(size=(m, 3)) * [.5, .1, .2], r.uniform(.10, .19, m), r.uniform(.022, .036, m), r.uniform(.2, .5, m), r.uniform(.25, .5, m), np.full(m, 5), CELLS, 8); out.append(dict(p=P, uv=uv, n=N, root=a, shade=(.8, .95, 1, 1), soft=(0, .10, .22, .36))); return out


def rags(b, f):
    """What the thorns have left of her long skirt: torn strips that hang from a cord round her hips, over the down of her legs."""
    r = np.random.default_rng(15); y0 = b["Pelvis"][1] + .070; T = np.linspace(0, 1, 9); out = []; bands = 11
    for i in range(bands):
        turn = 360 * (i + r.uniform(-.22, .22)) / bands; long = (.46, .30, .52, .37, .25, .49, .34, .55, .29, .43, .38)[i]; half = r.uniform(17, 23); c = np.linspace(-1, 1, 5); tear = 1 - .22 * np.abs(c) ** 1.5 * r.uniform(.3, 1.2, 5) - .10 * r.random(5); y = y0 - long * T[:, None] * tear; g = turn + half * c * (1 - .42 * T[:, None]) + 5 * np.sin(T[:, None] * 5 + i); p = f.round(y.ravel(), g.ravel(), .010).reshape(9, 5, 3); d = np.hypot(p[..., 0], p[..., 2])
        d = np.maximum.accumulate(d, 0) + .012 * T[:, None] + (.007 + .010 * T[:, None]) * np.sin(c * 5 + i * 2.1); a = np.radians(g); q = np.stack([np.sin(a) * d, y, np.cos(a) * d], -1); o = np.stack([np.sin(a), 0 * a, np.cos(a)], -1); s = pt.sheet(q); back = pt.sheet(q - o * .003); out.append(pt.join([s, (back[0], back[1][:, ::-1], back[2])]))
    g = np.linspace(0, 360, 41); cord = pt.tube(f.round(y0 + .004 + .006 * np.sin(np.radians(g * 3)), g, .012), .0085, 6, cap=False); v = pt.join(out); return [pt.Piece("rags", *v, "body", weigh.carried(f, v[0], .05), look=wool, size=.55), pt.Piece("belt", *cord, "body", weigh.carried(f, cord[0], .05), look=wool, size=.5)]


def wings(b, f):
    """The long feathers: a fan along each arm, two rows of short ones over it, and the tail."""
    r = np.random.default_rng(6); out = []
    for side in ("L ", "R "):
        s = 1 if side == "L " else -1; ua, fa, ha = b[side + "UpperArm"], b[side + "Forearm"], b[side + "Hand"]; ax, ay = (fa - ua) / np.linalg.norm(fa - ua), (ha - fa) / np.linalg.norm(ha - fa)
        def fan(places, long, wide, cell, lift, seed):
            p, w, n = [], [], []
            for a in places:
                at, ax_ = (ua + (fa - ua) * (a + 1), ax) if a < 0 else (fa + (ha - fa) * a, ay); d = np.array([-s * .20, -.70, -.72]); d -= ax_ * (d @ ax_); d /= np.linalg.norm(d); g = .25 + .95 * step(.35, 1.0, a); d = d + ax_ * g; d /= np.linalg.norm(d); face = np.cross(d, ax_) * s; face /= np.linalg.norm(face); p.append(at + face * lift + d * .012); w.append(d); n.append(face)
            p, w, n = np.array(p), np.array(w), np.array(n); m = len(p); L = np.interp(places, *long) * r.uniform(.94, 1.05, m); q = np.random.default_rng(seed); P, uv, N = fe.row(p + n * q.uniform(-.004, .004, m)[:, None], w, n, L, np.full(m, wide) * q.uniform(.92, 1.08, m), n * -.10 + np.array([0, -.06, 0]) + q.normal(size=(m, 3)) * .025, np.full(m, cell), CELLS, s < 0); return dict(p=P, uv=uv, n=N, root=p, shade=(.70, .86, .97, 1), soft=(0, .07, .16, .30))
        out += [fan(np.linspace(-.85, .98, 25), ([-1, -.3, .4, 1], [.20, .27, .33, .40]), .066, 3, .004, 1), fan(np.linspace(-.90, .92, 18), ([-1, 0, 1], [.15, .19, .22]), .070, 4, .018, 2), fan(np.linspace(-.92, .86, 17), ([-1, 0, 1], [.10, .12, .13]), .072, 1, .028, 3)]
    a = np.linspace(-1, 1, 11); m = 11; root = b["Pelvis"] + np.stack([a * .050, -.050 - .012 * np.abs(a), -.135 + .02 * np.abs(a)], 1); d = np.stack([a * .42, np.full(m, -.86), np.full(m, -.50)], 1); P, uv, N = fe.row(root + np.array([0, 0, -1.0]) * (.002 * np.abs(a) * 5)[:, None], d, np.tile([0, .3, -1.0], (m, 1)), .33 - .05 * np.abs(a), np.full(m, .072), np.tile([0, -.05, -.05], (m, 1)), np.full(m, 4), CELLS); out.append(dict(p=P, uv=uv, n=N, root=root, shade=(.75, .9, 1, 1), soft=(0, .05, .12, .22))); return out


def fringe(f):
    """The torn threads along the hem of the shawl and at its loose end."""
    r = np.random.default_rng(9); out = []
    for (line, way_), (e, w) in (((f.hem), (f.end)),):
        i = np.linspace(0, len(line) - 1.001, 58); j = i.astype(int); p = line[j] + (line[j + 1] - line[j]) * (i - j)[:, None]; o = way_[j]; m = len(p); P, uv, N = fe.row(p, np.tile([0, -1.0, 0], (m, 1)) + o * .25 + r.normal(size=(m, 3)) * .10, o, r.uniform(.045, .085, m), np.full(m, .036), np.zeros((m, 3)), np.full(m, 7), CELLS, narrow=1); out.append(dict(p=P, uv=uv, n=N, root=p, shade=(1, 1, 1, 1), soft=(0, .06, .14, .25)))
        p = np.repeat(e, 2, 0)[:-1] + np.repeat(np.diff(e, axis=0, append=e[-1:]) / 2, 2, 0)[:-1] * (np.arange(13) % 2)[:, None]; m = len(p); P, uv, N = fe.row(p, np.tile([0, -1.0, .05], (m, 1)) + r.normal(size=(m, 3)) * .10, np.tile([0, 0, 1.0], (m, 1)), r.uniform(.05, .09, m), np.full(m, .036), np.zeros((m, 3)), np.full(m, 7), CELLS, narrow=1); out.append(dict(p=P, uv=uv, n=N, root=p, bone=bd.NAMES[END[2]], shade=(1, 1, 1, 1), soft=(0, .06, .14, .25)))
    return out


# ---------------------------------------------------------------- how she moves
def hinge(b): return frame(b)(0, -.028, -.008)


def rest(b, v, jaw): return v


def shapes(b, v, now, jaw, tags):
    F = frame(b); a = faces.Face(F, v, now, tags); a.jaw(step(.1, .9, jaw), hinge(b), 30); a.eyes((b["LEye"], b["REye"]), EYE, 0, 16, .60, -.56, -.05)
    a.pair("BrowDown", ((.034, .040, .040), (.040, .024, .03), (-.004, -.011, .004))); a.pair("BrowOuterUp", ((.062, .052, .030), (.035, .03, .03), (.002, .010, 0))); a.pair("NoseSneer", ((.016, -.012, .036), (.018, .024, .03), (.002, .006, -.001)), ((.030, -.034, .036), (.03, .03, .03), (.001, .006, .002)))
    a.pair("MouthSmile", ((.060, -.044, .024), (.036, .034, .03), (.004, .009, .002))); a.pair("MouthFrown", ((.056, -.050, .024), (.036, .034, .03), (.003, -.009, 0))); a.pair("MouthStretch", ((.070, -.024, .020), (.036, .05, .03), (.009, -.002, -.004))); a.pair("CheekSquint", ((.050, -.026, .030), (.034, .026, .03), (0, .008, .003))); return a.out


def care(b, v):
    q = frame(b).seen(v); w = .55 + 4.5 * np.exp(-(np.linalg.norm((q - [0, -.005, .035]) / [.11, .11, .06], axis=1)) ** 4) + 9 * sum(np.exp(-(np.linalg.norm(q - [s * .036, .010, .038], axis=1) / .034) ** 4) for s in (1, -1)) + 8 * np.exp(-(np.linalg.norm((q - [0, -.030, .043]) / [.018, .036, .022], axis=1)) ** 4)
    for s in ("L ", "R "): w += 2.6 * np.exp(-(np.linalg.norm(v - b.at(s + "Hand", .10), axis=1) / .16) ** 4) + 1.8 * np.exp(-(np.linalg.norm(v - b[s + "Toe0"], axis=1) / .13) ** 4)
    return w


def sheets(b, c, bone): return np.where(np.char.startswith(bone.astype(str), "Head"), "head", "body")


MATERIAL = {"body": "metal=0 flags=char,twoside", "head": "metal=0 flags=char,twoside"}; HAIR = "rough=0.75 metal=0 flags=char,alpha,twoside"; BIND = {"soft": .016, "rounds": 4, "much": .5}; PATCHES = {"body": 90, "head": 46}
RIG = "chain tail " + " ".join(map(str, TAIL)) + " stiff=0.7 damp=0.5 heavy=0.2 reach=25\nchain braid " + " ".join(map(str, BRAID)) + " stiff=0.10 damp=0.25 heavy=1.1 reach=55\nchain shawl " + " ".join(map(str, END)) + " stiff=0.08 damp=0.40 heavy=0.9 reach=60\n"
