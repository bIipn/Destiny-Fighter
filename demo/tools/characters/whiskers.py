"""Well-kept facial hair: a boxer's moustache, a goatee, a short full beard.

Three layers make it look thick instead of drawn on: the skin itself swells into a low mound, combed strands are painted on the mound, and short strips of
hair lie over it and break up the outline. Places are fractions of the head picture (see skin.py); everything is mirrored from his right side (x below 0.5).
"""
import cv2
import numpy as np

import hair
import mesh as mx
import paint as pt
import skin
import torso
from people import crop

both = lambda half: half + [(1 - x, y) for x, y in reversed(half)]

def zone(size, half, soft=0.004):
    """Mask of an outline given for one side: points from the middle at the top, round the outside, back to the middle at the bottom."""
    return pt.region(size, both(half), soft)

def edge(size, half, soft, rough=0.005, seed=30):
    """Mask of an outline given for one side, with an edge like hair has: it wanders by about `rough` and thins out over `soft` to both sides (numbers or pictures, fractions of the picture)."""
    a = np.zeros((size, size), np.uint8); one = [half, [(1 - x, y) for x, y in half]] if max(x for x, _ in half) < 0.499 else [both(half)]; [cv2.fillPoly(a, [(np.array(q) * size).astype(np.int32)], 1) for q in one]; d = (cv2.distanceTransform(a, cv2.DIST_L2, 5) - cv2.distanceTransform(1 - a, cv2.DIST_L2, 5)) / size
    return pt.smooth(-soft, soft, d + rough * pt.noise(size, size / 45, seed, 3)).astype(np.float32)

def temple(size):
    """Where a barber fades the hair out: temples and the strip in front of the ears."""
    x, y = skin.grid(size); u = np.minimum(x, 1 - x); return (pt.smooth(0.405, 0.365, u) * pt.smooth(0.262, 0.282, u) * pt.smooth(0.140, 0.175, y)).astype(np.float32)

SCALP = [(0.500, 0.0), (0.4780, 0.1230), (0.4400, 0.1400), (0.4000, 0.1400), (0.3780, 0.1400), (0.3600, 0.1430), (0.3450, 0.1530), (0.3370, 0.1690), (0.3350, 0.1900), (0.3345, 0.2130), (0.3300, 0.2390), (0.3240, 0.2650), (0.3200, 0.3050), (0.2960, 0.3110), (0.2860, 0.3020), (0.2740, 0.2900), (0.2500, 0.2880), (0.2250, 0.2950), (0.2000, 0.3060), (0.1880, 0.3250), (0.1780, 0.3500), (0.1600, 0.3740), (0.1420, 0.3880), (0.1200, 0.3940), (0.0950, 0.3920), (0.0500, 0.3830), (0.0, 0.3760), (0.0, 0.0)]

def calm(tones):
    """The same hair without its brightest tones, for strips: light tips over a darker ground look like flakes."""
    a, b, c = (np.array(t, float) for t in tones); return [tuple(v) for v in (a, 0.3 * a + 0.7 * b, 0.65 * b + 0.35 * c)]

