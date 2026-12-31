"""The creatures of Versus that have a throat. None of them comes out of a box: every sound is a real animal, slowed, layered and shaped to the size of its owner.      python versus_beasts.py [name ...]"""
import sys
import versus_clips
from body import breathing
from fight import layers, wet
from pieces import footfalls, gravel, slap, slivers
from versus_voices import *


# ---- Big Thicket: a lung the size of a barrel, with half the forest hanging off it

def brush(r, seconds, much=1.0):
    """Moss, leaves and twigs on somebody that size when he moves."""
    a = [high(load(fetch.path(n)), 900, 3) for n in ("leaves1", "leaves2")]; a = [x / np.std(x) for x in a]; return high(slivers(a, seconds, r, slow(seconds, r, 7, .15, 1) * much, .8, (.05, .14)), 700, 2) + .9 * much * scatter(r, seconds, [edges(tape(r, f"crack{k}", 0, .16, 1, 300, 0), .001, .06) for k in (1, 2, 3)], 7, (.8, 1.5), 1.6)
HOGS = (("hog_deep", 1.86, 2.3, .66), ("hog_snort", .24, .47, .5), ("hog_snort", .74, .97, .5), ("hog_snort", 3.47, 3.72, .5), ("hog_low4", .76, 1.05, .6))
def hoot(r, seconds, line):
    """The wild man's own word: one round note out of a very big chest."""
    x = jug(r, seconds, line, ((0, 0), (.1, .7), (.45, 1), (.75, .7), (1, 0))); g = tape(r, "hog_deep", 1.86, 2.3, .44 / seconds * .98); m = min(len(x), len(g)); return drive(chest(join((x, 0, 1), (shaped(g[:m], (0, .3), (.4, 1), (1, .2)), 0, .55)), line[1], 5), 1.5)
def grunt_thicket(r): return join((drive(chest(one_of(r, *HOGS)[:n_of(.55)], 92, 7), 1.6), 0, 1), (brush(r, .35), .02, .16))
def effort_thicket(r): return join((hoot(r, r.uniform(.42, .55), (82, 124, 92)), .02, 1), (chest(tape(r, "hog_snort", 2.78, 2.96, .62), 110, 5), 0, .5), (brush(r, .5), 0, .22))
def hurt_thicket(r): return join((drive(chest(one_of(r, ("hog_low1", .25, .85, .56), ("hog_low2", 2.02, 2.5, .56), ("hog_low3", .12, .62, .56), ("hog_deep", .62, 1.12, .55)), 84, 6), 1.7), 0, 1), (tape(r, "snap_wood2", 0, .5, .8, 120), 0, .4), (brush(r, .8), .02, .3))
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
    w = high(load(fetch.path("chest_wind")), 70, 3); out_, in_ = (respeed(edges(w[n_of(a):n_of(b)], .12, .3), .84) for a, b in ((.0, 2.3), (2.42, 4.6)))
    def lungs_(s):
        x = np.zeros(n_of(s)); t = 0.0
        while t < s: place(x, in_ / np.std(in_), t, .75 * r.uniform(.85, 1.1)); place(x, out_ / np.std(out_), t + 1.9, 1.15 * r.uniform(.85, 1.1)); t += 4.85
        return drive(chest(x, 84, 9) / 9, 1.4)
    return round_and_round(r, 9.7, .3, (lungs_, 1), (lambda s: brush(r, s) * (.25 + .75 * (.5 - .5 * np.cos(2 * np.pi * clock(s) / 4.85))), .14))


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
def grunt_sabine(r): return join((bellow(r, r.uniform(.36, .46), .46, (30, 26)), 0, 1), (gargle(r, .3, 9), .04, .2))
def effort_sabine(r): return join((hiss(r, .42, ((0, 0), (.05, 1), (.35, .5), (1, 0))), 0, .8), (bellow(r, .4, .5, (34, 28)), .03, 1), (hooks(r, .35, 14), .03, .12))
def hurt_sabine(r): return join((hiss(r, .7, ((0, 0), (.02, 1), (.2, .6), (1, 0)), 900, 6500), 0, .8), (bellow(r, r.uniform(.6, .75), .55, (40, 24)), .02, 1), (gargle(r, .6, 14), .06, .3), (hooks(r, .5, 18), .0, .14))
def taunt_sabine(r): return join((bellow(r, r.uniform(1.5, 1.8), .38), 0, 1), (gargle(r, 1.6, 8), .1, .22), (hooks(r, 1.2, 4), .3, .08))
def win_sabine(r): return join((bellow(r, .95, .42), 0, .85), (bellow(r, 1.7, .36, (17, 24, 18)), 1.0, 1.1), (gargle(r, 2.6, 7), .1, .22), (hooks(r, 2.4, 3), .2, .07), (jaws(r), 2.62, .9))
def sig_sabine(r):
    """The tail: it drags, it digs in, and then there is a lot of it in the air."""
    t = 38 / 60; f = [high(g, 160, 2) for g in footfalls()]; push = np.interp(clock(t), (0, .18, .42, .55, t), (.05, .4, 1, .7, .2)); drag = slivers(f, t, r, push, np.interp(clock(t), (0, t), (.5, .95)), (.05, .1)); wind = np.interp(clock(.5), (0, .2, .27, .36, .5), (0, .7, 1, .3, 0)) * sweep(tilted(.5, r, 3), np.interp(clock(.5), (0, .27, .5), (120, 620, 150)), 1.3)
    return join((drag, 0, .7), (hiss(r, t + .1, ((0, .05), (.6, .35), (.88, 1), (1, .1)), 600, 4200), 0, .4), (wind, t - .27, 1), (bellow(r, .6, .5, (36, 26)), t - .12, 1.1), (gravel(.9, r, np.interp(clock(.9), (0, .05, .9), (700, 380, 5)), 1.3), t - .01, .6), (hooks(r, 1.0, 22), t - .3, .16))
