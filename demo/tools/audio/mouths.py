"""Mouth shapes for spoken lines: finds where every sound of the known words falls in the recording. Works the same for generated and for real voices.
    python mouths.py [line id ...]      reads assets/audio/voice/<id>.ogg, writes assets/audio/visemes/<id>.txt"""
import functools, re, sys
from kit import *

# What the mouth does for each sound: shape, strength, and for gliding vowels a second shape
SHAPES = {"AA": ("aa", 1.0), "AE": ("aa", .85), "AH": ("aa", .5), "AO": ("O", .95), "AW": ("aa", .95, "U", .6), "AY": ("aa", .95, "I", .55), "EH": ("E", .8), "ER": ("RR", .75), "EY": ("E", .85, "I", .6), "IH": ("I", .6), "IY": ("I", .85),
          "OW": ("O", .95, "U", .65), "OY": ("O", .95, "I", .55), "UH": ("U", .55), "UW": ("U", .85), "B": ("PP", 1), "P": ("PP", 1), "M": ("PP", .95), "F": ("FF", .95), "V": ("FF", .85), "TH": ("TH", .9), "DH": ("TH", .7), "T": ("DD", .7), "D": ("DD", .7),
          "K": ("KK", .7), "G": ("KK", .7), "NG": ("KK", .55), "CH": ("CH", .9), "JH": ("CH", .8), "SH": ("CH", .95), "ZH": ("CH", .8), "S": ("SS", .8), "Z": ("SS", .75), "N": ("nn", .7), "L": ("nn", .75), "R": ("RR", .8), "W": ("U", .85), "Y": ("I", .5), "HH": ("E", .35)}
VOWELS = tuple(k for k in SHAPES if k[0] in "AEIOU")
IPA = {"ɑ": "AA", "æ": "AE", "ʌ": "AH", "ə": "AH", "ɐ": "AH", "ɔ": "AO", "a": "AA", "ɛ": "EH", "e": "EH", "ɜ": "ER", "ɚ": "ER", "ɪ": "IH", "i": "IY", "o": "OW", "ʊ": "UH", "u": "UW", "b": "B", "p": "P", "m": "M", "f": "F", "v": "V", "θ": "TH", "ð": "DH", "t": "T", "ɾ": "T", "d": "D", "k": "K", "ɡ": "G", "g": "G",
       "ŋ": "NG", "ʃ": "SH", "ʒ": "ZH", "s": "S", "z": "Z", "n": "N", "l": "L", "ɫ": "L", "ɹ": "R", "r": "R", "w": "W", "j": "Y", "h": "HH", "x": "HH"}

@functools.lru_cache(None)
def _listener():
    from pocketsphinx import Decoder
    return Decoder(lm=None, loglevel="FATAL", samprate=16000, beam=1e-80, pbeam=1e-80, wbeam=1e-60)

NAMES = {"hardpan": "HH AA R D P AE N", "hardpan's": "HH AA R D P AE N Z", "ofelia's": "OW F IY L IY AH Z", "tizon": "T IY S OW N", "chupa": "CH UW P AH", "chupacabra": "CH UW P AH K AA B R AH", "lechuza": "L EH CH UW S AH", "sabine": "S AH B IY N", "marfa": "M AA R F AH", "pumpjack": "P AH M P JH AE K", "jackalope": "JH AE K AH L OW P"}      # the only words of the script that no dictionary knows

@functools.lru_cache(None)
def _speller():
    from kokoro_onnx.tokenizer import Tokenizer
    return Tokenizer()

def _spelled(word):
    """Sounds of a word that is in no dictionary. New words in the script need either a line in NAMES or the speech packages from README.md."""
    if word in NAMES: return NAMES[word]
    out = []
    for c in _speller().phonemize(word, "en-us").replace("aɪ", "1").replace("aʊ", "2").replace("eɪ", "3").replace("oʊ", "4").replace("ɔɪ", "5").replace("dʒ", "6").replace("tʃ", "7"):
        p = {"1": "AY", "2": "AW", "3": "EY", "4": "OW", "5": "OY", "6": "JH", "7": "CH"}.get(c) or IPA.get(c)
        if p: out.append(p)
    return " ".join(out) or "AH"

NUMBERS = dict(zip("0123456789", "zero one two three four five six seven eight nine".split()))
def plain(text): return re.sub(r"[^a-z' ]", " ", re.sub("[0-9]", lambda m: f" {NUMBERS[m[0]]} ", text.lower().replace("-", " ").replace("’", "'").replace("ó", "o"))).split()

