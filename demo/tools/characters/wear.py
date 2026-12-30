"""What life has done to the clothes: dust, sweat, faded cloth, and the black electrical tape on Boone's hands."""
import numpy as np

import mesh as mx
import paint as pt
import props

CALICHE = np.array([190, 172, 142], np.float32) / 255                      # the pale dust of the place


def dust(p, amount=0.42, knees=0.5, height=0.42, boots=0.25, seed=11):
    """Pale dust: thick on boots and cuffs, thinner up the shins, patches where he knelt."""
    t = p.t["body"]; cv = p.canvas(); q = cv.pos; feet = p.where("shoes", soft=1.0); cloth = np.clip(p.where("legs", soft=1.0) + feet * boots, 0, 1); n = pt.noise3(q, 0.05, 4, seed); fine = pt.noise3(q, 0.008, 3, seed + 3); up = np.clip(cv.nrm[..., 1], 0, 1); low = pt.smooth(height, 0.02, q[..., 1]) ** 1.6
    knee = np.exp(-((q[..., 1] - 0.50) / 0.085) ** 2) * pt.smooth(-0.1, 0.5, cv.nrm[..., 2]) * knees * pt.smooth(-0.5, 0.5, n); k = np.clip((low * (0.75 + 0.6 * n) + up * low * 0.5 + knee * 1.1) * amount * (0.85 + 0.45 * fine), 0, 0.8) * cloth * cv.on
    t["color"] = pt.mix(t["color"], CALICHE * (0.92 + 0.10 * fine)[..., None], k); t["rough"] = np.clip(pt.mix(t["rough"], np.full_like(t["rough"], 0.93), k), 0, 1); return k

def fabric(p, kinds, rough=0.88, weave=0.3, fade=0.10, seed=13):
    """Cotton close up: a fine uneven weave, folds worn a little paler than the cloth between them."""
    t = p.t["body"]; s = p.size["body"]; m = p.where(*kinds, soft=0.8); g = pt.grain(s, seed, 0.6, 1.4); slub = pt.cv2.GaussianBlur(np.random.default_rng(seed).normal(size=(s, s)).astype(np.float32), (0, 0), sigmaX=0.7, sigmaY=5) * 4; L = pt.luma(t["color"]); ridge = np.clip((L - pt.blur(L, s / 90)) / np.maximum(pt.blur(L, s / 90), 0.03), -0.6, 1)
    t["color"] = np.clip(t["color"] * (1 + m * (0.035 * g + 0.02 * slub + fade * ridge))[..., None], 0, 1); t["normal"] = pt.add_normal(t["normal"], pt.bump((g * 0.45 + slub * 0.25) * weave, 1.0), m); t["rough"] = pt.mix(t["rough"], np.clip(rough + 0.04 * g, 0, 1), m)

def stitching(p, collar=0.017, hem=0.020, dark=0.16):
    """Collar band, sleeve and shirt hems and the shoulder seam: a sewn ridge, a slight groove, a row of stitches."""
    from scipy.spatial import cKDTree
    m = p.m; t = p.t["body"]; s = p.size["body"]; cv = p.canvas(); T = mx.tris(m, "_body").astype(int); shirt = np.isin(p.kind, (1, 2)); skin, sleeve, torso = T[p.kind == 0], T[p.kind == 1], T[p.kind == 2]; ring = m.verts["pos"][mx.open_edge(m, "_body")].astype(float); cloth = cv.on & shirt[np.maximum(cv.face, 0)]; h = np.zeros((s, s), np.float32); shade = np.ones((s, s), np.float32); q = cv.pos[cloth]
    ring = np.concatenate([ring + (np.roll(ring, -1, 0) - ring) * f for f in np.linspace(0, 1, 16)]); low = mx.border(m, T[shirt]); low = low[low[:, 1] < low[:, 1].min() + 0.12]
    for pts, w in ((ring, collar), (mx.border(m, sleeve, skin), hem), (low, hem), (mx.border(m, sleeve, torso), 0.0)):
        if not len(pts): continue
        d = np.full((s, s), 1.0, np.float32); d[cloth] = cKDTree(pts).query(q)[0]
        if w: band = pt.smooth(w + 0.0015, w - 0.0015, d); h += band * 0.9; shade *= 1 - dark * np.exp(-((d - w) / 0.0016) ** 2) - 0.5 * dark * np.exp(-((d - w * 0.72) / 0.0010) ** 2)
        else: shade *= 1 - dark * np.exp(-(d / 0.0018) ** 2); h -= 0.8 * np.exp(-(d / 0.0022) ** 2)
    t["color"] = t["color"] * shade[..., None]; t["normal"] = pt.add_normal(t["normal"], pt.bump(h, 1.0), cloth.astype(np.float32))

