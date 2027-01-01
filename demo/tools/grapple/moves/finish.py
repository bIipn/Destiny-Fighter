"""How it ends: the tap, letting go, not letting go, and going out."""
from clip import Clip
from moves import move
from moves.shared import mount, risen, tapping
from poses import B_, T_


@move
def tap_loop():
    """He slaps the gravel, four times, not evenly. Boone has the elbow up and has stopped."""
    P = tapping(); c = Clip("tap_loop", 60, loop=True)
    down = P.but(*T_.hand("R", .80, .004, .42, palm=(0, -1, 0), fingers=(.95, 0, .2), w=1.3), *T_.head(-16, -80))
    high = P.but(*T_.hand("R", .76, .26, .38, palm=(0, -.95, .2), fingers=(.9, .3, .2)), *T_.head(-22, -74), *T_.chest(-4, -81))
    mid = P.but(*T_.hand("R", .79, .14, .40, palm=(0, -1, .1), fingers=(.93, .1, .2)))
    c.key(0, P).key(60, P)
    for a, f, top in ((0, 6, P), (14, 20, high), (28, 33, mid), (41, 47, high)):      # the same frames as SLAPS in src/fight/tuning.h
        if a: c.key(a, top, only="truck")
        c.key(f, down, (1.8, .2), only="truck").event("slap", f)
    return c.breathe("boone", 1.0, .9).breathe("truck", .5, 1.0).shake("boone", "R arm", 0, 60, .35, 6).shake("truck", "L arm", 0, 60, .5, 8)


@move
def tap_in():
    """The first second of it, from riding: he lets go of the arm, the big hand falls on the gravel and slaps on at the same frames as in
    tap_loop, the other arm comes over his face. Boone sits up tall with the next elbow already cocked, and stops."""
    M = mount(); P = tapping(); c = Clip("tap_in", 60)
    down = P.but(*T_.hand("R", .80, .004, .42, palm=(0, -1, 0), fingers=(.95, 0, .2), w=1.3), *T_.head(-16, -80))
    high = P.but(*T_.hand("R", .76, .26, .38, palm=(0, -.95, .2), fingers=(.9, .3, .2)), *T_.head(-22, -74), *T_.chest(-4, -81))
    mid = P.but(*T_.hand("R", .79, .14, .40, palm=(0, -1, .1), fingers=(.93, .1, .2)))
    c.key(0, M).key(17, P, only="boone").key(8, down, (1.6, .2), only="truck R arm").event("slap", 7)
    c.key(18, high, only=("truck head", "truck trunk", "truck hips", "truck legs", "truck L arm")).key(14, high, only="truck R arm").key(20, down, (1.8, .2), only="truck R arm").event("slap", 20)
    c.key(28, mid, only="truck").key(33, down, (1.8, .2), only="truck").event("slap", 33).key(41, high, only="truck").key(47, down, (1.8, .2), only="truck").event("slap", 47).key(60, P)
    c.via(4, "truck R arm", *T_.hand("R", .56, .52, .42), *T_.elbow("R", .50, .34, .44), hands={"truck R": "open"})
    c.via(8, "truck L arm", *T_.hand("L", -.36, .56, .66), *T_.elbow("L", -.48, .32, .60), hands={"truck L": "open"})
    return c.shake("boone", "R arm", 20, 60, .35, 6).shake("truck", "L arm", 20, 60, .5, 8)


