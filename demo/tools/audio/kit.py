"""The workbench: small tools every sound is built from. 48 kHz, numpy arrays, one channel unless it says stereo."""
import os, subprocess, sys, tempfile
os.environ.setdefault("NUMBA_CACHE_DIR", os.path.join(tempfile.gettempdir(), "df_audio_cache")); sys.dont_write_bytecode = True      # leave nothing behind in this folder
import numpy as np, soundfile as sf
from numba import njit
from scipy import signal

SR = 48000
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "../../assets/audio"))
WORK = os.environ.get("DF_AUDIO_WORK", os.path.join(tempfile.gettempdir(), "df_audio"))      # downloads and half-finished pieces, never in the repository


def n_of(seconds): return int(round(seconds * SR))
def rng(seed): return np.random.default_rng(seed)
def db(x): return 10 ** (x / 20)
def clock(seconds): return np.arange(n_of(seconds)) / SR


# ---- Noise

def white(seconds, r): return r.standard_normal(n_of(seconds))

def tilted(seconds, r, slope):
    """Noise whose level falls by slope dB for every octave: 3 is pink, 6 is brown."""
    n = n_of(seconds); s = np.fft.rfft(r.standard_normal(n)); f = np.maximum(np.fft.rfftfreq(n, 1 / SR), 20)
    x = np.fft.irfft(s * (f / 1000) ** (-slope / 6.02), n); return x / (np.std(x) + 1e-12)

def slow(seconds, r, hz, lo=0.0, hi=1.0):
    """A smooth random line that wanders between lo and hi about hz times a second."""
    n = n_of(seconds); k = max(4, int(seconds * hz * 2) + 4); p = r.random(k)
    x = np.interp(np.linspace(0, k - 1, n), np.arange(k), p); w = max(3, int(SR / hz / 3)); x = signal.oaconvolve(np.pad(x, w, mode="edge"), np.hanning(w) / np.hanning(w).sum(), "same")[w:-w]
    x = (x - x.min()) / (np.ptp(x) + 1e-12); return lo + (hi - lo) * x


# ---- Filters

def _sos(kind, f, order): return signal.butter(order, np.clip(np.asarray(f, float), 5, SR * 0.49), kind, fs=SR, output="sos")
def low(x, f, order=2): return signal.sosfilt(_sos("lowpass", f, order), x, axis=0)
def high(x, f, order=2): return signal.sosfilt(_sos("highpass", f, order), x, axis=0)
def band(x, lo, hi, order=2): return signal.sosfilt(_sos("bandpass", [lo, hi], order), x, axis=0)

def bell(x, f, gain, q=1.0):
    """Lift or cut around f by gain dB."""
    a = 10 ** (gain / 40); w = 2 * np.pi * f / SR; s = np.sin(w) / (2 * q); c = np.cos(w)
    b = np.array([1 + s * a, -2 * c, 1 - s * a]); d = np.array([1 + s / a, -2 * c, 1 - s / a]); return signal.lfilter(b / d[0], d / d[0], x, axis=0)

def shelf(x, f, gain, side="high"):
    a = 10 ** (gain / 40); w = 2 * np.pi * f / SR; c = np.cos(w); s = np.sin(w) / np.sqrt(2); k = 2 * np.sqrt(a) * s; g = 1 if side == "low" else -1
    b = np.array([a * ((a + 1) - g * (a - 1) * c + k), g * 2 * a * ((a - 1) - g * (a + 1) * c), a * ((a + 1) - g * (a - 1) * c - k)])
    d = np.array([(a + 1) + g * (a - 1) * c + k, -g * 2 * ((a - 1) + g * (a + 1) * c), (a + 1) + g * (a - 1) * c - k]); return signal.lfilter(b / d[0], d / d[0], x, axis=0)

@njit(cache=True)
def _svf(x, f, q, mode):
    y = np.empty_like(x); a = b = 0.0
    for i in range(len(x)):
        g = np.tan(np.pi * min(max(f[i], 10.0), SR * 0.49) / SR); k = 1.0 / q[i]; h = 1.0 / (1.0 + g * (g + k))
        v1 = h * (a + g * (x[i] - b)); v2 = b + g * v1; a = 2 * v1 - a; b = 2 * v2 - b
        y[i] = v2 if mode == 0 else (k * v1 if mode == 1 else x[i] - k * v1 - v2)
    return y

