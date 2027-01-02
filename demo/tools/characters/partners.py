"""The two women Everett comes down to in his winning party: Ruby and Della, dressed for a night out. They are made like the people of the story (people.py), with faces that can move, and built by the same
command as the fighters:  fighters.sh ruby della
"""
import os

from scipy import ndimage
import numpy as np

import cloth
import faces
import hair
import hands
import mesh as mx
import paint as pt
import props
import skin
import wear
import whiskers
from scipy.spatial import cKDTree
from people import SCENE, dull, features, hide, solid_parts
from person import KINDS, Person

DRAFT = os.environ.get("DRAFT", "")
SIZE = 1024 if DRAFT else 2048


def figure(p, bust=0.012, hips=0.014, seat=0.014, waist=0.010):
    """A fuller figure than the avatars have: metres at chest, hips, seat and waist (the waist goes in)."""
    both = lambda x, y, z, r, a: [((k * x, y, z), r, a) for k in (-1, 1)]
    mx.swell(p.m, both(0.072, 1.285, 0.135, (0.056, 0.056, 0.056), bust) + both(0.168, 0.945, 0.055, (0.075, 0.110, 0.105), hips) + both(0.075, 0.945, -0.070, (0.078, 0.085, 0.060), seat) + both(0.135, 1.120, 0.050, (0.060, 0.055, 0.130), -waist), "_body"); p.changed()

def makeup(p, lips=(0.88, 0.40, 0.42), shadow=0.35, blush=0.22, gloss=0.33):
    """A little make-up: colour on the lips where they are lips, a soft shade over the eyes, warmth on the cheeks. lips: what the colour leaves of red, green and blue."""
    t = p.t["head"]; s = p.size["head"]; c = t["color"]; L = np.maximum(pt.luma(c), 0.02); ref = p.head["ref"]; pink = pt.blur((c[..., 0] - c[..., 1]) / L, s / 700) - float((ref[0] - ref[1]) / pt.luma(ref)); k = skin.blob(s, skin.LIPS, 0.062, 0.030, 0.35) * pt.smooth(0.02, 0.16, pink) * (1 - p.head["mouth"]); k = pt.blur(k.astype(np.float32), s / 450)
    c = c * (1 - k[..., None] * (1 - np.array(lips, np.float32))); lid = np.maximum(*(skin.blob(s, (x, 0.2705), 0.044, 0.016, 0.9) for x in (0.428, 0.572))) * shadow; t["color"] = np.clip(c * (1 - lid[..., None] * (1 - np.array([0.66, 0.50, 0.48], np.float32))), 0, 1).astype(np.float32); t["rough"] = pt.mix(t["rough"], np.full((s, s), gloss, np.float32), k)
    skin.flush(p, blush, (1.10, 0.78, 0.78), ((0.375, 0.345, 0.060, 0.042), (0.625, 0.345, 0.060, 0.042)))

def plain(p, kinds, rgb, rough=0.55, smooth=0.9, weave=0.0, seed=5, broad=80):
    """One new cloth in one colour for these kinds of clothes: the pattern goes out of colour and relief, wide folds stay."""
    wear.even(p, kinds, 1.0); t = p.t["body"]; s = p.size["body"]; k = p.where(*kinds, soft=0.7); L = pt.luma(t["color"]); fold = np.clip(pt.blur(L, s / 200) / np.maximum(pt.blur(L, s / 14), 0.02), 0.72, 1.28) ** 0.6; g = pt.grain(s, seed, 0.6, 1.4)
    t["color"] = pt.mix(t["color"], np.clip(np.array(rgb, np.float32) / 255 * (fold * (1 + 0.02 * g))[..., None], 0, 1), k).astype(np.float32); t["normal"] = pt.add_normal(pt.mix(t["normal"], pt.blur(t["normal"], s / broad), k * smooth), pt.bump(g * weave, 1.0), k); t["rough"] = pt.mix(t["rough"], np.full((s, s), rough, np.float32), k); t["skin"] = t["skin"] * (1 - k)


