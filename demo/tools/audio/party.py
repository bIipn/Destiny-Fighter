"""The winners' own celebrations: a bottle, shakers, heels, a big drum, a fire, and two short tunes. Written for this game; nothing quoted.      python party.py [name ...]"""
import functools, sys
from band import *
from band import _font
from pieces import gravel, hit, slap
from versus_things import sparks, splits, stove
from versus_voices import ends, join, round_and_round, shaped, tape

# ---- Instruments that are not in band.py. The names in the file say little about the pitch, so it is measured
@functools.lru_cache(None)
def pitch(name):
    """The height of a recorded note as a midi number with its decimals."""
    x = recorded(name); x = low(x[n_of(.10):n_of(.55)] if len(x) > n_of(.6) else x[n_of(.02):], 1500, 2); x = x - x.mean(); n = len(x); s = np.fft.rfft(x, 2 * n); c = np.fft.irfft(s * np.conj(s))[:n] / (np.arange(n, 0, -1)); c /= c[0]; a, b = int(SR / 1300), min(int(SR / 32), n // 2); k = a + int(np.argmax(c[a:b])); best = next(i for i in range(a, b) if c[i] > .86 * c[k] and c[i] >= c[i - 1] and c[i] >= c[i + 1])
    l, m, h = c[best - 1:best + 2]; return 69 + 12 * np.log2(SR / (best + .5 * (l - h) / (l - 2 * m + h)) / 440)
def family(*starts, most=99):
    return {pitch(k): k for k in _font()[0] if k.startswith(starts) and "(R)" not in k and not k.endswith("R") and len(recorded(k)) > n_of(.12) and pitch(k) < most}
NYLON = lambda: family("Nylon"); TRUMPET = lambda: family("tp_"); TROMBONE = lambda: family("trombone"); STRINGS = lambda: family("Strings"); HORNS = lambda: family("French Horns"); FINGER = lambda: family("Finger Bass"); TUBA = lambda: family("Tuba")
def drumkit(name, r, seconds, up=0.0, loud=1.0): return real({0: name}, up, seconds, r, loud)

def held(kind, note, seconds, r):
    """A note that stays as long as it is wanted: the steady part of the recording, laid over itself again and again at other places."""
    m = number(note); near = min(kind, key=lambda k: abs(k - m)); x = recorded(kind[near]); x = respeed(x, 2 ** ((m - near) / 12)); a, b = int(.28 * len(x)), int(.86 * len(x)); g = min(n_of(.5), (b - a) // 2); w = np.hanning(g); out = np.zeros(n_of(seconds) + g)
    for at in range(0, n_of(seconds), g // 2): i = int(r.integers(a, b - g)); out[at:at + g] += x[i:i + g] * w
    return out[:n_of(seconds)] / (np.std(x[a:b]) + 1e-9)

def room(x, r, much=.16, seconds=.55, dark=4200):
    """A wide square with people in it."""
    n = n_of(seconds); t = clock(seconds); ir = np.stack([band(r.standard_normal(n), 260, dark, 1) * np.exp(-6.91 * t / seconds) * np.clip((t - .012) / .02, 0, 1) for _ in (0, 1)], 1); ir /= np.sqrt(np.sum(ir ** 2, axis=0)).mean(); x = x if x.ndim == 2 else spread(x, 0); x = np.pad(x, ((0, n), (0, 0))); return x + much * np.stack([fold(x.mean(1), ir[:, k])[:len(x)] for k in (0, 1)], 1)

# ---- Nathan's bottle
def catch(r): return join((slap(r, .82), 0, 1), (low(hit(r, "thud1 thud2"), 700, 2), 0, .5), (struck(.12, ((2350, .05, 1), (4130, .035, .6), (6240, .02, .3)), r, .03), .003, .28))
def psst(r):
    gas = white(.62, r) * fall(.62, .42, .002); gas = high(low(gas, 11500, 1), 2600, 2); fizz = grains(1.25, r, curve(1.25, ((0, 2600), (.25, 1500), (1.25, 60))), (4200, 11000), (.0006, .002), 2.5, .7)
    return join((struck(.06, ((2980, .03, 1), (5230, .02, .8), (7900, .012, .5)), r, .03), 0, .8), (drop(.05, 460, 250, .012, .04), .001, .7), (gas, .004, 1), (fizz, .05, .22))
def gulp(r):
    throat = low(drop(.10, 205, 104, .022, .075), 900, 1); click = band(white(.03, r), 500, 1500, 1) * fall(.03, .018); k = r.uniform(.92, 1.1); parts = [(throat, .005, 1), (click, 0, .35)]
    for i in range(int(r.integers(2, 4))): t = clock(.085); f = k * (250 + 70 * i + 2300 * t); parts.append((np.sin(2 * np.pi * np.cumsum(f) / SR) * fall(.085, .06, .004), .07 + .052 * i + r.uniform(0, .012), .55 - .12 * i))      # air goes up into the bottle
    return low(join(*parts), 2600, 1)
def ahh(r):
    s = .85; w = white(s, r); voice = drive(np.sign(np.sin(2 * np.pi * np.cumsum(curve(s, ((0, 118), (.2, 112), (s, 84)))) / SR)) * .5, 1); x = w + .55 * voice * curve(s, ((0, .2), (.1, 1), (.5, .3), (s, 0))); y = sum(g * sweep(x, f, q) for f, q, g in ((690, 7, 1), (1130, 8, .7), (2480, 9, .35), (3400, 8, .2))) + .05 * high(w, 2500, 1); return shaped(y, (0, 0), (.08, 1), (.35, .65), (1, 0))
def claps(r, who=24):
    out = np.zeros((n_of(.5), 2))
    for _ in range(who): d = r.uniform(.25, 1); out[:] = out + np.pad(spread(high(low(slap(r, r.uniform(.72, 1.12)), 2600 + 5200 * d, 1), 260, 1), r.uniform(-.9, .9)), ((0, n_of(.5)), (0, 0)))[:n_of(.5)][np.maximum(np.arange(n_of(.5)) - n_of(max(0, r.normal(.03, .013))), 0)] * d * (np.arange(n_of(.5)) > n_of(.002))[:, None]
    return ends(room(out, r, .22, .45)[:n_of(.75)], .0005, .2)
def whoosh(r):
    s = .55; u = np.linspace(0, 1, n_of(s)); f = 260 + 1500 * np.sin(np.pi * u ** .8) ** 2; x = sweep(white(s, r), f, 1.3) + .4 * sweep(white(s, r), 2.3 * f, 1.5); return shaped(x * (.62 + .38 * np.sin(2 * np.pi * 9.5 * clock(s))), (0, 0), (.25, .8), (.6, 1), (1, 0))
def crack(r):
    shards = np.zeros(n_of(.9))
    for _ in range(16): f = r.uniform(2400, 8200); place(shards, struck(.16, ((f, r.uniform(.03, .11), 1), (f * 1.51, .03, .5)), r, .02), r.uniform(.03, .42) ** 1.3, r.uniform(.15, .8))
    split = grains(.14, r, curve(.14, ((0, 9000), (.03, 5200), (.14, 300))), (1500, 6500), (.0008, .004), 1.4, .8); ticks = np.zeros(n_of(1.0)); [place(ticks, struck(.03, ((r.uniform(1800, 3600), .012, 1),), r), t, g) for t, g in ((.34, 1), (.47, .7), (.52, .8), (.83, .45))]
    return join((drop(.22, 158, 58, .03, .17), 0, 1), (low(hit(r, "thud1 panel1"), 1800, 1), 0, .8), (split, .001, .9), (high(tape(r, "clink", 0, .6, .82), 900, 2), .002, .55), (shards, .01, .22), (ticks, 0, .16))
def clink(r):
    x = np.zeros(n_of(.34))
    for t, g in ((0, 1), (.072, .5), (.122, .36), (.158, .24), (.183, .15), (.2, .1)): place(x, struck(.12, ((2940, .075, 1), (4720, .06, .8), (7340, .04, .55), (9880, .025, .3)), r, .03), t, g)
    return x

# ---- Jonathan's hat, shakers and heels
def felt_hat(r): return join((low(hit(r, "thud1 thud2", .9, 1.1), 480, 2), 0, 1), (band(white(.16, r), 380, 2400, 1) * fall(.16, .13, .006), .004, .32))
def beads(r, lo, hi, much=1.0):
    """A handful of beads thrown against the wall of a hollow head: a breath of them on the way, then all of them at once."""
    s = .17; go = curve(s, ((0, 1500), (.018, 5200), (.028, 30000), (.045, 16000), (.085, 2600), (s, 120))); x = grains(s, r, go * much, (lo, hi), (.0009, .0032), 2.6, .75); return high(x / np.std(x) + 1.1 * sweep(x / np.std(x), .42 * lo + 500, 3), 900, 2)
def shake_l(r): return beads(r, 2100 * r.uniform(.95, 1.05), 6400)
def shake_r(r): return beads(r, 2900 * r.uniform(.95, 1.05), 9000, .8)
def roll(r):
    x = np.zeros(n_of(1.15)); t = 0.0
    while t < .78: place(x, beads(r, 2100 if int(t / .0625) % 2 else 2900, 8000), t, .35 + .65 * t / .78); t += .0625
    place(x, beads(r, 2300, 8600, 1.6), .86, 1.9); return x
def heel(r, kind="lot"):
    k = r.uniform(.95, 1.06); top = ((310, .030, 1), (770, .024, .9), (1490, .016, .7), (2700, .010, .4)) if kind != "wood" else ((168, .10, 1), (345, .07, .9), (830, .035, .5), (1700, .015, .3)); x = [(struck(.14, [(f * k, d, a) for f, d, a in top], r, .05), 0, 1), (drop(.10, 150, 78, .012, .07), 0, .7 if kind != "wood" else 1), (band(white(.006, r), 1200, 6000, 1), 0, .5)]
    if kind == "lot": x.append((gravel(.12, r, 260), .004, .55))
    y = join(*x); return low(y, 620, 2) if kind == "carpet" else y

# ---- Everett goes up
def swell(r):
    s = 7.0; n = n_of(s); up = curve(s, ((0, 0), (.9, .16), (2.4, .62), (3.1, 1), (3.8, .96), (5.0, .5), (6.0, .22), (s, 0))) ** 1.3; out = np.zeros((n, 2)); ss, hh = STRINGS(), HORNS()
    for m, g, pan, when_ in ((38, .9, 0, 0), (45, .8, -.4, 0), (50, .9, .4, 0), (54, .6, -.7, .5), (57, .8, .7, .6), (62, .7, -.3, 1.0), (66, .55, .5, 1.5), (69, .5, -.6, 1.9), (76, .32, .2, 2.4)):
        late = np.clip((clock(s) - when_) / 1.4, 0, 1)[:, None]; out += g * spread(held(ss, m, s, r) * slow(s, r, .8, .8, 1), pan) * late
    for m, g, pan in ((50, .55, -.3), (57, .5, .3), (62, .45, 0)): out += g * spread(held(hh, m, s, r), pan) * np.clip((clock(s) - 1.6) / 1.6, 0, 1)[:, None]
    bright = np.stack([sweep(out[:, k], 500 + 4200 * up, .7, "low") for k in (0, 1)], 1); air = np.stack([sweep(white(s, r), 240 + 900 * up * slow(s, r, 1.2, .7, 1.2), .9) for _ in (0, 1)], 1); deep = np.sin(2 * np.pi * 36.71 * clock(s)) + .6 * np.sin(2 * np.pi * 73.42 * clock(s))
    return room((bright / np.std(bright) + .55 * air / np.std(air)) * up[:, None] + .8 * (deep * up ** 1.2)[:, None], r, .35, 1.4, 5200)[:n_of(s + .6)]

# ---- Billy's fire and the big drum
def fire(r):
    gusts = slow(13.6, r, .45, .12, .62); return round_and_round(r, 12, 1.5, (lambda s: stove(r, s, lambda u: np.interp(u, np.linspace(0, 1, len(gusts)), gusts)), 1), (lambda s: sparks(r, s, 11), .42), (lambda s: splits(r, s, 1.5), .36))
def drum(r):
    """A frame as wide as a wheel, one thick skin, a soft stick."""
    x = drumkit("Orch Bass Drum(L)", r, 1.9, 5 + r.normal(0, .15)); x = x / np.abs(x).max(); skin = band(white(.05, r), 300, 1500, 1) * fall(.05, .035); y = np.pad(x, (0, n_of(.1))) ; y += .85 * np.pad(drop(1.3, 104, 71, .03, 1.0), (0, len(y)))[:len(y)]; place(y, skin / np.abs(skin).max(), 0, .22); y = low(y, 1900, 1); return ends(y + felt(y, .30), .0005, .4)

# ---- Raul
def belly(r): return join((slap(r, .66), 0, 1), (slap(r, .52), .004, .6), (drop(.20, 158, 78, .028, .15), .001, .95), (low(slap(r, .5), 1400, 1), .052, .22))
def thump(r): x = join((drop(.62, 98, 41, .045, .42), 0, 1), (low(hit(r, "thud1 thud2", .55, .66), 1500, 1), 0, .9), (gravel(.5, r, curve(.5, ((0, 1400), (.08, 700), (.5, 10)))), .012, .26)); return x + felt(x, .35)

# ---- The dance tune: 120 beats a minute, eight bars, G. It starts on his first step
def strum(r, notes, seconds, hard, up=False, gap=.009, damp=.05):
    k = NYLON(); x = np.zeros(n_of(seconds + .4)); notes = notes[::-1] if up else notes
    for i, m in enumerate(notes): y = real(k, m, seconds - gap * i, r, 1, damp, .004, None, 3); place(x, y / (np.abs(y).max() + 1e-9), gap * i + abs(r.normal(0, .0015)), hard * (1 - .07 * i) * r.uniform(.9, 1.05))
    return bell(high(x, 150, 1), 2600, 4, .8)
SHAPE = {"G": ("G3", "B3", "D4", "G4", "B4"), "D7": ("A3", "C4", "D4", "F#4", "A4"), "G7": ("G3", "B3", "F4", "G4", "B4"), "C": ("G3", "C4", "E4", "G4", "C5")}; ROOT = {"G": ("G2", "D2"), "D7": ("D2", "A2"), "G7": ("G2", "B2"), "C": ("C3", "G2")}
BARS = ("G", "D7", "D7", "G", "G7", "C", "D7", "G")
SONG = ((0, "B4", 2), (2, "D5", 2), (4, "G5", 3), (7, "F#5", 1), (8, "A5", 3), (11, "F#5", 1), (12, "D5", 3), (15, "E5", 1), (16, "F#5", 2), (18, "F#5", 1), (19, "G5", 1), (20, "A5", 2), (22, "C6", 2), (24, "B5", 3), (27, "A5", 1), (28, "G5", 3),
        (32, "G5", 1), (33, "G5", 1), (34, "F5", 2), (36, "D5", 2), (38, "F5", 2), (40, "E5", 3), (43, "G5", 1), (44, "C6", 2), (46, "B5", 2), (48, "A5", 1), (49, "A5", 1), (50, "F#5", 2), (52, "D5", 2), (54, "F#5", 1), (55, "A5", 1), (56, "G5", 2), (58, "B5", 2), (60, "G5", 3))      # when and how long in eighths
def below(note, chord):
    """What the second trumpet plays: the next note of the chord under it, a third or a sixth away."""
    m = number(note); tones = {number(n) % 12 for n in SHAPE[chord]}; return next(k for k in range(m - 3, m - 12, -1) if k % 12 in tones)
def blow(r, line, chords, step, seconds):
    k = TRUMPET(); out = np.zeros((n_of(seconds), 2))
    for voice, pan, loud in ((0, -.22, 1), (1, .26, .72)):
        for at, note, steps in line:
            m = number(note) if voice == 0 else below(note, chords[at // 8]); d = steps * step * (.80 if steps < 3 else .92); t = clock(d + .1); shake = .16 * np.clip((t - .22) / .15, 0, 1) * np.sin(2 * np.pi * 5.8 * t + voice); lip = -.35 * np.exp(-t / .018); y = real(k, m, d, r, 1, .05, .0, shake + lip, 1); y = y / (np.abs(y).max() + 1e-9) * (1 if at % 4 == 0 else .86) * r.uniform(.92, 1.04)
            tmp = np.zeros(len(out)); place(tmp, y, at * step + max(0, r.normal(.004, .004)), loud); out += spread(tmp, pan)
    return out
def band_j(r, bars, line, seconds, step=.25, claps_from=0):
    """Bass on the beat, two guitars on the half beat, hands on two and four, two trumpets on top."""
    n = n_of(seconds); bass = np.zeros(n); g1 = np.zeros(n); g2 = np.zeros(n); hands = np.zeros((n, 2))
    for b, c in enumerate(bars):
        for q in range(4):
            t = b * 2.0 + q * .5; m = number(ROOT[c][q % 2])
            for o, g in ((0, 1), (12, .42)): y = real(UPRIGHT, m + o, .40, r, 1, .06, 0, None, 1); place(bass, y / np.abs(y).max(), t + abs(r.normal(.002, .002)), g)
            place(g1, strum(r, SHAPE[c], .16, 1, False, .007), t + step + r.normal(0, .003)); place(g2, strum(r, [number(x) + 12 for x in SHAPE[c][:4]], .11, .8, True, .006), t + step + .004 + r.normal(0, .003))
            if q in (1, 3): place(g2, strum(r, [number(x) + 12 for x in SHAPE[c][:4]], .07, .55, False, .005), t + 1.5 * step)
            if q in (1, 3) and b >= claps_from:
                for _ in range(5): tmp = spread(high(slap(r, r.uniform(.85, 1.15)), 400, 1), r.uniform(-.8, .8)); i = n_of(t + abs(r.normal(.004, .006))); hands[i:i + len(tmp)] += tmp[:max(0, n - i)] * r.uniform(.5, 1)
    unit = lambda x: x / (np.sqrt(np.mean(x[np.abs(x) > .02 * np.abs(x).max()] ** 2)) + 1e-9); horns = blow(r, line, bars, step, seconds); mix = .95 * spread(unit(low(bass, 2400, 1)), 0) + .52 * spread(unit(g1), -.5) + .40 * spread(unit(g2), .5) + .34 * unit(hands) + .80 * unit(horns); return room(mix, r, .20, .6)
def tune_j(r): n = n_of(16); return around(band_j(r, BARS, SONG, 16.6), n)
def intro_j(r):
    """Up to his first step: a guitar that wakes up, a question from the trumpets, and a run up to the first beat."""
    n = n_of(3.0); g = np.zeros(n_of(3.6)); t = .05
    while t < .95: place(g, strum(r, SHAPE["G"], .10, .30 + .7 * t, int(t / .0625) % 2 == 1, .004), t); t += .0625
    place(g, strum(r, SHAPE["G"], .8, 1.1, False, .011, .2), 1.0); place(g, strum(r, SHAPE["D7"], .42, 1, False, .009, .1), 2.0); place(g, strum(r, SHAPE["D7"], .2, .9, True, .007), 2.5); place(g, strum(r, SHAPE["D7"], .2, 1, False, .007), 2.75)
    run = ((4, "D5", 1), (5, "D5", 1), (6, "G5", 2), (8, "D5", 1), (9, "E5", 1), (10, "F#5", 1), (11, "A5", 1)); h = blow(r, run, ("G", "D7"), .25, 3.6); unit = lambda x: x / (np.sqrt(np.mean(x[np.abs(x) > .02 * np.abs(x).max()] ** 2)) + 1e-9); return ends(room(.55 * spread(unit(g), -.2) + .75 * unit(h), r, .2, .6)[:n_of(3.35)], .001, .3)

# ---- The bouncing one: 132 beats a minute, eight bars, F
BEAT = 60 / 132
BOUNCE = ((0, 0, 2.2, 1), (3, 12, .8, .7), (4, 0, 1.4, .8), (6, 12, 1, .85), (8, 7, 2, .95), (10, 9, 1.2, .75), (12, 12, 1.6, .95), (14, 7, .9, .7), (15, 9, .9, .7)); WALK = ((0, 0, 2.2, 1), (3, 12, .8, .7), (4, 0, 1.4, .8), (6, 12, 1, .85), (8, 4, 1.6, .95), (10, 5, 1.6, .9), (12, 6, 1.6, .95), (14, 7, 1.6, 1))
def tune_r(r):
    s = 32 * BEAT; st = BEAT / 4; n = n_of(s + .8); k, tb, tu = FINGER(), TROMBONE(), TUBA(); bass = np.zeros(n); low_ = np.zeros(n); kit = np.zeros((n, 2)); brass = np.zeros((n, 2)); hands = np.zeros((n, 2)); roots = (29, 29, 34, 29, 29, 29, 36, 29)
    swing = lambda i: (i + (.14 if i % 2 else 0)) * st
    for b, root in enumerate(roots):
        root = root - 12 if root > 34 else root
        for at, up, steps, hard in (WALK if b in (1, 5) else BOUNCE): y = real(k, root + up, steps * st, r, 1, .03, 0, None, 1); place(bass, y / np.abs(y).max() * hard, b * 4 * BEAT + swing(at) + abs(r.normal(.002, .002)))
        for q in range(4):
            t = (b * 4 + q) * BEAT; y = real(tu, root + 12 + (0, 7)[q % 2], .17, r, 1, .05, 0, None, .4); place(low_, y / np.abs(y).max(), t + .002, .9 if q % 2 == 0 else .65); x = kick(r); kit[n_of(t):n_of(t) + len(x)] += spread(x, 0)[:n - n_of(t)] * (1 if q % 2 == 0 else .7)
            if q in (1, 3):
                for _ in range(9): x = spread(high(slap(r, r.uniform(.78, 1.12)), 300, 1), r.uniform(-.9, .9)); i = n_of(t + abs(r.normal(.004, .007))); hands[i:i + len(x)] += x[:max(0, n - i)] * r.uniform(.5, 1)
            for i in range(4): x = drumkit("Cabasa(L)", r, .12, r.normal(1, .2)); x = spread(x, .45) * (.9 if i == 2 else .45 if i % 2 else .6); a = n_of(t + swing(i)); kit[a:a + len(x)] += x[:n - a] * 1.1
        if b % 2:
            for at, d, g in ((9, .10, .9), (10, .10, .7), (12, .26, 1)) if b != 7 else ((0, .12, .9), (3, .12, .9), (6, .12, .9), (8, .5, 1)):
                for j, m in enumerate(((53, 57, 60) if roots[b] != 36 else (52, 55, 60))): y = real(tb, m, d, r, 1, .05, 0, -.5 * np.exp(-clock(d + .1) / .02), 1); tmp = np.zeros(n); place(tmp, y / np.abs(y).max() * g, b * 4 * BEAT + swing(at) + abs(r.normal(.003, .003))); brass += spread(tmp, (-.4, .05, .45)[j])
    unit = lambda x: x / (np.sqrt(np.mean(x[np.abs(x) > .02 * np.abs(x).max()] ** 2)) + 1e-9); mix = .95 * spread(unit(drive(bell(low(bass, 3200, 1), 900, 4, .8), 1.3)), 0) + .42 * spread(unit(low(low_, 1800, 1)), -.1) + .62 * unit(kit) + .46 * unit(hands) + .50 * unit(brass); return around(room(mix, r, .14, .4), n_of(s))

SOUNDS = {"party_catch": (catch, 2, -20), "party_psst": (psst, 1, -21), "party_gulp": (gulp, 5, -22), "party_ahh": (ahh, 1, -23), "party_claps": (claps, 4, -18), "party_whoosh": (whoosh, 2, -22), "party_crack": (crack, 1, -15), "party_clink": (clink, 3, -25),
          "party_hat": (felt_hat, 2, -24), "party_shake_l": (shake_l, 5, -22), "party_shake_r": (shake_r, 5, -22), "party_roll": (roll, 1, -20), "party_heel": (heel, 5, -21), "party_heel_stone": (lambda r: heel(r, "stone"), 5, -21), "party_heel_wood": (lambda r: heel(r, "wood"), 5, -21), "party_heel_carpet": (lambda r: heel(r, "carpet"), 4, -24),
          "party_swell": (swell, 1, -17, dict(whole=True, quality=4)), "party_drum": (drum, 4, -16, dict(rate=32000)), "party_slap": (belly, 4, -17), "party_thump": (thump, 2, -14), "party_fire": (fire, 1, -24, dict(loop=True, quality=3)),
          "party_intro_j": (intro_j, 1, -17, dict(whole=True, quality=4)), "party_tune_j": (tune_j, 1, -17, dict(loop=True, quality=4)), "party_tune_r": (tune_r, 1, -17, dict(loop=True, quality=4))}
if __name__ == "__main__": build(SOUNDS, sys.argv[1:], "party")
