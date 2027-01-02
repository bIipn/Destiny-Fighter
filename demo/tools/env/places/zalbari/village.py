"""The houses: the village that climbs behind the yard (-Z), and the part that lies below it (+Z), with lane, spring and mosque."""

import numpy as np
import kit
from kit import box, card, curve, disc, grid, join, lathe, plate, rod, tube, wire

import masonry
import parts
from parts import APRICOT, APRICOT2, CARPET, CHROME, COPPER, IRON, LINEN, MADDER, PALE, RUST, SAGE, SAND, STEEL, STONEGREY, WHITE, INDIGO, AQUA, board, finish, hung, log, model, plain
from ground import ABOVE, BANK, BELOW, DOWN, EDGE, GORGE, HALL, UP
from slopes import sheet, terraces


def shell(m, w, d, h, skin="zb_rubble", holes=(), step=2.0):
    """Four walls and a flat roof, the front at z=0 facing +Z, centred on x. holes: (x0, y0, x1, y1) in the front."""
    front = parts.backing(w, h, 0, [(a + w / 2, b, c + w / 2, e) for a, b, c, e in holes], step).at(-w / 2, 0, 0)
    m.add(skin, front)
    nx, nz, ny = max(1, int(w / step)), max(1, int(d / step)), max(1, int(h / step))
    m.add(skin, parts.face(d, h, nz, ny).turned("y", 90).at(w / 2, h / 2, -d / 2), parts.face(d, h, nz, ny).turned("y", -90).at(-w / 2, h / 2, -d / 2), parts.face(w, h, nx, ny).turned("y", 180).at(0, h / 2, -d))


def flat_roof(m, w, d, h, seed, over=0.28):
    """Clay on beams: log ends in a row under a rim of flat stones, earth on top."""
    rng = np.random.default_rng(seed)
    for k, x in enumerate(np.arange(-w / 2 + 0.35, w / 2 - 0.1, 0.72)):
        m.add("zb_wood", log((x, h - 0.16, -0.5), (x + 0.02, h - 0.17, over - 0.06 + 0.06 * rng.random()), 0.07, int(rng.choice([0, 1, 4, 5])), int(rng.integers(1e6)), 7))
    m.add("zb_wood", board(w + 0.2, 0.05, over + 0.2, 1).at(0, h - 0.07, over / 2 - 0.05))
    m.add("zb_earth", box(w + 2 * over, 0.16, d + 2 * over, 0.03).at(0, h + 0.03, -d / 2))
    o = [masonry._stone(x, 0, x + L, 0.10, rng, 0.01) for x, L in runs(-w / 2 - over, w / 2 + over, 0.35, 0.8, rng)]
    m.add("zb_rock", parts.stones(o, seed + 5, deep=0.2, out=(0.004, 0.012), lean=0.02).at(0, h + 0.03, over + 0.02))


def runs(a, b, lo, hi, rng):
    x, out = a, []
    while x < b - 0.12:
        L = min(rng.uniform(lo, hi), b - x)
        out.append((x, L))
        x += L
    return out


def window(m, x, y, w, h, lit=False, shutters=False, seed=0):
    """A wooden window in a deep opening. The glass is its own material, so lit ones can glow."""
    dz = -0.16
    for s in (-1, 1):
        m.add("zb_plaster", parts.face(0.2, h).turned("y", -90 * s).at(x + s * w / 2, y + h / 2, -0.10))
    m.add("zb_plaster", parts.face(w, 0.2).turned("x", -90).at(x, y, -0.10))
    m.add("zb_wood", board(w + 0.36, 0.12, 0.10, 6).at(x, y + h + 0.06, 0.0), board(w + 0.12, 0.04, 0.16, 5).at(x, y - 0.02, 0.02))
    for a, b, c, e in ((0, 0.03, w, 0.06), (0, h - 0.03, w, 0.06), (-w / 2 + 0.03, h / 2, 0.06, h), (w / 2 - 0.03, h / 2, 0.06, h), (0, h / 2, 0.04, h), (0, h * 0.66, w, 0.03)):
        m.add("zb_wood", board(c, e, 0.05, [3, 5, 1][seed % 3]).at(x + a, y + b, dz))
    k = seed % 4
    m.add("zb_pane", card(w - 0.06, h - 0.06, (k / 4 + 0.005, 0.51, k / 4 + 0.245, 0.99)).at(x, y + h / 2, dz - 0.012))
    if lit:
        m.add("zb_lit", card(w - 0.07, h - 0.07, (k / 4 + 0.005, 0.01, k / 4 + 0.245, 0.49)).at(x, y + h / 2, dz - 0.002))
    if shutters:
        for s in (-1, 1):
            m.add("zb_wood", board(0.04, h, w / 2, 1).at(0, h / 2, w / 4).turned("y", s * 62).at(x + s * w / 2, y, 0.03)) if False else m.add("zb_props", plain(box(w / 2, h, 0.03, 0.004).at(s * w / 4, h / 2, 0).turned("y", -s * 12).at(x + s * (w / 2 + 0.01), y, 0.05), AQUA if seed % 2 else SAGE))


