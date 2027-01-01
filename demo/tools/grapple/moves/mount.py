"""Boone on top."""
from clip import Clip
from moves import move
from moves.shared import mount, resting
from poses import B_, T_


@move
def mount_loop():
    """Two tired men. Truck heaves his chest up and pushes at the arms, gets nowhere; Boone rides it and settles his weight again."""
    c = Clip("mount_loop", 120, loop=True); M = mount()
    push = M.but(*B_.hips(.02, .555, .10, turn=3, lean=12, tip=-4, w=.4, w_turn=1), *B_.chest(5, 26, -4),
        *T_.hips(.01, .19, -.12, turn=0, lean=-93, roll=4, w=.5, w_turn=1), *T_.chest(0, -79, roll=5), *T_.head(-10, -50))
    settle = M.but(*B_.hips(-.02, .515, .13, turn=-3, lean=18, tip=4, w=.4, w_turn=1), *B_.chest(-5, 40, 5), *T_.head(10, -70))
    c.key(0, M).key(34, push).key(80, settle).key(120, M)
    c.breathe("boone", 1.0, 1.0).breathe("truck", 1.0, 1.25, .5)
    c.shake("truck", "arms", 10, 60, .5).shake("boone", "arms", 14, 64, .35)
    return c


@move
def rest_loop():
    """Chest to chest, his head beside Truck's, arms wide, all his weight in the hips. Buying time."""
    R = resting(); up = R.but(*B_.hips(.01, .425, -.155, turn=2, lean=75, w=.4, w_turn=1), *B_.chest(-1, 87), *T_.chest(0, -80), *T_.head(-22, -76))
    c = Clip("rest_loop", 120, loop=True); c.key(0, R).key(56, up).key(120, R).breathe("boone", 2.0, 1.6).breathe("truck", 2.0, 1.8, .5); return c


@move
def rest_in():
    """From riding to resting: one hand after the other goes from the chest over Truck's shoulder to the gravel, the knees scoot back and
    the chest comes down with it. Truck's hands lose the arms and find the ribs."""
    M = mount(); R = resting(); c = Clip("rest_in", 30)
    half = M.but(*B_.hips(.01, .50, -.02, turn=4, lean=44, tip=-4, w=.5, w_turn=1), *B_.chest(6, 60, -5), *B_.head(14, 66, w=.7), *B_.post("L", .50, .60, fingers=(.7, 0, .7)),
        *B_.elbow("L", .46, .40, .44), *B_.knee("L", .36, .16, y=.22, w=.5), *B_.foot("L", .32, -.40, turn=-8, kind="laces", w=.5),
        *T_.hand("R", .50, .62, .28), *T_.elbow("R", .54, .30, .42), *T_.chest(0, -82), *T_.head(-14, -68), hands={"truck R": "open"}, loose=1.6)
    low = R.but(*B_.hips(0, .455, -.11, turn=1, lean=64, w=.5, w_turn=1), *B_.chest(0, 78), *B_.head(28, 78, w=.7), *T_.hand("L", -.50, .56, .24), *T_.elbow("L", -.54, .28, .40),
        *T_.hand("R", .44, .54, .10), *T_.elbow("R", .52, .28, .34), drop=("boone chest",), hands={"truck L": "open", "truck R": "open"}, loose=1.6, base=half)
    c.key(0, M).key(13, half, only="not boone R arm").key(9, M, only="boone R arm").key(21, low).key(30, R)
    c.via(7, "boone L arm", *B_.hand("L", .33, .62, .66), *B_.elbow("L", .38, .80, .42), hands={"boone L": "open"})
    c.via(15, "boone R arm", *B_.hand("R", -.36, .44, .68), *B_.elbow("R", -.42, .60, .44), hands={"boone R": "open"})
    return c.thud("boone", 26, (2, 0, 0), ("trunk", "head")).thud("truck", 26, (-3, 0, 0), ("trunk", "head"))


@move
def rest_out():
    """And up again: he pushes himself off the gravel, one hand after the other goes back on the chest, the hips ride forward. Truck gets
    hold of the arms again."""
    M = mount(); R = resting(); c = Clip("rest_out", 28)
    push = R.but(*B_.hips(0, .50, -.03, turn=-2, lean=40, w=.5, w_turn=1), *B_.chest(-2, 54), *B_.look("truck face"), *B_.elbow("L", .44, .42, .46), *B_.elbow("R", -.44, .42, .44),
        *B_.knee("L", .345, .28, y=.24, w=.6), *B_.foot("L", .33, -.25, turn=-6, kind="laces", y=.015, w=.6), *T_.hand("R", .46, .58, .16), *T_.elbow("R", .52, .30, .38),
        *T_.hand("L", -.46, .52, .14), *T_.elbow("L", -.54, .28, .40), *T_.head(-12, -68), drop=("boone chest",), hands={"truck L": "open", "truck R": "open"}, loose=1.6)
    up = M.but(*B_.hips(-.01, .52, .07, turn=-3, lean=24, tip=3, w=.5, w_turn=1), *B_.chest(-6, 42, 4), *B_.post("R", -.50, .58, fingers=(-.7, 0, .7)), *B_.elbow("R", -.42, .44, .42),
        *T_.hand("L", -.52, .56, .30), *T_.elbow("L", -.55, .30, .42), hands={"truck L": "open"}, loose=1.6)
    c.key(0, R).key(9, push).key(18, up).key(28, M)
    c.via(13, "boone L arm", *B_.hand("L", .36, .56, .68), *B_.elbow("L", .42, .72, .44), hands={"boone L": "open"})
    c.via(23, "boone R arm", *B_.hand("R", -.33, .58, .64), *B_.elbow("R", -.40, .74, .42), hands={"boone R": "open"})
    return c


