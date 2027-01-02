"""The yard itself: the floor of slabs, the carpets, the mats with their worn ring, and the knee-high wall to the gorge."""

import numpy as np
from kit import box, card, grid, join, oriented, quads, rod, tube

import parts
from ground import DOWN, GORGE, HALL, UP
from parts import CARPET, LINEN, STEEL, WHITE, finish, model, plain, sheet


def floor(name):
    """Slabs at 4.5 cm below the mats, with a corner at every metre for the phone's light."""
    m = model(name)
    xs, zs = np.linspace(HALL - 0.3, GORGE + 0.3, 17), np.linspace(UP - 0.4, DOWN + 0.2, 20)
    rng = np.random.default_rng(2)
    bump = rng.uniform(-0.006, 0.004, (17, 20))
    X, Z = np.meshgrid(xs, zs, indexing="ij")
    p = np.stack([X, -0.045 + bump, Z], -1).reshape(-1, 3)
    m.add("zb_slabs", oriented(p, np.tile([0, 1.0, 0], (len(p), 1)), quads(17, 20), p[:, [0, 2]] / 4.0))
    finish(m, rays=0)


# ---------------------------------------------------------------- the mats: fifty panels of 1 x 2 m that once were one picture, a blue circle in an ochre field
RING = 3.6
MIXED = {(3, 0): (6, 4, 1), (6, 4): (3, 0, 1), (8, 1): (8, 1, -1), (1, 3): (8, 2, 1), (8, 2): (1, 3, 1), (4, 2): (0, 4, 1), (0, 4): (4, 2, 1)}  # panels that were put back in the wrong place, or the wrong way round


class Panel:
    """One mat: where it lies, which piece of the big picture it carries, and which of the painted mats it is cut from."""

    def __init__(self, i, j, rng):
        si, sj, self.way = MIXED.get((i, j), (i, j, 1))
        self.x, self.z, self.sx, self.sz = -4.5 + i, -4.0 + 2 * j, -4.5 + si, -4.0 + 2 * sj
        g = 0.0012 + 0.0016 * rng.random()
        self.w, self.h, self.lift, self.turn = 0.5 - g, 1.0 - g, rng.uniform(-0.0016, 0.0), np.radians(rng.normal(0, 0.05))
        self.x, self.z = self.x + rng.normal(0, 0.0012), self.z + rng.normal(0, 0.0012)
        self.tile, self.flip = rng.integers(0, 4, 2), rng.choice([-1, 1], 2)

    def source(self, a, b):
        return self.sx + a * self.way, self.sz + b * self.way

    def world(self, a, b, y):
        a, b, c, s = np.asarray(a, float), np.asarray(b, float), np.cos(self.turn), np.sin(self.turn)
        return np.stack([self.x + a * c - b * s, np.full(a.shape, y), self.z + a * s + b * c], -1)

    def uv(self, a, b, blue):
        u, v = 0.5 + self.flip[0] * np.asarray(a) / self.w * 0.492, 0.5 + self.flip[1] * np.asarray(b) / self.h * 0.496
        return np.stack([(self.tile[0 if blue else 1] + u) / 4, ((0 if blue else 1) + v) / 2], -1)


def panels():
    rng = np.random.default_rng(5)
    return [Panel(i, j, rng) for i in range(10) for j in range(5)]


def split(corners, side):
    """Cuts a small square along the circle: (piece inside, piece outside). side(a, b): below 0 inside."""
    parts, f = ([], []), [side(*c) for c in corners]
    for (c, d), (p, q) in zip(zip(corners, corners[1:] + corners[:1]), zip(f, f[1:] + f[:1])):
        parts[0 if p < 0 else 1].append(c)
        if (p < 0) != (q < 0):
            lo, hi = 0.0, 1.0
            for _ in range(20):
                t = (lo + hi) / 2
                lo, hi = (t, hi) if (side(c[0] + (d[0] - c[0]) * t, c[1] + (d[1] - c[1]) * t) < 0) == (p < 0) else (lo, t)
            e = (c[0] + (d[0] - c[0]) * t, c[1] + (d[1] - c[1]) * t)
            parts[0].append(e)
            parts[1].append(e)
    return parts


