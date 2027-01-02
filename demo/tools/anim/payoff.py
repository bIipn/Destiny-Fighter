"""The pay-off on the hood of the water truck: Lonnie counts, pays, and gets rid of the rest; Boone takes his five hundred.

Everything lies where src/game/payoff.cpp puts it: (x, z) in the truck's own space, +X its left side, +Z its nose. Lonnie stands on
the right side and faces across the hood, Boone sits on the front bumper, facing away. Clips have no place of their own, so what a
hand does is written in the space of the man it belongs to."""

from motion import B, FINGERS_OF, X, Y, Z, axis_angle, ease, from_mat, np, qinv, qmul, qrot, unit, wander
from scene import sit_with_ice
from sources import take

LONNIE, BOONE = (-0.985, 1.96), (-0.18, 2.14)  # where they are
SIZE = 0.97  # Lonnie is this much smaller in the game than in his clips (src/game/game.cpp), so places outside of him are this much further away in them
COUNTED = -0.51, 1.88, 0.96  # the stack he counts onto: where, and how it is turned
PALM = np.array([-0.755, 1.095, 2.455])  # where the five hundred change hands, and which way the bills point there
ACROSS = np.array([0.72, 0, 0.69])


def hood(x, z):
    """How high the hood is there."""
    return 1.1019 - 0.0215 * (z - 1) - 0.0173 * (z - 1) ** 2 - 0.032 * x * x


def his(x, y, z):
    """A point, in Lonnie's own space: left, up, forward."""
    return np.array([LONNIE[1] - z, y, x - LONNIE[0]]) / SIZE


def over(x, z, up=0.0):
    """A place over the hood, in Lonnie's own space."""
    return his(x, hood(x, z) + up, z)


def along(turn):
    """Which way the long side of a bill points that lies there turned like this, in Lonnie's own space."""
    return np.array([np.sin(turn), 0, np.cos(turn)])


# ---------------------------------------------------------------- hands that hold money: the same sums and numbers as in src/game/cash.cpp
BILL = True, (0, 0, 0), np.array([0, 0, 0, 1.0])  # between the tips of thumb and first finger: +Y goes on past them, +Z from the thumb to the finger
STACK = False, (-0.016, 0.002, 0.028), axis_angle(Z, np.pi / 2)  # across the fingers, the thumb on top. +Z out of the palm
PAY = False, (0.005, 0.052, 0.036), axis_angle(Y, np.pi)  # along the fingers, which lie on it, the thumb below. +Z into the palm


def held(m, side, how):
    """Where a thing in this hand is and how it is turned, at every frame."""
    tips, off, turn = how
    k = 1 if side == "R" else -1
    P, _ = m.world()
    f = [P[:, b] for b in FINGERS_OF[side]]
    if tips:
        t, i = f[2] - f[1], f[5] - f[4]
        tip, top = f[2] + 0.8 * t, f[5] + 0.8 * i
        z, y = unit(top - tip), unit(t + i)
        y, at = unit(y - z * (y * z).sum(-1, keepdims=True)), 0.5 * (tip + top)
    else:
        y = unit(sum(unit(f[j + 1] - f[j]) for j in (3, 6, 9)))
        z, at = unit(np.cross(unit(f[3] - f[12]) * k, y)), 0.5 * (f[6] + f[7])
    x = np.cross(y, z)
    turn = np.concatenate([turn[:3] * (1, 1, k), turn[3:]])
    return at + x * k * off[0] + y * off[1] + z * off[2], qmul(from_mat(np.stack([x, y, z], -1)), turn)


def bring(m, side, how, target, w=1.0, y=None, z=None, elbow=None):
    """Move the hand so that the thing in it gets to target, its own +Y and +Z pointing like this. Set the fingers first."""
    at, q = held(m, side, how)
    P, Q = m.world()
    h = B[f"{side} Hand"]
    back = qinv(Q[:, h])
    at, q = qrot(back, at - P[:, h]), qmul(back, q)
    y, z = unit(m.c(y)), m.c(z)
    z = unit(z - y * (y * z).sum(-1, keepdims=True))
    hand = qmul(from_mat(np.stack([np.cross(y, z), y, z], -1)), qinv(q))
    return m.reach(side, m.c(target) - qrot(hand, at), w, elbow=elbow, fingers=qrot(hand, X), palm=qrot(hand, Y))