def rest_elbow(d):
    """The same elbow from lying on him, for the game to play instead when he was resting: one hand stays on the gravel and carries him, the
    chest comes up just far enough, the elbow is there at the same frame (11); then he climbs back into the saddle. d = -1 left, +1 right."""
    k = -d; s, g, h = ("L", "R", "L") if d < 0 else ("R", "L", "R"); M = mount(); R = resting(); c = Clip("rest_elbow_l" if d < 0 else "rest_elbow_r", 28)
    free = {f"boone {s}": "fist", f"truck {g}": "claw"}; post = B_.post(g, -.50 * k, .60 if g == "L" else .58, fingers=(-.7 * k, 0, .7))
    arms = [*T_.hand(g, .50 * k, .50, .34), *T_.elbow(g, .53 * k, .24, .42)]          # the other one stays round his ribs
    cock = R.but(*B_.hips(-.02 * k, .465, -.10, turn=8 * k, lean=58, tip=-5 * k, w=.5, w_turn=1), *B_.chest(28 * k, 66, -16 * k), *B_.look("truck face"),
        *B_.hand(s, .36 * k, .94, .66, palm=(-.8 * k, -.4, -.2), fingers=(-.6 * k, .3, .5)), *B_.elbow(s, .60 * k, .92, .44, w=1.6), *post, *B_.elbow(g, -.44 * k, .40, .42),
        *arms, *T_.chest(3 * k, -80), *T_.head(6 * k, -60), drop=("boone chest", f"boone {s} elbow"), hands=free, loose=1.6)
    hit = cock.but(*B_.hips(.01 * k, .465, -.04, turn=-10 * k, lean=58, tip=4 * k, w=.5, w_turn=1), *B_.chest(-26 * k, 68, 16 * k),
        *B_.touch(f"{s} elbow", f"truck {'R' if d < 0 else 'L'} cheekbone", 1.0, slip=.02, flat=0),
        *B_.hand(s, -.22 * k, .62, .66, palm=(-.2 * k, -.9, 0), fingers=(-1 * k, .1, .1), w=.7), *post, *B_.elbow(g, -.44 * k, .42, .44), drop=(f"boone {s} elbow",),
        free=("boone", "truck arms"))
    through = hit.but(*B_.hips(.01 * k, .47, -.02, turn=-13 * k, lean=56, tip=4 * k, w=.5, w_turn=1), *B_.chest(-32 * k, 66, 16 * k),
        *B_.hand(s, -.30 * k, .58, .74, palm=(-.2 * k, -.9, 0), fingers=(-1 * k, .1, .1)), *B_.elbow(s, -.04 * k, .53, .74, w=1.5), *post,
        *T_.head(-6 * k, -84, 0, 48 * k), *T_.chest(-3 * k, -86, 0, 6 * k), drop=(f"boone {s} elbow",))
    over = M.but(*B_.hips(.01 * k, .50, .08, turn=-8 * k, lean=36, tip=2 * k, w=.4, w_turn=1), *B_.chest(-16 * k, 52, 6 * k), *B_.look("truck face"),
        *B_.hand(s, .10 * k, .72, .80, palm=(-.3 * k, -.9, .2), fingers=(-.6 * k, .1, .8)), *B_.elbow(s, .36 * k, .76, .58, w=1.5),
        *B_.hand(g, -.34 * k, .56, .62), *B_.elbow(g, -.42 * k, .72, .42), *T_.head(-5 * k, -80, 0, 42 * k), *T_.hand(g, .40 * k, .56, .50), *T_.elbow(g, .52 * k, .30, .44),
        *T_.hand(h, -.50 * k, .52, .38), *T_.elbow(h, -.54 * k, .28, .42), hands={f"boone {s}": "loose fist", f"boone {g}": "open", f"truck {g}": "claw", f"truck {h}": "open"}, loose=1.6)
    boone, rest = "boone", ("truck legs", "truck hips", "truck trunk", "truck head", "truck L arm", "truck R arm")
    c.key(0, R).key(5, cock, only=f"not boone {s} arm").key(6, cock, only=f"boone {s} arm").key(11, hit, (1.7, .7), only=boone).key(11, cock, only=rest).key(14, through, .4, only=boone).key(15, through,
        (1.2, .5), only=("truck head", "truck trunk")).key(20, over).key(28, M)
    c.via(3, f"boone {s} arm", *B_.hand(s, .56 * k, .52, .66), *B_.elbow(s, .60 * k, .66, .42), hands={f"boone {s}": "open"})
    c.hold(0, 14, *post, ramp=2)
    return c.event("hit", 11).sharp(0, 16).shake("boone", "arms", 2, 26, .3)


