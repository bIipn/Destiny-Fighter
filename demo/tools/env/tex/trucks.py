"""The pickups: paint and its wear, glass, lamps, and one picture for all the rest: chrome, tyres, beds, trim and seats.

truck_paint is white, because each truck's colour comes from the scene. How it is laid out: trucks/fleet.py, paint_layout.
Who sits where in the shared pictures: trucks/atlas.py.
"""

from tex.canvas import *
from trucks.atlas import *

STEEL, RUST, PRIMER = srgb(150, 148, 143), srgb(112, 62, 34), srgb(92, 88, 84)
MUD = srgb(176, 156, 126)


def truck_paint():
    n, mm = 2048, 4000 / 2048
    v = (np.arange(n) + 0.5)[:, None] / n
    y = np.repeat(np.where(v > 0.5, (0.996 - v) / 0.492 * 2, 0.9), n, 1).astype(np.float32)  # metres above the ground, on the sides
    side = np.repeat((v > 0.5).astype(np.float32), n, 1)
    top = 1 - side
    rng = np.random.default_rng(4)
    low = step(0.95, 0.35, y) * side

    # Dents: door dings, hail, a shopping cart or two.
    height = np.zeros((n, n), np.float32)
    for _ in range(150):
        r, d = rng.uniform(5, 22), rng.uniform(0.25, 1.1)
        stamp(height, rng.uniform(0, n), rng.uniform(0, n), r, lambda q, dy, dx: -d * (1 - q * q) ** 2, np.add)
    for _ in range(26):  # creases
        r, a, d = rng.uniform(25, 70), rng.uniform(-0.5, 0.5), rng.uniform(0.5, 1.3)
        stamp(
            height,
            rng.uniform(n / 2, n),
            rng.uniform(0, n),
            r,
            lambda q, dy, dx: -d * np.exp(-(((dy * np.cos(a) + dx * np.sin(a)) / 0.12) ** 2)) * (1 - q * q) ** 2,
            np.add,
        )

    # Brush along the flanks, keys, straps: thin lines, mostly level.
    fine = streaks(n, 2600, 60, 0.0, 5, 0, 60) * 0.35
    brush = streaks(n, 520, 330, 0.35, 6, 0, 7) * step(0.35, 0.60, y) * step(1.35, 1.05, y) * step(0.38, 0.62, noise(n, 6, 7, 2)) * side
    brush = np.maximum(brush, streaks(n, 300, 210, 0.3, 8, 20, 60) * top * 0.7)
    deep = streaks(n, 34, 260, 0.6, 9, 2, 14)

    # Chips down to primer, and rust where they were left alone.
    chips = clamp(specks(n, 0.0011, 0.9, 10) * (low * 1.2 + 0.10) + specks(n, 0.00016, 2.0, 11) * (low * 1.6 + 0.12)) ** 0.8
    blister = step(0.77, 0.88, noise(n, 34, 12, 4, 0.7) + 0.13 * low - 0.12 * step(0.50, 0.75, y) - 0.30 * top)
    rust = clamp(blister + 0.7 * step(0.55, 1.0, blur(chips, 2) * 2.0) * low)
    drip = clamp(ndimage.uniform_filter1d(rust, 130, axis=0, origin=-64, mode="wrap") * 3.2) * noise((n, n), (5, 420), 13, 2) * side

    # Sun on the flat parts: the clear coat goes chalky in clouds. Dried drops and birds.
    chalk = step(0.46, 0.74, noise(n, 5, 14, 4, 0.6)) * top
    drops = np.zeros((n, n), np.float32)
    for _ in range(5200):
        r, d = rng.uniform(1.5, 6.5), rng.uniform(0.15, 0.8)
        stamp(drops, rng.uniform(0, n), rng.uniform(0, n), r, lambda q, dy, dx: d * np.exp(-(((q - 0.78) / 0.16) ** 2)))
    birds = np.zeros((n, n), np.float32)
    for _ in range(9):
        cy, cx = rng.uniform(40, n / 2 - 40), rng.uniform(0, n)
        for _ in range(7):
            stamp(birds, cy + rng.normal(0, 7), cx + rng.normal(0, 7), rng.uniform(2, 7), lambda q, dy, dx: 1 - q**3)

    # Rain has run down through the dust; mud has come up from the wheels.
    runs = noise((n, n), (4, 300), 15, 3, 0.7)
    film = clamp((0.20 + 0.75 * low) * (0.55 + 0.9 * (runs - 0.4)) * side + 0.24 * noise(n, 9, 16, 4) * top)
    spat = (
        clamp(
            specks(n, 0.010, 0.8, 17) * step(0.95, 0.25, y)
            + specks(n, 0.0016, 2.0, 18) * step(0.80, 0.25, y) * 1.4
            + specks(n, 0.00022, 4.5, 19) * step(0.62, 0.25, y) * 1.8
        )
        * side
    )
    height += spat * 0.9 * blur(spat, 1.0) + rust * (0.25 + 0.35 * grain(n, 1.0, 20)) * 0.5 - brush * 0.03 - chips * 0.10

    c = np.full((n, n, 3), 0.90, np.float32) * (1 + 0.05 * (noise(n, 4, 21, 3) - 0.5))[..., None]
    c = mix(c, rgb(0.78, 0.775, 0.76), chalk * 0.8)
    c = mix(c, c * 0.80, clamp(brush * 0.7 + fine * 0.35))
    c = mix(c, rgb(0.42, 0.41, 0.40), deep * 0.8)
    c = mix(c, MUD * 1.2, film * 0.45)
    c = mix(c, c * srgb(196, 140, 96), clamp(drip * 1.2) * 0.45)
    c = mix(c, PRIMER, chips * 0.9)
    c = mix(c, RUST * (0.7 + 0.6 * noise(n, 180, 22, 3))[..., None], rust * 0.95)
    c = mix(c, MUD, spat * 0.75)
    c = mix(c, rgb(0.80, 0.79, 0.74), birds * 0.9)
    c = mix(c, c * 1.06, drops * 0.5 * top)
    rough = 0.24 + 0.10 * noise(n, 14, 23, 4) + 0.34 * chalk + 0.30 * clamp(brush + fine * 0.6) + 0.30 * deep + 0.55 * film + 0.10 * drops
    rough = np.maximum.reduce([rough, 0.85 * rust, 0.90 * spat, 0.7 * birds, 0.6 * chips])
    save_color("truck_paint", c, 86)
    save_normal("truck_paint", normals(blur(height, 0.6), mm, 1.0, 1.2), 90, half=True)
    save_orm("truck_paint", 1 - 0.25 * rust - 0.2 * spat, clamp(rough), 0.0, 86, half=True)