def borders(p, test):
    """Points on the open edges of the clothes, those for which test(places) is true."""
    w = mx.weld(p.m.verts["pos"]); T = w[mx.tris(p.m, "_body").astype(int)[np.isin(p.kind, [KINDS.index(k) for k in ("torso", "sleeves")])]]; e = np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1); u, n = np.unique(e, axis=0, return_counts=True); u = np.unique(u[n == 1]); q = p.m.verts["pos"][[np.nonzero(w == k)[0][0] for k in u]].astype(float); return q[test(q)]

def slide(p, shift):
    """Move the clothes' edges over the body without changing its shape: every point wanders along the surface by shift(places) and keeps its own height over it."""
    m = p.m; ids = np.unique(np.concatenate([mx.tris(m, a).ravel() for a in ("_body", "_head")]).astype(int)); q = m.verts["pos"][ids].astype(float); N = mx.smooth_normals(m)[ids]; tree = cKDTree(q)
    def base(x): d, k = tree.query(x, k=36); g = np.exp(-(d / 0.016) ** 2) + 1e-9; g /= g.sum(1, keepdims=True); return (q[k] * g[..., None]).sum(1), mx.unit((N[k] * g[..., None]).sum(1))
    go = np.linalg.norm(s := shift(q), axis=1) > 1e-5; a = q[go]; b, n = base(a); own = ((a - b) * n).sum(1); x = a + s[go]
    for _ in range(3): b, n = base(x); x = x - n * (((x - b) * n).sum(1) - own)[:, None]
    m.verts["pos"][ids[go]] = x; p.changed()

def neckline(p, down=0.040, aside=0.026, sleeve=0.030):
    """A round T-shirt becomes the top of a dress: a wider neck that ends just below the collarbones, and short cap sleeves."""
    P = p.m.bind_world()[0][0]; rim = borders(p, lambda e: (np.abs(e[:, 0]) < 0.15) & (e[:, 1] > 1.33)); cuff = borders(p, lambda e: np.abs(e[:, 0]) > 0.20); near = cKDTree(rim); S = P[mx.B["L UpperArm"]]; along = mx.unit(S - P[mx.B["L Forearm"]]); far = lambda q: -((q * [1, 1, 1] * np.stack([np.sign(q[:, 0]), 1 + 0 * q[:, 0], 1 + 0 * q[:, 0]], 1) - S) @ along); end = float(np.median(far(cuff)))
    print("  neckline: %d points, %.3f m high in front; sleeves end %.3f m below the shoulder" % (len(rim), rim[rim[:, 2] > 0, 1].min(), end))
    def shift(q):
        d = near.query(q)[0]; f = mx.smooth(0.095, 0.0, d); ahead = mx.smooth(-0.02, 0.05, q[:, 2]); way = np.stack([np.sign(q[:, 0]) * aside * mx.smooth(0.0, 0.07, np.abs(q[:, 0])), -down * ahead - 0.014 * (1 - ahead), 0 * d], 1)
        t = far(q); g = sleeve * mx.smooth(end - 0.120, end - 0.015, t) * mx.smooth(end + 0.170, end + 0.010, t) * (np.abs(q[:, 0]) > 0.17); return way * f[:, None] + along * np.stack([np.sign(q[:, 0]), 1 + 0 * d, 1 + 0 * d], 1) * g[:, None]
    slide(p, shift)

def fringe(p, test):
    """Of the avatar's own long hair only the part for which test(middles of the triangles) is true stays, and the lashes."""
    m = p.m; parts = {s[0]: mx.tris(m, s[0]) for s in m.subs}; k = f"{p.name}_hair"; T = parts[k].astype(int); q = m.verts["pos"][T].mean(1); parts[k] = parts[k][test(q)]; p.m = mx.with_tris(m, parts); p.sort_islands()

