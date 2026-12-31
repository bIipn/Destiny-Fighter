"""Marfa: five lights have drifted over the desert for a hundred years, and people have watched them from the road. One dry winter they settled in what the wind had blown against a fence: work shirts, a tarp, a faded bandana, tumbleweed, a few yards of barbed wire. It wound itself round them and stood up. Nobody is in there. It has no face, only tears, every one torn another way, and what looks out of them is light."""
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
import noise
import parts as pt
import weigh
from noise import mix, over, soft, step

ID = "marfa"; PARTS = ("cloth", "inside"); WARM, RED, COLD = (1.0, .37, .055), (1.0, .17, .022), (.11, .44, 1.0)
LIGHTS = (("head", [62, 63], "Head", COLD, .0270), ("crown", [64, 65], "Head", (.26, .62, 1.0), .0150), ("throat", [60, 61], "Neck", (1.0, .58, .22), .0150), ("chest", [55, 57], "Spine2", WARM, .0440), ("belly", [58, 59], "Spine1", RED, .0300))      # name, bones, what it hangs in, colour, size
END = [66, 67, 68, 69]          # a long loose end of cloth that streams from the back of the head
WIND = np.array([-.34, .30, -.89])          # she carries her own wind: everything loose on her lifts and streams this way
TRAIL = np.array([-.34, -.26, -.89])          # but cloth is heavier than twigs: it trails, and sinks a little


def bones():
    b = bd.Body(clav=(.050, 1.430, -.014), shoulder=.122, upper=.330, fore=.360, thigh=(.070, 0, 0), leg=.440, calf=.425, neck=(0, .150, .050), head=(0, .050, .050), spine=(.110, .145, .145), hand=1.20, foot=1.20, fingers=1.42)
    F = frame(b); b.face(eye=F(.0275, .045, .044), lip=F(0, -.052, .050), cheek=F(.044, -.012, .036), brow=F(.032, .080, .046), nose=F(0, .010, .056))
    for (name, two, home, _, _), p in zip(LIGHTS, places(b)): b.loose(two, [p + (0, {"chest": .062, "belly": .055}.get(name, .034), 0), p], home)
    b.loose(END, end(b)[:4], "Head"); return b


def frame(b): return heads.Frame(b["Head"] + (0, .058, .012), nod=5, size=1.16)


def end(b): F = frame(b); return np.array([F(-.010, .070, -.062), F(-.026, .092, -.118), F(-.046, .108, -.178), F(-.070, .112, -.240), F(-.096, .104, -.300)])


def places(b): F = frame(b); return np.array([F(.004, .026, -.002), F(-.016, .094, -.030), b["Neck"] + (.004, .004, .010), b["Spine2"] + (.010, -.032, .012), b["Spine1"] + (-.010, -.034, .008)])


# ---------------------------------------------------------------- shape
HEAD = (((.002, .036, -.008), (.055, .072, .060), -12, ""), ((-.022, .068, -.046), (.045, .043, .046), 18, ""), ((.030, .064, -.022), (.034, .038, .044), -20, ""), ((.010, -.030, .004), (.039, .040, .043), 10, "+jaw"))          # lumps of a bundle: middle, half sizes, lean, what moves it
RIPS = ((-64, .100, 52, -.014, .046), (22, -.030, 74, -.056, .013), (-120, .068, -58, -.040, .032), (132, .092, 214, .010, .038), (64, .094, 122, .012, .033), (-6, .112, 40, .078, .011))          # tears in the head: from one angle (0 in front, + to its left) and height to another, and how wide they gape
TEARS = ((-58, .070, 34, -.062, .068, "Spine2"), (-28, -.096, 52, -.158, .036, "Spine1"), (-92, -.016, -46, -.108, .026, "Spine2"), (30, .056, 74, .012, .015, "Spine2"), (-44, -.196, 34, -.172, .019, "Spine1"), (6, -.352, 56, -.392, .015, "Pelvis"), (138, .060, 216, -.034, .050, "Spine2"), (158, -.092, 228, -.146, .021, "Spine1"), (68, .050, 128, -.090, .050, "Spine2"), (-140, .052, -86, -.098, .046, "Spine2"), (164, -.206, 206, -.240, .014, "Spine"), (62, -.128, 120, -.182, .028, "Spine1"), (-124, -.160, -64, -.132, .025, "Spine1"))          # the same in the body; heights from the chest bone
BANDS = ((-160, .092, 196, -.004, .027), (-196, -.050, 176, -.070, .020), (-170, -.156, 200, -.236, .026), (-184, -.268, 180, -.312, .036))          # strips of cloth wound over it


def trail(a0, h0, a1, h1, n, seed, wave=.10): t = np.linspace(0, 1, n); return t, a0 + (a1 - a0) * t, h0 + (h1 - h0) * t + abs(h1 - h0 + .04) * wave * soft(np.stack([t * 3.1, 0 * t + seed * 1.7, 0 * t], 1), 1, 2, seed=seed)


def rip(f, p, n, gape, bone, seed):
    """An uneven tear along a line on the skin: it ends in points, and its edges curl out."""
    t = np.linspace(0, 1, len(p)); w = gape / 2 * np.sin(np.pi * np.clip(t, .015, .985)) ** .75 * (1 + .42 * soft(np.stack([t * 6, 0 * t + seed, 0 * t], 1), 1, 2, seed=seed)); e = np.gradient(p, axis=0); s = np.cross(n, e); s /= np.linalg.norm(s, axis=1, keepdims=True) + 1e-9
    for q in (1, -1): f.line(p + s * (w * 1.10)[:, None] * q + n * (.0010 + .0030 * np.abs(np.sin(t * 5 + seed + q)))[:, None], .0014 + .0014 * np.sin(np.pi * t), k=.007, bone=bone, part="cloth")
    f.rips.append((p, n, s, w, bone))


