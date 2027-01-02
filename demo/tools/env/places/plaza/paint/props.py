"""The surfaces of everything small: iron, brass, clay, crates, cloth, fruit. One cell each, with its own gloss."""

import numpy as np

from atlas import PROPS_PX
from tex.canvas import *


class Cell:
    """One cell: colour, roughness, metal."""

    def __init__(self, name, seed):
        _, _, self.w, self.h = PROPS_PX[name]
        self.s, self.seed = (self.h, self.w), seed
        self.a = np.zeros(self.s + (3,), np.float32)
        self.rough, self.metal = np.full(self.s, 0.8, np.float32), np.zeros(self.s, np.float32)

    def n(self, cells, k=0, octaves=3):
        """Noise that fits a cell twice as wide as it is high."""
        c = cells if isinstance(cells, tuple) else (cells, cells * self.w // self.h)
        return noise(self.s, c, self.seed * 31 + k, octaves)

    def plain(self, color, rough=0.5, metal=0.0, uneven=0.16, dirt=0.25, chips=None):
        """A painted or bare surface that has been in use: clouds, a little dirt, and chips down to what is under the paint."""
        self.a[:] = np.asarray(color, np.float32) * (1 - uneven / 2 + uneven * self.n(5))[..., None]
        grime = step(0.5, 0.9, self.n(9, 1, 4))
        self.a = mix(self.a, np.float32([0.055, 0.042, 0.030]), (grime * dirt)[..., None])
        self.rough[:] = np.clip(rough + 0.14 * (self.n(14, 2) - 0.5) + 0.2 * grime * dirt, 0.05, 1)
        self.metal[:] = metal * (1 - 0.5 * grime * dirt)
        if chips is not None:
            off = step(0.70, 0.74, self.n(16, 3, 4))
            self.a = mix(self.a, np.asarray(chips, np.float32), off[..., None])
            self.rough = mix(self.rough, 0.85, off)
        return self

    def over(self, mask, color, much=1.0, rough=None):
        k = np.clip(mask * much, 0, 1)
        self.a = mix(self.a, np.asarray(color, np.float32), k[..., None])
        if rough is not None:
            self.rough = mix(self.rough, rough, k)
        return self

    def poly(self, points, color, much=1.0, rough=None):
        return self.over(shape(self.s, points), color, much, rough)

    def box(self, x, y, w, h, color, much=1.0, rough=None):
        return self.poly([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], color, much, rough)

    def oval(self, x, y, rx, ry, color, much=1.0, rough=None):
        t = np.linspace(0, 2 * np.pi, 32)
        return self.poly(np.stack([x + rx * np.cos(t), y + ry * np.sin(t)], -1), color, much, rough)

    def say(self, words, font, px, x, y, color, much=1.0, **options):
        return self.over(text(self.s, words, font, px, x, y, **options), color, much)


RUST = srgb(92, 46, 26)


def wooden(out):
    c = Cell("crate", 1).plain(srgb(168, 128, 84), 0.86)
    y, x = np.mgrid[0:128, 0:256]
    grain_ = noise((128, 256), (64, 5), 11, 3)
    c.a *= (0.72 + 0.5 * grain_)[..., None]
    for k in range(4):  # four boards with the dark between them, and nails
        c.a[k * 32 : k * 32 + 32] *= 0.86 + 0.07 * ((k * 37) % 5)
        c.a[k * 32 : k * 32 + 4] = srgb(18, 12, 8)
        for q in (10, 246):
            c.oval(q, k * 32 + 18, 2.2, 2.2, srgb(60, 52, 46))
    c.say("FRUTA DE LA SIERRA", "narrow", 21, 128, 50, srgb(150, 34, 26), 0.8).say("TIERRA QUEMADA", "narrow", 21, 128, 82, srgb(30, 76, 52), 0.8)
    out["crate"] = c
    c = Cell("carton", 2).plain(srgb(150, 112, 72), 0.9)
    c.box(54, 0, 20, 128, srgb(182, 150, 104), 0.8, 0.4).say("FRÁGIL", "narrow", 20, 30, 100, srgb(40, 30, 24), 0.7, fit=44)
    out["carton"] = c
    c = Cell("wicker", 3).plain(srgb(176, 132, 74), 0.85)
    y, x = np.mgrid[0:128, 0:128]
    weave = np.where(((x // 16) + (y // 8)) % 2 == 0, np.abs(np.sin(y / 8 * np.pi)), np.abs(np.sin(x / 16 * np.pi)) * 0.8)
    c.a *= (0.42 + 0.7 * weave)[..., None]
    out["wicker"] = c


def cloth(out):
    weave = lambda s, k=1: 0.90 + 0.05 * np.sin(np.arange(s[0])[:, None] * np.pi * k) + 0.05 * np.sin(np.arange(s[1])[None] * np.pi * k)
    c = Cell("sack", 4).plain(srgb(150, 124, 86), 0.96)
    y, x = np.mgrid[0:128, 0:128]
    c.a *= (0.66 + 0.22 * np.abs(np.sin(x * np.pi / 4)) + 0.22 * np.abs(np.sin(y * np.pi / 4)))[..., None]
    out["sack"] = c
    c = Cell("tarp", 5).plain(srgb(228, 218, 196), 0.7, dirt=0.35)
    for k in range(0, 8, 2):
        c.box(k * 32, 0, 32, 128, srgb(178, 42, 34) if k % 4 == 0 else srgb(30, 96, 92), 0.92)
    c.a *= (0.84 + 0.24 * c.n((3, 24), 5))[..., None]
    out["tarp"] = c
    c = Cell("sheet", 6).plain(srgb(226, 220, 206), 0.92, dirt=0.12)
    c.a *= ((0.78 + 0.34 * c.n((4, 20), 5)) * weave((128, 128)))[..., None]
    out["sheet"] = c
    c = Cell("blanket", 7).plain(srgb(120, 40, 44), 0.96)
    at = 0
    for w, q in ((10, (226, 190, 120)), (6, (24, 74, 96)), (14, (160, 50, 44)), (5, (238, 224, 190)), (9, (40, 96, 74)), (5, (238, 224, 190)), (16, (172, 60, 46)), (7, (226, 160, 60)), (10, (70, 34, 62)), (5, (238, 224, 190)), (12, (24, 74, 96)), (8, (226, 190, 120)), (21, (150, 44, 42))):
        c.box(0, at, 256, w, srgb(*q), 0.92)
        at += w
    c.a *= (0.72 + 0.35 * np.abs(np.sin(np.arange(256)[None] * np.pi / 3)) * weave((128, 256), 0.5))[..., None]
    out["blanket"] = c
    c = Cell("net", 8).plain(srgb(206, 196, 172), 0.95)
    out["net"] = c


def metal(out):
    for name, color, rough, met, chips in (
        ("iron", (30, 34, 32), 0.52, 0.0, RUST * 0.6), ("green", (32, 82, 62), 0.36, 0.0, (0.10, 0.09, 0.07)), ("black", (16, 15, 15), 0.55, 0.0, None),
        ("tin", (150, 156, 156), 0.44, 0.9, None), ("steel", (196, 196, 194), 0.26, 1.0, None), ("brass", (214, 160, 74), 0.24, 1.0, None), ("copper", (190, 106, 70), 0.30, 1.0, None),
        ("rust", (104, 56, 34), 0.92, 0.0, srgb(60, 34, 26)), ("lead", (92, 94, 98), 0.55, 0.5, None),
    ):
        out[name] = Cell(name, len(name) * 7 + ord(name[0])).plain(srgb(*color), rough, met, 0.22, 0.30, chips)
    c = Cell("enamel", 22).plain(srgb(232, 232, 226), 0.22, dirt=0.16, chips=srgb(36, 30, 30))
    c.box(0, 0, 128, 10, srgb(24, 52, 110), 1, 0.2)
    out["enamel"] = c
    c = Cell("foil", 23).plain(srgb(206, 206, 204), 0.30, 0.9)
    crush = np.abs(c.n((26, 26), 4, 2) - 0.5) * 2
    c.a *= (0.55 + 0.9 * crush)[..., None]
    out["foil"] = c


def gloss(out):
    """Paint, plastic, balloons."""
    for name, color, rough in (
        ("red", (186, 24, 26), 0.28), ("blue", (20, 74, 156), 0.28), ("yellow", (240, 186, 26), 0.30), ("orange", (236, 106, 20), 0.30), ("teal", (10, 138, 132), 0.30), ("cream", (236, 224, 198), 0.40), ("pink", (232, 62, 118), 0.28), ("lilac", (132, 74, 168), 0.28),
        ("stool_red", (170, 30, 28), 0.42), ("stool_blue", (26, 70, 140), 0.42), ("hose", (34, 92, 60), 0.5), ("soap", (236, 232, 220), 0.35), ("cork", (176, 128, 82), 0.95), ("ash", (132, 126, 120), 0.98), ("cable", (18, 17, 17), 0.5),
    ):
        out[name] = Cell(name, len(name) * 5 + ord(name[-1])).plain(srgb(*color), rough, 0.0, 0.10, 0.16)
    for name, color in (("box_red", (176, 28, 30)), ("box_blue", (28, 76, 150))):  # bottle crates: ribs and holes
        c = Cell(name, 41).plain(srgb(*color), 0.45)
        for x in range(8, 128, 24):
            c.box(x, 22, 14, 40, srgb(10, 8, 8), 0.9).box(x, 74, 14, 40, srgb(10, 8, 8), 0.9)
        out[name] = c


def town(out):
    """What the town lives on: clay, and what one eats and drinks on a feast."""
    for name, color, rough, chips in (("clay", (178, 92, 58), 0.88, None), ("clay_dark", (96, 46, 30), 0.34, None), ("soil", (48, 34, 26), 0.98, None), ("chalk", (232, 230, 222), 0.95, None)):
        out[name] = Cell(name, 50 + len(name)).plain(srgb(*color), rough, 0, 0.30, 0.25, chips)
    c = Cell("speckled", 55).plain(srgb(28, 62, 122), 0.20, dirt=0.1)
    dots = specks((128, 128), 0.010, 1.1, 56)
    out["speckled"] = c.over(dots, srgb(226, 228, 230))
    c = Cell("pig", 57).plain(srgb(190, 100, 64), 0.80, dirt=0.12)  # the money box: flowers and a belt of dots on raw clay
    for k, (x, y, q) in enumerate(((40, 44, (222, 60, 96)), (104, 70, (240, 190, 60)), (168, 42, (222, 60, 96)), (226, 74, (52, 132, 142)))):
        for a in np.arange(0, 6.28, 6.28 / 6):
            c.oval(x + 9 * np.cos(a), y + 9 * np.sin(a), 6, 6, srgb(*q))
        c.oval(x, y, 5, 5, srgb(250, 238, 200))
        for s in (-1, 1):
            c.oval(x + s * 22, y + 16, 9, 4, srgb(44, 110, 62))
    for x in range(6, 256, 12):
        c.oval(x, 108, 2.6, 2.6, srgb(250, 238, 200))
    out["pig"] = c
    for name, color, rough in (("bread", (176, 110, 56), 0.75), ("lime", (88, 140, 40), 0.42), ("melon", (48, 92, 44), 0.4), ("tomato", (186, 36, 24), 0.30), ("onion", (196, 170, 160), 0.45)):
        out[name] = Cell(name, 60 + len(name)).plain(srgb(*color), rough, 0, 0.45, 0.1)
    c = Cell("concha", 70).plain(srgb(196, 132, 74), 0.8)  # sweet bread with its shell of sugar
    for r in range(12, 90, 13):
        t = np.linspace(0, 2 * np.pi, 40)
        c.over(shape((128, 128), np.stack([64 + r * np.cos(t), 64 + r * np.sin(t)], -1)) - shape((128, 128), np.stack([64 + (r - 8) * np.cos(t), 64 + (r - 8) * np.sin(t)], -1)), srgb(240, 196, 190))
    out["concha"] = c
    c = Cell("chili", 71).plain(srgb(116, 20, 16), 0.35, 0, 0.5)
    out["chili"] = c
    c = Cell("corn", 72).plain(srgb(236, 204, 120), 0.5)
    y, x = np.mgrid[0:128, 0:128]
    c.a *= (0.62 + 0.42 * np.abs(np.sin(x * np.pi / 10.67) * np.sin(y * np.pi / 8)))[..., None]
    out["corn"] = c
    for name, color in (("jamaica", (132, 12, 34)), ("horchata", (232, 222, 204)), ("tamarind", (126, 74, 32)), ("glass", (26, 62, 40))):
        out[name] = Cell(name, 80 + len(name)).plain(srgb(*color), 0.12, 0, 0.14, 0.04)


def fibres(out):
    for name, color, k in (("string", (190, 160, 112), 2.6), ("rope", (164, 134, 90), 6.0), ("broom", (186, 150, 84), 4.0)):
        c = Cell(name, 90 + len(name)).plain(srgb(*color), 0.95)
        y, x = np.mgrid[0:128, 0:128]
        c.a *= (0.62 + 0.45 * np.abs(np.sin((x + (y if name == "rope" else 0)) * np.pi / k)))[..., None]
        out[name] = c
    c = Cell("tubes", 95).plain(srgb(168, 44, 40), 0.85)  # paper tubes, wound with string
    for y in range(6, 128, 20):
        c.box(0, y, 128, 5, srgb(206, 186, 140), 0.9)
    out["tubes"] = c
    out["skin"] = Cell("skin", 96).plain(srgb(226, 216, 196), 0.55, 0, 0.10, 0.10)
    out["leather"] = Cell("leather", 97).plain(srgb(66, 36, 24), 0.42, 0, 0.35, 0.2)


def props():
    out = {}
    for paint in (wooden, cloth, metal, gloss, town, fibres):
        paint(out)
    color, rough, met = np.zeros((1024, 1024, 3), np.float32), np.ones((1024, 1024), np.float32), np.zeros((1024, 1024), np.float32)
    for name, (x, y, w, h) in PROPS_PX.items():
        c = out[name]
        color[y : y + h, x : x + w], rough[y : y + h, x : x + w], met[y : y + h, x : x + w] = c.a, c.rough, c.metal
    save_color("props", color, 88)
    save_orm("props", 1.0, rough, met, half=True)
