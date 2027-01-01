"""The lot: pale caliche packed flat by trucks, softer and rutted toward the edges, then open desert.

height(x, z) is the one truth about how high the ground is; scene.py uses it to stand things on it.
The models here are built where they belong, around the middle of the fight, and are put at 0 0 0.
"""

from functools import lru_cache

from scipy.interpolate import CubicSpline
from scipy.spatial import ConvexHull, Delaunay, cKDTree

from kit import *
from place import icehouse

SIZE = 20.0  # the lot mesh runs from -20 to 20 m
CALICHE, DIRT = 2.5, 3.0  # metres covered by one picture

# Old ruts round the soft edges: from, to, distance between the wheels.
RUTS = [((-26, 9), (2, 24), 1.62), ((-24, -13), (12, -25), 1.70), ((25, -8), (13, -27), 1.66), ((-9, 26), (-27, -2), 1.60)]
# Where somebody drove across the lot today, before the ring closed: points along the way, distance between the wheels.
PASSES = [
    ([(-19, -8.5), (-10, -5.8), (-4.6, -4.3), (0.2, -5.6), (5.0, -9.2), (9.0, -15.5)], 1.62),
    ([(14.5, 9.0), (9.0, 6.6), (4.9, 3.9), (4.3, -0.6), (6.6, -5.0), (12.5, -9.5)], 1.70),
    ([(-17, 11.0), (-9.5, 7.6), (-4.4, 5.2), (0.6, 5.4), (6.2, 9.0), (9.5, 16.0)], 1.58),
]
# Where people walked since then, on and off the lot.
WALKS = [
    [(1.6, -7.0), (0.7, -5.4), (0.2, -3.8), (0.0, -2.2)],  # out of both corners to the middle
    [(-1.4, 7.0), (-0.3, 5.5), (0.1, 3.9), (0.1, 2.3)],
    [(-4.6, -5.4), (-2.6, -4.7), (-0.6, -4.9), (1.6, -4.6), (4.0, -5.2)],  # to the cooler and past it
    [(6.3, 2.6), (4.6, 2.4), (3.4, 1.0), (4.4, -1.4), (6.0, -2.2)],  # round the edge, collecting bets
    [(-6.2, 1.8), (-4.4, 1.9), (-3.0, 3.0), (-2.6, 5.4)],
]
# Ground trodden bare, in the picture's two shapes: (x, z), size, turn, which shape.
BARE = [
    ((0.15, -0.20), 1.45, 20, 0),
    ((1.30, 0.95), 1.15, 250, 1),
    ((-1.20, 0.90), 1.05, 130, 0),
    ((-0.95, -1.35), 1.20, 310, 1),
    ((1.15, -1.45), 0.95, 75, 0),
    ((0.10, 2.35), 1.15, 190, 1),
    ((2.75, -0.35), 1.00, 340, 0),
    ((-2.65, 0.15), 1.10, 95, 1),
    ((0.25, -3.10), 1.10, 230, 0),
    ((-2.00, 2.70), 0.85, 15, 1),
    ((2.45, 2.75), 0.90, 160, 0),
    ((-2.90, -2.50), 0.90, 280, 1),
    ((0.05, 4.40), 1.15, 55, 0),
    ((0.10, -4.70), 1.25, 145, 1),
    ((-4.30, -0.90), 0.80, 205, 0),
    ((3.55, -2.95), 0.85, 325, 1),
]
# Water: (x, z), size, how far it ran, which way (degrees).
WET = [
    ((-0.34, -5.02), 0.30, 0.5, 20),  # ice melting out of Boone's cooler
    ((0.12, -5.30), 0.20, 0.2, 200),
    ((5.05, 2.35), 0.16, 0.3, 250),  # and out of the blue one
    ((12.6, 15.2), 0.62, 1.8, 215),  # Lonnie's tank has always dripped
    ((13.1, 14.5), 0.34, 0.6, 180),
]

