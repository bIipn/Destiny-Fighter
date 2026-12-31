"""Poses that more than one clip begins or ends in. Everything is measured from the anchor (see src/fight/bout.h):
+Z runs from Boone to Truck; on the ground it runs from Truck's feet to his head. Boone's left is +X, Truck's left is -X."""
from functools import cache
from keypose import bend, from_clip, lying_mount, planted, solve, standing
from poses import B_, T_, rx, ry, rz
from people import J, man


@cache
def mount():
    """Boone astride, knees pinching the ribs, both palms on the big chest and his weight on them. Truck has one arm by the biceps and the
    other by the wrist, and pushes."""
    bodies = solve([*T_.hips(0, .19, -.09, turn=0, lean=-90, w=.6, w_turn=1), *T_.chest(0, -82), *T_.head(-4, -58), *T_.foot("L", -.26, -.66, turn=8),
        *T_.foot("R", .29, -.74, turn=-10), *T_.knee("L", -.24, -.44, y=.52, w=.5), *T_.knee("R", .26, -.46, y=.51, w=.5),
        *T_.elbow("R", .52, .40, .36), *T_.elbow("L", -.52, .30, .40), *T_.hand("L", -.42, .50, .50),
        *B_.hips(0, .53, .12, turn=0, lean=16, w=.4, w_turn=1), *B_.chest(0, 34), *B_.look("truck face"), *B_.hand("L", .18, .50, .46),
        *B_.hand("R", -.16, .50, .46), *B_.elbow("L", .28, .70, .35), *B_.elbow("R", -.32, .68, .38), *B_.knee("L", .345, .28, y=.24, w=.6),
        *B_.knee("R", -.35, .28, y=.25, w=.6), *B_.foot("L", .33, -.25, turn=-6, kind="laces", y=.015, w=.6),
        *B_.foot("R", -.33, -.24, turn=6, kind="laces", y=.015, w=.6),], lying_mount())
    return bodies.but(*T_.grab("R", "boone L arm", .55, w=.8, slip=.05), *T_.elbow("R", .52, .44, .34, w=.3),
        *T_.grab("L", "boone R forearm", .4, w=.8, slip=.04), *T_.elbow("L", -.52, .30, .40, w=.6),
        *B_.touch("L palm", "truck R pec", .8, slip=.02, flat=1), *B_.hand("L", fingers=(-.3, .1, 1)),
        *B_.touch("R palm", "truck L pec", .8, slip=.02, flat=1), *B_.hand("R", fingers=(.3, .1, 1)), *B_.elbow("L", .28, .70, .35, w=.6),
        *B_.elbow("R", -.32, .68, .38, w=.6), hands={"boone L": "flat", "boone R": "flat", "truck L": "grip", "truck R": "grip"})


@cache
def resting():
    """Boone flat on Truck, chest to chest, his head beside Truck's, both hands wide on the gravel. Truck has him round the ribs."""
    return mount().but(*B_.hips(0, .415, -.16, turn=0, lean=76, w=.5, w_turn=1), *B_.chest(-2, 88), *B_.head(34, 84, w=.7),
        *B_.touch("chest", "truck chest", 1.0, slip=.10, flat=0), *B_.post("L", .50, .60, fingers=(.7, 0, .7)), *B_.elbow("L", .46, .34, .42),
        *B_.post("R", -.50, .58, fingers=(-.7, 0, .7)), *B_.elbow("R", -.46, .34, .40), *B_.knee("L", .36, .16, y=.2, w=.5),
        *B_.knee("R", -.36, .16, y=.2, w=.5), *B_.foot("L", .32, -.40, turn=-8, kind="laces", w=.5),
        *B_.foot("R", -.32, -.40, turn=8, kind="laces", w=.5), *T_.head(-26, -80), *T_.touch("R palm", "boone L side", .6, slip=.05),
        *T_.touch("L palm", "boone R side", .6, slip=.05), hands={"boone L": "flat", "boone R": "flat", "truck L": "cup", "truck R": "cup"},
        loose=1.6)


@cache
def arms_ahead():
    """Only good for its arms: half bent, out in front, nothing wound up. Start from these (pose.like) when an arm would otherwise settle
    the wrong way round."""
    p = standing()
    for i, w in enumerate(("boone", "truck")):
        for q in "LR": p.R[i, J[f"{q} UpperArm"]] = rx(-80); p.R[i, J[f"{q} Forearm"]] = bend(man(w), f"{q} Forearm", 50)
    return p


