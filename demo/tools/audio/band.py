"""The instruments: strings that are really plucked, reeds that really breathe, and drums. No samples."""
from kit import *

STEPS = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
def hz(note):
    """'A2' or 'F#4' or 'Bb3' or a midi number, to Hz."""
    if isinstance(note, str): m = STEPS[note[0]] + {"#": 1, "b": -1}.get(note[1], 0) + 12 * (int(note[-1]) + 1)
    else: m = note
    return 440.0 * 2 ** ((m - 69) / 12)

@njit(cache=True)
def _string(n, f, exc, t60, dull, stiff):
    """One string: a loop of delay with a little loss each time round. f can move, so it can be bent and slid."""
    size = 4096; line = np.zeros(size); out = np.zeros(n); w = 0; z = 0.0; ap = np.zeros(4); m = len(exc)
    for i in range(n):
        d = SR / f[i] - dull - 1.0 - 4 * (1 - stiff) / (1 + stiff) * (1 if stiff > 0 else 0); j = int(d); u = d - j; a, b, c, e = line[(w - j + 1) % size], line[(w - j) % size], line[(w - j - 1) % size], line[(w - j - 2) % size]
        x = b + 0.5 * u * (c - a + u * (2 * a - 5 * b + 4 * c - e + u * (3 * (b - c) + e - a))); y = (1 - dull) * x + dull * z; z = x
        if stiff > 0:
            for k in range(4): v = stiff * y + ap[k]; ap[k] = y - stiff * v; y = v
        y *= 10 ** (-3 / (f[i] * t60)); y += exc[i] if i < m else 0.0; w = (w + 1) % size; line[w] = y; out[i] = y
    return out

def pluck(seconds, f, r, t60=4.0, dull=0.25, where=0.18, pick=0.0006, pickup=0.0, stiff=0.0, grit=0.12):
    """A plucked string. dull 0..0.5 = how fast the brightness dies, where = how far along it is plucked, pick = seconds of contact (short is bright), pickup = where an electric pickup listens (0 = none)."""
    n = n_of(seconds); f = np.broadcast_to(np.asarray(f, float), n).copy(); f0 = f[0]; m = int(SR / f0); w = max(3, int(pick * SR)); e = np.zeros(2 * m + w); e[:w] += np.hanning(w + 2)[1:-1]; k = max(1, int(where * m)); e[k:k + w] -= np.hanning(w + 2)[1:-1]
    e[:m] += grit * low(r.standard_normal(m), min(9000, 1.5 / pick)) * np.exp(-np.arange(m) / (0.4 * m)); a = _string(n, f * 1.00012, e, t60, dull, stiff); b = _string(n, f * (1 - 0.00035), e, t60 * 0.45, dull, stiff); x = 0.62 * a + 0.38 * b
    if pickup: d = int(pickup * SR / f0); x = x - 0.85 * np.concatenate([np.zeros(d), x[:-d]])
    return high(x, 0.55 * f0, 1)

def box(x, r, modes, dry=0.6):
    """The hollow body of the instrument answering."""
    t = clock(0.18); ir = np.zeros(len(t)); ir[0] = dry
    for f, q, a in modes: ir += a * np.sin(2 * np.pi * f * t) * np.exp(-np.pi * f / q * t) * 2 * np.pi * f / SR
    return fold(x, ir)[:len(x)]

BAJO = ((98, 14, 0.7), (187, 18, 0.9), (262, 20, 0.6), (391, 22, 0.5), (545, 25, 0.45), (820, 28, 0.35), (1240, 30, 0.25), (2100, 30, 0.2), (3100, 28, 0.15))

@njit(cache=True)
def _reeds(out, f, amps, env, phase, vib):
    n = len(out)
    for k in range(len(amps)):
        w = 2 * np.pi * f * (k + 1) / SR; p = phase * (k + 1) * 1.7
        if w > 2.6: break
        for i in range(n): p += w * vib[i]; e = env[i]; out[i] += amps[k] * np.sin(p) * e * (1.0 if k < 3 else (0.35 + 0.65 * e) if k < 8 else e)

