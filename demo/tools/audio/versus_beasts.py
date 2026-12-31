"""The creatures of Versus that have a throat. None of them comes out of a box: every sound is a real animal, slowed, layered and shaped to the size of its owner.      python versus_beasts.py [name ...]"""
import sys
import versus_clips
from body import breathing
from fight import layers, wet
from pieces import footfalls, gravel, slap, slivers
from versus_men import breath, voice
from versus_voices import *


# ---- Big Thicket: a lung the size of a barrel, with half the forest hanging off it

def brush(r, seconds, much=1.0):
    """Moss, leaves and twigs on somebody that size when he moves."""
    a = [high(load(fetch.path(n)), 900, 3) for n in ("leaves1", "leaves2")]; a = [x / np.std(x) for x in a]; return high(slivers(a, seconds, r, slow(seconds, r, 7, .15, 1) * much, .8, (.05, .14)), 700, 2) + .9 * much * scatter(r, seconds, [edges(tape(r, f"crack{k}", 0, .16, 1, 300, 0), .001, .06) for k in (1, 2, 3)], 7, (.8, 1.5), 1.6)
HOGS = (("hog_deep", 1.86, 2.3, .66), ("hog_snort", .24, .47, .5), ("hog_snort", .74, .97, .5), ("hog_snort", 3.47, 3.72, .5), ("hog_low4", .76, 1.05, .6))
def hoot(r, seconds, line):
    """The wild man's own word: one round note out of a very big chest."""
    x = jug(r, seconds, line, ((0, 0), (.1, .7), (.45, 1), (.75, .7), (1, 0))); g = tape(r, "hog_deep", 1.86, 2.3, .44 / seconds * .98); m = min(len(x), len(g)); return drive(chest(join((x, 0, 1), (shaped(g[:m], (0, .3), (.4, 1), (1, .2)), 0, .55)), line[1], 5), 1.5)
def big(r, sounds, seconds, line, rough=1.6): return remake(voice("everett", r, sounds, seconds, (1, 1)), r, seconds, line, 1.26, rough, .5, 1.5, ((0, .2), (.07, 1), (.5, .9), (1, 0)), steady=True)      # there is a man in there somewhere
def roar(r, speed, seconds):
    """A real man at the end of his strength, slowed until he weighs six hundred pounds."""
    x = high(load(fetch.path(("scream1", "scream2")[int(r.integers(2))])), 200, 2); a = n_of(r.uniform(.0, .12)); x = respeed(x[a:], speed * r.uniform(.95, 1.05)); return shaped(x[:n_of(seconds)], (0, 0), (.06, 1), (.55, .85), (1, 0))
def grunt_thicket(r): return join((drive(chest(one_of(r, *HOGS)[:n_of(.5)], 100, 6), 1.6), 0, 1), (big(r, ("uh", "huh"), r.uniform(.34, .44), (76, 94, 84, 62)), .01, .8), (brush(r, .35), .02, .14))
def effort_thicket(r): return drive(join((roar(r, .47, r.uniform(.42, .55)), .015, 1), (chest(tape(r, "hog_snort", 2.78, 2.96, .62), 110, 5), 0, .5), (big(r, ("hah",), .5, (84, 122, 96)), .01, .6), (brush(r, .5), 0, .2)), 1.3)
def hurt_thicket(r):
    """The air leaves him like a bellows somebody stepped on: high first, then down and down."""
    k = r.uniform(.9, 1.12); x = bent(roar(r, .46, r.uniform(.42, .56)), (0, 1.2 * k), (.12, 1.15 * k), (.5, .85 * k), (1, .5 * k)); return drive(join((shaped(x, (0, .7), (.04, 1.1), (.35, .8), (1, 0)), .01, 1), (chest(tape(r, "hog_boar", .02, .5, .74 * k), 140, 4), 0, r.uniform(.6, 1)), (tape(r, "snap_wood2", 0, .5, .8, 120), 0, .4), (brush(r, .55), .02, .28)), 1.4)