def sculpt(b):
    f = fd.Field(PARTS); f.canes, f.rips = [], []; pa = dict(part="cloth"); pe, sp, s1, s2, ne, he = (b[n] for n in ("Pelvis", "Spine", "Spine1", "Spine2", "Neck", "Head")); wide = dict(flat=(1, .80), side=(1, 0, 0), **pa); F = frame(b); T = F.turn
    f.cone(pe - (0, .05, 0), pe + (0, .01, 0), .066, .086, k=.02, bone="Pelvis", **wide); f.cone(pe + (0, .01, 0), sp + (0, .05, 0), .086, .050, k=.02, bone="Spine", **wide); f.cone(sp + (0, .05, 0), s1 + (0, .04, 0), .050, .073, k=.02, bone="Spine", **wide); f.cone(s1 + (0, .04, 0), s2 + (0, .01, 0), .073, .109, k=.02, bone="Spine1", **wide); f.cone(s2 + (0, .01, 0), s2 + (0, .075, .002), .109, .096, k=.02, bone="Spine2", **wide); f.cone(s2 + (0, .075, .002), ne, .094, .036, k=.02, bone="Spine2", **wide); f.cone(ne, he + (0, .03, .004), .0275, .0290, k=.02, bone="Neck", **pa)
    for side in ("L ", "R "): limbs(f, b, side)
    f.ends = {s: an.hand(f, b, s, thick=.0076, palm=.0155, tip=.034, part="cloth", dry=.7, knuckle=1.42, k=.005) for s in ("L ", "R ")}; f.toes = {s: an.foot(f, b, s, wide=.030, high=.028, toes=(1, .70, 1.05), toe=.0105, reach=.096, part="cloth", dry=.4, splay=1.60, heel=.9) for s in ("L ", "R ")}
    for c, r, lean, jaw in HEAD: f.egg(F(*c), r, k=.022, turn=T(0, 0, lean), bone="Head" + jaw, **pa)
    t = np.linspace(0, 1, 26)          # a scarf wound twice round the neck, thicker where it is tied
    for i, (h, out, r) in enumerate(((.004, .010, .0125), (.026, .006, .0105), (.043, .002, .0085))): a = t * 6.283 + i * 2; f.line(ne + (0, h, .004 + h * .25) + np.stack([np.sin(a) * (.036 + out), .010 * np.sin(a + i * 1.9) + .004 * np.sin(3 * a), np.cos(a) * (.034 + out)], 1), r * (1 + .28 * np.sin(a * 1.0 + i) + .12 * np.sin(4 * a)), k=.006, bone="Neck", **pa)
    f.freeze(); jobs = []
    for i, (a0, h0, a1, h1, w, bone) in enumerate(TEARS): _, a, h = trail(a0, h0, a1, h1, 22, i); p = f.round(s2[1] + h, a, axis=(0, 0)); jobs.append((p, np.stack([np.sin(np.radians(a)), 0 * a, np.cos(np.radians(a))], 1), w, bone, i))
    for i, (a0, h0, a1, h1, w) in enumerate(RIPS): _, a, h = trail(a0, h0, a1, h1, 18, 20 + i); jobs.append((*on_head(f, F, a, h), w, "Head" if i != 1 else "Head+jaw", 20 + i))
    f.wraps = [wrap(f, s2[1], *q, seed=40 + i) for i, q in enumerate(BANDS)] + [wrap_head(f, F, *q, seed=60 + i) for i, q in enumerate(((-170, .104, 150, .072, .020), (-150, -.026, 170, .012, .022), (-190, -.066, 170, -.046, .018)))]
    for q in jobs: rip(f, *q)
    cut = dict(op=fd.CUT, part="inside", k=.006); f.cone(pe - (0, .02, 0), sp + (0, .05, 0), .060, .043, bone="Spine", flat=(1, .76), side=(1, 0, 0), **cut); f.cone(sp + (0, .05, 0), s1 + (0, .04, 0), .043, .066, bone="Spine", flat=(1, .77), side=(1, 0, 0), **cut); f.cone(s1 + (0, .04, 0), s2 + (0, .01, 0), .066, .102, bone="Spine1", flat=(1, .77), side=(1, 0, 0), **cut); f.cone(s2 + (0, .01, 0), s2 + (0, .07, .002), .102, .087, bone="Spine2", flat=(1, .77), side=(1, 0, 0), **cut); f.cone(s2 + (0, .07, .002), ne - (0, .012, 0), .078, .0270, bone="Neck", flat=(1, .8), side=(1, 0, 0), **cut); f.cone(ne - (0, .012, 0), ne + (0, .045, .012), .0230, .0200, bone="Neck", **cut)
    for c, r, lean, _ in HEAD: f.egg(F(*c), np.array(r) - .0070, k=.010, turn=T(0, 0, lean), op=fd.CUT, part="inside", bone="Head")
    for p, n, s, w, bone in f.rips: f.line(p, w, k=.0022, op=fd.CUT, part="inside", bone=bone)
    f.net = cKDTree(np.concatenate([np.column_stack([np.interp(np.linspace(0, 1, 160), np.linspace(0, 1, len(p)), p[:, i]) for i in range(3)]) for p, _ in f.canes])); q = [np.column_stack([np.interp(np.linspace(0, 1, 90), np.linspace(0, 1, len(p)), x) for x in (*p.T, w)]) for p, _, _, w, _ in f.rips]; f.torn = np.concatenate(q); f.near_rip = cKDTree(f.torn[:, :3]); f.body = b; return f


def on_head(f, F, a, h, gap=0.0):
    """Places on the head by angle and height, and the way out of the skin there."""
    a = np.radians(np.asarray(a, float)); h = np.asarray(h, float); out = np.stack([F.way(np.sin(x), 0, np.cos(x)) for x in a]); mid = np.stack([F(-.006 * (y > .05), y, -.010) for y in h]); return f.meet(mid, out, .14, leave=True) + out * gap, out


def grid(turns, heights, wide, seed, put):
    """A strip of cloth laid round something: rows along it, four points across, its edges uneven, a little slack."""
    t = np.linspace(0, 1, len(turns)); k = np.stack([t * 9, 0 * t + seed, 0 * t], 1); up, low = 1 + .30 * soft(k, 1, 2, seed=seed), 1 + .30 * soft(k + 9, 1, 2, seed=seed); shrink = np.minimum(1, .35 + 5 * np.minimum(t, 1 - t)); rows = []
    for u, r in ((-1, low), (-.36, 1), (.36, 1), (1, up)): rows.append(put(turns, heights + u * r * wide / 2 * shrink, .0034 + .0016 * (1 - u * u) + .0022 * np.abs(soft(k * 1.7 + u * 3, 1, 2, seed=seed + 1))))
    return np.stack(rows, 1)


def wrap(f, y0, a0, h0, a1, h1, wide, seed): _, a, h = trail(a0, h0, a1, h1, 34, seed, .5); return grid(a, y0 + h, wide, seed, lambda x, y, g: f.round(y, x, g[:, None], axis=(0, 0)))


def wrap_head(f, F, a0, h0, a1, h1, wide, seed): _, a, h = trail(a0, h0, a1, h1, 24, seed, .3); return grid(a, h, wide, seed, lambda x, y, g: on_head(f, F, x, np.clip(y, -.068, .122), g[:, None])[0])