@cache
def arms_free():
    """The mount with Truck's arms up in the air, touching nothing: a good place to start looking when they have to go somewhere else."""
    return mount().but(*T_.hand("L", -.46, .62, .66, palm=(.7, -.3, -.5), fingers=(0, .9, .3)), *T_.elbow("L", -.50, .32, .52),
        *T_.hand("R", .52, .60, .62, palm=(-.7, -.3, -.5), fingers=(0, .9, .3)), *T_.elbow("R", .52, .30, .50),
        hands={"truck L": "open", "truck R": "open"})


@cache
def face_off(gap=1.30):
    """Both in the stance the rest of the game uses, `gap` apart. Taken from the first frame of their own stance clips, so a clip that
    starts or ends here fits."""
    p = standing(gap)
    for i, w in enumerate(("boone", "truck")):
        root, R = from_clip(w, w + "/stance")
        turn = ry(180.0 * i)
        p.R[i] = R
        p.R[i, 0] = turn @ R[0]
        p.root[i] = turn @ root + [0, 0, gap * i]
    p.holds = [h for i, w in enumerate(("boone", "truck")) for h in planted(w, i, p.root[i], p.R[i])]
    p.hands = {(w, s): "fist" if w == "boone" else "loose fist" for w in ("boone", "truck") for s in "LR"}
    return p


def stances(zb, zt):
    """The same two stances, standing somewhere else."""
    return face_off(round(zt - zb, 4)).moved(z=zb)


@cache
def tipped(d):
    """The top of the bridge: Boone well past balance, and Truck still has hold of the arm he would catch himself with. d = -1 to his left
    (+X), +1 to his right;
    Truck's holding arm on the right starts from the left one in a mirror, so that both look alike."""
    k = -d; s, o = ("L", "R") if d < 0 else ("R", "L"); ts, to = ("R", "L") if d < 0 else ("L", "R"); M = mount()
    return M.but(*T_.hips(.10 * k, .46, -.14, turn=0, lean=-72, roll=-34 * k), *T_.chest(0, -82, 0, -34 * k), *T_.head(-10 * k, -58),
        *T_.down(f"{ts} shoulder blade"),  *T_.foot(ts, .24 * k, -.46, turn=-6 * k), *T_.foot(to, -.20 * k, -.42, turn=6 * k, kind=.5),
        *T_.grab(ts, f"boone {s} forearm", .45), *T_.elbow(ts, .60 * k, .28, .36, w=.4),
        *T_.hand(to, -.30 * k, .74, .30, palm=(k, 0, 0), fingers=(0, .9, .2)), *B_.hips(.30 * k, .68, .16, turn=8 * d, lean=34, tip=48 * k),
        *B_.chest(6 * d, 40, 56 * k), *B_.head(-12 * k, 10, 18 * k), *B_.foot(s, .40 * k, -.24, turn=-14 * k, kind=1.6, w=.6),
        *B_.knee(s, .46 * k, .16, y=.12, w=.6), *B_.ankle(o, -.16 * k, .66, -.18, toe=(-.2 * k, -.2, -1)), *B_.knee(o, -.06 * k, .22, y=.80),
        *B_.hand(s, .76 * k, .50, .56, palm=(.3 * k, -.9, 0), fingers=(.7 * k, -.2, .6)),
        *B_.hand(o, .02 * k, .92, .66, palm=(.2 * k, -.8, .3), fingers=(.3 * k, 0, .9)), drop=("boone L knee", "boone R knee"),
        hands={f"boone {s}": "open", f"boone {o}": "open", f"truck {to}": "open"}, loose=1.6,
        base=M.like(tipped(-1).mirror(), f"truck {ts} arm") if d > 0 else None)


