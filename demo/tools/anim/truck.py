"""Truck: two hundred and eighty pounds, upright, unhurried, everything a beat late."""

from fighter import *

FEET = {
    "L": Foot(x=0.205, z=0.21, yaw=np.radians(3), knee=(0.2, 0.1, 1)),
    "R": Foot(x=-0.245, z=-0.25, yaw=np.radians(-42), knee=(-0.55, 0.1, 0.9)),
}
# Lazy hands, chest height, half closed: wrist, elbow points, fingers point, palm faces.
LEFT = ((0.215, 1.335, 0.42), (0.9, -1, 0.0), (-0.25, 0.55, 0.80), (-0.75, -0.45, -0.25))
RIGHT = ((-0.235, 1.315, 0.27), (-1, -0.9, 0.0), (0.25, 0.65, 0.65), (0.75, -0.35, -0.35))


def home(seconds=0.0, low=0.0):
    m = stand("truck", (-0.015, 0.925 - low, -0.03), (-2, -24, 0), FEET, seconds)
    m.torso(nod=6, turn=4).bend("L Clavicle", turn=-5, tilt=4).bend("R Clavicle", turn=5, tilt=-4)
    return guard(m, LEFT, RIGHT).look(yaw=0, pitch=9, tilt=-3).hands("loose", "loose")


# ---------------------------------------------------------------- standing and walking
def heavy(m, breaths, depth, sway=1.0):
    """Big slow breaths that lift the shoulders, and a weight shift from boot to boot. The belly and the arms follow late."""
    f = m.feet()
    a = 2 * np.pi * m.t / m.seconds
    b = np.sin(breaths * a)
    m.move(
        x=0.022 * sway * np.sin(a + 0.6), y=-0.006 * sway * np.cos(2 * a) + 0.004 * depth * b, z=0.012 * sway * np.sin(a + 2.0)
    )
    m.torso(tilt=-2.2 * sway * np.sin(a + 0.2), nod=-1.6 * depth * b, turn=2.0 * sway * np.sin(a - 0.5), eyes=0.6)
    for s, k in (("L", 1), ("R", -1)):
        late = np.sin(breaths * (a - 0.35))
        m.bend(f"{s} Clavicle", tilt=-3.0 * k * depth * late).bend(
            f"{s} Forearm", nod=2.5 * depth * late + 2 * sway * np.sin(a + k)
        )
    return m.set_feet(f)


def stance():
    return heavy(home(5.0), 2, 0.9)


def stance_tired():
    m = home(4.0, low=0.02).torso(nod=9, eyes=0.8)
    for s, k in (("L", 1), ("R", -1)):
        m.reach(s, m.pos(f"{s} Hand") + [0.02 * k, -0.12, -0.05])
    return heavy(m, 3, 2.4, 1.3)


def stalk():
    """Walking a man down: hips square, weight rolling from boot to boot, hands up because somebody told him to."""
    r = take("cmu/17_09", "truck", 32.4, 35.9, 60).straighten()
    f = r.feet()
    for s in "LR":
        f[s].pitch = np.where(f[s].pitch < 0, 0.7 * f[s].pitch, f[s].pitch)  # flat boots
    r.move(y=-0.06).set_feet(f).longer(1.17)
    a, d = r.find_loop(0.97, 1.33, 0.2)
    m = r.cut(a, a + d + 0.2).loop(d, 0.2).tread(fade=0.08, strike=0.04, clear=0.04).speed(1.2)
    m.torso(nod=5, eyes=0.8)
    roll = blur(m.hip, 2, True) - m.hip.mean(0)
    lag = int(0.10 * m.fps)
    bob = np.roll(roll[:-1], lag, 0)[np.r_[np.arange(m.n - 1), 0]] * [0.6, 1.4, 0.3]
    m.reach("L", head_space(m, 0.21, -0.25, 0.36) + bob, elbow=LEFT[1], fingers=LEFT[2], palm=LEFT[3])
    m.reach("R", head_space(m, -0.23, -0.27, 0.27) + bob, elbow=RIGHT[1], fingers=RIGHT[2], palm=RIGHT[3])
    m.look(yaw=0, pitch=9, w=0.75).hands("loose", "loose")
    m.hip[-1], m.rot[-1] = m.hip[0], m.rot[0]
    low = m.lowest()
    for s in "LR":
        up = low[s][:-1] > 0.025
        k = np.flatnonzero(up & ~np.roll(up, -1))
        m.event(m.t[(k[-1] + 1) % (m.n - 1)], "step")
    return m


