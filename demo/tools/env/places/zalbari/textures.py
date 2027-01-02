"""Paints the pictures of the high yard. textures.py [names...]: all of them, or only these.

Everything is made here from noise and shapes; no photographs. Each picture is a function below, named like the file it writes."""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "tex"))
import canvas  # noqa: E402
import numpy as np  # noqa: E402
from PIL import ImageFile  # noqa: E402
from canvas import blur, cells, clamp, grain, mix, noise, normals, rgb, save_color, save_normal, save_orm, shade, shape, specks, srgb, step, streaks  # noqa: E402

import masonry  # noqa: E402

ImageFile.MAXBLOCK = 1 << 23  # small pictures full of detail need a bigger buffer to be packed well
canvas.OUT = os.path.normpath(os.path.join(HERE, "..", "..", "..", "..", "assets", "env", "zalbari"))

# the colours of the stone here: warm and cool limestone, a little rust, a little slate
STONE = [srgb(176, 160, 132), srgb(160, 148, 126), srgb(148, 142, 130), srgb(186, 166, 130), srgb(134, 128, 118), srgb(170, 142, 108), srgb(154, 138, 114), srgb(192, 178, 152)]
EARTH = srgb(128, 108, 84)


# ---------------------------------------------------------------- stone
def stone_skin(size, px, seed):
    """Height (metres) and light and dark of a broken limestone face; px pixels to the metre."""
    bed = noise((size, size), (size / px * 16, size / px * 2.2), seed, 3, 0.6)
    lump, fine, pits = noise(size, size / px * 5, seed + 1, 4, 0.55), noise(size, size / px * 38, seed + 2, 3, 0.6), specks(size, 0.0011, px * 0.006, seed + 3)
    h = 0.010 * lump + 0.006 * bed + 0.0022 * fine - 0.004 * pits
    return h, 0.80 + 0.34 * (bed - 0.5) + 0.40 * (lump - 0.5) + 0.32 * (fine - 0.5) - 0.30 * pits


def lichen(size, px, seed, much=0.5):
    """Pale and yellow crusts: (share, colour)."""
    patch = step(0.60 - 0.08 * much, 0.70, noise(size, size / px * 2.2, seed, 2) * 0.55 + noise(size, size / px * 24, seed + 1, 3, 0.7) * 0.45)
    yellow = step(0.55, 0.62, noise(size, size / px * 1.3, seed + 2, 2))
    return patch, mix(srgb(178, 176, 160), srgb(176, 146, 74), yellow)


