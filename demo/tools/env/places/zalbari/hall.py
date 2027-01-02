"""The long stone hall: the wrestling hall at the top of the village, with its door, windows, steps, bench, shoes, and the blue tarp."""

import numpy as np
import kit
from kit import box, curve, grid, join, lathe, rod, tube, unit, wire

import masonry
import parts
from parts import ENAMEL, IRON, LEATHER, NAVY, NIGHT, RUBBER, RUST, SAND, STEEL, WHITE, WINE, board, face, finish, log, model, plain
from ground import HALL

Z0, Z1, HIGH = -11.5, 8.4, 3.3  # from, to (along z), height of the front wall
DOOR = (1.0, 2.35, 2.12)  # z from, z to, height
WINDOWS = [(-9.3, 1.35), (-6.2, 1.3), (-3.2, 1.35), (3.9, 1.35), (6.3, 1.3)]  # z of the middle, height of the sill
WIN_W, WIN_H, DEEP = 0.62, 0.78, 0.34


def along(z):
    """Where a place on the wall lies when the wall is drawn from left to right as seen from the yard."""
    return Z1 - z


def holes():
    h = [(along(DOOR[1]), -1, along(DOOR[0]), DOOR[2])]
    return h + [(along(z) - WIN_W / 2, y, along(z) + WIN_W / 2, y + WIN_H) for z, y in WINDOWS]


def place(g, z, y=0.0, out=0.0):
    """Puts something that faces +Z onto the front of the hall."""
    return g.turned("y", 90).at(HALL + out, y, z)


def front(name):
    m = model(name)
    parts.wall(m, Z1 - Z0, HIGH, 41, (HALL, -0.05, Z1), 90, holes=holes(), rise=(0.10, 0.27))
    for z, y in WINDOWS:  # deep window openings, limed white inside, with a timber over each
        for s in (-1, 1):
            m.add("zb_plaster", place(face(DEEP, WIN_H + 0.04, nx=1, ny=2).turned("y", -90 * s).at(s * WIN_W / 2, WIN_H / 2, -DEEP / 2 + 0.02), z, y))
        m.add("zb_plaster", place(face(WIN_W, DEEP, nx=2).turned("x", -90).at(0, 0.0, -DEEP / 2 + 0.02), z, y), place(face(WIN_W, DEEP, nx=2).turned("x", 90).at(0, WIN_H, -DEEP / 2 + 0.02), z, y))
        m.add("zb_wood", place(board(WIN_W + 0.44, 0.13, 0.12, 6).at(0, WIN_H + 0.065, -0.03), z, y), place(board(WIN_W + 0.16, 0.05, 0.2, 5).at(0, -0.02, 0.0), z, y))
        for a, b, w, h in ((0, 0.03, WIN_W, 0.06), (0, WIN_H - 0.03, WIN_W, 0.06), (-WIN_W / 2 + 0.03, WIN_H / 2, 0.06, WIN_H), (WIN_W / 2 - 0.03, WIN_H / 2, 0.06, WIN_H), (0, WIN_H / 2, 0.035, WIN_H), (0, WIN_H * 0.62, WIN_W, 0.03)):
            m.add("zb_wood", place(board(w, h, 0.05, 4).at(a, b, -DEEP + 0.05), z, y))
    z, top = (DOOR[0] + DOOR[1]) / 2, DOOR[2]
    w = DOOR[1] - DOOR[0]
    m.add("zb_wood", place(board(w + 0.9, 0.24, 0.34, 6).at(0, top + 0.10, -0.12), z))
    for s in (-1, 1):
        m.add("zb_wood", place(board(0.16, top, 0.24, 2).at(s * (w / 2 - 0.06), top / 2 - 0.02, -0.12), z))
        m.add("zb_plaster", place(face(0.5, top, ny=3).turned("y", -90 * s).at(s * (w / 2 - 0.02), top / 2, -0.45), z))
    m.add("zb_rock", parts.stones([[(0.06, 0), (w + 0.2, 0), (w + 0.26, 0.06), (w + 0.26, 0.42), (w + 0.2, 0.48), (0.06, 0.48), (0, 0.42), (0, 0.06)]], 47, deep=0.12, out=(0.004, 0.008), lean=0.004).turned("x", -90).turned("y", 90).at(HALL - 0.16, 0.06, z + w / 2 + 0.13))
    logs(m)
    finish(m, rays=40, reach=0.9, here=0.01)