def knocks(r, speed, *when):
    """Knuckles on a hollow tree. In the Big Thicket that is how you say: this is mine."""
    x = tape(r, "wood_knocks", .47, .71, speed, 60, .02); return join(*((chest(edges(x, .0005, .08), 170, 7), t, g) for t, g in when))
def taunt_thicket(r): t = r.uniform(.24, .3); return join((knocks(r, .62, (0, .8), (t, .9), (2.05 * t, 1)), 0, 1), (hoot(r, .75, (74, 104, 132, 88)), 2.05 * t + .34, 1), (brush(r, 1.3), .1, .12))
def win_thicket(r):
    """He says it to the whole forest. His bird has an opinion too."""
    bird = high(load(fetch.path("nest")), 1600, 4); return join((hoot(r, .6, (78, 104, 92)), 0, .7), (hoot(r, 1.35, (84, 122, 158, 150, 96)), .72, 1.1), (brush(r, 1.9), 0, .16), (edges(bird[n_of(.4):n_of(.76)], .03, .05), 2.12, .12), (edges(bird[n_of(1.03):n_of(1.32)], .03, .05), 2.55, .14))
def sig_thicket(r):
    """TIMBER: he has him at frame 26, lifts, and lets go a second later. It goes the way a tree goes."""
    g = 26 / 60; t = g + 64 / 60; strain = shaped(drive(chest(tape(r, "hog_low1", 0, 1.9, 1.75), 92, 6), 1.5)[:n_of(t - g - .1)], (0, .3), (.7, .8), (1, 1)); creak = shaped(low(tape(r, "floorboard1", .1, 1.36, 1.26, 80), 5000, 1), (0, .3), (1, 1))
    return join((chest(shaped(tape(r, "chest_wind", .02, .5, 1.25, 80), (0, .2), (.8, 1), (1, 0)), 90, 5), .02, .35), (brush(r, .3), g - .02, .3), (strain, g + .06, .75), (creak, t - len(creak) / SR, .6), (tape(r, "snap_wood1", .04, .5, .66), t, .9), (hoot(r, .85, (96, 150, 132, 84)), t - .02, 1.25), (brush(r, 1.0), t, .3))
def breath_thicket(r):
    w = high(load(fetch.path("chest_wind")), 70, 3); out_, in_ = (respeed(edges(w[n_of(a):n_of(b)], .3, .5), .84) for a, b in ((.0, 1.75), (2.42, 4.05)))
    def lungs_(s):
        x = np.zeros(n_of(s)); t = 0.0
        while t < s: place(x, in_ / np.std(in_), t, .75 * r.uniform(.85, 1.1)); place(x, out_ / np.std(out_), t + 1.55, 1.15 * r.uniform(.85, 1.1)); t += 3.6
        return drive(chest(x, 84, 9) / 9, 1.4)
    return round_and_round(r, 7.2, .3, (lungs_, 1), (lambda s: brush(r, s) * (.25 + .75 * (.5 - .5 * np.cos(2 * np.pi * clock(s) / 3.6))), .14))


# ---- Sabine Jack: the bellow you feel in the couch, river water, rusty hooks

def gargle(r, seconds, rate): return scatter(r, seconds, [edges(tape(r, n, a, b, 1, 90, 0), .004, .05) for n, a, b in (("bubbles1", .05, .16), ("bubbles1", .17, .4), ("bubbles2", .05, .26), ("bubbles3", .1, .2))], rate, (.45, .9), 2)
def bellow(r, seconds, speed, pulse=(19, 26, 22)):
    """A bull and an angry cow, slowed until they are four hundred pounds of alligator. The pulses are the throat, not an effect."""
    x = one_of(r, ("cow_rough4", .72, 2.15, speed), ("cow_rough2", .3, 1.28, speed), ("cow_rough1", .7, 1.24, speed)); y = tape(r, "bull2", .1, 1.65, speed * 1.05); n = n_of(seconds); x, y = (np.resize(edges(q, .02, .02), n) for q in (x, y))
    z = join((shaped(x, (0, 0), (.12, .7), (.4, 1), (.8, .8), (1, 0)), 0, 1), (shaped(y, (0, 0), (.25, .8), (.7, 1), (1, 0)), 0, .6)); return drive(under(throb(chest(z, 118, 6), r, pulse, .75), .9, 90), 1.9)