def sandals(p, before):
    """Feet in strappy shoes are painted into the shoes' picture: give them the skin of the legs. before: colour of the leg's skin before skin.basic."""
    t = p.t["body"]; s = p.size["body"]; now = np.median(t["color"][(p.where("skin") > 0.5) & p.canvas().on & (p.canvas().pos[..., 1] < 0.5)], axis=0); far = np.abs(np.log((t["color"] + 0.03) / (np.array(before) + 0.03))).max(-1); k = pt.blur(pt.smooth(0.62, 0.36, pt.blur(far.astype(np.float32), s / 900)).astype(np.float32), s / 1200) * p.where("shoes")
    t["color"] = pt.mix(t["color"], np.clip(t["color"] * now / np.array(before), 0, 1), k).astype(np.float32); t["skin"] = np.maximum(t["skin"], k); t["rough"] = pt.mix(t["rough"], np.full((s, s), 0.46, np.float32), k); return k


# ---------------------------------------------------------------- Ruby: 5 foot 3, long dark wavy hair, a wine-red evening dress to the knee, low heels. The one who winks.
WINE = (96, 12, 26); UMBER = [(20, 11, 8), (50, 28, 18), (96, 56, 34)]
PARTED = [(0.500, 0.0), (0.4990, 0.1330), (0.4780, 0.1335), (0.4600, 0.1355), (0.4400, 0.1385), (0.4200, 0.1420), (0.4000, 0.1455), (0.3820, 0.1505), (0.3670, 0.1585), (0.3560, 0.1700), (0.3490, 0.1860), (0.3445, 0.2060), (0.3370, 0.2310), (0.3275, 0.2600)] + whiskers.TEMPLE

def ruby():
    p = Person("ruby", "Female_Party_02", "Female_Adult_08", faces=True, size=SIZE); faces.softer_vowels(p.m); features(p, "Female_Adult_08", [("Female_Adult_08", 0.60), ("Female_Party_02", 0.40)], "Female_Adult_08"); p.settle(MouthSmile=1.0, CheekSquint=0.5, EyeSquint=0.06, BrowInnerUp=0.14, BrowOuterUp=0.12); figure(p, 0.015, 0.018, 0.016, 0.012); p.refine(solid_parts); neckline(p)
    s = p.size["head"]; legs = np.median(p.t["body"]["color"][(p.where("skin") > 0.5) & p.canvas().on & (p.canvas().pos[..., 1] < 0.5)], axis=0); skin.basic(p, (182, 127, 99)); sandals(p, legs); skin.scalp(p, UMBER[0]); whiskers.tidy(p); skin.alive(p, 0.5, 0.06); whiskers.thatch(p, UMBER, PARTED, length=60, seed=23, stray=0.12); skin.pores(p, 0.26, 0.16); skin.brows(p, UMBER[0], 0.55, 10, shape=skin.BROW_THIN); skin.eyes(p, ((52, 30, 16), (104, 64, 32))); makeup(p, (0.82, 0.40, 0.43), 0.42, 0.14)
    plain(p, ["torso", "sleeves"], WINE, 0.72, 0.95, 0.10); tile = np.ones((64, 64, 3), np.float32) * np.array(WINE, np.float32) / 255
    cloth.skirt(p, lambda x, y: wear.lay(tile, x, y), top=1.150, tilt=0.0, hem=0.505, full=1.95, gather=1.04, waves=7, cols=72, rows=17, steps=320, bend=0.05, sewn=0.12, snug=True); p.t["skirt"]["rough"][:] = 0.70; hide(p, lambda q, w: (q[:, 1] < 1.125) & (q[:, 1] > 0.64) & (np.abs(q[:, 0]) < 0.26))
    fringe(p, lambda q: (q[:, 2] > 0.020) & (q[:, 1] > 1.610)); hair.tresses(p, "tresses", whiskers.zone(s, PARTED, 0.004), UMBER, parting=0.022, spacing=0.0088, wave=0.019); b = p.t["body"]; b["normal"] = pt.mix(b["normal"], pt.blur(b["normal"], p.size["body"] / 200), p.where("skin", soft=1.0) * 0.7); skin.arms(p, UMBER[2], 0.0, 0.2); hands.knuckles(p, 0.25); faces.expressive(p.m)
    return p.finish(None, 0.938, quality=SCENE)      # 1.60 m without her heels


