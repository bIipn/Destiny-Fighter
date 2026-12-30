"""All the music. Written for this game; nothing quoted.      python music.py [name ...]"""
import sys
from band import *

# ---- The polka on somebody's phone. Two beats to a bar, eight sixteenths. A note is name:length, "." is silence, + adds the third underneath.
VERSE = (("G", "+B4:2 +D5:2 +G5:2 +D5:2"), ("G", "E5:1 F#5:1 +G5:2 F#5:1 E5:1 +D5:2"), ("G", "+B4:2 +D5:2 +B5:3 A5:1"), ("D", "+A5:2 +F#5:2 +D5:4"),
         ("D", "+C5:2 +F#5:2 +A5:2 +F#5:2"), ("D", "G5:1 A5:1 +F#5:2 E5:1 D5:1 +C5:2"), ("D", "A4:1 B4:1 C5:1 C#5:1 +D5:2 +F#5:2"), ("G", "+G5:3 D5:1 +B4:3 .:1"),
         ("G", "+B4:2 +D5:2 +G5:2 +D5:2"), ("G", "E5:1 F#5:1 +G5:2 A5:1 G5:1 +F5:2"), ("C", "+E5:2 +G5:2 +C6:3 B5:1"), ("C", "+A5:2 +G5:2 +E5:4"),
         ("G", "D5:1 E5:1 D5:1 B4:1 +D5:2 +G5:2"), ("D", "F#5:1 G5:1 A5:1 F#5:1 +D5:2 +C5:2"), ("D", "B4:1 C5:1 D5:1 E5:1 F#5:1 G5:1 A5:1 F#5:1"), ("G", "+G5:2 .:1 G5:1 +G5:2 .:2"))
TURN = (("G", "G5:1 F#5:1 G5:1 B5:1 +D6:2 +B5:2"), ("G", "+B5:1 A5:1 G5:1 E5:1 +D5:4"), ("G", "B4:1 D5:1 G5:1 B5:1 +A5:2 +G5:2"), ("D", "+F#5:6 .:2"),
        ("D", "A5:1 G5:1 F#5:1 E5:1 +D5:2 +F#5:2"), ("D", "A5:1 B5:1 +C6:2 B5:1 A5:1 +F#5:2"), ("D", "+E5:2 +F#5:2 A5:1 F#5:1 E5:1 D5:1"), ("G", "+B4:2 +D5:2 +G5:4"),
        ("G", "G5:1 F#5:1 G5:1 B5:1 +D6:2 +B5:2"), ("G", "+B5:1 A5:1 G5:1 E5:1 +F5:4"), ("C", "+E5:3 G5:1 +C6:4"), ("C", "+C6:1 B5:1 A5:1 G5:1 +E5:4"),
        ("G", "+D5:2 +G5:2 +B5:2 A5:1 G5:1"), ("D", "+F#5:2 +A5:2 +C6:2 B5:1 A5:1"), ("D", "G5:1 F#5:1 E5:1 F#5:1 +A5:2 +F#5:2"), ("G", "+G5:3 D5:1 +G5:2 .:2"))
BRIDGE = (("C", "+E5:4 +G5:4"), ("C", "+A5:2 +G5:2 +E5:4"), ("C", "+G5:3 E5:1 +C5:4"), ("G7", "+D5:6 .:2"), ("G7", "+F5:4 +A5:4"), ("G7", "+B5:2 +A5:2 +F5:4"), ("G7", "D5:1 E5:1 F5:1 D5:1 +B4:2 +D5:2"), ("C", "+C5:2 E5:1 G5:1 +C6:4"),
          ("C", "+E5:4 +G5:4"), ("C", "A5:1 B5:1 +C6:2 B5:1 A5:1 +G5:2"), ("F", "+A5:3 F5:1 +C6:4"), ("F", "+C6:2 +A5:2 +F5:4"), ("C", "+E5:2 +G5:2 +C6:2 +G5:2"), ("G7", "+F5:2 +D5:2 G5:1 F5:1 E5:1 D5:1"), ("C", "+C5:2 +E5:2 +C5:4"), ("D", "A4:1 B4:1 C5:1 C#5:1 D5:1 E5:1 +F#5:2"))
SHAPES = {"G": ("G2", "D3", ("G3", "B3", "D4", "G4", "B4")), "D": ("D3", "A2", ("A3", "C4", "D4", "F#4", "A4")), "C": ("C3", "G2", ("G3", "C4", "E4", "G4", "C5")), "G7": ("G2", "D3", ("G3", "B3", "F4", "G4", "B4")), "F": ("F2", "C3", ("A3", "C4", "F4", "A4", "C5"))}
SCALE = {"G": "GABCDEF#", "D": "GABCDEF#", "C": "CDEFGAB", "G7": "CDEFGAB", "F": "CDEFGAB"}

