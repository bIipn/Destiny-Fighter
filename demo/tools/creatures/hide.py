"""Skin close up: pores, creases, warts, scars, and short hair that lies along the body. Heights are in metres, out of the skin."""
import numpy as np
from numba import njit, prange

import noise
from noise import step


@njit(cache=True, fastmath=True, parallel=True)
def _combed(P, D, long, per_metre, steps, seed, out):
    for i in prange(len(P)):
        t = w = 0.0
        for k in range(steps): u = (k + .5) / steps - .5; g = 1 - 2 * abs(u) * .8; t += g * noise._soft((P[i, 0] + D[i, 0] * u * long) * per_metre, (P[i, 1] + D[i, 1] * u * long) * per_metre, (P[i, 2] + D[i, 2] * u * long) * per_metre, seed); w += g * g
        out[i] = t / np.sqrt(w)


def combed(p, way, long=.02, thin=.0016, seed=0, steps=10):
    """Noise drawn out along `way`: the streaks of short hair, about -1 to 1."""
    out = np.empty(len(p)); _combed(np.ascontiguousarray(p, np.float64), np.ascontiguousarray(way, np.float64), long, 1 / thin, steps, seed, out); return out


def pores(p, per_metre=520, seed=1, share=.6): f1, _, idn, _ = noise.cells(p, per_metre, seed, .95); return (idn < share) * (1 - step(.10, .42, f1))


def creases(p, per_metre=170, seed=2, width=.10):
    """The fine net of lines in thick skin: 1 in a line, 0 between."""
    q = noise.warp(p, per_metre / 3, .25 / per_metre, seed); _, gap, _, _ = noise.cells(q, per_metre, seed, .9); return 1 - step(.0, width, gap)


def leather(p, seed=0, size=1.0):
    """Thick old skin: a net of lines in two sizes, small bulges between them, pores. Gives the height and the lines."""
    a, b = creases(p, 150 / size, seed + 3, .13), creases(p, 420 / size, seed + 4, .22); g = noise.soft(p, 60 / size, 2, seed=seed + 5); return (-.00055 * a - .00022 * b + .00050 * g) * size - .00016 * pores(p, 700 / size, seed + 6), np.clip(a + .4 * b, 0, 1)


def rings(q, per_metre, seed=0, bend=.3):
    """Folds that run round a limb (q: along the limb, and two ways across): 1 in the fold."""
    x = np.stack([q[:, 0], q[:, 1] * bend, q[:, 2] * bend], 1); r = noise.ridged(x, per_metre, 2, .5, seed); return step(.55, .98, r)


def warts(p, per_metre=26, seed=5, share=.2, size=.25):
    f1, _, idn, _ = noise.cells(p, per_metre, seed, .9); r = size * (.5 + idn / max(share, 1e-3) * .5); return (idn < share) * np.sqrt(np.clip(1 - (f1 / r) ** 2, 0, 1))


def scales(q, long, wide, seed=0, lift=.5, loose=.35):
    """Scales in rows (q: along, across, out): height 0..1, how near the edge of its scale a point is, the number of the scale."""
    f1, gap, idn, mid = noise.cells(np.stack([q[:, 0] / long, q[:, 1] / wide, q[:, 2] / wide], 1), 1.0, seed, loose); edge = 1 - step(0, .22, gap); tilt = (q[:, 0] / long - mid[:, 0]); return (1 - edge) * (.55 + .25 * np.cos(np.clip(f1, 0, 1) * 1.6) + lift * tilt * .5), edge, idn