# ---------------------------------------------------------------- Della: 5 foot 4, blonde, hair tied up, tight dark jeans with a belt and a silver buckle, a white western shirt with pearl snaps, boots. She laughs first.
HONEY, SUN = [(112, 78, 42), (172, 130, 78), (222, 186, 130)], [(164, 120, 70), (214, 174, 116), (242, 212, 158)]; DENIM = (25, 29, 43)

def tucked(p, puff=0.009):
    """The shirt goes into the jeans: below the belt it is cut off, at the belt it lies inside, above the belt it falls a little over the edge. Returns a function: the height of the belt's upper edge at given places."""
    m = p.m; T = mx.tris(m, "_body").astype(int); q = m.verts["pos"].astype(float); w = mx.weights(m); arm = w[:, [i for i, b in enumerate(mx.BONES) if any(a in b for a in ("UpperArm", "Forearm", "Hand", "Finger"))]].sum(1); L = q[np.unique(T[p.kind == KINDS.index("legs")])]; L = L[L[:, 1] > L[:, 1].max() - 0.10]; cz = (L[:, 2].max() + L[:, 2].min()) / 2
    turn = lambda v: np.arctan2(v[..., 0], v[..., 2] - cz); far = lambda v: np.hypot(v[..., 0], v[..., 2] - cz); a = np.linspace(-np.pi, np.pi, 72, endpoint=False); top, rad = np.zeros(72), np.zeros(72); al = turn(L)
    for i, v in enumerate(a): n = np.abs(np.angle(np.exp(1j * (al - v)))) < 0.13; top[i] = L[n, 1].max() if n.any() else np.nan; rad[i] = np.percentile(far(L[n & (L[:, 1] > top[i] - 0.030)]), 30) if n.any() else np.nan
    ok = np.isfinite(top); top, rad = (np.interp(a, a[ok], x[ok], period=2 * np.pi) for x in (top, rad))
    for _ in range(3): top, rad = ((np.roll(x, 1) + 2 * x + np.roll(x, -1)) / 4 for x in (top, rad))
    height, reach = (lambda v, t=t: np.interp(turn(v), a, t, period=2 * np.pi) for t in (top, rad)); ids = np.unique(T[np.isin(p.kind, [KINDS.index(k) for k in ("torso", "sleeves")])]); ids = ids[(arm[ids] < 0.3) & (np.abs(q[ids, 0]) < 0.25)]; v = q[ids]; d = v[:, 1] - height(v); r = far(v); k = mx.smooth(0.060, 0.008, d); new = r * (1 - k) + np.minimum(r, reach(v) - 0.007) * k + puff * np.exp(-((d - 0.032) / 0.016) ** 2); v[:, 0] *= new / r; v[:, 2] = cz + (v[:, 2] - cz) * new / r; m.verts["pos"][ids] = v; p.changed()
    hide(p, lambda q, w: (p.kind == KINDS.index("torso")) & (np.abs(q[:, 0]) < 0.25) & (q[:, 1] < height(q) - 0.032)); print("  belt: upper edge at %.3f to %.3f m" % (top.min(), top.max())); return height

