"""What the icehouse is made of: painted block, concrete, tin, weathered boards, old steel."""

from tex.canvas import *

RUST, MUD, BARE = srgb(112, 62, 34), srgb(176, 156, 126), srgb(158, 151, 139)
CREAM, BAND = srgb(214, 204, 176), srgb(84, 128, 122)  # the wall, and the painted band along its foot


def block():
    """Four metres of cinderblock wall, twenty courses, the ground at the bottom edge. Cream over a faded blue-green band."""
    n, side = 1024, 4000
    mm = side / n
    yy, xx = np.mgrid[0:n, 0:n] + 0.5
    y = (n - yy) * mm / 1000  # metres above the ground
    course = np.floor(y / 0.2).astype(int)
    u = (xx * mm / 400 + 0.5 * (course % 2)) % 1
    v = y / 0.2 % 1
    edge = np.minimum(np.minimum(u, 1 - u) * 400, np.minimum(v, 1 - v) * 200)  # millimetres to the nearest joint
    face = step(3.5, 9.5, edge + 1.2 * (noise(n, 90, 1, 2) - 0.5))
    number = course * 7 + np.floor(xx * mm / 400 + 0.5 * (course % 2)).astype(int) % 10
    own = np.random.default_rng(2).normal(0, 1, 400)[number % 400]
    pits = clamp(specks(n, 0.030, 0.8, 3) * 1.2) * face
    height = 5.0 * face + own * 0.6 - 1.8 * pits + 0.5 * grain(n, 1.0, 4)

    band = step(1.004, 0.996, y + 0.010 * (noise((n, n), (3, 30), 5, 3) - 0.5))
    paint = mix(CREAM * (0.92 + 0.10 * noise(n, 6, 6, 3))[..., None], BAND * (0.85 + 0.25 * noise(n, 8, 7, 3))[..., None], band)
    paint = paint * (1 + 0.025 * own)[..., None]
    loose = noise(n, 4, 16, 3)  # paint lets go in places, not everywhere
    flake = step(0.80, 0.85, noise(n, 22, 8, 5, 0.75) + 0.42 * (loose - 0.5) + 0.08 * step(0.9, 0.0, y))
    ghost = step(0.68, 0.74, noise(n, 18, 9, 5, 0.7) + 0.20 * (loose - 0.5)) * band  # cream showing through the band
    c = mix(paint, CREAM * 0.85, ghost * 0.8)
    c = mix(c, BARE * (0.85 + 0.3 * noise(n, 120, 10, 2))[..., None], flake)
    c = c * (1 - 0.20 * (1 - face) - 0.22 * pits)[..., None]
    runs = clamp(noise((n, n), (2, 110), 11, 4, 0.6) * 2.0 - 0.85)
    under = step(2.7, 3.75, y)  # water that comes off the roof edge
    c = c * (1 - 0.45 * runs * (0.25 + 0.75 * under))[..., None]
    c = mix(c, c * srgb(190, 140, 96), clamp(runs * 1.3 - 0.4) * under * 0.6)
    splash = clamp(step(0.55, 0.0, y + 0.25 * (noise((n, n), (6, 26), 12, 3) - 0.5)) + 0.5 * specks(n, 0.006, 1.2, 13) * step(0.9, 0.2, y))
    c = mix(c, MUD * 0.72, splash * 0.72)
    c = c * (1 - 0.18 * step(0.5, 0.8, noise(n, 5, 14, 4)))[..., None]
    height -= flake * 0.5
    save_color("block", c, 85)
    save_normal("block", normals(height, mm, 1.0, 2.0), 88)
    save_orm("block", 1 - 0.45 * (1 - face) - 0.4 * pits, clamp(0.62 + 0.25 * flake + 0.3 * splash + 0.1 * runs), 0.0, 82)


def concrete():
    """A trowelled slab with oil spots and a crack or two. One picture covers a metre and a half."""
    n = 512
    crack = step(1.6, 0.4, cells(n, 5, 1)[0] + 5 * (noise(n, 20, 2, 3) - 0.5)) * step(0.45, 0.6, noise(n, 3, 3, 2))
    oil = step(0.70, 0.95, noise(n, 4, 4, 5, 0.7))
    c = mix(srgb(148, 144, 134), srgb(130, 125, 115), noise(n, 3, 5, 6, 0.8)) * (1 + 0.05 * grain(n, 0.7, 6))[..., None]
    c = mix(c, srgb(52, 47, 42), clamp(oil * 0.35 + crack * 0.45))
    c = mix(c, MUD, 0.22 * noise(n, 5, 7, 6, 0.8))
    save_color("concrete", c, 82)
    save_normal("concrete", normals((noise(n, 24, 8, 3) - 0.5) * 1.4 + 0.12 * grain(n, 0.8, 9) - 2 * crack, 3.0, 1.0, 1.5), 84)


def tin():
    """Galvanised sheet gone dull, with rust creeping from the laps. One picture covers a metre."""
    n = 512
    d, k = cells(n, 420, 1)
    spangle = np.random.default_rng(2).random(420)[k]
    rust = clamp(
        step(0.62, 0.84, noise((n, n), (5, 10), 3, 5, 0.8) + 0.25 * (noise(n, 3, 8, 2) - 0.5)) + 0.5 * clamp(noise((n, n), (2, 60), 4, 3) * 2 - 1.05)
    )
    c = np.full((n, n, 3), 1.0) * srgb(158, 160, 158) * (0.82 + 0.25 * spangle)[..., None]
    c = mix(c, RUST * (0.7 + 0.7 * noise(n, 60, 5, 3))[..., None], rust * 0.9)
    c = mix(c, MUD * 0.8, 0.3 * noise(n, 6, 6, 4))
    save_color("tin", c, 82)
    save_orm("tin", 1 - 0.3 * rust, clamp(0.38 + 0.12 * spangle + 0.45 * rust + 0.15 * noise(n, 6, 7, 3)), clamp(0.85 - rust), 82)