def _chrome():
    """One picture covers a metre. Pits, haze, road film, a few freckles of rust."""
    n = 1024
    haze = noise(n, 5, 1, 5, 0.6)
    wipe = streaks(n, 900, 190, 1.2, 2, 0, 24)
    fine = streaks(n, 1500, 90, 0.0, 3, 0, 80)
    pits = specks(n, 0.0022, 0.7, 4) * step(0.42, 0.70, noise(n, 7, 5, 3))
    rust = clamp(specks(n, 0.00035, 1.8, 6) * 1.3 * step(0.46, 0.72, noise(n, 6, 7, 3)) + pits * 0.6)
    film = clamp(1.4 * noise((n, n), (3, 9), 8, 6, 0.8) - 0.55) * 0.55
    c = np.full((n, n, 3), 1.0) * (rgb(0.80, 0.80, 0.80) - 0.10 * haze[..., None])
    c = mix(c, RUST * 0.8, rust)
    c = mix(c, MUD, film * 0.22)
    bumps = normals(blur(-pits * 0.10 + rust * 0.18 + (noise(n, 9, 9, 2) - 0.5) * 0.9, 0.7), 1000 / n, 1.0, 0.8)
    rough = clamp(0.10 + 0.10 * haze + 0.10 * wipe + 0.14 * fine + 0.75 * rust + 0.45 * film)
    return c, bumps, _orm(1 - 0.3 * rust, rough, clamp(1 - rust - film * 0.28))