@cache
def scattered(d):
    """After the throw: both on hands and knees, a body length apart."""
    k = -d; base = standing(1.0); t = T_.frame(-.16 * k, .52, -78 * k)
    for i, (w, z) in enumerate((("boone", -.45), ("truck", .45))):
        base.root[i] = [(.95 if i == 0 else -.16) * k, .48, z * (.8 if i == 0 else 1.1)]
        base.R[i, 0] = base.R[i, 0] @ ry(0 if i == 0 else t.turn) @ rx(70)
        for q in "LR":
            base.R[i, J[f"{q} Thigh"]] = bend(man(w), f"{q} Thigh", 90, 8)
            base.R[i, J[f"{q} Calf"]] = bend(man(w), f"{q} Calf", 90)
            base.R[i, J[f"{q} UpperArm"]] = rx(-85)
            base.R[i, J[f"{q} Forearm"]] = bend(man(w), f"{q} Forearm", 20)
    return solve([*B_.hips(.98 * k, .52, -.62, turn=-28 * k, lean=62), *B_.chest(-30 * k, 58), *B_.look("truck face"),
        *B_.knee("L", .98 * k + .16, -.62), *B_.knee("R", .98 * k - .16, -.62), *B_.foot("L", 1.10 * k + .12, -1.02, turn=-14 * k, kind="toes"),
        *B_.foot("R", 1.10 * k - .16, -1.0, turn=-14 * k, kind="toes"), *B_.post("L", .72 * k + .20, -.10, fingers=(-.2 * k, 0, 1)),
        *B_.post("R", .72 * k - .22, -.12, fingers=(-.3 * k, 0, 1)), *T_.hips(*t(0, .56, 0), turn=t.turn, lean=60), *T_.chest(t.turn + 16 * k, 58),
        *T_.look("boone face", .7), *T_.knee("L", *t(.18, 0, .02)[::2]), *T_.knee("R", *t(-.18, 0, .0)[::2]),
        *T_.foot("L", *t(.18, 0, -.42)[::2], turn=t.turn, kind="toes"), *T_.foot("R", *t(-.18, 0, -.44)[::2], turn=t.turn, kind="toes"),
        *T_.post("L", *t(.25, 0, .60)[::2], fingers=t.way(-.1, 0, 1)), *T_.post("R", *t(-.25, 0, .58)[::2], fingers=t.way(.1, 0, 1)),], base,
        hands={("boone", "L"): "flat", ("boone", "R"): "flat", ("truck", "L"): "flat", ("truck", "R"): "flat"}, loose=2)


@cache
def tapping():
    """Boone tall, right elbow cocked by his ear, his other hand on the chest. Truck hides behind his left forearm, on the side the elbow
    will come from; his right hand is over the gravel."""
    M = mount()
    return M.but(*B_.hips(.0, .54, .06, turn=-10, lean=6, w=.4, w_turn=1), *B_.chest(-26, 12), *B_.look("truck face"),
        *B_.hand("R", -.20, 1.24, .22, palm=(.9, .1, .2), fingers=(.1, .8, -.3)), *B_.elbow("R", -.46, 1.12, .08, w=1.6),
        *B_.touch("L palm", "truck chest", .8, slip=.02), *T_.hips(0, .19, -.10, turn=0, lean=-90, roll=-4, w=.5, w_turn=1), *T_.chest(-4, -84),
        *T_.head(-18, -78), *T_.hand("L", .12, .48, .86, palm=(0, -.9, .4), fingers=(.95, 0, .3)), *T_.elbow("L", -.22, .47, .76, w=1.4),
        *T_.hand("R", .80, .16, .40, palm=(0, -1, 0), fingers=(.9, -.1, .2)),
        hands={"boone R": "fist", "boone L": "flat", "truck L": "claw", "truck R": "flat"}, base=arms_free())