def sweep(x, f, q=1.0, mode="band"):
    """A filter that moves: f (and q) can be a number or one value per sample."""
    n = len(x); return _svf(np.asarray(x, float), np.broadcast_to(np.asarray(f, float), n).copy(), np.broadcast_to(np.asarray(q, float), n).copy(), {"low": 0, "band": 1, "high": 2}[mode])


# ---- Shapes over time

def fall(seconds, decay, attack=0.0005):
    """Quick rise, then a natural exponential fall. decay = seconds to lose 60 dB."""
    t = clock(seconds); return np.minimum(t / max(attack, 1e-6), 1) * np.exp(-6.91 * np.maximum(t - attack, 0) / decay)

def curve(seconds, points):
    """A line through (time, value) points, softened at the corners."""
    t = clock(seconds); return np.interp(t, [p[0] for p in points], [p[1] for p in points])

def edges(x, into=0.001, out=0.01):
    x = np.array(x, float); a, b = min(n_of(into), len(x)), min(n_of(out), len(x)); w = np.sin(np.linspace(0, np.pi / 2, a)) ** 2; v = np.cos(np.linspace(0, np.pi / 2, b)) ** 2
    if x.ndim == 2: w, v = w[:, None], v[:, None]
    x[:a] *= w; x[len(x) - b:] *= v; return x


# ---- Building blocks

def struck(seconds, partials, r=None, loose=0.0):
    """A struck object: partials are (Hz, seconds to fall 60 dB, level). loose shakes each one a little so no two hits match."""
    t = clock(seconds); x = np.zeros(len(t))
    for f, d, a in partials:
        if r is not None: f *= 1 + loose * r.uniform(-1, 1); d *= 1 + loose * r.uniform(-1.5, 1.5); a *= 1 + 2 * loose * r.uniform(-1, 1)
        x += a * np.sin(2 * np.pi * f * t + (r.uniform(0, 0.6) if r is not None else 0)) * np.exp(-6.91 * t / max(d, 1e-4))
    return x

def drop(seconds, f0, f1, bend, decay, attack=0.002):
    """A thump whose pitch falls from f0 to f1: the part of a hit you feel in your chest."""
    t = clock(seconds); f = f1 + (f0 - f1) * np.exp(-t / bend); return np.sin(2 * np.pi * np.cumsum(f) / SR) * fall(seconds, decay, attack)

@njit(cache=True)
def _grains(out, at, amp, f, d, noise, bright):
    n = len(out); m = len(noise)
    for k in range(len(at)):
        a = 0.0; w = 2 * np.pi * f[k] / SR; c = np.exp(-6.91 / (d[k] * SR)); re, im = np.sin(k * 1.7), np.cos(k * 1.7); cw, sw = np.cos(w), np.sin(w); e = amp[k]; j = int(k * 7919) % m; prev = 0.0
        length = min(int(d[k] * SR * 1.1), n - at[k])
        for i in range(length):
            re, im = re * cw - im * sw, re * sw + im * cw
            z = noise[(j + i) % m]; hit = (z - prev) * bright[k]; prev = z
            up = min(1.0, i / 6.0); out[at[k] + i] += e * up * (im + hit); e *= c

def grains(seconds, r, rate, size=(1500, 7000), last=(0.0012, 0.006), power=1.6, bright=0.5, level=None):
    """Hundreds of tiny stones knocking together. rate = knocks per second (a number or one per sample); power = how unequal they are."""
    n = n_of(seconds); rate = np.broadcast_to(np.asarray(rate, float), n); at = np.flatnonzero(r.random(n) < rate / SR); k = len(at); out = np.zeros(n)
    if not k: return out
    u = r.random(k); f = np.exp(np.log(size[0]) + (np.log(size[1]) - np.log(size[0])) * u); d = last[1] + (last[0] - last[1]) * u ** 0.6; d = d * r.uniform(0.7, 1.4, k)
    amp = np.minimum(r.pareto(power, k) + 0.15, 9) * (1.15 - 0.7 * u)
    if level is not None: amp = amp * np.asarray(level)[at]
    _grains(out, at.astype(np.int64), amp, f, d, r.standard_normal(1 << 15), np.full(k, bright)); return out

