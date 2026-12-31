"""Well-kept facial hair: a boxer's moustache, a goatee, a short full beard.

Three layers make it look thick instead of drawn on: the skin itself swells into a low mound, combed strands are painted on the mound, and short strips of
hair lie over it and break up the outline. Places are fractions of the head picture (see skin.py); everything is mirrored from his right side (x below 0.5).
"""
import numpy as np

import hair
import mesh as mx
import paint as pt
import skin

both = lambda half: half + [(1 - x, y) for x, y in reversed(half)]

def zone(size, half, soft=0.004):
    """Mask of an outline given for one side: points from the middle at the top, round the outside, back to the middle at the bottom."""
    return pt.region(size, both(half), soft)

def thatch(p, tones, close=0.045, area=None, length=30, seed=19):
    """Close shaved partings and thin spots: wherever hair stands all round, paint combed hair over the bare scalp. area: extra picture mask that shall be hair too."""
    s = p.size["head"]; z = 512; h = pt.cv2.resize(np.clip(p.head["hair"], 0, 1).astype(np.float32), (z, z), interpolation=pt.cv2.INTER_AREA); k = pt.cv2.getStructuringElement(pt.cv2.MORPH_ELLIPSE, (int(close * z) | 1,) * 2); m = pt.smooth(0.25, 0.60, pt.blur(h, 2.0)); m = np.pad(m, 40, mode="edge"); m = pt.cv2.morphologyEx(m, pt.cv2.MORPH_CLOSE, k)[40:-40, 40:-40]; full = pt.cv2.resize(pt.blur(m, 2.0), (s, s), interpolation=pt.cv2.INTER_LINEAR); full = full if area is None else np.maximum(full, area)
    cv = p.canvas("head"); away = cv.pos - np.array([0.006, 1.800, -0.030]); q = cv.pos; ok = cv.on; du = (np.roll(q, -1, 1) - np.roll(q, 1, 1)) * (ok & np.roll(ok, -1, 1) & np.roll(ok, 1, 1))[..., None]; dv = (np.roll(q, -1, 0) - np.roll(q, 1, 0)) * (ok & np.roll(ok, -1, 0) & np.roll(ok, 1, 0))[..., None]; angle = np.arctan2((dv * away).sum(-1), (du * away).sum(-1)).astype(np.float32)
    bare = np.clip(full * (1 - pt.smooth(0.35, 0.85, pt.blur(p.head["hair"], s / 260))), 0, 1).astype(np.float32); strands(p, tones, bare, angle, length, seed, 0.9); p.head["hair"] = np.maximum(p.head["hair"], full).astype(np.float32); p.head["skin"] = np.minimum(p.head["skin"], 1 - full)

def mound(p, height, seed=5):
    """Lift the skin under thick hair. height: picture of the lift in metres. It keeps its bone weights and face shapes, so it moves with lips and jaw."""
    m = p.m; ids = np.unique(mx.tris(m, "_head")[skin.head_parts(p) == 0].astype(int)); s = height.shape[0]; uv = np.clip((m.verts["uv"][ids] * s).astype(int), 0, s - 1); q = m.verts["pos"].astype(float); n = mx.smooth_normals(m); h = pt.blur(height.astype(np.float32), s / 260)[uv[:, 1], uv[:, 0]]; h = h * (1 + 0.16 * pt.noise3(q[ids], 0.016, 2, seed)); new = q.copy(); new[ids] += n[ids] * h[:, None]
    w = mx.weld(q); cnt = np.bincount(w); new = np.stack([np.bincount(w, new[:, j])[w] / cnt[w] for j in range(3)], 1); mx.move(m, new); m.verts["normal"][ids] = mx.smooth_normals(m)[ids]; p.changed()

