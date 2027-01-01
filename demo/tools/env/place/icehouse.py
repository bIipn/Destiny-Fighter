"""The Flare Stack Icehouse, seen from the back lot. The wall we see faces +Z with its foot on z = 0; +X is to the viewer's right."""

from kit import *
from place import ground, neon, props
from place.atlas import sign, sign_size
from place.props import paint, plank_layout

SPOT = (78.0, 18.0)  # where scene.py puts it: direction from the fight in degrees, and distance
W, D, H = 15.0, 8.5, 3.75  # width, depth, wall height at the back lot side
DOORS = [(-2.75, 3.2), (1.55, 3.2)]  # roll-up doors: middle, width
DOOR_H = 2.75
BACK_DOOR = (-6.35, -5.40, 2.1)  # left, right, height
SIGN_X, SIGN_Y, SIGN_W, SIGN_H = -0.55, 5.05, 6.4, 1.25
WALL = 0.2  # how thick the walls are
ROOF = 0.75  # how far the roof hangs over in front

# Neon on the wall: words, letter height, x, y, width of the board behind them, colour
WORDS = [
    ("COLD BEER", 0.42, 1.55, 3.24, 3.60, "neon_red"),
    ("LONE MESA", 0.33, -2.75, 3.28, 2.95, "neon_blue"),
    ("RIO POLVO", 0.25, -5.90, 2.98, 2.15, "neon_green"),
    ("ICE", 0.46, 4.75, 3.08, 1.30, "neon_white"),
]
FLAME = (3.62, 5.12)  # the neon flame at the end of the roof sign: x, y of its middle
NEON = [(x, y, 0.35, colour) for _, _, x, y, _, colour in WORDS] + [(*FLAME, 0.60, "neon_amber")]  # one small light each


def eaves(depth):
    """How high the walls go up to the sheet of the roof, so far behind the front wall. It climbs toward the back."""
    return H + 0.09 + 0.52 * (ROOF + depth) / (ROOF + D + 0.2)


def side_wall(x, n, rows, face):
    """A wall along the depth of the house, up to the slope of the roof."""
    return grid(lambda a, b: np.stack([np.full(np.shape(a), x), b * eaves(a), -a], -1), np.linspace(0, D, n), np.linspace(0, 1, rows), (face, 0, 0))