def leather(p, rough=0.50, scuffs=0.10, seed=17):
    """Boots: scuffed toes, dull where they are worn, shinier in the creases."""
    t = p.t["body"]; s = p.size["body"]; m = p.where("shoes", soft=0.8); cv = p.canvas(); g = pt.grain(s, seed, 0.6, 1.3); toe = pt.smooth(0.08, 0.17, cv.pos[..., 2]); scuff = np.clip(pt.noise3(cv.pos, 0.012, 4, seed) * 1.7 - 0.25, 0, 1) * (0.4 + toe); t["color"] = np.clip(t["color"] * (1 + m * 0.03 * g)[..., None] + (m * scuff * scuffs)[..., None] * np.array([1.0, 0.92, 0.80], np.float32), 0, 1)
    t["normal"] = pt.add_normal(t["normal"], pt.bump(g * 0.12, 1.0), m); t["rough"] = pt.mix(t["rough"], np.clip(rough + 0.25 * scuff + 0.03 * g, 0, 1), m)

def damp(p, where, amount=0.35):
    """Sweat soaked into cloth: darker, a little smoother, with a faint pale tide line. where: picture 0..1."""
    t = p.t["body"]; k = np.clip(where, 0, 1) * (1 - t["skin"]); k = pt.smooth(0.25, 0.75, k + 0.22 * pt.noise3(p.canvas().pos, 0.03, 3, 5) * (k > 0.02)) * amount; t["color"] = t["color"] * (1 - k[..., None] * np.array([0.62, 0.58, 0.52], np.float32)); t["rough"] = t["rough"] * (1 - 0.25 * k)

def sweat(p, collar=0.07, arms=0.085, amount=0.45):
    """Where a big man sweats: round the collar, down the spine, under the arms."""
    m = p.m; cv = p.canvas(); P = m.bind_world()[0][0]; ring = m.verts["pos"][mx.open_edge(m, "_body")].astype(float); k = cv.edge(ring, collar); q = cv.pos
    for side in "LR": A = P[mx.B[side + " UpperArm"]]; k = np.maximum(k, cv.edge([A + [-np.sign(A[0]) * 0.03, -0.085, 0]], arms))
    k = np.maximum(k, np.exp(-(q[..., 0] / 0.05) ** 2) * pt.smooth(1.20, 1.42, q[..., 1]) * (cv.nrm[..., 2] < -0.3) * 0.85 * cv.on); damp(p, k, amount)


def grease(p, amount=0.6, seed=23):
    """A rig hand's day: crude and drilling mud wiped on chest, thighs, hands and forearms."""
    t = p.t["body"]; cv = p.canvas(); q = cv.pos; n = pt.noise3(q, 0.09, 3, seed) + 0.5 * pt.noise3(q, 0.018, 3, seed + 1); front = pt.smooth(-0.2, 0.5, cv.nrm[..., 2]); wiped = np.exp(-((q[..., 1] - 0.98) / 0.22) ** 2) * front; hands = cv.bones(*[b for b in mx.BONES if "Hand" in b or "Finger" in b]) * 0.35 + cv.bones("L Forearm", "R Forearm") * 0.25
    k = pt.smooth(0.35, 0.95, n + 0.45 * wiped + hands) * np.maximum(wiped, hands * 1.4) * amount * cv.on; t["color"] = pt.mix(t["color"], np.array([0.085, 0.070, 0.055], np.float32), k * 0.8); t["rough"] = pt.mix(t["rough"], np.full_like(t["rough"], 0.55), k * 0.6)

