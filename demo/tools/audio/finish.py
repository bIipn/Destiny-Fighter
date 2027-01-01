"""The last steps for every spoken line, whether it was made here or recorded on a phone: where the person stands, how loud they are, clean ends."""
from kit import *

FAR = "holler hype scream rowdy jeer arguing desperate furious laughing thrilled betrayed everybody joy heartbroken amazed".split(); CLOSE = "quiet low soft gentle aside".split()
def mood(how):
    """far = across the lot, talk = a step away, close = at your ear. Read from the "how to say it" column of voice.txt."""
    return "far" if any(w in how for w in FAR) else "close" if any(w in how for w in CLOSE) else "talk"

def trim(x, floor=-46, keep=0.02):
    e = np.sqrt(np.convolve(x ** 2, np.ones(480) / 480, "same")); on = np.flatnonzero(e > e.max() * db(floor)); return x[max(0, on[0] - n_of(keep)):on[-1] + n_of(keep)] if len(on) else x

def press(x, amount=2.0, attack=0.004, release=0.09, target=-20):
    """Even out loud and soft, the way a raised voice sits at one level."""
    e = np.sqrt(_follow(x ** 2, np.exp(-1 / (attack * SR)), np.exp(-1 / (release * SR)))) + 1e-9; e = e / np.sqrt(np.mean(x ** 2)) * db(target); g = np.where(e > db(target), (e / db(target)) ** (1 / amount - 1), 1); return x * g

@njit(cache=True)
def _follow(p, a, b):
    y = np.empty_like(p); e = 0.0
    for i in range(len(p)): k = a if p[i] > e else b; e = p[i] + (e - p[i]) * k; y[i] = e
    return y

# How loud real people are at each pitch when they talk quietly, talk over a parking lot, and holler: dB per Hz at 125, 250, 500, 1000, 2000, 4000 and 8000 Hz (ANSI S3.5, normal, raised, and between loud and shouted)
REAL = dict(close=(35, 34.8, 34.3, 25, 17.3, 9.3, 1.1), talk=(37, 39, 40.2, 33.9, 25.3, 16.8, 5.1), far=(34, 42, 47, 46.7, 39.4, 29.9, 16))

def tone(x, feel):
    """(pitches, how many dB each would have to change) to bring a voice to where a real one is at that effort."""
    f, _, s = signal.stft(x, SR, nperseg=2048, noverlap=1024); p = np.abs(s) ** 2; e = p.sum(0); p = p[:, e > e.max() * 0.002].mean(1); at = 125 * 2 ** np.arange(0, 6.01, 1 / 3)
    has = np.array([10 * np.log10(p[(f >= c / 1.42) & (f < c * 1.42)].mean() + 1e-20) for c in at]); off = np.interp(np.log2(at / 125), np.arange(7), REAL[feel]) - has; return at, off - np.median(off[(at > 350) & (at < 3500)])

def dull(x, feel): at, off = tone(x, feel); return float(np.sqrt(np.mean(off[(at > 200) & (at < 4500)] ** 2)))

def natural(x, feel, share=1.0):
    """Mend the tone. Without this a deep voice is all chest, and on a phone, which can't play the chest, nothing is left of it."""
    at, off = tone(x, feel); gain = share * np.clip(0.85 * off, np.where(at < 260, -16, -10), np.where(at < 200, 0, np.where(at > 5000, 5, 11)))
    ir = np.fft.irfft(db(np.interp(np.log2(np.maximum(np.fft.rfftfreq(2048, 1 / SR), 20) / 125), np.log2(at / 125), gain))); return signal.oaconvolve(x, np.roll(ir, 1024) * np.hanning(2048))[1024:1024 + len(x)]

def still(x, under=-37, most=14):
    """Less hiss between the words."""
    e = np.sqrt(_follow(shelf(x, 1800, 9) ** 2, np.exp(-1 / (0.002 * SR)), np.exp(-1 / (0.03 * SR)))); g = np.clip(20 * np.log10(e / np.percentile(e, 95) + 1e-9) - under, -most, 0); w = np.hanning(961); return x * db(np.convolve(np.pad(g, 480, mode="edge"), w / w.sum(), "valid"))

def across(x):
    """Hollered over a crowd: throat pressed, a slap off the building behind."""
    x = still(natural(high(x, 150, 2), "far")); x = drive(press(x / (np.abs(x).max() + 1e-9), 2.6, 0.003, 0.07), 1.7); wall = signal.oaconvolve(low(high(x, 250), 3600), lot(0.3, rng(77), 0.3, 0.075, 2600))
    out = np.zeros(len(wall)); out[:len(x)] = x; return edges(out + 0.1 * wall / np.std(wall) * np.std(x), 0.003, 0.08)
def beside(x): x = still(bell(natural(high(x, 80, 2), "talk"), 3000, 2, 0.7)); return press(x / np.abs(x).max(), 1.8)
def hushed(x): x = still(bell(natural(high(x, 70, 2), "close"), 3000, 2, 0.7)); return press(x / np.abs(x).max(), 1.5)

def finish(x, feel):
    """Dry speech in, a finished line out: placed, levelled, ten quiet milliseconds before it and fifty after."""
    x = dict(far=across, talk=beside, close=hushed)[feel](x); return level(edges(np.pad(x, (n_of(0.01), n_of(0.05))), 0.004, 0.04), dict(far=-14.5, talk=-18, close=-19.5)[feel])

def mend(x, feel, share=1.0):
    """For a line that was finished long ago and is worth keeping: only its tone and its hiss, at the same length, so its mouth movements still fit."""
    return level(edges(still(natural(x, feel, share)), 0.004, 0.04), dict(far=-14.5, talk=-18, close=-19.5)[feel])

def main(argv):
    """finish.py <folder with .ogg lines> <share 0 to 1> line...      mends these lines of voice.txt and writes them to assets/audio/voice"""
    import mouths
    for name, _, _, how, _ in mouths.script():
        if name in argv[2:]: save(os.path.join("voice", name), mend(load(os.path.join(argv[0], name + ".ogg")), mood(how), float(argv[1])), 5, rate=32000); print(name)

if __name__ == "__main__": main(sys.argv[1:])
