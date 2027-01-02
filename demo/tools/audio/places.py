"""The sound of the new places: THE PLAZA on the night of its feast, THE HIGH YARD above the gorge, and stone and carpet under a boot and a back.
    python places.py fetch          the recordings it needs on top of the others, 60 MB
    python places.py credits        who made what
    python places.py [name ...]     writes assets/audio/places/*.ogg
"""
import functools, os, sys
from urllib.parse import quote
import fetch, throat
from versus_clips import esc, pack, DUCK, BURNES
from fetch import CC, BL
from pieces import *
from fight import layers, bones, meat, middle, puff
from versus_blows import slab, thump, flesh
from crowd import LAUGHS, person, pickle, real as steady
from band import number, around, real
from place import air

# ---- What they are made of

ORCHESTRA = "https://raw.githubusercontent.com/sgossner/VSCO-2-CE/52ceb8232052f43e60090dbdccc6eff7d0252ac2/"      # an orchestra note by note, CC0
TRUMPET = ["A2", "C3", "D#3", "G3", "A#3", "D4", "F4", "A4", "C5"]; CLARINET = ["F3", "A#3", "D4", "A#4", "D5"]; TUBA = ["A#0", "D#1", "F1", "A#1", "D2", "F2"]      # they sound an octave above these names

def notes(**files): fetch.CLIPS.update({name: (ORCHESTRA + quote(file), "Versilian Studios", "https://github.com/sgossner/VSCO-2-CE", "CC0") for name, file in files.items()})

for k in TRUMPET: notes(**{f"trumpet_{k}": f"Brass/Trumpet/sus/Sum_SHTrumpet_sus_{k}_v3_rr1.wav"}, **{f"trumpet_{k}_short{i}": f"Brass/Trumpet/stac/Sum_SHTrumpet_stac_{k}_v3_rr{i}.wav" for i in (1, 2)})
for k in CLARINET: notes(**{f"clarinet_{k}": f"Woodwinds/Clarinet/susLong/DCClar_susLong_{k}_v3_rr1_sum.wav"}, **{f"clarinet_{k}_short{i}": f"Woodwinds/Clarinet/stac/DCClar_stac_{k}_v3_rr{i}_sum.wav" for i in (1, 2)})
for k in TUBA: notes(**{f"tuba_{k}_short{i}": f"Brass/Tuba/stac/Tuba3_stac_{k}_v2_rr{i}_Sum.wav" for i in (1, 2, 3, 4)})
notes(**{f"cowbell{k}": f"Percussion/Cowbell1_Hit_v{v}_rr{i}_Sum.wav" for k, (v, i) in enumerate(((2, 1), (2, 2), (4, 1), (4, 2)))}, **{f"anvil{v}": f"Percussion/Anvil_Hit1_v{v}_Sum.wav" for v in (1, 2, 3)}, **{f"temple{i}": f"Miscellania Raw/Misc 2/NepaleseBells/fx{i}_short_r01_main.wav" for i in (1, 2, 3)})
notes(**{f"snare{v}_{i}": f"Percussion/Snare2-HitSN_v{v}_rr{i}_Sum.wav" for v in (3, 5, 7, 9) for i in (1, 2)})

esc("CC BY", "ramagochi", 119647, rocket1="4A-48", rocket2="4B-48")
esc("CC BY", "ramagochi", 119648, volley="4D-48")
esc("CC0", "soundmary", 117615, bang1="2B-48", bang2="2C-48", bang3="2D-48")
esc("CC0", "daveincamas", 160614, screech1="5A-48", screech2="5C-48", screech3="5G-48")
esc("CC BY", "Peaveycroquette", 78381, small_bell="2A-46")
esc("CC0", "ReadeOnly", 186935, motor="4A-44")
esc("CC BY", "OBXJohn", 242932, child1="5A-26", child2="5B-26")
esc("CC0", "caculo", 164243, child3="4A-26")
esc("CC0", "keweldog", 182795, sparrows="4A-14")
esc("CC BY", "matucha", 115546, far_bang="1A-48")
esc("CC0", "Jace", 155312, dog_far="3A-0")
esc("CC BY", "Leandros.Ntounis", 163609, rocks1="4A-16", rocks2="4B-16")
esc("CC0", "toiletrolltube", 179496, howl1="5A-16", howl2="5B-16")
esc("CC BY", "dobroide", 51035, rush1="1A-16")
esc("CC BY", "dobroide", 51036, rush2="1A-16")
esc("CC BY", "reinsamba", 119161, sheep1="2A-8", sheep2="2C-8")
esc("CC0", "Q.K.", 56234, jackdaw="1A-9")
pack("100-CC0-SFX", *DUCK, **{f"dishes{i}": f"dishes_0{i}.ogg" for i in range(1, 5)})
pack("100-cc0-sfx-2", *DUCK, **{f"glass{i}": f"sfx100v2_glass_0{i}.ogg" for i in range(1, 7)})
pack("Micro Pack - Kitchen Knives", *BURNES, **{f"cleaver{i}": f"Big Knife - Tap {i}.wav" for i in range(1, 4)})
pack("BB_Retail Therapy Sample Pack", *BURNES, **{f"bowl{i}": f"Ceramic Bowl {i}.wav" for i in range(1, 8)}, **{f"tarp{i}": f"Crumple Thick Plastic {i}.wav" for i in range(1, 4)}, **{f"canvas{i}": f"Course Fabric {i}.wav" for i in range(1, 6)})
pack("kenney_impactsounds/Audio", "Kenney", "https://kenney.nl/assets/impact-sounds", **{f"board{i}": f"impactWood_light_00{i}.ogg" for i in range(5)})
pack("Micro Pack - Paper Cutter", *BURNES, paper1="Paper Flutter.wav", paper2="Paper Flutter 2.wav", paper3="Paper Flutter 3.wav")
fetch.CLIPS.update({"big_bell": (CC + "environment/ambient/church_bells.ogg", "Nox_Sound", 563885, "CC0"), "birds": (BL + "birds.ogg", "kvgarlic", 156826, "CC0"), "stream": (BL + "stream.ogg", "gluckose", 333987, "CC0"),
    **{f"paving{i}": (CC + f"plmove/walk_t_rock_floor_{i}.ogg", "samulis", 197782 - i, "CC0") for i in range(1, 5)}, **{f"paving{i + 4}": (CC + f"plmove/walk_t_concrete_{i}.ogg", "InspectorJ", 336598, "CC BY 3.0") for i in range(1, 9)}, **{f"carpet{i}": (CC + f"plmove/walk_t_carpet/walk_t_carpet_{i}.ogg", "taure", 575321, "CC0") for i in range(1, 9)}, **{f"barefoot{i}": (CC + f"plmove/walk_barefoot_{i}.ogg", "SpliceSound", 338106, "CC0") for i in range(1, 11)}})


# ---- What a place throws back

def walls(seconds, r, echoes, tail, dull, wash, start=0.03):
    """echoes = (seconds later, how loud, Hz above which it is gone). No wall is flat, so each comes back as a handful. After them a wash that gets darker while it dies: tail = its length, wash = how loud it is, start = when it begins."""
    n = n_of(seconds); ir = np.zeros(n); ir[0] = 1; t = clock(seconds); click = np.zeros(n_of(0.02)); click[0] = 1
    for at, loud, hz in echoes:
        for k in range(6): place(ir, low(click, hz * r.uniform(0.8, 1.2), 1), at + (r.uniform(0.001, 0.016) if k else 0), loud * (0.6 if not k else r.uniform(0.12, 0.34)))
    late = sum(band(r.standard_normal(n), lo, hi, 1) * np.exp(-6.91 * t / (tail * live)) for lo, hi, live in ((150, 420, 1.0), (420, 1100, 0.9), (1100, dull, 0.6), (dull, 2.4 * dull, 0.3))); return ir + wash * late / np.sqrt(np.sum(late ** 2)) * np.clip((t - start) / (0.05 + start), 0, 1)

PLAZA = ((0.058, 0.16, 4200), (0.104, 0.14, 3600), (0.213, 0.42, 3400), (0.289, 0.13, 2400), (0.401, 0.19, 2000), (0.566, 0.07, 1500))      # shop fronts, then the church front, then both again
def square(x, r, wash=0.2, tail=1.5): return fold(x, walls(tail * 1.1, r, PLAZA, tail, 2600, wash))

GORGE = ((0.61, 0.34, 1700), (1.07, 0.19, 1200), (1.58, 0.11, 900), (2.3, 0.06, 650))      # the far wall of the gorge, then others behind it, each duller than the last
def gorge(x, r, loud=1.0): return fold(x, walls(4.6, r, tuple((t, g * loud, hz) for t, g, hz in GORGE), 4.2, 1300, 0.2 * loud, 0.5))