def leaf(w, h, seed):
    """One wing of the door: upright boards, two iron bands with their nails, and a ring."""
    rng = np.random.default_rng(seed)
    m = model("leaf")
    n = 4
    for k in range(n):
        m.add("zb_wood", board(w / n - 0.006, h, 0.05, [2, 4, 7, 2, 4][k % 5], rng).at(-w / 2 + (k + 0.5) * w / n, h / 2, 0))
    for y in (0.35, h - 0.38):
        m.add("zb_props", plain(box(w * 0.94, 0.07, 0.012, 0.003).at(0, y, 0.031), IRON))
        for k in range(6):
            m.add("zb_props", plain(lathe([(0.014, 0), (0.011, 0.007), (0.0, 0.010)], 8).turned("x", 90).at(-w * 0.43 + k * w * 0.172, y, 0.037), RUST))
    for y in (0.5, 0.9, 1.3, 1.65):
        for x in (-w * 0.36, -w * 0.12, w * 0.12, w * 0.36):
            m.add("zb_props", plain(lathe([(0.013, 0), (0.010, 0.006), (0.0, 0.009)], 7).turned("x", 90).at(x, y, 0.025), RUST))
    a = np.linspace(0, 2 * np.pi, 15)[:-1]
    m.add("zb_props", plain(tube(np.stack([0.05 * np.cos(a), 1.02 + 0.05 * np.sin(a), np.full(14, 0.05)], -1) + (w * 0.33, 0, 0), 0.008, 7, closed=True), IRON))
    m.add("zb_props", plain(box(0.07, 0.14, 0.01, 0.003).at(w * 0.33, 1.06, 0.03), IRON))
    return m


def door(name):
    """One wing shut, one standing open, and behind them a short piece of the room, whitewashed, with a mat and a rope."""
    m = model(name)
    w, h = (DOOR[1] - DOOR[0] - 0.28) / 2, DOOR[2] - 0.03
    z = (DOOR[0] + DOOR[1]) / 2
    m.merge(leaf(w, h, 3), HALL - 0.2, 0.02, z + w / 2 + 0.002, 90)
    m.merge(leaf(w, h, 4), HALL - 0.2 + 0.30, 0.02, z - w - 0.34, 90 + 72)
    finish(m, rays=40, reach=0.7, here=0.01)


def room(name):
    """What one sees through the open door and the windows: lit from within, so it is a picture of light and not of walls."""
    m = model(name)
    z = (DOOR[0] + DOOR[1]) / 2
    m.add("zb_room", kit.card(2.2, 2.4, (0.0, 0.0, 0.72, 1.0)).turned("y", 90).at(HALL - 1.3, 1.1, z))
    for k, (a, y) in enumerate(WINDOWS):
        u = (0.74, 0.02, 0.98, 0.48) if k % 2 else (0.74, 0.52, 0.98, 0.98)
        m.add("zb_room", place(kit.card(WIN_W - 0.06, WIN_H - 0.06, u), a, y + WIN_H / 2, -DEEP + 0.03))
    finish(m, rays=0)


def logs(m):
    """The ends of the round beams that carry the roof, and the long timber on them."""
    for k, z in enumerate(np.arange(Z0 + 0.5, Z1, 0.86)):
        m.add("zb_wood", log((HALL - 1.0, HIGH - 0.02, z), (HALL + 0.34 + 0.05 * (k % 3), HIGH - 0.04, z + 0.02), 0.075, [5, 1, 4, 0][k % 4], k, 9))
    m.add("zb_wood", log((HALL + 0.10, HIGH + 0.09, Z0), (HALL + 0.12, HIGH + 0.08, Z1 + 0.15), 0.055, 1, 77, 8))
    m.add("zb_rubble", box(0.5, 0.2, Z1 - Z0, 0.02).at(HALL - 0.28, HIGH + 0.02, (Z0 + Z1) / 2))


RIDGE = (HALL - 4.4, 5.55)  # x and y of the ridge


def roof_line(t, z):
    """The tarp from its edge (t=0) to the ridge (t=1): it sags between the beams, most where the roof has given way."""
    x0, y0 = HALL + 0.42, HIGH + 0.10
    beams = 0.055 * np.sin((z - Z0) / 0.86 * np.pi) ** 2
    hole = 0.42 * np.exp(-(((z + 1.2) / 1.5) ** 2)) + 0.20 * np.exp(-(((z - 5.6) / 1.1) ** 2)) + 0.16 * np.exp(-(((z + 8.3) / 1.0) ** 2))
    sag = (beams + hole) * np.sin(np.clip(t, 0, 1) * np.pi) ** 0.8
    return np.stack([x0 + (RIDGE[0] - x0) * t, y0 + (RIDGE[1] - y0) * t - sag + 0.02 * np.sin(z * 4.1 + t * 5), z], -1)


