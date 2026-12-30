"""Fists, boots, cloth and dirt.      python fight.py [name ...]"""
import sys
from pieces import *


def wet(r, seconds=0.09, rate=170):
    """The wet edge of a hit on a face: sweat and spit, a few tiny bubbles bursting."""
    x = np.zeros(n_of(seconds + 0.03))
    for _ in range(r.poisson(rate * seconds) + 3):
        d = r.uniform(0.0012, 0.004); t = clock(d * 1.6); f = np.exp(r.uniform(np.log(900), np.log(4200))); b = np.sin(2 * np.pi * f * t * (1 + r.uniform(0.1, 0.5) * t / d)) * np.exp(-6.9 * t / d) * np.minimum(t / 0.0002, 1)
        place(x, b, 0.003 + min(r.exponential(seconds * 0.35), seconds), r.uniform(0.15, 1) * r.choice([-1, 1]))
    return x + 0.25 * band(white(len(x) / SR, r), 3500, 9000, 1) * np.exp(-clock(len(x) / SR) / 0.012)

def puff(r, seconds, formants=((620, 90), (1150, 140), (2500, 260)), gain=1.0):
    """Air knocked out of somebody: breath noise through an open mouth."""
    n = white(seconds, r); t = clock(seconds); x = sum(bell(band(n, f - w, f + w, 1), f, 6, 3) * a for (f, w), a in zip(formants, (1, 0.7, 0.35)))
    return gain * x / np.std(x) * np.minimum(t / 0.012, 1) * np.exp(-t / (seconds * 0.3)) * np.clip((seconds - t) / 0.02, 0, 1)

def layers(seconds, *parts):
    """Lay (sound, when, level) over each other; every sound is first brought to the same peak."""
    x = np.zeros(n_of(seconds))
    for s, at, gain in parts: place(x, s / (np.abs(s).max() + 1e-9), at, gain)
    return x

def bones(r, partials, seconds=0.07): return struck(seconds, partials, r, 0.13) * np.minimum(clock(seconds) / 0.0002, 1)

def meat(r, seconds, f0, f1, bend, decay, pure=0.35):
    """Something heavy and soft giving way: noise ringing in a damped body whose note falls from f0 to f1. pure = how much clean tone is in it."""
    f = f1 + (f0 - f1) * np.exp(-clock(seconds) / bend); n = white(seconds, r); n[:n_of(0.004)] *= 5; x = sweep(n, f, 1.5) + 0.5 * sweep(white(seconds, r), f * 1.9 * r.uniform(0.9, 1.1), 1.5)
    tone = np.sin(2 * np.pi * np.cumsum(f * (1 + 0.03 * slow(seconds, r, 60, -1, 1))) / SR + r.uniform(0, 0.5)) * fall(seconds, decay * 0.85, 0.0015); return (1 - pure) * x / np.abs(x).max() * fall(seconds, decay, 0.0012) + pure * tone


# ---- Fists: every one is a real blow at heart, with weight, skin and cloth laid around it

def middle(r, f):
    """The middle of a heavy blow. A phone can't play the bottom, so this is what carries the weight there."""
    return band(layers(0.3, (meat(r, 0.3, f, f * 0.55, 0.03, 0.12, 0.1), 0, 1), (hit(r, "punch2 punch3 punch4", 1.0, 1.2)[:n_of(0.3)], 0, 0.5)), 350, 2400, 1)

def punch_light(r):
    x = layers(0.24, (low(hit(r, "punch3 punch4 punch5", 0.78, 0.95), 4600, 1), 0, 1), (high(low(slap(r, r.uniform(0.5, 0.66)), 2900), 200), r.uniform(0.0004, 0.0016), 0.6), (low(hit(r, "smack", 0.8, 1.0), 3500), 0.002, 0.3), (meat(r, 0.16, 330, 170, 0.014, 0.065, 0.15), 0.0004, 0.6), (meat(r, 0.16, 175, 92, 0.014, 0.075), 0.0005, 0.6), (wet(r, 0.045), 0.002, 0.14), (rustle(r, 0.12), 0.012, 0.06))
    return shelf(drive(x, 1.7), 2200, -4)

