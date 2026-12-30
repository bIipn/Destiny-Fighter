"""Caliche gravel, desert hardpan, loose stones and the highway."""

from tex.canvas import *
from tex.trucks import tread

FINES = srgb(186, 172, 149), srgb(163, 147, 122)  # the two colours of caliche dust
STONES = [  # colour of the stone, how common
    (srgb(206, 196, 178), 0.31),
    (srgb(190, 172, 145), 0.25),
    (srgb(172, 167, 157), 0.17),
    (srgb(146, 131, 111), 0.15),
    (srgb(178, 150, 128), 0.08),
    (srgb(104, 95, 85), 0.04),
]


def stones(size, unit, classes, seed, where=None):
    """Throws stones on a flat square, one by one. Lengths in millimetres; unit: one pixel.

    classes: (count, smallest radius, largest radius, buried share from, to). Returns height above the floor,
    the number of the stone at each pixel (-1: none) and the floor's share of each stone's look.
    """
    rng = np.random.default_rng(seed)
    height, owner = np.zeros((size, size), np.float32), np.full((size, size), -1, np.int32)
    k = 0
    for count, r0, r1, b0, b1 in classes:
        for _ in range(count):
            r = r0 * (r1 / r0) ** rng.random() ** 1.6
            cy, cx = rng.random(2) * size
            if where is not None and rng.random() > where[int(cy), int(cx)]:
                continue
            half = int(np.ceil(r / unit)) + 1
            iy, ix = int(cy), int(cx)
            yy, xx = np.mgrid[iy - half : iy + half + 1, ix - half : ix + half + 1]
            y, x = (yy - cy) * unit / r, (xx - cx) * unit / r
            turn, flat = rng.uniform(0, 6.283), rng.uniform(0.62, 1.0)
            u, v = x * np.cos(turn) + y * np.sin(turn), (y * np.cos(turn) - x * np.sin(turn)) / flat
            sides = rng.integers(5, 9)
            a = (np.arange(sides) + rng.uniform(-0.32, 0.32, sides)) * 6.283 / sides
            edge, slope = rng.uniform(0.72, 0.96, sides), rng.uniform(0.5, 1.7, sides)
            tall = rng.uniform(0.34, 0.70)
            planes = [(e - u * np.cos(q) - v * np.sin(q)) * s for q, e, s in zip(a, edge, slope)]
            planes += [tall + u * rng.uniform(-0.35, 0.35) + v * rng.uniform(-0.35, 0.35) for _ in range(2)]
            soft = 0.055
            h = -soft * np.log(np.sum(np.exp(-np.stack(planes) / soft), 0)) * r - tall * r * rng.uniform(b0, b1)
            yy, xx = yy % size, xx % size
            over = h > height[yy, xx]
            height[yy[over], xx[over]] = h[over]
            owner[yy[over], xx[over]] = k
            k += 1
    return height, owner, k


def stone_colors(count, seed):
    rng = np.random.default_rng(seed)
    pick = rng.choice(len(STONES), count, p=[p for _, p in STONES])
    c = np.array([c for c, _ in STONES])[pick] * rng.uniform(0.80, 1.18, (count, 1)) * rng.uniform(0.96, 1.04, (count, 3))
    return np.concatenate([c, [[0, 0, 0]]])


