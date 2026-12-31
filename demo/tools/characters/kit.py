"""What the four fighters wear: shorts, small gloves over hand wraps, and flat laced boots. All our own design, no brands and no words.

The shorts are a real garment: a tube round the hips that splits into two legs, draped over the finished body, with a turned hem, a waistband with
thickness, and folds that grow toward the hem. They take the bone weights of the body beneath them, so they follow the thighs.
"""
import numpy as np
from scipy.spatial import cKDTree

import mesh as mx
import paint as pt
import wear
from dfio import make_verts

SIDE, INNER, UPPER, LOWER = 26, 9, 11, 15                         # columns from front to back over the hip, columns on the inside of the leg, rows above and below the crotch


# ---------------------------------------------------------------- shorts
def _reach(points, center, angles, soft=0.35):
    """How far a body slice reaches from `center` in each direction, as a tight band round it would feel it (its convex outline)."""
    from scipy.spatial import ConvexHull
    q = points - center; h = q[ConvexHull(q).vertices]; h = np.concatenate([h, h[:1]]); d = np.stack([np.sin(angles), np.cos(angles)], 1); out = np.zeros(len(angles))
    for a, b in zip(h[:-1], h[1:]):
        e = b - a; det = d[:, 0] * -e[1] + d[:, 1] * e[0]; ok = np.abs(det) > 1e-12; t = np.where(ok, (a[0] * -e[1] + a[1] * e[0]) / np.where(ok, det, 1), 0); u = np.where(ok, (d[:, 0] * a[1] - d[:, 1] * a[0]) / np.where(ok, det, 1), -1); out = np.where((u >= -1e-9) & (u <= 1 + 1e-9) & (t > out), t, out)
    return out

def _spread(m, tri, count=160000, seed=1):
    """Points spread evenly over triangles, with their surface directions."""
    a = m.verts["pos"][tri].astype(float); n = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]); size = np.linalg.norm(n, axis=1); r = np.random.default_rng(seed); f = r.choice(len(tri), count, p=size / size.sum()); b = r.random((count, 2)); far = b.sum(1) > 1; b[far] = 1 - b[far]; b = np.column_stack([1 - b.sum(1), b]); sn = mx.smooth_normals(m)[tri[f]]; return np.einsum("nk,nkj->nj", b, a[f]), mx.unit(np.einsum("nk,nkj->nj", b, sn))

def _slice(q, y, thick=0.004): return q[np.abs(q[:, 1] - y) < thick][:, [0, 2]]