def punch_heavy(r):
    t = clock(0.36); shift = high(crushing(0.36, r, np.interp(t, (0, 0.05, 0.16, 0.36), (0, 0.5, 1, 0)) * (0.3 + 0.7 * slow(0.36, r, 14)), 0.85, (0.08, 0.14)), 180, 1); crack = bones(r, ((760, 0.010, 0.8), (1240, 0.008, 1), (2050, 0.005, 0.8), (3300, 0.003, 0.5)), 0.03)
    x = layers(0.62, (hit(r, "punch2 punch3 punch4", 0.7, 0.86), 0, 1), (hit(r, "punch1", 0.95, 1.1), 0.0008, 0.6), (high(low(slap(r, r.uniform(0.42, 0.58)), 5000), 200), 0.0012, 0.75), (crack, 0.0016, 0.4), (meat(r, 0.4, 142, 62, 0.03, 0.17, 0.45), 0.001, 0.68), (meat(r, 0.25, 360, 190, 0.02, 0.09, 0.1), 0.0006, 0.85),
               (low(hit(r, "thud", 0.92, 1.1), 420), 0.002, 0.45), (wet(r, 0.08), 0.003, 0.22), (rustle(r, 0.24), 0.012, 0.1), (shift, 0.09, 0.07), (middle(r, 950), 0.0008, 2.2))
    return drive(x, 2.2)

def punch_body(r):
    air = low(puff(r, 0.24, ((520, 90), (1020, 140), (2350, 260))), 3400)
    x = layers(0.5, (low(hit(r, "punch1 punch2", 0.8, 0.95), 1500), 0, 0.9), (low(slap(r, r.uniform(0.34, 0.46)), 1300), 0, 0.7), (low(hit(r, "thud", 1.05, 1.25), 700), 0.001, 0.6), (meat(r, 0.36, 118, 56, 0.03, 0.15), 0, 0.6), (meat(r, 0.2, 250, 140, 0.02, 0.08, 0.1), 0, 0.6), (air, 0.016, 0.2), (rustle(r, 0.2, 300, 3000), 0.006, 0.1), (low(middle(r, 620), 1300), 0.0008, 1.3)); return drive(x, 1.7)

def punch_guard(r):
    x = layers(0.3, (low(hit(r, "punch3 punch4 punch5", 0.8, 0.95), 2400), 0, 0.9), (low(hit(r, "punch3 punch5", 0.75, 0.9), 1500), r.uniform(0.006, 0.013), 0.7), (low(slap(r, r.uniform(0.5, 0.65)), 1900), 0, 0.6), (bones(r, ((235, 0.018, 1), (410, 0.013, 0.8), (690, 0.009, 0.5)), 0.05), 0, 0.2), (meat(r, 0.16, 160, 95, 0.014, 0.07), 0, 0.5), (rustle(r, 0.18), 0.003, 0.2)); return drive(x, 1.5)

def elbow(r):
    """Bone on bone: shorter, harder and drier than a fist, and no boom at all."""
    def bone(): k = r.uniform(0.94, 1.06); return bones(r, tuple((f * k, d, g) for f, d, g in ((697, 0.0027, 0.9), (1231, 0.0024, 1), (2057, 0.0016, 0.9), (3483, 0.0011, 0.6), (5508, 0.0007, 0.35))), 0.03)
    x = layers(0.26, (high(low(hit(r, "punch4 punch5", 0.9, 1.04), 5900, 1), 90), 0, 0.64), (high(low(slap(r, r.uniform(0.47, 0.54)), 6000), 300), 0, 1), (bone(), 0.0003, 0.64), (bone(), r.uniform(0.001, 0.004), 0.42), (meat(r, 0.14, 418, 230, 0.008, 0.023, 0.08), 0, 0.16), (meat(r, 0.14, 147, 81, 0.01, 0.027, 0.05), 0, 0.37),
               (low(hit(r, "thud", 1, 1.25), 900), 0.001, 0.08), (wet(r, 0.04, 90), 0.003, 0.32), (rustle(r, 0.14), 0.008, 0.29)); return drive(x, 2.6)

def swing(r, seconds, lo, top, air):
    t = clock(seconds); peak = r.uniform(0.5, 0.62) * seconds; e = np.where(t < peak, (t / peak) ** 2.2, np.clip((seconds - t) / (seconds - peak), 0, 1) ** 1.6); f = lo + (top - lo) * e
    x = sweep(tilted(seconds, r, 2), f, 1.1) * e * (0.75 + 0.25 * slow(seconds, r, 40)); sleeve = rustle(r, seconds, 400, 4500) * e
    return layers(seconds, (x, 0, 1), (sleeve, 0, 0.16), (band(white(seconds, r), 60, 190, 1) * e ** 1.5, 0, air))

