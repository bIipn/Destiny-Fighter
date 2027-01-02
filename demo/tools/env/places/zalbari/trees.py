"""The walnut by the spring, the apricot trees of the terrace below, poplars, and dry grass."""

import numpy as np
from kit import LIGHT, Geo, card, curve, grid, join, lerp, tube, turn, unit

import parts
from parts import model

WALNUT, APRICOT, GRASS, POPLAR = (0, 0), (1, 0), (0, 1), (1, 1)
WIDE = {WALNUT: 0.95, APRICOT: 0.62, GRASS: 0.5, POPLAR: 0.55}


def tuft(kind, size, rng, bend=0.25):
    """One card of leaves, a little hollow, its middle at the origin."""
    u, v = kind[0] / 2, kind[1] / 2
    n = 1 if LIGHT or kind != GRASS else 2
    g = card(size, size, (u + 0.004, v + 0.004, u + 0.496, v + 0.496), nx=n, ny=n)
    p = g.p.copy()
    p[:, 2] -= bend * (p[:, 0] ** 2 + p[:, 1] ** 2) / size
    uv = g.uv if rng.random() < 0.5 else np.stack([2 * u + 0.5 - g.uv[:, 0], g.uv[:, 1]], -1)  # every other one the other way round
    return Geo(p, g.n, g.t, uv)


def grow(m, kind, p, d, L, r, level, levels, rng, out, row, spread=0.85, up=0.10, forks=4, sides=(7, 5)):
    """A branch, then its branches. Where leaves go is collected in `out`: (point, direction)."""
    pts = [np.asarray(p, float)]
    for k in range(5):
        d = unit(d + rng.normal(0, 0.13 + 0.03 * level, 3) + np.array([0, up * 0.35, 0]))
        pts.append(pts[-1] + d * L / 5)
    if level < 2:  # the thinnest are lost among the leaves
        m.add("zb_wood", tube(pts, np.linspace(r, r * 0.58, 6), sides[min(level, 3)], caps=False).mapped_box((0.0, (row + 0.1) / 8, 1.0, (row + 0.9) / 8)))
    if level >= levels:
        for k in range(5):
            out.append((lerp(pts[1], pts[5], k / 4 + rng.uniform(-0.05, 0.05)), d))
        return
    for k in range(forks):
        q = pts[min(5, 2 + k % 4)]
        side = unit(np.cross(d, rng.normal(0, 1, 3)))
        grow(m, kind, q, unit(d * (1 - spread * 0.55) + side * spread + np.array([0, up, 0])), L * rng.uniform(0.56, 0.72), r * 0.56, level + 1, levels, rng, out, row, spread, up, forks, sides)


def crown(m, kind, spots, rng, each=2, size=None, centre=None):
    """Leaves where the twigs are. Their light is that of a round crown: bright outside, dark within and below."""
    s = size or WIDE[kind]
    for p, d in spots:
        for _ in range(each):
            q = p + rng.normal(0, s * 0.24, 3)
            out = unit(q - centre) if centre is not None else d
            g = tuft(kind, s * rng.uniform(0.72, 1.25), rng).turned("z", rng.uniform(0, 360)).turned("x", rng.uniform(-75, 30)).turned("y", np.degrees(np.arctan2(out[0], out[2])) + rng.normal(0, 55)).at(*q)
            m.add("zb_leaves", g)


def finish(m, centre, radius, hold=200, dark=0.42):
    """The crown is shaded as a whole, and its leaves are free to move."""
    c, r = np.asarray(centre, float), np.asarray(radius, float)

    def shade(p, n, sh):
        q = (p - c) / r
        k = np.clip(np.linalg.norm(q, axis=1), 0, 1.15)
        return np.clip(dark + (1 - dark) * k**1.6 * (0.80 + 0.20 * q[:, 1]), 0.15, 1)

    m.build(parts.LAYOUTS, rays=12, reach=1.0, ground=0.4)
    v, leaves = m.mesh.verts, np.zeros(len(m.mesh.verts), bool)
    for name, first, count in m.mesh.subs:
        if name == "zb_leaves":
            leaves[np.unique(m.mesh.indices[first : first + count])] = True
    p = v["pos"][leaves].astype(float)
    s = shade(p, None, None)
    col = v["color"].copy()
    col[leaves, 0] = np.clip(s * 255, 0, 255)
    col[leaves, 1] = 255
    rng = np.random.default_rng(len(p))
    col[leaves, 3] = np.clip(hold + rng.normal(0, 12, len(p)), 120, 250)
    v["color"] = col
    n = unit((p - c) / r * 0.9 + np.array([0, 0.35, 0]))  # light falls on the crown, not on each leaf
    v["normal"][leaves] = unit(0.55 * n + 0.45 * v["normal"][leaves] * np.sign(np.sum(n * v["normal"][leaves], 1))[:, None])
    m.save(parts.OUT)


