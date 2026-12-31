"""Forty people round a ring of headlights: open recordings of real crowds underneath, and on top of them invented people who know the names in this fight.      python crowd.py [name ...]"""
import functools, os, pickle, sys
from throat import *
from pieces import hit, slivers, fetch

TALK = ("I'm telling you he can wrestle.", "Twenty says he don't last two minutes.", "Look at the size of that old boy.", "You got a light?", "He threw a wrench at somebody, I heard.", "Hand me one of them.", "That's my truck, don't lean on it.", "Forty hours in, and I'm standing here.",
        "My wife thinks I'm at work.", "Who's holding the money?", "He's gonna sleep him.", "That kid's crazy.", "Naw, naw, watch his feet.", "Did you see that?", "I ain't betting against him.", "Three of these every week, I swear.", "They let you off tower for this?", "Man, it's still hot out here.",
        "I got ten on the little one.", "You owe me from last time.", "He's faster than he looks.", "Move over, I can't see nothing.", "Tell him to get his hands up.", "No way. No way he gets up.")
SHOUT = ("Come on, Boone!", "Let's go, Truck!", "Hit him!", "Get him, get him!", "Take him down!", "Stay on him!", "Work, work, work!", "Come on now!", "Watch the right!", "Get up, get up!", "There you go!", "Move your feet!", "Let's go!", "Finish it!", "Put him down, Truck!", "Boone! Boone!", "All day, baby!", "He's tired!")
CRIES = {                                                                                   # in the engine's phonetic spelling
    "yeah": ("jˈæːːː!", "jˈɛəːːː!", "jˈæːːː hˈɛː!"), "whoo": ("wˈuːːːː!", "wˈuːːː hˈuːː!", "wˈuː!"), "ooh": ("ˈuːːːː!", "ˈoʊːːːː!", "ˈuːːː!"), "oh": ("ˈoʊːːː!", "ˈoʊːː mˈæːn!"),
    "aw": ("ˈɔːːːː!", "ˈɔːːː kəmˈɔːn!"), "boo": ("bˈuːːːː!", "bˈuːːː!"), "gasp": ("hˈʌː!", "hˈɑː!"),
}

def bank():
    """All the people, once. Takes a few minutes, then stays in the work folder."""
    path = os.path.join(WORK, "crowd_bank.pkl")
    if os.path.exists(path): return pickle.load(open(path, "rb"))
    r = rng(20); out = {"talk": [], "shout": []}
    for i in range(44): out["talk"].append(speak(TALK[i % len(TALK)], stranger(r, 0.22), r.uniform(0.95, 1.25)))
    for i in range(54): out["shout"].append(holler(speak(SHOUT[i % len(SHOUT)], stranger(r, 0.15), r.uniform(0.95, 1.2)), r, r.uniform(1.3, 2.4)))
    for kind, words in CRIES.items():
        out[kind] = []
        for i in range(30 if kind in ("yeah", "ooh", "whoo") else 20):
            x = speak(words[i % len(words)], stranger(r, 0.18), r.uniform(0.8, 1.15), True); out[kind].append(holler(x, r, r.uniform(0.3, 1.0) if kind == "gasp" else r.uniform(0.9, 2.3)))
        print(kind, flush=True)
    pickle.dump(out, open(path, "wb")); return out

_bank = None
def who(kind, r):
    global _bank
    _bank = _bank or bank(); x = _bank[kind][int(r.integers(len(_bank[kind])))]; x = respeed(x, r.uniform(0.9, 1.12)); return x / (np.sqrt(np.mean(x ** 2)) + 1e-9)

_places = {}
def stand(x, r, near=3.0, far=16.0):
    """Put somebody somewhere in the crowd: further is quieter, duller, and smeared by the people and trucks around them."""
    d = near * (far / near) ** r.random(); k = int(r.integers(14))
    if k not in _places: _places[k] = lot(0.35, rng(900 + k), 0.4, 0.05 + 0.008 * k, 2600)
    wet = np.clip((d - 2) / 14, 0.05, 0.8); y = low(x, 15000 / (1 + d / 5), 1); e = signal.oaconvolve(y, _places[k]); y = np.pad(y, (0, len(e) - len(y))); return ((1 - wet) * y + wet * e) * (near / d) ** 0.8

