"""Everything that shines by itself: lamps and flames, the inside of the church, rooms behind windows, the mouths of the kilns. One picture, see atlas.py."""

import numpy as np

from atlas import LIT_PX
from tex.canvas import *


class View:
    """A small painting in linear light: flat shapes first, then the light on top."""

    def __init__(self, w, h, color=(0, 0, 0)):
        self.w, self.h = w, h
        self.a = np.ones((h, w, 3), np.float32) * np.asarray(color, np.float32)
        self.y, self.x = np.mgrid[0:h, 0:w] + 0.5

    def poly(self, points, color, soft=0.0, much=1.0):
        m = shape((self.h, self.w), points)
        m = blur(m, soft) if soft else m
        self.a = mix(self.a, np.asarray(color, np.float32), (m * much)[..., None])
        return self

    def box(self, x, y, w, h, color, soft=0.0, much=1.0):
        return self.poly([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], color, soft, much)

    def oval(self, x, y, rx, ry, color, much=1.0, turn=0.0):
        t = np.linspace(0, 2 * np.pi, 40)
        c, s = np.cos(turn), np.sin(turn)
        return self.poly(np.stack([x + rx * np.cos(t) * c - ry * np.sin(t) * s, y + rx * np.cos(t) * s + ry * np.sin(t) * c], -1), color, 0, much)

    def words(self, words, font, px, x, y, color, much=1.0, **options):
        self.a = mix(self.a, np.asarray(color, np.float32), (text((self.h, self.w), words, font, px, x, y, **options) * much)[..., None])
        return self

    def glow(self, x, y, r, color, k=1.0):
        d = (self.x - x) ** 2 + (self.y - y) ** 2
        self.a += (k * np.exp(-d / (2 * r * r)))[..., None] * np.asarray(color, np.float32)
        return self

    def times(self, m):
        self.a = self.a * (m[..., None] if np.ndim(m) == 2 else m)
        return self

    def cloudy(self, cells_, amount, seed):
        return self.times(1 + (noise((self.h, self.w), cells_, seed, 4) - 0.5) * 2 * amount)


FLAME, CANDLE = (1.0, 0.62, 0.22), (1.0, 0.56, 0.20)