# Where the game lets water stand after rain: (x, z), size, how deep. These are the numbers of makePuddles in src/gfx/render.cpp:
# if they change there, change them here too, or tracks will lie on top of the water.
PUDDLES = [
    ((1.9, 1.5), 1.35, 0.62),
    ((-2.2, 0.7), 1.15, 0.60),
    ((0.3, -2.4), 1.45, 0.62),
    ((-1.0, 3.1), 1.30, 0.58),
    ((3.9, -1.6), 1.20, 0.56),
    ((-4.4, -2.3), 1.70, 0.60),
    ((4.6, 3.6), 1.90, 0.60),
    ((-3.4, 5.6), 1.80, 0.58),
    ((0.8, 6.6), 1.60, 0.55),
    ((-6.8, 1.8), 2.00, 0.58),
    ((7.2, 0.4), 1.90, 0.58),
    ((1.6, -6.4), 2.10, 0.60),
]


# ---------------------------------------------------------------- how high the ground is
def _noise(x, z, size, seed):
    """Smooth value noise: about one bump per `size` metres, -1 to 1."""
    x, z = np.asarray(x, float) / size, np.asarray(z, float) / size
    i, j = np.floor(x).astype(int), np.floor(z).astype(int)
    u, v = x - i, z - j
    u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)

    def h(a, b):
        n = (a * 374761393 + b * 668265263 + seed * 974711) & 0x7FFFFFFF
        n = ((n ^ (n >> 13)) * 1274126177) & 0x7FFFFFFF
        return ((n ^ (n >> 16)) & 0xFFFF) / 32767.5 - 1

    return (h(i, j) * (1 - u) + h(i + 1, j) * u) * (1 - v) + (h(i, j + 1) * (1 - u) + h(i + 1, j + 1) * u) * v


def noise(x, z, size, seed, octaves=3):
    return sum(_noise(x, z, size / 2**k, seed + k) / 2**k for k in range(octaves)) / 1.75


def rut_line(k, side, s):
    """Points along one wheel's old rut. s: metres from its start; also returns the way across."""
    (ax, az), (bx, bz), gauge = RUTS[k]
    d = unit(np.array([bx - ax, bz - az], float))
    c = np.array([-d[1], d[0]])
    t = side * gauge / 2 - 0.5 * np.sin(s * 0.16)
    return np.array([ax, az]) + s[:, None] * d + t[:, None] * c, np.tile(c, (len(s), 1))


@lru_cache(None)
def pass_lines(k, step=0.10):
    """Both wheels of one pass as evenly spaced points, with the way across at each."""
    pts, gauge = PASSES[k]
    pts = np.array(pts, float)
    t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    curve_ = CubicSpline(t, pts)
    fine = np.linspace(0, t[-1], 2000)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(curve_(fine), axis=0), axis=1))]
    q = np.interp(np.arange(0, s[-1], step), s, fine)
    d = unit(curve_(q, 1))
    c = np.stack([-d[:, 1], d[:, 0]], -1)
    return [(curve_(q) + side * gauge / 2 * c, c) for side in (-1, 1)]


@lru_cache(None)
def _pass_tree():
    return cKDTree(np.concatenate([p for k in range(len(PASSES)) for p, _ in pass_lines(k)]))


def height(x, z):
    x, z = np.asarray(x, float), np.asarray(z, float)
    r = np.hypot(x, z)
    out = smooth(4.8, 9.0, r)  # the fight circle stays flat
    y = 0.003 * noise(x, z, 0.9, 5) * (1 - out) + out * (0.020 * noise(x, z, 5.0, 1) + 0.008 * noise(x, z, 1.1, 2))
    for (ax, az), (bx, bz), gauge in RUTS:
        d = np.array([bx - ax, bz - az], float)
        L = np.hypot(*d)
        d /= L
        s = (x - ax) * d[0] + (z - az) * d[1]
        t = (x - ax) * -d[1] + (z - az) * d[0] + 0.5 * np.sin(s * 0.16)
        for w in (-gauge / 2, gauge / 2):
            q = np.abs(t - w)
            y = y + smooth(9.5, 14.0, r) * (-0.038 * np.exp(-((q / 0.12) ** 4)) + 0.018 * np.exp(-(((q - 0.20) / 0.07) ** 2))) * (
                0.75 + 0.25 * noise(s, t, 2.0, 9)
            )
    q = _pass_tree().query(np.stack([x, z], -1))[0]
    y = y + smooth(5.0, 8.5, r) * (-0.013 * np.exp(-((q / 0.13) ** 4)) + 0.006 * np.exp(-(((q - 0.19) / 0.05) ** 2)))
    berm = np.exp(-(((r - 18.6 - 0.8 * noise(x, z, 7, 11)) / 0.9) ** 2))
    y = y + 0.13 * berm * np.clip(0.55 + noise(x, z, 6, 12), 0, 1)  # what the grader pushed aside
    a = np.radians(icehouse.SPOT[0])  # level ground under the icehouse and in front of its doors
    front, side = icehouse.SPOT[1] - (x * np.sin(a) + z * np.cos(a)), np.abs(z * np.sin(a) - x * np.cos(a))
    yard = smooth(3.6, 1.6, front) * smooth(icehouse.W / 2 + 2.2, icehouse.W / 2 + 0.7, side)
    return y * (1 - yard) - 0.02 * yard


