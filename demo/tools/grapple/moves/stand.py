"""On the feet, tied up: the shot that gets stuffed, the front headlock, the clinch."""
from clip import Clip
from moves import move
from moves.shared import choke, clinch, face_off, stances
from poses import B_, T_


@move
def stuff():
    """Too far out. Boone reaches, Truck's hips go back and his chest comes down on the shoulders, the arm goes round the neck and he walks
    him backward."""
    A = face_off(1.30); E = choke(); c = Clip("stuff", 42)
    drop = A.but(*B_.hips(-.01, .62, .06, turn=-14, lean=26), *B_.chest(-8, 36), *B_.look("truck belt"),
        *B_.foot("L", .08, .40, turn=-4, kind=-.2, y=.05), *B_.foot("R", -.14, -.20, turn=-30, kind=.9),
        *B_.hand("L", .20, .98, .46, palm=(-.8, -.2, .3), fingers=(-.1, 0, 1)), *B_.hand("R", -.22, .96, .42, palm=(.8, -.2, .3), fingers=(.1, 0, 1)),
        *T_.hips(0, .86, 1.32, turn=-22, lean=8), *T_.chest(-14, 18), *T_.look("boone L trap"),
        hands={"boone L": "open", "boone R": "open", "truck L": "open", "truck R": "open"})
    reach = drop.but(*B_.hips(.0, .56, .24, turn=-2, lean=50), *B_.chest(0, 60), *B_.head(0, 26), *B_.foot("L", .08, .54, turn=0),
        *B_.foot("R", -.16, -.12, turn=-12, kind=1.1), *B_.hand("L", .26, .62, .92, palm=(-.9, 0, .3), fingers=(0, -.1, 1)),
        *B_.hand("R", -.28, .62, .90, palm=(.9, 0, .3), fingers=(0, -.1, 1)), *T_.hips(-.02, .80, 1.34, turn=-8, lean=36), *T_.chest(-2, 50),
        *T_.head(-4, 30), *T_.hand("R", .16, 1.02, .66, palm=(-.5, -.8, 0), fingers=(-.2, -.3, -1)),
        *T_.hand("L", -.18, 1.04, .72, palm=(.5, -.8, 0), fingers=(.2, -.3, -1)))
    wrap = reach.but(*B_.hips(.10, .66, .10, turn=0, lean=54), *B_.chest(4, 62), *B_.head(6, 74),
        *B_.hand("L", .34, .72, .70, palm=(-.8, 0, .4), fingers=(0, .2, 1)), *B_.hand("R", -.12, .72, .56, palm=(.7, .3, .4), fingers=(.3, .4, .8)),
        *T_.hips(-.08, .83, 1.10, turn=16, lean=32), *T_.chest(18, 52, -6), *T_.head(-6, 26), *T_.foot("R", .20, 1.22, turn=-14),
        *T_.touch("R armpit", "boone nape", .6, slip=.08, flat=0), *T_.elbow("R", .46, 1.06, .84), *T_.hand("R", .36, 1.02, .68),
        *T_.elbow("L", -.42, 1.06, .84, w=.5), *T_.hand("L", -.18, .92, .62, palm=(.3, .5, -.6), fingers=(.8, .2, -.3)),
        hands={"truck R": "fist", "truck L": "cup"}, loose=1.6)
    c.key(0, A).key(7, drop).key(14, reach, (1.3, .5)).key(20, wrap, only="boone").key(23, wrap, only="truck").key(42, E)
    # round the side of the head and up under the chin
    c.via(29, "truck R arm", *T_.hand("R", .38, .86, .72), *T_.elbow("R", .46, 1.06, .62)).via(35, "truck R arm", *T_.hand("R", .22, .74, .58),
        *T_.elbow("R", .38, .98, .56))
    return c.event("step", 13).event("step", 30).thud("boone", 15, (6, 0, 0), ("trunk", "head"))


