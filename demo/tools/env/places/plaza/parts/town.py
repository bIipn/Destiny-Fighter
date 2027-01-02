"""The houses round the square, the street that runs down to the brickworks, the kilns at its end and the hills behind them.

A house is made in front of z = 0, looking toward +Z, and then turned to where it stands.
"""

from atlas import LIT, SIGNS
from parts.arcade import bill, frame, jar, railing
from parts.plants import Leaves, grow
from parts.tools import *
from sizes import *

LAYOUT = {k: 4.0 for k in ("pl_ochre", "pl_rose", "pl_blue", "pl_white")} | {"pl_cut": 2.0, "pl_wood": 2.0, "pl_green": 1.6, "pl_brickwall": 3.0}


class Turned:
    """A model that turns and moves everything that is added to it."""

    def __init__(self, model, x, z, yaw, y=0.0):
        self.model, self.x, self.z, self.yaw, self.y = model, x, z, yaw, y

    def add(self, material, *geos, **options):
        self.model.add(material, *[g.turned("y", self.yaw).at(self.x, self.y, self.z) for g in geos], **options)


def plain_door(m, x, w, h, cell, seed, step_=0.16):
    """A wooden door in two leaves, its panels, a step of stone."""
    rng = np.random.default_rng(seed)
    m.add(cell, box(w, h, 0.05, 0).at(x, step_ + h / 2, -0.17))
    for s in (-1, 1):
        for y0, y1 in ((0.12, 0.72), (0.84, 1.50), (1.62, h - 0.12)):
            m.add(cell, raised(w / 2 - 0.16, y1 - y0).at(x + s * w / 4, step_ + (y0 + y1) / 2, -0.145))
    m.add("pl_cut", box(w + 0.5, step_, 0.44, 0.02, 1).at(x + rng.normal(0, 0.03), step_ / 2, 0.10))


def grille(m, x, y, w, h, z=0.09):
    """The iron in front of every window in such a town."""
    iron = [bar((x - w / 2 + w * i / 6, y - 0.05, z), (x - w / 2 + w * i / 6, y + h + 0.03, z), 0.016) for i in range(7)]
    iron += [bar((x - w / 2 - 0.03, y + h * k, z), (x + w / 2 + 0.03, y + h * k, z), 0.022, 0.008) for k in (0.05, 0.36, 0.67, 0.96)]
    iron += [bar((x + s * w / 2, y + h * k, -0.02), (x + s * w / 2, y + h * k, z), 0.014) for s in (-1, 1) for k in (0.05, 0.96)]
    props(m, "black", *iron)


