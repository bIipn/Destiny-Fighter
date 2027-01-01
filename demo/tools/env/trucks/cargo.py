"""What people bolt onto their trucks and leave in the bed. Each is its own small model, so copies of one truck need not look alike.

They stand on the bed floor or on the rails with the origin in the middle and +Z toward the cab; scene.py puts them in place.
"""

from kit import *
from trucks.atlas import BULB

T, B, C = "truck_trim", "truck_bed", "truck_chrome"


def _done(m, dust=0.35):
    def dirt(p, n, shade, mat):
        return np.clip(dust * (0.35 + 0.65 * smooth(0.3, 1.0, n[:, 1]) + 0.6 * (1 - shade)), 0, 1)

    return m.build({}, rays=32, reach=0.5, ground=0, dust=dirt, tint=lambda p, n, mat: np.zeros(len(p)))


def rack(name):
    """A headache rack: a steel frame with mesh that keeps pipe out of the back window. Stands on the rails."""
    m = Model(name)
    w, h, r = 0.86, 0.60, 0.024
    m.add(T, tube(curve([(w, 0, 0), (w, h * 0.72, 0), (w - 0.16, h, 0), (-w + 0.16, h, 0), (-w, h * 0.72, 0), (-w, 0, 0)], 0.06, 3), r, 8))
    m.add(T, rod((-w, 0.07, 0), (w, 0.07, 0), 0.019, 7), rod((-w, h * 0.72, 0), (w, h * 0.72, 0), 0.015, 6))
    for x in (-0.42, 0.42):
        m.add(T, rod((x, 0.07, 0), (x, h, 0), 0.015, 6))
    for x in (1, -1):
        m.add(T, box(0.11, 0.012, 0.30, 0.004).at(x * (w - 0.005), 0.006, -0.10), rod((x * w, h * 0.55, 0), (x * w, 0.01, -0.24), 0.013, 6))
    for x in np.linspace(-0.39, 0.39, 14):  # bars over the window
        m.add(T, box(0.007, h - 0.09, 0.007, 0).at(x, 0.07 + (h - 0.09) / 2, 0))
    for k in (1, -1):  # two work lamps on top
        m.add(T, box(0.13, 0.10, 0.06, 0.015, 1).at(k * 0.60, h + 0.055, -0.01), rod((k * 0.60, h, 0), (k * 0.60, h + 0.02, 0), 0.012, 6))
        m.add(C, card(0.105, 0.075).turned("y", 180).at(k * 0.60, h + 0.055, -0.041))
    return _done(m)


def toolbox(name):
    """A bright tread-plate box across the bed, resting on the rails."""
    m = Model(name)
    m.add(C, box(1.60, 0.30, 0.46, 0.012).at(0, -0.12, 0), box(1.80, 0.055, 0.50, 0.012).at(0, 0.055, 0))
    for x in (1, -1):
        m.add(T, plate(rect(0.13, 0.055, 0.012), 0.014, 0.004).turned("y", 180).at(x * 0.55, 0.012, -0.238))
        m.add(C, box(0.022, 0.09, 0.014, 0.003).at(x * 0.55, 0.045, -0.250))
    return _done(m, 0.25)


def drums(name):
    """Two drums, a jerry can and a coil of hose."""
    m = Model(name)
    r = 0.292
    drum = lathe(
        [
            (0, 0.012),
            (r - 0.02, 0.012),
            (r, 0.0),
            (r, 0.018),
            (r - 0.006, 0.03),
            (r - 0.006, 0.285),
            (r + 0.006, 0.30),
            (r - 0.006, 0.315),
            (r - 0.006, 0.575),
            (r + 0.006, 0.59),
            (r - 0.006, 0.605),
            (r - 0.006, 0.86),
            (r, 0.872),
            (r, 0.89),
            (r - 0.012, 0.89),
            (r - 0.016, 0.875),
            (0, 0.875),
        ],
        24,
        40,
    )
    bungs = [
        lathe([(0.032, 0), (0.030, 0.014), (0, 0.014)], 8).at(0.19, 0.875, 0),
        lathe([(0.018, 0), (0.016, 0.012), (0, 0.012)], 8).at(-0.20, 0.875, 0),
    ]
    for x, turn in ((-0.34, 20), (0.32, 130)):
        m.add(B, *[g.turned("y", turn).at(x, 0, 0.12) for g in [drum] + bungs])
    m.add(
        T,
        box(0.17, 0.44, 0.34, 0.03, 1).at(0.62, 0.22, -0.42),
        tube(curve([(0.62, 0.43, -0.53), (0.62, 0.50, -0.50), (0.62, 0.50, -0.36), (0.62, 0.43, -0.33)], 0.03, 3), 0.012, 6),
    )
    m.add(T, coil(0.27, 0.021, 4, -0.32, -0.48))
    return _done(m)


