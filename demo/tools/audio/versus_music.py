"""The music of Versus: a bottleneck, a fuzz bass, boots, hands, spurs and an oil drum. Written for this game; nothing quoted.      python versus_music.py [name ...]"""
import sys
import crowd, versus_clips
from band import *
from pieces import hit
from versus_voices import ends, hiss, join, spots, tape

SPEED = 92; STEP = 60 / SPEED / 4                                                           # a sixteenth
PICKED = {28: "Picked Bass E0", 30: "Picked Bass E2", 32: "Picked Bass E4", 34: "Picked Bass A1", 36: "Picked Bass A3", 39: "Picked Bass D1", 41: "Picked Bass D3", 43: "Picked Bass GO", 48: "Picked Bass G5"}
MUTED = {40: "PalmMuted Guitar E3", 43: "PalmMuted Guitar G3", 45: "PalmMuted Guitar A3", 48: "PalmMuted Guitar C4", 50: "PalmMuted Guitar D4"}

# ---- The tune. (when, note, how long, how hard, how many semitones it slides up from), counted in sixteenths; a sixth number = seconds the slide takes
HEAD = ((2, "B3", 2, .7, 2), (4, "D4", 4, .95, 3), (8, "E4", 3, 1, 2), (11, "D4", 1, .6, 0), (12, "B3", 4, .8, 1), (16, "A3", 2, .75, 2), (18, "B3", 1, .6, 0), (19, "A3", 1, .6, 0), (20, "G#3", 4, .95, 1, .11), (24, "E3", 7, .9, 2),
        (34, "B3", 2, .7, 2), (36, "D4", 4, .95, 3), (40, "E4", 2, 1, 2), (42, "G4", 4, 1, 3), (46, "E4", 1, .7, 0), (47, "D4", 1, .6, 0))
ASK = ((48, "E4", 3, .9, 2), (51, "D4", 3, .8, 0), (54, "B3", 2, .8, 0), (56, "B3", 5, .95, 2, .3))                 # the end of it that hangs in the air
TELL = ((48, "D4", 2, .85, 1), (50, "B3", 1, .7, 0), (51, "A3", 1, .7, 0), (52, "G#3", 4, .95, 1, .11), (56, "E3", 6, .95, 2))   # and the end that comes home
AWAY = ((0, "A4", 6, 1, 2), (6, "G4", 2, .7, 0), (8, "E4", 4, .85, 2), (12, "D4", 2, .7, 0), (14, "E4", 2, .7, 0), (16, "G4", 6, 1, 3), (22, "E4", 2, .7, 0), (24, "D4", 4, .8, 0), (28, "B3", 4, .8, 0),
        (32, "A4", 6, 1, 2), (38, "G4", 2, .7, 0), (40, "A4", 2, .8, 0), (42, "C5", 6, 1, 3), (48, "B4", 8, 1, 1), (56, "A4", 2, .8, 0), (58, "F#4", 2, .75, 0), (60, "D#4", 2, .8, 0), (62, "F#4", 2, .75, 0))
BESIDE = {"A4": "E4", "G4": "D4", "E4": "C#4", "D4": "B3", "C5": "G4", "B4": "F#4", "F#4": "D#4", "D#4": "B3", "B3": "G3"}      # what the second bottleneck plays next to it
HOLLER = ((0, "E5", 14, .8, 0, .05), (34, "G4", 2, .8, 3), (36, "E4", 3, .8, 0), (44, "G4", 1, .7, 2), (45, "E4", 2, .7, 0))

def when(step, late=0.0):
    """The lot doesn't march: every second sixteenth hangs back."""
    return (step + (.17 if step % 2 else 0)) * STEP + late