def breath_sabine(r):
    w = high(load(fetch.path("chest_wind")), 200, 3); out_ = respeed(edges(w[n_of(.02):n_of(1.5)], .05, .5), .9); in_ = respeed(edges(w[n_of(2.42):n_of(3.8)], .2, .4), 1.0)
    def nostrils(s):
        x = np.zeros(n_of(s)); t = 0.0
        while t < s: place(x, bell(out_ / np.std(out_), 1500, 5, .8), t, r.uniform(.9, 1.15)); place(x, in_ / np.std(in_), t + 2.1, .45); t += 4.6
        return x
    def belly(s): return throb(low(np.resize(tape(r, "bull2", .3, 1.4, .3), n_of(s)), 420, 2), r, 21, .8) * (.2 + .8 * np.maximum(0, np.sin(2 * np.pi * (clock(s) + .5) / 4.6)) ** 2)
    return round_and_round(r, 9.2, .3, (nostrils, 1), (belly, .55), (lambda s: gargle(r, s, 1.2), .2), (lambda s: hooks(r, s, .8), .07))


# ---- Chupacabra: dry ticks in the dark, a hiss, and a coyote that isn't one

def tick(r):
    """Bone on bone, small and close. Always one or two, never a rattle."""
    g = spots("ticking", 1500, .02, 6, 40); x = np.pad(respeed(g[int(r.integers(len(g)))], r.uniform(1.0, 1.5)), (0, n_of(.03))); return edges(bell(bell(high(x, 1100, 2), r.uniform(2900, 3500), 11, 5), 5600, 6, 4), .0003, .02)
def ticks(r, *when): return join(*((tick(r), t, g) for t, g in when))
def snarl(r, speed=1.0): return one_of(r, ("hog_boar", .02, .5, 1.9 * speed), ("dog4", 3.55, 4.05, 1.45 * speed), ("dog4", 4.35, 4.7, 1.35 * speed), lo=200)
def yip(r, speed): return one_of(r, *((n, a, b, speed) for n, a, b in (("dog2", .78, .98), ("dog2", 1.15, 1.33), ("dog2", .5, .73), ("dog2", 2.99, 3.16), ("dog3", .69, .9))), lo=300)
def bay(r, seconds, line, rough=.35):
    """His howl. It starts like any coyote's and then goes where no coyote goes."""
    x = high(load(fetch.path("dog3")), 250, 3)[n_of(1.13):n_of(1.47)]; return remake(x, r, seconds, line, .78, rough, .12, 1.0, ((0, 0), (.07, 1), (.7, .9), (1, 0)), .03, True, 150, 1500)
