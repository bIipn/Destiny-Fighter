"""Small real things cut out of the open recordings: single stones, single slaps of skin on skin, single breaths."""
import functools
import numpy as np
from kit import *
import fetch


def piece(name, start=0, stop=99, lo=60):
    """A stretch of a recording, in seconds, with its rumble gone and soft ends."""
    return edges(high(load(fetch.path(name)), lo, 2)[n_of(start):n_of(stop)], 0.001, 0.01)

def _peaks(x, gap, over, look=0.004):
    """Moments where something hits: louder than its surroundings by this many dB."""
    e = np.sqrt(np.convolve(x ** 2, np.ones(24) / 24, "same")); w = n_of(look); around = np.sqrt(np.convolve(x ** 2, np.ones(8 * w) / (8 * w), "same")); g = n_of(gap); out = []; i = w
    while i < len(x) - w:
        if e[i] > around[i] * db(over) and e[i] == e[max(0, i - g):i + g].max(): out.append(i); i += g
        else: i += 1
    return out

@functools.lru_cache(None)
def stones():
    """A few hundred single stones, each a few milliseconds long, from dull to bright."""
    out = []
    for name, hp in (("stones1", 400), ("stones2", 400), ("stones3", 400), ("stones4", 300), ("stones5", 300), ("gravel1", 500), ("gravel2", 500)):
        x = high(load(fetch.path(name)), hp, 2)
        for p in _peaks(x, 0.0025, 5.0):
            a = max(0, p - 30); g = x[a:a + 480].copy()
            if len(g) < 480: continue
            g *= np.minimum(np.arange(480) / 12, 1) * np.exp(-np.arange(480) / 110); m = np.abs(g).max(); s = np.abs(np.fft.rfft(g, 1024)) ** 2; f = np.fft.rfftfreq(1024, 1 / SR)
            c = float((s * f).sum() / s.sum())
            if m > 1e-3 and c > 1100: out.append((c, g / m))
    out.sort(key=lambda s: s[0]); return [g for _, g in out]

@njit(cache=True)
def _lay(out, bank, at, which, speed, amp):
    n = len(out); m = bank.shape[1]
    for k in range(len(at)):
        p = 0.0; i = at[k]; g = bank[which[k]]
        while p < m - 1 and i < n:
            j = int(p); f = p - j; out[i] += amp[k] * (g[j] * (1 - f) + g[j + 1] * f); p += speed[k]; i += 1

def gravel(seconds, r, rate, size=1.0, spread=0.45, bright=(0.0, 1.0), power=1.8, level=None):
    """Real stones knocking against each other. rate = knocks per second (number or curve); size 1 = pea gravel, 2 = pebbles twice as big; bright picks from dull (0) to sharp (1)."""
    bank = np.stack(stones()); n = n_of(seconds); rate = np.broadcast_to(np.asarray(rate, float), n); at = np.flatnonzero(r.random(n) < rate / SR); k = len(at); out = np.zeros(n)
    if not k: return out
    size = np.broadcast_to(np.asarray(size, float), n)[at]; which = (len(bank) * (bright[0] + (bright[1] - bright[0]) * r.random(k))).astype(np.int64).clip(0, len(bank) - 1)
    speed = np.exp(r.normal(0, spread, k)) / size; amp = np.minimum(0.2 + r.pareto(power, k), 7) * r.choice([-1.0, 1.0], k) * np.sqrt(np.clip(1 / speed, 0.4, 2.5))
    if level is not None: amp = amp * np.asarray(level)[at]
    _lay(out, bank, at.astype(np.int64), which, speed, amp); return out

def ground(r, weight=1.0, loose=0.1):
    """How hard-packed caliche answers a knock: a direct copy plus short, dull resonances. weight lengthens and deepens them."""
    t = clock(0.09); ir = np.zeros(len(t)); ir[0] = 1
    for f, d, a in ((86, 0.05, 0.003), (142, 0.04, 0.005), (228, 0.03, 0.008), (355, 0.02, 0.012), (560, 0.013, 0.016), (870, 0.008, 0.02)):
        f *= (1 + loose * r.uniform(-1, 1)) / weight ** 0.35; ir += weight * a * np.sin(2 * np.pi * f * t) * np.exp(-6.91 * t / (d * weight))
    return ir

@functools.lru_cache(None)
def slaps():
    """Single slaps of skin on skin."""
    out = []
    for name in ("claps1", "claps2", "claps3", "claps4"):
        x = high(load(fetch.path(name)), 90, 2)
        for p in _peaks(x, 0.09, 9.0, 0.02):
            a = max(0, p - 60); g = x[a:a + n_of(0.09)].copy()
            if len(g) < n_of(0.09) or np.abs(g).max() < 0.08: continue
            g *= np.minimum(np.arange(len(g)) / 20, 1) * np.exp(-np.arange(len(g)) / n_of(0.028)); out.append(g / np.abs(g).max())
    return out

