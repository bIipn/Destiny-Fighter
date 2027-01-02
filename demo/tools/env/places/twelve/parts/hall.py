"""The floor of the hall: the way in with its tunnel and wall of light, tables with monitors, cameras, and the truss over the ring."""

from parts.tools import *


def hall():
    """The dark floor round the platform and the wall at the foot of the first tier."""
    s = Sheet("hall")
    az = np.arange(0, 361, 7.5)
    r = np.array([6.9, 8.5, 10.5, 12.5, 15.0, 18.0, 21.1])
    p = ringed(r, 0 * r + HALL, az)
    q = p.reshape(-1, 3)
    shade = np.clip(0.35 + 0.65 * smooth(7.0, 8.2, np.hypot(q[:, 0], q[:, 2])), 0, 1)
    s.add("tw_floor", q, (0, 1, 0), q[:, [0, 2]] / 3.0, np.c_[shade, 0 * shade + 1, 0 * shade], t=quads(len(r), len(az)))
    gap = np.degrees(WALK / 21.1)
    az = np.arange(90 + gap, 450 - gap + 0.1, (360 - 2 * gap) / 64)
    wall = ringed([21.1, 21.1], [HALL, 1.25], az)
    a = np.radians(az)
    s.add("tw_concrete", wall.reshape(-1, 3), np.tile(np.stack([-np.sin(a), 0 * a, -np.cos(a)], -1), (2, 1)), np.stack([np.tile(a * 21.1 / 2, 2), np.repeat([1.2, 0.0], len(a))], -1), np.c_[np.repeat([0.45, 0.9], len(a)), np.ones(2 * len(a)), np.zeros(2 * len(a))], t=quads(2, len(az)))
    return s.save()


def barrier():
    """Two metres of crowd barrier with a cloth over it, along X."""
    m = Model("barrier")
    m.add("tw_steel", tube(curve([(-0.98, 0.02, 0), (-0.98, 1.08, 0), (0.98, 1.08, 0), (0.98, 0.02, 0)], 0.10, 4), 0.019, 8))
    m.add("tw_cloth", card(1.92, 0.98, nx=8, ny=2).at(0, 0.56, 0.021), card(1.92, 0.98, nx=8, ny=2).turned("y", 180).at(0, 0.56, -0.021))
    for x in (-0.8, 0.8):
        m.add("tw_steel", box(0.05, 0.03, 0.55, 0.005).at(x, 0.015, 0))
    return finish(m, {"tw_steel": 0.5, "tw_cloth": 1.0}).save(HOME)


def stage():
    """The end of the way in: a wall of light over the mouth of the tunnel. +Z looks at the ring, z = 0 is the face of the wall."""
    m = Model("stage")
    w, h, y0 = 15.0, 5.0, 2.45  # the wall of light
    m.add("tw_wall_lit", card(w, h, nx=6, ny=2).at(0, y0 + h / 2 - 0.0, 0.02))
    m.add("tw_dark", box(w + 0.3, h + 0.3, 0.30, 0).at(0, y0 + h / 2, -0.16))
    for x in (-1, 1):  # the sides of the mouth, and dark cloth beside them
        m.add("tw_dark", box(0.35, 3.66, 1.2, 0.01).at(x * (WALK + 0.18), HALL + 1.83, -0.45))
        m.add("tw_drape", drape(5.3, 3.62).at(x * (WALK + 0.35 + 2.65), HALL + 1.81, -0.05))
        m.add("tw_strip_lit", box(0.05, 3.55, 0.03, 0).at(x * (WALK + 0.025), HALL + 1.79, 0.17))
    m.add("tw_strip_lit", box(2 * WALK, 0.05, 0.03, 0).at(0, HALL + 3.56, 0.17))
    return finish(m, {"tw_dark": 1.0}, rays=24, ground=0.5).save(HOME)


def drape(w, h, fold=0.34, deep=0.07, seed=1):
    """Cloth that hangs in folds, seen from +Z."""
    rng = np.random.default_rng(seed)
    n = int(w / fold) * 6
    ph = np.cumsum(rng.uniform(0.7, 1.3, n + 1)) / 6 * 2 * np.pi
    x = np.linspace(-w / 2, w / 2, n + 1)
    z = deep * np.sin(ph) * rng.uniform(0.8, 1.1)
    p = np.stack([np.tile(x, 2), np.repeat([h / 2, -h / 2], n + 1), np.r_[z * 0.8, z * 1.15]], -1)
    d = np.gradient(z, x)
    nrm = unit(np.stack([-d, 0 * d, 1 + 0 * d], -1))
    return oriented(p, np.tile(nrm, (2, 1)), quads(2, n + 1), np.stack([np.tile(x / 1.0, 2), np.repeat([0.0, h], n + 1)], -1))


def tunnel():
    """A dark corridor with a white light deep inside. Its mouth is at z = 0, it leads to -Z; 3.5 m wide, 2.9 m high, floor at y = 0."""
    s = Sheet("tunnel")
    w, h = WALK, 2.9
    z = np.array([0, -1.5, -3.5, -6, -9, -12])
    lit = np.array([0.10, 0.12, 0.20, 0.38, 0.70, 1.0])  # how much of the light at the end reaches this far
    for p0, p1, n in (((-w, 0), (-w, h), (1, 0, 0)), ((w, 0), (w, h), (-1, 0, 0)), ((-w, h), (w, h), (0, -1, 0)), ((-w, 0), (w, 0), (0, 1, 0))):
        a, b = np.c_[np.tile(p0, (len(z), 1)), z], np.c_[np.tile(p1, (len(z), 1)), z]
        p = np.concatenate([a, b])
        s.add("tw_tunnel_lit", p, n, np.stack([np.tile(0.02 + 0.46 * lit, 2), np.repeat([0.75 if n[1] == 0 else 0.25, 0.98 if n[1] == 0 else 0.45], len(z))], -1), (1, 1, 0), t=quads(2, len(z)))
    c = card(2 * w, h, (0.52, 0.02, 0.98, 0.98)).at(0, h / 2, -12)
    s.add("tw_tunnel_lit", c.p, c.n, c.uv, (1, 1, 0), t=c.t)
    return s.save()