def house_door(m, x, y, w=0.95, h=1.95, seed=0, field=None):
    m.add("zb_wood", board(w + 0.4, 0.16, 0.14, 6).at(x, y + h + 0.08, 0.0))
    for k in range(4):
        m.add("zb_wood", board(w / 4 - 0.01, h, 0.05, [2, 4, 7, 4][(k + seed) % 4]).at(x - w / 2 + (k + 0.5) * w / 4, y + h / 2, -0.14)) if field is None else m.add("zb_props", plain(box(w / 4 - 0.008, h, 0.05, 0.004).at(x - w / 2 + (k + 0.5) * w / 4, y + h / 2, -0.14), field))
    for s in (-1, 1):
        m.add("zb_wood", board(0.10, h, 0.16, 1).at(x + s * (w / 2 + 0.03), y + h / 2, -0.06))
    m.add("zb_props", plain(tube([(x + w * 0.34, y + 0.95, -0.10), (x + w * 0.34, y + 0.95, -0.04), (x + w * 0.34, y + 1.07, -0.04), (x + w * 0.34, y + 1.07, -0.10)], 0.008, 6), IRON))


def balcony(m, x0, x1, y, seed, carpets=(), deep=1.05):
    """A wooden gallery on beams that stick out of the wall: posts, rail, balusters, a board roof, and carpets over the rail."""
    rng = np.random.default_rng(seed)
    w, x = x1 - x0, (x0 + x1) / 2
    for a in np.linspace(x0 + 0.1, x1 - 0.1, max(3, int(w / 1.1) + 1)):
        m.add("zb_wood", log((a, y - 0.10, -0.3), (a, y - 0.11, deep + 0.10), 0.055, 5, int(rng.integers(1e6)), 7))
        m.add("zb_wood", log((a, y - 0.85, 0.02), (a, y - 0.16, deep * 0.62), 0.035, 1, int(rng.integers(1e6)), 6))
    for k in range(7):
        m.add("zb_wood", board(w, 0.03, deep / 7 - 0.006, [1, 5, 0, 1, 3, 5, 0][k], rng).at(x, y - 0.03, (k + 0.5) * deep / 7))
    posts = np.linspace(x0 + 0.06, x1 - 0.06, max(2, int(w / 1.6) + 1))
    for a in posts:
        m.add("zb_wood", board(0.10, 2.15, 0.10, 5, rng).at(a, y + 1.07, deep - 0.07))
    for h, t in ((0.92, 0.07), (0.16, 0.05), (2.12, 0.10)):
        m.add("zb_wood", board(w, t, 0.07, 1, rng).at(x, y + h, deep - 0.07))
    for a in np.arange(x0 + 0.2, x1 - 0.1, 0.155):
        m.add("zb_wood", board(0.035, 0.74, 0.035, 5, rng, 0.0).at(a, y + 0.54, deep - 0.07))
    for k, (a, kind, cw, ch) in enumerate(carpets):
        m.add("zb_carpets", hung(cw, ch, seed + k, kind).at(a, y + 0.955, deep - 0.07))
    for k in range(int(w / 0.24)):  # the little roof
        m.add("zb_wood", board(0.225, 0.022, deep + 0.35, int(rng.integers(0, 4)), rng, 0.0).turned("x", 9).at(x0 + 0.12 + k * 0.24, y + 2.24 + 0.02 * (k % 2), deep * 0.5))


