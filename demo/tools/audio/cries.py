"""Efforts, grunts and hurt noises. All of it starts as a real person: hurt men slowed to the right size, real breath, and coughs and laughs taken apart and put back as somebody straining.    python cries.py [name ...]"""
import functools, itertools, sys
import fetch
from throat import *


@functools.lru_cache(None)
def _taken(name, at, seconds): x = high(load(fetch.path(name)), 70, 3); return world(edges(x[n_of(at):n_of(at + seconds)], 0.004, 0.03))

def cry(piece, r, seconds, pitch, size=1.0, rough=0.5, air=0.35, shut=0.0, push=1.4, hiss=0.0):
    """piece = (recording, start, length). pitch = (Hz, Hz, ...) along the way. size above 1 = a bigger man. rough = tearing, air = breath mixed in, shut = how closed the mouth is, hiss = breath through the teeth in front."""
    f, sp, ap = _taken(*piece); m = len(f); n = max(8, int(seconds / 0.005)); u = np.linspace(0, 1, n); head = min(0.35, 0.05 / seconds); at = np.where(u < head, u / head * 0.22, 0.22 + (u - head) / (1 - head) * 0.72) * (m - 1)
    i = np.clip(at.astype(int), 0, m - 2); w = (at - i)[:, None]; s = np.exp(np.log(sp[i] + 1e-16) * (1 - w) + np.log(sp[i + 1] + 1e-16) * w); a = ap[i] * (1 - w) + ap[i + 1] * w
    s = s / (s.sum(axis=1, keepdims=True) + 1e-16); s = warp(s, 1 / size)                                      # only the colour is borrowed, the loudness is ours
    line = np.interp(u, np.linspace(0, 1, len(pitch)), pitch); shake = signal.lfilter([1], [1, -0.8], r.standard_normal(n)) * 0.6; line = line * np.exp(0.02 * rough * shake + 0.012 * rough * r.standard_normal(n))
    swell = np.interp(u, (0, head * 0.5, head, 0.45, 0.8, 1), (0, 0.8, 1, 0.8, 0.34, 0)) ** 2; voice = np.ascontiguousarray(s * swell[:, None] + 1e-12); quiet = np.zeros(n)
    x = pyworld.synthesize(line, voice, np.ascontiguousarray(np.clip(a + 0.12 * rough, 0, 1)), SR, 5.0); phase = 2 * np.pi * np.cumsum(np.interp(np.arange(len(x)), np.arange(n) * n_of(0.005), line)) / SR
    x = x * (1 + 0.75 * rough * np.sin(phase / 2 + r.uniform(0, 6)) + 0.3 * rough * np.sin(phase / 3 + r.uniform(0, 6)))                                    # the false cords joining in, an octave down
    gust = np.interp(u, (0, head * 0.4, 0.3, 0.7, 1), (0.4, 1, 0.5, 0.45, 0)) ** 2; b = pyworld.synthesize(quiet, np.ascontiguousarray(s * gust[:, None] + 1e-12), np.ones_like(a), SR, 5.0); b = high(b, 500, 1)
    x = x / (np.std(x) + 1e-9) + air * b[:len(x)] / (np.std(b) + 1e-9)
    if shut: k = 900 - 550 * shut; x = (1 - shut) * x + shut * 1.6 * (low(x, k, 2) + 0.25 * band(x, 900, 2600, 1))
    if hiss: q = band(white(seconds, r), 1900, 7500, 1) * np.interp(clock(seconds), (0, 0.012, 0.06, 0.16), (0, 1, 0.35, 0)); x = x + hiss * q[:len(x)] * 1.6
    x = drive(x / np.abs(x).max(), push); return edges(high(x, 70, 2), 0.003, 0.06)


# ---- Who makes which noise.  Pieces: (recording, start, length) of a moment where the voice is sounding

HEAVE = (("laugh1", 3.01, .16), ("throat5", .66, .16), ("laugh3", .36, .21), ("laugh1", 1.53, .19), ("throat1", 4.84, .15))
GUSTS = (("breath_fast", .02, .30), ("breath_fast", 1.12, .30), ("breath_fast", 2.12, .30), ("breath_mid", .14, .36), ("breath_mid", 2.44, .36), ("breath_fast", 3.12, .30))

def some(r, *line, by=0.05): k = r.uniform(1 - by, 1 + by); return tuple(p * k * r.uniform(0.98, 1.02) for p in line)

def gust(r, seconds, speed, bite=5200):
    """A real breath let go all at once, the way people who have been taught to punch breathe."""
    name, at, long = GUSTS[r.integers(len(GUSTS))]; x = respeed(high(load(fetch.path(name)), 160, 3)[n_of(at):n_of(at + long)], speed); x = x[:n_of(seconds)]; e = np.interp(clock(len(x) / SR), (0, 0.006, 0.05, 0.12, seconds), (0, 1, 0.55, 0.22, 0)); flat = x / (np.sqrt(np.convolve(x ** 2, np.ones(960) / 960, "same")) + 1e-6)
    x = flat * e; return bell(x, bite, 5, 0.8) / (np.abs(x).max() + 1e-9)

def mix(a, b, level):
    n = max(len(a), len(b)); x = np.zeros(n); x[:len(a)] += a; x[:len(b)] += level * b; return x

