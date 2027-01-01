"""Things standing or lying about the lot, on the ground at the origin. A function with a name returns a finished model,
one without returns parts that become part of something bigger (the icehouse)."""

from kit import *
from place.atlas import cell, piece, sign

P = "props"


def paint(g, name, tint=False):
    """Colour a whole shape with one swatch, spreading the swatch over it so its scratches show."""
    u0, v0, u1, v1 = cell(name)
    lo, size = g.p.min(0), np.maximum(np.ptp(g.p, axis=0), 1e-6)
    q = (g.p - lo) / size.max()
    a = q[:, 0] * 0.8 + q[:, 2] * 0.55
    b = q[:, 1] * 0.8 + q[:, 2] * 0.35
    a, b = a / max(a.max(), 1e-6), b / max(b.max(), 1e-6)
    return g.mapped(np.stack([lerp(u0, u1, a), lerp(v1, v0, b)], -1))


def label(g, name):
    """Wrap a label once around a lathed shape (which must carry its own 0..1 layout)."""
    u0, v0, u1, v1 = cell(name, 0.012)
    return g.uv_to(u0, v0, u1, v1)


def skin(g, name, long=0.63):
    """The painted side of a cooler: the left part of its picture on both long sides, readable from either, the rest on the ends."""
    u0, v0, u1, v1 = piece(name, 3)
    lo, size = g.p.min(0), np.maximum(np.ptp(g.p, axis=0), 1e-6)

    def place(p, k):
        x, y, z = ((p - lo) / size).T
        u = {0: long + (1 - long) * (1 - z), 1: long + (1 - long) * z, 2: long * x, 3: long * (1 - x), 4: long * x}[k]
        return np.stack([lerp(u0, u1, u), lerp(v1, v0, y if k < 4 else 0 * y + 0.02)], -1)

    ways = np.array([(1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1), (0, -1, 0)], float)  # nobody sees the top, the lid is on it
    return by_axis(g, lambda n: np.argmax(n @ ways.T, 1), place)


def lid_skin(g):
    """Its lid, painted from above; the rim takes the outermost pixels."""
    u0, v0, u1, v1 = piece("cooler_lid", 3)
    lo, size = g.p.min(0), np.maximum(np.ptp(g.p, axis=0), 1e-6)
    q = (g.p - lo) / size
    return g.mapped(np.stack([lerp(u0, u1, q[:, 0]), lerp(v0, v1, 1 - q[:, 2])], -1))


def finish(m, rays=40, reach=0.35, ground=0.6, dust=0.35, tinted=()):
    def dirt(p, n, shade, mat):
        return np.clip(dust * (0.9 * smooth(0.12, 0.0, p[:, 1]) + 0.35 * smooth(0.6, 1.0, n[:, 1]) + 0.5 * (1 - shade)), 0, 1)

    return m.build(
        {"*": box_layout(1.0)}, rays=rays, reach=reach, ground=ground, dust=dirt, tint=lambda p, n, mat: np.full(len(p), float(mat in tinted))
    )


# ---------------------------------------------------------------- things to drink from and sit on
def cooler(name, body="red", big=False):
    """A hard cooler with a hinged lid, moulded handles and a drain plug. The lid's top is the seat: 0.45 m."""
    m = Model(name)
    w, d, h = (0.78, 0.44, 0.45) if big else (0.62, 0.38, 0.38)
    base = box(w - 0.03, h - 0.062, d - 0.03, 0.028, 2).at(0, (h - 0.072) / 2, 0)  # its foot 5 mm into the gravel
    taper = base.bent(lambda p: p * np.stack([0.955 + 0.045 * p[:, 1] / h, np.ones(len(p)), 0.94 + 0.06 * p[:, 1] / h], -1))
    lid = box(w, 0.070, d, 0.022, 2).at(0, h - 0.038, 0)
    recess = plate(rect(w - 0.12, d - 0.10, 0.03), 0.006, 0.0025).turned("x", -90).at(0, h - 0.001, 0)
    m.add(P, skin(taper, "cooler_" + body), lid_skin(lid), lid_skin(recess))
    m.add(P, paint(box(w - 0.02, 0.012, d - 0.02, 0.003).at(0, h - 0.079, 0), "black"))
    for s in (1, -1):
        m.add(P, paint(box(0.030, 0.045, d * 0.52, 0.010, 1).at(s * (w / 2 - 0.004), h - 0.135, 0), "white"))
        m.add(P, paint(box(0.075, 0.018, 0.030, 0.005).at(s * w * 0.27, h - 0.040, -d / 2 - 0.004), "black"))
    m.add(P, paint(box(0.055, 0.075, 0.016, 0.006, 1).at(0, h - 0.085, d / 2 + 0.002), "white"))
    m.add(P, paint(lathe([(0.017, 0), (0.017, 0.012), (0.010, 0.016), (0, 0.016)], 10).turned("z", -90).at(w / 2 - 0.028, 0.055, 0.08), "white"))
    return finish(m)