def spit(r, seconds): return hiss(r, seconds, ((0, 0), (.04, 1), (.3, .7), (1, 0)), 1900, 9000)

def grunt_chupa(r): return join((snarl(r)[:n_of(.32)], 0, 1), (spit(r, .22), .02, .5), (tick(r), .27, .5))
def effort_chupa(r): return join((spit(r, .2), 0, .7), (tape(r, "yowl3", .15, .42, r.uniform(1.45, 1.7), 300), .015, 1))
def hurt_chupa(r): return join((yip(r, r.uniform(1.5, 1.75)), 0, 1), (bay(r, r.uniform(.28, .4), (1350, 1500, 980, 760), .6), .03, .8), (spit(r, .3), .1, .35))
def taunt_chupa(r): return join((ticks(r, (0, .8), (.062, 1), (.36, .7), (.41, .8), (.7, 1)), 0, .5), (yip(r, 1.7), .86, .8), (yip(r, 1.85), 1.04, .8), (bay(r, .95, (640, 1080, 1120, 1090, 1100, 1560)), 1.24, 1), (bay(r, .8, (700, 1010, 1040, 1020, 930)), 1.36, .45))
def win_chupa(r): return join((bay(r, 1.1, (560, 940, 990, 970, 1310)), 0, .9), (yip(r, 1.7), .85, .7), (yip(r, 1.9), 1.0, .7), (yip(r, 1.8), 1.13, .7), (bay(r, 1.35, (700, 1240, 1290, 1180, 1260, 1840)), 1.2, 1), (bay(r, 1.1, (520, 900, 880, 850, 640)), 1.45, .6), (ticks(r, (0, 1), (.06, .8), (.4, .6)), 2.7, .4))
def sig_chupa(r):
    """Two ticks, and then he isn't there any more. You hear him again when it is too late."""
    t = 34 / 60; return join((ticks(r, (0, .8), (.06, 1), (.15, .9)), .01, .55), (hiss(r, .3, ((0, 0), (.8, 1), (1, .3)), 500, 5200), t - .27, .3), (tape(r, "yowl3", .15, .54, 1.2, 300), t - .13, 1), (bay(r, .5, (900, 1700, 1500, 1100), .8), t - .1, .8), (edges(tape(r, "wood_knocks", .47, .6, 1.5, 300), .0004, .05), t, .9), (slap(r, 1.0), t, .6), (ticks(r, (0, .7), (.055, .8)), t + .55, .35))
def breath_chupa(r):
    q = [bell(high(b, 500, 2), 2500, 7, 1.2) for b in pants("breath_fast", 1.55, 300)]
    return round_and_round(r, 8.0, .3, (lambda s: breathing(r, s, q, (.02, .12), .3)[:n_of(s)], 1), (lambda s: scatter(r, s, [np.pad(tick(r), (0, n_of(.05))) for _ in range(8)], .9, (.9, 1.1), 3), .3))


# ---- La Lechuza: a barn owl the size of a woman. No tone, only an edge; and a whistle that is almost a baby

def smear(x, r, wide=600):
    """An owl's scream has no notes in it: every overtone rubbed out into a band of noise."""
    y = x * low(white(len(x) / SR + .001, r)[:len(x)], wide, 2); return y / np.std(y)
def shriek(r, speed, edge=.7):
    x = one_of(r, ("shoat_long1", 2.22, 3.02, speed), ("shoat_long1", 3.26, 4.12, speed), ("shoat_long2", .02, 1.1, speed), ("shoat_long2", 1.42, 2.4, speed), lo=500); n = len(x) / SR; return join((smear(x, r), 0, 1), (x, 0, .45), (hiss(r, n, ((0, 0), (.1, .7), (.7, 1), (1, 0)), 2200, 9000), 0, edge))
