"""The three of Versus that never had a throat: a fire, a machine and some lights. Real fires, real engines, real wires.      python versus_things.py [name ...]"""
import sys
import versus_clips
from fight import layers
from pieces import gravel
from versus_voices import *


# ---- Tizon: no throat, a flue. Wood that burned for eighty years, a furnace pulling air, a rig chain

def sparks(r, seconds, rate): return high(scatter(r, seconds, spots("embers2", 1500, .02, 6, 40) + spots("embers1", 2500, .02, 6, 20), rate, (.7, 1.3), 1.3), 900)
def splits(r, seconds, rate): return scatter(r, seconds, [edges(tape(r, f"crack{k}", 0, .2, 1, 60, 0), .001, .08) for k in (1, 2, 3, 4)], rate, (.55, .9), 2)
def beam(r, speed, which=None):
    """A log the size of a man shifting its weight."""
    return low(tape(r, *(("timber1", .33, .62), ("timber1", 2.0, 2.5), ("timber1", 3.6, 4.15), ("groan", 2.2, 3.05), ("groan", .9, 1.7))[int(r.integers(5)) if which is None else which], speed, 60), 5200, 1)
def flare(r, name, speed): return high(tape(r, name, 0, 3, speed, 34), 110, 2)
def stove(r, seconds, wind):
    """The fire itself: wind = how much air it gets over the time, 0 to 1. More air, brighter and louder."""
    n = n_of(seconds); u = wind(np.linspace(0, 1, n)) if callable(wind) else np.interp(np.linspace(0, 1, n), [p[0] for p in wind], [p[1] for p in wind]); x = np.resize(high(load(fetch.path("furnace"))[n_of(r.uniform(0, 30)):], 40, 2), n); return (sweep(x, 90 + 230 * u ** 1.6, 1.5) + .45 * sweep(x, 350 + 800 * u ** 1.6, 2)) * (.25 + .75 * u ** 1.3)
def draw(r, seconds):
    """Air going in under the grate, faster and faster."""
    x = high(np.resize(high(load(fetch.path("furnace")), 40, 2), n_of(seconds)), 40, 2); u = np.linspace(0, 1, len(x)); y = sweep(x, 110 + 420 * u ** 2.2, 1.6) + .5 * sweep(x, 420 + 1500 * u ** 2.2, 2.2); return y / np.std(y) * u ** 1.6

def whumpf(r, speed, seconds):
    """Gas catching: there all at once, gone nearly as fast."""
    n = n_of(seconds); x = join((tape(r, "flames6", 0, .7, speed, 60), 0, 1), (tape(r, "flames2", .06, .8, .8 * speed, 60), .004, .8), (low(tape(r, "torch", .02, .5, .7 * speed, 60), 900, 1), 0, .7)); return shaped(np.pad(x, (0, max(0, n - len(x))))[:n], (0, .4), (.04, 1), (.35, .6), (1, 0))
def grunt_tizon(r): return join((whumpf(r, r.uniform(.72, .85), .42), 0, 1), (drop(.3, 96, 52, .05, .2, .01), 0, .5), (splits(r, .3, 12), .02, .4), (sparks(r, .6, ((0, 150), (.6, 20))), .03, .4))
def effort_tizon(r): return join((ends(draw(r, .16)), 0, .35), (whumpf(r, r.uniform(.85, 1.0), .5), .1, 1), (splits(r, .35, 14), .12, .45), (sparks(r, .5, ((0, 160), (.5, 20))), .12, .35))
def hurt_tizon(r): return ends(join((tape(r, "snap_wood1", .03, .56, r.uniform(.62, .78)), 0, 1), (ends(beam(r, r.uniform(.42, .5))[:n_of(.9)], .01, .4), .02, .7), (whumpf(r, .8, .5), .03, .55), (sparks(r, .9, ((0, 160), (.3, 60), (.9, 10))), .02, .35)), .001, .25)
def chain(r, *when):
    """Rig chain, links as thick as a wrist."""
    return join(*((low(tape(r, f"chain{int(r.integers(1, 4))}", 0, .45, r.uniform(.42, .5), 90, .02), 3800, 1), t, g) for t, g in when))