def wood():
    """Boards left in the sun: the grain runs across the picture. One picture covers about a metre."""
    n = 1024
    bend = (noise((n, n), (4, 2), 1, 2) - 0.5) * 22
    yy, xx = np.mgrid[0:n, 0:n]
    fibres = noise((n, n), (300, 6), 2, 3, 0.7)
    ring = noise((n, n), (26, 2), 3, 3, 0.6)
    pick = lambda a: ndimage.map_coordinates(a, [(yy + bend) % n, xx], order=1, mode="wrap")
    fibres, ring = pick(fibres), pick(ring)
    split = clamp(pick(streaks(n, 170, 300, 0.7, 4, 0, 1.0)) * 1.4)
    knots = np.zeros((n, n), np.float32)
    rng = np.random.default_rng(5)
    for _ in range(9):
        stamp(knots, rng.uniform(0, n), rng.uniform(0, n), rng.uniform(12, 30), lambda q, dy, dx: (1 - q) ** 0.7 * (0.7 + 0.3 * np.sin(q * 24)))
    grey = step(0.35, 0.70, noise((n, n), (6, 3), 6, 4))
    c = mix(srgb(126, 92, 62), srgb(140, 128, 112), 0.35 + 0.6 * grey) * (0.55 + 0.45 * ring + 0.35 * (fibres - 0.3))[..., None]
    c = mix(c, srgb(48, 34, 24), clamp(split * 0.9 + knots * 0.75))
    c = mix(c, MUD, 0.25 * step(0.5, 0.8, noise(n, 6, 7, 4)))
    height = 0.9 * fibres + 1.2 * ring - 1.8 * split + 0.6 * knots
    save_color("wood", c, 84)
    save_normal("wood", normals(blur(height, 0.5), 1.0, 1.0, 1.0), 88)


def steel():
    """Shop paint over steel: scraped, rusting from every chip, and the rust has run down with the rain. One picture covers a metre."""
    n = 512
    scrape = clamp(streaks(n, 60, 90, 0.5, 1, 20, 60) + specks(n, 0.003, 1.0, 2))
    where = noise(n, 11, 3, 5, 0.78) + 0.45 * (noise(n, 3, 8, 2) - 0.5)
    chip = clamp(step(0.735, 0.775, where) + 0.6 * step(0.3, 0.8, blur(scrape, 1.2)))
    stain = step(0.60, 0.80, where)
    run = np.zeros((n, n), np.float32)
    for k in range(4, 90, 3):
        run = np.maximum(run, np.roll(chip, k, 0) * (1 - k / 90) ** 1.5)
    run = blur(run, 1.0) * step(0.35, 0.75, noise((n, n), (3, 90), 9, 3))
    c = np.full((n, n, 3), 1.0) * srgb(122, 122, 118) * (0.85 + 0.25 * noise(n, 6, 4, 4))[..., None]
    c = mix(c, STEEL, clamp(scrape * 0.5))
    c = mix(c, RUST * 1.15, clamp(0.32 * stain + 0.55 * run))
    c = mix(c, RUST * (0.30 + 0.75 * noise(n, 80, 5, 3))[..., None], chip * 0.92)
    c = mix(c, MUD * 0.8, 0.25 * noise(n, 5, 6, 4))
    save_color("steel", c, 82)
    save_normal("steel", normals(blur(0.30 * chip * (noise(n, 90, 7, 2) - 0.8) + 0.10 * scrape, 0.6), 2.0, 1.0, 1.2), 84)
    save_orm("steel", 1 - 0.3 * chip, clamp(0.48 + 0.12 * stain + 0.30 * chip), clamp(0.35 * scrape), 82)


STEEL = srgb(165, 163, 158)


def tank():
    """The side of an oil tank: a third of the way round, foot at the bottom. Tan paint, black runs from the hatch, rust at the seams."""
    n = 512
    y = 1 - (np.arange(n)[:, None] + 0.5) / n * np.ones((1, n))
    x = (np.arange(n)[None, :] + 0.5) / n * np.ones((n, 1))
    c = np.full((n, n, 3), 1.0) * srgb(176, 158, 124) * (0.88 + 0.2 * noise(n, 5, 1, 4))[..., None]
    runs = clamp(noise((n, n), (2, 50), 2, 3) * 2.2 - 1.0) * step(0.2, 1.0, y)
    c = c * (1 - 0.55 * runs)[..., None]
    spill = np.exp(-(((x - 0.5 + 0.02 * np.sin(y * 9)) / (0.025 + 0.05 * (1 - y))) ** 2)) * step(0.15, 0.8, y)
    c = mix(c, srgb(28, 24, 20), clamp(spill * 0.9))
    seam = sum(np.exp(-(((y - s) / 0.006) ** 2)) for s in (0.33, 0.66)) + np.exp(-(((x - 0.02) / 0.004) ** 2))
    c = mix(c, RUST, clamp(seam * 0.6 + step(0.72, 0.85, noise(n, 12, 3, 4, 0.7))))
    c = mix(c, MUD * 0.7, step(0.14, 0.0, y + 0.1 * (noise((n, n), (3, 14), 4, 3) - 0.5)) * 0.7)
    save_color("tank", c, 84)


PICTURES = [block, concrete, tin, wood, steel, tank]