def hooks(r, seconds, rate): return high(scatter(r, seconds, [edges(tape(r, n, 0, .3, 1, 900, 0), .001, .1) for n in ("chain1", "chain2", "chain3")], rate, (1.3, 2.1), 2), 1500)
def jaws(r):
    """Eighty teeth meeting: flat, wet, final."""
    return layers(.3, (edges(tape(r, "wood_knocks", .47, .68, .7, 90), .0004, .1), 0, 1), (slap(r, .62), 0, .8), (wet(r, .12, 200), .008, .25), (drop(.16, 130, 62, .02, .12), 0, .7))
def spit_(r, seconds, speed=.62): return bell(breath(r, speed, seconds, 1700, .4), 700, 4, .8)                  # a lot of air through a throat that is nearly shut: what an alligator does before anything else
def growl(r, seconds, speed, pulse): return drive(under(throb(chest(np.resize(edges(one_of(r, ("hog_boar", .02, .55, speed), ("dog4", 3.55, 4.2, .82 * speed), ("hog_howl", .1, .9, .9 * speed)), .02, .05), n_of(seconds)), 125, 5), r, pulse, .45), .6, 90), 1.9)
def grunt_sabine(r): return ends(join((growl(r, r.uniform(.36, .46), .6, (32, 26)), 0, 1), (spit_(r, .3), 0, .3), (gargle(r, .3, 9), .04, .15)), .006, .12)
def effort_sabine(r): return ends(join((spit_(r, .42), 0, .9), (growl(r, .42, .7, (36, 28)), .015, 1), (hooks(r, .35, 14), .03, .1)), .004, .12)
def hurt_sabine(r): return ends(join((spit_(r, .8, .55), 0, 1), (growl(r, r.uniform(.55, .75), .75, (42, 24)), .01, 1), (gargle(r, .6, 14), .06, .25), (hooks(r, .5, 18), .0, .12)), .004, .2)
def taunt_sabine(r): t = r.uniform(.15, .5); long = r.uniform(1.2, 1.7); return join((spit_(r, t + .35, r.uniform(.45, .6)), 0, .5), (bellow(r, long, r.uniform(.36, .46)), t, 1), (gargle(r, long, 7), t, .16), (hooks(r, 1.2, 4), .3, .07), *(((jaws(r), t + long + .05, .8),) if r.random() < .4 else ()))
def win_sabine(r): return join((bellow(r, .95, .44), 0, .85), (bellow(r, 1.6, .38, (17, 24, 18)), 1.0, 1.1), (spit_(r, .9, .5), .85, .35), (gargle(r, 2.4, 6), .1, .16), (hooks(r, 2.4, 3), .2, .06), (jaws(r), 2.5, .9))
def sig_sabine(r):
    """The tail: it drags, it digs in, and then there is a lot of it in the air."""
    t = 38 / 60; f = [high(g, 160, 2) for g in footfalls()]; push = np.interp(clock(t), (0, .18, .42, .55, t), (.05, .4, 1, .7, .2)); drag = slivers(f, t, r, push, np.interp(clock(t), (0, t), (.5, .95)), (.05, .1)); wind = np.interp(clock(.5), (0, .2, .27, .36, .5), (0, .7, 1, .3, 0)) * sweep(tilted(.5, r, 3), np.interp(clock(.5), (0, .27, .5), (120, 620, 150)), 1.3)
    return join((drag, 0, .7), (hiss(r, t + .1, ((0, .05), (.6, .35), (.88, 1), (1, .1)), 600, 4200), 0, .4), (wind, t - .27, 1), (bellow(r, .6, .5, (36, 26)), t - .12, 1.1), (gravel(.9, r, np.interp(clock(.9), (0, .05, .9), (700, 380, 5)), 1.3), t - .01, .6), (hooks(r, 1.0, 22), t - .3, .16))