def rack(w, h, rows, seed):
    """A tray of boards with halved apricots laid out to dry, facing up (+Y), long side along X."""
    m = model("rack")
    fn = lambda u, v: np.stack([(u - 0.5) * w, 0.035 + 0.004 * np.sin(u * 21) * np.sin(v * 17), (v - 0.5) * h], -1)
    m.add("zb_fruit", parts.sheet(fn, 2, 2, (0, 0, w / 1.2, h / 1.2), (0, 1, 0)))
    for s in (-1, 1):
        m.add("zb_wood", board(w + 0.04, 0.06, 0.02, 0).at(0, 0.03, s * h / 2), board(0.02, 0.06, h, 0).at(s * w / 2, 0.03, 0))
    m.add("zb_wood", board(w, 0.015, h, 1).at(0, 0.0, 0))
    return m


def dish(seed=1):
    """A satellite dish 90 cm across, facing +Z and a little up, with an old carpet thrown over half of it against the weather."""
    m = model("dish")
    prof = [(0.0, 0.0), (0.15, 0.006), (0.30, 0.028), (0.45, 0.065), (0.455, 0.055), (0.30, 0.016), (0.15, -0.006), (0.0, -0.012)]
    m.add("zb_props", plain(lathe(prof, 28, soft=30), PALE).turned("x", 62))
    m.add("zb_props", plain(tube(curve([(0, -0.42, 0.24), (0, -0.30, 0.5), (0, 0.02, 0.58)], 0.1, 4), 0.010, 6), STEEL), plain(box(0.06, 0.06, 0.12, 0.01).turned("x", -30).at(0, 0.05, 0.56), WHITE))
    m.add("zb_props", plain(rod((0, -0.75, -0.1), (0, 0.0, -0.05), 0.025, 8), STEEL))
    u0, u1 = CARPET[3]

    def fn(u, v):
        x, s = (u - 0.5) * 0.92, v * 1.25 - 0.32
        y = np.where(s > 0, 0.43 - s * 0.9, 0.43 + s * 0.9) - 0.20 * x**2
        z = np.where(s > 0, 0.10 + 0.24 * np.clip(s, 0, 1) + 0.05 * np.sin(x * 9) * np.clip(s, 0, 1), -0.12 + 0.2 * s)
        return np.stack([x, y, z], -1)

    m.add("zb_carpets", parts.sheet(fn, 10, 10, (u0 + 0.01, 0.1, u1 - 0.01, 0.5), (0, 0.4, 1)))
    return m


def laundry(m, a, b, seed, y_drop=0.12):
    """A line with washing on it between two points."""
    rng = np.random.default_rng(seed)
    a, b = np.asarray(a, float), np.asarray(b, float)
    m.add("zb_props", plain(wire(a, b, y_drop, 0.004, 4, 10), SAND))
    L, t, yaw = np.linalg.norm(b - a), 0.05, np.degrees(np.arctan2(-(b - a)[2], (b - a)[0]))
    while t < 0.93:
        w, h = rng.choice([0.45, 0.7, 0.9, 1.3]), rng.uniform(0.5, 1.0)
        if t + w / L > 0.97:
            break
        c = a + (b - a) * (t + w / L / 2)
        c[1] -= y_drop * 4 * (t + w / L / 2) * (1 - t - w / L / 2)
        f, p = rng.uniform(6, 12), rng.uniform(0, 6)
        fn = lambda u, v: np.stack([(u - 0.5) * w * (1 - 0.06 * v), -v * h, (0.02 + 0.06 * v) * np.sin(u * w * f + p) + 0.10 * v * v], -1)
        g = plain(grid(fn, np.linspace(0, 1, 8), np.linspace(0, 1, 6), (0, 0, 1)), int(rng.choice([WHITE, LINEN, MADDER, SAGE, INDIGO, PALE, AQUA, LINEN])))
        m.add("zb_cloth", g.turned("y", yaw).at(*c))
        t += w / L + rng.uniform(0.01, 0.04)


def stove_pipe(m, x, y, z, h=1.5):
    m.add("zb_props", plain(tube([(x, y, z), (x, y + h, z)], 0.06, 10), RUST), plain(lathe([(0.13, 0), (0.0, 0.09)], 12).at(x, y + h + 0.07, z), RUST))
    for a in range(3):
        m.add("zb_props", plain(rod((x + 0.05 * np.cos(a * 2.1), y + h - 0.04, z + 0.05 * np.sin(a * 2.1)), (x + 0.10 * np.cos(a * 2.1), y + h + 0.08, z + 0.10 * np.sin(a * 2.1)), 0.005, 4), RUST))