def _trim():
    """Black plastic, rubber seals and underbody paint: grained, greyed by the sun, dusty. One picture covers a metre."""
    n = 1024
    leather = blur(cells(n, 9000, 1)[0], 0.7)
    grey = step(0.40, 0.75, noise(n, 5, 2, 4, 0.6))
    scuff = streaks(n, 260, 60, 0.4, 3, 0, 50)
    c = np.full((n, n, 3), 1.0) * (0.040 + 0.050 * grey + 0.05 * scuff + 0.010 * grain(n, 0.7, 4))[..., None] * rgb(1.0, 0.98, 0.95)
    bumps = normals(clamp(leather, 0, 4) * 0.06, 1000 / n, 1.0, 0.5)
    return c, bumps, _orm(np.ones((n, n)), clamp(0.52 + 0.30 * grey + 0.2 * scuff + 0.05 * grain(n, 0.6, 5)), 0.0)


def _bed():
    """Painted steel that has carried pipe, gravel and dogs. One picture covers 1.67 m."""
    n = 1024
    wear = noise(n, 6, 1, 5, 0.65)
    slide = clamp(streaks(n, 700, 330, 0.5, 2, 90, 5) + streaks(n, 500, 240, 0.4, 3, 0, 60) * 0.8)
    bare = clamp(step(0.55, 0.75, wear) * (0.35 + slide) + slide * 0.35 * step(0.35, 0.6, wear))
    rust = clamp(step(0.72, 0.86, noise(n, 15, 4, 5, 0.7)) + bare * step(0.55, 0.75, noise(n, 30, 5, 3)) * 0.6)
    grit = specks(n, 0.004, 1.0, 6) * 0.8
    height = -0.12 * bare + 0.22 * rust * noise(n, 120, 7, 2) + 0.7 * grit + 1.6 * (noise(n, 7, 8, 2) - 0.5)
    c = mix(srgb(142, 139, 132), srgb(120, 117, 110), noise(n, 5, 9, 4))
    c = mix(c, STEEL * 0.8, bare)
    c = mix(c, RUST * (0.6 + 0.7 * noise(n, 90, 10, 3))[..., None], rust * 0.92)
    c = mix(c, MUD, clamp(0.32 * noise(n, 9, 11, 4) + grit))
    return (
        c,
        normals(blur(height, 0.6), 1000 / n, 1.0, 1.4),
        _orm(1 - 0.3 * rust, clamp(0.55 + 0.35 * rust - 0.15 * bare + 0.2 * grit), clamp(bare * 0.7 - rust)),
    )


# ---------------------------------------------------------------- tyres
def tread(w, p):
    """The tyre's pattern: two crooked grooves, centre blocks, shoulder blocks half a step out of line, thin cuts in the rubber.
    w: -1 to 1 from shoulder to shoulder; p: how many blocks along. Returns 1 on the blocks, and 1 where there is no cut."""
    saw = lambda a: np.abs((a % 1) - 0.5) * 2  # 0 at the half, 1 at the whole
    gap = lambda a: 0.5 - np.abs((a % 1) - 0.5)  # distance to the nearest whole number
    groove = lambda d, wide, soft=0.35: step(wide * (1 - soft), wide, np.abs(d))
    middle = np.abs(w + 0.045 * (saw(p) * 2 - 1))
    centre, slant = middle < 0.33, p + 0.55 * w
    across = np.where(centre, groove(gap(slant), 0.085), groove(gap(p + 0.5 + 0.10 * w), 0.105))
    sipe = np.where(centre, 0.022, 0.0176) * np.sin(w * 60)
    cuts = np.where(centre, groove(gap(slant * 3 + sipe), 0.030, 0.6), groove(gap((p + 0.5) * 3 + sipe), 0.028, 0.6))
    return groove(middle - 0.33, 0.050) * across, cuts