def mats(name):
    m = model(name)
    for P in panels():
        side = lambda a, b: np.hypot(*P.source(a, b)) - RING
        s = 0.005
        A, B = np.linspace(-P.w + s, P.w - s, 5), np.linspace(-P.h + s, P.h - s, 9)
        for blue in (0, 1):
            p, uv, t = [], [], []
            for a0, a1 in zip(A, A[1:]):
                for b0, b1 in zip(B, B[1:]):
                    piece = split([(a0, b0), (a0, b1), (a1, b1), (a1, b0)], side)[1 - blue]
                    if len(piece) > 2:
                        a, b = np.array(piece).T
                        t += [(len(p), len(p) + k, len(p) + k + 1) for k in range(1, len(piece) - 1)]
                        p += list(P.world(a, b, P.lift))
                        uv += list(P.uv(a, b, blue))
            if p:
                m.add("zb_mats", oriented(p, np.tile([0, 1.0, 0], (len(p), 1)), t, uv))
        # the rolled rim, in pieces of a quarter of a metre
        ends = [(-P.w, -P.h), (P.w, -P.h), (P.w, P.h), (-P.w, P.h)]
        for c, d in zip(ends, ends[1:] + ends[:1]):
            c, d = np.array(c), np.array(d)
            n = int(round(np.abs(d - c).max() / 0.25))
            out = np.sign(np.round(c + d, 3))
            out = out / np.linalg.norm(out)
            for k in range(n):
                e, f = c + (d - c) * k / n, c + (d - c) * (k + 1) / n
                blue = side(*((e + f) / 2)) < 0
                pts = [np.clip(q, (-P.w + s, -P.h + s), (P.w - s, P.h - s)) for q in (e, f)] + [e, f]
                a, b = np.array(pts).T
                top, low = P.world(a, b, P.lift), P.world(a[2:], b[2:], -0.045)
                top[2:, 1] -= s
                N = np.array([out[0], 0, out[1]])
                up = (N + (0, 1.4, 0)) / 1.72
                uv = P.uv(a, b, blue)
                m.add("zb_mats", oriented(np.concatenate([top, low]), [up, up, N, N, N, N], [(0, 1, 3), (0, 3, 2), (2, 3, 5), (2, 5, 4)], np.concatenate([uv, uv[2:]])))
    finish(m, rays=0)


def tape(name):
    """Silver tape over the joints, in strips that were put down at different times."""
    m = model(name)
    rng = np.random.default_rng(8)
    for _ in range(34):
        along = rng.random() < 0.6
        L = rng.uniform(0.5, 2.0)
        if along:
            x, z, a = -4.0 + rng.integers(0, 9), rng.uniform(-4, 4), 0
        else:
            x, z, a = rng.uniform(-4, 4), -3.0 + 2 * rng.integers(0, 4), 90
        n = max(2, int(L / 0.25))
        p = grid(lambda u, v: np.stack([(v - 0.5) * 0.05 + 0.002 * np.sin(u * 9 + x), np.full_like(u, 0.0022), (u - 0.5) * L], -1), np.linspace(0, 1, n + 1), np.linspace(0, 1, 2), (0, 1, 0), uv=True)
        uv = np.stack([p.uv[:, 1], p.uv[:, 0] * L / 2.0 + rng.uniform(0, 1)], -1)
        m.add("zb_tape", p.mapped(uv).turned("y", a + rng.uniform(-1.2, 1.2)).at(x, 0, z))
    finish(m, rays=0)