def thatch(p, tones, area=None, length=30, seed=19, stray=0.60, soft=0.0095, fade=0.0170, thinner=0.30):
    """One head of hair in one colour: the photographed hair takes the colours in `tones`, and shaved partings, bald spots and thin places inside the outline
    of the scalp are closed with combed, painted hair. The hairline is soft and uneven, and at the temples and before the ears the hair gets short and thin (fade,
    thinner). Call after skin.scalp."""
    s = p.size["head"]; t = p.t["head"]; cv = p.canvas("head"); sides = temple(s); u = np.minimum(*(lambda x: (x, 1 - x))(skin.grid(s)[0])); nape = pt.smooth(0.165, 0.130, u); full = edge(s, SCALP if area is None else area, soft + fade * sides * pt.smooth(0.288, 0.304, u) - 0.0035 * pt.smooth(0.300, 0.288, u) + 0.0095 * nape, 0.0055 * sides + 0.0035 * (1 - sides) + 0.0030 * nape, seed); full = np.clip(full + 0.6 * pt.noise(s, s / 200, seed, 2) * full * (1 - full), 0, 1) * (1 - thinner * sides * pt.smooth(0.215, 0.330, skin.grid(s)[1]))
    full = full * (1 - np.maximum(*(skin.blob(s, e, 0.042, 0.050, 0.3) for e in skin.EARS))); own = pt.blur(p.head["hair"], s / 260); light = pt.luma(t["color"]); there = (own > 0.95) & cv.on; middle, spread = float(np.median(light[there])), float(light[there].std())
    thin = pt.smooth(1.15, 1.75, pt.blur(light, s / 160) / max(middle, 0.02)); bare = np.clip(full * np.maximum(1 - pt.smooth(0.35, 0.90, own), thin), 0, 1).astype(np.float32)
    t["color"] = pt.mix(t["color"], pt.ramp(tones, 0.46 + 0.24 * np.clip((light - middle) / max(spread, 0.02), -2, 2)), full * pt.smooth(0.35, 0.90, own) * 0.9)
    x = skin.grid(s)[0]; a = torso.angle_of(cv, cv.pos - np.array([0.006, 1.800, -0.030], np.float32)); down = np.pi / 2 + np.where(x < 0.5, 1.0, -1.0) * 0.38; a = np.arctan2(np.sin(a) * (1 - sides) + np.sin(down) * sides, np.cos(a) * (1 - sides) + np.cos(down) * sides)
    strands(p, tones, bare, a, length * (1 - 0.35 * sides), seed, 0.95, stray * (1 - 0.75 * sides)); t["skin"] = t["skin"] * (1 - full); t["rough"] = pt.mix(t["rough"], np.full((s, s), 0.80, np.float32), bare)
    p.head["hair"] = np.maximum(p.head["hair"], full).astype(np.float32); p.head["skin"] = np.minimum(p.head["skin"], 1 - full)

# No two hairlines alike. Everett: a man's hairline, a little back at the corners. Nathan: low and round. Jonathan: straight across, like fresh from the barber. Billy: low and round, under his fringe.
TEMPLE = [(0.3240, 0.2650)] + SCALP[12:]                          # from the temple down round the ear, the same for all
EVERETT = [(0.500, 0.0), (0.4780, 0.1210), (0.4600, 0.1300), (0.4400, 0.1370), (0.4200, 0.1400), (0.4000, 0.1420), (0.3800, 0.1440), (0.3630, 0.1490), (0.3510, 0.1590), (0.3440, 0.1750), (0.3400, 0.1950), (0.3370, 0.2160), (0.3310, 0.2400)] + TEMPLE
NATHAN = [(0.500, 0.0), (0.4780, 0.1280), (0.4600, 0.1370), (0.4400, 0.1450), (0.4200, 0.1500), (0.4000, 0.1545), (0.3820, 0.1590), (0.3670, 0.1660), (0.3560, 0.1770), (0.3490, 0.1920), (0.3440, 0.2120), (0.3360, 0.2380), (0.3270, 0.2620)]
JONATHAN = [(0.500, 0.0), (0.4780, 0.1235), (0.4600, 0.1320), (0.4400, 0.1395), (0.4200, 0.1450), (0.4000, 0.1490), (0.3800, 0.1515), (0.3640, 0.1555), (0.3530, 0.1640), (0.3465, 0.1770), (0.3430, 0.1940), (0.3410, 0.2150), (0.3345, 0.2390), (0.3260, 0.2640)]
BILLY = NATHAN + SCALP[12:]

def faded(p, amount=0.7, top=1.742, low=1.668, seed=77):
    """A barber's fade: at the sides and behind, the hair gets shorter toward ears and nape until the skin shines through. top, low: metres on the avatar, where it begins and where it is shortest. Call after thatch."""
    t = p.t["head"]; s = p.size["head"]; h = p.head["hair"]; y = p.canvas("head").pos[..., 1] + 0.004 * pt.noise(s, s / 60, seed, 2); f = (h * amount * pt.smooth(top, low, y)).astype(np.float32); bare = np.median(t["color"][(p.head["skin"] > 0.9) & (skin.grid(s)[1] > 0.45)], axis=0); dots = 0.80 + 0.16 * pt.noise(s, s / 700, seed + 1, 2)
    t["color"] = pt.mix(t["color"], np.clip(bare * dots[..., None] * np.array([0.88, 0.89, 0.92], np.float32), 0, 1), f).astype(np.float32); t["skin"] = np.maximum(t["skin"], f * 0.9); t["rough"] = pt.mix(t["rough"], np.full((s, s), 0.62, np.float32), f)

