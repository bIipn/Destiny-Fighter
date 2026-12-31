"""What fire does to things: wood that breaks into blocks along its grain, slag with bubbles and folds. Heights are in metres, out of the skin."""
import numpy as np

import noise
from noise import mix, step


def blocks(q, wide, long, seed, own=0, loose=0.75):
    """Burnt wood, seen along its grain (q: x along, y and z across). Gives how deep in a crack each point is (0 on a block, 1 in the crack), a number for each block, and how far from the middle of the block."""
    shift = (np.asarray(own) * 0.7319)[:, None] * [1.0, 3.1, 7.7] if np.ndim(own) else 0.0; p = noise.warp(q + shift, 1 / (wide * 3), wide * 0.22, seed + 90); _, gap, col, _ = noise.cells(p * [0.0001, 1, 1] + [0.37, 0, 0], (1.0, 1 / wide, 1 / wide), seed, loose); gap = gap * wide
    x = p[:, 0] / long + col * 31.7 + 0.35 * noise.soft(p, 1.2 / wide, 1, seed=seed + 4); i = np.floor(x); u = x - i; cut = 0.5 + 0.36 * (np.modf(np.sin((i + col * 57.0) * 12.9898) * 43758.5453)[0] % 1 - 0.5); across = np.abs(u - cut) * long; idn = np.modf(np.abs(np.sin((i + (u > cut) + col * 91.0) * 78.233) * 43758.5453))[0]
    return gap, across, idn, col


def crust(q, wide, long, seed, own=0, width=0.005):
    """Heights and masks of burnt wood: (height from 0 on a block down to -1 in the cracks, crack 0..1, number of the block)."""
    gap, across, idn, _ = blocks(q, wide, long, seed, own); a, b = 1 - step(0, width, gap), 1 - step(0, width * 0.8, across); crack = np.maximum(a, b * 0.85); edge = np.minimum(gap, across); dome = 1 - np.exp(-edge / (wide * 0.13)); return dome * 0.45 - 0.45 - 0.55 * crack + 0.35 * (idn - 0.5), crack, idn


def slag(p, seed):
    """Frozen drips and bubbles: height -1..1 and where the glassy pits are."""
    w = noise.warp(p, 5, 0.05, seed); folds = noise.ridged(w * [1, 0.45, 1], 9, 3, 0.55, seed + 1); f1, _, idn, _ = noise.cells(p, 42, seed + 2, 0.95); pit = (idn > 0.72) * (1 - step(0.16, 0.34, f1)); return folds * 0.7 + 0.3 * noise.soft(p, 24, 2, seed=seed + 3) - 0.9 * pit, pit
