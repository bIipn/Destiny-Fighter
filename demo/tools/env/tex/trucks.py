"""The pickups: paint and its wear, chrome, tyres, lamps, beds, trim, glass and seats.

truck_paint is white, because each truck's colour comes from the scene. How it is laid out: trucks/fleet.py, paint_layout.
"""

from tex.canvas import *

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
    save_normal("truck_paint", normals(blur(height, 0.6), mm, 1.0, 1.2), 90)
    save_orm("truck_paint", 1 - 0.25 * rust - 0.2 * spat, clamp(rough), 0.0, 84)


def truck_chrome():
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
    save_color("truck_chrome", c, 86)
    save_normal("truck_chrome", normals(blur(-pits * 0.10 + rust * 0.18 + (noise(n, 9, 9, 2) - 0.5) * 0.9, 0.7), 1000 / n, 1.0, 0.8), 88)
    save_orm(
        "truck_chrome",
        1 - 0.3 * rust,
        clamp(0.10 + 0.10 * haze + 0.10 * wipe + 0.14 * fine + 0.75 * rust + 0.45 * film),
        clamp(1 - rust - film * 0.28),
        84,
    )


def truck_trim():
    """Black plastic, rubber seals and underbody paint: grained, greyed by the sun, dusty."""
    n = 512
    leather = blur(cells(n, 2600, 1)[0], 0.6)
    grey = step(0.40, 0.75, noise(n, 5, 2, 4, 0.6))
    scuff = streaks(n, 260, 60, 0.4, 3, 0, 50)
    c = np.full((n, n, 3), 1.0) * (0.040 + 0.050 * grey + 0.05 * scuff + 0.010 * grain(n, 0.7, 4))[..., None] * rgb(1.0, 0.98, 0.95)
    save_color("truck_trim", c, 84)
    save_normal("truck_trim", normals(clamp(leather, 0, 3) * 0.10, 2.0, 1.0, 0.5), 86)
    save_orm("truck_trim", 1.0, clamp(0.52 + 0.30 * grey + 0.2 * scuff + 0.05 * grain(n, 0.6, 5)), 0.0, 82)


def truck_bed():
    """Painted steel that has carried pipe, gravel and dogs. One picture covers a metre."""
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
    save_color("truck_bed", c, 84)
    save_normal("truck_bed", normals(blur(height, 0.6), 1000 / n, 1.0, 1.4), 88)
    save_orm("truck_bed", 1 - 0.3 * rust, clamp(0.55 + 0.35 * rust - 0.15 * bare + 0.2 * grit), clamp(bare * 0.7 - rust), 84)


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


def truck_rubber():
    """Top: the tread, six pictures round the wheel. Bottom: the sidewall, two pictures round, its rim edge at the bottom."""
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
    save_color("truck_rubber", c, 86)
    unit = 0.40
    save_normal("truck_rubber", normals(blur(height + 0.05 * grain(n, 0.8, 5), 0.7), unit, 0.8, 2.0), 90)
    save_orm(
        "truck_rubber",
        np.where(v < 0.49, 0.30 + 0.70 * step(0.0, 0.9, block * (0.5 + 0.5 * cuts)), 1.0),
        clamp(0.80 + 0.12 * dust - 0.10 * scuff),
        0.0,
        84,
    )


# ---------------------------------------------------------------- lamps
def _grid(n):
    yy, xx = (np.mgrid[0:n, 0:n] + 0.5) / n * 2 - 1
    return yy, xx


def truck_lens():
    """Four lamp faces, two by two: round, square, projector, LED cells. Lit lamps multiply their glow by this."""
    n = 512
    yy, xx = _grid(n)
    r = np.hypot(xx, yy)
    flutes = 0.80 + 0.20 * np.abs(np.sin(xx * 34)) ** 0.7
    blocks = 0.90 + 0.10 * (np.sin(yy * 21) > 0)
    hot = lambda a, b: np.exp(-((xx / a) ** 2) - (yy / b) ** 2)
    round_ = (0.36 + 0.80 * hot(0.55, 0.42) + 0.35 * hot(0.20, 0.18)) * flutes * blocks * step(1.0, 0.94, r)
    for a in (0.5, 2.6, 4.7):  # the three pips on the glass
        round_ *= 1 - 0.45 * step(0.055, 0.035, np.hypot(xx - 0.80 * np.cos(a), yy - 0.80 * np.sin(a)))
    square = (
        (0.34 + 0.75 * hot(0.62, 0.55) + 0.45 * hot(0.17, 0.24))
        * (0.78 + 0.22 * np.abs(np.sin(xx * 26)) ** 0.6)
        * (0.92 + 0.08 * (np.sin(yy * 15) > 0))
    )
    ball = (0.55 + 0.60 * hot(0.55, 0.50)) * step(0.92, 0.80, r) + 0.18
    ball *= 1 - 0.35 * np.exp(-(((r - 0.86) / 0.06) ** 2))
    cell = lambda k, a: 2 * ((a + 1) / 2 * k % 1) - 1
    row = 0.30 + 0.90 * np.exp(-cell(8, xx) ** 2 / 0.22 - ((yy - 0.48) / 0.36) ** 2 * 1.2)
    led = np.where(yy > 0.02, row, 0.95)  # one row of cells for light bars; above it an even light guide
    a = np.block([[round_, square], [ball, led]])
    save_color("truck_lens", np.stack([a, a * 0.995, a * 0.985], -1), 90)


