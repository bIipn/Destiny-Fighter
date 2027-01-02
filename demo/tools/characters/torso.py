"""Bare skin from the neck down: clean up the photographed body, bring it to the colour of the face, and add what a camera sees up close.

Everything is painted by place on the body (metres on the avatar at its original size, before anybody's build is applied), so one recipe fits all four men and
runs across the seams of the picture. The neck and the top of the chest belong to the head picture; every function here paints both.
"""
import os

import cv2
import numpy as np
from scipy.spatial import cKDTree

import mesh as mx
import paint as pt
import skin

BOTH = ("body", "head")
NIPPLES = ((-0.1155, 1.3255), (0.1155, 1.3275))                   # places on the chest (x, y)
FLAT = np.array([0.5, 0.5, 1.0], np.float32)                       # a normal map that says nothing
grow = lambda a, s: cv2.resize(a.astype(np.float32), (s, s), interpolation=cv2.INTER_LINEAR)


# ---------------------------------------------------------------- where things are
def remember(p):
    """Keep the places of the untouched avatar: the map all skin painting goes by."""
    p.rest = {k: p.canvas(k) for k in BOTH}; p.rest_joints = p.m.bind_world()[0][0]

def bare(p, k):
    """Mask of the skin this module may touch on picture k: all of the body, and of the head only what lies below the jaw."""
    cv = p.rest[k]
    if k == "body": return cv.on.astype(np.float32)
    low = pt.smooth(1.560, 1.500, cv.pos[..., 1] - 0.10 * np.clip(-cv.pos[..., 2], 0, 1))
    return (low * cv.on * (skin.grid(p.size[k])[1] > 0.40)).astype(np.float32)

def texel(p, k):
    """How many millimetres of skin one picture point covers, for every place of picture k (the chest is painted coarser than the throat)."""
    if k in p.rest and hasattr(p.rest[k], "mm"): return p.rest[k].mm
    cv = p.rest[k]; q, ok = cv.pos, cv.on; size = []
    for axis in (1, 0): size.append(np.where(ok & np.roll(ok, -1, axis), np.linalg.norm(np.roll(q, -1, axis) - q, axis=2), 0) * 1000)
    a = np.sqrt(size[0] * size[1]); f = (a > 0) & (bare(p, k) > 0.5); mid = float(np.median(a[f])); a = np.where(f, np.clip(a, 0.4 * mid, 4 * mid), 0).astype(np.float32)
    cv.mm = np.where(ok, pt.blur(a, 6) / np.maximum(pt.blur(f.astype(np.float32), 6), 1e-3), mid).astype(np.float32); cv.mm[cv.mm < 0.05] = mid; return cv.mm

def angle_of(cv, flow):
    """Which way a field of directions (one per picture point) runs across the picture, in radians."""
    q, ok = cv.pos, cv.on; slope = []
    for axis in (1, 0):
        both = ok & np.roll(ok, -1, axis) & np.roll(ok, 1, axis); slope.append(((np.roll(q, -1, axis) - np.roll(q, 1, axis)) * both[..., None] * flow).sum(-1))
    return np.arctan2(slope[1], slope[0]).astype(np.float32)

def relief(p, k, height, m):
    """Add relief to the skin of picture k. height: picture in millimetres."""
    t = p.t[k]; t["normal"] = pt.add_normal(t["normal"], pt.bump((height / texel(p, k)).astype(np.float32), 1.0), m)

def tint(p, k, factor, amount):
    """Multiply the colour of picture k by (r, g, b), as much as the mask `amount` says."""
    t = p.t[k]; t["color"] = np.clip(t["color"] * (1 + (np.array(factor, np.float32) - 1) * amount[..., None]), 0, 1).astype(np.float32)


