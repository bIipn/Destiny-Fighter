"""When it is over: the hand held out, taken or knocked away."""
import numpy as np
from clip import Clip
from keypose import from_clip, planted, solve, standing
from moves import move
from moves.shared import arms_ahead, risen
from poses import B_, T_, ry


def offer(c):
    """Both endings begin the same way: Boone walks round to Truck's feet, bends and holds out his right hand. Truck uncovers his eyes and
    looks at it."""
    R = risen(); f = B_.frame(-.52, -1.00, 28); g = B_.frame(-.20, -1.14, 8)
    walk = R.but(*B_.hips(-.60, .87, -.84, turn=30, lean=4), *B_.chest(32, 9), *B_.look("truck face"), *B_.foot("R", *f(-.12, 0, -.06)[::2], turn=26),
        *B_.foot("L", *f(.14, 0, .02)[::2], turn=30, kind=.7), *B_.hand("L", *f(.27, .86, .16), palm=f.way(-.8, 0, -.3), fingers=f.way(0, -1, .3)),
        *B_.hand("R", *f(-.27, .84, .10), palm=f.way(.8, 0, -.3), fingers=f.way(0, -1, .25)))
    out = walk.but(*B_.hips(-.19, .78, -1.12, turn=6, lean=26), *B_.chest(12, 42), *B_.look("truck face"),
        *B_.foot("L", *g(.12, 0, .14)[::2], turn=8), *B_.foot("R", *g(-.16, 0, -.14)[::2], turn=-10),
        *B_.hand("R", -.08, .73, -.50, palm=(.8, .55, 0), fingers=(.1, -.1, 1)), *B_.touch("L palm", "boone L thigh", .6, slip=.05),
        *T_.chest(0, -78), *T_.head(-6, -58), *T_.hand("L", -.40, .34, .62, palm=(.4, -.8, .2), fingers=(.5, .4, .4)), *T_.elbow("L", -.48, .10, .42),
        hands={"boone R": "open", "boone L": "cup", "truck L": "easy"}, drop=("truck L forearm",))
    c.key(0, R).key(26, walk).key(66, out); return out


def look_at_it():
    """Truck up on his left elbow, eyes on the hand."""
    return [*T_.hips(0, .19, -.12, turn=0, lean=-78, w=.7, w_turn=1), *T_.chest(4, -52), *T_.look("boone R palm"),
        *T_.elbow("L", -.42, .05, .36, w=1.6), *T_.hand("L", -.50, .03, .08, palm=(0, -1, 0), fingers=(-.2, 0, -1))]


def clasp(at, boone_elbow, truck_elbow):
    """Wrist to wrist: both right hands, thumbs up, each palm on the inside of the other man's wrist, the two forearms nearly in one line."""
    along = np.subtract(truck_elbow, boone_elbow); along = along / np.linalg.norm(along); palm = np.cross((0, 1, 0), along)
    return [*B_.touch("R palm", "truck R wrist", 1.0, slip=.01, flat=.3), *B_.place("R palm", *at), *B_.elbow("R", *boone_elbow, w=.8),
        *B_.hand("R", palm=palm, fingers=along, w=.6), *T_.touch("R palm", "boone R wrist", 1.0, slip=.01, flat=.3),
        *T_.elbow("R", *truck_elbow, w=.8), *T_.hand("R", palm=-palm, fingers=-along, w=.6)]


