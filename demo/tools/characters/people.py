"""The cast. Each function is one person: whose body, whose head, what they wear. Run:  python people.py [names...]"""
import os
import sys

import numpy as np

import hair
import mesh as mx
import paint as pt
import props
import skin
import wear
from person import OUT, Person, write_materials

SHAPE = lambda n: os.path.join(mx.HERE, n + ".shape")
FROZEN = lambda n: mx.Mesh.load(os.path.join(mx.HERE, n + ".skeleton"))


def build(**bones):
    """A body build in a line: thickness per bone, front-to-back and side-to-side, for people without a .shape file. _ stands for a space."""
    S = np.ones((81, 3))
    for k, (front, side) in bones.items():
        for b in [x + " " + k[2:] for x in "LR"] if k.startswith("X_") else [k.replace("_", " ")]: S[mx.B[b], 1:] = front, side
    return S

WIRY = build(Spine=(.84, .86), Spine1=(.84, .86), Spine2=(.88, .88), Pelvis=(.90, .90), X_UpperArm=(.80, .80), X_Forearm=(.86, .86), X_Thigh=(.84, .84), X_Calf=(.88, .88), X_Clavicle=(.90, .90), Neck=(.88, .88))
THIN = build(Spine=(.92, .92), Spine1=(.90, .91), Spine2=(.92, .92), Pelvis=(.94, .94), X_UpperArm=(.86, .86), X_Forearm=(.90, .90), X_Thigh=(.88, .88), X_Calf=(.90, .90), X_Clavicle=(.94, .94), Neck=(.92, .92))
HEAVY = build(Spine=(1.30, 1.18), Spine1=(1.26, 1.18), Spine2=(1.12, 1.12), Pelvis=(1.16, 1.14), X_UpperArm=(1.16, 1.16), X_Forearm=(1.10, 1.10), X_Thigh=(1.14, 1.14), X_Calf=(1.08, 1.08), X_Clavicle=(1.08, 1.08), Neck=(1.14, 1.14), Head=(1.03, 1.03))
STOUT = build(Spine=(1.14, 1.10), Spine1=(1.12, 1.10), Spine2=(1.06, 1.06), Pelvis=(1.08, 1.08), X_UpperArm=(1.08, 1.08), X_Thigh=(1.07, 1.07), Neck=(1.06, 1.06))


# ---------------------------------------------------------------- hair
def crop(p, tones, top=0.022, sides=0.010, spacing=0.0044, seed=3, crown=(0.006, 1.800, -0.030), messy=0.35, up=0.6, wavy=0.035, lie=24, wide=1.0, root_tone=0.5, lashes=True):
    """A man's haircut: longer on top, shorter at the sides, growing out from the crown. up: how much the front is pushed up instead of falling forward.
    lie: how far hair stands off the head, in degrees; wide: size of the locks; root_tone: how dark hair is at the skin (lower is darker)."""
    s = p.size["head"]; h = pt.blur(p.head["hair"], s / 300); ears = np.maximum(*(skin.blob(s, e, 0.050, 0.085, 0.1) for e in skin.EARS)); m = pt.smooth(0.45, 0.95, h) * (1 - skin.beard_zone(s)) * (1 - ears); r = np.random.default_rng(seed)
    root, n, tx = hair.scatter(p, m, spacing, seed, min_y=1.63); N = len(root); k = pt.smooth(1.705, 1.785, root[:, 1]); edge = pt.smooth(0.80, 0.98, pt.blur(h, s / 90)[tuple(np.clip((tx[:, ::-1] * s).astype(int), 0, s - 1).T)]); front = pt.smooth(0.045, 0.095, root[:, 2]) * k
    away = root - np.array(crown); away[:, 2] += 0.02; flow = away + np.array([0, -0.02, 0.055]) * k[:, None] + np.array([0, -0.05, -0.02]) * (1 - k)[:, None] + r.normal(0, 0.03 * messy, away.shape); rise = np.stack([root[:, 0] * 0.6 + r.normal(0, 0.03, N), np.full(N, 0.10), np.full(N, 0.02)], 1); w = (front * up)[:, None]; flow = hair.along(flow * (1 - w) + rise * w, n)
    long = (sides + (top - sides) * k) * (0.55 + 0.45 * edge) * r.uniform(0.75, 1.25, N); lift = lie + 6 * k + 30 * front * up + r.normal(0, 7, N); fringe = dict(count=lambda r: int(r.integers(5, 8)), length=(0.7, 1.0), gather=0.1, wave=0.0, thick=(5.0, 1.6), margin=0.10); thin = dict(count=lambda r: int(r.integers(9, 14)), length=(0.5, 1.0), gather=0.2, thick=(3.4, 1.2))
    p.t["hair"] = hair.picture(4, 2, 1024, tones, seed, root=root_tone, count=lambda r: int(r.integers(26, 44)), length=(0.5, 1.0), gather=lambda r: r.uniform(0.10, 0.55), wave=lambda r: r.uniform(0.0, wavy), thick=(4.0, 1.1), cells={4: thin, 5: thin, 6: fringe, 7: fringe})
    cell = np.where(edge > r.random(N), r.integers(4, size=N), 4 + r.integers(2, size=N)); broad = (0.0070 + 0.0045 * k * edge) * wide
    for f, segments in ((k > 0.3, 3), (k <= 0.3, 1)): hair.cards(p, "hair", root[f], n[f], flow[f], long[f], broad[f], lift[f], (4, 2), pull=(0, -0.08, 0), curl=16, segments=segments, twist=0.35 / wide, shade=root_tone * 0.9 if segments > 1 else 0.7, seed=seed, order=cell[f])
    if lashes: hair.lashes(p, "hair", (4, 2), (6, 7))

