"""The things people use: the spring, the lamp, the bulbs, the old car, the sheep, kettlebells, jugs, a cat."""

import numpy as np
from kit import Geo, box, card, curve, disc, grid, join, lathe, lerp, plate, rod, sweep, tube, unit, wire

import masonry
import parts
from hall import HIGH, Z0, Z1
from parts import APRICOT, AQUA, CAR, CHROME, COPPER, CREAM, ENAMEL, GLASS, GREY, IRON, LAMPRED, LEATHER, LINEN, MADDER, NAVY, NIGHT, PALE, RUBBER, RUST, SAND, STEEL, STONEGREY, WHITE, WINE, WOOL, WOOL2, FACE, board, finish, log, model, plain
from ground import HALL


def spring(name):
    """The spring: a round arch of cut stone over a niche, a pipe, a worn trough, and the tin cup on its chain. Front at z=0 facing +Z, ground at y=0."""
    m = model(name)
    w, h, r = 2.9, 2.55, 0.72  # the block, and the opening
    spring_y = 1.25
    n = 13
    arc = [(r * np.cos(a), spring_y + r * np.sin(a)) for a in np.linspace(0, np.pi, 25)]
    hole = [(-r, 0.0)] + [(x, y) for x, y in arc[::-1]] + [(r, 0.0)]
    # the wall round the niche: dry stone, cut away where the arch stands
    plan = [o for o in masonry.courses(w, h, 401, rise=(0.13, 0.24)) if not inside(o.mean(0) - (w / 2, 0), r + 0.24, spring_y)]
    m.add("zb_rock", parts.stones(plan, 402).at(-w / 2, 0, 0))
    v, f = parts.kit.fill([(-w / 2, 0), (w / 2, 0), (w / 2, h), (-w / 2, h)], [hole[::-1]])
    m.add("zb_earth", parts.kit.oriented(np.c_[v, np.full(len(v), -0.04)], np.tile([0, 0, 1.0], (len(v), 1)), f))
    a = np.linspace(0, np.pi, n + 1)
    vous = []
    for k in range(n):  # wedge stones of the arch
        a0, a1 = a[k] + 0.012, a[k + 1] - 0.012
        q = [(r * np.cos(t), spring_y + r * np.sin(t)) for t in np.linspace(a0, a1, 4)] + [((r + 0.27 + 0.03 * (k % 2)) * np.cos(t), spring_y + (r + 0.27 + 0.03 * (k % 2)) * np.sin(t)) for t in np.linspace(a1, a0, 4)]
        vous.append(np.array(q)[::-1] if area(q) < 0 else np.array(q))
    for s in (-1, 1):  # its two legs
        for k in range(5):
            y0, y1 = k * spring_y / 5 + 0.008, (k + 1) * spring_y / 5 - 0.008
            x0, x1 = sorted((s * r, s * (r + 0.25 + 0.05 * (k % 2))))
            vous.append(np.array([(x0 + 0.02, y0), (x1 - 0.02, y0), (x1, y0 + 0.02), (x1, y1 - 0.02), (x1 - 0.02, y1), (x0 + 0.02, y1), (x0, y1 - 0.02), (x0, y0 + 0.02)]))
    m.add("zb_rock", parts.stones(vous, 403, deep=0.5, out=(0.006, 0.012), lean=0.006, skin=[3, 7, 0]).at(0, 0, 0.05))
    deep = 0.62
    under = grid(lambda u, t: np.stack([r * np.cos(u * np.pi), spring_y + r * np.sin(u * np.pi), -t * deep], -1), np.linspace(0, 1, 17), np.linspace(0, 1, 3), (0, -1, 0))
    m.add("zb_rubble", under, parts.face(deep, spring_y, ny=2).turned("y", 90).at(-r, spring_y / 2, -deep / 2), parts.face(deep, spring_y, ny=2).turned("y", -90).at(r, spring_y / 2, -deep / 2), parts.face(2 * r, spring_y + r, nx=2, ny=3).at(0, (spring_y + r) / 2, -deep))
    parts.coping(m, w + 0.1, 0.8, 405, (-w / 2 - 0.05, h - 0.02, 0.06), 0, thick=(0.10, 0.13), long=(0.7, 1.2), over=0.05)
    for s in (-1, 1):
        m.add("zb_rubble", parts.face(0.85, h, ny=3).turned("y", 90 * s).at(s * w / 2, h / 2, -0.43))
    m.add("zb_rubble", parts.face(w, h, nx=2, ny=2).turned("y", 180).at(0, h / 2, -0.84))
    # the trough, one long block, its rim polished by hands and muzzles
    T = [(0.0, 0.0, 1.75, 0.52, 0.48)]
    for x, z, tw, td, th in T:
        o = [(-tw / 2, 0), (tw / 2, 0), (tw / 2, td), (-tw / 2, td)]
        i = [(-tw / 2 + 0.09, 0.09), (tw / 2 - 0.09, 0.09), (tw / 2 - 0.09, td - 0.09), (-tw / 2 + 0.09, td - 0.09)]
        g = plate(o, th, 0.018, [i]).turned("x", -90)
        m.add("zb_trough", g.at(x, 0.0, z + td + 0.02))
    m.add("zb_water", card(1.60, 0.36, nx=3).turned("x", -90).at(0, 0.415, 0.28))
    m.add("zb_props", plain(tube(curve([(0, 0.98, -0.60), (0, 0.98, -0.1), (0, 0.97, 0.10), (0, 0.94, 0.15)], 0.03, 4), 0.022, 10), RUST))
    stream = grid(lambda u, t: np.stack([0.011 * np.cos(u * 2 * np.pi), 0.94 - t * t * 0.52, 0.15 + 0.10 * t + 0.011 * np.sin(u * 2 * np.pi)], -1), np.linspace(0, 1, 8), np.linspace(0, 1, 7), (0, 0, 1))
    m.add("zb_stream", stream)
    # the cup on its chain
    at = np.array([0.47, 1.16, 0.09])
    m.add("zb_props", plain(tube([at + (0, 0.02, -0.08), at + (0, 0.02, 0), at], 0.006, 6), IRON))
    pts = curve([at, at + (0.01, -0.16, 0.02), at + (-0.06, -0.33, 0.06), at + (-0.13, -0.30, 0.10)], 0.05, 6)
    for k, (p, q) in enumerate(zip(pts[:-1], pts[1:])):
        m.add("zb_props", plain(rod(p, q, 0.0028 if k % 2 else 0.0042, 4), STEEL))
    cup = lathe([(0.0, 0.002), (0.036, 0.0), (0.040, 0.004), (0.043, 0.078), (0.046, 0.082), (0.041, 0.080), (0.038, 0.008), (0.0, 0.006)], 18)
    m.add("zb_props", plain(cup, STEEL).turned("z", 14).at(*(at + (-0.17, -0.40, 0.11))))
    a = np.linspace(-1.35, 1.35, 9)
    m.add("zb_props", plain(tube(np.stack([0.040 + 0.030 * np.cos(a), 0.042 + 0.026 * np.sin(a), 0 * a], -1), 0.0035, 5), STEEL).turned("z", 14).at(*(at + (-0.17, -0.40, 0.11))))
    m.add("zb_signs", card(0.62, 0.30, (0.0, 0.5, 1.0, 1.0)).at(0.0, 2.22, 0.055))
    dust = lambda p, n, sh, mat: np.zeros(len(p))
    finish(m, rays=40, reach=0.8, dust=dust)