def across(m, side, fingers, palm):
    """How a stack that lies across the fingers is turned when the fingers and the palm point like this."""
    fingers, palm = unit(m.c(fingers)), unit(m.c(palm))
    return dict(y=np.cross(fingers, palm) * (1 if side == "L" else -1), z=palm)


def thumb(m, side):
    """The tip of his thumb."""
    P, _ = m.world()
    a, b = (P[:, FINGERS_OF[side][k]] for k in (1, 2))
    return b + 0.9 * (b - a)


def again(keys, seconds):
    """The keys of a loop, with the round before and the round after it."""
    return sorted([(t + k * seconds, v) for k in (-1, 0, 1) for t, v in keys], key=lambda k: k[0])


# ---------------------------------------------------------------- Lonnie
def at_the_hood(start, seconds, fps=30, loop=False):
    """He stands there and leans over his money."""
    m = take("rbx/m_idle_neutral_03", "lonnie", start, start + seconds + 0.7 * loop, fps).face(0, "Pelvis").center()
    return (m.loop(seconds, 0.6) if loop else m.cut(0, seconds)).move(y=-0.02, z=-0.02)


def lonnie_count():
    """Two and a half bills a second: the left thumb pushes one off the stack, the right hand lays it down. Once he licks his thumb."""
    T = 6.0
    m = at_the_hood(14.0, T, loop=True)
    f, rng = m.feet(), np.random.default_rng(3)
    peels = np.array([0.10, 0.48, 0.85, 1.24, 1.61, 2.01, 2.38, 2.75, 3.14, 3.51, 3.91, 4.29, 5.38, 5.74])
    last = 4.29  # before he licks his thumb
    lick = last + 0.62
    hold, way = np.array([0.103, 1.232, 0.345]), along(COUNTED[2])
    end = hold + [-0.072, 0.009, 0.004]
    hand, y, right, left = [], [], [], []
    for p in peels:
        lay_ = p + 0.19
        spot = over(*COUNTED[:2], up=0.022) - 0.072 * way + [rng.normal(0, 0.005), 0, rng.normal(0, 0.005)]
        hand += [(p - 0.03, end + [0.006, 0, 0]), (p + 0.02, end), (p + 0.07, 0.8 * end + 0.2 * spot + [-0.034, 0.030, 0.004])]
        hand += [(p + 0.12, 0.45 * end + 0.55 * spot + [-0.030, 0.036, 0.006]), (lay_, spot), (lay_ + 0.035, spot + [-0.004, 0.002, 0])]
        if p != last:
            hand += [(lay_ + 0.10, 0.5 * (end + spot) + [-0.036, 0.046, -0.004])]
        y += [(p, (0.80, -0.50, 0.22)), (p + 0.09, (0.70, -0.62, 0.32)), (lay_, (0.58, -0.74, 0.50))]
        right += [(p - 0.06, "bill_open"), (p - 0.005, "bill"), (lay_ + 0.01, "bill"), (lay_ + 0.05, "bill_open")]
        left += [(p - 0.20, "stack"), (p - 0.03, "stack_push"), (p + 0.11, "stack")]
        m.event(p, "peel").event(lay_, "lay")
    right = [k for k in right if not last + 0.27 < k[0] < 5.3] + [(4.62, "lick"), (5.06, "lick"), (5.26, "bill_open")]
    c = lambda keys: m.c(again(keys, T))
    on = c([(p - 0.02, 1.0) for p in peels] + [(p + 0.17, 0.0) for p in peels])  # 1 when his hands are together
    wet = c([(4.50, 0), (lick - 0.05, 1), (lick + 0.10, 1), (5.30, 0)])
    m.hands(again(left, T), again(right, T))
    m.torso(nod=19 - 5 * wet, turn=2.2 * wander(m.n, 30, 0.4, 5, True) - 1.5 * (1 - on))
    m.look(yaw=-5 * (1 - on) * (1 - wet), pitch=34 - 12 * wet + 2.5 * on, w=0.9)
    offer = np.stack([-0.008 * on, 0.003 * on - 0.03 * wet, 0.003 * on], -1)
    bring(m, "L", STACK, hold + offer, y=(-1, 0.10, -0.15), z=(-0.10, 1, -0.22), elbow=(0.75, -1, -0.35))
    bring(m, "R", BILL, c(hand), y=c(y), z=(0.50, 0.70, 0.15), elbow=(-0.8, -0.85, -0.1))
    how = dict(elbow=(-0.7, -1, 0.15), fingers=(0.85, 0.30, 0.25), palm=(0.2, -0.2, -1))
    lips = m.on_head((0.004, 0.020, 0.122))
    m.reach("R", 2 * lips - thumb(m.copy().reach("R", lips, **how), "R"), wet, **how)
    return m.set_feet(f)


