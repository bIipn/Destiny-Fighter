"""The four men of Versus, and what the story's two say here without words.      python versus_men.py [name ...]
Each man is a blend of voices that belongs to nobody. He makes one short sound; it is strained, dropped or squeezed, and a real breath goes with it."""
import functools, sys
import versus_clips
from body import breathing
from cries import cry, ouch
from pieces import hit, slap
from versus_voices import *

MEN = {                                                                                     # who he is blended from, how high he talks (Hz), how big his throat is, how torn, how much air, how hard he pushes, what his mouth does to it
    "everett": dict(blend=dict(am_onyx=.5, am_michael=.5), pitch=96, size=1.06, rough=.75, air=.25, push=3),
    "nathan": dict(blend=dict(am_puck=.6, am_echo=.4), pitch=128, size=.99, rough=.4, air=.35, push=4, mouth=lambda x: nose(x, .9)),
    "jonathan": dict(blend=dict(am_eric=.5, am_fenrir=.5), pitch=138, size=1.0, rough=.5, air=.3, push=4, mouth=lambda x: mouthpiece(x, .8)),
    "billy": dict(blend=dict(am_liam=.6, am_puck=.4), pitch=158, size=.95, rough=.3, air=.4, push=3.5),
    "boone": dict(blend=dict(am_liam=.6, am_eric=.4), pitch=112, size=1.03, rough=.6, air=.3, push=3), "truck": dict(blend=dict(am_onyx=.7, am_adam=.3), pitch=80, size=1.13, rough=.9, air=.3, push=3),      # the story's two, blended as in voices.py
}
SOUNDS = dict(huh="hˈʌ!", uh="ˈʌ!", oof="ˈuf!", hah="hˈɑː!", heh="hˈɛ!", whoo="wˈuːːː!")     # in the engine's phonetic spelling
SHORT = ((0, .4), (.06, 1), (.45, .75), (.8, .3), (1, 0)); LONG = ((0, .15), (.12, .8), (.3, 1), (.75, .85), (.92, .35), (1, 0))

@functools.lru_cache(None)
def _said(who, sound): x = trim(speak(SOUNDS[sound], person(**MEN[who]["blend"]), 1.0, True), -30, 0.004); return low(x, 2600, 2) if sound == "oof" else x           # nobody who is hit has time for a clean f: it is only air

def voice(who, r, sounds, seconds, line, rough=1.0, air=1.0, size=1.0, swell=SHORT):
    """One of his sounds, strained. line = the melody, 1 = the height he talks at."""
    m = MEN[who]; k = r.uniform(.96, 1.05); x = _said(who, sounds[int(r.integers(len(sounds)))])
    x = remake(x, r, seconds, tuple(m["pitch"] * k * p * r.uniform(.98, 1.02) for p in line), m["size"] * size, m["rough"] * rough, m["air"] * air, m["push"], swell, steady=True); return m.get("mouth", lambda x: x)(high(x, m["pitch"] * 1.15, 1))

HURT = {1: .03, 2: .005, 4: 0}                                                             # recordings of a man who really got hit, and where each one starts
THROAT = dict(everett=(("laugh1", 3.01, .16), ("throat5", .66, .16)), nathan=(("laugh1", 3.01, .16), ("laugh1", 1.53, .19), ("laugh3", .36, .21)), jonathan=(("laugh1", 3.01, .16), ("laugh1", 1.53, .19)), billy=(("laugh1", 3.01, .16), ("laugh1", 1.53, .19)))
def ache(who, r, seconds, line, rough=.4, share=.7):
    """The noise itself comes from a man who really got hit, brought to this one's size; this one's own voice goes with it, so you know who it was."""
    m = MEN[who]; k = r.uniform(.92, 1.08); n = list(HURT)[int(r.integers(len(HURT)))]; x = high(load(fetch.path(f"hurt{n}")), 100, 2)[n_of(HURT[n]):]; x = remake(edges(x, .002, .03), r, seconds, m["pitch"] * line[1] / 270 * k, m["size"] * 1.04, rough)
    return join((m.get("mouth", lambda x: x)(x), 0, 1), (voice(who, r, ("uh", "huh"), seconds, tuple(p * k for p in line)), 0, share))