def altar(w, h):
    """The far wall of the church: white and gold, flowers, candles in rows, a plain wooden cross."""
    v = View(w, h, (0.50, 0.33, 0.17))
    v.poly([(0, 0), (w, 0), (w, h * 0.16)] + [(w / 2 + w / 2 * np.cos(t), h * 0.16 + h * 0.10 - h * 0.10 * np.sin(t)) for t in np.linspace(0, np.pi, 20)] + [(0, h * 0.16)], (0.16, 0.10, 0.055), 3)
    for x in (70, w - 70):  # side niches with flowers only
        v.poly([(x - 34, h - 40), (x - 34, 190)] + [(x + 34 * np.cos(t), 190 - 34 * np.sin(t)) for t in np.linspace(np.pi, 0, 14)] + [(x + 34, h - 40)], (0.20, 0.15, 0.12), 1)
    arch_ = [(w / 2 - 92, h - 60), (w / 2 - 92, 170)] + [(w / 2 + 92 * np.cos(t), 170 - 92 * np.sin(t)) for t in np.linspace(np.pi, 0, 26)] + [(w / 2 + 92, h - 60)]
    v.poly([(w / 2 + (x - w / 2) * 1.16, 170 + (y - 170) * 1.13) for x, y in arch_], (0.74, 0.47, 0.15), 1)  # a gilded frame
    v.poly(arch_, (0.36, 0.12, 0.055), 1).glow(w / 2, 190, 62, (1.0, 0.62, 0.26), 0.55)  # an ox-blood niche, the light of the candles on it
    for x in (w / 2 - 128, w / 2 + 128):
        v.box(x - 11, 120, 22, h - 190, (0.72, 0.52, 0.28), 1).box(x - 16, 112, 32, 10, (0.80, 0.56, 0.22)).box(x - 16, h - 76, 32, 12, (0.80, 0.56, 0.22))
    v.box(w / 2 - 6, 118, 12, 196, (0.17, 0.085, 0.04)).box(w / 2 - 44, 168, 88, 12, (0.17, 0.085, 0.04))
    v.box(w / 2 - 110, h - 104, 220, 62, (0.86, 0.78, 0.66), 1).box(w / 2 - 110, h - 108, 220, 7, (0.95, 0.88, 0.76))
    for i in range(17):
        v.box(w / 2 - 108 + i * 13.4, h - 62, 1.5, 20, (0.60, 0.50, 0.40), 0, 0.6)
    rng = np.random.default_rng(5)
    for cx, cy, n in ((w / 2 - 92, h - 124, 46), (w / 2 + 92, h - 124, 46), (70, h - 66, 60), (w - 70, h - 66, 60), (w / 2, h - 118, 30)):
        for _ in range(n):  # flowers: white, magenta, yellow
            x, y = cx + rng.normal(0, 17), cy - abs(rng.normal(0, 17))
            v.oval(x, y, rng.uniform(2.5, 5), rng.uniform(2.5, 4.5), [(0.95, 0.88, 0.78), (0.75, 0.07, 0.22), (0.98, 0.60, 0.07), (0.10, 0.17, 0.05), (0.92, 0.80, 0.70)][rng.integers(5)], 0.9)
    v.cloudy(6, 0.18, 7)
    y = v.y / h
    v.times((0.30 + 1.15 * np.exp(-(((y - 0.74) / 0.30) ** 2))) * (0.62 + 0.5 * np.exp(-(((v.x / w - 0.5) / 0.33) ** 2))))
    for row, yy in enumerate((h - 112, h - 126, h - 140)):
        for i in range(13 - 2 * row):
            x = w / 2 + (i - (12 - 2 * row) / 2) * 15.5
            if abs(x - w / 2) > 13:
                v.box(x - 1.6, yy - 15, 3.2, 15, (0.95, 0.78, 0.55)).glow(x, yy - 19, 2.2, FLAME, 2.2).glow(x, yy - 18, 11, CANDLE, 0.16)
    for x in (118, w - 118):
        for i in range(8):
            q = x + (i - 3.5) * 7
            v.glow(q, h - 88 - 5 * (i % 3), 1.8, FLAME, 2.0).glow(q, h - 88, 12, CANDLE, 0.13)
    for i in range(11):  # those who came in to sit for a while
        x, s = 22 + i * 46 + rng.uniform(-9, 9), rng.uniform(0.85, 1.1)
        v.oval(x, h - 26, 11 * s, 14 * s, (0.018, 0.011, 0.008), 0.97).oval(x, h + 10, 23 * s, 28 * s, (0.022, 0.013, 0.010), 0.97)
    return v.a


def clock(w, h):
    v = View(w, h, (0.86, 0.72, 0.50))
    c = w / 2
    v.cloudy(5, 0.07, 11).times(1.06 - 0.32 * ((v.x - c) ** 2 + (v.y - c) ** 2) / c**2)
    ink = (0.02, 0.016, 0.013)
    for i, n in enumerate("XII I II III IIII V VI VII VIII IX X XI".split()):
        a = np.radians(i * 30)
        v.words(n, "slab", 21, c + 92 * np.sin(a), c - 92 * np.cos(a), ink, turn=-i * 30)
    for i in range(60):
        a = np.radians(i * 6)
        r0 = 111 if i % 5 else 108
        v.poly([(c + r * np.sin(a + d), c - r * np.cos(a + d)) for r, d in ((r0, -0.008), (117, -0.008), (117, 0.008), (r0, 0.008))], ink)
    for a, long, wide in ((np.radians(9 * 30 + 3.5), 54, 6), (np.radians(7 * 6), 84, 4.4)):  # seven past nine
        f, s = np.array([np.sin(a), -np.cos(a)]), np.array([np.cos(a), np.sin(a)])
        v.poly([tuple(c + f * q * long + s * e * wide) for q, e in ((-0.2, 0.7), (0.62, 1.0), (1, 0.05), (0.62, -1.0), (-0.2, -0.7))], ink)
    return v.oval(c, c, 7, 7, ink).a


