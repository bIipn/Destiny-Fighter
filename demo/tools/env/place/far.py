"""Everything beyond the trucks: poles and wires, fence, brush, the highway, and the oilfield on the horizon."""

from kit import *
from place.atlas import cell, sign, sign_size
from place.props import paint, plank_layout


def silhouettes(m, **k):
    return m.build({"steel": box_layout(2.0), "*": box_layout(1.5)}, tint=lambda p, n, mat: np.zeros(len(p)), **k)


# ---------------------------------------------------------------- power line
POLE_TOP = 9.6
WIRES = [(-1.05, POLE_TOP - 0.28), (0.0, POLE_TOP + 0.22), (1.05, POLE_TOP - 0.28), (0.12, 7.35), (0.14, 6.10)]  # x and height of each wire


def power_pole(name, transformer=True):
    m = Model(name)
    m.add("bark", lathe([(0.155, 0.0), (0.145, 3.0), (0.120, 7.0), (0.100, POLE_TOP), (0.0, POLE_TOP + 0.03)], 12, 60, uv=(1, 3.2, 0)))
    m.add("wood", box(2.45, 0.11, 0.09, 0.006).at(0, POLE_TOP - 0.45, 0.13))
    for s in (1, -1):
        m.add("steel", rod((0.0, POLE_TOP - 1.05, 0.12), (s * 0.70, POLE_TOP - 0.49, 0.13), 0.012, 5))
    pin = lathe([(0.012, 0), (0.012, 0.06), (0.045, 0.065), (0.040, 0.10), (0.052, 0.105), (0.040, 0.15), (0.022, 0.17), (0.0, 0.175)], 9)
    for x, y in WIRES[:3]:
        m.add("props", paint(pin.at(x, y - 0.17, 0.13 if x else 0.0), "insulator"))
    if transformer:
        can = lathe([(0.0, 0.0), (0.20, 0.0), (0.205, 0.03), (0.205, 0.72), (0.215, 0.73), (0.215, 0.77), (0.16, 0.80), (0.0, 0.81)], 16, 40)
        m.add("props", paint(can.at(0, 7.65, 0.40), "grey"))
        m.add("steel", box(0.10, 0.10, 0.14, 0.01).at(0, 7.82, 0.17), box(0.10, 0.10, 0.14, 0.01).at(0, 8.28, 0.17))
        for s in (1, -1):
            m.add(
                "props",
                paint(
                    lathe([(0.02, 0), (0.035, 0.03), (0.022, 0.06), (0.035, 0.09), (0.022, 0.12), (0.010, 0.17)], 8).at(s * 0.09, 8.45, 0.40),
                    "insulator",
                ),
            )
        m.add(
            "cable",
            tube(curve([(0.09, 8.62, 0.40), (0.35, 8.95, 0.34), (1.05, POLE_TOP - 0.30, 0.14)], 0.2, 3), 0.006, 4, caps=False),
            tube(curve([(-0.09, 8.62, 0.40), (-0.18, 8.2, 0.55), (0.10, 7.38, 0.16)], 0.2, 3), 0.006, 4, caps=False),
        )
        m.add("props", paint(rod((-0.62, POLE_TOP - 0.95, 0.20), (-0.55, POLE_TOP - 0.55, 0.24), 0.018, 6), "insulator"))
    m.add("signs", card(0.16, 0.16, sign("high_voltage")).at(0, 2.1, 0.152))
    return m.build({"wood": plank_layout(1.2), "steel": box_layout(1.0)}, rays=16, reach=0.8, tint=lambda p, n, mat: np.zeros(len(p)))


def pole_span(name, length=38.0):
    """The wires from one pole to the next, running along +Z."""
    m = Model(name)
    for i, (x, y) in enumerate(WIRES):
        m.add("cable", wire((x, y, 0.13), (x, y, length + 0.13), [0.62, 0.55, 0.66, 0.85, 1.05][i], 0.0065 if i < 4 else 0.011, 4, 18))
    return m.build({}, rays=0, tint=lambda p, n, mat: np.zeros(len(p)))