def grit(who, r, seconds, line, share=.7):
    """The same for a grunt: a real throat straining, and his own voice."""
    m = MEN[who]; k = r.uniform(.92, 1.1); own = THROAT[who][int(r.integers(len(THROAT[who])))]; x = cry(own, r, seconds, tuple(m["pitch"] * p * k * r.uniform(.98, 1.02) for p in line), m["size"], m["rough"] + .1, .3, 0, 1.8)
    return join((m.get("mouth", lambda x: x)(x), 0, 1), (voice(who, r, ("uh", "huh"), seconds, tuple(p * k for p in line)), 0, share))

def breath(r, speed, seconds, bite=3000, back=0.16):
    """One real sharp breath let go: speed above 1 = a smaller chest, bite = where it hisses."""
    x = respeed(high(load(fetch.path("breath_man")), 150, 2)[n_of(1.035):], speed * r.uniform(.94, 1.06))[:n_of(seconds)]; return bell(edges(x, .002, min(.12, len(x) / SR / 2)) * np.exp(-clock(len(x) / SR + 1)[:len(x)] / back), bite, 5, .8)

# Real breaths let go at once: (recording, start, length). Each man has his own five, so his punches never sound alike
AIR = dict(everett=(("man_deep", 3.98, .6), ("breath_man", 1.05, .55), ("breath_slow", .06, .6), ("man_loose", 1.17, .6), ("breath_mid", 1.45, .6)),
           nathan=(("breath_mid", 1.45, .6), ("breath_mid", 2.5, .5), ("breath_slow", .06, .6), ("man_loose", 1.17, .6), ("breath_fast", 1.14, .4)),
           jonathan=(("breath_fast", 2.77, .37), ("breath_man", 1.05, .5), ("breath_fast", 1.14, .4), ("man_quick", 2.92, .27), ("breath_mid", 2.5, .5)),
           billy=(("breath_fast", 2.77, .37), ("man_quick", 2.92, .27), ("breath_fast", 1.14, .4), ("breath_fast", 4.47, .3), ("man_quick", 1.66, .18)))
def blow(who, r, speed, seconds, bite=3000):
    """What he lets out on a punch. Nothing is done to its shape: noise that has been evened out turns into a drum."""
    name, at, long = AIR[who][int(r.integers(5))]; x = respeed(high(load(fetch.path(name)), 150, 2)[n_of(at):n_of(at + long)], speed * r.uniform(.93, 1.07)); x = x[:n_of(seconds * r.uniform(.85, 1.2))]
    return bell(edges(x, .003, .4 * len(x) / SR) * np.exp(-clock(len(x) / SR + 1)[:len(x)] / (.2 / speed)), bite * r.uniform(.8, 1.25), r.uniform(0, 5), .8)

def sigh(r, speed, seconds, bite=2000):
    """What is left in him goes out after the grunt: the same breath without its hard start."""
    x = breath(r, speed, seconds, bite, .22); return x * np.minimum(clock(1)[:len(x)] / .07, 1) ** 2

def teeth(r, seconds, lo=1500, hi=5600):
    """Air forced past a mouthpiece: tss."""
    t = clock(seconds); x = band(white(seconds, r), lo, hi, 1) + .6 * band(white(seconds, r), 700, 1800, 1); return x * np.interp(t, (0, .008, .05, .11, seconds), (0, 1, .6, .25, 0)) * (.8 + .2 * slow(seconds, r, 40))

def gasp(r, speed, seconds): x = breath(r, speed, seconds, 1800, .5)[::-1]; return edges(x, .05, .03)                                   # air going in

def yell(who, r, line, seconds, speed, rough=1.4):
    """All of it, at the top of his lungs: his own voice, and on top of it a real man screaming, slowed down to his size."""
    x = high(load(fetch.path(("scream1", "scream2")[int(r.integers(2))])), 200, 2); x = respeed(x, speed * r.uniform(.96, 1.04)); a = n_of(seconds * .6); b = n_of(seconds * .5); c = n_of(seconds * .1); f = np.linspace(0, 1, c)      # its start and its end, joined where it only holds the note
    real = np.concatenate([x[:a - c], x[a - c:a] * np.sqrt(1 - f) + x[-b:-b + c] * np.sqrt(f), x[-b + c:]]); own = voice(who, r, ("hah",), seconds, line, rough, 1, 1.03, LONG); return drive(join((own, 0, 1), (edges(real[:len(own)], .01, .12), .01, .75)), 1.6)

def body(r, speed): return join((slap(r, speed), 0, 1), (low(hit(r, "thud", speed, 1.1 * speed), 500)[:n_of(.16)] * np.exp(-clock(.16) / .05), 0, 1))                    # an open hand on a chest


