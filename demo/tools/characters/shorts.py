"""Fight shorts as a real garment: a waistband, a tube round the hips that splits into two legs, a turned hem, and folds that fall like cloth.

The cloth is draped over the finished body, so it fits whoever wears it, and it takes the bone weights of the skin beneath, so it follows the thighs.
All lengths are metres at the avatar's original size. Our own design: a stripe down each side, no words, no brand.
"""
import numpy as np
from scipy.spatial import ConvexHull, cKDTree

import mesh as mx
import paint as pt
import props

SIDE, INNER = 26, 9                                               # columns from the front middle over the hip to the back middle, and columns on the inside of the leg
ROUND = SIDE + INNER; CROTCH = 0.868                             # height of the crotch
HIPS = ("L Thigh", "R Thigh", "Pelvis", "Bip01", "Spine", "L Calf", "R Calf")
LINING = ((-2, 0.0036), (-3, 0.0042), (-6, 0.0050), (-10, 0.0058), (-10, 0.060))      # the inside of each leg: which rows of the leg, counted from the hem, and how far inside. The phone draws cloth from its outside only, so without a lining one looks straight through the far side of the shorts. The last step goes in to the thigh and closes the leg: nobody sees further up
DEEP = 1 + 2.5 * np.interp(np.arange(ROUND), [0, 2, SIDE - 2, SIDE], [1, 0, 0, 1])[:, None]      # the lining keeps more distance on the inside of the legs, where the cloth is pulled flat in a kick
TIGHTS, BLACK = 0.045, (20, 20, 22)                              # undershorts: where they end above the hem (lower on the inner side, which a kick lays open), and their colour

CUTS = {                                                          # three ways to cut them. dip: how much lower the band sits in front; low: how far below the crotch the legs part; ease: air under the cloth at the band and at the hem
    "grappler": dict(waist=1.045, hem=0.680, band=0.042, ease=(0.004, 0.024), dip=0.012, low=0.034, folds=0.9, slit=0.026, rough=0.70, gather=0.35, cord=True),
    "surfer": dict(waist=1.036, hem=0.640, band=0.036, ease=(0.004, 0.034), dip=0.030, low=0.050, folds=1.1, slit=0.008, rough=0.60, gather=0.7, cord=True),
    "boxer": dict(waist=1.060, hem=0.645, band=0.062, ease=(0.005, 0.040), dip=0.008, low=0.055, folds=1.5, slit=0.018, rough=0.40, gather=1.0),
}


# ---------------------------------------------------------------- the body underneath
def _surface(p, count=160000):
    """Points spread evenly over the skin of trunk and legs, with their directions."""
    m = p.m; T = mx.tris(m, "_body").astype(int); w = mx.weights(m); arms = [i for i, b in enumerate(mx.BONES[:53]) if any(k in b for k in ("Arm", "arm", "Hand", "Finger"))]; T = T[~(w[:, arms].sum(1) > 0.3)[T].any(1)]
    a = m.verts["pos"][T].astype(float); n = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]); size = np.linalg.norm(n, axis=1); r = np.random.default_rng(1); f = r.choice(len(T), count, p=size / size.sum())
    b = r.random((count, 2)); far = b.sum(1) > 1; b[far] = 1 - b[far]; b = np.column_stack([1 - b.sum(1), b]); return np.einsum("nk,nkj->nj", b, a[f]), mx.unit(np.einsum("nk,nkj->nj", b, mx.smooth_normals(m)[T[f]]))

def _reach(q, y, center, angles):
    """How far a tight band round the body at height y lies from `center` in each direction (0: front, a quarter turn: his left)."""
    s = q[np.abs(q[:, 1] - y) < 0.004][:, [0, 2]] - center; h = s[ConvexHull(s).vertices]; a, b = h, np.roll(h, -1, 0); d = np.stack([np.sin(angles), np.cos(angles)], 1); e = b - a; det = d[:, None, 0] * -e[None, :, 1] + d[:, None, 1] * e[None, :, 0]; det = np.where(np.abs(det) < 1e-12, 1e-12, det)
    t = (a[None, :, 0] * -e[None, :, 1] + a[None, :, 1] * e[None, :, 0]) / det; u = (d[:, None, 0] * a[None, :, 1] - d[:, None, 1] * a[None, :, 0]) / det; return np.where((u >= -1e-9) & (u <= 1 + 1e-9), t, 0).max(1)