def drape(p, waist=1.005, hem=0.690, crotch=0.800, ease=(0.006, 0.030), front_dip=0.012, folds=1.0, slit=0.0, seed=4):
    """Build the cloth. waist, hem, crotch: heights in metres at original avatar size; ease: air between skin and cloth at the waist and at the hem; slit: how far the side seam opens at the hem.
    Returns the mesh and, per point, (side, across 0..1, down 0..1) for the picture."""
    m = p.m; T = mx.tris(m, "_body").astype(int); arm = mx.weights(m)[:, [i for i, b in enumerate(mx.BONES[:53]) if "Arm" in b or "Hand" in b or "Finger" in b or "arm" in b]].sum(1) > 0.3; q, bn = _spread(m, T[~arm[T].any(1)]); J = m.bind_world()[0][0]; r = np.random.default_rng(seed)
    split = crotch + 0.055; ys = np.linspace(waist, split, UPPER + 1); th = np.linspace(0, np.pi, SIDE + 1); rows = []                                  # th 0: front middle, pi: back middle
    for i, y in enumerate(ys):
        t = i / UPPER; c = np.array([0.0, np.median(_slice(q, y)[:, 1])]); R = np.maximum(_reach(_slice(q, y), c, th), 0.05) + ease[0] + (ease[1] * 0.55 - ease[0]) * t ** 1.5; x, z = c[0] + np.sin(th) * R, c[1] + np.cos(th) * R; dip = (np.cos(th) * -front_dip) * (1 - t); rows.append(np.stack([x, np.full(SIDE + 1, y) + dip, z], 1))
    U = np.stack(rows); U[:, 0, 0] = U[:, -1, 0] = 0; f, b = U[-1, 0], U[-1, -1]; k = np.linspace(0, 1, INNER + 1)[1:-1]; inner = np.stack([0 * k, split - (split - crotch) * np.sin(np.pi * k) ** 0.6, b[2] + (f[2] - b[2]) * k], 1)             # the seam that runs between the legs, from back to front
    hip, knee = J[mx.B["L Thigh"]], J[mx.B["L Calf"]]; first = np.concatenate([U[-1], inner]); legs = [first]; n = len(first); left = q[q[:, 0] > 0.004]; axis = lambda y: hip + (knee - hip) * ((y - hip[1]) / (knee[1] - hip[1])); a0 = axis(crotch); start = np.arctan2(first[:, 0] - a0[0], first[:, 2] - a0[2]); start = np.unwrap(start)
    even = np.concatenate([np.linspace(start[0], start[SIDE], SIDE + 1), np.linspace(start[SIDE], start[0] + 2 * np.pi, INNER + 1)[1:-1]])
    for i in range(1, LOWER + 1):
        t = i / LOWER; y = split + (hem - split) * t; low = min(y, crotch - 0.012); ang = start + (even - start) * pt.smooth(0, 0.8, t); c = axis(y); R = _reach(_slice(left, low), c[[0, 2]], ang) + ease[1] * (0.55 + 0.45 * t); ring = np.stack([c[0] + np.sin(ang) * R, np.full(n, y), c[2] + np.cos(ang) * R], 1); w = pt.smooth(0, 0.45, t); drop = first[:, 1] + (hem - first[:, 1]) * t; ring[:, 1] = drop * (1 - w) + ring[:, 1] * w; ring = (first * [1, 0, 1] + ring * [0, 1, 0]) * (1 - w) + ring * w; ring[:, 0] = np.maximum(ring[:, 0], 0.0035 * pt.smooth(0, 0.2, t)); legs.append(ring)
    L = np.stack(legs); P = np.concatenate([U[:-1].reshape(-1, 3), L.reshape(-1, 3)]); up = lambda i, j: i * (SIDE + 1) + j; lo = lambda i, j: UPPER * (SIDE + 1) + i * n + j % n; F = []
    for i in range(UPPER):
        for j in range(SIDE): a, b_ = up(i, j), up(i, j + 1); c_, d = (up(i + 1, j), up(i + 1, j + 1)) if i + 1 < UPPER else (lo(0, j), lo(0, j + 1)); F += [(a, c_, b_), (b_, c_, d)]
    for i in range(LOWER):
        for j in range(n): F += [(lo(i, j), lo(i + 1, j), lo(i, j + 1)), (lo(i, j + 1), lo(i + 1, j), lo(i + 1, j + 1))]
    F = np.array(F); across = np.concatenate([np.tile(np.arange(SIDE + 1), UPPER), np.tile(np.arange(n), LOWER + 1)]) / n; down = np.concatenate([np.repeat(np.arange(UPPER), SIDE + 1), UPPER + np.repeat(np.arange(LOWER + 1), n)]) / (UPPER + LOWER); body, tree = q, cKDTree(q)
    # Let the cloth settle: smooth it, then push it off the skin again, a few times over. The waist and the hem keep their height.
    E = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1), axis=0); deg = np.bincount(E.ravel(), minlength=len(P))[:, None]; fixed = (down < 1e-6) | (down > 1 - 1e-6); mid = np.abs(P[:, 0]) < 1e-6; gap = ease[0] + (ease[1] - ease[0]) * np.clip(down, 0, 1) ** 1.2
    for it in range(18):
        s = np.zeros_like(P); np.add.at(s, E[:, 0], P[E[:, 1]]); np.add.at(s, E[:, 1], P[E[:, 0]]); step = (s / deg - P) * 0.5; step[fixed] = 0; step[mid, 0] = 0; P = P + step; d, j = tree.query(P, k=8); w = 1 / np.maximum(d, 2e-3) ** 2; w /= w.sum(1, keepdims=True); c = np.einsum("nk,nkj->nj", w, body[j]); nn = mx.unit(np.einsum("nk,nkj->nj", w, bn[j])); far = ((P - c) * nn).sum(1); need = np.minimum(gap, 0.012); push = np.maximum(need - far, 0)[:, None] * nn; push[mid, 0] = 0; P = P + push
    # Folds: soft pipes that hang from the hip and open toward the hem, and pulls that run from the crotch over the thigh.
    fn = np.zeros_like(P); g = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
    for i in range(3): np.add.at(fn, F[:, i], g)
    fn = mx.unit(fn); fn *= np.sign(np.sum(fn * (P - np.array([0.06, 0, 0]) * [1, 0, 1]), 1).mean()) or 1; u = across * n / (SIDE + INNER); wave = np.sin(u * 2 * np.pi * 5.0 + 1.3 + 0.9 * np.sin(down * 5 + 0.7)) * 0.6 + np.sin(u * 2 * np.pi * 8.0 + 0.4 + 1.2 * down) * 0.4; amount = 0.0055 * folds * pt.smooth(0.35, 1.0, down); P = P + fn * (wave * amount * (~mid))[:, None]
    if slit: seam = np.exp(-((across * n - SIDE / 2) / 1.3) ** 2) * pt.smooth(0.80, 1.0, down); P[:, 1] += slit * seam
    return P, F, across, down

