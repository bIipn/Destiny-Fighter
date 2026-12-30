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

def across(x):
    """Hollered over a crowd: chest out of the way, throat pressed, a slap off the building behind."""
    x = bell(bell(high(x, 170, 2), 1000, 3, 0.8), 2900, 4.5, 0.8); x = drive(press(x / (np.abs(x).max() + 1e-9), 2.6, 0.003, 0.07), 1.7); wall = signal.oaconvolve(low(high(x, 250), 3600), lot(0.3, rng(77), 0.3, 0.075, 2600))
    out = np.zeros(len(wall)); out[:len(x)] = x; return edges(out + 0.1 * wall / np.std(wall) * np.std(x), 0.003, 0.08)
def beside(x): return press(bell(bell(high(x, 85, 2), 260, -1.5, 0.8), 3200, 2, 0.8) / np.abs(x).max(), 1.8)
def hushed(x): return press(bell(bell(high(x, 75, 2), 170, 2, 0.8), 4500, 1.0, 0.8) / np.abs(x).max(), 1.5)

def finish(x, feel):
    """Dry speech in, a finished line out: placed, levelled, ten quiet milliseconds before it and fifty after."""
    x = dict(far=across, talk=beside, close=hushed)[feel](x); return level(edges(np.pad(x, (n_of(0.01), n_of(0.05))), 0.004, 0.04), dict(far=-14.5, talk=-18, close=-19.5)[feel])