def under(p, tone, temple=0.62, ears=0.80):
    """Short hair does not end like a cut-out: a soft shadow of stubble lies under the last strokes at the temples (no stroke alone on bare skin), the shaved part over
    the ears is darkest at the top, and the strokes in the zone between hair and skin lose their hard rim. Call after thatch and faded. tone: colour of the shortest hair (0..255)."""
    t = p.t["head"]; s = p.size["head"]; u, y = skin.grid(s); u = np.minimum(u, 1 - u); c = t["color"]; blur = lambda a, r: pt.cv2.GaussianBlur(a, (0, 0), r * s); tone = np.array(tone, np.float32) / 255
    ear = np.exp(-(((u - 0.236) / 0.030) ** 2 + ((y - 0.335) / 0.042) ** 2) ** 2); hair = ((1 - pt.smooth(0.25, 0.75, t["skin"])) * (y < 0.40) * (1 - ear) * (1 - pt.smooth(0.36, 0.38, u) * pt.smooth(0.20, 0.215, y))).astype(np.float32); near = np.clip(blur(hair, 0.0075) * 1.5, 0, 1) * (1 - ear)
    k = (near ** 1.3 * (1 - hair) * temple)[..., None]; c = c * (1 - k) + (tone + 0.35 * (c - blur(c, 0.003))) * k
    over = np.clip(1 - ((u - 0.232) / 0.062) ** 2, 0, 1) ** 0.5 * (1 - pt.smooth(0.262, 0.322, y + 0.25 * np.abs(u - 0.232))) * pt.smooth(0.20, 0.235, y) * (1 - hair); over = blur(over.astype(np.float32), 0.004) * (1 - 0.9 * ear); k = (over * ears)[..., None]; c = c * (1 - k) + (tone * 1.15 + 0.6 * (c - blur(c, 0.004))) * k
    band = (np.clip(4 * near * (1 - near), 0, 1) * pt.smooth(0.27, 0.30, u) * (1 - pt.smooth(0.47, 0.49, u)))[..., None]; t["color"] = np.clip(c * (1 - 0.55 * band) + blur(c, 0.0008) * 0.55 * band, 0, 1).astype(np.float32); t["skin"] = (t["skin"] * (1 - 0.5 * np.clip(near * (1 - hair) * 0.8 + over, 0, 1))).astype(np.float32)

FOREHEAD = [(0.500, 0.1500), (0.4400, 0.1390), (0.4000, 0.1350), (0.3780, 0.1310), (0.3560, 0.1310), (0.3330, 0.1400), (0.3180, 0.1600), (0.3090, 0.1880), (0.3040, 0.2130), (0.3000, 0.2370), (0.2960, 0.2650), (0.2940, 0.3150), (0.3360, 0.3180), (0.372, 0.290), (0.385, 0.225), (0.430, 0.205), (0.500, 0.205)]

def tidy(p):
    """Wash the forehead and the temples clean up to the new hairline and a little under it. Call after skin.scalp and before thatch, which paints the new hairline over clean skin."""
    area = zone(p.size["head"], FOREHEAD, 0.004); skin.clean(p, area); iron(p, area, 0.7)

def iron(p, area, amount=0.85):
    """Flatten what is left of old hairs in the relief and the colour of the skin."""
    t = p.t["head"]; s = p.size["head"]; t["normal"] = pt.mix(t["normal"], np.array([0.5, 0.5, 1.0], np.float32), area * amount); t["color"] = pt.mix(t["color"], pt.blur_in(t["color"], (area > 0.02).astype(np.float32), s / 220), area * amount)