def cauliflower(p, side=1, swell=0.0042):
    """An ear that has been crushed and healed: the folds are filled in, lumpy, a little thicker."""
    m = p.m; T = mx.tris(m, "_head").astype(int); w = mx.weld(m.verts["pos"]); q = m.verts["pos"].astype(float); c = np.array([side * 0.090, 1.690, -0.004]); d = (q - c) * [side, 1, 1]; k = np.exp(-((d[:, 1] / 0.026) ** 2 + (d[:, 2] / 0.022) ** 2)) * pt.smooth(0.072, 0.080, q[:, 0] * side); e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); e = np.unique(np.sort(w[e], 1), axis=0); n = w.max() + 1; first = np.zeros(n, int); first[w] = np.arange(len(w)); s, kw = q[first].copy(), k[first]
    for _ in range(9): acc, cnt = np.zeros((n, 3)), np.zeros(n); np.add.at(acc, e[:, 0], s[e[:, 1]]); np.add.at(acc, e[:, 1], s[e[:, 0]]); np.add.at(cnt, e[:, 0], 1); np.add.at(cnt, e[:, 1], 1); s += (acc / np.maximum(cnt, 1)[:, None] - s) * (0.55 * kw * (cnt > 0))[:, None]
    lump = pt.noise3(s, 0.011, 2, 4); s += np.array([side, 0.10, 0.25]) * (kw * swell * (0.8 + 0.7 * lump))[:, None]; mx.move(m, s[w])


def belly(p, at, size, softness=0.9):
    """Mark the soft middle that swings a little when he moves (vertex alpha)."""
    m = p.m; q = m.verts["pos"]; k = np.exp(-np.sum(((q - np.array(at)) / size) ** 2, 1)); ids = np.unique(mx.tris(m, "_body").astype(int)); m.verts["color"][ids, 3] = 255 * (1 - softness * k[ids])