def limbs(f, b, side):
    """Two or three sticks and the cloth wound round them, tied off at the joints."""
    s = 1 if side == "L " else -1; sh, el, wr, hi, kn, an_ = (b[side + n] for n in ("UpperArm", "Forearm", "Hand", "Thigh", "Calf", "Foot")); pa = dict(part="cloth"); sd = 5 if s > 0 else 25; f.cone((s * .045, b["Spine2"][1] + .030, 0), sh, .040, .026, k=.025, bone=side + "Clavicle", **pa); f.egg(sh, (.030, .029, .029), k=.018, bone=side + "UpperArm", **pa); f.cone(b["Pelvis"] - (0, .02, 0), hi - (0, .01, 0), .058, .046, k=.025, bone="Pelvis", **pa)
    for a, c, bone, ra, rm, rc, knob, off in ((sh, el, "UpperArm", .0235, .0150, .0155, .0215, .0175), (el, wr, "Forearm", .0185, .0135, .0105, .0165, .0155), (hi, kn, "Thigh", .0410, .0250, .0200, .0265, .0285), (kn, an_, "Calf", .0225, .0160, .0130, .0205, .0195)):
        m = a * .45 + c * .55; name = side + bone; f.cone(a, m, ra, rm, k=.014, bone=name, **pa); f.cone(m, c, rm, rc, k=.014, bone=name, **pa); f.egg(c, knob, k=.012, bone=name, **pa); X, Y, Z = fd.along(a, c, (0, 0, 1)); L = np.linalg.norm(c - a)
        for j, turn in enumerate((20, 150, 265) if bone == "Thigh" else (15, 190)):
            t = np.linspace(0, 1, 7); th = np.radians(turn * s + 40 * (t - .5) * s); wide = off * np.interp(t, [0, .3, .7, 1], [1.05, 1.15, .95, .70]); p = a + X * (L * t)[:, None] + Y * (np.cos(th) * wide)[:, None] + Z * (np.sin(th) * wide)[:, None]; q, r = cover.branch(p, .0072 if bone != "Thigh" else .0090, .0060, sd, 14, .010, .35); f.line(q, r, k=.020, bone=name, **pa); f.canes.append((q, .007)); sd += 3
    for at, way, r, name in ((el, wr - el, .0205, "Forearm"), (kn, an_ - kn, .0265, "Calf"), (wr, wr - el, .0150, "Hand"), (an_, an_ - kn, .0200, "Foot")):          # tied off with twine
        X, Y, Z = fd.along((0, 0, 0), way, (0, 0, 1)); t = np.linspace(0, 1, 30); th = t * 6.283 * 3.2; q = at + X * ((t - .5) * r * 1.6)[:, None] + (Y * np.cos(th)[:, None] + Z * np.sin(th)[:, None]) * (r * (1.02 + .05 * np.sin(5 * th)))[:, None]; f.line(q, .0030, k=.003, bone=side + name, **pa); f.canes.append((q, .003))


# ---------------------------------------------------------------- surface
FABRICS = np.array([(.250, .222, .176), (.150, .146, .104), (.098, .132, .176), (.235, .078, .056), (.330, .304, .252)])          # cotton, tarp, work shirt, bandana, sheet: all of them years in the sun
SHARE = np.array([.32, .55, .76, .88, 1.0])


def wound(f, p, own):
    """How the cloth is wound at p: how high it lies (0 to 1, each turn over the next), how near to the edge of a turn, which strip it is, the way along it."""
    b = f.body; name = np.array([(n or "Pelvis").split("+")[0] for n in f.bone])[own]; q = np.empty_like(p); pitch, starts, off = np.full(len(p), .120), np.full(len(p), 5.0), np.zeros(len(p)); y = p[:, 1]; q[:, 0], q[:, 1], q[:, 2] = y, p[:, 2], p[:, 0]
    for i, n in enumerate(np.unique(name)):
        k = name == n
        if n == "Head": F = frame(b); s = F.seen(p[k]); q[k] = s[:, [1, 2, 0]] * F.size; pitch[k] = .080; starts[k] = 4; off[k] = 5
        elif n == "Neck": pitch[k] = .020; starts[k] = 2; off[k] = 9
        elif n[:2] in ("L ", "R ") and "Clavicle" not in n:
            j = bd.B[n]; q[k] = (p[k] - b.P[j]) @ b.R[j]; small = any(x in n for x in ("Finger", "Toe")); pitch[k] = .015 if small else .030 if "Hand" in n or "Foot" in n else .105; starts[k] = 1 if small else 2 if "Hand" in n or "Foot" in n else 4; off[k] = 13 + 7.3 * i
    a = np.arctan2(q[:, 2], q[:, 1]) / 6.28319; u = q[:, 0] / pitch + a * starts + .85 * soft(p, 9, 2, seed=31) + .12 * soft(p, 60, 2, seed=32); i = np.floor(u); r = u - i; num = np.modf(np.abs(np.sin((i + off * 3.7) * 12.9898) * 43758.5453))[0]; way = np.stack([-starts * pitch / .4, np.cos(a * 6.283), np.sin(a * 6.283)], 1); return 1 - r, np.minimum(r, 1 - r) * pitch, num, q, a, way


def relief(f, p, M, own, fine):
    inner = M[:, 1]; high, edge, num, q, a, _ = wound(f, p, own); cane = np.exp(-(f.net.query(p)[0] / .0085) ** 2); pull = soft(np.stack([q[:, 0] * 1.6, q[:, 1] * .7, q[:, 2] * .7], 1), 46, 3, seed=5); crease = noise.ridged(np.stack([q[:, 0] * 2.2, q[:, 1] * .55, q[:, 2] * .55], 1), 48, 2, seed=8); d, i = f.near_rip.query(p); e = d / np.maximum(f.torn[i, 3], .003)
    h = (1 - inner) * (.0046 * (high - .5) + .0018 * pull + .0011 * (crease - .4) + .0022 * soft(p, 11, 2, seed=2)) + inner * .0012 * pull
    if fine: h = h - (1 - inner) * .0012 * step(.0022, 0, edge) + .00020 * soft(p, 300, 2, seed=6) + (1 - inner) * .00022 * np.sin(q[:, 0] * 2600)
    return h, dict(cane=cane, pull=pull, crease=crease, edge=edge, num=num, high=high, inner=inner, rip=e, along=q[:, 0])


def shine(b, p, n, inside):
    """What the five lights throw on the cloth at p: the inside sees them, the outside gets what comes through."""
    out = np.zeros((len(p), 3))
    for (_, _, _, c, r), at in zip(LIGHTS, places(b)): d = at - p; l = np.linalg.norm(d, axis=1) + 1e-6; look = np.clip((n * d).sum(1) / l, 0, 1); fall = (r / .030) ** 1.5 / (1 + (l / .084) ** 3.6); out += np.array(c) * (fall * np.where(inside > .5, .30 + .70 * look, 1.0))[:, None]
    return out


def lamp(x): return np.clip(x, 0, 1) ** (1 / 2.2)          # light as a picture stores it


def shining(x):
    """The same for light she gives off, 1 being fifty-seven times white paper. Kept bright in the picture and made strong by only a small GLOW: on the console a faint picture would take on the dark colour of the cloth."""
    x = np.asarray(x, float) * (57 / GLOW); return lamp(x / (1 + x.max(-1, keepdims=True) ** 4) ** .25)


def fabric(num): return FABRICS[np.searchsorted(SHARE, np.clip(num, 0, .999))]


def twigs_shadow(p): return step(.70, .93, np.maximum(noise.ridged(p * [1, .55, 1], 17, 2, seed=44), noise.ridged(p * [.6, 1, .9], 27, 2, seed=45) - .06))          # the tumbleweed inside, as a lampshade shows it