def _rubber():
    """Left: the tread, six pictures round the wheel. Right: the sidewall, two pictures round, its rim edge at the right.
    Drawn lying down (the tread on top) and turned at the end, because a strip repeats downward."""
    n = 1024
    yy, xx = np.mgrid[0:n, 0:n] + 0.5
    v = yy / n

    block, cuts = tread((v - 0.24) / 0.22, xx / n * 9)
    height_tread = 9.0 * block - 2.2 * block * (1 - cuts)

    # Sidewall: ribs, raised letters, a scuffed shoulder.
    t = (v - 0.52) / 0.46  # 0 at the shoulder, 1 at the rim
    wall = (
        0.6 * np.exp(-(((t - 0.86) / 0.02) ** 2))
        + 0.5 * np.exp(-(((t - 0.24) / 0.012) ** 2))
        + 0.35 * np.exp(-(((t - 0.72) / 0.008) ** 2))
        + 0.35 * np.exp(-(((t - 0.76) / 0.008) ** 2))
    )
    lugs = step(0.17, 0.15, t) * step(0.10, 0.16, 0.5 - np.abs((xx / n * 27 % 1) - 0.5))
    letters = text((n, n), "TIERRA MALA", "narrow", 62, 255, (0.52 + 0.46 * 0.47) * n, wide=1.25, spacing=5)
    letters = np.maximum(letters, text((n, n), "LT245/75R16", "narrow", 34, 650, (0.52 + 0.46 * 0.45) * n, wide=1.15, spacing=3))
    letters = np.maximum(letters, text((n, n), "ALL TERRAIN", "narrow", 26, 890, (0.52 + 0.46 * 0.47) * n, wide=1.1, spacing=3))
    knurl = 0.12 * (np.sin(xx * 0.9) > 0) * step(0.60, 0.62, t) * step(0.70, 0.68, t)
    wall = wall + 1.6 * lugs + 0.7 * letters + knurl
    height = np.where(v < 0.49, height_tread, wall)

    low = np.where(v < 0.49, 1 - block, 0)
    scuff = streaks(n, 700, 70, 0.4, 1, 0, 40)
    dust = clamp(0.16 + 0.35 * (noise(n, 5, 2, 6, 0.8) - 0.5) + 0.65 * low * noise(n, 40, 3, 3) * 1.4)
    c = np.full((n, n, 3), 1.0) * (0.034 + 0.018 * noise(n, 12, 4, 4) + 0.022 * scuff + 0.016 * np.where(v > 0.49, letters, 0))[..., None]
    c = mix(c, MUD * 0.55, dust * 0.55)
    unit = 0.40
    occl = np.where(v < 0.49, 0.30 + 0.70 * step(0.0, 0.9, block * (0.5 + 0.5 * cuts)), 1.0)
    orm = _orm(occl, clamp(0.80 + 0.12 * dust - 0.10 * scuff), 0.0)
    half = lambda a: (a[:, 0::2] + a[:, 1::2]) / 2
    bumps = half(normals(blur(height + 0.05 * grain(n, 0.8, 5), 0.7).T, unit, 0.8, 2.0))
    return half(c.swapaxes(0, 1)), bumps / np.linalg.norm(bumps, axis=-1, keepdims=True), half(orm.swapaxes(0, 1))


def _interior():
    """Sun-cracked vinyl and worn cloth. One picture covers half a metre."""
    n = 512
    weave = 0.5 + 0.25 * np.sin(np.arange(n) * 2 * np.pi / 4)[None, :] + 0.25 * np.sin(np.arange(n) * 2 * np.pi / 4)[:, None]
    worn = noise(n, 5, 1, 4, 0.6)
    crack = step(2.2, 0.4, cells(n, 500, 2)[0]) * step(0.52, 0.7, noise(n, 5, 3, 3))
    c = mix(srgb(98, 90, 80), srgb(74, 68, 62), worn) * (0.86 + 0.18 * weave)[..., None]
    c = np.tile(mix(c, srgb(150, 132, 104), crack * 0.5), (2, 1, 1))
    return c, np.broadcast_to(np.array([0.0, 0, 1]), c.shape), _orm(np.ones(c.shape[:2]), 0.85, 0.0)


