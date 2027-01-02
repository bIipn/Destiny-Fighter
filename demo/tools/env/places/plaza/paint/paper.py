"""Cut paper for the feast, with patterns of our own: a flower, two birds, bricks, a pig to put coins in."""

import numpy as np

from atlas import PAPER_PX
from shapes import BIRD, PIG
from tex.canvas import *

COLOURS = [(214, 24, 104), (244, 140, 18), (14, 150, 160), (238, 232, 218), (112, 46, 150)]
ROWS = {"flower": (0, 1, 2, 3, 4), "birds": (2, 0, 3, 4, 1), "bricks": (1, 3, 4, 2, 0), "pig": (3, 2, 1, 0, 4)}
LIME = (120, 176, 34)


class Cut:
    """A sheet of paper, 1 where there is paper. Coordinates from 0 to 1, y down."""

    def __init__(self, w, h):
        self.size, self.m = (h, w), np.ones((h, w), np.float32)

    def _mask(self, points):
        return shape(self.size, [(x * self.size[1], y * self.size[0]) for x, y in points])

    def cut(self, points):
        self.m = self.m * (1 - self._mask(points))
        return self

    def keep(self, points):
        self.m = np.maximum(self.m, self._mask(points))
        return self

    def drop(self, x, y, r, long=1.0, turn=0.0, do="cut"):
        t = np.linspace(0, 2 * np.pi, 18)
        c, s = np.cos(turn), np.sin(turn)
        a, b = r * long * np.cos(t), r * np.sin(t)
        return getattr(self, do)(np.stack([x + a * c - b * s, y + a * s + b * c], -1))

    def mesh(self, step, r, avoid):
        """Rows of small diamonds wherever avoid(x, y) leaves room."""
        for j, y in enumerate(np.arange(0.16, 0.80, step)):
            for x in np.arange(0.08 + (j % 2) * step * 0.5, 0.94, step):
                if avoid(x, y) > 0.012:
                    self.cut([(x - r, y), (x, y - r), (x + r, y), (x, y + r)])
        return self

    def net(self, points, step=0.094, line=0.0155, x0=0.065, y0=0.125, x1=0.935, y1=0.800):
        """Cuts the ground round some figures away and leaves a net of thin lines that holds them."""
        h, w = self.size
        y, x = (np.mgrid[0:h, 0:w] + 0.5) / np.array([h, w])[:, None, None]
        y = y * h / w
        figure = np.zeros(self.size, np.float32)
        for p in points:
            figure = np.maximum(figure, self._mask(p))
        bars = [clamp((line / 2 - np.abs((x + s * y) / step % 1 - 0.5) * step / np.sqrt(2)) * w + 0.5) for s in (1, -1)]
        window = shape(self.size, [(x0 * w, y0 * h), (x1 * w, y0 * h), (x1 * w, y1 * h), (x0 * w, y1 * h)])
        self.m = self.m * (1 - window * (1 - np.maximum(figure, np.maximum(*bars))))
        return self


def polar(x, y, pts, k=1.0, mirror=1):
    return [(x + mirror * px * k, y + py * k) for px, py in pts]


def leafy(x, y):
    """A twig with leaves on both sides."""
    out = [(0.0, -0.27)]
    for s in (1, -1):
        ys = np.linspace(-0.20, 0.20, 4)[::s]
        side = [q for yy in ys for q in ((0.008 * s, yy - s * 0.035), (0.062 * s, yy - 0.05), (0.008 * s, yy + s * 0.030))]
        out += side + ([(0.008, 0.33), (-0.008, 0.33)] if s > 0 else [])
    return polar(x, y, out)


