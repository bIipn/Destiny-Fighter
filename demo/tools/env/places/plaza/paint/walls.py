"""What the town is built of: cut stone, lime plaster in its colours, raw brick, clay tiles, old wood."""

import numpy as np

from paint.ground import courses, per, rounded_box
from tex.canvas import *


def stone(size=1024):
    """The church wall: pale blocks in courses, thin lime joints, a hundred rainy seasons. 4 m."""
    unit = 4.0 / size
    rng = np.random.default_rng(101)
    k, dx, dy, hx, hy, n = courses(size, 4.0, 10, (0.55, 0.85), 102)
    d = rounded_box(dx, dy, hx - 0.005, hy - 0.005, 0.012) + (noise(size, 44, 103, 3) - 0.5) * 0.010 + (noise(size, 150, 104, 2) - 0.5) * 0.005
    block = clamp(0.5 - d / unit / 1.4)
    fine, pits = noise(size, 190, 105, 3) - 0.5, specks(size, 0.0020, 1.4, 106) * step(0.4, 0.75, noise(size, 20, 107, 3))
    tooled = streaks(size, 2600, 16, 0.7, 108, 62, 9)  # marks of the pick
    top = -0.005 * clamp(1 + d / 0.022) ** 2 + per(k, n, rng, -0.003, 0.003) + dx * per(k, n, rng, -0.006, 0.006) + (noise(size, 13, 109, 4) - 0.5) * 0.008 + fine * 0.0028 - pits * 0.006 - tooled * 0.0016
    height = mix(-0.0075 + (noise(size, 90, 110, 2) - 0.5) * 0.002, top, block)
    quarry = np.array([srgb(*c) for c in ((204, 180, 150), (194, 166, 140), (212, 192, 164), (186, 158, 138), (200, 172, 138))])
    color = quarry[rng.integers(0, 5, n)][k] * per(k, n, rng, 0.84, 1.08)[..., None] * (0.80 + 0.40 * noise(size, (20, 9), 111, 5))[..., None] * (1 + grain(size, 0.7, 112) * 0.045)[..., None]
    color = mix(srgb(176, 160, 138) * (0.7 + 0.5 * noise(size, 60, 113, 3))[..., None], color, block)
    lichen = step(0.55, 0.85, noise(size, 24, 114, 5)) * step(0.45, 0.7, noise(size, 4, 115, 2))
    color = mix(color, srgb(92, 84, 74), clamp(lichen * 0.55 + pits * 0.5 + tooled * 0.12))
    runs = step(0.56, 0.95, noise(size, (2, 64), 116, 4))  # rain has one way to go
    color = mix(color, srgb(88, 78, 68), runs * 0.40)
    sky = shade(height, unit, reach=(1, 2, 4, 8), ways=8)
    save_color("stone", color * (0.55 + 0.45 * sky)[..., None], 88)
    save_normal("stone", normals(height, unit, 1.0, 1.8), 90)
    save_orm("stone", 0.45 + 0.55 * sky, clamp(0.90 + 0.06 * fine + 0.06 * runs), half=True)