# ---------------------------------------------------------------- draping
def drape(p, cut, crotch=CROTCH, seed=4):
    """Lay the cloth of his left half over the body. Returns the upper sheet (rows, SIDE + 1, 3), the leg (rows, ROUND, 3) and the distance of every row from the top edge.
    The front is one loose panel: it falls from the belly past the crotch, and the legs part only below it."""
    q, qn = _surface(p); J = p.m.bind_world()[0][0]; waist, hem, band, (near, wide) = cut["waist"], cut["hem"], cut["band"], cut["ease"]; split = crotch - cut["low"]; th = np.linspace(0, np.pi, SIDE + 1); dip = -cut["dip"] * np.cos(th)
    # Around the hips. Every point is measured at its own height, because the band hangs lower in front than behind.
    down = np.concatenate([[0, 0.003, band / 2, band - 0.003, band + 0.002, band + 0.010], np.linspace(band + 0.024, waist - split, 9)]); heights = np.arange(split - 0.045, waist + 0.045, 0.006); center = np.array([0.0, np.median(q[np.abs(q[:, 1] - 0.93) < 0.02][:, 2])]); table = np.stack([_reach(q, y, center, th) for y in heights])
    R, Y = np.zeros((len(down), SIDE + 1)), np.zeros((len(down), SIDE + 1)); fall = 0.06 + 0.30 * (0.5 - 0.5 * np.cos(th)) ** 2             # fall: how fast hanging cloth may come in again, front to back
    for i, d in enumerate(down):
        t = d / (waist - split); y = waist - d + dip * (1 - t); R[i] = [np.interp(y[j], heights, table[:, j]) for j in range(SIDE + 1)]; Y[i] = y
    k = (down[:4] / down[3])[:, None]; line = R[0] * (1 - k) + R[3] * k; R[:4] = line + np.maximum((R[:4] - line).max(0), 0); R[4:6] = np.maximum(R[4:6], R[3])
    for i in range(6, len(down)): R[i] = np.maximum(R[i], R[i - 1] - fall * (down[i] - down[i - 1]))
    air = np.where(down < band, near, near + 0.003 + (wide * 0.5 - near) * pt.smooth(band, band + 0.10, down))[:, None]; U = np.stack([np.sin(th) * (R + air), Y, center[1] + np.cos(th) * (R + air)], -1); U[:, 0, 0] = U[:, -1, 0] = 0
    # The leg: starts with the last row of the hips plus the seam between the legs, and becomes an even ring round the thigh, flat on the inside.
    f, b = U[-1, 0], U[-1, -1]; k = np.linspace(0, 1, INNER + 1)[1:-1]; seam = np.stack([0 * k, split - (split - crotch) * np.sin(np.pi * k) ** 2, b[2] + (f[2] - b[2]) * k], 1); first = np.concatenate([U[-1], seam]); hip, knee = J[mx.B["L Thigh"]], J[mx.B["L Calf"]]; axis = lambda y: hip + (knee - hip) * ((y - hip[1]) / (knee[1] - hip[1])); left = q[q[:, 0] > 0.004]
    a0 = axis(crotch); start = np.unwrap(np.arctan2(first[:, 0] - a0[0], first[:, 2] - a0[2])); even = np.concatenate([np.linspace(start[0], start[SIDE], SIDE + 1), np.linspace(start[SIDE], start[0] + 2 * np.pi, INNER + 1)[1:-1]]); tall = split - hem; steps = np.concatenate([np.linspace(0, 1 - 0.013 / tall, max(10, int(tall / 0.011)))[1:], [1 - 0.003 / tall, 1.0]]); L = [first]
    for t in steps:
        y = split + (hem - split) * t; c = axis(y); ang = start + (even - start) * pt.smooth(0, 0.8, t); R = _reach(left, min(y, crotch - 0.012), c[[0, 2]], ang) + wide * (0.55 + 0.45 * t); ring = np.stack([c[0] + np.sin(ang) * R, np.full(ROUND, y), c[2] + np.cos(ang) * R], 1); w = (pt.smooth(0, 1.0, t) * 0.80 * (1 - 0.75 * _corner()[0]))[:, None]; ring[:, 1] = first[:, 1] + (hem - first[:, 1]) * t
        ring[:, [0, 2]] = first[:, [0, 2]] * (1 - w) + ring[:, [0, 2]] * w; ring[:, 0] = np.maximum(ring[:, 0], 0.0025 * pt.smooth(0, 0.2, t)); L.append(ring)
    L = np.stack(L); far = np.concatenate([down, (waist - split) + (split - hem) * steps]); _settle(U, L, q, qn, cut); _fold(U, L, cut, seed); return U, L, far

def _corner():
    """1 where the front or the back of a leg meets its inner side, 0 a few columns away. The front stays one flat panel up to the thin line where the two legs part."""
    col = np.arange(ROUND)[None]; return np.maximum(np.exp(-(np.minimum(col, ROUND - col) / 2.2) ** 2), 0.7 * np.exp(-((col - SIDE) / 2.2) ** 2))