def glass(w, h):
    """A round window: eight petals, no picture."""
    v = View(w, h, (0.30, 0.16, 0.05))
    c = w / 2
    tones = [(0.85, 0.42, 0.06), (0.62, 0.08, 0.04), (0.06, 0.20, 0.42), (0.70, 0.56, 0.30)]
    for k in range(8):
        a = np.radians(k * 45)
        for r0, r1, turn, t in ((24, 78, 0, k % 2), (66, 122, 22.5, 2 + k % 2)):
            b = a + np.radians(turn)
            at = np.array([np.sin(b), -np.cos(b)])
            side = np.array([at[1], -at[0]])
            v.poly([tuple(c + at * lerp_(r0, r1, q) + side * e * 30 * np.sin(np.pi * (0.12 + 0.76 * q))) for q, e in [(q, 1) for q in np.linspace(0, 1, 9)] + [(q, -1) for q in np.linspace(1, 0, 9)]], tones[t])
    v.oval(c, c, 18, 18, (0.95, 0.66, 0.20))
    return v.cloudy(14, 0.25, 13).times(1.15 - 0.55 * (v.y / h)).a


def lerp_(a, b, t):
    return a + (b - a) * t


def window(w, h, kind):
    """A room with somebody at home, behind a window of two wings with six panes."""
    rng = np.random.default_rng(30 + kind)
    wall = [(0.62, 0.40, 0.20), (0.55, 0.42, 0.26), (0.40, 0.44, 0.30), (0.16, 0.20, 0.30)][kind]
    v = View(w, h, wall)
    lamp = (0.95, 0.66, 0.36) if kind < 3 else (0.35, 0.50, 0.95)
    if kind == 0:
        v.box(14, 92, 36, 30, (0.22, 0.10, 0.06)).box(18, 96, 28, 22, (0.50, 0.42, 0.28)).box(66, 128, 62, 6, (0.16, 0.09, 0.05))
        for i in range(5):
            v.box(70 + i * 11, 128 - 20 - 3 * (i % 2), 8, 20 + 3 * (i % 2), [(0.5, 0.1, 0.06), (0.1, 0.2, 0.3), (0.7, 0.5, 0.2), (0.2, 0.3, 0.12), (0.6, 0.55, 0.45)][i])
    if kind == 1:  # somebody at the window
        v.oval(70, 92, 15, 19, (0.05, 0.028, 0.018)).poly([(40, h), (44, 138), (58, 120), (82, 120), (98, 138), (104, h)], (0.07, 0.035, 0.025), 1.5)
    if kind == 2:
        v.box(0, 150, w, 74, (0.20, 0.13, 0.08)).box(58, 118, 40, 34, (0.10, 0.07, 0.05)).oval(78, 104, 12, 13, (0.52, 0.16, 0.07))
    v.glow(w * 0.55, 22, 30, lamp, 0.55).times((1.0, 0.84, 0.64)).times(0.30 + 0.85 * np.exp(-(((v.y - 50) / 90) ** 2 + ((v.x - w * 0.55) / 70) ** 2)))
    for s, edge in ((0, 34 if kind != 2 else 20), (1, 26 if kind != 1 else 16)):  # curtains
        folds = 0.72 + 0.28 * np.sin(v.x * (0.62 + 0.1 * kind) + 1.3 * np.sin(v.y * 0.02))
        m = blur((v.x < edge + 5 * np.sin(v.y / 30)) * 1.0 if s == 0 else (v.x > w - edge - 5 * np.sin(v.y / 34)) * 1.0, 0.8)
        cloth = np.array([(0.74, 0.52, 0.34), (0.70, 0.60, 0.44), (0.60, 0.22, 0.14), (0.30, 0.34, 0.44)][kind]) * 0.8
        v.a = mix(v.a, cloth * folds[..., None], m * 0.9)
    frame_ = (0.035, 0.022, 0.014)
    for x in (0, w / 2 - 4, w - 6):
        v.box(x, 0, 8 if x else 6, h, frame_)
    for y in (0, h * 0.34, h * 0.67, h - 6):
        v.box(0, y, w, 5, frame_)
    return v.cloudy(5, 0.12, 40 + kind).a


def shelves(v, x0, x1, ys, item, rng, wood_=(0.16, 0.09, 0.045)):
    for y in ys:
        x = x0 + 3
        while x < x1 - 4:
            x += item(v, x, y, rng)
        v.box(x0, y, x1 - x0, 4, wood_).box(x0, y + 4, x1 - x0, 5, (0.03, 0.02, 0.014), 1.5, 0.7)