def grunt_boone(r): return cry(HEAVE[r.integers(4)], r, r.uniform(.5, .72), some(r, 130, 146, 124, 82), r.uniform(1.0, 1.05), r.uniform(.65, .95), r.uniform(.2, .45), float(r.choice([0, .4])), 1.9)
def ouch(r, speed, which=(1, 2, 4)):
    """A real man getting hurt, slowed down until he is the right size."""
    k = which[int(r.integers(len(which)))]; x = high(load(fetch.path(f"hurt{k}")), 120, 2)[n_of({1: 0.04, 2: 0.012, 3: 0.004, 4: 0.004}[k]):]; return respeed(edges(x, 0.004, 0.03), speed)
def pain(r, name, pitch, size, long):
    """A real man getting hurt, deeper but no giant. pitch is against the recording, size is his throat against an ordinary man's (1.2 is as big as men get), long is how much longer he takes over it."""
    x = high(load(fetch.path(name)), 110, 2)[n_of(dict(hurt1=0.04, hurt2=0.012, moan1=0.06, moan2=0.02).get(name, 0.004)):]; p = pitch * r.uniform(.96, 1.04); x = sized(respeed(edges(x, 0.004, 0.03), p), 1 / (size * r.uniform(.98, 1.02) * p))
    k = 1 / p / long / r.uniform(.93, 1.07); x = edges(quicker(x, k) if k > 1.03 else x, 0.003, 0.05); return x / np.abs(x).max()
def in_turn(make, *each):
    """Every version starts from another recording."""
    left = itertools.cycle(each); return lambda r: make(r, *next(left))
def huff(r, speed, voice, share):
    """Breath let go on a punch: one real sharp breath, with a little voice caught in it."""
    x = respeed(high(load(fetch.path("breath_man")), 150, 2)[n_of(1.035):], speed); x = edges(x, 0.002, 0.15) * np.exp(-clock(len(x) / SR) / (0.16 / speed)); v = ouch(r, voice, (3, 2, 4))[:len(x)]; return mix(x / np.abs(x).max(), edges(v, 0.012, 0.08) / np.abs(v).max(), share)
def effort_boone(r): return huff(r, r.uniform(1.15, 1.5), r.uniform(.68, .8), r.uniform(.08, .3))
def hurt_boone(r, name, pitch): return mix(pain(r, name, pitch, 1.05, 1.1), np.pad(gust(r, r.uniform(.25, .4), r.uniform(.8, 1), 3000), (n_of(.12), 0)), r.uniform(.05, .16))
def grunt_truck(r): return cry((("throat1", 1.94, .27), ("throat1", 1.16, .16), ("throat5", .66, .16), ("throat3", .23, .24))[r.integers(4)], r, r.uniform(.42, .7), some(r, 100, 118, 88, 60), r.uniform(1.14, 1.2), r.uniform(.6, .85), r.uniform(.25, .45), r.uniform(.45, .65), 1.7)
def effort_truck(r): return huff(r, r.uniform(.8, .98), r.uniform(.5, .58), r.uniform(.25, .5))
def hurt_truck(r, name, pitch): return mix(pain(r, name, pitch, 1.17, 1.3), np.pad(gust(r, r.uniform(.3, .5), r.uniform(.6, .75), 2200), (n_of(.16), 0)), r.uniform(.06, .18))

def choke_boone(r):
    """Forearm across the throat: thin, high, stuck. Air going the wrong way, and again."""
    x = np.zeros(n_of(3)); t = 0.0
    for k in range(int(r.integers(2, 4))):
        v = band(ouch(r, r.uniform(.8, .98)), 380, 2400, 2); T = len(v) / SR; v = v * (0.55 + 0.45 * np.sign(np.sin(2 * np.pi * np.cumsum(28 + 14 * slow(T, r, 8)) / SR)) * slow(T, r, 30)); v = low(v, 3000, 1); place(x, v / np.abs(v).max(), t, r.uniform(.5, .9)); t += T * r.uniform(.8, 1.0)
        b = respeed(high(load(fetch.path("breath_man")), 300, 2)[n_of(1.03):n_of(1.42)], r.uniform(.95, 1.25)); b = bell(b[::-1] if k % 2 == 0 else b, r.uniform(1300, 1900), 9, 1.4) * (0.4 + 0.6 * slow(len(b) / SR, r, 34)); place(x, edges(b, .05, .05) / np.abs(b).max(), t, r.uniform(.35, .6)); t += len(b) / SR * r.uniform(.85, 1.05)
    return x[:n_of(t + .02)]


TABLE = {
    "grunt_boone": (grunt_boone, 6, -20, dict(floor=70, picks=(2, 3, 5, 8, 11, 13))), "effort_boone": (effort_boone, 7, -22, dict(floor=70, picks=(4, 8, 9, 11, 13, 14, 18))), "hurt_boone": (in_turn(hurt_boone, ("hurt1", .76), ("moan3", 1.5), ("hurt2", .7), ("moan2", 1.15), ("moan1", .95), ("hurt1", .67), ("hurt2", .77), ("hurt4", .72)), 8, -19, dict(floor=70, picks=(3, 2, 3, 1, 2, 2, 2, 0))), "choke_boone": (choke_boone, 3, -22, dict(floor=70)),
    "grunt_truck": (grunt_truck, 6, -19, dict(floor=50, picks=(1, 3, 5, 15, 16, 18))), "effort_truck": (effort_truck, 6, -20, dict(floor=50, picks=(2, 10, 11, 16, 18, 19))), "hurt_truck": (in_turn(hurt_truck, ("hurt1", .62), ("moan1", .78), ("hurt2", .57), ("moan2", .9), ("hurt4", .64), ("moan3", 1.2), ("hurt1", .56), ("hurt2", .65)), 8, -18, dict(floor=50, picks=(5, 5, 2, 3, 2, 2, 4, 0))),
}

if __name__ == "__main__": build(TABLE, sys.argv[1:])