BURN = SCALP[:12] + [(0.3205, 0.3050), (0.3175, 0.3300), (0.3090, 0.3520), (0.2900, 0.3540), (0.2785, 0.3400), (0.2765, 0.3180), (0.2790, 0.3000)] + SCALP[15:]      # the scalp with short sideburns
NATHAN, JONATHAN = NATHAN + BURN[12:], JONATHAN + BURN[12:]
RAUL = [(0.500, 0.0), (0.4990, 0.1350), (0.4880, 0.1345), (0.4760, 0.1350), (0.4600, 0.1395), (0.4400, 0.1450), (0.4200, 0.1495), (0.4000, 0.1535), (0.3820, 0.1580), (0.3670, 0.1655), (0.3560, 0.1765), (0.3490, 0.1915), (0.3445, 0.2110), (0.3370, 0.2350), (0.3275, 0.2630)] + BURN[12:]
BESIDE = [(0.2925, 0.310), (0.2915, 0.350), (0.3000, 0.362), (0.3200, 0.358), (0.3300, 0.318), (0.3420, 0.330), (0.3380, 0.400), (0.3180, 0.415), (0.2830, 0.410), (0.2800, 0.380), (0.2790, 0.345), (0.2765, 0.322), (0.2800, 0.306)]

def sideburns(p):
    """Clean skin round the place of the new sideburns: the photographed ones are thin and brown. Call before thatch(..., area=BURN), which paints short ones down to the middle of the ear."""
    area = zone(p.size["head"], BESIDE, 0.004); skin.clean(p, area); iron(p, area)

def cut(p, tones, low=1.705, **kw):
    """A haircut whose strips stand only on the top of the head, above `low` (metres); the shaved sides are painted hair on the skin. See people.crop for the rest."""
    whole = p.head["hair"]; p.head["hair"] = (whole * pt.smooth(low - 0.022, low + 0.010, p.canvas("head").pos[..., 1])).astype(np.float32); crop(p, tones, **kw); p.head["hair"] = whole

def tousled(p, tones, top=0.032, sides=0.013, fringe=0.045, side=0.42, seed=9):
    """Short straight hair that does not lie like a cap: the cut of the others, and over its front third loose locks that fall forward and a little to his left. Neighbours share a lock, every lock has its own
    direction, height and length, so the hairline is uneven and the forehead shows between them; streaks of light and shade run along the strands. fringe: length of the locks in metres; side: how far they go to his left."""
    cut(p, tones, top=top, sides=sides, spacing=0.0042, messy=0.60, up=0.20, lie=22); s = p.size["head"]; h = pt.blur(p.head["hair"], s / 300); r = np.random.default_rng(seed); root, n, tx = hair.scatter(p, pt.smooth(0.50, 0.95, h).astype(np.float32), 0.0040, seed, min_y=1.70)
    k = pt.smooth(0.018, 0.062, root[:, 2]) * pt.smooth(1.712, 1.738, root[:, 1]); on = k > r.random(len(root)); root, n, N = root[on], n[on], int(on.sum()); turn, high, far = (pt.noise3(root, 0.013, 1, seed + i) for i in (1, 2, 3)); thin = r.random(N) < 0.45
    flow = np.stack([side + 0.85 * turn + 1.6 * root[:, 0] + r.normal(0, 0.10, N), np.full(N, -0.10), np.ones(N)], 1); long = fringe * (0.80 + 0.45 * far) * r.uniform(0.70, 1.15, N); lift = np.clip(25 + 20 * high + r.normal(0, 5, N), 8, 52)
    hair.cards(p, "hair", root, n, flow, long, np.where(thin, 0.0062, 0.0086), lift, (4, 2), pull=(0, -0.10, 0), curl=lift * 0.95 + np.degrees(long / 0.105), segments=3, twist=0.45, shade=0.62, seed=seed, order=np.where(thin, 4 + r.integers(2, size=N), r.integers(4, size=N)), clear=True)
    ids = np.unique(mx.tris(p.m, "_hair").astype(int)); q = p.m.verts["pos"][ids].astype(float); ids, q = ids[q[:, 1] > 1.705], q[q[:, 1] > 1.705]; light = pt.noise3(q * [1, 0.25, 0.25], 0.0042, 2, seed + 7); p.m.verts["color"][ids, 0] = np.clip(p.m.verts["color"][ids, 0] * (0.80 + 0.55 * light), 30, 255).astype(np.uint8)