def paint(k):
    p, b = k.p, k.body; mid, fine = soft(p, 24, 3, seed=21), soft(p, 170, 2, seed=22); inner = k.inner; old = step(-.4, .8, soft(p, 7, 3, seed=23) + .4 * mid); seam = step(.0030, .0004, k.edge) * (1 - inner)
    c = fabric(k.num) * (1 + .13 * mid + .09 * fine + .10 * k.pull)[:, None]; c = over(c, (.135, .108, .078), old * .60); c = over(c, (.400, .372, .315), step(.45, .95, k.crease) * .25); c = over(c, (.095, .070, .048), seam * .85); c = over(c, (.120, .088, .060), step(.72, .30, k.ao) * .70); stain = step(.42, .60, soft(p, 15, 3, seed=27)); c = over(c, (.155, .098, .060), stain * .50)
    c = mix(c, np.array((.300, .190, .100)) * (1 + .3 * mid)[:, None], inner[:, None]); singe = step(2.3, 1.05, k.rip + .35 * mid) * (1 - inner); c = over(c, (.055, .038, .028), singe * .80)
    # light: the inside is lit, the cloth lets some of it through, and it leaks out between the turns, along the arms and legs too
    lit = shine(b, p, k.n, inner); web = twigs_shadow(p); thin = step(-.45, .75, k.pull + .5 * mid + .5 * (k.high - .5)); through = (.006 + .058 * thin ** 1.8) * (1 - .90 * web) * (1 - .35 * old); spill = np.exp(-np.maximum(k.rip - 1, 0) * 1.7) * .11; leak = step(.0026, .0006, k.edge) * step(.05, .45, soft(p, 19, 2, seed=48)) * .22
    glow = lit * (inner * (.34 * (1 - .55 * web)) + (1 - inner) * (through + spill + leak))[:, None]; far = limb_glow(b, p) * (leak * (1 - inner))[:, None]; glow = glow + far
    dust = np.clip(step(.35, .95, k.N[:, 1] + .3 * mid), 0, 1) * (1 - inner) * .40; c = over(c, (.300, .258, .198), dust); rough = np.clip(.80 + .10 * fine + .1 * dust, .3, 1); return {"colour": np.clip(c, .004, 1), "rough": rough, "bare": np.zeros(len(p)), "glow": shining(glow)}


def limb_glow(b, p):
    """The lights reach out along the arms and legs too, weaker towards the hands and feet."""
    out = np.zeros((len(p), 3))
    for s in ("L ", "R "):
        for chain, c in ((("UpperArm", "Forearm", "Hand", "Finger2"), WARM), (("Thigh", "Calf", "Foot"), RED)):
            j = [b[s + n] for n in chain]; run = 0.0; total = sum(np.linalg.norm(y - x) for x, y in zip(j, j[1:]))
            for x, y in zip(j, j[1:]): e = y - x; L = np.linalg.norm(e); t = np.clip((p - x) @ e / L ** 2, 0, 1); d = np.linalg.norm(p - x - e * t[:, None], axis=1); w = step(.062, .034, d) * (1 - (run + t * L) / total) ** 1.3; out = np.maximum(out, np.array(c) * (w * 1.25)[:, None]); run += L
    return out


# ---------------------------------------------------------------- the lights, and what else is tangled up in it
def bark(P, n, a): k = soft(P, 180, 2, seed=2); return {"colour": np.array((.230, .165, .100)) * (1 + .4 * k)[:, None], "rough": np.full(len(P), .8), "bare": np.zeros(len(P))}


def rust(P, n, a): k = soft(P, 260, 2, seed=5); return {"colour": over(np.tile([.170, .160, .150], (len(P), 1)), (.250, .110, .050), step(-.3, .3, k)), "rough": np.full(len(P), .55), "bare": np.zeros(len(P))}


def twig(p, way, long, r, seed):
    """A dry branch with a few forks."""
    g = np.random.default_rng(seed); way = way / np.linalg.norm(way); q, w = cover.branch([p, p + way * long * .5 + g.normal(size=3) * long * .07, p + way * long + g.normal(size=3) * long * .16], r, r * .35, seed, 8, .22); out = [pt.tube(q, w, 4)]
    for i in (2, 4, 5): d = q[i + 1] - q[i]; d = d / np.linalg.norm(d) + g.normal(size=3) * .62; d /= np.linalg.norm(d); l = long * g.uniform(.28, .46); out.append(pt.tube(np.stack([q[i], q[i] + d * l * .5 + g.normal(size=3) * l * .08, q[i] + d * l + g.normal(size=3) * l * .16]), [w[i] * .75, w[i] * .55, w[i] * .25], 3))
    v, f, a = pt.join(out); return v, f, a[:, :3]


def bramble(c, size, n, seed, way, turn, thick, least=-.1):
    """Half a tumbleweed: thin branches bent round an uneven ball, with forks that stand out. way: the side it lies on; least: how far round it reaches."""
    g = np.random.default_rng(seed); way = np.asarray(way, float) / np.linalg.norm(way); out = []
    while len(out) < n:
        x = g.normal(size=3); x /= np.linalg.norm(x); y = np.cross(x, g.normal(size=3)); y /= np.linalg.norm(y); a = np.linspace(0, np.radians(g.uniform(80, 170)), 9); d = x * np.cos(a)[:, None] + y * np.sin(a)[:, None]
        if (d @ way).mean() < least + .25 or (d @ way).min() < least - .45: continue
        d = d * (g.uniform(.80, 1.08) + .14 * soft(d * 1.7 + seed + len(out), 1, 2, seed=seed))[:, None]; q = c + (d * size) @ turn; V = [pt.tube(q, thick * g.uniform(.7, 1.2) * np.linspace(1, .42, 9), 4)]
        for i in (2, 4, 6, 7): e = q[i + 1] - q[i]; L = np.linalg.norm(e); e = e / L + .75 * (q[i] - c) / np.linalg.norm(q[i] - c) + g.normal(size=3) * .55; e *= L * g.uniform(1.2, 2.4) / np.linalg.norm(e); V.append(pt.tube(np.stack([q[i], q[i] + e * .5 + g.normal(size=3) * L * .12, q[i] + e + g.normal(size=3) * L * .22]), thick * np.array([.55, .42, .18]), 3))
        v, f, a = pt.join(V); out.append((v, f, a[:, :3]))
    return out


def streamer(b, off, wide, part, seed):
    """One long end of cloth that streams from the back of the head: ragged edges, slow folds, in ribbons at its tip. Its weights go from one loose bone to the next."""
    k = end(b); n = 15; t = np.linspace(0, 1, n); s = t * part * 4; p = fd.curve(np.vstack([k[0] - (k[1] - k[0]) * .35, k, k[-1] + (k[-1] - k[-2]) * (1.0, .4, 1.5)]), 60); p = np.column_stack([np.interp(t * part, np.linspace(0, 1, 60), p[:, i]) for i in range(3)]); X, Y, Z = fd.along(k[0], k[-1], (1, 0, 0)); rows = []
    for u in np.linspace(-1, 1, 5): q = np.stack([t * 6 + u * .8, 0 * t + seed, 0 * t], 1); edge = 1 + .34 * soft(q + 5, 1, 2, seed=seed) * abs(u); short = 1 - .16 * (np.sin(u * 7 + seed) ** 2) * t; rows.append(p[0] + (p - p[0]) * short[:, None] + Y * (off * (1 - .5 * t) + u * wide * edge * (1 - .30 * t))[:, None] + Z * (.020 * np.sin(t * 7.5 + seed + u * 1.1) * t ** .7 + .006 * u * u)[:, None])
    v, f, a = pt.sheet(np.stack(rows, 1)); w = np.zeros((len(v), len(bd.NAMES))); j = np.repeat(np.clip(s, 0, 2.999), 5); i = j.astype(int); r = np.arange(len(v)); w[r, np.array(END)[i]] = 1 - (j - i); w[r, np.array(END)[i + 1]] += j - i; root = np.repeat(step(.10, .0, t), 5); w *= (1 - root)[:, None]; w[:, bd.B["Head"]] += root; return v, f, a, w