def shorts(p, colour, stripe, band, name="shorts", size=1024, **cut):
    """Make the shorts, dress the person in them, and take away the skin they hide. colour, stripe, band: display values 0-255."""
    P, F, across, down = drape(p, **cut); m = p.m; N = len(P); fold = 0.022                                        # both edges are turned in, so the cloth shows its thickness
    def edge(row, inward, along):
        """A turned edge: a second ring a little inside the first, and a third one further in."""
        c = P[row].mean(0) * ([0, 1, 1] if along < 0 else [1, 1, 1]); d = mx.unit((c - P[row]) * [1, 0, 1]); return P[row] + d * inward + [0, along * 0.12, 0], P[row] + d * inward * 1.15 + [0, along, 0]
    top = np.nonzero(down < 1e-6)[0]; low = np.nonzero(down > 1 - 1e-6)[0]; a1, a2 = edge(top, 0.0045, -fold); b1, b2 = edge(low, 0.0035, fold); pos = np.concatenate([P, a1, a2, b1, b2]); at = np.cumsum([N, len(top), len(top), len(low)]); extra = []
    for ring, x, y, closed, flip in ((top, at[0], at[1], False, True), (low, at[2], at[3], True, False)):
        k = len(ring)
        for j in range(k if closed else k - 1):
            for A, B in ((ring, np.arange(x, x + k)), (np.arange(x, x + k), np.arange(y, y + k))): q = [(A[j], B[j], A[(j + 1) % k]), (A[(j + 1) % k], B[j], B[(j + 1) % k])]; extra += [t[::-1] for t in q] if flip else q
    T = np.concatenate([F, np.array(extra)]); n = SIDE + INNER; u = np.concatenate([across, across[top], across[top], across[low], across[low]]); v = np.concatenate([down, 0 * across[top] - 0.02, 0 * across[top] - 0.05, 0 * across[low] + 1.02, 0 * across[low] + 1.06])
    # The last column of the inside of the leg meets the first one again: give it its own points so the picture does not run backwards.
    wrap_ = (u[T].max(1) - u[T].min(1)) > 0.5; new = {}; pts, uu, vv = [pos], [u], [v]; count = len(pos)
    for t in np.nonzero(wrap_)[0]:
        for c in range(3):
            i = T[t, c]
            if u[i] < 0.5:
                if i not in new: new[i] = count; count += 1; pts.append(pos[i:i + 1]); uu.append(u[i:i + 1] + 1); vv.append(v[i:i + 1])
                T[t, c] = new[i]
    pos, u, v = np.concatenate(pts), np.concatenate(uu), np.concatenate(vv); half = len(pos); both = np.concatenate([pos, pos * [-1, 1, 1]]); q = lambda s: np.stack([0.01 + 0.98 * u, (0.05 + (v + 0.0) * 0.86) * 0.5 + 0.5 * s], 1); V = make_verts(both, uv=np.concatenate([q(0), q(1)])); T = np.concatenate([T, T[:, ::-1] + half]); g = np.cross(both[T[:, 1]] - both[T[:, 0]], both[T[:, 2]] - both[T[:, 0]]); out = np.sum(g * (both[T].mean(1) - [0, 0.85, 0]) * [1, 0, 1], 1).sum()
    if out < 0: T = T[:, ::-1]
    x = mx.Mesh(); x.flags = 1; x.bone_names = list(m.bone_names); x.parent, x.bind_pos, x.bind_rot, x.inv_bind = m.parent, m.bind_pos.copy(), m.bind_rot.copy(), m.inv_bind.copy(); x.verts, x.indices, x.subs = V, T.reshape(-1).astype("<u4"), [[name, 0, T.size]]; x.verts["normal"] = mx.smooth_normals(x)
    # Bone weights: those of the skin beneath, evened out so the cloth bends in a softer curve than the hip.
    B = np.unique(mx.tris(m, "_body").astype(int)); bp = m.verts["pos"][B].astype(float); full = mx.weights(m)[B]; legs = [mx.B[b] for b in ("L Thigh", "R Thigh", "Pelvis", "Bip01", "Spine", "L Calf", "R Calf")]; ok = full[:, legs].sum(1) > 0.95; bp, full = bp[ok], full[ok]; d, j = cKDTree(bp).query(both, k=24); w = 1 / np.maximum(d, 0.006); same = np.sign(bp[j][..., 0]) * np.sign(both[:, None, 0]) >= 0; w = w * np.where(np.abs(both[:, None, 0]) > 0.01, same, 1); w /= np.maximum(w.sum(1, keepdims=True), 1e-9); W = np.einsum("nk,nkj->nj", w, full[j]); weld = mx.weld(both); e = weld[np.unique(np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1), axis=0)]; nn = weld.max() + 1; S = np.zeros((nn, W.shape[1])); cnt = np.bincount(weld)[:, None]; np.add.at(S, weld, W); S /= cnt; deg = np.maximum(np.bincount(e.ravel(), minlength=nn), 1)[:, None]
    for _ in range(6): s = np.zeros_like(S); np.add.at(s, e[:, 0], S[e[:, 1]]); np.add.at(s, e[:, 1], S[e[:, 0]]); S = S * 0.5 + s / deg * 0.5
    mx.set_weights(x, S[weld]); hide(p, cut.get("waist", 1.005) - 0.030, cut.get("hem", 0.690) + 0.045); p.add(x, name, None, twoside=True); p.t[name] = cloth(p, name, size, colour, stripe, band)