def inside(p, r, y0):
    return (abs(p[0]) < r and p[1] < y0) or np.hypot(p[0], p[1] - y0) < r


def area(q):
    q = np.array(q)
    x, y = q[:, 0], q[:, 1]
    return 0.5 * np.sum(x * np.roll(y, -1) - y * np.roll(x, -1))


def jugs(name):
    """By the spring: two white water canisters and a tall copper jug, the work of the village."""
    m = model(name)
    for x, z, yaw in ((0.0, 0.0, 12), (0.36, 0.10, -24)):
        b = box(0.26, 0.36, 0.17, 0.03)
        m.add("zb_props", plain(b, PALE).turned("y", yaw).at(x, 0.18, z), plain(lathe([(0.035, 0), (0.035, 0.05), (0.0, 0.055)], 12), NAVY).turned("y", yaw).at(x + 0.07, 0.355, z))
        m.add("zb_props", plain(tube(curve([(-0.08, 0.35, 0), (-0.06, 0.41, 0), (0.02, 0.41, 0), (0.03, 0.35, 0)], 0.03, 4), 0.011, 7), PALE).turned("y", yaw).at(x, 0, z))
    prof = [(0.0, 0.0), (0.085, 0.0), (0.09, 0.015), (0.075, 0.03), (0.12, 0.10), (0.155, 0.20), (0.15, 0.28), (0.10, 0.36), (0.055, 0.42), (0.045, 0.50), (0.062, 0.56), (0.066, 0.57), (0.058, 0.565), (0.04, 0.50)]
    j = plain(lathe(prof, 26), COPPER)
    h = plain(tube(curve([(0.05, 0.53, 0), (0.15, 0.52, 0), (0.185, 0.40, 0), (0.15, 0.26, 0)], 0.06, 5), 0.010, 7), COPPER)
    m.add("zb_props", j.at(-0.42, 0, 0.16), h.turned("y", 200).at(-0.42, 0, 0.16))
    finish(m, rays=36, reach=0.4)