def crease(p, amount=0.16):
    """Jeans that went to the cleaner's: one sharp line down the front and back of each leg."""
    t = p.t["body"]; cv = p.canvas(); q = cv.pos; P = p.m.bind_world()[0][0]; leg = p.where("legs"); d = np.full(q.shape[:2], 1.0, np.float32)
    for side in "LR": A, B_, C_ = (P[mx.B[f"{side} {b}"]] for b in ("Thigh", "Calf", "Foot")); xc = np.interp(q[..., 1], [C_[1], B_[1], A[1]], [C_[0], B_[0], A[0]]); d = np.where((q[..., 0] * np.sign(A[0]) > 0) & (np.abs(cv.nrm[..., 2]) > 0.3), np.abs(q[..., 0] - xc), d)
    k = pt.smooth(0.0032, 0.0, d) * pt.smooth(0.92, 0.75, q[..., 1]) * leg * cv.on; t["color"] = np.clip(t["color"] * (1 + k * amount * 1.6)[..., None], 0, 1); t["normal"] = pt.add_normal(t["normal"], pt.bump(k * 2.5, 1.0), leg)

def western_boots(p, rgb=(86, 50, 30)):
    """Turn lace-ups into plain cowboy boots: long narrow toe, smooth polished leather, a stitched toe line."""
    m = p.m; T = mx.tris(m, "_body").astype(int); ids = np.unique(T[p.kind == 4]); q = m.verts["pos"].astype(float); P = m.bind_world()[0][0]
    for side in "LR": A = P[mx.B[side + " Foot"]]; own = ids[np.sign(q[ids, 0]) == np.sign(A[0])]; toe = pt.smooth(0.06, 0.20, q[own, 2]); xc = np.median(q[own][q[own, 2] > 0.12][:, 0]); q[own, 0] += (xc - q[own, 0]) * 0.42 * toe; q[own, 2] += 0.022 * toe; q[own, 1] += 0.006 * toe * (q[own, 1] < 0.03)
    mx.move(m, q); p.changed(); t = p.t["body"]; s = p.size["body"]; k = p.where("shoes", soft=0.8); cv = p.canvas(); g = pt.grain(s, 5, 0.6, 1.6); soft = pt.noise3(cv.pos, 0.04, 3, 9); stitch = np.abs(np.linalg.norm((cv.pos - np.array([0, 0.05, 0.135])) * [0, 1, 1], axis=-1) - 0.045) < 0.0022
    c = np.array(rgb, np.float32) / 255 * (1 + 0.10 * soft + 0.03 * g - 0.25 * stitch)[..., None]; t["color"] = pt.mix(t["color"], c, k); t["normal"] = pt.mix(t["normal"], pt.bump(g * 0.12 - stitch * 0.8, 1.0), k); t["rough"] = pt.mix(t["rough"], np.clip(0.34 + 0.08 * soft, 0.2, 0.6), k)

def piping(p, rgb=(226, 220, 204), width=0.0016):
    """Contrast cord along the yoke and pocket flaps of the western shirt."""
    t = p.t["body"]; s = p.size["body"]; k = np.zeros((s, s), np.float32)
    for line in ([(0.3897, 0.4581), (0.4283, 0.4710), (0.4908, 0.4618)], [(0.5129, 0.4588), (0.5644, 0.4710), (0.6122, 0.4618)], [(0.4055, 0.4990), (0.4364, 0.5138), (0.4695, 0.5010)], [(0.5302, 0.5002), (0.5655, 0.5138), (0.5964, 0.5010)]):
        for a, b in zip(line, line[1:]): k = np.maximum(k, pt.line(s, [a, b], max(width, 1.1 / s), 0.5))
    k = np.clip(k * 1.6, 0, 1); t["color"] = pt.mix(t["color"], np.array(rgb, np.float32) / 255, k); t["normal"] = pt.add_normal(t["normal"], pt.bump(k * 1.6, 1.0))