def mound(p, height, seed=5):
    """Lift the skin under thick hair. height: picture of the lift in metres. It keeps its bone weights and face shapes, so it moves with lips and jaw."""
    m = p.m; ids = np.unique(mx.tris(m, "_head")[skin.head_parts(p) == 0].astype(int)); s = height.shape[0]; uv = np.clip((m.verts["uv"][ids] * s).astype(int), 0, s - 1); q = m.verts["pos"].astype(float); n = mx.smooth_normals(m); h = pt.blur(height.astype(np.float32), s / 260)[uv[:, 1], uv[:, 0]]; h = h * (1 + 0.16 * pt.noise3(q[ids], 0.016, 2, seed)); new = q.copy(); new[ids] += n[ids] * h[:, None]
    w = mx.weld(q); cnt = np.bincount(w); new = np.stack([np.bincount(w, new[:, j])[w] / cnt[w] for j in range(3)], 1); mx.move(m, new); m.verts["normal"][ids] = mx.smooth_normals(m)[ids]; p.changed()

def strands(p, tones, area, angle, length=30, seed=14, solid=1.0, stray=1.0, thin=2.2):
    """Combed hair painted over the skin inside `area`: a dark ground, then long fine strokes that catch the light. angle: picture of the combing direction in radians; stray: how many single hairs stand outside the edge; thin: how quickly hairs get fewer toward the edge."""
    t = p.t["head"]; s = p.size["head"]; z = s / 2048; ground = pt.ramp(tones, 0.10 + 0.10 * pt.noise(s, 24 * z, seed, 2)) * 0.62; edge = pt.smooth(0.05, 0.9, area)
    cover, tone = pt.strokes(np.clip(area * 1.05, 0, 1) ** thin, angle, length * z, 0.85 * z, 5.5 * z * z, seed, 0.16, 0.0, 0.55); fringe, tone2 = pt.strokes(np.clip(pt.blur(area, 3 * z) * 0.9, 0, 1) * (1 - 0.7 * edge) * stray, angle, length * 0.55 * z, 0.62 * z, 12 * z * z, seed + 1, 0.22, 0.0, 0.6); drift = 0.18 * pt.noise(s, 40 * z, seed + 2, 3)
    middle = lambda c, v: v - float((c * v).sum() / max(c.sum(), 1)); tone, tone2 = middle(cover, tone), middle(fringe, tone2); c = pt.mix(t["color"], ground, (0.34 * pt.smooth(0.05, 0.60, area) + 0.59 * pt.smooth(0.45, 1.0, area)) * solid); c = pt.mix(c, pt.ramp(tones, 0.34 + tone2 + drift), fringe * 0.9); c = pt.mix(c, pt.ramp(tones, 0.46 + tone * 1.2 + drift), cover * pt.smooth(0.02, 0.35, area) * (0.62 + 0.38 * pt.smooth(0.45, 0.90, area))); t["color"] = np.clip(c, 0, 1).astype(np.float32)
    t["normal"] = pt.add_normal(pt.mix(t["normal"], pt.blur(t["normal"], 4 * z), edge), pt.bump((cover * (0.8 + tone) * 1.5 + fringe * 0.7).astype(np.float32), 1.0), np.clip(area * 1.5, 0, 1)); t["skin"] = t["skin"] * (1 - np.maximum(edge, fringe * 0.8)); t["rough"] = pt.mix(t["rough"], np.full((s, s), 0.74, np.float32), edge)

def tufts(p, tones, seed=15, size=512, fine=1.0):
    """The cut-out picture for beard and moustache strips: a few strands each, of very different length, so a strip never reads as a leaf. Cells 6 and 7 hold lashes."""
    fringe = dict(count=lambda r: int(r.integers(5, 8)), length=(0.7, 1.0), gather=0.1, wave=0.0, thick=(3.0, 1.0), margin=0.10, start=0)
    p.t["beard"] = hair.picture(4, 2, size, calm(tones), seed, root=0.95, bumpy=0.5, count=lambda r: int(r.integers(9, 15)), length=(0.30, 1.0), gather=lambda r: r.uniform(-0.10, 0.25), wave=lambda r: r.uniform(0.01, 0.06), waves=1.1, thick=(4.6 * fine, 1.4), margin=0.06, start=0.18, cells={6: fringe, 7: fringe})