def lamp_pole(name):
    """A crooked timber pole with a work lamp on an arm; foot at the origin, the lamp at (0.55, 4.25, 0) looking along +X and down."""
    m = model(name)
    m.add("zb_wood", log((0, -0.3, 0), (0.05, 4.7, 0.03), 0.075, 5, 3, 11))
    m.add("zb_wood", log((-0.1, 4.35, 0.0), (0.62, 4.42, 0.0), 0.03, 1, 4, 7))
    for a in (0.5, 2.5, 4.4):  # stones round its foot
        m.add("zb_rock", parts.stones([masonry._stone(-0.14, 0, 0.14, 0.2, np.random.default_rng(int(a * 10)), 0)], int(a * 7), deep=0.2, out=(0.03, 0.05)).at(0, -0.02, 0.17).turned("y", np.degrees(a)))
    head = join([plain(box(0.34, 0.24, 0.07, 0.012), IRON), plain(box(0.38, 0.02, 0.05, 0.004).at(0, 0.125, 0.03), IRON), plain(box(0.38, 0.02, 0.05, 0.004).at(0, -0.125, 0.03), IRON)] + [plain(box(0.018, 0.22, 0.03, 0.002).at(x, 0, -0.045), IRON) for x in np.linspace(-0.14, 0.14, 7)])
    m.add("zb_props", head.turned("x", 30).turned("y", 90).at(0.60, 4.25, 0))
    m.add("zb_props", plain(tube(curve([(0.52, 4.25, 0.18), (0.60, 4.38, 0.19), (0.60, 4.42, 0), (0.60, 4.38, -0.19), (0.52, 4.25, -0.18)], 0.06, 4), 0.010, 6), RUST))
    m.add("zb_props", plain(wire((0.55, 4.28, 0), (0.05, 4.6, 0.03), 0.10, 0.006), RUBBER), plain(wire((0.05, 4.6, 0.03), (-2.55, 3.55, 0.5), 0.16, 0.006), RUBBER))
    finish(m, rays=32, reach=0.5)