# ---- Everett: from the bottom of the chest, and over at once

def grunt_everett(r): return drive(grit("everett", r, r.uniform(.26, .42), (1.23, 1.38, 1.17, .77), r.uniform(.25, .6)), 1.6)
def effort_everett(r): return join((blow("everett", r, .84, .5, 2000), 0, 1), (grit("everett", r, r.uniform(.18, .3), (1.45, 1.55, 1.05), r.uniform(.3, .8)), .012, r.uniform(.15, .5)))
def hurt_everett(r): return join((drive(ache("everett", r, r.uniform(.28, .4), (1.9, 2.0, 1.5, 1.0), .5, r.uniform(.6, 1)), 1.5), 0, 1), (sigh(r, .72, .45, 1800), .1, r.uniform(.2, .4)))
def taunt_everett(r):
    """Two open hands on his own chest, and one bark."""
    return join((body(r, .74), 0, .8), (body(r, .7), r.uniform(.2, .23), 1), (drive(voice("everett", r, ("hah",), r.uniform(.38, .46), (1.5, 1.75, 1.4, .8), 1.2), 2.2), .5, 1), (breath(r, .8, .3, 2200), .8, .3))
def win_everett(r): return yell("everett", r, (1.6, 2.05, 2.1, 1.9, 1.2), r.uniform(1.1, 1.35), .43)
def sig_everett(r):
    """He has him: the strain on the way up, and it all comes out when he lets go of him."""
    up = low(voice("everett", r, ("uh",), .62, (1.1, 1.25, 1.5, 1.8), 1.5, .6, 1.05, ((0, .3), (.3, .7), (.9, 1), (1, .8))), 1400, 1); return join((gasp(r, 1.0, .28), .02, .3), (up, .42, .8), (drive(voice("everett", r, ("hah",), .62, (1.9, 2.3, 2.0, 1.2), 1.4), 2.2), 1.0, 1.2), (breath(r, .8, .4, 2200), 1.5, .3))


# ---- Nathan: all of it through the nose, and half of it at your expense

def grunt_nathan(r): return grit("nathan", r, r.uniform(.28, .42), (1.15, 1.3, 1.2, .95), r.uniform(.7, 1.3))
def effort_nathan(r): return join((nose(blow("nathan", r, .98, .45, 2600), .5), 0, 1), (grit("nathan", r, r.uniform(.16, .28), (1.3, 1.45, 1.1), r.uniform(.4, 1)), .01, r.uniform(.12, .45)))
def hurt_nathan(r): return join((ache("nathan", r, r.uniform(.3, .44), (1.75, 1.85, 1.6, 1.15), .3, r.uniform(.5, .9)), 0, 1), (sigh(r, .9, .4, 2300), .1, r.uniform(.15, .35)))
def laugh(r, part, speed):
    """Somebody who can't help it, through a mouth that is nearly shut. part = from, to in the recording: one laugh of his is Nathan's, the other one Billy's."""
    a, b = part; return respeed(edges(high(load(fetch.path("laugh3")), 110, 3)[n_of(a):n_of(b)], .008, .06), speed * r.uniform(.94, 1.05))
def taunt_nathan(r): return join((nose(laugh(r, ((.07, 1.10), (.07, .83), (.33, 1.10))[int(r.integers(3))], .9), .6), 0, 1), (gasp(r, 1.3, .22), r.uniform(1.0, 1.15), .2))
def win_nathan(r): return join((voice("nathan", r, ("whoo",), r.uniform(.5, .6), (1.6, 2.2, 2.5), .7, 1, 1, LONG), 0, .8), (voice("nathan", r, ("whoo",), r.uniform(.65, .8), (2.3, 2.9, 2.7, 1.8), .8, 1, 1, LONG), .5, 1))
def sig_nathan(r): return join((gasp(r, .9, .34), 0, .5), (voice("nathan", r, ("hah",), .5, (1.2, 1.7, 2.1, 1.5), 1.4, 1, 1, ((0, .1), (.4, .7), (.55, 1), (.8, .4), (1, 0))), .32, 1.1), (breath(r, .9, .4, 2600), .6, .5))


# ---- Jonathan: short, and round a piece of rubber