def house(name, w, d, h, seed, skin="zb_rubble", windows=(), doors=(), gallery=None, pipe=None, upper=None):
    """A house with its front at z=0 facing +Z, standing on y=0. windows: (x, y, w, h, lit, shutters); doors: (x, y[, field]); upper: (height, skin) of a plastered upper part."""
    m = model(name)
    holes = [(x - a / 2, y, x + a / 2, y + b) for x, y, a, b, *_ in windows] + [(q[0] - 0.475, q[1], q[0] + 0.475, q[1] + 1.95) for q in doors]
    if upper:
        cut = upper[0]
        low = [q for q in holes if q[1] < cut]
        shell(m, w, d, cut, skin, low)
        top = model("top")
        shell(top, w + 0.03, d + 0.03, h - cut, upper[1], [(a, b - cut, c, e - cut) for a, b, c, e in holes if b >= cut])
        m.merge(top, 0, cut, 0.015)
    else:
        shell(m, w, d, h, skin, holes)
    for k, q in enumerate(windows):
        window(m, *q, seed=seed + k)
    for k, q in enumerate(doors):
        house_door(m, q[0], q[1], seed=seed + k, field=q[2] if len(q) > 2 else None)
    if gallery:
        balcony(m, *gallery[:3], seed + 9, *gallery[3:])
    flat_roof(m, w, d, h, seed + 20)
    if pipe:
        stove_pipe(m, pipe[0], h + 0.1, pipe[1], pipe[2])
    return m


def near_up(name):
    """Right behind the yard: the retaining wall, the narrow stair, racks of apricots, house A with its gallery, house B with the dish and the washing."""
    m = model(name)
    x0, sx, sw = HALL + 0.2, 2.6, 1.25  # the stair is between sx and sx+sw
    parts.wall(m, sx - x0, 1.25, 121, (x0, -0.05, UP), 0, rise=(0.13, 0.27))
    parts.wall(m, GORGE + 0.6 - sx - sw, 1.05, 122, (sx + sw, -0.05, UP), 0, rise=(0.13, 0.27))
    parts.coping(m, sx - x0, 0.5, 123, (x0, 1.18, UP), 0)
    parts.coping(m, GORGE + 0.6 - sx - sw, 0.5, 124, (sx + sw, 0.98, UP), 0)
    m.add("zb_earth", parts.face(sx - x0, 2.6, 4).turned("x", -90).at((sx + x0) / 2, 1.19, UP - 1.5), parts.face(GORGE + 1 - sx - sw, 4.0, 3).turned("x", -90).at((GORGE + 1 + sx + sw) / 2, 1.0, UP - 2.2))
    for k in range(16):  # the stair
        m.add("zb_rock", parts.stones([masonry._stone(0, 0, sw, 0.36, np.random.default_rng(130 + k), 0.006)], 131 + k, deep=0.18, out=(0.004, 0.010), lean=0.006).turned("x", -90).at(sx, 0.12 + 0.17 * k, UP - 0.30 * k + 0.02))
    for s, x in ((1, sx), (-1, sx + sw)):
        parts.wall(m, 4.6, 2.9, 150 + s, (x, -0.05, UP if s > 0 else UP - 4.6), 90 if s > 0 else -90, rise=(0.13, 0.27)) if s > 0 else parts.wall(m, 4.6, 2.9, 152, (x, -0.05, UP - 4.6), -90, rise=(0.13, 0.27))
    a = house("a", 8.3, 6.0, 5.3, 160, windows=[(-2.9, 0.9, 0.8, 1.0, True, False), (-0.6, 0.9, 0.8, 1.0, False, False), (-2.7, 3.45, 0.8, 1.05, False, False), (1.9, 3.45, 0.8, 1.05, True, False)], doors=[(1.9, 0.0), (-0.4, 2.85)], gallery=(-3.9, 3.6, 2.85, [(-2.6, 1, 1.45, 1.05), (-0.2, 0, 1.45, 1.35), (2.0, 3, 1.2, 0.95)]), pipe=(2.9, -2.0, 1.3), upper=(2.7, "zb_plaster"))
    m.merge(a, -2.1, 1.19, UP - 2.6)
    b = house("b", 5.0, 5.0, 2.75, 170, windows=[(-1.4, 0.95, 0.8, 0.95, False, True), (1.5, 0.95, 0.8, 0.95, True, True)], doors=[(0.15, 0.0, AQUA)])
    m.merge(b, 6.6, 1.0, UP - 3.7, -7)
    for k, (x, y, z, yaw) in enumerate(((-5.6, 1.5, UP - 0.75, 3), (-4.35, 1.48, UP - 0.7, -4), (-3.1, 1.5, UP - 0.75, 2), (4.75, 1.3, UP - 0.7, 5), (5.95, 1.3, UP - 0.72, -3))):
        r = rack(1.12, 0.74, 3, k)
        t = model("t")
        for mat, gs in r.parts.items():
            t.add(mat, *[g.turned("x", 34) for g in gs])
        m.merge(t, x, y + 0.02, z, yaw)
        for s in (-0.5, 0.5):
            m.add("zb_wood", board(0.04, 0.55, 0.04, 1).turned("x", -18).at(x + s, y + 0.02, z - 0.33))
    m.merge(dish(), 5.2, 4.75, UP - 4.4, -38)
    laundry(m, (4.9, 5.6, UP - 7.6), (9.4, 5.3, UP - 6.2), 3)
    for x, z in ((4.9, UP - 7.6), (9.4, UP - 6.2)):
        m.add("zb_wood", log((x, 3.7, z), (x, 5.75, z), 0.04, 0, 5, 7))
    finish(m, rays=28, reach=1.1, here=0.05, wind=WIND)


