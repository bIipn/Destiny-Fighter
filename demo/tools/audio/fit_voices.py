"""Real recordings in, finished lines out: trimmed, cleaned, levelled, placed in the lot, saved with mouth shapes. README.md says how to record them.
    python fit_voices.py folder                 a folder of files named after their lines (in_13.m4a, co_base_1.wav, ...)
    python fit_voices.py take.m4a [lonnie ...]  one long take: the lines are found by their words. Said one twice? The last one counts.
    add --try to see what would happen without changing anything"""
import os, subprocess, sys
from finish import *
import mouths

LINES = {name: (who, group, how, text) for name, who, group, how, text in mouths.script()}

def read(path):
    """Any sound or video file a phone can make."""
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vn", "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"], capture_output=True)
    if p.returncode or len(p.stdout) < 4 * n_of(0.1): sys.exit(f"cannot read {path}: {p.stderr.decode(errors='replace').strip() or 'it is empty'}")
    return np.frombuffer(p.stdout, "<f4").astype(float)

def _frames(x, seconds=0.02):
    h = n_of(seconds); n = len(x) // h; return 10 * np.log10(np.mean(x[:n * h].reshape(n, h) ** 2, axis=1) + 1e-12)

def room(x):
    """How loud the room is and how loud the voice is, in dB."""
    e = _frames(high(x, 90)); return float(np.percentile(e, 8)), float(np.percentile(e, 95))

def clean(x):
    """Take the room out: rumble, then the steady hiss of the air and the fridge, learned from the quietest moments. Gentle, because a little room is better than a watery voice."""
    x = high(x, 75, 2); size, hop = 2048, 512; _, _, s = signal.stft(x, SR, "hann", size, size - hop, boundary="even"); p = np.abs(s) ** 2; e = p[4:].sum(axis=0); calm = e <= np.percentile(e, 12)
    noise = p[:, calm].mean(axis=1, keepdims=True); noise = np.maximum(noise, signal.oaconvolve(noise, np.ones((9, 1)) / 9, "same")); smooth = signal.oaconvolve(p, np.ones((5, 3)) / 15, "same"); g = np.sqrt(np.clip(1 - 2.2 * noise / (smooth + 1e-15), db(-14) ** 2, 1))
    speaking = np.clip((10 * np.log10(e + 1e-15) - 10 * np.log10(np.mean(e[calm]) + 1e-15) - 4) / 8, 0, 1); speaking = np.maximum.reduce([np.roll(speaking, k) for k in range(-6, 13)]); g = g * (0.35 + 0.65 * speaking)
    _, y = signal.istft(s * g, SR, "hann", size, size - hop, boundary=True); return y[:len(x)]

def split(x, gap=1.0):
    """Cut a long take wherever nobody speaks for a second."""
    quiet, loud = room(x); e = signal.medfilt(_frames(high(x, 90)), 5); on = np.flatnonzero(e > max(quiet + 9, loud - 32)); out = []
    for i in on:
        if out and (i - out[-1][1]) * 0.02 < gap: out[-1][1] = i
        else: out.append([i, i])
    return [(max(0, a * 0.02 - 0.15), b * 0.02 + 0.3) for a, b in out if (b - a) * 0.02 > 0.16]

def which(x, names):
    """The line whose words are in this piece, or None. Only the lines asked for can win, so it does not need to be a good listener."""
    d = mouths._listener(); ways = {}
    for n in names:
        words = [w.strip("'") for w in mouths.plain(LINES[n][3]) if w.strip("'")]; ways[" ".join(words)] = n
        for w in words:
            if d.lookup_word(w) is None: d.add_word(w, mouths._spelled(w), True)
    d.add_jsgf_string("lines", "#JSGF V1.0;\ngrammar lines;\npublic <line> = " + " | ".join(f"( {w} )" for w in ways) + " ;"); d.activate_search("lines")
    y = signal.resample_poly(np.pad(x, (n_of(0.2), n_of(0.3))), 1, 3); y = high(y / np.abs(y).max() * 0.7, 180); d.start_utt(); d.process_raw((np.clip(y, -1, 1) * 32000).astype("<i2").tobytes(), full_utt=True); d.end_utt(); h = d.hyp(); return ways.get(h.hypstr) if h else None

def fit(name, x, change):
    who, group, how, text = LINES[name]; quiet, loud = room(x); notes = []
    if np.mean(np.abs(x) > 0.985) > 0.0004: notes.append("it overloaded: record it again a little further away")
    if loud - quiet < 24: notes.append("noisy room: a fridge, a fan, or too far from the phone")
    y = trim(clean(np.pad(x, (n_of(0.1), n_of(0.1)), mode="reflect")), -42, 0.03); y = finish(edges(y, 0.006, 0.06), mood(how)); rows = mouths.shapes(y, text, mouths.width(how)); words = len(mouths.plain(text)); seconds = len(y) / SR
    if seconds > 1.5 + 0.75 * words or seconds < 0.1 * words: notes.append("odd length: are these the right words?")
    if change: save(os.path.join("voice", name), y, 5, rate=32000); mouths.write(name, rows)
    print(f"{name:14} {seconds:5.2f} s   {'; '.join(notes) or 'good'}")

def main(args):
    change = "--try" not in args; args = [a for a in args if a != "--try"]
    if not args: sys.exit(__doc__)
    if os.path.isdir(args[0]):
        found = {}
        for f in sorted(os.listdir(args[0])):
            name = os.path.splitext(f)[0].strip().lower().replace(" ", "_").replace("-", "_")
            if name in LINES: found[name] = read(os.path.join(args[0], f))
            elif f[0] != ".": print(f"{f}: no line is called that, left alone")
        asked = list(LINES)
    else:
        asked = [n for n, l in LINES.items() if len(args) == 1 or l[0] in args[1:] or l[1] in args[1:] or n in args[1:]]; x = read(args[0]); found = {}
        for a, b in split(x):
            piece = x[n_of(a):n_of(b)]; name = which(piece, asked); print(f"{int(a) // 60}:{a % 60:04.1f}  {name + ('  (again, this one counts)' if name in found else '') if name else '?  could not tell which line this is, left out'}")
            if name: found[name] = piece
    for name in LINES:
        if name in found: fit(name, found[name], change)
    left = [n for n in asked if n not in found]; print(f"\n{len(found)} lines {'done' if change else 'would be done'}." + (f" Still the old voice: {', '.join(left)}" if left and len(args) + len(found) > 1 else ""))

if __name__ == "__main__": main(sys.argv[1:])