def pieces(b, f):
    F = frame(b); out = []; r = np.random.default_rng(6); s2 = b["Spine2"]; held = lambda v: weigh.carried(f, v)  # noqa: E731
    for (name, two, _, c, size), at in zip(LIGHTS, places(b)):          # not balls: small fires that never hold still
        def fire(P, n, a, c=np.array(c), at=at, r=size): k = soft((P - at) / r, 1.4, 3, seed=5); core = np.clip(.62 + .55 * k, 0, 1)[:, None]; return {"colour": np.clip(c * .5, 0, 1) * np.ones((len(P), 1)), "rough": np.full(len(P), .9), "bare": np.zeros(len(P)), "glow": lamp(mix(c * .55, np.array((1.0, .96, .88)), core))}
        v, t, a = pt.ball(at, size, 9, 14, stretch=(1, 1.35, 1)); v = at + (v - at) * (1 + .42 * soft((v - at) / size + 3 * size * 100, 1.15, 2, seed=9))[:, None]; out.append(pt.Piece(name, v, t, a, "head", bd.NAMES[two[1]], look=fire, size=.7, tag="light"))

    def twigs(P, n, a): o = bark(P, n, a); o["glow"] = shining(shine(b, P, n, np.ones(len(P))) * .040); return o          # the light catches them from inside

    def cloth(num, seed):
        def look(P, n, a):
            u = np.abs(a[:, 0] - .5) * 2; k = soft(P, 30, 3, seed=seed); weave = np.sin(P[:, 1] * 2400) * np.sin((P[:, 0] + P[:, 2]) * 2400); c = fabric(np.full(len(P), num)) * (1 + .16 * k + .06 * weave)[:, None]; c = over(c, (.135, .108, .078), step(-.1, .7, soft(P, 9, 3, seed=seed + 1)) * .5); c = over(c, (.090, .066, .046), step(.80, 1.0, u + .12 * k) * .8)
            return {"colour": np.clip(c, .004, 1), "rough": np.full(len(P), .86), "bare": np.zeros(len(P)), "height": .0006 * k + .0004 * soft(P * [1, 3, 1], 90, 2, seed=3), "glow": shining(shine(b, P, n, np.zeros(len(P))) * ((.018 + .017 * k) * (1 - .85 * twigs_shadow(P)))[:, None])}
        return look
    for i, (g, num) in enumerate(zip(f.wraps, (.10, .66, .50, .20, .95, .80, .40))): v, t, a = pt.sheet(g); out.append(pt.Piece(f"wrap{i}", v, t, a, "body" if i < len(BANDS) else "head", held(v), look=cloth(num, 70 + i), size=.8))
    out += [pt.Piece(f"end{i}", *streamer(b, *q)[:3], "head", streamer(b, *q)[3], look=cloth(num, 90 + i), size=.8) for i, (q, num) in enumerate((((-.010, .046, 1.0, 3), .10), ((.020, .034, .80, 11), .84), ((-.036, .030, .66, 17), .66)))]
    V = []          # tumbleweed: some of it inside, across the tears, some sticking out
    for i, (a0, h0, a1, h1) in enumerate(((-70, .02, 40, .06), (-60, -.06, 58, .01), (-40, .08, 20, -.10), (30, .07, 8, -.17), (-30, -.02, 62, -.12), (-8, -.16, 44, -.08), (-50, -.21, 40, -.15), (120, .07, 230, -.04), (150, -.12, 215, .02), (70, .04, 128, -.09), (-140, .05, -92, -.09))): _, a, h = trail(a0, h0, a1, h1, 9, 80 + i, .6); n = np.stack([np.sin(np.radians(a)), 0 * a, np.cos(np.radians(a))], 1); q = f.round(s2[1] + h, a, axis=(0, 0), far=.3) - n * r.uniform(.012, .020); V.append(pt.tube(q, np.linspace(.0040, .0022, 9) * r.uniform(.8, 1.25), 4))
    for i, (a, h, up, long) in enumerate(((-48, .072, .8, .15), (40, .070, 1.1, .12), (62, -.03, .2, .11), (-84, -.06, .1, .10), (150, .075, .9, .19), (195, .080, 1.2, .16), (228, .03, .5, .15), (120, -.02, .1, .12), (172, -.10, .2, .12), (-120, -.28, -.1, .11), (100, -.29, .1, .10))): n = np.array([np.sin(np.radians(a)), 0, np.cos(np.radians(a))]); p = f.round(np.array([s2[1] + h]), np.array([a]), axis=(0, 0))[0]; V.append(twig(p - n * .012, n + (0, up, 0) + WIND * .5, long, .0042, 100 + i))
    V += bramble(s2 + (.030, .058, -.062), (.150, .135, .105), 26, 21, (.25, .45, -1), np.eye(3), .0036) + bramble(b["Pelvis"] + (-.030, .050, -.030), (.125, .080, .100), 11, 22, (-.7, .1, -.8), np.eye(3), .0032)
    v, t, a = pt.join(V); out.append(pt.Piece("twigs", v, t, a, "body", held(v), look=twigs, size=.45)); V = bramble(F(-.004, .040, -.026), (.092, .098, .100), 24, 23, F.way(0, .35, -1), F.T, .0028, -.25)
    for i, (a, y, up, long) in enumerate(((-30, .108, 1.6, .085), (60, .100, 1.1, .070), (150, .098, .9, .105), (205, .070, .7, .120), (170, .030, .3, .090), (-100, .070, .6, .070))): p, n = on_head(f, F, [a], [y]); V.append(twig(p[0] - n[0] * .010, n[0] + (0, up, 0) + WIND * .7, long, .0032, 130 + i))
    for a0, h0, a1, h1 in ((-50, .036, 30, .072), (-20, .092, 6, .004), (20, .060, 44, -.004), (10, -.052, 60, -.022)): _, a, h = trail(a0, h0, a1, h1, 7, int(a0) + 150, .5); q, n = on_head(f, F, a, h); V.append(pt.tube(q - n * .0085, np.linspace(.0026, .0014, 7), 4))
    v, t, a = pt.join(V); out.append(pt.Piece("sprigs", v, t, a, "head", "Head", look=twigs, size=.45)); V = []
    for i, (a0, h0, a1, h1) in enumerate(((-170, .030, 200, -.036), (-190, -.250, 175, -.262), (-60, .098, 150, .040))):          # barbed wire
        _, a, h = trail(a0, h0, a1, h1, 44, 160 + i, .5); n = np.stack([np.sin(np.radians(a)), 0 * a, np.cos(np.radians(a))], 1); q = f.round(s2[1] + h, a, .0085, axis=(0, 0)); V.append(pt.tube(q, .0017, 3))
        for j in range(3, 42, 6): x = np.cross(n[j], q[j + 1] - q[j - 1]); x /= np.linalg.norm(x); V += [pt.tube(np.stack([q[j] - w * .012, q[j], q[j] + w * .012]), [.0004, .0016, .0004], 3, cap=False) for w in (x * .9 + n[j] * .5, x * .5 - n[j] * .3 + (0, .5, 0))]
    v, t, a = pt.join(V); out.append(pt.Piece("wire", v, t, a, "body", held(v), look=rust, size=.4)); V, J = [], []
    for k, (p, n, s, w, bone) in enumerate(f.rips):          # threads that still hold the tears together
        for x in r.uniform(.12, .88, 9 if k in (0, len(TEARS)) else 3): i = min(int(x * len(p)), len(p) - 1); m, e = p[i] + n[i] * .0012, s[i] * w[i] * 1.12; o = np.gradient(p, axis=0)[i] * r.normal() * .9; V.append(pt.tube(np.stack([m - e - o, m - n[i] * .0025 * r.random(), m + e + o]), r.uniform(.0006, .0011), 3, cap=False)); J.append(held(V[-1][0]))
    thread = lambda P, n, a: {"colour": np.tile([.20, .15, .10], (len(P), 1)), "rough": np.full(len(P), .9), "bare": np.zeros(len(P))}  # noqa: E731
    out.append(pt.Piece("threads", *pt.join(V), "body", np.concatenate(J), look=thread, size=.5)); tip = lambda P, n, a: {"colour": mix(np.array((.20, .15, .10)), np.array((.060, .044, .034)), step(.1, .6, a[:, 0])[:, None]), "rough": np.full(len(P), .7), "bare": np.zeros(len(P))}  # noqa: E731
    return out + [pt.Piece(f"claw{s}{i}", *heads.claw(e - w * .006, w, u, .032, r_ * .72, .25), "body", f"{s}Finger{i}2", look=tip, size=.6) for s in f.ends for i, (e, w, u, r_) in f.ends[s].items()]