SLAP = 1.70  # the same moment in both clips
GIVES = [(SLAP, 0), (1.76, -0.030), (1.85, -0.010)]  # how both hands give under the slap
SECOND = [(2.27, -0.022), (2.38, -0.009), (2.66, -0.006), (2.88, -0.016), (3.10, -0.009)]  # and under the pat that follows. He presses it once more before he lets go


def lonnie_pay():
    """He taps the stack square on the hood, swings it over, slaps it into Boone's palm, pats it, and holds on a moment longer than he has to. Then back to his money."""
    m = at_the_hood(14.2, 5.4, 60)
    f = m.feet()
    swing = m.c([(0.80, 0), (1.50, 1), (3.30, 1), (4.0, 0)])
    hit = m.c([(1.51, 0), (SLAP + 0.02, 1), (2.05, 0.6), (2.29, 0.9), (3.40, 0)])
    m.move(x=-0.07 * swing, y=-0.015 * hit)
    m.torso(nod=18 + 3 * swing + 5 * hit, turn=-26 * swing, tilt=-5 * swing - 3 * hit)
    m.look(yaw=m.c([(0.60, 4), (1.00, -46), (3.40, -52), (3.95, -18), (4.4, 6)]), pitch=m.c([(0.60, 32), (1.05, 10), (1.70, 24), (2.3, 20), (2.75, 6), (3.3, 8), (3.8, 20), (4.3, 34)]), w=0.9)
    tap, palm, way = over(-0.645, 1.91, 0.035), his(*PALM), np.array([-ACROSS[2], 0, ACROSS[0]])
    at = [(0, tap + [0, 0.034, 0]), (0.12, tap), (0.17, tap), (0.27, tap + [0, 0.040, 0]), (0.40, tap), (0.62, tap), (0.84, tap + [-0.02, 0.07, -0.02]), (1.14, (-0.14, 1.31, 0.44)), (1.39, (-0.38, 1.33, 0.36)), (1.55, palm + [0.01, 0.15, 0.0])]
    at += [(t, palm + [0, down, 0]) for t, down in GIVES + [(1.97, -0.008), (2.13, 0.034)] + SECOND] + [(3.24, palm + [0.02, 0.03, 0.0]), (3.50, palm + [0.10, 0.18, 0.02]), (4.0, (0.08, 1.28, 0.43)), (4.35, (0.10, 1.215, 0.47)), (5.4, (0.11, 1.21, 0.46))]
    y = m.c([(0.74, (1, 0, 0.02)), (1.02, (0.75, 0.12, 0.75)), (1.30, (-0.15, 0.25, 1)), (1.55, way + [0, 0.22, 0]), (SLAP, way), (1.97, way), (2.13, way + [0, 0.10, 0]), (2.27, way), (3.14, way), (3.26, way + [0, 0.05, 0]), (3.75, (0.1, -0.1, 1)), (4.2, (0.6, -0.2, 0.7))])
    z = m.c([(0.74, (0, 0.1, 1)), (1.02, (-0.30, 0.85, 0.35)), (1.30, (0, 1, 0.1)), (SLAP, (0, 1, 0)), (4.2, (0, 1, 0.1))])
    m.hands([(0.74, "open"), (1.25, "relaxed")], [(SLAP - 0.07, "pay"), (SLAP - 0.01, "pat"), (3.22, "pat"), (3.65, "relaxed"), (4.4, "half")])
    bring(m, "R", PAY, m.c(at), y=y, z=z, elbow=m.c([(0.74, (-0.9, -0.8, 0)), (1.45, (-0.8, -0.8, -0.6)), (3.35, (-0.8, -0.8, -0.6)), (4.1, (-0.9, -0.8, 0))]))
    pat = m.c([(0, 0.016), (0.12, 0), (0.27, 0.02), (0.40, 0), (0.50, 0), (0.57, 0.022), (0.66, 0), (0.72, 0), (0.86, 0.03)])  # the other palm pats the ends of the bills even
    end, rest = tap + [0.100, 0.028, -0.085], over(-0.60, 1.64, 0.055)
    left = m.c([(0.76, end), (1.20, rest + [0, 0.03, 0]), (1.65, rest), (5.4, rest)]) + np.outer(pat, X)
    m.reach("L", left, elbow=(0.85, -0.9, -0.2), fingers=m.c([(0.76, (-0.25, 0.1, 1)), (1.20, (0.1, -0.15, 1))]), palm=m.c([(0.76, (-1, 0, -0.2)), (1.20, (-0.15, -1, 0))]))
    return m.event(0.12, "tap").event(0.40, "tap").event(SLAP, "slap").event(2.25, "pat").set_feet(f)