def house(m, x0, x1, h, wall, seed, parts, top="cap", dado="rust", lamp=None):
    """parts: what is in the wall from left to right, each (kind, where 0 to 1, light): d door, w window with a grille, u window upstairs, g gate.
    light: a letter of the lit windows, or "" for a dark one."""
    L, holes = x1 - x0, []
    for kind, at, light in parts:
        x = x0 + L * at
        w, y, hh = {"d": (1.12, 0.16, 2.3), "w": (1.02, 0.72, 1.75), "u": (0.98, 3.55, 1.9), "g": (2.3, 0.10, 2.75)}[kind]
        holes.append(rect(w, hh, 0, 1, x, y + hh / 2))
        if kind == "d" or kind == "g":
            plain_door(m, x, w, hh, "pl_wood" if (seed + len(holes)) % 2 else "pl_green", seed, y)
            frame(m, x, y, w, hh, 0.0, 0.13, 0.035, False)
        else:
            m.add("pl_room" if light else "pl_wood", card(w, hh, LIT["window_" + (light or "a")]).at(x, y + hh / 2, -0.20))
            for s in (-1, 1):
                m.add("pl_wood", box(0.03, hh, 0.2, 0).at(x + s * (w / 2 + 0.012), y + hh / 2, -0.10))
            if kind == "w":
                grille(m, x, y, w, hh)
            else:
                railing(m, x - w / 2 - 0.12, x + w / 2 + 0.12, y, 0.02, 0.30, 0.92)
                m.add("pl_cut", box(w + 0.36, 0.09, 0.44, 0.015, 1).at(x, y - 0.045, 0.16))
            frame(m, x, y, w, hh, 0.0, 0.11, 0.03, kind == "w")
    g = plate([(x0, 0), (x1, 0), (x1, h), (x0, h)], 0.4, 0.015, holes=holes, extra=lattice(x0 + 0.4, x1 - 0.4, 0.95, h - 0.8, 1.1), back=False).at(0, 0, -0.2)
    m.add(wall, warped(g, 0.02, 2.6, seed))
    edges = sorted([x0] + [x0 + L * at + s * (1.38 if kind == "g" else 0.70) for kind, at, _ in parts if kind in "dg" for s in (-1, 1)] + [x1])
    for a, b in zip(edges[::2], edges[1::2]):
        if dado and b - a > 0.2:  # painted darker where shoes and rain reach; windows begin above it
            props(m, dado, box(b - a, 0.62, 0.02, 0.004).at((a + b) / 2, 0.31, 0.012), size=1.3)
    if top == "tiles":  # an eave of old tiles on rafters
        n = int(L / 0.9)
        v = np.array([(0, h + 0.30, -0.4), (0, h - 0.02, 0.62)])
        q = np.stack([np.stack([np.linspace(x0 - 0.1, x1 + 0.1, 3), np.full(3, y), np.full(3, z)], -1) for _, y, z in v])
        uv = np.stack([np.broadcast_to(np.linspace(0, (L + 0.2) / 3, 3), (2, 3)), np.broadcast_to(np.array([[0.0], [0.36]]), (2, 3))], -1)
        m.add("pl_tiles", oriented(q.reshape(-1, 3), np.tile([0, 0.95, 0.3], (6, 1)), quads(2, 3), uv.reshape(-1, 2)))
        k = int((L + 0.2) / 0.2)
        ends = [lathe([(0.085, 0), (0.08, 0.05), (0.0, 0.05)], 8, arc=180).turned("x", 90).at(x0 - 0.02 + (i + 0.5) * 0.2, h - 0.045, 0.60) for i in range(k)]
        props(m, "clay", *ends, size=0.4)
        m.add("pl_wood", *[box(0.09, 0.11, 0.66, 0).turned("x", 17).at(x0 + (i + 0.5) * L / n, h - 0.02, 0.26) for i in range(n)])
    else:
        m.add("pl_cut", ledge(BAND_, x0, x1, h - 0.30, 0.0), box(L + 0.06, 0.08, 0.50, 0.02, 1).at((x0 + x1) / 2, h + 0.03, -0.2))
        props(m, "clay", *[tube([(x, h - 0.44, -0.1), (x, h - 0.47, 0.34)], 0.055, 7, caps=False) for x in (x0 + L * 0.27, x0 + L * 0.77)])
    if lamp is not None:  # a lantern on a bent iron
        x = x0 + L * lamp
        props(m, "black", tube(curve([(x, 2.75, 0.0), (x, 3.0, 0.1), (x, 3.0, 0.36), (x, 2.9, 0.40)], 0.06, 3), 0.012, 5), lathe([(0.11, 0.0), (0.10, 0.02), (0.03, 0.09), (0.0, 0.10)], 8).at(x, 2.80, 0.40))
        u0, v0, u1, v1 = LIT["bulb"]
        m.add("pl_lit", lathe([(0.0, -0.05), (0.042, -0.02), (0.035, 0.03), (0.0, 0.05)], 6).mapped_flat((u0 + u1) / 2, (v0 + v1) / 2).at(x, 2.76, 0.40))