@move
def choke_loop():
    """Truck squeezes and rocks. Boone's hands pull on the wrist, his feet look for grip."""
    C = choke(); c = Clip("choke_loop", 90, loop=True)
    squeeze = C.but(*T_.hips(-.13, .875, .80, turn=23, lean=21), *T_.chest(22, 42, -5), *T_.head(-10, 8), *B_.hips(.15, .815, -.14, turn=3, lean=41),
        *B_.chest(7, 48), *B_.foot("R", -.12, -.22, turn=-12, kind=.7))
    rock = C.but(*T_.hips(-.10, .84, .77, turn=28, lean=32), *T_.chest(29, 55, -10), *T_.head(-3, 26), *B_.hips(.18, .76, -.18, turn=-3, lean=46),
        *B_.chest(1, 55), *B_.foot("L", .33, .10, turn=12, kind=.3))
    c.key(0, C).key(26, squeeze).key(62, rock).key(90, C)
    return c.breathe("truck", 1.5, 1.0).shake("boone", "arms", 0, 90, .7, 8).shake("truck", "arms", 0, 90, .4, 9).shake("boone", "head", 0, 90, .5, 6)


@move
def choke_out():
    """Two hands on one wrist, chin down, hips back, and the head comes out. Then a shove."""
    C = choke(); E = stances(-.35, 1.25); c = Clip("choke_out", 54)
    dig = C.but(*B_.hips(.14, .71, -.26, turn=2, lean=48), *B_.chest(6, 58), *B_.grab("R", "truck R wrist", .92, w=1.0, slip=.03),
        *B_.elbow("R", -.04, .64, .04, w=.5), *T_.hips(-.11, .85, .78, turn=22, lean=26), *T_.chest(22, 44, -5),
        *T_.hand("L", -.26, .98, .40, palm=(.7, -.3, -.3), fingers=(.2, 0, -1)), *T_.elbow("L", -.42, 1.06, .64), drop=("truck R armpit",),
        hands={"truck L": "open"}, loose=1.6)
    pop = dig.but(*B_.hips(.11, .78, -.34, turn=2, lean=26), *B_.chest(8, 34), *B_.look("truck chin"), *B_.foot("L", .20, -.12, turn=2),
        *B_.foot("R", -.12, -.56, turn=-24, kind=.4), *T_.hand("R", .30, .92, .30, palm=(-.8, -.4, -.3), fingers=(-.2, .1, -1), w=1.1),
        *T_.elbow("R", .46, 1.02, .52, w=.5), *T_.chest(16, 32), *T_.head(-4, 14),
        *T_.hand("L", -.24, 1.16, .36, palm=(.6, -.5, -.3), fingers=(.2, .2, -1)),
        drop=("truck R armpit", "truck R forearm", "truck R elbow", "truck L elbow"), hands={"truck R": "open", "truck L": "open"}, loose=1.6)
    # palms on the chest, elbows in
    load = pop.but(*B_.hips(.07, .78, -.29, turn=-3, lean=20), *B_.chest(4, 26), *B_.touch("L palm", "truck R pec", .8, slip=.03),
        *B_.touch("R palm", "truck L pec", .8, slip=.03), *T_.hips(-.08, .87, .82, turn=10, lean=17), *T_.chest(6, 20), *T_.head(-4, 12),
        *T_.hand("R", .40, 1.10, .44), *T_.hand("L", -.38, 1.20, .52), hands={"boone L": "flat", "boone R": "flat"}, loose=1.6,
        base=pop.like(E, "boone arms"))
    shove = load.but(*B_.hips(.03, .80, -.16, turn=-8, lean=22), *B_.chest(0, 24), *B_.foot("L", .14, .10, turn=-4),
        *T_.hips(-.01, .90, .98, turn=-6, lean=-4), *T_.chest(-6, -8), *T_.head(-4, 6), *T_.foot("R", .22, 1.34, turn=-34, kind=.3),
        *T_.hand("R", .40, 1.30, .74, palm=(-.4, -.4, -.7), fingers=(.2, .8, -.4)),
        *T_.hand("L", -.42, 1.28, .80, palm=(.4, -.4, -.7), fingers=(-.2, .8, -.4)))
    c.key(0, C).key(10, dig).key(18, pop).key(29, load).key(36, shove, (1.5, .5)).key(54, E)
    # both hands come back to his own chest first
    c.via(23, "boone R arm", *B_.hand("R", .04, 1.06, .24), *B_.elbow("R", -.20, .96, .06))
    c.via(21, "boone L arm", *B_.hand("L", .22, 1.02, .24), *B_.elbow("L", .44, .92, .10))
    return c.event("step", 38).event("step", 47).thud("truck", 36, (-5, 0, 0)).breathe("boone", .6, 1.5)