def grunt_jonathan(r): return grit("jonathan", r, r.uniform(.19, .28), (1.25, 1.35, 1.1, .8), r.uniform(.5, 1))
def effort_jonathan(r): return join((mouthpiece(blow("jonathan", r, 1.05, .36, 2200), .5), 0, 1), (mouthpiece(teeth(r, r.uniform(.14, .22)), .5), .02, r.uniform(.1, .3)), (grit("jonathan", r, r.uniform(.12, .2), (1.3, 1.4, 1.0), r.uniform(.4, .9)), .01, r.uniform(.12, .45)))
def hurt_jonathan(r): return join((ache("jonathan", r, r.uniform(.22, .3), (1.6, 1.7, 1.2), .5, r.uniform(.25, .5)), 0, 1), (mouthpiece(teeth(r, .2), .5), .1, r.uniform(.2, .4)))
def taunt_jonathan(r):
    """A breath round the rubber, one fist into the palm, and a word that never gets out."""
    return join((mouthpiece(breath(r, 1.0, .4, 1800, .2), .6), 0, .35), (body(r, .9), r.uniform(.3, .36), .5), (voice("jonathan", r, ("huh",), .24, (1.1, 1.4, 1.2)), .5, .95), (voice("jonathan", r, ("heh",), .3, (1.35, 1.5, 1.0), 1.2), .5 + r.uniform(.27, .33), 1), (mouthpiece(teeth(r, .2), .5), 1.06, .16))
def win_jonathan(r): return join((voice("jonathan", r, ("hah",), r.uniform(.6, .72), (1.5, 1.95, 1.9, 1.3), 1.5, .8, 1, LONG), 0, 1), (voice("jonathan", r, ("huh",), .2, (1.4, 1.5, 1.1), 1.2), .82, .7), (mouthpiece(teeth(r, .3), .5), .95, .25))
def sig_jonathan(r): return join((gasp(r, 1.3, .2), .06, .25), (mouthpiece(teeth(r, .2), .3), .35, .8), (voice("jonathan", r, ("huh",), .15, (1.3, 1.4, 1.1)), .355, .5), (mouthpiece(teeth(r, .24), .3), .61, 1), (voice("jonathan", r, ("hah",), .3, (1.5, 1.8, 1.3), 1.4), .615, 1.1))


# ---- Billy: light, quick, already somewhere else

def grunt_billy(r): return grit("billy", r, r.uniform(.17, .26), (1.2, 1.35, 1.1), r.uniform(.5, 1))
def effort_billy(r): return join((blow("billy", r, 1.12, .32, 3300), 0, 1), (grit("billy", r, r.uniform(.1, .18), (1.35, 1.5, 1.15), r.uniform(.4, .9)), .008, r.uniform(.1, .4)))
def hurt_billy(r): return join((ache("billy", r, r.uniform(.22, .32), (1.7, 1.85, 1.4), .25, r.uniform(.4, .8)), 0, 1), (sigh(r, 1.2, .3, 3000), .07, r.uniform(.15, .35)))
def taunt_billy(r): return join((gasp(r, 1.6, .14), 0, .2), (laugh(r, ((2.35, 3.38), (2.03, 2.84), (2.64, 3.38))[int(r.integers(3))], 1.12), .14, 1))
def win_billy(r): return join((voice("billy", r, ("whoo",), r.uniform(.5, .62), (1.5, 2.1, 2.25, 1.9), .5, 1.2, 1, LONG), 0, 1), (laugh(r, (2.35, 3.1), 1.12), .72, .7))
def sig_billy(r): return join((gasp(r, 1.7, .16), .1, .25), *((breath(r, 1.5, .16, 3800, .09), t - .03, g) for t, g in ((.4, .7), (.55, .8), (.75, 1))), (voice("billy", r, ("hah",), .24, (1.5, 1.85, 1.4), .8), .725, 1.1))


# ---- Boone and Truck, who already have their grunts from the story

def taunt_boone(r): return join((nose(low(breath(r, .9, .7, 1500, .3), 3200, 1), .5), 0, 1), (low(remake(ouch(r, .7), r, .26, (118, 128, 100), 1.02, .4, .5, 0, SHORT, steady=True), 900, 1), .42, .7))
def win_boone(r): return yell("boone", r, (1.5, 1.95, 2.05, 1.8, 1.1), r.uniform(.9, 1.1), .48)
def sig_boone(r): return join((breath(r, 1.0, .3, 2600), .1, .8), (yell("boone", r, (1.2, 1.5, 1.9, 1.4), .62, .45), .36, 1), (breath(r, .9, .35, 2400), .9, .35))
def taunt_truck(r):
    x = high(load(fetch.path("laugh2")), 120, 2); a, b = ((.86, 1.24), (1.42, 2.02))[int(r.integers(2))]; return low(respeed(edges(x[n_of(a):n_of(b)], .01, .1), r.uniform(.54, .6)), 3400, 1)