# ---------------------------------------------------------------- the six with names
def boone():
    p = Person("boone", "Male_Adult_09", "Male_Adult_07", faces=True, size=2048, hair=False); p.wear("Construction_Male_04", ["shoes"]); cauliflower(p)
    mx.bulk(p.m, build(Neck=(1.09, 1.12), X_Clavicle=(1.10, 1.06), X_UpperArm=(1.10, 1.10), X_Forearm=(1.07, 1.07), X_Hand=(1.05, 1.03), X_Thigh=(1.05, 1.05), Spine2=(1.05, 1.04)))
    mx.swell(p.m, [((s * 0.075, 1.500, -0.030), (0.05, 0.035, 0.05), 0.010) for s in (-1, 1)] + [((s * 0.205, 1.440, 0.0), 0.055, 0.007) for s in (-1, 1)] + [((s * 0.085, 1.340, 0.11), (0.07, 0.05, 0.05), 0.008) for s in (-1, 1)]); p.refine(solid_parts)
    skin.basic(p, (186, 131, 95)); dark = (30, 22, 19); cut = [(0.577, 0.230), (0.584, 0.248), (0.589, 0.266)]
    [skin.calm(p, e, 0.05, 0.075, 0.5) for e in skin.EARS]; skin.calm(p, (0.5, 0.345), 0.05, 0.05, 0.5); skin.scalp(p, dark); skin.pores(p, 0.55, 0.6); skin.stubble(p, (38, 28, 25), 0.55); skin.brows(p, dark, 0.85, gap=(cut, 0.0042)); skin.scar(p, cut); skin.eyes(p, ((58, 33, 17), (112, 68, 32)))
    crop(p, [(26, 19, 17), (44, 32, 27), (62, 45, 36)])
    p.scrub((0.42, 0.50, 0.60, 0.85), threshold=0.05); p.scrub((0.07, 0.72, 0.14, 0.84)); p.scrub((0.048, 0.083, 0.118, 0.131)); p.scrub((0.884, 0.085, 0.956, 0.134)); p.dye("shoes", (74, 52, 38)); p.dye("legs", (60, 73, 90), 0.35, 1.05); p.dye("torso", (44, 45, 50), 0.2); p.dye("sleeves", (44, 45, 50), 0.2)
    wear.fabric(p, ["torso", "sleeves"], weave=0.12); wear.fabric(p, ["legs"]); wear.stitching(p); wear.leather(p); skin.arms(p); wear.dust(p); wear.tape(p)
    return p.finish(SHAPE("boone"), 1.005, FROZEN("boone"))