CLAPS = (("clapping1", 0.05, 2.75), ("clapping2", 1.12, 4.95), ("clapping3", 0.02, 2.05), ("clapping4", 0.1, 2.6))

def clap(r, which=None):
    """Two or three people clapping (real ones)."""
    name, a, b = CLAPS[int(r.integers(len(CLAPS))) if which is None else which]; return edges(respeed(high(load(fetch.path(name)), 220, 2)[n_of(a):n_of(b)], r.uniform(0.94, 1.08)), 0.004, 0.35)

def whistle(r):
    """Two fingers in the mouth: nearly pure, breathy, up and over."""
    T = r.uniform(0.45, 0.95); t = clock(T); u = t / T; kind = r.integers(3); a, b, c = ((2100, 3300, 2500), (2900, 2000, 3100), (2300, 3500, 3400))[kind]; f = np.interp(u, [0, 0.12, 0.55, 1], [a * 0.8, a, b, c]) * r.uniform(0.92, 1.08) * (1 + 0.006 * np.sin(2 * np.pi * 7 * t) + 0.004 * (slow(T, r, 25) - 0.5)); e = np.minimum(u / 0.06, 1) * np.clip((1 - u) / 0.12, 0, 1) * (0.8 + 0.2 * slow(T, r, 12))
    p = 2 * np.pi * np.cumsum(f) / SR; air = sweep(white(T, r), f, 6.0); return (np.sin(p) + 0.09 * np.sin(2 * p) + 0.12 * air / np.std(air)) * e

def tailgate(r):
    """Boots stamping on a tailgate: real blows on car panels, slowed until they are truck-sized."""
    x = np.zeros(n_of(2.0)); t = 0.0; every = r.uniform(0.2, 0.3)
    for _ in range(int(r.integers(3, 6))): b = low(hit(r, "panel trunk", 0.62, 0.8), 3600, 1); place(x, b / np.abs(b).max(), t, r.uniform(0.6, 1)); t += every * r.uniform(0.92, 1.1)
    return x[:n_of(t + 0.4)]

def bottle(r):
    """Two bottles touched together: one real clink, with a longneck's own two notes ringing under it."""
    x = np.zeros(n_of(0.4)); clink = high(load(fetch.path("clink")), 500, 1); f = r.uniform(2100, 2900); k = r.uniform(0.85, 1.15)
    for t, g in ((0, 1), (r.uniform(0.05, 0.09), 0.35)): place(x, respeed(clink, k * r.uniform(0.97, 1.03)), t, g); place(x, struck(0.12, ((f, 0.035, 1), (f * 1.62, 0.02, 0.6)), r, 0.03), t, 0.25 * g)
    return x

@functools.lru_cache(None)
def real(name, a=0.0, b=None):
    """A recording of a real crowd, without its rumble, held at one level."""
    x = high(load(fetch.path(name)), 170, 2)[n_of(a):n_of(b) if b else None]; e = np.sqrt(low(x ** 2, 1.5, 1).clip(1e-9)); x = x / np.maximum(e, 0.35 * e.max()); return np.clip(x / np.std(x), -7, 7)

CHEERING = (("cheer1", 0, 4.4), ("cheer2", 0, 4.7)); CLAPPING = (("crowd_claps",), ("crowd1",), ("cheer2", 0, 3)); TALKING = (("room_talk",),)

def people(kind, seconds, r, bits=(1.1, 2.4)):
    """Any length of a real crowd, out of pieces a second or two long so that nothing comes round twice."""
    return slivers([real(*k) for k in kind], seconds, r, 0.75, 1.0, bits)

LAUGHS = (("laugh2", 0.84, 2.75), ("laugh2", 3.08, 4.95), ("laugh3", 0.05, 1.42), ("laugh3", 1.98, 3.95), ("laugh4", 0.0, 2.6), ("laugh5", 0.02, 1.12), ("laugh5", 1.36, 2.62), ("laugh6", 0.0, 1.55), ("laugh6", 0.62, 2.4), ("laugh1", 0.05, 0.75))