def bottleneck(r, line, dive=0.0):
    """One string, a glass tube and too much volume: every note is picked, and comes from somewhere else, mostly from the note before it. The open string next to it rings along with the loud ones."""
    x = np.zeros(n_of((max(n[0] + n[2] for n in line) + 4) * STEP + 1.0)); before, end = None, -9
    for at, note, steps, hard, below, *slow_ in line:
        m = number(note); d = steps * STEP; t = clock(d + .3); start = when(at, r.normal(.004, .004)); off = np.clip(before - m, -4, 4) if before not in (None, m) and at - end < 1.5 and not slow_ else -below
        glide = slow_[0] if slow_ else .045; sag = off * (.5 + .5 * np.cos(np.pi * np.clip(t / glide, 0, 1))); shake = .27 * np.clip((t - glide - .12) / .2, 0, 1); sag = sag + shake * np.sin(2 * np.pi * 5.4 * t + r.uniform(0, 6)) - dive * np.clip((t - .5) / max(d - .5, .1), 0, 1) ** 1.6
        def pick(m, sag, loud): y = real(CLEAN, m, d, r, 1, .09, 0, sag, 6); return y / np.sqrt(np.mean(y[:n_of(.4)] ** 2)) * loud
        y = pick(m, sag, hard); glass = band(white(len(y) / SR + .01, r)[:len(y)], 2200, 5200, 1) * np.abs(np.gradient(sag[:len(y)])) * SR; place(x, y + .01 * glass, max(0, start)); before, end = m, at + steps
        if hard > .9 and steps > 2 and not dive: place(x, pick(64 if m < 64 else 59, None, .3 * hard), max(0, start + .006))
    return x

def loudspeaker(x, push, top=4400):
    """A small amplifier that has been left in the truck bed all summer."""
    y = high(x / (np.std(x) + 1e-9), 110, 2); y = drive(bell(shelf(y, 1500, -7), 600, 5, .7), push, .12); y = drive(low(y, 3800, 1), 1.2); return low(low(bell(y, 800, 3, .8), 3400, 1), top, 4) / 3

def fuzz(r, line, seconds):
    """The bass: a pick, a long string, and a transistor that gives up. (when, midi note, how long, how hard)"""
    x = np.zeros(n_of(seconds)); 
    for at, m, steps, hard in line: y = real(PICKED, m, steps * STEP, r, 1, .035, 0, None, 3); place(x, y / np.abs(y).max() * hard, when(at, .002))
    e = np.sqrt(low(x ** 2, 25, 1).clip(0)); dirt = drive(high(x, 70, 1) * 9, 2.2, .35); dirt = low(bell(bell(high(dirt, 160, 1), 420, 5, .9), 1300, 6, .9), 3400, 3) * np.clip(e / (.12 * e.max()) - .25, 0, 1); clean = drive(low(x, 220, 2) * 1.6, 1.2); return clean / np.std(clean) + .62 * dirt / np.std(dirt)

RIFF = ((0, 0, 2.5, 1), (3, 0, 1, .75), (6, 12, 1, .85), (7, 10, 2.4, 1), (10, 7, 2, .85)); ROAD = ((0, 0, 1.6, 1), (2, 0, 1.4, .8), (6, 0, 1.6, .9), (8, 0, 1.6, .85), (10, 12, 1, .8), (11, 0, 2, .95))      # at home, and on the way
def bassline(roots, shapes):
    """The same few notes on every root (None = he lays out), and two steps up to the next one."""
    out = []
    for b, (root, shape) in enumerate(zip(roots, shapes)):
        if root is None: continue
        out += [(16 * b + at, root + up, steps, hard) for at, up, steps, hard in shape]; to = roots[(b + 1) % len(roots)] or 28; a, z = (31, 32) if to == 28 else (to - 2, to - 1); out += [(16 * b + 14, a, 1, .85), (16 * b + 15, z, .9, .9)]
    return out

# ---- Boots, hands, spurs, and what lies around on a lot

