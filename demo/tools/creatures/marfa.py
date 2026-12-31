"""Marfa: five lights have drifted over the desert for a hundred years, and people have watched them from the road. One dry winter they found the skin that a very big snake had left behind, stretched it over sticks of ocotillo like paper over a lantern, and moved in. Tall, thin, in tatters; you can see through it; and two of the lights have burnt themselves holes to look out."""
import numpy as np
from scipy.spatial import cKDTree

import anatomy as an
import body as bd
import cover
import faces
import feathers as fe
import field as fd
import fur
import heads
import hide
import noise
import parts as pt
from noise import over, soft, step

ID = "marfa"; PARTS = ("paper", "inside")
LIGHTS = (("eye_l", [62, 63], "Head", (1.0, .84, .56), .0115), ("eye_r", [64, 65], "Head", (1.0, .78, .42), .0140), ("throat", [60, 61], "Neck", (.55, 1.0, .80), .0150), ("chest", [55, 57], "Spine2", (1.0, .76, .40), .0290), ("belly", [58, 59], "Spine1", (1.0, .40, .17), .0225))      # name, bones, what it hangs in, colour, size
EYES = ((.0265, .040, .0140), (-.0255, .053, .0080)); HOLES = ((.0165, .0195, -20), (.0205, .0250, 14))      # where the two lights look out, and how big their holes are
KNOT = [66, 67, 68, 69]          # the end of the skin that hangs from the back of the head


def bones():
    b = bd.Body(clav=(.050, 1.430, -.014), shoulder=.122, upper=.330, fore=.360, thigh=(.070, 0, 0), leg=.440, calf=.425, neck=(0, .150, .050), head=(0, .050, .050), spine=(.110, .145, .145), hand=1.20, foot=1.20, fingers=1.42)
    F = frame(b); b.face(eye=F(.0275, .045, .044), lip=F(0, -.052, .050), cheek=F(.044, -.012, .036), brow=F(.032, .080, .046), nose=F(0, .010, .056))
    for (name, two, home, _, _), p in zip(LIGHTS, places(b)): b.loose(two, [p + (0, {"chest": .062, "belly": .055}.get(name, .034), 0), p], home)
    b.loose(KNOT, knot(b)[:4], "Head"); return b


def frame(b): return heads.Frame(b["Head"] + (0, .058, .012), nod=5, size=1.16)


def knot(b): F = frame(b); return np.array([F(.005, .056, -.103), F(.012, .018, -.122), F(.018, -.038, -.132), F(.016, -.100, -.134), F(.008, -.166, -.134)])


def places(b): F = frame(b); return np.array([F(*EYES[0]), F(*EYES[1]), b["Neck"] + (.004, .004, .010), b["Spine2"] + (.012, -.045, .012), b["Spine1"] + (-.010, -.040, .008)])