def normal(x, z, e=0.01):
    """Which way the ground faces."""
    dx, dz = (height(x + e, z) - height(x - e, z)) / (2 * e), (height(x, z + e) - height(x, z - e)) / (2 * e)
    return unit(np.stack([-dx, np.ones_like(dx), -dz], -1))


# ---------------------------------------------------------------- the lot and the desert
@lru_cache(None)
def border(count=620):
    """The ragged line, about where the berm ends, at which the caliche gives way to dirt."""
    a = np.arange(count) * 2 * np.pi / count
    ring = np.stack([np.sin(a), np.cos(a)], -1)
    x, z = 19 * ring.T
    return ring * (19.1 + 0.70 * noise(x, z, 3.0, 15) + 0.13 * noise(x, z, 0.55, 16))[:, None]


def beyond_border(x, z):
    line = border()
    return np.hypot(x, z) > np.interp(
        np.arctan2(x, z) % (2 * np.pi), np.arange(len(line)) * 2 * np.pi / len(line), np.hypot(*line.T), period=2 * np.pi
    )


def lot_points():
    """Few points where the ground is even, rows of close ones along the ruts and the border."""
    across = np.array([-0.34, -0.26, -0.20, -0.15, -0.10, 0, 0.10, 0.15, 0.20, 0.26, 0.34])
    rows = []
    for k in range(len(RUTS)):
        s = np.arange(0, 45, 0.36)
        for side in (-1, 1):
            p, c = rut_line(k, side, s)
            p = (p[:, None] + across[None, :, None] * c[:, None]).reshape(-1, 2)
            rows.append(p[np.hypot(*p.T) > 9.0])
    for k in range(len(PASSES)):
        for p, c in pass_lines(k):
            p = (p[::3, None] + np.array([-0.24, -0.17, -0.10, 0, 0.10, 0.17, 0.24])[None, :, None] * c[::3, None]).reshape(-1, 2)
            rows.append(p[np.hypot(*p.T) > 5.0])
    dense = np.concatenate(rows)
    dense = dense[np.abs(dense).max(1) < SIZE - 0.1]
    keep, taken = [], cKDTree(dense)
    near = taken.query_pairs(0.045)  # crossing rows: drop doubles
    dense = dense[sorted(set(range(len(dense))) - {max(q) for q in near})]
    line = cKDTree(border())
    dense = dense[line.query(dense)[0] > 0.13]
    for step, r0, r1 in ((0.17, 0, 6.6), (0.36, 6.6, 99)):
        n = int(round(2 * SIZE / step))
        g = np.linspace(-SIZE, SIZE, n + 1)
        q = np.stack(np.meshgrid(g, g, indexing="ij"), -1).reshape(-1, 2)
        r = np.hypot(*q.T)
        keep.append(q[(r >= r0) & (r < r1)])
    even = np.concatenate(keep)
    even = even[(cKDTree(dense).query(even)[0] > 0.10) & (line.query(even)[0] > 0.15)]
    return np.concatenate([dense, border(), even])


def build(name):
    m = Model(name)
    p = lot_points()
    t = Delaunay(p).simplices
    x, z = p.T
    v = np.stack([x, height(x, z), z], -1)
    c = p[t].mean(1)
    wild = beyond_border(*c.T)
    nrm = normal(x, z)
    for material, pick, size in (("caliche", ~wild, CALICHE), ("dirt", wild, DIRT)):
        used, inv = np.unique(t[pick], return_inverse=True)
        m.add(material, oriented(v[used], nrm[used], inv.reshape(-1, 3), p[used] / size))
    return m.build({}, rays=0)