def bulb_string(name, length=8.0, count=9):
    """A sagging cord of bare bulbs along +X from the origin."""
    m = Model(name)
    t = np.linspace(0, 1, 25)
    sag = 0.16
    cord = np.stack([length * t, -sag * 4 * t * (1 - t), 0 * t], -1)
    m.add("cable", tube(cord, 0.006, 5, caps=False))
    for f in (np.arange(count) + 0.5) / count:
        x, y = length * f, -sag * 4 * f * (1 - f)
        m.add("cable", lathe([(0.0, -0.075), (0.017, -0.075), (0.017, -0.02), (0.006, 0.0)], 8).at(x, y, 0))
        m.add("bulb", lathe([(0.0, -0.165), (0.018, -0.160), (0.030, -0.135), (0.026, -0.105), (0.014, -0.075)], 10, 60).at(x, y, 0))
    return m.build({}, rays=0, tint=lambda p, n, mat: np.zeros(len(p)))


# ---------------------------------------------------------------- fence, brush
def fence(name, length=12.0):
    """Barbed wire on steel posts with a cedar post at the start; runs along +X."""
    m = Model(name)
    rng = np.random.default_rng(6)
    m.add("bark", tube([(0, -0.2, 0), (0.02, 0.6, 0.01), (-0.01, 1.42, 0)], [0.062, 0.058, 0.050], 8).mapped_box((0, 0, 1, 1)))
    for i in range(1, 4):
        x = length * i / 4
        m.add(
            "steel",
            plate(
                [(-0.018, 0), (0.018, 0), (0.018, 0.004), (0.003, 0.004), (0.003, 0.03), (-0.003, 0.03), (-0.003, 0.004), (-0.018, 0.004)],
                1.55,
                0.0005,
            )
            .turned("x", -90)
            .turned("z", rng.uniform(-3, 3))
            .at(x, 0.62, 0),
        )
    for y in (0.35, 0.65, 0.95, 1.25):
        n = 24
        t = np.linspace(0, 1, n + 1)
        p = np.stack([length * t, y - 0.015 * np.abs(np.sin(t * np.pi * 4)) + rng.normal(0, 0.003, n + 1), rng.normal(0, 0.003, n + 1)], -1)
        m.add("cable", tube(p, 0.0032, 3, caps=False))
        for x in np.arange(0.1, length, 0.24):
            m.add("cable", rod((x, y - 0.022, -0.012), (x + 0.006, y + 0.020, 0.012), 0.0018, 3))
    return m.build({"steel": box_layout(1.0)}, rays=0, tint=lambda p, n, mat: np.zeros(len(p)))


LEAVES = {"creosote": (0.0, 0.0, 0.5, 0.5), "mesquite": (0.5, 0.0, 1.0, 0.5), "grass": (0.0, 0.5, 0.5, 1.0), "twigs": (0.5, 0.5, 1.0, 1.0)}


def leaf_card(kind, size, rng):
    """A bent card with leaves on it, growing up from the origin."""
    g = card(size, size, LEAVES[kind], 1, 2).at(0, size / 2, 0)
    bend = rng.uniform(0.1, 0.35)
    return g.bent(lambda p: np.stack([p[:, 0], p[:, 1], p[:, 2] + bend * p[:, 1] ** 2 / size], -1))


def creosote(name, seed=1, h=1.35):
    """Thin grey stems fanning out of one root, small dark leaves at the ends."""
    m = Model(name)
    rng = np.random.default_rng(seed)
    for i in range(17):
        a, lean = rng.uniform(0, 2 * np.pi), rng.uniform(0.18, 0.85)
        L = h * rng.uniform(0.75, 1.12)
        d = np.array([np.sin(a) * lean, 1.0, np.cos(a) * lean])
        p = [np.array([0.05 * np.sin(a), 0, 0.05 * np.cos(a)])]
        for k in range(4):
            p.append(p[-1] + unit(d + rng.normal(0, 0.16, 3)) * L / 4)
        m.add("bark", tube(p, np.linspace(0.010, 0.003, 5), 3, caps=False).mapped_box((0, 0, 0.2, 1)))
        for k in range(7):
            q = lerp(p[2], p[4], rng.uniform(0, 1.05))
            m.add(
                "plants",
                leaf_card("creosote", rng.uniform(0.26, 0.40), rng).turned("x", rng.uniform(-40, 55)).turned("y", rng.uniform(0, 360)).at(*q),
            )
    return m.build({}, rays=24, reach=0.7, ground=0.5, tint=lambda p, n, mat: np.ones(len(p)))


