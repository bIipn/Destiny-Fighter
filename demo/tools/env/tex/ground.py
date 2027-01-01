"""Caliche gravel, desert hardpan, loose stones and the highway."""

from scipy.interpolate import PchipInterpolator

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


def gravel(size, side, classes, seed, fines, name, cavity=(0.50, 0.93), far=False):
    """Stones bedded in packed dust. side: the square's width in millimetres; fines: two dust colours. far: only seen from a distance."""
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
    save_color(name, color, 83)
    save_normal(name, normals(surface, unit, 1.0, 2.2), 84, half=far)
    save_orm(name, hollow, clamp(0.96 - 0.16 * above * (1 - powder)), 0.0, 80)


def caliche():
    gravel(
        2048,
        2500.0,
        [(90, 17, 29, 0.40, 0.75), (2300, 8.5, 17, 0.25, 0.70), (15000, 4.4, 8.5, 0.10, 0.60), (30000, 2.0, 4.4, 0.05, 0.50)],
        11,
        FINES,
        "caliche",
    )


def pressed(name, floor, unit, classes, seed, quality=90, clear=1.0):
    """Colour and normal picture of dust that something heavy has pressed: `floor` in millimetres, with stones in it.
    clear: how far a stone must stand out, in millimetres, to show all of its own colour."""
    h, w = floor.shape
    height, owner, count = stones(h, unit, classes, seed)
    height, owner = np.tile(height, (1, w // h)), np.tile(owner, (1, w // h))
    surface = np.where(owner >= 0, np.maximum(height + 0.7 * floor, floor), floor)
    above = np.where(owner >= 0, clamp((surface - floor) / clear), 0)
    dust = mix(FINES[0], FINES[1], step(0.22, 0.78, noise((h, w), (26, 26 * w // h), seed + 4, 4, 0.7)))
    dust = dust * (1 + 0.05 * grain((h, w), 0.7, seed + 5))[..., None]
    hollow = 0.40 + 0.60 * step(0.50, 0.93, shade(surface, unit))
    save_normal(name, normals(surface, unit, 1.0, 1.8), quality)
    return mix(dust, stone_colors(count, seed + 6)[owner], above * 0.8) * (0.74 + 0.26 * hollow)[..., None]


# The sole of a work boot from heel (0) to toe (1): how far it reaches to the outer and the inner side, in millimetres.
SOLE = (0, 0.012, 0.045, 0.11, 0.24, 0.38, 0.52, 0.68, 0.82, 0.91, 0.962, 0.99, 1), (
    (0, 15, 29, 39, 40, 35, 43, 50, 47, 38, 25, 12, 0),
    (0, 15, 29, 39, 38, 28, 37, 56, 53, 43, 29, 14, 0),
)


def boot(h, w, unit, kind, seed):
    """One boot in dust, toe up: how deep (0 to 1) and how much of it can still be seen. kind: whole, faint, turned on the ball, heel dragged."""
    yy, xx = np.mgrid[0:h, 0:w] + 0.5
    x, y = (xx - w / 2) * unit, (h / 2 - yy) * unit + (42 if kind == "dragged" else 152)  # millimetres; y from the heel
    if kind == "turned":  # the ball stays where it is and the heel swings round
        a = 0.30 * step(210, 60, y)
        x = x + a * 90 * np.sin(np.clip((210 - y) / 210, 0, 1) * 1.4)
    t = y / 305
    outer, inner = (PchipInterpolator(SOLE[0], side)(np.clip(t, 0, 1)) for side in SOLE[1])
    edge = np.where(x > 0, outer - x, inner + x)  # distance from the rim
    edge = np.where((t < 0) | (t > 1), -20, edge)
    inside = step(-1.5, 2.5, edge)
    gap = lambda a, wide: step(wide * 0.5, wide, 0.5 - np.abs((a % 1) - 0.5))
    rim = gap(y / 15.5, 0.13) * step(17, 15, edge) * step(-1, 1, edge)
    bars = gap((y + 0.42 * np.abs(x)) / 17.5, 0.15) * step(18, 20.5, edge)
    arch = 1 - 0.85 * step(0.265, 0.285, t) * step(0.40, 0.375, t)
    deep = inside * arch * (0.30 + 0.70 * np.maximum(rim, bars))
    there = inside * mix(1.0, 0.25, step(0.26, 0.30, t) * step(0.42, 0.36, t))
    if kind == "dragged":
        wide = 38 - 14 * step(-20, -120, y)
        slide = step(wide + 5, wide - 5, np.abs(x + 4 + 0.10 * y)) * step(-125, -85, y) * step(120, 60, y)
        heel = step(0.33, 0.27, t)
        deep, there = np.maximum(deep * heel, slide * (0.55 + 0.25 * np.sin(x * 0.55 + 0.8 * np.sin(x * 0.21)))), np.maximum(there * heel, slide)
    ragged = noise((h, w), (9, 5), seed, 4, 0.7) - 0.5
    left = there - 0.5 + (1.7 if kind == "faint" else 1.2) * ragged + (0.05 if kind == "faint" else 0.20)
    return deep, step(-0.10, 0.14, left) * step(0, 0.2, blur(there, 5))


def tracks():
    """Left half: a tyre print in packed dust, 0.36 x 0.80 m, repeating downward. Right half: four boot prints, 0.19 x 0.38 m each, toes up.
    Ragged at the edges and gone in places."""
    h, w = 1024, 512
    unit = 0.74  # millimetres
    yy, xx = np.mgrid[0:h, 0:w] + 0.5
    x = (xx / w - 0.5) * 360 / 118  # -1 and 1 at the shoulders of the tyre
    size = h, w
    block, cuts = tread(np.clip(x, -1, 1), yy / h * 18)
    under = step(1.14, 0.90, np.abs(x) + 0.30 * (noise(size, (30, 12), 83, 4, 0.7) - 0.5))
    crumbled = 0.12 + 0.88 * step(0.34, 0.70, noise(size, (22, 10), 71, 4, 0.7))
    tyre = -3.4 * under * (1 - (1 - blur(block * (0.7 + 0.3 * cuts), 2.2)) * crumbled * 0.85)
    ridge = 1.10 + 0.16 * (noise(size, (18, 6), 81, 3) - 0.5)  # squeezed up along the shoulders, here and there
    tyre += 1.3 * np.exp(-(((np.abs(x) - ridge) / 0.09) ** 2)) * step(0.50, 0.75, noise(size, (14, 4), 82, 3, 0.7))
    left = noise(size, (26, 12), 79, 5, 0.75) - 0.5 + 1.1 * (noise(size, (5, 2), 80, 4, 0.7) - 0.5)
    tyre_there = clamp(0.5 + 3.0 * (0.16 + left - 0.9 * step(0.86, 1.30, np.abs(x))))

    prints = [boot(512, 256, 0.75, kind, 90 + i) for i, kind in enumerate(("whole", "faint", "turned", "dragged"))]
    sheet = lambda k: np.block([[prints[0][k], prints[1][k]], [prints[2][k], prints[3][k]]])
    crumbled = 0.25 + 0.75 * step(0.30, 0.66, noise(size, (22, 11), 85, 4, 0.7))
    boots = -3.0 * blur(sheet(0), 1.4) * crumbled
    boots += 0.9 * clamp(blur(sheet(0), 7) - sheet(0), 0, 0.35) / 0.35 * (noise(size, (30, 15), 86, 3) > 0.45)

    both = (h, 2 * w)
    floor = blur(np.concatenate([tyre, boots], 1), 1.3)
    floor += (noise(both, (40, 40), 73, 3) - 0.5) * 1.5 + grain(both, 0.8, 74) * 0.10 + specks(both, 0.02, 0.9, 75) * 0.6
    color = pressed("tracks", floor, unit, [(40, 6, 12, 0.70, 0.95), (2200, 1.8, 5, 0.3, 0.85)], 72, 84, 0.6)
    save_color("tracks", color, alpha=np.concatenate([tyre_there, sheet(1)], 1), colours=256)


def worn():
    """Where boots have ground the lot bare: packed pale dust, the stones in it worn flush, heels dragged across.
    Two patches of 1.3 m side by side with ragged edges."""
    n, unit = 1024, 1.27
    size = n, 2 * n
    yy, xx = np.mgrid[0:n, 0 : 2 * n] + 0.5
    floor = (noise(size, (7, 14), 103, 4) - 0.5) * 3.2 + (noise(size, (60, 120), 104, 3) - 0.5) * 1.1
    floor += grain(size, 0.8, 105) * 0.06 + specks(size, 0.012, 0.9, 106) * 0.9
    fresh, there, uneven = np.zeros(size), np.zeros(size), noise(size, (14, 28), 112, 4, 0.7) - 0.5
    rng = np.random.default_rng(107)
    for half in (0, 1):
        for _ in range(7):  # a heel dragged through: a shallow trough with fine lines along it, and what it pushed up at the sides and the end
            a, long, wide = rng.uniform(0, 6.283), rng.uniform(140, 520), rng.uniform(16, 46)
            t = np.linspace(0, 1, 26)
            turn = a + rng.uniform(-1.1, 1.1) * t
            p = np.cumsum(np.stack([np.cos(turn), np.sin(turn)], -1) * long / 25 / unit, 0)
            p += (np.array([half * n + n / 2, n / 2]) + rng.normal(0, 125, 2)) - p.mean(0)
            box = [np.s_[max(int(lo) - 60, 0) : int(hi) + 60] for lo, hi in ((p[:, 1].min(), p[:, 1].max()), (p[:, 0].min(), p[:, 0].max()))]
            q = np.stack([xx[tuple(box)], yy[tuple(box)]], -1)
            d = q[:, :, None] - p[None, None]
            k = np.argmin(np.sum(d * d, -1), -1)
            along = np.stack([np.cos(turn), np.sin(turn)], -1)[k]
            near = np.take_along_axis(d, k[..., None, None], 2)[:, :, 0]
            off = (near[..., 0] * along[..., 1] - near[..., 1] * along[..., 0]) * unit
            far = np.hypot(near[..., 0], near[..., 1]) * unit
            end, rough = t[k], uneven[tuple(box)]
            side = far + 26 * rough
            wide_ = wide * (0.45 + 0.75 * end)
            depth = step(0, 0.35, end + 0.5 * rough) * step(wide_, wide_ * 0.45, side)
            lines = 0.30 * np.sin(off * 0.5 + 2.2 * np.sin(off * 0.17 + a)) + 0.12 * np.sin(off * 1.7 + a)
            floor[tuple(box)] += depth * (-1.5 + lines) * (1 + 1.6 * rough)
            floor[tuple(box)] += (
                1.1 * np.exp(-(((side - wide_ * 1.08) / 8) ** 2)) * step(0.05, 0.5, end) * clamp(0.6 + 3 * rough + 1.0 * step(0.8, 1.0, end))
            )
            fresh[tuple(box)] = np.maximum(fresh[tuple(box)], depth)
        cx = half * n + n / 2
        b = np.arctan2(yy - n / 2, xx - cx)
        r = np.hypot(xx - cx, yy - n / 2) / (n / 2) * (1 + 0.10 * np.sin(2 * b + half * 1.7) + 0.07 * np.sin(3 * b + 1 + half))
        there = np.where((xx >= half * n) & (xx < (half + 1) * n), 0.66 - r, there)
    there += (
        0.62 * (noise(size, (5, 10), 108, 4, 0.7) - 0.5)
        + 0.40 * (noise(size, (24, 48), 109, 3, 0.7) - 0.5)
        + 0.25 * (noise(size, (90, 180), 110, 2) - 0.5)
    )
    color = pressed("worn", floor, unit, [(90, 9, 24, 0.70, 0.95), (2800, 4, 9, 0.50, 0.93), (8000, 1.8, 4, 0.30, 0.85)], 102, 82, 0.4)
    color = color * (1.10 + 0.07 * fresh + 0.10 * (noise(size, (4, 8), 111, 3) - 0.5))[..., None]
    save_color("worn", halved(color), alpha=halved(clamp(0.4 + 6 * there)), colours=256)


def dirt():
    gravel(
        1024,
        3200.0,
        [(26, 14, 34, 0.40, 0.75), (500, 7, 14, 0.25, 0.7), (3600, 3.8, 7, 0.10, 0.6)],
        31,
        (srgb(140, 121, 96), srgb(121, 103, 80)),
        "dirt",
        (0.62, 0.95),
        far=True,
    )


def rock():
    """Chalky broken faces for the loose stones."""
    size = 512
    h = (noise(size, 7, 51, 6, 0.6) - 0.5) * 14 + grain(size, 1.3, 52) * 0.55 - 5 * step(0.62, 0.7, noise(size, 22, 53, 3))
    tone = noise(size, 5, 54, 5, 0.6)
    c = mix(srgb(190, 179, 160), srgb(158, 144, 124), step(0.3, 0.75, tone)) * (1 + 0.05 * grain(size, 0.7, 55))[..., None]
    save_color("rock", c, 86)
    save_normal("rock", normals(h, 1.6), 84)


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
    save_color("asphalt", halved(c), 84)
    save_orm("asphalt", 1.0, clamp(0.92 - 0.22 * tar - 0.08 * oil + 0.0 * x), 0.0, 80, half=True)


PICTURES = [caliche, tracks, worn, dirt, rock, asphalt]