def reed(seconds, f, r, loud=1.0, wet=11.0, reeds=3, attack=0.016):
    """One accordion button: two or three steel reeds, never quite in tune with each other, blown by a bellows. wet = cents between them."""
    n = n_of(seconds); t = clock(seconds); x = np.zeros(n); rise = attack * r.uniform(0.8, 1.4); env = np.minimum(t / rise, 1) ** 1.3 * np.clip((seconds - t) / 0.022, 0, 1) * loud
    for k in range(reeds):
        cents = ((0, wet, -wet * 0.8)[k]) + r.normal(0, 0.7); a = np.array([m ** -0.72 for m in range(1, 34)]) * np.exp(r.normal(0, 0.16, 33)); a[1] *= 0.8; a[3] *= 0.75; a[5] *= 0.8
        _reeds(x, f * 2 ** (cents / 1200), a, env, r.uniform(0, 6), 1 - 0.004 * np.exp(-t / 0.018) + 0.0004 * np.sin(2 * np.pi * 5 * t))
    click = band(white(min(0.02, seconds), r), 900, 4200, 1) * np.exp(-clock(min(0.02, seconds)) / 0.003); x[:len(click)] += 0.2 * loud * click; x += 0.018 * loud * band(r.standard_normal(n), 1500, 7000, 1) * env; return x / (1.9 * reeds)

def kick(r, deep=52): return drop(0.3, 125, deep, 0.018, 0.2, 0.002) + 0.12 * band(white(0.3, r), 900, 3500, 1) * fall(0.3, 0.012)
def snare(r, ring=0.13): return 0.5 * struck(0.25, ((188, 0.09, 1), (331, 0.06, 0.6), (472, 0.04, 0.3)), r, 0.03) + 0.5 * band(white(0.25, r), 1300, 9000, 1) * fall(0.25, ring) / 1.5
def hat(r, ring=0.05):
    t = clock(0.2); x = sum(np.sign(np.sin(2 * np.pi * f * t + r.uniform(0, 6))) for f in (2137, 3091, 4327, 5179, 6217, 7411)); return high(x, 6800, 3) * fall(0.2, ring) * 0.25

def bigsky(seconds, r, dark=2600, early=0.045, floor=150):
    """A very large, very empty outdoors: stereo, nothing for a moment, then a long soft tail that loses its highs as it goes."""
    n = n_of(seconds * 1.2); t = clock(seconds * 1.2); out = np.zeros((n, 2))
    for side in (0, 1):
        x = np.zeros(n)
        for lo, hi, rt in ((floor, 400, 1.0), (400, 1100, 0.86), (1100, 2600, 0.6), (2600, 6500, 0.32)): x += band(r.standard_normal(n), lo, hi, 1) * np.exp(-6.91 * t / (seconds * rt)) * (1 if lo < dark else 0.5)
        x *= np.clip((t - early) / 0.12, 0, 1); out[:, side] = x
        for k in range(6): i = int(r.uniform(early * 0.6, 0.32) * SR); out[i, side] += r.choice([-1, 1]) * r.uniform(1.5, 4) * np.exp(-3 * i / SR)
    return out / np.sqrt(np.sum(out ** 2, axis=0)).mean()

def spread(x, pan):
    """Mono to a place between the speakers, -1 to 1."""
    a = (pan + 1) * np.pi / 4; return np.stack([np.cos(a) * x, np.sin(a) * x], 1)

def lay(out, x, at, level=1.0):
    i = n_of(at); m = min(len(x), len(out) - i)
    if m > 0: out[i:i + m] += level * x[:m]

def around(x, n):
    """Fold what rings on past the end back over the start, so the loop has no seam."""
    y = x[:n].copy(); tail = x[n:]
    while len(tail): m = min(len(tail), n); y[:m] += tail[:m]; tail = tail[m:]
    return y