def truck():
    p = Person("truck", "Delivery_Male_01", faces=True, size=2048, hair=False); wear.roll_sleeves(p); p.scrub((0.07, 0.72, 0.14, 0.84)); p.settle(BrowInnerUp=0.30, CheekSquint=0.35, MouthSmile=0.18)
    mx.bulk(p.m, build(X_Forearm=(1.26, 1.26), X_Hand=(1.12, 1.08), Spine=(1.04, 1.06), Spine1=(1.05, 1.05), Neck=(1.06, 1.08)))
    mx.swell(p.m, [((0, 1.115, 0.10), (0.17, 0.115, 0.14), 0.055, (0, -0.22, 1)), ((0, 1.10, 0.0), (0.30, 0.09, 0.20), 0.014)], "_body"); mx.swell(p.m, [((k * 0.056, 1.652, 0.095), (0.030, 0.034, 0.045), 0.0075) for k in (-1, 1)], "_head"); p.refine(solid_parts); belly(p, (0, 1.11, 0.20), (0.15, 0.11, 0.13))
    s = 2048; x, y = skin.grid(s); both = lambda half: half + [(1 - a, b) for a, b in reversed(half)]; wide = lambda a, k: np.clip(pt.blur(a, k) * 2.6, 0, 1); deep, red = ((84, 28, 8), (170, 72, 22), (222, 122, 50)), ((140, 54, 16), (212, 102, 34), (246, 166, 84)); skin.basic(p, (216, 152, 126))
    # The beard's outline on the picture, the part of it that hides the skin, and the edge of the beanie.
    zone = pt.region(s, both([(0.500, 0.582), (0.360, 0.558), (0.288, 0.49), (0.272, 0.40), (0.292, 0.325), (0.322, 0.335), (0.338, 0.368), (0.372, 0.392), (0.420, 0.390), (0.441, 0.372), (0.468, 0.361), (0.500, 0.364)]), 0.006) * (1 - skin.blob(s, hair.MOUTH, 0.062, 0.021, 0.3)); thick = pt.blur(zone, 5) * (1 - skin.blob(s, (0.5, 0.408), 0.068, 0.023, 0.35)) * pt.smooth(0.0, 1.0, pt.blur(zone, 12) * 1.6 - 0.5)
    below = pt.region(s, both([(-0.01, 1.01), (-0.01, 0.366), (0.20, 0.366), (0.24, 0.343), (0.284, 0.321), (0.3227, 0.278), (0.3316, 0.245), (0.373, 0.221), (0.500, 0.183)]), 0.0015); ears = np.maximum(*(skin.blob(s, e, 0.034, 0.062, 0.3) for e in skin.EARS)); locks = pt.smooth(0.05, 0.35, pt.blur(p.head["hair"], s / 110)) * (y > 0.27) * (np.abs(x - 0.5) > 0.12)
    skin.clean(p, skin.blob(s, (0.5, 0.275), 0.190, 0.130, 0.12) * below * (1 - np.clip(wide(zone, 20) + pt.region(s, both([(0.27, 0.42), (0.27, 0.30), (0.3227, 0.270), (0.336, 0.30), (0.345, 0.42)]), 0.004), 0, 1)))
    skin.rehair(p, deep, np.clip(wide(zone, 26) + locks, 0, 1) * below * (1 - ears), thick); skin.rehair(p, red, wide(skin.brow_area(s), 16))
    skin.flush(p, 0.36); skin.freckles(p, 0.26); skin.pores(p, 0.65, 0.8); skin.lines(p, [skin.CROW, skin.FOREHEAD[:2], skin.BAGS[:1]], 0.32); skin.brows(p, red[1], 0.9, length=18); skin.eyes(p, ((52, 74, 84), (122, 150, 152))); hair.full_beard(p, zone); hair.beard_cards(p, zone, red)
    p.dye("shoes", (40, 38, 37)); p.dye("legs", (70, 86, 102), 0.4); wear.fabric(p, ["torso", "sleeves"], weave=0.25, fade=0.12); wear.fabric(p, ["legs"]); wear.leather(p); skin.arms(p, (190, 104, 52), 0.45, 0.6); wear.dust(p); wear.sweat(p); props.hair_tie(p)
    return p.finish(SHAPE("truck"), 1.085, FROZEN("truck"))

def lonnie():
    p = Person("lonnie", "Wood_Male_01", "Male_Adult_06", faces=True, size=2048, hair=False); p.scrub((0.1, 0.60, 0.9, 0.70), "head", threshold=0.10); p.flatten((0.1, 0.60, 0.9, 0.72), "head"); p.settle(BrowInnerUp=0.30, MouthSmile=0.12)
    # Hollow cheeks, small chin, big nose and ears: all bone and talk.
    mx.swell(p.m, [((k * 0.052, 1.628, 0.098), (0.024, 0.034, 0.040), -0.0065) for k in (-1, 1)] + [((k * 0.090, 1.692, -0.008), (0.016, 0.042, 0.026), 0.009, (k, 0, 0.2)) for k in (-1, 1)] + [((0, 1.655, 0.166), (0.016, 0.026, 0.026), 0.0045), ((0, 1.562, 0.135), (0.034, 0.020, 0.030), -0.0045)], "_head")
    cap, t = props.ball_cap(p, tilt=16, up=0.012, back=0.012, grow=1.04); p.add(cap, "cap", t); p.add(props.pencil(p), "pencil", props.pencil_pictures()); p.refine(solid_parts); props.press(p, "cap")
    s = 2048; brown = [(40, 28, 20), (72, 50, 34), (106, 78, 54)]; skin.basic(p, (208, 152, 120)); skin.hat_line(p, 0.200, 0.09); skin.pores(p, 0.5, 0.6); skin.freckles(p, 0.18); skin.flush(p, 0.18); skin.brows(p, brown[0], 0.65); skin.eyes(p, ((62, 60, 34), (132, 124, 76)))
    skin.scalp(p, brown[0]); patchy = skin.moustache_zone(s) * np.clip(0.55 + 1.1 * pt.noise(s, 26, 9, 2), 0, 1); skin.stubble(p, brown[0], 0.7, 11, zone=patchy, per=16); skin.stubble(p, brown[0], 0.30, 5, zone=skin.beard_zone(s) * np.clip(0.2 + 1.2 * pt.noise(s, 70, 4, 2), 0, 1), per=34)
    crop(p, brown, top=0.034, sides=0.030, spacing=0.0056, messy=0.9, up=0.1, wavy=0.10, lie=15, wide=1.25); hair.moustache(p, "hair", (4, 2), (4, 5), wide=0.050, long=0.007, width=0.0075, patchy=0.55, seed=5); props.tuck_hair(p, "cap", clear=props.PENCIL)
    legs = p.where("legs") * (1 - wear.belt(p)); wear.even(p, ["torso", "sleeves"], 0.4)
    for k in ("torso", "sleeves"): p.dye(k, (142, 168, 168), 0.1, 0.9)
    wear.two_tone(p, (74, 92, 104)); p.dye(legs, (74, 86, 104), 0.35); p.dye("shoes", (86, 60, 42), 0.3); wear.belt(p, (74, 50, 34)); wear.fabric(p, ["torso", "sleeves"], weave=0.22, fade=0.14); wear.fabric(p, ["legs"]); wear.leather(p); skin.arms(p, brown[1], 0.25, 0.8); wear.dust(p, 0.38); wear.sweat(p, 0.045, 0.06, 0.25); props.snaps(p); return p.finish(WIRY, 0.985)

