"""The blows Versus adds to fight.py: shins, knees, and somebody thrown at the ground.      python versus_blows.py [name ...]"""
import sys
from fight import *


def slab(r, slowest, fastest, top):
    """A shin on a thigh is one long stripe of skin on skin: two real slaps, slowed until they are the size of a leg, a hair apart."""
    a, b = (low(slap(r, r.uniform(slowest, fastest)), top) for _ in range(2)); x = layers(0.24, (a, 0, 1), (b, r.uniform(0.0015, 0.005), 0.7)); return x * np.exp(-np.maximum(clock(0.24) - 0.012, 0) / r.uniform(0.034, 0.046))

def cage(r, seconds=0.16):
    """Ribs: the hollow knock of a chest that is hit hard."""
    return struck(seconds, ((98, .075, 1), (151, .06, .8), (236, .045, .55), (347, .03, .35)), r, 0.09) * np.minimum(clock(seconds) / 0.0015, 1)

def thump(r, slowest, fastest, top, seconds=0.24):
    """The first knock of a real heavy thud, without the second one that follows in the recording."""
    x = low(hit(r, "thud", slowest, fastest), top)[:n_of(seconds)]; return edges(x, 0, 0.6 * len(x) / SR)

def flesh(r, seconds, f0, f1, bend, decay, pure=0.35):
    """meat() from fight.py is one falling note, which is right for a fist. A leg is too heavy to ring: here most of the note is gone and its weight stays."""
    t = clock(seconds); hz = (f0 + 2 * f1) / 3; x = low(band(white(seconds, r), .55 * hz, 1.5 * hz, 1), 2 * hz, 2) * np.minimum(t / 0.0025, 1) * np.exp(-t / (0.38 * decay)); return edges(0.45 * meat(r, seconds, f0, f1, bend, 0.8 * decay, pure) + 0.9 * x / np.abs(x).max(), 0, 0.4 * seconds)

def smack(r, speed, top):
    """The story's heavy punch without its weight, slowed until the fist in it is the size of a shin."""
    x = punch_heavy(r); start = max(0, int(np.argmax(np.abs(x) > 0.3 * np.abs(x).max())) - n_of(0.001)); return edges(low(high(respeed(x[start:], speed), 290, 2), top)[:n_of(0.22)], 0.0003, 0.1)

def legged(x, r, speed, top):
    """The weight of the leg and the skin on skin are squeezed one by one. Squeezed together, the weight eats the smack, and a phone or a small TV plays nothing but the smack."""
    tight = lambda y, k: drive(y / np.abs(y).max(), k) / np.tanh(k); x = x / np.abs(x).max(); deep = low(x, 230, 2); skin = smack(r, speed, top); return layers(len(x) / SR, (tight(deep, 1.2), 0, 0.8), (tight(x - deep, 3), 0, 1), (skin / np.abs(skin).max(), 0, 1.6))

def kick_leg(r):
    x = layers(0.46, (slab(r, 0.46, 0.58, 6200), 0, 1.3), (low(hit(r, "punch1 punch2", 0.72, 0.86), 2600), 0.0006, 0.55), (flesh(r, 0.3, 158, 66, 0.03, 0.12, 0.1), 0.0008, 1.05), (flesh(r, 0.22, 345, 180, 0.02, 0.085, 0.1), 0.0006, 0.75),
               (low(middle(r, 760), 2600), 0.0008, 1.3), (rustle(r, 0.3, 300, 4000), 0.012, 0.025)); return legged(x, r, 0.8, 8000)

def kick_body(r):
    air = low(puff(r, 0.3, ((500, 90), (980, 140), (2300, 260))), 3200)
    x = layers(0.62, (slab(r, 0.38, 0.48, 3800), 0, 1.0), (thump(r, 0.8, 0.95, 800), 0.0008, 0.8), (cage(r), 0.001, 0.4), (flesh(r, 0.42, 122, 50, 0.034, 0.19, 0.4), 0, 0.95), (flesh(r, 0.24, 270, 140, 0.022, 0.1, 0.1), 0, 0.7),
               (low(middle(r, 560), 1500), 0.0008, 1.3), (air, 0.02, 0.24), (rustle(r, 0.22, 300, 3000), 0.008, 0.08)); return legged(x, r, 0.62, 5000)

