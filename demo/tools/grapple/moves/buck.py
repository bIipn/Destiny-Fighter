"""Truck bridges. d is the way Boone is being thrown: -1 his left (+X), +1 his right (-X)."""
from functools import cache
from clip import Clip
from moves import move
from moves.shared import arms_ahead, mount, resting, scattered, stances, tipped
from poses import B_, T_

sides = lambda d: (-d, *(("L", "R", "R", "L") if d < 0 else ("R", "L", "L", "R")))  # sign of x, Boone's near and far side, Truck's near and far side
tag = lambda d: "l" if d < 0 else "r"


def buck(d, low=False):
    """Heels in, hips up, then the whole trunk rolls. It ends at the moment nobody could hold for long. low: with
    Boone lying on him, not riding (rest_buck_l, rest_buck_r)."""
    k, s, o, ts, to = sides(d); M = mount(); c = Clip(("rest_buck_" if low else "buck_") + tag(d), 45)
    load = M.but(*T_.hips(0, .165, -.11, turn=0, lean=-94, w=.6, w_turn=1), *T_.chest(0, -84), *T_.head(0, -50), *T_.foot("L", -.24, -.46, turn=6),
        *T_.foot("R", .24, -.46, turn=-6), *B_.hips(0, .52, .10, turn=0, lean=12, w=.3, w_turn=1), *B_.chest(0, 30))
    # his near hand has slid down and trapped the forearm
    up = load.but(*T_.hips(.02 * k, .50, -.13, turn=0, lean=-66, roll=-6 * k), *T_.chest(0, -84, 0, -6 * k), *T_.head(0, -62),
        *T_.down("upper back", w=.7), *B_.hips(.05 * k, .82, .14, turn=0, lean=40, tip=10 * k), *B_.chest(0, 52, 12 * k), *B_.head(0, 26),
        *B_.hand(o, -.20 * k, .74, .74, palm=(0, -.9, .3), fingers=(0, 0, 1)), *B_.ankle("L", .32, .30, -.30, toe=(.1, -.5, -1)),
        *B_.ankle("R", -.32, .30, -.30, toe=(-.1, -.5, -1)), *T_.grab(ts, f"boone {s} forearm", .45), *T_.elbow(ts, .55 * k, .30, .38, w=.5),
        *T_.hand(to, -.36 * k, .64, .34, palm=(k, 0, -.3), fingers=(0, .9, .2)), hands={f"boone {o}": "open", f"truck {to}": "open"}, loose=1.4)
    T = tipped(d)
    if low:                                       # the same bridge: it lifts his whole weight first, and his hands leave the gravel one after the other
        R = resting(); flat = R.but(*T_.hips(0, .165, -.11, turn=0, lean=-94, w=.6, w_turn=1), *T_.chest(0, -84), *T_.head(-14, -66), *T_.foot("L", -.24, -.46, turn=6),
            *T_.foot("R", .24, -.46, turn=-6), *B_.hips(0, .425, -.13, turn=0, lean=70, w=.5, w_turn=1), *B_.chest(0, 80), *B_.head(20, 74, w=.7), loose=1.6)
        c.key(0, R).key(11, flat, .6).key(27, up, .9).key(45, T, (.5, 0))
        c.via(19, f"boone {o} arm", *B_.hand(o, -.46 * k, .40, .70), *B_.elbow(o, -.50 * k, .64, .46), hands={f"boone {o}": "open"})
        c.via(18, f"boone {s} arm", *B_.hand(s, .50 * k, .40, .62), *B_.elbow(s, .52 * k, .64, .38), hands={f"boone {s}": "open"})
        c.via(18, f"truck {ts} arm", *T_.hand(ts, .56 * k, .56, .28), *T_.elbow(ts, .58 * k, .30, .38)).via(17, f"truck {to} arm", *T_.hand(to, -.48 * k, .56, .20), *T_.elbow(to, -.54 * k, .30, .36))
    else: c.key(0, M).key(11, load, .6).key(27, up, .9).key(45, T, (.5, 0))
    return c.shake("truck", "all", 10, 44, .35, 9).event("step", 9)


@cache
def caught(d):
    """His free hand has just slapped the gravel. Truck's arm on the right starts from the left one in a mirror, so that both look alike."""
    k, s, o, ts, to = sides(d); T = tipped(d)
    return T.but(*B_.hips(.26 * k, .62, .14, turn=4 * d, lean=40, tip=40 * k), *B_.chest(0, 48, 44 * k), *B_.head(0, 20, 6 * k),
        *B_.post(s, .82 * k, .42, fingers=(.9 * k, 0, .4)), *B_.ankle(o, -.26 * k, .50, -.22, toe=(0, -.4, -1)), *B_.knee(o, -.22 * k, .20, y=.62),
        *T_.hips(.08 * k, .38, -.14, turn=0, lean=-76, roll=-26 * k), *T_.chest(0, -84, 0, -24 * k), *T_.elbow(ts, .52 * k, .18, .34, w=.8),
        hands={f"boone {s}": "flat", f"boone {o}": "open"}, base=T.like(caught(-1).mirror(), f"truck {ts} arm") if d > 0 else None)


