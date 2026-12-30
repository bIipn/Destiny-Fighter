"""The instruments, played from real recordings of single notes (FluidR3, MIT licence), and the big empty space around them."""
import functools, os, struct
from kit import *

STEPS = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
def hz(note):
    """'A2' or 'F#4' or 'Bb3' or a midi number, to Hz."""
    if isinstance(note, str): m = STEPS[note[0]] + {"#": 1, "b": -1}.get(note[1], 0) + 12 * (int(note[-1]) + 1)
    else: m = note
    return 440.0 * 2 ** ((m - 69) / 12)

def number(note): return round(69 + 12 * np.log2(hz(note) / 440)) if isinstance(note, str) else note

# ---- One recorded note every few semitones

ACCORDION = {60: "Accordian C5(L)", 66: "Accordian F#5(L)", 72: "Accordian C6(L)", 78: "Accordian F#6(L)", 84: "Accordian C7(L)", 90: "Accordian F#7(L)"}
CLEAN = {40: "Clean F10", 45: "Clean F20", 50: "Clean F30", 55: "Clean F40", 59: "Clean F50", 64: "Clean F60", 69: "Clean F65", 71: "Clean F67"}
STEEL = {40: "Steel E3", 45: "Steel A3", 50: "Steel D4", 55: "Steel G4", 59: "Steel B4", 64: "Steel E5", 69: "Steel A5", 71: "Steel B6"}
UPRIGHT = {28: "Acoustic Bass E2", 36: "Acoustic Bass C3", 41: "Acoustic Bass F3", 46: "Acoustic Bass A#3", 54: "Acoustic Bass F#4"}

@functools.lru_cache(None)
def _font():
    """Where every recording sits inside the instrument file: {name: (first, last, start and end of the part that can go round, rate)}, and all the samples."""
    path = next((p for p in (os.path.join(WORK, "open", "FluidR3_GM.sf2"), "/usr/share/sounds/sf2/FluidR3_GM.sf2") if os.path.exists(p)), None)
    if not path: raise SystemExit("the sampled instruments are missing: see README.md")
    data = np.memmap(path, np.uint8, "r"); names = {}; samples = None; at = 12
    while at < len(data) - 8:
        size = struct.unpack("<I", data[at + 4:at + 8].tobytes())[0]; inner = at + 12                      # a chunk: name, size, then more chunks inside
        while bytes(data[at:at + 4]) == b"LIST" and inner < at + 8 + size:
            kind = bytes(data[inner:inner + 4]); n = struct.unpack("<I", data[inner + 4:inner + 8].tobytes())[0]; body = data[inner + 8:inner + 8 + n]; inner += 8 + n + (n & 1)
            if kind == b"smpl": samples = body.view("<i2")
            if kind == b"shdr":
                for row in struct.iter_unpack("<20sIIIIIBbHH", body.tobytes()): names[row[0].split(b"\0")[0].decode("latin1").strip()] = row[1:6]
        at += 8 + size + (size & 1)
    return names, samples

@functools.lru_cache(None)
def recorded(name, seconds=0):
    """One recording, at our rate. Asked for longer than it lasts, it rings on: its last moment goes round, getting quieter and duller the way a string does."""
    names, samples = _font(); a, b, c, d, rate = names[name]; x = samples[a:b].astype(float) / 32768
    if seconds * rate > len(x) and d - c > 40:
        at = lambda u: np.sqrt(np.mean(x[int(u * len(x)):int(u * len(x)) + rate // 12] ** 2)); dying = max(1.2, np.log(at(0.3) / at(0.88)) / (0.58 * len(x) / rate)); n = int(seconds * rate) - (d - a); t = np.arange(n) / rate; round_ = np.tile(x[c - a:d - a], n // (d - c) + 1)[:n]; dull = signal.sosfilt(signal.butter(1, 700, "low", fs=rate, output="sos"), round_); u = np.exp(-t / 1.5)
        x = np.concatenate([x[:d - a], (u * round_ + (1 - u) * dull) * np.exp(-dying * t)])
    return x if rate == SR else signal.resample_poly(x, 480, rate // 100)

def real(kind, note, seconds, r, loud=1.0, damp=0.03, start=0.0, sag=None, ring=0):
    """One note of a recorded instrument, tuned from the nearest one there is, stopped by a hand after so many seconds. sag = a pitch curve in semitones, one value per sample. ring = how long the recording should be able to last."""
    m = number(note); near = min(kind, key=lambda k: abs(k - m)); x = recorded(kind[near], ring); step = 2 ** ((m - near + r.normal(0, 0.03)) / 12); at = n_of(start) + (np.arange(n_of(seconds + damp)) * step if sag is None else np.cumsum(step * 2 ** (sag[:n_of(seconds + damp)] / 12))); at = at[at < len(x) - 2]; n = len(at); y = np.interp(at, np.arange(len(x)), x)
    d = min(n_of(damp), n); y[n - d:] *= np.cos(np.linspace(0, np.pi / 2, d)) ** 2; return y * loud

def squeeze(note, seconds, r, loud=1.0, soft=0.0):
    """An accordion button. Two or three reeds, blown by a bellows that swells a little on every note. soft = seconds to come in."""
    x = real(ACCORDION, note, seconds, r, 1.0, 0.02, 0.012 * r.random()); t = clock(len(x) / SR); t = t[:len(x)] if len(t) >= len(x) else np.pad(t, (0, len(x) - len(t)), "edge"); swell = (0.82 + 0.18 * np.sin(np.pi * np.clip(t / max(seconds, 0.05), 0, 1))) * np.minimum(t / max(soft, 0.006), 1); return high(x * swell, 180, 1) * loud

def kick(r): return real({0: "Std Kick 2(L)"}, 0, 0.3, r, 0.9)
def snare(r, ring=0.09): x = real({0: "Power Snare 1(L)"}, 1.5, 0.3, r, 0.8); return x * np.exp(-6.91 * np.arange(len(x)) / SR / ring / 2)
def hat(r, ring=0.05): x = real({0: "Hi-Hat Closed(L)"}, 0, 0.2, r, 0.6); return x * np.exp(-6.91 * np.arange(len(x)) / SR / ring / 2)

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

def around(x, n):
    """Fold what rings on past the end back over the start, so the loop has no seam."""
    y = x[:n].copy(); tail = x[n:]
    while len(tail): m = min(len(tail), n); y[:m] += tail[:m]; tail = tail[m:]
    return y