def strother():
    p = Person("strother", "Wood_Male_01", "Male_Adult_03", faces=True, size=2048, hair=False); p.settle(MouthSmile=0.14, EyeSquint=0.25, BrowInnerUp=0.10)
    mx.swell(p.m, [((k * 0.052, 1.592, 0.075), (0.026, 0.026, 0.045), 0.0035) for k in (-1, 1)], "_head"); p.refine(solid_parts); s = 2048; white = [(136, 130, 121), (190, 184, 174), (232, 228, 220)]
    skin.basic(p, (202, 150, 122)); skin.hat_line(p, 0.200, 0.11); skin.pores(p, 0.7, 1.0); skin.freckles(p, 0.16, (142, 90, 64)); skin.flush(p, 0.16); skin.lines(p, [skin.CROW, skin.BAGS, skin.FOREHEAD, skin.FROWN, skin.FOLDS, skin.NECK], 0.62); skin.eyes(p, ((66, 86, 100), (142, 164, 174)), white=(200, 186, 170), red=0.5)
    skin.rehair(p, white, skin.brow_area(s, 0.010)); skin.brows(p, white[2], 0.8, length=17); skin.scalp(p, white[1]); crop(p, white, top=0.016, sides=0.012, messy=0.15, up=0.0, lie=18)
    skin.stubble(p, white[2], 0.55, 12, zone=skin.moustache_zone(s), per=8); hair.moustache(p, "hair", (4, 2), range(4), rows=((0.3700, 0.012, 36), (0.3755, 0.012, 38), (0.3805, 0.010, 34)), wide=0.056, long=0.008, width=0.0085); hat = props.cowboy_hat(p); p.add(hat, "hat", props.hat_pictures()); props.tuck_hair(p, "hat")
    legs = p.where("legs") * (1 - wear.belt(p)); wear.even(p, ["torso", "sleeves"], 0.75); wear.even(p, ["legs"], 0.6)
    for k in ("torso", "sleeves"): p.dye(k, (234, 231, 222), 0.05, 0.75)
    p.dye(legs, (50, 58, 74), 0.05, 0.8); wear.belt(p, (60, 36, 22)); wear.western_boots(p, (74, 42, 26)); wear.fabric(p, ["torso", "sleeves"], 0.82, weave=0.12, fade=0.05); wear.fabric(p, ["legs"], weave=0.2, fade=0.04); wear.crease(p); skin.arms(p, white[1], 0.35, 1.2); wear.dust(p, 0.12, knees=0.0, height=0.2, boots=0.1); props.snaps(p, buckle=1.0); return p.finish(None, 1.0)