def kick_head(r):
    crack = bones(r, ((610, 0.012, 0.8), (1080, 0.010, 1), (1830, 0.006, 0.8), (2950, 0.004, 0.5)), 0.035)
    x = layers(0.75, (high(slab(r, 0.52, 0.64, 7000), 180), 0, 1), (hit(r, "punch2 punch3 punch4", 0.62, 0.76), 0.0004, 0.85), (crack, 0.0012, 0.5), (flesh(r, 0.3, 150, 64, 0.03, 0.12, 0.1), 0.001, 0.8), (flesh(r, 0.28, 390, 190, 0.022, 0.1, 0.1), 0.0006, 0.9),
               (thump(r, 0.82, 0.98, 420), 0.002, 0.5), (middle(r, 1050), 0.0008, 2.0), (wet(r, 0.08), 0.004, 0.2)); return legged(x, r, 0.88, 11000)

def knee(r):
    """All bone and no skin: short, blunt, close."""
    air = low(puff(r, 0.2, ((540, 90), (1060, 140), (2400, 260))), 3000); cap = bones(r, ((196, 0.022, 1), (352, 0.015, 0.8), (610, 0.010, 0.5), (1120, 0.005, 0.3)), 0.06)
    x = layers(0.44, (thump(r, 0.95, 1.12, 1100), 0, 1), (low(hit(r, "punch1 punch5", 0.7, 0.84), 1800), 0.0005, 0.8), (cap, 0.0004, 0.3), (flesh(r, 0.3, 140, 66, 0.02, 0.12, 0.35), 0.0005, 0.85), (flesh(r, 0.2, 300, 170, 0.016, 0.07, 0.1), 0.0004, 0.7),
               (low(middle(r, 640), 1700), 0.0008, 1.2), (air, 0.016, 0.2), (rustle(r, 0.18, 300, 3500), 0.006, 0.12)); return legged(x, r, 0.6, 4000)

def slam(r):
    """Lifted, turned over and put into the caliche. Everything lands at once, the ground answers, the air goes out of him, and it rains stones."""
    T = 1.7; t = clock(T); body = fallen(r, T, 1.5, 3, 620); down = drop(0.6, 96, 34, 0.045, 0.34, 0.002); flat = layers(0.4, (slab(r, 0.3, 0.38, 2600), 0, 1), (low(hit(r, "trunk", 0.5, 0.62), 700), 0, 0.8), (flesh(r, 0.4, 190, 60, 0.03, 0.2, 0.15), 0, 0.9), (thump(r, 0.6, 0.7, 900, 0.3), 0, 0.8))
    push = np.where(t < 0.012, t / 0.012, np.exp(-(t - 0.012) / 0.1)); dirt = high(crushing(T, r, push, 0.72, (0.1, 0.18)), 150, 1); rain = gravel(T, r, 900 * np.exp(-t / 0.28) * (t > 0.06) * (t < 0.95), 1.5, 0.5, (0.1, 0.9), 1.5, 0.3 + 0.7 * np.exp(-t / 0.3))
    air = low(puff(r, 0.34, ((430, 90), (860, 140), (2100, 260))), 2600); x = layers(T, (flat, 0, 1), (body, 0.022, 0.55), (down, 0.001, 0.8), (low(middle(r, 620), 1700), 0.001, 1.2), (dirt, 0.004, 0.55), (rain, 0.03, 0.22), (air, 0.05, 0.16)); return drive(x, 1.9)


PICKS = dict(       # Of many tries each, the ones that sound right and least like each other
    kick_leg=(13, 11, 12, 2, 1, 6), kick_body=(6, 3, 2, 5, 9), kick_head=(8, 11, 1, 10, 12), knee=(2, 3, 9, 6, 1), slam=(3, 4, 2, 10),
)

TABLE = {
    "kick_leg": (kick_leg, 6, -14), "kick_body": (kick_body, 5, -14), "kick_head": (kick_head, 5, -12.5, dict(quality=6)), "knee": (knee, 5, -15), "slam": (slam, 4, -12, dict(quality=6)),
}

for name_, takes in PICKS.items(): TABLE[name_] = (*TABLE[name_][:3], {**dict(*TABLE[name_][3:]), "picks": takes})

if __name__ == "__main__": build(TABLE, sys.argv[1:])