def taunt_tizon(r):
    """The chain first. Then the fire gets some air."""
    return join((chain(r, (0, 1), (.3, .7)), 0, .55), (ends(stove(r, 1.9, ((0, 0), (.3, .5), (.45, 1), (.7, .8), (1, 0))), .03, .6), .15, 1), (flare(r, "flames1", r.uniform(.7, .8)), .72, .45), (splits(r, 1.2, 9), .6, .5), (ends(beam(r, .42, int(r.integers(1, 5)))[:n_of(1.1)], .02, .4), .8, .45), (sparks(r, 1.2, ((0, 90), (.6, 60), (1.2, 10))), .7, .35))
def win_tizon(r): return join((ends(stove(r, 2.9, ((0, 0), (.16, .3), (.24, 1), (.6, .9), (1, 0))), .03, .9), 0, 1), (flare(r, "flames3", .85), .55, .6), (flare(r, "flames1", .62), 1.1, .45), (ends(beam(r, .36, 2), .02, .5), .7, .45), (ends(beam(r, .4, 3), .02, .6), 1.15, .4), (splits(r, 1.8, 9), .6, .5), (sparks(r, 2.1, ((0, 130), (.6, 80), (2.1, 8))), .55, .38), (chain(r, (0, .8), (.35, 1)), 1.5, .3))
def sig_tizon(r):
    """Forty frames of air going in. Then both fists, and the ground gives back."""
    t = 40 / 60; return join((ends(draw(r, t - .02), .02, .015), 0, .6), (ends(beam(r, .4, 1)), .1, .35), (tape(r, "eruption", .015, .4, .55, 30), t, 1.1), (drop(.5, 88, 40, .05, .4), t, .9), (flare(r, "flames2", .7), t + .01, 1.1), (flare(r, "flames3", .85), t + .15, .8), (gravel(1.4, r, np.interp(clock(1.4), (0, .1, 1.4), (500, 260, 4)), 1.6, bright=(0, .7)), t + .04, .5), (sparks(r, 1.6, ((0, 220), (.5, 70), (1.6, 6))), t + .02, .3))
def breath_tizon(r):
    return round_and_round(r, 6.4, .5, (lambda s: stove(r, s, lambda u: .5 - .5 * np.cos(2 * np.pi * u * s / 3.2)), 1), (lambda s: splits(r, s, 1.3), .28), (lambda s: sparks(r, s, 14), .3), (lambda s: high(np.resize(load(fetch.path("embers1")), n_of(s)), 700), .16))


# ---- Pumpjack: iron, one lung, steam, and a bearing nobody has greased since the boom

def chug(r, speed=.8): g = spots("one_lung", 45, .13, 4, 18); return low(respeed(g[int(r.integers(len(g)))], speed * r.uniform(.96, 1.04)), 5200, 1)
def engine(r, seconds, rate):
    """One cylinder. rate = beats a second, a number or a line of (second, rate); what is between the beats is the diesel next to it, a long way down."""
    x = np.zeros(n_of(seconds + .2)); t = 0.0; at = rate if np.ndim(rate) else ((0, rate), (1, rate))
    while t < seconds: k = np.interp(t, [p[0] for p in at], [p[1] for p in at]); place(x, chug(r, .62 + .018 * k), t, r.uniform(.8, 1)); t += r.uniform(.94, 1.06) / k
    return x / np.std(x) + .25 * (lambda d: d / np.std(d))(low(np.resize(tape(r, "diesel", 0, 4.5, .8, 60), len(x)), 3000, 1))
def squeak(r, which, start, stop, speed): return tape(r, f"squeal{which}", start, stop, speed, 250)
SQUEAKS = ((1, .85, 1.8), (1, 2.95, 4.1), (2, .5, 1.6), (3, .05, 1.1), (4, 2.25, 3.0), (6, 1.95, 2.85), (7, 3.92, 4.8))
def bearing(r, speed): return squeak(r, *SQUEAKS[int(r.integers(len(SQUEAKS)))], speed)
def steam(r, seconds, points): return hiss(r, seconds, points, 1100, 10000)
def clank(r, speed): return one_of(r, ("girder", .02, .7, speed), ("coupling1", 1.09, 1.4, speed), ("coupling1", 1.48, 1.76, speed), ("coupling1", .42, .66, speed), lo=45)
def bolts(r, speed=1.0): return one_of(r, ("bolts1", .28, 1.0, speed), ("bolts2", .02, .7, speed), lo=250)