def tarp(name):
    m = model(name)
    L = Z1 - Z0 + 0.5

    def fn(u, v):
        z = Z0 - 0.15 + u * L
        t = v * 1.12 - 0.12
        p = roof_line(np.maximum(t, 0), z)
        drop = np.maximum(-t, 0) / 0.12  # the edge that hangs over the wall
        p[:, 0] += 0.05 * np.sin(drop * 1.6) + 0.035 * np.sin(z * 5.3) * drop + 0.02 * np.sin(z * 13.0) * drop
        p[:, 1] -= drop * (0.34 + 0.05 * np.sin(z * 1.7) + 0.04 * np.sin(z * 4.3)) + 0.30 * drop * np.exp(-(((z + 1.2) / 0.55) ** 2))
        return p

    g = grid(fn, np.linspace(0, 1, 97), np.r_[np.linspace(0, 0.107, 5), np.linspace(0.14, 1, 13)], (0.5, 1, 0))
    uv = np.stack([g.p[:, 2] / 4.0, np.where(g.p[:, 1] < HIGH + 0.1, (HIGH - g.p[:, 1]) / 4.0, -np.hypot(g.p[:, 0] - HALL, g.p[:, 1] - HIGH) / 4.0)], -1)
    m.add("zb_tarp", g.mapped(uv))
    back = lambda u, v: np.stack([RIDGE[0] - v * 4.0, RIDGE[1] - v * 2.0, Z0 - 0.15 + u * L], -1)
    m.add("zb_tarp", grid(back, np.linspace(0, 1, 12), np.linspace(0, 1, 3), (-0.5, 1, 0)))
    for z, s in ((Z0 - 0.02, -1), (Z1 + 0.02, 1)):  # the gable walls
        v, f = kit.fill([(0, 0), (8.9, 0), (8.9, HIGH), (4.4, RIDGE[1] - 0.06), (0, HIGH + 0.05)])
        m.add("zb_rubble", kit.oriented(np.stack([HALL - v[:, 0], v[:, 1] - 0.05, np.full(len(v), z)], -1), np.tile([0, 0, s], (len(v), 1)), f))
    dust = lambda p, n, sh, mat: 0.30 * kit.smooth(0.3, 1, n[:, 1])
    finish(m, rays=24, reach=0.8, dust=dust, here=0.01, wind=lambda p: 255 - 120 * np.clip((HIGH + 0.02 - p[:, 1]) / 0.4, 0, 1) * (p[:, 0] > HALL + 0.3))


def tire_shape(seed):
    """An old tire: worn tread, a dent, earth in the grooves."""
    r, w = 0.31 + 0.02 * (seed % 3), 0.17
    prof = [(r - 0.13, -w * 0.33), (r - 0.10, -w * 0.48), (r - 0.03, -w * 0.5), (r, -w * 0.34), (r + 0.004, 0), (r, w * 0.34), (r - 0.03, w * 0.5), (r - 0.10, w * 0.48), (r - 0.13, w * 0.33), (r - 0.10, w * 0.28), (r - 0.05, 0), (r - 0.10, -w * 0.28), (r - 0.13, -w * 0.33)]
    return lathe(prof, 26, soft=50)


def tires(name):
    """Tires, and a few stones, that hold the tarp down; ropes go over the edge to stones that hang in front of the wall."""
    m = model(name)
    rng = np.random.default_rng(44)
    for k, z in enumerate((-10.6, -8.9, -6.6, -4.9, -2.9, 0.6, 2.2, 3.9, 6.9, 7.7)):
        t = 0.10 + 0.07 * (k % 3) + rng.uniform(-0.02, 0.05)
        p = roof_line(np.array([t]), np.array([z]))[0]
        q = roof_line(np.array([t + 0.05]), np.array([z]))[0]
        slope = np.degrees(np.arctan2(q[1] - p[1], p[0] - q[0]))
        g = plain(tire_shape(k), RUBBER).turned("y", rng.uniform(0, 360)).turned("z", -slope).at(*(p + (0.0, 0.085, 0)))
        m.add("zb_props", g)
        if k in (0, 2, 4, 8):  # not where the door and its board are
            a = [p + (0.28, 0.06, 0), roof_line(np.array([0.0]), np.array([z]))[0] + (0.06, 0.02, 0), (HALL + 0.50, 2.5 + 0.2 * (k % 3), z + 0.02)]
            m.add("zb_props", plain(tube(curve(a, 0.06, 3), 0.007, 5), SAND))
            m.add("zb_rock", parts.stones([masonry._stone(-0.11, -0.13, 0.11, 0.09, rng, 0.0)], 60 + k, deep=0.12, out=(0.02, 0.04)).turned("y", 90).at(HALL + 0.52, a[2][1] - 0.06, z + 0.02))
    finish(m, rays=40, reach=0.6, ground=0, here=0.01)


