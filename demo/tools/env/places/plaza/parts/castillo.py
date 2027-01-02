"""The castle of fireworks: reeds and poles tied with string, thirteen metres high, hung with wheels, hoops and figures.

What burns is a model of its own, so that it can turn or go out: `castillo_wheel` and `castillo_small` spin, `castillo_fire_*` are the
figures drawn in points of light. +Z is the side toward the circle.
"""

from atlas import LIT, PAPER
from parts.tools import *
from shapes import BIRD, PIG
from sizes import *

LEVELS = np.array([0.12, 1.0, 1.9, 2.8, 3.7, 4.6, 5.5, 6.4, 7.3, 8.2, 9.1, 10.0, 10.8])
half = lambda y: lerp(0.66, 0.36, np.asarray(y) / 10.8)  # half the width of the tower at a height
PIG_AT, PIG_K = (-0.10, 6.05, 0.62), 2.9  # the money box in points of fire
FLOWER_AT, BIRDS_AT = (0.0, 8.15, 0.56), (0.0, 9.75, 0.50)
CROWN = 11.9


def reed(a, b, r=0.017, n=5):
    return rod(a, b, r, n)


def knot(p, r=0.05, h=0.07):
    return lathe([(r * 0.9, -h / 2), (r, -h * 0.3), (r, h * 0.3), (r * 0.9, h / 2)], 7).at(*p)


def hoop(r, c=(0, 0, 0), thick=0.011, n=28):
    a = np.arange(n) * 2 * np.pi / n
    return tube(np.stack([c[0] + r * np.cos(a), c[1] + r * np.sin(a), c[2] + 0 * a], -1), thick, 5, closed=True)


def along(points, step, closed=True):
    """Points every `step` metres along a line."""
    p = np.asarray(points, float)
    p = np.vstack([p, p[:1]]) if closed else p
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    t = np.linspace(0, d[-1], max(2, int(round(d[-1] / step)) + 1))
    t = t[:-1] if closed else t
    return np.stack([np.interp(t, d, p[:, k]) for k in range(p.shape[1])], -1)


def figure(outline, at, k):
    """An outline of shapes.py, turned the right way up, in metres."""
    q = np.asarray(outline, float) * k * (1, -1)
    return np.c_[q[:, 0] + at[0], q[:, 1] + at[1], np.full(len(q), at[2])]


def petals(at, r, n=8, step=0.085):
    """A flower: n petals and a ring in the middle."""
    a = np.linspace(0, 2 * np.pi, 60, endpoint=False)
    d = r * (0.66 + 0.34 * np.cos(n * a))
    return along(np.stack([at[0] + d * np.cos(a), at[1] + d * np.sin(a), 0 * a + at[2]], -1), step), along(np.stack([at[0] + 0.24 * r * np.cos(a), at[1] + 0.24 * r * np.sin(a), 0 * a + at[2]], -1), step)