def _third(note, chord):
    """The scale note two steps below, which is how a conjunto accordion sings."""
    names = {"GABCDEF#": ("G", "A", "B", "C", "D", "E", "F#"), "CDEFGAB": ("C", "D", "E", "F", "G", "A", "B")}[SCALE[chord]]; m = number(note); at = sorted(number(n + str(o)) for n in names for o in range(2, 8)); return at[max(0, np.searchsorted(at, m) - 2)]

def polka(r):
    """The whole tune. Its last two notes walk back up into its first, so nobody hears it start again."""
    bars = VERSE + TURN + BRIDGE + VERSE + TURN[8:-1] + (("G", "+G5:3 D5:1 +G5:2 G4:1 A4:1"),); beat = 60 / 121; step = beat / 4; total = len(bars) * 2 * beat; n = n_of(total); band_ = np.zeros(n + n_of(2)); box_ = np.zeros(n + n_of(2)); swing = 0.16; push = slow(total, r, 0.12, -0.006, 0.006)
    def when(bar, s): t = bar * 2 * beat + s * step + (swing * step if s % 2 else 0); return max(0, t + push[min(n - 1, n_of(t))] + r.normal(0, 0.0045))
    for b, (chord, line) in enumerate(bars):
        s = 0; root, fifth, strings = SHAPES[chord]; fill = b % 8 == 7; phrase = 0.84 + 0.16 * np.sin(np.pi * ((b % 4) + 0.5) / 4)                                                                    # every four bars lean in and ease off
        for word in line.split():                                                           # the accordion
            name, length = word.split(":"); length = int(length); both = name[0] == "+"; name = name.strip("+")
            if name != ".":
                t = when(b, s); d = length * step * (0.9 if length < 3 else 0.84); loud = (0.82 if s % 4 else 1.0) * phrase * r.uniform(0.92, 1.05); m = number(name)
                if length >= 3 and r.random() < 0.5: place(box_, squeeze(m - 1, 0.045, r, 0.7), t); t += 0.036; d -= 0.036
                if length >= 4 and r.random() < 0.55:                                        # a turn on the long ones
                    q = step * 0.5; [place(box_, squeeze(g, q * 0.95, r, loud * 0.85), t + k * q) for k, g in enumerate((m, m + 2, m))]; t += 3 * q; d -= 3 * q
                place(box_, squeeze(m, d, r, loud), t)
                if both: place(box_, squeeze(_third(name, chord), d, r, loud * 0.75), t + r.uniform(0, 0.006))
            s += length
        for k, note in ((0, root), (4, fifth)):                                             # bajo sexto: thumb on the beat with its octave string, brush on the off beat; the upright and the kick under the thumb
            t = when(b, k); m = number(note); g = 0.55 * r.uniform(0.9, 1.08); place(band_, real(STEEL, m, 0.3, r, g, 0.05), t); place(band_, real(STEEL, m + 12, 0.24, r, 0.7 * g, 0.05), t + 0.003); place(band_, real(UPRIGHT, m if m < 44 else m - 12, 0.32, r, 0.75, 0.06), t + 0.004); place(band_, kick(r), t, 0.4)
            if fill and k == 4: [place(band_, snare(r, 0.06), when(b, k + j), 0.22 + 0.06 * j) for j in range(4)]
        for k in (2, 6):
            t = when(b, k); g = 0.3 * r.uniform(0.85, 1.1) * (1.1 if k == 6 else 1)
            for j, note in enumerate(strings): m = number(note); place(band_, real(STEEL, m, 0.075, r, g, 0.05), t + j * 0.0036); place(band_, real(STEEL, m + (12 if j < 2 else 0.05), 0.07, r, 0.7 * g, 0.05), t + j * 0.0036 + 0.0012)
            place(band_, snare(r, 0.08), t + 0.002, 0.34 * r.uniform(0.85, 1.1)); place(band_, hat(r), t, 0.2)
        for k in (0, 4): place(band_, hat(r, 0.03), when(b, k), 0.1)
    lead = drive(bell(bell(high(box_, 300, 1), 1000, 4, 0.8), 2800, 7, 0.8) * 3, 1.0) * (0.9 + 0.1 * slow(len(box_) / SR, r, 0.7)); x = band_ + 2.5 * lead / np.std(lead) * np.std(box_)      # the accordion is the singer: nasal, and well in front
    room = fold(x, 0.5 * low(r.standard_normal(n_of(0.32)), 5200) * np.exp(-clock(0.32) / 0.055) / 12); x = x + room[:len(x)]; return around(x, n)

