"""The distance: what stands out there in the dark between the trucks and the stars, all of it one model in the lot's own space.

These things are only a few pixels tall, so they are outlines with lamps on them. The lamps are drawn larger than life: a lens
would smear them anyway, and anything under two pixels flickers. From inside the ring the trucks hide whatever stands lower than
about four degrees, so the things that count reach up to between five and fourteen. Azimuths are the scene's: 0 is +Z, 90 is +X,
where the icehouse stands.
"""

from kit import *
from place import icehouse
from place.props import paint

ROAD = 46.0  # how far off the highway passes, behind the icehouse
PUMPS = [(262.0, 105.0, 330), (222.0, 190.0, 40)]  # azimuth, distance, turn
TANKS = (283.0, 120.0)
GLARE = 1.8  # how much larger than life every lamp is drawn
RIM = 0.55  # how much of a pool of light is bright enough to be worth drawing
D, L = "far_dark", "far_lights"
SWATCHES = ["sodium", "mercury", "white", "white_dim", "red", "amber_dim", "head", "black"]  # the top half of env/lamps.jpg, 4 across
POOL_WARM, POOL_COOL, FLAME, WINDOW = (0, 0.5, 0.25, 0.75), (0.25, 0.5, 0.5, 0.75), (0.5, 0.5, 0.75, 1.0), (0.75, 0.5, 1.0, 0.75)
EDGE = 460.0  # how far off the hills stand. Farther out, the haze of the day turns them paler than the sky
TOWER = (14.0, 440.0, 90.0)  # the radio mast: azimuth, distance, height
YARD_LAMPS = [  # single lamps on poles in the lots and lease roads round about: azimuth, distance, height, colour
    (186.0, 58.0, 9.6, "sodium"),
    (233.0, 74.0, 9.2, "mercury"),
    (297.0, 61.0, 9.6, "sodium"),
    (341.0, 83.0, 9.4, "mercury"),
    (30.0, 66.0, 9.6, "sodium"),
]


