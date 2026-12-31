"""Breath, heart and ears.      python body.py [name ...]"""
import sys
from pieces import *


# Whole breaths, in and out, as they were taken: the quieter, duller half is the air going in, the louder, brighter one is the air coming out. (recording, start and end of each pair)
MID = ("breath_mid", ((1.36, 3.28), (3.28, 4.82)))
FAST = ("breath_fast", ((0.0, 1.10), (1.10, 1.92), (1.92, 2.74), (2.74, 3.46), (3.46, 4.16), (4.16, 4.80)))
MAN = ("breath_man", ((0.04, 1.60),))
NOSE = ("breath_nose1", ((1.66, 3.72), (0.10, 1.76)))
NOSE2 = ("breath_nose2", ((1.68, 3.72), (0.30, 1.78)))

def _breaths(name, pairs, speed, lo=200):
    """Pairs cut out of a recording and played slower for a bigger chest. The rumble goes, and most of the hiss between the breaths, but never all of it: air is not silent."""
    x = high(load(fetch.path(name)), lo, 4); e = low(np.abs(x), 12, 2).clip(1e-6); x = x * np.clip(e / (0.09 * e.max()), 0.25, 1); return [(lambda b: b / np.sqrt(np.mean(b ** 2)))(respeed(edges(x[n_of(a):n_of(b)], 0.04, 0.09), speed)) for a, b in pairs]

def longer(x, times, r):
    """The same breath, taking its time: small overlapping bits, laid out further apart. Works because breath is noise."""
    g, hop = n_of(0.045), n_of(0.009); w = np.hanning(g); out = np.zeros(int(len(x) * times) + g)
    for i in range(0, len(out) - g, hop): a = int(np.clip(i / times + r.integers(-240, 240), 0, len(x) - g)); out[i:i + g] += x[a:a + g] * w
    return out[:int(len(x) * times)] / np.sqrt(np.sum(w[::hop] ** 2))

def breathing(r, seconds, takes, gap=(0.0, 0.1), uneven=0.14):
    """One take after another, in a new order each round and never the same one twice running. gap = how long he waits before the next. The loop ends where a breath ends, and what is left of that one runs on under the first."""
    x = np.zeros(n_of(seconds + 9)); t = 0.0; order = []; first = last = -1
    while t < seconds or last == first:
        if not order:
            order = list(r.permutation(len(takes)))
            if order[0] == last: order = order[1:] + order[:1]
        last = order.pop(0); first = last if first < 0 else first; b = respeed(takes[last], r.uniform(0.95, 1.05)); place(x, b, t, r.uniform(1 - uneven, 1 + uneven)); t += len(b) / SR - 0.07 + r.uniform(*gap)
    n = n_of(t); x[:len(x) - n] += x[n:]; return x[:n]

def breath_calm(r): return low(breathing(r, 12.0, _breaths(*NOSE, 0.95) + _breaths(*NOSE2, 0.95), (0.1, 0.4)), 6500, 1)

def breath_hard(r):
    """Boone with nothing left: quick and high in the chest, a longer one now and then."""
    return shelf(breathing(r, 11.0, _breaths(*FAST, 0.9) + _breaths(*MID, 1.05)), 6500, -2)

def breath_truck(r):
    """The same trouble in 280 pounds: a third slower, and from further down."""
    big = [longer(b, 1.3, r) for b in _breaths(*FAST, 0.83, 150) + _breaths(*MID, 0.88, 150)] + _breaths(*MAN, 0.84, 150); return bell(breathing(r, 14.0, big, (0.0, 0.12)), 360, 2.5, 0.8)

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