# ---------------------------------------------------------------- what he throws
def paw():
    """More of a shove than a jab: he puts the hand out there and leans on it."""
    e, hit = 0.60, 0.233
    m = home(e)
    out = bump(m, 0.04, hit + 0.02, 0.32, 0.56)
    real = (
        take("cmu/15_13", "truck", 62.45, 63.45, 60)
        .face(0, "Spine2", 0.0)
        .warp([(0, 0.06), (0.10, 0.20), (hit, 0.42), (0.34, 0.54), (e, 0.98)])
    )
    m.borrow(real, m.c([(0, 0.7), (0.34, 0.7), (e, 0)]), hip=0).move(z=0.08 * out, y=-0.02 * out).bend(
        "L Clavicle", turn=-13 * out, tilt=4 * out
    )
    l, r = held(home, "L", True), held(home, "R", True)
    far = ((0.02, 1.62, 0.86), (0.8, -0.8, 0.0), (-0.15, -1, 0.0))
    arm(
        m,
        "L",
        [
            (0, *l),
            (0.10, (0.18, 1.41, 0.50), (0.8, -1, 0), (-0.7, -0.6, -0.2)),
            (hit, *far),
            (0.30, *far),
            (0.43, (0.12, 1.47, 0.62), (0.8, -1, 0), (-0.6, -0.7, -0.2)),
            (0.57, *l),
            (e, *l),
        ],
        world=True,
    )
    arm(m, "R", [(0, *r), (hit, (-0.235, 1.34, 0.24), r[1], r[2]), (e, *r)], world=True)
    return steps(m, home(), {"R": {"pitch": 10 * out}}).look(yaw=0, pitch=10, w=0.8).event(hit, "hit")


def hook():
    """A long left that starts down by his belt and comes around the corner with the whole shed behind it."""
    e, hit = 0.80, 0.333
    m = home(e)
    load = bump(m, 0.0, 0.12, 0.17, 0.30)
    go = m.c([(0, 0), (0.15, 0), (hit, 0.9), (0.44, 1), (0.70, 0.15), (e, 0)])
    real = (
        take("cmu/14_01", "truck", 13.35, 14.45, 60)
        .face(0, "Spine2", 0.0)
        .warp([(0, 0), (0.10, 0.17), (0.20, 0.34), (hit, 0.53), (0.52, 0.74), (e, 1.0)])
    )
    m.borrow(real, m.c([(0, 0), (0.08, 0.85), (0.48, 0.85), (e - 0.05, 0.05), (e, 0)]), hip=0)
    m.move(x=0.05 * load - 0.05 * go, y=-0.045 * load - 0.02 * go, z=-0.02 * load + 0.10 * go).torso(nod=6 * go).bend(
        "L Clavicle", turn=-10 * go
    )
    l, r = held(home, "L", True), held(home, "R")
    arm(
        m,
        "L",
        [
            (0, *l),
            (0.08, (0.32, 1.18, 0.24), (0.7, -0.5, -0.6), (-0.9, 0.0, 0.2)),
            (0.145, (0.43, 1.05, 0.05), (0.6, 0.0, -0.9), (-0.9, 0.2, 0.3)),  # down by his belt and behind him
            (0.20, (0.56, 1.25, 0.09), (0.7, 0.15, -0.8), (-0.8, 0.0, 0.0)),
            (0.26, (0.61, 1.51, 0.29), (0.75, 0.35, -0.6), (-0.6, -0.4, -0.2)),  # up early and wide: to be ducked, not leaned away from
            (0.30, (0.48, 1.60, 0.56), (0.8, 0.45, -0.4), (-0.5, -0.6, -0.4)),
            (hit, (0.25, 1.605, 0.73), (0.95, 0.4, 0.0), (-0.2, -0.6, -0.8)),
            (0.37, (-0.02, 1.60, 0.74), (0.9, 0.35, 0.3), (0.0, -0.6, -0.9)),
            (0.42, (-0.26, 1.55, 0.62), (0.8, 0.2, 0.6), (0.2, -0.6, -0.9)),
            (0.50, (-0.28, 1.46, 0.48), (0.7, -0.2, 0.7), (0.2, -0.5, -0.9)),
            (0.65, (0.06, 1.36, 0.42), (0.9, -0.8, 0.2), l[2]),
            (e, *l),
        ],
        world=True,
    )
    arm(
        m,
        "R",
        [
            (0, *r),
            (0.17, (-0.16, -0.24, 0.27), r[1], r[2]),
            (hit, (-0.20, -0.22, 0.20), r[1], r[2]),
            (0.52, (-0.22, -0.26, 0.20), r[1], r[2]),
            (e, *r),
        ],
    )
    return steps(m, home(), {"L": {"pitch": 24 * go, "yaw": -34 * go}}).look(yaw=0, pitch=11, w=0.75).event(hit, "hit")