@move
def release():
    """The elbow comes down slowly. A breath. He climbs off to his right and stands. Truck stays where he is."""
    P = tapping(); E = risen(); c = Clip("release", 132)
    lower = P.but(*B_.hips(0, .53, .07, turn=-4, lean=8, w=.4, w_turn=1), *B_.chest(-8, 18),
        *B_.hand("R", -.24, .80, .34, palm=(.3, -.8, .3), fingers=(.2, .1, 1)), *B_.elbow("R", -.40, .82, .10),
        *T_.hand("R", .80, .02, .42, palm=(0, -1, 0), fingers=(.95, 0, .2)), *T_.head(-12, -82), hands={"boone R": "open", "truck R": "easy"})
    breath = lower.but(*B_.hips(0, .53, .07, turn=0, lean=14, w=.4, w_turn=1), *B_.chest(0, 34), *B_.head(0, 52),
        *B_.touch("R palm", "truck L pec", .6, slip=.04), *T_.touch("L inner forearm", "truck forehead", .5, slip=.05, flat=.2), *T_.head(0, -84),
        hands={"boone R": "flat", "truck L": "easy"})
    # the hand goes out in front of his own belly on its way down
    out = breath.but(*B_.hips(0, .53, .07, turn=-1, lean=12, w=.4, w_turn=1), *B_.chest(-3, 28),
        *B_.hand("R", -.22, .60, .54, palm=(.1, -.9, .3), fingers=(.1, -.3, 1)), *B_.elbow("R", -.42, .72, .20), drop=("boone R palm",))
    f = B_.frame(-.74, -.36, 48); far = dict(x=-.56, z=.06)                              # where he will stand, and where the right foot is posted
    lift = breath.but(*B_.hips(-.12, .64, -.02, turn=4, lean=46), *B_.chest(4, 58), *B_.foot("R", **far, turn=14, kind=.3),
        *B_.knee("L", .25, .24, y=.50), *B_.ankle("L", .33, .38, -.15, toe=(.1, -.3, -1)), *B_.look("truck chest"), drop=("boone R knee",), loose=1.5)
    up = lift.but(*B_.hips(-.24, .68, -.05, turn=11, lean=48), *B_.knee("L", .13, .22, y=.63), *B_.ankle("L", .18, .63, -.17, toe=(0, -.2, -1)))
    swing = lift.but(*B_.hips(-.36, .72, -.08, turn=18, lean=50), *B_.chest(18, 60), *B_.foot("R", **far, turn=22, kind=.2),
        *B_.knee("L", .00, .20, y=.70), *B_.ankle("L", -.02, .60, -.22, toe=(-.2, -.2, -1)))
    # the foot goes over Truck's thigh
    across = swing.but(*B_.hips(-.49, .74, -.13, turn=30, lean=48), *B_.chest(28, 56), *B_.knee("L", -.27, .17, y=.68),
        *B_.ankle("L", -.31, .62, -.17, toe=(-.2, -.5, -1)))
    push = across.but(*B_.hand("L", -.10, .72, .20, palm=(0, -1, 0), fingers=(0, .1, 1)), hands={"boone L": "open"})
    off = across.but(*B_.hips(-.60, .70, -.18, turn=40, lean=44), *B_.chest(40, 50), *B_.foot("R", **far, turn=36, kind=.5),
        *B_.foot("L", *f(.13, 0, .16)[::2], turn=44, kind=.2), *B_.touch("R palm", "boone R thigh", .7, slip=.04),
        *B_.hand("L", *f(.24, .52, .42), palm=(0, -1, 0), fingers=f.way(0, -.4, 1)), *B_.look("truck face"), drop=("boone L knee",),
        hands={"boone R": "cup", "boone L": "open"}, loose=1.6)
    c.key(0, P).key(32, lower).key(43, out, .8, only="boone R arm").key(52, breath).key(68, lift).key(76, up, only="boone L leg").key(83, swing).key(91, across).key(96, push,
        only="boone L arm").key(101, off).key(132, E, (1, 0)).step("boone", "R", 54, 67, .15).step("boone", "R", 106, 124, .06).event("step",
        101).event("step", 124)
    return c.breathe("truck", 1.1, 2.0).breathe("boone", 1.3, 1.2)