SNAP = 0.004, 0.122, 0.101  # of the left pocket on his chest, seen from Spine2


def on_chest(m, spot, out=0.0):
    """A place on his shirt, at every frame. out: this far in front of it."""
    P, Q = m.world()
    b = B["Spine2"]
    return P[:, b] + qrot(Q[:, b], np.asarray(spot) + [0, out, 0])


HOUSE = -0.60, 1.56, 1.45  # the banded stack for the house: where it lies, and how it is turned
WYATT = [(-0.485, 1.80, 0.5), (-0.44, 1.75, 2.2), (-0.43, 1.83, 1.1), (-0.49, 1.73, 2.9)]  # the eighty: four loose ones beside the heap
TITHE = [(-0.56, 1.91, 0.95), (-0.545, 1.895, 1.15)]  # the last two


def lonnie_minus():
    """The house gets a whole stack. Four more go on top of it for Wyatt."""
    m = at_the_hood(8.0, 3.2, 60)
    f = m.feet()
    grab, picks = 0.62, (1.66, 1.98, 2.30, 2.62)
    band, mine = over(*HOUSE[:2]), np.array([0.160, 1.222, 0.376])
    m.torso(nod=m.c([(0, 20), (grab, 24), (1.2, 18), (1.7, 21)]), turn=m.c([(0, 2), (grab, 10), (1.1, 2)]), tilt=m.c([(0.1, 0), (grab, 4), (1.1, 0)]))
    m.look(yaw=m.c([(0, 10), (0.35, 30), (0.8, 26), (1.2, 8), (3.2, 8)]), pitch=m.c([(0, 34), (0.6, 32), (1.15, 30), (1.6, 36)]) + 2 * m.c([(p + d, v) for p in picks for d, v in ((0, 1), (0.16, 0))]), w=0.9)
    m.hands([(0.25, "half"), (0.50, "give_me"), (grab + 0.08, "stack")], [(1.25, "relaxed")] + [k for p in picks for k in ((p - 0.07, "bill_open"), (p, "bill"), (p + 0.16, "bill"), (p + 0.20, "bill_open"))] + [(3.1, "half")])
    at = m.c([(0, band + [-0.12, 0.10, -0.02]), (0.38, band + [-0.01, 0.09, 0]), (grab, band + [0, 0.022, 0]), (grab + 0.08, band + [-0.004, 0.030, 0]), (0.95, (0.28, 1.227, 0.38)), (1.25, mine), (3.2, mine)])
    fingers = [(0, (0.10, 0.05, 1)), (grab, (0.20, -0.30, 1)), (1.20, (-0.10, 0.10, 1))]
    palm = [(0.3, (-0.25, -1, 0)), (grab, (-0.45, -1, 0)), (0.90, (-1, -0.05, 0.10)), (1.22, (-0.10, 1, -0.22))]
    bring(m, "L", STACK, at, **across(m, "L", fingers, palm), elbow=(0.8, -1, -0.3))
    hand, way = [(0, over(-0.48, 1.88, 0.06)), (0.6, over(-0.49, 1.86, 0.04)), (1.2, over(-0.49, 1.86, 0.05))], [(0, (0.55, -0.75, 0.55))]
    for (x, z_, _), p in zip(WYATT, picks):
        from_, to = over(x, z_, 0.018) + [-0.045, 0, -0.030], mine + [-0.066, 0.030, 0.006]
        hand += [(p - 0.02, from_), (p + 0.02, from_), (p + 0.09, 0.5 * (from_ + to) + [-0.02, 0.025, 0]), (p + 0.16, to), (p + 0.20, to + [-0.004, 0.004, 0])]
        way += [(p, (0.62, -0.70, 0.45)), (p + 0.16, (0.85, -0.45, 0.10))]
        m.event(p, "pick").event(p + 0.16, "add")
    hand += [(3.2, over(-0.52, 1.90, 0.07))]
    m.reach("R", over(-0.70, 1.97, 0.035), elbow=(-1, -0.5, -0.1), fingers=(0.25, -0.12, 1), palm=(0.15, -1, -0.1))
    bring(m, "R", BILL, m.c(hand), m.c([(1.25, 0), (1.55, 1)]), y=m.c(way), z=(0.50, 0.70, 0.15), elbow=(-0.8, -0.85, -0.1))
    return m.event(grab, "house").set_feet(f)