def western(p, cord=(28, 44, 78)):
    """What makes a white shirt a western one: a pointed yoke in front and a wide one behind, edged with a dark cord."""
    t = p.t["body"]; cv = p.canvas(); x, y, z = (cv.pos[..., i] for i in range(3)); shirt = p.where("torso", "sleeves"); a = np.abs(x); front = 1.335 - 0.030 * np.clip(1 - np.abs(a - 0.080) / 0.055, 0, 1); rear = 1.325 - 0.030 * np.clip(1 - a / 0.10, 0, 1); yoke = np.where(z > 0.045, front, rear); k = np.exp(-((y - yoke) / 0.0021) ** 2) * (a < 0.150) * (a > 0.012 * (z > 0.045)) * shirt
    t["color"] = pt.mix(t["color"], np.array(cord, np.float32) / 255, np.clip(k * 1.4, 0, 1)).astype(np.float32); t["normal"] = pt.add_normal(t["normal"], pt.bump((k * 2.0).astype(np.float32), 1.0))

def locks(p):
    """A few loose strands along the hairline: they leave the parting, lie over the temples and end between chin and collar, and the tied-up hair looks soft from the front."""
    s = p.size["head"]; y, x = np.mgrid[0:s, 0:s].astype(np.float32) / s; area = whiskers.zone(s, PARTED, 0.004); depth = ndimage.distance_transform_edt(area > 0.5) / s; a = np.abs(x - 0.5); area = area * (depth < 0.013) * (a > 0.045) * (a < 0.160) * (y < 0.205)
    first = hair.tresses(p, "locks", area.astype(np.float32), SUN, parting=0.0, spacing=0.0072, length=(0.13, 0.25), width=0.012, volume=0.010, wave=0.012, curl=0.13, ahead=(1.0, 1.0), face=0.075, sway=0.25, seed=12, size=512); p.m.verts["color"][first:, 0] = 232      # no shade at the roots: they have to look like the hair they come out of

def della():
    p = Person("della", "Female_Adult_15", "Female_Adult_01", faces=True, size=SIZE); faces.softer_vowels(p.m); features(p, "Female_Adult_01", [("Female_Adult_01", 0.55), ("Female_Adult_17", 0.45)], "Female_Adult_01"); p.settle(MouthSmile=1.35, CheekSquint=0.55, EyeSquint=0.04, BrowInnerUp=0.24, BrowOuterUp=0.14); wear.legs_only(p); p.wear("Female_Adult_05", ["legs"]); p.wear("Female_Adult_14", ["shoes"]); hide(p, lambda q, w: (p.kind == KINDS.index("shoes")) & (q[:, 1] > 0.140)); figure(p, 0.014, 0.014, 0.016, 0.010); height = tucked(p); p.refine(solid_parts)
    skin.basic(p, (196, 141, 112)); skin.alive(p, 0.55, 0.08); skin.pores(p, 0.26, 0.16); skin.freckles(p, 0.08, (158, 98, 66)); skin.brows(p, HONEY[0], 0.45, 9, shape=skin.BROW_THIN); skin.eyes(p, ((58, 84, 92), (118, 146, 150))); makeup(p, (0.93, 0.60, 0.62), 0.26, 0.14); dull(p, HONEY[1])
    plain(p, ["torso", "sleeves"], (188, 184, 175), 0.86, 1.0, 0.14); wear.folds(p, amount=0.6); p.dye("legs", DENIM, 0.10); wear.fabric(p, ["legs"]); p.dye("shoes", (96, 56, 32), 0.10); wear.leather(p, 0.42, 0.06); western(p)
    props.snaps(p, (), 0.0058, buckle=float(height(np.array([0.0, 0.0, 0.2]))) - 0.025, at=[(0.0, y) for y in (1.285, 1.225, 1.165, 1.105, 1.050)] + [(-0.080, 1.286), (0.080, 1.286)]); locks(p); skin.arms(p, HONEY[1], 0.0, 0.2); hands.knuckles(p, 0.25); faces.expressive(p.m); return p.finish(None, 0.9515, quality=SCENE)      # 1.63 m without her boots