def whistle(r, name, start, stop, up=2.0, fall=0.0):
    """The tune of a real baby crying, whistled. A little of the baby is still in it."""
    b = np.ascontiguousarray(high(load(fetch.path(name)), 200, 3)[n_of(start):n_of(stop)]); f, t = pyworld.harvest(b, SR, 250, 900, 5.0); on = np.flatnonzero(f > 0); f = np.interp(np.arange(len(f)), on, f[on]); f = signal.savgol_filter(f, 21, 2); n = len(b); f = np.interp(np.arange(n), np.arange(len(f)) * n_of(.005), f) * up * 2 ** (-fall * np.linspace(0, 1, n) ** 2)
    e = np.sqrt(np.convolve(b ** 2, np.ones(1440) / 1440, "same")); e = (e / e.max()) ** .6; w = white(n / SR + .001, r)[:n]; tone = np.sin(2 * np.pi * np.cumsum(f) / SR); air = sweep(w, f, 14); child = remake(b, r, None, up, .52, 0, .1, 0, None, .02, False, 250, 900)[:n]; m = min(n, len(child)); return ends((tone[:m] + .5 * air[:m] / np.std(air)) * e[:m] + .5 * child[:m], .02, .08)
def wings(r, seconds, points): return shaped(sweep(tilted(seconds, r, 4), 260 + 260 * slow(seconds, r, 5), .8), *points)
def bill(r, *when): return join(*((edges(tape(r, "wood_knocks", .47, .56, 1.75, 700), .0003, .03), t, g) for t, g in when))
def rip(r):
    x = np.zeros(n_of(.16))
    for k in range(3): place(x, edges(sweep(white(.085, r), np.linspace(2300, 6200, n_of(.085)) * r.uniform(.9, 1.1), 1.8), .002, .05), .011 * k, r.uniform(.7, 1))
    return x

def grunt_lechuza(r): return join((bill(r, (0, .9), (r.uniform(.06, .09), 1)), 0, 1), (shriek(r, 1.5)[-n_of(.26):], .06, .7))
def effort_lechuza(r): x = shriek(r, r.uniform(1.35, 1.6)); return join((ends(x[-n_of(.36):], .02, .06), 0, 1), (wings(r, .34, ((0, 0), (.3, 1), (1, 0))), 0, .45))
def hurt_lechuza(r): return join((ends(shriek(r, r.uniform(1.5, 1.8), .4)[-n_of(.45):], .004, .08), 0, 1), (tape(r, "shoat5", 1.08, 1.44, 1.5, 500), 0, .55), (wings(r, .7, ((0, 0), (.1, 1), (.3, .4), (.45, 1), (.65, .3), (.8, .7), (1, 0))), .05, .4))
def taunt_lechuza(r): a, b = ((("baby1", 1.47, 2.25), ("baby1", 2.46, 3.6)), (("baby2", .1, .9), ("baby2", 2.06, 3.3)), (("baby2", 1.13, 1.85), ("baby1", 2.46, 3.5)))[int(r.integers(3))]; return join((whistle(r, *a), 0, .9), (whistle(r, *b, fall=.18), b[1] * 0 + a[2] - a[1] + .16, 1))
def win_lechuza(r): return join((wings(r, 1.3, ((0, 0), (.12, 1), (.3, .2), (.45, 1), (.62, .2), (.78, 1), (1, 0))), 0, .4), (shriek(r, .95), .35, 1), (shriek(r, 1.12), 1.3, .9), (whistle(r, "baby1", 2.46, 3.7, 2.0, .5), 2.35, .5))
def sig_lechuza(r):
    """She whistles, and then there is nothing. That is the part to be afraid of."""
    a, b = 34 / 60, 40 / 60; return join((ends(whistle(r, "baby1", 1.5, 1.72, 2.2, .8), .01, .05), 0, .5), (wings(r, .45, ((0, 0), (.6, .5), (.9, 1), (1, .2))), a - .4, .22), (shriek(r, 1.35), a - .07, 1), (rip(r), a, .8), (rip(r), b, .9), (wings(r, .5, ((0, 0), (.15, 1), (.5, .3), (.7, .7), (1, 0))), b + .1, .35))
def breath_lechuza(r):
    def snore(s):
        x = np.zeros(n_of(s)); t = .1
        while t < s: place(x, hiss(r, 1.0, ((0, 0), (.35, .6), (.8, 1), (1, 0)), 1700, 6500) * (1 + .35 * np.sin(2 * np.pi * 31 * clock(1.0))), t, r.uniform(.8, 1.1)); place(x, hiss(r, .7, ((0, 0), (.3, 1), (1, 0)), 900, 3000), t + 1.12, .35); t += 2.0
        return x
    return round_and_round(r, 8.0, .3, (snore, 1), (lambda s: wings(r, s, ((0, 1), (1, 1))) * slow(s, r, 1.5, 0, 1) ** 3, .35))