def goes_on(x, seconds, r, bit=1.6, join=0.06):
    """An engine for as long as you like, as a loop: long stretches of a short recording, each begun where its strokes fall in with the last one's. Nobody hears the joins."""
    L, J, W = n_of(bit), n_of(join), n_of(0.05); n = n_of(seconds); near = lambda want, lo, hi: max(range(lo, hi, 2), key=lambda p: float(np.dot(want, x[p:p + J])) / (np.linalg.norm(x[p:p + J]) + 1e-9)); a = int(r.integers(W, len(x) - L - J - W)); out = [x[a:a + L]]; end = x[a + L:a + L + J]; have = L; w = np.linspace(0, 1, J); first = x[a - J:a]
    while have < n + L:
        p = int(r.integers(W, len(x) - L - J - W)); p = near(end, p - W, p + W); y = x[p:p + L].copy(); y[:J] = y[:J] * w + end * (1 - w); out.append(y); end = x[p + L:p + L + J]; have += L
    y = np.concatenate(out); q = max(range(n - W, n + W, 2), key=lambda p: float(np.dot(first, y[p - J:p])) / (np.linalg.norm(y[p - J:p]) + 1e-9)); y = y[:q]; y[-J:] = y[-J:] * (1 - w) + first * w; return y


# ---- Somebody in the middle of a place, listening

class Ears:
    """put() sets a sound down somewhere round the listener: pan -1 left, 1 right, so many metres away. What still rings at the end goes on at the beginning, so the whole goes round without a seam."""
    def __init__(self, seconds): self.n = n_of(seconds); self.near, self.back = np.zeros((2, self.n + n_of(12), 2))
    def put(self, x, at, pan, metres, loud=1.0, echo=0.1):
        x = low(x, 19000 / (1 + metres / 11), 1) * loud; a = (pan + 1) * np.pi / 4; at = at % (self.n / SR)
        for side, g, late in ((0, np.cos(a), max(0, pan)), (1, np.sin(a), max(0, -pan))): place(self.near[:, side], x, at + 0.0005 * late, g * 6 / max(metres, 6)); place(self.back[:, side], x, at, 0.7 * echo)
    def heard(self, rooms):
        """rooms: what the walls throw back, one for each ear."""
        out = self.near.copy()
        for side, ir in enumerate(rooms): ir = ir.copy(); ir[0] = 0; out[:, side] += fold(self.back[:, side], ir)[:len(out)]
        return around(out, self.n)

def unit(x): return x / (np.sqrt(np.mean(x ** 2)) + 1e-9)
def some(r, rate, seconds): return r.uniform(0, seconds, r.poisson(rate * seconds))      # so many a second, whenever
def scattered(r, near, far): return near * (far / near) ** r.random() ** 0.6      # how far away: there is more room further out

SQUARE = ("¿Ya viste los globos?", "Te guardé un lugar junto a la fuente.", "Mañana vamos temprano al mercado.", "Pásame la salsa, por favor.", "Está bien rico, ¿verdad?", "¿Dónde dejaste las sillas?", "Ya mero empieza la música.", "Mi hermana llega en el camión de las ocho.", "Dame dos con todo.", "Qué bonita noche.",
          "Oye, ven, te presento a mi tío.", "Se ve muy bien la iglesia con las luces.", "¿Quién trajo los refrescos?", "Yo creo que no va a llover.", "Espérame tantito, ahorita vuelvo.", "Aquí cabe otro, siéntate.", "¿Cuánto cuestan las naranjas?", "Ese horno lo hizo mi abuelo.", "Vamos a dar otra vuelta.", "Hace mucho que no te veía.",
          "Cuidado con el escalón.", "El pan dulce está recién hecho.", "Nos vemos en la esquina.", "Ya van a prender el castillo.")
MEXICO = ("ef_dora", "em_alex", "em_santa"); OTHERS = ("af_bella", "af_sarah", "af_kore", "am_michael", "am_liam", "am_onyx", "am_puck", "if_sara", "im_nicola", "pf_dora", "pm_alex")