def bottle_shape():
    """A long-neck beer bottle, 0.23 m tall."""
    glass = lathe(
        [
            (0.0, 0.004),
            (0.024, 0.002),
            (0.0295, 0.007),
            (0.0305, 0.014),
            (0.0305, 0.118),
            (0.0285, 0.136),
            (0.0215, 0.155),
            (0.0150, 0.172),
            (0.0135, 0.190),
            (0.0132, 0.214),
        ],
        14,
        50,
    )
    lip = lathe([(0.0132, 0.214), (0.0148, 0.215), (0.0148, 0.226), (0.0118, 0.230), (0.0105, 0.229)], 12, 40)
    wrap = lathe([(0.0310, 0.036), (0.0310, 0.106)], 14, uv=(1, 1, 0))
    neck = lathe([(0.0158, 0.173), (0.0141, 0.196)], 12, uv=(1, 0.30, 0))
    return glass, lip, wrap, neck


def bottles(name, art, glass="brown_glass", lying=False):
    m = Model(name)
    g, lip, wrap, neck = bottle_shape()
    parts = [paint(g, glass), paint(lip, glass), label(wrap, art), label(neck, art)]
    for p in parts:
        m.add(P, p.turned("x", 90).turned("y", 25).at(0, 0.031, 0) if lying else p)
    return finish(m, reach=0.12)


def can_shape(n=14, rows=2):
    """rows: how many rings of points the wall gets, for cans that are bent afterwards."""
    wall = [(0.0332, y) for y in np.linspace(0.012, 0.108, rows)]
    side = lathe([(0.0245, 0.000), (0.0265, 0.004), *wall, (0.0270, 0.119)], n, 40, uv=(1, 1, 0))
    top = lathe([(0.0270, 0.119), (0.0272, 0.1215), (0.0255, 0.1215), (0.0245, 0.1165), (0.0, 0.1165)], n, 40)
    tab = plate(rect(0.014, 0.024, 0.006), 0.0015, 0.0004).turned("x", -90).at(0, 0.1185, 0.004)
    return side, top, tab


def can(name, art, crushed=False):
    m = Model(name)
    side, top, tab = can_shape(rows=5 if crushed else 2)
    parts = [label(side, art), paint(top, "alu"), paint(tab, "alu")]
    if crushed:

        def crush(p):
            y = p[:, 1] / 0.12
            k = 1 - 0.42 * np.exp(-(((y - 0.5) / 0.22) ** 2)) * (0.6 + 0.4 * np.sin(np.arctan2(p[:, 0], p[:, 2]) * 2))
            return np.stack([p[:, 0] * k + 0.010 * np.sin(y * 4), p[:, 1] * 0.86, p[:, 2] * k], -1)

        parts = [q.bent(crush).turned("x", 88).turned("y", 40).at(0, 0.031, 0) for q in parts]
    for q in parts:
        m.add(P, q)
    return finish(m, reach=0.12)


def phone_cup(name):
    """The lot's sound system: a phone leaning in a plastic cup, screen up."""
    m = Model(name)
    cup = lathe([(0.030, 0.0), (0.046, 0.115), (0.0485, 0.117), (0.0485, 0.121), (0.0455, 0.121), (0.029, 0.004), (0, 0.004)], 20, 35)
    m.add(P, paint(cup, "cup"))
    body = box(0.066, 0.135, 0.0085, 0.004, 1)
    screen = card(0.060, 0.126).uv_to(*cell("phone", 0.01)).at(0, 0, 0.0046)
    lean = lambda g: g.turned("x", -28).at(0, 0.114, -0.021)  # wedged where the cup gets too narrow for it
    m.add(P, paint(lean(body), "black"))
    m.add("phone_screen", lean(screen))
    return finish(m, reach=0.12)