@move
def rest_elbow_l():
    """Left elbow, from lying on him."""
    return rest_elbow(-1)


@move
def rest_elbow_r():
    """Right elbow, from lying on him."""
    return rest_elbow(1)


def elbow(d):
    """d = -1 left, +1 right. Up tall, the elbow high (6); then the hips slide forward and the whole shoulder drops it on the
    cheekbone (11) and across. Truck has lifted his head to see it coming: it goes back down to the gravel with the face turned away, and
    his guard comes up late.
    Truck has hold of that arm: it is torn out of his grip first, and his hand is left hanging in the air."""
    k = -d; s, g, h = ("L", "R", "L") if d < 0 else ("R", "L", "R"); M = mount(); c = Clip("elbow_l" if d < 0 else "elbow_r", 28)
    torn = [*T_.hand(g, .46 * k, .58, .50, palm=(-.5 * k, -.5, -.6), fingers=(-.1 * k, .8, .5)), *T_.elbow(g, .52 * k, .24, .42)]
    free = {f"boone {s}": "fist", f"truck {g}": "claw"}
    cock = M.but(*B_.hips(-.01 * k, .57, .13, turn=14 * k, lean=3, tip=-4 * k, w=.4, w_turn=1), *B_.chest(34 * k, 8, -10 * k),
        *B_.look("truck face"), *B_.hand(s, .23 * k, 1.17, .36, palm=(-.9 * k, -.2, .2), fingers=(-.5 * k, .5, .4)),
        *B_.elbow(s, .51 * k, 1.12, .24, w=1.6), *T_.chest(3 * k, -76), *T_.head(2 * k, -50), *torn, hands=free, loose=1.6)
    hit = cock.but(*B_.hips(.02 * k, .50, .24, turn=-14 * k, lean=30, tip=6 * k, w=.4, w_turn=1), *B_.chest(-28 * k, 50, 18 * k),
        *B_.touch(f"{s} elbow", f"truck {'R' if d < 0 else 'L'} cheekbone", 1.0, slip=.02, flat=0),
        *B_.hand(s, -.24 * k, .66, .62, palm=(-.2 * k, -.9, 0), fingers=(-1 * k, .1, .1), w=.7), drop=(f"boone {s} elbow",),
        free=("boone", "truck arms"))
    through = hit.but(*B_.hips(.01 * k, .50, .23, turn=-18 * k, lean=28, tip=5 * k, w=.4, w_turn=1), *B_.chest(-34 * k, 50, 18 * k),
        *B_.hand(s, -.32 * k, .60, .70, palm=(-.2 * k, -.9, 0), fingers=(-1 * k, .1, .1)), *B_.elbow(s, -.06 * k, .53, .72, w=1.5),
        *T_.head(-6 * k, -84, 0, 48 * k), *T_.chest(-3 * k, -86, 0, 6 * k), drop=(f"boone {s} elbow",))
    over = through.but(*B_.hips(.01 * k, .52, .19, turn=-10 * k, lean=22, tip=2 * k, w=.4, w_turn=1), *B_.chest(-18 * k, 42, 8 * k),
        *B_.hand(s, .06 * k, .70, .80, palm=(-.3 * k, -.9, .2), fingers=(-.6 * k, .1, .8)), *B_.elbow(s, .35 * k, .74, .60, w=1.5),
        hands={f"boone {s}": "loose fist"})
    back = M.but(*B_.hips(0, .54, .14, turn=-4 * k, lean=18, w=.4, w_turn=1), *B_.chest(-8 * k, 36),
        *B_.hand(s, .17 * k, .60, .64, palm=(0, -.9, .2), fingers=(-.3 * k, 0, 1)), *B_.elbow(s, .36 * k, .72, .44), *T_.head(-4 * k, -76, 0, 34 * k),
        *T_.hand(g, .02 * k, .56, .60, palm=(.1 * k, .5, -.8), fingers=(-.9 * k, .3, 0)), *T_.elbow(g, .28 * k, .48, .52),
        hands={f"truck {g}": "claw", f"boone {s}": "open"}, base=M.like(over, f"boone {s} arm"))
    # the hand that still holds goes along with Boone's arm
    boone, rest = ("boone", f"truck {h} arm"), ("truck legs", "truck hips", "truck trunk", "truck head", f"truck {g} arm")
    c.key(0, M).key(5, cock, only=f"not boone {s} arm").key(6, cock, only=f"boone {s} arm").key(11, hit, (1.7, .7), only=boone).key(11, cock, only=rest).key(14, through, .4, only=boone).key(15, through, (1.2, .5),
        only=("truck head", "truck trunk")).key(18, over, only=f"boone {s} arm").key(22, back).key(28, M)
    return c.event("hit", 11).sharp(0, 18).shake("boone", "arms", 2, 26, .3)


@move
def elbow_l(): return elbow(-1)
@move
def elbow_r(): return elbow(1)