def town():
    m, L = Model("town"), Leaves(21)
    south = Turned(m, 0, ROW, 0)  # behind the laurels; x runs as in the world
    house(south, -23.0, -15.6, 4.3, "pl_white", 1, (("w", 0.16, "c"), ("d", 0.42, ""), ("w", 0.74, "a")), lamp=0.57)
    house(south, -15.6, -8.7, 4.9, "pl_rose", 2, (("g", 0.28, ""), ("w", 0.74, "b")), dado="rust")
    house(south, -8.7, STREET[0], 4.1, "pl_ochre", 3, (("w", 0.20, "b"), ("d", 0.52, ""), ("w", 0.83, "")), "tiles", "box_blue", 0.66)
    house(south, STREET[1], 10.6, 4.2, "pl_white", 4, (("d", 0.20, ""), ("w", 0.50, "a"), ("w", 0.80, "c")), "tiles", "rust", 0.34)
    house(south, 10.6, 17.6, 6.3, "pl_blue", 5, (("w", 0.18, "d"), ("d", 0.48, ""), ("w", 0.80, ""), ("u", 0.18, "b"), ("u", 0.48, ""), ("u", 0.80, "a")), lamp=0.63)
    house(south, 17.6, 29.0, 4.4, "pl_ochre", 6, (("g", 0.18, ""), ("w", 0.45, "a"), ("d", 0.66, ""), ("w", 0.86, "b")), dado="rust", lamp=0.55)
    for x, name, t in ((-16.4, "fiestas", 2), (-4.9, "cine", -1.5), (-9.6, "box", 1), (11.6, "fiestas", -2), (16.6, "box", 1.5), (18.3, "agua", 0)):
        bill(south, name, x, 1.72, 0.5 if name != "agua" else 0.9, 0.02, t)
    west = Turned(m, TOWN[0], 0, 90)  # behind the bandstand; x runs toward -z
    house(west, -13.7, -5.2, 4.7, "pl_ochre", 7, (("w", 0.16, "a"), ("d", 0.40, ""), ("w", 0.62, "c"), ("w", 0.85, "")), dado="rust", lamp=0.28)
    house(west, -5.2, 3.4, 6.5, "pl_white", 8, (("w", 0.16, ""), ("g", 0.5, ""), ("w", 0.84, "b"), ("u", 0.16, "c"), ("u", 0.5, "a"), ("u", 0.84, "")), dado="stool_blue", lamp=0.33)
    house(west, 3.4, 10.4, 4.2, "pl_blue", 9, (("w", 0.22, "b"), ("d", 0.52, ""), ("w", 0.80, "a")), "tiles", "rust", 0.66)
    house(west, 10.4, 16.6, 4.9, "pl_rose", 10, (("g", 0.35, ""), ("w", 0.80, "d")), dado="rust")
    north = Turned(m, 0, ARCADE, 180)  # the arcade's neighbours; x runs against the world's
    house(north, -29.0, -BLUE[1], 4.9, "pl_rose", 11, (("w", 0.14, "a"), ("d", 0.36, ""), ("w", 0.58, "b"), ("g", 0.82, "")), dado="rust", lamp=0.47)
    house(north, -OCHRE[0], 23.0, 4.4, "pl_brickwall", 12, (("d", 0.25, ""), ("w", 0.65, "c")), dado=None, lamp=0.42)
    bill(north, "horario", -22.6, 1.7, 0.42, 0.02, 1)
    bill(north, "rifa", 16.6, 1.72, 0.42, 0.02, -2)
    bill(north, "hielo", 21.9, 1.55, 0.8, 0.02)
    for x, z, yaw, a, b, h, wall, s in ((34.5, 0, -90, -17, -8.6, 4.6, "pl_white", 13), (34.5, 0, -90, 11.2, 14.6, 4.6, "pl_ochre", 14)):  # beside the church, set back
        house(Turned(m, x, z, yaw), a, b, h, wall, s, (("w", 0.25, "a"), ("d", 0.6, "")) if b - a > 5 else (("d", 0.5, ""),), dado="rust", lamp=0.42)
    mural(Turned(m, TOWN[0], 0, 90))
    street(m, L)
    for i in range(16):  # bougainvillea over a garden wall
        q = np.random.default_rng(300 + i)
        L.bush(("bougain_a", "bougain_b", "hedge"), (-15.7 + q.normal(0, 0.7), 4.6 + q.normal(0, 0.4), ROW - 0.1 + q.normal(0, 0.15)), (0.55, 0.42, 0.40), 7, 0.75, low=0.4)
    finish(m, LAYOUT, rays=24, reach=1.4, ground=0.45, dust=weather(0.5, 0.6))
    grow(m, L).save(PLAZA)


def mural(m):
    """The brickmakers' own picture on the wall across from the bandstand."""
    bill(m, "mural", 4.6, 2.9, 1.9, 0.03)


def street(m, L):
    """It runs down toward the brickworks: low houses, a lamp here and there, the last of them not plastered yet."""
    left, right = Turned(m, STREET[0], ROW, 90), Turned(m, STREET[1], ROW, -90)  # on the left x runs away from the square, on the right toward it
    house(left, 0.0, 8.5, 4.1, "pl_ochre", 20, (("w", 0.18, "a"), ("d", 0.44, ""), ("w", 0.74, "b")), "tiles", "box_blue", 0.30)
    house(left, 8.5, 16.5, 5.0, "pl_blue", 21, (("g", 0.3, ""), ("w", 0.72, "c")), dado="rust", lamp=0.52)
    house(left, 16.5, 25.0, 3.9, "pl_white", 22, (("w", 0.2, "b"), ("d", 0.5, ""), ("w", 0.8, "a")), "tiles", "rust", 0.35)
    house(left, 25.0, 34.0, 4.4, "pl_brickwall", 23, (("g", 0.4, ""), ("w", 0.8, "b")), dado=None, lamp=0.62)
    house(right, -8.0, 0.0, 4.2, "pl_white", 24, (("w", 0.2, "b"), ("d", 0.5, ""), ("w", 0.8, "a")), "tiles", "rust", 0.64)
    house(right, -17.0, -8.0, 4.5, "pl_rose", 25, (("w", 0.16, "a"), ("g", 0.5, ""), ("w", 0.84, "c")), dado="rust", lamp=0.33)
    house(right, -25.5, -17.0, 5.4, "pl_ochre", 26, (("w", 0.2, ""), ("d", 0.5, ""), ("w", 0.8, "d")), dado="rust", lamp=0.66)
    house(right, -34.0, -25.5, 3.8, "pl_brickwall", 27, (("d", 0.3, ""), ("w", 0.7, "a")), dado=None)
    for s, x in ((1, STREET[0]), (-1, STREET[1])):  # a narrow walk along both sides
        m.add("pl_cut", box(0.62, 0.15, 34.0, 0.03, 1).at(x + s * 0.30, 0.055, ROW - 17))
    for i in range(10):
        q = np.random.default_rng(340 + i)
        L.bush(("bougain_a", "bougain_b"), (STREET[0] + 0.15 + q.normal(0, 0.15), 4.3 + q.normal(0, 0.35), ROW - 9.0 + q.normal(0, 0.7)), (0.4, 0.4, 0.5), 7, 0.72, low=0.4)