def in_a_cup(x, r):
    """That recording, out of a phone, dropped in a plastic cup on a tailgate."""
    y = high(low(x, 4300, 3), 330, 3); y = bell(bell(bell(y, 860, 9, 2.6), 1720, 5, 3.2), 2650, 6, 2.2); y = y / np.std(y); y = drive(y * 0.33, 1.9); y = np.round(y * 240) / 240; y = high(low(y, 4600, 2), 300, 2); rattle = band(np.abs(y) * r.standard_normal(len(y)), 2400, 4200, 1); return y + 0.05 * rattle

def conjunto_phone(r):
    x = polka(r); m = n_of(0.5); y = in_a_cup(np.concatenate([x[-m:], x, x[:m]]), r)[m:-m]; return y


# ---- The game's own tune: a baritone guitar a long way from anywhere. (when in beats, note, how long it rings, how hard, slide up from this many semitones below)
TUNE = ((0, "A1", 7.5, 0.9, 0), (0.98, "E2", 6, 0.5, 0), (1.5, "A2", 6, 0.55, 0), (2.5, "C3", 5, 0.75, 0), (3.0, "D3", 5, 0.95, 2), (5.5, "C3", 3, 0.6, 0), (6.0, "A2", 3, 0.6, 0), (6.5, "G2", 5, 0.7, 0),
        (8, "F1", 7.5, 0.9, 0), (9, "C2", 6, 0.5, 0), (9.5, "A2", 6, 0.55, 0), (10.5, "C3", 5, 0.75, 0), (11.0, "E3", 6, 1.0, 2), (13.5, "D3", 3, 0.6, 0), (14.0, "C3", 3, 0.55, 0), (14.5, "A2", 5, 0.7, 0),
        (16, "D1", 7.5, 0.9, 0), (17, "A2", 6, 0.5, 0), (17.5, "D3", 6, 0.55, 0), (18.5, "F3", 5, 0.75, 0), (19.0, "G3", 6, 1.0, 2), (21.0, "F3", 3, 0.6, 0), (21.5, "E3", 3, 0.6, 0), (22.0, "D3", 3, 0.55, 0), (22.5, "C3", 5, 0.7, 0),
        (24, "E1", 8, 0.95, 0), (25, "B1", 6, 0.5, 0), (25.5, "G2", 6, 0.5, 0), (26.5, "D3", 6, 0.8, 0), (27.0, "E3", 7, 0.95, 2),
        (32, "A1", 7.5, 0.85, 0), (33.5, "A2", 6, 0.5, 0), (35, "E3", 6, 0.8, 0), (35.5, "G3", 6, 0.95, 2), (37.5, "E3", 4, 0.6, 0), (38.0, "D3", 5, 0.7, 0),
        (40, "F1", 7.5, 0.85, 0), (41.5, "A2", 6, 0.5, 0), (43, "C3", 5, 0.8, 0), (43.5, "D3", 6, 0.9, 2), (45.5, "C3", 4, 0.6, 0), (46.0, "A2", 5, 0.7, 0),
        (48, "D1", 8, 0.8, 0), (49.5, "D3", 6, 0.5, 0), (51, "F3", 5, 0.75, 0), (51.5, "E3", 7, 0.85, 0), (56, "A1", 9, 0.9, 0), (57, "E2", 8, 0.45, 0), (57.5, "A2", 8, 0.45, 0), (59, "E3", 8, 0.5, 0))

def baritone(note, seconds, hard, r, slide=0, wobble=1.0):
    """A low-tuned electric guitar. slide = semitones it comes up from, wobble = how much the hand shakes the note."""
    f = hz(note); t = clock(seconds); shake = (0.06 * wobble * np.sin(2 * np.pi * 5.1 * t) if slide else 0.014 * np.sin(2 * np.pi * 4.2 * t)) * np.clip((t - 0.5) / 0.6, 0, 1); bend = -slide * np.exp(-np.maximum(t - 0.05, 0) / 0.055)
    x = shelf(low(high(real(CLEAN, note, seconds, r, 1, 0.4, 0, bend + shake, 12), 0.8 * f, 1), 1500 + 5000 * hard ** 1.5, 1), 1200, 9); return x / np.sqrt(np.mean(x[:SR] ** 2)) * 0.22 * hard * min(1, (f / 110) ** 0.8)

def amp(x, tremble=0.0, speed=4.3):
    """An old amplifier a little past clean, breathing."""
    y = low(bell(bell(drive(high(x, 60), 1.6), 180, 2, 0.8), 2500, 6, 0.9), 5200, 2); return y * (1 - tremble * (0.5 + 0.5 * np.sin(2 * np.pi * speed * clock(len(y) / SR))))