def desert(name):
    """Flat land out to 600 m with a low roll to it. A square hole in the middle leaves room for the lot.
    A model of its own, because the phone's small meshes store points as fractions of the whole model's size."""
    m = Model(name)
    e = SIZE
    rings = np.r_[e, 21, 23, 26, 30, 36, 44, 56, 74, 100, 140, 200, 290, 420, 600]
    k = 24
    t = np.linspace(-1, 1, k + 1)[:-1]
    sq = np.concatenate(
        [np.stack([t, -np.ones(k)], -1), np.stack([np.ones(k), t], -1), np.stack([-t, np.ones(k)], -1), np.stack([-np.ones(k), -t], -1)]
    )
    P = []
    for r in rings:
        c = sq / np.linalg.norm(sq, axis=1, keepdims=True)
        f = np.clip((r - e) / 60, 0, 1)
        P.append(r * lerp(sq, c, f))
    P = np.array(P)
    x, z = P[..., 0], P[..., 1]
    far = np.hypot(x, z)
    y = height(x, z) * (far < 30) - 0.03 * smooth(e, 23, far) + smooth(30, 120, far) * 0.55 * noise(x, z, 60, 21)
    y[0] -= 0.02  # tucked under the edge of the lot
    p = np.stack([x, y, z], -1).reshape(-1, 3)
    g = oriented(p, np.tile([0, 1.0, 0], (len(p), 1)), quads(len(rings), 4 * k, False, True))
    g = soft_normals(g.p, g.t, 80)
    g.uv = g.p[:, [0, 2]] / DIRT
    m.add("dirt", g)
    return m.build({}, rays=0)


# ---------------------------------------------------------------- what lies on it
def _tone(x, z):
    """The slow light and dark of the ground that the renderer adds (fbm in common.glsl), so that the tracks can follow it."""

    def hash12(a, b):
        fract = lambda q: q - np.floor(q)
        q = np.stack([fract(a * 0.1031), fract(b * 0.1031), fract(a * 0.1031)], -1)
        q = q + np.sum(q * (q[..., [1, 2, 0]] + 33.33), -1, keepdims=True)
        return fract((q[..., 0] + q[..., 1]) * q[..., 2])

    def value(a, b):
        i, j = np.floor(a), np.floor(b)
        u, v = a - i, b - j
        u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
        return lerp(lerp(hash12(i, j), hash12(i + 1, j), u), lerp(hash12(i, j + 1), hash12(i + 1, j + 1), u), v)

    a, b, total, k = x * 0.22 + 3, z * 0.22 + 3, 0, 0.5
    for _ in range(4):
        total = total + k * value(a, b)
        a, b, k = a * 2.03 + 17.1, b * 2.03 + 17.1, k / 2
    return total


def low(x, z):
    """How low the ground lies in the game's own map of its puddles, 0 to 1."""

    def h(a, b):
        n = ((a * 127 + b * 7919 + 5) * 374761393 + 668265263) & 0xFFFFFFFF
        n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
        return ((n ^ (n >> 16)) & 0xFFFFFF) / 16777215.0

    def bumps(x, z):
        i, j = np.floor(x).astype(np.int64), np.floor(z).astype(np.int64)
        u, v = smooth(0, 1, x - i), smooth(0, 1, z - j)
        return lerp(lerp(h(i, j), h(i + 1, j), u), lerp(h(i, j + 1), h(i + 1, j + 1), u), v)

    x, z = np.asarray(x, float), np.asarray(z, float)
    wx = x + (bumps(x * 0.9 + 40, z * 0.9) - 0.5) * 1.5
    wz = z + (bumps(x * 0.9, z * 0.9 + 70) - 0.5) * 1.5
    f = 0.50 * bumps(wx * 0.38 + 11, wz * 0.38 + 3) + 0.30 * bumps(wx * 0.85 + 7, wz * 0.85 + 19) + 0.20 * bumps(wx * 2.1, wz * 2.1 + 31)
    f = 0.16 + 0.62 * f
    for (px, pz), size, deep in PUDDLES:
        f = f + (deep - 0.22) * np.exp(-((wx - px) ** 2 * 1.35 + (wz - pz) ** 2 * 0.8) / size**2)
    return np.clip(f, 0, 1)


def dry(x, z):
    """False in the water and on the dark damp ground right beside it. The game fills everything lower than about 0.72."""
    return low(x, z) + 0.05 * noise(x, z, 0.12, 77) < 0.61