def win_truck(r): return yell("truck", r, (1.4, 1.9, 2.0, 1.7, 1.0), r.uniform(1.2, 1.4), .34)
def sig_truck(r): return join((gasp(r, .62, .5), 0, .4), (yell("truck", r, (1.2, 1.6, 1.9, 1.2), .72, .33), .46, 1), (breath(r, .7, .5, 1800), .95, .35))


# ---- Breath: each man has his own lungs. In: (start, end) of whole breaths in each recording

LUNGS = {"man_deep": ((.02, 1.08), (1.16, 3.0), (3.96, 5.0)), "man_loose": ((.02, 1.05), (1.15, 2.4)), "man_long": ((.5, 2.2),), "man_quick": ((1.64, 1.84), (1.88, 2.08), (2.12, 2.32), (2.42, 2.64), (2.66, 2.86), (2.9, 3.18), (3.2, 3.44)),
         "breath_mid": ((.12, 1.36), (1.36, 2.42), (2.42, 3.30), (3.30, 4.08), (4.08, 4.86)), "breath_fast": ((0, .57), (.57, 1.11), (1.11, 1.66), (1.66, 2.10), (2.10, 2.62), (2.62, 3.10), (3.10, 3.62)), "breath_nose1": ((.35, 1.95), (1.95, 3.95))}

def lungs(name, speed, lo=140): x = high(load(fetch.path(name)), lo, 3); xs = [respeed(edges(x[n_of(a):n_of(b)], .03, .08), speed) for a, b in LUNGS[name]]; return [x / np.sqrt(np.mean(x ** 2)) * .1 for x in xs]
def breath_everett(r): return bell(breathing(r, 7.0, lungs("man_deep", 1.35, 110) + lungs("breath_mid", .88), (.02, .14)), 300, 3, .8)
def breath_nathan(r): return nose(breathing(r, 6.8, lungs("man_loose", 1.3) + lungs("breath_mid", 1.02) * 2, (.02, .2), .28), .6)
def breath_jonathan(r): x = breathing(r, 6.6, lungs("breath_fast", 1.0) + lungs("man_long", 2.4), (.04, .12), .15); return bell(mouthpiece(x, .5), 4200, 7, 1.4)
def breath_billy(r): return shelf(breathing(r, 6.2, lungs("breath_fast", 1.18) + lungs("man_quick", .8), (.03, .16), .3), 3000, 2)


SMALL = dict(rate=32000, quality=3.5); KEEP = dict(SMALL, floor=60); FOUR = {}
for who_, (g, e, h) in dict(everett=(-20, -21, -18.5), nathan=(-20.5, -22, -19), jonathan=(-20.5, -21, -19), billy=(-21, -22.5, -19.5)).items():
    for kind, count, lufs in (("grunt", 4, g), ("effort", 5, e), ("hurt", 5, h), ("taunt", 3, -19), ("win", 2, -17), ("sig", 1, -17.5)): FOUR[f"{kind}_{who_}"] = (globals()[f"{kind}_{who_}"], count, lufs, dict(SMALL, floor=60, whole=kind == "sig"))
TABLE = {**FOUR, **{f"breath_{w}": (globals()[f"breath_{w}"], 1, -21, dict(loop=True, quality=2.5)) for w in ("everett", "nathan", "jonathan", "billy")},
         "taunt_boone": (taunt_boone, 2, -21, KEEP), "win_boone": (win_boone, 2, -17, KEEP), "sig_boone": (sig_boone, 1, -17.5, dict(KEEP, whole=True)), "taunt_truck": (taunt_truck, 2, -20, dict(SMALL, floor=50)), "win_truck": (win_truck, 2, -17, dict(SMALL, floor=50)), "sig_truck": (sig_truck, 1, -17, dict(SMALL, floor=50, whole=True))}

for name_, takes in globals().get("PICKS", {}).items(): TABLE[name_] = (*TABLE[name_][:3], {**dict(*TABLE[name_][3:]), "picks": takes})

if __name__ == "__main__": build(TABLE, sys.argv[1:])