# ---------------------------------------------------------------- shirts
def roll_sleeves(p, donor="Male_Adult_09", cut=0.24, deep=0.052):
    """Cut long sleeves off below the elbow, roll them into a cuff, and give the person the donor's bare forearms and hands.
    The sleeve pictures are squeezed to half height so the forearms fit at their usual place on the texture."""
    m = p.m; t = p.t["body"]; s = p.size["body"]; P = m.bind_world()[0][0]; T = mx.tris(m, "_body").astype(int); q = m.verts["pos"].astype(float); arm = {}; gone = np.zeros(len(T), bool); sleeve = p.kind == 1; keep = {}
    for side in "LR": A, H = P[mx.B[side + " Forearm"]], P[mx.B[side + " Hand"]]; L = np.linalg.norm(H - A); arm[side] = (A, (H - A) / L, L); own = np.sign(q[:, 0]) == np.sign(A[0]); u = np.where(own, (q - A) @ arm[side][1] / L, -9); gone |= sleeve & (u[T] > cut).all(1); keep[side] = u
    ids = np.unique(T[sleeve & ~gone])
    for side in "LR": u = keep[side][ids]; f = u > cut; q[ids[f]] -= arm[side][1] * ((u[f] - cut) * arm[side][2])[:, None]                       # triangles across the cut end exactly there
    m.verts["pos"] = q; uv = m.verts["uv"]; top, low = 0.440, float(uv[ids, 1].max()) + 0.004; goal = 0.572; cloth = {k: t[k][int(0.625 * s):int(0.715 * s), int(0.035 * s):int(0.245 * s)].copy() for k in ("color", "normal")}; uv[ids, 1] = top + (uv[ids, 1] - top) * (goal - top) / (low - top)
    for k in ("color", "normal", "gloss"):
        if k not in t: continue
        for x0, x1 in ((0.0, 0.279), (0.721, 1.0)): a, b, c, x0, x1 = (int(round(v * s)) for v in (top, low, goal, x0, x1)); r = pt.cv2.resize(t[k][a:b, x0:x1], (x1 - x0, c - a), interpolation=pt.cv2.INTER_AREA); t[k][a:c, x0:x1] = r.reshape(c - a, x1 - x0, -1)
    parts = {x[0]: mx.tris(m, x[0]) for x in m.subs}; parts[p.name + "_body"] = T[~gone]; p.m = m = mx.with_tris(m, parts); p.sort_islands(); p.wear(donor, ["skin"]); m = p.m
    # Bare arm is only needed from just above the cuff downward; the rest would poke through the sleeve when he bends his elbow.
    T = mx.tris(m, "_body").astype(int); q = m.verts["pos"].astype(float); hidden = np.zeros(len(T), bool)
    for A, d, L in arm.values(): hidden |= ((np.sign(q[:, 0]) == np.sign(A[0])) & ((q - A) @ d / L < cut - 0.10))[T].any(1)
    parts = {x[0]: mx.tris(m, x[0]) for x in m.subs}; parts[p.name + "_body"] = T[~(hidden & (p.kind == 0))]; p.m = m = mx.with_tris(m, parts); p.sort_islands()
    # The cuff: a soft roll round the arm, its cloth laid out on a free strip of the picture.
    T = mx.tris(m, "_body").astype(int); src = np.unique(T[p.kind == 1]); sp = m.verts["pos"][src].astype(float); n = 44; th = np.arange(n) * 2 * np.pi / n; prof = [(0.002, -0.0070), (0.010, -0.0035), (0.0135, 0.0015), (0.010, 0.0068), (-0.004, 0.0092), (-deep * 0.45, 0.0098), (-deep * 0.8, 0.0086), (-deep, 0.0052), (-deep - 0.001, -0.0015)]
    for side, x0 in (("R", 0.283), ("L", 0.650)):
        A, d, L = arm[side]; c = A + d * cut * L; near = np.abs((sp - c) @ d) < 0.045; v = sp[near] - c; v = v - (v @ d)[:, None] * d; x = np.cross(d, [0, 0, 1.0]); x /= np.linalg.norm(x); y = np.cross(d, x); mid = v.mean(0); v = v - mid; an, R = np.arctan2(v @ y, v @ x), np.linalg.norm(v, axis=1); w = np.exp(-(np.angle(np.exp(1j * (an[:, None] - th))) / 0.45) ** 2); r = (w * R[:, None]).sum(0) / w.sum(0) * 1.02; rad = x * np.cos(th)[:, None] + y * np.sin(th)[:, None]; wave = lambda k: 0.0012 * np.sin(th * 3 + k) + 0.0008 * np.sin(th * 7 + k * 2)
        rows = np.array([c + mid + rad * (r + o * 1.1 + wave(i * 0.5) * (i > 1))[:, None] + d * (a + 2.5 * wave(i * 0.3 + 2) * (0 < i < 8))[:, None] for i, (a, o) in enumerate(prof)]); around, across = np.meshgrid(np.linspace(0, 1, n + 1), np.linspace(0, 1, len(prof))); grid = np.stack([x0 + 0.004 + across * 0.059, 0.022 + around * 0.378], -1); cuff = props.solid(m, [props.surface(rows, grid, flip=side == "R")], p.name + "_body"); first = len(m.verts)
        box = np.s_[int(0.016 * s):int(0.406 * s), int(x0 * s):int((x0 + 0.067) * s)]; H, Wd = t["color"][box].shape[:2]
        for k in ("color", "normal"): c2 = np.rot90(cloth[k], 1); t[k][box] = pt.cv2.resize(c2.copy(), (Wd, H), interpolation=pt.cv2.INTER_LINEAR) if k == "color" else np.array([0.5, 0.5, 1.0], np.float32)
        t["color"][box] = pt.mix(t["color"][box], pt.luma(t["color"][box])[..., None] * np.array([1.6, 1.0, 0.95], np.float32), 0.25); mx.join(m, cuff); ids = np.arange(first, len(m.verts)); mx.follow(m, ids, sp, src, n=6)
    p.sort_islands()