def _orm(occlusion, rough, metal):
    return np.stack(np.broadcast_arrays(occlusion, rough, metal), -1)


def truck_parts():
    """All of these side by side, and a few plain colours in the last strip. How the parts get there: trucks/sheet.py."""
    w, h = PARTS
    color, bumps, orm = np.zeros((h, w, 3), np.float32), np.zeros((h, w, 3), np.float32), np.ones((h, w, 3), np.float32)
    bumps[..., 2] = 1
    chrome = _chrome()
    grey = chrome[0] * rgb(0.42, 0.43, 0.44), chrome[1], _orm(np.ones((h, h)), 0.42, 0.0)
    made = {
        "truck_chrome": chrome,
        "truck_grey": grey,
        "truck_bed": _bed(),
        "truck_interior": _interior(),
        "truck_rubber": _rubber(),
        "truck_trim": _trim(),
    }
    for kind, (first, wide) in STRIPS.items():
        for sheet, a in zip((color, bumps, orm), made[kind]):
            sheet[:, first - EDGE : first + wide + EDGE] = np.pad(a[:, :wide], ((0, 0), (EDGE, EDGE), (0, 0)), "symmetric")
        for side in (slice(first - EDGE, first), slice(first + wide, first + wide + EDGE)):
            bumps[:, side, 0] *= -1  # a mirrored edge leans the other way
    first, wide = SWATCH_STRIP[0] - EDGE, SWATCH_STRIP[1] + 2 * EDGE
    looks = {
        "truck_felt": (rgb(0.16, 0.145, 0.12), 0.90),
        "truck_booster": (rgb(0.30, 0.05, 0.12), 0.80),
        "truck_flag": (rgb(0.62, 0.16, 0.012), 0.75),
    }
    for i, name in enumerate(SWATCHES):
        cell = slice(i * SWATCH_HIGH, (i + 1) * SWATCH_HIGH), slice(first, first + wide)
        cloth = 1 + 0.10 * grain((SWATCH_HIGH, wide), 1.2, 60 + i)
        color[cell], orm[cell] = looks[name][0] * cloth[..., None], (1.0, looks[name][1], 0.0)
    save_color("truck_parts", color, 86)
    save_normal("truck_parts", bumps, 88)
    save_orm("truck_parts", *np.moveaxis(orm, -1, 0), 88, half=True)


# ---------------------------------------------------------------- lamps
def _grid(n):
    yy, xx = (np.mgrid[0:n, 0:n] + 0.5) / n * 2 - 1
    return yy, xx