def strands(p, tones, area, angle, length=30, seed=14, solid=1.0):
    """Combed hair painted over the skin inside `area`: a dark ground, then long fine strokes that catch the light. angle: picture of the combing direction in radians."""
    t = p.t["head"]; s = p.size["head"]; z = s / 2048; ground = pt.ramp(tones, 0.10 + 0.10 * pt.noise(s, 24 * z, seed, 2)) * 0.62; edge = pt.smooth(0.05, 0.9, area)
    cover, tone = pt.strokes(np.clip(area * 1.05, 0, 1), angle, length * z, 0.85 * z, 5.5 * z * z, seed, 0.16, 0.0, 0.55); fringe, tone2 = pt.strokes(np.clip(pt.blur(area, 3 * z) * 0.9, 0, 1) * (1 - 0.7 * edge), angle, length * 0.55 * z, 0.62 * z, 12 * z * z, seed + 1, 0.22, 0.0, 0.6); drift = 0.18 * pt.noise(s, 40 * z, seed + 2, 3)
    c = pt.mix(t["color"], ground, pt.smooth(0.25, 0.95, area) * 0.93 * solid); c = pt.mix(c, pt.ramp(tones, 0.30 + (tone2 - 0.5) + drift), fringe * 0.9); c = pt.mix(c, pt.ramp(tones, 0.40 + (tone - 0.5) * 1.1 + drift), cover * pt.smooth(0.15, 0.7, area)); t["color"] = np.clip(c, 0, 1).astype(np.float32)
    t["normal"] = pt.add_normal(pt.mix(t["normal"], pt.blur(t["normal"], 4 * z), edge), pt.bump((cover * tone * 1.5 + fringe * 0.7).astype(np.float32), 1.0), np.clip(area * 1.5, 0, 1)); t["skin"] = t["skin"] * (1 - np.maximum(edge, fringe * 0.8)); t["rough"] = pt.mix(t["rough"], np.full((s, s), 0.60, np.float32), edge)

def tufts(p, tones, seed=15, size=512, fine=1.0):
    """The cut-out picture for beard and moustache strips: many thin strands per strip, soft ends. Cells 6 and 7 hold lashes."""
    fringe = dict(count=lambda r: int(r.integers(5, 8)), length=(0.7, 1.0), gather=0.1, wave=0.0, thick=(3.0, 1.0), margin=0.10, start=0)
    p.t["beard"] = hair.picture(4, 2, size, tones, seed, root=0.80, count=lambda r: int(r.integers(26, 38)), length=(0.55, 1.0), gather=lambda r: r.uniform(0.05, 0.35), wave=lambda r: r.uniform(0.0, 0.05), waves=1.2, thick=(2.2 * fine, 0.8), cells={6: fringe, 7: fringe})

def comb(p, area, spacing, length, width, lift, flow, seed=16, soft=0.0, curl=18, pull=(0, -0.08, 0), segments=2, lying=0.6):
    """Lay strips over the mound. flow: function of (place, picture place) giving the combing direction; length: metres, or a function of the picture place."""
    r = np.random.default_rng(seed); root, n, tx = hair.scatter(p, area, spacing, seed); N = len(root); L = (length(tx) if callable(length) else np.full(N, length)) * r.uniform(0.75, 1.15, N); d = flow(root, tx) + r.normal(0, 0.13, (N, 3))
    return hair.cards(p, "beard", root, n, d, L, width * r.uniform(0.8, 1.2, N), lift + r.normal(0, 5, N), (4, 2), pull=pull, curl=curl + r.normal(0, 8, N), segments=segments, twist=0.18, sink=0.0015, shade=0.80, soft=soft, seed=seed, narrow=0.7, round_normal=lying, order=r.integers(6, size=N))

# Outlines, his right side.
MOUSTACHE = [(0.500, 0.3665), (0.478, 0.3615), (0.458, 0.3650), (0.441, 0.3770), (0.427, 0.3930), (0.4185, 0.4085), (0.4260, 0.4110), (0.4390, 0.4010), (0.4600, 0.3955), (0.482, 0.3935), (0.500, 0.3955)]
SOUL = [(0.500, 0.4235), (0.488, 0.4245), (0.4855, 0.4320), (0.4900, 0.4420), (0.500, 0.4460)]

def moustache(p, tones, outline=MOUSTACHE, thick=0.0048, length=0.0105, spacing=0.0026, picture=True, lift=13):
    """A thick, proud moustache, combed out from the middle over the upper lip."""
    s = p.size["head"]; a = zone(s, outline, 0.0035); x, y = skin.grid(s); side = np.sign(x - 0.5); out = np.clip(np.abs(x - 0.5) / 0.075, 0, 1); angle = np.pi / 2 - side * (0.30 + 0.75 * out); mound(p, pt.smooth(0.1, 1.0, pt.blur(a, s / 200)) * thick); strands(p, tones, a, angle, 26)
    if picture: tufts(p, tones)
    flow = lambda q, tx: np.stack([np.sign(tx[:, 0] - 0.5 + 1e-4) * (0.35 + 1.0 * np.clip(np.abs(tx[:, 0] - 0.5) / 0.075, 0, 1)), np.full(len(q), -1.0), np.full(len(q), 0.10)], 1); long = lambda tx: length * (0.80 + 0.45 * np.clip(np.abs(tx[:, 0] - 0.5) / 0.075, 0, 1)); inner = np.clip(a * 1.6 - 0.6, 0, 1) * pt.smooth(0.4040, 0.3950, y - 0.012 * out); comb(p, inner.astype(np.float32), spacing, long, 0.0062, lift, flow, 17)

