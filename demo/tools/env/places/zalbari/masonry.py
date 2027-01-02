"""Dry stone walls: how the stones lie. The same plan is used twice: textures.py paints a wall from it, walls.py builds one stone by stone."""

import numpy as np


def courses(width, height, seed, rise=(0.10, 0.25), long=(1.1, 3.4), holes=(), joint=0.016, wrap=False):
    """Rows of stones of uneven height. holes: (x0, y0, x1, y1) where no stone may lie. Returns a list of outlines (8 points each, metres)."""
    rng = np.random.default_rng(seed)
    tops, y = [0.0], 0.0
    while y < height - 1e-6:
        y += rng.uniform(*rise)
        tops.append(y)
    tops = np.array(tops) * height / tops[-1]
    out = []
    for lo, hi in zip(tops[:-1], tops[1:]):
        h, mid = hi - lo, (lo + hi) / 2
        cuts = sorted((a, c) for a, b, c, d in holes if b < mid < d)
        free, x = [], 0.0
        for a, c in cuts:
            if a > x:
                free.append((x, a))
            x = max(x, c)
        if x < width:
            free.append((x, width))
        for a, b in free:
            w = []
            while sum(w) < b - a:
                w.append(h * rng.uniform(*long) if rng.random() > 0.18 else h * rng.uniform(0.7, 1.1))
            if len(w) > 1 and sum(w) - (b - a) > 0.6 * w[-1]:
                w.pop()
            w = np.array(w) * (b - a) / sum(w)
            x = a + (rng.uniform(0, w[0]) if wrap else 0)
            for k in w:
                if h > 0.19 and k > 0.28 and rng.random() < 0.34:  # two flat ones on top of each other
                    s = lo + h * rng.uniform(0.38, 0.62)
                    out.append(_stone(x, lo, x + k, s, rng, joint))
                    if rng.random() < 0.4 and k > 0.4:
                        m = x + k * rng.uniform(0.35, 0.65)
                        out += [_stone(x, s, m, hi, rng, joint), _stone(m, s, x + k, hi, rng, joint)]
                    else:
                        out.append(_stone(x, s, x + k, hi, rng, joint))
                else:
                    out.append(_stone(x, lo, x + k, hi, rng, joint))
                x += k
    return out


def _stone(x0, y0, x1, y1, rng, joint):
    """One stone: a box with every corner cut off and every point moved a little."""
    w, h, g = x1 - x0, y1 - y0, joint * rng.uniform(0.35, 1.0)
    j = lambda k: rng.uniform(-1, 1) * k * min(w, h)
    c = rng.uniform(0.10, 0.26, 4) * min(w, h)
    d = rng.uniform(0.06, 0.20, 4) * min(w, h)
    x0, x1, y0, y1 = x0 + g, x1 - g, y0 + g, y1 - g
    return np.array([(x0 + c[0], y0 + j(0.05)), (x1 - c[1], y0 + j(0.05)), (x1 + j(0.05), y0 + d[1]), (x1 + j(0.05), y1 - d[2]), (x1 - c[2], y1 + j(0.05)), (x0 + c[3], y1 + j(0.05)), (x0 + j(0.05), y1 - d[3]), (x0 + j(0.05), y0 + d[0])])