def pumpjack(r):
    """One stroke of a pumpjack across the pasture: a slow push you feel, and iron complaining far off."""
    T = 4.0; t = clock(T); x = np.zeros(len(t)); place(x, drop(1.6, 58, 38, 0.12, 1.3, 0.09), 0.02, 1); place(x, drop(1.2, 50, 36, 0.1, 1.0, 0.08), 2.05, 0.6); u = clock(0.9); creak = sweep(tilted(0.9, r, 1), 640 + 160 * np.sin(np.pi * u / 0.9), 22) * np.sin(np.pi * u / 0.9) ** 2; place(x, creak / np.abs(creak).max(), 1.35, 0.035); return x

def title_theme(r):
    beat = 1.0; total = 64 * beat; n = n_of(total); guitar = np.zeros(n + n_of(12)); steel = np.zeros(n + n_of(12))
    for at, note, ring, hard, slide in TUNE: place(guitar, baritone(note, ring * 1.25, hard * r.uniform(0.9, 1.05), r, slide), at * beat + r.normal(0.012, 0.012) + 0.02)
    for at, note, ring, hard in ((29, "B3", 6, 0.5), (30.5, "A3", 6, 0.4), (52.5, "A3", 5, 0.45), (54, "G3", 5, 0.4), (60, "E4", 7, 0.35)): place(steel, baritone(note, ring, hard, r, 3, 2.2), at * beat)
    t = clock(len(guitar) / SR); drone = np.zeros((len(t), 2))
    for f, a, w in ((55.0, 1, 0.011), (55.0 * 1.003, 0.7, 0.017), (82.4, 0.42, 0.023), (110.2, 0.2, 0.031), (164.9, 0.06, 0.013)):
        k = max(1, round(f * total)) / total                                                  # whole cycles in the loop, so it closes
        for side in (0, 1): drone[:, side] += a * np.sin(2 * np.pi * k * t + side * 0.9) * (0.72 + 0.28 * np.sin(2 * np.pi * max(1, round(w * total)) / total * t + side * 1.7 + f))
    wind = np.stack([seamless(band(tilted(total + 4, r, 3), 180, 900, 1) * slow(total + 4, r, 0.18, 0.15, 1) ** 1.5, 4) for _ in (0, 1)], 1); pump = np.zeros(n + n_of(12)); [place(pump, pumpjack(r), 4 * k * beat) for k in range(16)]
    g = amp(guitar, 0.16); s = amp(steel, 0.1); sky = bigsky(4.6, r); send = 0.75 * g + 1.25 * s; far = np.stack([fold(send, sky[:, c])[:len(send) + n_of(5)] for c in (0, 1)], 1)
    out = around(spread(g, -0.12) + 0.65 * spread(s, 0.3), n) + 0.3 * around(far, n); out += 0.052 * drone[:n] + 0.05 * wind + 0.16 * around(spread(pump, 0.0), n); return out