# ---------------------------------------------------------------- from photograph to bare body
def unprint(p):
    """The avatar came in swimming trunks. Lay skin over them: the thigh just below, copied upward, and the waist filled in from above.
    The same for everybody, so it is done once and kept."""
    t = p.t["body"]; s = p.size["body"]; kept = os.path.join(mx.WORK, "raw", f"bare_{s}.npz")
    if os.path.exists(kept): z = np.load(kept); t["color"], t["normal"] = z["color"].astype(np.float32) / 65535, z["normal"].astype(np.float32) / 65535; return
    cv = p.rest["body"]; y = cv.pos[..., 1]; middle = np.abs(cv.pos[..., 0]) < 0.24; c = t["color"]; warm = c[..., 0] - c[..., 2]
    cloth = (cv.on & (y > 0.76) & (y < 1.050) & middle).astype(np.float32); odd = pt.blur(((warm < 0.10) | (pt.luma(c) < 0.30)).astype(np.float32) * cloth, s / 340) > 0.06
    m = ((y > 0.780) & (y < 1.000) & (cloth > 0)) | odd; good = cv.on & ~m & (y > 0.62) & (y < 1.16) & middle; q = cv.pos[m].astype(float)
    far = np.where(q[:, 1] < 0.90, 0.770 - (q[:, 1] - 0.770) * 0.55, 1.055 + (1.050 - q[:, 1]) * 0.55); src = cKDTree(cv.pos[good]).query(np.column_stack([q[:, 0], far, q[:, 2]]), workers=2)[1]
    c[m] = c[good][src]; n = t["normal"].copy(); n[m] = n[good][src]; soft = np.clip(1 - np.abs(pt.blur(m.astype(np.float32), s / 200) - 0.5) * 2, 0, 1)
    t["color"] = pt.mix(c, pt.blur_in(c, cv.on.astype(np.float32), s / 200), soft * 0.8); t["normal"] = pt.mix(n, pt.blur(n, s / 200), soft)
    tmp = f"{kept}.{os.getpid()}.npz"; np.savez(tmp, **{n: (np.clip(t[n], 0, 1) * 65535).astype(np.uint16) for n in ("color", "normal")}); os.replace(tmp, kept)

def even(p, amount=0.6, wide=0.035):
    """Take out stains and shadows that the photograph carries: large uneven patches of the body are pulled toward its middle colour, pores and hair stay."""
    t = p.t["body"]; s = p.size["body"]; cv = p.rest["body"]; on = cv.on.astype(np.float32); z = 256; mm = texel(p, "body")
    small = cv2.resize(t["color"] * on[..., None], (z, z), interpolation=cv2.INTER_AREA); full = cv2.resize(on, (z, z), interpolation=cv2.INTER_AREA); r = wide * 1000 / float(np.median(mm[cv.on])) * z / s
    low = pt.blur(small, r) / np.maximum(pt.blur(full, r), 1e-3)[..., None]; mean = np.median(t["color"][cv.on], axis=0); keep = p.t["body"]["skin"] * (np.abs(cv.pos[..., 0]) < 0.50) * on
    gain = np.clip(mean / np.maximum(cv2.resize(low, (s, s), interpolation=cv2.INTER_LINEAR), 0.05), 0.7, 1.5); t["color"] = np.clip(t["color"] * (1 + (gain - 1) * amount * keep[..., None]), 0, 1).astype(np.float32)

def slack(p, at, size, amount=0.85):
    """Take the photographed muscles out of one area: a round belly shows none. at, size: middle and reach in metres."""
    for k in BOTH:
        t = p.t[k]; w = (np.exp(-np.sum(((p.rest[k].pos - np.array(at, np.float32)) / np.array(size, np.float32)) ** 2, -1)) * amount * bare(p, k)).astype(np.float32)
        t["normal"] = pt.mix(t["normal"], np.broadcast_to(FLAT, t["normal"].shape), w); t["color"] = pt.mix(t["color"], pt.blur_in(t["color"], p.rest[k].on.astype(np.float32), 20 if k == "body" else 40), w * 0.6)

def seam(p, reach=0.12, ring=None):
    """Bring the body to the colour of the neck where the two meet, and let what difference is left fade out over chest and shoulders. ring: places on the seam; needed once the body has other open edges too."""
    ring = p.m.verts["pos"][mx.open_edge(p.m, "_body")].astype(float) if ring is None else ring; near = []
    for k in ("head", "body"):
        cv = p.canvas(k, 1024 if k == "head" else 512); c = cv2.resize(pt.spread(p.t[k]["color"][..., :3], p.canvas(k).on), cv.on.shape[::-1], interpolation=cv2.INTER_AREA); c = pt.blur_in(c, cv.on.astype(np.float32), 2.0)      # spread: what lies beside the used area must not count, the seam runs right along its edge
        near.append(np.stack([c[cv.on][i].mean(0) for i in cKDTree(cv.pos[cv.on]).query(ring, k=12)[1]]))
    g = near[0] / np.maximum(near[1], 0.02); mean = np.median(g, axis=0); cv = p.canvas("body", 512); d, i = cKDTree(ring).query(cv.pos[cv.on], k=8); w = 1 / np.maximum(d, 0.004) ** 2; w /= w.sum(1, keepdims=True)
    own = np.einsum("nk,nkj->nj", w, g[i]); f = np.exp(-(d[:, :1] / reach) ** 2); gain = np.ones((512, 512, 3), np.float32) * mean.astype(np.float32); gain[cv.on] = mean * (1 - f) + own * f
    t = p.t["body"]; t["color"] = np.clip(t["color"] * grow(pt.spread(gain, cv.on), p.size["body"]), 0, 1).astype(np.float32)