def grunt_pumpjack(r): return join((chug(r, .7), 0, 1), (chug(r, .75), r.uniform(.09, .12), .8), (clank(r, .8), .02, .7), (steam(r, .3, ((0, 0), (.1, 1), (1, 0))), .1, .3))
def effort_pumpjack(r): return join((steam(r, .28, ((0, 0), (.06, 1), (1, 0))), 0, .55), (engine(r, .5, ((0, 13), (.5, 24))), .02, 1), (ends(bearing(r, .62)[:n_of(.45)], .05, .1), .06, .3))
def hurt_pumpjack(r): return join((tape(r, "girder", .02, .8, r.uniform(.72, .9), 45), 0, 1), (tape(r, "ringing", .045, .6, r.uniform(.6, .75), 90), 0, .45), (bolts(r), .06, .5), (ends(bearing(r, .8)[:n_of(.4)], .02, .15), .1, .3), (steam(r, .5, ((0, 0), (.05, 1), (1, 0))), .12, .2))
def taunt_pumpjack(r): return join((engine(r, 1.5, ((0, 7), (.45, 19), (.75, 9), (1.2, 26), (1.5, 12))), 0, 1), (tape(r, "eruption", .015, .4, .8, 40), 1.62, 1.1), (bolts(r, .9), 1.68, .35), (steam(r, .6, ((0, 0), (.05, 1), (1, 0))), 1.7, .3))
def steam_whistle(r, seconds):
    n = [jug(r, seconds, (hz * .86, hz, hz * 1.01, hz * .9), ((0, 0), (.1, .8), (.25, 1), (.8, .9), (1, 0)), 26, .9) for hz in (318, 451)]; return drive(join(*((x, 0, 1) for x in n), (steam(r, seconds, ((0, 1), (.2, .6), (1, .3))), 0, .9)), 1.2)
def win_pumpjack(r): return join((engine(r, 2.6, ((0, 6), (.8, 16), (1.4, 22), (2.6, 7))), 0, .8), (steam_whistle(r, .45), .35, .8), (steam_whistle(r, 1.1), .95, 1), (clank(r, .75), 0, .6), (clank(r, .7), 2.45, .8))
def sig_pumpjack(r):
    """It takes its time. Everybody hears it coming, and it goes through whatever is in the way."""
    t = 46 / 60; click = np.zeros(n_of(.62)); k = 0.0; g = spots("ratchet", 300, .03, 6, 14)
    while k < .56: place(click, g[int(r.integers(len(g)))], k, .6 + .6 * k); k += .075 - .07 * k
    return join((click, 0, .5), (ends(squeak(r, 1, 2.95, 4.05, 1.7), .05, .05), .04, .6), (steam(r, .2, ((0, 0), (.3, 1), (1, .6))), t - .2, .5), (chug(r, .55), t - .035, .7), (tape(r, "girder", .02, .8, .62, 40), t, 1.2), (tape(r, "steel", .01, .6, .75, 45), t, .9), (drop(.4, 96, 38, .04, .3), t, .8), (steam(r, 1.1, ((0, 0), (.03, 1), (.3, .5), (1, 0))), t + .02, .55), (bolts(r, .85), t + .12, .3))
def breath_pumpjack(r):
    stroke = 2.4
    def motor(s):
        x = np.zeros(n_of(s)); t = 0.0; k = 0
        while t < s: place(x, chug(r, .66), t, (1, .75, .22, .2, .24)[k % 5]); t += .24; k += 1
        return x
    def turning(s):
        x = np.zeros(n_of(s)); t = .35
        while t < s: place(x, (lambda y: y / np.std(y))(squeak(r, 2, .5, 1.6, .6)), t, .4); place(x, (lambda y: y / np.std(y))(squeak(r, 7, .05, 1.0, .7)), t + 1.3, .35); place(x, (lambda y: y / np.std(y))(tape(r, "coupling1", 1.09, 1.3, .8)), t + 1.1, .5); t += stroke
        return x
    return round_and_round(r, 7.2, .24, (motor, 1), (turning, .28), (lambda s: steam(r, s, ((0, 1), (1, 1))) * np.maximum(0, np.sin(2 * np.pi * clock(s) / stroke)) ** 4, .2), (lambda s: low(np.resize(tape(r, "diesel", 0, 4.8, .7, 60), n_of(s)), 2600, 1), .45))


# ---- Marfa: what the lights would sound like if they were in the room. A hum, glass, a station that went off the air