def _settle(U, L, q, qn, cut):
    """Let the cloth come to rest: even it out, push it off the skin, a few times over. The band keeps its place, the hem moves with the cloth above it."""
    tree = cKDTree(q); nu = len(U) - 1; keep = 4; turn = L[-2:] - L[-3]; tall = L[1:, :, 1].copy()                   # keep: rows of the band; turn: how the hem hangs on the row above it
    t = np.linspace(0, 1, len(L))[:, None]; ease = np.full((nu + len(L), ROUND, 1), 0.5); ease[nu:, :, 0] *= 1 - _corner() * pt.smooth(1.8, 0.4, t)      # the edges beside the slit stay crisp
    for _ in range(16):
        P = np.zeros((nu + len(L), ROUND, 3)); P[:nu, :SIDE + 1] = U[:-1]; P[nu:] = L; Q = P.copy(); hips = P[:nu + 1, :SIDE + 1]; s = np.zeros_like(P); n = np.zeros(P.shape[:2]); mirror = np.array([-1, 1, 1])
        s[1:-1] += P[:-2] + P[2:]; n[1:-1] += 2; s[nu, SIDE + 1:] = P[nu, SIDE + 1:] * 2; side = np.concatenate([hips[:, 1:2] * mirror, hips, hips[:, -2:-1] * mirror], 1); s[:nu + 1, :SIDE + 1] += side[:, :-2] + side[:, 2:]; n[:nu + 1, :SIDE + 1] += 2; s[nu + 1:] += np.roll(P[nu + 1:], 1, 1) + np.roll(P[nu + 1:], -1, 1); n[nu + 1:] += 2; s[nu, SIDE + 1:] += np.roll(P[nu], 1, 0)[SIDE + 1:] + np.roll(P[nu], -1, 0)[SIDE + 1:]; n[nu, SIDE + 1:] += 2
        Q[keep:-2] += (s[keep:-2] / np.maximum(n[keep:-2], 1)[..., None] - P[keep:-2]) * ease[keep:-2]; d, j = tree.query(Q[keep:].reshape(-1, 3), k=8); w = 1 / np.maximum(d, 2e-3) ** 2; w /= w.sum(1, keepdims=True); c, dirs = np.einsum("nk,nkj->nj", w, q[j]), mx.unit(np.einsum("nk,nkj->nj", w, qn[j])); clear = ((Q[keep:].reshape(-1, 3) - c) * dirs).sum(1); Q[keep:] += (np.maximum(np.minimum(cut["ease"][1] * 0.45, 0.012) - clear, 0)[:, None] * dirs).reshape(Q[keep:].shape)
        Q[:nu + 1, 0, 0] = Q[:nu + 1, SIDE, 0] = 0; Q[nu, SIDE + 1:, 0] = 0; Q[-2:] = Q[-3] + turn; Q[nu + 1:, :, 1] = tall; U[:-1] = Q[:nu, :SIDE + 1]; L[:] = Q[nu:]; U[-1] = L[0, :SIDE + 1]

def _fold(U, L, cut, seed):
    """Soft pipes that hang from the hip and open toward the hem, and a side seam that opens a little."""
    t = np.linspace(0, 1, len(L))[:, None]; u = np.arange(ROUND)[None] / ROUND; c = L.mean(1, keepdims=True); out = mx.unit((L - c) * [1, 0, 1]); wave = 0.6 * np.sin(u * 2 * np.pi * 5 + 1.3 + seed + 0.9 * np.sin(t * 3 + 0.7)) + 0.4 * np.sin(u * 2 * np.pi * 8 + 0.4 + seed * 2 + 1.2 * t); front = np.minimum(np.arange(ROUND), ROUND - np.arange(ROUND))[None]; L += out * (wave * 0.0052 * cut["folds"] * pt.smooth(0.15, 1.0, t) * (1 - 0.85 * np.exp(-(front / 5.0) ** 2)))[..., None]
    opening = np.exp(-((np.arange(ROUND) - SIDE / 2) / 2.6) ** 2)[None] * pt.smooth(0.70, 1.0, t); L[..., 1] += cut["slit"] * opening
    L[1:, :, 0] = np.maximum(L[1:, :, 0], 0.0012 + 0.0040 * t[1:]); U[-1] = L[0, :SIDE + 1]                                       # the two legs part at once and never cross