WIND = {"zb_cloth": 190, "zb_carpets": 60}  # washing flaps, a carpet over the rail only stirs
W = lambda *q: [(*a, 0.8, 1.0, lit, False) for a, lit in q]
HOUSES_UP = [  # name, width, depth, height, seed, (x, z, yaw), windows, doors, gallery, pipe, upper part
    ("c", 7.5, 6, 5.4, 201, (-6.9, -21.5, 6), W(((-2.4, 0.9), 0), ((2.3, 0.9), 1), ((-2.4, 3.5), 1), ((0.2, 3.5), 0), ((2.5, 3.5), 0)), [(0, 0.0)], None, (-2.5, -2, 1.2), (2.7, "zb_plaster")),
    ("d", 6.6, 5.5, 5.0, 202, (1.6, -24.0, -4), W(((-2.0, 0.9), 1), ((2.0, 0.9), 0), ((2.1, 3.3), 1)), [(0.1, 0.0, SAGE)], (-3.0, 1.3, 2.6, [(-1.9, 3, 1.3, 1.1), (0.3, 1, 1.3, 1.0)]), None, None),
    ("e", 6.0, 5.5, 4.6, 203, (9.6, -22.0, -14), W(((-1.7, 0.9), 0), ((1.8, 0.9), 1), ((-1.7, 3.2), 0), ((1.8, 3.2), 0)), [(0.1, 0.0)], None, (2.0, -2.0, 1.4), None),
    ("f", 7.0, 6, 5.2, 204, (-13.5, -32.0, 10), W(((-2, 0.9), 1), ((2, 0.9), 0), ((-2, 3.4), 0), ((1.8, 3.4), 1)), [(0, 0.0)], None, None, None),
    ("g", 7.5, 6, 5.2, 205, (-4.0, -35.0, 2), W(((-2.3, 0.9), 0), ((2.3, 0.9), 1), ((-2.3, 3.4), 1), ((2.2, 3.4), 0)), [(0, 0.0, AQUA)], (-0.9, 3.5, 2.7, [(1.2, 2, 1.4, 1.1)]), None, (2.6, "zb_plaster")),
    ("h", 6.5, 5.5, 4.9, 206, (4.9, -36.0, -6), W(((-1.9, 0.9), 1), ((1.9, 0.9), 0), ((-1.9, 3.2), 0), ((1.9, 3.2), 1)), [(0, 0.0)], None, (-2, -2, 1.3), None),
    ("i", 6.0, 5.5, 4.6, 207, (14.5, -35.0, -18), W(((-1.6, 0.9), 0), ((1.7, 0.9), 0), ((1.7, 3.0), 1)), [(0, 0.0)], None, (1.5, -2, 1.3), None),
    ("j", 7.0, 6, 5.0, 208, (-9.5, -47.0, 6), W(((-2, 0.9), 0), ((2, 0.9), 1), ((-2, 3.3), 0), ((2, 3.3), 0)), [(0, 0.0)], None, None, None),
    ("k", 6.6, 5.5, 5.0, 209, (0.5, -49.0, 0), W(((-2, 0.9), 1), ((2, 0.9), 0), ((0.5, 3.3), 1)), [(0, 0.0)], None, None, (2.6, "zb_plaster")),
    ("l", 6.2, 5.5, 4.4, 210, (9.9, -50.0, -10), W(((-1.8, 0.9), 0), ((1.8, 0.9), 1)), [(0, 0.0)], None, None, None),
    ("m", 5.4, 4.6, 2.9, 213, (23.5, -33.0, -24), W(((-1.5, 0.9), 0), ((1.5, 0.9), 1)), [(0, 0.0)], None, None, None),
    ("n", 6.5, 5.5, 4.6, 211, (-3.5, -62.0, 3), W(((-2, 0.9), 1), ((2, 0.9), 0)), [(0, 0.0)], None, None, None),
    ("o", 6.0, 5.5, 4.6, 212, (5.5, -63.0, -6), W(((-1.8, 0.9), 0), ((1.8, 0.9), 0)), [(0, 0.0)], None, None, None),
]