# ---------------------------------------------------------------- shape
def sticks(f, b):
    """The frame of the lantern: hoops, and canes that run up through them. The skin sags between them."""
    pe, sp, s1, s2, ne = (b[n] for n in ("Pelvis", "Spine", "Spine1", "Spine2", "Neck")); g = np.random.default_rng(8); hoops = []
    for c, w, d, tilt, lean in ((pe - (0, .052, -.004), .074, .058, 4, 2), (pe + (0, .012, 0), .092, .068, -3, 3), (sp - (0, .012, 0), .070, .055, 5, -3), (sp + (0, .058, .002), .053, .046, 8, 4), (s1 - (0, .018, 0), .058, .053, 3, -5), (s1 + (0, .040, 0), .078, .067, 11, 3), (s1 + (0, .100, .002), .099, .083, 7, -4), (s2 + (0, .012, .002), .114, .092, 12, 2), (s2 + (0, .068, 0), .112, .085, 6, -3), (s2 + (0, .112, .002), .084, .066, 10, 3), (ne - (0, .018, .004), .049, .046, 12, 0), (ne + (0, .045, .012), .033, .033, 16, 3)):
        t = np.linspace(0, 2 * np.pi, 19)[:-1]; x, z = w * np.sin(t), d * np.cos(t); y = -z * np.sin(np.radians(tilt)) + x * np.sin(np.radians(lean)) + .004 * np.sin(2 * t + g.uniform(0, 6)); hoops.append(np.asarray(c) + np.stack([x, y, z], 1))
    names = ["Pelvis", "Pelvis", "Spine", "Spine", "Spine1", "Spine1", "Spine1", "Spine2", "Spine2", "Spine2", "Neck", "Neck"]
    for h, n in zip(hoops, names): h = np.concatenate([h, h[:1]]); f.line(h, .0062, k=.022, bone=n, part="paper"); f.canes.append((h, .0062))
    for i, turn in enumerate((2, 5, 8, 10, 13, 16)):          # canes through the hoops; they do not quite follow them
        p = np.array([h[(turn + (j // 4) * (1 if i % 2 else 0)) % 18] for j, h in enumerate(hoops)]); q, r = cover.branch(p, .0062, .0048, 30 + i, 24, .012, .3); f.line(q, r, k=.018, bone="Spine1", part="paper"); f.canes.append((q, .0056))


def sculpt(b):
    f = fd.Field(PARTS); f.canes = []; pa = dict(part="paper"); pe, sp, s1, s2, ne, he = (b[n] for n in ("Pelvis", "Spine", "Spine1", "Spine2", "Neck", "Head")); wide = dict(flat=(1, .80), side=(1, 0, 0), **pa)
    f.cone(pe - (0, .05, 0), pe + (0, .01, 0), .064, .084, k=.02, bone="Pelvis", **wide); f.cone(pe + (0, .01, 0), sp + (0, .05, 0), .084, .046, k=.02, bone="Spine", **wide); f.cone(sp + (0, .05, 0), s1 + (0, .04, 0), .046, .070, k=.02, bone="Spine", **wide); f.cone(s1 + (0, .04, 0), s2 + (0, .01, 0), .070, .106, k=.02, bone="Spine1", **wide); f.cone(s2 + (0, .01, 0), s2 + (0, .075, .002), .106, .094, k=.02, bone="Spine2", **wide); f.cone(s2 + (0, .075, .002), ne, .092, .036, k=.02, bone="Spine2", **wide); f.cone(ne, he + (0, .03, .004), .0265, .0280, k=.02, bone="Neck", **pa)
    sticks(f, b)
    for side in ("L ", "R "): limbs(f, b, side)
    f.ends = {s: an.hand(f, b, s, thick=.0076, palm=.0155, tip=.034, part="paper", dry=.7, knuckle=1.42, k=.005) for s in ("L ", "R ")}; f.toes = {s: an.foot(f, b, s, wide=.030, high=.028, toes=(1, .70, 1.05), toe=.0105, reach=.096, part="paper", dry=.4, splay=1.60, heel=.9) for s in ("L ", "R ")}; head(f, b)
    # hollow, and torn open here and there between the hoops
    cut = dict(op=fd.CUT, part="inside", k=.006); f.cone(pe - (0, .02, 0), sp + (0, .05, 0), .056, .038, bone="Spine", flat=(1, .74), side=(1, 0, 0), **cut); f.cone(sp + (0, .05, 0), s1 + (0, .04, 0), .038, .062, bone="Spine", flat=(1, .76), side=(1, 0, 0), **cut); f.cone(s1 + (0, .04, 0), s2 + (0, .01, 0), .062, .098, bone="Spine1", flat=(1, .76), side=(1, 0, 0), **cut); f.cone(s2 + (0, .01, 0), s2 + (0, .07, .002), .098, .084, bone="Spine2", flat=(1, .76), side=(1, 0, 0), **cut); f.cone(s2 + (0, .07, .002), ne - (0, .012, 0), .076, .0290, bone="Neck", flat=(1, .8), side=(1, 0, 0), **cut); f.cone(ne - (0, .012, 0), ne + (0, .045, .012), .0250, .0190, bone="Neck", **cut)
    g = np.random.default_rng(12); f.tears = []
    for c, w, h, m, bone in ((s2 + (.026, -.030, .080), .058, .034, 8, "Spine2"), (s1 + (.012, .066, .070), .042, .026, 7, "Spine1"), (s2 + (-.052, .036, .070), .026, .016, 5, "Spine2"), (s1 + (-.018, .008, .055), .026, .017, 6, "Spine1"), (s2 + (-.030, -.034, -.082), .046, .022, 7, "Spine2"), (s2 + (.045, .036, -.070), .026, .019, 5, "Spine2"), (s1 + (.020, .066, -.066), .030, .020, 5, "Spine1"), (s2 + (.100, -.032, .000), .024, .019, 5, "Spine2"), (s2 + (-.104, -.030, .010), .018, .024, 5, "Spine2"), (ne + (.006, .010, .036), .010, .013, 4, "Neck"), (sp + (.040, .010, .034), .015, .022, 4, "Spine"), (pe + (-.045, -.020, .050), .024, .020, 5, "Pelvis")):
        out = np.array([c[0] * .7, 0, c[2] - .005]); out /= np.linalg.norm(out); T = fd.along((0, 0, 0), out, (0, 1, 0)); f.tears.append((np.asarray(c, float), T, w, h)); f.egg(c, (.036, h, w), k=.003, turn=T, op=fd.CUT, part="inside", bone=bone)
        for a in np.linspace(0, 6.283, m, endpoint=False) + g.uniform(-.3, .3, m): f.egg(c + T[1] * np.sin(a) * h * .95 + T[2] * np.cos(a) * w * .95, (.034, g.uniform(.006, .013), g.uniform(.008, .020)), k=.003, turn=T, op=fd.CUT, part="inside", bone=bone)
    f.net = cKDTree(np.concatenate([np.column_stack([np.interp(np.linspace(0, 1, 160), np.linspace(0, 1, len(p)), p[:, i]) for i in range(3)]) for p, _ in f.canes])); f.body = b; return f


def limbs(f, b, side):
    """Two or three canes and the skin that has shrunk round them; knots of root fibre at the joints."""
    s = 1 if side == "L " else -1; sh, el, wr, hi, kn, an_ = (b[side + n] for n in ("UpperArm", "Forearm", "Hand", "Thigh", "Calf", "Foot")); pa = dict(part="paper"); sd = 5 if s > 0 else 25; f.cone((s * .045, b["Spine2"][1] + .030, 0), sh, .040, .026, k=.025, bone=side + "Clavicle", **pa); f.egg(sh, (.030, .029, .029), k=.018, bone=side + "UpperArm", **pa); f.cone(b["Pelvis"] - (0, .02, 0), hi - (0, .01, 0), .058, .046, k=.025, bone="Pelvis", **pa)
    for a, c, bone, ra, rm, rc, knob, off in ((sh, el, "UpperArm", .0225, .0125, .0145, .0225, .0185), (el, wr, "Forearm", .0170, .0110, .0095, .0160, .0165), (hi, kn, "Thigh", .0400, .0225, .0190, .0280, .0300), (kn, an_, "Calf", .0215, .0140, .0120, .0200, .0205)):
        m = a * .45 + c * .55; name = side + bone; f.cone(a, m, ra, rm, k=.014, bone=name, **pa); f.cone(m, c, rm, rc, k=.014, bone=name, **pa); f.egg(c, knob, k=.012, bone=name, **pa); X, Y, Z = fd.along(a, c, (0, 0, 1)); L = np.linalg.norm(c - a)
        for j, turn in enumerate((20, 150, 265) if bone == "Thigh" else (15, 190)):
            t = np.linspace(0, 1, 7); th = np.radians(turn * s + 40 * (t - .5) * s); wide = off * np.interp(t, [0, .3, .7, 1], [1.05, 1.15, .95, .70]); p = a + X * (L * t)[:, None] + Y * (np.cos(th) * wide)[:, None] + Z * (np.sin(th) * wide)[:, None]; q, r = cover.branch(p, .0072 if bone != "Thigh" else .0090, .0060, sd, 14, .010, .35); f.line(q, r, k=.016, bone=name, **pa); f.canes.append((q, .007)); sd += 3
    for at, way, r, name in ((el, wr - el, .0205, "Forearm"), (kn, an_ - kn, .0265, "Calf"), (wr, wr - el, .0150, "Hand"), (an_, an_ - kn, .0200, "Foot")):          # wound with fibre
        X, Y, Z = fd.along((0, 0, 0), way, (0, 0, 1)); t = np.linspace(0, 1, 30); th = t * 6.283 * 3.2; q = at + X * ((t - .5) * r * 1.9)[:, None] + (Y * np.cos(th)[:, None] + Z * np.sin(th)[:, None]) * (r * (1.02 + .05 * np.sin(5 * th)))[:, None]; f.line(q, .0030, k=.003, bone=side + name, **pa); f.canes.append((q, .003))


FACE = ((.078, -.016, .050, .058, .062), (.014, -.002, .0465, .068, .0555), (-.055, .008, .0385, .036, .0410))          # skull, face, jaw: height, how far forward, half width, height and depth


def deep(x, y): return max(c + d * np.sqrt(max(1 - (x / w) ** 2 - ((y - h) / t) ** 2, 0)) for h, c, w, t, d in FACE)          # how far forward the face is


def head(f, b):
    """A lantern: thin ribs run from the knot over the skull, and the skin sags between them. One crooked stick over its left eye is the only thing about it that can frown."""
    F = frame(b); T = F.turn; pa = dict(bone="Head", part="paper"); jw = dict(bone="Head+jaw", part="paper"); D = lambda x, y, z=0.0: F(x, y, deep(x, y) + z); H, C, wide, tall, deep_ = FACE[0]; S = lambda x, z: F(x, H - .0025 + tall * np.sqrt(max(1 - (x / wide) ** 2 - ((z - C) / deep_) ** 2, 0)), z)  # noqa: E731
    for (h, c, w, t, d), kw in zip(FACE, (pa, pa, jw)): f.egg(F(0, h, c), (w, t, d), k=.020, turn=T(), **kw)
    tie = np.array([F(0, .072, -.066), F(.002, .066, -.084), F(.005, .056, -.103)]); f.line(tie, [.026, .0125, .0130], k=.012, **pa); t = np.linspace(0, 6.283 * 3, 26); X, Y, Z = fd.along((0, 0, 0), tie[2] - tie[1], (1, 0, 0)); q = tie[1] + X * (.0024 * t / 3 - .004)[:, None] + (Y * np.cos(t)[:, None] + Z * np.sin(t)[:, None]) * .0140; f.line(q, .0026, k=.003, **pa); f.canes.append((q, .0026))
    for a in np.linspace(0, 6.283, 12)[:-1]:          # folds that run into the knot
        r = np.array([.019, .027, .037, .047]) * (1 + .15 * np.sin(a * 5)); p = f.meet(np.array([F(np.cos(a) * x + .002 * np.sin(x * 200), .068 + np.sin(a) * x, -.150) for x in r]), F.way(0, 0, 1), .16); f.line(np.vstack([tie[1] + (p[0] - tie[1]) * .45, p]), [.0040, .0044, .0032, .0022, .0010], k=.007, **pa)
    poke = [([D(.004, .060, .003), D(.019, .069, .004), D(.036, .084, .003), F(.052, .097, .004), F(.066, .114, -.018)], .0056, .0038, pa), ([D(-.025, .008, .001), D(-.037, .002, .002), F(-.048, -.008, .008), F(-.057, -.022, -.016)], .0042, .0034, pa)]          # two broken sticks have come through the skin
    ribs = [([S(.000, .030), D(-.004, .100), D(-.002, .076), D(.002, .046), D(.000, .018), D(-.001, .000)], .0038, .0056, pa), ([S(.007, -.060), S(.015, -.030), S(.019, .004), S(.021, .024), D(.021, .104), D(.014, .086)], .0046, .0032, pa), ([S(-.007, -.060), S(-.018, -.030), S(-.025, .002), S(-.029, .018), D(-.037, .100), F(-.0485, .076, .006), F(-.0480, .044, .002)], .0046, .0036, pa)]
    ribs += [([S(s * .030, -.046), F(s * .0485, .088, -.016), F(s * .046, .030, -.004), F(s * .040, -.030, -.012), F(s * .024, -.068, -.030)], .0042, .0040, pa) for s in (1, -1)] + [([F(.044, .010, .004), F(.041, -.040, .000), F(.027, -.076, .022), D(0, -.082), F(-.027, -.078, .022), F(-.041, -.040, .000), F(-.044, .010, .004)], .0045, .0045, jw)]

    def lay(q, r):
        """Onto the skin from outside, and a third of its thickness into it."""
        p = F.seen(q); m = np.stack([0 * p[:, 0], np.clip(p[:, 1], -.045, .072), 0 * p[:, 0] - .010], 1); o = p - m; o /= np.linalg.norm(o, axis=1, keepdims=True); d = np.array([F.way(*-x) for x in o]); return f.meet(np.array([F(*x) for x in m + o * .105]), d, .125) + d * (np.asarray(r) * .35)[:, None]
    for i, (p, r0, r1, kw) in enumerate(poke + ribs): q, r = cover.branch(p, r0, r1, 90 + i, 16, .012, .3); q = q if i < len(poke) else lay(q, r); f.line(q, r, k=.010, **kw); f.canes.append((q, r0))
    f.egg(D(0, .001, -.001), (.0062, .0085, .0050), k=.008, turn=T(), **pa)

    def on(x, y, out=0.0): x, y = np.broadcast_arrays(np.asarray(x, float), y); return f.meet(np.array([F(a, b_, .10) for a, b_ in zip(x.ravel(), y.ravel())]), F.way(0, 0, -1), .14) + F.way(0, 0, 1) * np.broadcast_to(out, x.shape).reshape(-1, 1)
    g = np.random.default_rng(4); burns, line = [], smile(); up, low = on(line[:, 0], line[:, 1] + .0050 + .0012 * np.sin(line[:, 0] * 300), .0008), on(line[:, 0], line[:, 1] - .0058 + .0010 * np.sin(line[:, 0] * 260 + 1), .0004); mouth = on(line[:, 0], line[:, 1])
    for (x, y, _), (w, h, lean) in zip(EYES, HOLES):          # burnt from inside: not round, and the edge curls out
        L = np.radians(lean); t = np.linspace(0, 6.283, 25); wave = 1 + .10 * np.sin(2 * t + g.uniform(0, 6)) + .08 * np.sin(5 * t + g.uniform(0, 6)); u, v = np.cos(t) * w * wave * 1.05, np.sin(t) * h * wave * 1.05; X, Y = x + u * np.cos(L) - v * np.sin(L), y + u * np.sin(L) + v * np.cos(L); burns.append((on(X, Y, .0006 + .0014 * np.abs(np.sin(1.5 * t + x * 90))), on(x, y)[0], T(0, np.degrees(np.arctan2(x, .062)), lean), (w, h), [(on(x + np.cos(q) * w * .86, y + np.sin(q) * h * .86)[0], np.degrees(q)) for q in g.uniform(0, 6.283, 4)]))
    for ring, *_ in burns: f.line(ring, .0021, k=.006, **pa)
    f.line(up, .0021, k=.006, **pa); f.line(low, .0023, k=.006, **jw); cut = dict(op=fd.CUT, part="inside", bone="Head")
    for (h, c, w, t, d), th in zip(FACE, (.0065, .0065, .0070)): f.egg(F(0, h, c), (w - th, t - th, d - th), k=.010, turn=T(), **cut)
    for _, c, turn, (w, h), nicks in burns:
        f.egg(c, (w, h, .021), k=.0025, turn=turn, **cut)
        for q, a in nicks: f.egg(q, (.0048, .0040, .016), k=.002, turn=T(0, 0, a), **cut)
    for c, w in zip(mouth, np.interp(np.arange(len(line)), [0, 2, 6, 9, 12], [.0014, .0032, .0040, .0036, .0014])): f.egg(c, (.0060, w * g.uniform(.8, 1.2), .022), k=.002, turn=T(), **cut)
    f.mouth = mouth


def smile(): x = np.linspace(-.027, .039, 13); return np.stack([x, -.042 + .10 * x + 5.0 * np.clip(x, -1, .012) ** 2 * (x < 0) + 26.0 * np.clip(x - .012, 0, 1) ** 2 - .0012 * np.sin(x * 190)], 1)          # a long tear, up into its left cheek


# ---------------------------------------------------------------- surface
def scales(f, p, own):
    """The net of the old skin: broad plates in front, small diamonds everywhere else. Height, line, number."""
    q = f.local(p, own); wide = hide.scales(p[:, [1, 0, 2]] * [1, .5, .5], .0155, .030, 4, .4, .25); k = p * 1.0; small = hide.scales(np.stack([k[:, 1] + k[:, 0] * .8 + k[:, 2] * .8, k[:, 1] - k[:, 0] * .8 - k[:, 2] * .8, q[:, 0] * 0], 1), .0098, .0098, 7, .3, .30); return wide, small


def relief(f, p, M, own, fine):
    b = f.body; inner = M[:, 1]; d = f.net.query(p)[0]; cane = np.exp(-(d / .0085) ** 2); sag = step(.008, .030, d); pull = soft(p * [1, .35, 1], 46, 3, seed=5); wrinkle = noise.ridged(p * [.5, 1.6, .5], 60, 2, seed=8); front = front_of(b, p); wide, small = scales(f, p, own); line = wide[1] * front + small[1] * (1 - front); lift = wide[0] * front + small[0] * (1 - front); h = (1 - inner) * (.0016 * pull * sag - .0010 * wrinkle * sag * (.4 + .6 * soft(p, 11, 2, seed=2)) + .0003 * (lift - .5)) + inner * .0007 * pull
    if fine: h = h - (1 - inner) * .00022 * line + .00016 * soft(p, 260, 2, seed=6) - (1 - inner) * .00022 * cane * noise.ridged(p * [1, .2, 1], 260, 2, seed=9)
    return h, dict(cane=cane, sag=sag, pull=pull, line=line, ids=wide[2] * front + small[2] * (1 - front), inner=inner, wrinkle=wrinkle)


def front_of(b, p): z = p[:, 2] - np.interp(p[:, 1], [b["Pelvis"][1], b["Neck"][1], b["Head"][1]], [b["Pelvis"][2], b["Neck"][2], b["Head"][2]]); return step(.010, .040, z) * step(.115, .070, np.abs(p[:, 0])) * step(b["Pelvis"][1] - .07, b["Pelvis"][1], p[:, 1]) * step(b["Head"][1] + .01, b["Neck"][1] + .02, p[:, 1])


def burnt(f, p):
    """How near an edge of a hole is: 1 at the edge, going out over a finger's width."""
    F = frame(f.body); q = F.seen(p); out = np.zeros(len(p)); wave = 1 + .35 * soft(p, 120, 2, seed=14)
    for (x, y, _), (w, h, lean) in zip(EYES, HOLES): L = np.radians(lean); u, v = q[:, 0] - x, q[:, 1] - y; a, c = u * np.cos(L) + v * np.sin(L), v * np.cos(L) - u * np.sin(L); e = np.sqrt((a / w) ** 2 + (c / h) ** 2); out = np.maximum(out, step(1.75, 1.0, e * wave) * (q[:, 2] > .0))
    line = smile(); y = np.interp(q[:, 0], *line.T); out = np.maximum(out, step(.019, .004, np.abs(q[:, 1] - y) * wave) * step(.050, .034, np.abs(q[:, 0] - .002)) * (q[:, 2] > .01) * .8)
    for c, T, w, h in f.tears: k = (p - c) @ T.T; e = np.sqrt((k[:, 1] / h) ** 2 + (k[:, 2] / w) ** 2); out = np.maximum(out, step(1.55, 1.0, e * wave) * (np.abs(k[:, 0]) < .05) * .65)
    return out


def shine(b, p, n, inside):
    """What the five lights throw on the skin at p: from outside it glows through, inside the side that looks at the light is bright."""
    out = np.zeros((len(p), 3))
    for (name, _, _, c, r), at in zip(LIGHTS, places(b)): d = at - p; l = np.linalg.norm(d, axis=1) + 1e-6; look = np.clip((n * d).sum(1) / l, 0, 1); fall = (r / .024) ** 1.4 / (1 + (l / .052) ** 2.3); out += np.array(c) * (fall * np.where(inside > .5, .20 + .80 * look, 1.0))[:, None]
    return out


def paint(k):
    p, b, f = k.p, k.body, k.field; mid, fine = soft(p, 24, 3, seed=21), soft(p, 170, 2, seed=22); inner, cane, line = k.inner, k.cane * (1 - k.inner), k.line * (1 - k.inner); char = burnt(f, p); thin = np.clip(1 - 1.1 * cane, 0, 1); old = step(-.3, .7, soft(p, 7, 3, seed=23) + .4 * mid)
    c = np.array((.330, .235, .140)) * (1 + .18 * mid + .10 * fine + .26 * (k.ids - .5))[:, None]; c = over(c, (.170, .100, .052), old * .60); c = over(c, (.520, .440, .310), step(.25, .85, k.pull) * .40); c = over(c, (.080, .048, .026), line * .60); c = over(c, (.070, .044, .027), step(.35, .95, cane + .25 * mid) * .85); worn = step(.80, .97, cane + .22 * soft(p, 60, 2, seed=26)); c = over(c, (.150, .120, .092), worn * .8); c = over(c, (.070, .045, .028), step(.60, .20, k.ao) * .55)
    c = noise.mix(c, np.array((.210, .140, .078)) * (1 + .3 * mid)[:, None], inner[:, None]); c = over(c, (.120, .062, .030), step(.05, .55, char)); c = over(c, (.014, .011, .010), step(.45, .90, char + .15 * fine))
    lit = shine(b, p, k.n, inner); through = (.35 + .65 * thin) * (1 - .55 * line) * (.78 + .30 * k.ids) * (1 - .35 * old) * (1 + .25 * k.pull); glow = lit * ((1 - inner) * through * .95 + inner * (.80 * (1 - .75 * k.cane)))[:, None] * np.array([1.0, .80, .55]); ember = np.exp(-((char - .72) / .10) ** 2) * step(-.1, .5, soft(p, 90, 2, seed=30)) * .10; glow = glow * (1 - step(.45, .9, char))[:, None] + ember[:, None] * np.array([1.0, .28, .06]); glow = glow / (1 + glow.max(1, keepdims=True) * .45)
    dust = np.clip(step(.35, .95, k.N[:, 1] + .3 * mid), 0, 1) * (1 - inner) * .45; c = over(c, (.400, .330, .240), dust); rough = np.clip(.62 + .12 * fine + .15 * old - .10 * thin + .2 * dust, .3, 1); return {"colour": np.clip(c, .004, 1), "rough": rough, "bare": np.clip(.55 * thin * (1 - inner) + .0, 0, 1), "glow": np.clip(glow, 0, 1)}


# ---------------------------------------------------------------- the lights, and what hangs from it
def pieces(b, f):
    F = frame(b); out = []; r = np.random.default_rng(6)
    for (name, two, _, c, size), at in zip(LIGHTS, places(b)):
        def fire(P, n, a, c=np.array(c), at=at, r=size): k = soft((P - at) / r, 1.6, 3, seed=5); core = np.clip(.80 + .35 * k, 0, 1)[:, None]; return {"colour": np.clip(c * .6, 0, 1) * np.ones((len(P), 1)), "rough": np.full(len(P), .5), "bare": np.full(len(P), .1), "glow": np.clip(noise.mix(c * .85, np.array((1.0, .97, .90)), core * .75), 0, 1)}
        out.append(pt.Piece(name, *pt.ball(at, size, 9, 14), "head", bd.NAMES[two[1]], look=fire, size=.9, tag="light"))
    line = smile(); hair = lambda P, n, a: {"colour": np.tile([.40, .31, .20], (len(P), 1)) * (1 + .3 * soft(P, 300, 2, seed=2))[:, None], "rough": np.full(len(P), .7), "bare": np.full(len(P), .1)}; V, J = [], []  # noqa: E731
    for x in np.sort(r.uniform(-.027, .031, 8)): e = x + r.normal() * .0025; t = np.linspace(0, 1, 5); m = np.array([np.interp(x, line[:, 0], f.mouth[:, i]) for i in range(3)]); q = np.array([m + F.way((e - x) * a, .0066 - .0142 * a, .0012 - .0022 * np.sin(a * 3.1)) for a in t]); v = pt.tube(q, r.uniform(.0006, .0011), 4, cap=False); V.append(v); J.append(np.repeat(t, 4))
    out.append(pt.Piece("threads", *pt.join(V), "head", "Head", jaw=np.concatenate(J), look=hair, size=1.6))          # fibres across the tear: they stretch when it opens
    k = knot(b); t = np.linspace(0, 4, 17); q = np.stack([np.interp(t, np.arange(5), k[:, i]) for i in range(3)], 1); W = np.zeros((17, 81)); j = np.minimum(t.astype(int), 3); W[np.arange(17), np.array(KNOT)[j]] = 1; v, tri, a = pt.tube(q, np.interp(t, [0, .5, 3, 4], [.0125, .0105, .0075, .0030]) * (1 + .14 * np.sin(t * 9)), 7)          # the end of the skin, twisted into a rope
    rope = lambda P, n, a: {"colour": over(np.array((.300, .215, .125)) * (1 + .3 * soft(P, 130, 2, seed=8))[:, None], (.090, .055, .030), step(.1, .8, np.sin(a[:, 2] * 420 + a[:, 1] * 6.283 * 2))), "rough": np.full(len(P), .75), "bare": np.full(len(P), .1)}; out.append(pt.Piece("rope", v, tri, a, "body", W[np.minimum((a[:, 0] * 16 + .5).astype(int), 16)], look=rope, size=.7))  # noqa: E731
    tip = lambda P, n, a: {"colour": noise.mix(np.array((.16, .11, .07)), np.array((.035, .028, .024)), step(.1, .5, a[:, 0])[:, None]), "rough": noise.mix(.6, .35, step(.1, .5, a[:, 0])), "bare": np.full(len(P), .1)}  # noqa: E731
    return out + [pt.Piece(f"claw{s}{i}", *heads.claw(e - w * .006, w, u, .032, r_ * .80, .25), "body", f"{s}Finger{i}2", look=tip, size=.8) for s in f.ends for i, (e, w, u, r_) in f.ends[s].items()]


def shed(C, A, Z, r, over_):
    """A piece of cast-off skin: a net of scales, thin enough to see through in the middle of each, torn at its end and its sides."""
    H, W = A.shape; y, x = np.mgrid[0:H, 0:W]; u, v = (x.ravel() + .5) / W - .5, (y.ravel() + .5) / H; k = r.integers(1, 99); s = np.full(len(u), k * 7.7); bend = .8 * soft(np.stack([u * 2, v * 3, s], 1), 1, 2, seed=k); X, Y = u * 11 + bend, v * 25; gap, ids = noise.cells(np.stack([X + Y, X - Y, s], 1) * .72, 1, k, .26)[1:3]; line = 1 - step(.07, .17, gap); fold = soft(np.stack([u * 7, v * 1.3, s], 1), 1, 3, seed=k + 2); blot = soft(np.stack([u * 3, v * 4, s], 1), 1, 3, seed=k + 3)
    side = .47 - np.abs(u) - .16 * np.abs(soft(np.stack([v * 9, u * 0 + np.sign(u), s], 1), 1, 3, seed=k + 4)) * (.25 + v); end = .985 - v - .30 * np.abs(soft(np.stack([u * 5, u * 0, s], 1), 1, 3, seed=k + 5)); tear = step(.62, .70, soft(np.stack([u * 7, v * 5, s], 1), 1, 2, seed=k + 6) + .25 * v); clear = np.clip(.40 + .10 * blot + .25 * step(.30, 0, v) + .20 * (ids - .5) + .12 * fold, .0, 1) * (ids > .06); a = np.maximum(clear, line * 1.0) * step(0, .012, side) * step(0, .010, end) * (1 - tear)
    c = np.array((.400, .310, .200)) * (1 + .22 * blot + .22 * fold + .16 * (ids - .5))[:, None]; c = over(c, (.170, .110, .062), line * .65); c = over(c, (.110, .066, .036), step(.05, .0, np.minimum(side, end)) * .7); C[:] = np.clip(c, 0, 1).reshape(H, W, 3); A[:] = a.reshape(H, W); Z[:] = np.clip(.5 + .22 * fold + .10 * line, 0, 1).reshape(H, W)


CELLS = (4, 2); STYLES = [dict(tones=((.27, .20, .12), (.38, .30, .20)), draw=shed) for _ in range(8)]


def coat(b, f, v, t, vn):
    """Tatters: under the arms, over the shoulders and the hips, at the knees, and the long end that hangs from the back of the head."""
    r = np.random.default_rng(5); out = []; soft_ = (0, .10, .26, .46)
    def hang(p, n, long, wide, fall, flow=(0, -1.0, 0), lift=.12, light=(.8, .95, 1, 1)): m = len(p); P, uv, N = fur.grow(f, p, n, np.broadcast_to(np.asarray(flow, float), p.shape) + r.normal(size=p.shape) * .10, long, wide, np.full(m, lift), np.full(m, fall), r.integers(0, 8, m), CELLS, int(r.integers(99)), curl=.10, off=.006, thick_end=1.05, twist=.22, calm=.35); out.append(dict(p=P, uv=uv, n=N, root=p, shade=light, soft=soft_))
    for side in ("L ", "R "):
        for a, c, m, long, wide in ((side + "UpperArm", side + "Forearm", 13, (.10, .21), (.050, .075)), (side + "Forearm", side + "Hand", 13, (.07, .19), (.040, .066)), (side + "Thigh", side + "Calf", 9, (.09, .20), (.050, .080)), (side + "Calf", side + "Foot", 6, (.05, .12), (.040, .060))):
            e = b[c] - b[a]; q = b[a] + e * np.sort(r.uniform(.04, .96, m))[:, None]; x = e / np.linalg.norm(e); d = np.array([0, -.9, -.45]) + r.normal(size=(m, 3)) * .22 if "Arm" in a or "arm" in a else np.array([0, -.1, -.6]) + r.normal(size=(m, 3)) * .8; d -= x * (d @ x)[:, None]; d /= np.linalg.norm(d, axis=1, keepdims=True); hang(f.meet(q, d, .12, leave=True) - d * .002, d, r.uniform(*long, m), r.uniform(*wide, m), .55)
    for y, m, turn, long, wide in ((b["Spine2"][1] + .085, 15, (70, 290), (.16, .32), (.065, .095)), (b["Spine2"][1] + .02, 9, (95, 265), (.12, .26), (.060, .090)), (b["Pelvis"][1] + .010, 17, (-180, 180), (.14, .30), (.060, .095)), (b["Spine"][1] + .02, 6, (-150, 150), (.07, .14), (.045, .060)), (b["Neck"][1] - .005, 7, (-150, 150), (.05, .11), (.040, .055))): a = np.linspace(*turn, m, endpoint=turn[1] != 180) + r.uniform(-7, 7, m); p = f.round(np.full(m, y) + r.normal(size=m) * .010, a, axis=(0, b["Spine2"][2] if y > 1.2 else 0)); n = np.stack([np.sin(np.radians(a)), 0 * a, np.cos(np.radians(a))], 1); hang(p - n * .003, n, r.uniform(*long, m), r.uniform(*wide, m), .45)
    k = knot(b); w = np.gradient(k, axis=0); w /= np.linalg.norm(w, axis=1, keepdims=True)          # the end of the skin: rings of tatters, each over the next one
    for i in range(3, -1, -1):
        X, Y, Z = fd.along((0, 0, 0), w[i], (1, 0, 0)); a = np.arange(5) * 1.2566 + i * .6; o = Y * np.cos(a)[:, None] + Z * np.sin(a)[:, None]; p = k[i] + o * (.009 + .003 * i) - w[i] * .012; P, uv, N = fe.row(p, w[i] + o * (.10 + .05 * i) + r.normal(size=(5, 3)) * .05, o, r.uniform(.095, .120, 5) + (.05 if i == 3 else 0), np.full(5, .034 + .006 * i), o * .06, r.integers(0, 8, 5), CELLS, narrow=.7); out.append(dict(p=P, uv=uv, n=N, root=p, bone=(bd.NAMES[KNOT[i]], bd.NAMES[KNOT[min(i + 1, 3)]]), shade=(.8, .95, 1, 1), soft=(0, .02, .05, .10)))
    return out


# ---------------------------------------------------------------- how it moves
def below(q):
    """1 under the tear, 0 above it; beyond its ends the skin still holds together and gives way slowly."""
    line = smile(); side = np.maximum(np.maximum(line[0, 0] - q[:, 0], q[:, 0] - line[-1, 0]), 0); w = .0022 + .6 * side + .35 * np.maximum(.020 - q[:, 2], 0); return step(-w, w, np.interp(q[:, 0], *line.T) - q[:, 1])


def shapes(b, v, now, jaw, tags):
    F = frame(b); a = faces.Face(F, v, now, tags); a.jaw(np.where(tags == "skin", step(.10, .90, jaw) * below(F.seen(v)), jaw), F(0, -.030, -.026), 25)
    for i, ((x, y, _), (w, h, _)) in enumerate(zip(EYES, HOLES)):          # the holes close like mouths
        top, low = (F(x, y + h * 1.12, .046), np.array([.026, .021, .034]) * F.size, F.way(0, -h * 1.02, .001)), (F(x, y - h * 1.12, .046), np.array([.026, .019, .034]) * F.size, F.way(0, h * .85, .001)); d = faces.push(v, [top, low], a.skin); a._put("EyeBlink", i, d); a._put("EyeSquint", i, d * .55); a._put("EyeWide", i, d * -.30)
    a.pair("BrowDown", ((.012, .070, .052), (.022, .016, .04), (-.001, -.012, .002)), ((.066, .096, .000), (.030, .024, .05), (0, .010, 0))); a.pair("BrowOuterUp", ((.052, .092, .016), (.034, .024, .05), (.002, .014, 0))); a.pair("NoseSneer", ((.010, -.002, .056), (.016, .018, .03), (.002, .006, .001))); a.pair("CheekSquint", ((.034, .008, .036), (.022, .020, .04), (0, .006, .002)))
    a.one("AK_03_BrowInnerUp", ((0, .070, .052), (.024, .018, .04), (0, .011, .001)))
    a.pair("MouthSmile", ((.033, -.034, .036), (.022, .022, .04), (.004, .012, 0))); a.pair("MouthFrown", ((.031, -.036, .036), (.022, .022, .04), (.001, -.011, 0))); a.pair("MouthStretch", ((.034, -.038, .034), (.024, .024, .04), (.008, -.001, -.004))); a.pair("MouthUpperUp", ((.014, -.032, .044), (.018, .012, .03), (0, .006, .001))); a.pair("MouthLowerDown", ((.014, -.050, .040), (.018, .012, .03), (0, -.006, 0))); return a.out


def care(b, v):
    q = frame(b).seen(v); w = .7 + 3.0 * np.exp(-(np.linalg.norm((q - [0, .02, .02]) / [.075, .12, .075], axis=1)) ** 4) + 1.4 * np.exp(-(np.linalg.norm((v - b["Spine2"] - [0, -.04, .02]) / [.15, .17, .13], axis=1)) ** 4)
    for s in ("L ", "R "): w += 1.6 * np.exp(-(np.linalg.norm(v - b.at(s + "Hand", .10), axis=1) / .15) ** 4)
    return w


def sheets(b, c, bone): return np.where(np.char.startswith(bone.astype(str), "Head"), "head", "body")


MATERIAL = {"body": "glowk=9 metal=0 flags=char,twoside", "head": "glowk=9 metal=0 flags=char,twoside"}; HAIR = "rough=0.7 metal=0 flags=char,alpha,twoside"; CRUMBS = .002; BIND = {"soft": .012, "rounds": 3, "much": .5}; PATCHES = {"body": 120, "head": 50}
RIG = "# the five lights float: hardly any weight, slow to follow; the end of the skin hangs from the head\n" + "".join(f"chain {n} {p} {q} stiff=0.12 damp=0.10 heavy={-0.05 if i < 2 else 0.05} reach={24 if i < 2 else 45}\n" for i, (n, (p, q), *_) in enumerate(LIGHTS)) + "chain knot " + " ".join(map(str, KNOT)) + " stiff=0.10 damp=0.35 heavy=0.7 reach=55\n"
