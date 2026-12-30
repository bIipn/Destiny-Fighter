"""Breath, heart and ears.      python body.py [name ...]"""
import sys
from pieces import *


def _breaths(name, cuts, speed, lo=130):
    """One recording cut at its quiet moments into whole breaths, played slower for a bigger chest."""
    x = high(load(fetch.path(name)), lo, 3); return [respeed(edges(x[n_of(a):n_of(b)], 0.03, 0.06), speed) for a, b in cuts]

SLOW = ("breath_slow", ((0.02, 1.72), (1.72, 3.32), (3.32, 4.92)))
MID = ("breath_mid", ((0.12, 1.36), (1.36, 2.42), (2.42, 3.30), (3.30, 4.08), (4.08, 4.86)))
FAST = ("breath_fast", ((0.0, 0.57), (0.57, 1.11), (1.11, 1.66), (1.66, 2.10), (2.10, 2.62), (2.62, 3.10), (3.10, 3.62), (3.62, 4.10), (4.10, 4.60)))
NOSE = ("breath_nose1", ((0.35, 1.95), (1.95, 3.95)))
NOSE2 = ("breath_nose2", ((0.30, 1.75), (1.75, 3.75)))

def breathing(r, seconds, takes, gap, uneven=0.18, blend=0.25):
    """Whole breaths in a new order until the loop is full. No breath follows itself."""
    n = n_of(seconds + blend); x = np.zeros(n + n_of(3)); t = 0.05; last = -1
    while t < seconds + blend:
        k = int(r.integers(len(takes)))
        if k == last: continue
        last = k; b = respeed(takes[k], r.uniform(0.96, 1.05)); place(x, b, t, r.uniform(1 - uneven, 1 + uneven)); t += len(b) / SR * 0.97 + r.uniform(*gap)
    return seamless(x[:n], blend)

def breath_calm(r):
    x = breathing(r, 12.0, _breaths(*NOSE, 0.95) + _breaths(*NOSE2, 0.95), (0.25, 0.7)); return low(x, 6500, 1)

def breath_hard(r):
    m = _breaths(*MID, 1.0); f = _breaths(*FAST, 0.97); s = _breaths(*SLOW, 1.05); return shelf(breathing(r, 11.0, m + f[:6] + m[:3] + s[:1], (0.0, 0.1)), 6000, -3)

def breath_truck(r):
    x = breathing(r, 13.0, _breaths(*SLOW, 0.74, 150) + _breaths(*MID, 0.72, 150), (0.05, 0.3)); chest = band(tilted(len(x) / SR, r, 3), 70, 170, 1); e = low(np.abs(x), 7, 2); chest = chest / np.std(chest) * np.maximum(e, 0)
    return shelf(bell(x + 0.55 * chest, 420, 3, 0.9), 4200, -5)

def heart(r):
    """Your own pulse, from the inside: eight real beats, brought closer together. A phone can't play a thump that low, so every thump also knocks a little higher up."""
    x = high(load(fetch.path("heart")), 28, 2); starts = [0.17 + 1.0 * k for k in range(8)]; every = 0.70; out = np.zeros(n_of(8 * every) + n_of(0.6))
    for k, i in enumerate(r.permutation(8)): b = x[n_of(starts[i]):n_of(starts[i] + 0.62)]; place(out, edges(b, 0.02, 0.08), k * every + 0.02 + r.uniform(-0.008, 0.008), r.uniform(0.92, 1.05) / np.abs(b).max())
    n = n_of(8 * every); out[:n_of(0.6)] += out[n:]; x = drive(bell(out[:n], 58, 6, 0.9), 1.4); x = low(x + felt(x, 0.8, 28, 120), 900, 1)
    beat = low(x, 130, 2); beat /= np.abs(beat).max(); knock = band(np.tanh(24 * beat + 0.35), 300, 2000, 2) * low(np.abs(beat), 30, 1); return x + 0.5 * np.abs(x).max() * knock / np.abs(knock).max()

def ringing(r):
    """What is left in your ears after a big one."""
    T = 3.2; t = clock(T); x = sum(a * np.sin(2 * np.pi * f * t + r.uniform(0, 6)) * np.exp(-t / d) for f, a, d in ((3420, 1, 0.95), (3433, 0.6, 0.9), (5120, 0.35, 0.6), (6870, 0.15, 0.45)))
    dull = low(tilted(T, r, 5), 300, 2); return (x * np.minimum(t / 0.05, 1) + 0.5 * dull / np.std(dull) * np.exp(-t / 0.4) * np.minimum(t / 0.02, 1)) * np.clip((T - t) / 0.6, 0, 1)


TABLE = {
    "breath_calm": (breath_calm, 1, -30, dict(loop=True, quality=4)), "breath_hard": (breath_hard, 1, -20, dict(loop=True, quality=4)), "breath_truck": (breath_truck, 1, -21, dict(loop=True, quality=4)),
    "heart": (heart, 1, -22, dict(loop=True, quality=4)), "ring": (ringing, 1, -28),
}

if __name__ == "__main__": build(TABLE, sys.argv[1:])