def swing_light(r): return swing(r, r.uniform(0.2, 0.26), 260, r.uniform(780, 1000), 0.1)
def swing_heavy(r): return swing(r, r.uniform(0.34, 0.42), 150, r.uniform(430, 560), 0.4)


# ---- Boots on caliche

def crunch(r):
    """The tell. Truck's boot heel bites into the caliche and twists: three uneven grinds of real gravel, stones giving way at the end of each, then what he dug up trickles back."""
    T = r.uniform(0.64, 0.74); t = clock(T); n = len(t); x = np.zeros(n); push = 0.1 * (t < 0.5); real = footsteps(); order = r.permutation(len(real)); at = 0.0; stone = stones(); knocks = []
    some = lambda dull, sharp, slow, fast: respeed(stone[int(r.integers(dull, sharp))], r.uniform(slow, fast)) * r.choice([-1, 1])
    for k in range(3):
        g = respeed(real[order[k]], r.uniform(0.74, 0.86) * (1 - 0.03 * k)); g = g[max(0, int(np.argmax(np.abs(g) > 0.45 * np.abs(g).max())) - 60):] if k == 0 else g
        place(x, g * r.choice([-1, 1]), at, (1.1 - 0.12 * k) * r.uniform(0.85, 1.1)); long = r.uniform(0.12, 0.17); u = np.clip((t - at) / long, 0, 1); push = np.maximum(push, 1.4 * (1 - 0.12 * k) * u ** 0.6 * (1 - u) ** 0.45)
        knocks += [(at + long * r.uniform(0.6, 1.02), 3.6 * r.uniform(0.4, 1.3), some(60, 520, 0.45, 0.8)) for _ in range(int(r.integers(1, 4)))]; at += long
    knocks += [(at + 0.03 + r.exponential(0.07), r.uniform(0.35, 2.1), some(150, len(stone), 0.6, 1.15)) for _ in range(int(r.integers(8, 15)))]
    push = np.maximum(signal.sosfiltfilt(signal.butter(1, 60, "low", fs=SR, output="sos"), push), 0); grind = high(crushing(T, r, push, np.interp(t, (0, 0.5, T), (0.9, 0.79, 0.86)), (0.11, 0.2)), 180, 1)
    x = x * np.interp(t, (0, at, at + 0.18, T), (1, 1, 0.35, 0)) + grind / np.std(grind)
    for when, loud, one in knocks: place(x, one, min(T - 0.02, when), loud)
    x = x * np.clip((T - t) / 0.05, 0, 1) + 0.7 * drop(T, 84, 48, 0.03, 0.14, 0.006); return drive(x / 14, 1.0)

def footstep(r, slowest, fastest, deep, weight, close):
    """One real step, with the man's own weight added under it."""
    real = footsteps(close); x = respeed(real[int(r.integers(len(real)))], r.uniform(slowest, fastest)); return drive((x + weight * drop(len(x) / SR, 1.7 * deep, deep, 0.014, 6.3 / deep, 0.004)) / 14, 1.0)

def step(r): return footstep(r, 0.88, 1.06, 88, 0.7, r.random() < 0.3)
def step_heavy(r): return footstep(r, 0.66, 0.78, 54, 2.2, r.random() < 0.5)

def scuff(r):
    """A boot sliding on loose dirt: two real steps run together, evened out so it drags rather than knocks."""
    T = r.uniform(0.24, 0.36); t = clock(T); x = np.zeros(len(t)); real = footsteps(r.random() < 0.5); a, b = r.choice(9, 2, replace=False); place(x, respeed(real[a], r.uniform(0.9, 1.1)), 0, 1); place(x, respeed(real[b], r.uniform(0.9, 1.1)), r.uniform(0.04, 0.09), 0.9)
    drag = band(crushing(T, r, 1.0, 1.0, (0.1, 0.18)), 350, 7000, 1); x = drive((x + 0.8 * drag / np.std(drag)) / 2.6, 1.0) + 0.12 * high(rustle(r, T, 800, 9000), 800) / 0.4; return high(x * np.interp(t, (0, 0.006, 0.4 * T, T), (0.4, 1, 0.8, 0)), 240, 1)