def hide(p, top, low):
    """Take away the skin between two heights on hips and legs: it can never be seen, and what is not there cannot poke through."""
    m = p.m; T = mx.tris(m, "_body").astype(int); w = mx.weights(m); legs = w[:, [mx.B[b] for b in ("L Thigh", "R Thigh", "Pelvis", "Bip01", "Spine", "L Calf", "R Calf")]].sum(1); y = m.verts["pos"][T][:, :, 1]; gone = (y.max(1) < top) & (y.min(1) > low) & (legs[T].min(1) > 0.6); parts = {s[0]: mx.tris(m, s[0]) for s in m.subs}; parts[p.name + "_body"] = T[~gone]; p.m = mx.with_tris(m, parts); p.sort_islands()

def cloth(p, name, s, colour, stripe, band):
    """The picture of the shorts: woven cloth with folds and seams, a stripe down the side that sweeps forward at the hem, a ribbed waistband with a cord."""
    cv = pt.Canvas(p.m, "_" + name, s); y, x = np.mgrid[0:s, 0:s].astype(np.float32); u = ((x + 0.5) / s - 0.01) / 0.98; v = (((y + 0.5) / s * 2) % 1.0 - 0.05) / 0.86; n = SIDE + INNER; col = lambda c: np.array(c, np.float32) / 255; hip = SIDE / 2 / n; q = cv.pos; side = np.where(y < s / 2, 1.0, -1.0)
    weave = pt.grain(s, 3, 0.6, 1.4) * 0.5 + 0.35 * np.sin(x * 2.1) * np.sin(y * 2.1); big = pt.noise3(q * [1, 0.40, 1], 0.070, 2, 11); fine = pt.noise3(q * [1, 0.5, 1], 0.030, 2, 12); down = np.clip(v, 0, 1)
    pipes = np.sin(u * 2 * np.pi * 5.0 + 1.3 + 0.9 * np.sin(down * 5 + 0.7)) * 0.6 + np.sin(u * 2 * np.pi * 8.0 + 0.4 + 1.2 * down) * 0.4; crease = np.abs(pt.noise3(q * [1, 0.5, 1] + [0.4, 0, 0], 0.075, 2, 5)); sharp = np.exp(-(crease / 0.16) ** 2)
    h = (pipes * 3.0 * pt.smooth(0.3, 1.0, down) + big * 5.0 + fine * 0.9 + sharp * 1.5) * pt.smooth(0.10, 0.22, v); belt = pt.smooth(0.128, 0.122, v); seams = np.zeros((s, s), np.float32)
    seam = lambda d, w=0.0022: np.exp(-(d / w) ** 2)
    for at in (hip,): seams = np.maximum(seams, seam((u - at) * 1.3) * (1 - belt))
    seams = np.maximum(seams, seam((v - 0.955) * 0.8, 0.0030)); seams = np.maximum(seams, seam(v - 0.135, 0.0024)); stitch = seams * (0.5 + 0.5 * np.sin((x + y) * 0.9))
    ribs = np.sin(v / 0.128 * np.pi * 2 * 7) * belt; h = h - seams * 2.5 + ribs * 0.9 + weave * 0.30; light = 1 + 0.07 * big + 0.05 * fine - 0.10 * seams + 0.05 * weave * 0.6 - 0.05 * np.clip(-pipes, 0, 1) * pt.smooth(0.4, 1.0, down)
    sweep = hip - 0.105 * pt.smooth(0.45, 1.05, v) ** 1.4; wide = 0.030 + 0.020 * pt.smooth(0.3, 1.0, v); d = np.abs(u - sweep) - wide; main = pt.smooth(0.0016, -0.0016, d); thin = pt.smooth(0.0016, -0.0016, np.abs(np.abs(u - sweep) - wide - 0.012) - 0.0035); c = np.ones((s, s, 3), np.float32) * col(colour); c = pt.mix(c, np.ones_like(c) * col(stripe), np.maximum(main, thin) * (1 - belt)); c = pt.mix(c, np.ones_like(c) * col(band), belt); c = c * light[..., None]
    c = c * (1 - 0.35 * stitch * (1 - belt))[..., None]; edge = pt.smooth(1.0, 1.03, v) + pt.smooth(0.0, -0.03, v); c = c * (1 - 0.45 * np.clip(edge, 0, 1))[..., None]; rough = np.clip(0.58 + 0.05 * fine - 0.10 * main + 0.12 * belt + 0.03 * weave, 0.3, 0.9); return {"color": np.clip(c, 0, 1), "normal": pt.bump(h.astype(np.float32), 1.0), "rough": rough.astype(np.float32), "cavity": np.clip(1 - 0.35 * seams - 0.10 * np.clip(-pipes, 0, 1) * pt.smooth(0.4, 1, down), 0, 1)}