def lonnie_rest():
    """Darnell gets what is left: raked over the edge of the hood into the other hand and away into the hip pocket, before anybody
    can count it. Two bills stay behind, and he has them too."""
    m = at_the_hood(4.0, 2.2, 60)
    f = m.feet()
    sweep, away, two = 0.46, 1.18, 1.14
    m.torso(nod=m.c([(0, 24), (sweep, 20), (0.9, 15), (1.15, 20), (1.6, 12)]), turn=m.c([(0, 6), (sweep, 8), (0.9, 8), (1.5, -6)]))
    m.look(yaw=m.c([(0, 12), (0.7, 12), (1.1, -6), (1.55, -8), (1.8, -44)]), pitch=m.c([(0, 34), (0.5, 38), (0.8, 32), (1.1, 36), (1.5, 26), (1.8, 8)]), w=0.9)
    m.hands([(0, "give_me"), (sweep, "give_me"), (sweep + 0.14, "stack"), (away, "stack"), (away + 0.15, "relaxed")], [(0, "relaxed"), (sweep, "half"), (0.85, "bill_open"), (two - 0.07, "bill_open"), (two, "bill")])
    edge = his(-0.775, 1.075, 1.80)
    at = m.c([(0, edge), (sweep, edge), (0.58, edge + [0.0, -0.015, 0]), (0.80, (0.24, 1.18, 0.31)), (1.0, (0.33, 1.03, 0.14)), (away, (0.27, 0.93, -0.06)), (1.35, (0.28, 0.93, -0.06)), (1.9, (0.33, 1.02, 0.12))])
    fingers = [(sweep, (-0.45, 0.10, 0.90)), (0.80, (-0.15, 0.10, 1)), (1.0, (0, -0.8, 0.5)), (away, (-0.1, -1, -0.15))]
    palm = [(sweep, (-0.25, 1, 0.25)), (0.80, (-0.2, 1, -0.1)), (1.0, (-0.8, 0.4, 0.5)), (away, (-1, 0, 0.1))]
    bring(m, "L", STACK, at, **across(m, "L", fingers, palm), elbow=m.c([(0.8, (0.8, -1, -0.3)), (away, (0.8, -0.1, -1))]))
    last = over(*TITHE[0][:2], 0.020) - 0.066 * along(TITHE[0][2])
    rake = m.c([(0, over(-0.545, 1.84, 0.055)), (0.12, over(-0.545, 1.84, 0.045)), (sweep, over(-0.745, 1.845, 0.045)), (0.56, over(-0.76, 1.85, 0.06)), (0.80, last + [-0.05, 0.12, -0.03])])
    m.reach("R", rake, elbow=(-0.8, -0.6, -0.1), fingers=m.c([(sweep, (0.75, -0.35, 0.55)), (0.8, (0.6, 0.1, 0.5))]), palm=m.c([(sweep, (0.25, -0.75, -0.60)), (0.8, (0.2, -1, 0.1))]))
    near = m.c([(two - 0.02, last), (two + 0.04, last), (1.30, last + [0.0, 0.13, -0.06]), (1.55, (0.005, 1.285, 0.300)), (2.2, (0.010, 1.290, 0.295))])
    bring(m, "R", BILL, near, m.c([(0.66, 0), (0.95, 1)]), y=m.c([(two, (0.58, -0.74, 0.50)), (1.5, (0.55, -0.60, 0.25))]), z=(0.50, 0.70, 0.15), elbow=(-0.8, -0.85, -0.1))
    return m.event(0.12, "rake").event(sweep, "sweep").event(away, "hip").event(two, "two").set_feet(f)