TELL, HIT = 0.10, 0.75


def wide(seconds, retime, back):
    """The big right, up to and through the hit: a recorded swing with a longer wind-up.

    His weight sinks onto the back boot, the left hand drifts to his chest and his back turns to you. Then the hips go, the
    chest is dragged after them, and the fist arrives last. retime fits the recorded swing to the clip; back is when the right
    hand is on its way home again."""
    e = seconds
    m = home(e)
    swing = take("cmu/14_01", "truck", 36.8, 38.0, 60).face(0, "Spine2", 0.0).warp(retime)
    hips = m.c([(0, 0), (TELL, 0.16), (0.34, 0.92), (0.45, 1), (0.57, 0.55), (0.67, 0), (e, 0)])
    chest = m.c([(0, 0), (TELL, 0.10), (0.38, 0.92), (0.52, 1), (0.64, 0.62), (0.80, 0), (e, 0)])
    drive = m.c([(0, 0), (0.46, 0), (0.62, 0.5), (HIT, 0.88), (0.93, 1), (1.15, 0.92), (e - 0.13, 0), (e, 0)])
    fold = m.c([(0, 0), (0.62, 0), (HIT, 0.45), (0.92, 1), (1.12, 0.85), (e - 0.2, 0), (e, 0)])
    m.borrow(swing, m.c([(0, 0), (0.3, 1), (1.1, 1), (e - 0.15, 0.4), (e, 0)]), hip=0)
    m.move(x=-0.07 * hips + 0.05 * drive, y=-0.09 * hips - 0.06 * drive, z=-0.17 * hips + 0.21 * drive)
    m.bend("Bip01", turn=-24 * hips, tilt=6 * hips).torso(turn=-36 * chest, nod=-8 * chest + 15 * fold, tilt=8 * chest - 11 * fold)
    m.bend("R Clavicle", turn=-14 * chest, tilt=-6 * fold)
    r, l = held(home, "R"), held(home, "L")
    arm(
        m,
        "R",
        [
            (0.00, *r),
            (0.17, (-0.43, -0.40, 0.12), (-0.70, -0.45, -0.55), (0.6, -0.3, 0.6)),  # the hand falls away from the guard
            (0.33, (-0.54, -0.10, -0.17), (-0.75, -0.25, -0.65), (0.7, -0.5, 0.4)),
            (0.52, (-0.49, 0.19, -0.22), (-0.92, 0.05, -0.40), (0.4, -0.4, 0.8)),  # cocked above his ear, where the whole lot can see it
            (0.62, (-0.56, 0.16, -0.16), (-0.90, 0.15, -0.42), (0.5, -0.6, 0.6)),  # the elbow leads, the hand is still behind
            (0.70, (-0.79, 0.09, 0.06), (-0.80, 0.40, -0.35), (0.5, -0.8, 0.1)),
            (HIT, (-0.64, 0.01, 0.33), (-0.80, 0.55, 0.00), (0.5, -0.8, -0.2)),
            (0.80, (-0.41, 0.04, 0.52), (-0.75, 0.65, 0.05), (0.4, -0.8, -0.3)),  # through him and past him, the arm still long
            (0.86, (-0.17, -0.01, 0.56), (-0.80, 0.55, 0.20), (0.2, -0.8, -0.5)),
            (0.95, (0.00, -0.14, 0.50), (-0.85, 0.35, 0.35), (0.1, -0.7, -0.7)),
            (1.07, (0.06, -0.29, 0.40), (-0.88, 0.05, 0.45), (0.0, -0.6, -0.8)),  # wrapped around himself
            (back, (-0.13, -0.40, 0.36), (-0.90, -0.50, 0.20), (0.5, -0.5, -0.5)),
            (e, *r),
        ],
        through=((-0.07, 1.61, 0.84), HIT, 0.14, 0.18),
    )
    arm(
        m,
        "L",
        [
            (0.00, *l),
            (0.12, (0.20, -0.30, 0.38), (0.9, -0.9, 0.0), l[2]),
            (0.42, (0.06, -0.36, 0.27), (0.9, -0.9, -0.2), (-0.3, -0.2, -0.9)),
            (0.72, (0.20, -0.34, 0.21), (0.8, -0.6, -0.8), (-0.5, -0.2, -0.7)),
            (0.95, (0.31, -0.41, 0.15), (0.7, -0.5, -0.9), (-0.9, 0.0, -0.2)),  # the left elbow goes back as the right comes through
            (e, *l),
        ],
    )
    return m, drive