@move
def choke_finish():
    """The hands slow, the arms drop, the legs go. Truck feels it and lets him down, then looks round at the crowd."""
    C = choke(); c = Clip("choke_finish", 150)
    slow = C.but(*B_.hips(.16, .74, -.17, turn=0, lean=46), *B_.chest(4, 56), *B_.head(8, 80),
        *B_.hand("R", -.10, .66, .14, palm=(.5, 0, -.6), fingers=(.1, -1, .2)), *T_.hips(-.12, .845, .80, turn=26, lean=29), *T_.chest(26, 51, -8),
        hands={"boone R": "easy", "boone L": "cup"})
    limp = slow.but(*B_.hips(.15, .60, -.16, turn=2, lean=48), *B_.chest(8, 64), *B_.head(14, 84),
        *B_.hand("L", .32, .50, .22, palm=(-.5, 0, -.6), fingers=(0, -1, .1)), *B_.hand("R", -.10, .46, .24, palm=(.5, 0, -.6), fingers=(0, -1, .1)),
        *T_.hips(-.12, .81, .82, turn=22, lean=34), *T_.chest(22, 58, -6), *T_.head(0, 42), hands={"boone L": "easy"})
    knees = limp.but(*B_.hips(.10, .43, -.22, turn=10, lean=48), *B_.chest(18, 74), *B_.head(20, 86), *B_.knee("L", .24, .08),
        *B_.knee("R", -.02, .02), *B_.foot("L", .20, -.36, turn=4, kind="toes"), *B_.foot("R", -.06, -.42, turn=0, kind="toes"),
        *B_.hand("L", .36, .16, .34, palm=(-.4, -.2, -.6), fingers=(0, -.8, .6)),
        *B_.hand("R", -.06, .12, .26, palm=(.4, -.2, -.6), fingers=(0, -.8, .6)), *T_.hips(-.06, .80, .84, turn=6, lean=34), *T_.chest(6, 58),
        *T_.head(0, 52), *T_.foot("L", -.24, .74, turn=6), *T_.foot("R", .20, 1.02, turn=-24), *T_.touch("R palm", "boone upper back", .6, slip=.05),
        *T_.touch("L palm", "boone R shoulder", .6, slip=.05),
        drop=("truck R armpit", "truck R forearm", "truck R elbow", "truck L elbow", "truck chest"), hands={"truck R": "cup", "truck L": "cup"},
        loose=1.6)
    fold = knees.but(*B_.hips(.12, .33, -.36, turn=6, lean=66), *B_.chest(12, 104), *B_.head(40, 116, w=.5), *B_.down("L jaw", w=.3, y=.02),
        *B_.foot("L", .20, -.44, turn=4, kind="laces"), *B_.foot("R", -.06, -.46, turn=0, kind="laces"),
        *B_.hand("L", .46, .03, .40, palm=(-.3, .8, 0), fingers=(.2, 0, 1)), *B_.hand("R", -.24, .03, .34, palm=(.2, .8, 0), fingers=(-.3, 0, 1)),
        *T_.hips(-.05, .84, .92, turn=4, lean=28), *T_.chest(2, 48), *T_.head(0, 52),
        *T_.hand("R", .30, .66, .48, palm=(-.3, -.9, 0), fingers=(0, -.6, -1)),
        *T_.hand("L", -.30, .68, .50, palm=(.3, -.9, 0), fingers=(0, -.6, -1)),
        hands={"truck R": "open", "truck L": "open", "boone L": "easy", "boone R": "easy"}, loose=2)
    side = fold.but(*B_.hips(.26, .19, -.34, turn=4, lean=78, roll=-52), *B_.chest(10, 92, roll=-38), *B_.head(30, 96, roll=-30, w=.5),
        *B_.down("L outer thigh", w=.4), *B_.hand("R", -.20, .03, .44, palm=(.2, .8, 0), fingers=(-.3, 0, 1)),
        *T_.hips(-.03, .92, .97, turn=8, lean=8), *T_.chest(12, 14), *T_.head(0, 44),
        *T_.hand("R", .38, .92, .66, palm=(-.5, -.6, 0), fingers=(0, -.8, -.6)),
        *T_.hand("L", -.38, .92, .74, palm=(.5, -.6, 0), fingers=(0, -.8, -.6)),
        drop=("boone L knee", "boone R knee", "boone L foot", "boone R foot", "boone L jaw"), loose=2)
    stand = side.but(*T_.hips(-.02, .93, .98, turn=20, lean=0), *T_.chest(34, -2), *T_.head(62, -4), *T_.foot("L", -.20, .78, turn=22),
        *T_.hand("R", .38, .98, .62, palm=(-.6, 0, -.4), fingers=(.1, -.8, -.6)),
        *T_.hand("L", -.40, .92, .92, palm=(.8, 0, -.2), fingers=(-.1, -1, -.2)), hands={"truck R": "easy", "truck L": "easy"})
    c.key(0, C).key(32, slow).key(58, limp).key(80, knees).key(100, fold, (1.4, .5)).key(120, side).key(150, stand, 0)
    # the arm opens to let the head out
    c.via(66, "truck R arm", *T_.hand("R", .46, .80, .52), *T_.elbow("R", .46, 1.04, .62)).via(73, "truck R arm", *T_.hand("R", .42, 1.0, .40),
        *T_.elbow("R", .48, 1.10, .62))
    return c.event("land", 78).event("land", 100).thud("boone", 100, (3, 0, 2), ("trunk", "head")).breathe("truck", 1.25, 1.6)