# ---------------------------------------------------------------- the brickworks
SLOPE = lambda z: np.clip((-np.asarray(z, float) - 56) / 60, 0, 1) ** 1.3 * 6.0  # the ground rises behind the last houses
KILNS = ((-7.5, -72, 5.2, 6.4, 0), (1.6, -78, 6.0, 7.2, 1), (11.5, -74, 5.0, 5.8, 2), (-17.0, -84, 5.6, 6.6, 3), (21.0, -88, 5.6, 6.8, 4))  # x, z, width, height, number: 1 is burning


def kiln(m, x, z, w, h, k):
    """A stack of raw bricks as big as a house, daubed with mud, that is fired from below for two nights and then taken apart and sold."""
    y = float(SLOPE(z)) - 0.15
    burning, rng = k in (1, 3), np.random.default_rng(500 + k)
    for i, (a, b, s) in enumerate(((0, 0.42, 1.0), (0.42, 0.78, 0.955), (0.78, 1.0, 0.90))):  # it leans inward in steps
        m.add("pl_brickwall", warped(box(w * s, h * (b - a), w * 0.9 * s, 0.06, 1), 0.05, 1.5, 510 + k * 5 + i).at(x, y + h * (a + b) / 2, z))
    top = y + h
    for i in range(15):  # broken top courses
        a = rng.uniform(-0.43, 0.43, 2)
        m.add("pl_brickwall", box(rng.uniform(0.3, 1.0), rng.uniform(0.08, 0.34), rng.uniform(0.25, 0.6), 0).turned("y", rng.uniform(-8, 8)).at(x + a[0] * w, top + 0.05, z + a[1] * w * 0.9))
    for s in (-0.30, 0.0, 0.30):  # the mouths, where the fire is fed
        g = arch(0.78, 1.25, 5)
        m.add("pl_room" if burning else "pl_wood", fill_card(g, LIT["fire"]).at(x + s * w, y + 0.1, z + w * 0.45 + 0.03))
        rim = ring(0.78, 1.25, 0.20)
        m.add("pl_brickwall", plate(rim, 0.16, 0, back=False).at(x + s * w, y + 0.1, z + w * 0.45 + 0.04))
    if burning:  # light in the joints, more toward the bottom
        m.add("pl_fire", card(w * 0.86, h * 0.34, LIT["ember"]).at(x, y + h * 0.27, z + w * 0.45 + 0.05))


def fill_card(outline, cell):
    """A flat shape that shows one cell of the picture."""
    o = np.asarray(outline, float)
    v, f = fill(ccw(o))
    return oriented(np.c_[v, 0 * v[:, 0]], np.tile([0, 0, 1.0], (len(v), 1)), f).mapped_box(cell)