# ---------------------------------------------------------------- making and wearing
def make(p, style, colour, stripe, band, size=1024, **change):
    """Dress the person: build both halves, give them the weights of the skin beneath, paint them, and take away the skin that can never be seen."""
    cut = {**CUTS[style], **change}; U, L, far = drape(p, cut); m = p.m; name = p.name + "_shorts"; tall = far[-1] + 0.03; nu = len(U); v = lambda d: 0.03 + 0.94 * np.asarray(d) / tall; across = lambda n: 0.012 + 0.976 * np.arange(n) / ROUND; inward = lambda row, k: row + mx.unit((row.mean(0) * [0 if len(row) <= SIDE + 1 else 1, 1, 1] - row) * [1, 0, 1]) * k
    sheets = []
    for side, half in ((1, 0.0), (-1, 0.5)):
        place = lambda us, ds: np.stack([np.broadcast_to(us[None], (len(ds), len(us))), np.broadcast_to(half + 0.5 * v(ds)[:, None], (len(ds), len(us)))], -1); flip = np.array([side, 1, 1.0]); back = side < 0
        top = np.stack([inward(U[2], 0.0040), inward(U[0], 0.0030) - [0, 0.001, 0], *U]); sheets.append(props.surface(top * flip, place(across(SIDE + 1), np.concatenate([[0.020, 0.001], far[:nu]])), closed=False, flip=back))
        low = np.stack([*L, inward(L[-1], 0.0026) + [0, 0.0015, 0], *[inward(L[i], k * DEEP if k < 0.02 else k) for i, k in LINING]]); sheets.append(props.surface(low * flip, place(across(ROUND + 1), np.concatenate([far[nu - 1:], far[-1] + np.linspace(0.003, 0.027, len(LINING) + 1)])), closed=True, flip=back))
    x = props.solid(m, sheets, name); mid = x.verts["pos"]; mid[np.abs(mid[:, 0]) < 1e-5, 0] = 0; x.verts["normal"] = mx.smooth_normals(x); rows = (len(U) + 2, len(L) + 1 + len(LINING), len(L)); _flat_front(x, *rows[:2], 1 + len(LINING)); _belt(m, cut); _weigh(m, x, cut); _line(x, *rows); _tuck(p, cut); _inside(p, x, rows, cut); hide(p, cut); _follow(p.m, x, rows, cut); _tights(p, cut); p.add(x, "shorts", None, twoside=True); p.t["shorts"] = cloth(p, cut, far, v, size, colour, stripe, band)

def _flat_front(x, up, low, turned):
    """Points on the edge beside the slit take the direction of the front (or the back), not that of the inner side: so the light sees a flat panel with a thin line in it. turned: rows of the lining, which stay as they are."""
    n = x.verts["normal"]; at = up * (SIDE + 1); grid = low * (ROUND + 1)
    for first in (at, at * 2 + grid):
        c = n[first:first + grid].reshape(low, ROUND + 1, 3).copy()
        for to, by in ((0, 1), (ROUND, 1), (SIDE, SIDE - 1)): c[1:low - turned, to] = mx.unit(c[1:low - turned, by] * [0.6, 1, 1])
        n[first:first + grid] = c.reshape(-1, 3)

def _edge(cut, q, middle):
    """Height of the upper edge of the band above or below any place on the body."""
    a = np.arctan2(np.abs(q[..., 0]), q[..., 2] - middle); return cut["waist"] - cut["dip"] * np.cos(a)

def _belt(m, cut):
    """The skin at the waistband and above it no longer follows the thighs: they would bend the band into a wave."""
    ids = np.unique(mx.tris(m, "_body").astype(int)); w = mx.weights(m); thigh = [mx.B["L Thigh"], mx.B["R Thigh"]]; q = m.verts["pos"][ids].astype(float); k = pt.smooth(cut["band"] - 0.03, cut["band"] + 0.08, _edge(cut, q, 0.0) - q[:, 1])[:, None]; loose = w[ids][:, thigh] * (1 - k); w[np.ix_(ids, thigh)] -= loose; w[ids, mx.B["Pelvis"]] += loose.sum(1); mx.set_weights(m, w)

def _weigh(m, x, cut):
    """Bone weights: those of the skin beneath, evened out along the cloth, so it bends in a softer curve than the hip and the front stays one panel between the legs. The band stays with the skin it sits on."""
    B = np.unique(mx.tris(m, "_body").astype(int)); full = mx.weights(m)[B]; ok = full[:, [mx.B[b] for b in HIPS]].sum(1) > 0.95; full = full[ok]; skin = m.verts["pos"][B][ok].astype(float); q = x.verts["pos"].astype(float); d, j = cKDTree(skin).query(q, k=24)
    same = (np.sign(skin[j][..., 0]) * np.sign(q[:, None, 0]) >= 0) | (np.abs(q[:, None, 0]) < 0.01) & (q[:, None, 1] > CROTCH - cut["low"] + 0.001); w = same / np.maximum(d, 0.006); w /= np.maximum(w.sum(1, keepdims=True), 1e-9); W = np.einsum("nk,nkj->nj", w, full[j]); one = mx.weld(q); T = one[x.indices.reshape(-1, 3).astype(int)]; e = np.unique(np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1), axis=0); n = one.max() + 1
    count = np.bincount(one); S = np.zeros((n, W.shape[1])); np.add.at(S, one, W); S /= count[:, None]; deg = np.maximum(np.bincount(e.ravel(), minlength=n), 1)[:, None]; drop = np.zeros(n); np.add.at(drop, one, _edge(cut, q, 0.0) - q[:, 1]); drop /= count; tall = cut["waist"] - cut["hem"]; free = (0.5 * pt.smooth(cut["band"], cut["band"] + 0.06, drop) * (1 - 0.8 * pt.smooth(0.70 * tall, 0.95 * tall, drop)))[:, None]
    at = np.zeros((n, 3)); np.add.at(at, one, q); at /= count[:, None]; between = (0.5 * np.exp(-(at[:, 0] / 0.060) ** 2) * pt.smooth(0.085, 0.0, np.abs(at[:, 1] - CROTCH + 0.010)))[:, None]; free = np.where(np.arange(70)[:, None, None] < 18, free, between)                  # then again round the place where the legs part, so that one leg in front does not tear the panel
    for free in free: s = np.zeros_like(S); np.add.at(s, e[:, 0], S[e[:, 1]]); np.add.at(s, e[:, 1], S[e[:, 0]]); S = S * (1 - free) + s / deg * free
    fork = CROTCH - cut["low"]; k = (pt.smooth(fork - 0.01, fork - 0.11, at[:, 1]) * (np.abs(at[:, 0]) > 1e-4))[:, None]; own = np.zeros_like(S); own[np.arange(n), np.where(at[:, 0] > 0, mx.B["L Thigh"], mx.B["R Thigh"])] = 1; S = S * (1 - k) + own * k      # round the hem each leg goes with its own thigh alone and stays a ring
    mx.set_weights(x, S[one])