def comb(p, area, spacing, length, width, lift, flow, seed=16, soft=0.0, curl=18, pull=(0, -0.08, 0), segments=2, lying=0.6):
    """Lay strips over the mound. flow: function of (place, picture place) giving the combing direction; length: metres, or a function of the picture place."""
    r = np.random.default_rng(seed); root, n, tx = hair.scatter(p, area, spacing, seed); N = len(root); L = (length(tx) if callable(length) else np.full(N, length)) * r.uniform(0.75, 1.15, N); d = flow(root, tx) + r.normal(0, 0.13, (N, 3))
    return hair.cards(p, "beard", root, n, d, L, width * r.uniform(0.8, 1.2, N), lift + r.normal(0, 5, N), (4, 2), pull=pull, curl=curl + r.normal(0, 8, N), segments=segments, twist=0.18, sink=0.0015, shade=0.90, soft=soft, seed=seed, narrow=0.7, round_normal=lying, order=r.integers(6, size=N))

# Outlines, his right side.
MOUSTACHE = [(0.500, 0.3665), (0.478, 0.3615), (0.458, 0.3650), (0.441, 0.3770), (0.427, 0.3930), (0.4185, 0.4085), (0.4260, 0.4110), (0.4390, 0.4010), (0.4600, 0.3955), (0.482, 0.3935), (0.500, 0.3955)]
SOUL = [(0.500, 0.4225), (0.4915, 0.4240), (0.4885, 0.4310), (0.4860, 0.4400), (0.4780, 0.4470), (0.500, 0.4480)]

def moustache(p, tones, outline=MOUSTACHE, thick=0.0048, length=0.0105, spacing=0.0026, picture=True, lift=13, ragged=0.38):
    """A thick, proud moustache, combed out from the middle over the upper lip."""
    s = p.size["head"]; a = edge(s, outline, 0.0052, 0.0050, 36); x, y = skin.grid(s); side = np.sign(x - 0.5); out = np.clip(np.abs(x - 0.5) / 0.075, 0, 1); angle = np.pi / 2 - side * (0.30 + 0.75 * out) * pt.smooth(0.0, 0.06, out); mound(p, pt.smooth(0.1, 1.0, pt.blur(a, s / 200)) * thick * (0.55 + 0.75 * pt.smooth(0.370, 0.396, y))); strands(p, tones, a, angle, 30, stray=1.3)
    if picture: tufts(p, tones)
    flow = lambda q, tx: np.stack([np.sign(tx[:, 0] - 0.5 + 1e-4) * (0.35 + 1.0 * np.clip(np.abs(tx[:, 0] - 0.5) / 0.075, 0, 1)), np.full(len(q), -1.0), np.full(len(q), 0.10)], 1); long = lambda tx: length * (0.80 + 0.45 * np.clip(np.abs(tx[:, 0] - 0.5) / 0.075, 0, 1)) * (1 + ragged * np.random.default_rng(99).uniform(-1, 1, len(tx))); inner = np.clip(a * 1.6 - 0.6, 0, 1) * pt.smooth(0.4040, 0.3950, y - 0.012 * out); comb(p, inner.astype(np.float32), spacing, long, 0.0062, lift, flow, 17)

# A goatee: chin and the strip down from the corners of the mouth. A short full beard: cheeks from the sideburn down, jaw, chin, a little of the throat.
GOATEE = [(0.500, 0.4460), (0.4800, 0.4445), (0.4620, 0.4360), (0.4490, 0.4210), (0.4400, 0.4030), (0.4270, 0.4070), (0.4240, 0.4300), (0.4310, 0.4580), (0.4500, 0.4850), (0.4760, 0.4990), (0.500, 0.5025)]
BEARD = [(0.500, 0.4300), (0.4800, 0.4290), (0.4600, 0.4260), (0.4460, 0.4170), (0.4390, 0.4020), (0.4200, 0.3980), (0.3950, 0.4060), (0.3700, 0.4040), (0.3500, 0.3900), (0.3350, 0.3640), (0.3250, 0.3300), (0.3215, 0.2900), (0.2800, 0.2900), (0.2770, 0.3400), (0.2810, 0.4000), (0.2960, 0.4500), (0.3260, 0.4980), (0.3700, 0.5300), (0.4300, 0.5480), (0.500, 0.5540)]