def lamp_glass(name):
    """The lit front of the work lamp."""
    m = model(name)
    m.add("zb_lamp", card(0.31, 0.21, (0, 0, 1, 1)).at(0, 0, 0.037).turned("x", 30).turned("y", 90).at(0.60, 4.25, 0))
    m.build({}, rays=0).save(parts.OUT)


BULBS = [(-10.2, 0), (-6.9, 1), (-3.6, 2), (-0.3, 3), (3.0, 4), (5.9, 5), (8.2, 6)]  # where the wire hangs from a beam


def wire_line():
    """The wire along the front of the hall, and where its bulbs hang."""
    pts, spots = [], []
    for (a, _), (b, _) in zip(BULBS[:-1], BULBS[1:]):
        t = np.linspace(0, 1, 9)
        y = 2.98 - 0.20 * 4 * t * (1 - t)
        pts.append(np.stack([np.full(9, HALL + 0.50), y, a + (b - a) * t], -1)[: -1 if b != BULBS[-1][0] else None])
        for q in (0.28, 0.74):
            spots.append((HALL + 0.50, 2.98 - 0.20 * 4 * q * (1 - q) - 0.06, a + (b - a) * q))
    return np.concatenate(pts), spots


def bulbs(name):
    """Bare bulbs on a wire along the hall: the wire and the sockets."""
    m = model(name)
    pts, spots = wire_line()
    m.add("zb_props", plain(tube(pts, 0.005, 5, caps=False), RUBBER))
    for x, y, z in spots:
        m.add("zb_props", plain(lathe([(0.0, 0.065), (0.016, 0.06), (0.018, 0.0), (0.014, -0.004), (0.0, -0.004)], 10), NIGHT).at(x, y, z))
    for z, _ in BULBS:
        m.add("zb_props", plain(rod((HALL + 0.50, 2.98, z), (HALL + 0.28, 3.22, z), 0.004, 4), IRON))
    finish(m, rays=16, reach=0.2)


def bulbs_lit(name):
    m = model(name)
    for x, y, z in wire_line()[1]:
        m.add("zb_bulb", lathe([(0.012, 0.0), (0.016, -0.02), (0.030, -0.048), (0.031, -0.062), (0.022, -0.080), (0.0, -0.088)], 12).at(x, y, z))
    m.build({}, rays=0).save(parts.OUT)


