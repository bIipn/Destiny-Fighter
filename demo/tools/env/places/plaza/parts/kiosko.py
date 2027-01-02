"""The bandstand: eight slim iron columns under a pointed roof, and the band's things while the band is at the birria stand.

Local coordinates: the middle of its floor at x = z = 0, the street at y = 0, the steps toward +X, toward the circle.
"""

from atlas import LIT
from parts.tools import *
from shapes import BIRD
from sizes import *

FLOOR = KIOSKO_Y
BEAM = KIOSKO_EAVE - 0.10  # the iron ring that carries the roof
CORNERS = np.radians(np.arange(22.5, 360, 45))  # azimuth from +X toward +Z
oct_ = lambda r, y=0.0: np.stack([r * np.cos(CORNERS), np.full(8, y), r * np.sin(CORNERS)], -1)


def side(i):
    """Turns things made in front of +Z (x along the side, z = 0 on the middle of it) to side i; side 7 is the one with the steps."""
    return 90 - 45 * (i + 1)


def on_side(g, i, r):
    """r: how far out the corner is; the side itself is nearer."""
    return g.at(0, 0, r * np.cos(np.pi / 8)).turned("y", side(i))


def scroll(r0=0.02, r1=0.13, turns=1.35, n=18, flip=1):
    """A curl of flat iron, from its tight middle outward. Ends at (0, 0), going up."""
    a = np.linspace(0, turns * 2 * np.pi, n)
    r = lerp(r0, r1, a / a[-1])
    p = np.stack([r * np.cos(a), r * np.sin(a)], -1)
    p = p - p[-1]
    return p * (flip, 1)


STRAP = [(-0.011, -0.003), (0.011, -0.003), (0.011, 0.003), (-0.011, 0.003)]


def strap(p, z=0.0, section=STRAP):
    """Flat iron bent along p, lying in the plane z."""
    p = np.asarray(p, float)
    return sweep(section, np.c_[p, np.full(len(p), z)], up=(0, 0, 1))


def column():
    """Cast iron: a foot with eight sides, a thin shaft with rings, a crown of leaves. Stands on the floor of the bandstand."""
    m, h = Model("kiosko_post"), BEAM - FLOOR
    iron = [lathe([(0.0, 0), (0.15, 0.0), (0.15, 0.06), (0.125, 0.08), (0.115, 0.50), (0.135, 0.53), (0.135, 0.57), (0.085, 0.62), (0.060, 0.66)], 8, soft=20)]
    iron.append(lathe([(0.060, 0.66), (0.074, 0.69), (0.074, 0.72), (0.055, 0.75), (0.052, 1.55), (0.066, 1.57), (0.066, 1.60), (0.050, 1.63), (0.045, h - 0.42), (0.062, h - 0.40), (0.062, h - 0.36), (0.048, h - 0.34), (0.056, h - 0.24), (0.092, h - 0.10), (0.115, h - 0.08), (0.115, h - 0.03), (0.090, h)], 12))
    for a in range(0, 360, 60):  # leaves of the capital
        leaf = np.array([(0.0, -0.30), (0.022, -0.22), (0.026, -0.14), (0.012, -0.09), (-0.012, -0.09), (-0.026, -0.14), (-0.022, -0.22)])
        iron.append(plate(leaf, 0.008, 0.002).bent(lambda p: np.stack([p[:, 0], p[:, 1], p[:, 2] + 0.055 + 2.2 * np.maximum(p[:, 1] + 0.26, 0) ** 2], -1)).at(0, h, 0).turned("y", a))
    props(m, "green", *iron)
    baked(m)


