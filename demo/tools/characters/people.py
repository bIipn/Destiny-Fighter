"""The cast. Each function is one person: whose body, whose head, what they wear. Run:  python people.py [names...]"""
import os
import sys

import numpy as np

import cloth
import faceblend
import faces
import hair
import hands
import mesh as mx
import paint as pt
import props
import skin
import wear
from person import OUT, Person, write_materials

SHAPE = lambda n: os.path.join(mx.HERE, n + ".shape")
FROZEN = lambda n: mx.Mesh.load(os.path.join(mx.HERE, n + ".skeleton"))
SCENE, FAR = (86, 84, 82, 2), (84, 84, 80, 2)      # picture quality for people who talk and for the crowd: colour, normals, surface, and how much smaller the surface picture is


def build(**bones):
    """A body build in a line: thickness per bone, front-to-back and side-to-side, for people without a .shape file. _ stands for a space."""
    S = np.ones((81, 3))
    for k, (front, side) in bones.items():
        for b in [x + " " + k[2:] for x in "LR"] if k.startswith("X_") else [k.replace("_", " ")]: S[mx.B[b], 1:] = front, side
    return S

WIRY = build(Spine=(.84, .86), Spine1=(.84, .86), Spine2=(.88, .88), Pelvis=(.90, .90), X_UpperArm=(.80, .80), X_Forearm=(.86, .86), X_Thigh=(.84, .84), X_Calf=(.88, .88), X_Clavicle=(.90, .90), Neck=(.88, .88))
THIN = build(Spine=(.92, .92), Spine1=(.90, .91), Spine2=(.92, .92), Pelvis=(.94, .94), X_UpperArm=(.86, .86), X_Forearm=(.90, .90), X_Thigh=(.88, .88), X_Calf=(.90, .90), X_Clavicle=(.94, .94), Neck=(.92, .92))
BOY = THIN.copy(); BOY[[mx.B[k + " Clavicle"] for k in "LR"], 0] = 0.88          # narrow shoulders
HEAVY = build(Spine=(1.30, 1.18), Spine1=(1.26, 1.18), Spine2=(1.12, 1.12), Pelvis=(1.16, 1.14), X_UpperArm=(1.16, 1.16), X_Forearm=(1.10, 1.10), X_Thigh=(1.14, 1.14), X_Calf=(1.08, 1.08), X_Clavicle=(1.08, 1.08), Neck=(1.14, 1.14), Head=(1.03, 1.03))
STOUT = build(Spine=(1.14, 1.10), Spine1=(1.12, 1.10), Spine2=(1.06, 1.06), Pelvis=(1.08, 1.08), X_UpperArm=(1.08, 1.08), X_Thigh=(1.07, 1.07), Neck=(1.06, 1.06))


# ---------------------------------------------------------------- hair
def crop(p, tones, top=0.022, sides=0.010, spacing=0.0044, seed=3, crown=(0.006, 1.800, -0.030), messy=0.35, up=0.6, wavy=0.035, lie=24, wide=1.0, root_tone=0.75, lashes=True, strips=True):
    """A man's haircut: longer on top, shorter at the sides, growing out from the crown. up: how much the front is pushed up instead of falling forward.
    lie: how far hair stands off the head, in degrees; wide: size of the locks; root_tone: how dark hair is at the skin (lower is darker).
    strips: False for very short hair that is only painted on; the strips' picture is made all the same, for a beard."""
    s = p.size["head"]; h = pt.blur(p.head["hair"], s / 300); ears = np.maximum(*(skin.blob(s, e, 0.050, 0.085, 0.1) for e in skin.EARS)); m = pt.smooth(0.45, 0.95, h) * (1 - skin.beard_zone(s)) * (1 - ears); r = np.random.default_rng(seed)
    root, n, tx = hair.scatter(p, m, spacing, seed, min_y=1.63); N = len(root); k = pt.smooth(1.705, 1.785, root[:, 1]); edge = pt.smooth(0.80, 0.98, pt.blur(h, s / 90)[tuple(np.clip((tx[:, ::-1] * s).astype(int), 0, s - 1).T)]); front = pt.smooth(0.045, 0.095, root[:, 2]) * k
    away = root - np.array(crown); away[:, 2] += 0.02; flow = away + np.array([0, -0.02, 0.055]) * k[:, None] + np.array([0, -0.05, -0.02]) * (1 - k)[:, None] + r.normal(0, 0.03 * messy, away.shape); rise = np.stack([root[:, 0] * 0.6 + r.normal(0, 0.03, N), np.full(N, 0.10), np.full(N, 0.02)], 1); w = (front * up)[:, None]; flow = hair.along(flow * (1 - w) + rise * w, n)
    long = (sides + (top - sides) * k) * (0.55 + 0.45 * edge) * r.uniform(0.75, 1.25, N); lift = lie + 6 * k + 30 * front * up + r.normal(0, 7, N); fringe = dict(count=lambda r: int(r.integers(5, 8)), length=(0.7, 1.0), gather=0.1, wave=0.0, thick=(5.0, 1.6), margin=0.10, start=0); thin = dict(count=lambda r: int(r.integers(9, 14)), length=(0.5, 1.0), gather=0.2, thick=(3.4, 1.2))
    p.t["hair"] = hair.picture(4, 2, 1024, tones, seed, root=root_tone, count=lambda r: int(r.integers(26, 44)), length=(0.5, 1.0), gather=lambda r: r.uniform(0.10, 0.55), wave=lambda r: r.uniform(0.0, wavy), thick=(4.0, 1.1), cells={4: thin, 5: thin, 6: fringe, 7: fringe})
    cell = np.where(edge > r.random(N), r.integers(4, size=N), 4 + r.integers(2, size=N)); broad = (0.0070 + 0.0045 * k * edge) * wide
    for f, segments in ((k > 0.3, 3), (k <= 0.3, 1)) if strips else (): hair.cards(p, "hair", root[f], n[f], flow[f], long[f], broad[f], lift[f], (4, 2), pull=(0, -0.08, 0), curl=16, segments=segments, twist=0.35 / wide, shade=root_tone * 0.9 if segments > 1 else 0.7, seed=seed, order=cell[f], clear=True)
    if lashes: hair.lashes(p, "hair", (4, 2), (6, 7))

def cauliflower(p, side=1, swell=0.0042):
    """An ear that has been crushed and healed: the folds are filled in, lumpy, a little thicker."""
    m = p.m; T = mx.tris(m, "_head").astype(int); w = mx.weld(m.verts["pos"]); q = m.verts["pos"].astype(float); c = np.array([side * 0.090, 1.690, -0.004]); d = (q - c) * [side, 1, 1]; k = np.exp(-((d[:, 1] / 0.026) ** 2 + (d[:, 2] / 0.022) ** 2)) * pt.smooth(0.072, 0.080, q[:, 0] * side); e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); e = np.unique(np.sort(w[e], 1), axis=0); n = w.max() + 1; first = np.zeros(n, int); first[w] = np.arange(len(w)); s, kw = q[first].copy(), k[first]
    for _ in range(9): acc, cnt = np.zeros((n, 3)), np.zeros(n); np.add.at(acc, e[:, 0], s[e[:, 1]]); np.add.at(acc, e[:, 1], s[e[:, 0]]); np.add.at(cnt, e[:, 0], 1); np.add.at(cnt, e[:, 1], 1); s += (acc / np.maximum(cnt, 1)[:, None] - s) * (0.55 * kw * (cnt > 0))[:, None]
    lump = pt.noise3(s, 0.011, 2, 4); s += np.array([side, 0.10, 0.25]) * (kw * swell * (0.8 + 0.7 * lump))[:, None]; mx.move(m, s[w])


def loose(p, rgb, shade=0.45):
    """The loose strands of a photographed hairdo get the one brown of the hair around them and little light: they would hang there in pale bands."""
    m = p.m; c = p.t["hair"]["color"]; on = (c[..., 3] > 0.5).astype(np.float32); light = pt.luma(c[..., :3]); k = np.clip(0.45 + 0.55 * light / np.maximum(pt.blur_in(light, on, 10), 0.02), 0.5, 1.7); c[..., :3] = np.clip(np.array(rgb, np.float32) / 255 * np.where(on > 0, k, 1)[..., None], 0, 1)
    ids = np.unique(mx.tris(m, "_hair").astype(int)); m.verts["color"][ids, 0] = m.verts["color"][ids, 0] * shade