def wide_right():
    """Everything he has."""
    e = 1.75
    m, drive = wide(e, [(0, 0.07), (0.44, 0.30), (0.59, 0.39), (HIT, 0.55), (1.10, 0.88), (e, 1.2)], 1.38)
    steps(
        m,
        home(),
        {
            "L": {"z": 0.11 * bump(m, 0.54, 0.66, 1.24, 1.46), "lift": hop(m, 0.50, 0.70, 0.045) + hop(m, 1.2, 1.5, 0.035)},
            "R": {
                "yaw": [(0, 0), (TELL, -4), (0.20, -14), (0.50, -14), (HIT, 44), (0.95, 62), (1.15, 62), (1.55, 0), (e, 0)],
                "pitch": [(0, 0), (0.05, 9), (TELL, 0), (0.52, 0), (HIT, 38), (0.95, 48), (1.15, 40), (1.5, 0), (e, 0)],
                "z": 0.05 * drive,
            },
        },
    )
    m.look(yaw=0, pitch=12, tilt=0, w=m.c([(0, 1), (0.72, 0.9), (0.92, 0.5), (1.3, 0.8), (e, 1)]))
    return (
        m.warp([(0, 0), (HIT, HIT), (0.93, 0.93), (1.30, 1.54)]).event(TELL, "tell").event(HIT, "hit")
    )  # the last bit of the way home is the game's blend


def wide_right_miss():
    """Nothing there. It takes him with it."""
    e = 1.95
    m, drive = wide(e, [(0, 0.07), (0.44, 0.30), (0.59, 0.39), (HIT, 0.55), (1.10, 0.86), (1.5, 0.95), (e, 1.2)], 1.5)
    over = bump(m, 0.76, 1.02, 1.22, 1.78)
    go = bump(m, 0.76, 1.0, 1.35, 1.75)
    m.move(x=0.10 * over, y=-0.07 * over, z=0.24 * over).torso(nod=17 * over, turn=8 * over, eyes=0.3)
    high = [(0, (0, 0, 0)), (HIT, (0, 0, 0)), (0.80, (0.04, 0.18, -0.04)), (0.87, (0.05, 0.26, -0.06)), (1.02, (0, 0.10, 0)), (1.2, (0, 0, 0))]
    m.reach("R", m.pos("R Hand") + m.c(high))  # it sails over the man who went under it, whichever way he went
    steps(
        m,
        home(),
        {
            "L": {"z": 0.11 * bump(m, 0.54, 0.66, 1.44, 1.68), "lift": hop(m, 0.50, 0.70, 0.045) + hop(m, 1.4, 1.72, 0.035)},
            "R": {
                "yaw": [(0, 0), (TELL, -4), (0.20, -14), (0.50, -14), (HIT, 44), (1.0, 62), (1.35, 62), (1.72, 0), (e, 0)],
                "pitch": [(0, 0), (0.05, 9), (TELL, 0), (0.52, 0), (HIT, 38), (0.98, 4), (1.35, 0), (e, 0)],
                "z": 0.64 * go,
                "x": 0.14 * go,
                "lift": hop(m, 0.76, 1.0, 0.075) + hop(m, 1.35, 1.75, 0.05),
            },
        },
    )
    m.look(yaw=0, pitch=14, tilt=0, w=m.c([(0, 1), (0.72, 0.9), (0.95, 0.15), (1.5, 0.7), (e, 1)]))
    return m.warp([(0, 0), (HIT, HIT), (1.05, 1.05), (1.60, 1.80)]).event(TELL, "tell").event(HIT, "hit").event(1.0, "step")