def tower():
    m, rng = Model("castillo"), np.random.default_rng(8)
    corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    for sx, sz in corners:
        y = np.r_[0.0, LEVELS, 11.1]
        p = np.stack([sx * half(y) + rng.normal(0, 0.012, len(y)), y, sz * half(y) + rng.normal(0, 0.012, len(y))], -1)
        m.add("pl_reed", tube(p, np.linspace(0.050, 0.034, len(y)), 7))
    for i, y in enumerate(LEVELS):
        w = half(y)
        for k, (sx, sz) in enumerate(corners):
            tx, tz = corners[(k + 1) % 4]
            a, b = np.array([sx * w, y, sz * w]), np.array([tx * w, y, tz * w])
            out = unit(b - a) * 0.12
            m.add("pl_reed", reed(a - out + rng.normal(0, 0.01, 3), b + out + rng.normal(0, 0.01, 3), 0.019))
            props(m, "rope", knot(a, 0.056 - 0.0016 * i))
            if i + 1 < len(LEVELS):
                v = half(LEVELS[i + 1])
                c = np.array([tx * v, LEVELS[i + 1], tz * v])
                d, e = np.array([sx * v, LEVELS[i + 1], sz * v]), b
                m.add("pl_reed", reed(a, c, 0.0125), reed(e + rng.normal(0, 0.015, 3), d + rng.normal(0, 0.015, 3), 0.0125))
    m.add("pl_reed", tube([(0, 2.0, 0), (0.01, 7.0, 0.01), (0, 12.4, 0)], [0.045, 0.040, 0.028], 7))
    for y, long, z in ((4.62, 1.95, 0.42), (7.35, 1.35, 0.44)):  # arms to both sides
        for dz in (0.0, -2 * z * 0.86):
            m.add("pl_reed", reed((-long, y, z + dz), (long, y, z + dz), 0.026, 6))
        for s in (-1, 1):
            m.add("pl_reed", reed((s * long * 0.9, y, z), (s * half(y + 0.9), y + 0.9, half(y + 0.9)), 0.013), reed((s * long * 0.9, y, z), (s * long * 0.9, y, -z * 0.72), 0.014))
    m.add("pl_reed", reed((0, WHEEL[1], -0.2), (0, WHEEL[1], WHEEL[2] + 0.05), 0.028, 7), reed((-half(3.1) - 0.1, 3.02, 0.60), (half(3.1) + 0.1, 3.02, 0.60), 0.022))
    for x, y, z in SMALL:
        m.add("pl_reed", reed((x, y, z - 0.15), (x, y, z + 0.16), 0.02, 6))
    # frames of split reed that hold the figures
    for line in (figure(PIG, (PIG_AT[0], PIG_AT[1], PIG_AT[2] - 0.05), PIG_K),) + tuple(figure([(x * s, y) for x, y in BIRD], (BIRDS_AT[0] + s * -0.62, BIRDS_AT[1], BIRDS_AT[2] - 0.05), 1.55) for s in (1, -1)):
        m.add("pl_reed", tube(line, 0.010, 4, closed=True))
    for y in (5.75, 6.3):
        m.add("pl_reed", reed((-1.0, y, PIG_AT[2] - 0.07), (1.15, y, PIG_AT[2] - 0.07), 0.013))
    m.add("pl_reed", hoop(0.78, (FLOWER_AT[0], FLOWER_AT[1], FLOWER_AT[2] - 0.05)), hoop(0.24, (FLOWER_AT[0], FLOWER_AT[1], FLOWER_AT[2] - 0.05)))
    for a in range(0, 180, 45):
        q = turn("z", a) @ np.array([0.78, 0, 0])
        m.add("pl_reed", reed(np.add(FLOWER_AT, (0, 0, -0.06)) - q, np.add(FLOWER_AT, (0, 0, -0.06)) + q, 0.009, 4))
    # the crown, which flies away at the very end
    for r, y in ((0.55, CROWN), (0.40, CROWN + 0.38)):
        m.add("pl_reed", hoop(r, thick=0.013).turned("x", 90).at(0, y, 0))
    for a in np.radians(np.arange(0, 360, 45)):
        c, s = np.cos(a), np.sin(a)
        m.add("pl_reed", reed((0.55 * c, CROWN, 0.55 * s), (0.40 * c, CROWN + 0.38, 0.40 * s), 0.010, 4), reed((0.40 * c, CROWN + 0.38, 0.40 * s), (0, CROWN + 1.0, 0), 0.009, 4))
        props(m, "tubes", rod((0.55 * c, CROWN - 0.10, 0.55 * s), (0.55 * c, CROWN + 0.16, 0.55 * s), 0.026, 6))
    for k in range(26):  # bundles of rockets tied to the poles, and the fuse that runs up from one to the next
        y, (sx, sz) = rng.uniform(1.9, 10.5), corners[rng.integers(4)]
        p = np.array([sx * half(y), y, sz * half(y)]) + (sx * 0.06, 0, sz * 0.03)
        props(m, "tubes", rod(p, p + (0.02 * sx, rng.uniform(0.20, 0.34), 0), 0.024, 6))
    y = np.linspace(1.0, 11.8, 60)
    props(m, "rope", tube(np.stack([(half(y) + 0.03) * np.cos(y * 2.4), y, (half(y) + 0.03) * np.sin(y * 2.4)], -1), 0.007, 4))
    for sx, sz in corners:  # four ropes to stakes, and sandbags on the feet
        foot = np.array([sx * 4.6, 0.10, sz * 4.2])
        props(m, "rope", wire((sx * half(7.3), 7.3, sz * half(7.3)), foot, 0.18, 0.011, 4, 10))
        m.add("pl_reed", tube([foot + (sx * 0.10, -0.15, 0), foot + (sx * -0.04, 0.28, 0)], 0.028, 6))
        for k in range(3):
            g = box(0.50, 0.17, 0.30, 0.07, 2).bent(lambda p: p * (1, 1, 1) + np.c_[0 * p[:, 0], 0.03 * np.sin(p[:, 0] * 9 + k), 0.02 * np.sin(p[:, 0] * 14 + sx)])
            props(m, "sack", g.turned("y", 40 * k + 17 * sx).at(sx * (half(0) + 0.10) + 0.1 * (k - 1), 0.085 + 0.14 * (k == 2), sz * (half(0) + 0.05) + 0.12 * (1 - k)))
    finish(m, {"pl_reed": 0.8}, rays=20, reach=0.6, dust=weather(0.5, 0.5, 0, 0.6))
    joined(m, dressing()).save(PLAZA)