def breath_sabine(r):
    w = high(load(fetch.path("chest_wind")), 200, 3); out_ = respeed(edges(w[n_of(.02):n_of(1.5)], .14, .6), .9); in_ = respeed(edges(w[n_of(2.42):n_of(3.8)], .2, .4), 1.0)
    def nostrils(s):
        x = np.zeros(n_of(s)); t = 0.0
        while t < s: place(x, bell(out_ / np.std(out_), 1500, 5, .8), t, r.uniform(.9, 1.15)); place(x, in_ / np.std(in_), t + 1.85, .45); t += 3.6
        return x
    def belly(s): return throb(low(np.resize(tape(r, "bull2", .3, 1.4, .3), n_of(s)), 420, 2), r, 21, .8) * (.2 + .8 * np.maximum(0, np.sin(2 * np.pi * (clock(s) + .5) / 3.6)) ** 2)
    return round_and_round(r, 7.2, .3, (nostrils, 1), (belly, .55), (lambda s: gargle(r, s, 1.2), .2), (lambda s: hooks(r, s, .8), .07))


# ---- Chupacabra: dry ticks in the dark, a hiss, and a coyote that isn't one

def tick(r):
    """Bone on bone, small and close. Always one or two, never a rattle."""
    g = spots("ticking", 1500, .02, 6, 40); x = np.pad(respeed(g[int(r.integers(len(g)))], r.uniform(1.0, 1.5)), (0, n_of(.03))); return edges(bell(bell(high(x, 1100, 2), r.uniform(2900, 3500), 11, 5), 5600, 6, 4), .0003, .02)
def ticks(r, *when): return join(*((tick(r), t, g) for t, g in when))
def snarl(r, speed=1.0): return one_of(r, ("dog4", 3.55, 4.05, 1.45 * speed), ("dog4", 4.35, 4.71, 1.35 * speed), ("hog_boar", .02, .45, 1.6 * speed), lo=260)
def yip(r, speed): return one_of(r, *((n, a, b, speed) for n, a, b in (("dog2", .78, .98), ("dog2", 1.15, 1.33), ("dog2", .5, .73), ("dog2", 2.99, 3.16), ("dog3", .69, .9))), lo=300)
def bay(r, seconds, line, rough=.35):
    """His howl. It starts like any coyote's and then goes where no coyote goes."""
    x = high(load(fetch.path("dog3")), 250, 3)[n_of(1.13):n_of(1.47)]; return remake(x, r, seconds, line, .78, rough, .12, 1.0, ((0, 0), (.07, 1), (.7, .9), (1, 0)), .03, True, 150, 1500)
def spit(r, seconds, speed=1.5): return breath(r, speed, seconds, 4200, .3)

def grunt_chupa(r): return join((ends(snarl(r)[:n_of(.32)], .004, .1), 0, 1), (spit(r, .24), 0, .6), (tick(r), .3, .4))
def effort_chupa(r): return join((spit(r, .3), 0, 1), (ends(snarl(r, 1.15)[:n_of(.26)], .03, .08), .02, .9), (ends(tape(r, "yowl3", .15, .5, 1.35, 400), .06, .08), .03, .35))
def hurt_chupa(r): return join((yip(r, r.uniform(1.5, 1.75)), 0, 1), (bay(r, r.uniform(.28, .4), (1350, 1500, 980, 760), .6), .03, .8), (spit(r, .3), .1, .35))
def taunt_chupa(r):
    k = r.uniform(.85, 1.1); t = r.uniform(.45, .8); n = int(r.integers(1, 4)); return join((ticks(r, *((s, r.uniform(.6, 1)) for s in (0, .062, r.uniform(.25, .4), t))), 0, .5), *((yip(r, r.uniform(1.6, 1.95)), t + .15 + .17 * j, .8) for j in range(n)),
        (bay(r, r.uniform(.75, 1.05), (640 * k, 1080 * k, 1120 * k, 1090 * k, 1100 * k, 1560 * k)), t + .2 + .18 * n, 1), (bay(r, .8, (700 * k, 1010 * k, 1040 * k, 1020 * k, 930 * k)), t + .32 + .18 * n, .45))