def _line(x, up, low, cloth):
    """The lining moves exactly like the cloth it lines, or it would show through on a bent thigh. up, low: rows of the upper sheet and of the leg, cloth: how many of the leg's rows are its outside."""
    w = mx.weights(x); at = up * (SIDE + 1); grid = low * (ROUND + 1)
    for first in (0, at + grid): w[first:first + SIDE + 1], w[first + SIDE + 1:first + 2 * (SIDE + 1)] = w[first + 4 * (SIDE + 1):first + 5 * (SIDE + 1)], w[first + 2 * (SIDE + 1):first + 3 * (SIDE + 1)]
    for first in (at, at * 2 + grid):
        row = lambda r: slice(first + r * (ROUND + 1), first + (r + 1) * (ROUND + 1)); w[row(cloth)] = w[row(cloth - 1)]
        for k, (i, _) in enumerate(LINING): w[row(cloth + 1 + k)] = w[row(cloth + i)]
    mx.set_weights(x, w)

def _tuck(p, cut, gap=0.010, depth=0.009):
    """Make room for the cloth: the thighs come in a little under it, and the inner sides part a little more round the hem."""
    m = p.m; hem = cut["hem"]; ids = np.unique(mx.tris(m, "_body").astype(int)); ids = ids[mx.weights(m)[ids][:, [mx.B[b] for b in HIPS]].sum(1) > 0.9]; new = m.verts["pos"].astype(float); x, y = new[ids, 0], new[ids, 1]; under = pt.smooth(hem - 0.030, hem + 0.025, y) * pt.smooth(cut["waist"] - 0.02, cut["waist"] - 0.10, y); n = mx.smooth_normals(m)[ids]
    over = _edge(cut, new[ids], 0.0) - y; under = np.maximum(under * depth, 0.006 * pt.smooth(-0.004, 0.008, over) * pt.smooth(0.10, 0.05, over)); w = gap * pt.smooth(hem - 0.13, hem - 0.01, y) * pt.smooth(hem + 0.14, hem + 0.08, y) * (np.abs(x) < 0.09) * np.exp(-np.abs(x) / gap); new[ids] -= n * under[:, None]; new[ids, 0] += np.where(x < 0, -1, 1) * w; mx.move(m, new); p.changed()

def _sheet(x, rows, half):
    """The outside of one half of the shorts, 0 on his left and 1 on his right, as triangles. rows: of the upper sheet, of the leg, and how many of the leg's are its outside."""
    up, low, cloth = rows; at = up * (SIDE + 1); first = half * (at + low * (ROUND + 1)); ok = np.zeros(len(x.verts), bool); ok[first + 2 * (SIDE + 1):first + at + cloth * (ROUND + 1)] = True; t = x.indices.reshape(-1, 3).astype(int); return t[ok[t].all(1)]

def _above(q, V, T):
    """The cloth that lies over each of these places: three corners and their shares."""
    near = T[cKDTree(V[T].mean(1)).query(q, k=12)[1]]; a, b, c = (V[near[..., k]] for k in range(3)); u, v, r = b - a, c - a, q[:, None] - a; uu, uv, vv, ur, vr = ((g * h).sum(2) for g, h in ((u, u), (u, v), (v, v), (u, r), (v, r))); d = np.maximum(uu * vv - uv * uv, 1e-18); y, z = (vv * ur - uv * vr) / d, (uu * vr - uv * ur) / d
    share = np.clip(np.stack([1 - y - z, y, z], -1), 0, None); share /= share.sum(2, keepdims=True); far = np.linalg.norm(np.einsum("nks,nksj->nkj", share, V[near]) - q[:, None], axis=2); best = far.argmin(1)[:, None, None]; return np.take_along_axis(near, best, 1)[:, 0], np.take_along_axis(share, best, 1)[:, 0]