def save(d):
    """The free hand slaps the gravel, the hips ride back over the middle, the weight drops back in. Truck falls flat and has to reach for
    that arm again."""
    k, s, o, ts, to = sides(d); M = mount(); c = Clip("save_" + tag(d), 30)
    # the arm that held him has fallen open
    ride = M.but(*B_.hips(.06 * k, .56, .12, turn=2 * d, lean=30, tip=10 * k, w=.5, w_turn=1), *B_.chest(0, 44, 12 * k),
        *B_.hand(s, .58 * k, .38, .34, palm=(0, -1, 0), fingers=(.5 * k, -.3, .9)), *B_.elbow(s, .52 * k, .68, .16),
        *T_.hips(.02 * k, .22, -.12, turn=0, lean=-88, roll=-8 * k, w=.7, w_turn=1),
        *T_.head(0, -76), *T_.hand(ts, .66 * k, .22, .84, palm=(-.3 * k, .8, 0), fingers=(.5 * k, .2, .8)), *T_.elbow(ts, .50 * k, .11, .66),
        hands={f"boone {s}": "open", f"truck {ts}": "open"}).like(M, "boone L foot", "boone R foot")
    back = ride.but(*B_.hand(s, .32 * k, .62, .38, palm=(0, -1, 0), fingers=(-.2 * k, 0, 1)), *B_.elbow(s, .46 * k, .82, .22),
        hands={f"boone {s}": "open"})
    c.key(0, tipped(d)).key(6, caught(d), (1.3, .8)).key(17, ride).key(25, back, only=f"boone {s} arm").key(30, M)
    c.hold(6, 10, B_.post(s, .82 * k, .42, fingers=(.9 * k, 0, .4)))                                                # and pushes off
    return c.event("slap", 6).sharp(0, 8).thud("boone", 6, (3, 0, -4 * k), ("trunk", "head")).thud("truck", 17, (-4, 0, 0), ("trunk", "head"))


@cache
def tumble(d):
    """Two poses: upside down on one shoulder, and flat on his back a body length away. The right side starts from the left one in a
    mirror, so that both look alike."""
    k, s, o, ts, to = sides(d); T = tipped(d); left = d > 0 and [p.mirror() for p in tumble(-1)]
    over = T.but(*B_.hips(.56 * k, .52, .16, turn=14 * d, lean=40, tip=84 * k), *B_.chest(0, 62, 84 * k), *B_.head(0, 80, 40 * k, w=.7),
        *B_.down(f"{s} side of shoulder", .86 * k, .56, w=.8, y=.02),
        *B_.hand(s, .94 * k, .14, .86, palm=(-.2 * k, -.1, 1), fingers=(.85 * k, -.5, .15)), *B_.ankle(s, .40 * k, .30, -.30),
        *B_.ankle(o, .06 * k, .94, -.16), *B_.hand(o, .44 * k, .74, .66, fingers=(-.5 * k, .8, .35)), *B_.elbow(o, .58 * k, .52, .56, w=.5),
        *T_.hips(.16 * k, .32, -.10, turn=0, lean=-78, roll=-62 * k), *T_.chest(0, -84, 0, -66 * k), *T_.foot(to, .06 * k, -.44, turn=0, kind=.8),
        *T_.hand(to, .20 * k, .66, .42, palm=(.8 * k, -.3, 0), fingers=(.4 * k, .3, .8)), *T_.down(f"{ts} side of shoulder", w=.6),
        *T_.hand(ts, .48 * k, .12, .68, fingers=(.3 * k, .3, .9)), *T_.elbow(ts, .46 * k, .11, .38),
        drop=(f"boone {s} knee", f"boone {o} knee", f"truck {ts} shoulder blade", f"truck {ts} hand"),
        hands={"boone L": "open", "boone R": "open", "truck L": "open", "truck R": "open"}, loose=2,
        base=left[0] if left else T.like(arms_ahead(), f"boone {o} arm"))
    roll = over.but(*B_.hips(1.02 * k, .24, .10, turn=30 * d, lean=-20, tip=0, roll=-120 * d * 0, w_turn=.0), *B_.chest(20 * d, -84, 60 * k, w=.6),
        *B_.head(0, -50, w=.4), *B_.ankle(s, .90 * k, .62, -.42), *B_.ankle(o, .66 * k, .78, -.30),
        *B_.hand(s, 1.74 * k, .05, .78, palm=(0, -1, 0), fingers=(.9 * k, 0, .45), w=.8), *B_.hand(o, .98 * k, .66, .44, w=.6),
        *T_.hips(.16 * k, .34, .06, turn=0, lean=-86, roll=-118 * k), *T_.chest(0, -88, 0, -118 * k), *T_.head(0, -80, 0, -90 * k),
        *T_.hand(to, .44 * k, .06, .50, palm=(0, -1, 0), fingers=(.3 * k, 0, 1)),
        *T_.hand(ts, .10 * k, .08, .70, palm=(0, -1, 0), fingers=(.2 * k, 0, 1)), *T_.foot(ts, .14 * k, -.48, turn=0, kind=1.2),
        *T_.foot(to, .30 * k, -.36, turn=0, kind=1.0), drop=(f"boone {s} side of shoulder", f"truck {ts} side of shoulder"), loose=2,
        base=left[1] if left else over)
    return over, roll


