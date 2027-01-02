"""Where things are: the edges of the yard, and how high the mountain is above it and below it. Needs numpy only, so the scene and the models can both ask."""

import numpy as np

GORGE, HALL, UP, DOWN = 6.5, -8.2, -9.5, 9.0  # the edges of the yard: x of the knee wall and of the hall, z of the wall the village stands on and of the lane
TILT = 0.16  # how much a terrace still leans with the mountain


def wave(x, seed, long):
    """A soft wandering number, about -1 to 1, that changes over `long` metres."""
    rng = np.random.default_rng(seed)
    return sum(np.sin(np.asarray(x, float) * 2 * np.pi / (long * w) + rng.uniform(0, 6.28)) * w for w in (1.0, 0.43, 0.19)) / 1.35


class Side:
    """A slope f(x, z) cut into steps of `step` metres, one of them at the height `first`."""

    def __init__(self, f, step, first):
        self.f, self.step, self.first, self.ways = f, step, first, []

    def ground(self, x, z):
        h = (self.f(np.asarray(x, float), np.asarray(z, float)) - self.first) / self.step
        k = np.round(h)
        return self.first + self.step * (k + TILT * (h - k))

    def path(self, *pts, wide=1.0):
        """A trodden way through these points (x, z). The walls it meets have fallen down there."""
        p = np.array(pts, float)
        for _ in range(3):  # corners cut off, three times: a soft line
            p = np.concatenate([p[:1], np.stack([p[:-1] * 0.75 + p[1:] * 0.25, p[:-1] * 0.25 + p[1:] * 0.75], 1).reshape(-1, 2), p[-1:]])
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        t = np.linspace(0, s[-1], int(s[-1] / 0.45) + 2)
        self.ways.append((np.stack([np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])], -1), wide))

    def near_way(self, x, z):
        d = np.full(np.shape(x), 99.0)
        for p, wide in self.ways:
            d = np.minimum(d, np.sqrt(((np.stack([x, z], -1)[..., None, :] - p) ** 2).sum(-1)).min(-1) - wide / 2)
        return d


# ---------------------------------------------------------------- above the yard
def _up(x, z):
    y = np.interp(-z, [10, 12, 19.0, 21.5, 33, 48, 62, 90, 125, 170], [1.2, 1.2, 4.6, 5.7, 10.6, 16.9, 21.6, 29, 35, 39])
    far = np.clip((-z - 14) / 30, 0, 1)
    y = y + far * (1.5 * wave(x, 5, 46) + 0.9 * wave(z * 0.8 + x * 0.5, 6, 31)) + 0.35 * np.clip((-z - 13) / 6, 0, 1) * wave(x, 7, 11)
    right, left = np.maximum(x - 7, 0), np.maximum(-x - 14, 0)
    return y - (0.13 * right + 0.0065 * right**2) * np.clip((-z - 8) / 12, 0.3, 1) + 0.10 * left * far


ABOVE = Side(_up, 2.25, 1.20)
EDGE = -12.3  # the z where the hill above begins


def _bank(x, z):
    """From the front edge of that hill down into the gorge, as steep as dry walls can hold it; it goes on until it is under the other slope."""
    d = np.maximum(z - EDGE, 0)
    return _up(x, EDGE + 0 * z) - 0.80 * d + 0.5 * np.clip(d / 4, 0, 1) * wave(x, 9, 12)


BANK = Side(_bank, 2.25, 1.20)


# ---------------------------------------------------------------- below it
def _down(x, z):
    r = np.hypot(np.maximum(x - GORGE - 0.7, 0), np.maximum(z - DOWN - 1.0, 0) * 0.58)
    fall = np.interp(r, [0, 26, 36, 125, 150], [0, 11.4, 14.0, 21.5, 40.0])  # steep at first, then a broad shoulder with orchards, then the edge
    return -3.6 - fall - np.maximum(-z - 9, 0) * 0.10 + np.clip(r / 20, 0, 1) * (1.1 * wave(x, 15, 37) + 0.9 * wave(z, 16, 29))


BELOW = Side(_down, 2.4, -3.6)


class Low:
    """What lies below the yard: of its two slopes the higher one."""

    def ground(self, x, z):
        return np.maximum(BELOW.ground(x, z), BANK.ground(x, z))


LOW = Low()

# the ways up through the village, and the one that leaves it toward the pastures
ABOVE.path((3.2, -13.9), (3.3, -18.6), (-1.0, -20.3), (-2.6, -23.5), (-2.4, -30.5), (0.8, -33.5), (0.9, -43.0), (4.8, -46.0), (5.0, -54.0), (1.0, -58.5), (1.0, -69.0), (-7.0, -78.0), (5.0, -90.0), (-4.0, -106.0))
ABOVE.path((3.6, -19.2), (8.5, -19.4), (14.5, -22.5), (18.5, -29.0), (27.0, -34.0), (34.0, -45.0), (30.0, -60.0), (43.0, -78.0), wide=0.8)
