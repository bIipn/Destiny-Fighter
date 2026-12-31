"""Boone on top."""
from clip import Clip
from moves import move
from moves.shared import mount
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
    M = mount()
    R = M.but(*B_.hips(0, .44, -.10, turn=0, lean=58, w=.4, w_turn=1), *B_.chest(-4, 76), *B_.head(28, 70, w=.7),
        *B_.touch("chest", "truck chest", .5, slip=.12, flat=0), *B_.post("L", .62, .74, fingers=(.5, 0, .8)),
        *B_.post("R", -.62, .70, fingers=(-.5, 0, .8)), *B_.foot("L", .30, -.36, turn=-8, kind="laces", w=.5),
        *B_.foot("R", -.30, -.36, turn=8, kind="laces", w=.5), *T_.head(-26, -80), *T_.touch("R palm", "boone L side", .6, slip=.05),
        *T_.touch("L palm", "boone R side", .6, slip=.05), hands={"boone L": "flat", "boone R": "flat", "truck L": "cup", "truck R": "cup"},
        loose=1.6)
    up = R.but(*B_.hips(.01, .46, -.09, turn=2, lean=56, w=.4, w_turn=1), *B_.chest(-3, 73), *T_.chest(0, -80), *T_.head(-22, -76))
    c = Clip("rest_loop", 120, loop=True); c.key(0, R).key(56, up).key(120, R).breathe("boone", 2.0, 1.6).breathe("truck", 2.0, 1.8, .5); return c


def elbow(d):
    """d = -1 left, +1 right. Posture up, then hips and shoulder drop the elbow across the face (11). Truck's head goes with it; his guard
    comes up late.
    Truck has hold of that arm: it is torn out of his grip first, and his hand is left hanging in the air."""
    k = -d; s, g, h = ("L", "R", "L") if d < 0 else ("R", "L", "R"); M = mount(); c = Clip("elbow_l" if d < 0 else "elbow_r", 28)
    torn = [*T_.hand(g, .44 * k, .56, .50, palm=(-.5 * k, -.5, -.6), fingers=(-.1 * k, .8, .5)), *T_.elbow(g, .50 * k, .22, .42)]
    free = {f"boone {s}": "fist", f"truck {g}": "claw"}
    cock = M.but(*B_.hips(-.01 * k, .57, .10, turn=20 * k, lean=8, tip=-4 * k, w=.4, w_turn=1), *B_.chest(38 * k, 16, -8 * k),
        *B_.hand(s, .24 * k, 1.09, .32, palm=(-.9 * k, 0, .3), fingers=(-.2 * k, .8, .3)), *B_.elbow(s, .52 * k, 1.08, .17, w=1.5),
        *T_.head(4 * k, -54), *torn, hands=free, loose=1.6)
    hit = cock.but(*B_.hips(.02 * k, .52, .15, turn=-10 * k, lean=36, tip=6 * k, w=.4, w_turn=1), *B_.chest(-30 * k, 62, 14 * k),
        *B_.touch(f"{s} elbow", f"truck {'R' if d < 0 else 'L'} jaw", 1.0, slip=.02, flat=0),
        *B_.hand(s, -.22 * k, .56, .44, palm=(-.2 * k, -.9, 0), fingers=(-1 * k, 0, .1), w=.7), drop=(f"boone {s} elbow",))
    through = hit.but(*B_.hips(.01 * k, .52, .14, turn=-14 * k, lean=34, tip=5 * k, w=.4, w_turn=1), *B_.chest(-38 * k, 60, 12 * k),
        *B_.hand(s, -.31 * k, .60, .41, palm=(0, -.9, -.3), fingers=(-1 * k, .2, -.3)), *B_.elbow(s, -.10 * k, .50, .56, w=1.5),
        *T_.head(-30 * k, -74), *T_.chest(-4 * k, -82), drop=(f"boone {s} elbow",))
    over = through.but(*B_.hand(s, -.10 * k, .70, .33, palm=(0, -.9, .2), fingers=(-.8 * k, .1, .6)), *B_.elbow(s, .20 * k, .80, .33, w=1.5),
        hands={f"boone {s}": "loose fist"})
    back = M.but(*B_.hips(0, .54, .12, turn=-4 * k, lean=20, w=.4, w_turn=1), *B_.chest(-8 * k, 38),
        *B_.hand(s, .16 * k, .70, .42, palm=(0, -.9, .2), fingers=(-.3 * k, 0, 1)), *T_.head(-22 * k, -70),
        *T_.hand(g, .02 * k, .52, .54, palm=(.1 * k, .5, -.8), fingers=(-.9 * k, .3, 0)), *T_.elbow(g, .28 * k, .48, .48),
        hands={f"truck {g}": "claw", f"boone {s}": "open"}, base=M.like(over, f"boone {s} arm"))
    # the hand that still holds goes along with Boone's arm
    boone, rest = ("boone", f"truck {h} arm"), ("truck legs", "truck hips", "truck trunk", "truck head", f"truck {g} arm")
    c.key(0, M).key(6, cock).key(11, hit, (1.7, .7), only=boone).key(11, cock, only=rest).key(14, through, .4, only=boone).key(15, through, (1.2, .5),
        only=("truck head", "truck trunk")).key(18, over, only=f"boone {s} arm").key(22, back).key(28, M)
    return c.event("hit", 11).shake("boone", "arms", 2, 26, .3)


@move
def elbow_l(): return elbow(-1)
@move
def elbow_r(): return elbow(1)