# ---------------------------------------------------------------- what hangs from it: torn cloth, tumbleweed, and the light that has got out
def torn(tone, holes=.66, check=None):
    def draw(C, A, Z, r, over_):
        """A strip of worn cloth: threads both ways, folds, holes, a rip up the middle, and an end that is all threads. check: a second colour, how often it runs along and across, and whether it is dots."""
        H, W = A.shape; y, x = np.mgrid[0:H, 0:W]; u, v = (x.ravel() + .5) / W - .5, (y.ravel() + .5) / H; s = np.full(len(u), r.integers(1, 99) * 7.7); q = lambda a, b_: np.stack([u * a, v * b_, s], 1)  # noqa: E731
        fold, blot = soft(q(7, 1.6), 1, 3, seed=2), soft(q(3, 4), 1, 3, seed=3); wave = .10 * v * np.sin(v * 5 + s) + .05 * soft(np.stack([v * 3, s, 0 * s], 1), 1, 2, seed=8); side = .45 * (1 - .16 * v ** 1.3) - np.abs(u - wave) - .12 * np.abs(soft(np.stack([v * 8, np.sign(u), s], 1), 1, 3, seed=4)) * (.35 + v); fray = .26 * np.abs(soft(q(4, 0), 1, 2, seed=5)) + (.24 + .30 * v) * np.modf(np.abs(np.sin(np.floor(u * 64) * 12.9898 + s) * 43758.5))[0] * np.abs(soft(q(9, 0), 1, 2, seed=7)); end_ = .985 - v - fray; hole = step(holes, holes + .07, soft(q(6, 5), 1, 2, seed=6) + .26 * v)
        slit = np.abs(u - wave - r.uniform(-.17, .17)) - .085 * np.clip((v - r.uniform(.38, .62)) / .5, 0, 1) ** .8 + .02 * soft(q(2, 9), 1, 2, seed=9)
        a = step(0, .012, side) * step(0, .008, end_) * step(-.004, .008, slit) * (1 - hole); weave = np.sin(u * W * .9) * .5 + np.sin(v * H * .9) * .5; c = np.tile(np.array(tone, float), (len(u), 1))
        if check:
            dye, m, n, dots = check; x, y_ = np.modf((u + .5 - wave) * m)[0], np.modf(v * n)[0]; c = over(c, dye, step(.36, .27, np.hypot(np.abs(x) - .5, y_ - .5)) if dots else .45 * step(.50, .62, np.abs(x)) + .45 * step(.50, .62, y_) * (n > 0))
        c = c * (1 + .20 * blot + .30 * fold + .07 * weave)[:, None]; c = over(c, (.052, .040, .028), step(-.1, .8, blot + .4 * v) * .55); c = over(c, (.030, .023, .017), step(.03, .0, np.minimum(side, end_)) * .4); C[:] = lamp(c).reshape(H, W, 3); A[:] = a.reshape(H, W); Z[:] = np.clip(.5 + .28 * fold, 0, 1).reshape(H, W)
    return draw


def tangle(count, thick):
    def draw(C, A, Z, r, over_):
        """Tumbleweed: thin branches that fork and curl back into each other."""
        import cv2
        H, W = A.shape; grow = [(np.array([W * r.uniform(.30, .70), 2.0]), r.uniform(-.5, .5), H * r.uniform(.6, .95), thick * over_) for _ in range(count)]
        while grow:
            p, a, long, w = grow.pop(); n = max(int(long / 12), 2); bend = r.normal() * .06; k = r.uniform(.7, 1.25)
            for i in range(n):
                q = p + np.array([np.sin(a), np.cos(a)]) * 12; bend = .82 * bend + r.normal() * .035; a += bend - .10 * (q[0] / W - .5)
                if not (4 < q[0] < W - 4 and 0 <= q[1] < H - 4): break
                t = max(1, int(round(w * (1 - .55 * i / n)))); c = (np.array([.300, .215, .130]) * k * (1 + .12 * r.normal())).clip(0, 1); e, g = tuple(int(x * 8) for x in p), tuple(int(x * 8) for x in q); cv2.line(C, e, g, c.tolist(), t, cv2.LINE_AA, 3); cv2.line(A, e, g, 1.0, t, cv2.LINE_AA, 3); cv2.line(Z, e, g, float(np.clip(.3 + .5 * k * .6, 0, 1)), t, cv2.LINE_AA, 3); p = q
                if w > .55 * over_ and r.random() < .20: grow.append((p, a + r.choice([-1, 1]) * r.uniform(.4, 1.0), long * (1 - i / n) * r.uniform(.5, .9), w * .66))
    return draw


