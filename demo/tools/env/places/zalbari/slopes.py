"""The mountain side as a surface: terraces that dry walls hold up, and the trodden ways between them."""

import numpy as np
from kit import oriented, unit

from ground import TILT, wave


def terraces(m, side, starts, dirs, reach, seed, grass="zb_slope", stone="zb_rubble", fallen=0.72):
    """Walls and treads along rays that leave the yard: starts, dirs (n, 2) as x and z; they go on for `reach` metres."""
    n, t = len(starts), np.linspace(0, reach, 400)
    P = starts[:, None] + dirs[:, None] * t[None, :, None]
    F = (side.f(P[..., 0], P[..., 1]) - side.first) / side.step
    sign = 1 if F[:, -1].mean() > F[:, 0].mean() else -1
    lo, hi = F[:, 0] * sign, F[:, -1] * sign
    F = np.maximum.accumulate(F * sign, 1)
    along = np.r_[0, np.cumsum(np.linalg.norm(np.diff(starts + dirs * reach * 0.3, axis=0), axis=1))]
    at = lambda q: np.clip(np.stack([np.interp(q[i], F[i], t) for i in range(n)]), 0, reach)
    first, last = int(np.floor(lo.min())), int(np.ceil(hi.max()))
    spot = lambda d: starts + dirs * d[:, None]
    rng = np.random.default_rng(seed)
    edge = np.zeros(n)
    for k in range(first, last + 1):
        q = np.full(n, k + 0.5)
        d = at(q)
        here = (q > lo) & (q < hi)
        c = spot(d)
        fall = np.clip((wave(along, seed + 7 * (k + 99), 23) - fallen) / 0.25, 0, 1) + np.clip(1 - side.near_way(c[:, 0], c[:, 1]) / 0.9, 0, 1)
        lean = np.where(here, 0.10 + 1.15 * np.clip(fall, 0, 1), 0.0)
        a, b = np.maximum(d - lean, edge), np.minimum(d + lean * 0.9, reach)
        base = side.first + side.step * sign * (k + TILT / 2)
        top = side.first + side.step * sign * (k + 1 - TILT / 2)
        rag = np.where(fall < 0.3, rng.uniform(-0.07, 0.07, n), 0)
        # the terrace before the wall
        h0 = np.where(edge > 0, side.first + side.step * sign * (k - TILT / 2), side.first + side.step * sign * (k - TILT / 2))
        rows = [(edge + (a - edge) * u, h0 + (base - h0) * u + (0.10 * wave(along, seed + 3 * (k + 99), 5) * np.sin(np.pi * u))) for u in (0.0, 0.33, 0.66, 1.0)]
        sheet(m, grass, [np.c_[spot(r)[:, 0], h, spot(r)[:, 1]] for r, h in rows], (0, 1, 0), either(a - edge > 0.05))
        # the wall itself, and the stones on top of it
        low, high = np.c_[spot(a)[:, 0], np.full(n, base) - 0.15, spot(a)[:, 1]], np.c_[spot(b)[:, 0], top + rag, spot(b)[:, 1]]
        out = np.c_[-dirs[:, 0] * sign, np.full(n, 0.15), -dirs[:, 1] * sign]
        ok = here & (d < reach - 0.1)
        whole = ok & (fall < 0.5)
        wall = (whole[:-1] & whole[1:]) | (whole[:-1] & ~ok[1:]) | (whole[1:] & ~ok[:-1])  # where a level ends its wall runs out into a point, so nothing stays open
        mid = (low + high) / 2 + out * rng.uniform(-0.04, 0.05, (n, 1))
        sheet(m, stone, [low, mid, high], out, wall, along)
        sheet(m, grass, [low, (low + high) / 2, high], (0, 1, 0), either(ok) & ~wall)
        cap = np.c_[spot(b + 0.34)[:, 0], top + rag * 0.5 - 0.02, spot(b + 0.34)[:, 1]]
        sheet(m, stone, [high, cap], (0, 1, 0), wall, along)
        edge = np.where(here, b, np.where(q <= lo, 0, edge))
    return m


def either(ray):
    """Between two rays, if it holds for one of them."""
    return ray[:-1] | ray[1:]


def sheet(m, mat, rows, normal, keep, along=None):
    """Rows of points as a surface; keep says for every gap between two rays whether it is drawn. With `along` the picture follows the wall, without it lies on the ground."""
    g = np.stack(rows)  # row, ray, 3
    r, n = g.shape[:2]
    idx = np.arange(r * n).reshape(r, n)
    a, b, c, d = idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]
    k = np.repeat(np.asarray(keep)[None], r - 1, 0)
    t = np.concatenate([np.stack([a[k], b[k], c[k]], -1), np.stack([a[k], c[k], d[k]], -1)])
    if not len(t):
        return
    p = g.reshape(-1, 3)
    f = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
    want = np.broadcast_to(np.asarray(normal, float), (r, n, 3) if np.ndim(normal) > 1 else (r, n, 3)).reshape(-1, 3)
    f *= np.sign(np.sum(f * want[t[:, 0]], 1))[:, None] + 1e-9
    N = np.zeros_like(p)
    for i in range(3):
        np.add.at(N, t[:, i], f)
    N = np.where(np.linalg.norm(N, axis=1, keepdims=True) > 1e-9, N, want)
    uv = None if along is None else np.stack([np.tile(along, r) / 4.0, -p[:, 1] / 4.0], -1)
    m.add(mat, oriented(p, unit(N), t, uv))