def stand(m, h, side, x, z, yaw, w, d):
    """Puts a house on the mountain, on a walled platform of its own with a strip of trodden ground before the door."""
    a, y = np.radians(yaw), float(side.ground(x, z))
    m.merge(h, x, y, z, yaw)
    mid = lambda k: (x + k * np.sin(a), z + k * np.cos(a))
    cx, cz = mid((2.0 - d - 0.5) / 2)
    m.add("zb_rubble", box(w + 2.2, 5.0, d + 2.5, 0.06).turned("y", yaw).at(cx, y - 2.52, cz))
    cx, cz = mid(0.9)
    m.add("zb_earth", parts.face(w + 2.1, 2.1, 2).turned("x", -90).turned("y", yaw).at(cx, y + 0.01, cz))


def far_up(name):
    """The rest of the village above, one roof the yard of the next."""
    m = model(name)
    for n, w, d, h, seed, (x, z, yaw), win, dr, gal, pipe, upper in HOUSES_UP:
        stand(m, house(n, w, d, h, seed, "zb_rubble" if seed % 5 else "zb_plaster", win, dr, gal, pipe, upper), ABOVE, x, z, yaw, w, d)
    for k, (x, z, yaw) in enumerate(((11.2, -20.6, -10), (7.6, -20.4, 6), (-9.0, -19.7, 12))):  # firewood, stacked beside the doors
        woodpile(m, x, float(ABOVE.ground(x, z)) + 0.02, z, yaw, 1.9 + 0.3 * k, 1.1, 70 + k)
    finish(m, rays=16, reach=1.5, here=0.6, wind=WIND)


def woodpile(m, x, y, z, yaw, w, h, seed):
    rng = np.random.default_rng(seed)
    for k in range(int(h / 0.13)):
        for a in np.arange(-w / 2, w / 2, 0.135) + 0.065 * (k % 2):
            r = rng.uniform(0.045, 0.066)
            m.add("zb_wood", tube([(a, k * 0.118 + 0.06, -0.22 + rng.uniform(-0.03, 0.03)), (a + 0.01, k * 0.118 + 0.06, 0.22 + rng.uniform(-0.04, 0.04))], r, 6).turned("y", yaw).at(x, y, z))


def haystack(name):
    """Hay heaped round a pole, as it stands on every terrace at the end of summer. 2.2 m high."""
    m = model(name)
    prof = [(1.16, 0.0), (1.28, 0.35), (1.20, 0.9), (0.92, 1.45), (0.50, 1.95), (0.14, 2.22), (0.0, 2.26)]
    g = lathe(prof, 18, soft=60)
    p = g.p.copy()
    a = np.arctan2(p[:, 0], p[:, 2])
    p[:, [0, 2]] *= (1 + 0.07 * np.sin(a * 3 + 1) + 0.05 * np.sin(a * 7 + p[:, 1] * 4))[:, None]
    m.add("zb_hay", kit.Geo(p, g.n, g.t, np.stack([a / 6.283 * 3, p[:, 1] / 2.4], -1)))
    m.add("zb_wood", log((0, 2.0, 0), (0.03, 2.75, 0), 0.03, 0, 3, 6))
    finish(m, rays=16, reach=0.8)


def ground_up(name):
    """The mountain side between and behind the houses."""
    m = model(name)
    x = np.r_[np.linspace(-50, -18, 24), np.linspace(-17, 30, 95), np.linspace(31, 74, 36)]
    terraces(m, ABOVE, np.c_[x, np.full(len(x), EDGE)], np.tile([0.0, -1.0], (len(x), 1)), 165, 31, fallen=0.96)
    for p, wide in ABOVE.ways:  # the trodden ways, just above the grass
        way(m, ABOVE, p, wide)
    finish(m, rays=0, here=4.0)