def lonnie_tithe():
    """The last two go into the shirt pocket, and the snap closes over them. Then he looks at the empty hood as if it were news to him."""
    m = at_the_hood(9.0, 5.4, 60)
    f = m.feet()
    deep, snap = 0.34, 0.66
    talk = m.c([(1.3, 0), (1.8, 1), (5.4, 1)])
    m.torso(nod=m.c([(0, 6), (1.0, 6), (1.7, 17), (3.5, 15), (3.95, 7), (5.4, 8)]), turn=m.c([(0, -10), (1.1, -12), (1.9, 2), (3.5, 4), (4.0, -14)]))
    m.look(yaw=m.c([(0, 10), (0.25, 12), (0.70, 10), (0.92, -42), (1.30, -42), (1.65, 6), (2.3, 22), (3.1, -4), (3.55, 4), (3.90, -46), (5.4, -44)]), pitch=m.c([(0, 30), (0.6, 30), (0.9, 6), (1.3, 6), (1.7, 32), (2.4, 30), (3.5, 30), (3.9, 2), (5.4, 4)]), w=0.9, tilt=m.c([(3.7, 0), (4.1, -7), (5.4, -6)]))
    m.hands([(0, "pinch"), (0.50, "pinch"), (0.75, "half"), (1.5, "open"), (3.6, "relaxed"), (4.0, "open")], [(0, "bill"), (deep, "bill"), (0.44, "bill_open"), (snap - 0.05, "pinch"), (snap + 0.08, "pinch"), (0.95, "open"), (1.3, "relaxed"), (1.9, "open")])
    lid = on_chest(m, SNAP, 0.030) + m.c([(0, (0.018, 0.030, 0.010)), (0.45, (0.018, 0.030, 0.010)), (snap, (0.030, 0.004, 0.010))])
    desk = lambda x, z, up: over(x, z, up)
    free = m.c([(1.0, desk(-0.66, 1.74, 0.09)), (1.9, desk(-0.60, 1.72, 0.055)), (2.6, desk(-0.57, 1.66, 0.06)), (3.5, desk(-0.60, 1.70, 0.05)), (3.95, (0.30, 1.16, 0.34)), (4.5, (0.31, 1.145, 0.34)), (5.4, (0.30, 1.10, 0.32))])
    m.reach("L", free, elbow=(0.8, -1, -0.3), fingers=m.c([(1.9, (0.15, -0.08, 1)), (3.5, (0.2, -0.1, 1)), (3.95, (0.5, 0.2, 1))]), palm=m.c([(1.5, (-0.1, -1, 0)), (3.5, (-0.1, -1, 0.1)), (3.95, (-0.35, 1, 0.1))]))
    how = dict(elbow=(0.7, -1, 0.1), fingers=(-0.75, 0.55, -0.20), palm=(-0.35, -0.25, -1))
    grab = held(m.copy().reach("L", lid, **how), "L", BILL)[0]
    m.reach("L", 2 * lid - grab, m.c([(0.72, 1), (1.05, 0)]), **how)
    low = m.c([(1.1, desk(-0.64, 1.96, 0.10)), (1.9, desk(-0.58, 1.93, 0.06)), (2.5, desk(-0.52, 1.86, 0.055)), (3.15, desk(-0.50, 2.02, 0.055)), (3.5, desk(-0.56, 2.0, 0.06)), (3.92, (-0.20, 1.17, 0.36)), (4.5, (-0.21, 1.15, 0.36)), (5.4, (-0.19, 1.10, 0.33))])
    m.reach("R", low, elbow=(-0.8, -1, -0.3), fingers=m.c([(1.9, (0.15, -0.08, 1)), (2.5, (0.3, -0.08, 1)), (3.15, (-0.25, -0.08, 1)), (3.92, (-0.4, 0.2, 1))]), palm=m.c([(1.5, (0.1, -1, 0)), (3.5, (0.1, -1, 0.1)), (3.92, (0.35, 1, 0.1))]))
    mouth = on_chest(m, SNAP, 0.010)  # the bills go down behind the flap; the cloth hides them
    put = mouth + m.c([(0, (-0.018, 0.105, 0.045)), (0.15, (-0.010, 0.066, 0.020)), (deep, (-0.004, 0.000, 0.003)), (0.40, (-0.006, 0.004, 0.012)), (0.52, (-0.020, 0.035, 0.045)), (1.0, (-0.03, -0.02, 0.14))])
    way = m.c([(0, (0.10, -1, -0.02)), (0.15, (0.08, -1, -0.55)), (deep, (0.05, -1, -1.3)), (0.5, (0.10, -1, 0))])
    bring(m, "R", BILL, put, m.c([(0.50, 1), (0.62, 0)]), y=way, z=(0.25, 0.10, 1), elbow=(-0.8, -0.9, 0.2))
    press = on_chest(m, SNAP, 0.012) + m.c([(0.50, (-0.01, 0.01, 0.04)), (snap, (0, 0, 0)), (snap + 0.06, (0, 0, 0)), (0.84, (-0.02, 0.0, 0.04))])
    how = dict(elbow=(-0.8, -0.9, 0.2), fingers=(0.85, 0.15, 0.25), palm=(0.25, 0, -1))
    tip = held(m.copy().reach("R", press, **how), "R", BILL)[0]
    m.reach("R", 2 * press - tip, m.c([(0.48, 0), (0.60, 1), (0.78, 1), (1.05, 0)]), **how)
    return m.event(deep, "pocket").event(snap, "snap").set_feet(f)