# ---- Jackalope: a foot like a hammer, teeth, and the scream everybody who grew up on a ranch remembers

def foot(r, speed=.9): return layers(.5, (tape(r, "stamp", .462, .95, speed, 40), 0, 1), (drop(.2, 120, 58, .02, .09), .001, .6), (gravel(.3, r, np.interp(clock(.3), (0, .03, .3), (260, 90, 2)), .9), .004, .2))
def feet(r, *when): return join(*((foot(r, r.uniform(.85, 1.0)), t, g) for t, g in when))
def chatter(r, seconds, rate=17):
    x = np.zeros(n_of(seconds + .1)); t = 0.0
    while t < seconds: place(x, edges(tape(r, "wood_knocks", .47, .55, 2.6, 1200, .1), .0003, .02), t, r.uniform(.5, 1)); t += r.uniform(.85, 1.15) / rate
    return x
def honk(r, speed): return nose(one_of(r, ("hog_snort", .24, .47, speed), ("hog_snort", .74, .97, speed), ("hog_snort", 3.47, 3.72, speed), ("hog_snort", 4.5, 4.74, speed), lo=180), .7)
def squeal(r, speed): return one_of(r, ("shoat5", 1.07, 1.46, speed), ("shoat5", 3.77, 4.5, speed), ("shoat4", .02, .8, speed), ("shoat1", 3.3, 3.75, speed), lo=350)

def grunt_jack(r): return join((honk(r, r.uniform(1.3, 1.5)), 0, 1), (chatter(r, .12, 22), .14, .3))
def effort_jack(r): return join((honk(r, r.uniform(1.55, 1.75)), 0, 1), (ends(squeal(r, 1.6)[:n_of(.2)], .01, .08), .05, .5))
def hurt_jack(r): return join((ends(squeal(r, r.uniform(1.1, 1.35))[:n_of(r.uniform(.4, .6))], .004, .12), 0, 1), (honk(r, 1.4), 0, .4))
def taunt_jack(r): return join((feet(r, (0, 1), (.14, .8), (.28, .8), (.56, 1), (.7, .8)), 0, 1), (chatter(r, .55), .95, .55), (honk(r, 1.2), 1.62, .8), (honk(r, 1.35), 1.86, .8))
def win_jack(r): return join((feet(r, *((k * .125, (1, .55, .6, .85, .55, .95, .55, .6)[k % 8]) for k in range(13))), 0, 1), (squeal(r, .95), 1.66, .85), (feet(r, (0, 1), (.14, 1)), 2.6, 1), (chatter(r, .4), 2.85, .35))
def sig_jack(r):
    """Thump, thump: he told you. Then both barrels."""
    t = 28 / 60; return join((feet(r, (0, .8), (.13, 1)), .04, .8), (ends(squeal(r, 1.5)[:n_of(.3)], .02, .1), t - .16, .7), (wings(r, .26, ((0, 0), (.8, 1), (1, 0))), t - .24, .5), (feet(r, (0, 1), (.045, 1)), t, 1.3), (gravel(.8, r, np.interp(clock(.8), (0, .05, .8), (420, 200, 3)), 1.2), t + .02, .3))
def breath_jack(r):
    q = [bell(high(b, 350, 2), 1500, 6, 1.1) for b in pants("breath_fast", 1.35, 250)]
    return round_and_round(r, 8.0, .3, (lambda s: breathing(r, s, q, (.02, .1), .3)[:n_of(s)], 1), (lambda s: high(slivers([high(load(fetch.path("chest_wind")), 600, 3)], s, r, (np.sin(2 * np.pi * 4.2 * clock(s)) > .2) * slow(s, r, 1.2, 0, 1), 1.6, (.03, .06)), 900, 2), .25))


TABLE = {**rows(globals(), "thicket", 38, -19, -20, -18, -18, -16.5, -17), **rows(globals(), "sabine", 28, -19, -20, -18, -17, -16, -17), **rows(globals(), "chupa", 120, -20.5, -21, -19, -19, -17.5, -17.5),
         **rows(globals(), "lechuza", 60, -20.5, -21, -19, -19.5, -17.5, -18), **rows(globals(), "jack", 40, -20, -21, -18.5, -19, -17, -17)}

if __name__ == "__main__": build(TABLE, sys.argv[1:])