def win_theme(r):
    """The same tune with the sun coming up under it. Ends."""
    beat = 0.78; T = 31.0; out = np.zeros(n_of(T + 6)); pad = np.zeros(n_of(T + 6)); soft = np.zeros(n_of(T + 6))
    chords = (("A1", ("E2", "A2", "C#3", "E3")), ("D2", ("A2", "D3", "F#3", "A3")), ("F#1", ("C#2", "A2", "C#3", "F#3")), ("E2", ("B2", "E3", "G#3", "B3")), ("D2", ("A2", "D3", "F#3", "A3")), ("A1", ("E2", "A2", "C#3", "E3")), ("E1", ("B1", "E2", "G#2", "D3")), ("A1", ("E2", "A2", "C#3", "E3")), ("A1", ("E2", "A2", "E3", "A3")))
    for c, (root, notes) in enumerate(chords):
        t = c * 4 * beat; last = c >= 7; place(out, baritone(root, 4.5 if not last else 8, 0.85, r), t)
        for k, j in enumerate((0, 1, 2, 3, 2, 1, 2) if c < 8 else (0, 1, 2, 3)): place(soft, real(STEEL, notes[j], 2.4, r, 1, 0.8), t + (0.5 + 0.5 * k) * beat + r.normal(0, 0.006), 0.3 * r.uniform(0.85, 1.1))
        if c < 8: [place(pad, edges(squeeze(number(m) + 12, 4 * beat + 0.3, r, 0.35, 0.5), 0.6, 0.7), t) for m in notes[1:]]
    for at, note, ring, hard, slide in ((2.5, "C#3", 3, 0.8, 0), (3, "E3", 5, 1, 2), (5.5, "D3", 2, 0.65, 0), (6, "C#3", 2, 0.65, 0), (6.5, "A2", 3, 0.75, 0), (10.5, "C#3", 3, 0.8, 0), (11, "E3", 4, 1, 2), (12.5, "F#3", 3, 0.8, 0), (13.5, "E3", 2, 0.65, 0), (14, "C#3", 3, 0.7, 0), (14.5, "B2", 3, 0.7, 0),
                                        (18.5, "F#3", 3, 0.8, 0), (19, "A3", 5, 1, 3), (21, "F#3", 2, 0.65, 0), (21.5, "E3", 2, 0.7, 0), (22, "C#3", 3, 0.7, 0), (25, "D3", 2, 0.7, 0), (25.5, "C#3", 2, 0.7, 0), (26, "B2", 3, 0.75, 0), (28, "A2", 7, 0.9, 2), (30, "E3", 7, 0.5, 0), (32, "A3", 7, 0.45, 0)): place(out, baritone(note, ring * 1.3, hard, r, slide), at * beat)
    for k in range(4, 28): place(out, low(kick(r), 140), k * beat, 0.3 if k % 2 == 0 else 0); place(soft, band(white(0.12, r), 2500, 8000, 1) * fall(0.12, 0.07, 0.01), (k + 0.5) * beat, 0.02)
    g = amp(out, 0.08) + 0.9 * soft; sky = bigsky(3.0, r, 3200); dry = spread(g, -0.08) + 0.3 * spread(low(pad, 2600), 0.18); wetness = np.stack([fold(g + 0.3 * pad, sky[:, c])[:len(g)] for c in (0, 1)], 1); x = dry + 0.22 * wetness; t = clock(len(x) / SR); return (x * np.clip((T + 4 - t) / 5, 0, 1)[:, None])[:n_of(T + 4)]

def payday(r):
    """Money in hand: one big strum, the baritone sliding up into it, and the accordion next door grinning."""
    x, y, z = np.zeros((3, n_of(3.6))); place(x, baritone("A1", 3.2, 0.9, r), 0); place(x, baritone("E3", 2.8, 0.8, r, 2), 0.34)
    for k, note in enumerate(("A2", "E3", "A3", "C#4", "E4", "A4")): place(y, real(STEEL, note, 2.6, r, 0.5, 0.8), 0.004 + 0.014 * k); place(y, real(STEEL, note, 2.0, r, 0.3, 0.8), 0.83 + 0.011 * (5 - k))
    for t, note, d in ((0.40, "C#5", 0.09), (0.51, "D5", 0.09), (0.62, "E5", 0.17), (0.83, "A5", 0.8)): [place(z, squeeze(number(note) + k, d, r, g), t) for k, g in ((0, 0.5), (-3, 0.35))]
    g = 0.2 * amp(x) + 1.4 * y + 0.3 * drive(bell(high(z, 300, 1), 1800, 5, 0.8) * 2, 1.0); sky = bigsky(2.4, r); return edges(spread(g, 0) + 0.2 * np.stack([fold(g, sky[:, c])[:len(g)] for c in (0, 1)], 1), 0.001, 0.7)

def failed(r):
    """A low string let down two turns, and a note beside it that does not belong."""
    T = 3.4; t = clock(T + 1); sag = -2.0 * np.clip((t - 0.3) / 1.3, 0, 1) ** 1.4; x = np.zeros(n_of(3.6)); place(x, real(STEEL, "E2", T, r, 0.9, 0.5, 0, sag), 0); place(x, real(STEEL, "E1", T, r, 0.9, 0.5, 0, sag), 0); place(x, real(STEEL, "Bb2", 2.6, r, 0.3, 0.8), 0.03); place(x, real(STEEL, "F3", 2.2, r, 0.18, 0.8), 0.045)
    g = amp(x); place(g, drop(1.0, 66, 38, 0.06, 0.7, 0.004), 0, 0.35); sky = bigsky(2.6, r, 1600); return edges(spread(g, 0) + 0.24 * np.stack([fold(g, sky[:, c])[:len(g)] for c in (0, 1)], 1), 0.001, 0.8)


TABLE = {
    "conjunto_phone": (conjunto_phone, 1, -18, dict(loop=True, quality=4)), "title_theme": (title_theme, 1, -20, dict(loop=True, quality=5)), "win_theme": (win_theme, 1, -18), "payday": (payday, 1, -17), "failed": (failed, 1, -18, dict(floor=26)),
}

if __name__ == "__main__": build(TABLE, sys.argv[1:], "music")
