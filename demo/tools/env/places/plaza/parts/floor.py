"""The round of brick in front of the bandstand, the band of slabs about it, the old square and the streets."""

from parts.tools import *
from sizes import *

CENTRE, SPOKE, SPOKES = 0.56, 0.12, 8  # the stone in the middle; half the width of a spoke
INNER = (2.60, 2.85)  # a ring of stone between the bricks


def shade_at(x, z):
    """Broad stains and the path worn by dancers, as a factor on the baked shade."""
    a = spoiled(0.10, 2.6, 5)(np.stack([x, 0 * x, z], -1)) + spoiled(0.07, 0.9, 6)(np.stack([x, 0 * x, z], -1))
    return np.clip(0.90 + a, 0.55, 1)


def bricks(s):
    """Every brick is a face of its own, out of a cell of the picture picked at random: 16 across, 32 down, the last two with the chalk."""
    rng = np.random.default_rng(3)
    r0 = CENTRE + 0.02
    rings = int(round((RING - r0) / COURSE))
    course = (RING - r0) / rings
    for i in range(rings):
        a, b = r0 + i * course, r0 + (i + 1) * course
        mid = (a + b) / 2
        if INNER[0] < mid < INNER[1]:
            continue
        chalk = abs(mid - LINE) < course / 2
        parts = max(1, int(np.ceil(np.sqrt(13 / mid) / 1.4)))
        for k in range(SPOKES):
            gap = np.arcsin(SPOKE / mid) if mid < RING else 0
            from_, to = k * 2 * np.pi / SPOKES + gap, (k + 1) * 2 * np.pi / SPOKES - gap
            n = max(1, int(round((to - from_) * mid / 0.25)))
            cuts = np.linspace(from_, to, n + 1)
            half = (to - from_) / n * (0.5 if i % 2 else 0.0)  # every other ring begins with half a brick
            if half:
                cuts = np.r_[from_, cuts[:-1] + half, to]
            long = np.diff(cuts) * mid / 0.25
            for j in range(len(cuts) - 1):
                t = np.linspace(cuts[j], cuts[j + 1], parts + 1)
                col, row = rng.integers(16), (30 + (rng.random() < 0.72)) if chalk else rng.integers(30)
                u = (col + np.linspace(0, min(1, long[j]), parts + 1)) / 16
                v0, v1 = row / 32, (row + 1) / 32
                if rng.random() < 0.5:  # the other way round
                    u, v0, v1 = (2 * col + 1) / 16 - u, v1, v0
                p = np.stack([np.stack([r * np.sin(q), 0 * q, r * np.cos(q)], -1) for r, q in ((a, t[:-1]), (a, t[1:]), (b, t[1:]), (b, t[:-1]))], 1)
                uv = np.stack([np.stack([w, 0 * w + v], -1) for w, v in ((u[:-1], v0), (u[1:], v0), (u[1:], v1), (u[:-1], v1))], 1)
                shade = shade_at(p[..., 0], p[..., 2]) * rng.uniform(0.84, 1.0)
                clean = np.clip(1.02 - 0.30 * smooth(4.9, 6.6, mid) - 0.16 * smooth(1.0, 0.3, abs(mid - 2.7) * 3) + rng.uniform(-0.05, 0.05), 0, 1)
                s.add("pl_paving", p, (0, 1, 0), uv, np.stack([shade, 0 * shade + clean, 0 * shade], -1))


def stone(s, outline, rng, rim=0.006, drop=0.03, level=0.0, dark=1.0, seg=0.5):
    """One paving slab: a flat top and a worn rim that falls away into the joint. outline: corners seen from above, (x, z)."""
    o = ccw(np.asarray(outline, float))
    o = resample(o, seg) if seg else o
    c = offset(o, -rim)
    shift, angle = rng.uniform(0, 1, 2), rng.integers(4) * np.pi / 2
    spin = np.array([[np.cos(angle), -np.sin(angle)], [np.sin(angle), np.cos(angle)]])
    uv = lambda q: (q @ spin) / 2.0 + shift
    tone = dark * rng.uniform(0.74, 1.0)
    top, tri = fill(c)
    shade = shade_at(top[:, 0], top[:, 1]) * tone
    s.add("pl_slab", np.stack([top[:, 0], 0 * top[:, 0] + level, top[:, 1]], -1), (0, 1, 0), uv(top), np.stack([shade, 0 * shade + rng.uniform(0.72, 0.95), 0 * shade], -1), tri)
    m = len(o)
    q = np.arange(m)
    r = np.roll(q, -1)
    out = unit(np.stack([(np.roll(o, -1, 0) - o)[:, 1], -(np.roll(o, -1, 0) - o)[:, 0]], -1))
    p = np.stack([np.c_[c[q, 0], 0 * q + level, c[q, 1]], np.c_[c[r, 0], 0 * q + level, c[r, 1]], np.c_[o[r, 0], 0 * q + level - drop, o[r, 1]], np.c_[o[q, 0], 0 * q + level - drop, o[q, 1]]], 1)
    n = np.repeat(np.stack([out[:, 0], 0 * q + 0.9, out[:, 1]], -1)[:, None], 4, 1)
    s.add("pl_slab", p, n, np.stack([uv(c[q]), uv(c[r]), uv(o[r]), uv(o[q])], 1), (0.42 * tone, 0.6, 0))


