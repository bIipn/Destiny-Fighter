"""What Versus adds: knees in the clinch, the slam out of it, and the two signature moves that take hold of a man."""
import numpy as np
from clip import Clip
from keypose import from_clip, planted
from moves import move
from moves.shared import clinch, mount, stances
from poses import B_, T_, Turn


def lying(who, head, front, part="hips", w=1.0):
    """The hips or the chest turned so that the head end points along `head` and the belly along `front`. Easier than turn, lean and tip for a man in the air."""
    u = np.array(head, float); u /= np.linalg.norm(u); f = np.array(front, float); f -= u * (f @ u); f /= np.linalg.norm(f)
    return [Turn(who, "Bip01" if part == "hips" else "Spine2", np.stack([np.cross(u, f), u, f], 1), 1.4 * w, f"{who} {part} turn")]


# ---------------------------------------------------------------- knees
def knee(d):
    """He takes the neck, sinks and pulls the man down (7), and drives the knee up under the ribs so hard that the heels leave the gravel (14). d = -1 the left knee, +1 the right one."""
    K = clinch(); s = "L" if d < 0 else "R"; c = Clip("knee_" + s.lower(), 34)
    # the hand that pushed on the belly goes up to the neck, both elbows come in, and the knee takes a run
    load = K.but(*B_.hips(.0, .72, -.15, turn=-10 * d, lean=26), *B_.chest(-4 * d, 46), *B_.head(8, 34, w=.6), *B_.touch("R palm", "truck L neck", .7, slip=.05),
        *B_.elbow("R", -.22, 1.06, .08, w=.5), *T_.hips(.02, .84, .62, turn=-4, lean=28), *T_.chest(0, 54), *T_.head(-10, 58),
        *(B_.foot("R", -.18, -.58, turn=-26, kind=1.1) if d > 0 else B_.foot("L", .12, -.04, turn=-4, kind=.9)), hands={"boone R": "cup"}, loose=1.6)
    lift = dict(L=(B_.foot("R", -.16, -.12, turn=-22, kind=.8), .11), R=(B_.foot("L", .12, .16, turn=8, kind=.8), -.09))[s]
    hit = load.but(*B_.hips(.01 * d, .92, .10, turn=14 * d, lean=-14), *B_.chest(4 * d, 8), *B_.head(4, 26, w=.6), *lift[0], *B_.knee(s, lift[1], .54, y=1.10, w=1.6), *B_.ankle(s, lift[1] * 1.3, .66, .22, toe=(0, -.95, .2)),
        *T_.hips(.02, .95, .88, turn=-5 + 3 * d, lean=36), *T_.chest(3 * d, 70), *T_.head(-10 + 4 * d, 72), *T_.foot("L", -.18, .56, turn=0, kind=1.0), *T_.foot("R", .22, 1.12, turn=-20, kind=1.2), loose=1.8)
    back = hit.but(*B_.hips(.0, .82, -.04, turn=-6, lean=10), *B_.chest(-4, 34), *B_.foot("L" if d > 0 else "R", *((.13, .10) if d > 0 else (-.15, -.24)), turn=-4 if d > 0 else -26, kind=.2), *B_.knee(s, lift[1] * 1.4, .24, y=.62),
        *B_.ankle(s, lift[1] * 1.8, .26, -.12, toe=(0, -.6, .8)), *T_.hips(.03, .82, .80, turn=-4, lean=36), *T_.chest(0, 66), *T_.head(-12, 68), *T_.foot("L", -.18, .53, turn=0), *T_.foot("R", .20, 1.08, turn=-22, kind=.5), loose=1.8)
    c.key(0, K).key(7, load, .8).key(14, hit, (1.6, .4)).key(21, back).key(34, K)
    return c.event("hit", 14).event("step", 28).thud("truck", 14, (8, 0, 0), ("trunk", "head")).breathe("truck", .57, 1.4)


@move
def knee_l():
    """The left knee, from the front foot."""
    return knee(-1)


@move
def knee_r():
    """The right knee, from the back foot."""
    return knee(1)


# ---------------------------------------------------------------- the slam
def taken(name, first, last, dz, at):
    """Key poses taken out of a finished clip: every third frame from `first` to `last`, `dz` further on. at(frame) = when they come here."""
    base = mount(); out = []
    for f in [*range(first, last, 3), last]:
        p = base.like(base); p.holds = []; p.root = p.root.copy()
        for i, w in enumerate(("boone", "truck")): p.root[i], p.R[i] = from_clip(w, f"{name}_{w[0]}", f)
        p.root[:, 2] += dz; out.append((at(f), p))
    return out