def saloon(name):
    """An old white four-door car of no make anybody could name: square, tidy, washed on Sundays. Nose toward +Z, wheels on y=0."""
    m = model(name)
    W, L = 1.60, 4.06
    # the body: one cross-section for each place along the car
    zs = np.array([-2.03, -1.98, -1.60, -1.05, -0.45, 0.25, 0.80, 1.30, 1.80, 1.99, 2.03])
    low = np.array([0.42, 0.30, 0.24, 0.23, 0.22, 0.22, 0.22, 0.23, 0.26, 0.32, 0.42])
    belt = np.array([0.80, 0.90, 0.935, 0.95, 0.95, 0.95, 0.935, 0.90, 0.855, 0.83, 0.78])
    half = np.array([0.72, 0.755, 0.785, 0.80, 0.80, 0.80, 0.80, 0.79, 0.77, 0.745, 0.71])

    def body(u, v):
        z = np.interp(u, np.linspace(0, 1, 41), np.interp(np.linspace(0, 1, 41), np.linspace(0, 1, 11), zs))
        a, b, w = np.interp(z, zs, low), np.interp(z, zs, belt), np.interp(z, zs, half)
        k = np.array([0, 0.10, 0.34, 0.52, 0.60, 0.82, 0.96, 1.0])
        side = np.array([0.90, 0.985, 1.0, 1.0, 0.985, 0.965, 0.93, 0.88])
        y = a + (b - a) * np.interp(v, np.linspace(0, 1, 8), k)
        return np.stack([w * np.interp(v, np.linspace(0, 1, 8), side), y, z], -1)

    us, vs = np.linspace(0, 1, 41), np.linspace(0, 1, 8)
    for s in (-1, 1):
        g = grid(lambda u, v: body(u, v) * [s, 1, 1], us, vs, (s, 0.1, 0))
        m.add("zb_props", plain(cut_wheels(g), CAR, 5))
    deck = lambda z0, z1, n: grid(lambda u, v: np.stack([(v * 2 - 1) * 0.88 * np.interp(z0 + (z1 - z0) * u, zs, half), np.interp(z0 + (z1 - z0) * u, zs, belt) + 0.022 * (1 - (v * 2 - 1) ** 2), z0 + (z1 - z0) * u], -1), np.linspace(0, 1, n), np.linspace(0, 1, 9), (0, 1, 0))
    m.add("zb_props", plain(deck(0.72, 2.03, 9), CAR, 5), plain(deck(-2.03, -1.12, 7), CAR, 5))
    ends = lambda z, i: grid(lambda u, v: np.stack([(u * 2 - 1) * half[i] * 0.9, low[i] + (belt[i] - low[i]) * v, np.full_like(u, z)], -1), np.linspace(0, 1, 3), np.linspace(0, 1, 3), (0, 0, np.sign(z)))
    m.add("zb_props", plain(ends(2.03, 10), CAR, 5), plain(ends(-2.03, 0), CAR, 5))
    # the cabin: glass all round, then roof and posts
    b = [(-0.70, 0.95, 0.80), (0.70, 0.95, 0.80), (0.72, 0.95, -1.22), (-0.72, 0.95, -1.22)]
    t = [(-0.54, 1.40, 0.22), (0.54, 1.40, 0.22), (0.56, 1.40, -0.78), (-0.56, 1.40, -0.78)]
    for i in range(4):
        j = (i + 1) % 4
        p = np.array([b[i], b[j], t[j], t[i]])
        n = unit(np.cross(p[1] - p[0], p[3] - p[0]))
        n = n if n @ (p.mean(0) - (0, 1.1, -0.2)) > 0 else -n
        m.add("zb_props", plain(parts.kit.oriented(p, [n] * 4, [(0, 1, 2), (0, 2, 3)]), GLASS))
    for i in range(4):
        m.add("zb_props", plain(tube([np.array(b[i]), np.array(t[i])], 0.028, 7), CAR, 5))
    for s in (-1, 1):
        m.add("zb_props", plain(tube([(s * 0.715, 0.95, -0.28), (s * 0.55, 1.40, -0.28)], 0.022, 6), CAR, 5), plain(tube([(s * 0.70, 0.955, 0.80), (s * 0.72, 0.955, -1.22)], 0.014, 6), CHROME))
    roof = grid(lambda u, v: np.stack([(u * 2 - 1) * (0.57 - 0.02 * np.abs(v * 2 - 1) ** 3), 1.405 + 0.045 * (1 - (u * 2 - 1) ** 2) * (1 - 0.6 * (v * 2 - 1) ** 4), 0.25 - 1.06 * v], -1), np.linspace(0, 1, 9), np.linspace(0, 1, 9), (0, 1, 0))
    m.add("zb_props", plain(roof, CAR, 5), plain(tube([(x, 1.40, z) for x, z in ((-0.565, 0.24), (0.565, 0.24), (0.58, -0.80), (-0.58, -0.80))], 0.022, 7, closed=True), CAR, 5))
    for z in (2.06, -2.06):
        m.add("zb_props", plain(box(1.56, 0.10, 0.07, 0.02).at(0, 0.44, z), CHROME))
        m.add("zb_props", plain(box(0.44, 0.10, 0.012, 0.002).at(0, 0.53 if z < 0 else 0.33, z + 0.02 * np.sign(z)), WHITE))
    for s in (-1, 1):
        m.add("zb_props", plain(lathe([(0.095, 0), (0.095, 0.02), (0.085, 0.03), (0.0, 0.045)], 20).turned("x", 90).at(s * 0.56, 0.655, 2.02), CHROME), plain(box(0.30, 0.13, 0.03, 0.006).at(s * 0.54, 0.70, -2.03), LAMPRED))
        m.add("zb_props", plain(box(0.02, 0.022, 3.5, 0.004).at(s * 0.800, 0.66, -0.02), CHROME), plain(box(0.06, 0.09, 0.14, 0.02).at(s * 0.80, 1.00, 0.56), NIGHT))
        for z in (-0.02, -0.80):
            m.add("zb_props", plain(box(0.025, 0.025, 0.14, 0.008).at(s * 0.80, 0.80, z), CHROME))
        for z in (1.27, -1.22):
            m.add("zb_props", plain(lathe([(0.20, -0.075), (0.28, -0.08), (0.295, -0.05), (0.298, 0.05), (0.28, 0.08), (0.20, 0.075)], 26, soft=40).turned("z", -90 * s).at(s * 0.69, 0.298, z), RUBBER))
            m.add("zb_props", plain(lathe([(0.20, 0.05), (0.19, 0.03), (0.12, 0.035), (0.08, 0.06), (0.0, 0.065)], 22, soft=40).turned("z", -90 * s).at(s * 0.69, 0.298, z), STEEL))
    m.add("zb_props", plain(box(0.78, 0.13, 0.02, 0.004).at(0, 0.655, 2.035), NIGHT))
    for y in (0.615, 0.645, 0.675, 0.70):
        m.add("zb_props", plain(box(0.76, 0.008, 0.02, 0.002).at(0, y, 2.045), CHROME))
    dust = lambda p, n, sh, mat: 0.45 * np.clip(1 - p[:, 1] / 0.5, 0, 1)
    finish(m, rays=32, reach=0.8, ground=0.8, dust=dust)