def wyatt():
    p = Person("wyatt", "Construction_Male_03", "Male_Adult_01", faces=True, size=2048, hair=False); p.wear("Wood_Male_01", ["skin"]); p.settle(BrowInnerUp=0.35, EyeWide=0.12)
    mx.swell(p.m, [((k * 0.058, 1.590, 0.060), (0.026, 0.030, 0.045), -0.006) for k in (-1, 1)] + [((k * 0.044, 1.632, 0.105), (0.022, 0.024, 0.03), 0.0025) for k in (-1, 1)] + [((k * 0.090, 1.692, -0.008), (0.016, 0.042, 0.026), 0.006, (k, 0, 0.2)) for k in (-1, 1)], "_head"); p.refine(solid_parts); s = 2048; sand = [(72, 50, 32), (120, 88, 56), (170, 132, 90)]
    skin.basic(p, (220, 166, 138)); skin.scalp(p, (92, 66, 44)); y = skin.grid(s)[1]; skin.rehair(p, sand, np.maximum(*(skin.blob(s, e, 0.062, 0.095, 0.2) for e in skin.EARS)) * pt.smooth(0.45, 0.8, pt.blur(p.head["hair"], 6)) * (y < 0.352)); skin.rest(p, 0.6); skin.pores(p, 0.35, 0.35); skin.freckles(p, 0.34, (166, 98, 66)); skin.flush(p, 0.20); skin.brows(p, sand[0], 0.5, thick=0.8); skin.eyes(p, ((62, 84, 88), (134, 160, 156)), red=0.2)
    crop(p, sand, top=0.046, sides=0.026, spacing=0.0066, messy=0.6, up=0.08, wavy=0.05, lie=7, wide=1.8, root_tone=0.72)
    for box in RED_TAB(.87, .13) + RED_TAB(.46, .625): p.scrub(box)
    for k in ("torso", "sleeves", "legs"): p.dye(k, (152, 130, 96), 0.05, 0.85)
    y = skin.grid(s)[1]; under = p.where("torso") * (y > 0.720) * (y < 0.850); p.dye(under, (188, 184, 174), 0.0, 0.8); p.dye("shoes", (92, 66, 44), 0.3); wear.fabric(p, ["torso", "sleeves", "legs"], weave=0.3, fade=0.14); wear.leather(p); skin.arms(p, sand[1], 0.2, 0.6); wear.dust(p, 0.45); wear.grease(p, 0.75); return p.finish(THIN, 0.965)

def ofelia():
    p = Person("ofelia", "Female_Adult_01", "Female_Adult_02", faces=True, size=2048); s = 2048; chain = [(0.0, 0.565), (0.07, 0.574), (0.17, 0.603), (0.285, 0.647), (0.37, 0.676), (0.43, 0.690), (0.50, 0.693)]; p.scrub(pt.line(s, chain, 0.016, 0.3) + pt.line(s, [(1 - x, y) for x, y in chain], 0.016, 0.3), "head"); p.drop((0.14, 0.69, 0.185, 0.77), k="head"); p.settle(MouthSmile=0.20, BrowInnerUp=0.15); p.refine(solid_parts)
    skin.basic(p, (188, 132, 100)); skin.pores(p, 0.55, 0.8); skin.lines(p, [skin.CROW, skin.BAGS, skin.FOREHEAD[:2], skin.FOLDS, skin.NECK], 0.30); skin.freckles(p, 0.14, (120, 74, 52)); skin.brows(p, (40, 28, 23), 0.45, 9, shape=skin.BROW_THIN); skin.eyes(p, ((44, 26, 14), (88, 54, 28))); skin.grey(p)
    wear.even(p, ["torso", "sleeves"], 0.5); p.dye("torso", (104, 118, 134), 0.05, 0.85); p.dye("sleeves", (104, 118, 134), 0.05, 0.85); p.dye("legs", (58, 66, 80), 0.3); wear.fabric(p, ["torso", "sleeves"], weave=0.25, fade=0.12); wear.fabric(p, ["legs"]); wear.leather(p); skin.arms(p, (60, 44, 36), 0.05, 0.7); wear.dust(p, 0.15, knees=0.0); props.apron(p); props.reading_glasses(p); return p.finish(STOUT, 0.955)