def ashore(q, parts=4):
    """The part of a strip that lies on dry land. q: a grid of points on the ground, each x, z and its place in the picture.
    Where the shore runs through a cell the cell is cut into small ones first, so that the end of the strip comes out ragged."""
    at = np.arange(q.shape[0] * q.shape[1]).reshape(q.shape[:2])
    cells = np.stack([at[:-1, :-1], at[:-1, 1:], at[1:, :-1], at[1:, 1:]], -1).reshape(-1, 4)
    flat = q.reshape(-1, 4)
    land = dry(flat[:, 0], flat[:, 1])[cells]
    whole = cells[land.all(1)]
    points, t = [flat], [whole[:, [0, 1, 3]], whole[:, [0, 3, 2]]]
    if parts:
        s = np.linspace(0, 1, parts + 1)[:, None]
        for c in cells[land.any(1) & ~land.all(1)]:
            near, far = lerp(flat[c[0]], flat[c[1]], s), lerp(flat[c[2]], flat[c[3]], s)
            bits, u = ashore(lerp(near, far, s[:, None]), 0)
            t.append(u + sum(map(len, points)))
            points.append(bits)
    t = np.concatenate(t)
    used, t = np.unique(t, return_inverse=True)
    return np.concatenate(points)[used], t.reshape(-1, 3)


def footprints():
    """Every boot print: (middle, which way the toes point in degrees, left or right foot, which of the four pictures)."""
    rng = np.random.default_rng(61)
    for way in WALKS:
        p = np.array(way, float)
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        line = CubicSpline(s, p)
        for i, q in enumerate(np.arange(0.1, s[-1], 0.70)):
            d, foot = unit(line(q, 1)), (-1, 1)[i % 2]
            yield line(q) + 0.09 * foot * np.array([-d[1], d[0]]) + rng.normal(0, 0.02, 2), np.degrees(np.arctan2(*d)) - 7 * foot + rng.normal(
                0, 4
            ), foot, rng.choice(4, p=(0.45, 0.35, 0.12, 0.08))
    for _ in range(34):  # people who stood and watched
        a, r = rng.uniform(0, 2 * np.pi), rng.uniform(5.0, 6.7)
        turn_ = np.degrees(a) + 180 + rng.normal(0, 14)
        for foot in (-1, 1):
            side = np.array([np.cos(np.radians(turn_)), -np.sin(np.radians(turn_))]) * -foot * rng.uniform(0.10, 0.17)
            yield np.array([np.sin(a), np.cos(a)]) * r + side, turn_ - 12 * foot + rng.normal(0, 6), foot, rng.choice(4, p=(0.25, 0.40, 0.30, 0.05))