def mesquite(name, seed=3):
    """A low crooked tree: three trunks, a flat airy crown."""
    m = Model(name)
    rng = np.random.default_rng(seed)

    def grow(p, d, L, r, level):
        pts = [p]
        for k in range(4):
            d = unit(d + rng.normal(0, 0.20, 3) + np.array([0, 0.04, 0]))
            pts.append(pts[-1] + d * L / 4)
        m.add("bark", tube(pts, np.linspace(r, r * 0.62, 5), 7 if level == 0 else 5 if level == 1 else 3, caps=False).mapped_box((0, 0, 1, 1)))
        if level < 2:
            for k in range(4):
                q = pts[2 + k % 3]
                side = unit(np.cross(d, rng.normal(0, 1, 3)))
                grow(q, unit(d * 0.7 + side * 0.8 + np.array([0, 0.10, 0])), L * 0.62, r * 0.55, level + 1)
        else:
            for k in range(8):
                q = lerp(pts[1], pts[4], rng.uniform(0, 1.1))
                m.add(
                    "plants",
                    leaf_card("mesquite", rng.uniform(0.34, 0.52), rng).turned("x", rng.uniform(-70, 120)).turned("y", rng.uniform(0, 360)).at(*q),
                )

    for a in (0.3, 2.3, 4.4):
        grow(np.array([0.10 * np.sin(a), -0.05, 0.10 * np.cos(a)]), unit(np.array([np.sin(a) * 0.65, 1.0, np.cos(a) * 0.65])), 1.55, 0.085, 0)
    return m.build({}, rays=16, reach=1.2, ground=0.4, tint=lambda p, n, mat: np.ones(len(p)))


def grass(name, seed=5):
    """A patch of dead grass, half a metre across."""
    m = Model(name)
    rng = np.random.default_rng(seed)
    for i in range(16):
        a, r = rng.uniform(0, 6.28), 0.26 * np.sqrt(rng.random())
        m.add(
            "plants",
            leaf_card("grass", rng.uniform(0.22, 0.40), rng)
            .turned("x", rng.uniform(-14, 14))
            .turned("y", rng.uniform(0, 360))
            .at(r * np.sin(a), -0.01, r * np.cos(a)),
        )
    return m.build({}, rays=16, reach=0.3, ground=0.7, tint=lambda p, n, mat: np.ones(len(p)))


def tumbleweed(name, seed=8, r=0.38):
    """A dry ball of branches that all start from one stem, bend outward and curl round each other."""
    m = Model(name)
    rng = np.random.default_rng(seed)

    def branch(start, r1, bend, n, thick):
        """From a point out to radius r1, turning about the middle of the ball on the way."""
        r0 = np.linalg.norm(start)
        d, s = start / r0, unit(np.cross(start, rng.normal(0, 1, 3)))
        t = np.linspace(0, 1, n)[:, None]
        a = bend * t**1.4
        p = (d * np.cos(a) + np.cross(s, d) * np.sin(a)) * lerp(r0, r1, np.sin(t * 1.5))
        m.add("bark", tube(p, np.linspace(thick, thick * 0.35, n), 3, caps=False).mapped_box((0, 0, 0.15, 1)))
        return p

    for i in range(30):
        main = branch(unit(rng.normal(0, 1, 3)) * 0.03, r * rng.uniform(0.86, 1.0), rng.uniform(0.5, 1.5), 7, 0.0046)
        for k in range(5):
            branch(main[rng.integers(2, 6)], r * rng.uniform(0.88, 1.06), rng.uniform(0.35, 1.1), 5, 0.0024)
    for i in range(44):
        d = unit(rng.normal(0, 1, 3))
        flat = leaf_card("twigs", rng.uniform(0.17, 0.25), rng).turned("x", rng.uniform(-20, 20)).turned("z", rng.uniform(0, 360))
        flat = flat.turned("x", -np.degrees(np.arcsin(d[1]))).turned("y", np.degrees(np.arctan2(d[0], d[2])))
        m.add("plants", flat.at(*(d * r * rng.uniform(0.50, 0.74))))
    for gs in m.parts.values():
        gs[:] = [g.at(0, r * 0.95, 0) for g in gs]
    return m.build({}, rays=20, reach=0.4, ground=0.5, tint=lambda p, n, mat: np.ones(len(p)))