def swatch(g, name):
    i = SWATCHES.index(name)
    return g.mapped_flat((i % 4 + 0.5) / 4, (i // 4 + 0.5) / 4)


def lamp(x, y, z, size, colour, near=False):
    """A lit ball with few sides. near: rounder, for the ones that are more than a dot."""
    r = size * GLARE / 2
    half = [(0, -1), (0.5, -0.87), (0.87, -0.5), (1, 0), (0.87, 0.5), (0.5, 0.87), (0, 1)] if near else [(0, -1), (0.87, -0.5), (0.87, 0.5), (0, 1)]
    return swatch(lathe([(r * a, r * b) for a, b in half], 14 if near else 6, 60).at(x, y, z), colour)


def pool(w, h, colour):
    """The light a lamp throws on a wall or on the ground, facing +Z. Only as far out as it can be seen: its rim would be a black card by day."""
    u0, v0, u1, v1 = colour
    u, v, du, dv = (u0 + u1) / 2, (v0 + v1) / 2, (u1 - u0) / 2 * RIM, (v1 - v0) / 2 * RIM
    return disc(0.5, 10, (u - du, v - dv, u + du, v + dv)).scaled(w * RIM, h * RIM)


def wall(w, h, colour):
    """A wall or a pipe with a lamp on it: the bright middle of such a pool, cut off where the wall ends."""
    u0, v0, u1, v1 = colour
    du, dv = (u1 - u0) * 0.30, (v1 - v0) * 0.30
    return card(w, h, (u0 + du, v0 + dv, u1 - du, v1 - dv))


def toward(g, az, r, turn=0):
    """Out to where it stands, its +Z looking back at the lot."""
    a = np.radians(az)
    return g.turned("y", az + 180 + turn).at(r * np.sin(a), 0, r * np.cos(a))


def lattice(y0, y1, w0, w1, levels, leg, brace):
    """A four-legged mast with a zigzag in each side."""
    out = []
    y = np.linspace(y0, y1, levels + 1)
    w = np.interp(y, (y0, y1), (w0, w1)) / 2
    corners = [(1, 1), (-1, 1), (-1, -1), (1, -1)]
    for i, (sx, sz) in enumerate(corners):
        out.append(rod((sx * w[0], y0, sz * w[0]), (sx * w[-1], y1, sz * w[-1]), leg, 4))
        tx, tz = corners[(i + 1) % 4]
        for k in range(levels):
            a, b = (sx, sz), (tx, tz)
            if k % 2:
                a, b = b, a
            out.append(rod((a[0] * w[k], y[k], a[1] * w[k]), (b[0] * w[k + 1], y[k + 1], b[1] * w[k + 1]), brace, 3))
            out.append(rod((sx * w[k], y[k], sz * w[k]), (tx * w[k], y[k], tz * w[k]), brace, 3))
    return join(out)


MESAS = [  # azimuth of the middle, half its width in degrees, height, width of the loose slope at each end in degrees
    (184, 9, 25, 8),
    (199, 4, 17, 6),
    (222, 5, 14, 6),
    (239, 7, 22, 9),
    (255, 5, 30, 7),
    (296, 9, 19, 8),
    (311, 4, 24, 6),
    (336, 5, 14, 5),
    (354, 8, 26, 8),
    (27, 6, 19, 7),
]


def waves(az, counts, seed):
    """Something irregular between -1 and 1 that closes after a full turn."""
    return sum(np.sin(np.radians(az * k) + seed * k * k) for k in counts) / len(counts) ** 0.5 / 1.5


def mesas():
    """Low flat-topped hills in the west and the south, with a mile of nothing in between: a band of cliff, and below it what fell off."""
    az = np.arange(0, 360, 0.6)
    top = 3.1 + 0.7 * waves(az, (3, 5, 8), 1.3)
    for mid, half, high, slope in MESAS:
        out = np.abs((az - mid + 180) % 360 - 180) - half + 0.45 * waves(az, (17, 31, 53), mid)  # degrees beyond the rim
        fallen = 0.60 * np.clip(1 - (out - 0.6) / slope, 0, 1) ** 1.4
        flat = high * (1 + 0.05 * waves(az, (7, 13, 29, 67), mid) - 0.13 * smooth(0.25, 0.45, waves(az, (9, 21, 34), mid + 1)))  # here and there a step lower
        top = np.maximum(top, flat * np.where(out < 0, 1, np.maximum(fallen, 1 - 0.55 * out)))
    gully = waves(az, (61, 97, 143), 0.7)
    rows = []
    for y, back, cut in ((-0.10, 1.25, 0.05), (0.18, 0.95, 0.12), (0.40, 0.55, 0.10), (0.62, 0.22, 0.05), (0.96, 0.04, 0.07), (1.0, -0.25, 0.0)):
        r = EDGE - top * (back + cut * gully)
        rows.append(np.stack([r * np.sin(np.radians(az)), top * y, r * np.cos(np.radians(az))], -1))
    g = soft_normals(np.concatenate(rows), oriented_quads(rows), 60)
    return g.mapped(np.stack([g.p[:, 0], g.p[:, 2] + 0.7 * g.p[:, 1]], -1) / 24)


def in_shadow(p, n, shade):
    """The hills are painted dark, the cliff darker than the slope below it, or the haze of the day would swallow them."""
    az, r = np.degrees(np.arctan2(p[:, 0], p[:, 2])), np.hypot(p[:, 0], p[:, 2])
    streaks = waves(az, (61, 97, 143), 0.7) + 0.7 * waves(az, (211, 293), 1.9)
    return np.where(r > EDGE * 0.7, np.clip(lerp(0.34, 0.66, smooth(0.45, 0.85, n[:, 1])) - 0.05 * streaks, 0.15, 0.9), shade)


def oriented_quads(rows):
    """The triangles of a wall all round, facing the middle."""
    p = np.concatenate(rows)
    return oriented(p, -unit(p * (1, 0, 1)), quads(len(rows), len(rows[0]), False, True)).t


def brush(rng):
    """The ragged line of the bushes halfway out."""
    az = np.arange(0, 360, 0.6)
    top = 1.4 + 0.012 * np.abs(waves(az, (61, 97, 150), 0.7)) + rng.uniform(0, 0.9, len(az)) * (rng.random(len(az)) > 0.45)
    x, z = 285 * np.sin(np.radians(az)), 285 * np.cos(np.radians(az))
    p = np.concatenate([np.stack([x, 0 * x - 1, z], -1), np.stack([x * 1.004, top, z * 1.004], -1)])
    return oriented(p, -unit(p * (1, 0, 1)), quads(2, len(az), False, True))


def road(z):
    """A point z metres along the highway: its azimuth and distance."""
    a = icehouse.SPOT[0]
    return a + np.degrees(np.arctan2(z, ROAD)), np.hypot(z, ROAD)


def rig(tall=46.0, levels=9):
    """A drilling rig: the mast with its string of lights, the floor under floodlights, the sheds at its feet."""
    dark = [lattice(8, tall, 6.4, 2.6, levels, 0.22, 0.10), box(3.2, 1.3, 3.2, 0.05).at(0, tall + 0.6, 0), box(13, 0.8, 11, 0.05).at(0, 8.0, 0)]
    for x in (-5.8, 5.8):
        for z in (-4.8, 4.8):
            dark.append(rod((x, 0, z), (x, 8, z), 0.35, 4))
        dark.append(rod((x, 0, -4.8), (x, 8, 4.8), 0.22, 4))
    dark += [
        box(5, 3.2, 3, 0.05).at(7.5, 9.9, -2),
        box(14, 3.4, 4, 0.05).at(-17, 1.7, 3),
        box(9, 5, 4, 0.05).at(15, 2.5, 4),
        box(24, 2.4, 3, 0.05).at(4, 1.2, 10),
    ]
    dark.append(rod((-3, 9, 6), (-13, 1, 12), 0.35, 4))  # the slide up to the floor
    lit = [lamp(0, tall + 1.9, 0, 0.7, "red")]
    for k, y in enumerate(np.linspace(12, tall - 1.5, 8)):
        w = np.interp(y, (8, tall), (3.2, 1.3)) + 0.25
        lit += [lamp(-w, y, w, 0.42, "white"), lamp(w, y + 1.6, w, 0.42, "white_dim")]
    lit += [
        lamp(-6, 11.4, 5.6, 0.6, "white"),
        lamp(5.2, 12.2, 5.6, 0.7, "sodium"),
        lamp(-17, 4.4, 5.4, 0.5, "sodium"),
        lamp(14, 6.2, 6.4, 0.5, "white_dim"),
    ]
    lit += [wall(12, 2.6, POOL_WARM).at(0.5, 9.7, 5.4), wall(14, 3.3, POOL_COOL).at(-17, 1.65, 5.1), wall(9, 4.9, POOL_WARM).at(15, 2.45, 6.1)]
    return dark, lit


def farm():
    """A frame house with one window still lit, a yard lamp on a pole, a windmill, two trees."""
    dark = [
        box(12, 3.2, 7.5, 0.02).at(0, 1.6, 0),
        plate([(-6.6, 3.1), (6.6, 3.1), (6.0, 5.7), (-6.0, 5.7)], 4.0, 0.02).at(0, 0, 0),
        box(0.7, 1.8, 0.7, 0.02).at(3.6, 6.0, 0),
    ]
    dark += [rod((-14, 0, 2), (-14, 8.2, 2), 0.11, 5), rod((-14, 8.1, 2), (-12.6, 8.5, 2.6), 0.06, 4)]
    dark.append(lattice(0, 11, 3.0, 0.5, 5, 0.07, 0.04).at(17, 0, -4))
    for a in np.arange(0, 360, 20):
        dark.append(plate([(-0.16, 0.45), (0.16, 0.45), (0.30, 1.75), (-0.30, 1.75)], 0.03, 0.002).turned("z", a).turned("y", 24).at(17, 11.4, -3.6))
    dark.append(plate([(0, -0.12), (1.3, -0.5), (2.1, -0.5), (2.1, 0.5), (1.3, 0.5), (0, 0.12)], 0.03, 0.002).turned("y", 114).at(17, 11.4, -4.0))
    for x, z, r in ((-9.5, -3, 2.7), (10.5, 3.5, 2.1), (24, -8, 2.4)):
        crown = [(0, -0.75), (0.7, -0.5), (1.0, 0.0), (0.75, 0.5), (0.3, 0.72), (0, 0.75)]
        dark += [lathe([(r * a, r * b) for a, b in crown], 9, 80).at(x, r * 1.25, z), rod((x, 0, z), (x, r, z), 0.16, 4)]
    lit = [card(1.3, 1.5, WINDOW).at(-2.3, 1.75, 3.78), lamp(1.3, 2.6, 4.1, 0.34, "amber_dim"), pool(4.4, 3.0, POOL_WARM).at(1.3, 1.55, 3.77)]
    lit += [lamp(-12.5, 8.35, 2.6, 0.55, "mercury"), pool(7, 5, POOL_COOL).turned("x", -90).at(-12.5, 0.35, 3.5)]
    return dark, lit


def plant():
    """A gas plant: columns with a lamp at every landing, a pipe rack, tanks."""
    dark, lit = [], []
    for x, h, r in ((-6, 31, 1.25), (-1.5, 23, 0.95), (5, 16, 1.5)):
        dark.append(lathe([(r, 0), (r, h - 1), (r * 0.6, h), (0, h + 0.2)], 10, 50).at(x, 0, 0))
        for k, y in enumerate(np.arange(4.5, h, 6.5)):
            dark.append(box(2 * r + 1.7, 0.18, 2 * r + 1.7, 0).at(x, y - 1.1, 0))
            lit.append(lamp(x + (1 if k % 2 else -1) * (r + 0.6), y, r + 0.8, 0.70, "white" if k % 3 else "sodium"))
        lit.append(wall(1.6 * r, h * 0.55, POOL_COOL).at(x, h * 0.4, r + 0.1))
    for x in np.arange(10, 40, 5.0):
        dark.append(rod((x, 0, 0), (x, 6.5, 0), 0.18, 4))
        if x % 10 == 0:
            lit.append(lamp(x, 7.3, 1.0, 0.62, "sodium"))
    dark += [box(30, 0.7, 2.4, 0).at(24, 6.0, 0), box(30, 0.5, 2.0, 0).at(24, 4.2, 0)]
    lit += [wall(28, 0.7, POOL_WARM).at(24, 6.0, 1.3), wall(28, 0.5, POOL_WARM).at(24, 4.2, 1.1)]
    for x in (-15, -21, -27):
        dark.append(lathe([(2.6, 0), (2.6, 6.8), (0.3, 7.6), (0, 7.7)], 14, 40).at(x, 0, -2))
        lit.append(wall(3.6, 6.6, POOL_COOL).at(x, 3.4, 0.7))
    lit.append(lamp(-18, 8.6, 1, 0.62, "white_dim"))
    return dark, lit


def far_flare():
    """Another gas flare, too far off to light anything. Tall, so that its flame never seems to sit on the roof of a pickup."""
    flame = lathe([(0.25, 0), (0.95, 1.4), (1.15, 2.6), (0.8, 4.2), (0.3, 5.6), (0, 6.3)], 8, 70)
    u0, v0, u1, v1 = FLAME
    flame.uv = np.stack([0 * flame.p[:, 0] + (u0 + u1) / 2, lerp(v1 - 0.02, v0 + 0.02, flame.p[:, 1] / 6.3)], -1)
    bent = flame.bent(lambda p: p + np.stack([0.09 * np.clip(p[:, 1], 0, None) ** 1.6, 0 * p[:, 1], 0 * p[:, 1]], -1)).at(0, 38.2, 0)
    return [rod((0, 0, 0), (0, 38, 0), 0.28, 5), box(6, 2.6, 3, 0).at(7, 1.3, 0)], [bent, lamp(6, 3.4, 2, 0.8, "sodium")]


def town(rng):
    """Saltcedar, ten miles down the road: a handful of lamps on the line of the horizon and the lamp on the water tower."""
    tank = lathe([(0, 21), (3.4, 21.6), (4.3, 23.5), (4.3, 26.5), (3.0, 28.4), (0, 29)], 12, 50)
    dark = [
        tank,
        *[rod((3.6 * c, 0, 3.6 * s), (2.9 * c, 22, 2.9 * s), 0.22, 4) for c, s in ((0.7, 0.7), (-0.7, 0.7), (-0.7, -0.7), (0.7, -0.7))],
        rod((0, 0, 0), (0, 22, 0), 0.5, 5),
    ]
    lit = [lamp(0, 30.0, 0, 1.1, "red")]
    for i in range(26):
        x = rng.normal(0, 34) + (20 if i % 3 else -28)
        lit.append(
            lamp(
                x,
                rng.uniform(1.5, 5.0) + 6.0 * (i % 9 == 0),
                rng.uniform(0, 16),
                rng.uniform(0.75, 1.15),
                rng.choice(["sodium", "amber_dim", "white_dim", "mercury", "sodium"]),
            )
        )
    for i in range(7):
        w = rng.uniform(8, 20)
        dark.append(box(w, rng.uniform(4, 7.5), 5, 0).at(rng.uniform(-60, 60), 2, -4))
    return dark, lit


def yard_lamp(h, colour, size):
    """A lamp on a pole and the light it throws on the ground, which from here is only a thin bright line."""
    dark = [rod((0, -0.8, 0), (0, h, 0), 0.10, 6), rod((0, h - 0.1, 0), (0, h + 0.15, 1.1), 0.04, 4)]
    dark.append(lathe([(0.62 * size, 0.30 * size), (0.50 * size, 0.75 * size), (0.10, 1.05 * size), (0, 1.05 * size)], 10, 50).at(0, h + 0.05, 1.15))  # its hood
    ground = pool(15, 15, POOL_COOL if colour == "mercury" else POOL_WARM).turned("x", -90).at(0, 0.42, 1.0)
    return dark, [lamp(0, h + 0.05, 1.15, size, colour, near=True), ground]


def phone_mast(h=58.0):
    """A thin mast with a ring of aerials at the top."""
    dark = [lattice(0, h, 1.7, 0.7, 8, 0.10, 0.06), box(4, 2.6, 3, 0).at(4, 1.3, 0)]
    for a in range(0, 360, 60):
        dark.append(box(0.32, 2.2, 0.16, 0).at(0, h - 2.5, 1.5).turned("y", a))
    return dark, [lamp(0, h + 0.8, 0, 0.75, "red"), lamp(4, 3.2, 1.6, 0.5, "white_dim")]


def road_lamp():
    """A sodium lamp on a bent pole, as they stand where two highways meet."""
    pole = tube(curve([(0, -0.5, 0), (0, 9.0, 0), (0, 10.2, 1.2), (0, 10.4, 2.8)], 0.8, 3), 0.10, 5)
    return [pole], [lamp(0, 10.25, 2.9, 0.50, "sodium")]


def out_there(rng):
    """Everything that stands out there: what of it is dark, and its lamps."""
    places = [
        (rig(), 204.0, 236.0, 20),
        (rig(32.0, 6), 349.0, 425.0, -35),
        (farm(), 41.0, 232.0, -12),
        (plant(), 146.0, 345.0, 18),
        (far_flare(), 250.0, 410.0, 0),
        (town(rng), 323.0, 440.0, 0),
        (phone_mast(), 306.0, 330.0, 10),
    ]
    places += [(yard_lamp(h, colour, 0.0045 * r), a, r, 40 * (i % 3 - 1)) for i, (a, r, h, colour) in enumerate(YARD_LAMPS)]
    places += [(road_lamp(), *road(z), 90 if z > 0 else -90) for z in (118, 152, 186, -112, -150, -188)]
    (a0, r0, _), (a1, r1, _), (a2, r2) = *PUMPS, TANKS
    places += [(yard_lamp(6.4, "mercury", 0.40), a0 + 2.6, r0 - 3, 0), (yard_lamp(6.4, "sodium", 0.52), a1 - 1.8, r1 - 3, 0)]
    places += [(yard_lamp(8.0, "sodium", 0.42), a2 - 4.4, r2 - 4, 0), (yard_lamp(8.6, "white_dim", 0.42), a2 + 3.0, r2 + 3, 0)]
    return [[toward(g, az, r, turn) for (dark, lit), az, r, turn in places for g in (dark, lit)[k]] for k in (0, 1)]


def build(name):
    """The hills, the brush, and the outlines of what people have put up there."""
    m = Model(name)
    rng = np.random.default_rng(17)
    m.add("dirt", mesas())
    m.add(D, brush(rng), *out_there(rng)[0])
    az, r, h = TOWER
    m.add(D, toward(lattice(0, h, 1.5, 1.1, 12, 0.16, 0.08), az, r), toward(box(5, 3, 4, 0).at(6, 1.5, 0), az, r))
    m.parts[D] = [outline(join(m.parts[D]))]
    return m.build({}, rays=0, shade=in_shadow)


def lamps(name):
    """All the lamps of it and the light they throw: by themselves, for by day they are out."""
    m = Model(name)
    m.add(L, *out_there(np.random.default_rng(17))[1])
    return m.build({}, rays=0)


def outline(g):
    """Only its shape against the sky matters: one point for each corner, no edges."""
    p, at = np.unique(np.round(g.p, 3), axis=0, return_inverse=True)
    t = at.ravel()[g.t]
    t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
    return soft_normals(p, t, 180).mapped_flat(0.5, 0.5)


def tower_lamps(name):
    """The red lamps of the radio mast, by themselves so that the game can blink them. Origin at the foot of the mast."""
    m = Model(name)
    h = TOWER[2]
    m.add(L, lamp(0, h + 0.6, 0, 1.35, "red"), *[lamp(s * 1.0, y, 0, 0.95, "red") for y in (h * 0.36, h * 0.68) for s in (1, -1)])
    return m.build({}, rays=0)


def car(name):
    """A car out on the highway, seen from a hundred metres: two white lamps in front, two red ones behind. Nose toward +Z."""
    m = Model(name)
    side = lambda p, w: plate(p, w, 0.04).turned("y", -90)  # an outline seen from the side, (along, up)
    low = side([(-2.55, 0.42), (2.45, 0.42), (2.52, 0.72), (2.40, 0.98), (1.15, 1.10), (-2.50, 1.12), (-2.60, 0.80)], 1.86)
    cab = side([(1.10, 1.06), (0.35, 1.66), (-1.35, 1.70), (-2.15, 1.10)], 1.56)
    m.add("props", paint(low, "white"), paint(side([(-0.25, 1.655), (-1.28, 1.685), (-1.28, 1.72), (-0.25, 1.69)], 1.44), "white"))
    m.add(L, *[swatch(g, "black") for g in [cab] + [rod((x - 0.11, 0.36, z), (x + 0.11, 0.36, z), 0.36, 9) for x in (-0.83, 0.83) for z in (-1.60, 1.55)]])
    for s in (1, -1):
        m.add(L, lamp(s * 0.70, 0.72, 2.33, 0.34, "head"), lamp(s * 0.74, 0.82, -2.33, 0.26, "red"))
    return m.build({}, rays=0)