def boots(r, who=4, hard=1.0):
    """Some people stamping on the bed of a truck, nobody exactly on it."""
    x = np.zeros(n_of(.6)); place(x, low(real({0: "Power Kick 2(L)"}, -3, .3, r, 1), 900, 1), 0, 1.1); place(x, drop(.35, 92, 47, .03, .2), .002, .7)
    for _ in range(who): place(x, tape(r, "stamp", .462, .9, r.uniform(.75, .95), 40), abs(r.normal(0, .007)), r.uniform(.3, .6)); place(x, low(hit(r, "panel trunk", .6, .85), 3200, 1), abs(r.normal(.002, .006)), r.uniform(.12, .3))
    return edges(x, .001, .15) * hard
def hands(r, who=5):
    """One clap, by several people. Left, right and in the middle."""
    x = np.zeros((n_of(.4), 2)); bank = spots("clapping1", 300, .12, 5, 14) + spots("clapping4", 300, .12, 5, 14)
    for _ in range(who): place(x, spread(respeed(bank[int(r.integers(len(bank)))], r.uniform(.85, 1.15)), r.uniform(-.8, .8)), abs(r.normal(0, .009)), r.uniform(.5, 1))
    return shelf(bell(high(x, 380, 1), 1500, 4, .8), 3500, 5)
def spur(r): g = spots("chain1", 1800, .06, 5, 24) + spots("chain2", 1800, .06, 5, 24); return high(respeed(g[int(r.integers(len(g)))], r.uniform(1.0, 1.35)), 2500, 2)
def oildrum(r, speed=.9): x = tape(r, "girder", .02, .75, speed, 90, .015); return x / np.abs(x).max()
def chop(r, m): x = real(MUTED, m, .12, r, 1, .04); return x / np.abs(x).max()

def yard(x, r, much):
    """The block wall at the end of the lot, and the sky."""
    wall = np.zeros((n_of(.42), 2)); t = clock(.42)
    for side in (0, 1): wall[n_of(.097 + .013 * side), side] = 1; wall[:, side] += low(r.standard_normal(len(wall)), 3400) * np.exp(-t / .07) * .035 * (t > .02)
    sky = bigsky(1.5, r, 3000); return sum(g * np.stack([fold(x[:, c], ir[:, c])[:len(x)] for c in (0, 1)], 1) for ir, g in ((wall, much), (sky, .55 * much)))


def daylight(x, much):
    """A phone has no bottom at all, so the string, the hands and the pick have to carry the tune there."""
    return np.stack([shelf(x[:, c], 1000, much) for c in (0, 1)], 1)


# ---- The fighter screen: twenty bars that go round

def stomp_and_clap(r, bars, x):
    for b in range(bars):
        alone = b // 4 == 4; last = b % 4 == 3
        for s, g in ((0, 1), (7, .72), (10, .9)) if b % 2 == 0 else ((0, 1), (6, .6), (7, .72), (10, .9)): place(x, spread(boots(r, 5 if alone else 3, g), 0), when(16 * b + s, -.004))
        for s, g in ((4, 1), (12, 1)) + (((14, .6), (15, .9)) if last else ()): place(x, hands(r, 7 if alone else 5), when(16 * b + s, .007), g)
        for s in (2, 6, 10, 14): place(x, spread(spur(r), .45), when(16 * b + s, r.normal(.003, .004)), .2 * r.uniform(.6, 1.1))
        if b % 2: place(x, spread(oildrum(r), -.5), when(16 * b + 12, .004), .34)
        if alone: [place(x, spread(low(real({0: "Tom Floor(L)"}, -4, .4, r, 1), 1200, 1), -.25), when(16 * b + s), .6 * g) for s, g in ((0, 1), (3, .5), (6, .8), (8, .5), (11, .6), (14, .9), (15, .7)) if not (last and s > 11)]