def slap(r, speed=1.0): s = slaps(); return respeed(s[int(r.integers(len(s)))], speed)

@functools.lru_cache(None)
def hits():
    """Real blows, each starting on its first contact, with the wind of the fist on the microphone taken out."""
    out = {}
    for name in [n for n in fetch.CLIPS if n.startswith(("punch", "smack", "thud", "panel", "door", "trunk"))]:
        x = load(fetch.path(name)); e = np.abs(high(x, 300, 2)); x = high(x, 200 if name.startswith("smack") else 46, 2)[max(0, int(np.argmax(e > 0.18 * e.max())) - 24):]; out[name] = edges(x / np.abs(x).max(), 0.0004, min(0.08, len(x) / SR / 3))
    return out

def hit(r, names, slowest=0.95, fastest=1.08):
    """One of the named blows (a start is enough: "punch"), a little slower or faster each time."""
    names = [n for n in hits() if n.startswith(tuple(names.split()))]; return respeed(hits()[names[int(r.integers(len(names)))]], r.uniform(slowest, fastest))

# When each real step starts and ends in the two gravel recordings: the crushing part alone, and the whole step with its stones settling.
STEPS = (("gravel1", ((.53, .72, .98), (1.24, 1.38, 1.62), (2.62, 2.79, 3.02), (3.29, 3.42, 3.64), (3.99, 4.10, 4.36))), ("gravel2", ((2.79, 2.97, 3.16), (4.21, 4.36, 4.62), (1.40, 1.52, 1.76), (3.52, 3.66, 3.90))))

def _cut(whole):
    for name, spans in STEPS:
        x = high(high(load(fetch.path(name)), 260, 2), 160, 2) if not whole else high(high(load(fetch.path(name)), 200, 2), 120, 2)
        for a, b, c in spans: yield x[n_of(a):n_of(c if whole else b)]

@functools.lru_cache(None)
def footfalls():
    """The crushing part of each real step on gravel, wind removed."""
    return [g / (np.sqrt(np.mean(g ** 2)) + 1e-9) for g in _cut(False)]

@functools.lru_cache(None)
def footsteps(close=False):
    """Each real step from its first contact until the last stone has settled. close = the set recorded with the microphone at the boots."""
    out = []
    for g in _cut(True) if not close else [high(load(fetch.path(f"step{k}")), 120, 3) for k in range(1, 11)]: e = np.abs(edges(g, 0.004, 0.12)); g = edges(g[max(0, int(np.argmax(e > 0.16 * e.max())) - 90):], 0.0015, 0.1); out.append(g / np.std(g[:n_of(0.15)]))
    return out

def slivers(source, seconds, r, push, speed, bit):
    """Any length of a real texture: random slivers of short recordings laid over each other. push = how hard, per sample; bit = shortest and longest sliver."""
    n = n_of(seconds); out = np.zeros(n + n_of(bit[1]) + 2); t = 0.0; speed = np.broadcast_to(np.asarray(speed, float), n)
    while t < seconds:
        g = source[int(r.integers(len(source)))]; i = n_of(t); s = speed[min(i, n - 1)] * np.exp(r.normal(0, 0.12)); w = min(n_of(r.uniform(*bit)), int((len(g) - 2) / s)); a = int(r.integers(0, max(1, len(g) - int(w * s) - 1)))
        out[i:i + w] += np.interp(np.arange(w) * s + a, np.arange(len(g)), g) * np.hanning(w) ** 0.5 * r.choice([-1, 1]) * r.uniform(0.6, 1.25); t += w / SR * r.uniform(0.4, 0.6)
    return out[:n] * push

def crushing(seconds, r, push, speed=1.0, bit=(0.045, 0.09)):
    """Gravel being crushed for as long as you like."""
    return slivers(footfalls(), seconds, r, push, speed, bit)

@functools.lru_cache(None)
def fabric():
    """Heavy cloth sliding over itself: the even middle of two curtain recordings."""
    out = []
    for name, a, b in (("curtain1", 0.17, 0.47), ("curtain2", 0.13, 0.46)): x = high(load(fetch.path(name)), 220, 2)[n_of(a):n_of(b)]; e = np.sqrt(low(x ** 2, 14, 1).clip(1e-9)); x = x / np.maximum(e, 0.3 * e.max()); out.append(x / np.std(x))
    return out

def rustle(r, seconds, lo=350, hi=6000, busy=9, speed=1.0):
    """Cotton and denim moving: it swells and sinks, and never clicks."""
    t = clock(seconds); shape = np.sin(np.pi / 2 * np.minimum(t / (0.25 * seconds), 1)) ** 1.5 * np.clip((seconds - t) / (0.6 * seconds), 0, 1) ** 1.2; x = slivers(fabric(), seconds, r, shape * (0.35 + 0.65 * slow(seconds, r, busy)), speed, (0.05, 0.12)); return band(x, lo, hi, 1)
