"""The takedown. A drive, not a lift: hips under hips, both knees swept, and gravity does the rest."""
from clip import Clip
from moves import move
from moves.shared import face_off, mount
from poses import B_, T_


@move
def shot():
    """Level change, long step between his feet, left shoulder into the belt (18), head outside his left hip, hands behind the knees.
    He drives to the corner: Truck's front foot is swept back past Boone's knee (28), then both legs come off the gravel on Boone's left (30).
    Seat (47), shoulders (52, land), head. Boone comes down at his side and slides the left knee over the belly into the mount."""
    c = Clip("shot", 84); A = face_off(1.30); E = mount().moved(z=1.90)
    drop = A.but(*B_.hips(-.02, .60, .12, turn=-14, lean=22), *B_.chest(-8, 30), *B_.look("truck belt"),
        *B_.foot("L", .06, .46, turn=-4, kind=-.25, y=.05), *B_.foot("R", -.14, -.20, turn=-30, kind=.9),
        *B_.hand("L", .20, .98, .50, palm=(-.8, -.2, .3), fingers=(-.1, 0, 1)), *B_.hand("R", -.22, .96, .46, palm=(.8, -.2, .3), fingers=(.1, 0, 1)),
        *B_.elbow("L", .22, .92, .24), *B_.elbow("R", -.24, .90, .20), drop=("boone L elbow", "boone R elbow"),
        hands={"boone L": "open", "boone R": "open"})
    step = drop.but(*B_.hips(-.05, .50, .44, turn=-4, lean=34), *B_.chest(-2, 44), *B_.head(0, 4), *B_.foot("L", .02, 1.00, turn=-2),
        *B_.foot("R", -.16, -.04, turn=-14, kind=1.2), *B_.knee("R", -.15, .34, y=.14, w=.6),
        *B_.hand("L", .42, .62, 1.06, palm=(-.9, 0, .3), fingers=(-.1, -.1, 1)),
        *B_.hand("R", -.44, .62, 1.00, palm=(.9, 0, .3), fingers=(.1, -.1, 1)), *T_.hips(0, .86, 1.31, turn=-26, lean=10), *T_.chest(-16, 20),
        *T_.look("boone L trap"), *T_.hand("L", -.28, 1.17, .92, palm=(.4, -.8, -.2), fingers=(.1, -.2, -1)),
        *T_.hand("R", .22, 1.04, .98, palm=(-.4, -.8, -.2), fingers=(-.1, -.2, -1)), hands={"truck L": "open", "truck R": "open"})
    hit = step.but(*B_.hips(-.10, .49, .66, turn=2, lean=42), *B_.chest(4, 48), *B_.head(6, 8, w=.7), *B_.foot("R", -.18, .14, turn=-8, kind=1.25),
        *B_.knee("R", -.17, .52, y=.09, w=.6), *B_.touch("L shoulder", "truck belt", .9, slip=.03, flat=.1),
        *B_.grab("L", "truck R thigh", .78, w=.9, slip=.05), *B_.touch("L palm", "truck R hamstring", .7, slip=.06),
        *B_.grab("R", "truck L thigh", .78, w=.9, slip=.05), *B_.touch("R palm", "truck L hamstring", .7, slip=.06),
        *T_.hips(.0, .855, 1.36, turn=-20, lean=20), *T_.chest(-8, 38), *T_.head(0, 36),
        *T_.hand("L", -.34, 1.10, .80, palm=(.3, -.9, 0), fingers=(.1, -.4, -1)), *T_.elbow("L", -.50, 1.24, 1.06),
        *T_.hand("R", .24, .96, .84, palm=(-.3, -.9, 0), fingers=(-.1, -.4, -1)), hands={"boone L": "cup", "boone R": "cup"})
    drive = hit.but(*B_.hips(-.16, .60, .86, turn=8, lean=46), *B_.chest(10, 54), *B_.foot("R", -.36, .92, turn=-4),
        *T_.hips(.02, .87, 1.46, turn=-18, lean=20), *T_.chest(-6, 42), *T_.ankle("L", -.14, .22, 1.32, toe=(0, -.25, -1)),
        *T_.foot("R", .22, 1.54, turn=-30, kind=.3), *T_.touch("L palm", "boone mid back", .5, slip=.06),
        *T_.touch("R palm", "boone L shoulder blade", .5, slip=.06), *T_.elbow("L", -.46, 1.20, 1.14, w=.5), drop=("boone R knee",))
    stumble = drive.but(*B_.hips(-.21, .63, 1.00, turn=14, lean=54), *B_.chest(16, 62), *B_.foot("L", .00, .99, turn=0, kind=.4),
        *B_.foot("R", -.38, .94, turn=0, kind=.3), *T_.hips(.04, .85, 1.55, turn=-20, lean=8), *T_.chest(-8, 28), *T_.head(-4, 22),
        *T_.foot("L", .04, 1.44, turn=-16, kind=.9), *T_.foot("R", .24, 1.56, turn=-26, kind=.9),
        *T_.hand("R", .30, 1.26, 1.16, palm=(-.5, -.8, 0), fingers=(-.1, .1, -1)), hands={"truck R": "open"})
    lift = stumble.but(*B_.hips(-.25, .62, 1.10, turn=18, lean=62), *B_.chest(20, 70), *B_.foot("L", -.05, .99, turn=4, kind=.8),
        *B_.foot("R", -.41, .95, turn=2, kind=.6), *T_.hips(.05, .79, 1.61, turn=-20, lean=-8), *T_.chest(-6, 10), *T_.head(-2, 10),
        *T_.ankle("L", .10, .25, 1.30, toe=(.1, .3, -1)), *T_.ankle("R", .34, .26, 1.38, toe=(.1, .3, -1)),
        *T_.hand("L", -.68, 1.46, 1.44, palm=(-.2, -.6, -.7), fingers=(-.6, .7, -.3)), *T_.elbow("L", -.46, 1.50, 1.62, w=.8),
        hands={"truck L": "open"})
    trip = stumble.but(*T_.foot("L", .10, 1.50, turn=-16, kind=.9))
    off = lift.but(*T_.ankle("L", .27, .37, 1.43, toe=(.1, .3, -1)))
    # his feet pass outside Boone's knee
    outside = lift.but(*B_.hips(-.277, .597, 1.15, turn=19, lean=65), *T_.hips(.065, .757, 1.655, turn=-19, lean=-13), *T_.chest(-5, 4),
        *T_.ankle("L", .27, .43, 1.34, toe=(.15, .5, -1)), *T_.knee("L", .01, 1.24, y=.72, w=1.4), *T_.ankle("R", .43, .40, 1.34, toe=(.15, .5, -1)))
    fall = lift.but(*B_.hips(-.32, .54, 1.25, turn=22, lean=70), *B_.chest(24, 76), *B_.foot("L", -.12, 1.02, turn=8, kind=1.1),
        *B_.foot("R", -.47, .97, turn=4, kind=.8), *T_.hips(.06, .60, 1.68, turn=-18, lean=-30), *T_.chest(-4, -14), *T_.head(0, -4),
        *T_.ankle("L", .16, .44, 1.20, toe=(.2, .6, -1)), *T_.ankle("R", .42, .44, 1.26, toe=(.2, .6, -1)),
        *T_.hand("L", -.66, .96, 1.94, palm=(-.2, -.9, -.2), fingers=(-.8, .3, .4)),
        *T_.hand("R", .62, 1.22, 1.72, palm=(.3, -.5, -.8), fingers=(.6, .8, 0)), hands={"truck R": "open"})
    sit = fall.but(*B_.hips(-.40, .45, 1.42, turn=24, lean=76), *B_.chest(24, 80), *B_.foot("L", -.22, 1.20, turn=8, kind=1.2),
        *B_.foot("R", -.55, 1.02, turn=4, kind=1.0), *T_.hips(.05, .22, 1.76, turn=-12, lean=-54), *T_.chest(-2, -38), *T_.head(0, -12),
        *T_.ankle("L", .16, .54, 1.20, toe=(.2, .8, -.6)), *T_.ankle("R", .42, .54, 1.24, toe=(.2, .8, -.6)),
        *T_.hand("L", -.70, .30, 2.10, palm=(0, -1, 0), fingers=(-.7, 0, .4)), *T_.hand("R", .70, .52, 2.08, palm=(0, -1, 0), fingers=(.7, 0, .4)),
        *B_.hand("R", -.40, .30, 1.70, palm=(.2, -.9, .2), fingers=(-.2, -.2, 1)), hands={"boone R": "open"})
    land = sit.but(*B_.hips(-.42, .42, 1.55, turn=22, lean=78), *B_.chest(18, 72), *B_.look("truck chin", .6),
        *B_.foot("R", -.58, 1.12, turn=-2, kind=1.1), *B_.foot("L", -.32, 1.26, turn=4, kind=1.3),
        *B_.hand("R", -.56, .20, 1.84, palm=(0, -1, .1), fingers=(-.2, .1, 1)), *T_.hips(.03, .20, 1.78, turn=-8, lean=-86), *T_.chest(0, -84),
        *T_.head(0, -52), *T_.ankle("L", .10, .46, 1.22, toe=(.1, .8, -.6)), *T_.ankle("R", .40, .48, 1.22, toe=(.2, .8, -.6)),
        *T_.post("L", -.72, 2.18, fingers=(-.8, 0, .5)), *T_.post("R", .72, 2.18, fingers=(.8, 0, .5)),
        hands={"truck L": "flat", "truck R": "flat", "boone R": "open"})
    # The end is worked out backwards from the mount, so that both palms are planted on the chest once and stay there while the knee comes across.
    astride = E.but(*B_.hips(-.05, .64, 1.90, turn=4, lean=34), *B_.chest(3, 50), *B_.knee("R", -.38, 2.08, y=.24),
        *B_.foot("R", -.38, 1.66, turn=8, kind="laces", y=.02, w=.6), *B_.knee("L", .30, 2.10, y=.40),
        *B_.ankle("L", .12, .46, 1.76, toe=(-.3, .1, -1)), *T_.hand("L", -.52, .34, 2.30, palm=(.6, .3, -.5), fingers=(.1, .8, .3)),
        *T_.hand("R", .52, .52, 2.20, palm=(-.7, -.2, -.5), fingers=(-.1, .9, .2)), *T_.head(-2, -72), hands={"truck L": "claw", "truck R": "claw"},
        loose=1.5)
    over = astride.but(*B_.hips(-.17, .70, 1.72, turn=12, lean=52), *B_.chest(6, 64), *B_.foot("R", -.48, 1.54, turn=6, kind=1.2),
        *B_.knee("R", -.42, 1.88, y=.36, w=.6), *B_.knee("L", .05, 2.02, y=.56), *B_.ankle("L", -.28, .47, 1.80, toe=(-.6, -.2, -.7)),
        *B_.elbow("L", .22, .72, 2.10, w=.5), *B_.elbow("R", -.38, .66, 2.16, w=.5), *T_.hips(.0, .20, 1.79, turn=0, lean=-88), *T_.chest(0, -84),
        *T_.head(0, -84), *T_.ankle("L", -.15, .20, 1.08, toe=(-.1, .95, -.35), w=1.2), *T_.knee("L", -.14, 1.45, y=.33),
        *T_.hand("L", -.62, .16, 2.12), *T_.hand("R", .62, .28, 2.04), hands={"truck L": "open", "truck R": "open"},
        base=astride.like(land, "truck arms"), loose=1.5)
    slide = astride.but(*B_.hips(-.11, .69, 1.81, turn=8, lean=43), *B_.chest(5, 57), *B_.knee("L", .18, 2.09, y=.60),
        *B_.ankle("L", -.07, .60, 1.80, toe=(-.6, 0, -.8)), *B_.foot("R", -.44, 1.60, turn=6, kind=1.6), *B_.knee("R", -.41, 1.98, y=.30, w=.6),
        *T_.ankle("L", -.20, .24, 1.25, toe=(-.1, .4, -1)), *T_.knee("L", -.20, 1.46, y=.46), loose=1.5)
    # the foot comes over the belly and down on the far side
    round_far = astride.but(*B_.hips(-.02, .60, 1.96, turn=3, lean=28), *B_.knee("L", .35, 2.14, y=.40),
        *B_.ankle("L", .29, .50, 1.82, toe=(.2, -.1, -1)), loose=1.5)
    out = land.but(*B_.hand("L", .36, .56, 1.76, palm=(-.4, -.8, .4), fingers=(-.8, .2, .5)), *B_.elbow("L", .22, .76, 1.62, w=.5),
        hands={"boone L": "open"}, base=land.like(over, "boone L arm"), loose=1.6)
    arc = land.but(*B_.hips(-.32, .54, 1.59, turn=18, lean=62), *B_.chest(14, 64),
        *B_.hand("L", .30, .66, 1.94, palm=(-.1, -1, .1), fingers=(-.3, .1, .95)), *B_.elbow("L", .22, .80, 1.74, w=.5),
        *B_.knee("L", -.34, 1.86, y=.33), *B_.ankle("L", -.34, .27, 1.47), drop=("boone L shoulder",), hands={"boone L": "open"},
        base=land.like(over, "boone L arm"), loose=1.6)
    # his left leg falls long, and the knee can slide over it
    reach = land.but(*B_.hips(-.28, .62, 1.62, turn=16, lean=54), *B_.chest(12, 58), *B_.look("truck face"),
        *B_.touch("L palm", "truck R pec", .8, slip=.04, flat=.6), *B_.elbow("L", .22, .76, 2.02, w=.5),
        *B_.hand("R", -.36, .62, 2.06, palm=(.2, -1, 0), fingers=(.2, -.1, 1)), *T_.ankle("L", -.04, .27, 1.10, toe=(0, .9, -.5)),
        *T_.knee("L", -.05, 1.47, y=.43), *T_.ankle("R", .34, .34, 1.17, toe=(.2, .8, -.5)), drop=("boone L shoulder", "boone L foot"),
        hands={"boone L": "flat"}, base=land.like(over, "boone arms"), loose=1.6)
    settle = E.but(*B_.hips(.01, .53, 2.01, turn=2, lean=22, w=.4, w_turn=1), *B_.chest(2, 40), *T_.head(-6, -44), *T_.chest(0, -80))
    # his arms are flung up when the legs go, and come down after the body; Boone's knee takes its time to come over
    c.key(0, A).key(7, drop).key(13, step).key(18, hit, (1.2, .8)).key(23, drive, only="not boone R leg").key(28, trip).key(32, off,
        only="not truck L arm").key(35, lift, only="truck L arm").key(34, outside, only="truck L leg").key(39, fall,
        only="not truck L arm").key(42, fall, only="truck L arm").key(44, sit, only="boone L arm").key(47, sit,
        only="not boone L arm").key(52, land, (1.5, .3), only="not boone L arm").key(53, out, only="boone L arm").key(57, arc,
        only="boone L arm").key(55, arc, only="boone L leg").key(58, reach, only=("truck", "boone body", "boone R arm", "boone R leg")).key(62, over).key(66, slide, only=("boone", "truck L leg")).key(70, astride).key(73, round_far,
        only="boone L leg").key(78, settle).key(84, E)
    c.fall("truck", 29, 47).step("boone", "L", 3, 13, .06).step("boone", "R", 18, 27, .05).event("land", 52).event("step", 13).event("step", 26)
    c.thud("truck", 47, (6, 0, 2), ("trunk", "arms")).thud("truck", 52, (-9, 0, 3)).thud("boone", 18, (5, 0, 0), ("trunk", "head")).thud("boone", 52,
        (6, 0, 2), ("trunk", "head"))
    return c