def _inside(p, x, rows, cut, gap=0.006):
    """Strong thighs touch, and then the skin of one leg lies in the cloth of both. It goes back behind the cloth of its own leg, the middle of every triangle too."""
    m = p.m; w = mx.weights(m); L, R = mx.B["L Thigh"], mx.B["R Thigh"]; T = mx.tris(m, "_body").astype(int); new = m.verts["pos"].astype(float); hem, fork = cut["hem"], CROTCH - cut["low"]; weld = mx.weld(new); parts = np.array([[1, 0, 0], [0, 1, 0], [0, 0, 1], [1, 1, 0], [0, 1, 1], [1, 0, 1], [1, 1, 1]], float); parts /= parts.sum(1, keepdims=True)
    T = T[(new[T, 1] > hem - 0.07).all(1) & (new[T, 1] < fork + 0.05).all(1) & (w[T][..., [mx.B[b] for b in HIPS]].sum(2) > 0.9).all(1)]; V, face = x.verts["pos"].astype(float), x.verts["normal"].astype(float); who, which = np.nonzero(parts.T)
    for half, own, other in ((0, L, R), (1, R, L)):
        cloth = _sheet(x, rows, half); t = T[w[T, own].sum(1) >= w[T, other].sum(1)]
        for _ in range(4):
            e = np.einsum("sk,tkj->tsj", parts, new[t]).reshape(-1, 3); k, share = _above(e, V, cloth); n = mx.unit(np.einsum("nk,nkj->nj", share, face[k])); out = ((e - np.einsum("nk,nkj->nj", share, V[k])) * n).sum(1) + gap
            out = np.clip(out, 0, 0.05) * pt.smooth(hem - 0.055, hem - 0.004, e[:, 1]); v = weld[t[:, who]].ravel(); s = (np.arange(len(t))[:, None] * len(parts) + which).ravel(); order = np.argsort(out[s]); push = np.zeros((weld.max() + 1, 3)); push[v[order]] = (n * out[:, None])[s[order]]; new -= push[weld]      # every point goes as far as the worst place beside it needs
    mx.move(m, new); p.changed()

def _follow(m, x, rows, cut):
    """The skin under the cloth bends exactly like the cloth above it, so it cannot come through, whatever the man does. Below the hem it goes back to its own weights."""
    ids = np.unique(mx.tris(m, "_body").astype(int)); q = m.verts["pos"][ids].astype(float); own = mx.weights(m); w = pt.smooth(cut["hem"] - 0.030, cut["hem"] + 0.010, q[:, 1]) * pt.smooth(0.0, 0.03, _edge(cut, q, 0.0) - cut["band"] - q[:, 1]) * (own[ids][:, [mx.B[b] for b in HIPS]].sum(1) > 0.9); ids, q, w = ids[w > 0], q[w > 0], w[w > 0][:, None]
    left = own[ids, mx.B["L Thigh"]] >= own[ids, mx.B["R Thigh"]]; soft = mx.weights(x); V = x.verts["pos"].astype(float)
    for half, k in ((0, left), (1, ~left)): c, share = _above(q[k], V, _sheet(x, rows, half)); own[ids[k]] = own[ids[k]] * (1 - w[k]) + np.einsum("nk,nkj->nj", share, soft[c]) * w[k]
    mx.set_weights(m, own)

def hide(p, cut):
    """Take away the skin of hips and thighs above the floor in the legs of the shorts, where nobody can ever see it: what is not there cannot poke through."""
    m = p.m; T = mx.tris(m, "_body").astype(int); hips = mx.weights(m)[:, [mx.B[b] for b in (*HIPS, "Spine1", "Spine2")]].sum(1); q = m.verts["pos"][T].astype(float); y = q[..., 1]; gone = (y < _edge(cut, q, 0.0) - 0.012).all(1) & (y > cut["hem"] + 0.115).all(1) & (hips[T].min(1) > 0.6)
    parts = {s[0]: mx.tris(m, s[0]) for s in m.subs}; parts[p.name + "_body"] = T[~gone]; p.m = mx.with_tris(m, parts); p.sort_islands()