def down(tx, q, spread=0.45):
    """Combing direction of chin and jaw: down, a little outward, and forward under the chin."""
    side = np.sign(tx[:, 0] - 0.5 + 1e-4); out = np.clip(np.abs(tx[:, 0] - 0.5) / 0.12, 0, 1); return np.stack([side * spread * out * (1 - 0.4 * out), np.full(len(q), -1.0), 0.10 + 0.55 * pt.smooth(1.60, 1.53, q[:, 1])], 1)

def goatee(p, tones, thick=0.0060, length=0.014, spacing=0.0032):
    """Moustache and chin beard that meet beside the mouth, cheeks clean."""
    s = p.size["head"]; a = np.maximum(edge(s, GOATEE, 0.0095, 0.005, 34), zone(s, SOUL, 0.004) * 0.9); x, y = skin.grid(s); side = np.sign(x - 0.5); chin = pt.smooth(0.425, 0.470, y); angle = np.pi / 2 - side * 0.35 * np.clip(np.abs(x - 0.5) / 0.08, 0, 1); mound(p, pt.smooth(0.1, 1.0, pt.blur(a, s / 150)) * thick * (0.45 + 0.85 * chin)); strands(p, tones, a, angle, 26, solid=0.86); tufts(p, tones)
    inner = np.clip(a * 1.5 - 0.5, 0, 1).astype(np.float32); comb(p, inner, spacing, lambda tx: length * (0.7 + 0.6 * pt.smooth(0.43, 0.49, tx[:, 1])), 0.0070, 17, lambda q, tx: down(tx, q), 21, curl=14); moustache(p, tones, thick=0.0036, length=0.0090, spacing=0.0030, picture=False)

def beard(p, tones, thick=(0.0045, 0.0120), length=(0.0100, 0.0200), spacing=0.0034):
    """A full beard, kept short and even: thin on the cheeks, deep at jaw and chin, with a clean edge."""
    s = p.size["head"]; x, y = skin.grid(s); u = np.minimum(x, 1 - x); lip = np.maximum(pt.smooth(0.405, 0.435, u) * pt.smooth(0.470, 0.450, y), 0.9 * pt.smooth(0.300, 0.288, u) * pt.smooth(0.440, 0.410, y)); a = edge(s, BEARD, 0.0125 - 0.0085 * lip, 0.007 * (1 - lip), 33) * (1 - 0.36 * pt.smooth(0.375, 0.330, y)); a = np.maximum(a, zone(s, SOUL, 0.003)); side = np.sign(x - 0.5); jaw = pt.smooth(0.400, 0.480, y); away = np.clip(np.abs(x - 0.5) / 0.2, 0, 1); angle = np.pi / 2 - side * (0.30 - 0.55 * pt.smooth(0.5, 1.0, away)) * pt.smooth(0.0, 0.10, away); soft = pt.smooth(0.05, 1.0, pt.blur(a, s / 90))
    mound(p, soft * (thick[0] + (thick[1] - thick[0]) * jaw * pt.smooth(0.565, 0.520, y))); strands(p, tones, a, angle, 30); tufts(p, tones); inner = (np.clip(a * 1.5 - 0.5, 0, 1) * np.maximum(pt.smooth(0.405, 0.465, y), 0.10)).astype(np.float32); low = lambda tx: pt.smooth(0.40, 0.49, tx[:, 1]); comb(p, inner, spacing, lambda tx: length[0] + (length[1] - length[0]) * low(tx), 0.0085, 20, lambda q, tx: down(tx, q, 0.25) + np.array([0, 0, 0.35]) * pt.smooth(0.10, 0.19, np.abs(tx[:, 0] - 0.5))[:, None], 23, curl=18)
    moustache(p, tones, thick=0.0050, length=0.0115, spacing=0.0028, picture=False)