@move
def clinch_in():
    """Truck walks in behind his hands and hangs them on the neck."""
    A = stances(0, .95); E = clinch(); c = Clip("clinch_in", 24)
    reach = A.but(*B_.hips(0, .80, -.03, turn=-20, lean=8), *B_.chest(-14, 14), *B_.look("truck chin"),
        *B_.hand("L", .17, 1.36, .40, palm=(-.3, 0, .9), fingers=(0, 1, .2)), *B_.hand("R", -.16, 1.24, .38, palm=(.3, 0, .9), fingers=(0, .9, .4)),
        *T_.hips(.01, .90, .78, turn=-18, lean=8), *T_.chest(-8, 18), *T_.look("boone face"), *T_.foot("L", -.16, .40, turn=-4),
        *T_.hand("R", .16, 1.54, .26, palm=(-.6, -.6, 0), fingers=(-.2, .2, -1)),
        *T_.hand("L", -.20, 1.52, .28, palm=(.6, -.6, 0), fingers=(.2, .2, -1)),
        hands={"boone L": "open", "boone R": "open", "truck L": "open", "truck R": "open"})
    c.key(0, A).key(12, reach).key(24, E); return c.event("step", 9).thud("boone", 20, (6, 0, 0), ("trunk", "head"))


@move
def clinch_loop():
    """Heavy arms. He pulls the head down, Boone's back goes, he gets it half way up again."""
    K = clinch(); c = Clip("clinch_loop", 90, loop=True)
    pull = K.but(*T_.hips(.02, .88, .62, turn=-4, lean=20), *T_.chest(2, 40), *T_.head(-14, 42), *B_.hips(.01, .765, -.12, turn=-8, lean=24),
        *B_.chest(-2, 52), *B_.head(12, 44), *B_.foot("R", -.22, -.50, turn=-30, kind=.6))
    rise = K.but(*T_.hips(.04, .90, .58, turn=-10, lean=13), *T_.chest(-5, 30, 3), *T_.head(-18, 30), *B_.hips(-.02, .80, -.09, turn=-14, lean=17),
        *B_.chest(-9, 38, -3), *B_.head(6, 24))
    c.key(0, K).key(28, pull).key(64, rise).key(90, K)
    return c.breathe("truck", 1.5, 1.0).breathe("boone", .75, .9, .3).shake("boone", "arms", 0, 90, .5, 7).shake("truck", "arms", 0, 90, .3, 6)