def coil(r, thick, turns, x, z, n=22):
    """A loosely coiled hose lying flat."""
    a = np.linspace(0, 2 * np.pi * turns, n * turns)
    k = np.arange(len(a)) / n
    path = np.stack([x + (r + 0.018 * np.sin(k * 2.1)) * np.cos(a), thick + k * thick * 1.55, z + (r + 0.018 * np.cos(k * 1.7)) * np.sin(a)], -1)
    return tube(path, thick, 6)


def whip(name):
    """A buggy whip: a tall thin aerial with an orange flag, so that nobody drives over you in the field."""
    m = Model(name)
    t = np.linspace(0, 1, 9)
    path = np.stack([0 * t, 2.55 * t, -0.42 * t**2.2], -1)
    m.add(T, tube(path, lerp(0.0080, 0.0050, t), 5), lathe([(0.026, 0), (0.026, 0.03), (0.010, 0.05), (0.008, 0.10)], 8))
    p = path[-1]
    flag = grid(
        lambda a, b: np.stack([0.022 * np.sin(a * 17 + b * 4), p[1] - b, p[2] - a * (1 - 0.15 * b / 0.24)], -1),
        np.linspace(0, 0.30, 8),
        np.linspace(0, 0.24, 4),
        (1, 0, 0),
    )
    m.add("truck_flag", flag, flag.inside_out())
    return _done(m, 0.0)


def roof_bar(name):
    """A curved strip of LED cells for the front of a roof. Unlit: only the headlights matter tonight."""
    m = Model(name)
    bow = lambda p: p - np.stack([0 * p[:, 0], 0 * p[:, 0], 0.16 * (p[:, 0] / 0.62) ** 2], -1)
    m.add(T, box(1.26, 0.085, 0.075, 0.010).bent(bow), *[box(0.014, 0.095, 0.082, 0).at(k * 0.635).bent(bow) for k in (1, -1)])
    xs = np.linspace(-0.61, 0.61, 13)
    m.add(C, grid(lambda a, b: np.stack([a, b, np.full(np.shape(a), 0.039)], -1), xs, [-0.031, 0.031], (0, 0, 1)).bent(bow))
    for k in (1, -1):
        m.add(T, box(0.03, 0.13, 0.03, 0.004).at(k * 0.56, -0.09, -0.13), box(0.05, 0.012, 0.09, 0.003).at(k * 0.56, -0.155, -0.13))
    return _done(m, 0.2)


def spotlight(name):
    """The round lamp on a roof that somebody turns by hand to follow the fight. Origin in the middle of the lamp, on a post to the roof."""
    m = Model(name)
    can = [(0.0, -0.105), (0.045, -0.100), (0.082, -0.050), (0.094, 0.010), (0.094, 0.034), (0.084, 0.038)]
    dish = [(0.084, 0.036), (0.066, 0.004), (0.030, -0.024), (0.0, -0.030)]
    aim = lambda g: g.turned("x", 90).turned("x", 9)  # ahead and a little down
    m.add(T, aim(lathe(can, 20, 45)), box(0.030, 0.030, 0.16, 0.008).at(0, 0.02, -0.17))  # the handle behind it
    m.add(C, aim(lathe(dish, 20, 60)))
    m.add(T, tube(curve([(-0.108, 0.02, 0), (-0.108, -0.115, 0), (0.108, -0.115, 0), (0.108, 0.02, 0)], 0.02, 3), 0.007, 6))
    m.add(T, rod((0, -0.115, 0), (0, -0.155, 0), 0.016, 8), box(0.10, 0.010, 0.10, 0.003).at(0, -0.155, 0))
    return _done(m, 0.1)