# ---------------------------------------------------------------- lot furniture
def folding_chair(name):
    """The steel kind every church hall owns."""
    m = Model(name)
    r = 0.0105
    for s in (1, -1):
        x = 0.215 * s
        m.add(P, paint(tube(curve([(x, 0.0, 0.215), (x, 0.43, 0.02), (x, 0.80, -0.155)], 0.12, 4), r, 7), "enamel"))
        m.add(P, paint(tube(curve([(x * 0.90, 0.0, -0.245), (x * 0.90, 0.435, 0.145)], 0, 1), r, 7), "enamel"))
        for z in (0.215, -0.245):
            m.add(P, paint(lathe([(0.016, 0), (0.016, 0.022), (0.011, 0.028)], 8).at(x * (1 if z > 0 else 0.90), 0, z), "black"))
    m.add(
        P,
        paint(rod((0.20, 0.16, -0.10), (-0.20, 0.16, -0.10), 0.008, 6), "enamel"),
        paint(rod((0.215, 0.14, 0.152), (-0.215, 0.14, 0.152), 0.008, 6), "enamel"),
    )
    seat = (
        plate(rect(0.40, 0.40, 0.045), 0.016, 0.006)
        .turned("x", -90)
        .bent(lambda p: p - np.stack([0 * p[:, 0], 0.012 * (1 - (p[:, 0] / 0.2) ** 2) * (1 - (p[:, 2] / 0.2) ** 2), 0 * p[:, 0]], -1))
    )
    back = plate(rect(0.415, 0.20, 0.045), 0.014, 0.005).bent(
        lambda p: p - np.stack([0 * p[:, 0], 0 * p[:, 0], 0.030 * (1 - (p[:, 0] / 0.21) ** 2)], -1)
    )
    m.add(P, paint(seat.turned("x", 3).at(0, 0.44, 0.02), "enamel"), paint(back.turned("x", -24).at(0, 0.715, -0.115), "enamel"))
    return finish(m)


def pallet():
    m = Model("")
    rng = np.random.default_rng(4)
    for i, z in enumerate(np.linspace(-0.45, 0.45, 7)):
        m.add("wood", box(1.20, 0.019, 0.098, 0.0025).turned("y", rng.uniform(-0.8, 0.8)).at(rng.uniform(-0.006, 0.006), 0.1305, z))
    for x in (-0.56, 0, 0.56):
        m.add("wood", box(0.040, 0.092, 1.0, 0.003).at(x, 0.075, 0))
    for z in (-0.45, 0, 0.45):
        m.add("wood", box(1.20, 0.017, 0.098, 0.0025).at(0, 0.0195, z))
    return m


def plank_layout(size):
    """Boards: the grain runs along each piece's longest side, and every board starts somewhere else in the picture."""

    def fn(g):
        ext = np.ptp(g.p, axis=0)
        long = int(np.argmax(ext))
        others = [i for i in range(3) if i != long]
        seed = np.abs(np.sin(g.p.mean(0) @ np.array([12.9898, 78.233, 37.719])) * 43758.5453) % 1

        def place(p, k):
            v = p[:, others[0] if k == others[1] else others[1]]
            return np.stack([p[:, long] / size + seed * 7.3, v / size + seed], -1)

        return by_axis(g, lambda n: np.argmax(np.abs(n), 1), place)

    return fn


def hard_hat(name):
    """A full-brim hard hat with three ribs over the crown and a crew sticker on the front."""
    m = Model(name)

    def wide(p):  # the brim reaches further at the front, the crown is longer than it is broad
        r = np.hypot(p[:, 0], p[:, 2])
        front = smooth(0.112, 0.146, r) * np.clip(p[:, 2] / np.maximum(r, 1e-6), 0, 1) ** 2
        rib = sum(np.exp(-(((p[:, 0] - x) / 0.007) ** 2)) for x in (-0.034, 0, 0.034)) * smooth(0.050, 0.095, p[:, 1]) * smooth(0.106, 0.090, r)
        return np.stack([p[:, 0] * 0.93, p[:, 1] + 0.006 * rib - 0.010 * front, p[:, 2] * 1.09 + 0.026 * front], -1)

    dome = [(0.112 * np.cos(a), 0.022 + 0.122 * np.sin(a)) for a in np.linspace(0.06, np.pi / 2, 14)]
    shell = lathe([(0.104, 0.030), (0.106, 0.014), (0.143, 0.003), (0.146, 0.005), (0.145, 0.008), (0.120, 0.016), (0.1135, 0.021)] + dome, 44, 70)
    m.add(P, paint(shell.bent(wide), "white"))
    band = lathe([(0.095, 0.004), (0.095, 0.034)], 22, uv=(1, 1, 0)).scaled(0.93, 1, 1.09)
    m.add(P, paint(band, "black"), both=True)
    u0, v0, u1, v1 = cell("label_c", 0.04)
    on_shell = lambda x, y: np.stack([x, y, 1.09 * np.sqrt(0.1135**2 * (1 - ((y - 0.022) / 0.1235) ** 2) - (x / 0.93) ** 2)], -1)
    m.add(P, grid(on_shell, np.linspace(-0.024, 0.024, 7), np.linspace(0.036, 0.074, 6), uv=True).uv_to(u0, v1, u1, v0))
    return finish(m, reach=0.1)