def cut_wheels(g):
    """Takes the triangles away where the wheel arches are."""
    c = g.p[g.t].mean(1)
    keep = np.ones(len(g.t), bool)
    for z in (1.27, -1.22):
        keep &= np.hypot(c[:, 2] - z, c[:, 1] - 0.30) > 0.335
    return Geo(g.p, g.n, g.t[keep], g.uv)


def sheep(name, seed, grazing=True):
    """One sheep, nose toward +Z: wool in curls, thin dark legs."""
    m, rng = model(name), np.random.default_rng(seed)
    a = np.linspace(0, 1, 13)
    wool = lambda u, v: np.stack([0.24 * np.sin(np.pi * u) ** 0.55 * np.cos(v * 2 * np.pi), 0.62 + 0.25 * np.sin(np.pi * u) ** 0.6 * np.sin(v * 2 * np.pi), (u - 0.5) * 0.98], -1) * (1 + 0.05 * np.sin(u * 40 + 5 * np.sin(v * 25)) * np.sin(v * 44))[..., None] + np.array([0, 0.0, 0])
    m.add("zb_props", plain(grid(wool, np.linspace(0.02, 0.98, 15), np.linspace(0, 1, 15), (0, 1, 0)), WOOL if seed % 3 else WOOL2))
    for x in (-0.12, 0.12):
        for z in (-0.30, 0.28):
            m.add("zb_props", plain(tube([(x, 0.50, z), (x, 0.26, z + 0.02), (x, 0.0, z)], [0.042, 0.026, 0.028], 6), FACE))
    neck, head = ((0, 0.52, 0.58), (0, 0.18, 0.78)) if grazing else ((0, 0.86, 0.60), (0, 0.98, 0.78))
    m.add("zb_props", plain(tube([(0, 0.68, 0.40), neck], [0.15, 0.10], 9), WOOL), plain(tube([neck, lerp(np.array(neck), np.array(head), 0.5), head], [0.085, 0.075, 0.045], 9), FACE))
    for s in (-1, 1):
        m.add("zb_props", plain(tube([np.array(neck) + (s * 0.06, 0.02, 0.02), np.array(neck) + (s * 0.17, -0.02, 0.0)], [0.03, 0.015], 5), FACE))
    finish(m, rays=16, reach=0.4)


