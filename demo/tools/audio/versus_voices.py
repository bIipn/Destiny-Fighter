"""What the Versus voices share: one sound taken apart and put back as somebody else (or something else), and the things that change a voice on its way out."""
import functools
from throat import *
from pieces import _peaks
import fetch


def remake(x, r, seconds=None, pitch=None, size=1.0, rough=0.0, air=0.0, bright=0.0, swell=None, wild=0.02, steady=False, lo=65, hi=620):
    """x comes back with a new length, a new melody and a new body.
    pitch = (Hz, Hz, ...) along the way, or one number to multiply its own melody with. size above 1 = a bigger throat (or a number per octave: (size at 200 Hz, size at 5 kHz)).
    rough = the false cords joining in, air = breath mixed into the tone, bright = how hard he pushes (dB per octave above 450 Hz), swell = loudness ((where 0..1, level), ...), steady = the sound's own ups and downs are taken out first."""
    x = np.ascontiguousarray(x, float); f, t = pyworld.harvest(x, SR, lo, hi, 5.0); f = pyworld.stonemask(x, f, t, SR); sp = pyworld.cheaptrick(x, f, t, SR); ap = pyworld.d4c(x, f, t, SR)
    m = len(f); n = max(8, int((seconds or len(x) / SR) / 0.005)); at = np.linspace(0, m - 1.001, n); i = at.astype(int); w = (at - i)[:, None]
    sp = np.exp(np.log(sp[i] + 1e-16) * (1 - w) + np.log(sp[i + 1] + 1e-16) * w); ap = ap[i] * (1 - w) + ap[i + 1] * w; voiced = (f[i] > 0) & (f[i + 1] > 0); u = np.linspace(0, 1, n)
    if pitch is None or np.isscalar(pitch): line = np.where(voiced, (f[i] * (1 - w[:, 0]) + f[i + 1] * w[:, 0]) * (pitch or 1.0), 0)
    else: line = np.where(voiced | steady, np.interp(u, np.linspace(0, 1, len(pitch)), pitch), 0)
    if steady: k = np.flatnonzero(voiced); e = np.log(sp.sum(axis=1) + 1e-16); sp = sp / np.exp(np.interp(np.arange(n), k, e[k]) if len(k) else e)[:, None]          # the vowel is held level, and an h or an f stays as weak next to it as it was
    if not np.isscalar(size): k = np.linspace(0, SR / 2, sp.shape[1]); size = np.interp(np.log2(np.maximum(k, 50)), np.log2((200, 5000)), size); sp = warp(sp, 1 / size)
    elif size != 1.0: sp = warp(sp, 1 / size)
    if bright: k = np.linspace(0, SR / 2, sp.shape[1]); sp = sp * 10 ** (bright * np.where(voiced, 1, .3)[:, None] * np.log2(np.clip(k, 450, 6000) / 450)[None] / 10)
    if swell is not None: sp = sp * np.interp(u, [p[0] for p in swell], [p[1] for p in swell])[:, None] ** 2
    shake = signal.lfilter([1], [1, -0.8], r.standard_normal(n)) * 0.6; line = line * np.exp(wild * rough * shake + 0.6 * wild * rough * r.standard_normal(n))
    y = pyworld.synthesize(np.ascontiguousarray(line), np.ascontiguousarray(sp + 1e-14), np.ascontiguousarray(np.clip(ap + 0.12 * rough, 0, 1)), SR, 5.0)
    if rough: phase = 2 * np.pi * np.cumsum(np.interp(np.arange(len(y)), np.arange(n) * n_of(0.005), np.maximum(line, 40))) / SR; y = y * (1 + 0.7 * rough * np.sin(phase / 2 + r.uniform(0, 6)) + 0.3 * rough * np.sin(phase / 3 + r.uniform(0, 6)))
    if air: b = high(pyworld.synthesize(np.zeros(n), np.ascontiguousarray(sp + 1e-14), np.ones_like(ap), SR, 5.0), 500, 1); y = y / (np.std(y) + 1e-9) + air * b[:len(y)] / (np.std(b) + 1e-9)
    return y / (np.abs(y).max() + 1e-9)

def nose(x, much=1.0):
    """Said through the nose: a hum low down, a hole where the open mouth would ring, an edge at two and a half thousand."""
    return bell(bell(bell(x, 270, 4 * much, 1.2), 900, -9 * much, 1.0), 2500, 5 * much, 1.6)

def mouthpiece(x, much=1.0):
    """Said round a piece of rubber: the lips can't close and the tongue has no room, so the top is gone and the middle honks."""
    return bell(bell(low(x, 7500 - 4200 * much, 1), 520, 4 * much, 1.1), 1900, -6 * much, 0.9)

def join(*parts):
    """(sound, when, level): each one brought to the same loudness first, then laid together."""
    x = np.zeros(max(n_of(t) + len(p) for p, t, _ in parts))
    for p, t, g in parts:
        if np.abs(p).max() > 1e-9: place(x, p, t, g / np.sqrt(np.mean(p[np.abs(p) > 0.05 * np.abs(p).max()] ** 2)))
    return x / np.abs(x).max()


# ---- For the creatures: real animals and real things, slowed, layered and shaped to the size of their owner

def tape(r, name, start, stop, speed, lo=40, loose=0.04):
    """A stretch of a recording played like a slow tape: below 1 the animal grows, above 1 it shrinks."""
    return respeed(edges(high(load(fetch.path(name)), lo, 3)[n_of(start):n_of(stop)], .004, .03), speed * r.uniform(1 - loose, 1 + loose))