def water_tank(b):
    """Lonnie's business: a plastic tank, a pump and a reel of hose, filling the bed of his truck."""
    s, m = b.s, b.m
    W, y, r = "truck_tank", s.floor, 0.47
    z0, z1 = s.bed_f - 0.10, s.bed_r + 0.62
    L, zc = z0 - z1, (z0 + z1) / 2
    s.load = (0.40, y + 0.86, z1 + 0.05, z0 - 0.05)
    squash = lambda g: g.scaled(1.28, 1, 1)
    ribs = []
    k = 5
    for i in range(k):  # moulded ribs round the barrel
        a, c = -L / 2 + 0.09 + (L - 0.18) * i / k, -L / 2 + 0.09 + (L - 0.18) * (i + 1) / k
        ribs += [(r, a + 0.03), (r, c - 0.03), (r - 0.022, c - 0.012), (r - 0.022, c + 0.012)] if i < k - 1 else [(r, a + 0.03), (r, c)]
    barrel = lathe(
        [(0, -L / 2 - 0.02), (r * 0.62, -L / 2), (r * 0.92, -L / 2 + 0.04)] + ribs + [(r * 0.92, L / 2 - 0.04), (r * 0.62, L / 2), (0, L / 2 + 0.02)],
        26,
        40,
    )
    m.add(W, squash(barrel.turned("x", 90)).at(0, y + r + 0.06, zc))
    m.add(W, lathe([(0.17, 0), (0.17, 0.055), (0.15, 0.075), (0, 0.078)], 18, 40).at(0, y + 2 * r + 0.04, zc + 0.12))
    for z in (zc - L * 0.30, zc + L * 0.30):  # legs and straps
        m.add(W, box(0.95, 0.20, 0.11, 0.03, 1).at(0, y + 0.10, z))
        a = np.linspace(-0.12, np.pi + 0.12, 15)
        band = np.stack([1.28 * (r + 0.008) * np.cos(a), y + r + 0.06 + (r + 0.008) * np.sin(a), np.full(15, z)], -1)
        m.add("truck_trim", tube(band, 0.010, 5))
    z = s.bed_r + 0.36  # the reel, the pump and its motor
    ring = [lathe([(0.235, -0.006), (0.245, 0), (0.235, 0.006)], 18, 60).turned("z", 90).at(0.42 + k, y + 0.34, z) for k in (-0.15, 0.15)]
    m.add(
        "truck_trim",
        *ring,
        *[
            rod(
                (0.42 + k, y + 0.34 + 0.23 * np.cos(a), z + 0.23 * np.sin(a)), (0.42 + k, y + 0.34 - 0.23 * np.cos(a), z - 0.23 * np.sin(a)), 0.008, 5
            )
            for k in (-0.15, 0.15)
            for a in (0, 1.05, 2.1)
        ]
    )
    m.add(
        "truck_trim",
        *[
            tube(np.stack([np.full(18, 0.42 + x), y + 0.34 + q * np.cos(t), z + q * np.sin(t)], -1), 0.017, 6, closed=True)
            for x, q in (
                (-0.115, 0.165),
                (-0.075, 0.165),
                (-0.035, 0.168),
                (0.005, 0.165),
                (0.045, 0.165),
                (0.085, 0.167),
                (-0.095, 0.197),
                (-0.05, 0.198),
                (-0.01, 0.197),
                (0.035, 0.198),
                (0.075, 0.196),
            )
            for t in [np.linspace(0, 2 * np.pi, 19)[:-1]]
        ]
    )
    m.add("truck_trim", box(0.40, 0.04, 0.05, 0.004).at(0.42, y + 0.02, z - 0.16), box(0.40, 0.04, 0.05, 0.004).at(0.42, y + 0.02, z + 0.16))
    m.add(
        "truck_trim",
        *[tube([(0.42 + k, y + 0.03, z - 0.17), (0.42 + k, y + 0.34, z), (0.42 + k, y + 0.03, z + 0.17)], 0.012, 5) for k in (-0.19, 0.19)]
    )
    b.decal("door_water", 0.56)
    work_lamp(b)
    m.add("truck_paint", box(0.26, 0.20, 0.24, 0.03, 1).at(-0.34, y + 0.24, z + 0.02))
    m.add(
        "truck_trim",
        lathe([(0.10, 0), (0.105, 0.06), (0.06, 0.09), (0, 0.09)], 14).turned("z", 90).at(-0.47, y + 0.23, z + 0.02),
        lathe([(0.075, 0), (0.09, 0.05), (0.05, 0.10), (0, 0.10)], 12).turned("z", -90).at(-0.21, y + 0.20, z + 0.02),
        box(0.36, 0.09, 0.30, 0.01).at(-0.34, y + 0.08, z + 0.02),
        lathe([(0.055, 0), (0.055, 0.05), (0.02, 0.06), (0, 0.06)], 10).at(-0.30, y + 0.34, z + 0.05),
    )
    m.add(
        "truck_trim",
        tube(
            curve([(-0.14, y + 0.20, z + 0.02), (0.02, y + 0.12, z + 0.05), (0.05, y + 0.07, z + 0.24), (0.0, y + 0.10, z1 - 0.02)], 0.08, 4),
            0.026,
            7,
        ),
        tube(curve([(-0.17, y + 0.27, z), (0.02, y + 0.40, z - 0.02), (0.20, y + 0.36, z), (0.30, y + 0.34, z)], 0.08, 4), 0.019, 6),
    )