def gravel(size, side, classes, seed, fines, name, cavity=(0.50, 0.93)):
    """Stones bedded in packed dust. side: the square's width in millimetres; fines: two dust colours."""
    unit = side / size
    patches = noise(size, 5, seed + 1, 3)
    height, owner, count = stones(size, unit, classes, seed, 0.30 + 0.70 * step(0.34, 0.60, patches))
    grit = specks(size, 0.030, 0.75, seed + 2) + specks(size, 0.008, 1.3, seed + 3) * 1.8
    floor = (noise(size, 9, seed + 4, 4) - 0.5) * 6.0 + (noise(size, 70, seed + 5, 3) - 0.5) * 1.6 + grit * 0.6 + grain(size, 0.8, seed + 6) * 0.07
    floor += blur(height, 7) * 0.30  # dust banks up against the stones
    skin = (noise(size, 200, seed + 7, 3) - 0.5) * 0.8 + grain(size, 0.9, seed + 8) * 0.06
    top = height + (noise(size, 9, seed + 4, 4) - 0.5) * 6.0 + skin
    surface = np.where(owner >= 0, np.maximum(top, floor), floor)
    above = np.where(owner >= 0, clamp((top - floor) / 1.2), 0)  # 0: dust, 1: bare stone

    tone = 0.40 * noise(size, 6, seed + 9, 5, 0.7) + 0.60 * noise(size, 34, seed + 16, 4, 0.7)
    dust = (
        mix(fines[0], fines[1], step(0.22, 0.78, tone))
        * (1 + 0.05 * grain(size, 0.7, seed + 10) + 0.12 * (noise(size, 60, seed + 11, 3) - 0.5))[..., None]
    )
    dust = mix(dust, dust * 1.25, clamp(grit * 0.8))
    stone = (
        stone_colors(count, seed + 12)[owner] * (1 + 0.30 * (noise(size, 150, seed + 13, 3) - 0.5) + 0.03 * grain(size, 0.7, seed + 14))[..., None]
    )
    powder = clamp(0.10 + 1.1 * (noise(size, 70, seed + 15, 3) - 0.36))  # and some of it lies on the stones too
    color = mix(dust, mix(stone, dust, powder), above)

    sky = shade(surface, unit)
    hollow = 0.40 + 0.60 * step(*cavity, sky)
    color = color * (0.66 + 0.34 * hollow)[..., None]
    save_color(name, color, 86)
    save_normal(name, normals(surface, unit, 1.0, 2.2), 90)
    save_orm(name, hollow, clamp(0.96 - 0.16 * above * (1 - powder)), clamp(surface / 24 + 0.35), 84)


def caliche():
    gravel(
        2048,
        2500.0,
        [(90, 17, 29, 0.40, 0.75), (2300, 8.5, 17, 0.25, 0.70), (15000, 4.4, 8.5, 0.10, 0.60), (30000, 2.0, 4.4, 0.05, 0.50)],
        11,
        FINES,
        "caliche",
    )


def tracks():
    """A tyre print in packed dust, ragged at the edges and gone in places. The picture covers 0.36 x 0.80 m."""
    size = h, w = 1024, 512
    unit = 0.74  # millimetres
    yy, xx = np.mgrid[0:h, 0:w] + 0.5
    x = (xx / w - 0.5) * 360 / 118  # -1 and 1 at the shoulders of the tyre
    block, cuts = tread(np.clip(x, -1, 1), yy / h * 18)
    under = step(1.14, 0.90, np.abs(x) + 0.30 * (noise(size, (30, 12), 83, 4, 0.7) - 0.5))
    crumbled = 0.12 + 0.88 * step(0.34, 0.70, noise(size, (22, 10), 71, 4, 0.7))
    height, owner, count = stones(1024, unit, [(26, 5, 10, 0.75, 0.95), (700, 1.8, 4.5, 0.3, 0.8)], 72)
    height, owner = height[:, :w], owner[:, :w]
    floor = -3.4 * under * (1 - (1 - blur(block * (0.7 + 0.3 * cuts), 2.2)) * crumbled * 0.85)
    ridge = 1.10 + 0.16 * (noise(size, (18, 6), 81, 3) - 0.5)  # squeezed up along the shoulders, here and there
    floor += 1.3 * np.exp(-(((np.abs(x) - ridge) / 0.09) ** 2)) * step(0.50, 0.75, noise(size, (14, 4), 82, 3, 0.7))
    floor = blur(floor, 1.5) + (noise(size, (40, 18), 73, 3) - 0.5) * 1.5 + grain(size, 0.8, 74) * 0.10 + specks(size, 0.02, 0.9, 75) * 0.6
    surface = np.where(owner >= 0, np.maximum(height - 2.4 * under + 0.5, floor), floor)
    above = np.where(owner >= 0, clamp((surface - floor) / 1.0), 0)
    dust = mix(FINES[0], FINES[1], step(0.22, 0.78, noise(size, (30, 14), 76, 4, 0.7)))
    dust = dust * (1 + 0.05 * grain(size, 0.7, 77) + 0.07 * under * block)[..., None]
    hollow = 0.40 + 0.60 * step(0.50, 0.93, shade(surface, unit))
    color = mix(dust, stone_colors(count, 78)[owner], above * 0.8) * (0.74 + 0.26 * hollow)[..., None]
    # Worn away in patches, and thin to nothing at both sides.
    left = noise(size, (26, 12), 79, 5, 0.75) - 0.5 + 1.1 * (noise(size, (5, 2), 80, 4, 0.7) - 0.5)
    there = clamp(0.5 + 3.0 * (0.16 + left - 0.9 * step(0.86, 1.30, np.abs(x))))
    save_color("tracks", color, alpha=there)
    save_normal("tracks", normals(surface, unit, 1.0, 1.8), 90)
    save_orm("tracks", hollow, 0.94 - 0.05 * under * block, 0.0, 84)