def ironwork():
    """Railing below, a frieze of hoops and brackets with curls above: one of each, for every side of the eight (the steps have no railing)."""
    L = 2 * KIOSKO_POST * np.sin(np.pi / 8) - 0.16  # between two columns
    rail, lace = [], []
    for y, w, d in ((0.93, 0.052, 0.022), (0.80, 0.020, 0.012), (0.10, 0.026, 0.014)):
        rail.append(box(L, d, w, 0.004).at(0, y, 0))
    n = 15
    for i in range(n + 1):
        x = -L / 2 + L * i / n
        rail.append(rod((x, 0.10, 0), (x, 0.92 if i % 3 == 0 else 0.80, 0), 0.0075, 5))
    for i in range(n // 3):
        x = -L / 2 + L * (i * 3 + 1.5) / n
        for s in (-1, 1):
            rail.append(strap(scroll(0.012, 0.050, 1.25, 10, s) + (x + s * 0.004, 0.835)))
            q = scroll(0.012, 0.050, 1.25, 10, s)
            rail += [strap(np.c_[q[:, 0] + x + s * 0.06, -q[:, 1] + 0.42]), strap(np.c_[q[:, 0] + x + s * 0.06, q[:, 1] + 0.48])]
    for y in (-0.05, -0.34):
        lace.append(box(L + 0.10, 0.030, 0.030, 0.004).at(0, y, 0))
    k = 9
    for i in range(k):
        x, a = -L / 2 + L * (i + 0.5) / k, np.radians(np.arange(0, 360, 30))
        lace.append(sweep(STRAP, np.stack([x + 0.105 * np.cos(a), -0.195 + 0.105 * np.sin(a), 0 * a], -1), up=(0, 0, 1), closed_path=True))
        for b in (45, 135):
            d = np.array([np.cos(np.radians(b)), np.sin(np.radians(b))]) * 0.10
            lace.append(rod((x - d[0], -0.195 - d[1], 0), (x + d[0], -0.195 + d[1], 0), 0.006, 4))
    for s in (-1, 1):  # brackets
        a = np.radians(np.linspace(180, 90, 8))
        arc = np.stack([0.62 * np.cos(a) + 0.62, 0.62 * np.sin(a) - 0.98], -1)
        lace.append(strap(np.c_[s * (arc[:, 0] - L / 2 - 0.03), arc[:, 1]], 0, [(-0.016, -0.005), (0.016, -0.005), (0.016, 0.005), (-0.016, 0.005)]))
        q = scroll(0.02, 0.095, 1.4, 14)
        lace.append(strap(np.c_[s * (q[:, 0] - L / 2 + 0.27), q[:, 1] - 0.50]))
        q = scroll(0.015, 0.055, 1.4, 12)
        lace.append(strap(np.c_[s * (-q[:, 0] - L / 2 + 0.07), q[:, 1] - 0.66]))
    for name, parts in (("kiosko_rail", rail), ("kiosko_lace", lace)):
        m = Model(name)
        props(m, "green", *parts)
        baked(m)


def baked(m):
    finish(m, {}, rays=24, reach=0.5, ground=0.4, dust=weather(0.3, 0.3)).save(PLAZA)


def base(m):
    r = KIOSKO_R
    wall = oct_(r - 0.10)[:, [0, 2]]
    for i in range(8):
        L = 2 * (r - 0.10) * np.sin(np.pi / 8)
        m.add("pl_rose", on_side(plate(rect(L, 0.80, 0.0, 1, 0, 0.50), 0.12, 0.004, extra=lattice(-L / 2 + 0.2, L / 2 - 0.2, 0.2, 0.8, 0.5)), i, r - 0.16))
        if i != 7:  # a raised frame of stone, and an iron grille so that the cellar can breathe
            frame_ = plate(rect(L - 0.50, 0.56, 0.02, 2, 0, 0.53), 0.05, 0.012, holes=[rect(L - 0.72, 0.36, 0.02, 2, 0, 0.53)])
            m.add("pl_cut", on_side(frame_, i, r - 0.03))
            if i % 2:
                props(m, "black", on_side(card(0.50, 0.26).at(0, 0.53, 0), i, r - 0.045))
                props(m, "iron", *[on_side(rod((x, 0.40, 0), (x, 0.66, 0), 0.008, 5), i, r - 0.01) for x in np.linspace(-0.22, 0.22, 7)])
    for sec, y, out in ((FOOT, 0.0, -0.10), ([(-0.05, 0), (0.06, 0), (0.09, 0.05), (0.09, 0.13), (0.05, 0.15), (-0.30, 0.15)], FLOOR - 0.15, -0.06)):
        m.add("pl_cut", sweep(sec, oct_(r + out, y)[::-1], closed_path=True))
    a = np.linspace(0, 1, 7)
    deck = [lerp(0, 1, k)[..., None] * oct_(r - 0.06, FLOOR)[[i, (i + 1) % 8]] for i in range(8) for k in (a[:, None] * np.ones(2),)]
    for d in deck:
        m.add("pl_tilefloor", oriented(d.reshape(-1, 3), np.tile([0, 1.0, 0], (14, 1)), quads(7, 2)))
    del wall
    # seven steps of stone toward the circle, between two low walls
    n, x0 = 6, r * np.cos(np.pi / 8) - 0.06
    for i in range(n):
        y = FLOOR * (n - i) / (n + 1)
        m.add("pl_cut", box(0.36, FLOOR / (n + 1), 1.90, 0.018, 2).at(x0 + 0.17 + i * 0.30, y - FLOOR / (n + 1) / 2, 0))
    for s in (-1, 1):
        m.add("pl_rose", plate([(x0, 0), (x0 + 2.05, 0), (x0 + 2.05, 0.22), (x0 + 0.10, FLOOR + 0.10), (x0, FLOOR + 0.10)], 0.20, 0.015).at(0, 0, s * 1.06))
        m.add("pl_cut", sweep([(-0.13, 0), (0.13, 0), (0.13, 0.05), (-0.13, 0.06)], [(x0 + 2.10, 0.20, s * 1.06), (x0 + 0.10, FLOOR + 0.09, s * 1.06), (x0 - 0.02, FLOOR + 0.09, s * 1.06)]))
        m.add("pl_cut", blocks(0.34, 0.44, 0.34, 0.44, 0.02, 7 + s).at(x0 + 2.16, 0, s * 1.06), lathe([(0.10, 0), (0.17, 0.10), (0.16, 0.20), (0.08, 0.30), (0.0, 0.32)], 14).at(x0 + 2.16, 0.44, s * 1.06))
        p = [(x0 + 2.0, 0.30, s * 0.99), (x0 + 2.0, 1.02, s * 0.99), (x0 + 0.12, FLOOR + 0.92, s * 0.99), (x0 - 0.10, FLOOR + 0.92, s * 0.99)]
        props(m, "green", tube(curve(p, 0.10), 0.018, 7), *[rod((x0 + x, lerp(FLOOR + 0.10, 0.28, (x - 0.1) / 1.9), s * 0.99), (x0 + x, lerp(FLOOR + 0.90, 1.0, (x - 0.1) / 1.9), s * 0.99), 0.008, 5) for x in np.linspace(0.25, 1.85, 8)])


ROOF = [(KIOSKO_R + 0.62, KIOSKO_EAVE), (KIOSKO_R + 0.10, KIOSKO_EAVE + 0.20), (KIOSKO_R - 0.75, KIOSKO_EAVE + 0.62), (KIOSKO_R - 1.60, KIOSKO_EAVE + 1.22), (KIOSKO_R - 2.45, KIOSKO_EAVE + 1.98), (0.28, KIOSKO_TOP - 0.10)]


def roof(m):
    r, y = np.array(ROOF).T
    rings = [oct_(a, b) for a, b in zip(r, y)]
    rings = [np.vstack([q, q[:1]]) for q in rings]
    ln = np.r_[0, np.cumsum(np.hypot(np.diff(r), np.diff(y)))]
    for i in range(8):
        n_ = np.array([np.cos(CORNERS[i] + np.pi / 8), 0, np.sin(CORNERS[i] + np.pi / 8)])
        u = np.linspace(0, 1, 6)
        P = np.stack([q[i] + (q[i + 1] - q[i]) * u[:, None] for q in rings])
        w = np.array([np.linalg.norm(q[1] - q[0]) for q in rings])
        uv = np.stack([(u - 0.5) * w[:, None] / 3.0 + 0.31 * i, np.broadcast_to(-ln[:, None] / 3.0, (len(r), 6))], -1)
        sl = np.gradient(y, r)
        N = np.stack([n_ * (-s) + (0, 1, 0) for s in np.clip(sl, -3, -0.05)])
        N = np.broadcast_to(unit(N)[:, None], P.shape)
        m.add("pl_tiles", oriented(P.reshape(-1, 3), N.reshape(-1, 3), quads(len(r), 6), uv.reshape(-1, 2)))
        m.add("pl_wood", oriented((P * (1, 1, 1) - (0, 0.07, 0))[:5].reshape(-1, 3), -N[:5].reshape(-1, 3), quads(5, 6)))
        rib = np.stack([q[i] for q in rings]) + (0, 0.03, 0)
        props(m, "clay", tube(rib, np.linspace(0.075, 0.045, len(rib)), 7))
        m.add("pl_wood", tube(np.stack([q[i] for q in rings])[:5] - (0, 0.10, 0), 0.05, 4))
    eave = oct_(KIOSKO_R + 0.60, KIOSKO_EAVE - 0.03)
    props(m, "green", sweep([(-0.02, -0.05), (0.03, -0.05), (0.07, 0.02), (0.07, 0.05), (-0.02, 0.05)], eave[::-1], closed_path=True))
    props(m, "green", sweep([(-0.05, -0.06), (0.05, -0.06), (0.05, 0.06), (-0.05, 0.06)], oct_(KIOSKO_POST, BEAM + 0.05)[::-1], closed_path=True))
    L = np.linalg.norm(eave[1] - eave[0])  # a hem of cut tin along the eave
    k = int(L / 0.21)
    w = L / k
    hem_ = [(-L / 2, 0.0)] + [q for i in range(k) for q in ((-L / 2 + i * w + 0.004, -0.08), (-L / 2 + (i + 0.22) * w, -0.145), (-L / 2 + (i + 0.5) * w, -0.20), (-L / 2 + (i + 0.78) * w, -0.145), (-L / 2 + (i + 1) * w - 0.004, -0.08))] + [(L / 2, 0.0)]
    for i in range(8):
        props(m, "green", on_side(plate(hem_[::-1], 0.006, 0.0).at(0, KIOSKO_EAVE - 0.06, 0), i, KIOSKO_R + 0.61))
    t = KIOSKO_TOP
    props(m, "green", lathe([(0.30, t - 0.14), (0.32, t - 0.06), (0.16, t + 0.02), (0.07, t + 0.12), (0.06, t + 0.22), (0.16, t + 0.34), (0.17, t + 0.42), (0.10, t + 0.54), (0.03, t + 0.62), (0.022, t + 1.10), (0.0, t + 1.12)], 14))
    props(m, "iron", plate(np.array(BIRD) * (1.0, -1.0) * 1.1 + (0, t + 1.18), 0.012, 0.003).turned("y", 35))


def lamps(m):
    """A bare lamp in the middle, bulbs along the eave, and two horns that play the band's record while the band eats."""
    props(m, "cable", rod((0, KIOSKO_EAVE + 1.5, 0), (0, KIOSKO_EAVE - 0.30, 0), 0.008, 5))
    props(m, "green", lathe([(0.24, 0.0), (0.23, 0.02), (0.07, 0.12), (0.04, 0.20), (0.0, 0.21)], 18).at(0, KIOSKO_EAVE - 0.42, 0))
    m.add("pl_lit", lathe([(0.0, -0.10), (0.05, -0.08), (0.06, -0.03), (0.03, 0.04), (0.0, 0.05)], 12).mapped_box(LIT["bulb"]).at(0, KIOSKO_EAVE - 0.42, 0))
    u0, v0, u1, v1 = LIT["bulb"]
    drop = lathe([(0.0, -0.080), (0.033, -0.045), (0.0, 0.01)], 6)
    drop.uv = np.tile([(u0 + u1) / 2, (v0 + v1) / 2], (len(drop.p), 1))
    eave = oct_(KIOSKO_R + 0.66, KIOSKO_EAVE - 0.09)
    for i in range(8):
        a, b = eave[i], eave[(i + 1) % 8]
        for t in (np.arange(7) + 0.5) / 7:
            m.add("pl_lit", drop.at(*(a + (b - a) * t)))
            props(m, "cable", bar(a + (b - a) * t + (0, -0.02, 0), a + (b - a) * t + (0, 0.04, 0), 0.026))
    for z in (-1, 1):
        c = np.array([KIOSKO_POST * np.cos(np.pi / 8) + 0.16, BEAM - 0.62, z * KIOSKO_POST * np.sin(np.pi / 8)])
        horn = join([lathe([(0.20, 0.30), (0.19, 0.28), (0.12, 0.17), (0.075, 0.08), (0.055, 0.0), (0.055, -0.14), (0.0, -0.15)][::-1], 18), lathe([(0.0, 0.10), (0.05, 0.10), (0.075, 0.17), (0.19, 0.295), (0.20, 0.30)][::-1], 18).inside_out()])
        props(m, "steel", horn.turned("z", -98).turned("y", -z * 16).at(*c))
        props(m, "iron", rod(c + (-0.14, 0.02, 0), c + (-0.02, 0.02, 0), 0.014, 6))


def kiosko():
    m = Model("kiosko")
    base(m)
    roof(m)
    lamps(m)
    finish(m, {"pl_rose": 4.0, "pl_cut": 2.0, "pl_tilefloor": 1.6, "pl_wood": 2.0}, rays=32, reach=1.3, ground=0.4, dust=weather(0.5, 0.5)).save(PLAZA)


MODELS = {"kiosko": kiosko, "kiosko_post": column, "kiosko_iron": ironwork}