# ---------------------------------------------------------------- the oilfield, far off
def pumpjack(name):
    """The nodding donkey, seen against the sky. It faces +Z; 7.5 m tall."""
    m = Model(name)
    S = "steel"
    for s in (1, -1):
        m.add(S, box(0.25, 0.35, 8.2, 0.02).at(s * 0.75, 0.32, 0))
        m.add(S, rod((s * 0.95, 0.5, 1.6), (s * 0.18, 5.6, 0.5), 0.10, 6), rod((s * 0.95, 0.5, -0.9), (s * 0.18, 5.6, 0.3), 0.08, 6))
        m.add(
            S,
            plate([(-0.35, -0.35), (0.35, -0.55), (0.55, 0.9), (-0.15, 1.1)], 0.16, 0.02).turned("y", 90).scaled(1, 1.2, 1.2).at(s * 0.70, 1.9, -2.3),
        )
        m.add(S, rod((s * 0.52, 1.6, -2.4), (s * 0.45, 5.15, -2.7), 0.055, 5))
    for y in np.arange(1.0, 5.2, 0.5):
        w = lerp(0.95, 0.18, (y - 0.5) / 5.1)
        m.add(S, rod((w, y, lerp(1.6, 0.5, (y - 0.5) / 5.1)), (-w, y, lerp(1.6, 0.5, (y - 0.5) / 5.1)), 0.025, 4))
    beam = [box(0.32, 0.55, 6.6, 0.02)]
    a = np.linspace(-0.62, 0.62, 9)
    head = [(3.15 + 0.95 * np.cos(q), 1.62 * np.sin(q) - 0.35) for q in a] + [(3.1, 0.6), (3.1, -0.75)]
    beam.append(plate(head, 0.34, 0.02).turned("y", -90))
    m.add(S, *[g.turned("x", 9).at(0, 5.85, 0.35) for g in beam])
    m.add(
        S,
        rod((0.12, 0.8, 4.35), (0.12, 4.9, 4.45), 0.012, 4),
        rod((-0.12, 0.8, 4.35), (-0.12, 4.9, 4.45), 0.012, 4),
        lathe([(0.0, 0.0), (0.16, 0.0), (0.16, 0.5), (0.09, 0.55), (0.09, 1.1), (0.0, 1.1)], 8).at(0, 0, 4.35),
    )
    m.add(S, box(1.1, 1.0, 1.5, 0.05).at(0, 1.1, -3.2), box(1.9, 0.10, 3.0, 0.02).at(0, 0.5, -2.6))
    return silhouettes(m, rays=16, reach=2.0)


def tank_battery(name):
    """Five steel tanks in a row with a catwalk and stairs, and a separator."""
    m = Model(name)
    r, h = 1.85, 6.1
    for i in range(5):
        x = (i - 2) * 4.2
        m.add(
            "tank",
            lathe(
                [
                    (r, 0.0),
                    (r, 2.0),
                    (r + 0.03, 2.02),
                    (r, 2.04),
                    (r, 4.0),
                    (r + 0.03, 4.02),
                    (r, 4.04),
                    (r, h),
                    (0.25, h + 0.42),
                    (0.25, h + 0.55),
                    (0, h + 0.55),
                ],
                28,
                40,
                uv=(3, 1, 0),
            ).at(x, 0, 0),
        )
        m.add("steel", tube(curve([(x, h + 0.5, 0), (x, h + 0.95, 0), (x + 1.2, h + 0.95, 0)], 0.15, 3), 0.05, 6))
    m.add(
        "steel",
        box(19.5, 0.05, 0.9, 0.01).at(0, h - 0.05, r + 0.55),
        rod((-9.7, h + 1.0, r + 0.98), (9.7, h + 1.0, r + 0.98), 0.03, 5),
        rod((-9.7, h + 0.5, r + 0.98), (9.7, h + 0.5, r + 0.98), 0.025, 5),
    )
    for x in np.linspace(-9.7, 9.7, 11):
        m.add("steel", rod((x, h, r + 0.98), (x, h + 1.0, r + 0.98), 0.025, 5))
    for s in (0.98, 0.12):
        m.add("steel", box(0.05, 0.25, 9.3, 0.01).turned("y", 90).turned("z", 41).at(-9.7 - 3.5, h / 2 - 0.05, r + s))
    for k in range(20):
        t = (k + 0.5) / 20
        m.add("steel", box(0.26, 0.03, 0.86, 0.004).at(-9.7 - 7.0 * (1 - t), h * t, r + 0.55))
    m.add("tank", lathe([(0.0, 0.0), (0.5, 0.15), (0.6, 0.4), (0.6, 3.6), (0.5, 3.85), (0.0, 4.0)], 16, 60, uv=(1, 1, 0)).at(12.0, 0.6, 0.5))
    return silhouettes(m, rays=16, reach=2.5)


