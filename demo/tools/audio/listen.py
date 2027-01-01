"""Two trained listeners, for judging sounds with nobody in the room. One writes down the words it hears in a spoken line; the other grew up on real recordings and says what a sound is.
    python listen.py file.ogg ..."""
import functools, os, re, sys
from kit import *
import fetch

def _folder(name): return os.path.join(fetch.SPEECH, name) + "/"

# ---- Words

@functools.lru_cache(None)
def _words():
    import sherpa_onnx as so
    p = _folder("listener"); return so.OfflineRecognizer.from_transducer(encoder=p + "encoder.int8.onnx", decoder=p + "decoder.int8.onnx", joiner=p + "joiner.int8.onnx", tokens=p + "tokens.txt", num_threads=1, model_type="nemo_transducer")

def heard(x):
    """[(word, second it starts)]"""
    s = _words().create_stream(); y = signal.resample_poly(np.pad(x, (4800, 9600)), 1, 3).astype(np.float32); s.accept_waveform(16000, y / (np.abs(y).max() + 1e-9) * 0.6); _words().decode_stream(s); out = []
    for bit, at in zip(s.result.tokens, s.result.timestamps):
        if bit[0] in " ▁" or not out: out.append([bit.strip(" ▁"), at - 0.1])
        else: out[-1][0] += bit
    return out

def understood(x): return " ".join(w for w, _ in heard(x))

@functools.lru_cache(None)
def _lot(): x = high(load(fetch.path("room_talk")), 150, 2); return x / np.std(x)

def through(x, crowd=0.7):
    """The words that still come through when a crowd is talking behind them, nearly as loud."""
    y = np.pad(x, (n_of(0.3), n_of(0.3))) / np.std(x); return understood(y + crowd * np.resize(_lot(), len(y)))

SAME = {"bunhard panescalante": "boone hard pan escalante", "bunhard": "boone hard", "an'": "and", "ophelia's": "ofelia's", "why it's": "wyatt's", "alright": "all right", "cattlegate": "cattle gate", "hard pan's": "hardpan's", "hard pans": "hardpan's", "1": "one", "2": "two", "4": "four",
        "boonhard panescalante": "boone hard pan escalante", "boonhard": "boone hard", "a scalante": "escalante", "scalante": "escalante", "escalanti": "escalante", "boon": "boone", "rignine": "rig nine", "strouther": "strother", "struther": "strother", "strothers": "strother", "strauther": "strother", "stroller": "strother", "ophelia": "ofelia", "ovilia": "ofelia", "ahs": "eyes", "ah": "i", "mah": "my", "ahm": "i'm", "im": "i'm", "raht": "right", "em": "him", "goin": "going", "gonna": "going to", "oughta": "ought to", "ok": "okay", "yall": "y'all", "hard pan": "hardpan", "9": "nine", "24": "twenty four", "4th": "fourth", "80": "eighty", "100": "a hundred", "140": "a hundred and forty", "500": "five hundred", "$500": "five hundred dollars", "40": "forty", "3": "three", "10": "ten"}

def _plain(t):
    t = " " + re.sub(r"[^a-z0-9$' ]", " ", t.lower().replace("-", " ").replace("’", "'")) + " "
    for a, b in SAME.items(): t = t.replace(f" {a} ", f" {b} ")
    return [w.strip("'").replace("in'", "ing") for w in t.split()]

def missed(want, got):
    """Share of the words that did not come through."""
    a, b = _plain(want), _plain(got); d = np.arange(len(b) + 1)
    for i, w in enumerate(a, 1):
        p = d.copy(); d[0] = i
        for j, v in enumerate(b, 1): d[j] = min(p[j] + 1, d[j - 1] + 1, p[j - 1] + (w != v and w.rstrip("gs") != v.rstrip("gs")))
    return float(d[-1]) / max(1, len(a))

# ---- Sounds

@functools.lru_cache(None)
def _sounds():
    import sherpa_onnx as so
    p = _folder("ears"); return so.AudioTagging(so.AudioTaggingConfig(model=so.AudioTaggingModelConfig(ced=p + "model.onnx", num_threads=1, provider="cpu"), labels=p + "class_labels_indices.csv", top_k=527))

def hear(x, top=6):
    """[(what it could be, how sure)] for up to nine seconds of sound, out of 527 kinds."""
    x = (x if x.ndim == 1 else x.mean(axis=1))[:9 * SR]; s = _sounds().create_stream(); s.accept_waveform(16000, signal.resample_poly(x / (np.abs(x).max() + 1e-9) * 0.5, 1, 3).astype(np.float32)); return [(e.name, round(float(e.prob), 2)) for e in _sounds().compute(s, top)]

@functools.lru_cache(None)
def _outside(): x = high(load(fetch.path("summer_night")), 150, 2); return x / np.std(x)

def alive(x):
    """How little a voice sounds like a machine, 1 = not at all. Judged with a little night around it, the way it is heard in the game."""
    y = np.pad(x, (n_of(0.3), n_of(0.3))) / np.std(x) * 0.1; return 1.0 - dict(hear(y + 0.0018 * np.resize(_outside(), len(y)), 527))["Speech synthesizer"]

if __name__ == "__main__":
    for f in sys.argv[1:]: x = load(f); print(f"{os.path.basename(f):24} {len(x) / SR:5.1f} s  {loudness(x):6.1f} LUFS  {', '.join(f'{a} {p:.2f}' for a, p in hear(x))}" + (f'  "{understood(x)}"' if "voice" in f else ""))
