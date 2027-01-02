"""The floor of the hall: the way in with its tunnel and wall of light, tables with monitors, cameras, and the truss over the ring."""

from parts.tools import *


def hall():
    """The dark floor round the platform and the wall at the foot of the first tier."""
    s = Sheet("hall")
    az = np.arange(0, 361, 7.5)
    r = np.array([7.1, 8.2, 9.4, 10.8, 12.5, 15.0, 18.0, 21.1])
    p = ringed(r, 0 * r + HALL, az)
    q = p.reshape(-1, 3)
    shade = np.clip(0.35 + 0.65 * smooth(7.2, 8.4, np.hypot(q[:, 0], q[:, 2])), 0, 1)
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
    for x, v in ((-w / 4, 0.0), (w / 4, 0.5)):  # its two halves lie one above the other in the picture
        m.add("tw_wall_lit", card(w / 2, h, (0.002, v + 0.002, 0.998, v + 0.498), nx=3, ny=2).at(x, y0 + h / 2, 0.02))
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
    for x in (-0.98, 0.20):  # a small lamp on a bent neck over the papers
        m.add("tw_plastic", tube(curve([(x, h + 0.015, 0.12), (x, h + 0.40, 0.12), (x, h + 0.42, -0.10), (x, h + 0.33, -0.12)], 0.12, 5), 0.008, 6), lathe([(0.012, 0.05), (0.052, 0.0), (0.056, 0.0)], 12).at(x, h + 0.30, -0.12))
        m.add("tw_strip_lit", disc(0.046, 12).turned("x", 180).at(x, h + 0.303, -0.12))
    return finish(m, {"tw_cloth": 1.0, "tw_plastic": 0.4, "tw_paper": 0.3, "tw_bottle": 0.3}).save(HOME)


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
        m.add("tw_truss", truss_piece((a[0], TRUSS_Y, a[1]), (b[0], TRUSS_Y, b[1])))
    for x, z in o[::3]:
        m.add("tw_dark", box(0.26, 0.5, 0.22, 0.02).at(x, TRUSS_Y + 1.4, z), rod((x, TRUSS_Y + 0.2, z), (x, ROOF, z), 0.008, 4))
    return finish(m, {"tw_truss": 0.5, "tw_dark": 1.0}, rays=0).save(HOME)


def lamp():
    """One big lamp on the truss: a black housing with a yoke, its glass toward +Z and down at the canvas."""
    m = Model("lamp")
    down = np.degrees(np.arctan2(TRUSS_Y - 1.5, TRUSS_R))
    m.add("tw_head", lathe([(0.02, -0.30), (0.13, -0.30), (0.17, -0.22), (0.185, 0.0), (0.20, 0.08), (0.20, 0.12), (0.185, 0.12)], 20).turned("x", 90).turned("x", down))
    m.add("tw_lamp_lit", disc(0.185, 20).at(0, 0, 0.10).turned("x", down))
    m.add("tw_halo_lit", card(2.4, 2.4).at(0, 0, 0.082).turned("x", down))
    m.add("tw_head", tube(curve([(-0.24, 0, 0), (-0.24, 0.34, 0), (0.24, 0.34, 0), (0.24, 0, 0)], 0.05), 0.014, 6))
    return finish(m, {"tw_head": 1.0}, rays=0).save(HOME)


def corner():
    """What a corner team has beside it on the walkway: a stool, a bucket with ice and bottles, towels, a case. +Z is outward."""
    m = Model("corner")
    m.add("tw_vinyl", lathe([(0.0, 0.475), (0.150, 0.475), (0.168, 0.460), (0.168, 0.435), (0.150, 0.425), (0.0, 0.425)], 18))
    for a in (30, 150, 270):
        x, z = spot(a, 1)
        m.add("tw_alu", tube([(x * 0.10, 0.43, z * 0.10), (x * 0.20, 0.0, z * 0.20)], 0.011, 6))
    m.add("tw_towel", box(0.30, 0.050, 0.22, 0.018).turned("y", 14).at(0.01, 0.50, 0.0), box(0.27, 0.040, 0.20, 0.016).turned("y", 3).at(0.0, 0.545, 0.01))
    m.add("tw_bucket", lathe([(0.0, 0.01), (0.125, 0.01), (0.155, 0.28), (0.164, 0.285), (0.164, 0.265), (0.150, 0.262), (0.140, 0.215), (0.0, 0.215)], 18).at(0.46, 0, 0.06))
    for x, z, a in ((0.42, 0.08, 8), (0.51, 0.02, -11), (0.48, 0.12, 4)):
        m.add("tw_bottle", tube([(0, 0.0, 0), (0, 0.15, 0), (0, 0.18, 0), (0, 0.205, 0)], [0.034, 0.034, 0.015, 0.015], 10).turned("z", a).at(x, 0.19, z))
    m.add("tw_towel", drape(0.24, 0.30, 0.10, 0.012, 3).turned("y", 180).at(0.46, 0.145, -0.105))
    m.add("tw_plastic", box(0.44, 0.24, 0.22, 0.02).turned("y", 9).at(-0.44, 0.12, 0.08))
    m.add("tw_alu", *[box(0.035, 0.045, 0.012, 0.003).turned("y", 9).at(-0.44 + x, 0.17, -0.035) for x in (-0.12, 0.12)])
    return finish(m, {"tw_vinyl": 0.6, "tw_towel": 0.4, "tw_plastic": 0.4, "tw_bottle": 0.3, "tw_alu": 0.5, "tw_bucket": 0.5}, ground=0.5).save(HOME)