def versus_theme(r):
    """The tune twice, once away from home, the tune again with a second bottleneck, then only the lot, and round."""
    bars = 20; total = bars * 16 * STEP; n = n_of(total); size = n + n_of(3); drums = np.zeros((size, 2)); one, two, chug, bass, lot_ = np.zeros((5, size))
    E, G, A, B = 28, 31, 33, 35; roots = [E, E, G, E] * 2 + [A, G, A, B] + [E, E, G, E] + [None, None, E, E]; stomp_and_clap(r, bars, drums); place(bass, fuzz(r, bassline(roots, [RIFF] * 8 + [ROAD] * 4 + [RIFF] * 8), total + 1), 0)
    for part, (line, second) in enumerate(((HEAD + ASK, ()), (HEAD + TELL, ()), (AWAY, [(a, BESIDE[q], *rest) for a, q, *rest in AWAY]), (HEAD + TELL, [(a, number(q) + 12, *rest) for a, q, *rest in HEAD + TELL]), (HOLLER[1:], ()))):
        place(one, bottleneck(r, line), part * 64 * STEP)
        if second: place(two, bottleneck(r, second), part * 64 * STEP, 1 if part == 2 else .6)
    place(one, bottleneck(r, HOLLER[:1], 12), 4 * 64 * STEP)
    for b, root in enumerate(roots):                                                        # a muted string under the bass, busier when the tune is on the road
        if root and b > 3: [place(chug, chop(r, root + 12), when(16 * b + s), (.9 if s % 8 == 4 else .55) * r.uniform(.85, 1.1)) for s in range(0, 16, 1 if b // 4 == 2 else 2) if s % 2 == 0 or r.random() < .5]
    for _ in range(6): y = crowd.who("yeah", r)[:n_of(.55)]; place(lot_, crowd.stand(edges(y, .01, .2), r, 3, 8), when(20 * 16 - 4, abs(r.normal(0, .02))), r.uniform(.6, 1))
    a = loudspeaker(one, 3.4); c = loudspeaker(two, 2.4, 3600); g = loudspeaker(chug, 1.6, 3000); kit_ = np.stack([drive(drums[:, k] * .8, 1.25) for k in (0, 1)], 1)
    x = 1.2 * kit_ + spread(.175 * bass, 0) + spread(.6 * a, -.22) + spread(.42 * c, .5) + spread(.2 * g, .28) + spread(.1 * lot_, .1); wetness = yard(kit_ + spread(.55 * a, .1) + spread(.4 * c, .3) + spread(.2 * lot_, 0), r, .3); return around(daylight(x + wetness, 3), n)

# ---- Two men face to face, and one of them with his hand in the air

def versus_sting(r):
    """Everything at once, then room for Lonnie to say two names, and then three notes that say: go on."""
    T = 3.6; x = np.zeros((n_of(T), 2)); lead = np.zeros(n_of(T + 3)); bass = [(0, 28, 8, 1), (13, 31, 1, .85), (14, 32, 1, .9), (15, 28, 7, 1)]
    place(lead, bottleneck(r, ((0, "E5", 9, 1, 3, .09),), 12), 0); place(lead, bottleneck(r, ((13, "G4", 1, .8, 2), (14, "G#4", 1, .9, 0), (15, "E4", 5, 1, 2)),), 0)
    for s, g in ((0, 1.2), (8, .45), (12, .6), (15, 1.2)): place(x, spread(boots(r, 6, g), 0), when(s))
    for s, g in ((0, 1), (15, 1)): place(x, hands(r, 8), when(s, .004), g); place(x, spread(oildrum(r, .75), -.4), when(s), .5 * g)
    for s in (4, 6, 10): place(x, spread(spur(r), .4), when(s), .2)
    y = fuzz(r, bass, T); a = loudspeaker(lead, 2.8)[:len(x)]; x += spread(.24 * y[:len(x)], 0) + spread(.55 * a, -.15); return edges(daylight(x + yard(x, r, .35), 3), .001, .7)

def versus_win(r):
    """The tune comes home, in the major, with the whole lot stamping."""
    T = 7.4; x = np.zeros((n_of(T), 2)); lead, two = np.zeros((2, n_of(T + 3)))
    line = ((0, "E4", 3, .95, 2), (3, "G#4", 3, .95, 1), (6, "A4", 2, .8, 0), (8, "B4", 6, 1, 2), (14, "A4", 2, .75, 0), (16, "G#4", 3, .95, 1), (19, "F#4", 1, .7, 0), (20, "E4", 2, .8, 0), (22, "F#4", 2, .8, 0), (24, "G#4", 4, 1, 1, .1), (28, "E4", 13, 1, 4, .22))
    place(lead, bottleneck(r, line), 0); place(two, bottleneck(r, [(a, {"E4": "B3", "G#4": "E4", "A4": "E4", "B4": "G#4", "F#4": "D#4"}[q], *rest) for a, q, *rest in line]), 0); place(two, bottleneck(r, ((28, "G#4", 13, .8, 4, .24),)), 0)
    bass = [(0, 28, 2.5, 1), (3, 28, 1, .7), (6, 40, 1, .85), (7, 33, 2, 1), (10, 35, 3, .9), (14, 33, 2, .85), (16, 32, 3, 1), (20, 30, 2, .85), (22, 35, 2, .9), (24, 28, 1, 1), (25.5, 28, 1, .8), (27, 32, 1, .9), (28, 28, 14, 1)]
    for s, g in ((0, 1), (7, .7), (10, .9), (16, 1), (22, .7), (24, 1), (26, .8), (28, 1.25)): place(x, spread(boots(r, 6, g), 0), when(s))
    for s, g in ((4, 1), (12, 1), (20, 1), (27, .8), (28, 1)): place(x, hands(r, 8), when(s, .006), g)
    for s in (2, 6, 10, 14, 18, 30, 33): place(x, spread(spur(r), .45), when(s), .16)
    for k, note in enumerate(("E2", "B2", "E3", "G#3", "B3", "E4")): place(x, spread(real(STEEL, note, 3.0, r, .3, .9), .3), when(28) + .012 * k)
    place(x, spread(oildrum(r, .75), -.4), when(28), .5); y = fuzz(r, bass, T); a, c = loudspeaker(lead, 2.4)[:len(x)], loudspeaker(two, 1.9, 3400)[:len(x)]; x += spread(.22 * y[:len(x)], 0) + spread(.55 * a, -.25) + spread(.4 * c, .4)
    t = clock(T); return daylight(x + yard(x, r, .32), 3.5) * np.clip((T - t) / 2.2, 0, 1)[:, None]

# ---- Two small ones for the fight

def heat_ready(r):
    """A match, the breath of a flame, and the string goes up: now."""
    x = np.zeros(n_of(1.5)); place(x, ends(tape(r, "ignition", 0, .5, 1.15, 300)), 0, 1.2); place(x, hiss(r, .5, ((0, 0), (.15, 1), (1, 0)), 300, 6000), .03, .12); place(x, drop(.4, 58, 92, .1, .3, .02), .05, .5)
    a = loudspeaker(bottleneck(r, ((0, "B3", 1, .7, 2, .03), (1, "E4", 4, 1, 5, .16))), 2.6)[:len(x)]; place(x, a, .02, .5); place(x, spur(r), .2, .25); return edges(x, .001, .4)
def combo(r):
    """Boot, boot, hands."""
    x = np.zeros(n_of(.9)); [place(x, boots(r, 4, g), t) for t, g in ((0, .8), (.09, 1))]; place(x, hands(r, 6).mean(1), .19, 1.3); place(x, oildrum(r, 1.05), .19, .45); a = loudspeaker(bottleneck(r, ((0, "G#4", 2, 1, 4, .09),)), 2.6); place(x, a, .17, .3); return edges(x, .001, .25)


TABLE = {"versus_theme": (versus_theme, 1, -18, dict(loop=True, quality=3)), "versus_sting": (versus_sting, 1, -15, dict(quality=4)), "versus_win": (versus_win, 1, -17, dict(quality=4))}
SMALL = {"heat_ready": (heat_ready, 2, -20, dict(quality=4)), "combo": (combo, 3, -18, dict(quality=4))}

if __name__ == "__main__": build(TABLE, sys.argv[1:], "music"); build(SMALL, sys.argv[1:])