# ---------------------------------------------------------------- what gets to him, and what doesn't
def laugh():
    """Eats one and grins. Hands down by his belt, head back, then he rolls his shoulders like he's settling a pack."""
    e = 1.40
    m = home(e)
    f = m.feet()
    t = m.t
    back = bump(m, 0.0, 0.25, 0.85, 1.30)
    p = np.clip((t - 0.72) / 0.60, 0, 1)
    roll, k = 2 * np.pi * p, np.sin(np.pi * p)
    real = take("rbx/m_gestic_laugh_loud", "truck", 0.3, 1.95, 60).warp([(0, 0), (0.28, 0.62), (0.80, 1.05), (e, 1.65)])
    m.borrow(real, 1.15 * back, bones=TRUNK + [B["Head"]], hip=0)
    ha = np.sin(2 * np.pi * 4.6 * t) * m.c([(0, 0), (0.18, 0.4), (0.35, 1), (0.85, 0.6), (1.1, 0), (e, 0)])
    m.torso(nod=1.7 * ha, turn=5 * np.sin(roll) * k, tilt=-3 * back).bend("Head", nod=1.6 * ha, tilt=5 * back).move(
        y=0.004 * ha, z=-0.035 * back, x=-0.02 * back
    )
    for s, x in (("L", 1), ("R", -1)):
        m.bend(f"{s} Clavicle", tilt=-x * (15 * np.sin(roll + 0.6) * k + 3.0 * ha), turn=x * 11 * np.cos(roll) * k)
        h = held(home, s)
        arm(
            m,
            s,
            [
                (0, *h),
                (0.26, (0.41 * x, -0.50, 0.27), (0.9 * x, -0.6, -0.6), (0.1 * x, 1, 0.3)),
                (0.72, (0.45 * x, -0.47, 0.30), (0.9 * x, -0.6, -0.6), (0.0, 1, 0.4)),
                (1.05, (0.33 * x, -0.42, 0.33), (0.9 * x, -0.8, -0.3), (-0.5 * x, 0.4, -0.1)),
                (e, *h),
            ],
        )
    fingers = [(0, "loose"), (0.25, "relaxed"), (0.9, "relaxed"), (e, "loose")]
    return m.hands(fingers, fingers).set_feet(f)


def doubled(m, down, breath, square=1.0, lift=0.0):
    """Hands on his thighs, the back heaving. down: how far he has got there; breath: his ribs, -1 to 1; square: how far his
    back foot has come up beside the other one, because nobody gets his breath back standing sideways; lift: that foot's height.
    """
    f = m.feet()
    f["R"] = f["R"].mix(Foot(m.n, x=-0.26, z=-0.03, yaw=np.radians(-24)), square)
    f["R"].lift = f["R"].lift + lift
    for s, k in (("L", 1), ("R", -1)):
        f[s].knee = unit(f[s].knee * (1 - down[:, None]) + np.array([0.4 * k, 0.1, 1]) * down[:, None])
    b = breath * down
    m.bend("Bip01", nod=34 * down, turn=22 * down).move(y=-0.18 * down + 0.009 * b, z=-0.13 * down)
    m.torso(nod=40 * down + 5 * b, turn=-4 * down, eyes=0.35, share=(0.42, 0.33, 0.25)).set_feet(f)
    for s, k in (("L", 1), ("R", -1)):
        m.bend(f"{s} Clavicle", tilt=-6 * k * b)
        spot = on_thigh(m, s, 0.18, 0.045, 0.108, 0.08)
        m.reach(s, spot, w=down, elbow=(k, 0.3, 0), fingers=(-0.45 * k, -0.75, 0.5), palm=(-0.15 * k, -0.75, -0.65))
    return m