def flesh(p, seed=41, rough=1.0, blotch=1.0):
    """Living skin: fine relief, larger unevenness, blood under the surface, a drier or oilier shine from place to place. Close to the seam of neck and body
    both photographs give way to plain skin: they have a different grain, and that is what would show as a line."""
    even(p); seam(p); ring = cKDTree(p.m.verts["pos"][mx.open_edge(p.m, "_body")].astype(float))
    for k in BOTH:
        cv = p.rest[k]; t = p.t[k]; s = p.size[k]; q = cv.pos; m = bare(p, k); now = p.canvas(k, 512); near = np.full((512, 512), 9.0, np.float32); near[now.on] = ring.query(now.pos[now.on])[0]; near = grow(near, s)
        n1, n2, n3, lines = pt.noise3(q, 0.090, 3, seed), pt.noise3(q, 0.028, 3, seed + 1), pt.noise3(q, 0.0085, 2, seed + 2), pt.noise3(q, 0.0034, 2, seed + 3)
        calm = pt.smooth(0.075 if k == "body" else 0.030, 0.006, near) * m; wide = s / (90 if k == "body" else 45)
        t["normal"] = pt.mix(t["normal"], np.broadcast_to(FLAT, t["normal"].shape), calm); t["color"] = pt.mix(t["color"], pt.blur_in(t["color"], cv.on.astype(np.float32), wide), calm * 0.85)
        t["rough"] = pt.mix(t["rough"], np.full((s, s), 0.52, np.float32), m); relief(p, k, (lines * 0.012 + n3 * 0.018) * rough + n2 * 0.09, m)
        red = np.clip(0.5 * n1 + 0.4 * n2, -1, 1) * 0.045 * blotch; shade = 0.020 * n3 + 0.012 * lines + 0.022 * n2; c = t["color"] * (1 + m[..., None] * (red[..., None] * np.array([0.35, -0.9, -0.8], np.float32) + shade[..., None]))
        t["color"] = np.clip(c, 0, 1).astype(np.float32); t["rough"] = np.clip(t["rough"] + m * (0.05 * n2 - 0.03 * lines + 0.03 * n1), 0.2, 1).astype(np.float32); t["skin"] = np.maximum(t["skin"], m)

def carve(p, amount=0.5, reach=0.085):
    """Shade in the grooves between the muscles, as far as they really are grooves on this man's body: straight into headlights a chest is otherwise one flat, pale area. Call after flesh, before anything is worn."""
    m = p.m
    for k in BOTH:
        cv = p.canvas(k, 512); o = np.ones((512, 512), np.float32); on = cv.on; o[on] = mx.occlusion(m, cv.pos[on].astype(float), cv.nrm[on].astype(float), reach, 48, skip=("_hair", "_beard")); o = pt.blur(np.squeeze(pt.spread(o, on)), 1.6); groove = pt.smooth(0.90, 0.52, o); rest = cv2.resize(p.rest[k].pos, (512, 512), interpolation=cv2.INTER_NEAREST)
        x, y = np.abs(rest[..., 0]), rest[..., 1]; where = pt.smooth(0.98, 1.05, y) * pt.smooth(1.60, 1.50, y) * pt.smooth(0.52, 0.42, x); groove = grow(groove * where, p.size[k]) * bare(p, k); tint(p, k, (0.80, 0.69, 0.65), groove * amount); p.t[k]["cavity"] = (np.asarray(p.t[k].get("cavity", 1.0), np.float32) * (1 - 0.40 * amount * groove)).astype(np.float32)

def arms(p, hair, hairy, vein):
    """Forearms and hands close up (see skin.arms); that recipe also roughens all other skin of the picture, so everything above the elbow is put back."""
    t = p.t["body"]; old = {n: t[n].copy() for n in ("color", "normal", "rough")}; skin.arms(p, hair, hairy, vein); k = pt.smooth(0.36, 0.46, np.abs(p.rest["body"].pos[..., 0]))
    for n, a in old.items(): t[n] = pt.mix(a, t[n], k)