def place(out, x, at, level=1.0):
    """Lay x into out starting at this time."""
    i = n_of(at); m = min(len(x), len(out) - i)
    if m > 0 and i >= 0: out[i:i + m] += level * x[:m]
    return out

def drive(x, amount, bias=0.0):
    """Push it into soft overload, at twice the rate so it stays clean."""
    y = signal.resample_poly(x, 2, 1, axis=0) * amount; y = signal.resample_poly(np.tanh(y + bias) - np.tanh(bias), 1, 2, axis=0)[:len(x)]; return y if amount >= 1 else y * amount / np.tanh(max(amount, 1e-3))

def felt(x, amount=1.0, lo=45, hi=190):
    """The overtones of a low thump. A phone speaker can't play the thump, but with these over it your ear fills it in."""
    y = band(x, lo, hi, 2); y = np.tanh(3.5 * y / (np.abs(y).max() + 1e-9) + 0.35); y = high(low(y, 1100, 2), 260, 2); return amount * y * np.abs(x).max() / (np.abs(y).max() + 1e-9)

def fold(x, ir): return signal.oaconvolve(x, ir)

def respeed(x, factor):
    """Play it faster (factor above 1) or slower, pitch and all, like a tape."""
    n = int(len(x) / factor); up = 1000; down = max(1, int(round(1000 * factor))); y = signal.resample_poly(x, up, down, axis=0); return y[:n]

def lot(seconds, r, tail=0.5, wall=0.085, dull=3500):
    """What the lot does to a loud noise far from the microphone: truck doors, the block wall, thin air."""
    n = n_of(seconds); ir = np.zeros(n); ir[0] = 1
    for _ in range(9): ir[int(r.uniform(0.012, 0.06) * SR)] += r.uniform(0.08, 0.22) * r.choice([-1, 1])
    ir[int(wall * SR)] += 0.35; ir[int(wall * 1.09 * SR)] += 0.2; ir[int(min(wall * 2.4, seconds * 0.9) * SR)] += 0.1
    ir[1:] = low(ir, dull, 1)[1:]; ir += 0.02 * low(r.standard_normal(n), dull, 1) * np.exp(-6.91 * clock(seconds) / tail) * np.minimum(clock(seconds) / 0.03, 1); return ir

def seamless(x, blend):
    """Make a loop: the end is folded over the beginning with equal power."""
    b = n_of(blend); n = len(x) - b; w = np.sin(np.linspace(0, np.pi / 2, b)) ** 2; w = w[:, None] if x.ndim == 2 else w
    y = x[:n].copy(); y[:b] = x[:b] * np.sqrt(w) + x[n:] * np.sqrt(1 - w); return y


# ---- Levels

def _weigh(x):
    y = shelf(x, 1650, 4.0); return signal.sosfilt(signal.butter(2, 38, "highpass", fs=SR, output="sos"), y, axis=0)

def loudness(x):
    """Loudness in LUFS, gated the usual way. For short sounds, of the loudest 0.4 seconds."""
    y = _weigh(x); y = y[:, None] if y.ndim == 1 else y; w, h = n_of(0.4), n_of(0.1); p = np.sum(y ** 2, axis=1)
    c = np.concatenate([[0], np.cumsum(np.pad(p, (0, max(0, w - len(p)))))])
    if len(p) < w * 2: return -0.691 + 10 * np.log10((c[w:] - c[:-w]).max() / w + 1e-12)
    m = (c[w::h] - c[:-w:h][:len(c[w::h])]) / w; l = -0.691 + 10 * np.log10(m + 1e-12); a = m[l > -70]
    if not len(a): return -99.0
    gate = -0.691 + 10 * np.log10(a.mean()) - 10; a = m[l > max(gate, -70)]; return -0.691 + 10 * np.log10(a.mean() + 1e-12)

def level(x, lufs, ceiling=-1.0):
    """Set the loudness, holding peaks under the ceiling with a gentle squeeze rather than a chop."""
    x = x * db(lufs - loudness(x)); c = db(ceiling)
    if np.abs(x).max() > c:
        for _ in range(3): x = squash(x, c); x = x * db(lufs - loudness(x))
        x = x * min(1, c / np.abs(x).max())
    return x