def laugh(r):
    """One person laughing: a real one, never at quite the same height twice."""
    name, a, b = LAUGHS[int(r.integers(len(LAUGHS)))]; x = high(load(fetch.path(name)), 130, 2)[n_of(a):n_of(b)]; return respeed(edges(x, 0.01, 0.12), r.uniform(0.84, 1.1))

def bed(seconds, blend, seed, crowd):
    """crowd: (kind, how many a second, level, nearest, furthest)"""
    r = rng(seed); n = n_of(seconds + blend); x = np.zeros(n + n_of(6)); makers = {"clap": clap, "whistle": whistle, "tailgate": tailgate, "bottle": bottle, "ha": laugh}
    for kind, rate, gain, near, far in crowd:
        for t in np.sort(r.uniform(-1.5, seconds + blend, r.poisson(rate * (seconds + blend + 1.5)))):
            s = makers[kind](r) if kind in makers else who(kind, r); s = s / (np.sqrt(np.mean(s ** 2)) + 1e-9); s = stand(s, r, near, far) * gain * r.uniform(0.6, 1.3); skip = max(0, n_of(-t)); place(x, s[skip:], max(t, 0))
    return x[:n]

def over(x, *beds):
    """Real crowds under the invented one, each at its own share of the loudness."""
    x = x / np.std(x)
    for b, share in beds: x = x + share * b[:len(x)] / np.std(b)
    return x

def shared(x):
    """The lowest octaves belong to the blows: no rumble from the crowd."""
    return shelf(high(x, 115, 5), 7000, -3)

def crowd_murmur(r):
    x = bed(20, 2, 31, (("talk", 4.0, 1, 3, 16), ("ha", 0.2, 0.7, 5, 16), ("bottle", 0.14, 0.25, 4, 12), ("shout", 0.05, 0.4, 10, 16))); return seamless(shared(over(x, (people(TALKING, 22, r), 1.1))), 2)
def crowd_excited(r):
    x = bed(18, 2, 32, (("shout", 5.5, 1, 3, 15), ("talk", 2, 0.5, 3, 12), ("yeah", 1.4, 0.9, 4, 16), ("whoo", 0.9, 0.8, 5, 16), ("clap", 0.5, 0.6, 4, 14), ("tailgate", 0.16, 0.8, 6, 14), ("ha", 0.5, 0.7, 4, 14), ("whistle", 0.1, 0.3, 6, 15))); return seamless(shared(over(x, (people((("crowd1",),), 20, r), 1.0), (people(TALKING, 20, r), 0.35))), 2)
def crowd_roar(r):
    """Kept thin on purpose. The game plays this from four sides at once, and forty people going wild are still forty people: pile up more and it turns into the sea."""
    x = bed(16, 2, 33, (("yeah", 1.5, 1, 3, 13), ("whoo", 2.5, 0.9, 3, 14), ("oh", 0.9, 0.9, 4, 14), ("ooh", 0.35, 0.8, 4, 15), ("shout", 0.9, 1, 3, 12), ("clap", 1.2, 0.7, 3, 13), ("tailgate", 0.35, 1, 5, 13), ("whistle", 0.2, 0.4, 5, 15))); return seamless(shared(over(x, (people(CHEERING, 18, r), 0.9), (people(CLAPPING, 18, r), 0.35))), 2)

def together(r, kinds, count, seconds, spread, fade, near=3, far=15):
    """Everybody at once, but nobody quite at the same moment."""
    x = np.zeros(n_of(seconds + 5))
    for _ in range(count): k = kinds[int(r.integers(len(kinds)))]; place(x, stand(who(k, r), r, near, far), min(abs(r.normal(0, spread)), seconds * 0.7), r.uniform(0.5, 1.2))
    t = clock(len(x) / SR); return shared(x * np.clip((seconds - t) / fade, 0, 1) ** 1.5)[:n_of(seconds)]