def rock():
    """4 x 4 kinds of stone, each a metre square: every stone of a built wall takes its own piece."""
    size, px = 1024, 256
    h, light = stone_skin(size, px, 11)
    yy, xx = np.mgrid[0:size, 0:size]
    kind = (yy // 256) * 4 + xx // 256
    base = np.array([STONE[k] * f for k, f in zip([0, 1, 2, 3, 4, 5, 6, 7, 0, 2, 3, 6, 1, 4, 7, 5], [1, 1, 1, 1, 1, 1, 1, 1, 0.86, 1.1, 0.88, 1.08, 1.12, 0.86, 0.9, 0.84])])
    a = base[kind] * light[..., None]
    a = mix(a, a * srgb(214, 168, 120) * 1.9, 0.5 * step(0.56, 0.70, noise(size, 9, 15, 3)))
    k, c = lichen(size, px, 17, 0.3)
    a = mix(a, c * light[..., None], 0.55 * k)
    save_color("rock", a, 90)
    save_normal("rock", normals(h, 1 / px, 1.0), 90)


def rubble():
    """A finished dry stone wall, 4 x 4 m: for houses further away than the hall."""
    size, px = 1024, 256
    h = np.full((size, size), -0.045, np.float32)
    own = np.full((size, size), -1)
    edge = np.zeros((size, size), np.float32)
    plan = masonry.courses(4, 4, 5, rise=(0.11, 0.27), wrap=True)
    rng = np.random.default_rng(6)
    for i, o in enumerate(plan):
        p = o * px
        lo, hi = np.floor(p.min(0)).astype(int) - 1, np.ceil(p.max(0)).astype(int) + 1
        X, Y = np.meshgrid(np.arange(lo[0], hi[0]) + 0.5, np.arange(lo[1], hi[1]) + 0.5)
        d = np.full(X.shape, 1e9)
        q = np.roll(p, -1, 0)
        for a, b in zip(p, q):  # how far inside the outline
            e = (b - a) / np.linalg.norm(b - a)
            d = np.minimum(d, (X - a[0]) * -e[1] + (Y - a[1]) * e[0])
        m = d > 0
        t = rng.uniform(-0.05, 0.05, 2)
        c = (p.min(0) + p.max(0)) / 2
        z = rng.uniform(-0.012, 0.014) + 0.030 * (1 - np.exp(-d / (0.018 * px))) + t[0] * (X - c[0]) / px + t[1] * (Y - c[1]) / px
        r, s = (size - 1 - Y.astype(int)) % size, X.astype(int) % size
        h[r[m], s[m]], own[r[m], s[m]], edge[r[m], s[m]] = z[m], i, d[m]
    skin, light = stone_skin(size, px, 21)
    kind = np.random.default_rng(7).integers(0, 8, len(plan))
    bright = np.random.default_rng(8).uniform(0.78, 1.14, len(plan))
    a = np.where((own >= 0)[..., None], np.array(STONE)[kind[own]] * bright[own][..., None], EARTH * 0.42) * light[..., None]
    k, c = lichen(size, px, 27, 0.5)
    a = mix(a, c * light[..., None], 0.5 * k * (own >= 0))
    h = h + skin * np.where(own >= 0, 1, 0.6)
    open_ = shade(h, 1 / px)
    a = a * (0.35 + 0.65 * open_)[..., None] * (0.90 + 0.2 * noise(size, 2, 29, 2))[..., None]
    save_color("rubble", a, 88)
    save_normal("rubble", normals(h, 1 / px, 0.9), 90)


def slabs():
    """The floor of the yard: big uneven slabs with earth between them, 4 x 4 m."""
    size, px = 1024, 256
    d, own = cells(size, 34, 31)
    wob = (noise(size, 20, 32, 4, 0.65) - 0.5) * 15
    gap = d + wob * 0.5
    top = step(1.0, 6.5, gap)
    skin, light = stone_skin(size, px, 33)
    rng = np.random.default_rng(34)
    bright, lift = rng.uniform(0.86, 1.06, 34), rng.uniform(-0.006, 0.006, 34)
    tone = np.array(STONE)[rng.integers(0, 8, 34)]
    tone = tone * 0.35 + tone.mean(0) * 0.65  # all from one quarry
    wear = blur(step(0.45, 0.7, noise(size, 3, 35, 2)), 6)
    a = mix(EARTH * (0.72 + 0.5 * noise(size, 60, 36, 3))[..., None], tone[own] * bright[own][..., None] * (0.55 + 0.45 * light)[..., None] * (0.86 + 0.28 * noise(size, 90, 40, 3))[..., None], top)
    a = mix(a, EARTH * 1.12, 0.60 * step(0.36, 0.72, noise(size, 5, 37, 5)))  # dust that was swept into the low places
    grass = specks(size, 0.0016, 1.6, 38) * (1 - top) * step(0.5, 0.62, noise(size, 5, 39, 2))
    a = mix(a, srgb(112, 116, 62), 0.7 * clamp(grass))
    h = top * (0.016 + lift[own]) + skin * 0.45 * top + 0.004 * noise(size, 70, 40, 3) * (1 - top)
    save_color("slabs", a * (0.55 + 0.45 * shade(h, 1 / px))[..., None], 88)
    save_normal("slabs", normals(h, 1 / px), 90)
    save_orm("slabs", 1.0, 0.86 - 0.22 * top * wear + 0.06 * (1 - top), 0.0, half=True)


def earth():
    """Rolled clay with gravel and dry grass: the flat roofs, and the ground of the lane. 4 x 4 m."""
    size, px = 1024, 256
    big, mid, fine = noise(size, 4, 41, 4), noise(size, 24, 42, 3), noise(size, 110, 43, 2)
    grit = specks(size, 0.006, 1.3, 44)
    straw = streaks(size, 900, 26, 0.55, 45, 0, 90)
    a = mix(srgb(150, 131, 104), srgb(130, 112, 88), step(0.15, 0.85, big)) * (0.72 + 0.28 * mid + 0.30 * fine)[..., None]
    stones = specks(size, 0.0012, 3.2, 47)
    a = mix(a, srgb(166, 158, 142) * (0.7 + 0.5 * mid)[..., None], np.maximum(0.6 * grit, 0.85 * stones))
    a = a * (1 - 0.45 * clamp(np.roll(stones, (3, 2), (0, 1)) - stones))[..., None]
    a = mix(a, srgb(170, 150, 98), 0.55 * straw * step(0.45, 0.65, noise(size, 7, 46, 2)))
    h = 0.012 * big + 0.005 * mid + 0.0016 * fine + 0.004 * grit + 0.010 * stones
    save_color("earth", a, 86)
    save_normal("earth", normals(h, 1 / px), 88, half=True)


def plaster():
    """Clay and lime put on by hand, with cracks, drips and places where it has come off. 4 x 4 m."""
    size, px = 1024, 256
    hand, fine = noise(size, 9, 51, 4, 0.6), noise(size, 80, 52, 3)
    crack = 1 - step(0.0, 1.5, cells(size, 46, 53)[0] + 7 * noise(size, 14, 54, 2) - 3.0)
    crack = 0.45 * crack * step(0.5, 0.64, noise(size, 4, 55, 2))
    off = step(0.735, 0.79, noise(size, 5, 56, 6, 0.66))
    rain = noise((size, size), (2.5, 46), 57, 3, 0.7)
    a = mix(srgb(198, 186, 164), srgb(178, 162, 134), step(0.1, 0.9, noise(size, 3, 58, 4))) * (0.80 + 0.22 * hand + 0.14 * fine)[..., None]
    a = a * (1 - 0.20 * step(0.55, 0.8, rain))[..., None]
    a = mix(a, srgb(138, 112, 82) * (0.7 + 0.5 * noise(size, 50, 59, 3))[..., None], off)
    a = a * (1 - 0.55 * crack)[..., None]
    straw = streaks(size, 500, 14, 0.5, 60, 0, 90) * off
    a = mix(a, srgb(190, 166, 112), 0.5 * straw)
    h = 0.010 * hand + 0.0012 * fine - 0.010 * off - 0.005 * crack + 0.003 * noise(size, 40, 61, 2) * off
    save_color("plaster", a, 86)
    save_normal("plaster", normals(h, 1 / px, 1.2), 88, half=True)


# ---------------------------------------------------------------- wood, cloth, things
def wood():
    """Eight old boards, one above the other, 2 m long and 25 cm wide: grey outside, brown where hands and feet have been."""
    h, w = 1024, 1024
    yy, xx = np.mgrid[0:h, 0:w]
    board = yy // 128
    fib = noise((h, w), (210, 3), 71, 3, 0.7)
    wave = noise((h, w), (38, 2.2), 72, 3, 0.6)
    rng = np.random.default_rng(73)
    base = [srgb(138, 124, 106), srgb(122, 104, 82), srgb(106, 84, 60), srgb(146, 134, 118), srgb(92, 70, 50), srgb(128, 110, 86), srgb(112, 98, 80), srgb(84, 62, 44)]
    a = np.array(base)[board] * (0.62 + 0.42 * fib + 0.34 * wave)[..., None]
    ht = 0.0020 * fib + 0.0012 * wave
    for _ in range(26):  # knots
        y, x, r = rng.integers(0, h), rng.integers(0, w), rng.uniform(7, 15)
        d = np.hypot((yy - y) / r, (xx - x) / (r * 1.5))
        k = np.exp(-(d**2) * 1.2) * (board == y // 128)
        a *= (1 - 0.55 * k)[..., None]
        ht -= 0.0012 * k
    split = streaks((h, w), 130, 260, 0.9, 74, 0, 1.2)
    edge = np.minimum(yy % 128, 127 - yy % 128)
    gap = 1 - step(0.5, 3.5, edge + 2.0 * noise((h, w), (4, 30), 75, 2))
    a *= (1 - 0.6 * split)[..., None] * (1 - 0.75 * gap)[..., None]
    for b in range(8):
        for x in (40, 984, 512):
            canvas_dot(a, b * 128 + 34 + rng.integers(-6, 6), x + rng.integers(-12, 12), 3.4, srgb(66, 48, 38))
            canvas_dot(a, b * 128 + 94 + rng.integers(-6, 6), x + rng.integers(-12, 12), 3.4, srgb(66, 48, 38))
    save_color("wood", a, 88)
    save_normal("wood", normals(ht - 0.003 * split - 0.008 * gap, 1 / 512), 88, half=True)


def canvas_dot(a, y, x, r, c):
    k = int(r * 2 + 2)
    yy, xx = np.mgrid[y - k : y + k + 1, x - k : x + k + 1]
    d = np.hypot(yy - y, xx - x) / r
    q = np.ix_(yy[:, 0] % a.shape[0], xx[0] % a.shape[1])
    a[q] = mix(a[q], np.asarray(c), clamp(1.4 - d) * 0.85)


def tarp():
    """Blue woven plastic sheet that has seen some winters, 4 x 4 m."""
    size, px = 1024, 256
    yy, xx = np.mgrid[0:size, 0:size]
    weave = 0.5 + 0.25 * np.sin(xx * np.pi / 2) + 0.25 * np.sin(yy * np.pi / 2)
    fold = np.maximum(1 - np.abs(((yy + 9 * (noise(size, 5, 81, 2) - 0.5)) % 256) - 128) / 2.4, 0) + np.maximum(1 - np.abs(((xx + 9 * (noise(size, 5, 82, 2) - 0.5)) % 256) - 128) / 2.4, 0)
    wrinkle = noise(size, (14, 9), 83, 4, 0.6)
    fade, dirt = noise(size, 2, 84, 4), noise(size, 5, 85, 5, 0.6)
    a = mix(srgb(40, 82, 146), srgb(78, 116, 166), step(0.1, 0.9, fade)) * (0.80 + 0.16 * weave + 0.30 * (wrinkle - 0.4))[..., None]
    a = mix(a, srgb(140, 158, 180), 0.45 * clamp(fold) * (0.4 + 0.6 * noise(size, 40, 86, 2)))
    a = mix(a, srgb(124, 116, 104), 0.26 * step(0.30, 1.0, dirt) + 0.12)  # dust everywhere, a little more here and there
    run = noise((size, size), (2.5, 34), 87, 4, 0.6)
    a = mix(a, srgb(74, 72, 70), 0.34 * step(0.58, 0.85, run) * step(0.3, 0.8, dirt))  # where the rain ran down
    h = 0.012 * wrinkle + 0.0005 * weave + 0.0016 * clamp(fold)
    save_color("tarp", a, 86)
    save_normal("tarp", normals(h, 1 / px, 1.0), 88, half=True)


def mats():
    """Eight mat panels of 1 x 2 m, four faded blue and four ochre, 512 pixels to the metre. Row 1: blue, row 2: ochre. Vinyl over foam that has been wrestled on for twenty years."""
    H, W, px = 2048, 2048, 512
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    col, row = (xx // 512).astype(int), (yy // 1024).astype(int)
    u, v = xx % 512, yy % 1024
    edge = np.minimum(np.minimum(u, 511 - u), np.minimum(v, 1023 - v))
    corner = np.exp(-(np.hypot(np.minimum(u, 511 - u), np.minimum(v, 1023 - v)) ** 2) / 46.0**2)
    rng = np.random.default_rng(99)
    grainy = noise((H, W), 360, 91, 2)  # the pressed leather pattern
    broad, mid, small = noise((H, W), 4.5, 92, 2), noise((H, W), 26, 93, 4, 0.62), noise((H, W), 120, 94, 3, 0.6)
    a = np.where((row == 0)[..., None], srgb(62, 88, 122), srgb(172, 126, 58))
    pale = np.where((row == 0)[..., None], srgb(104, 124, 148), srgb(196, 160, 100))
    a = mix(a, pale, 0.16 + 0.20 * step(0.30, 0.72, broad) + 0.26 * step(0.46, 0.80, small * 0.5 + mid * 0.5))  # bleached by sun, rubbed by shoes
    a = a * (rng.uniform(0.88, 1.06, (2, 4))[row, col] * (0.94 + 0.10 * grainy))[..., None]
    grime = step(0.44, 0.86, mid * 0.55 + broad * 0.45)
    a = mix(a, srgb(108, 92, 74), 0.26 * grime * (0.5 + 0.9 * small))
    h = 0.00042 * grainy + 0.0030 * broad - 0.0060 * np.exp(-edge / 7.0)
    rough = 0.60 + 0.10 * grime + 0.10 * (small - 0.5)
    # hairlines in the vinyl where it has been folded and stepped on: near corners and across two of the panels
    d = cells((H, W), 5200, 95)[0] + 2.4 * (small - 0.5)
    zone = clamp(1.1 * corner + np.exp(-((v - 512) ** 2) / 30.0**2) * np.isin(col + 4 * row, (2, 5)) + 0.8 * np.exp(-edge / 9.0) * step(0.5, 0.62, mid))
    crack = (1 - step(0.15, 0.9, d)) * zone * step(0.40, 0.60, small * 0.5 + mid * 0.5)
    a = mix(a, srgb(186, 180, 164), 0.60 * crack)
    h -= 0.0009 * crack
    bare = step(0.0, 0.05, corner * rng.uniform(0.6, 1.25, (2, 8))[row, col * 2 + (u > 256)] + 0.9 * (mid - 0.5) + 0.7 * (small - 0.5) - 0.62)  # the cloth under the vinyl
    a = mix(a, srgb(168, 156, 132) * (0.80 + 0.3 * small)[..., None], 0.85 * bare)
    h, rough = h - 0.0010 * bare, rough + 0.25 * bare

    def mark(x0, y0, half, fn):  # works on a window only
        k = slice(max(int(y0 - half), 0), min(int(y0 + half), H)), slice(max(int(x0 - half), 0), min(int(x0 + half), W))
        own = (col[k] == int(x0) // 512) * (row[k] == int(y0) // 1024)
        return k, np.clip(fn(xx[k] - x0, yy[k] - y0), 0, 1) * own

    for _ in range(300):  # black and grey arcs that shoes leave
        x0, y0, L, t, bend, w = rng.integers(6, W - 6), rng.integers(6, H - 6), rng.uniform(12, 62), rng.uniform(0, 6.3), rng.uniform(-0.012, 0.012), rng.uniform(0.8, 3.4)
        c, s, soft = np.cos(t), np.sin(t), rng.uniform(0.05, 0.30)
        k, m = mark(x0, y0, L + 8, lambda x, y: np.exp(-(((-x * s + y * c) - bend * (x * c + y * s) ** 2) ** 2) / (w * w)) * step(0, 0.35 * L, L - np.abs(x * c + y * s)))
        a[k] = mix(a[k], srgb(44, 42, 46), soft * m * (0.35 + 0.65 * small[k]))
    for _ in range(900):  # fine pale scratches
        x0, y0, L, t, bend = rng.integers(6, W - 6), rng.integers(6, H - 6), rng.uniform(10, 90), rng.uniform(0, 6.3), rng.uniform(-0.004, 0.004)
        c, s = np.cos(t), np.sin(t)
        k, m = mark(x0, y0, L + 4, lambda x, y: np.exp(-(((-x * s + y * c) - bend * (x * c + y * s) ** 2) ** 2) / 0.5) * step(0, 0.5 * L, L - np.abs(x * c + y * s)))
        a[k] = mix(a[k], srgb(190, 186, 174), rng.uniform(0.05, 0.22) * m)
    for _ in range(9):  # dried water and sweat, darker at its rim
        x0, y0, r = rng.integers(60, W - 60), rng.integers(60, H - 60), rng.uniform(24, 70)
        k, m = mark(x0, y0, r * 1.5, lambda x, y: np.exp(-((np.hypot(x, y * 1.2) - r * (0.8 + 0.5 * mid[int(y0) % H, int(x0) % W])) ** 2) / 14.0))
        a[k] = mix(a[k], srgb(96, 82, 66), 0.16 * m * step(0.35, 0.6, small[k]))
    dust = np.exp(-edge / 16.0) * step(0.30, 0.62, mid * 0.6 + small * 0.4)
    a = mix(a, srgb(138, 118, 92), 0.42 * dust)
    a = a * (1 - 0.34 * np.exp(-edge / 3.2))[..., None]
    rough += 0.15 * dust
    # silver tape over the tears, side by side or round a patch, never one across the other: (panel, middle, length, turn)
    wr = noise((256, 2048), (22, 90), 96, 4, 0.6)
    k = slice(1024 + 236, 1024 + 404), slice(1024 + 180, 1024 + 352)  # a patch cut from a blue mat
    a[k] = a[slice(236, 404), slice(180, 352)]
    for n, cx, cy, L, turn in ((1, 300, 430, 236, 82), (1, 326, 418, 206, 83), (3, 180, 800, 190, 96), (4, 250, 300, 260, 3), (6, 180, 320, 186, 90), (6, 352, 322, 178, 91), (6, 266, 236, 196, 1), (6, 262, 404, 190, -1), (7, 160, 200, 150, 92)):
        x0, y0, c, s = (n % 4) * 512 + cx, (n // 4) * 1024 + cy, np.cos(np.radians(turn)), np.sin(np.radians(turn))
        at = int(rng.integers(0, 1500))
        k = (slice(max(int(y0 - L), 0), min(int(y0 + L), H)), slice(max(int(x0 - L), 0), min(int(x0 + L), W)))
        x, y = (xx[k] - x0) * c + (yy[k] - y0) * s, -(xx[k] - x0) * s + (yy[k] - y0) * c
        fold = wr[np.clip(y.astype(int) + 128, 0, 255), (x.astype(int) + at) % 2048]
        m = step(0, 3, L / 2 - np.abs(x) + 6 * (small[k] - 0.5)) * step(0, 2.5, 12.6 - np.abs(y) + 2.4 * (mid[k] - 0.5)) * (col[k] == n % 4) * (row[k] == n // 4)
        gone = step(0.60, 0.66, small[k] * 0.55 + fold * 0.45)
        m = m * (1 - 0.8 * gone)
        rim = np.exp(-np.abs(12.6 - np.abs(y)) / 1.6)
        a[k] = mix(a[k], srgb(150, 150, 146) * (0.62 + 0.62 * fold)[..., None] * (1 - 0.35 * rim)[..., None], 0.94 * m)
        a[k] = mix(a[k], srgb(108, 94, 78), 0.34 * m * step(0.4, 0.7, mid[k]))
        h[k] += m * (0.0006 + 0.0012 * fold)
        rough[k] = rough[k] * (1 - m) + (0.44 + 0.2 * fold) * m
    save_color("mats", a, 89)
    save_normal("mats", normals(h, 1 / px, 1.0), 88, half=True)
    save_orm("mats", 1 - 0.45 * np.exp(-edge / 5.0), clamp(rough), 0.0, half=True)


RED, BLUE, IVORY, OCHRE, DARK, ROSE = srgb(122, 28, 30), srgb(34, 42, 70), srgb(206, 190, 158), srgb(176, 122, 52), srgb(40, 26, 26), srgb(158, 66, 56)


def knots(h, w, seed, field, tall=5, second=BLUE):
    """One carpet in knots: our own pattern of ridges, peaks and steps inside three borders. h: length, w: width, in knots."""
    y, x = np.mgrid[0:h, 0:w]
    c = np.ones((h, w, 3)) * field
    put = lambda m, k: c.__setitem__(m, k)
    X, Y = np.abs(x - (w - 1) / 2), y
    unit = 46
    band = Y // unit
    f = (Y % unit).astype(int)
    saw = np.abs((x + (band % 2) * 23) % 46 - 23)  # a chain of mountains in steps of three knots
    peak = (saw // 3) * 3
    put(f > unit - 4 - peak, second)
    put((f > unit - 10 - peak) & (f <= unit - 7 - peak), IVORY)
    put((f > unit - 16 - peak) & (f <= unit - 13 - peak), OCHRE)
    tree = np.abs((x + (band % 2) * 23 + 23) % 46 - 23)
    put((tree // 2 + np.abs(f - 17) // 2 < 4), ROSE)
    put((tree // 2 + np.abs(f - 17) // 2 < 2), IVORY)
    lens = np.zeros((h, w), bool)
    for k in range(1, h // (unit * 3) + 1):  # large stepped diamonds down the middle
        cy = k * unit * 3 - unit * 1.5
        d = (X // 4) * 4 * 0.9 + (np.abs(Y - cy) // 4) * 4
        put(d < 66, DARK)
        put(d < 61, field * 0.9)
        put(d < 48, IVORY)
        put(d < 43, second)
        put((d < 43) & ((X // 4 + (np.abs(Y - cy) // 4)) % 3 == 0), OCHRE)
        put(d < 20, RED if second is not RED else OCHRE)
        put(d < 8, IVORY)
        lens |= d < 66
    e = np.minimum(np.minimum(x, w - 1 - x), np.minimum(y, h - 1 - y))
    along = np.where(np.minimum(x, w - 1 - x) < np.minimum(y, h - 1 - y), y, x)
    put(e < 34, DARK)
    put((e >= 3) & (e < 31), second if second is not RED else OCHRE)
    wave = np.abs(along % 24 - 12)  # running water
    put((e >= 7) & (e < 27) & (e - 7 < wave * 1.6), IVORY)
    put((e >= 7) & (e < 27) & (e - 11 < wave * 1.6 - 6), RED if second is not RED else DARK)
    put((e >= 31) & (e < 34), OCHRE)
    put(e < 2, field * 0.55)
    return c


def carpets():
    """Three carpets on one picture (2048 x 1024): the dark red one (1.5 x 3 m), the one with blue (1.5 x 3 m), and a narrow runner cut in two."""
    H, W = 1024, 2048
    out, ht = np.zeros((H, W, 3)), np.zeros((H, W), np.float32)
    jobs = [(RED, BLUE, 0, 101), (srgb(96, 22, 26), srgb(150, 54, 40), 512, 102), (srgb(64, 30, 32), RED, 1024, 103), (srgb(132, 40, 32), srgb(24, 50, 62), 1536, 104)]
    for field, second, x0, seed in jobs:
        n = knots(512, 256, seed, field, second=second)
        big = np.repeat(np.repeat(n, 2, 0), 2, 1)
        big = blur(big, 0.55)
        out[:, x0 : x0 + 512] = big
    y, x = np.mgrid[0:H, 0:W]
    pile = 0.5 + 0.5 * np.sin(y * np.pi) * 0.3 + 0.35 * (grain((H, W), 0.8, 105) * 0.25)
    worn = step(0.45, 0.75, noise((H, W), 5, 106, 4) * 0.75 + noise((H, W), 60, 107, 2) * 0.25)
    a = out * (0.74 + 0.34 * pile + 0.20 * (noise((H, W), (70, 9), 108, 2) - 0.5))[..., None]
    a = mix(a, srgb(136, 112, 88), 0.50 * worn)  # the back thread shows where feet go
    a = mix(a, srgb(120, 100, 78), 0.22 * step(0.4, 0.8, noise((H, W), 9, 109, 4)))
    save_color("carpets", a, 88)
    save_normal("carpets", normals(0.0016 * pile + 0.004 * noise((H, W), 14, 110, 3), 1 / 340), 86, half=True)


def props():
    """Small things share one picture: 8 x 8 fields of plain stuff, each 128 pixels. field(n) in things.py finds them."""
    size, f = 1024, 128
    grime, fine = noise(size, 24, 121, 4), noise(size, 160, 122, 2)
    a, rough, metal = np.zeros((size, size, 3)), np.zeros((size, size)), np.zeros((size, size))
    for i, (c, r, m, spread) in enumerate(FIELDS):
        y, x = i // 8 * f, i % 8 * f
        q = (slice(y, y + f), slice(x, x + f))
        a[q] = np.asarray(c) * (1 - spread / 2 + spread * grime[q] + 0.12 * (fine[q] - 0.5))[..., None]
        rough[q], metal[q] = r + 0.18 * (grime[q] - 0.5), m
    save_color("props", a, 90)
    save_orm("props", 1.0, clamp(rough), metal, half=True)


FIELDS = [  # colour, roughness, metal, how uneven
    (srgb(38, 36, 35), 0.86, 0, 0.5), (srgb(62, 58, 54), 0.9, 0, 0.6), (srgb(150, 152, 150), 0.42, 0.9, 0.5), (srgb(112, 92, 76), 0.72, 0.5, 0.8), (srgb(34, 32, 32), 0.55, 0.6, 0.5), (srgb(188, 184, 172), 0.6, 0, 0.3), (srgb(224, 220, 208), 0.5, 0, 0.25), (srgb(176, 98, 54), 0.38, 0.9, 0.5),
    (srgb(30, 32, 40), 0.7, 0, 0.3), (srgb(74, 44, 30), 0.55, 0, 0.4), (srgb(186, 186, 184), 0.65, 0, 0.3), (srgb(36, 58, 98), 0.72, 0, 0.3), (srgb(128, 34, 32), 0.7, 0, 0.3), (srgb(64, 66, 62), 0.75, 0, 0.3), (srgb(120, 104, 84), 0.8, 0, 0.35), (srgb(206, 200, 190), 0.7, 0, 0.3),
    (srgb(226, 128, 42), 0.62, 0, 0.35), (srgb(206, 102, 34), 0.6, 0, 0.4), (srgb(196, 184, 156), 0.95, 0, 0.4), (srgb(228, 218, 196), 0.95, 0, 0.35), (srgb(54, 46, 42), 0.9, 0, 0.4), (srgb(120, 116, 110), 0.7, 0.2, 0.4), (srgb(88, 132, 142), 0.8, 0, 0.25), (srgb(150, 60, 66), 0.8, 0, 0.25),
    (srgb(214, 208, 196), 0.85, 0, 0.2), (srgb(190, 162, 92), 0.85, 0, 0.25), (srgb(92, 110, 84), 0.85, 0, 0.25), (srgb(52, 60, 84), 0.85, 0, 0.25), (srgb(206, 206, 198), 0.32, 0, 0.25), (srgb(26, 28, 32), 0.12, 0, 0.1), (srgb(200, 196, 188), 0.25, 0.8, 0.3), (srgb(150, 30, 26), 0.3, 0, 0.2),
]


PICTURES = [rock, rubble, slabs, earth, plaster, wood, tarp, mats, carpets, props]
if __name__ == "__main__":
    os.makedirs(canvas.OUT, exist_ok=True)
    todo = sys.argv[1:] or [p.__name__ for p in PICTURES]
    for p in PICTURES:
        if p.__name__ in todo:
            p()