def shop(w, h, kind):
    """What you see through a shop door at night: bread, tins and bottles, clay jars, a barber's mirror."""
    rng = np.random.default_rng(60 + kind)
    wall = [(0.60, 0.46, 0.27), (0.36, 0.50, 0.40), (0.62, 0.34, 0.20), (0.46, 0.56, 0.58)][kind]
    v = View(w, h, wall)

    def bread(v, x, y, rng):
        r = rng.uniform(6.5, 9)
        c = [(0.62, 0.30, 0.09), (0.72, 0.42, 0.16), (0.80, 0.55, 0.30), (0.74, 0.28, 0.26), (0.52, 0.22, 0.07)][rng.integers(5)]
        v.oval(x + r, y - r * 0.62, r, r * 0.72, c).oval(x + r * 0.8, y - r * 0.9, r * 0.5, r * 0.28, np.array(c) * 1.35, 0.6)
        return 2 * r + 1

    def tin(v, x, y, rng):
        bw, bh = rng.uniform(7, 14), rng.uniform(16, 31)
        c = np.array([(0.66, 0.06, 0.04), (0.06, 0.22, 0.44), (0.82, 0.55, 0.06), (0.08, 0.32, 0.13), (0.80, 0.74, 0.62), (0.75, 0.25, 0.05), (0.30, 0.06, 0.22)][rng.integers(7)])
        for k in range(rng.integers(1, 5)):  # a row of the same
            if x + bw > w - 10:
                break
            v.box(x, y - bh, bw, bh, c).box(x + bw * 0.16, y - bh * 0.72, bw * 0.68, bh * 0.34, mix(c, 0.85, 0.72)).box(x, y - bh, bw * 0.22, bh, c * 1.5, 0, 0.35)
            x += bw + 1
        return bw * (k + 1) + 4

    def jar(v, x, y, rng):
        r = rng.uniform(8, 13)
        c = np.array([(0.46, 0.17, 0.07), (0.54, 0.23, 0.10), (0.38, 0.13, 0.06)][rng.integers(3)])
        if rng.random() < 0.25:  # a pig to put coins in
            v.oval(x + r, y - r * 0.72, r * 1.05, r * 0.62, c).oval(x + r * 1.95, y - r * 0.9, r * 0.45, r * 0.42, c).box(x + r * 0.4, y - r * 0.3, 3, r * 0.3, c * 0.7).box(x + r * 1.4, y - r * 0.3, 3, r * 0.3, c * 0.7)
            return 2.5 * r + 3
        v.oval(x + r, y - r * 0.85, r, r * 0.88, c).box(x + r * 0.62, y - r * 2.0, r * 0.76, r * 0.6, c * 0.9).box(x + r * 0.5, y - r * 2.08, r, 3, c * 1.3).oval(x + r * 0.68, y - r, r * 0.3, r * 0.42, c * 1.8, 0.5)
        return 2 * r + 2

    if kind < 3:
        shelves(v, 8, w - 8, {0: (62, 92, 122), 1: (46, 82, 118, 150), 2: (54, 92, 130)}[kind], (bread, tin, jar)[kind], rng)
        v.box(0, 152, w, 48, [(0.20, 0.11, 0.06), (0.10, 0.20, 0.17), (0.17, 0.09, 0.05)][kind]).box(0, 148, w, 7, [(0.34, 0.20, 0.10), (0.42, 0.44, 0.40), (0.30, 0.17, 0.09)][kind])
        shelves(v, 20, w - 60, (149,), (bread, tin, jar)[kind], rng)  # whoever keeps the shop is real and stands in front
    else:
        v.box(40, 40, 76, 78, (0.20, 0.11, 0.05)).box(46, 46, 64, 66, (0.34, 0.42, 0.45)).box(146, 40, 76, 78, (0.20, 0.11, 0.05)).box(152, 46, 64, 66, (0.34, 0.42, 0.45))
        for x in (78, 184):
            v.box(x - 20, 150, 40, 18, (0.30, 0.045, 0.035), 1).box(x - 18, 104, 36, 48, (0.34, 0.05, 0.04), 2).box(x - 3, 168, 6, 32, (0.5, 0.5, 0.5))
        v.box(20, 122, 216, 6, (0.50, 0.44, 0.36))
    v.cloudy(9, 0.16, 80 + kind).times((1.0, 0.86, 0.66)).times(0.16 + 0.84 * np.exp(-(((v.y - 70) / 72) ** 2)) * np.exp(-(((v.x - w / 2) / 92) ** 2)))  # one bulb: bright in the middle, brown in the corners
    v.glow(w / 2, 10, 6, (1.0, 0.80, 0.50), 2.4).glow(w / 2, 14, 30, (1.0, 0.70, 0.36), 0.22)
    return v.a