def win_chupa(r):
    k = r.uniform(.88, 1.1); a = r.uniform(.8, 1.15); return join((bay(r, a, (560 * k, 940 * k, 990 * k, 970 * k, 1310 * k)), 0, .9), *((yip(r, r.uniform(1.6, 2.0)), a - .25 + .14 * j, .7) for j in range(int(r.integers(2, 5)))),
        (bay(r, r.uniform(1.1, 1.4), (700, 1240, 1290 * k, 1180 * k, 1260, 1840 * k)), a + .1, 1), (bay(r, 1.05, (520, 900, 880, 850, 640)), a + .35, .6), (ticks(r, (0, 1), (.06, .8), (.4, .6)), a + 1.6, .4))
def sig_chupa(r):
    """Two ticks, and then he isn't there any more. You hear him again when it is too late."""
    t = 34 / 60; return join((ticks(r, (0, .8), (.06, 1), (.15, .9)), .01, .55), (hiss(r, .3, ((0, 0), (.8, 1), (1, .3)), 500, 5200), t - .27, .3), (tape(r, "dog5", 1.28, 1.85, 1.4, 300), t - .14, 1), (spit(r, .5, 1.1), t - .16, .7), (squeal(r, 1.1)[:n_of(.4)], t - .12, .45), (edges(tape(r, "wood_knocks", .47, .6, 1.5, 300), .0004, .05), t, .9), (slap(r, 1.0), t, .6), (ticks(r, (0, .7), (.055, .8)), t + .55, .35))
def breath_chupa(r):
    q = [bell(high(b, 500, 2), 2500, 7, 1.2) for b in pants("breath_fast", 1.55, 300)]
    return round_and_round(r, 6.4, .3, (lambda s: breathing(r, s, q, (.02, .12), .3)[:n_of(s)], 1), (lambda s: scatter(r, s, [np.pad(tick(r), (0, n_of(.05))) for _ in range(8)], .9, (.9, 1.1), 3), .3))


# ---- La Lechuza: a barn owl the size of a woman. No tone, only an edge; and a whistle that is almost a baby

def shriek(r, speed, sing=1.3):
    """An owl's scream has hardly any note in it: a real scream with its overtones rubbed into bands of noise, a little of the note left over, and nothing at all underneath."""
    x = one_of(r, ("shoat_long1", 2.22, 3.02, speed), ("shoat_long1", 3.26, 4.12, speed), ("shoat_long2", .02, 1.1, speed), ("shoat_long2", 1.42, 2.4, speed), lo=600); y = x * band(white(len(x) / SR + .001, r)[:len(x)], 90, 700, 2); return bell(high(y / np.std(y) + sing * x / np.std(x), 1300, 4), 3200, 5, 1)
def whistle(r, name, start, stop, up=2.0, fall=0.0):
    """The tune of a real baby crying, whistled. A little of the baby is still in it."""
    b = np.ascontiguousarray(high(load(fetch.path(name)), 200, 3)[n_of(start):n_of(stop)]); f, t = pyworld.harvest(b, SR, 250, 900, 5.0); on = np.flatnonzero(f > 0); f = np.interp(np.arange(len(f)), on, f[on]); f = signal.savgol_filter(f, 21, 2); n = len(b); f = np.interp(np.arange(n), np.arange(len(f)) * n_of(.005), f) * up * 2 ** (-fall * np.linspace(0, 1, n) ** 2)
    e = np.sqrt(np.convolve(b ** 2, np.ones(1440) / 1440, "same")); e = (e / e.max()) ** .6; w = white(n / SR + .001, r)[:n]; tone = np.sin(2 * np.pi * np.cumsum(f) / SR); air = sweep(w, f, 14); child = remake(b, r, None, up, .52, 0, .1, 0, None, .02, False, 250, 900)[:n]; m = min(n, len(child)); return ends((tone[:m] + .5 * air[:m] / np.std(air)) * e[:m] + .5 * child[:m], .02, .08)