def winded():
    """Hands on his thighs, back heaving, and up again because he has to."""
    e = 1.667
    m = home(e)
    down = m.c([(0, 0), (0.40, 1), (1.12, 1), (e, 0)])
    square, lift = bump(m, 0.06, 0.32, 1.22, 1.52), hop(m, 0.05, 0.33, 0.05) + hop(m, 1.21, 1.53, 0.05)
    doubled(m, down, np.sin(2 * np.pi * (m.t - 0.25) / 0.52), square, lift)
    fingers = [(0, "loose"), (0.32, "splay"), (1.15, "splay"), (1.6, "loose")]
    return m.hands(fingers, fingers)


def winded_loop():
    """The same, for as long as you like: the minute between rounds."""
    e = 5.4
    m = home(e)
    a = 2 * np.pi * m.t / e
    m.move(x=0.010 * np.sin(a)).set_feet(home(e).feet())
    doubled(m, np.ones(m.n), np.sin(9 * a + 0.5 * np.sin(a)) * (0.85 + 0.25 * np.sin(2 * a)))
    return m.bend("Head", nod=5 * np.sin(a + 1), turn=4 * np.sin(2 * a)).hands("splay", "splay")


def hit(way):
    return knocked(f"truck_hit_{way}", home, [(0, 0), (0.11, 0.20), (0.40, 0.60)])


def hit_heavy(way):
    side = 1 if way == "l" else -1
    m = home(0.80)
    go = bump(m, 0.15, 0.30, 0.52, 0.73)
    back_foot = {"z": -0.17 * go, "x": -0.05 * side * go, "lift": hop(m, 0.12, 0.33, 0.05) + hop(m, 0.49, 0.76, 0.04)}
    return knocked(f"truck_hit_heavy_{way}", home, [(0, 0), (0.18, 0.30), (0.80, 1.03)], {"R": back_foot})


def hit_body():
    return knocked("truck_hit_body", home, [(0, 0), (0.11, 0.15), (0.60, 0.70)])


def stagger():
    """Three steps to stay up, and the ground feels every one."""
    m = home(1.2)
    r, l = bump(m, 0.13, 0.27, 0.70, 0.90), bump(m, 0.33, 0.47, 0.92, 1.10)
    feet = {
        "R": {"z": -0.28 * r, "x": -0.10 * r, "yaw": -12 * r, "lift": hop(m, 0.10, 0.30, 0.07) + hop(m, 0.67, 0.93, 0.05)},
        "L": {"z": -0.19 * l, "x": -0.10 * l, "yaw": 14 * l, "lift": hop(m, 0.30, 0.50, 0.06) + hop(m, 0.90, 1.13, 0.04)},
    }
    return (
        knocked("truck_stagger", home, [(0, 0), (0.23, 0.30), (1.2, 1.38)], feet, back=0.66)
        .event(0.30, "step")
        .event(0.50, "step")
        .event(0.93, "step")
    )


def shoved():
    m = home(0.60)
    go = bump(m, 0.07, 0.20, 0.36, 0.55)
    front = {"z": 0.20 * go, "lift": hop(m, 0.05, 0.22, 0.05) + hop(m, 0.33, 0.58, 0.04)}
    return knocked("truck_shoved", home, [(0, 0), (0.18, 0.22), (0.60, 0.80)], {"L": front}).event(0.22, "step")


# ---------------------------------------------------------------- out
def ko_back():
    """Goes over like a tree."""
    return out_cold("truck_ko_back", 1.1)


def ko_front():
    return out_cold("truck_ko_front", 1.05, belly=0.06, free=1.05)
