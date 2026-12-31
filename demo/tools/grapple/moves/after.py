"""When it is over: the hand held out, taken or knocked away."""
import numpy as np
from clip import Clip
from moves import move
from moves.shared import arms_ahead, risen
from poses import B_, T_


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
    to chest, hands still clasped."""
    c = Clip("help_up", 330); O = offer(c);
    think = O.but(*look_at_it(), *B_.hips(-.19, .78, -1.11, turn=6, lean=27), loose=1.5)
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
    c.key(100, think).key(126, take).key(158, haul).key(188, squat).key(220, half).key(250, stagger).key(284, stand).key(330, last, 0)
    # Truck pushes off the ground; Boone's free hand goes round the elbow for a better hold
    c.via(167, "truck L arm", *T_.hand("L", -.52, .24, -.06)).via(173, "boone L arm",
        *B_.hand("L", .30, .74, -.88, palm=(-1, 0, .2), fingers=(0, .2, 1)), *B_.elbow("L", .22, .72, -1.14), hands={"boone L": "open"})
    # and later comes back round it to steady him by the chest, then by the forearm
    c.via(234, "boone L arm", *B_.hand("L", .22, 1.08, -1.37), *B_.elbow("L", .22, .95, -1.60), hands={"boone L": "open"}).via(267, "boone L arm",
        *B_.hand("L", .10, 1.28, -1.38), *B_.elbow("L", .22, 1.12, -1.58), hands={"boone L": "open"})
    return c.event("grab", 126).event("step", 24).event("step", 58).event("step", 242).breathe("truck", 1.0, 1.8).breathe("boone", 1.1, 1.2)


@move
def help_refused():
    """He looks at the hand for a long moment, swats it aside and turns his face away. Boone is left with the hand, looks at it, lets it fall."""
    c = Clip("help_refused", 300); O = offer(c)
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
    c.key(106, think).key(117, cock, .6).key(125, knock, (1.6, 1.2)).key(134, gone, (1, .4)).key(168, lift, only="truck L arm").key(186,
        away).key(228, own, .5).key(300, fall, 0)
    c.via(150, "truck L arm", *T_.hand("L", -.60, .34, .28), *T_.elbow("L", -.52, .10, .40))      # the hand leaves the gravel ...
    return c.event("hit", 125).event("step", 24).event("step", 58).thud("boone", 125, (0, 0, 4), ("arms",)).breathe("truck", 1.1,
        1.8).breathe("boone", 1.3, 1.1)
