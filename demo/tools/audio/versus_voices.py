"""What the Versus voices share: one sound taken apart and put back as somebody else (or something else), and the things that change a voice on its way out."""
from throat import *


def remake(x, r, seconds=None, pitch=None, size=1.0, rough=0.0, air=0.0, bright=0.0, swell=None, wild=0.02, steady=False, lo=65, hi=620):
    """x comes back with a new length, a new melody and a new body.
    pitch = (Hz, Hz, ...) along the way, or one number to multiply its own melody with. size above 1 = a bigger throat (or a number per octave: (size at 200 Hz, size at 5 kHz)).
    rough = the false cords joining in, air = breath mixed into the tone, bright = how hard he pushes (dB per octave above 450 Hz), swell = loudness ((where 0..1, level), ...), steady = the sound's own ups and downs are taken out first."""
    x = np.ascontiguousarray(x, float); f, t = pyworld.harvest(x, SR, lo, hi, 5.0); f = pyworld.stonemask(x, f, t, SR); sp = pyworld.cheaptrick(x, f, t, SR); ap = pyworld.d4c(x, f, t, SR)
    m = len(f); n = max(8, int((seconds or len(x) / SR) / 0.005)); at = np.linspace(0, m - 1.001, n); i = at.astype(int); w = (at - i)[:, None]
    sp = np.exp(np.log(sp[i] + 1e-16) * (1 - w) + np.log(sp[i + 1] + 1e-16) * w); ap = ap[i] * (1 - w) + ap[i + 1] * w; voiced = (f[i] > 0) & (f[i + 1] > 0); u = np.linspace(0, 1, n)
    if pitch is None or np.isscalar(pitch): line = np.where(voiced, (f[i] * (1 - w[:, 0]) + f[i + 1] * w[:, 0]) * (pitch or 1.0), 0)
    else: line = np.where(voiced | steady, np.interp(u, np.linspace(0, 1, len(pitch)), pitch), 0)
    if steady: sp = sp / (sp.sum(axis=1, keepdims=True) + 1e-16)
    if not np.isscalar(size): k = np.linspace(0, SR / 2, sp.shape[1]); size = np.interp(np.log2(np.maximum(k, 50)), np.log2((200, 5000)), size); sp = warp(sp, 1 / size)
    elif size != 1.0: sp = warp(sp, 1 / size)
    if bright: k = np.linspace(0, SR / 2, sp.shape[1]); sp = sp * (10 ** (bright * np.log2(np.clip(k, 450, 6000) / 450) / 10))[None]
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
    for p, t, g in parts: place(x, p, t, g / (np.sqrt(np.mean(p[np.abs(p) > 0.05 * np.abs(p).max()] ** 2)) + 1e-9))
    return x / np.abs(x).max()