def leaning(start, seconds, fps=30, loop=False):
    """One hand on the hood, his weight on it, turned to Boone."""
    m = at_the_hood(start, seconds, fps, loop)
    f = m.feet()
    sway = wander(m.n, fps, 0.25, 9, loop)
    m.torso(nod=7, turn=-20 + 1.5 * sway, tilt=5)
    m.reach("L", over(-0.64, 1.66, 0.030), elbow=(1, -0.35, -0.5), fingers=(0.05, -0.12, 1), palm=(-0.05, -1, -0.10))
    return m, f


def lonnie_lean():
    """That thing you do. He has the whole night for this."""
    m, f = leaning(16.0, 6.0, loop=True)
    k = wander(m.n, 30, 0.5, 21, True)
    up = m.c([(0, 0.25), (0.9, 1), (2.0, 0.55), (3.1, 1), (4.2, 0.35), (6.0, 0.25)])
    m.look(yaw=-36 + 3 * k, pitch=7 + 3 * up, w=0.9, tilt=-4 + 2 * k)
    hand = np.stack([-0.20 - 0.05 * up, 1.06 + 0.14 * up + 0.01 * k, 0.24 + 0.14 * up], -1)
    m.reach("R", hand, elbow=(-0.6, -1, -0.25), fingers=np.stack([0.10 - 0.35 * up, 0.15 + 0.25 * up, np.ones(m.n)], -1), palm=np.stack([np.full(m.n, 0.9), 0.1 + 0.6 * up, np.zeros(m.n)], -1))
    return m.hands("open", [(0, "relaxed"), (0.9, "open"), (2.0, "half"), (3.1, "open"), (4.2, "half"), (6.0, "relaxed")]).set_feet(f)


def lonnie_snap():
    """"Where you go all still, and then..." One snap, and the hand stays up there a while."""
    m, f = leaning(5.0, 2.2, 60)
    snap = 0.35
    up = m.c([(0, 0.25), (0.26, 1), (1.25, 1), (1.95, 0.35), (2.2, 0.25)])
    pop = m.c([(0, 0), (snap - 0.03, 0), (snap + 0.03, 1), (0.70, 0.4), (2.2, 0)])
    m.look(yaw=-38, pitch=6 - 2 * up, w=0.9, tilt=-5)
    hand = np.stack([-0.22 - 0.08 * up - 0.015 * pop, 1.06 + 0.30 * up - 0.045 * pop, 0.24 + 0.14 * up], -1)
    m.reach("R", hand, elbow=(-0.6, -1, -0.1), fingers=np.stack([0.25 * np.ones(m.n), 0.85 - 0.5 * pop, 0.55 + 0.3 * pop], -1), palm=(0.8, 0.2, -0.45))
    return m.hands("open", [(0, "relaxed"), (0.24, "snap"), (snap - 0.03, "snap"), (snap + 0.03, "half"), (1.2, "half"), (1.8, "relaxed")]).event(snap, "snap").set_feet(f)