def motes(C, A, Z, r, over_):
    """What drifts away from it: a few crumbs of light."""
    import cv2
    H, W = A.shape; C[:] = (.9, .8, .6)
    for _ in range(11): p = (int(r.uniform(.12, .88) * W), int(r.uniform(.08, .92) * H)); s = r.uniform(2.6, 6.5) * over_ * .8; cv2.ellipse(A, p, (int(s), int(s * r.uniform(.6, 1.5))), r.uniform(0, 180), 0, 360, 1.0, -1, cv2.LINE_AA)
    Z[:] = .5


CELLS = (4, 3); CLOTH, LIT, TANGLE, MOTES = (0, 1, 2, 3), (4, 5, 6), (8, 9, 10), 7
STYLES = [dict(tones=((.4, .3, .2),) * 2, draw=d) for d in (torn((.215, .190, .150), check=((.075, .098, .135), 6, 0, False)), torn((.122, .108, .074)), torn((.120, .140, .165), check=((.215, .050, .038), 3, 13, False)), torn((.205, .055, .042), check=((.330, .300, .250), 4, 17, True)), torn((.190, .165, .125), .60), torn((.135, .108, .076), .58), torn((.215, .205, .185), .62, ((.080, .105, .145), 5, 0, False)), motes, tangle(5, 2.1), tangle(7, 1.7), tangle(4, 2.6), tangle(6, 1.5))]