def ring(name):
    """The white circle on the edge of the blue, and a small one in the middle, nearly rubbed away. They broke where panels were put back wrong."""
    m = model(name)
    for r, n, wide, long in ((RING, 256, 0.06, 6), (0.5, 48, 0.045, 1)):
        a = np.linspace(0, 2 * np.pi, n + 1)
        mid = (a[1:] + a[:-1]) / 2
        for P in panels():
            la, lb = (np.cos(mid) * r - P.sx) * P.way, (np.sin(mid) * r - P.sz) * P.way
            for k in np.nonzero((np.abs(la) < 0.5) & (np.abs(lb) < 1.0))[0]:
                q = [(a[k], r - wide / 2), (a[k + 1], r - wide / 2), (a[k + 1], r + wide / 2), (a[k], r + wide / 2)]
                la4, lb4 = np.array([((np.cos(t) * e - P.sx) * P.way, (np.sin(t) * e - P.sz) * P.way) for t, e in q]).T
                uv = [(t / (2 * np.pi) * long, 0.02 if e < r else 0.98) for t, e in q]
                m.add("zb_ring", oriented(P.world(la4, lb4, 0.0026), np.tile([0, 1.0, 0], (4, 1)), [(0, 1, 2), (0, 2, 3)], uv))
    finish(m, rays=0)


def carpets(name):
    """Worn carpets round the mats, one over the other, with fringes at their ends."""
    m = model(name)
    rng = np.random.default_rng(12)
    spots = []
    for s in (-1, 1):  # along both long sides, then across the ends
        for k, z in enumerate((-4.1, -1.3, 1.5, 4.3)):
            spots.append((s * (5.62 if s > 0 else 5.75), z, 0))
        for k, x in enumerate((-3.9, -1.2, 1.6, 4.4)):
            spots.append((x, s * 5.72, 90))
    for i, (x, z, a) in enumerate(spots):
        k = [0, 1, 3, 2, 1, 0, 2, 3, 0, 3, 1, 2, 3, 1, 0, 2][i]
        u0, u1 = CARPET[k]
        y = -0.030 + 0.008 * (i % 3)
        ph = rng.uniform(0, 6, 4)
        fn = lambda u, v: np.stack([(u - 0.5) * 1.5, y + 0.004 * np.sin(u * 7 + ph[0]) * np.sin(v * 9 + ph[1]) + 0.003 * np.sin(v * 17 + ph[2]), (v - 0.5) * 3.0], -1)
        g = sheet(fn, 5, 10, (u0 + 0.003, 0.003, u1 - 0.003, 0.997), (0, 1, 0))
        turn = a + rng.uniform(-2.5, 2.5)
        m.add("zb_carpets", g.turned("y", turn).at(x, 0, z))
    finish(m, rays=0)


def knee_wall(name):
    """Low dry stone wall to the gorge, with a gap where the steps go down to the orchard."""
    m = model(name)
    for z0, z1, seed in ((-9.3, 5.1, 21), (6.3, 8.9, 22)):
        L = z1 - z0
        parts.wall(m, L, 0.39, seed, (GORGE, -0.06, z0), -90, rise=(0.11, 0.17), long=(1.2, 3.2))
        parts.wall(m, L, 0.39, seed + 10, (GORGE + 0.52, -0.06, z1), 90, rise=(0.13, 0.2), long=(1.2, 3.2))
        parts.coping(m, L, 0.52, seed + 20, (GORGE, 0.33, z0), -90)
    for z, yaw in ((5.1, 0), (6.3, 180)):  # the two ends at the gap
        parts.wall(m, 0.52, 0.39, 31 + int(z), (GORGE if yaw == 0 else GORGE + 0.52, -0.06, z), yaw, rise=(0.12, 0.18), long=(1.0, 1.8))
    for k in range(6):  # steps down
        m.add("zb_rock", parts.stones([[(0.05, 0), (1.0, 0), (1.05, 0.05), (1.05, 0.25), (1.0, 0.3), (0.05, 0.3), (0, 0.25), (0, 0.05)]], 50 + k, deep=0.18, out=(0.004, 0.008), lean=0.01).turned("x", -90).turned("y", 90).at(GORGE + 0.55 + 0.3 * k, -0.10 - 0.18 * k, 6.25))
    finish(m, rays=32, reach=0.7, here=0.01)