def walnut(name, seed=4):
    """An old walnut: a trunk two hands cannot reach round, a wide crown. Its foot is at the origin."""
    m, rng, out = model(name), np.random.default_rng(seed), []
    trunk = curve([(0, -0.6, 0), (0.05, 0.6, 0.02), (-0.06, 1.5, 0.05), (0.02, 2.3, 0.0)], 0.3, 4)
    m.add("zb_wood", tube(trunk, np.interp(trunk[:, 1], [-0.6, 0.0, 0.5, 2.3], [0.52, 0.36, 0.29, 0.25]), 14, caps=False).mapped_box((0.0, 0.51, 1.0, 0.61)))
    for a in np.arange(5) * 1.26 + 0.4:
        d = unit(np.array([np.sin(a) * 0.95, 0.75 + 0.25 * np.sin(a * 2), np.cos(a) * 0.95]))
        grow(m, WALNUT, trunk[-2] + d * 0.05, d, 2.2, 0.14, 0, 2, rng, out, 4, 0.8, 0.10, 4)
    c = np.array([0, 4.7, 0])
    crown(m, WALNUT, out, rng, 1 if LIGHT else 2, 1.0, c)
    finish(m, c, (4.4, 3.0, 4.4))


def apricot(name, seed):
    """An apricot tree of the terraces: short trunk, round crown about 4 m wide. Foot at the origin."""
    m, rng, out = model(name), np.random.default_rng(seed), []
    trunk = curve([(0, -0.3, 0), (0.06, 0.5, 0), (0.0, 1.1, 0.05)], 0.3, 4)
    m.add("zb_wood", tube(trunk, np.linspace(0.17, 0.12, len(trunk)), 9, caps=False).mapped_box((0.0, 0.76, 1.0, 0.86)))
    for a in np.arange(4) * 1.57 + rng.uniform(0, 1):
        d = unit(np.array([np.sin(a) * 0.9, 0.9, np.cos(a) * 0.9]))
        grow(m, APRICOT, trunk[-1], d, 1.35, 0.075, 0, 2, rng, out, 6, 0.85, 0.12, 3)
    c = np.array([0, 2.6, 0])
    crown(m, APRICOT, out, rng, 1 if LIGHT else 2, 0.86, c)
    finish(m, c, (2.1, 1.6, 2.1))


def poplar(name, seed=9):
    """A tall narrow poplar, 11 m."""
    m, rng, out = model(name), np.random.default_rng(seed), []
    m.add("zb_wood", tube([(0, -0.3, 0), (0.05, 3, 0), (0, 7, 0.05), (0, 10.5, 0)], [0.17, 0.13, 0.07, 0.02], 8, caps=False).mapped_box((0.0, 0.01, 1.0, 0.11)))
    for k in range(64):
        y = 1.2 + 9.4 * k / 64
        r = 0.95 * np.sin(np.pi * np.clip((y - 0.6) / 11.2, 0, 1)) ** 0.7
        a = k * 2.4
        out.append((np.array([np.sin(a) * r * 0.75, y, np.cos(a) * r * 0.75]), np.array([np.sin(a), 0.6, np.cos(a)])))
    c = np.array([0, 6.0, 0])
    crown(m, POPLAR, out, rng, 1 if LIGHT else 3, 1.15, c)
    finish(m, c, (1.2, 5.6, 1.2), dark=0.5)


def bush(name, seed=6):
    """A thorn bush, as they stand at the foot of every wall. 1.3 m wide, 1 m high."""
    m, rng, out = model(name), np.random.default_rng(seed), []
    for a in np.arange(13) * 2.4:
        r, y = 0.50 * np.sqrt(rng.random()), rng.uniform(0.15, 0.75)
        out.append((np.array([np.sin(a) * r, y, np.cos(a) * r]), np.array([np.sin(a), 0.5, np.cos(a)])))
    c = np.array([0, 0.3, 0])
    crown(m, APRICOT, out, rng, 2, 0.62, c)
    finish(m, c, (0.75, 0.75, 0.75), dark=0.35)


def grass(name, seed=5):
    """A clump of dry grass, half a metre across."""
    m, rng = model(name), np.random.default_rng(seed)
    for _ in range(9):
        a, r, h = rng.uniform(0, 6.28), 0.22 * np.sqrt(rng.random()), rng.uniform(0.28, 0.5)
        m.add("zb_leaves", tuft(GRASS, h, rng, 0.1).at(0, h / 2, 0).turned("x", rng.uniform(-16, 16)).turned("y", rng.uniform(0, 360)).at(r * np.sin(a), -0.02, r * np.cos(a)))
    m.build(parts.LAYOUTS, rays=10, reach=0.3, ground=0.7)
    v = m.mesh.verts
    y = v["pos"][:, 1]
    v["color"][:, 3] = np.clip(255 - 90 * np.clip(y / 0.4, 0, 1), 0, 255)
    v["color"][:, 0] = np.clip(255 * (0.45 + 0.55 * np.clip(y / 0.3, 0, 1)), 0, 255)
    v["normal"] = unit(v["normal"] * 0.3 + np.array([0, 1.0, 0]))
    m.save(parts.OUT)