def wings(r, seconds, points): return shaped(high(sweep(tilted(seconds, r, 3), 420 + 380 * slow(seconds, r, 6), .9), 220, 2), *points)
def bill(r, *when): return join(*((edges(tape(r, "wood_knocks", .47, .56, 1.75, 700), .0003, .03), t, g) for t, g in when))
def rip(r):
    x = np.zeros(n_of(.16))
    for k in range(3): place(x, edges(sweep(white(.085, r), np.linspace(2300, 6200, n_of(.085)) * r.uniform(.9, 1.1), 1.8), .002, .05), .011 * k, r.uniform(.7, 1))
    return x

def grunt_lechuza(r): return join((bill(r, (0, .9), (r.uniform(.06, .09), 1)), 0, 1), (ends(shriek(r, 1.25, 1.6)[n_of(.1):n_of(.42)], .02, .14), .07, .8))
def effort_lechuza(r): return join((ends(shriek(r, r.uniform(1.12, 1.3), 1.6)[n_of(.06):n_of(.44)], .012, .14), 0, 1), (wings(r, .36, ((0, 0), (.3, 1), (1, 0))), 0, .15))
def hurt_lechuza(r): return join((ends(shriek(r, r.uniform(1.35, 1.6), 1.8)[n_of(.05):n_of(.5)], .003, .16), 0, 1), (tape(r, "shoat5", 1.08, 1.44, 1.9, 700), 0, .4), (wings(r, .75, ((0, 0), (.1, 1), (.3, .3), (.45, 1), (.6, .2), (.8, .7), (1, 0))), .06, .16))
def taunt_lechuza(r): a, b = ((("baby1", 1.47, 2.25), ("baby1", 2.46, 3.6)), (("baby2", .1, .9), ("baby2", 2.06, 3.3)), (("baby2", 1.13, 1.85), ("baby1", 2.46, 3.5)))[int(r.integers(3))]; return join((whistle(r, *a), 0, .9), (whistle(r, *b, fall=.18), a[2] - a[1] + .16, 1))
def win_lechuza(r): return join((wings(r, 1.3, ((0, 0), (.12, 1), (.3, .2), (.45, 1), (.62, .2), (.78, 1), (1, 0))), 0, .4), (shriek(r, .95), .35, 1), (shriek(r, 1.12), 1.3, .9), (whistle(r, "baby1", 2.46, 3.7, 2.0, .5), 2.35, .5))
def sig_lechuza(r):
    """She whistles, and then there is nothing. That is the part to be afraid of."""
    a, b = 34 / 60, 40 / 60; return join((ends(whistle(r, "baby1", 1.5, 1.72, 2.2, .8), .01, .05), 0, .5), (wings(r, .45, ((0, 0), (.6, .5), (.9, 1), (1, .2))), a - .4, .22), (shriek(r, 1.35), a - .07, 1), (rip(r), a, .8), (rip(r), b, .9), (wings(r, .5, ((0, 0), (.15, 1), (.5, .3), (.7, .7), (1, 0))), b + .1, .35))
def breath_lechuza(r):
    def snore(s):
        """Young barn owls do this all night: a slow rasp in, and hardly anything out."""
        x = np.zeros(n_of(s)); t = .1
        while t < s: a = shaped(bell(high(breath(r, .5, 1.5, 2600, 9), 900, 3), 2600, 6, 1), (0, 0), (.3, .7), (.75, 1), (1, 0)); a = a * (.75 + .25 * np.sin(2 * np.pi * 27 * clock(len(a) / SR + .01)[:len(a)])); place(x, a / np.std(a), t, r.uniform(.8, 1.1)); b = shaped(high(breath(r, .8, .6, 1500, 9), 600, 2), (0, 0), (.3, 1), (1, 0)); place(x, b / np.std(b), t + 1.15, .4); t += 2.0
        return x
    return round_and_round(r, 6.0, .3, (snore, 1), (lambda s: wings(r, s, ((0, 1), (1, 1))) * slow(s, r, 1.5, 0, 1) ** 3, .2))


# ---- Jackalope: a foot like a hammer, teeth, and the scream everybody who grew up on a ranch remembers