def lit(col):
    """Which of these glow, and where: the cloth next to the lights, from its root down, and the crumbs."""
    H, W = col.shape[0] // CELLS[1], col.shape[1] // CELLS[0]; out = np.zeros(col.shape[:2] + (3,), np.float32); y, x = np.mgrid[0:H, 0:W]; v = (y + .5) / H; p = np.stack([x.ravel() / W * 3, y.ravel() / H * 4, 0 * x.ravel()], 1)
    for c, tint, much in ((4, WARM, .080), (5, WARM, .055), (6, COLD, .055), (7, (1.0, .74, .42), .55)): k = 1.0 if c == 7 else (1 - v) ** 1.7 * (.55 + .45 * soft(p + c * 7, 1.5, 3, seed=c).reshape(H, W)) * (1 - .75 * step(.55, .85, noise.ridged(p + c * 3, 1.6, 2, seed=c + 5)).reshape(H, W)); out[c // CELLS[0] * H:(c // CELLS[0] + 1) * H, c % CELLS[0] * W:(c % CELLS[0] + 1) * W] = shining(np.array(tint) * np.broadcast_to(np.asarray(k)[..., None] * much, (H, W, 1)))
    return out


def coat(b, f, v, t, vn):
    r = np.random.default_rng(5); out = []; s2, F = b["Spine2"], frame(b); loose = (0, .16, .42, .78)
    def hang(p, n, long, wide, cells, flow, fall=.5, lift=.16, up=WIND, light=(.8, .95, 1, 1), curl=.14, twist=.30): m = len(p); P, uv, N = fur.grow(f, p, n, np.broadcast_to(np.asarray(flow, float), p.shape) + r.normal(size=p.shape) * .16, long, wide, np.full(m, lift), np.full(m, fall), r.choice(cells, m), CELLS, int(r.integers(99)), curl=curl, off=.006, thick_end=1.05, up=up, twist=twist, calm=.30); out.append(dict(p=P, uv=uv, n=N, root=p, shade=light, soft=loose))
    ring = lambda y, m, a0, a1: (lambda a: (f.round(s2[1] + y + r.normal(size=m) * .010, a, axis=(0, 0)), np.stack([np.sin(np.radians(a)), 0 * a, np.cos(np.radians(a))], 1)))(np.linspace(a0, a1, m, endpoint=a1 - a0 < 360) + r.uniform(-8, 8, m))  # noqa: E731
    down = np.array([-.20, -.80, -.56])
    for y, m, turn, long, wide, cells, flow, up, fall in ((.085, 10, (60, 300), (.16, .38), (.050, .085), CLOTH, WIND + (0, -.9, 0), WIND + (0, -.7, 0), .8), (.030, 7, (80, 280), (.12, .34), (.045, .075), CLOTH + LIT, WIND + (0, -.9, 0), WIND + (0, -.7, 0), .8), (-.050, 8, (-170, 190), (.07, .17), (.040, .065), LIT, down, WIND, .4), (-.150, 7, (-160, 200), (.06, .15), (.038, .060), LIT, down, WIND, .4), (-.310, 17, (-180, 180), (.20, .46), (.050, .080), CLOTH, down, down, .4), (-.350, 9, (-170, 190), (.26, .50), (.045, .070), CLOTH, down, down, .4), (.140, 9, (40, 320), (.09, .22), (.036, .060), CLOTH, WIND, WIND, .7)): p, n = ring(y, m, *turn); hang(p - n * .003, n, r.uniform(*long, m), r.uniform(*wide, m), cells, flow, fall, up=up)
    for y, m, turn, long, wide in ((.092, 9, (30, 330), (.07, .17), (.050, .085)), (.020, 10, (50, 310), (.06, .15), (.050, .080)), (-.105, 7, (-150, 150), (.05, .11), (.045, .070)), (-.300, 9, (-170, 170), (.06, .14), (.055, .085))): p, n = ring(y, m, *turn); hang(p - n * .006, n, r.uniform(*long, m), r.uniform(*wide, m) * 1.25, TANGLE, n * .4 + WIND, .25, lift=.62, twist=.9, curl=.3)
    for side in ("L ", "R "):
        for a, c, m, long, wide in ((side + "UpperArm", side + "Forearm", 6, (.16, .34), (.050, .078)), (side + "Forearm", side + "Hand", 6, (.14, .32), (.040, .064)), (side + "Thigh", side + "Calf", 3, (.10, .30), (.052, .078)), (side + "Calf", side + "Foot", 1, (.12, .20), (.040, .060))):
            arm = "rm" in c or "rm" in a; e = b[c] - b[a]; q = b[a] + e * np.sort(r.uniform(.04, .96, m))[:, None]; x = e / np.linalg.norm(e); d = np.array([0, -.75, -.60]) + r.normal(size=(m, 3)) * .30 if arm else np.array([-.1, 0, -.7]) + r.normal(size=(m, 3)) * .7; d -= x * (d @ x)[:, None]; d /= np.linalg.norm(d, axis=1, keepdims=True); hang(f.meet(q, d, .12, leave=True) - d * .002, d, r.uniform(*long, m), r.uniform(*wide, m), CLOTH, d + WIND * .4 + (0, -.7, 0), .80, up=WIND * .5 + (0, -1.0, 0))
            m = 3; q = b[a] + e * r.uniform(.0, .55, m)[:, None]; d = np.cross(x, r.normal(size=(m, 3))); d /= np.linalg.norm(d, axis=1, keepdims=True); hang(f.meet(q, d, .12, leave=True) - d * .004, d, r.uniform(.05, .10, m), r.uniform(.045, .070, m), TANGLE, d * .4 + WIND, .2, lift=.6, twist=.9)
    for a, y, m, long, wide, cells, lift, fall in ((np.linspace(120, 240, 6), .058, 6, (.17, .36), (.024, .040), LIT[2:] * 3 + CLOTH, .06, .90), (np.linspace(-150, 190, 8), .040, 8, (.06, .15), (.028, .046), LIT[2:] + CLOTH[:2], .20, .75), (np.linspace(90, 270, 7), -.030, 7, (.10, .20), (.034, .052), CLOTH, .25, .75), (np.linspace(-170, 170, 9), .104, 9, (.05, .10), (.060, .090), TANGLE, .50, .4), (np.linspace(80, 280, 9), .050, 9, (.07, .15), (.060, .095), TANGLE, .6, .3)): p, n = on_head(f, F, a + r.uniform(-9, 9, m), np.full(m, y) + r.normal(size=m) * .008); hang(p - n * .004, n, r.uniform(*long, m), r.uniform(*wide, m), cells, WIND if cells is TANGLE else TRAIL, fall, lift=lift, up=WIND if cells is TANGLE else TRAIL, twist=.9 if cells is TANGLE else .5, curl=.14 if cells is TANGLE else .34)
    k = end(b); w = np.gradient(k, axis=0); w /= np.linalg.norm(w, axis=1, keepdims=True)          # the long end that streams from the back of the head
    for i in (3,): m = 3; X, Y, Z = fd.along((0, 0, 0), w[i], (1, 0, 0)); o = np.array([Y * np.cos(a) + Z * np.sin(a) for a in np.radians([80, 100, 95]) + r.normal(size=m) * .5]); p = k[i] + Y * np.linspace(-.020, .020, m)[:, None] + o * .003; P, uv, N = fe.row(p, w[i] + r.normal(size=(m, 3)) * .10, o, r.uniform(.08, .13, m), r.uniform(.036, .054, m), o * .05, r.choice(CLOTH, m), CELLS, narrow=.9); out.append(dict(p=P, uv=uv, n=N, root=p, bone=(bd.NAMES[END[i]], bd.NAMES[END[min(i + 1, 3)]]), shade=(.8, .95, 1, 1), soft=(0, .02, .05, .10)))
    for (name, two, *_), at, m, far in zip(LIGHTS, places(b), (4, 3, 2, 6, 3), (.085, .080, .060, .150, .100)):          # crumbs of light that have got out; they float along with the light they came from
        d = r.normal(size=(m, 3)) + (0, .5, -.2); d /= np.linalg.norm(d, axis=1, keepdims=True); p = at + d * far * r.uniform(.9, 1.25, m)[:, None]; P, uv, N = fe.row(p, r.normal(size=(m, 3)) + (0, 1, 0), r.normal(size=(m, 3)), r.uniform(.10, .17, m), r.uniform(.07, .11, m), r.normal(size=(m, 3)) * .1, np.full(m, MOTES), CELLS, narrow=1.0); out.append(dict(p=P, uv=uv, n=N, root=p, bone=bd.NAMES[two[1]], shade=(1, 1, 1, 1), soft=(.2, .3, .4, .5)))
    return out


# ---------------------------------------------------------------- how it moves
def shapes(b, v, now, jaw, tags):
    """It has no eyes and no mouth, but it answers all the same: its tears narrow, gape and slant."""
    F = frame(b); a = faces.Face(F, v, now, tags); q = F.seen(v); line = np.interp(np.degrees(np.arctan2(q[:, 0], q[:, 2] + .010)), [-90, 14, 66, 100], [-.036, -.020, -.058, -.030]); a.jaw(step(.002, -.010, q[:, 1] - line) * step(-.050, .010, q[:, 2]) * np.clip(np.where(tags == "skin", 1, jaw), 0, 1) * (np.linalg.norm(q - [0, -.04, .0], axis=1) < .085), F(0, -.022, -.040), 21)
    _, turn, high = trail(*RIPS[0][:4], 18, 20); ang = np.degrees(np.arctan2(q[:, 0], q[:, 2] + .010)); off = q[:, 1] - np.interp(ang, turn, high); lip = step(.088, .038, np.abs(off)) * step(-84, -56, ang) * step(72, 44, ang) * a.skin
    for i, half in enumerate((step(-16, 6, ang), step(6, -16, ang))):          # the long tear closes, one half at a time: its two lips come together
        d = (-off * lip * half)[:, None] * F.way(0, 1, 0); a._put("EyeBlink", i, d * .62); a._put("EyeSquint", i, d * .34); a._put("EyeWide", i, d * -.26)
    a.pair("BrowDown", ((.016, .074, .046), (.034, .024, .05), (-.002, -.010, .004))); a.pair("BrowOuterUp", ((.040, .080, .020), (.034, .028, .05), (.004, .012, 0))); a.pair("NoseSneer", ((.014, .000, .050), (.026, .024, .04), (.003, .008, .003))); a.pair("CheekSquint", ((.034, .008, .036), (.024, .022, .04), (0, .006, .002))); a.one("AK_03_BrowInnerUp", ((0, .080, .046), (.028, .022, .04), (0, .010, .002)))
    a.pair("MouthSmile", ((.034, -.034, .032), (.026, .026, .04), (.005, .012, .002))); a.pair("MouthFrown", ((.031, -.036, .032), (.026, .026, .04), (.001, -.010, 0))); a.pair("MouthStretch", ((.034, -.038, .030), (.026, .026, .04), (.008, -.001, -.004))); a.pair("MouthUpperUp", ((.016, -.022, .044), (.024, .016, .03), (0, .007, .002))); a.pair("MouthLowerDown", ((.016, -.050, .040), (.024, .016, .03), (0, -.007, 0))); return a.out


def care(b, v):
    q = frame(b).seen(v); w = .7 + 2.6 * np.exp(-(np.linalg.norm((q - [0, .02, .0]) / [.080, .13, .085], axis=1)) ** 4) + 1.8 * np.exp(-(np.linalg.norm((v - b["Spine2"] - [0, -.05, .0]) / [.15, .19, .14], axis=1)) ** 4)
    for s in ("L ", "R "): w += 1.3 * np.exp(-(np.linalg.norm(v - b.at(s + "Hand", .10), axis=1) / .15) ** 4)
    return w


def sheets(b, c, bone): return np.where(np.char.startswith(bone.astype(str), "Head"), "head", "body")


GLOW = 20; MATERIAL = {"body": f"glowk={GLOW} metal=0 flags=char,twoside", "head": f"glowk={GLOW} metal=0 flags=char,twoside"}; HAIR = f"glowk={GLOW} rough=0.85 metal=0 flags=char,alpha,twoside"; CRUMBS = .002; BIND = {"soft": .012, "rounds": 3, "much": .5}; PATCHES = {"body": 120, "head": 50}
RIG = "# the five lights float: hardly any weight, slow to follow; the long end of cloth streams from the head as if there were wind\n" + "".join(f"chain {n} {p} {q} stiff=0.12 damp=0.10 heavy={-0.05 if i < 2 else 0.05} reach={24 if i < 2 else 45}\n" for i, (n, (p, q), *_) in enumerate(LIGHTS)) + "chain end " + " ".join(map(str, END)) + " stiff=0.08 damp=0.24 heavy=0.30 reach=60\n"