def one_of(r, *spans, **more):
    """The same with (recording, start, stop, speed) picked from a few."""
    return tape(r, *spans[int(r.integers(len(spans)))], **more)

def shaped(x, *points): return x * np.interp(np.linspace(0, 1, len(x)), [p[0] for p in points], [p[1] for p in points])      # loudness over its length: (where 0..1, level)

def bent(x, *points):
    """A tape somebody has his thumb on: (where 0..1, speed)."""
    v = np.interp(np.linspace(0, 1, len(x)), [p[0] for p in points], [p[1] for p in points]); at = np.cumsum(1 / v); return np.interp(np.arange(int(at[-1])), at, x)
def chest(x, hz, much=8):
    """The same sound inside a hollow that rings at this height: a rib cage, a barrel, a boiler."""
    return bell(bell(bell(x, hz, much, 1.5), 2.35 * hz, .7 * much, 1.6), 4.1 * hz, .45 * much, 1.4)

def throb(x, r, hz, depth):
    """Slow pulses, each a little push and a sag: hz can glide (from, to)."""
    n = len(x); f = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, np.size(hz)), np.atleast_1d(hz)) * slow(n / SR + .01, r, 5, .9, 1.1)[:n]; p = np.cumsum(f) / SR % 1; return x * (1 - depth + depth * np.minimum(p / .12, 1) * np.exp(-3.2 * np.maximum(p - .12, 0)) * 1.4)

def jug(r, seconds, line, points, q=14, breath=.35):
    """Breath blown across the mouth of a jug: noise that finds a note, and the noise that doesn't."""
    n = n_of(seconds); f = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(line)), line); w = tilted(seconds, r, 3); tone = sum(g * sweep(w, k * f, q) for k, g in ((1, 1), (2, .5), (3.02, .45), (5.1, .2))); air = band(w, 300, 2600, 1)
    return shaped(tone / np.std(tone) + breath * air / np.std(air), *points) * slow(seconds, r, 14, .7, 1)

def under(x, much=.5, below=130):
    """What you feel in the couch: the same sound an octave down, under itself."""
    y = low(respeed(np.concatenate([x, x[::-1]]), .5)[:len(x)], below, 3); e = np.sqrt(np.convolve(x ** 2, np.ones(1920) / 1920, "same")); y = y * e / (np.std(y) * e.max() + 1e-12); return x + much * y * np.std(x) * 2

@functools.lru_cache(None)
def spots(name, lo, gap, over, count):
    """The loudest separate little hits in a recording: embers, knocks, twigs."""
    x = high(load(fetch.path(name)), lo, 2); at = sorted(_peaks(x, gap, over), key=lambda p: -abs(x[max(0, p - 48):p + 48]).max())[:count]; out = [edges(x[max(0, p - 60):p + n_of(gap)], .0005, gap * .6) for p in at]; return [g / np.abs(g).max() for g in out]

def scatter(r, seconds, bank, rate, speed=(.8, 1.3), power=1.5):
    """Those little hits thrown about: rate = per second, a number or a line of (second, rate)."""
    out = np.zeros(n_of(seconds)); rate = np.interp(clock(seconds), [p[0] for p in rate], [p[1] for p in rate]) if np.ndim(rate) else np.full(len(out), float(rate))
    for i in np.flatnonzero(r.random(len(out)) < rate / SR): place(out, respeed(bank[int(r.integers(len(bank)))], r.uniform(*speed)), i / SR, min(r.pareto(power) + .15, 3) * r.choice([-1, 1]))
    return out

def round_and_round(r, seconds, blend, *layers):
    """A loop: every layer is a function that fills the time it is given."""
    x = sum(g * (lambda y: y / np.std(y))(f(seconds + blend)) for f, g in layers); return seamless(x[:n_of(seconds + blend)], blend)

def pants(name, speed, lo=200):
    """The single breaths of a man who has run, out of a long recording, at the size of somebody else."""
    x = high(load(fetch.path(name)), lo, 3); xs = [respeed(edges(x[n_of(a):n_of(b)], .03, .08), speed) for a, b in ((0, .57), (.57, 1.11), (1.11, 1.66), (1.66, 2.10), (2.10, 2.62), (2.62, 3.10), (3.10, 3.62))]; return [x / np.sqrt(np.mean(x ** 2)) * .1 for x in xs]

def ends(x, into=.004, out=.08): return edges(x, into, out)

def hiss(r, seconds, points, lo=700, hi=5200): x = band(np.resize(load(fetch.path("torch"))[n_of(.02):n_of(.5)], n_of(seconds)), lo, hi, 1); x = x * slow(seconds, r, 30, .75, 1); return shaped(x / np.std(x), *points)

def rows(module, who, floor, *loud):
    """The seven rows of one creature: grunt, effort, hurt, taunt, win, sig and breath, with how loud each is. PICKS in its file says which takes to keep."""
    picks = module.get("PICKS", {}); made = {f"{kind}_{who}": (module[f"{kind}_{who}"], count, lufs, dict(floor=floor, whole=kind == "sig", rate=32000, quality=3, **({"picks": picks[f"{kind}_{who}"]} if f"{kind}_{who}" in picks else {}))) for (kind, count), lufs in zip((("grunt", 4), ("effort", 4), ("hurt", 5), ("taunt", 3), ("win", 2), ("sig", 1)), loud)}
    return {**made, f"breath_{who}": (module[f"breath_{who}"], 1, -21, dict(loop=True, quality=2.5))}