def foot(r, speed=.9): return layers(.5, (tape(r, "stamp", .462, .95, speed, 40), 0, 1), (drop(.2, 120, 58, .02, .09), .001, .6), (gravel(.3, r, np.interp(clock(.3), (0, .03, .3), (260, 90, 2)), .9), .004, .2))
def feet(r, *when): return join(*((foot(r, r.uniform(.85, 1.0)), t, g) for t, g in when))
def chatter(r, seconds, rate=17):
    x = np.zeros(n_of(seconds + .1)); t = 0.0
    while t < seconds: place(x, edges(tape(r, "wood_knocks", .47, .55, 2.6, 1200, .1), .0003, .02), t, r.uniform(.5, 1)); t += r.uniform(.85, 1.15) / rate
    return x
def honk(r, speed): return join((nose(ends(one_of(r, ("hog_low1", 0, .42, 1.6 * speed), ("hog_low1", .02, .4, 1.8 * speed), ("hog_low3", 1.15, 1.6, 1.45 * speed), lo=200), .008, .06), .5), 0, 1), (breath(r, 1.3 * speed, .18, 1700, .06), 0, .4))        # through the nose, like a buck in November
def squeal(r, speed):
    """What a hare does once in its life. Real babies, played at the size of a hare, with a rasp in it."""
    x = one_of(r, ("baby1", 2.48, 3.1, 1.95 * speed), ("baby2", 2.1, 2.85, 1.95 * speed), ("baby1", 1.5, 2.2, 1.95 * speed), ("shoat4", .02, .8, 1.7 * speed), lo=500); n = len(x); return x * np.interp(np.linspace(0, 1, n), (0, 1), (1, .8)) * (1 + .7 * low(white(n / SR + .001, r)[:n], 260, 2) / .1)
def scream(r, times, every, speed):
    """The same cry again and again, a little higher and a little worse each time."""
    return join(*((ends(squeal(r, speed * (1 + .05 * k))[:n_of(.9 * every)], .01, .07), k * every, .7 + .3 * k / max(times - 1, 1)) for k in range(times)))

def grunt_jack(r): return join((honk(r, r.uniform(1.0, 1.2)), 0, 1), (chatter(r, .12, 22), .16, .3))
def effort_jack(r): return join((honk(r, r.uniform(1.15, 1.35)), 0, 1), (ends(squeal(r, 1.25)[:n_of(.22)], .02, .08), .04, .5))
def hurt_jack(r): return join((scream(r, int(r.integers(1, 3)), r.uniform(.22, .28), r.uniform(1.0, 1.15)), 0, 1), (honk(r, 1.1), 0, .2))
def sing(r, line=((494, .16), (587, .3), (659, .26), (587, .1), (494, .42))):
    """They say he sings the cowboys' songs back at them across the fire. Here it is the top line of versus_music.py, through a nose the size of a thimble."""
    parts = []; t = 0.0
    for hz, s in line: parts.append((nose(remake(voice("billy", r, ("uh", "huh"), .3, (1, 1), .2), r, s + .04, (hz * .97, hz, hz, hz * .99), .66, .5, .5, 1, ((0, .2), (.12, 1), (.7, .8), (1, 0)), .01, True), .8), t, .7 + .3 * (s > .2))); t += s
    return join(*parts)
def taunt_jack(r):
    """His foot first, always. Then teeth, or a snort, or the song."""
    k = int(r.integers(3)); beat = (((0, 1), (.14, .8), (.28, .8), (.56, 1), (.7, .8)), ((0, 1), (.3, .8), (.42, .8), (.54, 1)), ((0, .7), (.1, .7), (.2, .8), (.3, 1), (.62, 1)))[k]; t = beat[-1][0] + .24
    if k == 0: return join((feet(r, *beat), 0, 1), (chatter(r, .5), t, .5), (honk(r, .9), t + .62, .9), (honk(r, 1.0), t + .83, .9), (breath(r, .8, .5, 2400, .3), t + 1.05, .5))
    if k == 1: return join((feet(r, *beat), 0, 1), (sing(r), t, .8), (honk(r, 1.1), t + 1.36, .6))
    return join((feet(r, *beat), 0, 1), (honk(r, 1.05), t, .8), (honk(r, .95), t + .2, .9), (chatter(r, .7, 13), t + .5, .6))