def cargo_light(b):
    """The lamp over the back window that lights the bed."""
    m, y = b.m, b.s.roof_edge - 0.030
    z = float(b.back(0.0, y)[2])
    m.add(T, box(0.32, 0.042, 0.030, 0.008, 1).at(0, y, z - 0.006))
    m.add("truck_lens", *[card(0.080, 0.024).turned("y", 180).at(k * 0.10, y, z - 0.0225).mapped_flat(*BULB) for k in (1, -1)])


def work_lamp(b):
    """A clamp lamp on the edge of the roof, turned down onto the hood: light enough to count money by."""
    s, m = b.s, b.m
    x, y, z = 0.52, s.roof_edge + 0.055, s.ws_top + 0.05
    aim = lambda g: g.turned("x", 124).turned("y", -20).at(x, y, z)
    m.add(C, aim(lathe([(0, -0.052), (0.030, -0.050), (0.052, -0.030), (0.078, 0.030)], 18, 60)), both=True)
    m.add(T, aim(lathe([(0, -0.128), (0.022, -0.126), (0.026, -0.052), (0.020, -0.046)], 10, 50)))
    m.add("lamp_warm", aim(lathe([(0, -0.045), (0.024, -0.030), (0.029, -0.008), (0.020, 0.012), (0, 0.019)], 10, 80)))
    m.add(
        T,
        rod((x, y - 0.012, z - 0.045), (x + 0.03, y - 0.075, z - 0.10), 0.008, 6),
        box(0.05, 0.045, 0.06, 0.010, 1).at(x + 0.035, y - 0.070, z - 0.11),
    )
    cord = curve([(x, y + 0.04, z - 0.09), (x + 0.10, y + 0.02, z - 0.20), (x + 0.16, y - 0.12, z - 0.34), (x + 0.13, y - 0.26, z - 0.40)], 0.07, 4)
    m.add(T, tube(cord, 0.0045, 5))


def booster(b):
    """A child's booster seat on the passenger side: Truck Tackett has somebody small to drive home."""
    s, m = b.s, b.m
    x, y, z = -0.36, s.floor_cab + 0.385, s.door_r + 0.06
    I = "truck_booster"
    m.add(I, box(0.40, 0.10, 0.36, 0.035, 1).at(x, y + 0.03, z + 0.37))
    m.add(I, box(0.38, 0.62, 0.075, 0.035, 1).turned("x", -11).at(x, y + 0.36, z + 0.215))
    for k in (1, -1):
        m.add(
            I,
            box(0.055, 0.10, 0.30, 0.025, 1).at(x + k * 0.20, y + 0.13, z + 0.37),
            box(0.05, 0.21, 0.17, 0.024, 1).turned("x", -11).at(x + k * 0.185, y + 0.55, z + 0.25),
        )


MODELS = {
    "cargo_rack": rack,
    "cargo_toolbox": toolbox,
    "cargo_drums": drums,
    "cargo_whip": whip,
    "cargo_roof_bar": roof_bar,
    "cargo_spotlight": spotlight,
}