def _faces(n):
    """Four headlight faces: round, square, projector, light guide with LED cells. Only the bulb itself is burning bright: the
    moulded glass around it has to stay dim, or the whole lamp turns into a white disc."""
    yy, xx = _grid(n)
    r = np.hypot(xx, yy)
    rng = np.random.default_rng(12)
    hot = lambda a, b, x=0.0, y=0.0: np.exp(-(((xx - x) / a) ** 2) - ((yy - y) / b) ** 2)
    warm = lambda e: rgb(1.0, 0.90, 0.74) * e[..., None] + rgb(0.10, 0.02, -0.06) * clamp(0.35 - e, 0, 0.35)[..., None]

    def moulded(across, down, e):
        """Pressed glass: upright flutes in rows, each bending the light a little differently."""
        i, j = np.floor((xx + 1) / 2 * across).astype(int).clip(0, across - 1), np.floor((yy + 1) / 2 * down).astype(int).clip(0, down - 1)
        a, b = (xx + 1) / 2 * across % 1, (yy + 1) / 2 * down % 1
        lean = rng.uniform(0.25, 0.75, (down, across))[j, i]
        flute = 0.22 + 0.78 * np.exp(-(((a - lean) / 0.30) ** 2))
        joint = step(0.0, 0.07, np.minimum(b, 1 - b)) * step(0.0, 0.10, np.minimum(a, 1 - a))
        return e * rng.uniform(0.65, 1.25, (down, across))[j, i] * flute * (0.35 + 0.65 * joint)

    # the filament, what the bowl throws forward (widest from side to side), and the bowl itself
    bowl = lambda size: 0.055 + 0.50 * hot(0.62 * size, 0.34 * size) + 0.16 * hot(0.9, 0.75)
    bulb = 2.6 * hot(0.13, 0.11) + 0.8 * hot(0.30, 0.20)
    round_ = (moulded(20, 7, bowl(1.0)) + bulb * (0.8 + 0.2 * np.abs(np.sin(xx * 31)))) * step(0.985, 0.93, r) + 0.02
    for a in (0.5, 2.6, 4.7):  # the three pips on the glass
        round_ += 0.06 * step(0.050, 0.030, np.hypot(xx - 0.80 * np.cos(a), yy - 0.80 * np.sin(a)))
    edge = step(1.0, 0.95, np.abs(xx)) * step(1.0, 0.92, np.abs(yy))
    square = (moulded(15, 5, bowl(1.1)) + bulb * (0.8 + 0.2 * np.abs(np.sin(xx * 23)))) * edge + 0.02
    ball = 0.05 + (0.35 + 1.6 * hot(0.42, 0.30, 0, 0.16)) * step(0.84, 0.74, r) * (0.35 + 0.65 * step(-0.16, 0.02, yy))  # cut off flat above
    glass = warm(ball) + rgb(0.10, 0.30, 0.85)[None, None] * (0.45 * np.exp(-(((r - 0.80) / 0.05) ** 2)))[..., None]  # and blue round the rim
    cell = lambda k, a: 2 * ((a + 1) / 2 * k % 1) - 1
    row = 0.05 + 1.9 * np.exp(-cell(8, xx) ** 2 / 0.10 - ((yy - 0.48) / 0.24) ** 2 * 1.2) + 0.22 * np.exp(-cell(8, xx) ** 2 / 0.6)
    led = np.where(yy > 0.02, row, 0.55)  # one row of cells for light bars; above it an even light guide
    return warm(round_), warm(square), glass, rgb(0.93, 0.97, 1.0) * led[..., None]


def _lens(h, w, colour):
    """A moulded lens with little pyramids under it and a small bulb behind, and some dirt on it."""
    yy, xx = np.mgrid[0:h, 0:w] + 0.5
    s = 15.0
    a, b = xx / s, (xx * 0.5 + yy * 0.866) / s
    prism = 0.30 + 0.70 * step(0.0, 0.42, np.minimum.reduce([a % 1, b % 1, (b - a) % 1]))
    u, v = xx / w * 2 - 1, yy / h * 2 - 1
    near = np.exp(-((u / 0.50) ** 2) - (v / 0.52) ** 2)
    edge = step(1.0, 0.90, np.abs(u)) * step(1.0, 0.95, np.abs(v))
    dirt = clamp(noise((h, w), (12, 6), 1, 5, 0.6) * 1.3 - 0.35)
    glow = (0.13 + 0.95 * near) * prism * (0.35 + 0.65 * edge) * (1 - 0.5 * dirt)
    return colour * glow[..., None] + rgb(1.0, 0.62, 0.25) * colour.max() * 0.35 * (near**6 * prism)[..., None]