def gloves(name):
    """A pair of leather work gloves hung over something narrow."""
    m = Model(name)
    bar = lambda a, b, c, r: tube(curve([a, b, c], 0.03, 3), np.array([r, r, r * 1.02, r * 1.02, r, r * 0.8]), 10)
    palm = box(0.096, 0.024, 0.115, 0.011, 2)
    fingers = [
        bar((x, 0.001, 0.035), (x * 1.18, 0.006, 0.035 + 0.55 * L), (x * 1.30, -0.006, 0.035 + L), r)
        for x, L, r in ((-0.037, 0.078, 0.0108), (-0.0125, 0.096, 0.0118), (0.0125, 0.104, 0.0120), (0.037, 0.094, 0.0118))
    ]
    thumb = bar((0.030, 0, -0.030), (0.066, 0.002, 0.004), (0.076, -0.006, 0.044), 0.0130)
    cuff = lathe([(0.0455, 0), (0.0475, 0.02), (0.058, 0.074), (0.0555, 0.075), (0.045, 0.02), (0.042, 0.0)], 20, 80)
    one = melt(join([palm, *fingers, thumb]), 0.0032, 3, 760) + cuff.scaled(1, 1, 0.33).turned("x", -90).at(0, 0, -0.045)
    hang = lambda p: np.stack([p[:, 0], p[:, 1] - 3.2 * p[:, 2] ** 2, p[:, 2] * (1 - 0.8 * np.abs(p[:, 2]))], -1)
    for g, y in ((one, 0.013), (one.mirrored().turned("y", 24).at(0.022, 0, -0.012), 0.036)):
        m.add(P, paint(g.bent(hang).at(0, y, 0), "leather"))
    return finish(m, reach=0.10)


def dumpster():
    m = Model("")
    w, d, h = 1.83, 1.20, 1.25
    S = "bin"
    for z, hh, n in ((d / 2, 1.05, 1), (-d / 2, h, -1)):
        m.add(S, box(w, hh, 0.02, 0.006).at(0, 0.12 + hh / 2, z))
        for x in np.linspace(-w / 2 + 0.25, w / 2 - 0.25, 4):
            m.add(S, box(0.07, hh - 0.08, 0.05, 0.010).at(x, 0.12 + hh / 2, z + 0.03 * n))
    for s in (1, -1):
        side = [(-d / 2, 0.12), (d / 2, 0.12), (d / 2, 1.17), (-d / 2, 0.12 + h)]
        m.add(S, plate(side, 0.02, 0.006).turned("y", -90).at(s * w / 2, 0, 0))
        m.add(S, box(0.09, 0.13, 0.75, 0.012).at(s * (w / 2 + 0.045), 0.72, 0.02))
        for z in (-0.45, 0.45):
            m.add("props", paint(rod((s * 0.72, 0.06, z), (s * 0.77, 0.06, z), 0.06, 12), "black"))
        lid = plate(rect(w / 2 - 0.02, d + 0.06, 0.02), 0.03, 0.008)
        m.add("props", paint(lid.turned("x", -90 + 9.5).at(s * w / 4, 1.275, 0), "black"))
    m.add(S, box(w - 0.04, 0.02, d - 0.04, 0.004).at(0, 0.13, 0))
    u0, v0, u1, v1 = piece("dumpster")
    paint_on = lambda g: g.mapped(np.stack([lerp(u0, u1, 0.5 + (g.p[:, 0] + g.p[:, 2] * 0.55) / 2.7), lerp(v1, v0, g.p[:, 1] / 1.45)], -1))
    m.add("props", *[paint_on(g) for g in m.parts.pop(S)])
    return m


def number_plate(name):
    """One of the number plates, facing +Z."""
    m = Model(name)
    m.add("signs", card(0.305, 0.152, sign(name)))
    return m.build({}, rays=0, dust=lambda p, n, shade, mat: 0.25 * smooth(0.05, -0.076, p[:, 1]))