# ---------------------------------------------------------------- boots
def boots(p, leather, accent, top=0.235, donor="Sports_Male_04"):
    """Flat laced boots, high enough to hold the ankle: the shape of a training shoe repainted in one colour, and a shaft grown out of the lower leg."""
    m = p.m; s = p.size["body"]; T = mx.tris(m, "_body").astype(int); y = m.verts["pos"][T][:, :, 1]; parts = {k[0]: mx.tris(m, k[0]) for k in m.subs}; parts[p.name + "_body"] = T[y.max(1) > 0.088]; p.m = m = mx.with_tris(m, parts); p.sort_islands()
    cv = p.canvas(); q = cv.pos; col = lambda c: np.array(c, np.float32) / 255; t = p.t["body"]; edge = 0.004 * np.cos(np.arctan2(q[..., 0], q[..., 2]) * 2); shaft = (pt.smooth(top + 0.0006, top - 0.0006, q[..., 1] + edge) * cv.on * (np.abs(q[..., 0]) < 0.3)).astype(np.float32); lum = 1 + 0.10 * pt.noise3(q, 0.02, 3, 6) + 0.05 * pt.grain(s, 9, 0.6, 1.6)
    rim = pt.smooth(0.010, 0.008, np.abs(q[..., 1] + edge - top + 0.006)); c = pt.mix(np.ones_like(t["color"]) * col(leather), np.ones_like(t["color"]) * col(accent), rim) * lum[..., None]; axis = np.where(q[..., 0] > 0, 0.113, -0.113); front = np.abs(q[..., 0] - axis); face = q[..., 2] > 0.03; laces = np.exp(-(((q[..., 1] * 1000 / 13 + np.where(q[..., 0] > axis, 0.5, -0.5) * front * 60) % 1 - 0.5) / 0.20) ** 2) * pt.smooth(0.022, 0.019, front) * face; tongue = pt.smooth(0.026, 0.023, front) * face
    c = pt.mix(c, c * 0.55, tongue); c = pt.mix(c, np.ones_like(c) * 0.80, laces); h = (rim * 2.0 + laces * 2.6 - np.exp(-((front - 0.026) / 0.0014) ** 2) * face * 2.0) * shaft; t["color"] = pt.mix(t["color"], np.clip(c, 0, 1), shaft); t["normal"] = pt.mix(t["normal"], pt.bump(h.astype(np.float32), 1.0), shaft); t["rough"] = pt.mix(t["rough"], np.full((s, s), 0.55, np.float32), shaft); t["skin"] = t["skin"] * (1 - shaft)
    v = m.verts["pos"].astype(float); body = np.zeros(len(v), bool); body[mx.tris(m, "_body").ravel()] = True; k = pt.smooth(top + 0.004, top - 0.012, v[:, 1]) * body * (np.abs(v[:, 0]) < 0.3); m.verts["pos"] = v + mx.smooth_normals(m) * (0.0055 * k)[:, None]; p.changed()
    before = {n: a.copy() for n, a in t.items()}; near = person_wear(p, donor); new = t["color"]; L = pt.luma(new); f = near & p.canvas().on; L = L / np.maximum(np.percentile(L[f], 70), 0.05); sole = 0; paint = col(leather) * np.clip(L, 0.25, 1.35)[..., None]; t["color"] = np.where(near[..., None], np.clip(paint, 0, 1), before["color"]).astype(np.float32); t["rough"] = np.where(near, 0.55, before["rough"]).astype(np.float32); t["skin"] = np.where(near, 0, before["skin"]).astype(np.float32)