# ---------------------------------------------------------------- roughnecks and locals
def crowd(n, body, head=None, tone=None, shape=None, scale=1.0, shoes=None, legs=None, dye={}, scrub=(), more=None):
    p = Person(f"crowd{n:02d}", body, head)
    if legs: p.wear(legs, ["legs"])
    if shoes: p.wear(shoes, ["shoes"])
    skin.basic(p, tone)
    for box in scrub: p.scrub(*box) if isinstance(box[0], tuple) else p.scrub(box)
    for kinds, rgb in dye.items():
        for k in kinds.split(): p.dye(k, rgb, 0.12)
    if more: more(p)
    return p.finish(shape, scale, quality=(85, 88, 80))

RED_TAB = lambda x, y: ((x - 0.02, y - 0.02, x + 0.02, y + 0.03),)
CROWD = {
    1: dict(body="Construction_Male_03", dye={"torso sleeves legs": (134, 112, 80)}, scale=1.01, scrub=RED_TAB(.87, .13) + RED_TAB(.46, .625)),
    2: dict(body="Construction_Male_02", shape=HEAVY, dye={"torso sleeves legs": (66, 74, 84)}, scale=0.99, scrub=RED_TAB(.85, .135) + RED_TAB(.645, .57)),
    3: dict(body="Construction_Male_07", dye={"legs sleeves": (58, 64, 76)}, scale=1.02, scrub=RED_TAB(.845, .135)),
    4: dict(body="Construction_Male_08", dye={"legs sleeves": (92, 82, 66)}, scale=0.97, scrub=RED_TAB(.85, .135)),
    5: dict(body="Male_Adult_12", shoes="Construction_Male_04", scale=1.0),
    6: dict(body="Male_Adult_17", shoes="Construction_Male_01", dye={"sleeves": (74, 30, 30)}, scrub=(((.50, .47, .60, .53),),), scale=0.985),
    7: dict(body="Male_Adult_18", legs="Construction_Male_01", dye={"torso sleeves": (62, 68, 56)}, shape=THIN, scale=1.01),
    8: dict(body="Male_Adult_20", shoes="Construction_Male_02", dye={"torso sleeves": (88, 96, 108)}, shape=STOUT, scale=0.99),
    9: dict(body="Gardener_Male_01", dye={"torso sleeves": (84, 80, 68)}, scale=0.98),
    10: dict(body="Female_Adult_13", scale=0.98),
    11: dict(body="Female_Adult_08", tone=(192, 134, 100), dye={"torso": (48, 48, 52)}, scrub=(((.42, .47, .58, .78), "body", .06),), scale=0.955),
    12: dict(body="Female_Adult_01", dye={"torso": (60, 104, 112)}, scale=0.97),
    13: dict(body="Female_Adult_04", tone=(176, 118, 86), dye={"legs": (62, 72, 88)}, scale=0.985),
    14: dict(body="Construction_Male_01", head="Male_Adult_11", tone=(210, 150, 124), scale=1.005),
}

def solid_parts(p):
    """Refine everything except hair cards, which are flat on purpose."""
    m = p.m; ok = np.ones(len(m.indices) // 3, bool)
    for s in m.subs:
        if s[0].endswith(("_hair", "_beard", "_pencil", "_tie", "_hat", "_snaps", "_glasses", "_apron")): ok[s[1] // 3:(s[1] + s[2]) // 3] = False
    return ok


NAMED = {f.__name__: f for f in (boone, truck, lonnie, strother, wyatt, ofelia)}
ALL = {**NAMED, **{f"crowd{n:02d}": (lambda n=n: crowd(n, **CROWD[n])) for n in CROWD}}

if __name__ == "__main__":
    names = sys.argv[1:] or list(ALL)
    for n in names: ALL[n](); write_materials(os.path.join(OUT, "../materials/characters.txt"), [n])