@move
def clinch_out():
    """One hand holds the big arm off, the other pushes on his side, and he turns off to his right. Truck falls into the space."""
    K = clinch(); E = stances(-.55, .85); c = Clip("clinch_out", 40)
    frame = K.but(*B_.hips(-.04, .79, -.17, turn=-6, lean=13), *B_.chest(2, 23), *B_.head(-4, 2), *B_.touch("R palm", "truck L side", 1.0, slip=.05),
        *B_.elbow("R", -.40, .90, .10, w=.4), *T_.hips(.02, .90, .60, turn=-4, lean=14), *T_.chest(0, 28), hands={"boone R": "flat"})
    pivot = frame.but(*B_.hips(-.26, .80, -.36, turn=16, lean=10), *B_.chest(22, 14), *B_.look("truck chin"),
        *B_.foot("R", -.44, -.54, turn=-8, kind=.3), *B_.foot("L", -.20, -.14, turn=14),
        *B_.hand("L", .04, 1.32, .08, palm=(.2, 0, 1), fingers=(0, 1, .1)), *B_.hand("R", -.34, 1.18, .02, palm=(.6, 0, .8), fingers=(0, .9, .4)),
        *T_.hips(.10, .88, .60, turn=16, lean=18), *T_.chest(18, 32), *T_.look("boone face"), *T_.foot("L", -.06, .20, turn=16),
        *T_.hand("R", .16, 1.24, .06, palm=(-.4, -.8, 0), fingers=(-.3, -.1, -1)),
        *T_.hand("L", -.30, 1.20, .14, palm=(.4, -.8, 0), fingers=(-.1, -.1, -1)),
        drop=("truck R forearm", "boone R elbow", "boone L elbow", "truck L elbow", "truck R elbow"),
        hands={"boone L": "open", "boone R": "open", "truck L": "open", "truck R": "open"})
    c.key(0, K).key(12, frame).key(23, pivot).key(40, E)
    c.via(17, "boone L arm", *B_.hand("L", .15, 1.42, .07)).via(6, "boone R arm", *B_.hand("R", -.26, .98, .24),
        *B_.elbow("R", -.42, .92, .0)).via(17, "truck L arm", *T_.hand("L", -.34, 1.46, .16), *T_.elbow("L", -.36, 1.32, .40))
    return c.event("step", 16).event("step", 30)


def short(d):
    """A short one into the ribs out of the clinch (7): the hand lets go, the elbow goes back, the shoulder turns in behind the fist, and the
    hand is back where it held him. In the file both men throw the same hand; the game lays only the thrower's own part over the clinch.
    d = -1 the left hand, +1 the right one."""
    K = clinch(); s = "L" if d < 0 else "R"; k = -d; c = Clip("clinch_body_" + s.lower(), 18)
    # the other hand stays where it is, whatever it was holding
    stay = [] if d < 0 else [*B_.hand("L", .34, 1.27, .20, w=.8), *B_.elbow("L", .30, 1.00, .12)]
    fists = {f"boone {s}": "fist", f"truck {s}": "fist"}
    cock = K.but(*B_.hips(.02 * k, .76, -.12, turn=-10 + 8 * k, lean=20), *B_.chest(-4 + 20 * k, 42, 4 * k), *B_.hand(s, .37 * k, .97, -.06), *B_.elbow(s, .38 * k, 1.03, -.27),
        *T_.hips(.02 - .02 * k, .87, .63, turn=-6 + 6 * k, lean=16), *T_.chest(18 * k, 32), *T_.hand(s, -.37 * k, 1.08, .66), *T_.elbow(s, -.43 * k, 1.14, .92), *stay,
        drop=(f"boone {s} elbow", f"truck {s} elbow"), hands=fists, loose=1.8)
    hit = cock.but(*B_.hips(-.02 * k, .77, -.08, turn=-10 - 8 * k, lean=18), *B_.chest(-4 - 22 * k, 40, -4 * k), *B_.touch(f"{s} knuckles", f"truck {'R' if d < 0 else 'L'} side", 1.0, slip=.03, flat=.2),
        *B_.elbow(s, .36 * k, .98, .04), *T_.hips(.02 + .02 * k, .88, .60, turn=-6 - 6 * k, lean=17), *T_.chest(-20 * k, 34),
        *T_.touch(f"{s} knuckles", f"boone {'R' if d < 0 else 'L'} side", 1.0, slip=.03, flat=.2), *T_.elbow(s, -.42 * k, 1.04, .40), loose=1.8)
    c.key(0, K).key(4, cock, .4).key(7, hit, (1.6, .3)).key(9, hit).key(18, K)
    c.via(6, f"boone {s} arm", *B_.hand(s, .35 * k, 1.03, .16), *B_.elbow(s, .39 * k, .99, -.10), flow=1.2)
    c.via(6, f"truck {s} arm", *T_.hand(s, -.38 * k, 1.05, .40), *T_.elbow(s, -.45 * k, 1.07, .66), flow=1.2)
    c.via(13, f"boone {s} arm", *B_.hand(s, .33 * k, 1.10, .16), *B_.elbow(s, .36 * k, .95, .02))
    return c.event("hit", 7).sharp(0, 18).sharp(0, 18, "truck")


@move
def clinch_body_l():
    """The left hand."""
    return short(-1)


@move
def clinch_body_r():
    """The right hand."""
    return short(1)