FLARE_TOP = 27.0


def flare_stack(name):
    """The pole the flame stands on (the game draws the flame at FLARE_TOP)."""
    m = Model(name)
    m.add(
        "steel",
        lathe(
            [
                (0.42, 0.0),
                (0.42, 0.4),
                (0.24, 0.5),
                (0.22, FLARE_TOP - 2.2),
                (0.34, FLARE_TOP - 2.1),
                (0.36, FLARE_TOP - 0.1),
                (0.30, FLARE_TOP),
                (0.0, FLARE_TOP - 0.3),
            ],
            12,
            40,
        ),
    )
    for a in (0.4, 2.5, 4.6):
        for y, d in ((FLARE_TOP * 0.62, 14.0), (FLARE_TOP * 0.90, 18.0)):
            m.add("cable", rod((0.2 * np.sin(a), y, 0.2 * np.cos(a)), (d * np.sin(a), 0, d * np.cos(a)), 0.02, 3))
    m.add(
        "steel",
        rod((0.35, 0.3, 0), (0.30, FLARE_TOP - 1.0, 0), 0.05, 5),
        lathe([(0, 0), (0.9, 0.2), (1.0, 0.6), (1.0, 2.6), (0.9, 3.0), (0, 3.2)], 14, 60).at(3.2, 0.4, 1.5),
    )
    return silhouettes(m, rays=0)


# ---------------------------------------------------------------- the highway
ROAD_W = 11.0


def highway(name, length=420.0):
    """Two lanes and shoulders running along +Z through the origin, on a low bank."""
    m = Model(name)
    z = np.linspace(-length / 2, length / 2, 43)
    x = np.array([-ROAD_W / 2, -3.7, -0.4, 0.4, 3.7, ROAD_W / 2])
    fn = lambda a, b: np.stack([a, 0.14 - 0.012 * np.abs(a), b], -1)
    g = grid(fn, x, z, (0, 1, 0))
    g.uv = np.stack([0.5 + g.p[:, 0] / ROAD_W, g.p[:, 2] / 12.0], -1)
    m.add("asphalt", g)
    for s in (1, -1):
        b = grid(lambda a, q: np.stack([s * (ROAD_W / 2 + a * 1.6), 0.075 - 0.14 * a, q], -1), [0, 1], z, (0, 1, 0))
        b.uv = np.stack([0.5 + 0.5 * s * 0.98 + 0 * b.p[:, 0], b.p[:, 2] / 12.0], -1)
        m.add("asphalt", b)
    return m.build({}, rays=0, tint=lambda p, n, mat: np.zeros(len(p)))


def road_sign(name, art="road_name", width=2.9):
    """A sign on two posts, facing +Z."""
    m = Model(name)
    w, h = sign_size(art)
    h = width * h / w
    y = 1.9 + h / 2
    m.add("signs", card(width, h, sign(art)).at(0, y, 0.022))
    m.add("steel", plate(rect(width, h, 0.06), 0.012, 0.003).at(0, y, 0.012))
    for x in ((-width * 0.30, width * 0.30) if width > 1.2 else (0,)):
        m.add("steel", box(0.075, y + h / 2, 0.05, 0.004).at(x, (y + h / 2) / 2 - 0.05, -0.025))
    return m.build({"steel": box_layout(1.0)}, rays=0, tint=lambda p, n, mat: np.zeros(len(p)))