# A goatee: chin and the strip down from the corners of the mouth. A short full beard: cheeks from the sideburn down, jaw, chin, a little of the throat.
GOATEE = [(0.500, 0.4460), (0.4800, 0.4440), (0.4600, 0.4330), (0.4480, 0.4180), (0.4380, 0.4010), (0.4200, 0.4060), (0.4160, 0.4300), (0.4240, 0.4600), (0.4460, 0.4900), (0.4750, 0.5060), (0.500, 0.5100)]
BEARD = [(0.500, 0.4300), (0.4800, 0.4290), (0.4600, 0.4260), (0.4460, 0.4170), (0.4390, 0.4020), (0.4200, 0.3960), (0.3950, 0.4050), (0.3700, 0.4030), (0.3480, 0.3870), (0.3340, 0.3600), (0.3240, 0.3300), (0.3080, 0.3300), (0.2960, 0.3480), (0.2920, 0.4000), (0.3000, 0.4500), (0.3260, 0.4980), (0.3700, 0.5300), (0.4300, 0.5480), (0.500, 0.5540)]

def down(tx, q, spread=0.45):
    """Combing direction of chin and jaw: down, a little outward, and forward under the chin."""
    side = np.sign(tx[:, 0] - 0.5 + 1e-4); out = np.clip(np.abs(tx[:, 0] - 0.5) / 0.12, 0, 1); return np.stack([side * spread * out * (1 - 0.4 * out), np.full(len(q), -1.0), 0.10 + 0.55 * pt.smooth(1.60, 1.53, q[:, 1])], 1)

def goatee(p, tones, thick=0.0060, length=0.014, spacing=0.0032):
    """Moustache and chin beard that meet beside the mouth, cheeks clean."""
    s = p.size["head"]; a = np.maximum(zone(s, GOATEE, 0.004), zone(s, SOUL, 0.003)); x, y = skin.grid(s); side = np.sign(x - 0.5); chin = pt.smooth(0.425, 0.470, y); angle = np.pi / 2 - side * 0.35 * np.clip(np.abs(x - 0.5) / 0.08, 0, 1); mound(p, pt.smooth(0.1, 1.0, pt.blur(a, s / 180)) * thick * (0.55 + 0.75 * chin)); strands(p, tones, a, angle, 28); tufts(p, tones)
    inner = np.clip(a * 1.5 - 0.5, 0, 1).astype(np.float32); comb(p, inner, spacing, lambda tx: length * (0.7 + 0.6 * pt.smooth(0.43, 0.49, tx[:, 1])), 0.0070, 17, lambda q, tx: down(tx, q), 21, curl=14); moustache(p, tones, thick=0.0036, length=0.0090, spacing=0.0030, picture=False)

def beard(p, tones, thick=(0.0045, 0.0120), length=(0.0100, 0.0200), spacing=0.0034):
    """A full beard, kept short and even: thin on the cheeks, deep at jaw and chin, with a clean edge."""
    s = p.size["head"]; a = np.maximum(zone(s, BEARD, 0.006), zone(s, SOUL, 0.003)); x, y = skin.grid(s); side = np.sign(x - 0.5); jaw = pt.smooth(0.400, 0.480, y); away = np.clip(np.abs(x - 0.5) / 0.2, 0, 1); angle = np.pi / 2 - side * (0.30 - 0.55 * pt.smooth(0.5, 1.0, away)) ; soft = pt.smooth(0.05, 1.0, pt.blur(a, s / 90))
    mound(p, soft * (thick[0] + (thick[1] - thick[0]) * jaw * pt.smooth(0.565, 0.520, y))); strands(p, tones, a, angle, 30); tufts(p, tones); inner = np.clip(a * 1.5 - 0.5, 0, 1).astype(np.float32); low = lambda tx: pt.smooth(0.40, 0.49, tx[:, 1]); comb(p, inner, spacing, lambda tx: length[0] + (length[1] - length[0]) * low(tx), 0.0085, 20, lambda q, tx: down(tx, q, 0.25) + np.array([0, 0, 0.35]) * pt.smooth(0.10, 0.19, np.abs(tx[:, 0] - 0.5))[:, None], 23, curl=18)
    moustache(p, tones, thick=0.0050, length=0.0115, spacing=0.0028, picture=False)