# ---------------------------------------------------------------- Boone
def own(p):
    return np.asarray(p) - [BOONE[0], 0, BOONE[1]]


LAP = np.array([-0.155, 0.752, 0.325])  # where he keeps the money afterwards, in his own space: the back of his hand lies on his thigh
ON_LAP = dict(fingers=(0.10, -0.42, 0.90), palm=(0.12, 0.90, 0.42))


def boone_take():
    """His free hand comes up, the stack lands in it. When the other hand lets go his fingers close round it; he weighs it, and takes it home."""
    m = sit_with_ice(6.0, 5.6, 60, yaw=[(0.4, -48), (1.1, -38), (3.3, -36), (4.2, -24), (4.9, -10)], pitch=[(0.4, 2), (1.1, 22), (1.8, 30), (4.0, 34), (4.9, 44)], tilt=-5)
    knee = m.copy()
    palm = own(PALM)
    m.hands("cup", [(0.45, "relaxed"), (1.05, "give_me"), (3.20, "give_me"), (3.46, "stack"), (3.95, "stack"), (4.15, "stack_push"), (4.45, "stack")])
    at = [(1.25, palm + [0.02, -0.01, 0])] + [(t, palm + [0.005 * (t > SLAP), down, 0]) for t, down in GIVES + [(2.23, -0.008)] + SECOND]
    at = m.c(at + [(3.48, palm + [0.01, 0.008, -0.01]), (3.72, palm + [0.015, -0.004, -0.01]), (3.92, palm + [0.02, 0.020, -0.01]), (4.30, palm + [0.025, 0.012, -0.01]), (4.65, palm + [0.08, 0.01, -0.01]), (5.25, LAP), (5.6, LAP)])
    fingers = [(3.5, (-ACROSS[2], 0, ACROSS[0])), (4.1, (-0.55, -0.06, 0.83)), (4.6, (-0.35, -0.05, 0.95)), (5.25, ON_LAP["fingers"])]
    palms = [(1.25, (0.10, 1, 0)), (SLAP, (0, 1, 0)), (3.5, (0, 1, 0)), (4.0, (0.16, 1, 0.14)), (4.6, (0.05, 1, 0.05)), (5.25, ON_LAP["palm"])]
    bring(m, "R", STACK, at, **across(m, "R", fingers, palms), elbow=(-0.55, -1, -0.45))
    return m.mix(knee, m.c([(0.45, 1), (1.15, 0)])).event(SLAP, "take")


def boone_cash():
    """The same seat, the same ice, and five hundred dollars on his knee."""
    m = sit_with_ice(6.0, 7.0, loop=True, yaw=-6, pitch=20, tilt=-8).hands("cup", "stack")
    rub = np.stack([0.002 * wander(m.n, 30, 0.5, 4, True), 0.003 * wander(m.n, 30, 0.35, 5, True), np.zeros(m.n)], -1)
    return bring(m, "R", STACK, LAP + rub, **across(m, "R", **ON_LAP), elbow=(-1, -0.5, -0.3))


def boone_look():
    """He looks at it. His thumb goes over the edge of the bills once, slowly, and then his eyes come up."""
    m = sit_with_ice(9.0, 3.4, 60, yaw=[(0, -8), (1.15, -8), (1.6, -40), (3.4, -42)], pitch=[(0, 40), (1.15, 42), (1.6, 6), (3.4, 4)], tilt=-6)
    m.hands("cup", [(0, "stack"), (0.20, "stack"), (0.55, "stack_push"), (0.95, "stack"), (3.4, "stack")])
    up = m.c([(0, 0.6), (0.35, 1), (1.3, 1), (2.1, 0)])[:, None]
    near = LAP + [0.03, 0.10, 0.07]
    how = across(m, "R", np.array(ON_LAP["fingers"]) * (1 - up) + np.array([0.35, -0.10, 0.95]) * up, np.array(ON_LAP["palm"]) * (1 - up) + np.array([0.12, 1, -0.20]) * up)
    return bring(m, "R", STACK, LAP * (1 - up) + near * up, **how, elbow=(-1, -0.6, -0.3))