def arc(r, a, b, n):
    t = np.linspace(a, b, n)
    return np.stack([r * np.sin(t), r * np.cos(t)], -1)


def stones(s):
    """Spokes, rings and the worn round stone in the middle."""
    rng = np.random.default_rng(8)
    flower = [arc(CENTRE - 0.004, 0, 2 * np.pi * (1 - 1 / 40), 40)]
    stone(s, flower[0], rng, seg=0)
    for k in range(SPOKES):
        a = k * 2 * np.pi / SPOKES
        x, z = np.array([np.cos(a), -np.sin(a)]), np.array([np.sin(a), np.cos(a)])
        for lo, hi in ((CENTRE + 0.008, INNER[0] - 0.008), (INNER[1] + 0.008, RING - 0.004)):
            cuts = np.linspace(lo, hi, int(round((hi - lo) / 0.52)) + 1)
            cuts[1:-1] += rng.uniform(-0.07, 0.07, len(cuts) - 2)
            for p, q in zip(cuts[:-1], cuts[1:]):
                w = SPOKE - 0.005
                stone(s, [z * (p + 0.004) - x * w, z * (q - 0.004) - x * w, z * (q - 0.004) + x * w, z * (p + 0.004) + x * w], rng, seg=0, dark=0.92)
    for (r0, r1), n in ((INNER, 32), ((RING + 0.006, BAND), 52)):
        cuts = np.linspace(0, 2 * np.pi, n + 1) + np.r_[0, rng.uniform(-0.02, 0.02, n - 1), 0]
        for p, q in zip(cuts[:-1], cuts[1:]):
            g = 0.005 / r1
            stone(s, np.concatenate([arc(r0 + 0.004, p + g, q - g, 3), arc(r1 - 0.004, q - g, p + g, 4)]), rng, seg=0, dark=0.95)


def field(s, material, x0, x1, z0, z1, step, size, y=0.0, hole=None, tone=1.0):
    """A flat piece of ground. hole: radius of the round that is cut out of it."""
    sx, sz = max(2, int(round((x1 - x0) / step)) + 1), max(2, int(round((z1 - z0) / step)) + 1)
    if hole:
        t = np.radians(np.arange(0, 360, 5.0))
        box_ = lambda q: 1 / np.maximum(np.where(np.sin(q) > 0, np.sin(q) / x1, np.sin(q) / x0), np.where(np.cos(q) > 0, np.cos(q) / z1, np.cos(q) / z0))
        corner = np.array([np.arctan2(x, z) % (2 * np.pi) for x in (x0, x1) for z in (z0, z1)])
        t = np.sort(np.r_[t, corner])
        k = np.array([0, 0.06, 0.16, 0.3, 0.45, 0.62, 0.8, 1.0])[:, None]
        r = hole * (1 - k) + box_(t)[None] * k
        p = np.stack([r * np.sin(t), 0 * r + y, r * np.cos(t)], -1)
        tri, p = quads(len(k), len(t), wrap_c=True), p.reshape(-1, 3)
    else:
        x, z = np.meshgrid(np.linspace(x0, x1, sx), np.linspace(z0, z1, sz))
        p, tri = np.stack([x, 0 * x + y, z], -1).reshape(-1, 3), quads(sz, sx)
    shade = shade_at(p[:, 0], p[:, 2]) * tone
    far = np.hypot(p[:, 0], p[:, 2])
    s.add(material, p, (0, 1, 0), p[:, [0, 2]] / size, np.stack([shade, np.clip(1.0 - 0.02 * (far - 7), 0.6, 1), 0 * shade], -1), tri)


def floor():
    s = Sheet("floor")
    bricks(s)
    stones(s)
    bed = arc(BAND + 0.1, 0, 2 * np.pi * (1 - 1 / 48), 48)  # what shows in the joints
    s.add("pl_flags", np.c_[bed[:, 0], np.full(48, -0.012), bed[:, 1]], (0, 1, 0), bed / 4, (0.35, 0.6, 0), fill(bed)[1])
    x0, x1, z0, z1 = SQUARE
    field(s, "pl_flags", x0, x1, z0, z1, 2.0, 4.0, hole=BAND - 0.02)
    X0, X1, Z0, Z1 = TOWN
    for a, b, c, d in ((X0, X1, z1, Z1), (X0, X1, Z0, z0), (X0, x0, z0, z1), (x1, X1, z0, z1)):
        field(s, "pl_cobbles", a, b, c, d, 2.2, 3.0, -0.02)
    field(s, "pl_cobbles", STREET[0] - 0.3, STREET[1] + 0.3, -84, Z0, 3.0, 3.0, -0.02)
    field(s, "pl_cobbles", -45, 60, -45, 45, 15.0, 3.0, -0.05)  # and under steps and house fronts, so that no gap shows the sky
    field(s, "pl_cobbles", ROSE[1] - 0.1, BLUE[0] + 0.1, Z1, 40, 2.1, 3.0, -0.02)  # the lane beside the arcade
    return s.save()


MODELS = {"floor": floor}