@move
def slam():
    """Under the arms (8), both hands locked behind the thighs (16), and up with him (36): a big man looks very heavy and very surprised.
    Then a step, and all of it goes into the gravel on his back (58). From there on it is the end of the takedown."""
    K = clinch(); c = Clip("slam", 96); tail = taken("pair/shot", 52, 84, .60 - 1.90, lambda f: 58 + round((f - 52) * 38 / 32)); land = tail[0][1]
    duck = K.but(*B_.hips(-.05, .62, .02, turn=-2, lean=30), *B_.chest(0, 40), *B_.head(4, 12, w=.7), *B_.foot("L", .04, .36, turn=0),
        *B_.foot("R", -.20, -.26, turn=-16, kind=.8), *B_.hand("L", .34, .86, .44, palm=(-.8, 0, .4), fingers=(0, -.5, .9)),
        *B_.hand("R", -.34, .80, .42, palm=(.8, 0, .4), fingers=(0, -.4, .9)), *T_.hips(.02, .87, .66, turn=-6, lean=22), *T_.chest(-2, 42),
        *T_.head(-8, 44), *T_.hand("L", -.24, 1.20, .10, palm=(.3, -.9, 0), fingers=(.1, -.2, -1)), *T_.hand("R", .24, 1.24, .12, palm=(-.3, -.9, 0), fingers=(-.1, -.2, -1)),
        *T_.elbow("L", -.36, 1.18, .36), *T_.elbow("R", .36, 1.20, .38), drop=("truck L foot",) * 0,
        hands={"boone L": "open", "boone R": "open", "truck L": "open", "truck R": "open"}, loose=1.6)
    lock = duck.but(*B_.hips(-.14, .52, .18, turn=2, lean=30), *B_.chest(4, 36), *B_.head(2, 2, w=.7), *B_.foot("L", .02, .50, turn=-2), *B_.foot("R", -.30, .12, turn=-10, kind=.5),
        *B_.touch("L shoulder", "truck belt", .9, slip=.04, flat=.1), *B_.touch("L palm", "truck R hamstring", .8, slip=.06), *B_.touch("R palm", "truck L hamstring", .8, slip=.06),
        *T_.hips(.02, .85, .68, turn=-10, lean=26), *T_.chest(-4, 50), *T_.head(-6, 52), *T_.touch("L palm", "boone mid back", .5, slip=.06),
        *T_.touch("R palm", "boone L shoulder blade", .5, slip=.06), hands={"boone L": "cup", "boone R": "cup"}, loose=1.6)
    lift = lock.but(*B_.hips(-.14, .76, .22, turn=4, lean=14), *B_.chest(6, 14), *B_.head(2, -8, w=.7), *T_.hips(.06, 1.10, .58, turn=-12, lean=24), *T_.chest(-6, 54), *T_.head(-6, 50),
        *T_.ankle("L", -.02, .30, .46, toe=(0, -.7, -.7)), *T_.knee("L", -.02, .40, y=.68), *T_.ankle("R", .26, .36, .78, toe=(0, -.8, -.5)), *T_.knee("R", .24, .52, y=.70), loose=1.6)
    top = lift.but(*B_.hips(-.12, .88, .24, turn=4, lean=-6), *B_.chest(6, -10), *B_.head(4, -14, w=.7), *B_.foot("R", -.34, .34, turn=-14),
        *T_.hips(.10, 1.30, .48, turn=-14, lean=16), *T_.chest(-8, 40), *T_.head(-10, 40), *T_.ankle("L", .16, .60, .28, toe=(.1, -.6, -.8)), *T_.knee("L", .06, .16, y=.96),
        *T_.ankle("R", .46, .62, .46, toe=(.2, -.6, -.8)), *T_.knee("R", .34, .24, y=.98), loose=1.6)
    tip = top.but(*B_.hips(-.26, .76, .22, turn=12, lean=34), *B_.chest(12, 40), *B_.head(4, 14, w=.7), *B_.foot("L", -.06, .46, turn=6, kind=.5), *B_.foot("R", -.46, .36, turn=0),
        *T_.hips(.10, 1.06, .58, turn=-14, lean=-34), *T_.chest(-6, -16), *T_.head(-4, 10), *T_.ankle("L", .18, .92, .02, toe=(.1, .4, -1)), *T_.ankle("R", .46, .94, .10, toe=(.2, .4, -1)),
        *T_.hand("L", -.62, 1.40, .70, palm=(-.2, -.7, -.6), fingers=(-.7, .6, -.2)), *T_.hand("R", .70, 1.44, .62, palm=(.2, -.7, -.6), fingers=(.7, .6, -.2)),
        drop=("truck L knee", "truck R knee", "truck L elbow", "truck R elbow"), hands={"truck L": "open", "truck R": "open"}, loose=1.8)
    fall = tip.but(*B_.hips(-.38, .54, .20, turn=20, lean=64), *B_.chest(20, 68), *B_.foot("L", -.20, .24, turn=6, kind=1.0), *B_.foot("R", -.54, .14, turn=2, kind=.9),
        *T_.hips(.10, .56, .54, turn=-10, lean=-66), *T_.chest(-3, -50), *T_.head(0, -20), *T_.ankle("L", .20, .74, -.08, toe=(.2, .8, -.6)), *T_.ankle("R", .44, .74, -.02, toe=(.2, .8, -.6)),
        *T_.hand("L", -.68, .64, .88, palm=(0, -1, 0), fingers=(-.7, 0, .5)), *T_.hand("R", .68, .70, .88, palm=(0, -1, 0), fingers=(.7, 0, .5)), loose=1.8)
    c.key(0, K).key(8, duck).key(16, lock, (1, .6)).key(26, lift).key(36, top).key(46, tip).key(53, fall)
    for f, p in tail[:-1]: c.key(f, p, (1.4, .4) if f == 58 else 1)
    c.key(96, mount().moved(z=.60)); return c.event("step", 7).event("step", 34).event("land", 58).thud("truck", 58, (-10, 0, 3)).thud("boone", 58, (7, 0, 2), ("trunk", "head")).shake("boone", "all", 16, 38, .5, 9)