def sheet(kind, w, h):
    c = Cut(w, h)
    if kind == "flower":
        c.mesh(0.072, 0.024, lambda x, y: abs(np.hypot(x - 0.5, (y - 0.46) * 0.98) - 0.0) - 0.30)
        for i in range(8):
            a = i * np.pi / 4
            c.drop(0.5 + 0.185 * np.cos(a), 0.46 + 0.185 * np.sin(a), 0.052, 1.75, a).drop(0.5 + 0.275 * np.cos(a + np.pi / 8), 0.46 + 0.275 * np.sin(a + np.pi / 8), 0.020, 1.6, a + np.pi / 8)
            c.drop(0.5 + 0.185 * np.cos(a), 0.46 + 0.185 * np.sin(a), 0.016, 2.6, a, "keep")
        c.drop(0.5, 0.46, 0.055).drop(0.5, 0.46, 0.028, do="keep")
    elif kind == "birds":
        c.net([polar(0.275, 0.50, BIRD, 1.02), polar(0.725, 0.50, BIRD, 1.02, -1), leafy(0.5, 0.47)])
        for m, x in ((1, 0.275), (-1, 0.725)):
            c.drop(x + m * 0.095, 0.365, 0.012).drop(x - m * 0.01, 0.525, 0.020, 2.4, m * 0.25).drop(x - m * 0.16, 0.555, 0.013, 2.8, m * 0.12).drop(x - m * 0.115, 0.37, 0.013, 2.8, m * 1.05).drop(x - m * 0.075, 0.43, 0.012, 2.6, m * 1.05)
    elif kind == "bricks":
        for j in range(7):
            for i in range(-1, 6):
                x, y = 0.02 + (i + 0.5 * (j % 2)) * 0.196, 0.15 + j * 0.094
                x0, x1 = max(x, 0.07), min(x + 0.170, 0.93)
                if x1 - x0 > 0.03 and not (np.hypot((x0 + x1) / 2 - 0.5, y + 0.035 - 0.46) < 0.135):
                    c.cut([(x0, y), (x1, y), (x1, y + 0.070), (x0, y + 0.070)])
        flame = [(0, -0.155), (0.055, -0.07), (0.10, 0.02), (0.07, 0.11), (0, 0.14), (-0.07, 0.11), (-0.10, 0.02), (-0.045, -0.04)]
        c.cut([(0.5 + x * 1.15, 0.46 + y * 1.1) for x, y in flame]).keep([(0.5 + x * 0.70, 0.49 + y * 0.70) for x, y in flame]).drop(0.5, 0.53, 0.020, 0.6)
    else:
        c.net([polar(0.47, 0.50, PIG, 1.04)])
        c.cut([(0.41, 0.338), (0.53, 0.338), (0.53, 0.360), (0.41, 0.360)]).drop(0.742, 0.405, 0.012).drop(0.315, 0.505, 0.026, 1.9, 0.35).drop(0.47, 0.54, 0.030, 1.9, 0.0).drop(0.615, 0.505, 0.024, 1.9, -0.35).drop(0.845, 0.475, 0.010)
        c.drop(0.47, 0.205, 0.046, do="keep").drop(0.47, 0.205, 0.024)
    for i in range(10):  # the hem: a row of eyes over scallops
        x = 0.05 + i * 0.1
        c.drop(x, 0.855, 0.022)
        t = np.linspace(0, np.pi, 9)
        c.cut([(x - 0.05, 1.01), (x - 0.05, 0.945)] + [(x - 0.05 * np.cos(q), 0.945 + 0.050 * np.sin(q)) for q in t][1:-1] + [(x + 0.05, 0.945), (x + 0.05, 1.01)])
    return c.m


def paper():
    size = 1024
    color, alpha = np.zeros((size, size, 3), np.float32), np.zeros((size, size), np.float32)
    rng = np.random.default_rng(4)
    for name, (x, y, w, h) in PAPER_PX.items():
        kind, c = name.rsplit("_", 1)
        tone = COLOURS[ROWS[kind][int(c)]] if kind in ROWS else COLOURS[int(c)]
        tone = LIME if kind in ("birds", "pig") and int(c) == 3 else tone
        if kind in ROWS:
            m = sheet(kind, w, h)
        elif kind == "strip":
            m = np.ones((h, w), np.float32)
        else:  # fringe for poles and poster edges
            m = np.ones((h, w), np.float32)
            for i in range(17):
                m *= 1 - shape((h, w), [(i * 12 + 9, h * 0.30), (i * 12 + 11.5, h * 0.30), (i * 12 + 12.0, h + 1), (i * 12 + 8.5, h + 1)])
        fold = 0.93 + 0.10 * (noise((h, w), (2, 5), int(rng.integers(999)), 2) - 0.5) + 0.05 * (np.abs(np.arange(w) - w / 2) < 1.5) - 0.07 * (np.abs(np.arange(h) - h * 0.5) < 1.0)[:, None]
        color[y : y + h, x : x + w] = srgb(*tone) * fold[..., None]
        alpha[y : y + h, x : x + w] = m
    color = np.where(color.sum(-1, keepdims=True) > 0, color, srgb(*COLOURS[0]))
    save_color("paper", color, alpha=alpha, colours=64)