@move
def help_up():
    """Wrist to wrist. Boone sits back and hauls, Truck comes up in stages: elbow, seat, squat, feet. He nearly takes Boone with him. Eye
    to chest, hands still clasped, and Truck shakes them once more. (The game shows 6.2 seconds of it, so it goes on for 7.)"""
    c = Clip("help_up", 420); O = offer(c)
    # his own hand has come off the gravel, and waits
    think = O.but(*look_at_it(), *B_.hips(-.19, .78, -1.11, turn=6, lean=27), *T_.hand("R", .58, .20, .16), *T_.elbow("R", .44, .12, .32), loose=1.5)
    take = think.but(*clasp((-.02, .80, -.38), (-.26, .84, -.64), (.08, .70, -.05)), *B_.hips(-.19, .74, -1.12, turn=6, lean=36), *B_.chest(10, 50),
        *B_.look("truck face"), *T_.hips(0, .19, -.12, turn=2, lean=-66), *T_.chest(-6, -36), *T_.look("boone face"), *T_.elbow("L", -.52, .14, .30),
        *T_.post("L", -.50, .05, fingers=(-.7, 0, -.7)), hands={"boone R": "clamp", "truck R": "clamp", "truck L": "flat"},
        base=think.like(arms_ahead(), "truck R arm"), loose=1.6)
    # The clasp comes in to Boone's own hip as he sits back; his left hand joins it, and later steadies Truck by the arm.
    haul = take.but(*B_.hips(-.21, .62, -1.36, turn=6, lean=10), *B_.chest(8, 18), *B_.head(6, 12),
        *clasp((-.05, .82, -.88), (-.34, .84, -1.12), (.16, .70, -.56)), *B_.grab("L", "truck R forearm", .35, w=.8, slip=.04),
        *B_.elbow("L", .10, .74, -1.00, w=.9), *T_.hips(0, .18, -.16, turn=0, lean=-14), *T_.chest(4, 8), *T_.look("boone R wrist"),
        *T_.foot("L", -.24, -.60, turn=8), *T_.foot("R", .26, -.62, turn=-10), *T_.post("L", -.50, .05, fingers=(-.7, 0, -.7)),
        hands={"boone L": "clamp"}, loose=1.6)
    squat = haul.but(*B_.hips(-.24, .60, -1.54, turn=6, lean=0), *B_.chest(8, 6), *clasp((-.12, .80, -1.17), (-.46, .78, -1.36), (.14, .70, -.98)),
        *B_.grab("L", "truck R arm", .8, w=.8, slip=.04), *B_.elbow("L", .20, .72, -1.24, w=.8), *T_.hips(0, .40, -.42, turn=4, lean=36),
        *T_.chest(12, 50), *T_.look("boone belt"), *T_.touch("L palm", "truck L knee", .7, slip=.06), hands={"truck L": "cup"}, loose=1.6)
    half = squat.but(*B_.hips(-.26, .70, -1.62, turn=6, lean=2), *B_.chest(6, 10), *clasp((-.16, .92, -1.34), (-.52, .92, -1.52), (.14, .84, -1.16)),
        *B_.grab("L", "truck R arm", .7, w=.8, slip=.05), *B_.elbow("L", .20, .86, -1.42, w=.7), *T_.hips(.02, .66, -.64, turn=6, lean=46),
        *T_.chest(12, 54), *T_.look("boone chest"), *T_.touch("L palm", "truck L thigh", .7, slip=.06))
    stagger = half.but(*B_.hips(-.22, .82, -1.66, turn=4, lean=-2), *B_.chest(4, 0), *B_.look("truck chin"),
        *clasp((-.14, 1.06, -1.38), (-.48, 1.06, -1.60), (.22, .98, -1.10)), *B_.touch("L palm", "truck R pec", .8, slip=.05),
        *B_.elbow("L", .16, 1.12, -1.44, w=.6), *B_.foot("R", -.40, -1.90, turn=-20, kind=.2), *T_.hips(.0, .87, -.84, turn=6, lean=16),
        *T_.chest(10, 22), *T_.look("boone face"), *T_.hand("L", -.46, 1.00, -.94, palm=(.3, -.9, 0), fingers=(-.2, -.1, -1)),
        hands={"boone L": "flat", "truck L": "open"})
    stand = stagger.but(*B_.hips(-.16, .86, -1.58, turn=6, lean=3), *B_.chest(6, 5), *B_.look("truck face"), *B_.foot("L", -.02, -1.44, turn=4),
        *B_.foot("R", -.32, -1.70, turn=-22), *clasp((-.08, 1.10, -1.28), (-.42, 1.10, -1.46), (.34, 1.08, -.94)),
        *B_.grab("L", "truck R forearm", .25, w=.8, slip=.05), *B_.elbow("L", .20, 1.06, -1.42, w=.6), *T_.hips(.0, .93, -.80, turn=4, lean=3),
        *T_.chest(6, 7), *T_.look("boone face"), *T_.foot("L", -.20, -.88, turn=6), *T_.foot("R", .20, -.72, turn=-14),
        *T_.hand("L", -.40, .88, -.86, fingers=(0, -1, -.2)), hands={"truck L": "easy", "boone L": "cup"})
    last = stand.but(*B_.hips(-.16, .865, -1.56, turn=6, lean=2), *T_.hips(.01, .93, -.81, turn=4, lean=4), *T_.chest(6, 9))
    thanks = last.but(*clasp((-.08, 1.04, -1.28), (-.42, 1.05, -1.46), (.34, 1.02, -.94)), *B_.hips(-.16, .86, -1.56, turn=5, lean=4),
        *T_.hips(.02, .925, -.82, turn=5, lean=6), *T_.chest(8, 15))
    c.key(100, think).key(126, take).key(158, haul).key(188, squat).key(220, half).key(250, stagger).key(284, stand).key(322, last).key(340,
        thanks).key(362, last).key(420, stand, 0)
    # Truck pushes off the ground; Boone's free hand goes round the elbow for a better hold
    c.via(167, "truck L arm", *T_.hand("L", -.52, .24, -.06)).via(173, "boone L arm",
        *B_.hand("L", .30, .74, -.88, palm=(-1, 0, .2), fingers=(0, .2, 1)), *B_.elbow("L", .22, .72, -1.14), hands={"boone L": "open"})
    # and later comes back round it to steady him by the chest, then by the forearm
    c.via(234, "boone L arm", *B_.hand("L", .22, 1.08, -1.37), *B_.elbow("L", .22, .95, -1.60), hands={"boone L": "open"}).via(267, "boone L arm",
        *B_.hand("L", .10, 1.28, -1.38), *B_.elbow("L", .22, 1.12, -1.58), hands={"boone L": "open"})
    return c.event("grab", 126).event("step", 24).event("step", 58).event("step", 242).breathe("truck", 1.0, 1.8).breathe("boone", 1.1, 1.2)