def win_jack(r):
    roll = ((1, .55, .6, .85, .55, .95, .55, .6), (1, .5, .5, .9, .5, .5, .95, .5))[int(r.integers(2))]; e = r.uniform(.115, .135); t = 12 * e + .16; n = int(r.integers(2, 4)); u = t + .3 * n + .12
    return join((high(feet(r, *((k * e * r.uniform(.98, 1.02), roll[k % 8]) for k in range(13))), 60, 2), 0, .8), (scream(r, n, .3, r.uniform(.9, 1.05)), t, 1.1), (feet(r, (0, 1), (.14, 1)), u, .9), (chatter(r, .4), u + .25, .35))
def sig_jack(r):
    """Thump, thump: he told you. Then both barrels."""
    t = 28 / 60; return join((feet(r, (0, .8), (.13, 1)), .04, .8), (ends(squeal(r, 1.1)[:n_of(.3)], .02, .1), t - .16, .7), (wings(r, .26, ((0, 0), (.8, 1), (1, 0))), t - .24, .5), (feet(r, (0, 1), (.045, 1)), t, 1.3), (gravel(.8, r, np.interp(clock(.8), (0, .05, .8), (420, 200, 3)), 1.2), t + .02, .3))
def breath_jack(r):
    q = [bell(high(b, 350, 2), 1500, 6, 1.1) for b in pants("breath_fast", 1.35, 250)]
    return round_and_round(r, 6.4, .3, (lambda s: breathing(r, s, q, (.02, .1), .3)[:n_of(s)], 1), (lambda s: high(slivers([high(load(fetch.path("chest_wind")), 600, 3)], s, r, (np.sin(2 * np.pi * 4.2 * clock(s)) > .2) * slow(s, r, 1.2, 0, 1), 1.6, (.03, .06)), 900, 2), .25))


PICKS = dict(       # Of many tries each, the ones that sound right and least like each other
    grunt_thicket=(6, 11, 7, 3), effort_thicket=(2, 0, 7, 10), hurt_thicket=(2, 1, 12, 10, 8), taunt_thicket=(2, 7, 5), win_thicket=(4, 0), sig_thicket=(3,),
    grunt_sabine=(1, 5, 0, 10), effort_sabine=(9, 1, 8, 10), hurt_sabine=(7, 10, 5, 11, 2), taunt_sabine=(7, 0, 3), win_sabine=(3, 5), sig_sabine=(4,),
    grunt_chupa=(1, 3, 11, 10), effort_chupa=(6, 8, 5, 0), hurt_chupa=(2, 11, 13, 12, 8), taunt_chupa=(5, 7, 3), win_chupa=(2, 3), sig_chupa=(2,),
    grunt_lechuza=(11, 6, 9, 3), effort_lechuza=(4, 6, 3, 2), hurt_lechuza=(13, 0, 8, 12, 10), taunt_lechuza=(0, 2, 3), win_lechuza=(2, 0), sig_lechuza=(4,),
    grunt_jack=(0, 9, 10, 6), effort_jack=(4, 3, 7, 2), hurt_jack=(6, 1, 9, 5, 13), taunt_jack=(0, 7, 3), win_jack=(3, 5), sig_jack=(4,),
)

TABLE = {**rows(globals(), "thicket", 38, -19, -20, -18, -18, -16.5, -17), **rows(globals(), "sabine", 28, -19, -20, -18, -17, -16, -17), **rows(globals(), "chupa", 120, -20.5, -21, -19, -19, -17.5, -17.5),
         **rows(globals(), "lechuza", 60, -20.5, -21, -19, -19.5, -17.5, -18), **rows(globals(), "jack", 40, -20, -21, -18.5, -19, -17, -17)}

if __name__ == "__main__": build(TABLE, sys.argv[1:])
