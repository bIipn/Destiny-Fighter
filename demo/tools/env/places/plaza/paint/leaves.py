"""Leaves on a clear ground: twigs of laurel, bougainvillea, geraniums, a fern."""

import numpy as np

from atlas import LEAF_PX
from tex.canvas import *


class Twig:
    """A cell that leaves are laid into, the lowest first. Painted twice as large as it is used."""

    def __init__(self, seed):
        self.rng = np.random.default_rng(seed)
        self.a, self.k = np.zeros((512, 512, 3), np.float32), np.zeros((512, 512), np.float32)

    def leaf(self, x, y, turn, long, wide, color, fold=0.25):
        """One leaf from (x, y) in the direction turn (degrees, 0 is right, 90 is up), its two halves in different light."""
        f, s = np.array([np.cos(np.radians(turn)), -np.sin(np.radians(turn))]), np.array([np.sin(np.radians(turn)), np.cos(np.radians(turn))])
        q = np.linspace(0, 1, 12)
        w = wide * np.sin(np.pi * q**0.82) ** 0.9 / 2
        rim = [np.array([x, y]) + f * long * a + s * b for a, b in zip(q, w)], [np.array([x, y]) + f * long * a - s * b for a, b in zip(q, w)]
        mid = [np.array([x, y]) + f * long * a for a in q]
        for side, lit in ((rim[0], 1 + fold), (rim[1], 1 - fold)):
            m = shape((512, 512), [tuple(p) for p in side] + [tuple(p) for p in mid[::-1]])
            self.a = mix(self.a, np.asarray(color, np.float32) * lit, m[..., None])
            self.k = np.maximum(self.k, m)
        vein = shape((512, 512), [tuple(p + s * 1.1) for p in mid[:-1]] + [tuple(p - s * 1.1) for p in mid[:-1]][::-1])
        self.a = mix(self.a, np.asarray(color, np.float32) * 1.7, vein[..., None] * 0.5)

    def stem(self, points, w=5, color=srgb(64, 50, 34)):
        p = np.asarray(points, float)
        d = np.gradient(p, axis=0)
        s = np.stack([-d[:, 1], d[:, 0]], -1) / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6) * w / 2
        m = shape((512, 512), [tuple(q) for q in p + s] + [tuple(q) for q in (p - s)[::-1]])
        self.a, self.k = mix(self.a, color, m[..., None]), np.maximum(self.k, m)


def laurel(seed, many):
    """A clipped crown from outside: twigs every way, dark green with a few young leaves."""
    t = Twig(seed)
    r = t.rng
    for _ in range(many):
        a, d = r.uniform(0, 2 * np.pi), 200 * np.sqrt(r.uniform(0, 1))
        x, y = 256 + d * np.cos(a), 256 + d * np.sin(a)
        young = r.random() < 0.16
        c = srgb(112, 148, 52) if young else srgb(*(np.array([42, 74, 32]) * r.uniform(0.65, 1.35)))
        t.leaf(x, y, np.degrees(-a) + r.normal(0, 55), r.uniform(46, 76), r.uniform(20, 30), c, r.uniform(0.05, 0.38))
    return t


def bougain(seed):
    """Three paper-thin bracts to a flower, magenta, with leaves between them."""
    t = Twig(seed)
    r = t.rng
    for k in range(5):
        x0, y0 = r.uniform(120, 390), r.uniform(20, 90)
        p = np.cumsum(np.r_[[[x0, y0]], np.c_[r.normal(0, 26, 7), r.uniform(42, 62, 7)]], 0)
        t.stem(p, 5)
        for x, y in p[1:]:
            for _ in range(3):
                t.leaf(x + r.normal(0, 16), y + r.normal(0, 16), r.uniform(0, 360), r.uniform(44, 62), r.uniform(28, 38), srgb(*(np.array([58, 96, 40]) * r.uniform(0.7, 1.2))))
    for _ in range(54):
        a, d = r.uniform(0, 2 * np.pi), 205 * np.sqrt(r.uniform(0, 1))
        x, y, q = 256 + d * np.cos(a) * 0.9, 256 + d * np.sin(a), r.uniform(0, 360)
        c = np.array([204, 30, 104]) * r.uniform(0.72, 1.22)
        for k in range(3):
            t.leaf(x, y, q + k * 120, r.uniform(34, 46), r.uniform(30, 38), srgb(*np.clip(c, 0, 255)), 0.16)
        t.leaf(x, y, q + 40, 8, 8, srgb(250, 236, 190), 0)
    return t


def geranium(seed):
    t = Twig(seed)
    r = t.rng
    for _ in range(46):
        a, d = r.uniform(0.05, np.pi - 0.05), 205 * np.sqrt(r.uniform(0.02, 1))
        x, y = 256 + d * np.cos(a), 470 - d * np.sin(a) * 1.25
        c = srgb(*(np.array([64, 108, 46]) * r.uniform(0.6, 1.25)))
        for k in range(5):
            t.leaf(x, y, k * 72 + r.uniform(-14, 14), 30, 30, c, 0.12)
    for _ in range(11):
        x, y = r.uniform(90, 420), r.uniform(60, 260)
        t.stem([(x + r.normal(0, 20), y + 130), (x, y + 60), (x, y)], 4, srgb(84, 118, 52))
        for _ in range(16):
            t.leaf(x + r.normal(0, 15), y + r.normal(0, 13), r.uniform(0, 360), 20, 19, srgb(*(np.array([214, 42, 38]) * r.uniform(0.75, 1.15))), 0.14)
    return t


def fern(seed):
    t = Twig(seed)
    r = t.rng
    for k in range(17):
        a = np.radians(lerp_(188, 352, k / 16) + r.normal(0, 4))
        q = np.linspace(0, 1, 16)
        long = r.uniform(190, 262)
        p = np.stack([256 + np.cos(a) * long * q, 120 + np.sin(a) * -40 * q * (1 - q) * 4 * -1 * 0 - 60 * np.sin(q * np.pi) * 0.9 + (q**1.7) * long * 1.15 * abs(np.sin(a)) + 20 * q], -1)
        c = np.array([74, 122, 48]) * r.uniform(0.6, 1.2)
        t.stem(p, 3, srgb(70, 92, 40))
        for i in range(1, 16):
            d = p[i] - p[i - 1]
            f = np.degrees(np.arctan2(-d[1], d[0]))
            for s in (-1, 1):
                t.leaf(p[i][0], p[i][1], f + s * 62, 34 * (1 - q[i] * 0.72), 9, srgb(*c), 0.1)
    return t


def lerp_(a, b, t):
    return a + (b - a) * t


def leaf():
    cells_ = [laurel(1, 120), laurel(2, 95), laurel(3, 140), laurel(4, 210), bougain(5), bougain(6), geranium(7), fern(8)]
    color, alpha = np.zeros((512, 1024, 3), np.float32), np.zeros((512, 1024), np.float32)
    for (x, y, w, h), t in zip(LEAF_PX.values(), cells_):
        c, k = halved(t.a * t.k[..., None]), halved(t.k)
        c = c / np.maximum(k, 1e-3)[..., None]
        for _ in range(6):  # the colour runs on under the clear part, or a dark seam would show
            b = blur(k, 2)
            c = np.where((k > 0.5)[..., None], c, np.stack([blur(c[..., i] * k, 2) for i in range(3)], -1) / np.maximum(b, 1e-3)[..., None])
        color[y : y + h, x : x + w], alpha[y : y + h, x : x + w] = c, clamp((k - 0.25) * 2)
    save_color("leaf", color, alpha=alpha, colours=200)