def truck_lamps():
    """Every lamp on a truck. Lit ones shine LAMP_FULL times what this shows; truck_lamps_off is the same picture as plain glass."""
    n = 1024
    out = np.zeros((n, n, 3), np.float32)

    def paste(where, a):
        x0, y0, x1, y1 = [int(round(q * n)) for q in where]
        a = np.pad(a, ((4, 4), (4, 4), (0, 0)), "edge")
        y, x = max(y0 - 4, 0), max(x0 - 4, 0)
        out[y : y1 + 4, x : x1 + 4] = a[y - y0 + 4 :, x - x0 + 4 :][: n - y, : n - x]

    for where, a in zip((LENS_ROUND, LENS_RECT, LENS_PROJECTOR, LENS_LED), _faces(int(round(LENS_RECT[3] * n)) - int(round(LENS_RECT[1] * n)))):
        paste(where, a / LAMP_FULL)
    for where, colour in ((TAIL_RED, srgb(168, 12, 10)), (TAIL_AMBER, srgb(226, 104, 14))):
        box = [int(round(q * n)) for q in where]
        paste(where, _lens(box[3] - box[1], box[2] - box[0], colour) * 1.8 / LAMP_FULL)
    y, x = int(BULB[1] * n), int(BULB[0] * n)
    out[y - 60 : y + 60, x - 60 : x + 60] = (1.0, 0.72, 0.40)
    save_color("truck_lamps", out, 92)


# ---------------------------------------------------------------- glass
def truck_glass():
    """What sticks to the windows. The clean glass is cut away, so one looks right through the cab and out at the back.
    Left half: a windshield wiped by two blades, with its two paper stickers. Right half: side windows."""
    n = 512
    v, u = (np.mgrid[0:n, 0:n] + 0.5) / n  # v: 0 at the roof, 1 at the cowl
    x, y = (u - 0.5) * 1.55, (1 - v) * 0.78
    cloud = noise(n, (4, 6), 1, 4)
    rim = np.maximum(step(0.80, 1.0, v), 0.8 * step(0.42, 0.50, np.abs(u - 0.5)))  # rain washes it to the edges
    front = 0.004 + 0.05 * cloud + 0.45 * rim * cloud  # thin in the middle: in the sun, against a dark cab, every speck shows
    for cx, r in ((-0.44, 0.58), (0.20, 0.56)):  # the arcs the blades leave
        d, a = np.hypot(x - cx, y + 0.03), np.degrees(np.arctan2(y + 0.03, x - cx))
        front = mix(front, 0.006 + 0.03 * np.sin(d * 420) ** 8, step(r + 0.006, r - 0.006, d) * step(0.13, 0.15, d) * step(2, 6, a) * step(168, 164, a))
        front = np.maximum(front, 0.26 * np.exp(-(((d - r) / 0.011) ** 2)) * step(2, 30, a) * step(168, 130, a) * step(0.35, 0.75, noise(n, 9, 2, 3)))  # thin and broken: a whole line of it catches the eye
    side = 0.05 * step(0.45, 0.85, noise(n, (5, 5), 5, 4)) + 0.35 * step(0.74, 1.0, v) * noise(n, (3, 9), 6, 3)
    cover = np.concatenate([front, side], 1)
    grain = blur(np.random.default_rng(8).random((n, 2 * n)), 0.55)
    grain = np.argsort(np.argsort(grain.ravel())).reshape(grain.shape) / grain.size  # evenly spread, so that `cover` is the share that is dust
    alpha = clamp(0.5 + (cover - grain) * 12)
    c = mix(np.full((n, 2 * n, 3), 1.0) * rgb(0.130, 0.108, 0.078), rgb(0.085, 0.070, 0.050), noise((n, 2 * n), (6, 12), 9, 3))
    for x0, y0, x1, y1, paper in ((467, 408, 486, 446, rgb(0.62, 0.62, 0.58)), (446, 418, 463, 446, rgb(0.42, 0.52, 0.60))):
        c[y0:y1, x0:x1], alpha[y0:y1, x0:x1] = paper, 1
        c[y0 + 4 : y0 + 15, x0 + 3 : x1 - 3] = 0.03  # the month, in big figures
        c[y1 - 9 : y1 - 5, x0 + 2 : x1 - 2] = rgb(0.30, 0.04, 0.03)
    save_color("truck_glass", c, alpha=alpha, colours=24)