def pen(name):
    """The shepherds' pen: welded pipe and wire, 9 x 6 m, and a low shed."""
    m = model(name)
    c = [(-4.5, -3), (4.5, -3), (4.5, 3), (-4.5, 3)]
    for (x0, z0), (x1, z1) in zip(c, c[1:] + c[:1]):
        n = int(np.hypot(x1 - x0, z1 - z0) / 1.5)
        for k in range(n):
            x, z = x0 + (x1 - x0) * k / n, z0 + (z1 - z0) * k / n
            m.add("zb_props", plain(rod((x, -0.3, z), (x, 1.15, z), 0.03, 6), RUST))
        for y in (0.35, 0.75, 1.12):
            m.add("zb_props", plain(rod((x0, y, z0), (x1, y, z1), 0.018, 5), RUST))
    m.add("zb_rubble", box(3.2, 1.7, 2.2, 0.02).mapped(None) if False else parts.kit.box(3.2, 1.7, 2.2, 0.02).at(-2.7, 0.85, -1.7))
    m.add("zb_props", plain(box(3.7, 0.05, 2.8, 0.01).turned("x", 6).at(-2.7, 1.78, -1.6), RUST))
    finish(m, rays=16, reach=0.8)


def kettlebells(name):
    """Three iron kettlebells and a pair of worn wrestling shoes at the foot of the steps."""
    m = model(name)
    for x, z, s in ((0, 0, 1.0), (0.34, 0.08, 0.88), (0.10, 0.36, 1.12)):
        r = 0.105 * s
        prof = [(0.0, 0.0), (r * 0.62, 0.0)] + [(r * np.cos(t), r * 0.86 + r * np.sin(t)) for t in np.linspace(-0.95, 1.40, 10)] + [(0.0, r * 1.84)]
        m.add("zb_props", plain(lathe(prof, 22), IRON).at(x, 0, z))
        t = np.linspace(-0.25, np.pi + 0.25, 12)
        m.add("zb_props", plain(tube(np.stack([r * 0.62 * np.cos(t), r * 1.95 + r * 0.60 * np.sin(t), 0 * t], -1), 0.017 * s, 8), IRON).turned("y", 30 * s * 3).at(x, 0, z))
    finish(m, rays=40, reach=0.3)


def cat(name):
    """A grey cat asleep on the wall, rolled up."""
    m = model(name)
    t = np.linspace(0, 1, 15)
    a = t * 4.6
    spine = np.stack([0.11 * np.cos(a), np.full(15, 0.065), 0.11 * np.sin(a)], -1)
    m.add("zb_props", plain(tube(spine, 0.075 * np.sin(np.pi * np.clip(t * 0.9 + 0.1, 0, 1)) ** 0.5 + 0.012, 11), STONEGREY))
    m.add("zb_props", plain(lathe([(0, -0.045), (0.035, -0.03), (0.045, 0), (0.035, 0.03), (0, 0.042)], 12).at(0.085, 0.085, -0.045), STONEGREY))
    for s in (-1, 1):
        m.add("zb_props", plain(lathe([(0.016, 0), (0.0, 0.032)], 4).at(0.085 + 0.02 * s, 0.118, -0.05), STONEGREY))
    tail = np.linspace(4.2, 6.4, 9)
    m.add("zb_props", plain(tube(np.stack([0.17 * np.cos(tail), np.full(9, 0.022), 0.17 * np.sin(tail)], -1), 0.018, 7), STONEGREY))
    finish(m, rays=32, reach=0.25)