def kilns():
    m, rng = Model("kilns"), np.random.default_rng(31)
    zs = np.r_[np.linspace(-50.5, -70, 6), np.linspace(-80, -150, 8)]
    m.add("pl_earth", grid(lambda u, v: np.stack([u, SLOPE(v) + 0.25 * np.sin(u * 0.31 + v * 0.17) * np.clip((-v - 52) / 20, 0, 1) - 0.03, v], -1), np.linspace(-60, 60, 25), zs, out=(0, 1, 0)))
    for q in KILNS:
        kiln(m, *q)
    for row_ in range(9):  # raw bricks set out to dry, in rows one can walk between
        for side_ in (-1, 1):
            z, x = -53.5 - row_ * 1.5, side_ * (5.4 + row_ * 0.25) + 0.6
            m.add("pl_brickwall", box(6.5 + rng.uniform(-0.5, 0.5), 0.55 + 0.25 * (row_ % 3), 0.28, 0).at(x + side_ * 1.6, float(SLOPE(z)) + 0.3, z))
    for x, z in ((-3.6, -60.5), (5.2, -62.5)):  # a roof of tin on posts, where the clay is mixed
        y = float(SLOPE(z))
        props(m, "tin", box(4.6, 0.05, 3.4, 0).turned("x", 8).at(x, y + 2.7, z), size=1.2)
        m.add("pl_wood", *[box(0.11, 2.7, 0.11, 0).at(x + a, y + 1.3, z + b) for a in (-2.1, 2.1) for b in (-1.5, 1.5)])
        u0, v0, u1, v1 = LIT["bulb"]
        m.add("pl_lit", lathe([(0.0, -0.09), (0.07, -0.03), (0.05, 0.05), (0.0, 0.07)], 6).mapped_flat((u0 + u1) / 2, (v0 + v1) / 2).at(x, y + 2.35, z))
    wood_ = [rod((x0, 0.12 + 0.2 * j, -66.5 + 0.1 * i), (x0 + 2.4, 0.12 + 0.2 * j, -66.4 + 0.1 * i), 0.10, 5) for x0 in (-2.0, 9.0) for j in range(5) for i in range(1)]
    m.add("pl_reed", *[g.at(0, float(SLOPE(-66)), 0) for g in wood_])
    x, z = 15.0, -170.0  # a wall round new houses for other people, up on the hill
    for a in range(5):
        m.add("pl_white", box(11.8, 2.6, 0.25, 0).at(x - 20 + a * 12, 14.6 + 0.5 * a, z))
    u0, v0, u1, v1 = SIGNS["pronto"]
    m.add("pl_signs", card(13.0, 2.2, (u0, v0, u1, v1)).at(x - 2, 17.1, z + 0.3))
    finish(m, LAYOUT | {"pl_earth": 6.0, "pl_reed": 0.8}, rays=16, reach=2.5, ground=0.4, dust=weather(0.2, 1.5)).save(PLAZA)


def hills():
    """Three ridges beyond the street, each paler than the one before, and the lamps of farms on them. The square hides all the rest."""
    s, rng = Sheet("hills"), np.random.default_rng(41)
    for r, high, seed, shade in ((210.0, 15.0, 1, 0.75), (520.0, 58.0, 2, 0.9), (1300.0, 190.0, 3, 1.0)):
        a = np.radians(np.linspace(112, 250, 90))
        q = np.random.default_rng(seed)
        y = sum(q.uniform(0.5, 1) / k * np.sin(k * a * 3.1 + q.uniform(0, 7)) for k in (1, 2, 3, 5, 8, 13, 21))
        y = high * (0.72 + 0.24 * y)
        rows_ = [(r * 0.72, -2.0 * np.ones_like(a)), (r * 0.86, y * 0.45 + high * 0.05 * np.sin(a * 60)), (r, y)]
        p = np.stack([np.stack([d * np.sin(a), h, d * np.cos(a)], -1) for d, h in rows_])
        n_ = np.broadcast_to(unit(np.stack([-np.sin(a), 0 * a + 0.9, -np.cos(a)], -1)), p.shape)
        t = quads(3, len(a))
        c = np.clip(shade * (0.72 + 0.34 * np.sin(p[..., 0] * 0.11 * 210 / r + p[..., 1] * 0.6) * np.cos(p[..., 2] * 0.07 * 210 / r)), 0.2, 1)
        s.add("pl_hill", p.reshape(-1, 3), n_.reshape(-1, 3), p.reshape(-1, 3)[:, [0, 1]] / 60, np.stack([c, 0 * c + 1, 0 * c], -1).reshape(-1, 3), t)
        if r < 1000:
            u0, v0, u1, v1 = LIT["town"]
            for _ in range(26 if r < 300 else 44):
                i, k = rng.integers(20, 70), rng.uniform(0.15, 0.85)
                c_ = lerp(p[1, i], p[2, i], k) + (0, 1.2, 0)
                w = r * 0.0009 * rng.uniform(0.6, 1.3)
                x = unit(np.cross((0, 1, 0), -c_ * (1, 0, 1))) * w
                s.add("pl_lit", [[c_ - x - (0, w, 0), c_ + x - (0, w, 0), c_ + x + (0, w, 0), c_ - x + (0, w, 0)]], -c_, ((u0 + u1) / 2, (v0 + v1) / 2), (1, 1, 1))
    s.save()


MODELS = {"town": town, "kilns": kilns, "hills": hills}