# ---------------------------------------------------------------- what makes it a particular man's body
def sun(p, amount=1.0, sleeve=0.325, collar=1.455):
    """A farmer's tan: the chest, belly and back a shade paler than face, throat and forearms, with a soft edge where sleeves and collar end. Elbows, knees and shoulders a little redder."""
    for k in BOTH:
        q = p.rest[k].pos; m = bare(p, k); x, y, z = np.abs(q[..., 0]), q[..., 1], q[..., 2]; w = pt.noise3(q, 0.02, 2, 5) * 0.004; neck = collar - 0.75 * np.clip(0.075 - x, 0, 1) * (z > 0.02) + w
        pale = pt.smooth(sleeve + 0.012, sleeve - 0.012, x + w) * pt.smooth(neck + 0.012, neck - 0.012, y) * m; tint(p, k, (1.05, 1.085, 1.105), pale * amount)
        P = p.rest_joints; red = np.zeros(q.shape[:2], np.float32)
        for bone, r in (("L Forearm", 0.055), ("R Forearm", 0.055), ("L Calf", 0.075), ("R Calf", 0.075)): red += np.exp(-np.sum((q - P[mx.B[bone]]) ** 2, -1) / r ** 2)
        tint(p, k, (1.02, 0.91, 0.90), np.clip(red, 0, 1) * m)

def nipples(p, size=0.0130, rgb=(0.84, 0.72, 0.69)):
    """Areolas of a grown man: darker, a little uneven, with a small raised nipple."""
    for k in BOTH:
        q = p.rest[k].pos; m = bare(p, k); d = np.minimum(*(np.hypot(q[..., 0] - x, (q[..., 1] - y) * 1.12) + (q[..., 2] < 0) for x, y in NIPPLES)); d = d + pt.noise3(q, 0.008, 2, 9) * 0.0012
        if k == "body" or d.min() < size: area = pt.smooth(size, size * 0.62, d) * m; tint(p, k, rgb, area * 0.85); tint(p, k, (0.93, 0.88, 0.88), pt.smooth(0.0052, 0.0030, d) * m); relief(p, k, 0.9 * np.exp(-(d / 0.0036) ** 2) + area * (0.25 + 0.20 * pt.noise3(q, 0.0030, 1, 8)), m)

def moles(p, count=16, seed=1, rgb=(0.52, 0.36, 0.30)):
    """A few moles, never two men with the same ones."""
    r = np.random.default_rng(seed); cv = p.rest["body"]; f = np.argwhere(cv.on & (cv.pos[..., 1] > 0.55) & (np.abs(cv.pos[..., 0]) < 0.45)); at = [cv.pos[tuple(f[i])] for i in r.integers(len(f), size=count)]; big = r.gamma(3.0, 0.00055, count) + 0.0006
    for k in BOTH:
        q = p.rest[k].pos; m = bare(p, k); a = np.zeros(q.shape[:2], np.float32)
        for c, b in zip(at, big): a = np.maximum(a, pt.smooth(b, b * 0.45, np.linalg.norm(q - c, axis=-1)))
        tint(p, k, rgb, a * m * 0.8)

def veins(p, paths, height=0.55, wide=0.0021, seed=3):
    """Veins under the skin. paths: lists of (x, y, z) near the surface, for his left side; each is mirrored with a wobble of its own. height in millimetres."""
    cv = p.canvas("body", 512); rest = cv2.resize(p.rest["body"].pos, (512, 512), interpolation=cv2.INTER_NEAREST); on = cv2.resize(p.rest["body"].on.astype(np.uint8), (512, 512), interpolation=cv2.INTER_NEAREST) > 0
    tree = cKDTree(rest[on]); skin_at = rest[on]; r = np.random.default_rng(seed); lines = []
    for side in (1, -1):
        for path in paths:
            a = np.array(path, float) * [side, 1, 1]; t = np.linspace(0, 1, 90); at = np.stack([np.interp(t * (len(a) - 1), np.arange(len(a)), a[:, j]) for j in range(3)], 1); wob = sum(np.sin(t[:, None] * f * np.linalg.norm(a[-1] - a[0]) + r.uniform(0, 6.28, 3)) * g for f, g in ((60, 0.0040), (140, 0.0018)))
            hit = skin_at[tree.query(at + wob)[1]]
            for _ in range(3): hit[1:-1] = hit[1:-1] * 0.5 + (hit[:-2] + hit[2:]) * 0.25
            lines.append((hit, np.sin(np.pi * np.clip(t, 0.02, 0.98)) ** 0.35))
    for k in BOTH:
        q = p.rest[k].pos; m = bare(p, k) * p.t[k]["skin"]; h = np.zeros(q.shape[:2], np.float32)
        for hit, fade in lines:
            box = (m > 0.1) & (q > hit.min(0) - 0.01).all(-1) & (q < hit.max(0) + 0.01).all(-1)
            if box.any(): d, i = cKDTree(np.repeat(hit, 1, 0)).query(q[box]); h[box] = np.maximum(h[box], np.exp(-(d / wide) ** 2) * fade[i])
        relief(p, k, h * height, m); tint(p, k, (0.93, 0.975, 1.01), np.clip(h, 0, 1) * m)