@move
def help_refused():
    """He looks at the hand for a long moment, swats it aside and turns his face away. Boone is left with the hand, looks at it, lets it
    fall, and cannot look at him any longer. (The game shows 7 seconds of it.)"""
    c = Clip("help_refused", 440); O = offer(c)
    think = O.but(*look_at_it(), *B_.hips(-.19, .78, -1.11, turn=6, lean=27), loose=1.5)
    cock = think.but(*T_.hand("R", -.10, .60, .10, palm=(-.2, .1, 1), fingers=(-.7, .7, 0)), *T_.elbow("R", .22, .52, .16), *T_.chest(12, -50, 0, 8),
        hands={"truck R": "easy"})
    knock = cock.but(*T_.hand("R", -.125, .73, -.43, part="back of hand", palm=(-1, 0, 0), fingers=(.1, .2, -1), w=1.4),
        *T_.hips(0, .19, -.12, turn=0, lean=-64), *T_.chest(4, -20, 0, -6), *T_.look("boone R palm"), hands={"truck R": "open"}, loose=1.6)
    gone = knock.but(*B_.hand("R", .26, .96, -.78, palm=(.5, .3, .6), fingers=(.8, .3, .4)), *B_.hips(-.18, .82, -1.14, turn=8, lean=16),
        *B_.chest(18, 26), *T_.hand("R", .52, .62, -.12, palm=(-.3, -.6, -.6), fingers=(.8, .4, -.4)), *T_.chest(-8, -52, 0, -12), *T_.head(14, -56),
        loose=1.6)
    away = gone.but(*B_.hips(-.20, .86, -1.18, turn=6, lean=6), *B_.chest(8, 14), *B_.look("truck face"),
        *B_.hand("R", -.36, 1.00, -.80, palm=(.3, .9, .2), fingers=(.3, .1, 1)),
        *B_.hand("L", .08, .86, -1.04, palm=(-.8, 0, -.2), fingers=(0, -1, .3)), *T_.hips(.0, .19, -.12, turn=0, lean=-90, roll=12, w_turn=1),
        *T_.chest(2, -86, 0, 14), *T_.head(44, -84), *T_.touch("L inner forearm", "truck forehead", .5, slip=.05, flat=.2),
        *T_.hand("R", .52, .03, .02, palm=(-.2, .9, 0), fingers=(.8, 0, -.6)), hands={"truck R": "easy", "boone L": "easy", "boone R": "easy"},
        loose=1.6)
    # ... and swings up over the chest to his eyes
    lift = away.but(*T_.hand("L", -.18, .72, .68), *T_.elbow("L", -.30, .48, .52), drop=("truck L forearm",))
    own = away.but(*B_.look("boone R palm"), *B_.hand("R", -.30, 1.05, -.82, palm=(.2, .9, -.3), fingers=(.6, .2, .8)), *B_.chest(6, 18),
        hands={"boone R": "open"})
    fall = own.but(*B_.hips(-.20, .87, -1.18, turn=6, lean=3), *B_.chest(8, 8), *B_.look("truck face"),
        *B_.hand("R", -.50, .84, -1.08, palm=(.8, 0, -.2), fingers=(0, -1, .3)), hands={"boone R": "easy"})
    aside = fall.but(*B_.hips(-.20, .865, -1.19, turn=8, lean=2), *B_.chest(14, 9), *B_.head(44, 22))
    c.key(106, think).key(117, cock, .6).key(125, knock, (1.6, 1.2)).key(134, gone, (1, .4)).key(168, lift, only="truck L arm").key(186,
        away).key(228, own, .5).key(290, fall).key(340, fall).key(392, aside, .6).key(440, aside, 0)
    c.via(150, "truck L arm", *T_.hand("L", -.60, .34, .28), *T_.elbow("L", -.52, .10, .40))      # the hand leaves the gravel ...
    return c.event("hit", 125).event("step", 24).event("step", 58).thud("boone", 125, (0, 0, 4), ("arms",)).breathe("truck", 1.1,
        1.8).breathe("boone", 1.3, 1.1)