# ---- Cloth, hands, bodies

def cloth(r): return rustle(r, r.uniform(0.24, 0.4), r.uniform(250, 450), r.uniform(4000, 6500), r.uniform(6, 12), r.uniform(0.85, 1.2))
def grab(r):
    """A hand slaps on and takes a fistful of shirt."""
    T = r.uniform(0.3, 0.4); return layers(T, (low(hit(r, "smack", 0.7, 0.85), 2600), 0, 0.5), (low(slap(r, r.uniform(0.55, 0.7)), 1800), 0, 0.5), (meat(r, 0.15, 150, 88, 0.015, 0.07), 0, 0.5), (rustle(r, T, 250, 4200, 12), 0.012, 0.6))

def shove(r):
    a, b = low(slap(r, r.uniform(0.46, 0.55)), 1500), low(hit(r, "punch3 punch5", 0.6, 0.72), 1300); t = clock(0.3); return drive(layers(0.42, (a, 0, 0.8), (b, r.uniform(0.008, 0.02), 0.6), (meat(r, 0.3, 125, 66, 0.02, 0.13), 0, 1), (meat(r, 0.2, 280, 150, 0.02, 0.08, 0.1), 0, 0.6), (rustle(r, 0.3, 250, 3600), 0.012, 0.3), (high(crushing(0.3, r, np.interp(t, (0, 0.12, 0.3), (0, 1, 0)), 0.9, (0.08, 0.14)), 180, 1), 0.1, 0.07)), 1.3)

def fallen(r, seconds, size, landings, spray):
    """A body meets the ground: hip, back, shoulder in quick turn, dirt crushed under it, then the stones it threw out."""
    x = np.zeros(n_of(seconds)); t = clock(seconds); push = np.zeros(len(t)); at = 0.0
    for k in range(landings):
        g = (1.0, 0.8, 0.6, 0.45)[k]; place(x, low(hit(r, "thud", 0.86 / size, 1.02 / size), 900), at, 0.8 * g); place(x, low(hit(r, "punch1 punch2 trunk", 0.8 / size, 0.95 / size), 1200), at, 0.5 * g); place(x, meat(r, 0.4, 150 / size, 58 / size, 0.03 * size, 0.16 * size, 0.3), at, 0.7 * g); place(x, meat(r, 0.25, 420 / size, 210 / size, 0.02, 0.07 * size, 0.1), at, 0.5 * g)
        place(x, low(slap(r, r.uniform(0.34, 0.46) / size ** 0.5), 1600), at, 0.45 * g); push += g * np.where(t >= at, np.minimum((t - at) / 0.004, 1) * np.exp(-np.maximum(t - at, 0) / (0.055 * size)), 0); at += r.uniform(0.03, 0.08) * size ** 0.5
    dirt = high(crushing(seconds, r, push, 0.88 / size ** 0.3, (0.09, 0.16)), 180, 1); thrown = gravel(seconds, r, spray * np.exp(-t / (0.13 * size)) * (t > 0.03), 1.2, 0.45, (0.15, 0.95), 1.6, 0.5 + push); slide = respeed(footsteps()[int(r.integers(9))], r.uniform(0.6, 0.75) / size ** 0.3)
    x = 0.85 * x / np.abs(x).max() + 0.75 * dirt / np.abs(dirt).max() + 0.2 * thrown / (np.abs(thrown).max() + 1e-9); place(x, slide / np.abs(slide).max(), at + 0.03, 0.3); place(x, rustle(r, min(0.4, seconds), 250, 4000), 0.01, 0.06); return drive(x / np.abs(x).max(), 1.5)

def bodyfall(r): return fallen(r, 0.85, 1.0, 3, 260)
def bodyfall_heavy(r): return fallen(r, 1.25, 1.35, 4, 420)

def slap_gravel(r):
    """An open hand hits the ground: three taps mean stop."""
    t = clock(0.3); dirt = respeed(footsteps()[int(r.integers(9))], r.uniform(1.05, 1.25)); return drive(layers(0.32, (low(slap(r, r.uniform(0.62, 0.76)), 3600), 0, 0.9), (low(hit(r, "smack", 0.75, 0.9), 4000), 0.0006, 0.4), (low(dirt, 5000, 1), 0.002, 0.42), (gravel(0.3, r, 260 * np.exp(-t / 0.05), 1.2, 0.4, (0.1, 0.7), 1.6), 0.004, 0.16), (meat(r, 0.16, 190, 98, 0.014, 0.07), 0, 0.7)), 1.4)