def patchy(p, tones, seed=47):
    """A beard that never quite grew in. Chin and upper lip do best, with a gap under the nose; along the jaw stand loose islands with bare skin between them, no two sides alike; cheeks and the strip
    under the ears stay empty but for a few single hairs, and those are the longest of all."""
    s = p.size["head"]; z = s / 2048; x, y = skin.grid(s); u = np.abs(x - 0.5); grow = skin.beard_zone(s, 0.008); blob = lambda at, rx, ry, soft=0.8: skin.blob(s, at, rx, ry, soft)
    crumb = np.clip(0.50 + 0.95 * pt.noise(s, 16 * z, seed + 1, 2), 0, 1); isle = pt.smooth(-0.02, 0.30, pt.noise(s, 58 * z, seed, 2)); jaw = pt.smooth(0.398, 0.450, y) * pt.smooth(0.550, 0.520, y) * pt.smooth(0.200, 0.165, u)
    lip = edge(s, MOUSTACHE, 0.0070, 0.0075, seed + 2) * (1 - 0.80 * blob((0.496, 0.380), 0.010, 0.034, 0.7)); chin = np.clip(blob((0.506, 0.476), 0.066, 0.040, 0.75) * 1.25, 0, 1); soul = blob((0.4985, 0.437), 0.012, 0.016, 0.7)
    full = np.clip(np.maximum.reduce([chin * (0.50 + 0.60 * crumb), lip * (0.45 + 0.60 * crumb), 0.80 * soul * crumb, 0.85 * jaw * isle * (0.35 + 0.75 * crumb)]), 0, 1).astype(np.float32); full = full * np.maximum(grow, lip); side = np.sign(x - 0.5); angle = np.pi / 2 - side * 0.45 * np.clip(u / 0.09, 0, 1)
    mound(p, pt.smooth(0.15, 1.0, pt.blur(full, s / 220)) * 0.0016); skin.stubble(p, tones[0], 0.80, 9, seed + 3, zone=np.clip(full + 0.05 * grow, 0, 1), per=7.5); strands(p, tones, (np.clip(full * 1.5 - 0.55, 0, 1) * 0.85).astype(np.float32), angle, 20, seed + 4, solid=0.30, stray=1.5)
    t = p.t["head"]
    if "rough" in t: t["rough"] = pt.mix(t["rough"], np.full_like(t["rough"], 0.84), np.clip(full * 1.3, 0, 1)).astype(np.float32)      # hair does not shine like the skin it stands on
    wisp = dict(count=lambda r: int(r.integers(1, 3)), length=(0.75, 1.0), gather=0.0, wave=lambda r: r.uniform(0.05, 0.16), waves=1.4, thick=(8.5, 3.0), margin=0.20, start=0); p.t["beard"] = hair.picture(4, 2, 512, calm(tones), seed, root=0.95, bumpy=0.5, count=lambda r: int(r.integers(4, 9)), length=(0.30, 1.0), gather=lambda r: r.uniform(-0.25, 0.10), wave=lambda r: r.uniform(0.02, 0.10), waves=1.2, thick=(3.9, 1.4), margin=0.08, start=0.18, cells={5: wisp, 6: wisp, 7: wisp})
    def lay(area, spacing, length, width, lift, cells, seed, curl, pull=(0, -0.08, 0)):
        r = np.random.default_rng(seed); root, n, tx = hair.scatter(p, np.clip(area, 0, 1).astype(np.float32), spacing, seed); N = len(root); d = np.stack([np.sign(tx[:, 0] - 0.5) * 0.55 * np.clip(np.abs(tx[:, 0] - 0.5) / 0.08, 0, 1), np.full(N, -1.0), 0.15 + 0.5 * pt.smooth(1.60, 1.53, root[:, 1])], 1) + r.normal(0, 0.24, (N, 3)); long = length * r.uniform(0.60, 1.30, N)
        hair.cards(p, "beard", root, n, d, long, width * r.uniform(0.8, 1.2, N), lift + r.normal(0, 8, N), (4, 2), pull=pull, curl=curl + r.normal(0, 14, N), segments=2, twist=0.3, sink=0.0015, shade=0.90, seed=seed, narrow=0.7, round_normal=0.6, order=r.choice(cells, N))
    some = np.clip(full * 1.6 - 0.45, 0, 1); lay(some * chin, 0.0034, 0.0165, 0.0062, 25, (0, 1, 2, 3, 4), seed + 5, 16); lay(some * lip, 0.0033, 0.0085, 0.0052, 15, (0, 1, 2, 3, 4), seed + 6, 14); lay(some * jaw * (1 - chin), 0.0042, 0.0092, 0.0055, 18, (0, 1, 2, 3, 4), seed + 7, 20)
    lay(np.clip(grow * (1 - full) * (0.25 + jaw), 0, 1) * (1 - lip), 0.0085, 0.0135, 0.0042, 32, (5, 6, 7), seed + 8, 30)
