"""Speaking voices: the speech engine, blending of its voices into new people, and an effort control that turns talk into hollering."""
import functools, os
import numpy as np, pyworld
import fetch
from finish import *

MEN = ("am_adam", "am_echo", "am_eric", "am_fenrir", "am_liam", "am_michael", "am_onyx", "am_puck")
WOMEN = ("af_bella", "af_heart", "af_kore", "af_nicole", "af_nova", "af_sarah", "af_sky", "af_alloy")


@functools.lru_cache(None)
def engine():
    import onnxruntime as ort
    from kokoro_onnx import Kokoro
    o = ort.SessionOptions(); o.intra_op_num_threads = int(os.environ.get("DF_THREADS", 2)); o.inter_op_num_threads = 1
    return Kokoro.from_session(ort.InferenceSession(os.path.join(fetch.SPEECH, "kokoro-v1.0.onnx"), o, providers=["CPUExecutionProvider"]), os.path.join(fetch.SPEECH, "voices-v1.0.bin"))

def person(**blend):
    """A new person: a weighted blend of the engine's voices, person(am_puck=0.6, am_liam=0.4)."""
    total = sum(blend.values()); return sum(engine().get_voice_style(k) * (w / total) for k, w in blend.items())

def stranger(r, women=0.2):
    """Somebody nobody has met before."""
    pool = WOMEN if r.random() < women else MEN; k = r.choice(pool, 3, replace=False); w = r.dirichlet((1.2, 0.8, 0.5)); return person(**{str(a): float(b) for a, b in zip(k, w)})

def speak(words, who, speed=1.0, sounds=False):
    """Say it. words are ordinary text, or phonetic spelling when sounds is True. Returns 48 kHz, silence trimmed."""
    x, sr = engine().create(words, voice=who, speed=speed, lang="en-us", is_phonemes=sounds, trim=False); x = signal.resample_poly(np.asarray(x, float), 2, 1); return trim(x)


# ---- Effort: what changes in a voice when it has to cross a parking lot

def world(x):
    x = np.ascontiguousarray(x, float); f, t = pyworld.harvest(x, SR, 65, 620, 5.0); f = pyworld.stonemask(x, f, t, SR); return f, pyworld.cheaptrick(x, f, t, SR), pyworld.d4c(x, f, t, SR)

def warp(sp, ratio):
    """Move every resonance of the mouth and throat up (above 1, smaller person) or down (bigger)."""
    n = sp.shape[1]; at = np.clip(np.arange(n) / np.broadcast_to(np.asarray(ratio, float), n), 0, n - 1); return np.exp(np.array([np.interp(at, np.arange(n), row) for row in np.log(sp + 1e-16)]))