def spent():
    """Nobody went down: both are on their feet, 1.5 m apart, with nothing left. Truck is bent over his knees, Boone has a hand on his hip."""
    p = standing(1.5); p.root[:, 2] -= .75
    root, R = from_clip("truck", "truck/winded_loop"); p.R[1] = R; p.R[1, 0] = ry(180.0) @ R[0]; p.root[1] = ry(180.0) @ root + [0, 0, .75]
    return solve([*planted("truck", 1, p.root[1], p.R[1]), *T_.hips(*p.root[1], turn=0, lean=46), *T_.chest(0, 74), *T_.head(0, 58),
        *T_.touch("L palm", "truck L thigh", .7, slip=.10), *T_.touch("R palm", "truck R thigh", .7, slip=.10),
        *B_.hips(0, .85, -.78, turn=2, lean=12), *B_.chest(3, 24), *B_.head(0, 26), *B_.foot("L", .12, -.72, turn=8),
        *B_.foot("R", -.15, -.86, turn=-16), *B_.touch("L palm", "boone L hip", .7, slip=.05), *B_.elbow("L", .42, 1.02, -.92),
        *B_.hand("R", -.27, .84, -.66, palm=(.8, 0, -.3), fingers=(0, -1, .3))], p,
        hands={"boone L": "cup", "boone R": "easy", "truck L": "cup", "truck R": "cup"})


def shake(x, y, z, boone_elbow, truck_elbow):
    """A plain handshake at this spot: palm on palm, thumbs up, the fingers round the edge of the other man's hand."""
    return [*B_.touch("R palm", "truck R palm", 1.0, slip=.01, flat=.6), *B_.place("R palm", x, y, z), *B_.elbow("R", *boone_elbow, w=.8),
        *B_.hand("R", palm=(1, -.15, 0), fingers=(.05, -.25, 1), w=.7), *T_.elbow("R", *truck_elbow, w=.8),
        *T_.hand("R", palm=(-1, -.15, 0), fingers=(-.05, -.25, -1), w=.7)]