def tracks(name):
    """Fresh tyre and boot prints: ragged strips a few millimetres above the ground. The left half of the picture is
    a tyre's, 0.36 x 0.80 m, the right half four boots.

    Blue vertex colour carries the ground's own light and dark; scene.py gives them the matching tint."""
    m = Model(name)
    above = lambda x, z: height(x, z) + lerp(0.0025, 0.005, smooth(4.5, 7.0, np.hypot(x, z)))
    for at, turn_, foot, k in footprints():
        ahead = np.array([np.sin(np.radians(turn_)), np.cos(np.radians(turn_))])
        right = np.array([-ahead[1], ahead[0]]) * foot  # the picture shows a right foot
        q = np.array([at + right * a + ahead * b for b in (0.19, 0, -0.19) for a in (-0.095, 0.095)])
        u, v = 0.5 + 0.25 * (k % 2), 0.5 * (k // 2)
        uv = np.array([(u + a, v + b) for b in (0, 0.25, 0.5) for a in (0, 0.25)])
        x, z = q.T
        if not dry(x, z).all():
            continue
        m.add("tracks", oriented(np.stack([x, above(x, z) + 0.0007, z], -1), normal(x, z), quads(3, 2), uv))
    across = np.linspace(-0.18, 0.18, 5)
    for k in range(len(PASSES)):
        for side, (p, c) in enumerate(pass_lines(k)):
            p, c = p[::2], c[::2]
            q = p[:, None] + across[None, :, None] * c[:, None]
            along = np.arange(len(p)) * 0.20 / 0.80 + 0.37 * k + 0.5 * side
            uv = np.stack(np.broadcast_arrays(np.linspace(0, 0.5, 5)[None], along[:, None]), -1)
            q, f = ashore(np.concatenate([q, uv], -1))
            x, z = q[:, 0], q[:, 1]
            m.add("tracks", oriented(np.stack([x, above(x, z), z], -1), normal(x, z), f, q[:, 2:]))
    return m.build({}, rays=0, tint=lambda p, n, mat: 1 - _tone(p[:, 0], p[:, 2]))


def worn(name):
    """Ground trodden bare. It is a ground material like the lot itself, so blood and new scuffs show on it too."""
    m = Model(name)
    g = np.linspace(-0.5, 0.5, 10)
    a, b = (q.ravel() for q in np.meshgrid(g, g, indexing="ij"))
    for i, ((x, z), size, turn_, k) in enumerate(BARE):
        c, s = np.cos(np.radians(turn_)) * size * 1.3, np.sin(np.radians(turn_)) * size * 1.3
        px, pz = x + a * c + b * s, z - a * s + b * c
        v = np.stack([px, height(px, pz) + 0.0020 + 0.0002 * (i % 6), pz], -1)
        m.add("worn", oriented(v, normal(px, pz), quads(10, 10), np.stack([(a + 0.5 + k) / 2, b + 0.5], -1)))
    return m.build({}, rays=0)


def wet(name):
    """Damp patches: the same stones as the lot, darker and shinier, with an outline that ran and soaked in."""
    m = Model(name)
    for i, ((x, z), size, ran, way) in enumerate(WET):
        rng = np.random.default_rng(40 + i)
        a = np.linspace(0, 2 * np.pi, 64, endpoint=False)
        r = 1 + sum(rng.uniform(0.05, 0.16) * np.sin(k * a + rng.uniform(0, 6.3)) / k**0.5 for k in (2, 3, 5, 8, 13))
        o = np.stack([np.sin(a), np.cos(a)], -1) * (size * r)[:, None]
        d = np.array([np.sin(np.radians(way)), np.cos(np.radians(way))])
        s = np.clip(o @ d / size, 0, None)
        o = o + d * (s**3 * ran)[:, None] - (o - (o @ d)[:, None] * d) * (0.55 * np.clip(s, 0, 1) ** 2)[:, None]
        v, f = fill(ccw(o))
        v = v + (x, z)
        m.add("caliche_wet", oriented(np.stack([v[:, 0], height(*v.T) + 0.004, v[:, 1]], -1), np.tile([0, 1.0, 0], (len(v), 1)), f, v / CALICHE))
    return m.build({}, rays=0)


def rock(name, size, corners, seed, split=True):
    """An angular lump of caliche: a random hull with its edges knocked off. size: metres."""
    rng = np.random.default_rng(seed)
    q = unit(rng.normal(size=(corners, 3))) * rng.uniform(0.80, 1.0, (corners, 1))
    q = q * np.array([1, rng.uniform(0.5, 0.75), rng.uniform(0.7, 0.95)]) * size / 2
    t = ConvexHull(q).simplices.copy()
    f = np.cross(q[t[:, 1]] - q[t[:, 0]], q[t[:, 2]] - q[t[:, 0]])
    bad = np.sum(f * q[t].mean(1), 1) < 0
    t[bad] = t[bad][:, ::-1]
    if split:  # every face in three, its middle pushed out a little
        c = q[t].mean(1) * rng.uniform(1.0, 1.06, (len(t), 1))
        k = len(q) + np.arange(len(t))
        t = np.concatenate([np.stack([t[:, 0], t[:, 1], k], -1), np.stack([t[:, 1], t[:, 2], k], -1), np.stack([t[:, 2], t[:, 0], k], -1)])
        q = np.concatenate([q, c])
    q[:, 1] -= q[:, 1].min() * 0.55  # sits a little way into the ground
    m = Model(name)
    m.add("rock", soft_normals(q, t, 32))
    return m.build({"rock": box_layout(0.25)}, rays=24, reach=0.05, ground=0.6)


# Loose stones: (size, corners). The game scatters the pebbles by the hundred; scene.py puts the rocks.
PEBBLES = [(0.012, 14), (0.019, 16), (0.027, 20)]
ROCKS = [(0.034, 22), (0.052, 30), (0.085, 46)]