def dressing():
    """Paper on the arms and the hoops, so that the tower has colour before it burns."""
    s, rng = Sheet("paper"), np.random.default_rng(2)
    for y, long, z, kinds in ((4.60, 1.9, 0.43, (0, 3, 2)), (7.33, 1.3, 0.45, (1, 4, 3)), (2.72, 0.66, 0.60, (2, 0, 1))):
        n = int(2 * long / 0.27)
        for i in range(n):
            x = -long + (i + 0.5) * 2 * long / n
            u0, v0, u1, v1 = PAPER["fringe_%d" % kinds[i % 3]]
            w, h, d = 0.125, 0.26, rng.uniform(-0.03, 0.03)
            s.add("pl_paper", [[(x - w, y, z), (x + w, y, z), (x + w, y - h, z + d), (x - w, y - h, z + d)]], (0, 1.0, 0.4), [[(u0, v0), (u1, v0), (u1, v1), (u0, v1)]], (1, 0.95, 0), hold=[[0.9, 0.9, 0.2, 0.2]])
    for (x, y, z), r, c in ((FLOWER_AT, 0.80, 0), ((0, CROWN, 0), 0.57, 1)):
        a = np.linspace(0, 2 * np.pi, 33)
        for i in range(32):
            if i % 4 < 2:
                continue
            p = lambda t, k: (x + k * np.cos(t), y + k * np.sin(t), z - 0.05) if c == 0 else (k * np.cos(t), y + (k - r) * 2, k * np.sin(t))
            u0, v0, u1, v1 = PAPER["strip_%d" % ((i // 4) % 5)]
            s.add("pl_paper", [[p(a[i], r - 0.05), p(a[i + 1], r - 0.05), p(a[i + 1], r + 0.05), p(a[i], r + 0.05)]], (0, 0.8, 0.6), [[(u0, v0), (u1, v0), (u1, v1), (u0, v1)]], (1, 0.95, 0))
    return s


def wheel(name, r, drivers, seed, colours):
    """A wheel of reed, and the same wheel burning: rockets at its rim, each with its trail. It turns about its own middle."""
    m, rng = Model(name), np.random.default_rng(seed)
    m.add("pl_reed", hoop(r, n=36), hoop(r * 0.62, n=24), hoop(0.07, n=10))
    for k in range(drivers):
        q = turn("z", 360 / drivers * k)
        m.add("pl_reed", reed((0, 0, 0), q @ np.array([r, 0, 0]), 0.012))
        props(m, "tubes", rod(q @ np.array([r, -0.13, 0.02]), q @ np.array([r, 0.13, 0.02]), 0.026, 6))
    m.build({"pl_reed": box_layout(0.8)}, rays=0).save(PLAZA)
    s = Sheet(name + "_fire")
    for k in range(drivers):
        u0, v0, u1, v1 = LIT["comet"]
        base = 2 * np.pi / drivers * k
        for z, wide, long in ((0.045, 0.055, 1.9 * np.pi / drivers), (0.050, 0.022, 1.2 * np.pi / drivers)):
            a = np.linspace(0, 1, 12)
            ring_ = r + 0.10 * a**1.5 * (1 if wide > 0.03 else 2.0)
            w = wide * (1 - a) ** 0.7 + 0.002
            p = lambda q: np.stack([q * np.cos(base - a * long), q * np.sin(base - a * long), 0 * a + z], -1)
            i, o = p(ring_ - w), p(ring_ + w)
            u = lerp(u0, u1, a)
            s.add("pl_fire", np.stack([i[:-1], i[1:], o[1:], o[:-1]], 1), (0, 0, 1), np.stack([np.stack([u[:-1], 0 * u[1:] + v0], -1), np.stack([u[1:], 0 * u[1:] + v0], -1), np.stack([u[1:], 0 * u[1:] + v1], -1), np.stack([u[:-1], 0 * u[1:] + v1], -1)], 1))
        for j in range(9):  # sparks flung off the rim
            a = base - rng.uniform(0.05, 0.9) * 2 * np.pi / drivers
            f, l = rng.uniform(0.10, 0.45), rng.uniform(0.05, 0.16)
            c = np.array([np.cos(a), np.sin(a), 0]) * (r + f * 0.5) + np.array([np.sin(a), -np.cos(a), 0]) * f
            d = unit(np.array([np.sin(a), -np.cos(a), 0]) + np.array([np.cos(a), np.sin(a), 0]) * 0.5)
            e = np.array([-d[1], d[0], 0]) * 0.006
            u = lerp(u0, u1, rng.uniform(0.15, 0.6))
            s.add("pl_fire", [[c - e, c + d * l, c + d * l, c + e]], (0, 0, 1), [[(u, v0), (u, v0), (u, v1), (u, v1)]])
        p = np.array([r * np.cos(base), r * np.sin(base), 0.03])
        points(s, [p], 0.075, colours[k % len(colours)], rng, "pl_fire")
    points(s, [(0, 0, 0.05)], 0.05, colours[0], rng, "pl_fire")
    s.save()


DROP = lathe([(0.0, -0.5), (0.42, 0.0), (0.0, 1.0)], 5).turned("z", 180)


def points(s, where, size, colour, rng, material="pl_lit"):
    """Small burning lances, seen from a distance: drops of light."""
    u0, v0, u1, v1 = LIT[colour]
    for p in where:
        k = size * rng.uniform(0.75, 1.2)
        s.add(material, DROP.p * k + p, DROP.n, ((u0 + u1) / 2, (v0 + v1) / 2), (1, 1, 0), DROP.t)


def fires():
    rng = np.random.default_rng(6)
    s = Sheet("castillo_fire_pig")
    points(s, along(figure(PIG, PIG_AT, PIG_K), 0.095), 0.060, "pink", rng)
    side = np.add(PIG_AT, (0.0, -0.04, 0.0))
    points(s, petals(side, 0.24, 6, 0.075)[0], 0.050, "green", rng)
    points(s, [np.add(PIG_AT, (0.285 * PIG_K - 0.06, 0.115 * PIG_K, 0))], 0.065, "tube", rng)
    points(s, along(np.add(PIG_AT, [(-0.24, 0.17 * PIG_K + 0.02, 0.0), (0.04, 0.19 * PIG_K + 0.02, 0.0)]), 0.07, False), 0.055, "gold", rng)
    a = np.linspace(0, 2 * np.pi, 12, endpoint=False)  # and the coin that goes into it
    points(s, np.stack([PIG_AT[0] - 0.10 + 0.15 * np.cos(a), PIG_AT[1] + 0.95 + 0.15 * np.sin(a), 0 * a + PIG_AT[2]], -1), 0.055, "gold", rng)
    s.save()
    s = Sheet("castillo_fire_flower")
    out_, mid = petals(FLOWER_AT, 0.76)
    points(s, out_, 0.060, "bulb", rng)
    points(s, mid, 0.060, "green", rng)
    for k in (1, -1):
        points(s, along(figure([(x * k, y) for x, y in BIRD], (BIRDS_AT[0] - k * 0.62, BIRDS_AT[1], BIRDS_AT[2]), 1.55), 0.085), 0.055, "blue" if k > 0 else "bulb", rng)
    s.save()


MODELS = {"castillo": tower, "castillo_paper": dressing, "castillo_fire": fires, "castillo_wheel": lambda: wheel("castillo_wheel", 0.86, 6, 4, ("bulb", "gold")), "castillo_small": lambda: wheel("castillo_small", 0.50, 4, 9, ("green", "bulb"))}
