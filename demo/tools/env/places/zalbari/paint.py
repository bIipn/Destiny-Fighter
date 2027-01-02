"""More pictures of the high yard: leaves, windows, the room behind the door, signs, fruit, tape, the worn ring, the mosque's stone, the mountain side.

Same use as textures.py: paint.py [names...]"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import textures  # noqa: E402  sets where pictures go
import numpy as np  # noqa: E402
from canvas import blur, cells, clamp, frame, grain, mix, noise, normals, save_color, save_normal, save_orm, shade, shape, specks, srgb, step, streaks  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402
from textures import EARTH, STONE, lichen, stone_skin  # noqa: E402


# ---------------------------------------------------------------- leaves
class Leaves:
    """A square picture with a see-through ground, drawn four times too big."""

    def __init__(self, size):
        self.n, self.k = size, 3
        self.c = Image.new("RGB", (size * 3, size * 3), (70, 78, 40))
        self.a = Image.new("L", (size * 3, size * 3), 0)
        self.C, self.A = ImageDraw.Draw(self.c), ImageDraw.Draw(self.a)

    def area(self, p, colour):
        q = [(float(x) * self.k, float(y) * self.k) for x, y in p]
        self.C.polygon(q, fill=tuple(int(v) for v in np.clip(colour, 0, 255)))
        self.A.polygon(q, fill=255)

    def line(self, p, w, colour):
        q = [(float(x) * self.k, float(y) * self.k) for x, y in p]
        self.C.line(q, fill=tuple(int(v) for v in np.clip(colour, 0, 255)), width=max(1, int(w * self.k)), joint="curve")
        self.A.line(q, fill=255, width=max(1, int(w * self.k)), joint="curve")

    def leaf(self, x, y, a, L, W, colour, rng, tip=1.5):
        """One leaf from its stalk at (x, y) toward angle a: two halves, one lighter, a pale rib, a little bent."""
        t = np.linspace(0, 1, 9)
        bend = rng.uniform(-0.35, 0.35)
        mid = np.stack([t * L, bend * L * 0.35 * t * t], -1)
        half = W * np.sin(np.pi * t ** (1 / tip)) ** 0.85
        R = np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])
        up, lo = (mid + np.stack([0 * t, half], -1)) @ R + (x, y), (mid - np.stack([0 * t, half], -1)) @ R + (x, y)
        m = mid @ R + (x, y)
        side = 1 if np.cos(a) > 0 else -1
        f = rng.uniform(0.8, 1.15)
        self.area(np.concatenate([up, m[::-1]]), np.array(colour) * f * (0.84 if side > 0 else 1.10))
        self.area(np.concatenate([lo, m[::-1]]), np.array(colour) * f * (1.10 if side > 0 else 0.84))
        self.line(m, 0.7, np.array(colour) * 1.30)

    def done(self):
        c, a = (np.asarray(i.resize((self.n, self.n), Image.LANCZOS), np.float32) for i in (self.c, self.a))
        return np.stack([srgb_(c[..., i]) for i in range(3)], -1), a / 255


def srgb_(v):
    v = v / 255
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def leaves():
    """Four tufts of 512: walnut (0.7 m wide), apricot (0.5 m), thorn and grass of the slopes (0.5 m), poplar (0.5 m)."""
    rng = np.random.default_rng(201)
    parts = []
    w = Leaves(512)  # walnut: long stalks with seven big leaflets
    for k in range(9):
        a0, x, y = rng.uniform(0, 2 * np.pi), 256 + rng.uniform(-60, 60), 256 + rng.uniform(-60, 60)
        L = rng.uniform(130, 205)
        t = np.linspace(0, 1, 7)
        bend = rng.uniform(-0.5, 0.5)
        p = np.stack([x + L * t * np.cos(a0 + bend * t), y + L * t * np.sin(a0 + bend * t)], -1)
        w.line(p, 2.0, (104, 100, 58))
        g = np.array([78, 98, 44]) * rng.uniform(0.72, 1.18) + (rng.uniform(0, 22), rng.uniform(0, 8), 0)
        for i, q in enumerate((0.42, 0.66, 0.88)):
            c = p[int(q * 6)]
            for s in (-1, 1):
                w.leaf(*c, a0 + bend * q + s * 1.05, rng.uniform(52, 78) * (0.75 + 0.35 * q), rng.uniform(13, 18), g, rng, 1.2)
        w.leaf(*p[-1], a0 + bend, rng.uniform(66, 90), 19, g, rng, 1.2)
    parts.append(w.done())
    w = Leaves(512)  # apricot: round leaves on reddish twigs, a few fruits left
    for k in range(13):
        a0, x, y = rng.uniform(0, 2 * np.pi), 256 + rng.uniform(-70, 70), 256 + rng.uniform(-70, 70)
        L = rng.uniform(90, 185)
        p = np.stack([x + L * np.linspace(0, 1, 8) * np.cos(a0), y + L * np.linspace(0, 1, 8) * np.sin(a0) + 16 * np.linspace(0, 1, 8) ** 2], -1)
        w.line(p, 2.4, (110, 74, 52))
        for i in range(2, 8):
            for s in (-1, 1):
                if rng.random() < 0.9:
                    g = np.array([92, 108, 46]) * rng.uniform(0.70, 1.22) + (rng.uniform(0, 34), rng.uniform(0, 14), 0)
                    w.leaf(*p[i], a0 + s * rng.uniform(0.5, 1.3), rng.uniform(30, 46), rng.uniform(13, 18), g, rng, 0.85)
    for k in range(7):
        x, y, r = rng.uniform(120, 390), rng.uniform(140, 400), rng.uniform(13, 17)
        t = np.linspace(0, 2 * np.pi, 20)[:-1]
        for f, c in ((1, (206, 104, 30)), (0.78, (226, 130, 42)), (0.42, (238, 158, 72))):
            w.area(np.stack([x - r * (1 - f) * 0.4 + r * f * np.cos(t), y - r * (1 - f) * 0.5 + r * f * np.sin(t)], -1), c)
    parts.append(w.done())
    w = Leaves(512)  # dry grass and thistle
    for k in range(150):
        x = 256 + rng.normal(0, 62)
        L, a = rng.uniform(170, 440), -np.pi / 2 + rng.normal(0, 0.20) + (x - 256) * 0.0016
        t = np.linspace(0, 1, 10)
        b = rng.uniform(-0.6, 0.6)
        p = np.stack([x + L * t * np.cos(a + b * t * t), 508 + L * t * np.sin(a + b * t * t)], -1)
        c = np.array([168, 148, 92]) * rng.uniform(0.62, 1.16) if rng.random() < 0.72 else np.array([112, 118, 62]) * rng.uniform(0.7, 1.1)
        w.line(p, rng.uniform(1.2, 2.6), c)
        if rng.random() < 0.4:
            for s in np.linspace(0.78, 1.0, 5):
                w.leaf(*p[int(s * 9)], a + b + rng.choice([-0.5, 0.5]), 15, 3.4, c * 1.12, rng)
    parts.append(w.done())
    w = Leaves(512)  # poplar
    for k in range(26):
        x, y = 256 + rng.normal(0, 70), 470 - rng.uniform(0, 260)
        L = rng.uniform(120, 220)
        a0 = -np.pi / 2 + rng.normal(0, 0.45)
        p = np.stack([x + L * np.linspace(0, 1, 9) * np.cos(a0), y + L * np.linspace(0, 1, 9) * np.sin(a0)], -1)
        w.line(p, 1.8, (116, 104, 76))
        for i in range(1, 9):
            for s in (-1, 1):
                g = np.array([88, 106, 50]) * rng.uniform(0.66, 1.24) + (rng.uniform(0, 26), rng.uniform(0, 10), 0)
                w.leaf(*p[i], a0 + s * rng.uniform(0.6, 1.5), rng.uniform(22, 32), rng.uniform(10, 13), g, rng, 0.8)
    parts.append(w.done())
    c = np.concatenate([np.concatenate([parts[0][0], parts[1][0]], 1), np.concatenate([parts[2][0], parts[3][0]], 1)], 0)
    a = np.concatenate([np.concatenate([parts[0][1], parts[1][1]], 1), np.concatenate([parts[2][1], parts[3][1]], 1)], 0)
    for r in (2, 5, 12):  # the colour runs out under the clear part, so that no rim shows
        k = blur(a, r)
        c = np.where((a > 0.5)[..., None], c, mix(c, blur(c * a[..., None], r) / np.maximum(k, 1e-3)[..., None], clamp(k * 6)))
    save_color("leaves", c, alpha=step(0.25, 0.6, a), colours=255)


# ---------------------------------------------------------------- glass
def curtain(h, w, seed, colour, open_=0.3):
    """Thin cloth on both sides of a window, light behind it."""
    x = np.linspace(0, 1, w)[None] * np.ones((h, 1))
    y = np.linspace(0, 1, h)[:, None] * np.ones((1, w))
    fold = 0.72 + 0.28 * np.sin(x * 46 + 1.6 * np.sin(y * 3 + seed) + seed) * np.sin(x * 17 + seed)
    gap = open_ * (0.5 + 0.5 * y) * 0.5
    there = step(-0.01, 0.01, np.abs(x - 0.5) - gap)
    return there, np.asarray(colour) * fold[..., None]


def panes():
    """Windows seen from outside: the upper four with somebody at home, the lower four dark with the sky in them. Each 256 x 256 (0.8 x 1 m)."""
    H, W = 512, 1024
    a = np.zeros((H, W, 3))
    y, x = np.mgrid[0:256, 0:256] / 256.0
    for k in range(4):
        room = mix(srgb(255, 190, 96), srgb(190, 104, 40), step(0.1, 1.0, np.hypot(x - [0.5, 0.35, 0.6, 0.5][k], y - 0.18)))
        room = room * (0.72 + 0.28 * noise(256, 5, 210 + k, 2))[..., None]
        if k == 1:  # a shelf with jugs
            m = frame((256, 256), 20, 150, 240, 156) + sum(frame((256, 256), c - r, 150 - h, c + r, 150, 5) for c, r, h in ((60, 13, 44), (104, 9, 30), (142, 15, 52), (190, 10, 34)))
            room = mix(room, srgb(92, 50, 24), 0.8 * clamp(m))
        if k == 2:  # somebody sits at the table
            m = clamp(np.sqrt(np.maximum(0, 1 - ((x - 0.34) / 0.085) ** 2 - ((y - 0.52) / 0.12) ** 2)) * 6) + clamp(step(0.62, 0.70, y + 0.9 * (x - 0.34) ** 2) * step(0.30, 0.24, np.abs(x - 0.34)))
            room = mix(room, srgb(70, 36, 20), 0.85 * clamp(m))
        there, cloth = curtain(256, 256, k * 2.1, [srgb(255, 214, 150), srgb(232, 176, 120), srgb(255, 222, 170), srgb(222, 120, 80)][k], [0.5, 0.75, 0.8, 0.12][k])
        c = mix(room, cloth * (0.85 - 0.35 * y)[..., None], 0.85 * there)
        a[:256, k * 256 : k * 256 + 256] = c * (1 - 0.35 * noise(256, 30, 215 + k, 3) * 0.5)[..., None]
        there, cloth = curtain(256, 256, k * 1.7 + 1, srgb(150, 140, 122), [0.5, 0.9, 0.3, 0.7][k])
        sky = mix(srgb(78, 92, 112), srgb(22, 24, 28), step(0.0, 0.75, y + 0.25 * np.sin(x * 5 + k)))
        d = mix(sky * 0.55, cloth * 0.32, 0.8 * there)
        a[256:, k * 256 : k * 256 + 256] = d * (0.8 + 0.4 * noise(256, 12, 220 + k, 3))[..., None]
    save_color("panes", a, 90)


def room():
    """Behind the open door of the hall: whitewashed walls with oil paint to shoulder height, a stack of mats, a rope, a bulb. Right: what two of its windows show."""
    H, W = 768, 1024
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    w = int(W * 0.72)
    light = np.exp(-(np.hypot(x - 330, y - 120) / 420) ** 2)
    a = np.ones((H, W, 3)) * srgb(236, 196, 132) * (0.30 + 0.95 * light)[..., None]
    low = step(300, 303, y)
    a = mix(a, srgb(96, 124, 104) * (0.22 + 0.60 * light)[..., None], low)
    a = mix(a, srgb(60, 42, 26) * (0.5 + light)[..., None], step(640, 643, y))
    for i, (c, top) in enumerate(((srgb(52, 84, 130), 560), (srgb(168, 122, 58), 520), (srgb(52, 84, 130), 484), (srgb(150, 48, 40), 452))):  # mats, one on the other
        m = frame((H, W), 410 + 5 * (i % 2), top, 700, top + 40 if i else 640, 6)
        a = mix(a, c * (0.28 + 0.62 * light)[..., None] * (0.8 + 0.3 * noise((H, W), (40, 6), 230 + i, 2))[..., None], m)
    rope = np.exp(-(((x - 236 - 5 * np.sin(y / 120)) / 5.0) ** 2)) * step(0, 4, y) * step(600, 560, y)
    a = mix(a, srgb(168, 132, 82) * (0.5 + 0.6 * light + 0.2 * np.sin(y * 0.55))[..., None], clamp(rope * 1.4))
    for k, (cx, cy, r) in enumerate(((96, 226, 40), (150, 214, 46))):  # jackets on hooks
        m = clamp(1.3 - np.hypot((x - cx) / (r * 0.62), (y - cy - 84) / (r * 2.5)) ** 3)
        a = mix(a, [srgb(44, 50, 70), srgb(92, 36, 32)][k] * (0.3 + 0.7 * light)[..., None], clamp(m * 2))
    bulb = np.exp(-(np.hypot(x - 330, y - 92) / 15) ** 2)
    a = a + srgb(255, 236, 190) * (bulb * 2.6)[..., None] + srgb(255, 190, 110) * (np.exp(-np.hypot(x - 330, y - 92) / 50) * 0.45)[..., None]
    a[:, w:] = 0
    for k, (y0, y1) in enumerate(((0, 384), (384, 768))):
        q = (slice(y0, y1), slice(w, W))
        yy, xx = np.mgrid[0:384, 0 : W - w] / np.array([384.0, W - w])[:, None, None]
        g = mix(srgb(255, 206, 128), srgb(176, 104, 46), step(0.0, 1.0, np.hypot(xx - 0.4 - 0.3 * k, yy - 0.1)))
        if k:  # the head of a man who watches from inside
            m = clamp(5 * (1 - np.hypot((xx - 0.62) / 0.12, (yy - 0.60) / 0.13))) + step(0.70, 0.76, yy + 0.8 * (xx - 0.62) ** 2) * step(0.36, 0.30, np.abs(xx - 0.62))
            g = mix(g, srgb(58, 32, 20), 0.9 * clamp(m))
        smear = noise((384, W - w), 9, 240 + k, 4)
        a[q] = g * (0.62 + 0.5 * smear)[..., None]
    save_color("room", a, 88)


# ---------------------------------------------------------------- words by hand
STROKES = {  # each letter in a box 1 wide and 1.4 high, y down: lines a brush would make
    "З": [[(0.10, 0.20), (0.32, 0.03), (0.66, 0.05), (0.82, 0.24), (0.76, 0.48), (0.48, 0.64)], [(0.48, 0.64), (0.80, 0.78), (0.90, 1.04), (0.72, 1.32), (0.36, 1.38), (0.08, 1.20)]],
    "А": [[(0.04, 1.40), (0.48, 0.0), (0.96, 1.40)], [(0.20, 0.92), (0.80, 0.90)]],
    "Л": [[(0.0, 1.36), (0.14, 1.30), (0.26, 0.90), (0.36, 0.04)], [(0.34, 0.04), (0.92, 0.02), (0.94, 1.40)]],
    "В": [[(0.12, 0.0), (0.12, 1.40)], [(0.12, 0.04), (0.60, 0.04), (0.80, 0.22), (0.76, 0.50), (0.52, 0.64), (0.14, 0.66)], [(0.52, 0.64), (0.86, 0.80), (0.92, 1.08), (0.70, 1.34), (0.12, 1.38)]],
    "О": [[(0.50, 0.02), (0.20, 0.16), (0.06, 0.60), (0.14, 1.12), (0.48, 1.39), (0.82, 1.18), (0.95, 0.68), (0.84, 0.20), (0.48, 0.02)]],
    "Д": [[(0.22, 1.16), (0.34, 0.80), (0.42, 0.02), (0.84, 0.02), (0.86, 1.16)], [(0.0, 1.17), (1.06, 1.15)], [(0.03, 1.15), (0.02, 1.44)], [(1.03, 1.14), (1.04, 1.44)]],
}


def brush(size, word, x, y, high, seed, thick=0.17):
    """A word painted by hand with a flat brush: mask, 0 to 1. x, y: upper left corner; high: height of a letter in dots."""
    h, w = size
    rng = np.random.default_rng(seed)
    im = Image.new("L", (w * 3, h * 3), 0)
    d = ImageDraw.Draw(im)
    k = high / 1.4
    for c in word:
        tilt, dy = rng.uniform(-0.03, 0.03), rng.uniform(-0.03, 0.03)
        for line in STROKES[c]:
            p = np.array(line)
            t = np.linspace(0, len(p) - 1, 14 * (len(p) - 1))
            q = np.stack([np.interp(t, np.arange(len(p)), p[:, i]) for i in (0, 1)], -1)
            for _ in range(6):  # round the corners a little
                q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4
            for i, (a, b) in enumerate(q):
                r = k * thick * (0.5 + 0.06 * np.sin(i * 0.7 + seed)) * 3
                cx, cy = (x + (a + tilt * (0.7 - b)) * k) * 3, (y + (b + dy) * k) * 3
                d.ellipse((cx - r, cy - r * 0.9, cx + r, cy + r * 0.9), fill=255)
        x += k * rng.uniform(1.24, 1.32)
    m = np.asarray(im.resize((w, h), Image.BOX), np.float32) / 255
    return m


def signs():
    """The board over the door (ЗАЛ), and the tin plate on the spring (ВОДА)."""
    H, W = 512, 1024
    rng = np.random.default_rng(250)
    a = np.zeros((H, W, 3))
    fib = noise((H, W), (190, 4), 251, 3, 0.7)
    a[:196, :512] = (srgb(66, 92, 84) * (0.78 + 0.5 * fib)[..., None])[:196, :512]  # green oil paint on a board
    m = brush((H, W), "ЗАЛ", 118, 40, 112, 252)
    worn = step(0.36, 0.56, noise((H, W), 60, 253, 3) * 0.5 + fib * 0.5)
    chips = step(0.64, 0.70, noise((H, W), (70, 24), 254, 4))
    a = mix(a, srgb(226, 214, 180) * (0.86 + 0.2 * fib)[..., None], 0.94 * m * (0.45 + 0.55 * worn))
    line = frame((H, W), 16, 14, 496, 182, 4, 5)
    a = mix(a, srgb(208, 190, 142), 0.75 * line * worn)
    a[:196, :512] = mix(a, srgb(118, 104, 86) * (0.7 + 0.5 * fib)[..., None], 0.95 * chips)[:196, :512]
    a[256:, :512] = (srgb(70, 112, 142) * (0.82 + 0.3 * noise((H, W), 20, 255, 3))[..., None])[256:, :512]  # a blue enamel plate
    m = brush((H, W), "ВОДА", 74, 300, 118, 256, 0.15)
    a = mix(a, srgb(232, 228, 214), 0.95 * m)
    rust = np.zeros((H, W), np.float32)
    for x, y in ((20, 276), (492, 276), (20, 492), (492, 492), (150, 500), (380, 262)):
        rust = np.maximum(rust, np.exp(-(np.hypot(np.mgrid[0:H, 0:W][1] - x, (np.mgrid[0:H, 0:W][0] - y - 6) * 0.7) / rng.uniform(14, 30)) ** 2))
    a[256:, :512] = mix(a, srgb(110, 62, 38), 0.9 * step(0.35, 0.7, rust + 0.4 * noise((H, W), 40, 257, 3) - 0.1))[256:, :512]
    a[:, 512:] = srgb(120, 110, 96)
    save_color("signs", a[:, :512], 90)


# ---------------------------------------------------------------- fruit, tape, ring
def fruit():
    """Halved apricots laid out to dry, cut side up, 1.2 x 1.2 m."""
    size = 512
    a = np.ones((size, size, 3)) * srgb(120, 104, 82) * (0.7 + 0.4 * noise(size, (3, 60), 261, 3))[..., None]
    h = np.zeros((size, size), np.float32)
    rng = np.random.default_rng(262)
    yy, xx = np.mgrid[0:size, 0:size]
    step_ = size / 25
    gap, dry = noise(size, 4, 263, 3), noise(size, 3, 264, 3)  # trays are never full everywhere, and one side dries first
    for i in range(25):
        for j in range(25):
            q = int((j + 0.5) * step_) % size, int((i + 0.5) * step_) % size
            if rng.random() < 0.04 + 0.75 * step(0.55, 0.72, gap[q]):
                continue
            x, y, r = (i + 0.5 + 0.5 * (j % 2) + rng.uniform(-0.24, 0.24)) * step_, (j + 0.5 + rng.uniform(-0.24, 0.24)) * step_, step_ * rng.uniform(0.36, 0.52)
            dx, dy = (xx - x + size / 2) % size - size / 2, (yy - y + size / 2) % size - size / 2
            near = (np.abs(dx) < r * 1.3) & (np.abs(dy) < r * 1.3)
            d = np.hypot(dx[near] / r, dy[near] / (r * rng.uniform(0.88, 1.05)))
            ripe = np.clip(0.55 * rng.random() + 0.9 * step(0.3, 0.75, dry[q]) - 0.1, 0, 1)
            c = mix(srgb(214, 132, 58), srgb(132, 58, 26), ripe) * rng.uniform(0.80, 1.12)
            col = c * (1.02 - 0.55 * np.exp(-((d / 0.38) ** 2)) + 0.28 * np.exp(-(((d - 0.82) / 0.14) ** 2)))[:, None]
            m = clamp((1 - d) * r)
            a[near] = a[near] * (1 - 0.5 * clamp(1.35 - d) * (1 - m))[:, None]
            a[near] = a[near] * (1 - m[:, None]) + col * m[:, None]
            h[near] = np.maximum(h[near], m * (0.010 + 0.010 * np.sqrt(np.maximum(0, 1 - ((d - 0.75) / 0.35) ** 2))))
    save_color("fruit", a, 90)
    save_normal("fruit", normals(h, 1.2 / size), 88, half=True)


def tape():
    """Silver cloth tape, 5 cm x 2 m: dull where it has been walked on, torn at its rims."""
    H, W = 1024, 64
    wr = noise((H, W), (90, 3), 271, 4, 0.6)
    a = np.ones((H, W, 3)) * srgb(166, 166, 162) * (0.70 + 0.42 * wr)[..., None]
    dirt = step(0.42, 0.72, noise((H, W), (26, 2), 272, 4))
    a = mix(a, srgb(104, 92, 76), 0.55 * dirt)
    x = np.arange(W)[None] + 0.5
    rag = 3.5 * noise((H, 1), (60, 1), 273, 3) + 1.0
    alpha = clamp(np.minimum(x, W - x) - rag * 1.1)
    hole = step(0.70, 0.74, noise((H, W), (50, 3), 274, 3))
    save_color("tape", a, alpha=clamp(alpha - hole), colours=128)


def ring():
    """White paint on leather, nearly gone: one sixth of the ring, 3.8 m x 7 cm."""
    H, W = 32, 1760
    x = np.arange(W)[None] * np.ones((H, 1))
    y = np.abs(np.arange(H)[:, None] + 0.5 - H / 2) * np.ones((1, W))
    wear = noise((H, W), (1.2, 22), 281, 3, 0.6) * 0.60 + noise((H, W), (8, 380), 282, 3, 0.7) * 0.55
    there = step(0.50, 0.56, wear + 0.10 * (1 - y / (H / 2)))
    there *= clamp(H / 2 - 1.5 - y + 2.5 * (noise((H, W), (1.2, 160), 283, 2) - 0.5) * 2)
    a = np.ones((H, W, 3)) * srgb(206, 200, 184) * (0.78 + 0.3 * noise((H, W), (4, 200), 284, 3))[..., None]
    save_color("ring", a, alpha=there, colours=128)


# ---------------------------------------------------------------- the mosque's stone, and the mountain
def ashlar():
    """Squared stone in even rows, laid by people who took their time. 4 x 4 m."""
    size, px = 1024, 256
    rng = np.random.default_rng(291)
    h = np.zeros((size, size), np.float32)
    a = np.zeros((size, size, 3))
    y = 0
    rows = rng.uniform(0.26, 0.36, 13)
    rows = np.round(np.cumsum(rows) / rows.sum() * size).astype(int)
    skin, light = stone_skin(size, px, 292)
    for r1 in rows:
        cuts = rng.uniform(0.35, 0.72, 8)
        cuts = np.round(np.cumsum(cuts) / cuts.sum() * size).astype(int)
        s, x = rng.integers(0, size), 0
        for c in cuts:
            col = np.array(STONE)[rng.choice([0, 1, 3, 7])] * rng.uniform(0.92, 1.12)
            yy, xx = np.mgrid[y:r1, x:c]
            d = np.minimum(np.minimum(yy - y, r1 - 1 - yy), np.minimum(xx - x, c - 1 - xx))
            q = np.ix_(np.arange(y, r1), (np.arange(x, c) + s) % size)
            h[q] = 0.014 * step(0, 3.5, d) + rng.uniform(-0.002, 0.002)
            a[q] = mix(EARTH * 0.55, col, step(0.3, 2.5, d))
            x = c
        y = r1
    a = a * (0.55 + 0.45 * light)[..., None]
    k, c = lichen(size, px, 293, 0.1)
    a = mix(a, c * light[..., None], 0.35 * k)
    h = h + skin * 0.35
    save_color("ashlar", a * (0.5 + 0.5 * shade(h, 1 / px))[..., None], 86)
    save_normal("ashlar", normals(h, 1 / px), 88, half=True)


def slope():
    """Dry mountain pasture, 16 x 16 m: tussocks, the narrow ledges that sheep tread along the hill, bare earth, pale stones."""
    size, px = 1024, 64
    big, mid, fine = noise(size, 5, 301, 4, 0.55), noise(size, 26, 302, 3), noise(size, 210, 303, 2)
    clump, own = cells(size, 2600, 304)  # the tussocks
    tone = np.random.default_rng(305).uniform(0, 1, 2600)[own]
    a = mix(srgb(140, 128, 82), srgb(106, 112, 66), step(0.25, 0.75, big * 0.75 + tone * 0.25))
    a = mix(a, srgb(164, 148, 96), 0.55 * step(0.45, 0.9, tone * 0.6 + mid * 0.5))
    a = a * (0.56 + 0.30 * step(0.0, 6.0, clump) + 0.30 * fine)[..., None]
    y = np.arange(size)[:, None] + 26 * (noise(size, 3, 306, 2) - 0.5) + 10 * (noise(size, 11, 307, 2) - 0.5)
    ledge = np.exp(-((((y / 86.0) % 1) - 0.5) / 0.085) ** 2) * step(0.38, 0.60, noise((size, size), (12, 5), 308, 3))  # 12 in 16 m would be a pattern: they break off and begin again
    bare = np.maximum(ledge * 0.85, step(0.66, 0.80, noise(size, 9, 309, 4, 0.6)))
    bare = clamp(bare - 0.35 * tone * (1 - bare))
    a = mix(a, srgb(150, 130, 102) * (0.66 + 0.5 * mid + 0.2 * fine)[..., None], 0.85 * bare)
    big_, small = specks(size, 0.0009, 2.6, 310), specks(size, 0.0035, 1.1, 311)
    lit = clamp(big_ - 0.55 * np.roll(big_, (2, 1), (0, 1)))
    a = mix(a, srgb(182, 174, 156) * (0.8 + 0.3 * fine)[..., None], np.maximum(lit, 0.6 * small))
    a = a * (1 - 0.5 * clamp(np.roll(big_, (3, 2), (0, 1)) - big_))[..., None]
    h = 0.05 * step(0.0, 6.0, clump) * (1 - bare) + 0.10 * big + 0.03 * fine + 0.10 * big_ - 0.05 * ledge
    save_color("slope", a, 88)
    save_normal("slope", normals(h, 1 / px, 0.7), 86, half=True)


def hay():
    """Dry hay, hanging down. 2.4 x 2.4 m."""
    size = 512
    long = streaks(size, 2600, 46, 0.8, 321, 90, 24)
    fine = streaks(size, 5200, 18, 0.5, 322, 90, 50)
    a = mix(srgb(122, 104, 62), srgb(196, 172, 108), clamp(0.55 * long + 0.45 * fine)) * (0.66 + 0.5 * noise(size, (3, 14), 323, 3))[..., None]
    save_color("hay", a, 86)
    save_normal("hay", normals(0.03 * long + 0.012 * fine, 2.4 / size), 86, half=True)


PICTURES = [leaves, panes, room, signs, fruit, tape, ring, ashlar, slope, hay]
if __name__ == "__main__":
    todo = sys.argv[1:] or [p.__name__ for p in PICTURES]
    for p in PICTURES:
        if p.__name__ in todo:
            p()