@functools.lru_cache(None)
def chatter(name, lines, lang, count, mains=MEXICO, others=OTHERS):
    """People talking among themselves, each a blend of the engine's voices and nobody twice the same. Takes a few minutes, then stays in the work folder."""
    path = os.path.join(fetch.WORK, name + "_bank.pkl")
    if os.path.exists(path): return pickle.load(open(path, "rb"))
    r = rng(7); out = []
    for i in range(count): main = mains[i % len(mains)]; other = [v for v in others if v[1] == main[1] and v != main]; x, sr = throat.engine().create(lines[i % len(lines)], voice=person(**{main: 0.65, str(r.choice(other)): 0.35}), speed=r.uniform(0.95, 1.2), lang=lang, trim=False); out.append(unit(high(throat.trim(signal.resample_poly(np.asarray(x, float), SR // 8000, sr // 8000)), 130, 2)))
    pickle.dump(out, open(path, "wb")); return out

def murmur(voices, seconds, r, many, lo=130, hi=5000):
    """Many people talking at once: scraps of half a second out of everybody's talk, laid over each other until only the sound of a crowd is left and not one word."""
    return sum(slivers(voices, seconds, r, 1.0, 1.0, (0.3, 0.55)) * slow(seconds, r, 0.5, 0.35, 1) for _ in range(many)) / np.sqrt(many)


# ---- The plaza: what goes off, rings and runs

def hiss(seconds, r, lo, hi, points): return band(white(seconds, r), lo, hi, 1) * curve(seconds, points)

def crack(r, clip, at, speed=1.0, body=0.5):
    """One firework going off: the real bang, short and sharp, and the knock of it in your chest."""
    g = piece(clip, max(0, at - 0.02), at + 0.5, 70); g = g[max(0, int(np.argmax(np.abs(g) > 0.35 * np.abs(g).max())) - 15):]; g = respeed(g / np.abs(g).max(), speed); g = g * np.interp(np.arange(len(g)) / SR, (0, 0.05, 0.16, 0.4), (1, 0.7, 0.16, 0)); x = np.zeros(n_of(0.5)); place(x, g, 0); return x + body * drop(0.5, 170, 62, 0.02, 0.13, 0.0008) + 0.5 * high(white(0.5, r), 1800, 1) * fall(0.5, 0.02, 0.0002)

ROCKETS = (("rocket1", 0.2, 1.8, 1.46, 0.10, ("bang1", 0.33), 0.90), ("rocket2", 1.28, 2.62, 1.40, 0.16, ("bang1", 1.28), 0.95), ("rocket1", 0.42, 1.8, 1.50, 0.08, ("bang1", 4.13), 0.86))      # whistle, from, to, how long it lasts here, when it is first heard, the crack and how fast it is played
def rocket(r, k=iter(ROCKETS)):
    """A feast rocket: it leaves the hand with a puff and a hiss, whistles away and up, and cracks 1.60 s after the start, not sooner and not later: the picture counts on it. Then the church front throws the crack back."""
    name, a, b, lasts, at, bang, speed = next(k); S = 2.4; x = np.zeros(n_of(S)); up = respeed(piece(name, a, b, 900), (b - a) / lasts); up = up / np.std(up) * curve(len(up) / SR, ((0, 0.3), (0.2, 1), (lasts * 0.6, 0.7), (lasts, 0.35))); place(x, edges(up, 0.05, 0.02), at, 0.036)
    place(x, hiss(1.62, r, 1500, 9000, ((0, 0), (0.02, 1), (0.16, 0.5), (0.6, 0.16), (1.5, 0.03), (1.62, 0))) + 0.7 * hiss(1.62, r, 240, 1300, ((0, 0), (0.012, 1), (0.1, 0.25), (0.35, 0))), 0, 0.05); place(x, grains(1.5, r, 120 * curve(1.5, ((0, 1), (0.5, 0.5), (1.5, 0.1))), (2500, 8000), (0.001, 0.003), 1.5, 0.6), 0.02, 0.012)
    place(x, low(crack(r, *bang, speed), 7500, 1), 1.60, 1.0); x = square(x, r, 0.24, 1.9); return x * np.interp(np.arange(len(x)) / SR, (0, 3.3, 4.2), (1, 1, 0))

def castillo(r):
    """A wheel of the fireworks tower: a ring of fountains turns faster and faster, its whistles come round with it, and when it has burnt down a string of bangs goes off."""
    T = 9.0; t = clock(T); speed = np.interp(t, (0, 1, 6.2, 7.4), (0.35, 1.0, 3.4, 2.2)); turn = 2 * np.pi * np.cumsum(speed) / SR; fire = np.interp(t, (0, 0.06, 0.5, 6.0, 7.2, 7.6), (0, 1, 0.8, 1, 0.5, 0)); near = 0.6 + 0.4 * np.sin(turn) * np.interp(t, (0, 2, 7), (0.5, 1, 0.8))
    jets = band(white(T, r), 1500, 11000, 1) * near + 0.5 * band(white(T, r), 380, 1500, 1) * (0.7 + 0.3 * np.sin(turn + 0.9)); x = jets / np.std(jets) * fire * slow(T, r, 11, 0.7, 1); spit = grains(T, r, 500 * fire * near, (2200, 9000), (0.001, 0.005), 1.3, 0.6); x += 0.6 * spit / np.std(spit)
    for clip, a, b, at, loud in (("screech1", 0.5, 2.0, 0.9, 0.9), ("screech2", 3.0, 4.4, 2.3, 1.0), ("screech3", 2.2, 3.2, 3.7, 0.8), ("screech1", 0.6, 2.0, 4.5, 0.9), ("screech2", 1.2, 2.0, 5.7, 0.9)):
        g = respeed(piece(clip, a, b, 1800), r.uniform(0.94, 1.08)); i = n_of(at); g = edges(g / np.std(g), 0.12, 0.25); g *= near[i:i + len(g)] ** 1.5; place(x, g, at, 1.3 * loud)
    x = 0.035 * low(x, 9500, 1); singles = (("bang1", 0.33), ("bang1", 1.28), ("bang1", 1.60), ("bang1", 2.50), ("bang3", 2.0))
    for at, loud in ((6.9, 0.5), (7.06, 0.45), (7.15, 0.6), (7.30, 0.5), (7.36, 0.6), (7.47, 0.55), (7.53, 0.45), (7.66, 0.6), (7.72, 0.7), (7.98, 1.0)): place(x, crack(r, *singles[int(r.integers(5))], r.uniform(0.95, 1.3), 0.3), at + r.uniform(-0.012, 0.012), loud)
    x = square(x, r, 0.16, 1.5); return x * np.interp(np.arange(len(x)) / SR, (0, 9.4, 10.2), (1, 1, 0))

def peal(r):
    """The two bells of the parish church, rung by hand on a feast day: the small one quick and uneven, the big one every second time."""
    big = piece("big_bell", 6.33, 9.85, 120); small = piece("small_bell", 2.19, 4.98, 200); big = edges(respeed(big / np.abs(big).max(), 0.90), 0.0005, 0.9); small = edges(respeed(small / np.abs(small).max(), 1.12), 0.0005, 0.9); x = np.zeros(n_of(15)); at = 0.05
    for k in range(13):
        place(x, small, at, 0.55 * r.uniform(0.75, 1.1)); at += r.normal(0.72, 0.03)
        if k % 2 == 0: place(x, big, at - 0.36 + r.normal(0, 0.02), r.uniform(0.85, 1.1))
    return square(low(x, 4200, 1), r, 0.45, 2.2)[:n_of(14.5)] * curve(14.5, ((0, 1), (11.5, 1), (14.5, 0)))

def generator(r):
    """The small petrol generator behind the stalls: one cylinder in a hurry, the hum of what it drives."""
    x = goes_on(respeed(piece("motor", 0.02, 3.5, 70), 1.42), 7.0, r, 1.2); x = low(x / np.std(x), 5200, 1); t = np.arange(len(x)) / SR; beat = lambda hz: round(hz * t[-1]) / t[-1]; return x + 0.14 * sum(a * np.sin(2 * np.pi * beat(60 * k) * t) for k, a in ((1, 0.5), (2, 1), (3, 0.3), (4, 0.4), (6, 0.2)))


# ---- The band: two trumpets, a clarinet, a tuba and a snare drum practise behind the arcade. The tune is ours: a polka in F, 32 bars, note:length in sixteenths

FIRST = """A4:3 C5:3 F5:2 | E5:2 D5:2 C5:4 | G4:3 Bb4:3 E5:2 | D5:2 C5:2 Bb4:4 | Bb4:1 C5:1 D5:1 E5:1 F5:2 D5:2 | E5:3 C5:3 G4:2 | A4:2 C5:1 Bb4:1 A4:2 G4:2 | F4:3 -:3 C5:1 C5:1 |
    A4:3 C5:3 F5:2 | E5:1 F5:1 E5:1 D5:1 C5:2 Eb5:2 | D5:3 F5:3 Bb5:2 | A5:2 G5:2 F5:4 | F5:1 E5:1 F5:1 G5:1 A5:2 F5:2 | G5:3 E5:3 C5:2 | D5:1 C5:1 Bb4:1 A4:1 G4:2 E4:2 | F4:2 C5:2 F5:2 -:2 |
    -:2 D5:1 -:3 D5:1 -:1 | -:2 D5:1 -:3 D5:1 -:1 | -:2 C5:1 -:3 C5:1 -:1 | -:2 C5:1 -:3 C5:1 -:1 | -:2 C5:1 -:3 C5:1 -:1 | -:2 C5:1 -:3 C5:1 -:1 | -:2 D5:1 -:1 D5:1 D5:1 -:2 | C5:1 C5:1 C5:2 E5:2 G5:2 |
    A4:3 C5:3 F5:2 | E5:2 D5:2 C5:4 | G4:3 Bb4:3 E5:2 | D5:2 C5:2 Bb4:4 | Bb4:1 C5:1 D5:1 E5:1 F5:2 D5:2 | E5:3 G5:3 Bb5:2 | A5:2 G5:1 F5:1 E5:2 G5:2 | F5:4 -:2 C5:1 C5:1"""
SECOND = """F4:3 A4:3 C5:2 | C5:2 Bb4:2 A4:4 | E4:3 G4:3 C5:2 | Bb4:2 A4:2 G4:4 | G4:1 A4:1 Bb4:1 C5:1 D5:2 Bb4:2 | C5:3 Bb4:3 E4:2 | F4:2 A4:1 G4:1 F4:2 E4:2 | F4:3 -:3 A4:1 A4:1 |
    F4:3 A4:3 C5:2 | C5:1 D5:1 C5:1 Bb4:1 A4:2 C5:2 | Bb4:3 D5:3 F5:2 | F5:2 Eb5:2 D5:4 | D5:1 C5:1 D5:1 E5:1 F5:2 C5:2 | E5:3 C5:3 Bb4:2 | Bb4:1 A4:1 G4:1 F4:1 E4:2 C4:2 | F4:2 A4:2 A4:2 -:2 |
    -:2 Bb4:1 -:3 Bb4:1 -:1 | -:2 Bb4:1 -:3 Bb4:1 -:1 | -:2 A4:1 -:3 A4:1 -:1 | -:2 A4:1 -:3 A4:1 -:1 | -:2 A4:1 -:3 A4:1 -:1 | -:2 A4:1 -:3 A4:1 -:1 | -:2 Bb4:1 -:1 Bb4:1 Bb4:1 -:2 | G4:1 G4:1 G4:2 C5:2 E5:2 |
    F4:3 A4:3 C5:2 | C5:2 Bb4:2 A4:4 | E4:3 G4:3 C5:2 | Bb4:2 A4:2 G4:4 | G4:1 A4:1 Bb4:1 C5:1 D5:2 Bb4:2 | C5:3 E5:3 G5:2 | F5:2 E5:1 D5:1 C5:2 Bb4:2 | A4:4 -:2 A4:1 A4:1"""
REED = """-:64 |
    -:8 | -:8 | -:8 | -:4 D6:1 C6:1 Bb5:1 G5:1 | A5:4 -:4 | -:8 | -:8 | -:4 C5:1 D5:1 Eb5:1 E5:1 |
    F5:1 G5:1 F5:1 E5:1 F5:2 D5:2 | Bb4:2 D5:2 F5:4 | G5:1 F5:1 Eb5:1 D5:1 Eb5:2 C5:2 | A4:2 C5:2 Eb5:4 | F5:1 Eb5:1 D5:1 C5:1 Bb4:1 A4:1 G4:1 F4:1 | A4:1 C5:1 Eb5:1 G5:1 F5:2 Eb5:2 | D5:2 F5:1 D5:1 Bb4:2 -:2 | -:4 G5:1 A5:1 Bb5:1 B5:1 |
    C6:1 A5:1 F5:1 A5:1 C6:1 A5:1 F5:1 A5:1 | C6:1 A5:1 F6:1 E6:1 D6:1 C6:1 Bb5:1 A5:1 | G5:1 Bb5:1 C6:1 Bb5:1 G5:1 Bb5:1 C6:1 Bb5:1 | E6:1 D6:1 C6:1 Bb5:1 A5:1 G5:1 A5:1 Bb5:1 | C6:1 D6:1 C6:1 D6:1 C6:1 D6:1 C6:1 D6:1 | E6:1 D6:1 C6:1 Bb5:1 G5:1 Bb5:1 C6:1 E6:1 | F6:2 C6:1 D6:1 C6:2 Bb5:2 | A5:4 -:4"""
BASS = """F2:3 -:1 C3:3 -:1 | F2:3 -:1 A2:3 -:1 | C3:3 -:1 G2:3 -:1 | C3:3 -:1 E2:3 -:1 | G2:3 -:1 C3:3 -:1 | C3:3 -:1 Bb2:3 -:1 | A2:3 -:1 C3:3 -:1 | F2:2 C3:2 F2:2 -:2 |
    F2:3 -:1 C3:3 -:1 | A2:3 -:1 F2:3 -:1 | Bb2:3 -:1 F2:3 -:1 | D3:3 -:1 Bb2:3 -:1 | F2:3 -:1 C3:3 -:1 | C3:3 -:1 G2:3 -:1 | E2:3 -:1 C3:3 -:1 | F2:2 C3:2 F2:2 A2:2 |
    Bb2:3 -:1 F2:3 -:1 | D3:3 -:1 Bb2:3 -:1 | F2:3 -:1 C3:3 -:1 | A2:3 -:1 F2:3 -:1 | C3:3 -:1 F2:3 -:1 | A2:3 -:1 C3:3 -:1 | Bb2:3 -:1 F2:2 Bb2:2 | C3:2 Bb2:2 A2:2 G2:2 |
    F2:3 -:1 C3:3 -:1 | F2:3 -:1 A2:3 -:1 | C3:3 -:1 G2:3 -:1 | C3:3 -:1 E2:3 -:1 | G2:3 -:1 C3:3 -:1 | C3:3 -:1 Bb2:3 -:1 | A2:3 -:1 C3:3 -:1 | F2:2 C3:2 F2:2 -:2"""

@functools.lru_cache(None)
def single(name):
    """One recorded note from where it starts, all equally loud. One microphone of the two: both together sound hollow."""
    x = load(fetch.path(name), False)[:, 0]; e = np.sqrt(low(x * x, 40, 1).clip(0)); x = x[max(0, int(np.argmax(e > e.max() * 0.06)) - 240):]; return x / np.sqrt(np.mean(x[n_of(0.03):n_of(0.2)] ** 2))

CROOKED = {"clarinet_F3_short": 0.48, "clarinet_A#3_short": 0.18, "clarinet_D4_short": 0.15, "clarinet_A#4_short": 0.06, "clarinet_D5_short": 0.14, "tuba_A#0_short": -0.34, "tuba_D2_short": 0.12, "tuba_A#1_short": 0.10}      # how far some of the recordings are off, in semitones
def blow(who, note, seconds, r, cents):
    """One note of one player, tuned from the nearest recording. Long ones get the quick wobble of a village trumpet."""
    kind, keys = {"trumpet": (2, TRUMPET), "clarinet": (2, CLARINET), "tuba": (4, TUBA)}[who]; m = number(note); near = min(keys, key=lambda k: abs(number(k) + 12 - m)); short = seconds < 0.3 or who == "tuba"; name = f"{who}_{near}" + ("_short" if short else "")
    step = 2 ** ((m - number(near) - 12 + CROOKED.get(name, 0) + cents / 100 + r.normal(0, 0.04)) / 12); x = single(name + (str(r.integers(1, kind + 1)) if short else "")); t = clock(seconds + 0.07); wobble = 0.0035 * np.sin(2 * np.pi * r.normal(5.6, 0.3) * t) * np.clip((t - 0.18) / 0.15, 0, 1) if who == "trumpet" and seconds > 0.4 else 0
    at = np.cumsum(step * (1 + wobble) * np.ones(len(t))); at = at[at < len(x) - 2]; return edges(np.interp(at, np.arange(len(x)), x), 0.001, 0.07)

def players(r, beat):
    """The five of them, each alone: a little early, a little late, never quite in tune with each other."""
    six = beat / 4; T = 256 * six; out = {}; drag = lambda t: t + 0.05 * np.sin(6 * np.pi * t / T) + 0.03 * np.sin(14 * np.pi * t / T)
    for name, who, text, late, cents, loose, loud in (("first", "trumpet", FIRST, 0.0, 4, 0.011, 1.0), ("second", "trumpet", SECOND, 0.012, -5, 0.016, 0.75), ("reed", "clarinet", REED, -0.006, 6, 0.012, 0.8), ("bass", "tuba", BASS, 0.014, -4, 0.012, 1.1)):
        x = np.zeros(n_of(T + 1)); at = 0
        for word in text.replace("|", " ").split():
            note, d = word.split(":"); d = int(d)
            if note != "-": place(x, blow(who, note, d * six * (1 if who == "tuba" else 0.93 if d > 2 else 0.86), r, cents), max(0, drag(at * six) + late + r.normal(0.01, loose)), loud * (1.12 if at % 8 == 0 else 1.0 if at % 4 == 0 else 0.9) * db(r.normal(0, 1)))
            at += d
        out[name] = x
    x = np.zeros(n_of(T + 1)); tap = lambda v: (lambda g: g[max(0, int(np.argmax(np.abs(g) > 0.1 * np.abs(g).max())) - 60):] / np.abs(g).max())(load(fetch.path(f"snare{v}_{r.integers(1, 3)}"), False)[:, 0])
    for bar in range(32):
        for s, v, loud in ((0, 3, 0.35), (2, 9, 0.8), (3, 3, 0.3), (4, 3, 0.4), (6, 9, 0.85), (7, 3, 0.32)) if bar % 8 < 7 else [(k / 2, 3, 0.18 + 0.035 * k) for k in range(12)] + [(6, 9, 1.0)]: place(x, tap(v), max(0, drag((bar * 8 + s) * six) + r.normal(0.01, 0.006)), 7 * loud * db(r.normal(0, 1.2)))
    out["snare"] = x; return out, n_of(T)

def band_(r):
    """The band as it comes over the roofs: round a corner, so most of it is what the church front sends back, with the shine gone. The air carries it now better, now worse."""
    parts, n = players(r, 60 / 112); near = 0
    for k, x in parts.items(): near = near + fold(high(x, 420 if k == "snare" else 70, 2), walls(0.5, r, ((0.011 + 0.009 * r.random(), 0.4, 4000), (0.03 + 0.02 * r.random(), 0.3, 3000)), 0.4, 2500, 0.15))      # each stands somewhere else in the yard
    far = fold(near, walls(2.4, r, ((0.043, 0.34, 2600), (0.117, 0.30, 2200), (0.191, 0.18, 1800), (0.31, 0.12, 1500)), 1.5, 2000, 0.26)); far = around(low(shelf(far, 2200, -7), 5200, 2), n)
    t = np.arange(n) / n; sway = lambda: sum(np.sin(2 * np.pi * (k * t + r.random())) / k ** 0.5 for k in (2, 3, 5, 8, 13)) / 2.6; clear = 0.5 + 0.35 * np.clip(sway(), -1, 1); dull = low(np.concatenate([far[-n_of(0.2):], far]), 1300, 1)[n_of(0.2):]; return (clear * far + (1 - clear) * dull * 1.15) * db(1.5 * sway())


# ---- The plaza on its feast, and on an ordinary day

def calm(x, most=5.0):
    """Nothing in a bed may stick out, for it comes back with every round: whoever hears the same laugh twice a minute hears the loop."""
    w = np.hanning(n_of(0.5)); p = signal.oaconvolve(np.pad((x ** 2).sum(1), len(w), mode="wrap"), w / w.sum(), "same")[len(w):-len(w)]; loud = 10 * np.log10(np.maximum(p, 1e-12)); return x * db(-0.8 * np.maximum(loud - np.median(loud) - most, 0))[:, None]

def laughing(r):
    name, a, b = LAUGHS[int(r.integers(len(LAUGHS)))]; return unit(edges(respeed(piece(name, a, b, 150), r.uniform(0.88, 1.1)), 0.01, 0.15))
def child(r): name, a, b = (("child1", 0.0, 2.2), ("child1", 2.2, 4.8), ("child2", 0.0, 2.4), ("child2", 2.5, 4.8), ("child3", 0.0, 1.9), ("child3", 2.0, 4.2))[int(r.integers(6))]; return unit(edges(respeed(piece(name, a, b, 300), r.uniform(0.95, 1.12)), 0.03, 0.2))
def stall(r):
    """The food stand: plates put down, a spoon in a glass, or a cleaver going through meat on a block."""
    x = np.zeros(n_of(3)); kind = r.random()
    if kind < 0.45:
        for t in np.cumsum(r.uniform(0.05, 0.5, int(r.integers(1, 4)))): g = piece(f"dishes{r.integers(1, 5)}", 0, 1, 300); place(x, respeed(g / np.abs(g).max(), r.uniform(0.85, 1.1)), t, r.uniform(0.3, 1))
    elif kind < 0.65: g = piece(f"glass{r.integers(1, 7)}", 0, 1, 500); place(x, respeed(g / np.abs(g).max(), r.uniform(0.9, 1.15)), 0, 0.6)
    else:
        every = r.uniform(0.11, 0.16)
        for k in range(int(r.integers(6, 15))): g = piece(f"board{r.integers(5)}", 0, 0.3, 150); place(x, respeed(g / np.abs(g).max(), r.uniform(0.8, 0.95)) * 0.9, 0.02 + k * every + r.normal(0, 0.008), r.uniform(0.5, 1)); place(x, struck(0.05, ((r.uniform(3400, 3900), 0.012, 1), (5300, 0.008, 0.7)), r, 0.05), 0.02 + k * every, 0.12)
    return 3 * x

def kilns(seconds, r):
    """Brick kilns down the street, burning all night: a low breath that never stops."""
    x = low(high(tilted(seconds, r, 4), 45), 340, 1); return unit(x * (0.6 + 0.4 * slow(seconds, r, 3.5)) * slow(seconds, r, 0.25, 0.6, 1))

def plaza_night(r):
    """A square full of people: the babble of a few hundred, out of it the ones who stand near, laughter, children who should be in bed, plates and a cleaver at the food stand, and the kilns breathing at the end of the street."""
    T, B = 28.0, 3.0; S = T + B; talk = chatter("plaza", SQUARE, "es", 48); ears = Ears(T)
    for t in some(r, 3.0, T): ears.put(talk[int(r.integers(len(talk)))], t, r.uniform(-1, 1), scattered(r, 9, 50), r.uniform(0.6, 1.3))
    for t in some(r, 0.5, T): ears.put(laughing(r), t, r.uniform(-1, 1), scattered(r, 8, 40), 1.5)
    for t in some(r, 0.2, T): ears.put(child(r), t, r.uniform(-1, 1), scattered(r, 22, 45), 2.6, 0.12)
    for t in some(r, 0.4, T): ears.put(stall(r), t, r.normal(0.55, 0.12), r.uniform(10, 15), 1.3)
    ears.put(unit(piece("far_bang", 0.55, 3.2, 90)), 14.1, -0.5, 60, 2.2, 0.4)      # somebody else's rocket, streets away
    out = ears.heard([walls(1.6, r, PLAZA, 1.5, 2600, 0.5) for _ in range(2)]); crowd = np.stack([unit(murmur([steady("room_talk")], S, r, 3)) + unit(murmur(talk, S, r, 24)) for _ in range(2)], 1); crowd = shelf(high(low(crowd, 4500, 1), 190, 1), 900, 3); fire = kilns(S, r); fire = np.stack([fire, 0.5 * fire + 0.5 * kilns(S, r)], 1)
    return calm(high(unit(out) + seamless(0.85 * unit(crowd) + 0.26 * unit(fire), B), 60, 2))


def leaves(seconds, r, cut=0.0):
    """Wind in an old tree, and in the rows of cut paper over the square."""
    gust = slow(seconds, r, 0.22, 0.25, 1); tree = slivers([air("leaves1", 700), air("leaves2", 700)], seconds, r, 1.0, 1.0, (0.7, 1.6)); paper = slivers([high(load(fetch.path(f"paper{i}")), 1200, 2) for i in (1, 2, 3)], seconds, r, 1.0, 1.0, (0.1, 0.3)); return np.tanh(0.7 * unit(tree)) * gust + cut * np.clip(unit(paper), -4, 4) * gust ** 3

def plaza_day(r):
    """The same square on a weekday: a few people a long way apart, sparrows in the laurels, somebody's rooster, children after school."""
    T, B = 26.0, 3.0; S = T + B; talk = chatter("plaza", SQUARE, "es", 48); ears = Ears(T)
    for t in some(r, 0.55, T): ears.put(talk[int(r.integers(len(talk)))], t, r.uniform(-1, 1), scattered(r, 17, 50), 0.9)
    for t in some(r, 0.07, T): ears.put(laughing(r), t, r.uniform(-1, 1), scattered(r, 12, 40), 1.3)
    for t in some(r, 0.10, T): ears.put(child(r), t, r.normal(-0.5, 0.2), scattered(r, 30, 50), 3)
    for t in some(r, 0.12, T): ears.put(stall(r), t, r.normal(0.55, 0.12), r.uniform(12, 16), 1.0)
    ears.put(unit(piece("rooster", 0, 5, 300)), 19.0, -0.7, 90, 3.2, 0.1); out = ears.heard([walls(1.6, r, PLAZA, 1.5, 2600, 0.5) for _ in range(2)])
    def side(pan): return 0.55 * unit(slivers([air("birds", 1500)], S, r, 1.0, 1.0, (1.6, 3.0))) + 0.5 * unit(slivers([air("sparrows", 1800)], S, r, 1.0, 1.0, (1.0, 2.2)) * slow(S, r, 0.3, 0, 1)) + 0.35 * leaves(S, r, 0.35) + 0.4 * unit(high(low(murmur([steady("room_talk")], S, r, 2), 2500, 1), 200, 1))
    breath = 0.5 * unit(low(high(tilted(S, r, 4), 45), 260, 1) * slow(S, r, 0.3, 0.6, 1))
    return calm(high(unit(out) + seamless(0.6 * np.stack([side(0) + breath, side(1) + breath], 1), B), 45, 2), 6.0)

def broom(r):
    """Somebody sweeps the paving in front of his door with a broom of twigs: quick to start, slower to the end, six strokes, one step."""
    x = np.zeros(n_of(7.6)); at = 0.05; bristles = [high(load(fetch.path(k)), 500, 2) for k in ("leaves1", "leaves2")]
    for k in range(6):
        T = r.uniform(0.5, 0.66); t = clock(T) / T; push = np.interp(t, (0, 0.12, 0.3, 0.62, 0.86, 1), (0, 0.3, 1, 0.6, 0.18, 0)); rub = band(white(T, r), 900, 7500, 1) * slow(T, r, 45, 0.15, 1); twigs = unit(slivers(bristles, T, r, 1.0, 1.2, (0.05, 0.12)))
        place(x, sweep((unit(rub) + 1.1 * twigs + 0.8 * unit(grains(T, r, 500 * push + 1, (2000, 7000), (0.001, 0.003), 1.4, 0.5))) * push ** 1.3, 1300 + 3000 * push, 0.5, "band"), at, r.uniform(0.7, 1.1)); at += r.normal(1.0, 0.07) + (0.8 if k == 3 else 0)
    return square(low(x, 7000, 1), r, 0.06, 0.9)[:n_of(7.6)] * curve(7.6, ((0, 1), (7, 1), (7.6, 0)))

PIPES = {number(n.upper()): f"pan flute {n}(L)" for n in ("c5", "f#5", "c6", "f#6", "c7", "f#7")}
def grinder(r):
    """The knife grinder a few streets away: he runs his little pipes along his lips, up and down again, and waits for an answer."""
    x = np.zeros(n_of(7.5)); row = ("C6", "D6", "E6", "G6", "A6", "C7", "D7", "E7")
    for at, notes_, each in ((0.1, row + row[::-1], 0.052), (1.45, row[:-1], 0.06), (1.9, ("E7",), 0.75), (3.9, row + row[::-1], 0.055)):
        for k, n in enumerate(notes_): place(x, edges(real(PIPES, n, each * 1.15, r, 1.0, 0.03), 0.008, 0.02), at + k * each * r.uniform(0.97, 1.03), 0.8 + 0.2 * (k / len(notes_)))
    x += 0.05 * np.std(x) * band(white(7.5, r), 2000, 6000, 1) * np.clip(np.sqrt(low(x * x, 8, 1).clip(0)) / (np.std(x) + 1e-9), 0, 2); return square(low(x, 3800, 2), r, 0.4, 2.0)


# ---- The high yard: a stone hall on the edge of a gorge, sheep, a smith, four old men

def breeze(seconds, r, g):
    """Wind over stone, for one ear. g = how hard it blows, a curve. Real gusts between rocks; the corner of the hall sings two notes, higher when it blows harder; dry grass on the slope."""
    rocks = slivers([air("rocks1", 170), air("rocks2", 170)], seconds, r, 1.0, 1.0, (1.1, 2.4)); howl = slivers([air("howl1", 260, 1400), air("howl2", 260, 1400)], seconds, r, 1.0, 0.94, (1.0, 2.0)); sing = sum(a * unit(sweep(white(seconds, r), hz * (0.72 + 0.56 * g), q, "band")) for hz, q, a in ((318, 11, 1), (477, 12, 0.55), (860, 8, 0.25)))
    grass = band(white(seconds, r), 1400, 7000, 1) * slow(seconds, r, 9, 0.5, 1); return 0.9 * unit(rocks) * g ** 1.3 + 0.08 * unit(howl) * g ** 2 + 0.62 * unit(sing) * g ** 2.2 + 0.10 * unit(grass) * g ** 1.5

def depth(seconds, r):
    """What both ears hear alike: the breath of the gorge, which never stops, and the river at its bottom, many hundred metres down, a rush without a splash in it."""
    deep = low(high(tilted(seconds, r, 5), 55), 230, 1) * slow(seconds, r, 0.4, 0.6, 1); river = low(high(slivers([air("rush1", 200), air("rush2", 200)], seconds, r, 1.0, 0.9, (1.5, 3.0)), 260, 1), 1300, 1); return 0.20 * unit(deep) + 0.22 * unit(river)

def zalbari_day(r):
    """By day and at sunset the wind comes and goes; the old walnut stands on the right, a few small birds sit in it."""
    T, B = 26.0, 3.0; S = T + B; g = 0.3 + 0.7 * slow(S, r, 0.17) ** 1.4; both = depth(S, r); out = []
    for side in (0, 1): out.append(both + breeze(S, r, np.clip(g + 0.12 * (slow(S, r, 0.5) - 0.5), 0.1, 1.1)) + 0.20 * leaves(S, r) * (0.4 + side) + 0.13 * unit(slivers([air("birds", 2200)], S, r, 1.0, 1.0, (1.2, 2.4)) * slow(S, r, 0.25, 0, 1) ** 2))
    return high(seamless(np.stack(out, 1), B), 45, 2)

def zalbari_night(r):
    """At night the wind lies down, and one hears how deep the gorge is. Crickets in the walls; a scops owl across the valley says the same thing every three seconds."""
    T, B = 26.0, 3.0; S = T + B; g = 0.16 + 0.42 * slow(S, r, 0.14) ** 1.6; both = 1.15 * depth(S, r); out = []
    for side, song in ((0, "crickets1"), (1, "crickets2")): out.append(both + breeze(S, r, np.clip(g + 0.08 * (slow(S, r, 0.5) - 0.5), 0.05, 1)) + 0.24 * unit(slivers([air(song, 1500)], S, r, 1.0, 0.96, (1.6, 3.2))) + 0.05 * unit(slivers([air("summer_night", 2200)], S, r, 1.0, 1.0, (2, 4))))
    ears = Ears(T); t = clock(0.27); owl = np.sin(2 * np.pi * np.cumsum(1330 - 60 * (t / 0.27) ** 2) / SR) * np.interp(t, (0, 0.03, 0.2, 0.27), (0, 1, 0.75, 0))
    for k in range(8): ears.put(gorge(owl, r, 0.8), 0.9 + T / 8 * k + r.normal(0, 0.09), -0.7, 60, 7.0 * r.uniform(0.75, 1.1), 0)
    return high(seamless(np.stack(out, 1), B) + ears.heard([np.zeros(10), np.zeros(10)]), 45, 2)

def brook(r):
    """The spring beside the yard: a finger of water out of a stone spout into a full trough."""
    T, B = 9.0, 1.5; S = T + B; run = slivers([high(load(fetch.path("stream")), 300, 2)], S, r, 1.0, 1.0, (1.5, 3.0)); glug = grains(S, r, 26 * slow(S, r, 1.2, 0.3, 1), (420, 1300), (0.012, 0.045), 3.0, 0.0); pour = band(white(S, r), 700, 4200, 1) * slow(S, r, 14, 0.55, 1); return seamless(unit(run) + 0.4 * unit(high(glug, 330, 3)) + 0.5 * unit(pour), B)

def flock(r):
    """Sheep on the slope above the lane: each has its own bell and rings it when it pulls at the grass. One of them has something to say."""
    x = np.zeros(n_of(8.5)); bells = [("cowbell", 1.18, 0.9), ("cowbell", 1.46, 0.8), ("cowbell", 1.83, 0.65), ("temple1", 0.72, 0.5), ("temple2", 0.80, 0.45), ("cowbell", 2.2, 0.5)]
    for k, (kind, speed, loud) in enumerate(bells):
        t = r.uniform(0, 1.6); speed *= r.uniform(0.97, 1.03)
        while t < 7.2:
            for _ in range(int(r.integers(1, 6))): g = piece(kind + str(r.integers(4)) if kind == "cowbell" else kind, 0, 0.45 if kind != "cowbell" else 1.0, 250); g = respeed(g / np.abs(g).max(), speed); place(x, low(g, r.uniform(2500, 6500), 1), t, loud * r.uniform(0.25, 1)); t += abs(r.normal(0.24, 0.07))
            t += r.uniform(0.3, 1.8)
    b, a, e = (("sheep1", 0.38, 1.08), ("sheep1", 2.78, 3.45), ("sheep2", 0.0, 1.1))[int(r.integers(3))]; g = piece(b, a, e, 250); place(x, low(edges(g / np.abs(g).max(), 0.03, 0.15), 3000, 1), r.uniform(2, 5.5), 0.3); return gorge(low(x, 5200, 1), r, 0.35)[:n_of(9.5)] * curve(9.5, ((0, 1), (8.6, 1), (9.5, 0)))

BARKS = (((0.0, 0), (0.35, 0.42), (0.7, 0.8), (1.1, 1.9)), ((2.4, 0), (2.9, 0.55), (4.35, 2.6)))
def dog(r, k=iter(BARKS)):
    """One dog, a village further down. The gorge answers him."""
    x = np.zeros(n_of(3.6))
    for a, at in next(k): g = piece("dog_far", a, a + 0.34, 180); place(x, edges(respeed(g / np.abs(g).max(), 0.9 * r.uniform(0.98, 1.02)), 0.004, 0.08), at + 0.02, r.uniform(0.75, 1))
    return gorge(low(x, 2300, 1), r, 1.5)[:n_of(7.0)] * curve(7, ((0, 1), (5.6, 1), (7, 0)))

def hammer(r):
    """The workshop: a light hammer on a small anvil, one blow on the work and one beside it that only bounces."""
    x = np.zeros(n_of(5.2)); at = 0.03; every = r.uniform(0.40, 0.46)
    for k in range(int(r.integers(8, 11))):
        g = load(fetch.path("anvil" + ("3" if k % 2 == 0 else "2"))); work = k % 2 == 0; loud = r.uniform(0.75, 1) if work else r.uniform(0.3, 0.5); ring = g / np.abs(g).max() * np.exp(-clock(len(g) / SR)[:len(g)] / (0.10 if work else 0.4)); place(x, ring, at, loud)
        if work: place(x, band(hit(r, "thud", 1.6, 1.9), 260, 2500, 1), at, 0.16)
        at += every * r.uniform(0.95, 1.05) * (1 if k != 5 else 1.9)
    x = high(x, 240, 2); room = lot(0.4, r, 0.35, 0.012, 4000); return gorge(0.6 * low(x, 5200, 1) + 0.5 * low(fold(x, room)[:len(x)], 3000, 1), r, 0.3)[:n_of(6)] * curve(6, ((0, 1), (5, 1), (6, 0)))

def jackdaws(r):
    """Two jackdaws that live in the rock pass over the yard."""
    x = np.zeros(n_of(3.0)); caws = (0.19, 0.95, 1.72, 2.42, 3.2)
    for bird, speed in ((0, 1.9), (1, 2.15)):
        at = 0.02 + 0.33 * bird
        for _ in range(int(r.integers(2, 5))): a = caws[int(r.integers(5))]; g = piece("jackdaw", a, a + 0.42, 500); g = respeed(g / np.abs(g).max(), speed * r.uniform(0.96, 1.05)); place(x, edges(g[:n_of(0.17)], 0.006, 0.07), at, r.uniform(0.6, 1)); at += r.uniform(0.28, 0.75)
    return gorge(low(x, 6500, 1), r, 0.6)[:n_of(5)] * curve(5, ((0, 1), (4, 1), (5, 0)))

BENCH = ("Чай остыл, налей ещё.", "Вчера дорогу размыло, еле проехали.", "Да, было дело, давно уже.", "Снег в этом году рано ляжет.", "А он мне говорит: приезжай, посмотришь.", "Хорошая погода, можно сено убирать.", "Внук из города приехал, привёз лекарство.", "Ну и правильно, чего торопиться.", "Тот колодец ещё мой дед копал.", "Посмотрим, посмотрим."); OLD = ("bm_george", "am_onyx", "bm_lewis", "am_michael")
def old_men(r):
    """The bench by the wall: two or three old men talk, low and in no hurry; a glass of tea is put down. The wind takes the top off, so it is the sound of their voices one hears, hardly a word."""
    T = 7.0; x = np.zeros(n_of(T + 2)); said = chatter("bench", BENCH, "ru", 20, OLD, OLD); order = list(r.permutation(20)); at = 0.05; last = -1
    while at < T - 1.4: k = int(next(i for i in order if i % 4 != last)); order = [i for i in order if i % 10 != k % 10]; last = k % 4; g = respeed(said[k], (0.84, 0.90, 0.80, 0.88)[last]); place(x, edges(g, 0.02, 0.1), at, r.uniform(0.75, 1)); at += len(g) / SR + r.uniform(-0.3, 0.8)
    x = low(x, 640, 3) + 0.05 * low(x, 1500, 1); g = piece(f"glass{r.integers(1, 7)}", 0, 0.5, 900); place(x, low(g / np.abs(g).max(), 3500, 1), r.uniform(1, 5), 0.3); return fold(x, lot(0.5, r, 0.45, 0.02, 1400))[:n_of(T + 0.6)] * curve(T + 0.6, ((0, 0), (0.1, 1), (T - 0.6, 1), (T + 0.6, 0)))

def tarp(r):
    """The blue tarp on the roof, held down by tires: a gust gets under it, it fills, crackles, slaps the stones once or twice and settles again."""
    T = 3.8; x = np.zeros(n_of(T)); sheet = [high(load(fetch.path(f"tarp{i}")), 200, 2) for i in (1, 2, 3)]; lift = curve(T, ((0, 0), (0.5, 0.5), (1.1, 1), (2.1, 0.5), (T, 0))); place(x, (unit(slivers([air("rocks2", 200)], T, r, 1.0, 1.1, (0.8, 1.5))) + 0.8 * slow(T, r, 7, 0.1, 1) * unit(low(slivers([0.5 * np.tanh(unit(g)) for g in sheet], T, r, 1.0, 0.62, (0.15, 0.4)), 3000, 1))) * lift, 0, 0.06); at = r.uniform(0.35, 0.6)
    for k in range(int(r.integers(4, 7))):
        L = r.uniform(0.35, 0.7); g = sheet[int(r.integers(3))]; a = int(r.integers(0, len(g) - n_of(L))); g = respeed(g[a:a + n_of(L * 0.66)], 0.66); g = np.tanh(0.8 * unit(g)) * np.sin(np.pi * np.linspace(0, 1, len(g)) ** 0.55) ** 1.5; place(x, low(g, 4200, 1), at, 0.16 * r.uniform(0.5, 1))
        if k % 2: place(x, band(white(0.5, r), 80, 330, 1) * fall(0.5, 0.13, 0.04), at + 0.3 * L, 0.9 * r.uniform(0.6, 1))
        at += r.uniform(0.25, 0.6)
    return low(x, 6500, 1)


# ---- Underfoot. The names are the lot's own with _stone or _carpet behind them, and so are the loudness and the moment of every blow

@functools.lru_cache(None)
def soles(kind):
    """Every real step on this ground from its first contact on, all equally loud."""
    out = []
    for name in [n for n in fetch.CLIPS if n[:len(kind)] == kind and n[len(kind):].isdigit()]: x = high(load(fetch.path(name)), 120 if kind == "paving" else 48, 3); e = np.abs(x); x = edges(x[max(0, int(np.argmax(e > 0.3 * e.max())) - 60):], 0.001, 0.08); out.append(x / np.std(x[:n_of(0.12)]))
    return out
def sole(r, kind, slowest, fastest): s = soles(kind); return respeed(s[int(r.integers(len(s)))], r.uniform(slowest, fastest))

def sand(r, push, rate=900):
    """What lies on swept stone: sand under a sole, real grit at twice its speed. push = how hard, a curve."""
    T = len(push) / SR; return unit(high(crushing(T, r, push + 1e-4, 1.5, (0.03, 0.06)), 1300, 1)) + 0.8 * np.tanh(unit(high(gravel(T, r, rate * push + 1, 0.42, 0.4, (0.4, 1)), 1500, 1)))

@functools.lru_cache(None)
def dragged():
    """The soft end of every real step on concrete, levelled: a sole that slides over stone."""
    out = []
    for x in soles("paving"): x = high(x, 420, 2)[n_of(0.05):n_of(0.24)]; e = np.sqrt(low(x ** 2, 30, 1).clip(1e-9)); x = np.tanh(0.7 * x / np.maximum(e, 0.2 * e.max())); out.append(x / np.std(x))
    return out
def drag(r, push, speed): return unit(slivers(dragged(), len(push) / SR, r, 1, speed, (0.05, 0.11)) * (0.2 + 0.8 * slow(len(push) / SR, r, 24))) * push
def rub(r, push, lo, hi, speed): return unit(rustle(r, len(push) / SR, lo, hi, 22, speed)) * push      # a sole that is dragged over cloth or a mat

def step_stone(r):
    T = 0.34; toe = r.uniform(0.05, 0.1); push = curve(T, ((0, 0.6), (0.02, 1), (0.14, 0.3), (T, 0))); return drive(low(layers(T, (sole(r, "paving", 0.9, 1.08), 0, 1), (sole(r, "paving", 0.95, 1.2), toe, r.uniform(0.15, 0.45)), (sand(r, push), 0.002, 0.22), (drop(0.16, 175, 94, 0.012, 0.05, 0.002), 0, 0.14)), 9000, 1), 1.1)

def step_heavy_stone(r):
    """A heavy boot: heel, then the whole sole, and the slab under it says tock."""
    T = 0.44; toe = r.uniform(0.09, 0.13); push = curve(T, ((0, 0.6), (0.02, 1), (0.2, 0.3), (T, 0))); k = r.uniform(0.93, 1.07)
    return drive(layers(T, (low(sole(r, "paving", 0.66, 0.78), 6500, 1), 0, 1), (low(sole(r, "paving", 0.7, 0.84), 5500, 1), toe, r.uniform(0.4, 0.7)), (middle(r, 700), 0, 0.35), (bones(r, tuple((f * k, d, a) for f, d, a in ((178, 0.03, 1), (322, 0.02, 0.8), (596, 0.012, 0.5))), 0.09), 0, 0.35), (drop(0.26, 104, 54, 0.016, 0.09, 0.003), 0, 0.42), (sand(r, push), 0.003, 0.26)), 1.3)

def scuff_stone(r): T = r.uniform(0.29, 0.4); push = curve(T, ((0, 0.04), (0.07, 1), (0.5 * T, 0.75), (T, 0))); return low(high(layers(T, (drag(r, push, r.uniform(0.75, 0.95)), 0, 1), (np.tanh(0.5 * sand(r, push)) * push, 0, 0.5), (rub(r, push, 300, 3200, 0.9), 0, 0.5), (edges(low(sole(r, "paving", 0.8, 1.0), 1800, 1), 0.03, 0.05), 0.02, 0.3)), 240, 1), 6500, 1)

def crunch_stone(r):
    """The tell on stone: the heel is stamped down and then turned twice on the sand. Like the lot's: loudest and sharpest at the very start, because that is what the player reacts to."""
    T = r.uniform(0.62, 0.72); t = clock(T); push = np.zeros(len(t)); sharp = lambda g: g[max(0, int(np.argmax(np.abs(g) > 0.5 * np.abs(g).max())) - 30):]
    for at, loud in ((r.uniform(0.13, 0.16), 0.6), (r.uniform(0.29, 0.34), 0.48)): u = np.clip((t - at) / r.uniform(0.12, 0.15), 0, 1); push = np.maximum(push, 2.6 * loud * u ** 0.6 * (1 - u) ** 1.3)
    push = np.maximum(push, 0.12 * np.exp(-t / 0.2)); grind = np.tanh(0.5 * sand(r, push)) * push + 1.2 * drag(r, push, 0.72); return shelf(drive(layers(T, (sharp(sole(r, "paving", 0.7, 0.82)), 0, 1), (sharp(sole(r, "paving", 0.84, 0.96)), 0.002, 0.8), (sand(r, np.exp(-t / 0.03)), 0, 0.6), (middle(r, 760), 0, 0.6), (bones(r, ((196, 0.03, 1), (351, 0.02, 0.9), (640, 0.012, 0.6), (1180, 0.006, 0.4)), 0.09), 0, 0.45), (drop(0.3, 96, 52, 0.02, 0.09, 0.002), 0, 0.4), (high(grind, 300, 1), 0, 0.42)), 1.5), 3500, 3) * np.interp(t, (0, 0.5, T), (1, 1, 0))

def lands(r, seconds, size, landings, skin, top, knock):
    """A body meets hard ground: hip, back, shoulder in quick turn. skin = how loud the flat slap of it is and up to how many Hz it goes, knock = how much bone on stone there is."""
    x = np.zeros(n_of(seconds)); at = 0.0; k = r.uniform(0.94, 1.06)
    for g in (1.0, 0.8, 0.6, 0.45)[:landings]:
        place(x, layers(0.5, (low(hit(r, "thud", 0.86 / size, 1.02 / size), 1100), 0, 0.8), (low(hit(r, "punch1 punch2 trunk", 0.8 / size, 0.95 / size), 1500), 0, 0.5), (meat(r, 0.4, 150 / size, 58 / size, 0.03 * size, 0.16 * size, 0.3), 0, 0.7), (meat(r, 0.25, 420 / size, 210 / size, 0.02, 0.07 * size, 0.1), 0, 0.5), (slab(r, 0.36 / size ** 0.5, 0.46 / size ** 0.5, top), 0, skin), (bones(r, tuple((f * k / size ** 0.5, d, a) for f, d, a in ((412, 0.012, 1), (730, 0.008, 0.9), (1290, 0.005, 0.7), (2300, 0.003, 0.5))), 0.05), 0.001, knock)), at, g); at += r.uniform(0.03, 0.08) * size ** 0.5
    return x / np.abs(x).max()

def down_on(r, seconds, size, landings, stone):
    """A body on stone: bone, skin and a breath of sand. On the mat: one flat slap, a deep push and cloth."""
    t = clock(seconds); push = np.exp(-t / (0.06 * size)); body = lands(r, seconds, size, landings, *((1.0, 3600, 0.42) if stone else (1.2, 2000, 0.0))); after = (high(sand(r, push + 0.25 * np.exp(-((t - 0.22 * size) / 0.07) ** 2)), 900, 1), 0.003, 0.20) if stone else (low(slap(r, 0.3 / size ** 0.5), 900), 0.001, 0.6)
    return drive(layers(seconds, (body, 0, 1), (middle(r, 760 if stone else 560), 0.001, 0.8 if stone else 0.9), after, (drop(0.5, 108 / size, 44 / size ** 0.5, 0.03, (0.12 if stone else 0.2) * size, 0.002), 0, 0.1 if stone else 0.3), (rustle(r, min(0.45, seconds), 250, 4200), 0.02, 0.09), (rub(r, curve(0.3, ((0, 0), (0.08, 1), (0.3, 0))), *((350, 3800, 1.0) if stone else (240, 2000, 0.6))), 0.10 * size + 0.05, 0.10)), 1.5)

def bodyfall_stone(r): return shelf(down_on(r, 0.85, 1.0, 3, True), 900, 4)
def bodyfall_heavy_stone(r): return shelf(down_on(r, 1.2, 1.35, 4, True), 900, 4)
def bodyfall_carpet(r): return shelf(down_on(r, 0.85, 1.0, 3, False), 900, 3)
def bodyfall_heavy_carpet(r): return shelf(down_on(r, 1.2, 1.35, 4, False), 900, 3)

def slam_on(r, stone):
    """Lifted, turned over and put down flat. Stone: a whole back of skin smacks on a slab, hard and bright, bone knocks, grit jumps, the heels come down after it. Mat: one broad flat clap, a push of air from under it, cloth."""
    T = 1.5; t = clock(T); skin = layers(0.4, (slab(r, 0.34, 0.42, 7000 if stone else 4200), 0, 1.5 if stone else 1.3), (low(hit(r, "smack", 0.62, 0.74), 6500 if stone else 3200), 0.0008, 0.8 if stone else 0.6), (high(low(slap(r, r.uniform(0.5, 0.6)), 8000 if stone else 3600), 500, 1), 0.002, 0.7))
    flat = layers(0.5, (skin, 0, 1), (low(hit(r, "trunk", 0.5, 0.62), 900), 0, 0.8), (flesh(r, 0.4, 190, 60, 0.03, 0.2, 0.15), 0, 0.9), (thump(r, 0.6, 0.7, 1100, 0.3), 0, 0.8), (low(middle(r, 640), 1900), 0.001, 1.3))
    heels = np.zeros(n_of(T))
    for at in (r.uniform(0.11, 0.15), r.uniform(0.19, 0.25)): place(heels, high(step_heavy_stone(r) if stone else step_heavy_carpet(r), 110, 1), at, r.uniform(0.7, 1))
    air = low(puff(r, 0.34, ((430, 90), (860, 140), (2100, 260))), 2600); loose = high(sand(r, 0.9 * np.exp(-t / 0.05) + 0.3 * np.exp(-((t - 0.2) / 0.08) ** 2)), 1100, 1) if stone else np.pad(rustle(r, 0.6, 300, 5200), (0, n_of(T)))[:n_of(T)]
    return drive(layers(T, (flat, 0, 1), (down_on(r, T, 1.5, 3, stone), 0.022, 0.5), (drop(0.6, 96, 34, 0.045, 0.34 if stone else 0.38, 0.002), 0.001, 0.7 if stone else 0.85), (heels, 0, 0.30), (loose, 0.002, 0.24 if stone else 0.14), (air, 0.05, 0.16)), 1.9)
def slam_stone(r): return slam_on(r, True)
def slam_carpet(r): return slam_on(r, False)

def slap_gravel_stone(r): t = clock(0.3); return drive(layers(0.32, (low(slap(r, r.uniform(0.66, 0.8)), 5200), 0, 1), (low(hit(r, "smack", 0.8, 0.95), 5000), 0.0006, 0.45), (high(sole(r, "barefoot", 0.85, 1.05), 260, 2), 0, 0.6), (sand(r, np.exp(-t / 0.04)), 0.003, 0.12), (meat(r, 0.16, 260, 130, 0.014, 0.05), 0, 0.35)), 1.4)
def slap_gravel_carpet(r): return drive(layers(0.32, (high(low(slap(r, r.uniform(0.5, 0.62)), 3400), 170, 1), 0, 1), (high(sole(r, "barefoot", 0.8, 0.95), 300, 2), 0, 0.8), (high(low(slap(r, r.uniform(0.34, 0.42)), 1500), 170, 1), 0.001, 0.5), (rustle(r, 0.2, 300, 3000), 0.01, 0.15)), 1.3)

def step_carpet(r): return edges(layers(0.32, (shelf(high(sole(r, "carpet", 0.92, 1.12), 120, 2), 420, 11), 0, 1), (high(low(sole(r, "carpet", 0.9, 1.3), 3000, 1), 250, 2), r.uniform(0.03, 0.08), 0.5), (high(low(sole(r, "barefoot", 0.72, 0.9), 1800, 1), 200, 2), 0.004, 0.25), (rustle(r, 0.24, 300, 4500, 12, 0.8), 0.01, 0.22)), 0.007, 0.06)
def step_heavy_carpet(r): return drive(edges(layers(0.44, (shelf(high(sole(r, "carpet", 0.7, 0.84), 70, 2), 420, 11), 0, 1), (shelf(high(sole(r, "carpet", 0.74, 0.9), 120, 2), 420, 9), r.uniform(0.07, 0.11), 0.6), (low(slab(r, 0.3, 0.38, 800), 800), 0.002, 0.5), (meat(r, 0.3, 150, 72, 0.02, 0.1, 0.05), 0, 0.6), (rustle(r, 0.3, 250, 3800, 12, 0.7), 0.02, 0.2)), 0.008, 0.08), 1.2)
def scuff_carpet(r): T = r.uniform(0.3, 0.42); push = curve(T, ((0, 0.08), (0.06, 1), (0.5 * T, 0.7), (T, 0))); return high(layers(T, (rub(r, push, 220, 3000, 0.7), 0, 1), (rub(r, push, 900, 6000, 1.3), 0, 0.35), (low(sole(r, "carpet", 0.9, 1.1), 900, 1), 0.02, 0.2)), 170, 1)

def crunch_carpet(r):
    """The tell on the mat: the heel comes down hard, and the sole turns twice and grips."""
    T = r.uniform(0.62, 0.72); t = clock(T); push = np.zeros(len(t))
    for at, loud in ((r.uniform(0.13, 0.16), 0.62), (r.uniform(0.29, 0.34), 0.5)): u = np.clip((t - at) / r.uniform(0.12, 0.15), 0, 1); push = np.maximum(push, 2.6 * loud * u ** 0.6 * (1 - u) ** 1.3)
    push = np.maximum(push, 0.3 * np.exp(-((t - 0.3) / 0.16) ** 2)); return drive(layers(T, (low(slab(r, 0.44, 0.54, 3200), 3200), 0, 1), (thump(r, 0.8, 0.95, 900), 0, 0.5), (high(sole(r, "barefoot", 0.62, 0.74), 160, 2), 0, 0.5), (middle(r, 620), 0, 0.9), (meat(r, 0.34, 150, 62, 0.022, 0.1, 0.05), 0, 0.35), (rub(r, push, 240, 2600, 0.6) + 0.3 * rub(r, push, 900, 7000, 1.2) + 0.25 * unit(high(crushing(T, r, push, 1.2, (0.05, 0.1)), 700, 1)) * push, 0, 0.42)), 1.5) * np.interp(t, (0, 0.5, T), (1, 1, 0))


TABLE = {
    "plaza_rocket": (rocket, 3, -25, dict(whole=True, quality=3)), "plaza_wheel": (castillo, 1, -24, dict(whole=True, quality=3)), "plaza_bell": (peal, 1, -20, dict(whole=True, quality=3)), "plaza_generator": (generator, 1, -24, dict(loop=True, quality=2, rate=16000)), "plaza_night": (plaza_night, 1, -26, dict(loop=True, quality=1)), "plaza_day": (plaza_day, 1, -30, dict(loop=True, quality=1)), "plaza_broom": (broom, 1, -24, dict(whole=True, quality=3, rate=32000)), "plaza_knife": (grinder, 1, -22, dict(whole=True, quality=3, rate=16000)), "plaza_band": (band_, 1, -20, dict(loop=True, quality=3, rate=16000)),
    "zalbari_day": (zalbari_day, 1, -30, dict(loop=True, quality=1)), "zalbari_night": (zalbari_night, 1, -32, dict(loop=True, quality=1)), "zalbari_brook": (brook, 1, -26, dict(loop=True, quality=2)), "zalbari_bells": (flock, 2, -24, dict(whole=True, quality=2)), "zalbari_dog": (dog, 2, -24, dict(whole=True, quality=3, rate=16000)),
    "zalbari_hammer": (hammer, 2, -24, dict(whole=True, quality=2)), "zalbari_bird": (jackdaws, 2, -24, dict(whole=True, quality=3)), "zalbari_men": (old_men, 2, -24, dict(whole=True, quality=3, rate=16000)), "zalbari_tarp": (tarp, 2, -22, dict(whole=True, quality=2)),
    "step_stone": (step_stone, 6, -22, dict(quality=3)), "step_heavy_stone": (step_heavy_stone, 4, -18, dict(quality=3)), "scuff_stone": (scuff_stone, 4, -23, dict(quality=3)), "crunch_stone": (crunch_stone, 3, -20.5, dict(quality=4)), "bodyfall_stone": (bodyfall_stone, 3, -15, dict(quality=3)), "bodyfall_heavy_stone": (bodyfall_heavy_stone, 2, -13.8, dict(quality=3)), "slam_stone": (slam_stone, 2, -10.3, dict(quality=3)), "slap_gravel_stone": (slap_gravel_stone, 3, -18, dict(quality=3)),
    "step_carpet": (step_carpet, 6, -22, dict(quality=3)), "step_heavy_carpet": (step_heavy_carpet, 4, -18, dict(quality=3)), "scuff_carpet": (scuff_carpet, 4, -23, dict(quality=3)), "crunch_carpet": (crunch_carpet, 3, -20.5, dict(quality=4)), "bodyfall_carpet": (bodyfall_carpet, 3, -15, dict(quality=3)), "bodyfall_heavy_carpet": (bodyfall_heavy_carpet, 2, -12.3, dict(quality=3)), "slam_carpet": (slam_carpet, 2, -10.8, dict(quality=3)), "slap_gravel_carpet": (slap_gravel_carpet, 3, -18, dict(quality=3)),
}
if __name__ == "__main__": fetch.credits() if sys.argv[1:] == ["credits"] else fetch.fetch() if sys.argv[1:] == ["fetch"] else build(TABLE, sys.argv[1:], "places")