UPPER_ARM = [[(0.375, 1.300, 0.045), (0.330, 1.350, 0.050), (0.275, 1.405, 0.052), (0.225, 1.440, 0.050)], [(0.395, 1.235, 0.040), (0.345, 1.275, 0.042), (0.300, 1.300, 0.030)], [(0.345, 1.345, 0.050), (0.350, 1.300, 0.050), (0.360, 1.262, 0.045)]]
BELLY = [[(0.040, 1.000, 0.12), (0.052, 1.045, 0.12), (0.070, 1.095, 0.11)], [(0.085, 1.000, 0.11), (0.078, 1.030, 0.11), (0.060, 1.060, 0.12)]]
CHEST = [[(0.200, 1.405, 0.06), (0.160, 1.385, 0.09), (0.120, 1.390, 0.10)]]

def fuzz(p, rgb, chest=0.7, line=0.8, legs=0.6, length=12.0, amount=0.68, seed=51):
    """Body hair: chest (between the muscles, round the nipples), the line from there down over the navel, shins and thighs. length in millimetres."""
    for k in BOTH:
        cv = p.rest[k]; q = cv.pos; m = bare(p, k) * p.t[k]["skin"]; x, y, z = q[..., 0], q[..., 1], q[..., 2]; front = (z > 0.02) & (np.abs(x) < 0.20) & (y > 0.94); patchy = np.clip(0.75 + 0.6 * pt.noise3(q, 0.03, 2, seed), 0.1, 1.3)
        ring = np.minimum(*(np.hypot(x - u, y - v) for u, v in NIPPLES)); a = np.maximum(np.exp(-(x / 0.075) ** 2 - ((y - 1.345) / 0.050) ** 2), 0.30 * np.exp(-((ring - 0.017) / 0.006) ** 2)) * front * chest
        low = np.exp(-(x / (0.018 + 0.35 * np.clip(1.10 - y, 0, 0.2))) ** 2) * pt.smooth(1.125, 1.085, y) * 0.8; b = (np.exp(-(x / 0.011) ** 2) * 0.55 + low) * front * pt.smooth(1.33, 1.27, y) * line; c = pt.smooth(0.74, 0.55, y) * legs * (np.abs(x) < 0.3)
        where = np.clip(np.maximum(np.maximum(a, b), c) * patchy * m, 0, 1).astype(np.float32); f = where > 0.15
        if not f.any(): continue
        mm = texel(p, k); ref = float(np.percentile(mm[f], 90)); flow = np.stack([-np.sign(x) * np.clip(np.abs(x) * 14, 0, 1) * np.where(y > 1.0, 1.0, -0.1), np.where(y > 1.30, 0.35, -1.0), 0 * x], -1).astype(np.float32)
        hairs, tone = pt.strokes(where * np.clip(mm / ref, 0, 1) ** 2, angle_of(cv, flow), length / mm, 0.42, 7.0 / ref ** 2, seed, 0.40, 0.8, 0.6); own = np.array(rgb, np.float32) / 255 * (0.75 + 0.35 * tone)[..., None]; hairs = hairs * amount * min(1.0, 0.55 / ref)
        t = p.t[k]; t["color"] = pt.mix(t["color"], own, hairs).astype(np.float32); t["normal"] = pt.add_normal(t["normal"], pt.bump(hairs * tone * 0.5, 1.0), m); t["rough"] = np.clip(t["rough"] + hairs * 0.10, 0, 1)