def _tights(p, cut):
    """Plain black undershorts, painted on the thighs: whoever looks up the leg of the shorts in a high kick sees dark cloth, not skin."""
    t = p.t["body"]; cv = p.canvas("body"); q = cv.pos; end = cut["hem"] + TIGHTS - (TIGHTS - 0.010) * pt.smooth(0.090, 0.045, np.abs(q[..., 0])); hips = (np.abs(q[..., 0]) < 0.26) & (q[..., 1] < cut["waist"] - 0.02) & cv.on; on = (pt.smooth(end - 0.0008, end + 0.0008, q[..., 1]) * hips).astype(np.float32); seam = np.exp(-((q[..., 1] - end - 0.014) / 0.0012) ** 2) * on
    t["color"] = pt.mix(t["color"], np.broadcast_to(np.array(BLACK, np.float32) / 255, t["color"].shape) * (1 - 0.4 * seam)[..., None], on).astype(np.float32); t["rough"] = pt.mix(t["rough"], np.full_like(t["rough"], 0.72), on); t["normal"] = pt.mix(t["normal"], np.broadcast_to(np.array([0.5, 0.5, 1.0], np.float32), t["normal"].shape), on); t["skin"] = t["skin"] * (1 - on)


def light(m):
    """Points of the shorts and the least light they keep, for Person.lit: the shade baked between closed legs would show as a dark patch when the legs part."""
    ids = np.unique(mx.tris(m, "_shorts").astype(int)); inner = pt.smooth(0.2, 0.9, -m.verts["normal"][ids, 0] * np.sign(m.verts["pos"][ids, 0])); return ids, 212 - 45 * inner


# ---------------------------------------------------------------- the picture
def cloth(p, cut, far, v, s, colour, stripe, band):
    """Paint the cloth in metres: d is the distance from the top edge, u the way round from the front middle (0) over the hip to the back and home along the inside of the leg."""
    cv = pt.Canvas(p.m, "_shorts", s); y, x = np.mgrid[0:s, 0:s].astype(np.float32); tall = far[-1] + 0.03; d = (((y + 0.5) / s * 2) % 1.0 - 0.03) / 0.94 * tall; n = ((x + 0.5) / s - 0.012) / 0.976; col = lambda c: np.ones((s, s, 3), np.float32) * np.array(c, np.float32) / 255; q = cv.pos; hip = SIDE / 2 / ROUND; hem, wide = far[-1], cut["band"]; mm = tall / 0.94 / (s / 2) * 1000; long = 1.05; step = pt.smooth
    below = step(wide - 0.0006, wide + 0.0006, d); t = np.clip((d - wide) / (hem - wide), 0, 1); around = (n - hip) * long * ROUND / ROUND; weave = np.sin(x * 2.4) * np.sin(y * 2.4) + pt.grain(s, 3, 0.6, 1.4) * 0.6; split = cut["waist"] - CROTCH + cut["low"]; back = SIDE / ROUND; line = lambda a, w: np.exp(-(a / w) ** 2)
    # Folds, in millimetres. Cloth hangs in pipes from the hip, gathers under the band, and is pulled into short folds that fan out from the fork, more in front than behind.
    falls = pt.noise3(q * [1, 0.17, 1], 0.047, 2, 11); ripple = pt.noise3(q * [1, 0.35, 1], 0.026, 2, 12); pipe = np.clip(1 - 2.6 * np.abs(pt.noise3(q * [1, 0.13, 1] + [0, 0, 3.0], 0.052, 1, 14)), 0, 1) ** 1.5; gathers = np.sin(n * 2 * np.pi * 44 + 2.0 * pt.noise3(q, 0.05, 2, 13)) * np.exp(-np.clip(d - wide, 0, 1) / 0.034); front = np.exp(-(np.minimum(np.abs(n), np.abs(n - 1)) / 0.13) ** 2); drag = 0
    for middle, much, ways in ((0.0, 0.62, 4.6), (back, 0.55, 4.0)):
        w = np.abs(n - middle) * long; up = split - 0.012 - d; far_off = np.hypot(w, up); turn = np.arctan2(up, w); drag = drag + much * np.maximum(np.sin(turn * ways + 1.9 * pt.noise3(q, 0.07, 2, 15)), -0.3) * np.exp(-((far_off - 0.078) / 0.046) ** 2) * step(-0.012, 0.014, up)
    loose = cut["folds"] ** 0.5; fold = below * ((falls * 3.4 + pipe * 2.2) * (0.30 + 0.80 * t) * loose * (1 - 0.60 * front) + drag * 1.5 * loose + ripple * 0.7 + gathers * 0.75 * cut["gather"])
    # Seams: down the side, down the middle in front and behind as far as the fork, along the inside of the leg, and a double one over the hem.
    seam_side = np.abs(around); seam_hem = np.abs(d - (hem - 0.020)); seam_band = np.abs(d - wide); rise = np.minimum(np.abs(n), np.abs(n - back)) * long + step(split - 0.004, split, d); inseam = np.abs(n - (back + 1) / 2) * long + step(split + 0.010, split, d); seams = np.maximum.reduce([line(seam_side, 0.0011) * below, line(seam_hem, 0.0012), line(rise, 0.0016) * below, line(inseam, 0.0011) * below])
    height = fold - 0.7 * seams - 0.9 * line(seam_band, 0.0016) + 0.06 * weave * below; stitches = np.maximum.reduce([line(np.abs(seam_side - 0.0045), 0.0007) * below * (np.sin(d * 2 * np.pi / 0.0036) > -0.3), line(np.abs(seam_hem - 0.0032), 0.0007) * (np.sin(n * long * 2 * np.pi / 0.0036) > -0.3), line(np.abs(rise - 0.0050), 0.0007) * below * (np.sin(d * 2 * np.pi / 0.0036) > -0.3)]); ribs = max(int(round(wide / 0.0125)), 2); elastic = np.abs(np.sin(d / wide * np.pi * ribs)) ** 0.5 * (1 - below); height = height + elastic * 1.1 + 0.18 * np.sin(n * 2 * np.pi * 190) * (1 - below) + stitches * 0.18
    # Colour: a stripe that sweeps forward on its way down, with a thin line on each side of it. Valleys between the folds are darker, crests a little paler, and it gets dark between the legs.
    sweep = around + 0.075 * step(0.35, 1.10, t) ** 1.3; half = 0.021 + 0.017 * step(0.2, 1.0, t); main = step(0.0008, -0.0008, np.abs(sweep) - half); thin = step(0.0008, -0.0008, np.abs(np.abs(sweep) - half - 0.0085) - 0.0022); c = pt.mix(col(colour), col(stripe), np.maximum(main, thin) * below); c = pt.mix(c, col(band), 1 - below); deep = np.clip(pt.blur(height, 9) - height, -2, 2); valley = np.clip((pt.blur(fold, s / 26) - fold) / 1.6, -1, 1); fork = below * (np.maximum(line(n * long, 0.016), 0.6 * line((n - back) * long, 0.014)) * step(split - 0.075, split, d) * (d < split) + (d >= split) * np.maximum(line((1 - n) * long, 0.050), step(back + 0.02, back + 0.10, n) * step(1.0, 0.94, n)))
    c = c * (1 - 0.13 * np.maximum(valley, 0) + 0.10 * np.maximum(-valley, 0) - 0.045 * deep + 0.020 * weave - 0.30 * seams + 0.10 * stitches - 0.20 * fork - 0.12 * np.exp(-np.abs(d - wide) / 0.0025) * below - 0.10 * (1 - below) * (1 - elastic))[..., None]; inside = np.maximum(step(hem + 0.0010, hem + 0.0030, d), step(-0.0002, -0.0012, d)); c = c * (1 - 0.70 * inside)[..., None]; c = pt.mix(c, col(BLACK), step(hem + 0.009, hem + 0.015, d))
    if cut.get("cord"): c, height = _cord(c, height, n * long, d, cut, stripe, q)
    rough = cut["rough"] + 0.05 * ripple + 0.02 * weave - 0.05 * main * below + (0.86 - cut["rough"]) * (1 - below) * 0.8 + 0.08 * np.maximum(valley, 0); return {"color": np.clip(c, 0, 1).astype(np.float32), "normal": pt.bump((height / mm).astype(np.float32), 1.0), "rough": np.clip(rough, 0.25, 0.95).astype(np.float32), "cavity": np.clip(1 - 0.35 * seams - 0.10 * np.clip(deep, 0, 2) - 0.18 * np.maximum(valley, 0) - 0.30 * fork - 0.5 * inside, 0, 1).astype(np.float32)}