def person_wear(p, donor):
    """Take the shoes of another avatar. All its pieces that lie on the foot count as shoes."""
    return p.wear(donor, ["shoes"])


# ---------------------------------------------------------------- gloves
def gloves(p, leather, trim, cotton=(214, 206, 190), pad=0.0105, seed=31):
    """Small fingerless gloves over cotton wraps: padding on the back of the hand and the first finger joints, a bare palm, a wide strap round the wrist.
    Painted into the body picture and pushed out of the hand itself, so every finger still bends."""
    m = p.m; t = p.t["body"]; cv = p.canvas(); s = p.size["body"]; full = mx.weights(m); pts = m.verts["pos"].astype(float); nv = m.verts["normal"].astype(float); push = np.zeros(len(pts)); col = lambda c: np.array(c, np.float32) / 255; step = pt.smooth
    for side in "LR":
        wrist, a, x, back, long, P = wear.hand_frame(p, side); near = (np.linalg.norm(cv.pos - wrist, axis=-1) < 0.22) & cv.on; yy, xx = np.nonzero(near); box = np.s_[max(yy.min() - 8, 0):yy.max() + 9, max(xx.min() - 8, 0):xx.max() + 9]; q = cv.pos[box]; here = near[box]; close = np.linalg.norm(pts - wrist, axis=1) < 0.22; mm = float(np.median(np.linalg.norm(q[:, 1:] - q[:, :-1], axis=2)[here[:, 1:] & here[:, :-1]])) * 1000; name = lambda f, j: f"{side} Finger{f}{j}"
        def layout(q, n, own):
            """How thick the glove is at each point, and the distances the drawing needs (metres). own(f): how much finger f holds the point."""
            U, V, face = (q - wrist) @ a, (q - wrist) @ x, n @ back; tip = np.full(U.shape, 9.0); gap = np.full(U.shape, 9.0); bulge = np.zeros(U.shape); on = np.zeros(U.shape)
            for f in (1, 2, 3, 4):
                A = P[mx.B[name(f, "")]]; d = P[mx.B[name(f, 1)]] - A; L = np.linalg.norm(d); d /= L; w = own(f); c = (q - A) @ d; tip = np.where(w > 0.45, L * 0.64 - c, tip); gap = np.where(w > 0.45, np.minimum(np.abs(c - 0.004), 9), gap); bulge = np.maximum(bulge, w * np.sin(np.pi * np.clip((c + 0.002) / (L * 0.66), 0, 1)) ** 0.5); on = np.maximum(on, w)
            A = P[mx.B[name(0, 1)]]; d = P[mx.B[name(0, 2)]] - A; L = np.linalg.norm(d); d /= L; w = own(0); tip = np.where(w > 0.45, L * 0.42 - (q - A) @ d, tip); hole = 1 - np.sqrt(((U - long * 0.58) / (long * 0.33)) ** 2 + (V / 0.024) ** 2); hole = np.where((face < -0.1) & (w < 0.45) & (on < 0.45), hole * 0.024, -9.0); edge = np.minimum(np.minimum(tip, U + 0.046), -hole)      # distance to the nearest border of the glove, inside positive
            upper = step(-0.15, 0.55, face); knuckle = np.sin(np.pi * np.clip((U - long * 0.36) / (long * 0.70), 0, 1)) ** 0.6 * (on < 0.5) * (w < 0.45); thick = 0.0016 + upper * (0.0022 + pad * np.maximum(knuckle, bulge * 0.82)); strap = step(-0.047, -0.044, U) * step(0.013, 0.010, U); thick = thick * (1 - strap) + 0.0042 * strap; return edge, thick, strap, gap, upper, U, V, face, np.where(on > 0.45, 1.0, 0.0), w
        sum_of = lambda f, get: sum(get(name(f, j)) for j in ("", 1, 2)); edge, thick, strap, gap, upper, U, V, face, finger, thumb = layout(q, cv.nrm[box], lambda f: cv.bones(*[name(f, j) for j in ("", 1, 2)])[box]); ve, vt, vs = layout(pts, nv, lambda f: sum_of(f, lambda b: full[:, mx.B[b]]))[:3]
        push += close * step(-0.0022, 0.0022, ve) * vt; turn = np.arctan2(V, (q - wrist) @ back); wrap_on = step(-0.098, -0.0965, U + 0.004 * np.cos(turn)) * step(0.004, -0.0005, edge) * (U < 0.0) * here; layer = (U + 0.010 * turn / np.pi) / 0.0135; ridge = np.abs(layer % 1 - 0.5) * 2; weave = pt.noise3(q, 0.0016, 1, seed)
        push += close * step(-0.101, -0.094, (pts - wrist) @ a) * step(-0.030, -0.040, (pts - wrist) @ a) * 0.0016; cloth = col(cotton) * (0.94 + 0.05 * weave + 0.06 * pt.noise3(q, 0.02, 3, seed + 1) - 0.30 * step(0.90, 1.0, ridge))[..., None]; k = wrap_on.astype(np.float32); t["color"][box] = pt.mix(t["color"][box], np.clip(cloth, 0, 1), k); t["rough"][box] = pt.mix(t["rough"][box], np.full(q.shape[:2], 0.90, np.float32), k); t["skin"][box] *= 1 - k; h = (step(1.0, 0.75, ridge) * 0.55 + 0.05 * weave) / mm; t["normal"][box] = pt.mix(t["normal"][box], pt.bump(h.astype(np.float32), 1.0), k)
        on = (step(-0.0006, 0.0006, edge) * here).astype(np.float32); big, fine = pt.noise3(q, 0.022, 3, seed + 2), pt.noise3(q, 0.0022, 2, seed + 3); piping = step(0.0034, 0.0028, edge) * (strap < 0.5); seam_at = np.minimum(np.abs(np.where(finger > 0, gap, 9.0)), np.abs(U - 0.0135)); groove = np.exp(-(seam_at / 0.0011) ** 2); stitch = step(0.0009, 0.0005, np.abs(seam_at - 0.0030)) * (np.sin((V + U) * 2 * np.pi / 0.0042) > -0.2) * upper; worn = np.clip(big * 0.8 + upper * 0.25 - 0.35, 0, 1)
        c = col(leather) * (1 + 0.10 * big + 0.06 * fine + 0.35 * worn)[..., None]; c = pt.mix(c, col(trim) * (1 + 0.08 * big)[..., None], piping); flap = strap * step(0.012, 0.0105, np.abs(V - 0.004)) * step(-0.05, 0.1, face); c = pt.mix(c, col(trim) * (0.92 + 0.08 * fine)[..., None], strap * (np.abs(U + 0.017) < 0.0115)); c = c * (1 - 0.65 * groove * (1 - strap))[..., None] + stitch[..., None] * 0.16; c = c * (1 - 0.5 * np.exp(-((np.abs(V - 0.004) - 0.0112) / 0.0007) ** 2) * strap * (face > 0))[..., None]
        h = (step(-0.001, 0.0030, edge) * 1.3 - groove * 1.1 + stitch * 0.25 + piping * 0.35 + 0.06 * fine + 0.22 * big + flap * 0.5) / mm; t["color"][box] = pt.mix(t["color"][box], np.clip(c, 0, 1).astype(np.float32), on); t["normal"][box] = pt.mix(t["normal"][box], pt.bump(h.astype(np.float32), 1.0), on); t["rough"][box] = pt.mix(t["rough"][box], np.clip(0.46 + 0.10 * big - 0.05 * fine + 0.30 * strap, 0.3, 0.95).astype(np.float32), on); t["skin"][box] *= 1 - on
        cav = t.setdefault("cavity", np.ones((s, s), np.float32)); cav[box] *= (1 - 0.45 * np.maximum(groove * on * (1 - strap), np.exp(-(edge / 0.0014) ** 2) * here)).astype(np.float32)
    m.verts["pos"] = pts + nv * push[:, None]; p.changed()