# ---------------------------------------------------------------- Everett: the hip throw
def round_him(turn, x, y, z, over, roll, out, up=0, w=1.0):
    """Truck somewhere on the way round Boone's hips, which are at x, y, z and face `turn`. over: how far round he is (0 behind Boone, 90 on top of him, 180 in front), out: how far
    from the middle of Boone's hips. roll: the same for his belly (90 it looks down, 180 at Boone, 270 at the sky). up: how much his head end points up, below 0 down."""
    front, left, sky = (np.array(way(turn, *v)) for v in ((0, 0, 1), (1, 0, 0), (0, 1, 0))); a, b, u = np.radians((over, roll, up))
    at = np.array([x, y, z]) + (sky * np.sin(a) - front * np.cos(a)) * out; belly = front * np.cos(b) - sky * np.sin(b); head = left * np.cos(u) + sky * np.sin(u) + front * .25 * max(np.sin(u), 0)
    return at, head, belly


def way(turn, left, up, front): a = np.radians(turn); return (left * np.cos(a) + front * np.sin(a), up, front * np.cos(a) - left * np.sin(a))      # a direction as a man facing `turn` sees it


@move
def everett_sig():
    """The hip throw. Both hands on one arm (8), a step across and a turn (24), and the man is on his hip before he knows it (33). Feet in the air over the top (42), and down
    in front of him (64). Everett has gone nearly once round himself, he still has the wrist, and only needs to put a leg over to sit on him."""
    A = stances(0, .95); E = mount().moved(z=.60); c = Clip("../everett/sig", 116); start = A.like(A)
    start.root = A.root.copy(); start.root[0], start.R[0] = from_clip("boone", "everett/sig", 24)
    start.holds = [h for h in A.holds if h.name.startswith("truck")] + planted("boone", 0, start.root[0], start.R[0]); start.hands = {**A.hands, ("boone", "L"): "cup", ("boone", "R"): "cup"}
    grab = start.but(*B_.hips(.04, .70, .24, turn=12, lean=18), *B_.chest(16, 18), *B_.look("truck chest", .5), *B_.foot("L", .16, .16, turn=10, kind=.3), *B_.foot("R", -.04, .20, turn=20, kind=1.0),
        *B_.grab("L", "truck R forearm", .7, w=.9, slip=.05), *B_.touch("R palm", "truck R triceps", .8, slip=.08),
        *T_.hips(.0, .90, .90, turn=6, lean=12), *T_.chest(14, 24), *T_.look("boone face"), *T_.foot("L", -.18, .66, turn=0), *T_.foot("R", .22, 1.16, turn=-22, kind=.4),
        *T_.touch("L palm", "boone R shoulder", .6, slip=.05), hands={"boone R": "cup", "boone L": "grip", "truck L": "cup", "truck R": "open"}, loose=1.8)
    turn = grab.but(*B_.hips(.04, .62, .42, turn=94, lean=14), *B_.chest(100, 14), *B_.head(96, 16, w=.6), *B_.foot("R", .16, .48, turn=120, kind=.5), *B_.foot("L", .06, .22, turn=110, kind=.9, y=.05),
        *T_.hips(.0, .90, .88, turn=6, lean=26), *T_.chest(18, 44), *T_.head(2, 40), *T_.foot("R", .20, 1.06, turn=-14, kind=.8), *T_.hand("R", .30, 1.02, .12, w=1.4), *B_.elbow("L", .22, .92, .02, w=.6), drop=("truck L hand", "truck L palm"), loose=1.8)
    load = turn.but(*B_.hips(.02, .57, .48, turn=178, lean=26), *B_.chest(182, 36), *B_.head(186, 24, w=.5), *B_.foot("R", .18, .48, turn=174), *B_.foot("L", -.14, .42, turn=184),
        *T_.hips(.0, .92, .84, turn=2, lean=40), *T_.chest(4, 56), *T_.head(6, 58), *T_.foot("L", -.20, .76, turn=4, kind=1.2), *T_.foot("R", .18, .92, turn=0, kind=1.3), *T_.touch("L palm", "boone L shoulder blade", .5, slip=.06),
        *T_.hand("R", .02, .86, -.02, w=1.4), *T_.elbow("R", .22, 1.10, .12, w=1.2), *B_.elbow("L", -.30, .80, .08, w=.6), *B_.elbow("R", .36, .98, .02, w=.8), loose=2)

    def flight(p, turn, at, lean, chest, over, roll, out, up, legs, feet, far=.72, **k):
        """One picture of the way over: Boone's hips, and Truck round them. legs: how high Truck's ankles are above his hips."""
        h, head, belly = round_him(turn, *at, over, roll, out, up); r = np.array(way(turn, -1, 0, 0)); side = np.cross(head, belly) * .16
        ank = {s: h + r * far * f + side * q + np.array([0, legs + dy, 0]) for s, f, dy, q in (("L", 1.0, .06, 1), ("R", .92, -.06, -1))}
        return p.but(*B_.hips(*at, turn=turn, lean=lean), *B_.chest(turn + chest[0], chest[1]), *feet, *T_.hips(*h), *lying("truck", head, belly),
            *lying("truck", head + np.array([0, -.10, 0]) + belly * .12, belly, "chest", .7), *T_.ankle("L", *ank["L"], toe=r + belly * .5), *T_.ankle("R", *ank["R"], toe=r + belly * .5), loose=2, **k)
    off = flight(load, 190, (.05, .74, .47), 46, (0, 62), 60, 64, .34, 34, -.34, (*B_.foot("R", .20, .50, turn=184), *B_.foot("L", -.16, .40, turn=194), *T_.hand("R", -.06, .72, -.16, w=1.2), *T_.elbow("R", .16, .96, -.12, w=1)), far=.56, drop=("truck L knee", "truck R knee", "boone head", "boone L elbow", "boone R elbow"))
    over = flight(off, 214, (.12, .84, .48), 60, (-4, 76), 102, 112, .35, -6, .16, (*B_.foot("R", .22, .52, turn=204, kind=.3), *B_.foot("L", -.06, .28, turn=222)), drop=("truck L hand", "truck L palm", "truck R hand", "truck R elbow"))
    down = flight(over, 236, (.24, .80, .50), 60, (-4, 78), 150, 180, .44, -22, .34, (*B_.foot("R", .30, .52, turn=226, kind=.5), *B_.foot("L", .22, .22, turn=246, kind=.4)))
    last = flight(down, 252, (.35, .72, .52), 58, (0, 76), 186, 236, .50, -8, .38, (*B_.foot("R", .38, .40, turn=246, kind=.4), *B_.foot("L", .40, .66, turn=262)), drop=("boone R hand",))
    flat = last.like(last); flat.root = last.root.copy(); flat.root[1], flat.R[1] = from_clip("truck", "pair/shot_t", 52); flat.root[1, 2] -= 1.30
    land = last.but(*B_.hips(.43, .60, .52, turn=266, lean=50), *B_.chest(268, 70), *B_.look("truck face", .5), *B_.foot("R", .42, .30, turn=262, kind=.4), *B_.foot("L", .50, .74, turn=272),
        *B_.hand("R", .16, .62, .56, palm=(-.4, -.9, 0), fingers=(-.8, -.4, .3)), *T_.hips(.0, .19, .50, turn=0, lean=-90), *T_.chest(0, -86), *T_.head(0, -58),
        *T_.ankle("L", -.16, .52, -.12, toe=(-.1, .8, -.6)), *T_.ankle("R", .16, .46, -.14, toe=(.1, .8, -.6)), *T_.post("L", -.72, .92, fingers=(-.8, 0, .5)),
        hands={"boone R": "open", "truck L": "flat"}, loose=2, base=flat)
    # his hand keeps the wrist, the other one goes on the chest, and the right leg comes over the belly
    lean = land.but(*B_.hips(.40, .56, .54, turn=282, lean=44), *B_.chest(296, 58), *B_.touch("R palm", "truck chest", .7, slip=.05), *B_.foot("R", .40, .26, turn=286, kind=1.0),
        *B_.foot("L", .48, .66, turn=292, kind=.7), *T_.head(-6, -72), *T_.ankle("L", -.28, .18, -.16, toe=(-.2, .8, -.6)), *T_.ankle("R", .26, .14, -.22, toe=(.2, .8, -.6)), hands={"boone R": "flat"}, loose=2)
    astride = E.but(*B_.hips(.13, .64, .66, turn=324, lean=34), *B_.chest(338, 50), *B_.knee("L", .36, .84), *B_.foot("L", .42, .40, turn=346, kind="toes"), *B_.knee("R", .02, .44, y=.62),
        *B_.ankle("R", .04, .52, .10, toe=(-.6, -.2, -.7)), *T_.hand("L", -.60, .30, .98, palm=(.6, .3, -.5), fingers=(.1, .8, .3)), *T_.hand("R", .52, .52, .94, palm=(-.7, -.2, -.5), fingers=(-.1, .9, .2)),
        *T_.head(-4, -74), hands={"truck L": "claw", "truck R": "claw"}, loose=2)
    down2 = astride.but(*B_.hips(.03, .58, .68, turn=350, lean=28), *B_.chest(356, 46), *B_.knee("R", -.36, .84, y=.36), *B_.ankle("R", -.36, .34, .40, toe=(-.2, -.2, -1)), *B_.foot("L", .34, .36, turn=354, kind="laces", y=.015), loose=1.6)
    settle = E.but(*B_.hips(.01, .53, .71, turn=2, lean=22, w=.4, w_turn=1), *B_.chest(2, 40), *T_.head(-6, -44), *T_.chest(0, -80))
    c.key(0, start).key(8, grab).key(16, turn).key(24, load).key(33, off).key(42, over).key(51, down).key(58, last).key(64, land, (1.5, .3)).key(74, lean).key(86, astride).key(96, down2).key(106, settle).key(116, E)
    c.step("truck", "L", 66, 86, .06).step("truck", "R", 70, 88, .06).event("step", 14).event("step", 22).event("land", 64).thud("truck", 64, (-9, 0, 3)).thud("boone", 64, (6, 0, 0), ("trunk", "head")); return c