def round_tail(p, rgb=(38, 30, 25)):
    """Light a ponytail like a round, dull bundle of hair: its few flat sides would flash white one at a time in the headlights. Call it last: chains and collars feel their way along the old surface.
    rgb: the one brown of the loose hair around it, which would otherwise hang there in pale bands."""
    m = p.m; T = mx.tris(m, "_head").astype(int); ids = np.unique(T[skin.head_parts(p) == 4]); q = m.verts["pos"][ids].astype(float); y = np.linspace(q[:, 1].min(), q[:, 1].max(), 9); mid = np.array([q[np.argsort(np.abs(q[:, 1] - v))[:max(len(q) // 6, 4)]].mean(0) for v in y]); c = np.stack([np.interp(q[:, 1], y, mid[:, k]) for k in range(3)], 1); n = (q - c) * [1, 0.15, 1]
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6); n = 0.75 * n + 0.25 * m.verts["normal"][ids]; m.verts["normal"][ids] = n / np.linalg.norm(n, axis=1, keepdims=True)
    t = p.t["head"]; k = pt.blur(p.head["tail"], 2); t["rough"] = np.maximum(t["rough"], k); t["cavity"] = t.get("cavity", 1.0) * (1 - 0.42 * k)
    loose(p, rgb)


def belly(p, at, size, softness=0.9):
    """Mark the soft middle that swings a little when he moves (vertex alpha)."""
    m = p.m; q = m.verts["pos"]; k = np.exp(-np.sum(((q - np.array(at)) / size) ** 2, 1)); ids = np.unique(mx.tris(m, "_body").astype(int)); m.verts["color"][ids, 3] = 255 * (1 - softness * k[ids])


TAB = lambda x, y: ((x - 0.02, y - 0.02, x + 0.02, y + 0.03),)      # the small red label on work clothes

def plain_boots(p):
    """The boots of Construction_Male_04 carry an embossed name on both sides: smooth it away."""
    for x0, x1 in ((0.249, 0.278), (0.322, 0.353), (0.647, 0.678), (0.722, 0.753)): p.flatten((x0, 0.955, x1, 0.985))


# ---------------------------------------------------------------- the six with names
def boone():
    import whiskers                                       # not at the top: whiskers needs crop from here
    p = Person("boone", "Male_Adult_09", "Male_Adult_07", faces=True, size=2048, hair=False); p.wear("Construction_Male_04", ["shoes"]); plain_boots(p); cauliflower(p)
    mx.bulk(p.m, build(Neck=(1.09, 1.12), X_Clavicle=(1.10, 1.06), X_UpperArm=(1.10, 1.10), X_Forearm=(1.07, 1.07), X_Hand=(1.05, 1.03), X_Thigh=(1.05, 1.05), Spine2=(1.05, 1.04)))
    mx.swell(p.m, [((s * 0.075, 1.500, -0.030), (0.05, 0.035, 0.05), 0.010) for s in (-1, 1)] + [((s * 0.205, 1.440, 0.0), 0.055, 0.007) for s in (-1, 1)] + [((s * 0.085, 1.340, 0.11), (0.07, 0.05, 0.05), 0.008) for s in (-1, 1)]); p.refine(solid_parts)
    skin.basic(p, (186, 131, 95)); dark = (30, 22, 19); black = [(26, 19, 17), (44, 32, 27), (62, 45, 36)]; cut = [(0.577, 0.230), (0.584, 0.248), (0.589, 0.266)]
    [skin.calm(p, e, 0.05, 0.075, 0.5) for e in skin.EARS]; skin.calm(p, (0.5, 0.345), 0.05, 0.05, 0.5); skin.scalp(p, dark); whiskers.tidy(p); whiskers.sideburns(p); skin.nape(p); skin.alive(p, 0.7); u = skin.grid(p.size["head"])[0]; line = [(0.500, 0.0), (0.4780, 0.1300), (0.4600, 0.1400), (0.4400, 0.1465), (0.4200, 0.1495), (0.4000, 0.1515), (0.3820, 0.1545), (0.3670, 0.1610), (0.3560, 0.1720), (0.3480, 0.1880), (0.3430, 0.2090), (0.3360, 0.2360), (0.3270, 0.2620)] + whiskers.BURN[12:]
    skin.only(p, pt.smooth(0.235, 0.305, np.minimum(u, 1 - u)), lambda: (whiskers.thatch(p, [(33, 24, 21), (54, 39, 32), (78, 56, 45)], line, soft=0.016, thinner=0.60, fade=0.022, seed=29), whiskers.faded(p, 0.48)))       # a new hairline in front; behind the ears the photographed fade stays
    whiskers.under(p, (46, 34, 28))
    skin.soften(p, [(0.447, 0.231, 0.045, 0.024), (0.553, 0.231, 0.045, 0.024)]); skin.pores(p, 0.6, 0.6); skin.stubble(p, (54, 40, 34), 0.55); skin.lines(p, [skin.CROW, skin.FOREHEAD[:2], skin.FROWN, skin.FOLDS], 0.26); skin.tired(p, 0.45); skin.brows(p, dark, 0.85, gap=(cut, 0.0042)); skin.scar(p, cut); skin.eyes(p, ((58, 33, 17), (112, 68, 32)))
    whiskers.cut(p, whiskers.calm(black), top=0.023, sides=0.010, messy=0.5)
    p.scrub((0.42, 0.50, 0.60, 0.85), threshold=0.05); p.scrub((0.07, 0.72, 0.14, 0.84)); p.scrub((0.048, 0.083, 0.118, 0.131)); p.scrub((0.884, 0.085, 0.956, 0.134)); p.dye("shoes", (74, 52, 38)); p.dye("legs", (60, 73, 90), 0.35, 1.05); p.dye("torso", (44, 45, 50), 0.2); p.dye("sleeves", (44, 45, 50), 0.2)
    wear.fabric(p, ["torso", "sleeves"], weave=0.12); wear.fabric(p, ["legs"]); wear.folds(p, amount=1.3, deep=0.0036); wear.stitching(p); wear.leather(p); skin.arms(p); hands.knuckles(p); wear.dust(p); wear.tape(p)
    faces.expressive(p.m)
    return p.finish(SHAPE("boone"), 1.005, FROZEN("boone"))

def truck():
    p = Person("truck", "Delivery_Male_01", faces=True, size=2048, hair=False); wear.roll_sleeves(p); p.scrub((0.07, 0.72, 0.14, 0.84)); p.settle(BrowInnerUp=0.30, CheekSquint=0.35, MouthSmile=0.18)
    mx.bulk(p.m, build(X_Forearm=(1.26, 1.26), X_Hand=(1.12, 1.08), Spine=(1.04, 1.06), Spine1=(1.05, 1.05), Neck=(1.06, 1.08)))
    mx.swell(p.m, [((0, 1.115, 0.10), (0.17, 0.115, 0.14), 0.055, (0, -0.22, 1)), ((0, 1.10, 0.0), (0.30, 0.09, 0.20), 0.014)], "_body"); mx.swell(p.m, [((k * 0.056, 1.652, 0.095), (0.030, 0.034, 0.045), 0.0075) for k in (-1, 1)], "_head"); p.refine(solid_parts); belly(p, (0, 1.11, 0.20), (0.15, 0.11, 0.13))
    s = 2048; x, y = skin.grid(s); both = lambda half: half + [(1 - a, b) for a, b in reversed(half)]; wide = lambda a, k: np.clip(pt.blur(a, k) * 2.6, 0, 1); deep, red = ((66, 28, 13), (142, 68, 31), (198, 114, 60)), ((114, 50, 22), (184, 96, 46), (228, 166, 104)); skin.basic(p, (204, 146, 116), ivory=(172, 153, 120))
    # The beard's outline on the picture, the part of it that hides the skin, and the edge of the beanie.
    zone = pt.region(s, both([(0.500, 0.582), (0.360, 0.558), (0.288, 0.49), (0.272, 0.40), (0.292, 0.325), (0.322, 0.335), (0.338, 0.368), (0.372, 0.392), (0.420, 0.390), (0.441, 0.372), (0.468, 0.361), (0.500, 0.364)]), 0.006) * (1 - skin.blob(s, hair.MOUTH, 0.062, 0.021, 0.3)); thick = pt.blur(zone, 5) * (1 - skin.blob(s, (0.5, 0.408), 0.068, 0.023, 0.35)) * pt.smooth(0.0, 1.0, pt.blur(zone, 12) * 1.6 - 0.5)
    below = pt.region(s, both([(-0.01, 1.01), (-0.01, 0.366), (0.20, 0.366), (0.24, 0.343), (0.284, 0.321), (0.3227, 0.278), (0.3316, 0.245), (0.373, 0.219), (0.430, 0.1978), (0.460, 0.1866), (0.480, 0.1810), (0.500, 0.1788)]), 0.0015); ears = np.maximum(*(skin.blob(s, e, 0.034, 0.062, 0.3) for e in skin.EARS)); locks = pt.smooth(0.05, 0.35, pt.blur(p.head["hair"], s / 110)) * (y > 0.27) * (np.abs(x - 0.5) > 0.12)
    skin.clean(p, skin.blob(s, (0.5, 0.275), 0.190, 0.130, 0.12) * below * (1 - np.clip(wide(zone, 20) + pt.region(s, both([(0.27, 0.42), (0.27, 0.30), (0.3227, 0.270), (0.336, 0.30), (0.345, 0.42)]), 0.004), 0, 1)))
    skin.rehair(p, deep, np.clip(wide(zone, 26) + locks, 0, 1) * below * (1 - ears), thick); skin.rehair(p, red, wide(skin.brow_area(s), 16))
    skin.nape(p, 0.435); skin.alive(p, 1.3); skin.flush(p, 0.26, places=((0.5, 0.330, 0.200, 0.050), (0.5, 0.345, 0.05, 0.05), (0.395, 0.345, 0.075, 0.045), (0.605, 0.345, 0.075, 0.045), (0.5, 0.215, 0.15, 0.030))); skin.freckles(p, 0.38); skin.pores(p, 0.9, 1.1); skin.lines(p, [skin.CROW, skin.FOREHEAD, skin.FROWN, skin.BAGS], 0.55); skin.tired(p, 0.7); skin.brows(p, deep[1], 0.85, length=18); skin.eyes(p, ((56, 68, 72), (112, 130, 130))); hair.full_beard(p, zone); hair.beard_cards(p, zone, red, base=0.58)
    p.dye("shoes", (25, 24, 24)); p.dye("legs", (70, 86, 102), 0.4); p.dye("torso", (128, 30, 30), 0.75); p.dye("sleeves", (128, 30, 30), 0.75); wear.fabric(p, ["torso", "sleeves"], weave=0.25, fade=0.12); wear.folds(p, amount=1.1, deep=0.0036); wear.fabric(p, ["legs"]); wear.leather(p); skin.arms(p, (168, 98, 56), 0.75, 1.0); hands.knuckles(p, 0.8); wear.dust(p, boots=0.12); wear.sweat(p); props.hair_tie(p); p.keep_light((0.33, 0.17, 0.67, 0.28)); p.head["face"] = p.head["face"] * below     # wool is no hair: skin.hair_shade
    faces.expressive(p.m)
    p.sway = (1.075, 1.45); return p.finish(SHAPE("truck"), 1.085, FROZEN("truck"))

def lonnie():
    p = Person("lonnie", "Wood_Male_01", "Male_Adult_06", faces=True, size=2048, hair=False); faces.softer_vowels(p.m); p.scrub((0.1, 0.60, 0.9, 0.70), "head", threshold=0.10); p.flatten((0.1, 0.60, 0.9, 0.72), "head"); p.settle(BrowInnerUp=0.30, MouthSmile=0.12)
    # Hollow cheeks, small chin, big nose and ears: all bone and talk.
    mx.swell(p.m, [((k * 0.052, 1.628, 0.098), (0.024, 0.034, 0.040), -0.0065, (k, 0, 0.8)) for k in (-1, 1)] + [((k * 0.090, 1.692, -0.008), (0.016, 0.042, 0.026), 0.009, (k, 0, 0.2)) for k in (-1, 1)] + [((0, 1.655, 0.166), (0.016, 0.026, 0.026), 0.0045), ((0, 1.562, 0.135), (0.034, 0.020, 0.030), -0.0040, (0, 0, 1))], "_head")
    cap, t = props.ball_cap(p, tilt=16, up=0.012, back=0.012, grow=1.04); p.add(cap, "cap", t); p.add(props.pencil(p), "pencil", props.pencil_pictures()); p.refine(solid_parts); props.press(p, "cap")
    s = 2048; brown = [(40, 28, 20), (72, 50, 34), (106, 78, 54)]; skin.basic(p, (206, 150, 118)); y = skin.grid(s)[1]; skin.clean(p, pt.smooth(0.580, 0.600, y) * pt.smooth(0.74, 0.72, y)); skin.hat_line(p, 0.200, 0.06); skin.alive(p, 0.6, 0.12); skin.pores(p, 0.6, 0.7); skin.lines(p, [skin.CROW, skin.FOREHEAD[:2], skin.FOLDS], 0.24); skin.tired(p, 0.6); skin.freckles(p, 0.18); skin.brows(p, brown[0], 0.65); skin.eyes(p, ((62, 60, 34), (132, 124, 76)))
    skin.scalp(p, brown[0]); patchy = skin.moustache_zone(s) * np.clip(0.55 + 1.1 * pt.noise(s, 26, 9, 2), 0, 1); skin.stubble(p, brown[1], 0.75, 9, zone=patchy, per=9); skin.stubble(p, brown[0], 0.30, 5, zone=skin.beard_zone(s) * np.clip(0.2 + 1.2 * pt.noise(s, 70, 4, 2), 0, 1), per=34); skin.trim(p, brown, amount=0.5)
    crop(p, brown, top=0.034, sides=0.030, spacing=0.0056, messy=0.9, up=0.1, wavy=0.10, lie=15, wide=1.25); hair.moustache(p, "hair", (4, 2), (4, 5), wide=0.050, long=0.006, width=0.0060, patchy=0.72, seed=5); props.tuck_hair(p, "cap", clear=props.PENCIL)
    legs = p.where("legs") * (1 - wear.belt(p)); wear.even(p, ["torso", "sleeves"], 0.4)
    for k in ("torso", "sleeves"): p.dye(k, (142, 168, 168), 0.1, 0.9)
    wear.two_tone(p, (74, 92, 104)); p.dye(legs, (74, 86, 104), 0.35); p.dye("shoes", (86, 60, 42), 0.3); wear.belt(p, (74, 50, 34)); wear.fabric(p, ["torso", "sleeves"], weave=0.22, fade=0.14); wear.folds(p, amount=0.8); wear.fabric(p, ["legs"]); wear.leather(p); skin.arms(p, brown[1], 0.25, 0.8); hands.knuckles(p); wear.dust(p, 0.38); wear.sweat(p, 0.045, 0.06, 0.25); props.snaps(p); faces.expressive(p.m); return p.finish(WIRY, 0.985, quality=SCENE)

def strother():
    p = Person("strother", "Wood_Male_01", "Male_Adult_03", faces=True, size=2048, hair=False); faces.softer_vowels(p.m); p.settle(MouthSmile=0.14, EyeSquint=0.38, BrowInnerUp=0.06)
    mx.swell(p.m, [((k * 0.052, 1.592, 0.075), (0.026, 0.026, 0.045), 0.0035) for k in (-1, 1)], "_head"); p.refine(solid_parts); s = 2048; white = [(136, 130, 121), (190, 184, 174), (232, 228, 220)]
    skin.basic(p, (202, 150, 122), grey=True); skin.hat_line(p, 0.200, 0.11); skin.alive(p, 0.8, 0.12); skin.pores(p, 0.7, 1.0); skin.freckles(p, 0.16, (142, 90, 64)); skin.tired(p, 0.4); skin.lines(p, [skin.CROW, skin.BAGS, skin.FOREHEAD, skin.FROWN, skin.FOLDS, skin.NECK], 0.62); skin.eyes(p, ((66, 78, 86), (126, 140, 144)), white=(192, 178, 162), red=0.5)
    skin.rehair(p, white, skin.brow_area(s, 0.010)); skin.brows(p, white[2], 0.8, length=17); skin.whiten(p, white); crop(p, white, root_tone=1.0, strips=False)
    skin.stubble(p, white[2], 0.55, 12, zone=skin.moustache_zone(s), per=8); hair.moustache(p, "hair", (4, 2), range(4), rows=((0.3625, 0.006, 40), (0.3660, 0.009, 42), (0.3705, 0.012, 40), (0.3755, 0.012, 38), (0.3805, 0.010, 34)), wide=0.056, long=0.008, width=0.0075, shade=0.95); hat = props.cowboy_hat(p); p.add(hat, "hat", props.hat_pictures())
    legs = p.where("legs") * (1 - wear.belt(p)); wear.even(p, ["torso", "sleeves"], 0.75); wear.even(p, ["legs"], 0.6)
    for k in ("torso", "sleeves"): p.dye(k, (234, 231, 222), 0.05, 0.75)
    p.dye(legs, (50, 58, 74), 0.05, 0.8); wear.belt(p, (60, 36, 22)); wear.western_boots(p, (74, 42, 26)); wear.fabric(p, ["torso", "sleeves"], 0.82, weave=0.12, fade=0.05); wear.fabric(p, ["legs"], weave=0.2, fade=0.04); wear.crease(p); wear.folds(p, amount=0.6); skin.arms(p, white[1], 0.35, 1.2); hands.knuckles(p, 0.7, 1.3); wear.dust(p, 0.12, knees=0.0, height=0.2, boots=0.1); props.snaps(p, buckle=1.0); faces.expressive(p.m); return p.finish(None, 1.0, quality=SCENE)

def wyatt():
    import whiskers
    p = Person("wyatt", "Construction_Male_03", "Male_Adult_01", faces=True, size=2048, hair=False); faces.softer_vowels(p.m); p.wear("Wood_Male_01", ["skin"]); p.settle(BrowInnerUp=0.35, EyeWide=0.12)
    mx.swell(p.m, [((k * 0.058, 1.590, 0.060), (0.026, 0.030, 0.045), -0.006, (k, 0, 0.4)) for k in (-1, 1)] + [((k * 0.044, 1.632, 0.105), (0.022, 0.024, 0.03), 0.0025) for k in (-1, 1)] + [((k * 0.090, 1.692, -0.008), (0.016, 0.042, 0.026), 0.006, (k, 0, 0.2)) for k in (-1, 1)], "_head"); p.refine(solid_parts); s = 2048; sand = [(72, 50, 32), (120, 88, 56), (170, 132, 90)]
    skin.basic(p, (220, 166, 138)); skin.scalp(p, (92, 66, 44)); y = skin.grid(s)[1]; over = np.maximum(*(skin.blob(s, e, 0.066, 0.100, 0.4) for e in skin.EARS)) * pt.smooth(0.45, 0.8, pt.blur(p.head["hair"], 6)) * pt.smooth(0.358, 0.338, y + 0.012 * pt.noise(s, 40, 3, 2)); skin.rest(p, 0.7); skin.alive(p, 0.9, 0.16); whiskers.strands(p, sand, over.astype(np.float32), np.pi / 2, 34, 9, 0.9, 0.5); skin.pores(p, 0.45, 0.5); skin.freckles(p, 0.36, (166, 98, 66)); skin.brows(p, sand[0], 0.5, thick=0.8); skin.eyes(p, ((62, 74, 72), (120, 136, 124)), red=0.25)
    crop(p, whiskers.calm(sand), top=0.046, sides=0.026, spacing=0.0066, messy=0.6, up=0.08, wavy=0.05, lie=7, wide=1.8, root_tone=0.72)
    for box in TAB(.87, .13) + TAB(.46, .625): p.scrub(box)
    for k in ("torso", "sleeves", "legs"): p.dye(k, (152, 130, 96), 0.05, 0.85)
    x, y = skin.grid(s); under = p.where("torso") * np.maximum((y > 0.720) * (y < 0.772), (y < 0.075) * (np.abs(x - 0.503) < 0.05)); p.dye(under, (176, 172, 162), 0.0, 0.8); p.dye("shoes", (92, 66, 44), 0.3); wear.fabric(p, ["torso", "sleeves", "legs"], weave=0.3, fade=0.14); wear.folds(p, amount=0.9, deep=0.0034); wear.leather(p); skin.arms(p, sand[1], 0.2, 0.6); hands.knuckles(p); wear.dust(p, 0.45); wear.grease(p, 0.75); faces.expressive(p.m); return p.finish(BOY, 0.965, quality=SCENE)

def ofelia():
    p = Person("ofelia", "Female_Adult_01", "Female_Adult_02", faces=True, size=2048); faces.softer_vowels(p.m); s = 2048; chain = [(0.0, 0.565), (0.07, 0.574), (0.17, 0.603), (0.285, 0.647), (0.37, 0.676), (0.43, 0.690), (0.50, 0.693)]; p.scrub(pt.line(s, chain, 0.016, 0.3) + pt.line(s, [(1 - x, y) for x, y in chain], 0.016, 0.3), "head"); p.drop((0.14, 0.69, 0.185, 0.77), k="head"); p.settle(MouthSmile=0.20, BrowInnerUp=0.15); p.refine(solid_parts)
    skin.basic(p, (188, 132, 100)); [skin.calm(p, e, 0.05, 0.075, 0.5) for e in skin.EARS]; skin.alive(p, 0.8, 0.10); skin.tired(p, 0.35); skin.pores(p, 0.6, 0.8); skin.lines(p, [skin.CROW, skin.BAGS, skin.FOREHEAD[:2], skin.FOLDS, skin.NECK], 0.38); skin.freckles(p, 0.14, (120, 74, 52)); skin.brows(p, (40, 28, 23), 0.45, 9, shape=skin.BROW_THIN); skin.eyes(p, ((44, 26, 14), (88, 54, 28))); skin.grey(p, 0.36, (164, 158, 150))
    wear.even(p, ["torso", "sleeves"], 0.5); p.dye("torso", (104, 118, 134), 0.05, 0.85); p.dye("sleeves", (104, 118, 134), 0.05, 0.85); p.dye("legs", (58, 66, 80), 0.3); wear.fabric(p, ["torso", "sleeves"], weave=0.25, fade=0.12); wear.folds(p, amount=0.6); wear.fabric(p, ["legs"]); wear.leather(p); skin.arms(p, (60, 44, 36), 0.05, 0.7); hands.knuckles(p, 0.45); wear.dust(p, 0.15, knees=0.0); props.apron(p); props.reading_glasses(p); round_tail(p); faces.expressive(p.m); return p.finish(STOUT, 0.955, quality=SCENE)


# ---------------------------------------------------------------- roughnecks and locals
def crowd(n, body, head=None, tone=None, shape=None, scale=1.0, shoes=None, legs=None, dye={}, blocks=1, inner=None, under=(), scrub=(), drop=(), watch=None, band=False, hair_tones=None, age=0.0, grey=0.0, stubble=0.0, cap=None, hat=None, belt=None, dust=0.35):
    """dye: colours for kinds of clothes; inner: colour for bright blue cloth under a vest; under: boxes of the shirt beneath and its colour; band: even out the strip a hard hat has left on the forehead;
    cap: options for props.ball_cap; hat: felt, ribbon and straw for a cowboy hat."""
    p = Person(f"crowd{n:02d}", body, head); s = 1024; x, y = skin.grid(s)
    if legs: p.wear(legs, ["legs"])
    if shoes: p.wear(shoes, ["shoes"])
    if shoes == "Construction_Male_04": plain_boots(p)
    if drop: p.drop(*drop)
    skin.basic(p, tone)
    if band: skin.clean(p, pt.region(s, [(0.335, 0.140), (0.665, 0.140), (0.672, 0.200), (0.655, 0.262), (0.345, 0.262), (0.328, 0.200)], 0.008))
    if watch: skin.heal_wrist(p, watch)
    if inner: c = p.t["body"]["color"]; p.dye(pt.blur(p.where("torso", "sleeves") * pt.smooth(1.3, 1.9, c[..., 2] / np.maximum(c[..., 0], 0.03)), 0.7), inner, 0.05, 0.8)
    for kinds, rgb in dye.items():
        for k in kinds.split(): p.dye(k, rgb, 0.10, blocks=blocks if k == "torso" else 1)
    if under: p.dye(p.where("torso") * np.maximum.reduce([(x > a) * (x < c) * (y > b) * (y < d) for a, b, c, d in under[0]]), under[1], 0.05, 0.8)
    for box in scrub: p.scrub(*box) if isinstance(box[0], tuple) else p.scrub(box)
    if belt: wear.belt(p, belt)
    if hair_tones: skin.dye_hair(p, hair_tones)
    if age: skin.lines(p, [skin.CROW, skin.BAGS, skin.FOREHEAD, skin.FOLDS, skin.NECK], age)
    if grey: skin.grey(p, grey)
    if stubble: skin.stubble(p, (70, 60, 54), stubble, 2.4, per=5)
    if cap: c, t = props.ball_cap(p, **cap); p.add(c, "cap", t); props.press(p, "cap"); props.tuck_hair(p, "cap")
    if hat: felt, ribbon, straw = hat; p.add(props.cowboy_hat(p, cols=36), "hat", props.hat_pictures(512, felt, ribbon, n, straw)); props.tuck_hair(p, "hat")
    wear.dust(p, dust); return p.finish(shape, scale, quality=FAR)

SILVER, DARK, AUBURN = [(92, 87, 82), (146, 141, 134), (196, 191, 183)], [(22, 16, 13), (42, 30, 24), (74, 54, 42)], [(58, 28, 18), (104, 54, 32), (152, 90, 56)]
CROWD = {
    1: dict(body="Construction_Male_03", tone=(112, 76, 54), dye={"torso sleeves legs": (62, 74, 100)}, scale=1.01, scrub=TAB(.87, .13) + TAB(.46, .625), cap=dict(rgb=(52, 50, 48), up=0.004, grow=1.05), dust=0.5),
    2: dict(body="Construction_Male_02", tone=(204, 144, 114), shape=HEAVY, dye={"torso sleeves legs": (122, 92, 60)}, scale=0.99, scrub=TAB(.85, .135) + TAB(.645, .57), under=(((.44, .455, .56, .585), (.36, .800, .64, .845)), (142, 140, 128)), band=True, age=0.45, stubble=0.8, cap=dict(rgb=(46, 62, 50), tilt=5, up=0.008, grow=1.08), dust=0.5),
    3: dict(body="Construction_Male_07", dye={"legs sleeves": (62, 68, 80)}, inner=(62, 68, 80), scale=1.02, scrub=TAB(.845, .135), band=True, stubble=0.35, cap=dict(rgb=(170, 162, 148), tilt=4, up=0.006, grow=1.06), dust=0.45),
    4: dict(body="Construction_Male_08", dye={"legs sleeves": (98, 86, 68)}, inner=(98, 86, 68), scale=0.97, scrub=TAB(.85, .135), drop=((0.41, 0.86, 0.61, 0.99),), band=True, dust=0.5),
    5: dict(body="Male_Adult_12", head="Male_Adult_13", tone=(200, 142, 110), shoes="Construction_Male_04", scale=1.0, age=0.5, stubble=0.5, hat=((74, 54, 40), (38, 28, 22), 0.0)),
    6: dict(body="Male_Adult_17", tone=(172, 120, 88), shoes="Construction_Male_01", dye={"torso sleeves": (96, 44, 40)}, blocks=3, scrub=((.50, .47, .60, .53),), scale=0.985),
    7: dict(body="Male_Adult_18", tone=(98, 66, 48), legs="Construction_Male_01", dye={"torso sleeves": (74, 80, 64)}, shape=THIN, scale=1.01, belt=(60, 64, 52)),
    8: dict(body="Male_Adult_20", shoes="Construction_Male_02", dye={"torso sleeves": (94, 102, 114)}, shape=STOUT, scale=0.99, stubble=0.4),
    9: dict(body="Male_Adult_05", tone=(202, 146, 118), dye={"torso": (150, 124, 86)}, shape=STOUT, scale=0.98, age=0.5, hat=((212, 184, 134), (84, 56, 38), 1.0)),
    10: dict(body="Female_Adult_13", head="Female_Adult_14", tone=(206, 152, 126), hair_tones=SILVER, age=0.45, shape=STOUT, scale=0.98, dust=0.2),
    11: dict(body="Female_Adult_08", head="Female_Adult_05", tone=(188, 130, 98), dye={"torso": (62, 60, 64)}, scrub=(((.42, .47, .58, .78), "body", .06),), drop=((0.37, 0.79, 0.63, 0.87),), watch=(0.94, 0.38), scale=0.955, dust=0.2),
    12: dict(body="Female_Adult_07", hair_tones=AUBURN, dye={"torso": (112, 84, 62)}, scale=0.97, dust=0.25),
    13: dict(body="Female_Adult_04", head="Female_Adult_09", tone=(172, 116, 84), hair_tones=DARK, dye={"legs": (78, 82, 90)}, scale=0.985, dust=0.3),
    14: dict(body="Construction_Male_01", head="Male_Adult_11", tone=(208, 150, 122), scale=1.005, stubble=0.35),
}

# ---------------------------------------------------------------- neighbours of the plaza (15 to 19) and of the high yard (20 to 24)
WHITE = [(128, 122, 114), (184, 178, 168), (230, 226, 218)]

def regrow(p, tones, low=0.50, but=0):
    """A new colour for all the hair of a head, every texel by how much hair it shows: hairline, nape and temples stay as soft as they were photographed. but: mask of what is left alone."""
    s = p.size["head"]; off = np.maximum.reduce([skin.blob(s, (0.5, 0.36), 0.205, 0.22, 0.12), *(skin.blob(s, e, 0.040, 0.066, 0.3) for e in skin.EARS)]); skin.rehair(p, tones, ((1 - off) * (1 - but) * pt.smooth(low, low - 0.03, skin.grid(s)[1]) * p.head["face"]).astype(np.float32))

def crowd15():
    """The plaza's oldest brickmaker: a pressed white shirt, a working hat of palm straw, a white moustache."""
    p = Person("crowd15", "Male_Adult_14", "Medical_Male_03", hair=False); s = 1024; skin.basic(p, (146, 101, 74)); regrow(p, WHITE); skin.rehair(p, WHITE, np.maximum(skin.moustache_zone(s), skin.brow_area(s, 0.010))); skin.brows(p, WHITE[2], 0.7, length=17); skin.alive(p, 0.8); skin.lines(p, [skin.CROW, skin.BAGS, skin.FOREHEAD, skin.FOLDS, skin.NECK], 0.95); skin.stubble(p, WHITE[2], 0.30, 3, per=9); skin.eyes(p, ((40, 24, 14), (84, 52, 28)))
    crop(p, WHITE, root_tone=1.0, strips=False); hair.moustache(p, "hair", (4, 2), range(4), rows=((0.3640, 0.007, 30), (0.3690, 0.011, 30), (0.3745, 0.012, 28), (0.3800, 0.010, 24)), wide=0.058, long=0.008, width=0.0080, shade=0.95); smaller(p, "hair"); p.add(props.palm_hat(p, cols=40), "hat", props.palm_pictures()); props.press(p, "hat", 0.005); props.tuck_hair(p, "hat")
    belt = p.where("legs") * (skin.grid(s)[1] < 0.030) * pt.smooth(0.44, 0.36, pt.luma(p.t["body"]["color"])); wear.even(p, ["torso", "sleeves"], 0.75); [p.dye(k, (236, 233, 225), 0.05, 0.7) for k in ("torso", "sleeves")]; p.dye(p.where("legs") * (1 - belt), (66, 54, 46), 0.15); p.dye(belt, (44, 30, 22), 0.2); wear.fabric(p, ["torso", "sleeves"], 0.82, weave=0.15, fade=0.05); wear.folds(p, amount=0.5); wear.crease(p, 0.05); skin.arms(p, (150, 140, 130), 0.1, 1.2); hands.knuckles(p, 0.5); wear.dust(p, 0.12, knees=0.0)
    smaller(p, "hair", 256)                                          # most of it is under the hat
    return p.finish(build(Spine=(1.06, 1.0), Spine1=(1.04, 1.0), X_UpperArm=(.92, .92), X_Forearm=(.92, .92), X_Thigh=(.92, .92), Neck=(.94, .94)), 0.935, quality=FAR)


def smaller(p, part, size=512):
    """A smaller picture for a part that covers little: lashes and a moustache need no more."""
    p.t[part] = {k: pt.cv2.resize(v, (size, size), interpolation=pt.cv2.INTER_AREA) for k, v in p.t[part].items()}

def features(p, own, sources, skull=None):
    """Another face on the same neck, mixed from several heads; own: the avatar whose head it was. skull: whose skull and hair."""
    faceblend.give_face(p.m, sources, skull); p.t["head"].update(faceblend.face_pictures(own, sources[0][0], p.size["head"], skull)); p.changed()

def friendly(p, **look):
    """A look for good, for people who carry no face shapes: here to see something, glad to be here. The lips close, the shapes go."""
    p.settle(**look); faces.close_lips(p.m); p.m.morphs.clear(); p.changed()

def locks(p, half, ear, rx=0.032, ry=0.056):
    """Fair hair is taken for skin and dark ears for hair. half: outline on the left half of the head picture (fractions), mirrored to the right, inside which everything is hair; ear: middle of the left ear. Comes after skin.basic. Returns the mask of the outline."""
    s = p.size["head"]; both = lambda f: np.maximum(f(lambda x: x), f(lambda x: 1 - x)); k = both(lambda u: pt.region(s, [(u(x), y) for x, y in half], 0.006)) * p.head["face"]; e = both(lambda u: skin.blob(s, (u(ear[0]), ear[1]), rx, ry, 0.15))
    p.head["hair"] = np.maximum(p.head["hair"] * (1 - e), k); p.head["skin"] = np.maximum(p.head["skin"], e) * (1 - k); p.t["head"]["skin"] = np.maximum(p.t["head"]["skin"], e) * (1 - k); return k

def dull(p, rgb, round=0.65, shade=0.8):
    """Long hair made of a few flat flaps flashes white one flap at a time. Light it like one round, dull bundle round head and neck instead, loose strands included. rgb: the colour of the strands."""
    t = p.t["head"]; s = p.size["head"]; hair = np.clip(p.head["hair"] + p.head["other"], 0, 1); t["rough"] = np.maximum(t["rough"], hair); t["cavity"] = t.get("cavity", 1.0) * (1 - 0.30 * hair); hair = pt.cv2.dilate(hair.astype(np.float32), np.ones((9, 9), np.uint8)); m = p.m; ids = np.unique(mx.tris(m, "_head").astype(int)); q = np.clip((m.verts["uv"][ids] * s).astype(int), 0, s - 1); cards = np.unique(mx.tris(m, "_hair").astype(int))
    for ids, round in ((ids[hair[q[:, 1], q[:, 0]] > 0.6], round), (cards[m.verts["pos"][cards, 2] < 0.06], 0.95)): x = m.verts["pos"][ids].astype(float); d = (x - [0, 1.70, -0.02]) * [1, 0.6, 1]; d[:, 1] = np.maximum(d[:, 1], 0); n = round * mx.unit(d) + (1 - round) * m.verts["normal"][ids]; m.verts["normal"][ids] = mx.unit(n)
    loose(p, rgb, shade); p.t["hair"]["rough"] = np.ones(p.t["hair"]["color"].shape[:2], np.float32); q = m.verts["pos"][cards].astype(float); m.verts["color"][cards, 0] = m.verts["color"][cards, 0] * np.interp(q[:, 1], [1.28, 1.42], [0.62, 1])
    ids = np.unique(mx.tris(m, "_head").astype(int)); k = ids[mx.cKDTree(m.verts["pos"][ids]).query(q)[1]]; d = ((q - m.verts["pos"][k]) * m.verts["normal"][k]).sum(1); up = (q[:, 1] > 1.75) & (d > 0.005); q[up] -= m.verts["normal"][k[up]] * (d[up, None] - 0.003); m.verts["pos"][cards] = q          # no flap stands up from the crown

def hairline(p, half, rgb, length=26, per=5.0, seed=8):
    """Single dark hairs over a fair, photographed hairline, combed up and back from the forehead. half: outline on the left half of the head picture, mirrored to the right."""
    t = p.t["head"]; s = p.size["head"]; z = s / 2048; x, y = skin.grid(s); k = np.maximum(pt.region(s, half, 0.010), pt.region(s, [(1 - a, b) for a, b in half], 0.010)); c, tone = pt.strokes(k, -np.pi / 2 + (x - 0.5) * 5, length * z, 0.6 * max(z, 0.7), per * z * z, seed, 0.18); t["color"] = pt.mix(t["color"], np.array(rgb, np.float32) / 255 * tone[..., None], c); t["rough"] = np.maximum(t["rough"], c * 0.9); t["skin"] = t["skin"] * (1 - c)

def greying(p, rgb, amount=0.55, seed=12):
    """The first grey: single pale hairs combed back from the forehead, most of them at the temples."""
    t = p.t["head"]; s = p.size["head"]; z = s / 2048; x, y = skin.grid(s); k = p.head["hair"] * p.head["face"]; temples = np.maximum(skin.blob(s, (0.33, 0.22), 0.10, 0.13, 0.8), skin.blob(s, (0.67, 0.22), 0.10, 0.13, 0.8)); c, tone = pt.strokes(k * (0.25 + 0.75 * temples), np.arctan2(y - 0.33, x - 0.5), 90 * z, 0.5 * max(z, 0.7), 110 * z * z, seed, 0.05); t["color"] = pt.mix(t["color"], np.array(rgb, np.float32) / 255 * tone[..., None], c * amount)

def cropped(p, tones, area, seed=15, per=26):
    """Short hair painted from nothing on a shaved head: an even undertone with a soft edge, and over it single hairs in all tones, lying back and down. area: the hairline, one of those in whiskers."""
    import whiskers
    t = p.t["head"]; s = p.size["head"]; z = s / 2048; x, y = skin.grid(s); k = whiskers.edge(s, area, 0.014, 0.007, seed) * (1 - np.maximum(*(skin.blob(s, e, 0.042, 0.050, 0.3) for e in skin.EARS))); dark, mid = (np.array(a, np.float32) / 255 for a in tones[:2]); t["color"] = pt.mix(t["color"], (dark * 0.45 + mid * 0.55) * (1 + 0.06 * pt.noise(s, s / 60, seed, 3))[..., None], k * 0.88); way = np.arctan2(np.maximum(y - 0.10, 0.02) + 0.12, x - 0.5)
    for i, (rgb, share) in enumerate(zip(tones, (0.7, 1.0, 0.8))): c, tone = pt.strokes(k, way, 24 * z, 0.62 * max(z, 0.62), per * z * z / share, seed + i, 0.22); t["color"] = pt.mix(t["color"], np.array(rgb, np.float32) / 255 * tone[..., None], c * 0.8); t["normal"] = pt.add_normal(t["normal"], pt.bump(c * 0.7, 1.0), k)
    t["rough"] = pt.mix(t["rough"], np.full((s, s), 0.82, np.float32), k); t["skin"] = t["skin"] * (1 - k); p.head["hair"] = np.maximum(p.head["hair"], k).astype(np.float32); p.head["skin"] = np.minimum(p.head["skin"], 1 - k)

def taper(p, share=0.45, tip=0.22):
    """A ponytail that ends in a straight cut runs out into a tip like a brush."""
    m = p.m; ids = np.unique(mx.tris(m, "_head").astype(int)[skin.head_parts(p) == 4]); q = m.verts["pos"][ids].astype(float); y = q[:, 1]; low, high = y.min(), y.max(); k = np.clip((low + (high - low) * share - y) / ((high - low) * share), 0, 1); mid = q[np.argsort(y)[:max(len(q) // 5, 6)]].mean(0); f = (1 - (1 - tip) * k ** 1.6)[:, None]; q[:, [0, 2]] = mid[[0, 2]] + (q[:, [0, 2]] - mid[[0, 2]]) * f; m.verts["pos"][ids] = q

def beside(p, kind, start, end):
    """Two pieces of different avatars share a strip of the picture. Squeeze the texture places of `kind` a little, so that they end at `end` instead of beyond it (left half; the right half the same way mirrored). Comes right after p.wear."""
    m = p.m; ids = np.unique(mx.tris(m, "_body")[p.kind == ["skin", "sleeves", "torso", "legs", "shoes"].index(kind)]); u = m.verts["uv"][ids, 0].astype(float); left = np.where(u < 0.5, u, 1 - u); far = left[left < 0.45].max(); v = np.where(left > start, start + (left - start) * (end - start) / (far - start), left); m.verts["uv"][ids, 0] = np.where(u < 0.5, v, 1 - v)

def hide(p, test):
    """Take away what nobody can see under a skirt or a coat. test(middles of the triangles, their bone weights): true for what goes."""
    m = p.m; T = mx.tris(m, "_body").astype(int); gone = test(m.verts["pos"][T].mean(1), mx.weights(m)[T].mean(1)); parts = {s[0]: mx.tris(m, s[0]) for s in m.subs}; parts[f"{p.name}_body"] = T[~gone]; p.m = mx.with_tris(m, parts); p.sort_islands()

def unchain(p, half, width=0.012, *spots):
    """Take a painted necklace off. half: its way over the left half of the head picture, mirrored to the right; spots: pendants (x, y, radius)."""
    t = p.t["head"]; s = p.size["head"]; k = np.clip(np.maximum.reduce([pt.line(s, half, width, 0.4), pt.line(s, [(1 - x, y) for x, y in half], width, 0.4), *(skin.blob(s, (x, y), r, r, 0.3) for x, y, r in spots)]) * 2, 0, 1); keep = (k < 0.05) * p.canvas("head").on
    for a in ("color", "normal"): t[a] = pt.mix(t[a], pt.blur_in(t[a], keep, s / 60), k)

def sleeved(p):
    """A rose jacket is not skin: pieces that follow the arms more than the hands are sleeves."""
    T = mx.tris(p.m, "_body").astype(int); lab = mx.islands(p.m, "_body"); w = mx.weights(p.m)[T].mean(1); share = lambda names: w[:, [mx.B[b] for b in names]].sum(1)
    hand, arm = share([b for b in mx.BONES if "Hand" in b or "Finger" in b]), share([a + " " + b for a in "LR" for b in ("UpperArm", "Forearm")])
    for i in range(lab.max() + 1): f = lab == i; p.kind[f] = 1 if arm[f].mean() > max(0.5, hand[f].mean()) else p.kind[f]
    p.changed()

INKY = [(20, 16, 15), (36, 29, 26), (56, 46, 41)]
GREY = [(78, 75, 72), (134, 130, 125), (190, 186, 180)]

def crowd16():
    """Plays on Sundays: the shirt of a team that does not exist, washed-out jeans, white trainers, freshly cut black hair."""
    import whiskers
    p = Person("crowd16", "Sports_Male_02", faces=True, hair=False); features(p, "Sports_Male_02", [("Male_Adult_02", 0.65), ("Male_Adult_10", 0.35)], "Sports_Male_02"); friendly(p, MouthSmile=0.35, CheekSquint=0.25, BrowInnerUp=0.10); wear.legs_only(p); p.wear("Male_Adult_12", ["legs", "shoes"]); beside(p, "legs", 0.20, 0.261); [p.scrub(b) for b in ((0.074, 0.068, 0.122, 0.104), (0.878, 0.068, 0.926, 0.104))]; skin.basic(p, (152, 102, 73))
    skin.scalp(p, INKY[0]); whiskers.tidy(p); whiskers.sideburns(p); whiskers.thatch(p, INKY, whiskers.NATHAN, thinner=0.45, seed=43); whiskers.faded(p, 0.65); skin.alive(p, 0.5); skin.stubble(p, INKY[0], 0.30, 5, zone=skin.moustache_zone(1024), per=20); skin.brows(p, INKY[0], 0.8); skin.eyes(p, ((36, 22, 14), (78, 48, 28))); whiskers.cut(p, whiskers.calm(INKY), top=0.034, sides=0.014, messy=0.35, up=0.05, spacing=0.0078, wide=1.7, lie=11); smaller(p, "hair")
    wear.longer(p, 0.085); wear.jersey(p); wear.fabric(p, ["torso", "sleeves"], 0.66, weave=0.08, fade=0.0); wear.folds(p, amount=1.2, deep=0.0045); wear.light(p, ["torso", "sleeves"]); wear.fabric(p, ["legs"]); skin.arms(p, INKY[1], 0.25, 0.9); hands.knuckles(p, 0.5); wear.dust(p, 0.15, knees=0.0)
    return p.finish(build(Spine=(.95, .95), Spine1=(.96, .96), X_UpperArm=(.94, .94), Neck=(.96, .96)), 0.97, quality=FAR)


def crowd17():
    """Carries bricks all week, and it shows in his arms: a clean checked shirt with the sleeves rolled up, dark jeans, a moustache."""
    import whiskers
    p = Person("crowd17", "Male_Adult_08", faces=True, hair=False); features(p, "Male_Adult_08", [("Male_Adult_15", 1.0)], "Male_Adult_13"); friendly(p, MouthSmile=0.30, CheekSquint=0.30, EyeSquint=0.20); skin.basic(p, (140, 90, 62)); s = 1024
    skin.clean(p, skin.beard_zone(s)); skin.scalp(p, INKY[0]); whiskers.tidy(p); whiskers.thatch(p, INKY, whiskers.EVERETT, thinner=0.40, seed=51); whiskers.faded(p, 0.45); skin.alive(p, 0.9); skin.stubble(p, INKY[0], 0.40, 4, 7, per=9); skin.stubble(p, INKY[0], 1.0, 16, 8, zone=skin.moustache_zone(s), per=3); skin.lines(p, [skin.CROW, skin.FOREHEAD, skin.FOLDS], 0.5); skin.brows(p, INKY[0], 0.7); skin.eyes(p, ((34, 20, 12), (72, 44, 24))); whiskers.cut(p, whiskers.calm(INKY), top=0.030, sides=0.012, messy=0.3, up=0.05, spacing=0.0087, wide=1.75, lie=12)
    hair.moustache(p, "hair", (4, 2), range(4), rows=((0.3640, 0.007, 26), (0.3690, 0.011, 26), (0.3745, 0.012, 24), (0.3800, 0.010, 20)), wide=0.054, long=0.008, width=0.0075, shade=0.8); smaller(p, "hair")
    wear.checks(p, [(0.34, (146, 98, 54)), (0.05, (222, 210, 184)), (0.10, (146, 98, 54)), (0.05, (222, 210, 184)), (0.34, (92, 42, 30)), (0.12, (176, 140, 94))], 0.076); p.dye("legs", (44, 52, 70), 0.2); p.dye("shoes", (70, 44, 29), 0.1, 0.55); wear.fabric(p, ["torso", "sleeves"], 0.86, weave=0.2, fade=0.05); wear.folds(p, amount=0.8); wear.fabric(p, ["legs"]); skin.arms(p, INKY[1], 0.45, 1.5); hands.knuckles(p, 0.8, 1.2); wear.dust(p, 0.2, knees=0.0)
    return p.finish(build(Spine=(1.08, 1.04), Spine1=(1.08, 1.05), Spine2=(1.09, 1.06), X_Clavicle=(1.10, 1.06), X_UpperArm=(1.22, 1.22), X_Forearm=(1.24, 1.24), X_Hand=(1.10, 1.06), Neck=(1.14, 1.15), X_Thigh=(1.04, 1.04)), 0.972, quality=FAR)


def crowd18():
    """Somebody's mother, fifty, in her feast-day dress: dark cotton with flowers, a violet shawl over the shoulders, black hair in a bun with the first grey."""
    p = Person("crowd18", "Female_Party_02", "Female_Adult_11", faces=True); friendly(p, MouthSmile=0.5, CheekSquint=0.35, BrowInnerUp=0.2); skin.basic(p, (158, 108, 78)); t = p.t["head"]; clip = pt.smooth(0.05, 0.12, t["color"][..., 0] - t["color"][..., 2]) * (skin.grid(1024)[1] < 0.11) * (1 - p.head["face"]); t["color"] = pt.mix(t["color"], np.array(INKY[1], np.float32) / 255, clip); greying(p, (168, 160, 152)); skin.eyes(p, ((40, 24, 14), (84, 52, 30)))
    skin.lines(p, [skin.CROW, skin.BAGS, skin.FOREHEAD, skin.FOLDS], 0.8); cotton = wear.blossom(); wear.printed(p, cotton); hide(p, lambda q, w: (q[:, 1] < 1.02) & (q[:, 1] > 0.60) & (np.abs(q[:, 0]) < 0.24)); cloth.skirt(p, lambda x, y: wear.lay(cotton, x, y)); cloth.shawl(p)
    return p.finish(None, 0.94, quality=(76, 80, 78, 2))

def crowd19():
    """Came straight from the dance: a red blouse, pale jeans, long black hair."""
    p = Person("crowd19", "Female_Adult_15", faces=True); p.drop((0.0, 0.0, 0.12, 0.07), k="head"); friendly(p, MouthSmile=0.45, CheekSquint=0.25, BrowInnerUp=0.15); wear.legs_only(p); p.wear("Female_Adult_17", ["legs", "shoes"]); skin.basic(p, (170, 118, 88)); unchain(p, [(0.0, 0.567), (0.085, 0.567), (0.22, 0.612), (0.331, 0.656), (0.37, 0.690), (0.43, 0.735), (0.5, 0.755)], 0.022)
    solid = locks(p, [(0.0, 0.50), (0.0, 0.0), (0.38, 0.0), (0.45, 0.085), (0.39, 0.115), (0.34, 0.155), (0.30, 0.205), (0.27, 0.265), (0.23, 0.285), (0.20, 0.335), (0.165, 0.385), (0.14, 0.44), (0.09, 0.495)], (0.236, 0.352)); skin.dye_hair(p, INKY); regrow(p, INKY, but=solid); [skin.clean(p, skin.blob(1024, (a, 0.402), 0.017, 0.020, 0.5)) for a in (0.214, 0.786)]; hairline(p, [(0.5, 0.055), (0.42, 0.075), (0.36, 0.115), (0.33, 0.160), (0.36, 0.150), (0.40, 0.126), (0.44, 0.112), (0.5, 0.106)], INKY[0]); skin.brows(p, INKY[0], 0.5, shape=skin.BROW_THIN); skin.eyes(p, ((40, 24, 14), (84, 52, 30))); skin.flush(p, 0.8, (1.0, 0.70, 0.72), ((0.5, 0.404, 0.050, 0.020),))
    wear.even(p, ["torso", "sleeves"], 0.6)
    for k in ("torso", "sleeves"): p.dye(k, (136, 26, 28), 0.0, 0.85)
    wear.fabric(p, ["torso", "sleeves"], 0.80, weave=0.1, fade=0.06); wear.folds(p, amount=0.5); wear.fabric(p, ["legs"]); dull(p, (50, 37, 30))
    return p.finish(None, 0.965, quality=FAR)

def crowd20():
    """The oldest man of the village: a flat cap of dark tweed, a dark wool jacket over a pullover his wife knitted, a grey moustache."""
    import whiskers
    p = Person("crowd20", "Male_Adult_07", "Business_Male_04", faces=True, hair=False); friendly(p, MouthSmile=0.35, CheekSquint=0.35, EyeSquint=0.2); wear.legs_only(p); p.wear("Male_Adult_02", ["legs"]); p.wear("Male_Adult_08", ["shoes"]); s = 1024; skin.basic(p, (196, 142, 116)); cropped(p, GREY, whiskers.EVERETT); skin.alive(p, 1.0); skin.lines(p, [skin.CROW, skin.BAGS, skin.FOREHEAD, skin.FOLDS, skin.NECK], 1.0); skin.stubble(p, GREY[2], 0.45, 4, per=8); skin.stubble(p, GREY[1], 0.9, 14, 9, zone=skin.moustache_zone(s), per=4); skin.brows(p, GREY[1], 0.9, length=17); skin.eyes(p, ((58, 66, 70), (112, 124, 126)))
    crop(p, GREY, root_tone=1.0, strips=False); hair.moustache(p, "hair", (4, 2), range(4), rows=((0.3640, 0.008, 34), (0.3680, 0.012, 36), (0.3720, 0.014, 36), (0.3765, 0.013, 32), (0.3805, 0.011, 26)), wide=0.060, long=0.010, width=0.0080, shade=0.9); smaller(p, "hair"); p.add(props.flat_cap(p), "hat", props.tweed()); props.press(p, "hat", 0.005); props.tuck_hair(p, "hat")
    knit = wear.pullover(p); [p.dye(p.where(k) * (1 - knit), (43, 42, 43), 0.05) for k in ("torso", "sleeves")]; p.dye("legs", (62, 56, 50), 0.15); p.dye("shoes", (40, 31, 26), 0.1); wear.fabric(p, ["legs"]); wear.folds(p, ["sleeves"], amount=0.5); skin.arms(p, (150, 146, 140), 0.15, 1.4); hands.knuckles(p, 0.8, 1.2); wear.dust(p, 0.15, knees=0.0)
    smaller(p, "hair", 256)                                          # most of it is under the hat
    return p.finish(build(Spine=(1.05, 1.04), Spine1=(1.02, 1.0), X_UpperArm=(.94, .94), X_Thigh=(.94, .94), Neck=(.97, .97)), 0.95, quality=(78, 82, 78, 2))

def crowd21():
    """Twenty, wrestles every evening: a plain blue track suit top, black trousers, short dark hair, a neck like a tree."""
    p = Person("crowd21", "Male_Adult_10", "Police_Male_06", faces=True); friendly(p, MouthSmile=0.25, CheekSquint=0.15); cauliflower(p, 1, 0.0036); cauliflower(p, -1, 0.0030); skin.basic(p, (198, 144, 116)); skin.eyes(p, ((58, 42, 24), (112, 84, 50)))
    pale = lambda c: pt.smooth(0.24, 0.16, np.ptp(c, axis=-1)) * pt.smooth(0.16, 0.24, pt.luma(c)); x, y = skin.grid(1024); stripe = ((np.abs(np.abs(x - 0.5) - 0.351) < 0.030) & (y > 0.43) & (y < 0.79)) | ((np.abs(x - 0.5) < 0.140) & (np.abs(y - 0.456) < 0.022)) | ((np.abs(np.abs(x - 0.5) - 0.360) < 0.030) & (y < 0.42)); p.scrub((pt.blur((pale(p.t["body"]["color"]) * stripe).astype(np.float32), 2.5) > 0.10).astype(np.float32))
    zips = pt.blur(np.clip(pale(p.t["body"]["color"]) * 1.5, 0, 1).astype(np.float32), 0.8)
    for k in ("torso", "sleeves"): p.dye(p.where(k) * (1 - zips), (30, 52, 92), 0.0)
    p.dye("shoes", (196, 194, 188), 0.05); wear.fabric(p, ["torso", "sleeves"], 0.80, weave=0.05, fade=0.04); wear.folds(p, amount=0.8); skin.arms(p, DARK[1], 0.3, 1.3); hands.knuckles(p, 0.7); wear.dust(p, 0.12, knees=0.0); cloth.towel(p)
    return p.finish(build(Spine2=(1.07, 1.05), X_Clavicle=(1.10, 1.06), X_UpperArm=(1.10, 1.10), X_Forearm=(1.06, 1.06), Neck=(1.20, 1.24), X_Thigh=(1.07, 1.07)), 0.985, quality=FAR)

def crowd22():
    """Works in metal, forty, wide shoulders: a full dark beard, a leather apron over a checked shirt. He only left the workshop for a moment."""
    import whiskers
    p = Person("crowd22", "Delivery_Male_01", "Police_Male_07", faces=True); friendly(p, MouthSmile=0.30, CheekSquint=0.25, EyeSquint=0.10); skin.basic(p, (190, 136, 110)); skin.alive(p, 0.9); skin.lines(p, [skin.CROW, skin.BAGS, skin.FOREHEAD], 0.7); skin.eyes(p, ((44, 30, 18), (92, 64, 38))); skin.brows(p, INKY[0], 0.6); whiskers.beard(p, [(32, 26, 23), (60, 49, 42), (104, 92, 82)], spacing=0.0062); smaller(p, "beard")
    wear.checks(p, [(0.30, (36, 62, 50)), (0.06, (14, 18, 18)), (0.16, (36, 62, 50)), (0.035, (176, 164, 132)), (0.38, (18, 26, 25)), (0.06, (74, 46, 38))], 0.082); p.dye("legs", (52, 50, 50), 0.15); p.dye("shoes", (34, 29, 27), 0.1); wear.fabric(p, ["torso", "sleeves"], 0.88, weave=0.25, fade=0.05); wear.folds(p, amount=0.7); wear.fabric(p, ["legs"]); skin.arms(p, INKY[1], 0.5, 1.4); hands.knuckles(p, 0.9, 1.3); wear.dust(p, 0.15, knees=0.0); cloth.apron(p)
    return p.finish(build(Spine=(1.06, 1.04), Spine1=(1.07, 1.05), Spine2=(1.09, 1.06), X_Clavicle=(1.08, 1.05), X_UpperArm=(1.14, 1.14), X_Forearm=(1.12, 1.12), X_Hand=(1.06, 1.04), Neck=(1.10, 1.12), X_Thigh=(1.05, 1.05)), 0.985, quality=(76, 80, 76, 2))

def crowd23():
    """Somebody's grandmother: a dark wool scarf, a long cardigan she knitted herself over a dark flowered house dress, flat shoes. She comes to every fight and says she doesn't like them."""
    p = Person("crowd23", "Female_Adult_09", faces=True, hair=False); features(p, "Female_Adult_09", [("Female_Adult_02", 0.70)]); friendly(p, MouthSmile=0.95, CheekSquint=0.55, EyeSquint=0.45, BrowInnerUp=0.45); skin.basic(p, (190, 142, 116)); skin.alive(p, 0.6); skin.lines(p, [skin.CROW, skin.BAGS, skin.FOREHEAD, skin.FOLDS, skin.NECK], 1.15); skin.tired(p, 0.30); skin.freckles(p, 0.30, (122, 80, 58)); skin.brows(p, GREY[0], 0.6, 9, shape=skin.BROW_THIN); skin.eyes(p, ((62, 70, 62), (118, 126, 112)))
    c = p.t["body"]["color"]; blouse = pt.blur((pt.smooth(0.10, 0.05, np.ptp(c, axis=-1)) * pt.smooth(0.30, 0.40, pt.luma(c)) * p.where("torso")).astype(np.float32), 0.8); sprigs = wear.blossom(512, (40, 42, 47), ((128, 122, 116), (104, 100, 108), (118, 92, 92)), ((66, 74, 68), (74, 82, 76)), 15, 9); [p.dye(p.where(k) * (1 - blouse), (80, 41, 44), 0.05, 0.8) for k in ("torso", "sleeves")]; wear.printed(p, sprigs, ("torso",), 0.20, 1.0, 1 - blouse); p.dye("legs", (34, 33, 36), 0.0, 0.5); wear.printed(p, sprigs, ("legs",), 0.20, 1.0, pt.smooth(0.76, 0.72, p.canvas().pos[..., 1])); p.dye("shoes", (46, 34, 28), 0.1)
    wear.knitted(p, but=blouse); wear.fabric(p, ["legs"], 0.96); skin.arms(p, GREY[1], 0.05, 1.3); hands.knuckles(p, 0.9, 1.2); wear.dust(p, 0.10, knees=0.0); cloth.skirt(p, lambda x, y: wear.lay(sprigs, x, y, 0.20), top=0.865, tilt=0.0, hem=0.26, full=1.70, gather=1.0, waves=9, under="legs"); hide(p, lambda q, w: (p.kind == 3) & (q[:, 1] > 0.42) & (q[:, 1] < 0.78)); cloth.headscarf(p)
    return p.finish(build(Spine=(1.38, 1.30), Spine1=(1.26, 1.20), Spine2=(1.08, 1.08), Pelvis=(1.15, 1.14), X_Thigh=(1.10, 1.10), X_Calf=(.82, .82), X_UpperArm=(1.08, 1.08), X_Forearm=(1.04, 1.04)), 0.925, quality=(72, 76, 76, 2))

def crowd24():
    """Studies in the city, home for the holidays: a light jacket, blue jeans, brown hair tied back."""
    p = Person("crowd24", "Female_Adult_05", "Business_Female_04", faces=True); friendly(p, MouthSmile=0.45, CheekSquint=0.20, BrowInnerUp=0.15); p.wear("Female_Adult_12", ["shoes"]); sleeved(p); skin.basic(p, (214, 162, 136)); unchain(p, [(0.17, 0.600), (0.21, 0.603), (0.34, 0.633), (0.42, 0.659), (0.5, 0.680)], 0.016, (0.5, 0.69, 0.032)); locks(p, [(0.0, 0.50), (0.0, 0.0), (0.44, 0.0), (0.44, 0.10), (0.36, 0.16), (0.32, 0.27), (0.20, 0.27), (0.12, 0.42)], (0.256, 0.358), 0.030, 0.056); skin.dye_hair(p, [(40, 27, 20), (68, 47, 34), (98, 70, 50)]); skin.eyes(p, ((62, 52, 30), (122, 104, 62)))
    c = p.t["body"]["color"]; rose = pt.smooth(-0.02, 0.03, c[..., 0] - c[..., 2]) * pt.smooth(0.20, 0.30, pt.luma(c)); [p.dye(p.where(k) * rose, (186, 166, 132), 0.05, 1.0) for k in ("torso", "sleeves")]; p.dye(p.where("shoes") * pt.smooth(0.62, 0.45, pt.luma(c)), (74, 80, 94), 0.15); wear.fabric(p, ["torso", "sleeves"], 0.85, weave=0.15, fade=0.06); wear.folds(p, amount=0.6); wear.fabric(p, ["legs"]); wear.dust(p, 0.12, knees=0.0); taper(p); round_tail(p, (46, 32, 24))
    return p.finish(None, 0.98, quality=FAR)


def solid_parts(p):
    """Refine everything except hair cards, which are flat on purpose."""
    m = p.m; ok = np.ones(len(m.indices) // 3, bool)
    for s in m.subs:
        if s[0].endswith(("_hair", "_beard", "_pencil", "_tie", "_hat", "_snaps", "_glasses", "_apron")): ok[s[1] // 3:(s[1] + s[2]) // 3] = False
    return ok


NAMED = {f.__name__: f for f in (boone, truck, lonnie, strother, wyatt, ofelia)}
NEIGHBOURS = {f.__name__: f for f in (crowd15, crowd16, crowd17, crowd18, crowd19, crowd20, crowd21, crowd22, crowd23, crowd24)}
ALL = {**NAMED, **{f"crowd{n:02d}": (lambda n=n: crowd(n, **CROWD[n])) for n in CROWD}, **NEIGHBOURS}

if __name__ == "__main__":
    names = sys.argv[1:] or list(ALL)
    for n in names: ALL[n](); write_materials(os.path.join(OUT, "../materials/characters.txt"), [n])