@cache
def choke():
    """Standing front headlock. Truck has turned his right side in, so that his belly is out of the way: Boone's head is clamped under that
    armpit, the forearm runs under
    the throat and the left hand closes the lock. Boone is bent double, one hand on the wrist at his throat, the other prying at the arm
    that closes it."""
    base = standing(.75); base.R[0, J["Bip01"]] = rx(55); base.root[0] = [.16, .80, -.16]
    for q in "LR":
        base.R[0, J[f"{q} Thigh"]] = bend(man("boone"), f"{q} Thigh", 70, 6)
        base.R[0, J[f"{q} Calf"]] = bend(man("boone"), f"{q} Calf", 25)
        base.R[1, J[f"{q} UpperArm"]] = rx(-30)
        base.R[1, J[f"{q} Forearm"]] = bend(man("truck"), f"{q} Forearm", 80)
    bodies = solve([*B_.hips(.16, .80, -.16, turn=0, lean=42), *B_.chest(4, 50), *B_.head(6, 78, w=.8), *B_.foot("L", .30, .00, turn=8),
        *B_.foot("R", -.06, -.40, turn=-14, kind=.5), *B_.elbow("L", .44, .78, .18), *B_.elbow("R", -.12, .74, .10),
        *B_.hand("L", .26, .82, .36, w=.5), *B_.hand("R", .02, .80, .36, w=.5), *T_.hips(-.12, .85, .80, turn=26, lean=28), *T_.chest(26, 50, -8),
        *T_.head(-6, 20), *T_.foot("L", -.30, .58, turn=22), *T_.foot("R", .18, 1.00, turn=-6),
        *T_.touch("R armpit", "boone nape", 1.0, slip=.06, flat=0), *T_.elbow("R", .40, 1.00, .40),
        *T_.hand("R", .04, .98, .38, palm=(0, .2, 1), w=.8), *T_.elbow("L", -.40, 1.10, .56, w=.5), *T_.hand("L", -.14, .92, .40, w=.6)], base,
        loose=1.6)
    return bodies.but(*T_.touch("R thumb side forearm", "boone throat", 1.2, slip=.03, flat=.3), *T_.elbow("R", .28, .98, .42),
        *T_.touch("L palm", "truck R knuckles", .8, slip=.03), *T_.elbow("L", -.36, .94, .64, w=.8),
        *B_.grab("L", "truck R forearm", .72, w=.9, slip=.05), *B_.elbow("L", .42, .74, .16, w=.6),
        *B_.grab("R", "truck L forearm", .70, w=.9, slip=.05), *B_.elbow("R", -.17, .70, .11, w=.5),
        hands={"boone L": "grip", "boone R": "grip", "truck L": "cup", "truck R": "fist"}, loose=1.6)


@cache
def clinch():
    """Truck hangs on the back of the neck with both forearms and leans. Boone has one arm by the biceps, the other hand pushes against the
    side of the belly; his back is going."""
    return solve([*B_.hips(.0, .79, -.10, turn=-10, lean=20), *B_.chest(-4, 44), *B_.head(10, 34, w=.6), *B_.foot("L", .12, .14, turn=-4),
        *B_.foot("R", -.18, -.42, turn=-30, kind=.4), *B_.grab("L", "truck R arm", .7, w=.7, slip=.05),
        *B_.touch("R palm", "truck L belly", .7, slip=.05), *B_.elbow("L", .30, 1.00, .12, w=.5), *B_.elbow("R", -.32, .84, .12, w=.6),
        *T_.hips(.02, .89, .62, turn=-6, lean=16), *T_.chest(0, 34), *T_.head(-16, 36, w=.7), *T_.foot("L", -.18, .36, turn=0),
        *T_.foot("R", .22, .94, turn=-26, kind=.3), *T_.touch("R palm", "boone nape", .7, slip=.04),
        *T_.touch("L palm", "boone R trap", .7, slip=.05), *T_.elbow("L", -.32, 1.22, .28), *T_.elbow("R", .32, 1.24, .30),], standing(.62),
        hands={("boone", "L"): "grip", ("boone", "R"): "cup", ("truck", "L"): "cup", ("truck", "R"): "cup"}, loose=1.6)


@cache
def risen():
    """After the release: Boone on his feet by Truck's left hip, looking down at him. Truck flat, a forearm over his eyes."""
    base = lying_mount().like(tapping(), "truck R arm")
    up = standing()
    base.root[0] = [-.74, .88, -.36]
    base.R[0] = up.R[0]
    base.R[0, 0] = ry(48)
    f = B_.frame(-.74, -.36, 48)
    return solve([*B_.hips(-.74, .87, -.36, turn=48, lean=5), *B_.chest(46, 12), *B_.look("truck face"), *B_.foot("L", *f(.13, 0, .16)[::2], turn=44),
        *B_.foot("R", *f(-.14, 0, -.10)[::2], turn=66), *B_.hand("L", *f(.27, .84, .12), palm=f.way(-.8, 0, -.3), fingers=f.way(0, -1, .25)),
        *B_.hand("R", *f(-.27, .82, .06), palm=f.way(.8, 0, -.3), fingers=f.way(0, -1, .2)), *T_.hips(0, .19, -.12, turn=0, lean=-90, w_turn=1),
        *T_.chest(0, -86), *T_.head(8, -84), *T_.foot("L", -.26, -.66, turn=8), *T_.foot("R", .29, -.74, turn=-10),
        *T_.touch("L inner forearm", "truck forehead", .6, slip=.05, flat=.2), *T_.hand("R", .80, .02, .42, palm=(0, -1, 0), fingers=(.95, 0, .2)),],
        base, hands={("boone", "L"): "easy", ("boone", "R"): "easy", ("truck", "L"): "easy", ("truck", "R"): "easy"}, loose=1.6)