def sized(x, ratio):
    """Move the resonances of a recording (above 1 = smaller person) and leave the rest of it alone: the pitch, the cracks, the spit. Slowing a man down makes his throat grow with him; this puts it back."""
    x = np.ascontiguousarray(x, float); f, t = pyworld.harvest(x, SR, 50, 620, 5.0); sp = pyworld.cheaptrick(x, pyworld.stonemask(x, f, t, SR), t, SR, f0_floor=50.0); g = np.clip(np.sqrt(warp(sp, ratio) / (sp + 1e-16)), 0.03, 20)
    n = 2 * (sp.shape[1] - 1); h = n_of(0.005); w = np.hanning(n + 1)[:n]; y = np.pad(x, (n // 2, n)); out = np.zeros(len(y)); s = np.zeros(len(y))
    for i in range(min(len(g), (len(y) - n) // h + 1)): a = i * h; out[a:a + n] += np.fft.irfft(np.fft.rfft(y[a:a + n] * w) * g[i]) * w; s[a:a + n] += w * w
    return (out / np.maximum(s, 1e-3))[n // 2:n // 2 + len(x)]

def quicker(x, k, piece=0.024):
    """k times as fast at the same pitch: pieces laid over each other where the waves fit best."""
    n = n_of(piece); h = n // 2; far = n_of(0.009); w = np.hanning(n + 1)[:n]; m = int((len(x) - n - far) / (h * k)); out = np.zeros(m * h + n); s = np.zeros(m * h + n); at = 0
    for i in range(m):
        want = int(i * h * k); tail = x[at + h:at + h + n]; lo = max(0, want - far); hi = min(len(x) - n, want + far)
        if i and len(tail) == n and hi > lo: c = signal.correlate(x[lo:hi + n], tail, "valid"); want = lo + int(np.argmax(c / (np.sqrt(np.convolve(x[lo:hi + n] ** 2, np.ones(n), "valid")) + 1e-9)))
        at = min(want, len(x) - n); out[i * h:i * h + n] += x[at:at + n] * w; s[i * h:i * h + n] += w
    return out / np.maximum(s, 1e-2)

def reshape(x, pitch=1.0, swing=1.0, size=1.0, bright=0.0, slowly=1.0, rough=0.0, breath=0.0, lift=None, r=None, drawl=0.0):
    """Take a voice apart and put it back differently. pitch and size are ratios (size above 1 = bigger body), swing exaggerates the melody, bright tilts the tone (dB per octave above 700 Hz),
    slowly stretches time, drawl stretches only the vowels, rough adds a torn edge, breath adds air, lift = pitch curve in semitones over the whole line."""
    f, sp, ap = world(x); voiced = f > 0
    if voiced.any():
        mid = np.exp(np.mean(np.log(f[voiced]))); g = np.where(voiced, mid * pitch * (np.maximum(f, 1) / mid) ** swing, 0)
        if lift is not None: g = g * 2 ** (np.interp(np.linspace(0, 1, len(g)), np.linspace(0, 1, len(lift)), lift) / 12)
        if rough and r is not None: j = r.standard_normal(len(g)); g = g * np.exp(0.012 * rough * j) * (1 - 0.05 * rough * (r.random(len(g)) < 0.12 * rough))
        f = np.where(voiced, g, 0)
    freq = np.linspace(0, SR / 2, sp.shape[1])
    if size != 1.0: sp = warp(sp, 1 / size)
    if bright: sp = sp * (10 ** (bright * np.log2(np.maximum(freq, 700) / 700) / 10))[None]
    if breath: ap = np.clip(ap + breath * (freq / (SR / 2))[None] ** 0.5, 0, 1)
    if rough: ap = np.clip(ap + 0.18 * rough * (freq > 1500)[None], 0, 1)
    if slowly != 1.0 or drawl:
        e = np.log(sp.sum(axis=1) + 1e-12); loud = signal.savgol_filter((voiced & (e > np.percentile(e[voiced], 45) if voiced.any() else voiced)).astype(float), 9, 1) if len(e) > 9 else voiced.astype(float)
        pace = slowly * (1 + drawl * np.clip(loud, 0, 1)); t = np.concatenate([[0], np.cumsum(pace)])[:-1]; at = np.interp(np.arange(0, t[-1]), t, np.arange(len(t))); i = np.clip(at.astype(int), 0, len(f) - 2); u = (at - i)[:, None]
        f = np.where((f[i] > 0) & (f[i + 1] > 0), f[i] * (1 - u[:, 0]) + f[i + 1] * u[:, 0], np.where(u[:, 0] < 0.5, f[i], f[i + 1])); sp = np.exp(np.log(sp[i] + 1e-16) * (1 - u) + np.log(sp[i + 1] + 1e-16) * u); ap = ap[i] * (1 - u) + ap[i + 1] * u
    return pyworld.synthesize(np.ascontiguousarray(f), np.ascontiguousarray(sp), np.ascontiguousarray(ap), SR, 5.0)

def holler(x, r, effort=1.0):
    """The same person louder. 1 = over the noise of a crowd, 2 = across a parking lot. Higher and wider melody, open mouth, pressed throat, torn at the top."""
    y = reshape(x, 1 + 0.36 * effort, 1 + 0.2 * effort, 1 - 0.03 * effort, 1.3 * effort, 1 + 0.03 * effort, 0.45 * effort, 0, None, r); y = bell(bell(high(y, 140 + 40 * effort), 950, 1.8 * effort, 0.8), 2900, 3 * effort, 0.8)
    return drive(press(y / (np.abs(y).max() + 1e-9), 1 + 1.5 * effort), 1.0 + 0.5 * effort)