def fire(w, h):
    """The mouth of a kiln."""
    v = View(w, h, (0.02, 0.006, 0.002))
    n_ = noise((h, w), (9, 7), 91, 4)
    d = np.hypot((v.x - w / 2) / (w * 0.42), (v.y - h * 0.62) / (h * 0.52))
    heat = clamp(1.25 - d + (n_ - 0.5) * 0.9)
    return np.stack([heat * 1.0, heat**2 * 0.55, heat**4 * 0.20], -1) + v.a


def ember(w, h):
    """Light between the bricks of a stack that is burning."""
    v = View(w, h, (0.004, 0.0015, 0.0005))
    rng = np.random.default_rng(93)
    for _ in range(70):
        x, y = rng.uniform(4, w - 4), rng.uniform(4, h - 4)
        v.box(x, y, rng.uniform(4, 15), 2.2, np.array([1.0, 0.30, 0.05]) * rng.uniform(0.2, 1.0) * (0.3 + 0.9 * y / h))
    return v.a


def star(w, h):
    """A paper lantern in the shape of a star, lit from inside: the light shows its ribs."""
    v = View(w, h, (0.9, 0.5, 0.16))
    c = w / 2
    a, r = np.arctan2(v.y - c, v.x - c), np.hypot(v.y - c, v.x - c) / c
    tones = np.array([(0.95, 0.16, 0.10), (0.98, 0.62, 0.10), (0.90, 0.10, 0.34), (0.98, 0.80, 0.40)])
    k = ((a + np.pi) / (2 * np.pi) * 16).astype(int) % 4
    v.a = (tones[k] * (1.25 - 0.95 * clamp(r))[..., None]).astype(np.float32)
    rib = np.abs(((a + np.pi) / (2 * np.pi) * 16) % 1 - 0.5) > 0.47
    return v.times(1 - 0.5 * rib).cloudy(12, 0.18, 95).a


def lamp(w, h):
    """A halogen work lamp: the white rod, and its reflector."""
    v = View(w, h, (0.30, 0.20, 0.10)).cloudy(6, 0.3, 97)
    v.a += np.exp(-(((v.y - h / 2) / (h * 0.30)) ** 2))[..., None] * np.array([0.55, 0.42, 0.26], np.float32)
    return v.box(w * 0.14, h * 0.42, w * 0.72, h * 0.16, (1.0, 0.92, 0.76), 1).a


def comet(w, h):
    """What a burning wheel leaves behind in the air, from the mouth of the rocket to the last ember."""
    v = View(w, h)
    k = clamp(1 - v.x / w) * (0.75 + 0.5 * noise((h, w), (3, 30), 98, 3))
    return np.stack([clamp(k * 1.6), clamp(k**1.7 * 1.25), clamp(k**3.6)], -1).astype(np.float32)


def screen(w, h):
    return View(w, h, (0.5, 0.5, 0.48)).a


def lit():
    size = 1024
    out = np.zeros((size, size, 3), np.float32)
    flat = dict(bulb=(1.0, 0.70, 0.38), tube=(0.82, 0.95, 1.0), town=(1.0, 0.66, 0.34), red=(1.0, 0.05, 0.03), green=(0.05, 1.0, 0.25), gold=(1.0, 0.52, 0.10), pink=(1.0, 0.22, 0.34), blue=(0.12, 0.35, 1.0))
    for name, (x, y, w, h) in LIT_PX.items():
        if name in flat:
            a = np.ones((h, w, 3)) * flat[name]
        elif name == "wax":
            a = np.linspace(1, 0.25, h)[:, None, None] * np.array([1.0, 0.72, 0.42]) * np.ones((h, w, 1))
        elif name.startswith("window"):
            a = window(w, h, "abcd".index(name[-1]))
        elif name in ("bread", "goods", "clay", "barber"):
            a = shop(w, h, ("bread", "goods", "clay", "barber").index(name))
        else:
            a = dict(altar=altar, clock=clock, glass=glass, fire=fire, ember=ember, star=star, screen=screen, lamp=lamp, comet=comet)[name](w, h)
        out[y : y + h, x : x + w] = a
    save_color("lit", out, 92)