# ---------------------------------------------------------------- tape
def hand_frame(p, side):
    """Axes of one hand at rest: wrist, direction to the knuckles, direction across from little finger to first finger, back of the hand."""
    P = p.m.bind_world()[0][0]; b = lambda n: P[mx.B[f"{side} {n}"]]; wrist = b("Hand"); a = (b("Finger2") + b("Finger3")) / 2 - wrist; long = np.linalg.norm(a); a = a / long; x = b("Finger1") - b("Finger4"); x = x - a * np.dot(x, a); x /= np.linalg.norm(x); back = np.cross(x, a); up = b("Finger2") - b("Finger21"); back = back if np.dot(back, [np.sign(wrist[0]), 0.35, 0]) > 0 else -back; return wrist, a, x, back, long, P

def tape(p, width=0.0185, seed=21):
    """Black vinyl tape round wrists, palms, knuckles and the first joint of each finger. The strips are drawn into the picture and the mesh is
    pushed out a little under them, so they catch the light as real layers."""
    m = p.m; t = p.t["body"]; cv = p.canvas(); s = p.size["body"]; r = np.random.default_rng(seed); full = mx.weights(m); pts = m.verts["pos"].astype(float); push = np.zeros(len(pts)); done = np.zeros((s, s), np.float32)
    for side in "LR":
        wrist, a, x, back, long, P = hand_frame(p, side); near = (np.linalg.norm(cv.pos - wrist, axis=-1) < 0.21) & cv.on; yy, xx = np.nonzero(near); box = np.s_[max(yy.min() - 8, 0):yy.max() + 9, max(xx.min() - 8, 0):xx.max() + 9]; q = cv.pos[box]; here = near[box].astype(np.float32); close = np.linalg.norm(pts - wrist, axis=1) < 0.21
        fingers = lambda k: [f"{side} Finger{k}", f"{side} Finger{k}1", f"{side} Finger{k}2"]; tex = lambda k: cv.bones(*fingers(k))[box]; ver = lambda k: full[:, [mx.B[n] for n in fingers(k)]].sum(1); over, high, along, edges = (np.zeros(q.shape[:2], np.float32) for _ in range(4))
        def wrap(center, axis, w, allowed, allowed_v, tilt, thick):
            """One turn of tape: everything within half a width of a plane through `center` across `axis`."""
            nonlocal over, high, along, edges, push
            d = axis + tilt; d = d / np.linalg.norm(d); f = (q - center) @ d + 0.0007 * pt.noise3(q, 0.012, 2, int(r.integers(99))); k = (pt.smooth(w / 2, w / 2 - 0.0007, np.abs(f)) * allowed * here).astype(np.float32); rim = pt.smooth(0.0016, 0.0002, np.abs(np.abs(f) - w / 2 + 0.0006)) * k; crease = np.clip(pt.noise3(q @ np.stack([d * 260, x * 60, back * 60], 1), 1.0, 3, int(r.integers(99))), -1, 1)
            over = np.maximum(over, k); high = high * (1 - k) + k * (pt.blur(high, 6) * 0.55 + 1.0 + 0.16 * crease); edges = edges * (1 - k) + rim; along = along * (1 - k) + k * r.uniform(-1, 1); push = np.maximum(push, pt.smooth(w / 2 + 0.003, w / 2 - 0.002, np.abs((pts - center) @ d)) * allowed_v * close * thick)
        thumb, tv = tex(0), ver(0); hand, hv = pt.smooth(0.40, 0.34, thumb), 1 - pt.smooth(0.15, 0.55, tv)
        for c, tl in ((-0.034, 0.10), (-0.021, -0.08), (-0.008, 0.06), (0.004, -0.12)): wrap(wrist + a * c, a, width, 1.0, 1.0, x * tl + back * r.uniform(-0.05, 0.05), 0.0011)
        for c, tl in ((0.052, 0.30), (0.060, -0.26), (0.067, 0.05), (long - 0.005, -0.04)): wrap(wrist + a * c, a, width, hand, hv, x * tl + back * r.uniform(-0.08, 0.08), 0.0013)
        wrap(wrist + a * 0.026, a, width * 0.95, hand, hv, x * 0.85, 0.0014)                                     # the figure-eight strip across the back of the hand
        for f in (1, 2, 3, 4):
            A = P[mx.B[f"{side} Finger{f}"]]; d = P[mx.B[f"{side} Finger{f}1"]] - A; L = np.linalg.norm(d); d /= L; own, ov = pt.smooth(0.3, 0.7, tex(f)), pt.smooth(0.3, 0.7, ver(f))
            for c in (0.52, 0.80): wrap(A + d * L * c, d, 0.0125, own, ov, np.cross(d, back) * r.uniform(-0.18, 0.18), 0.0008)
        A = P[mx.B[f"{side} Finger0"]]; d = P[mx.B[f"{side} Finger01"]] - A; L = np.linalg.norm(d); d /= L; wrap(A + d * L * 0.75, d, 0.014, pt.smooth(0.3, 0.7, thumb), pt.smooth(0.3, 0.7, tv), back * 0.1, 0.0008)
        dirt = pt.noise3(q, 0.012, 4, seed); fine = pt.grain(s, seed, 0.7, 1.8)[box]; c = np.array([0.105, 0.105, 0.110], np.float32) * (1 + 0.10 * along + 0.10 * fine)[..., None]; c = pt.mix(c, np.array([0.40, 0.37, 0.32], np.float32), np.clip(edges * 0.32 * (0.6 + dirt) + np.clip(dirt - 0.35, 0, 1) * 0.28, 0, 0.6)); gap = np.clip(pt.blur(edges, 1.2) - edges, 0, 1) * over; cav = t.setdefault("cavity", np.ones((s, s), np.float32))
        t["color"][box] = pt.mix(t["color"][box], np.clip(c, 0, 1), over); t["rough"][box] = pt.mix(t["rough"][box], np.clip(0.40 + 0.16 * dirt + 0.05 * fine, 0.26, 0.8), over); t["skin"][box] *= 1 - over; t["normal"][box] = pt.mix(t["normal"][box], pt.add_normal(pt.blur(t["normal"][box], 3.0), pt.bump(high * 2.2, 1.0)), pt.blur(over, 0.8)); cav[box] *= 1 - 0.45 * gap; done[box] = np.maximum(done[box], over)
    m.verts["pos"] = pts + m.verts["normal"].astype(float) * push[:, None]; p.changed(); return done