def table():
    """A table for two with a black cloth, two monitors turned away from the ring, papers, water. The people sit at -Z and look toward +Z."""
    m, rng = Model("table"), np.random.default_rng(4)
    w, d, h = 2.40, 0.70, 0.74
    m.add("tw_cloth", box(w, 0.03, d, 0.008).at(0, h, 0), card(w, h, nx=12).at(0, h / 2, d / 2), card(d, h, nx=3).turned("y", 90).at(w / 2, h / 2, 0), card(d, h, nx=3).turned("y", -90).at(-w / 2, h / 2, 0))
    for x in (-0.62, 0.55):
        a = rng.uniform(-9, 9)
        screen = [box(0.56, 0.34, 0.028, 0.006).at(0, 0.30, 0), box(0.20, 0.16, 0.03, 0.01).at(0, 0.29, 0.022), box(0.05, 0.16, 0.03, 0.005).at(0, 0.08, 0.025), box(0.24, 0.014, 0.17, 0.005).at(0, 0.007, 0.01)]
        m.add("tw_plastic", *[g.turned("y", a).at(x, h + 0.016, 0.10) for g in screen])
        m.add("tw_monitor_lit", card(0.53, 0.30).turned("y", 180).at(0, 0.30, -0.0155).turned("y", a).at(x, h + 0.016, 0.10))
        m.add("tw_paper", card(0.21, 0.297).turned("x", -90).turned("y", a * 2).at(x + 0.02, h + 0.018, -0.18))
    for x in (-0.05, 1.05):
        m.add("tw_bottle", tube([(x, h + 0.015, 0), (x, h + 0.16, 0), (x, h + 0.19, 0), (x, h + 0.21, 0)], [0.032, 0.032, 0.014, 0.014], 10))
    return finish(m, {"tw_cloth": 1.0, "tw_plastic": 0.4, "tw_paper": 0.3, "tw_bottle": 0.3}).save(HOME)


def riser():
    """A low stage for tables or a camera: 1 m wide along X, 1.9 m deep, its top at y = 0."""
    m = Model("riser")
    m.add("tw_dark", box(1.0, 0.05, 1.9, 0.004).at(0, -0.025, 0))
    m.add("tw_cloth", card(1.0, 1.2, nx=4).at(0, -0.62, 0.945))
    return finish(m, {"tw_dark": 1.0, "tw_cloth": 1.0}, rays=0).save(HOME)


def truss_piece(a, b, size=0.40, bay=0.40, r=0.025, slim=0.012):
    """Four long tubes and the slanting ones between them, from a to b."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    f = unit(b - a)
    s = unit(np.cross((0, 1.0, 0), f)) * size / 2
    u = np.array([0, size / 2, 0])
    q = [s + u, u - s, -s - u, s - u]
    g = [tube([a + k, b + k], r, 6, caps=False) for k in q]
    n = max(1, int(round(np.linalg.norm(b - a) / bay)))
    for i in range(n):
        p0, p1 = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
        for k in range(4):
            x, y = (q[k], q[(k + 1) % 4]) if i % 2 else (q[(k + 1) % 4], q[k])
            g.append(bar(p0 + x, p1 + y, slim))
    return join(g)


def truss():
    """Twelve straight pieces of truss over the ring, with cables along them and hoists above."""
    m = Model("truss")
    o = corners(TRUSS_R)
    for a, b in zip(o, np.roll(o, -1, 0)):
        m.add("tw_alu", truss_piece((a[0], TRUSS_Y, a[1]), (b[0], TRUSS_Y, b[1])))
    for x, z in o[::3]:
        m.add("tw_dark", box(0.26, 0.5, 0.22, 0.02).at(x, TRUSS_Y + 1.4, z), rod((x, TRUSS_Y + 0.2, z), (x, ROOF, z), 0.008, 4))
    return finish(m, {"tw_alu": 0.5, "tw_dark": 1.0}, rays=0).save(HOME)


def lamp():
    """One big lamp: a black housing with a yoke, its glass toward +Z."""
    m = Model("lamp")
    m.add("tw_dark", lathe([(0.02, -0.30), (0.13, -0.30), (0.17, -0.22), (0.185, 0.0), (0.20, 0.08), (0.20, 0.12), (0.185, 0.12)], 20).turned("x", 90))
    m.add("tw_lamp_lit", disc(0.185, 20).at(0, 0, 0.09))
    m.add("tw_dark", tube(curve([(-0.24, 0, 0), (-0.24, 0.34, 0), (0.24, 0.34, 0), (0.24, 0, 0)], 0.05), 0.014, 6))
    return finish(m, {"tw_dark": 1.0}, rays=0).save(HOME)


MODELS = {f.__name__: f for f in (hall, barrier, stage, tunnel, table, riser, truss, lamp)}