def thrown(d):
    """Over he goes: shoulder, back, hip, and up to all fours a body length away. Truck rolls through after him."""
    k, s, o, ts, to = sides(d); T = tipped(d); S = scattered(d); over, roll = tumble(d); c = Clip("thrown_" + tag(d), 54)
    c.key(0, T).key(13, over).key(26, roll).key(54, S)
    c.via(17, f"boone {s} leg", *B_.knee(s, .52 * k, -.07, y=.09), *B_.ankle(s, .58 * k, .36, -.34)).via(6, f"truck {ts} arm",
        *T_.hand(ts, .52 * k, .48, .60, fingers=(0, .6, .8)), *T_.elbow(ts, .54 * k, .24, .42)).via(20, f"truck {ts} arm",
        *T_.hand(ts, .36 * k, .07, .72, palm=(0, -1, 0), fingers=(.1 * k, -.2, 1)), *T_.elbow(ts, .34 * k, .14, .46))
    # his legs stay outside the big thigh; Truck lets go upward, then the arm folds under his own chest
    c.via(35, f"boone {o} leg", *B_.knee(o, .68 * k, -.14, y=.60), *B_.ankle(o, .52 * k, .48, -.46))
    # and his feet are set down on the gravel, not dragged into place
    c.via(46, "boone legs", *B_.knee("L", .98 * k + .16, -.60, y=.09), *B_.ankle("L", 1.10 * k + .05, .28, -.95),
        *B_.knee("R", .98 * k - .16, -.60, y=.09), *B_.ankle("R", 1.10 * k - .21, .28, -.93))
    return c.fall("boone", 2, 13).event("land", 14).thud("boone", 14, (8, 0, 6 * k)).thud("truck", 26, (-4, 0, 0), ("trunk", "head"))


def getup(d):
    """Hands, one foot, and a stumble back to where the fight starts again. Truck comes up slowly, a hand on his thigh, and has to turn
    round to find him."""
    k, s, o, ts, to = sides(d)
    S = scattered(d)
    E = stances(-1.05, 1.05)
    c = Clip("getup_" + tag(d), 66)
    near, far = ("L", "R") if k > 0 else ("R", "L")
    b = B_.frame(.80 * k, -.66, -24 * k); t = T_.frame(-.12 * k, .62, -56 * k)
    plant = S.but(*B_.hips(.84 * k, .60, -.68, turn=-26 * k, lean=60), *B_.chest(-26 * k, 58), *B_.foot(o, *b(-.12 * k, 0, .30)[::2], turn=-24 * k),
        *T_.hips(-.10 * k, .60, .64, turn=-58 * k, lean=58), *T_.chest(-42 * k, 54), *T_.foot(near, *t(.24 * k, 0, .20)[::2], turn=-34 * k),
        loose=1.5)
    b2 = B_.frame(.56 * k, -.86, -18 * k); t2 = T_.frame(-.05 * k, .86, -24 * k)
    rise = plant.but(*B_.hips(.56 * k, .74, -.86, turn=-24 * k - 10, lean=30), *B_.chest(-22 * k - 6, 34), *B_.look("truck chest"),
        *B_.foot("L", *b2(.14, 0, .22)[::2], turn=-18 * k), *B_.foot("R", *b2(-.16, 0, -.20)[::2], turn=-18 * k - 30, kind=.6),
        *B_.hand("L", *b2(.22, .98, .40), palm=b2.way(-.6, -.6, .3), fingers=b2.way(-.2, .4, .9)),
        *B_.hand("R", *b2(-.22, .92, .30), palm=b2.way(.6, -.6, .3), fingers=b2.way(.2, .4, .9)), *T_.hips(-.05 * k, .74, .88, turn=-26 * k, lean=40),
        *T_.chest(-20 * k, 46), *T_.look("boone face"), *T_.foot("L", *t2(.20, 0, .16)[::2], turn=-22 * k + 4),
        *T_.foot("R", *t2(-.22, 0, -.14)[::2], turn=-22 * k - 18, kind=.3), *T_.touch(f"{near} palm", f"truck {near} thigh", .6, slip=.05),
        *T_.hand(far, *t2(-.32 * k, .66, .30), palm=t2.way(.3 * k, -.9, 0), fingers=t2.way(0, -.3, 1)),
        hands={"boone L": "open", "boone R": "open", f"truck {near}": "cup", f"truck {far}": "open"}, loose=2)
    c.key(0, S).key(17, plant).key(40, rise).key(66, E)
    return c.breathe("truck", .55, .8).breathe("boone", .5, .5).event("step", 14).event("step", 52)


def rest_buck(d):
    """The bridge under a man who lies on him."""
    return buck(d, True)


for d in (-1, 1):
    for f in (buck, rest_buck, save, thrown, getup):
        g = (lambda f, d: lambda: f(d))(f, d); g.__name__ = f"{f.__name__}_{tag(d)}"; g.__doc__ = f.__doc__; move(g)