def truck_glass_dark():
    """Strother's tinted glass: too black to see in, so what it shows is the night outside: the line of the horizon and a few far lamps.
    Left half: windshield. Right half: side windows. The bottom right corner is the pale ground edge of a pane."""
    h, w = 512, 1024
    y, x = np.mgrid[0:h, 0:w] + 0.5
    line = np.where(x < w / 2, 300 - 10 * np.abs(x - 256) / 256, 330 + 9 * np.sin(x / 70) - 14 * step(700, 760, x) * step(980, 900, x))
    sky = mix(rgb(0.055, 0.065, 0.105), rgb(0.235, 0.215, 0.235), np.exp(-np.clip(line - y, 0, None) / 105))
    c = mix(sky, rgb(0.040, 0.036, 0.032), step(-5, 9, y - line))
    for cx, cy, r, colour in (
        (600, 282, 7, (1.0, 0.55, 0.16)),
        (655, 300, 5, (1.0, 0.5, 0.14)),
        (742, 262, 6, (0.62, 0.9, 0.8)),
        (846, 246, 5, (0.95, 0.08, 0.05)),
        (850, 296, 6, (1.0, 0.55, 0.16)),
    ):
        c = c + (0.9 * step(r + 3, r - 3, np.hypot(x - cx, y - cy)) + 0.10 * np.exp(-np.hypot(x - cx, y - cy) / 16))[..., None] * colour
    film = 0.012 * noise((h, w), (6, 12), 5, 4) + 0.02 * step(0.80, 1.0, y / h) + 0.02 * specks((h, w), 0.002, 0.9, 6)
    c = blur(c, 1.5) + film[..., None] * rgb(1, 0.9, 0.7)
    c[-24:, -24:] = (0.55, 0.72, 0.66)
    save_color("truck_glass_dark", c, 90)


def truck_tank():
    """Moulded white plastic, stained by hard water up to where it usually stands. One picture covers a metre."""
    n = 512
    v = (np.arange(n) + 0.5)[:, None] / n
    y = 2 - v  # heights around 1 to 2 m
    y = np.where(y > 1.70, y - 1, y)  # 0.70 to 1.70 m, the tank's own height
    full = step(1.33, 1.29, y)
    stain = np.exp(-(((y - 1.31) / 0.018) ** 2))
    c = mix(np.full((n, n, 3), 1.0) * srgb(214, 212, 198), srgb(186, 186, 168), full * np.ones((n, n)))
    c = mix(c, srgb(140, 122, 92), clamp(stain * (0.5 + noise(n, (4, 30), 1, 3)) * 0.7))
    runs = clamp(noise((n, n), (3, 70), 2, 3) * 1.6 - 0.6)
    c = mix(c, MUD * 0.8, clamp(runs * 0.55 + 0.25 * noise(n, 7, 3, 4)))
    save_color("truck_tank", c, 86)


def driver():
    w, h = 512, 256
    sheet = np.zeros((h, w, 3), np.float32)
    for part, (u0, v0, u1, v1) in WEARS.items():
        im = Image.open(os.path.join(OUT, "..", "characters", DRIVER + "_" + part + ".jpg")).convert("RGB")
        x0, y0, x1, y1 = (round(q) for q in (u0 * w, v0 * h, u1 * w, v1 * h))
        im = im.resize((x1 - x0, y1 - y0), Image.Resampling.LANCZOS)
        sheet[y0:y1, x0:x1] = srgb(*np.moveaxis(np.asarray(im, np.float32), -1, 0)).reshape(3, y1 - y0, -1).transpose(1, 2, 0)
    save_color("driver", sheet, 86)


PICTURES = [truck_paint, truck_parts, truck_lamps, truck_glass, truck_glass_dark, truck_tank, driver]