def sounds(x, text):
    """[(start, end, sound)] for the whole recording, or [] when the words cannot be found in it."""
    d = _listener(); words = [w.strip("'") if w.strip("'") else w for w in plain(text)]
    for w in words:
        if d.lookup_word(w) is None: d.add_word(w, _spelled(w), True)
    y = signal.resample_poly(np.pad(x, (n_of(0.12), n_of(0.25))), 1, 3); y = high(y / (np.abs(y).max() + 1e-9) * 0.7, 60 * 3); raw = (np.clip(y, -1, 1) * 32000).astype("<i2").tobytes(); shift = 0.12
    try:
        d.set_align_text(" ".join(words)); d.start_utt(); d.process_raw(raw, full_utt=True); d.end_utt()
        if d.hyp() is None: return []
        d.set_alignment(); d.start_utt(); d.process_raw(raw, full_utt=True); d.end_utt()
        return [(p.start / 100 - shift, (p.start + p.duration) / 100 - shift, p.name.strip("+").rstrip("0123456789")) for w in d.get_alignment() for p in w]
    except RuntimeError: return []

def by_ear(x):
    """When the words cannot be found: open the mouth with the loudness, and let the tone choose between wide, open and round."""
    out = []; hop = 0.05
    for i in range(int(len(x) / SR / hop)):
        s = x[n_of(i * hop):n_of((i + 1.6) * hop)]; e = np.sqrt(np.mean(s ** 2) + 1e-12); f = np.abs(np.fft.rfft(s * np.hanning(len(s)))); q = np.fft.rfftfreq(len(s), 1 / SR); m = (f * q).sum() / (f.sum() + 1e-9); out.append((i * hop, e, m))
    top = max((e for _, e, _ in out), default=1); return [(t, "Sil", 0) if e < 0.06 * top else (t, "SS" if m > 3600 else "E" if m > 1700 else "aa" if m > 900 else "O", min(1, 0.25 + 0.9 * e / top)) for t, e, m in out]

def shapes(x, text, wide=1.0):
    """Rows of (seconds, shape, strength). wide = how far this person opens up: 0.75 for a mumble, 1.2 for a holler."""
    found = sounds(x, text); rows = []; e = np.sqrt(np.convolve(x ** 2, np.ones(960) / 960, "same")); top = np.percentile(e, 97) + 1e-9; missed = e > 0.25 * top
    for a, b, p in found:
        if p in SHAPES: missed[n_of(max(a, 0)):n_of(max(b, 0) + 0.06)] = False
    if not found or missed.sum() > 0.2 * (e > 0.25 * top).sum(): return by_ear(x)                             # laughs, and takes that wandered off the script
    for a, b, p in found:
        if b <= 0: continue
        a = max(a, 0); s = SHAPES.get(p)
        if s is None: rows.append((a, "Sil", 0)); continue
        loud = e[min(len(e) - 1, n_of(a)):max(n_of(b), n_of(a) + 1)]; k = np.clip(0.62 + 0.45 * (loud.max() if len(loud) else 0) / top, 0.5, 1.07) * wide if p in VOWELS else 1; rows.append((a, s[0], min(1, s[1] * k)))
        if len(s) == 4: rows.append((a + 0.58 * (b - a), s[2], min(1, s[3] * k)))
    end = found[-1][1]; rows.append((min(end, len(x) / SR), "Sil", 0)); out = []
    for r in rows:
        if out and out[-1][1] == r[1] and abs(out[-1][2] - r[2]) < 0.08: continue
        out.append(r)
    return out

def write(name, rows):
    path = os.path.join(OUT, "visemes", name + ".txt"); os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".part", "w") as f: f.write("".join(f"{t:.2f} {s} {w:.2f}\n" for t, s, w in rows))
    os.replace(path + ".part", path)

def script():
    """Every line of voice.txt: (id, speaker, group, how, words)."""
    for row in open(os.path.join(OUT, "voice.txt"), encoding="utf-8"):
        p = [c.strip() for c in row.split("|")]
        if row.strip() and row[0] != "#" and len(p) == 5: yield p

WIDE = (("holler", 1.2), ("hype", 1.12), ("shout", 1.2), ("quiet", 0.8), ("low", 0.8), ("flat", 0.85), ("dry", 0.85))
def width(how): return next((v for k, v in WIDE if k in how), 1.0)

def main(only=()):
    for name, who, group, how, words in script():
        if only and name not in only: continue
        path = os.path.join(OUT, "voice", name + ".ogg")
        if os.path.exists(path): write(name, shapes(load(path), words, width(how)))
        else: print("no recording for", name)

if __name__ == "__main__": main(sys.argv[1:])
