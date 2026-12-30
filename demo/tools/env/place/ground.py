"""The lot: pale caliche packed flat by trucks, softer and rutted toward the edges, then open desert.

height(x, z) is the one truth about how high the ground is; scene.py uses it to stand things on it.
"""

from kit import *
from place import icehouse

SIZE = 20.0  # the lot mesh runs from -20 to 20 m
RUTS = [
    ((-26, 9), (2, 24), 1.62),
    ((-24, -13), (12, -25), 1.70),
    ((25, -8), (13, -27), 1.66),
    ((-9, 26), (-27, -2), 1.60),
]  # tyre tracks: from, to, distance between wheels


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


def height(x, z):
    x, z = np.asarray(x, float), np.asarray(z, float)
    r = np.hypot(x, z)
    out = smooth(4.8, 9.0, r)  # the fight circle stays flat
    y = 0.003 * noise(x, z, 0.9, 5) * (1 - out) + out * (0.020 * noise(x, z, 5.0, 1) + 0.008 * noise(x, z, 1.1, 2))
    for (ax, az), (bx, bz), gauge in RUTS:  # old wheel tracks across the soft edges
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
    berm = np.exp(-(((r - 18.6 - 0.8 * noise(x, z, 7, 11)) / 0.9) ** 2))
    y = y + 0.13 * berm * np.clip(0.55 + noise(x, z, 6, 12), 0, 1)  # what the grader pushed aside
    a = np.radians(icehouse.SPOT[0])  # level ground under the icehouse and in front of its doors
    front, side = icehouse.SPOT[1] - (x * np.sin(a) + z * np.cos(a)), np.abs(z * np.sin(a) - x * np.cos(a))
    yard = smooth(3.6, 1.6, front) * smooth(icehouse.W / 2 + 2.2, icehouse.W / 2 + 0.7, side)
    y = y * (1 - yard) - 0.02 * yard
    return y - 0.05 * smooth(19.2, 20.0, np.maximum(np.abs(x), np.abs(z)))


def build(name):
    m = Model(name)
    n = 180
    u = np.linspace(-1, 1, n + 1)
    g = SIZE * (0.34 * u + 0.66 * u**3)
    fn = lambda a, b: np.stack([a, height(a, b), b], -1)
    lot = grid(fn, g, g, (0, 1, 0))
    size = 2.5
    lot.uv = lot.p[:, [0, 2]] / size
    m.add("caliche", lot)
    return m.build({}, rays=0, dust=None)


def desert(name):
    """Flat land out to 600 m with a low roll to it. A square hole in the middle leaves room for the lot."""
    m = Model(name)
    e = SIZE - 0.35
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
        p = r * lerp(sq, c, f)
        P.append(p)
    P = np.array(P)
    x, z = P[..., 0], P[..., 1]
    far = np.hypot(x, z)
    y = height(x, z) * (far < 24) - 0.03 + smooth(30, 120, far) * 0.55 * noise(x, z, 60, 21)
    p = np.stack([x, y, z], -1).reshape(-1, 3)
    g = oriented(p, np.tile([0, 1.0, 0], (len(p), 1)), quads(len(rings), 4 * k, False, True))
    g = soft_normals(g.p, g.t, 80)
    g.uv = g.p[:, [0, 2]] / 3.0
    m.add("dirt", g)
    return m.build({}, rays=0)


def rock(name, i):
    """An angular lump of caliche: a random hull with its edges knocked off."""
    from scipy.spatial import ConvexHull

    rng = np.random.default_rng(100 + i)
    size = [0.012, 0.018, 0.026, 0.034, 0.045, 0.060, 0.022][i % 7]
    k = [16, 20, 26, 34, 42, 52, 24][i % 7]
    q = unit(rng.normal(size=(k, 3))) * rng.uniform(0.80, 1.0, (k, 1)) * np.array([1, rng.uniform(0.5, 0.75), rng.uniform(0.7, 0.95)]) * size / 2
    hull = ConvexHull(q)
    t = hull.simplices.copy()
    f = np.cross(q[t[:, 1]] - q[t[:, 0]], q[t[:, 2]] - q[t[:, 0]])
    bad = np.sum(f * q[t].mean(1), 1) < 0
    t[bad] = t[bad][:, ::-1]
    c = q[t].mean(1)
    tris = []
    P = [q]  # split every face once and push the middle out a little: 60 to 200 triangles
    for j, (a, b, d) in enumerate(t):
        m_ = len(q) + j
        tris += [(a, b, m_), (b, d, m_), (d, a, m_)]
    P = np.concatenate([q, c * rng.uniform(1.0, 1.06, (len(c), 1))])
    P[:, 1] -= P[:, 1].min() * 0.55
    m = Model(name)
    m.add("rock", soft_normals(P, np.array(tris), 32))
    return m.build({"rock": box_layout(0.25)}, rays=24, reach=0.05, ground=0.6)