def dirt():
    gravel(
        1024,
        3200.0,
        [(26, 14, 34, 0.40, 0.75), (500, 7, 14, 0.25, 0.7), (3600, 3.8, 7, 0.10, 0.6)],
        31,
        (srgb(140, 121, 96), srgb(121, 103, 80)),
        "dirt",
        (0.62, 0.95),
    )


def rock():
    """Chalky broken faces for the loose stones."""
    size = 512
    h = (noise(size, 7, 51, 6, 0.6) - 0.5) * 14 + grain(size, 0.8, 52) * 0.35 - 5 * step(0.62, 0.7, noise(size, 22, 53, 3))
    tone = noise(size, 5, 54, 5, 0.6)
    c = mix(srgb(190, 179, 160), srgb(158, 144, 124), step(0.3, 0.75, tone)) * (1 + 0.05 * grain(size, 0.7, 55))[..., None]
    save_color("rock", c, 86)
    save_normal("rock", normals(h, 1.6), 88)


def asphalt():
    """Two lanes across the picture: worn wheel paths, faded paint, sealed cracks, dust on the shoulders."""
    h, w = 1024, 1024
    x = (np.arange(w) + 0.5) / w * 11 - 5.5
    x = np.broadcast_to(x, (h, w))
    stone = noise((h, w), 200, 61, 2)
    c = mix(srgb(72, 71, 70), srgb(52, 51, 51), stone) * (1 + 0.10 * grain((h, w), 0.6, 62))[..., None]
    worn = sum(np.exp(-(((np.abs(x) - q) / 0.34) ** 2)) for q in (0.95, 2.75))
    c = mix(c, c * 1.28, clamp(worn) * 0.6)
    oil = np.exp(-(((np.abs(x) - 1.85) / 0.28) ** 2)) * noise((h, w), (3, 40), 63, 3)
    c = c * (1 - 0.35 * oil)[..., None]
    edge, _ = cells((h, w), 26, 64)
    wobble = blur(edge, 1.2) + (noise((h, w), 40, 65, 3) - 0.5) * 7
    tar = step(4.0, 2.0, np.abs(wobble)) * step(0.45, 0.6, noise((h, w), 5, 66, 2))
    c = mix(c, srgb(24, 24, 25), tar * 0.9)
    y = (np.arange(h) + 0.5)[:, None] / h * 12
    chipped = step(0.32, 0.46, noise((h, w), 130, 67, 3))
    yellow = (np.abs(np.abs(x) - 0.10) < 0.052) & ((x > 0) | (y % 12 < 3))
    white = np.abs(np.abs(x) - 3.62) < 0.055
    c = mix(c, srgb(196, 152, 52), yellow * chipped * 0.85)
    c = mix(c, srgb(190, 188, 180), white * chipped * 0.85)
    dust = step(3.7, 5.4, np.abs(x) + (noise((h, w), 14, 68, 4) - 0.5) * 1.6)
    c = mix(c, srgb(140, 121, 96), dust * 0.85)
    save_color("asphalt", c, 84)
    save_orm("asphalt", 1.0, clamp(0.92 - 0.22 * tar - 0.08 * oil + 0.0 * x), 0.0, 80)


PICTURES = [caliche, tracks, dirt, rock, asphalt]