def spit(r):
    """Lips, a little air, and where it lands."""
    n = n_of(0.05); t = clock(0.05); puffed = band(white(0.05, r), 700, 5200, 1) * np.minimum(t / 0.004, 1) * np.exp(-t / 0.011); lips = low(puffed * (0.35 + 0.65 * np.maximum(0, np.sin(2 * np.pi * r.uniform(95, 130) * t))), 4200, 1)
    return layers(0.75, (lips, 0, 1), (low(wet(r, 0.03, 260), 4500, 1), 0.006, 0.3), (low(stones()[int(r.integers(20, 200))], 1500), r.uniform(0.42, 0.5), 0.12), (low(wet(r, 0.02, 200), 2200), 0.47, 0.06))

def hood_dent(r):
    """Three hundred pounds of argument lands on a pickup's hood."""
    T = 1.5; t = clock(T); sheet = np.zeros(len(t))
    for k in range(40): f = 58 * (1 + k) ** 0.9 * r.uniform(0.92, 1.08); d = 0.22 / (1 + f / 420) * r.uniform(0.6, 1.4); sheet += np.sin(2 * np.pi * f * t * (1 + 0.012 * np.exp(-t / 0.05)) + r.uniform(0, 6)) * np.exp(-6.91 * t / d) * r.uniform(0.3, 1) / (1 + f / 520)
    back = r.uniform(0.17, 0.24); rattle = high(hit(r, "door", 1.1, 1.3), 900)
    return drive(layers(T, (low(hit(r, "panel", 0.78, 0.92), 3200), 0, 0.7), (hit(r, "trunk", 0.8, 0.95), 0, 0.9), (sheet * np.minimum(t / 0.002, 1), 0, 0.2), (low(slap(r, 0.42), 1500), 0, 0.5), (meat(r, 0.4, 120, 54, 0.03, 0.2), 0, 0.8), (meat(r, 0.25, 330, 170, 0.02, 0.08, 0.1), 0, 0.6), (high(low(hit(r, "panel", 1.25, 1.5), 3500), 160), back, 0.28), (rattle, 0.03, 0.12), (rustle(r, 0.4), 0.01, 0.08)), 1.5)


TABLE = {                                  # picks: the takes that sounded best out of two dozen
    "punch_light": (punch_light, 7, -16, dict(picks=(9, 10, 23, 18, 11, 0, 6))), "punch_heavy": (punch_heavy, 6, -13, dict(picks=(10, 6, 8, 2, 22, 23), quality=6)), "punch_body": (punch_body, 6, -15, dict(picks=(10, 2, 0, 16, 22, 13))), "punch_guard": (punch_guard, 5, -17, dict(picks=(6, 8, 15, 13, 20))), "elbow": (elbow, 6, -15, dict(picks=(8, 7, 19, 14, 3, 2))),
    "swing_light": (swing_light, 5, -24), "swing_heavy": (swing_heavy, 4, -22), "crunch": (crunch, 5, -16, dict(picks=(19, 12, 13, 6, 7), quality=6)), "step": (step, 9, -22, dict(picks=(12, 10, 0, 8, 9, 19, 16, 22, 14))), "step_heavy": (step_heavy, 6, -18, dict(picks=(8, 10, 16, 12, 9, 3))), "scuff": (scuff, 6, -23, dict(picks=(2, 0, 10, 23, 9, 14))),
    "cloth": (cloth, 6, -26), "grab": (grab, 5, -19, dict(picks=(11, 5, 13, 4, 7))), "shove": (shove, 3, -16, dict(picks=(7, 2, 10))), "bodyfall": (bodyfall, 4, -15, dict(picks=(5, 11, 4, 13))), "bodyfall_heavy": (bodyfall_heavy, 3, -13, dict(picks=(12, 1, 0))), "slap_gravel": (slap_gravel, 4, -18, dict(picks=(8, 10, 2, 12))), "spit": (spit, 2, -26), "hood_dent": (hood_dent, 2, -14, dict(picks=(11, 10))),
}

if __name__ == "__main__": build(TABLE, sys.argv[1:])