def camera():
    """A television camera on its column, looking over the canvas through a gap in the pads. -Z is toward the ring; who works it stands at +Z."""
    m = Model("camera")
    y = 1.50
    m.add("tw_plastic", lathe([(0.0, 0.03), (0.26, 0.03), (0.27, 0.06), (0.10, 0.10), (0.075, 0.14), (0.070, 0.95), (0.055, 0.96), (0.050, y - 0.16), (0.09, y - 0.15), (0.09, y - 0.11), (0, y - 0.11)], 18))
    m.add("tw_plastic", box(0.15, 0.20, 0.36, 0.018).at(0, y, 0.10), box(0.11, 0.07, 0.20, 0.012).at(0, y + 0.135, 0.06), box(0.17, 0.12, 0.05, 0.01).at(0, y + 0.02, 0.305))
    m.add("tw_dark", lathe([(0.0, 0.0), (0.050, 0.0), (0.055, 0.06), (0.066, 0.10), (0.066, 0.20), (0.078, 0.24), (0.082, 0.30), (0.074, 0.30), (0.060, 0.26), (0, 0.25)], 16).turned("x", -90).at(0, y + 0.005, -0.08))
    m.add("tw_monitor_lit", card(0.15, 0.095).at(0, y + 0.145, 0.235), card(0.05, 0.018, (0.1, 0.1, 0.2, 0.2)).turned("y", 180).at(0, y + 0.185, -0.045))
    m.add("tw_dark", box(0.19, 0.13, 0.03, 0.006).at(0, y + 0.145, 0.215))
    for x in (-1, 1):
        m.add("tw_steel", tube(curve([(x * 0.08, y - 0.12, 0.10), (x * 0.20, y - 0.14, 0.24), (x * 0.24, y - 0.26, 0.56)], 0.08, 4), 0.012, 6))
    m.add("tw_plastic", tube(curve([(0.05, y - 0.05, 0.33), (0.10, y - 0.60, 0.42), (0.14, 0.06, 0.34), (0.50, 0.012, 0.50), (1.10, 0.012, 0.42)], 0.25, 5), 0.011, 6))
    return finish(m, {"tw_plastic": 0.4, "tw_dark": 1.0, "tw_steel": 0.5}, ground=0.5).save(HOME)


def beam(up, across):
    """A beam of light in the haze, from a lamp on the truss out over the seats: two crossed sheets that only tint what lies behind them. Never toward the men."""

    def make():
        s, long = Sheet("beam_%d" % up), 17.0
        d = np.array([np.sin(np.radians(across)) * np.cos(np.radians(up)), np.sin(np.radians(up)), np.cos(np.radians(across)) * np.cos(np.radians(up))])
        a = unit(np.cross(d, (0, 1.0, 0)))
        t = np.linspace(0, 1, 7)
        for q in (a, np.cross(a, d)):
            w = 0.20 + 2.3 * t
            p = np.stack([d * long * t[:, None] - q * w[:, None], d * long * t[:, None] + q * w[:, None]], 0).reshape(-1, 3)
            s.add("tw_beam_lit", p, np.cross(d, q), np.stack([np.repeat([0.01, 0.99], len(t)), np.tile(t * 0.985 + 0.005, 2)], -1), (1, 1, 1), t=quads(2, len(t)))
        return s.save()

    return make


MODELS = {f.__name__: f for f in (hall, barrier, stage, tunnel, table, truss, lamp, corner, camera)}
MODELS.update(beam_12=beam(12, 18), beam_27=beam(27, -14), beam_44=beam(44, 6))