STEPS = ((-9.4, -0.9, 0.44, 1.55), (-9.4, -2.2, 0.86, 0.78))  # z from, z to, height, depth from the wall


def steps(name):
    """Two broad stone steps along the left half of the wall, where the boys sit."""
    m = model(name)
    for k, (z0, z1, h, d) in enumerate(STEPS):
        low = STEPS[k - 1][2] if k else 0.0
        parts.wall(m, z1 - z0, h - low - 0.07, 70 + k, (HALL + d, low - (0.05 if not k else 0.01), z1), 90, rise=(0.13, 0.20))
        wide = d - (STEPS[k + 1][3] if k + 1 < len(STEPS) else 0) + 0.05
        parts.coping(m, z1 - z0, wide, 72 + k, (HALL + d, h - 0.075, z1), 90, thick=(0.07, 0.085), long=(0.6, 1.4), over=0.02)
        parts.wall(m, d, h - low - 0.07, 74 + k, (HALL + d, low - 0.03, z1), 0, rise=(0.13, 0.20)) if False else m.add("zb_rubble", box(d, h - 0.06, 0.05, 0.01).at(HALL + d / 2, (h - 0.06) / 2, z1 - 0.03))
    for i, (z, kind) in enumerate(((-7.9, 0), (-4.6, 1))):  # a folded carpet to sit on
        u0, u1 = parts.CARPET[kind]
        fn = lambda u, v: np.stack([HALL + 0.84 + v * 0.66, 0.462 + 0.006 * np.sin(u * 11 + i) * np.sin(v * 3), z - 0.75 + u * 1.5], -1)
        m.add("zb_carpets", parts.sheet(fn, 6, 3, (u0 + 0.01, 0.35, u1 - 0.01, 0.55), (0, 1, 0)))
    finish(m, rays=32, reach=0.8, here=0.01)


def bench(name):
    """A plank on stones along the wall beside the door, for the old men."""
    m = model(name)
    z0, z1, y = 3.0, 7.4, 0.46
    m.add("zb_wood", board(z1 - z0, 0.06, 0.20, 5).turned("y", 90).at(HALL + 0.42, y - 0.03, (z0 + z1) / 2), board(z1 - z0 + 0.1, 0.05, 0.17, 1).turned("y", 90).at(HALL + 0.215, y - 0.032, (z0 + z1) / 2 + 0.04))
    for k, z in enumerate(np.linspace(z0 + 0.3, z1 - 0.3, 4)):
        for h0, h1 in ((0, 0.20), (0.20, 0.395)):
            m.add("zb_rock", parts.stones([masonry._stone(-0.17, h0, 0.17, h1, np.random.default_rng(80 + k), 0.004)], 81 + k, deep=0.34, out=(0.01, 0.02)).turned("y", 90).at(HALL + 0.48, 0, z))
    u0, u1 = parts.CARPET[2]
    fn = lambda u, v: np.stack([HALL + 0.10 + v * 0.46 + 0.06 * (v > 0.95), y + 0.012 - 0.10 * np.maximum(v - 0.9, 0) * 10 * (v > 0.9), 4.1 + u * 1.5], -1)
    m.add("zb_carpets", parts.sheet(fn, 6, 10, (u0 + 0.01, 0.1, u1 - 0.01, 0.28), (0.1, 1, 0)))
    finish(m, rays=40, reach=0.7, here=0.01)


