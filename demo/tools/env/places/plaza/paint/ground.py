"""What lies under the feet: brick laid in rings, slabs of pale stone, cobbles."""

import numpy as np

from tex.canvas import *

DIRT = srgb(132, 108, 84)  # what fills joints and dulls everything that nobody walks on


def rounded_box(dx, dy, hx, hy, r):
    """Metres to the edge of a rectangle with round corners, below 0 inside."""
    qx, qy = np.abs(dx) - hx + r, np.abs(dy) - hy + r
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r


def per(number, count, rng, lo, hi):
    """A random number for every brick, as a picture."""
    return rng.uniform(lo, hi, count).astype(np.float32)[number]


def paving(size=2048):
    """Sixteen bricks along, thirty-two rows: 4 m. The floor takes each of its bricks from here by itself, so no row ever repeats.
    The last two rows carry the chalk line of the dance floor."""
    nx, ny, unit = 16, 32, 4.0 / size
    rng = np.random.default_rng(4)
    y, x = (np.mgrid[0:size, 0:size] + 0.5).astype(np.float32)
    col, row = (x * nx // size).astype(int), (y * ny // size).astype(int)
    brick, n = row * nx + col, nx * ny
    dx, dy = x * unit - (col + 0.5) * 0.25, y * unit - (row + 0.5) * 0.125
    a = np.radians(per(brick, n, rng, -0.7, 0.7))
    dx, dy = dx + dy * a + per(brick, n, rng, -0.0012, 0.0012), dy - dx * a + per(brick, n, rng, -0.001, 0.001)
    rough_edge = (noise(size, 90, 11, 3) - 0.5) * 0.006 + (noise(size, 260, 12, 2) - 0.5) * 0.003
    d = rounded_box(dx, dy, per(brick, n, rng, 0.1175, 0.1205), per(brick, n, rng, 0.0555, 0.0582), 0.007) + rough_edge
    for _ in range(150):  # corners and edges knocked off
        k = rng.integers(n)
        cx, cy = (k % nx + 0.5) * 0.25 + rng.choice([-1, 1]) * rng.uniform(0.05, 0.12), (k // nx + 0.5) * 0.125 + rng.choice([-1, 1]) * 0.057
        stamp(d, cy / unit, cx / unit, rng.uniform(0.010, 0.026) / unit, lambda q, v, u: 0.020 * (1 - q * q), np.add)
    brickish = clamp(0.5 - d / unit / 1.6)

    # the height of it all: worn round at the edges, each brick a little tilted, pits and grit in the joints
    fine, pits = noise(size, 380, 13, 3) - 0.5, specks(size, 0.0011, 1.7, 14) * step(0.35, 0.7, noise(size, 24, 15, 2))
    hollow = noise(size, 20, 16, 2)
    top = -0.0055 * clamp(1 + d / 0.011) ** 2 + dx * per(brick, n, rng, -0.011, 0.011) + dy * per(brick, n, rng, -0.016, 0.016) + per(brick, n, rng, -0.0012, 0.0012)
    top += fine * 0.0011 - pits * 0.0022 - step(0.55, 0.85, hollow) * 0.0012
    sand = -0.0062 + (noise(size, 46, 17, 3) - 0.5) * 0.004 + grain(size, 0.8, 18) * 0.00035
    height = mix(sand, top, brickish)
    crack = np.zeros((size, size), np.float32)
    for k in rng.choice(n - 2 * nx, 26, False):  # bricks that broke under a cart
        t = np.linspace(-1, 1, 160)
        bend = np.cumsum(rng.normal(0, 1, 160)) * 0.0007
        across = rng.random() < 0.75
        px = (k % nx + 0.5) * 0.25 + (rng.uniform(-0.07, 0.07) + t * 0.012 + bend if across else t * 0.12)
        py = (k // nx + 0.5) * 0.125 + (t * 0.06 if across else rng.uniform(-0.02, 0.02) + bend)
        crack[(py / unit).astype(int) % size, (px / unit).astype(int) % size] = 1
    crack = clamp(blur(crack, 1.0) * 3.2)
    height -= crack * 0.003

    # marks pressed into the wet clay: the town's letters, and a dog that walked over the drying yard
    print_ = np.zeros((size, size), np.float32)
    for k in (37, 166, 301, 420):
        cx, cy = (k % nx + 0.5) * 128 * size / 2048, (k // nx + 0.5) * 64 * size / 2048
        print_ = np.maximum(print_, text((size, size), "T Q", "slab", 24 * size / 2048, cx, cy))
    for k in (90, 251, 357):
        cx, cy = (k % nx + 0.5) * 0.25 / unit, (k // nx + 0.5) * 0.125 / unit
        for ox, oy, r in ((0, 6, 9), (-11, -4, 5), (-4, -10, 5), (5, -10, 5), (12, -3, 5)):
            stamp(print_, cy + oy, cx + ox, r, lambda q, v, u: clamp(1.6 - 1.6 * q))
    height -= blur(print_, 0.8) * brickish * 0.0028

    # colour: every brick out of its own corner of the kiln
    kiln = np.array([srgb(*c) for c in ((142, 87, 65), (127, 76, 60), (153, 101, 78), (106, 68, 57), (136, 94, 78), (90, 66, 60), (146, 96, 70))])
    pick = rng.choice(len(kiln), n, p=(0.26, 0.22, 0.15, 0.13, 0.11, 0.05, 0.08))
    color = kiln[pick][brick] * per(brick, n, rng, 0.82, 1.14)[..., None]
    color = color * (0.80 + 0.40 * noise(size, 30, 21, 4))[..., None] * (1 + grain(size, 0.7, 22) * 0.055)[..., None]
    color = mix(color, srgb(74, 48, 44), step(0.60, 0.95, noise(size, (40, 22), 23, 3)) * 0.38)  # burnt and oily patches
    color = mix(color, srgb(196, 150, 118), specks(size, 0.0016, 1.1, 24) * 0.45)  # bits of stone in the clay
    color = mix(color, color * 0.5, clamp(pits * 1.2 + crack))
    worn = step(0.004, 0.034, -d) * (0.55 + 0.9 * (noise(size, 11, 25, 3) - 0.5))  # where the feet go the dust is gone
    color = mix(color, DIRT * 1.05, clamp(0.60 - 0.46 * worn + 0.9 * (noise(size, 9, 26, 5) - 0.5)) * 0.78)
    color = mix(color, srgb(56, 44, 40), step(0.63, 0.90, noise(size, 13, 29, 5)) * 0.30)  # what was spilled here in a hundred feasts
    color *= (1 - 0.16 * streaks(size, 900, 130, 0.9, 30, 0, 90))[..., None]
    joint = DIRT * (0.62 + 0.55 * noise(size, 60, 27, 3))[..., None] * (1 + grain(size, 0.7, 28) * 0.10)[..., None]
    color = mix(joint, color, brickish) * (1 - 0.35 * blur(print_, 1.5) * brickish)[..., None]

    # chalk, rolled on dry and walked over since
    for r, left in ((30, 0.66), (31, 0.40)):
        line = clamp(1.4 - np.abs(y * unit - (r + 0.5) * 0.125 + (noise(size, (16, 50), 31, 2) - 0.5) * 0.012) / 0.0235)
        line *= step(1 - left - 0.22, 1 - left + 0.16, 0.62 * noise(size, 34, 32 + r, 4) + 0.38 * noise(size, 150, 33, 2) + 0.15 * step(-0.004, 0.0005, height))
        color = mix(color, srgb(214, 206, 190), line * (row == r) * (0.45 + 0.45 * brickish))

    sky = shade(height, unit, reach=(1, 2, 4, 8, 16), ways=10)
    color *= (0.45 + 0.55 * sky)[..., None]
    rough = mix(0.96, 0.80 - 0.24 * clamp(worn) - 0.06 * step(0.5, 0.8, hollow) + 0.10 * (fine + pits), brickish)
    save_color("paving", color, 88)
    save_normal("paving", normals(height, unit, 1.15, 2.2), 76)
    save_orm("paving", 0.35 + 0.65 * sky, rough, half=True)


def slab(size=1024):
    """Pale local stone, cut and worn, without any joints: 2 m. Steps, bands, kerbs and mouldings are made of it."""
    unit = 2.0 / size
    beds = noise(size, (26, 3), 41, 4)  # it was mud once, in layers
    cloud, fine = noise(size, 5, 42, 4), noise(size, 210, 43, 3) - 0.5
    pits = specks(size, 0.0016, 1.6, 44) * step(0.42, 0.70, noise(size, 13, 45, 3))
    lumps = specks(size, 0.00030, 3.2, 46)  # pumice in the stone: softer, so it leaves holes
    scratch = streaks(size, 240, 90, 0.7, 47, 0, 90)
    height = (noise(size, 9, 48, 3) - 0.5) * 0.0045 + fine * 0.0012 - pits * 0.0026 - lumps * 0.0022 - scratch * 0.0004
    color = mix(srgb(200, 178, 153), srgb(188, 161, 139), step(0.25, 0.8, cloud)) * (0.86 + 0.28 * beds)[..., None] * (1 + grain(size, 0.7, 49) * 0.045)[..., None]
    color = mix(color, srgb(158, 128, 112), lumps * 0.55)
    color = mix(color, srgb(112, 96, 82), clamp(step(0.56, 0.9, noise(size, 6, 50, 5)) * 0.42 + pits * 0.6 + scratch * 0.10))
    sky = shade(height, unit, reach=(1, 2, 4, 8), ways=8)
    save_color("slab", color * (0.5 + 0.5 * sky)[..., None], 88)
    save_normal("slab", normals(height, unit, 1.0, 2.0), 90)
    save_orm("slab", 0.4 + 0.6 * sky, clamp(0.80 - 0.16 * step(0.35, 0.7, noise(size, 4, 51, 3)) + 0.12 * pits + 0.08 * fine), half=True)


def courses(size, across, rows, lengths, seed):
    """Stones of uneven length in rows of uneven height, seamless. Gives for every pixel: number, metres from the middle of its stone, half sizes."""
    rng = np.random.default_rng(seed)
    high = rng.uniform(0.75, 1.3, rows)
    high = high / high.sum() * across
    top = np.r_[0, np.cumsum(high)]
    out = [np.zeros((size, size), np.float32) for _ in range(5)]
    unit, number = across / size, 0
    px = (np.arange(size) + 0.5) * unit
    for r in range(rows):
        y0, y1 = int(round(top[r] / unit)), int(round(top[r + 1] / unit))
        k = int(round(across / rng.uniform(*lengths)))
        long = rng.uniform(0.7, 1.4, k)
        long = long / long.sum() * across
        left = np.r_[0, np.cumsum(long)] + rng.uniform(0, across)
        for i in range(k):
            mid, half = (left[i] + left[i + 1]) / 2 % across, long[i] / 2
            q = (px - mid + across / 2) % across - across / 2
            at = np.nonzero(np.abs(q) <= half)[0]
            out[0][np.ix_(range(y0, y1), at)] = number
            out[1][np.ix_(range(y0, y1), at)] = q[at]
            out[2][np.ix_(range(y0, y1), at)] = (px[y0:y1] - (top[r] + top[r + 1]) / 2)[:, None]
            out[3][np.ix_(range(y0, y1), at)] = half
            out[4][np.ix_(range(y0, y1), at)] = high[r] / 2
            number += 1
    return out[0].astype(int), *out[1:], number


def flags(size=1024):
    """The square outside the circle: old slabs, laid as they came out of the quarry. 4 m."""
    unit = 4.0 / size
    rng = np.random.default_rng(61)
    k, dx, dy, hx, hy, n = courses(size, 4.0, 9, (0.5, 0.75), 62)
    wobble = (noise(size, 30, 63, 3) - 0.5) * 0.016 + (noise(size, 110, 64, 2) - 0.5) * 0.006
    d = rounded_box(dx, dy, hx - 0.008, hy - 0.008, 0.02) + wobble
    stone = clamp(0.5 - d / unit / 1.5)
    fine = noise(size, 200, 65, 3) - 0.5
    top = -0.006 * clamp(1 + d / 0.03) ** 2 + dx * per(k, n, rng, -0.008, 0.008) + dy * per(k, n, rng, -0.010, 0.010) + (noise(size, 16, 66, 3) - 0.5) * 0.005 + fine * 0.002
    height = mix(-0.011 + (noise(size, 50, 67, 3) - 0.5) * 0.006, top, stone)
    quarry = np.array([srgb(*c) for c in ((170, 148, 126), (156, 130, 112), (146, 130, 116), (180, 160, 138), (134, 114, 100))])
    color = quarry[rng.integers(0, 5, n)][k] * per(k, n, rng, 0.82, 1.12)[..., None] * (0.70 + 0.60 * noise(size, 18, 68, 6))[..., None] * (1 + grain(size, 0.7, 69) * 0.06)[..., None]
    color = mix(color, srgb(84, 70, 60), step(0.58, 0.92, noise(size, 7, 70, 5)) * 0.45)
    split = streaks(size, 16, 190, 1.0, 73, 20, 90) * stone
    height -= split * 0.004
    color = mix(color, srgb(60, 50, 44), clamp(split * 0.8 + specks(size, 0.0012, 1.2, 74) * 0.5))
    gum = specks(size, 0.00006, 3.4, 71)  # trodden flat for thirty years
    color = mix(color, srgb(62, 56, 52), gum * 0.6)
    color = mix(DIRT * (0.5 + 0.6 * noise(size, 70, 72, 3))[..., None], color, stone)
    sky = shade(height, unit, reach=(1, 2, 4, 8), ways=8)
    worn = step(0.01, 0.09, -d)
    save_color("flags", color * (0.45 + 0.55 * sky)[..., None], 88)
    save_normal("flags", normals(height, unit, 1.1, 2.0), 90)
    save_orm("flags", 0.35 + 0.65 * sky, mix(0.96, 0.86 - 0.22 * worn + 0.14 * fine, stone), half=True)


def even_cells(size, count, seed):
    """Like cells(), but all of about the same size: the points have pushed each other apart."""
    from scipy.spatial import cKDTree

    rng = np.random.default_rng(seed)
    p = rng.random((count, 2)) * size
    around = np.array([(i, j) for i in (-size, 0, size) for j in (-size, 0, size)], float)
    for _ in range(14):
        q = (p[None] + around[:, None]).reshape(-1, 2)
        near, which = cKDTree(q).query(p, 7)
        push = (p[:, None] - q[which[:, 1:]]) / np.maximum(near[:, 1:, None], 1e-6) * np.maximum(1.25 * np.sqrt(size * size / count) - near[:, 1:, None], 0)
        p = (p + push.sum(1) * 0.16) % size
    q = (p[None] + around[:, None]).reshape(-1, 2) * (1, 1)
    y, x = np.mgrid[0:size, 0:size] + 0.5
    d, k = cKDTree(q).query(np.stack([y, x], -1).reshape(-1, 2), 2)
    return ((d[:, 1] - d[:, 0]) / 2).reshape(size, size).astype(np.float32), (k[:, 0] % count).reshape(size, size)


def cobbles(size=1024):
    """River stones set in earth, as the streets here are made: 3 m."""
    unit, n = 3.0 / size, 430
    d, k = even_cells(size, n, 81)
    rng = np.random.default_rng(83)
    d = d * unit + (noise(size, 60, 82, 2) - 0.5) * 0.006 - 0.004
    d = blur(np.maximum(d, -0.004), 0.012 / unit)  # no stone in a river keeps its corners
    inside = clamp((d - 0.0075) / unit / 2.0)
    round_ = 1 - (1 - clamp((d - 0.006) / 0.046)) ** 2
    height = mix((noise(size, 40, 84, 3) - 0.5) * 0.006, round_ * 0.030 + per(k, n, rng, -0.005, 0.006) + (noise(size, 120, 85, 3) - 0.5) * 0.0024, inside)
    river = np.array([srgb(*c) for c in ((128, 118, 108), (108, 102, 98), (142, 124, 106), (120, 98, 86), (92, 90, 90), (154, 142, 126))])
    color = river[rng.integers(0, 6, n)][k] * per(k, n, rng, 0.75, 1.15)[..., None] * (0.80 + 0.4 * noise(size, 60, 86, 4))[..., None]
    earth = DIRT * (0.55 + 0.6 * noise(size, 24, 87, 4))[..., None]
    color = mix(earth, color, inside * step(0.10, 0.55, round_ + 0.35 * (noise(size, 30, 88, 3) - 0.5)))
    sky = shade(height, unit, reach=(1, 2, 4, 8, 16), ways=8)
    save_color("cobbles", color * (0.35 + 0.65 * sky)[..., None], 88)
    save_normal("cobbles", normals(height, unit, 1.0, 2.0), 90)
    save_orm("cobbles", 0.3 + 0.7 * sky, mix(0.97, 0.86 - 0.34 * round_, inside), half=True)


def mosaic():
    """Old cement tiles, 20 cm, four to a flower: the floor of the bandstand and of the walk under the arches. 1.6 m."""
    size, n = 1024, 8
    s = size // n
    y, x = (np.mgrid[0:size, 0:size] + 0.5) / s
    tx, ty = np.floor(x).astype(int), np.floor(y).astype(int)
    u, v = np.where(tx % 2 == 0, x - tx, 1 - (x - tx)), np.where(ty % 2 == 0, y - ty, 1 - (y - ty))  # every tile a quarter of the pattern, mirrored
    d0, d1 = np.hypot(u, v), np.hypot(1 - u, 1 - v)
    k = np.arctan2(v, u)
    cream, red, dark, sand = srgb(206, 190, 160), srgb(138, 58, 42), srgb(56, 50, 48), srgb(178, 138, 84)
    soft = lambda q: clamp(q * s * 0.5 + 0.5)
    color = np.ones((size, size, 3), np.float32) * cream
    color = mix(color, red, soft(0.56 - d0)[..., None])
    color = mix(color, cream, soft(0.44 + 0.07 * np.cos(8 * k) - d0)[..., None])
    color = mix(color, dark, soft(0.30 + 0.05 * np.cos(8 * k) - d0)[..., None])
    color = mix(color, sand, soft(0.13 - d0)[..., None])
    color = mix(color, dark, soft(0.40 - d1)[..., None])
    color = mix(color, sand, soft(0.32 - d1)[..., None])
    color = mix(color, red, soft(0.15 - d1)[..., None])
    edge = np.minimum(np.minimum(x - tx, 1 - (x - tx)), np.minimum(y - ty, 1 - (y - ty))) * s
    rng = np.random.default_rng(66)
    tone = rng.uniform(0.84, 1.08, (n, n))[ty % n, tx % n]
    wear = noise((size, size), 5, 67, 4)
    color = color * tone[..., None] * (0.90 + 0.2 * noise((size, size), 60, 68, 3))[..., None]
    grey = color.mean(-1, keepdims=True)
    color = mix(color, mix(grey, srgb(150, 132, 110), 0.5), (0.25 + 0.55 * clamp((wear - 0.45) * 3))[..., None])
    gap = clamp(1.6 - edge)
    color = mix(color, srgb(70, 58, 48), gap[..., None] * 0.85)
    height = -gap * 0.0015 + 0.0012 * (rng.uniform(0, 1, (n, n))[ty % n, tx % n]) * clamp(edge / 6) + 0.0004 * wear
    save_color("mosaic", color, 90)
    save_normal("mosaic", normals(height.astype(np.float32), 1.6 / size, 1.2), 88, True)
