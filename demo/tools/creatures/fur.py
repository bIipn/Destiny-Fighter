"""Fur, moss and feathers: strips of picture that grow out of the skin. Every strip has four rows of two points, so that the phone's tool knows it as hair."""
import cv2
import numpy as np

import bake as bk
import feathers
from body import NAMES
from noise import mix


def scatter(v, f, w, count, seed):
    """Places on the skin, evenly spread, denser where w is larger. Gives the triangle and the place inside it."""
    r = np.random.default_rng(seed); a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]; area = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2 * w[f].mean(1); k = count * 6; t = r.choice(len(f), k, p=area / area.sum()); s, q = np.sqrt(r.random(k)), r.random(k); u = np.stack([1 - s, s * (1 - q), s * q], 1); p = np.einsum("nij,ni->nj", v[f[t]], u); dens = (w[f[t]] * u).sum(1); need = np.sqrt(area.sum() * 2 / count / np.maximum(dens, 1e-6) / 2) * .82
    # keep a place only if nothing kept before lies too close to it
    cell = np.median(need); keep, grid = [], {}
    for i in np.arange(k):
        g = tuple((p[i] // cell).astype(int)); ok = True; m = int(np.ceil(need[i] / cell))
        for x in range(-m, m + 1):
            for y in range(-m, m + 1):
                for z in range(-m, m + 1):
                    for j in grid.get((g[0] + x, g[1] + y, g[2] + z), ()):
                        if ((p[i] - p[j]) ** 2).sum() < (need[i] * .5 + need[j] * .5) ** 2: ok = False; break
                    if not ok: break
                if not ok: break
            if not ok: break
        if ok: keep.append(i); grid.setdefault(g, []).append(i)
        if len(keep) >= count: break
    k = np.array(keep); return t[k], u[k], p[k]


LIMBS = ("UpperArm", "Forearm", "Thigh", "Calf", "Hand", "Finger", "Foot", "Toe")


def lie(b, f, p, own, seen, size, from_, down=(0, -1.0, -.15)):
    """Which way the hair lies: down the body, along the limbs, and on the head away from the place `from_`. seen: places as the head sees them; size: how big the head is."""
    if not hasattr(f, "ways"):
        f.ways = np.tile(np.asarray(down, float), (len(f.bone), 1))
        for i, n in enumerate(f.bone):
            n = (n or "").split("+")[0]
            if any(k in n for k in LIMBS): f.ways[i] = b.R[NAMES.index(n)][:, 0]
    h = np.exp(-((seen / size) ** 2).sum(1) ** 2)[:, None]; r = bk.unit((seen - from_) * [1.4, .8, -.2 if from_[2] > .2 else 1]); return bk.unit(f.ways[own] * (1 - h) + r @ f.head_turn.T * h)


def around(p, way, long, places, r):
    """Shorten the hairs that would lie across an eye (or anything else round, at `places`)."""
    long = long.copy()
    for e in places: t = np.clip(((e - p) * way).sum(1), 0, long); d = np.linalg.norm(p + way * t[:, None] - e, axis=1); hit = d < r; long[hit] = np.maximum(t - np.sqrt(np.maximum(r * r - d * d, 0)), 0)[hit]
    return long


def grow(field, p, n, flow, length, width, lift, fall, cell, grid, seed, curl=.12, off=.006, thick_end=.8, up=(0, -1, 0), twist=.35, calm=.44):
    """Strips from places p with normals n. flow: which way they lie; lift: how steep they start (0 flat, 1 straight out); fall: how much their weight pulls them down; cell: which picture; grid: (columns, rows) of pictures.
    twist: how far they turn out of the skin; calm: how much the light sees the skin instead of the strip. Gives points (n, 4 rows, 2 sides), uv, normals for lighting."""
    r = np.random.default_rng(seed); k = len(p); flow = flow - n * (flow * n).sum(1, keepdims=True); flow = bk.unit(flow + 1e-6 * r.normal(size=p.shape)); a = r.normal(size=k) * curl; side0 = np.cross(n, flow); flow = flow * np.cos(a)[:, None] + side0 * np.sin(a)[:, None]; d = bk.unit(flow * (1 - lift)[:, None] + n * lift[:, None]); P = [p - n * .004]; D = [d]; S = field.sampler(p, .06, .05); grav = np.asarray(up, float)
    for i in range(3):
        d = bk.unit(d + grav * (fall * (.35 + .5 * i))[:, None] + side0 * (r.normal(size=k) * curl * .6)[:, None]); q = P[-1] + d * (length / 3)[:, None]
        for _ in range(2):      # not into the body
            e = S(q)[0] if i == 0 else field(q)[0]; low = off * (1.2 + .8 * i); g = np.zeros_like(q)
            for t in np.array([[1, 1, 1], [1, -1, -1], [-1, 1, -1], [-1, -1, 1]]) * .002: g += t * (field(q + t)[0])[:, None]
            q = q + bk.unit(g) * np.clip(low - e, 0, .05)[:, None]
        d = bk.unit(q - P[-1]); P.append(q); D.append(d)
    P, D = np.stack(P, 1), np.stack(D, 1); N = n[:, None] - D * (n[:, None] * D).sum(-1, keepdims=True); N = bk.unit(N + 1e-9); tw = r.normal(size=k) * twist; X = np.cross(N, D); X = X * np.cos(tw)[:, None, None] + N * np.sin(tw)[:, None, None]; w = (width[:, None] / 2 * np.array([.62, 1, 1, thick_end]))[..., None]; v = np.stack([P - X * w, P + X * w], 2)
    cx, cy = cell % grid[0], cell // grid[0]; m = r.random(k) < .5; u0, u1 = (cx + .03) / grid[0], (cx + .97) / grid[0]; u0, u1 = np.where(m, u1, u0), np.where(m, u0, u1); t = np.array([.0, .34, .67, 1.0]); vv = (cy[:, None] + .01 + .98 * t) / grid[1]; uv = np.stack([np.stack([np.repeat(u0[:, None], 4, 1), vv], -1), np.stack([np.repeat(u1[:, None], 4, 1), vv], -1)], 2)
    light = bk.unit(N * (1 - calm) + n[:, None] * calm)[:, :, None] + np.stack([-X, X], 2) * .14; return v, uv, bk.unit(light)


STRIP = np.array([0, 2, 1, 1, 2, 3, 2, 4, 3, 3, 4, 5, 4, 6, 5, 5, 6, 7])


def triangles(k): return (STRIP[None] + np.arange(k)[:, None] * 8).reshape(-1)


def locks(size, grid, styles, seed=1, over=2):
    """The picture: one cell per style. A style is a dict: tones (root, tip colours), count of hairs, clumps, wave, thick, fray (how ragged the ends are), long (least length), start (hairs begin within this part of the length), curly."""
    W, H = size * over // grid[0], size * over // grid[1]; col, alf, hgt = np.zeros((size * over, size * over, 3), np.float32), np.zeros((size * over, size * over), np.float32), np.zeros((size * over, size * over), np.float32); r = np.random.default_rng(seed)
    for c, st in enumerate(styles):
        C, A, Z = np.zeros((H, W, 3), np.float32), np.zeros((H, W), np.float32), np.zeros((H, W), np.float32); n, m = st.get("count", 150), st.get("clumps", 4); ends = (np.arange(m) + .5 + r.uniform(-.28, .28, m)) / m * .84 + .08; reach = r.uniform(st.get("long", .72), .99, m); reach[r.integers(m)] = .99; root, tip = (np.array(x, float) for x in st["tones"]); t = np.linspace(0, 1, 26); wv, wk = r.uniform(0, 6.28, m), r.uniform(.8, 1.4, m)
        if "feather" in st: feathers.draw(C, A, Z, st, r, over); n = 0
        if "draw" in st: st["draw"](C, A, Z, r, over); n = 0          # a creature that has something else hanging from it draws it itself: colour, cover, height
        for i in range(n):
            x0 = r.uniform(.10, .90); g = np.argmin(np.abs(ends - x0) + r.normal(size=m) * .06); e = reach[g] * r.uniform(1 - st.get("fray", .22), 1); x1 = ends[g] + r.normal() * .018; gather = t ** st.get("early", .8); own = st.get("wave", .03); x = x0 * (1 - gather) + x1 * gather + own * np.sin(t * 6.28 * wk[g] * st.get("waves", 1.2) + wv[g]) * t + r.normal() * .02 * np.sin(t * 3.1 + r.uniform(0, 6)) * (1 - .5 * t)
            if st.get("curly"): f = r.uniform(5, 10); x = x + st["curly"] * np.sin(t * 6.28 * f + r.uniform(0, 6.28)) * np.minimum(t * 3, 1)
            y = t * e; z = i / n; th = st.get("thick", 2.2) * over * r.uniform(.6, 1.35); shade = r.normal() * .16 + (z - .5) * .45; pts = np.stack([np.clip(x, .02, .98) * W, y * H], 1)
            t0 = st.get("start", .30) * r.random() ** .7
            for j in range(25):
                q = (j + .5) / 25
                if q < t0: continue
                c_ = np.clip(mix(root, tip, q ** 1.2) * (1 + shade + .10 * np.sin(j * 1.3 + i)), 0, 1); w_ = max(1, int(round(th * (1 - .55 * q ** 3) * min(.35 + (q - t0) / .15, 1)))); a_, b_ = (int(pts[j][0] * 8), int(pts[j][1] * 8)), (int(pts[j + 1][0] * 8), int(pts[j + 1][1] * 8)); cv2.line(C, a_, b_, c_.tolist(), w_, cv2.LINE_AA, 3); cv2.line(A, a_, b_, 1.0, w_, cv2.LINE_AA, 3); cv2.line(Z, a_, b_, .25 + .75 * z, max(1, w_ - 1), cv2.LINE_AA, 3)
        A[:2] = A[-2:] = 0; A[:, :2] = A[:, -2:] = 0; y0, x0 = (c // grid[0]) * H, (c % grid[0]) * W; full = cv2.GaussianBlur(A, (0, 0), 5 * over); bg = np.stack([cv2.GaussianBlur(C[..., i] * A, (0, 0), 5 * over) for i in range(3)], -1) / np.maximum(full, 1e-3)[..., None]; seen = np.minimum(full * 4, 1)[..., None]; C = C * A[..., None] + (bg * seen + mix(root, tip, .5) * .8 * (1 - seen)) * (1 - A[..., None]); col[y0:y0 + H, x0:x0 + W] = C; alf[y0:y0 + H, x0:x0 + W] = A; hgt[y0:y0 + H, x0:x0 + W] = cv2.GaussianBlur(Z * A, (0, 0), .9 * over)
    small = lambda q: cv2.resize(q, (size, size), interpolation=cv2.INTER_AREA)  # noqa: E731
    h = small(hgt); gx, gy = cv2.Sobel(h, cv2.CV_32F, 1, 0, scale=.125), cv2.Sobel(h, cv2.CV_32F, 0, 1, scale=.125); nrm = bk.unit(np.stack([-gx * 5, gy * 5, np.ones_like(h)], -1)); return np.dstack([np.clip(small(col), 0, 1), np.clip(small(alf) * 1.25, 0, 1)]), nrm