def shoe(field, sole, L=0.28, tall=0.0):
    """One shoe, toe toward +Z: an upper that is pulled over a sole, open at the heel."""
    t = np.linspace(0, 1, 9)
    half = np.array([0.030, 0.037, 0.036, 0.034, 0.038, 0.044, 0.045, 0.036, 0.014]) * L / 0.28
    high = np.array([0.066, 0.078, 0.080, 0.082, 0.072, 0.054, 0.044, 0.036, 0.022]) + tall * np.array([1, 1, 1, 0.5, 0, 0, 0, 0, 0])

    def up(u, v):
        h, w = np.interp(u, t, high), np.interp(u, t, half)
        a = np.pi * v
        open_ = np.clip(1 - np.abs(u - 0.22) / 0.20, 0, 1)
        return np.stack([-w * np.cos(a), 0.022 + (h - 0.022) * np.maximum(np.sin(a), 0) ** 0.7 * (1 - 0.55 * open_ * np.sin(a) ** 6), (u - 0.5) * L], -1)

    g = grid(up, t, np.linspace(0, 1, 9), (0, 1, 0))
    out = np.concatenate([np.stack([half * 1.10, (t - 0.5) * L * 1.03], -1), np.stack([-half * 1.10, (t - 0.5) * L * 1.03], -1)[::-1]])
    s = kit.plate(out, 0.024, 0.004).turned("x", 90).at(0, 0.012, 0)
    return [(plain(g, field)), (plain(s, sole))]


def shoes(name):
    """The long row beside the door: nobody walks on the mats in shoes."""
    m = model(name)
    rng = np.random.default_rng(90)
    looks = [(NIGHT, WHITE), (LEATHER, RUBBER), (WHITE, WHITE), (NAVY, WHITE), (RUBBER, RUBBER), (WINE, WHITE), (SAND, RUBBER), (NIGHT, RUBBER), (ENAMEL, RUBBER), (LEATHER, LEATHER)]
    spots = [(HALL + 0.30 + 0.36 * r, z) for r, a, b in ((0, 2.62, 2.95), (1, 2.55, 3.15), (2, 2.5, 3.6)) for z in np.arange(a, b, 0.27)]
    spots += [(HALL + 0.28 + 0.34 * r, z) for r in range(3) for z in np.arange(-0.72, 0.80, 0.27)]
    for i, (x, z) in enumerate(spots):
        a, b = looks[int(rng.integers(len(looks)))]
        L, tall = rng.uniform(0.23, 0.30), 0.05 if rng.random() < 0.2 else 0
        yaw, mess = -90 + rng.uniform(-14, 14), rng.random() < 0.15
        for s in (-1, 1):
            for g in shoe(a, b, L, tall):
                if mess and s > 0:
                    g = g.turned("z", 78).at(0, 0.04, 0)
                m.add("zb_props", g.turned("y", yaw + rng.uniform(-7, 7) + 50 * mess * s).at(x + rng.uniform(-0.03, 0.03), -0.045, z + s * 0.055 + rng.uniform(-0.015, 0.015)))
    finish(m, rays=32, reach=0.25, here=0.01)


def bucket(name):
    """The tin bucket that catches the drip."""
    m = model(name)
    x, z = HALL + 0.60, -1.25 + 1.0
    b = lathe([(0.0, 0.006), (0.095, 0.004), (0.100, 0.012), (0.142, 0.262), (0.149, 0.270), (0.142, 0.274), (0.136, 0.262), (0.096, 0.02), (0.0, 0.018)], 26)
    m.add("zb_props", plain(b, STEEL).at(x, -0.045, z))
    a = np.linspace(0.15, np.pi - 0.15, 12)
    m.add("zb_props", plain(tube(np.stack([0.146 * np.cos(a), 0.26 - 0.10 * np.sin(a), 0.10 * np.sin(a)], -1), 0.0035, 5), IRON).at(x, -0.045, z))
    m.add("zb_water", kit.disc(0.126, 20).turned("x", -90).at(x, 0.145, z))
    finish(m, rays=40, reach=0.5, here=0.01)


def sign(name):
    """The board over the door: ЗАЛ, painted by hand."""
    m = model(name)
    z = (DOOR[0] + DOOR[1]) / 2
    m.add("zb_signs", place(kit.card(1.10, 0.42, (0.0, 0.0, 1.0, 0.38)).at(0, 0, 0.022), z, DOOR[2] + 0.52, 0.05))
    m.add("zb_wood", place(box(1.12, 0.44, 0.04, 0.004).mapped_flat(0.3, 0.1), z, DOOR[2] + 0.52, 0.05))
    m.add("zb_props", plain(kit.card(19.0, 2.9, (0, 0, 1, 1)), NIGHT).turned("y", 90).at(HALL - 1.5, 1.4, -0.6))  # by day it is dark inside
    finish(m, rays=24, reach=0.4, here=0.01)