def peak(x, to=-1.0): return x * db(to) / (np.abs(x).max() + 1e-12)

def squash(x, c, ahead=0.002, back=0.06):
    """Look-ahead peak control."""
    m = np.abs(x) if x.ndim == 1 else np.abs(x).max(axis=1); a = n_of(ahead); g = np.minimum(1, c / np.maximum(m, 1e-9)); g = -_hold(-g, 2 * a + 1); g = _ease(g, np.exp(-1 / (back * SR)))
    g = np.convolve(np.pad(g, a, mode="edge"), np.ones(2 * a + 1) / (2 * a + 1), "valid"); return x * (g[:, None] if x.ndim == 2 else g)

def _hold(x, w):
    from scipy.ndimage import maximum_filter1d
    return maximum_filter1d(x, w)

@njit(cache=True)
def _ease(g, k):
    y = np.empty_like(g); e = 1.0
    for i in range(len(g)): e = g[i] if g[i] < e else g[i] + (e - g[i]) * k; y[i] = e
    return y

def tighten(x, before=0.002, floor=-40):
    """Cut the silence before the hit, leaving two milliseconds, and the dead air after it."""
    m = np.abs(x) if x.ndim == 1 else np.abs(x).max(axis=1); top = m.max() + 1e-12; on = np.flatnonzero(m > top * db(-26)); live = np.flatnonzero(m > top * db(floor - 14))
    a = max(0, on[0] - n_of(before)); b = min(len(m), live[-1] + n_of(0.02)); return edges(x[a:b], min(before, 0.002) * 0.7, min(0.02, (b - a) / SR / 4))


# ---- Files

def load(path, mono=True):
    x, sr = sf.read(path, dtype="float64", always_2d=True); x = x.mean(axis=1) if mono else x
    if sr != SR:
        from math import gcd
        g = gcd(SR, sr); x = signal.resample_poly(x, SR // g, sr // g, axis=0)
    return x

def save(name, x, quality=5, loop=False, rate=None):
    """Write assets/audio/<name>.ogg whole: nobody ever sees half a file. Loops carry their first 30 ms again at the end; the game blends the two.
    Anything longer than two seconds goes in at 32 kHz, which takes a third less memory on a phone. Nobody can hear the difference in a crowd or a voice."""
    rate = rate or (32000 if loop or len(x) > 2 * SR else SR); x = np.concatenate([x, x[:n_of(0.03)]]) if loop else x; x = x if rate == SR else signal.resample_poly(x, rate // 16000, 3, axis=0)
    path = os.path.join(OUT, name + ".ogg"); os.makedirs(os.path.dirname(path), exist_ok=True); part = f"{path}.{os.getpid()}.part"
    raw = np.clip(x, -1, 1).astype("<f4").tobytes(); ch = 1 if x.ndim == 1 else x.shape[1]
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(rate), "-ac", str(ch), "-i", "-", "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:a", "+bitexact", "-c:a", "libvorbis", "-q:a", str(quality), "-f", "ogg", part], input=raw, check=True)
    os.replace(part, path); return path


def build(table, only=(), folder="sfx", quality=5):
    """Make every variation of every sound in the table: name -> (function, how many, loudness, extra settings). picks = which takes to keep, chosen by listening. whole = keep the silence in front, the picture counts on it. rate = a lower one for sounds without a top."""
    for name, (make, count, lufs, *more) in table.items():
        if only and name not in only: continue
        opt = more[0] if more else {}; loop = opt.get("loop", False)
        for i in range(count):
            x = np.asarray(make(rng([sum(map(ord, name)), opt["picks"][i] if "picks" in opt else i])), float); x = high(x, opt.get("floor", 32), 2) if not loop else x; x = x if loop or opt.get("whole") else tighten(x, 0.002); x = level(x, lufs, opt.get("ceiling", -1.0))
            save(f"{folder}/{name}" + (f"_{i + 1}" if count > 1 else ""), x, opt.get("quality", quality), loop, opt.get("rate"))
        print(f"{name}: {count} x {len(x) / SR:.2f} s", flush=True)