def _cord(c, height, w, d, cut, colour, q):
    """The two ends of a cord that hang out of the band in front. w: metres from the front middle, on each half its own end."""
    top, end = cut["band"] * 0.55, cut["band"] + 0.052; along = np.clip((d - top) / (end - top), 0, 1); line = 0.004 + 0.010 * along + 0.0025 * np.sin(along * 5.0) + 0.6 * pt.noise3(q, 0.05, 1, 21) * 0.003; a = np.abs(w - line); tip = d > end - 0.010; inside = (d > top) & (d < end); on = pt.smooth(0.0030, 0.0022, a * np.where(tip, 0.85, 1.0)) * inside; knot = pt.smooth(0.0068, 0.0052, np.hypot(w - 0.002, (d - top) * 0.8)); on = np.maximum(on, knot); shade = pt.smooth(0.0085, 0.0025, a) * inside * (1 - on)
    twist = 0.82 + 0.18 * np.sin((d + w * 0.6) * 2 * np.pi / 0.0045); rgb = np.array(colour, np.float32) / 255 * 0.92; c = c * (1 - 0.35 * shade)[..., None]; c = pt.mix(c, np.broadcast_to(rgb, c.shape) * twist[..., None], on.astype(np.float32)); return c, height + on * (1.6 * np.sqrt(np.clip(1 - (a / 0.0032) ** 2, 0, 1)) + 0.6)