def picnic_table():
    m = Model("")
    W = "wood"
    for i in range(5):
        m.add(W, box(1.83, 0.038, 0.14, 0.004).at(0, 0.735, (i - 2) * 0.148))
    for s in (1, -1):
        for k in range(2):
            m.add(W, box(1.83, 0.038, 0.14, 0.004).at(0, 0.440, s * (0.62 + 0.148 * k)))
        x = 0.68 * s
        m.add(W, box(0.038, 0.09, 1.62, 0.004).at(x, 0.375, 0), box(0.038, 0.09, 0.72, 0.004).at(x, 0.670, 0))
        for t in (1, -1):
            m.add(W, box(0.038, 0.82, 0.09, 0.004).turned("x", -32 * t).at(x + 0.04 * s, 0.358, t * 0.46))
    return m


def ice_machine():
    """The big white ice chest that stands outside every shop in Texas."""
    m = Model("")
    w, d, h = 1.85, 0.80, 2.05
    m.add("props", paint(box(w, h - 0.12, d, 0.025, 1).at(0, 0.12 + (h - 0.12) / 2, 0), "white"))
    m.add("signs", card(w - 0.10, 0.42, sign("ice_head")).at(0, h - 0.25, d / 2 + 0.002))
    for s in (1, -1):
        door = plate(rect(w / 2 - 0.09, 1.32, 0.03), 0.045, 0.012)
        m.add(
            "props",
            paint(door.at(s * w / 4, 0.90, d / 2 + 0.018), "white"),
            paint(
                tube(
                    curve(
                        [
                            (s * 0.09, 0.72, d / 2 + 0.04),
                            (s * 0.09, 0.72, d / 2 + 0.085),
                            (s * 0.09, 1.02, d / 2 + 0.085),
                            (s * 0.09, 1.02, d / 2 + 0.04),
                        ],
                        0.02,
                        3,
                    ),
                    0.009,
                    6,
                ),
                "chrome",
            ),
        )
        m.add("signs", card(0.58, 0.58, sign("ice_front")).at(s * w / 4, 1.05, d / 2 + 0.043))
    m.add("props", paint(box(w - 0.06, 0.12, d - 0.08, 0.004).at(0, 0.06, -0.01), "black"))
    return m


def propane_cage():
    m = Model("")
    w, d, h = 1.40, 0.55, 1.65
    for x in (-w / 2, 0, w / 2):
        for z in (-d / 2, d / 2):
            m.add("steel", box(0.035, h, 0.035, 0.004).at(x, h / 2, z))
    for y in (0.08, 0.84, h - 0.02):
        for z in (-d / 2, d / 2):
            m.add("steel", box(w + 0.03, 0.035, 0.035, 0.004).at(0, y, z))
        m.add("steel", box(w, 0.012, d, 0.003).at(0, y, 0))
    for z in (d / 2,):
        for x in np.linspace(-w / 2 + 0.06, w / 2 - 0.06, 22):
            m.add("steel", rod((x, 0.08, z), (x, h, z), 0.0032, 4))
        for y in np.linspace(0.18, h - 0.10, 11):
            m.add("steel", rod((-w / 2, y, z), (w / 2, y, z), 0.0032, 4))
    bottle = [
        lathe(
            [
                (0.10, 0.0),
                (0.10, 0.030),
                (0.120, 0.036),
                (0.143, 0.055),
                (0.153, 0.085),
                (0.153, 0.255),
                (0.143, 0.295),
                (0.115, 0.330),
                (0.07, 0.350),
                (0, 0.358),
            ],
            20,
            50,
        ),
        lathe([(0.097, 0.32), (0.103, 0.325), (0.105, 0.42), (0.098, 0.425)], 16, 40, 300),
        rod((0, 0.36, 0), (0, 0.415, 0), 0.016, 7),
    ]
    rng = np.random.default_rng(2)
    for y in (0.09, 0.85):
        for x in (-0.52, -0.18, 0.18, 0.52):
            if rng.random() < 0.85:
                m.add("props", *[paint(g.turned("y", rng.uniform(0, 360)).at(x, y, 0), "white") for g in bottle])
    m.add("signs", card(0.72, 0.36, sign("propane")).at(0, h - 0.27, d / 2 + 0.024))
    return m


def spare_tire(name):
    from trucks.wheels import rim, tyre

    m = Model(name)
    lay = lambda g: g.turned("z", 90).at(0, 0.125, 0)
    m.add("truck_rubber", lay(tyre(0.375, 0.25, 0.205)))
    for mat, gs in rim("steel", 0.205, 0.25).items():
        m.add(mat, lay(join(gs)))
    return m.build({}, rays=32, reach=0.4, ground=0.6, tint=lambda p, n, mat: np.zeros(len(p)))