def way(m, side, p, wide):
    d = kit.unit(np.gradient(p, axis=0))
    n = np.stack([-d[:, 1], d[:, 0]], -1)
    y = side.ground(p[:, 0], p[:, 1])
    y = np.maximum(np.convolve(np.pad(y, 3, "edge"), np.ones(7) / 7, "valid"), y - 0.5) + 0.05
    e = wide / 2 * (1 + 0.25 * np.sin(np.arange(len(p)) * 1.7))[:, None]
    rows = [np.c_[q[:, 0], y + dy, q[:, 1]] for q, dy in ((p - n * (e + 0.25), -0.10), (p - n * e, 0.0), (p + n * e, 0.0), (p + n * (e + 0.25), -0.10))]
    sheet(m, "zb_earth", rows, (0, 1, 0), np.ones(len(p) - 1, bool))


HOUSES_DOWN = [  # those beside the lane stand high enough to be seen from the circle: name, width, depth, height, seed, skin, x, y, z, yaw, windows, gallery, pipe, upper part
    ("p", 7.5, 6.0, 5.2, 320, "zb_rubble", 12.6, -2.7, 21.0, 206, W(((-2.2, 0.9), 0), ((2.1, 0.9), 1), ((-2.4, 3.4), 1), ((2.2, 3.4), 1)), (-3.2, 3.2, 2.7, [(-1.5, 1, 1.45, 1.1), (1.3, 3, 1.3, 1.0)]), (-2.4, -2.0, 1.4), (2.6, "zb_plaster")),
    ("q", 7.0, 6.0, 5.4, 321, "zb_rubble", -2.6, -4.3, 27.0, 172, W(((-2, 0.9), 0), ((-2.1, 3.5), 1), ((0.1, 3.5), 0), ((2.1, 3.5), 1)), None, (2.3, -2.2, 1.3), None),
    ("r", 7.5, 6.0, 5.4, 322, "zb_rubble", 5.6, -7.9, 39.0, 186, W(((-2, 3.4), 1), ((1.8, 3.4), 0)), None, None, (2.6, "zb_plaster")),
    ("s", 7.4, 6.0, 5.2, 323, "zb_rubble", -14.8, -1.5, 17.8, 138, W(((-2.3, 0.9), 0), ((2.1, 0.9), 1), ((-2.3, 3.3), 1), ((2.3, 3.3), 0)), (-3.1, 3.1, 2.7, [(-1.4, 3, 1.4, 1.1), (1.5, 1, 1.3, 1.0)]), (2.4, -2.2, 1.5), (2.6, "zb_plaster")),
    ("t", 7.0, 6.0, 5.0, 324, "zb_rubble", 21.5, -6.4, 33.0, 205, W(((-2, 3.2), 1), ((1.8, 3.2), 0)), None, (1.5, -2.0, 1.2), None),
]


def down(name):
    """Below the yard: the lane, its walls, and the roofs that step down toward the mosque."""
    m = model(name)
    for k in range(3):
        m.add("zb_rock", parts.stones([masonry._stone(x, 0, x + L, 0.40, np.random.default_rng(310 + k * 7 + i), 0.008) for i, (x, L) in enumerate(runs(-4.4, GORGE + 0.5, 0.6, 1.3, np.random.default_rng(300 + k)))], 311 + k, deep=0.2, out=(0.004, 0.010), lean=0.006).turned("x", -90).at(0, -0.075 - 0.16 * k, DOWN + 0.38 + 0.36 * k))
    lane = lambda u, v: np.stack([(u - 0.5) * (4.2 + 6 * np.clip(1 - v * 3, 0, 1)) + 1.0 - 3.5 * v + 2.2 * np.sin(v * 3), -0.5 - 9.5 * np.maximum(v, 0) ** 1.15 + 0.05 * np.sin(v * 40), DOWN + 0.9 + 42 * v], -1)
    m.add("zb_earth", parts.unmapped(grid(lane, np.linspace(0, 1, 6), np.linspace(0, 1, 30), (0, 1, 0))))
    for n, w, d, h, seed, skin, x, y, z, yaw, win, gallery, pipe, upper in HOUSES_DOWN:
        m.merge(house(n, w, d, h, seed, skin, win, gallery=gallery, pipe=pipe, upper=upper), x, y, z, yaw)
        m.add("zb_rubble", box(w + 1.6, 6.0, d + 2.2, 0.06).at(0, -3.02, -d / 2 + 0.6).turned("y", yaw).at(x, y, z))
        for k in range(2):
            m.merge(rack(1.3, 0.9, 3, k), x - 1.4 + 1.6 * k, y + h + 0.13, z + 2.2 * (1 if k else 1.3), yaw + 8 * k)
    laundry(m, (8.6, 1.7, 19.6), (4.6, 0.9, 18.2), 8)
    for x, y, z in ((8.6, 1.8, 19.6), (4.6, 1.0, 18.2)):
        m.add("zb_wood", log((x, y - 4.2, z), (x, y, z), 0.045, 0, 5, 7))
    finish(m, rays=16, reach=1.2, here=0.6, wind=WIND)