def hum(r, seconds, notes, points):
    """Lights are not quite in tune with each other, and they wander."""
    x = np.zeros(n_of(seconds))
    for hz in notes:
        f = hz * 2 ** (slow(seconds, r, .8, -.12, .12) / 12 * 3); p = 2 * np.pi * np.cumsum(f[:len(x)]) / SR + r.uniform(0, 6); x += (np.sin(p) + .35 * np.sin(2.003 * p) + .2 * np.sin(3.01 * p)) * slow(seconds, r, 2.2, .3, 1)[:len(x)]
    return shaped(x, *points)
def glass(r, seconds, hz, points):
    """A wet finger on the rim of a glass."""
    t = clock(seconds); return shaped(sum(g * np.sin(2 * np.pi * hz * k * t * (1 + r.uniform(-.0006, .0006)) + r.uniform(0, 6)) for k, g in ((1, 1), (1.004, .6), (2.32, .4), (4.25, .22), (6.63, .1))) * slow(seconds, r, 7, .6, 1), *points)
def wire(r, seconds, name=None): x = high(load(fetch.path(name or f"wires{int(r.integers(1, 4))}")), 160, 3); a = int(r.integers(0, max(1, len(x) - n_of(seconds)))); return edges(np.resize(x[a:], n_of(seconds)), .005, .05)
def far_voice(r, seconds, speed=.86):
    """Somebody reads something out, a long way off, on a station that isn't there."""
    x = high(load(fetch.path(("chatter1", "chatter2")[int(r.integers(2))])), 300, 3); a = int(r.integers(0, max(1, len(x) - n_of(seconds)))); y = respeed(np.resize(x[a:], n_of(seconds)), speed)[:n_of(seconds)]; y = np.pad(y, (0, n_of(seconds) - len(y))); return drive(band(y, 550, 2500, 2), 2.5) * slow(seconds, r, 9, .1, 1)
def noise(r, seconds, points): x = high(np.resize(load(fetch.path("static")), n_of(seconds)), 300, 2); return shaped(x, *points)
def bulb(r, speed=1.0): return one_of(r, ("bulb1", 0, .5, speed), ("bulb2", 0, .5, speed), ("bulb3", 0, .5, speed), lo=500)
def dial(r, seconds, line):
    """Turning the knob: the whistle between two stations."""
    f = np.interp(np.linspace(0, 1, n_of(seconds)), np.linspace(0, 1, len(line)), line); return np.sin(2 * np.pi * np.cumsum(f) / SR) * slow(seconds, r, 6, .4, 1)[:len(f)]

LAMPS = (98, 123.6, 147.3, 185.4, 220.7)
def tinkle(r, speed): return high(bulb(r, speed), 1400, 2)
SAG = ((0, 0), (.03, 1), (.35, .5), (1, 0))
def grunt_marfa(r): k = r.uniform(.94, 1.06); return join((ends(bulb(r, r.uniform(1.2, 1.55))[:n_of(.3)], .0004, .1), 0, 1), (noise(r, .3, SAG), 0, .8), (hum(r, .42, [k * 98, k * 103.5, k * 147], SAG), 0, .5))
def effort_marfa(r): k = r.uniform(.95, 1.08); return join((noise(r, .4, ((0, 0), (.55, 1), (.7, .8), (1, 0))), 0, 1), (tinkle(r, r.uniform(1.4, 1.8)), .08, .3), (hum(r, .46, [k * 98, k * 104, k * 156], ((0, 0), (.6, 1), (1, 0))), 0, .6), (dial(r, .4, (k * 300, k * 420, k * 900)) * np.linspace(.1, 1, n_of(.4)), 0, .12))
def hurt_marfa(r): k = r.uniform(.9, 1.1); return join((bulb(r, r.uniform(.72, .98)), 0, 1.1), (noise(r, .5, SAG), .004, .6), (respeed(hum(r, .6, [k * 175, k * 186, k * 262], ((0, 1), (.4, .7), (1, 0))), .8), .005, .45), (dial(r, .5, (k * 1500, k * 700, k * 260)) * np.linspace(1, 0, n_of(.5)), .01, .15))
def taunt_marfa(r):
    """Somebody turns a dial that isn't there. One of the stations knows you."""
    k = r.uniform(.85, 1.2); t = r.uniform(.35, .7); knob = tuple(k * f for f in ((2600, 700, 240, 900, 1900, 1750, 1760), (500, 1400, 3000, 1300, 300, 620, 600), (1900, 2100, 900, 180, 700, 2400, 2350))[int(r.integers(3))])
    return join((noise(r, 1.9, ((0, 0), (.05, 1), (t / 2.2, .3), (t / 2.2 + .06, 1), (.7, .3), (1, 0))), 0, .6), (dial(r, 1.5, knob), .05, .3), (far_voice(r, r.uniform(.6, 1.0), r.uniform(.78, 1.0)), t, .9), (tinkle(r, 1.3), t - .03, .25), (hum(r, 1.8, [f * k for f in LAMPS[1:4]], ((0, 0), (.5, 1), (1, 0))), .4, .45), (glass(r, 1.2, 740 * k, ((0, 0), (.3, 1), (1, 0))), 1.3, .35))