@move
def late():
    """The elbow he should not have thrown (10). Then the quiet."""
    P = tapping(); c = Clip("late", 42)
    hit = P.but(*B_.hips(-.02, .55, .12, turn=12, lean=36, tip=-6, w=.4, w_turn=1), *B_.knee("L", .37, .28, y=.27, w=1.2), *B_.chest(30, 62, -14),
        *B_.touch("R elbow", "truck L cheekbone", 1.0, slip=.02, flat=0), *B_.hand("R", .22, .60, .50, palm=(.2, -.9, 0), fingers=(1, 0, .1), w=.7),
        *T_.hand("L", -.02, .40, .84, palm=(0, .6, -.8), fingers=(.6, .3, .6)), drop=("boone R elbow",), free=("boone", "truck L arm"))
    dead = hit.but(*B_.hips(0, .53, .12, turn=6, lean=30, w=.4, w_turn=1), *B_.chest(20, 54, -8), *B_.head(6, 44),
        *B_.hand("R", .10, .62, .40, palm=(0, -.9, .2), fingers=(.8, .1, .5)), *T_.head(8, -88, 0, -50),
        *T_.hand("L", -.50, .05, .74, palm=(0, .9, .2), fingers=(-.6, 0, .8)), *T_.elbow("L", -.47, .105, .37, w=1.6), *T_.hand("R", .80, .03, .40, palm=(0, -.9, 0), fingers=(.9, 0, .2)),
        hands={"truck R": "easy", "truck L": "easy", "boone R": "easy"})
    see = dead.but(*B_.hips(0, .55, .06, turn=2, lean=12, w=.4, w_turn=1), *B_.knee("L", .37, .28, y=.27, w=1.2), *B_.chest(8, 26),
        *B_.look("truck face"), *B_.hand("R", -.18, .74, .40, palm=(.2, -.9, .2), fingers=(.2, .2, 1)),
        *B_.hand("L", .22, .74, .40, palm=(-.2, -.9, .2), fingers=(-.2, .2, 1)), hands={"boone L": "open", "boone R": "open"})
    c.key(0, P).key(10, hit, (1.9, .3), only="boone").key(10, P, only=("truck R arm", "truck legs", "truck hips", "truck trunk")).key(13, hit,
        (1.5, .4), only="truck L arm").key(11, P, only="truck head").key(16, dead, (1.3, .4), only="truck head").key(22, dead).key(42, see, (1, .5))
    return c.event("hit", 10).sharp(0, 14).breathe("boone", .7, .8)


@move
def ko_ground():
    """The last elbow has landed. His arms let go and slide to the gravel. Boone stops, hands in the air over him."""
    M = mount(); c = Clip("ko_ground", 90)
    slack = M.but(*T_.head(-6, -86, 0, 36), *T_.hand("R", .60, .14, .30, palm=(-.2, .6, .4), fingers=(.6, .2, .4)),
        *T_.hand("L", -.66, .10, .50, palm=(0, .8, .3), fingers=(-.7, .2, .5)), *T_.foot("L", -.30, -.78, turn=30, kind="edge"),
        hands={"truck R": "easy", "truck L": "easy"})
    gone = slack.but(*T_.head(-10, -88, 0, 54), *T_.hand("R", .68, .03, .34, palm=(-.1, .95, .2), fingers=(.8, 0, .3)),
        *T_.hand("L", -.74, .03, .56, palm=(.1, .95, .2), fingers=(-.7, 0, .6)), *B_.hips(0, .54, .06, turn=0, lean=4, w=.4, w_turn=1),
        *B_.chest(0, 14), *B_.look("truck face"), *B_.hand("L", .25, 1.04, .50, palm=(-.3, -.6, .7), fingers=(-.1, .7, .7)),
        *B_.hand("R", -.25, 1.06, .48, palm=(.3, -.6, .7), fingers=(.1, .7, .7)), hands={"boone L": "open", "boone R": "open"})
    lean = gone.but(*B_.hips(0, .52, .10, turn=2, lean=14, w=.4, w_turn=1), *B_.chest(4, 30), *B_.look("truck face"),
        *B_.hand("L", .21, .86, .60, palm=(-.2, -.9, .3), fingers=(-.1, .3, .9)),
        *B_.hand("R", -.21, .90, .58, palm=(.2, -.9, .3), fingers=(.1, .3, .9)))
    c.key(0, M).key(12, slack, only="truck").key(12, M, only="boone").key(26, gone, only="truck").key(34, gone, only="boone").key(66, lean,
        only="boone").key(90, gone, 0)
    return c.breathe("boone", .8, 1.2).breathe("truck", 1.5, .8).thud("truck", 22, (0, 0, 3), ("arms",))