@move
def handshake():
    """Boone holds out his hand anyway. Truck looks at it, looks up at him, and takes it. One pump, and a heavy hand on the shoulder. Then
    they let go and step back."""
    c = Clip("handshake", 300); P = spent()
    out = P.but(*B_.hips(.0, .85, -.62, turn=6, lean=12), *B_.chest(12, 20), *B_.look("truck face"), *B_.foot("L", .10, -.46, turn=4),
        *B_.hand("R", -.06, 1.08, -.14, palm=(.9, .45, 0), fingers=(.05, .05, 1)), *B_.elbow("R", -.25, 1.05, -.42, w=.7),
        *B_.hand("L", .27, .86, -.52, palm=(-.8, 0, -.3), fingers=(0, -1, .25)), hands={"boone R": "open", "boone L": "easy"})
    sees = out.but(*T_.chest(0, 62), *T_.look("boone R palm"), *T_.hips(.01, .80, .84, turn=0, lean=40))
    up = sees.but(*T_.hips(.01, .85, .78, turn=2, lean=28), *T_.chest(4, 44), *T_.look("boone face"))
    take = up.but(*shake(.0, 1.12, -.13, (-.25, 1.05, -.40), (.30, 1.12, .16)), *B_.hips(.0, .85, -.60, turn=8, lean=14), *B_.chest(14, 22),
        *T_.hips(.0, .92, .50, turn=6, lean=14), *T_.chest(14, 24), *T_.look("boone R palm", .6), *T_.foot("L", -.18, .34, turn=4),
        *T_.hand("L", -.38, .86, .40, palm=(.8, 0, .2), fingers=(0, -1, -.3)), hands={"boone R": "grip", "truck R": "grip", "truck L": "easy"},
        base=up.like(arms_ahead(), "truck R arm"), loose=1.6)
    rise = take.but(*shake(.0, 1.18, -.13, (-.25, 1.09, -.40), (.30, 1.16, .16)), *T_.look("boone face"))
    fall = take.but(*shake(.0, 1.05, -.13, (-.25, 1.01, -.40), (.30, 1.06, .16)), *T_.look("boone face"), *T_.chest(14, 26))
    level = take.but(*T_.look("boone face"), *T_.hips(.0, .93, .48, turn=6, lean=10), *T_.chest(12, 18))
    # his left hand goes out to the side and comes down on the shoulder
    wind = level.but(*T_.hips(.0, .92, .40, turn=0, lean=12), *T_.chest(-4, 20), *T_.foot("R", .20, .24, turn=-10),
        *T_.hand("L", -.52, 1.46, .00, palm=(.7, -.6, 0), fingers=(.1, .2, -1)), *T_.elbow("L", -.52, 1.26, .20), hands={"truck L": "open"},
        base=level.like(arms_ahead(), "truck L arm"), loose=1.6)
    clap = wind.but(*T_.hips(-.01, .91, .34, turn=-8, lean=16), *T_.chest(-14, 26), *T_.touch("L palm", "boone R shoulder", 1.0, slip=.03),
        *T_.elbow("L", -.46, 1.24, .06, w=.6), hands={"truck L": "cup"}, loose=1.6)
    heavy = clap.but(*B_.hips(.0, .835, -.60, turn=4, lean=15), *B_.chest(6, 25, -4), *T_.chest(-14, 28), *T_.look("boone face"),
        *shake(.0, 1.08, -.13, (-.25, 1.02, -.40), (.30, 1.08, .14)))
    loose = heavy.but(*B_.hips(.0, .85, -.63, turn=4, lean=9), *B_.chest(6, 15), *B_.hand("R", -.20, .94, -.28, palm=(.8, -.2, 0), fingers=(.05, -.6, .8)),
        *T_.hand("R", .26, .98, .12, palm=(-.8, -.2, 0), fingers=(-.05, -.6, -.8)), *T_.hand("L", -.36, 1.10, .02, palm=(.6, -.6, 0),
        fingers=(.1, -.5, -1)), *T_.elbow("L", -.44, 1.08, .32), *T_.hips(.0, .93, .42, turn=0, lean=8), *T_.chest(-2, 14),
        hands={"boone R": "open", "truck R": "open", "truck L": "open"}, drop=("truck R elbow", "boone R elbow"), loose=1.6)
    apart = loose.but(*B_.hips(.0, .865, -.76, turn=2, lean=4), *B_.chest(3, 10), *B_.foot("L", .12, -.72, turn=8),
        *B_.hand("R", -.27, .84, -.68, palm=(.8, 0, -.3), fingers=(0, -1, .3)), *T_.hips(.0, .93, .82, turn=2, lean=4), *T_.chest(2, 9),
        *T_.foot("L", -.19, .72, turn=8), *T_.foot("R", .20, .90, turn=-16), *T_.hand("R", .38, .88, .74, palm=(-.8, 0, .2), fingers=(0, -1, -.3)),
        *T_.hand("L", -.38, .88, .70, palm=(.8, 0, .2), fingers=(0, -1, -.3)), hands={"truck L": "easy", "truck R": "easy", "boone R": "easy"},
        drop=("truck L elbow",), loose=1.6)
    c.key(0, P).key(36, out, (1, .4), only="boone").key(34, P, only="truck").key(50, sees, .7, only="truck").key(72, up, .7, only="truck")
    c.key(84, out, only="boone").key(102, take).key(110, rise).key(118, fall).key(126, level).key(145, wind, only="truck").key(156, clap,
        (1.6, .4), only="truck").key(156, level, only="boone").key(164, heavy).key(180, heavy).key(204, loose).key(262, apart).key(300, apart, 0)
    return c.event("step", 26).event("step", 98).event("grab", 102).event("clap", 156).thud("boone", 156, (3, 0, 3), ("trunk", "head")).breathe(
        "truck", 1.0, 1.9).breathe("boone", 1.15, 1.3)