def slope_down(name):
    """The mountain side that falls away below the yard, in terraces."""
    m = model(name)
    a = np.radians(np.r_[np.linspace(-62, 0, 40), np.linspace(1.5, 90, 62), np.linspace(91.5, 140, 24)])
    start = np.c_[np.clip(GORGE + 0.7 - 30 * np.clip(-np.cos(a), 0, 1), -60, 7.2), np.where(a < 0, a / np.radians(62) * 20 + 2, 11.0)]
    start[(a >= 0) & (np.cos(a) >= 0), 1] = 2 + 9 * np.sin(a[(a >= 0) & (np.cos(a) >= 0)])
    terraces(m, BELOW, start, np.c_[np.cos(a), np.sin(a)], 150, 51)
    x = np.r_[np.linspace(7.5, 32, 50), np.linspace(33, 74, 34)]
    terraces(m, BANK, np.c_[x, np.full(len(x), EDGE)], np.tile([0.0, 1.0], (len(x), 1)), 24, 77, fallen=0.90)
    finish(m, rays=0, here=4.0)


def minaret(name):
    """The stone mosque further down: a plain square tower with a small open gallery under a low roof, and the flat house beside it. Quiet and whole."""
    m = model(name)
    w, h = 2.9, 13.5
    shell(m, w, w, h, "zb_ashlar", [(-0.25, 7.5, 0.25, 8.5)], step=1.5)
    for y, over in ((4.6, 0.10), (9.4, 0.10), (h, 0.24)):
        m.add("zb_ashlar", box(w + 2 * over, 0.22, w + 2 * over, 0.02).at(0, y, -w / 2))
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.add("zb_ashlar", box(0.42, 1.9, 0.42, 0.02).at(sx * (w / 2 - 0.25), h + 1.05, -w / 2 + sz * (w / 2 - 0.25)))
        m.add("zb_ashlar", box(0.30, 1.9, 0.30, 0.02).at(sx * 0.0, h + 1.05, -w / 2 + sx * (w / 2 - 0.2)), box(0.30, 1.9, 0.30, 0.02).at(sx * (w / 2 - 0.2), h + 1.05, -w / 2))
    m.add("zb_ashlar", box(w + 0.5, 0.24, w + 0.5, 0.02).at(0, h + 2.1, -w / 2))
    top = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    r = w / 2 + 0.35
    for (a, b), (c, d) in zip(top, top[1:] + top[:1]):
        p = [(a * r, h + 2.2, -w / 2 + b * r), (c * r, h + 2.2, -w / 2 + d * r), (0, h + 3.7, -w / 2)]
        n = kit.unit(np.cross(np.subtract(p[1], p[0]), np.subtract(p[2], p[0])))
        n = n if n[1] > 0 else -n
        m.add("zb_ashlar", kit.oriented(p, [n] * 3, [(0, 1, 2)]))
    m.add("zb_props", plain(lathe([(0.03, 0), (0.03, 0.35), (0.10, 0.45), (0.10, 0.52), (0.02, 0.62), (0.0, 1.1)], 10), COPPER).at(0, h + 3.65, -w / 2))
    hall = house("hall", 11, 8, 4.6, 330, "zb_ashlar", [(-3.6, 1.6, 0.7, 1.5, False, False), (-1.2, 1.6, 0.7, 1.5, True, False), (1.2, 1.6, 0.7, 1.5, True, False), (3.6, 1.6, 0.7, 1.5, False, False)])
    m.merge(hall, 7.4, 0, -0.6)
    finish(m, rays=20, reach=1.2)
