"""The five men of Versus, and what the story's two say here without words.      python versus_men.py [name ...]
Their breaths, cries, laughs and yells come from real people nobody knows, brought to the height and the throat of each man. Only what he calls out on purpose is a made-up voice: a blend of several that belongs to nobody."""
import functools, sys
import versus_clips
from body import breathing
from cries import in_turn, ouch, pain
from pieces import hit, slap
from versus_voices import *

MEN = {                                                                                     # who he is blended from, how high he talks (Hz), how big his throat is, how torn, how much air, how hard he pushes, what his mouth does to it
    "everett": dict(blend=dict(am_onyx=.5, am_michael=.5), pitch=96, size=1.06, rough=.75, air=.25, push=3),
    "nathan": dict(blend=dict(am_puck=.6, am_echo=.4), pitch=128, size=.99, rough=.4, air=.35, push=4, mouth=lambda x: nose(x, .9)),
    "jonathan": dict(blend=dict(am_eric=.5, am_fenrir=.5), pitch=138, size=1.0, rough=.5, air=.3, push=4, mouth=lambda x: mouthpiece(x, .8)),
    "billy": dict(blend=dict(am_liam=.6, am_puck=.4), pitch=158, size=.95, rough=.3, air=.4, push=3.5),
    "raul": dict(blend=dict(am_adam=.6, am_fenrir=.4), pitch=106, size=1.09, rough=.6, air=.35, push=3),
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

# Real men who got hurt, and how high each of them cried out (Hz). A made-up voice in between only gives it away as a machine, so there is none
HEIGHT = dict(hurt1=268, hurt2=257, moan1=200, moan2=141, moan3=105)
# For every version: whose cry, how high this one does it, how long he takes over it. You have to know who it was with your eyes closed: Everett is low and slow, Nathan has it in his nose, Jonathan bites it off, Billy is high and gone, Raul takes it in the belly
HURTS = dict(
    everett=(("moan2", 150, .95), ("moan3", 136, .9), ("moan2", 138, 1.0), ("moan3", 150, .8), ("moan2", 162, .9)),
    nathan=(("hurt2", 184, 1.1), ("hurt2", 172, 1.2), ("hurt2", 196, 1.05), ("hurt2", 163, 1.2), ("hurt2", 208, 1.0)),
    jonathan=(("hurt1", 214, .75), ("hurt2", 196, .75), ("hurt1", 203, .8), ("hurt1", 224, .75), ("hurt2", 208, .75)),
    billy=(("hurt1", 252, .8), ("hurt1", 276, .75), ("hurt1", 240, .85), ("hurt1", 264, .7), ("hurt1", 230, .95)),
    raul=(("moan1", 166, .9), ("moan1", 152, 1.0), ("moan1", 178, .85), ("moan2", 158, .8), ("moan1", 160, 1.05)))
GRUNTS = dict(
    everett=(("moan3", 120, .55), ("moan2", 131, .65), ("moan3", 134, .5), ("moan2", 143, .6)),
    nathan=(("hurt2", 165, .9), ("hurt2", 152, .95), ("hurt2", 180, .8), ("hurt2", 172, .85)),
    jonathan=(("hurt2", 180, .7), ("hurt2", 197, .62), ("hurt2", 188, .65), ("hurt2", 207, .58)),
    billy=(("hurt2", 222, .7), ("hurt2", 214, .58), ("hurt1", 234, .78), ("hurt2", 233, .62)),
    raul=(("moan1", 142, .6), ("moan1", 155, .55), ("moan3", 128, .6), ("moan1", 149, .68)))
def ache(who, r, name, hz, long):
    """A real cry at this man's height, out of a throat of his size and through his mouth."""
    m = MEN[who]; return m.get("mouth", lambda x: x)(pain(r, name, hz / HEIGHT[name], m["size"], long))

def breath(r, speed, seconds, bite=3000, back=0.16):
    """One real sharp breath let go: speed above 1 = a smaller chest, bite = where it hisses."""
    x = respeed(high(load(fetch.path("breath_man")), 150, 2)[n_of(1.035):], speed * r.uniform(.94, 1.06))[:n_of(seconds)]; return bell(edges(x, .002, min(.12, len(x) / SR / 2)) * np.exp(-clock(len(x) / SR + 1)[:len(x)] / back), bite, 5, .8)

# What he lets out on a punch: a real breath, from its real beginning (cut in later it is a drum). For every version: (recording, where it starts, how fast). Faster = a smaller chest
PUNCHES = dict(
    everett=(("man_deep", 3.98, .84), ("man_deep", 3.98, .76), ("man_deep", 3.98, .9), ("breath_slow", .06, .85), ("man_deep", 3.98, .8)),
    nathan=(("breath_slow", .06, 1.0), ("breath_man", 1.05, .98), ("breath_slow", .06, 1.08), ("breath_man", 1.05, .9), ("breath_slow", .06, .93)),
    jonathan=(("man_loose", 1.17, 1.2), ("man_loose", 1.17, 1.1), ("man_loose", 1.17, 1.3), ("man_loose", 1.17, 1.05), ("man_loose", 1.17, 1.25)),
    billy=(("man_deep", 3.98, 1.45), ("man_deep", 3.98, 1.55), ("man_deep", 3.98, 1.36), ("man_deep", 3.98, 1.65), ("man_deep", 3.98, 1.5)),
    raul=(("breath_man", 1.05, .74), ("man_loose", 1.17, .78), ("breath_man", 1.05, .68), ("man_loose", 1.17, .72), ("breath_man", 1.05, .8)))
CAUGHT = dict(everett=("moan3", 126), nathan=("hurt2", 170), jonathan=("hurt2", 192), billy=("hurt1", 246), raul=("moan1", 138))                       # the cry that is caught in it: whose, how high
def blow(who, r, name, at, speed, seconds, bite, voiced):
    """Nothing is done to the shape of the breath: noise that has been evened out turns into a drum."""
    x = respeed(high(load(fetch.path(name)), 150, 2)[n_of(at):n_of(at + .6)], speed * r.uniform(.96, 1.04)); x = x[:n_of(seconds * r.uniform(.9, 1.12))]; x = bell(edges(x, .003, .4 * len(x) / SR) * np.exp(-clock(len(x) / SR + 1)[:len(x)] / (.4 * seconds)), bite, 4, .8)
    return join((dict(nathan=lambda x: nose(x, .9), jonathan=lambda x: mouthpiece(x, .6)).get(who, lambda x: x)(x), 0, 1), (ache(who, r, *CAUGHT[who], .4)[:n_of(.8 * seconds)], .012, voiced * r.uniform(.7, 1.3)))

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

def shout(r, speed, seconds):
    """A real man at the top of his lungs, slowed down to somebody's size."""
    x = respeed(high(load(fetch.path(("scream1", "scream2")[int(r.integers(2))])), 200, 2), speed * r.uniform(.96, 1.04)); return shaped(x[:n_of(seconds)], (0, .2), (.08, 1), (.7, .9), (1, 0))

def body(r, speed): return join((slap(r, speed), 0, 1), (low(hit(r, "thud", speed, 1.1 * speed), 500)[:n_of(.16)] * np.exp(-clock(.16) / .05), 0, 1))                    # an open hand on a chest


# ---- Everett: from the bottom of the chest, and over at once

def grunt_everett(r, *cry): return ache("everett", r, *cry)
def effort_everett(r, *breath): return blow("everett", r, *breath, 0.58, 1700, 0.32)
def hurt_everett(r, *cry): return join((ache("everett", r, *cry), 0, 1), (sigh(r, .72, .5, 1500), .2, r.uniform(.25, .45)))
def taunt_everett(r):
    """Two open hands on his own chest, and all his air after them."""
    cry = (("moan2", 150, 1.0), ("moan2", 138, 1.05), ("hurt2", 146, 1.2))[int(r.integers(3))]; return join((body(r, .74), 0, .6), (body(r, .7), r.uniform(.2, .23), .75), (drive(ache("everett", r, *cry), 1.8), .5, 1), (sigh(r, .72, .5, 1500), .75, .35))
def win_everett(r): return join((drive(shout(r, .42, 1.3), 1.5), 0, 1), (sigh(r, .72, .5, 1500), 1.2, .25))
def sig_everett(r):
    """He has him: the strain on the way up, and it all comes out when he lets go of him."""
    up = low(voice("everett", r, ("uh",), .62, (1.1, 1.25, 1.5, 1.8), 1.5, .6, 1.05, ((0, .3), (.3, .7), (.9, 1), (1, .8))), 1400, 1); return join((gasp(r, 1.0, .28), .02, .3), (up, .42, .8), (drive(voice("everett", r, ("hah",), .62, (1.9, 2.3, 2.0, 1.2), 1.4), 2.2), 1.0, 1.2), (breath(r, .8, .4, 2200), 1.5, .3))


# ---- Nathan: all of it through the nose, and half of it at your expense

def grunt_nathan(r, *cry): return ache("nathan", r, *cry)
def effort_nathan(r, *breath): return blow("nathan", r, *breath, 0.42, 2600, 0.24)
def hurt_nathan(r, *cry): return join((ache("nathan", r, *cry), 0, 1), (sigh(r, .9, .4, 2300), .12, r.uniform(.15, .35)))
def laugh(r, part, speed):
    """Somebody who can't help it, through a mouth that is nearly shut. part = from, to in the recording: one laugh of his is Nathan's, the other one Billy's."""
    a, b = part; return respeed(edges(high(load(fetch.path("laugh3")), 110, 3)[n_of(a):n_of(b)], .008, .06), speed * r.uniform(.94, 1.05))
def taunt_nathan(r): return nose(laugh(r, ((.07, 1.10), (.33, 1.10), (.07, .83))[int(r.integers(3))], .96), .3)
def win_nathan(r): return join((voice("nathan", r, ("whoo",), r.uniform(.5, .6), (1.6, 2.2, 2.5), .7, 1, 1, LONG), 0, .8), (voice("nathan", r, ("whoo",), r.uniform(.65, .8), (2.3, 2.9, 2.7, 1.8), .8, 1, 1, LONG), .5, 1))
def sig_nathan(r): return join((gasp(r, .9, .34), 0, .5), (voice("nathan", r, ("hah",), .5, (1.2, 1.7, 2.1, 1.5), 1.4, 1, 1, ((0, .1), (.4, .7), (.55, 1), (.8, .4), (1, 0))), .32, 1.1), (breath(r, .9, .4, 2600), .6, .5))


# ---- Jonathan: short, and round a piece of rubber

def grunt_jonathan(r, *cry): return ache("jonathan", r, *cry)
def effort_jonathan(r, *breath): return blow("jonathan", r, *breath, 0.3, 2000, 0.24)
def hurt_jonathan(r, *cry): return join((ache("jonathan", r, *cry), 0, 1), (mouthpiece(teeth(r, .2), .5), .12, r.uniform(.2, .4)))
def taunt_jonathan(r):
    """A breath round the rubber, one fist into the palm, and two words that never get out."""
    air = respeed(high(load(fetch.path("man_loose")), 150, 2)[n_of(1.17):n_of(1.6)], 1.15); air = mouthpiece(edges(air, .003, .15), .4)
    return join((air, 0, .5), (body(r, .9), .36, .45), (ache("jonathan", r, "hurt2", 184, .8), .5, 1), (ache("jonathan", r, "hurt1", 212, .75), r.uniform(.83, .9), .9))
def win_jonathan(r): return join((mouthpiece(shout(r, .6, .85), .8), 0, 1), (ache("jonathan", r, "hurt2", 190, .7), 1.0, .7), (ache("jonathan", r, "hurt2", 204, .7), 1.32, .6))
def sig_jonathan(r): return join((gasp(r, 1.3, .2), .06, .25), (mouthpiece(teeth(r, .2), .3), .35, .8), (voice("jonathan", r, ("huh",), .15, (1.3, 1.4, 1.1)), .355, .5), (mouthpiece(teeth(r, .24), .3), .61, 1), (voice("jonathan", r, ("hah",), .3, (1.5, 1.8, 1.3), 1.4), .615, 1.1))


# ---- Billy: light, quick, already somewhere else

def grunt_billy(r, *cry): return ache("billy", r, *cry)
def effort_billy(r, *breath): return blow("billy", r, *breath, 0.21, 3600, 0.24)
def hurt_billy(r, *cry): return join((ache("billy", r, *cry), 0, 1), (sigh(r, 1.2, .3, 3000), .09, r.uniform(.15, .35)))
def taunt_billy(r): return laugh(r, ((2.35, 3.38), (2.03, 3.38), (2.35, 3.1))[int(r.integers(3))], 1.13)
def win_billy(r): return join((voice("billy", r, ("whoo",), r.uniform(.5, .62), (1.5, 2.1, 2.25, 1.9), .5, 1.2, 1, LONG), 0, 1), (laugh(r, (2.35, 3.1), 1.12), .72, .7))
def sig_billy(r): return join((gasp(r, 1.7, .16), .1, .25), *((breath(r, 1.5, .16, 3800, .09), t - .03, g) for t, g in ((.4, .7), (.55, .8), (.75, 1))), (voice("billy", r, ("hah",), .24, (1.5, 1.85, 1.4), .8), .725, 1.1))


# ---- Raul: out of a big warm barrel, and he means it kindly

def grunt_raul(r, *cry): return low(ache("raul", r, *cry), 3000, 1)
def effort_raul(r, *breath): return blow("raul", r, *breath, 0.5, 1500, 0.3)
def hurt_raul(r, *cry): return join((ache("raul", r, *cry), 0, 1), (sigh(r, .68, .55, 1400), .18, r.uniform(.3, .5)))
def taunt_raul(r):
    """Two flat hands on his own belly, and a laugh from underneath them."""
    a, b = ((.86, 2.02), (.86, 1.24), (1.42, 2.02))[int(r.integers(3))]; x = high(load(fetch.path("laugh2")), 90, 2); k = r.uniform(.72, .78)
    return join((body(r, .62), 0, .6), (body(r, .58), r.uniform(.24, .28), .7), (low(respeed(edges(x[n_of(a):n_of(b)], .01, .1), k), 3600, 1), .42, 1))
def win_raul(r): return join((drive(shout(r, .5, 1.1), 1.4), 0, 1), (voice("raul", r, ("whoo",), r.uniform(.5, .65), (1.5, 2.0, 2.1, 1.6), .8, 1, 1, LONG), .95, .8))
def sig_raul(r):
    """He winds up on one breath, and the whole weight goes into a word."""
    return join((gasp(r, .7, .34), 0, .4), (voice("raul", r, ("hah",), .42, (1.3, 1.9, 1.7, 1.1), 1.5), .40, 1.2), (body(r, .55), .43, .5), (breath(r, .7, .4, 1700), .85, .3))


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
def breath_raul(r): return bell(breathing(r, 7.2, lungs("man_loose", .98, 100) + lungs("breath_mid", .78), (.02, .12), .24), 420, 4, .8)


PICKS = dict(       # Of many tries each, the ones that sound right and least like each other
    grunt_everett=(1, 3, 3, 2), effort_everett=(1, 1, 3, 1, 0), hurt_everett=(1, 1, 0, 2, 1), taunt_everett=(6, 2, 3), win_everett=(2, 4), sig_everett=(2,),
    grunt_nathan=(3, 3, 1, 2), effort_nathan=(2, 1, 2, 0, 0), hurt_nathan=(0, 3, 1, 2, 3), taunt_nathan=(6, 4, 0), win_nathan=(2, 1), sig_nathan=(1,),
    grunt_jonathan=(0, 0, 0, 1), effort_jonathan=(0, 0, 2, 3, 0), hurt_jonathan=(1, 1, 3, 2, 1), taunt_jonathan=(1, 2, 6), win_jonathan=(6, 5), sig_jonathan=(1,),
    grunt_billy=(3, 1, 0, 1), effort_billy=(1, 1, 2, 1, 2), hurt_billy=(1, 2, 2, 3, 0), taunt_billy=(5, 3, 4), win_billy=(1, 2), sig_billy=(0,),
    grunt_raul=(10, 5, 3, 0), effort_raul=(13, 4, 1, 3, 10), hurt_raul=(3, 2, 1, 8, 10), taunt_raul=(8, 5, 6), win_raul=(4, 3), sig_raul=(1,),
    taunt_boone=(2, 5), win_boone=(0, 3), sig_boone=(0,),
    taunt_truck=(3, 0), win_truck=(1, 3), sig_truck=(1,),
)

SMALL = dict(rate=32000, quality=3.5); KEEP = dict(SMALL, floor=60); FOUR = {}
for who_, (g, e, h) in dict(everett=(-20, -21, -18.5), nathan=(-20.5, -22, -19), jonathan=(-20.5, -21, -19), billy=(-21, -22.5, -19.5), raul=(-20, -21, -18.5)).items():
    for kind, count, lufs in (("grunt", 4, g), ("effort", 5, e), ("hurt", 5, h), ("taunt", 3, -19), ("win", 2, -17), ("sig", 1, -17.5)): FOUR[f"{kind}_{who_}"] = (in_turn(globals()[f"{kind}_{who_}"], *dict(grunt=GRUNTS, hurt=HURTS, effort=PUNCHES)[kind][who_]) if kind in ("grunt", "hurt", "effort") else globals()[f"{kind}_{who_}"], count, lufs, dict(SMALL, floor=60, whole=kind == "sig"))
TABLE = {**FOUR, **{f"breath_{w}": (globals()[f"breath_{w}"], 1, -21, dict(loop=True, quality=2.5)) for w in ("everett", "nathan", "jonathan", "billy", "raul")},
         "taunt_boone": (taunt_boone, 2, -21, KEEP), "win_boone": (win_boone, 2, -17, KEEP), "sig_boone": (sig_boone, 1, -17.5, dict(KEEP, whole=True)), "taunt_truck": (taunt_truck, 2, -20, dict(SMALL, floor=50)), "win_truck": (win_truck, 2, -17, dict(SMALL, floor=50)), "sig_truck": (sig_truck, 1, -17, dict(SMALL, floor=50, whole=True))}

for name_, takes in PICKS.items(): TABLE[name_] = (*TABLE[name_][:3], {**dict(*TABLE[name_][3:]), "picks": takes})

if __name__ == "__main__": build(TABLE, sys.argv[1:])