def win_marfa(r): return join((hum(r, 3.2, LAMPS + (294.2, 369.8), ((0, 0), (.45, 1), (.7, .9), (1, 0))), 0, 1), (glass(r, 2.4, 740, ((0, 0), (.5, 1), (1, 0))), .5, .4), (glass(r, 2.0, 989, ((0, 0), (.5, 1), (1, 0))), .9, .3), (far_voice(r, 1.1), .5, .5), (noise(r, 2.6, ((0, 0), (.1, .5), (.8, 1), (1, 0))), .2, .22), (bulb(r, .9), 2.95, .3))
def sig_marfa(r):
    """The lights go out one after the other. You are looking at the desert. It is standing behind you."""
    t = 46 / 60; gone = hum(r, .34, LAMPS + (294,), ((0, .4), (.4, 1), (.52, .3), (1, 0))); inward = shaped(wire(r, .34, "wires7"), (0, .1), (.85, 1), (1, 0))
    return join((gone, 0, .8), (bulb(r, 1.1), 10 / 60, .8), (inward, .01, .45), (glass(r, .5, 1480, ((0, 0), (.6, 1), (1, .2))), t - .47, .12), (hum(r, .9, [65, 98, 147, 233, 349], ((0, 0), (.02, 1), (.25, .6), (1, 0))), t, 1.2), (noise(r, .5, ((0, 0), (.02, 1), (.3, .4), (1, 0))), t, .8), (bulb(r, .8), t, .7), (drop(.4, 110, 42, .04, .25), t, .8), (glass(r, 1.2, 740, ((0, 0), (.05, 1), (1, 0))), t + .05, .4))
def breath_marfa(r):
    def lamps(s): t = clock(s); return sum(np.sin(2 * np.pi * round(hz * 7) / 7 * t + .8 * np.sin(2 * np.pi * (k + 1) / 7 * t)) * (.55 + .45 * np.sin(2 * np.pi * (k + 1) / 7 * t + 1.3 * k)) for k, hz in enumerate(LAMPS))
    return round_and_round(r, 7.0, .5, (lamps, 1), (lambda s: wire(r, s, "wires5"), .3), (lambda s: far_voice(r, s) * slow(s, r, .7, 0, 1) ** 2, .3), (lambda s: glass(r, s, 1480, ((0, 1), (1, 1))) * slow(s, r, .6, 0, 1) ** 3, .3))


PICKS = dict(       # Of many tries each, the ones that sound right and least like each other
    grunt_tizon=(1, 6, 2, 7), effort_tizon=(4, 6, 3, 1), hurt_tizon=(11, 5, 13, 1, 12), taunt_tizon=(0, 3, 4), win_tizon=(1, 4), sig_tizon=(0,),
    grunt_pumpjack=(11, 8, 10, 6), effort_pumpjack=(6, 8, 3, 4), hurt_pumpjack=(2, 1, 0, 13, 9), taunt_pumpjack=(8, 1, 3), win_pumpjack=(2, 0), sig_pumpjack=(1,),
    grunt_marfa=(1, 4, 11, 0), effort_marfa=(1, 11, 2, 6), hurt_marfa=(6, 13, 10, 7, 12), taunt_marfa=(6, 2, 8), win_marfa=(1, 0), sig_marfa=(1,),
)

TABLE = {**rows(globals(), "tizon", 34, -19, -20, -18, -18, -16.5, -16), **rows(globals(), "pumpjack", 36, -19, -20, -17.5, -18, -16.5, -16), **rows(globals(), "marfa", 45, -20, -21, -18.5, -19, -17.5, -17)}

if __name__ == "__main__": build(TABLE, sys.argv[1:])