# ---------------------------------------------------------------- Thicket: over his head and down
@move
def thicket_sig():
    """Thicket takes a man by the shoulder and the thigh (7), sinks under him (13), and holds him up over his head on his back with both arms (36). He sways up there for a terrible
    moment with everything kicking, then he is thrown (64), and lands on his back more than two metres away (88). Thicket stays where he was."""
    A = stances(0, .95); c = Clip("../thicket/sig", 132); start = A.like(A); start.root = A.root.copy(); start.root[0], start.R[0] = from_clip("boone", "thicket/sig", 26)
    start.holds = [h for h in A.holds if h.name.startswith("truck")] + planted("boone", 0, start.root[0], start.R[0]); start.hands = {**A.hands, ("boone", "L"): "open", ("boone", "R"): "open"}
    seize = start.but(*B_.hips(-.02, .64, .24, turn=8, lean=26), *B_.chest(10, 30), *B_.look("truck chest", .5), *B_.foot("L", .16, .26, turn=8), *B_.foot("R", -.16, -.28, turn=-24, kind=.6),
        *B_.touch("L palm", "truck R hamstring", .9, slip=.06), *B_.touch("R palm", "truck L shoulder blade", .8, slip=.08),
        *T_.hips(.0, .92, .84, turn=-4, lean=6), *T_.chest(-4, 8), *T_.look("boone face"), *T_.foot("L", -.18, .64, turn=0), *T_.foot("R", .18, 1.10, turn=-20, kind=.4),
        *T_.touch("R palm", "boone L shoulder", .6, slip=.05), *T_.touch("L palm", "boone R biceps", .6, slip=.06), hands={"boone L": "cup", "boone R": "cup", "truck L": "cup", "truck R": "cup"}, loose=1.8)
    under = seize.but(*B_.hips(.0, .56, .34, turn=14, lean=14), *B_.chest(18, 12), *B_.head(10, 0, w=.6), *T_.hips(.02, .92, .72, turn=-2, lean=-6), *T_.chest(-2, 2), *T_.head(0, 20, w=.6),
        *T_.foot("R", .16, .96, turn=-12, kind=.9), loose=1.6)
    heave = under.but(*B_.hips(.0, .78, .24, turn=26, lean=2), *B_.chest(32, -4), *B_.head(26, -22, w=.6), *B_.foot("R", -.16, -.22, turn=-20, kind=.3), *T_.hips(.02, 1.36, .48, turn=-2, lean=-38),
        *T_.chest(-2, -34), *T_.head(0, -6, w=.6), *T_.ankle("L", -.12, .92, .02, toe=(0, .1, -1)), *T_.ankle("R", .20, .70, .22, toe=(0, -.3, -1)), *T_.hand("L", -.58, 1.62, .42, palm=(.2, -.8, -.4), fingers=(-.7, .2, -.6)),
        drop=("truck R hand",), hands={"truck L": "claw"}, loose=1.8)
    up = heave.but(*B_.hips(.0, .84, .10, turn=38, lean=-6), *B_.chest(50, -12), *B_.head(40, -40, w=.6), *T_.hips(.02, 1.92, .12, turn=-2, lean=-72), *T_.chest(-2, -72), *T_.head(0, -50, w=.6),
        *T_.ankle("L", -.16, 1.90, -.72, toe=(0, .6, -.8)), *T_.ankle("R", .22, 1.62, -.60, toe=(0, .3, -1)), *T_.hand("L", -.74, 2.10, .40, palm=(0, -1, 0), fingers=(-.9, .1, .2)),
        *T_.hand("R", .66, 2.02, .56, palm=(0, -1, 0), fingers=(.9, .1, .2)), hands={"truck R": "claw"}, loose=1.8)
    high = up.but(*B_.hips(.0, .89, .04, turn=42, lean=-3), *B_.chest(58, -8), *B_.head(46, -44, w=.6), *T_.hips(.02, 2.20, -.04, turn=0, lean=-90), *T_.chest(0, -94), *T_.head(0, -76, w=.6),
        *T_.ankle("L", -.18, 2.40, -.82, toe=(0, .8, -.6)), *T_.ankle("R", .20, 1.98, -.80, toe=(0, .5, -.9)), *T_.hand("L", -.80, 2.30, .56, palm=(0, -.6, -.8), fingers=(-.8, .6, .1)),
        *T_.hand("R", .78, 2.02, .60, palm=(0, -1, .2), fingers=(.9, -.2, .3)), loose=1.8)
    sway = high.but(*B_.hips(.03, .88, .0, turn=40, lean=-5), *B_.chest(56, -10), *T_.hips(.05, 2.19, -.10, turn=3, lean=-94), *T_.chest(4, -98), *T_.head(6, -84, w=.6),
        *T_.ankle("L", -.16, 2.02, -.90, toe=(0, .5, -.9)), *T_.ankle("R", .22, 2.44, -.86, toe=(0, .8, -.6)), *T_.hand("L", -.80, 2.04, .62, palm=(0, -1, .2), fingers=(-.9, -.2, .3)),
        *T_.hand("R", .82, 2.34, .40, palm=(0, -.6, -.8), fingers=(.8, .6, .1)), loose=1.8)
    cock = high.but(*B_.hips(.0, .84, -.04, turn=38, lean=-10), *B_.chest(52, -20), *B_.head(34, -40, w=.6), *B_.foot("L", .16, .24, turn=8), *T_.hips(.02, 2.16, -.26, turn=0, lean=-98), *T_.chest(0, -102), *T_.head(0, -70, w=.6),
        *T_.ankle("L", -.18, 2.36, -1.06, toe=(0, .8, -.6)), *T_.ankle("R", .20, 2.10, -1.08, toe=(0, .5, -.9)), loose=1.8)
    let_go = cock.but(*B_.hips(.0, .84, .20, turn=16, lean=22), *B_.chest(20, 26), *B_.head(8, 6, w=.6), *B_.foot("R", -.16, -.12, turn=-14, kind=1.0), *T_.hips(.02, 1.98, .24, turn=0, lean=-98), *T_.chest(0, -104),
        *T_.head(0, -92, w=.6), *T_.ankle("L", -.20, 2.30, -.54, toe=(0, .8, -.6)), *T_.ankle("R", .20, 2.10, -.56, toe=(0, .5, -.9)), loose=1.8)
    spent = let_go.but(*B_.hips(.0, .72, .24, turn=2, lean=48), *B_.chest(-2, 62), *B_.look("truck chest", .5), *B_.hand("L", .34, .74, .92, palm=(-.3, -.9, .2), fingers=(0, -.4, .9)), *B_.hand("R", -.30, .66, .90, palm=(.3, -.9, .2), fingers=(0, -.4, .9)),
        *B_.foot("R", -.17, -.14, turn=-20, kind=.9), *T_.hips(.02, 1.42, 1.28, turn=0, lean=-104), *T_.chest(0, -108), *T_.head(0, -84, w=.6), *T_.ankle("L", -.24, 2.02, .60, toe=(0, .9, -.4)), *T_.ankle("R", .22, 1.86, .54, toe=(0, .9, -.4)),
        *T_.hand("L", -.80, 1.44, 1.72, palm=(0, -1, 0), fingers=(-.9, 0, .4)), *T_.hand("R", .80, 1.50, 1.70, palm=(0, -1, 0), fingers=(.9, 0, .4)), hands={"boone L": "open", "boone R": "open", "truck L": "open", "truck R": "open"}, loose=2)
    hit = spent.but(*B_.hips(.0, .70, .20, turn=0, lean=46), *B_.chest(0, 58), *T_.hips(.02, .36, 2.30, turn=0, lean=-108), *T_.chest(0, -100), *T_.head(0, -62, w=.6), *T_.down("mid back", .02, 2.62),
        *T_.ankle("L", -.24, 1.12, 1.92, toe=(0, 1, .1)), *T_.ankle("R", .22, .98, 1.84, toe=(0, 1, .1)), *T_.hand("L", -.76, .16, 2.86, palm=(0, -1, 0), fingers=(-.9, 0, .4)), *T_.hand("R", .76, .18, 2.82, palm=(0, -1, 0), fingers=(.9, 0, .4)), loose=2)
    rest = A.like(A); rest.root = A.root.copy(); rest.root[0], rest.R[0] = from_clip("boone", "thicket/stance", 0); rest.hands = {k: "loose fist" for k in A.hands}
    root, R = from_clip("truck", "vs/lie_back", 0); back = np.diag([-1., 1, -1]); rest.R = rest.R.copy(); rest.R[1] = R; rest.R[1, 0] = back @ R[0]; rest.root[1] = back @ root + np.array([0, 0, 2.20])
    rest.holds = planted("boone", 0, rest.root[0], rest.R[0]) + planted("truck", 1, rest.root[1], rest.R[1])
    c.key(0, start).key(7, seize).key(13, under).key(22, heave).key(29, up).key(36, high).key(45, sway).key(54, cock).key(64, let_go).key(74, spent, only="boone").key(88, hit, (1.5, .3)).key(132, rest)
    return c.fall("truck", 64, 88).event("step", 5).event("land", 88).thud("truck", 88, (-10, 0, 3)).shake("boone", "all", 14, 56, .6, 8)
