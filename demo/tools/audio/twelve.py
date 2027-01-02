"""The sound of THE TWELVE: a hall with twenty thousand people in it, heard from the middle. All of it is made from sounds the game already has (assets/audio/sfx), so there is nothing to fetch and nobody new to thank.
    python twelve.py [name ...]     writes assets/audio/places/twelve_*.ogg
"""
import functools, os, sys
from kit import *

SFX = os.path.join(os.path.dirname(os.path.abspath(__file__)), *[".."] * 2, "assets", "audio", "sfx")


@functools.lru_cache(None)
def ours(name):
    """One of our own sounds, without its rumble, at a standard strength."""
    x = high(load(os.path.join(SFX, name + ".ogg")), 150, 2); return x / (np.std(x) + 1e-9)


@functools.lru_cache(None)
def hall(side, far=1.0):
    """What a steel bowl 120 m across makes of a clap: a little nothing, the first walls, then three seconds that grow duller. Two different ones for the two ears."""
    r = rng([77, side]); t = clock(3.6); x = white(3.6, r) * np.exp(-t / 0.62) * np.minimum(t / 0.045, 1); bright = low(x, 7000, 1) * np.exp(-t / 0.45) + low(x, 2400, 1) * 0.7
    for k in range(9): bright[n_of(0.03 + 0.021 * k + r.uniform(0, 0.02))] += r.choice([-1, 1]) * 9 * 0.8 ** k * (1.3 - far)
    return bright / np.sqrt(np.sum(bright ** 2))


def far_away(x, dull=4000, dry=0.0, far=1.0):
    """The same sound from the upper seats: dull, wide, and mostly room."""
    x = low(x, dull, 1); out = np.stack([fold(x, hall(side, far)) for side in (0, 1)], 1); out[:len(x)] += dry * x[:, None]; return out


def thousands(seconds, r, names, how_many, bit=(1.2, 2.8)):
    """A crowd out of many short pieces of smaller crowds, each at its own speed. So many lie on top of each other that no word is left."""
    out = np.zeros(n_of(seconds + 4))
    for k in range(how_many):
        x = ours(names[int(r.integers(len(names)))]); n = min(n_of(r.uniform(*bit)), len(x) - 1); a = int(r.integers(len(x) - n)); y = respeed(x[a:a + n], r.uniform(0.90, 1.08)); w = np.sin(np.linspace(0, np.pi, len(y))) ** 0.8
        at = int(r.integers(n_of(seconds))); out[at:at + len(y)] += (y * w)[:len(out) - at] * r.uniform(0.5, 1.3)
    return out[:n_of(seconds)]


def twelve_hall(r):
    """The bed: twenty thousand people who talk, get up, sit down and call, none of them near. It breathes: every ten seconds or so a part of the hall grows louder. Under it the big fans in the roof."""
    T, B = 26.0, 3.0; S_ = T + B; sides = []
    for side in (0, 1):
        talk = thousands(S_, r, ("crowd_murmur",), 190); eager = thousands(S_, r, ("crowd_excited", "crowd_roar", "crowd_murmur"), 120) * slow(S_, r, 0.10, 0.25, 1.0); sides.append(talk + 0.75 * eager)
    both = sides[0] + sides[1]; out = np.stack([fold(low(0.75 * s + 0.35 * both, 6000, 1), hall(k))[:n_of(S_)] for k, s in enumerate(sides)], 1); out = out / np.std(out)
    fans = np.stack([low(band(tilted(S_, r, -1.0), 48, 190), 170, 1) for _ in range(2)], 1); out += 0.20 * fans / np.std(fans)
    return seamless(shelf(bell(high(out, 60, 2), 420, -4.0, 0.8), 1100, 7.0), B)


def twelve_swell(r):
    """Somewhere something happened on the big screen: a wave of noise goes round the hall and dies away."""
    T = 7.5; up = curve(T, [(0, 0), (1.1, 0.25), (2.4, 1), (3.3, 0.85), (5.2, 0.28), (T, 0)]); x = thousands(T, r, ("crowd_cheer_1", "crowd_cheer_2", "crowd_cheer_3", "crowd_cheer_4", "crowd_roar", "crowd_excited"), 90, (0.9, 2.0)); return far_away(shelf(x * up, 1100, 4.0), 5000)[:n_of(T + 2.2)] * curve(T + 2.2, [(0, 1), (T, 1), (T + 2.2, 0)])[:, None]


def twelve_whistle(r):
    """One who can whistle through his fingers, high up under the roof."""
    x = ours("whistle_%d" % (1 + int(r.integers(5)))); return edges(far_away(respeed(x, r.uniform(0.94, 1.03)), 3600, 0.10, 0.5)[:n_of(len(x) / SR + 1.8)], 0.001, 1.2)


def twelve_horn(r):
    """A horn that somebody smuggled in, twice, far up."""
    x = respeed(ours("truck_horn_%d" % (1 + int(r.integers(4)))), r.uniform(1.55, 1.7))[:n_of(0.75)]; x = edges(x, 0.01, 0.10); T = 3.6; y = np.zeros(n_of(T)); place(y, x, 0.0); place(y, x[:n_of(0.45)] * np.linspace(1, 0, n_of(0.45)) ** 0.3, 0.62 + r.uniform(0, 0.1), 0.9); return edges(far_away(y, 2400, 0.05, 0.6)[:n_of(T)], 0.001, 1.4)


TABLE = {"twelve_hall": (twelve_hall, 1, -30, dict(loop=True, quality=1)), "twelve_swell": (twelve_swell, 2, -24, dict(whole=True, quality=2)), "twelve_whistle": (twelve_whistle, 3, -26, dict(whole=True, quality=3)), "twelve_horn": (twelve_horn, 1, -26, dict(whole=True, quality=3))}
if __name__ == "__main__": build(TABLE, sys.argv[1:], "places")