def truck_tail():
    """Moulded lenses: red on the left, amber on the right. Lit ones (truck_marker) glow in these colours."""
    n = 512
    yy, xx = np.mgrid[0:n, 0:n] + 0.5
    s = 11.0  # little pyramids under the lens
    a, b = xx / s, (xx * 0.5 + yy * 0.866) / s
    prism = 0.55 + 0.45 * step(0.0, 0.30, np.minimum.reduce([a % 1, b % 1, (b - a) % 1]))
    ribs = 0.85 + 0.15 * (np.sin(yy * 0.35) > 0)
    c = np.where((xx < n / 2)[..., None], srgb(168, 12, 10), srgb(226, 104, 14)) * (prism * ribs)[..., None]
    dirt = clamp(noise(n, 6, 1, 5, 0.6) * 1.3 - 0.35)
    save_color("truck_tail", mix(c, MUD * 0.8, dirt * 0.35), 88)
    save_orm("truck_tail", 1.0, 0.12 + 0.5 * dirt, 0.0, 84)


# ---------------------------------------------------------------- glass and seats
def truck_glass():
    """Dust on the glass. Left half: a windshield wiped by two blades. Right half: side windows."""
    h, w = 512, 1024
    yy, xx = np.mgrid[0:h, 0 : w // 2] + 0.5
    u, v = xx / (w / 2), yy / h  # v: 0 at the roof, 1 at the cowl
    x, y = (u - 0.5) * 1.55, (1 - v) * 0.78
    dust = 0.55 + 0.5 * (noise((h, w // 2), (4, 6), 1, 4) - 0.5)
    for cx, r in ((-0.44, 0.58), (0.20, 0.56)):  # the arcs the blades leave
        d, a = np.hypot(x - cx, y + 0.03), np.degrees(np.arctan2(y + 0.03, x - cx))
        edge = step(r + 0.006, r - 0.006, d) * step(0.13, 0.15, d) * step(2, 6, a) * step(168, 164, a)
        lines = 0.75 + 0.25 * noise((h, w // 2), 90, 2, 2)
        streak = 0.5 + 0.5 * np.sin(d * 420 + 3 * noise((h, w // 2), 5, 3, 2))
        dust = mix(dust, 0.10 + 0.10 * streak * lines, edge)
        dust = np.maximum(dust, 0.75 * np.exp(-(((d - r) / 0.008) ** 2)) * step(2, 8, a) * step(168, 160, a))
    dust += 0.35 * step(0.90, 1.0, v) + 0.15 * specks((h, w // 2), 0.004, 0.9, 4)
    side = 0.40 + 0.6 * (noise((h, w // 2), (5, 5), 5, 4) - 0.4) + 0.35 * step(0.75, 1.0, v) + 0.12 * specks((h, w // 2), 0.004, 0.9, 6)
    side += 0.25 * (noise((h, w // 2), (3, 90), 7, 3) - 0.5)
    d = clamp(np.concatenate([dust, side], 1))
    tint = mix(rgb(0.020, 0.026, 0.026), rgb(0.40, 0.35, 0.28), d**1.4)  # the renderer shows a quarter of this
    save_color("truck_glass", tint, 88)


def truck_interior():
    """Sun-cracked vinyl and worn cloth. One picture covers a metre."""
    n = 512
    weave = 0.5 + 0.25 * np.sin(np.arange(n) * 2 * np.pi / 4)[None, :] + 0.25 * np.sin(np.arange(n) * 2 * np.pi / 4)[:, None]
    worn = noise(n, 5, 1, 4, 0.6)
    crack = step(2.2, 0.4, cells(n, 500, 2)[0]) * step(0.52, 0.7, noise(n, 5, 3, 3))
    c = mix(srgb(98, 90, 80), srgb(74, 68, 62), worn) * (0.86 + 0.18 * weave)[..., None]
    c = mix(c, srgb(150, 132, 104), crack * 0.5)
    save_color("truck_interior", c, 82)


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


PICTURES = [truck_paint, truck_chrome, truck_trim, truck_bed, truck_rubber, truck_lens, truck_tail, truck_glass, truck_interior, truck_tank]