HENS = [(0.5, 8.72, 40, RUST, 1), (1.15, 9.05, 205, WHITE, 1), (2.2, 8.60, 300, RUST, 0), (-1.5, 8.85, 95, RUST, 1)]  # x, z, yaw, colour, picks at the ground


def hens(name):
    """Four hens on the paving at the top of the lane. Their heads give way to the wind a little, so they are never quite still."""
    m = model(name)
    for x, z, yaw, color, picks in HENS:
        head = [(0, 0.135, 0.20), (0, 0.055, 0.245), (0, 0.022, 0.262)] if picks else [(0, 0.27, 0.15), (0, 0.345, 0.165), (0, 0.335, 0.215)]
        path = np.array([(0, 0.285, -0.20), (0, 0.255, -0.14), (0, 0.215, -0.05), (0, 0.205, 0.05), (0, 0.225, 0.12)] + head, float)
        parts_ = [plain(tube(path, np.array([0.012, 0.055, 0.092, 0.090, 0.060, 0.030, 0.024, 0.003]), 9), color),
                  plain(tube(np.array([(0, 0.26, -0.13), (0, 0.33, -0.21), (0, 0.39, -0.25)], float), np.array([0.045, 0.038, 0.006]), 6), NIGHT if color is RUST else color),
                  plain(box(0.006, 0.030, 0.034, 0.001).at(0, path[-2][1] + 0.026, path[-2][2] - 0.004), MADDER)]
        parts_ += [plain(rod((s * 0.035, 0.14, 0.0), (s * 0.035, 0.0, 0.012), 0.008, 4), APRICOT) for s in (-1, 1)]
        for g in parts_:
            m.add("zb_props", g.turned("y", yaw).at(x, -0.045, z))

    def held(p):
        out = np.full(len(p), 255.0)
        for x, z, yaw, _, _ in HENS:
            c, s = np.cos(np.radians(yaw)), np.sin(np.radians(yaw))
            dx, dz = p[:, 0] - x, p[:, 2] - z
            out = np.where(np.hypot(dx, dz) < 0.35, 255 - 75 * np.clip((dx * s + dz * c - 0.13) / 0.08, 0, 1), out)
        return out

    finish(m, rays=24, reach=0.3, wind=held)


def tea(name):
    """A low stool with a tin tray, a teapot and glasses, beside the bench."""
    m = model(name)
    m.add("zb_wood", board(0.42, 0.03, 0.30, 5).at(0, 0.34, 0))
    for x in (-0.16, 0.16):
        for z in (-0.10, 0.10):
            m.add("zb_wood", board(0.035, 0.33, 0.035, 1).at(x, 0.165, z))
    m.add("zb_props", plain(lathe([(0.0, 0.0), (0.135, 0.0), (0.148, 0.012), (0.144, 0.013), (0.13, 0.004), (0.0, 0.004)], 26), COPPER).at(0, 0.356, 0))
    pot = lathe([(0.0, 0.0), (0.045, 0.0), (0.066, 0.03), (0.070, 0.06), (0.052, 0.095), (0.030, 0.105), (0.030, 0.108), (0.012, 0.118), (0.010, 0.126), (0.0, 0.130)], 20)
    m.add("zb_props", plain(pot, ENAMEL).at(-0.05, 0.36, 0.0), plain(tube(curve([(-0.11, 0.40, 0), (-0.14, 0.42, 0), (-0.155, 0.46, 0)], 0.02, 3), [0.013] * 0 or 0.010, 7), ENAMEL))
    for x, z in ((0.06, 0.05), (0.07, -0.05)):
        m.add("zb_props", plain(lathe([(0.0, 0.0), (0.018, 0.0), (0.021, 0.03), (0.018, 0.05), (0.024, 0.075), (0.022, 0.075), (0.016, 0.05), (0.018, 0.03), (0.0, 0.006)], 14), WINE).at(x, 0.36, z))
    finish(m, rays=36, reach=0.3)