def brickwork(size, across, seed):
    """Raw brick in lime: what comes out where plaster has fallen, and what kilns are built of. Colour and height."""
    unit = across / size
    rows, cols = int(round(across / 0.07)), int(round(across / 0.25))
    rng = np.random.default_rng(seed)
    y, x = (np.mgrid[0:size, 0:size] + 0.5).astype(np.float32)
    row = (y * rows // size).astype(int)
    u = (x * cols / size + 0.5 * (row % 2)) % cols
    k, n = row * cols + u.astype(int), rows * cols
    dx, dy = (u % 1 - 0.5) * across / cols, (y * rows / size % 1 - 0.5) * across / rows
    d = rounded_box(dx, dy, per(k, n, rng, 0.110, 0.119), per(k, n, rng, 0.0265, 0.0305), 0.006) + (noise(size, 120, seed + 1, 3) - 0.5) * 0.009
    brick = clamp(0.5 - d / unit / 1.3)
    clay = np.array([srgb(*c) for c in ((164, 96, 68), (150, 84, 62), (178, 112, 82), (128, 74, 58), (186, 128, 98))])
    color = clay[rng.integers(0, 5, n)][k] * per(k, n, rng, 0.8, 1.15)[..., None] * (0.75 + 0.5 * noise(size, 70, seed + 2, 4))[..., None]
    color = mix(srgb(150, 130, 108) * (0.6 + 0.6 * noise(size, 80, seed + 3, 3))[..., None], color, brick)
    height = mix(-0.009, per(k, n, rng, -0.003, 0.003) - 0.004 * clamp(1 + d / 0.012) ** 2 + (noise(size, 160, seed + 4, 3) - 0.5) * 0.003, brick)
    return color, height


def brickwall(size=1024):
    """Kilns and garden walls. 3 m."""
    color, height = brickwork(size, 3.0, 131)
    unit = 3.0 / size
    soot = step(0.45, 0.85, noise(size, (3, 6), 137, 5))
    color = mix(color, srgb(44, 36, 32), soot * 0.55)
    sky = shade(height, unit, reach=(1, 2, 4, 8), ways=8)
    save_color("brickwall", color * (0.4 + 0.6 * sky)[..., None], 86)
    save_normal("brickwall", normals(height, unit, 1.0, 2.0), 88, half=True)


def lime(name, coat, under, seed, age=0.5, size=1024):
    """A house wall: brick, plaster, an older coat, the coat of some other year, all of it peeling. 4 m. coat, under: the two paints."""
    unit = 4.0 / size
    brick, rough_ = brickwork(size, 4.0, seed)
    broad, mid, fine = noise(size, 5, seed + 10, 5), noise(size, 26, seed + 11, 5), noise(size, 170, seed + 12, 3) - 0.5
    hollow = (noise(size, 11, seed + 13, 3) - 0.5) * 0.010 + (noise(size, 46, seed + 14, 3) - 0.5) * 0.003
    trowel = streaks(size, 500, 120, 3.0, seed + 15, 0, 90)
    bare = step(0.0, 0.018, 0.72 * broad + 0.28 * mid - (0.79 - 0.05 * age))  # the plaster is off
    flaked = step(0.0, 0.016, 0.50 * broad + 0.22 * noise(size, 7, seed + 16, 4) + 0.28 * noise(size, 40, seed + 17, 5) - (0.665 - 0.07 * age))  # only the paint is
    crack = np.zeros((size, size), np.float32)
    rng = np.random.default_rng(seed + 18)
    for _ in range(9):
        a, q = rng.uniform(0, 6.28), rng.uniform(0, size, 2)
        for _ in range(rng.integers(90, 260)):
            a += rng.normal(0, 0.22)
            q = q + 1.6 * np.array([np.sin(a), np.cos(a)])
            crack[int(q[0]) % size, int(q[1]) % size] = 1
    crack = clamp(blur(crack, 0.8) * 3)
    plaster = srgb(196, 184, 164) * (0.82 + 0.36 * mid)[..., None]
    old = mix(plaster, srgb(*under) * (0.8 + 0.4 * mid)[..., None], step(0.35, 0.6, noise(size, 19, seed + 19, 4)) * 0.8)
    brush = noise(size, (26, 90), seed + 24, 3) * 0.5 + noise(size, (90, 22), seed + 25, 3) * 0.5
    paint = srgb(*coat) * (0.68 + 0.52 * noise(size, 5, seed + 20, 6) + 0.20 * (brush - 0.5))[..., None] * (1 + grain(size, 0.8, seed + 21) * 0.03)[..., None]
    paint = mix(paint, srgb(*coat) * 0.55 + srgb(206, 192, 172) * 0.34, step(0.42, 0.85, noise(size, (4, 11), seed + 22, 6)) * 0.62)  # bleached and chalky
    color = mix(mix(paint, old, flaked), brick, bare)
    runs = step(0.60, 0.92, noise(size, (4, 52), seed + 23, 3)) * step(0.48, 0.72, noise(size, (5, 4), seed + 26, 3))  # rain, here and there
    color = mix(color, color * srgb(150, 128, 108) * 1.3, runs * 0.55)
    color = mix(color, srgb(66, 54, 46), crack * 0.7)
    height = hollow + fine * 0.0016 + trowel * 0.0010 + 0.0016 * (1 - flaked) - crack * 0.004
    height = mix(height, rough_ - 0.016, bare)
    sky = shade(height, unit, reach=(1, 2, 4, 8, 16), ways=8)
    save_color(name, color * (0.55 + 0.45 * sky)[..., None], 88)
    save_normal(name, normals(height, unit, 1.0, 1.8), 88, half=True)


def ochre():
    lime("ochre", (216, 156, 82), (206, 190, 160), 200)


def rose():
    lime("rose", (206, 122, 106), (214, 184, 146), 240)


def blue():
    lime("blue", (110, 152, 176), (210, 202, 182), 280)


def white():
    lime("white", (216, 206, 186), (190, 176, 150), 320, age=0.35)


def tiles(size=1024):
    """Old clay roof tiles seen from above, for the roofs nobody gets close to. 3 m; v runs down the slope."""
    unit, cols, rows = 3.0 / size, 15, 9
    rng = np.random.default_rng(151)
    y, x = (np.mgrid[0:size, 0:size] + 0.5).astype(np.float32)
    col = (x * cols // size).astype(int)
    u, v = x * cols / size % 1, (y * rows / size + 0.18 * (col % 2)) % rows
    k, n = v.astype(int) * cols + col, rows * cols
    v = v % 1
    arch = np.sqrt(clamp(1 - ((u - 0.5) / 0.40) ** 2))
    cover = clamp((0.5 - np.abs(u - 0.5) - 0.06) * 30)
    height = mix(0.018 * (np.abs(u - 0.5) * 2) ** 2, 0.055 * arch + 0.022 * v, cover) + (noise(size, 60, 152, 3) - 0.5) * 0.006
    clay = np.array([srgb(*c) for c in ((168, 98, 66), (148, 86, 62), (184, 118, 82), (122, 76, 60), (160, 110, 86))])
    color = clay[rng.integers(0, 5, n)][k] * per(k, n, rng, 0.75, 1.15)[..., None] * (0.7 + 0.6 * noise(size, 40, 153, 5))[..., None]
    color = mix(color, srgb(70, 64, 52), step(0.5, 0.85, noise(size, 12, 154, 5)) * 0.55)
    sky = shade(height, unit, reach=(1, 2, 4, 8, 16), ways=8)
    save_color("tiles", color * (0.25 + 0.75 * sky)[..., None], 86)
    save_normal("tiles", normals(height, unit, 0.8, 1.8), 88, half=True)


def wood(size=1024):
    """Old planks, grey where the sun gets them: 2 m, the grain runs up and down, eight boards of 25 cm."""
    unit, boards = 2.0 / size, 8
    rng = np.random.default_rng(171)
    y, x = (np.mgrid[0:size, 0:size] + 0.5).astype(np.float32)
    k = (x * boards // size).astype(int)
    edge = np.abs(x * boards / size % 1 - 0.5) * 2
    grain_ = sum(w * noise(size, c, s, 3) for w, c, s in ((0.5, (3, 60), 172), (0.3, (6, 170), 173), (0.2, (14, 260), 174)))
    grain_ = np.take_along_axis(grain_, ((y + per(k, boards, rng, 0, size)).astype(int) % size), 0)
    knot = np.zeros((size, size), np.float32)
    for _ in range(11):
        stamp(knot, rng.uniform(0, size), (rng.integers(boards) + rng.uniform(0.25, 0.75)) * size / boards, rng.uniform(10, 18), lambda q, v, u: clamp(1.3 - 1.3 * np.hypot(u * 1.0, v * 0.6)))
    split = streaks(size, 60, 240, 0.8, 175, 90, 2)
    gap = step(0.965, 0.99, edge)
    height = (grain_ - 0.5) * 0.004 - gap * 0.010 - split * 0.004 - knot * 0.002 - 0.002 * edge**6 + per(k, boards, rng, -0.0015, 0.0015)
    brown = np.array([srgb(*c) for c in ((132, 98, 68), (116, 84, 58), (146, 112, 80), (104, 76, 56), (126, 100, 78))])
    color = brown[rng.integers(0, 5, boards)][k] * (0.55 + 0.9 * grain_)[..., None]
    color = mix(color, srgb(150, 140, 126) * (0.7 + 0.5 * grain_)[..., None], step(0.45, 0.8, noise(size, (4, 9), 176, 4)) * 0.45)
    color = mix(color, srgb(52, 38, 30), clamp(knot * 0.8 + gap * 0.9 + split * 0.6))
    sky = shade(height, unit, reach=(1, 2, 4), ways=8)
    save_color("wood", color * (0.5 + 0.5 * sky)[..., None], 86)
    save_normal("wood", normals(height, unit, 1.0, 1.8), 88, half=True)