def walls(m):
    """Block walls. The front one is laid in strips around the openings."""
    openings = [(c - w / 2, c + w / 2, DOOR_H) for c, w in DOORS] + [BACK_DOOR]
    openings.sort()
    edges = [-W / 2] + [x for o in openings for x in o[:2]] + [W / 2]

    def slab(x0, x1, y0, y1):
        return grid(
            lambda a, b: np.stack([a, b, 0 * a], -1),
            np.linspace(x0, x1, max(2, int((x1 - x0) / 0.5) + 1)),
            np.linspace(y0, y1, max(2, int((y1 - y0) / 0.45) + 1)),
            (0, 0, 1),
        )

    for i in range(len(edges) - 1):
        top = openings[i // 2][2] if i % 2 else 0
        m.add("block", slab(edges[i], edges[i + 1], top, eaves(0)))
    for x0, x1, top in openings:  # the thickness of the wall, and a steel lintel
        for x, side in ((x0, 1), (x1, -1)):
            m.add("block", grid(lambda a, b, x=x: np.stack([np.full(np.shape(a), x), b, -a], -1), [0, WALL], np.linspace(0, top, 6), (side, 0, 0)))
        m.add("block", grid(lambda a, b, t=top: np.stack([a, np.full(np.shape(a), t), -b], -1), [x0, x1], [0, WALL], (0, -1, 0)))
        m.add("steel", box(x1 - x0 + 0.3, 0.14, 0.02, 0.004).at((x0 + x1) / 2, top + 0.07, 0.006))
    for side in (1, -1):
        m.add("block", side_wall(side * W / 2, 13, 8, side))
    m.add(
        "block",
        grid(lambda a, b: np.stack([a, b, np.full(np.shape(a), -D)], -1), np.linspace(-W / 2, W / 2, 16), np.linspace(0, eaves(D), 7), (0, 0, -1)),
    )


def roof(m):
    """Corrugated sheet laid on purlins, hanging over the wall."""
    over, waves = ROOF, int(W / 0.076) + 14
    i = np.arange(4 * waves + 1)
    section = np.stack([(0.5 - i / (4 * waves)) * (W + 0.8), 0.011 * np.sin(i * np.pi / 2)], -1)[::-1]
    sheet = sweep(section, [np.array([0, H + 0.10, over]), np.array([0, H + 0.62, -D - 0.2])], closed_section=False, soft=100)
    m.add("tin", sheet, sheet.at(0, -0.004, 0).inside_out())
    for z in np.linspace(over - 0.08, -D + 0.3, 7):
        m.add("wood", box(W + 0.7, 0.09, 0.045, 0.004).at(0, H + 0.035 + 0.52 * (over - z) / (over + D + 0.2), z))
    for x in np.linspace(-W / 2 + 0.2, W / 2 - 0.2, 13):
        m.add("wood", box(0.045, 0.14, 1.0, 0.004).turned("x", 3.2).at(x, H - 0.03, 0.22))


def flame_outline(k, lean=0.0):
    """The house mark as an outline, k times life size, centred."""
    p = np.array(
        [
            (0.00, -0.50),
            (-0.24, -0.36),
            (-0.32, -0.12),
            (-0.18, 0.12),
            (-0.06, 0.26),
            (0.02, 0.52),
            (0.18, 0.28),
            (0.22, 0.10),
            (0.33, 0.18),
            (0.33, -0.10),
            (0.24, -0.36),
        ]
    )
    return np.stack([p[:, 0] + lean * p[:, 1], p[:, 1]], -1) * k


def roof_sign(m):
    x, y, w, h, z = SIGN_X, SIGN_Y, SIGN_W, SIGN_H, 0.35
    m.add("signs", card(w, h, sign("flare_stack"), 12, 3).at(x, y, z + 0.021))
    m.add("wood", box(w, h, 0.04, 0.006).at(x, y, z))
    for k in np.linspace(-w / 2 + 0.35, w / 2 - 0.35, 5):  # posts and braces
        m.add(
            "wood",
            box(0.09, 1.6, 0.09, 0.006).at(x + k, y - 0.12, z - 0.07),
            box(0.05, 0.05, 1.3, 0.004).turned("x", 38).at(x + k, y - 0.32, z - 0.55),
        )
    for k in (-2.1, 0, 2.1):  # gooseneck lamps
        m.add(
            "steel",
            tube(
                curve([(x + k, y + 0.60, z), (x + k, y + 0.95, z + 0.10), (x + k, y + 1.0, z + 0.62), (x + k, y + 0.86, z + 0.74)], 0.15, 4), 0.012, 7
            ),
        )
        m.add("steel", lathe([(0.13, 0.0), (0.11, 0.05), (0.05, 0.11), (0.03, 0.16), (0, 0.165)], 16).turned("x", 24).at(x + k, y + 0.74, z + 0.78))
        m.add("lamp_warm", disc(0.11, 14).turned("x", 90 + 24).at(x + k, y + 0.745, z + 0.78))
    fx, fy = FLAME
    m.add("cable", plate(rounded([(*q, 0.10) for q in flame_outline(2.05)]), 0.05, 0.008).at(fx, fy, z + 0.02))
    m.add("steel", box(0.10, 1.4, 0.06, 0.006).at(fx, fy - 1.0, z - 0.04), box(0.07, 0.07, 1.2, 0.004).turned("x", 38).at(fx, fy - 0.6, z - 0.48))
    m.add("neon_red", neon.shape(flame_outline(1.78), 0.013, corner=0.12).at(fx, fy, z + 0.05))
    m.add(
        "neon_amber",
        neon.shape(flame_outline(1.08, 0.10), 0.013, corner=0.08).at(fx + 0.01, fy - 0.27, z + 0.05),
        neon.shape(flame_outline(0.50, 0.12), 0.012, corner=0.05).at(fx + 0.01, fy - 0.46, z + 0.05),
    )


def neon_words(m):
    for words, h, x, y, w, colour in WORDS:
        m.add("cable", box(w, h + 0.24, 0.05, 0.010).at(x, y, 0.03))
        m.add(colour, neon.word(words, h, 0.0135).at(x, y, 0.056))
    points = [(0.25 * (0.42 if i % 2 else 1) * np.sin(i * np.pi / 5), 0.25 * (0.42 if i % 2 else 1) * np.cos(i * np.pi / 5)) for i in range(10)]
    m.add("cable", box(0.66, 0.66, 0.05, 0.010).at(6.35, 3.08, 0.03))
    m.add("neon_amber", neon.shape(points, 0.0135).at(6.35, 3.08, 0.056))


ROUND = {"beer_red": 0.97, "beer_blue": 0.97, "clock": 0.87}  # how much of its square the round picture fills


def button(width, fills, uv):
    """A round tin sign, pressed into a shallow dome with its rim turned back to the wall."""
    f = np.array([0, 0.35, 0.65, 0.88, 1, 1])
    out = width / 2 * np.array([0.13, 0.118, 0.085, 0.045, 0.02, -0.02])
    a = np.arange(28) * 2 * np.pi / 28
    F, A = np.meshgrid(f * fills, a, indexing="ij")
    p = np.stack([F * np.sin(A) * width / 2, F * np.cos(A) * width / 2, np.broadcast_to(out[:, None], F.shape)], -1).reshape(-1, 3)
    mid, half = (np.array(uv[:2]) + uv[2:]) / 2, (np.array(uv[2:]) - uv[:2]) / 2
    g = oriented(p, p + (0, 0, width), quads(6, 28, False, True))
    g = soft_normals(g.p, g.t, 50)
    g.uv = mid + g.p[:, :2] / (width / 2) * (1, -1) * half
    return g


def picture(m, name, width, x, y, z, turn=0.0):
    w, h = sign_size(name)
    g = button(width, ROUND[name], sign(name)) if name in ROUND else card(width, width * h / w, sign(name))
    m.add("signs", g.turned("y", turn).at(x, y, z))


def bottle_row(m, x0, x1, y, z, rng, step=0.105, full=0.85, material="bottles"):
    shape = lathe([(0.032, 0), (0.032, 0.15), (0.013, 0.21), (0.013, 0.27)], 5)  # seen from fifteen metres at least
    m.add(
        material,
        *[
            shape.scaled(1, rng.uniform(0.85, 1.12), 1).at(x + rng.uniform(-0.015, 0.015), y, z)
            for x in np.arange(x0, x1, step)
            if rng.random() < full
        ]
    )


def room(m):
    """What the open doors show: a bar with lit beer coolers, bottles, stools, a pool table under its lamp, strip lights."""
    back, rng = -D + WALL, np.random.default_rng(3)
    m.add("concrete", grid(lambda a, b: np.stack([a, 0 * a + 0.03, b], -1), np.linspace(-W / 2, W / 2, 9), np.linspace(-D, 0.02, 6), (0, 1, 0)))
    m.add("concrete", box(W + 0.6, 0.10, 1.3, 0.02).at(0, -0.024, 0.63))  # the apron outside, and its top in many pieces: the phone lights corners only
    m.add("concrete", grid(lambda a, b: np.stack([a, 0 * a + 0.03, b], -1), np.linspace(-W / 2 - 0.28, W / 2 + 0.28, 27), np.linspace(0.02, 1.265, 4), (0, 1, 0)))
    m.add(
        "block",
        grid(lambda a, b: np.stack([a, b, np.full(np.shape(a), back)], -1), np.linspace(-W / 2, W / 2, 16), np.linspace(0, eaves(-back), 7), (0, 0, 1)),
    )
    for side in (1, -1):
        m.add("block", side_wall(side * (W / 2 - WALL), 9, 7, -side))
    for x in (-5.2, -2.75, 1.55, 5.0):  # strip lights
        m.add("tube_white", *[rod((x - 0.6, H - 0.42, z), (x + 0.6, H - 0.42, z), 0.022, 7) for z in (-2.2, -5.4)])
        m.add("steel", *[box(1.30, 0.05, 0.16, 0.008).at(x, H - 0.37, z) for z in (-2.2, -5.4)])

    bar = box(8.0, 1.08, 0.62, 0.02).at(-0.6, 0.55, -6.3)
    m.add("wood", bar, box(8.2, 0.05, 0.80, 0.015).at(-0.6, 1.11, -6.25), box(8.0, 0.12, 0.03, 0.004).at(-0.6, 0.16, -5.97))
    m.add("steel", rod((-4.6, 0.24, -5.82), (3.4, 0.24, -5.82), 0.022, 7))
    for x in (-4.1, -1.35):  # shelves of bottles
        m.add("wood", *[box(2.5, 0.03, 0.26, 0.004).at(x, y, back + 0.14) for y in (1.50, 1.90, 2.30)])
        for y in (1.515, 1.915, 2.315):
            bottle_row(m, x - 1.15, x + 1.15, y, back + 0.16, rng)
    for x in (1.05, 2.10, 3.15):  # beer coolers, lit from inside
        m.add(
            "steel",
            box(1.02, 2.05, 0.10, 0.01).at(x, 1.06, back + 0.05),
            *[box(0.05, 2.05, 0.60, 0.006).at(x + s * 0.50, 1.06, back + 0.32) for s in (1, -1)],
            box(1.04, 0.16, 0.62, 0.01).at(x, 2.13, back + 0.32)
        )
        m.add("fridge", card(0.92, 1.80).at(x, 1.12, back + 0.105))
        for y in (0.35, 0.72, 1.09, 1.46, 1.80):
            m.add("steel", box(0.92, 0.012, 0.42, 0).at(x, y, back + 0.33))
            bottle_row(m, x - 0.40, x + 0.44, y + 0.006, back + 0.46, rng, 0.088, 0.95)
    for x in np.arange(-4.3, 3.4, 0.95):  # stools
        m.add("steel", lathe([(0.20, 0.0), (0.20, 0.02), (0.03, 0.05), (0.03, 0.72)], 12).at(x, 0.03, -5.45))
        m.add("vinyl_red", lathe([(0.0, 0.0), (0.17, 0.0), (0.185, 0.03), (0.17, 0.07), (0.0, 0.08)], 14).at(x, 0.75, -5.45))
    picture(m, "beer_red", 0.75, -5.75, 2.35, back + 0.01)
    picture(m, "beer_blue", 0.75, 4.55, 2.35, back + 0.01)
    picture(m, "clock", 0.38, -0.05, 2.75, back + 0.01)
    picture(m, "menu", 0.85, 5.75, 1.95, back + 0.01)
    picture(m, "cash_only", 0.40, -2.72, 2.72, back + 0.01)

    x, z = 1.7, -2.7  # the pool table
    m.add(
        "wood",
        box(2.55, 0.17, 1.42, 0.03).at(x, 0.76, z),
        *[box(0.15, 0.68, 0.15, 0.02).at(x + a * 1.05, 0.36, z + b * 0.5) for a in (1, -1) for b in (1, -1)]
    )
    m.add("felt", box(2.24, 0.02, 1.12, 0.002).at(x, 0.846, z))
    ball = lathe([(0.0285 * np.sin(t), 0.0285 * (1 - np.cos(t))) for t in np.linspace(0.05, 3.09, 7)], 9, 80)
    for name, bx, bz in (
        ("white", -0.55, 0.12),
        ("red", 0.30, -0.21),
        ("yellow", 0.52, 0.18),
        ("blue", 0.71, -0.05),
        ("black", 0.44, 0.02),
        ("orange", 0.05, 0.31),
    ):
        m.add("props", paint(ball, name).at(x + bx, 0.857, z + bz))
    m.add("wood", rod((x - 0.95, 0.875, z + 0.42), (x + 0.45, 0.885, z + 0.25), 0.012, 6))
    m.add("lamp_warm", box(1.1, 0.03, 0.22, 0.01).at(x, 1.72, z))
    m.add("vinyl_red", box(1.2, 0.16, 0.34, 0.03).at(x, 1.82, z))
    m.add("steel", *[rod((x + s * 0.4, 1.9, z), (x + s * 0.4, 3.75, z), 0.006, 4) for s in (1, -1)])


def outside(m):
    """Roll-up door drums, the back door, signs, meters, ladder, downpipe."""
    for c, w in DOORS:
        m.add(
            "steel",
            rod((c - w / 2, DOOR_H + 0.12, -0.32), (c + w / 2, DOOR_H + 0.12, -0.32), 0.17, 12),
            box(w - 0.1, 0.10, 0.035, 0.006).at(c, DOOR_H - 0.10, -0.17),
        )
        m.add("steel", *[box(0.07, DOOR_H, 0.05, 0.006).at(c + s * (w / 2 - 0.035), DOOR_H / 2, -0.17) for s in (1, -1)])
        for k in range(4):  # the last slats of the curtain hang below the drum
            m.add("tin", box(w - 0.12, 0.085, 0.018, 0.006).at(c, DOOR_H + 0.02 - 0.09 * k + 0.09, -0.17))
    x = (BACK_DOOR[0] + BACK_DOOR[1]) / 2
    m.add("steel", box(0.93, 2.08, 0.05, 0.006).at(x, 1.05, -0.08), box(0.02, 0.12, 0.05, 0.004).at(x + 0.375, 1.02, -0.04))
    m.add("lamp_warm", lathe([(0.02, 0), (0.045, 0.03), (0.05, 0.06), (0.03, 0.10), (0, 0.11)][::-1], 10).turned("x", 180).at(x, 2.42, 0.20))
    m.add("steel", tube(curve([(x, 2.55, 0.0), (x, 2.55, 0.20), (x, 2.40, 0.20)], 0.06, 3), 0.012, 6))
    picture(m, "no_parking", 0.44, -4.87, 1.85, 0.012)
    picture(m, "beer_blue", 0.62, -0.60, 2.02, 0.012)
    picture(m, "beer_red", 0.40, 3.33, 1.95, 0.012)
    picture(m, "beer_banner", 0.98, -0.60, 1.42, 0.012)
    for s in (-1, 1):  # roof ladder
        m.add("steel", rod((7.05 + s * 0.21, 0.35, 0.16), (7.05 + s * 0.21, H + 0.95, 0.16), 0.016, 7))
    for y in np.arange(0.5, H + 0.5, 0.30):
        m.add("steel", rod((6.84, y, 0.16), (7.26, y, 0.16), 0.010, 6))
    m.add(
        "steel",
        rod((-7.0, 0.0, 0.05), (-7.0, 1.3, 0.05), 0.02, 7),
        box(0.24, 0.42, 0.14, 0.012).at(-7.0, 1.55, 0.08),
        rod((-7.0, 1.75, 0.05), (-7.0, H + 1.7, 0.05), 0.028, 8),
    )
    m.add("steel", lathe([(0, 0), (0.09, 0), (0.09, 0.07), (0, 0.075)], 14).turned("x", 90).at(-7.0, 1.60, 0.14))
    m.add(
        "steel",
        tube(curve([(-6.65, 0, 0.22), (-6.65, 0.55, 0.22), (-6.65, 0.55, 0.45), (-6.65, 0.0, 0.45)], 0.05, 3), 0.017, 7),
        box(0.20, 0.24, 0.16, 0.03, 1).at(-6.65, 0.62, 0.33),
        lathe([(0, 0), (0.10, 0), (0.10, 0.05), (0.03, 0.08), (0, 0.08)], 14).at(-6.65, 0.74, 0.33),
    )
    picture(m, "gas_meter", 0.13, -6.65, 0.63, 0.415)
    m.add("steel", rod((3.55, 0.1, 0.06), (3.55, H - 0.1, 0.06), 0.04, 8))


# ---------------------------------------------------------------- along the wall and in front of it
def lot(x, z):
    """The height of the ground under a point in front of the wall."""
    s, c = np.sin(np.radians(SPOT[0])), np.cos(np.radians(SPOT[0]))
    return float(ground.height(SPOT[1] * s - x * c - z * s, SPOT[1] * c + x * s - z * c))


def bulb_string(length=8.0, count=9):
    """A sagging cord of bare bulbs along +X from the origin."""
    m = Model("")
    t = np.linspace(0, 1, 25)
    sag = 0.16
    cord = np.stack([length * t, -sag * 4 * t * (1 - t), 0 * t], -1)
    m.add("cable", tube(cord, 0.006, 5, caps=False))
    for f in (np.arange(count) + 0.5) / count:
        x, y = length * f, -sag * 4 * f * (1 - f)
        m.add("cable", lathe([(0.0, -0.075), (0.017, -0.075), (0.017, -0.02), (0.006, 0.0)], 8).at(x, y, 0))
        m.add("bulb", lathe([(0.0, -0.165), (0.018, -0.160), (0.030, -0.135), (0.026, -0.105), (0.014, -0.075)], 10, 60).at(x, y, 0))
    return m


def yard(m):
    for thing, x, z, turn, up in (
        (props.ice_machine(), 4.75, 0.45, 0, 0),
        (props.propane_cage(), 6.55, 0.42, 0, 0),
        (props.picnic_table(), -4.2, 1.75, 6, 0),
        (props.dumpster(), 9.6, 0.3, 14, 0),
        (props.pallet(), 8.1, 1.1, 20, 0),
        (props.pallet(), 8.13, 1.08, 27, 0.14),
    ):
        m.merge(thing, x, lot(x, z) + up, z, turn)
    for x in (-7.2, 0.0):
        m.merge(bulb_string(), x, 3.92, 0.80)


def build(name):
    m = Model(name)
    for part in (walls, roof, roof_sign, neon_words, room, outside, yard):
        part(m)

    def lighter_inside(p, n, shade):
        return np.where((p[:, 2] < -0.1) & (np.abs(p[:, 0]) < W / 2 - 0.1), 0.45 + 0.55 * shade, shade)

    def dirt(p, n, shade, mat):  # splashed up from the lot, and lying on whatever is flat
        if mat in ("signs", "block", "concrete"):
            return 0 * shade
        return (p[:, 2] > -0.05) * (0.35 * smooth(0.25, 0.0, p[:, 1]) + 0.15 * smooth(0.6, 1.0, n[:, 1]) * (p[:, 1] < 2.5))

    m.build(
        {"block": box_layout(4.0), "wood": plank_layout(1.0), "concrete": box_layout(1.5), "*": box_layout(1.0)},
        rays=32,
        reach=1.6,
        ground=0.35,
        shade=lighter_inside,
        dust=dirt,
        tint=lambda p, n, mat: np.zeros(len(p)),
    )
    return m.trim(eyes())


def eyes():
    """Where somebody may stand and look at the house: anywhere on the lot, and along the front."""
    s, c = np.sin(np.radians(SPOT[0])), np.cos(np.radians(SPOT[0]))
    at = [(0.0, SPOT[1])]
    for r in (4.0, 8.0, 12.0, 15.0):
        for a in np.arange(16) * np.pi / 8:
            x, z = SPOT[1] * s - r * np.sin(a), SPOT[1] * c - r * np.cos(a)
            at.append((x * c - z * s, x * s + z * c))
    at += [(x, z) for x in np.linspace(-W / 2 - 4, W / 2 + 4, 9) for z in (1.4, 3.0)]
    return [(x, y, z) for x, z in at if z > 1.0 for y in (0.35, 1.2, 2.2, 5.0)]