def crowd_ooh(r): x = together(r, ("ooh", "ooh", "oh", "aw"), 12, 2.3, 0.1, 1.0); t = clock(2.3); return over(x, (people((("crowd1",),), 2.3, r) * np.interp(t, (0, 0.05, 0.6, 2.3), (0, 0.6, 1, 0)), 0.35))
def crowd_cheer(r):
    """The lot goes up: a few people you could pick out, the start of a real cheer behind them, hands, now and then a whistle. The game plays four of these round the circle at once, so each one stays small."""
    T = 4.6; t = clock(T); x = together(r, ("yeah", "yeah", "shout", "whoo", "oh"), 7, T, 0.7, 2.2); top = np.zeros(len(t)); place(top, high(respeed(load(fetch.path(("cheer1", "cheer2")[int(r.integers(2))])), r.uniform(0.9, 1.05)), 150, 2), 0, 1)
    for kind, count, last, how in ((clap, 3, 1.2, 0.5), (whistle, int(r.integers(0, 2)), 1.6, 0.4)):
        for _ in range(count): c = stand(kind(r), r, 4, 14); place(x, c / np.std(c) * np.std(x) * how, r.uniform(0.05, last), 1)
    return over(x, (top, 0.35)) * np.interp(t, (0, 0.02, 1.4, T), (0.6, 1, 1, 0))
def crowd_laugh(r):
    """A joke lands on the whole lot: a real group, with single people coming in over it."""
    T = 3.0; t = clock(T); x = np.zeros(len(t)); top = np.zeros(len(t)); name = ("laughs1", "laughs2")[int(r.integers(2))]; place(top, high(respeed(load(fetch.path(name))[n_of(0.0 if name == "laughs1" else 0.35):], r.uniform(0.9, 1.08)), 150, 2), 0, 1)
    for _ in range(6): place(x, stand(laugh(r) * 3, r, 3, 14), min(abs(r.normal(0, 0.35)), 1.6), r.uniform(0.4, 1))
    return shared(over(x, (top, 1.0)) * np.interp(t, (0, 0.01, 1.2, T), (0.7, 1, 1, 0)))
def crowd_boo(r): return together(r, ("boo", "boo", "aw"), 11, 2.4, 0.22, 0.9)
def crowd_gasp(r): return together(r, ("gasp", "gasp", "ooh"), 9, 1.0, 0.06, 0.45)

RIG = (("righand", "Come on, Boone!"), ("righand2", "Take him down!"), ("righand", "Stay on him!"), ("righand2", "Boone! Boone!"), ("righand", "Watch the right!"), ("righand2", "Move your feet!"), ("woman1", "There you go!"))
FRAC = (("frachand", "Let's go, Truck!"), ("frachand2", "Put him down, big man!"), ("frachand", "Finish it!"), ("frachand2", "Hit him!"), ("frachand", "He's gassed!"), ("frachand2", "All day long!"))

def shout(side):
    """One person you can pick out of the crowd, performed by the same people who have lines in voice.txt."""
    import voices
    person_, words = side; return finish(voices.dressed(voices.take(person_, "far", words, 4), person_, "far"), "far")
def shout_rig(r, k=iter(RIG)): return shout(next(k))
def shout_frac(r, k=iter(FRAC)): return shout(next(k))
laugh_one = laugh


TABLE = {
    "crowd_murmur": (crowd_murmur, 1, -24, dict(loop=True, quality=4)), "crowd_excited": (crowd_excited, 1, -19, dict(loop=True, quality=4)), "crowd_roar": (crowd_roar, 1, -15, dict(loop=True, quality=4)),
    "crowd_ooh": (crowd_ooh, 4, -17, dict(quality=4)), "crowd_cheer": (crowd_cheer, 4, -15, dict(quality=4, picks=(20, 19, 6, 15))), "crowd_laugh": (crowd_laugh, 3, -19, dict(quality=4)), "crowd_boo": (crowd_boo, 2, -18, dict(quality=4)), "crowd_gasp": (crowd_gasp, 3, -20, dict(quality=4)),
    "shout_rig": (shout_rig, 7, -16, dict(quality=4)), "shout_frac": (shout_frac, 6, -16, dict(quality=4)), "laugh_one": (laugh_one, 5, -19, dict(quality=4)), "clap": (lambda r, k=iter((0, 1, 2, 3)): clap(r, next(k)), 4, -20, dict(quality=4)), "whistle": (whistle, 5, -20, dict(quality=4)), "tailgate": (tailgate, 4, -18, dict(quality=4)), "bottle": (bottle, 3, -24, dict(quality=4)),
}

if __name__ == "__main__": build(TABLE, sys.argv[1:])
