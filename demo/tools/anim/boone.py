"""Boone in the fight: a wrestler who learned to box. Low, balanced, chin down, nothing wasted."""

from fighter import *

FEET = {
    "L": Foot(x=0.10, z=0.25, yaw=np.radians(-12), knee=(0.05, 0.1, 1)),
    "R": Foot(x=-0.17, z=-0.24, yaw=np.radians(-52), pitch=17, knee=(-0.55, 0.1, 0.8)),
}
LEFT = ((0.115, 1.405, 0.335), (0.55, -1, 0.15), (-0.12, 0.80, 0.55), (-0.95, 0.05, -0.30))  # lead hand: out front, at his eyes
RIGHT = ((-0.134, 1.418, 0.242), (-0.75, -1, 0.10), (0.10, 0.95, 0.15), (0.90, 0.05, -0.30))  # back hand: on his cheekbone


def home(seconds=0.0, low=0.0):
    """The stance every clip starts from and comes back to."""
    m = stand("boone", (-0.01, 0.832 - low, -0.005), (6, -36, 0), FEET, seconds)
    m.torso(nod=13, turn=6).bend("L Clavicle", turn=-10, tilt=-3).bend("R Clavicle", turn=8, tilt=4)
    guard(m, LEFT, RIGHT)
    return m.look(yaw=0, pitch=11, tilt=3).hands("fist", "fist")


# ---------------------------------------------------------------- standing
def alive(m, name, start, k, arms=0.35):
    """The small shifting of a real boxer's guard, laid over the stance. The feet stay where they stand, and the hands do much
    less than his did: this man doesn't waste any."""
    f = m.feet()
    d = m.seconds
    r = take(name, "boone", fps=60)
    a, s = r.find_loop(start, d, 0.4)
    r = r.cut(a, a + s + 0.6).loop(s, 0.5)
    r = r.warp([(0, 0), (d, s)])
    m.alive(r, k, SPINE, hip=0).alive(r, k * arms, ARMS["L"] + ARMS["R"], hip=0)
    drift = r.hip - r.hip.mean(0)
    m.hip = m.hip + np.clip(blur(drift, 6, True), -0.03, 0.03) * k * 1.3
    m.hip[-1], m.rot[-1] = m.hip[0], m.rot[0]
    return m.set_feet(f)


def breathing(m, times, depth):
    """Chest and shoulders rise and fall this many times over the loop."""
    b = np.sin(2 * np.pi * times * m.t / m.seconds)
    m.bend("Spine2", nod=-1.6 * depth * b)
    for s, k in (("L", 1), ("R", -1)):
        m.bend(f"{s} Clavicle", tilt=-1.8 * k * depth * b)
    return m


def stance():
    return breathing(alive(home(5.0), "cmu/14_03", 25.0, 0.30), 2, 0.8).look(yaw=0, pitch=10, w=0.6)


def stance_tired():
    """His shoulders do the breathing, and the hands hang from them, too low and a little late."""
    m = alive(home(4.0, low=0.02), "cmu/14_03", 25.0, 0.42)
    breathing(m.torso(nod=6, eyes=0.7), 3, 2.6)
    for s, k in (("L", 1), ("R", -1)):
        wrist, elbow, palm = held(home, s)
        low = (wrist + [0.02 * k, -0.085, -0.02], elbow, palm)
        arm(m, s, [(0, *low), (m.seconds, *low)])
    return m.late(ARMS["L"][1:] + ARMS["R"][1:], 0.09, wrap=True)


SHELL_L = ((0.052, 1.415, 0.350), (0.15, -1, 0.25), (-0.05, 1, -0.18), (-0.45, 0.1, -0.9))
SHELL_R = ((-0.100, 1.410, 0.345), (-0.15, -1, 0.25), (0.05, 1, -0.18), (0.45, 0.1, -0.9))


def shell(seconds=0.0, w=1.0):
    """Both forearms up in front of his face, chin behind them."""
    m = home(seconds)
    m.move(y=m.c(w) * -0.035).torso(nod=m.c(w) * 7, turn=m.c(w) * 10)
    return guard(m, SHELL_L, SHELL_R, w).look(yaw=0, pitch=m.c(w) * 13 + 10, w=0.8).set_feet(home(seconds).feet())


def guard_loop():
    """Tight and quiet: his fists stay on his brow wherever his head goes."""
    m = breathing(alive(shell(3.0), "cmu/14_03", 25.0, 0.18), 1, 0.8)
    for s in "LR":
        fist = held(shell, s, world=True)
        arm(m, s, [(0, *fist), (m.seconds, *fist)], world=True, carry=head_went(m, shell))
    return m.late(ARMS["L"][1:] + ARMS["R"][1:], 0.05, wrap=True)


def guard_hit():
    """It lands on his forearms, and still moves all of him."""
    return knocked("boone_guard_hit", shell, [(0, 0), (0.07, 0.14), (0.32, 0.52)])


# ---------------------------------------------------------------- punches
def jab():
    """Stiff as a gate. The shoulder goes with it, and it comes home the way it went out."""
    e, hit = 0.367, 0.133
    m = home(e)
    real = (
        take("cmu/15_13", "boone", 70.10, 70.90, 60)
        .face(17, "Spine2", 0.0)
        .warp([(0, 0.02), (0.05, 0.07), (hit, 0.19), (0.18, 0.30), (0.31, 0.68), (e, 0.79)])
    )
    out = bump(m, 0.03, hit + 0.01, 0.19, 0.34)
    m.borrow(real, m.c([(0, 0.6), (0.20, 0.6), (e, 0)]), hip=0)
    m.move(x=0.015 * out, y=0.012 * out, z=0.105 * out).torso(nod=-13 * out, turn=-9 * out, eyes=0).bend(
        "L Clavicle", turn=-13 * out, tilt=14 * out
    )
    l, r = held(home, "L", True), held(home, "R", True)
    far = ((0.0, 1.70, 0.905), (0.75, -0.65, 0.0), (-0.15, -1, 0.05))  # on Truck's mouth, from where the game lets him throw it
    arm(
        m,
        "L",
        [
            (0, *l),
            (0.045, (0.105, 1.44, 0.41), (0.60, -0.95, 0.10), (-0.80, -0.55, -0.2)),
            (hit, *far),
            (0.165, *far),
            (0.25, (0.090, 1.52, 0.54), (0.65, -0.95, 0.05), (-0.7, -0.7, -0.2)),
            (0.345, *l),
            (e, *l),
        ],
        world=True,
    )
    arm(m, "R", [(0, *r), (e, *r)], world=True, carry=head_went(m, home)).look(yaw=0, pitch=14, tilt=4, w=0.95)
    return steps(
        m,
        home(),
        {
            "L": {
                "z": 0.06 * bump(m, 0.035, 0.115, 0.215, 0.32),
                "lift": hop(m, 0.01, 0.133, 0.035) + hop(m, 0.19, 0.345, 0.025),
            },
            "R": {"pitch": 10 * out},
        },
    ).event(hit, "hit")


def right():
    """The back foot turns over, the hip follows it, and the fist is the last thing to arrive."""
    e, hit = 0.60, 0.233
    m = home(e)
    real = (
        take("cmu/14_01", "boone", 17.70, 18.65, 60)
        .face(-44, "Spine2", 0.0)
        .warp([(0, 0.10), (0.09, 0.17), (hit, 0.335), (0.30, 0.42), (0.47, 0.74), (e, 0.94)])
    )
    k = m.c([(0, 0.88), (0.32, 0.88), (0.52, 0.35), (e, 0)])
    m.borrow(real, k, hip=k)
    go = bump(m, 0.05, hit, 0.30, 0.52)
    m.move(y=-0.02 * go).torso(nod=4 * go, eyes=0).bend("R Clavicle", turn=9 * go, tilt=-5 * go)
    l, r = held(home, "L", True), held(home, "R", True)
    far = ((0.0, 1.645, 0.80), (-0.85, -0.55, 0.0), (0.2, -1, 0.0))
    arm(
        m,
        "R",
        [
            (0, *r),
            (0.10, (-0.10, 1.42, 0.22), (-0.70, -1, 0.0), (0.85, -0.2, -0.2)),
            (hit, *far),
            (0.265, *far),
            (0.38, (-0.08, 1.51, 0.46), (-0.80, -0.85, 0.0), (0.7, -0.7, -0.2)),
            (0.53, *r),
            (e, *r),
        ],
        world=True,
    )
    arm(
        m,
        "L",
        [
            (0, *l),
            (0.14, (0.115, 1.44, 0.30), l[1], l[2]),
            (hit, (0.105, 1.45, 0.27), (0.7, -1, 0.0), (-0.9, 0.05, -0.4)),
            (0.33, (0.105, 1.45, 0.27), (0.7, -1, 0.0), (-0.9, 0.05, -0.4)),
            (0.53, *l),
            (e, *l),
        ],
        world=True,
        carry=head_went(m, home),
    ).look(yaw=0, pitch=14, tilt=-3, w=0.95)
    return steps(
        m,
        home(),
        {
            "L": {"yaw": 8 * go},
            "R": {
                "yaw": 48 * bump(m, 0.03, 0.21, 0.33, 0.54),
                "pitch": [(0, 0), (0.05, 4), (hit, 26), (0.32, 31), (0.53, 0), (e, 0)],
                "z": 0.02 * go,
            },
        },
    ).event(hit, "hit")


# ---------------------------------------------------------------- not being there
def ride(m):
    """Both hands stay in the guard and go wherever the chest goes."""
    for s in "LR":
        h = held(home, s)
        arm(m, s, [(0, *h), (m.seconds, *h)])
    return m


def slip(name, start, retime, k, sink=0.0, mirror=False, eyes=0.85):
    """Somebody who has really had to get out of the way of things. His body, Boone's feet, eyes on the man the whole time."""
    e = retime[-1][0]
    m = home(e)
    real = take(name, "boone", start, start + 1.0, 60, mirror=mirror).face(-30, "Spine2", 0.0).warp(retime)
    w = m.c([(0, k), (e * 0.62, k), (e, 0)])
    m.borrow(real, w, hip=w)
    m.move(y=-sink * bump(m, 0.0, 0.12, 0.24, e))
    return ride(m).look(yaw=0, pitch=2, w=eyes).set_feet(home(e).feet())


def slip_l():
    return slip("cmu/14_03", 18.60, [(0, 0.0), (0.12, 0.20), (0.24, 0.32), (0.433, 0.60)], 1.0, sink=0.03)


def slip_r():
    return slip("cmu/14_02", 20.21, [(0, 0.0), (0.11, 0.21), (0.23, 0.35), (0.433, 0.74)], 0.8, sink=0.05)


def slip_b():
    return slip("cmu/13_17", 25.40, [(0, 0.0), (0.13, 0.24), (0.24, 0.32), (0.433, 0.56)], 1.0)


# ---------------------------------------------------------------- getting hit
def hit(way):
    return knocked(f"boone_hit_{way}", home, [(0, 0), (0.10, 0.20), (0.40, 0.61)])


def hit_heavy(way):
    side = 1 if way == "l" else -1
    m = home(0.80)
    go = bump(m, 0.13, 0.28, 0.52, 0.73)
    return knocked(
        f"boone_hit_heavy_{way}",
        home,
        [(0, 0), (0.17, 0.30), (0.80, 1.04)],
        {"R": {"z": -0.17 * go, "x": -0.05 * side * go, "lift": hop(m, 0.10, 0.31, 0.05) + hop(m, 0.49, 0.76, 0.04)}},
    )


def hit_body():
    return knocked("boone_hit_body", home, [(0, 0), (0.10, 0.15), (0.60, 0.70)])


def stagger():
    """Three steps to stay up."""
    m = home(1.2)
    r, l = bump(m, 0.12, 0.25, 0.70, 0.90), bump(m, 0.31, 0.45, 0.92, 1.10)
    feet = {
        "R": {"z": -0.27 * r, "x": -0.10 * r, "yaw": -14 * r, "lift": hop(m, 0.09, 0.28, 0.07) + hop(m, 0.67, 0.93, 0.05)},
        "L": {"z": -0.18 * l, "x": -0.09 * l, "yaw": 16 * l, "lift": hop(m, 0.28, 0.48, 0.06) + hop(m, 0.90, 1.13, 0.04)},
    }
    return (
        knocked("boone_stagger", home, [(0, 0), (0.22, 0.30), (1.2, 1.40)], feet, back=0.66)
        .event(0.28, "step")
        .event(0.48, "step")
        .event(0.93, "step")
    )


def shoved():
    m = home(0.60)
    go = bump(m, 0.06, 0.18, 0.36, 0.55)
    return knocked(
        "boone_shoved",
        home,
        [(0, 0), (0.16, 0.21), (0.60, 0.80)],
        {"L": {"z": 0.20 * go, "lift": hop(m, 0.04, 0.20, 0.05) + hop(m, 0.33, 0.58, 0.04)}},
    ).event(0.20, "step")


# ---------------------------------------------------------------- out
def ko_back():
    return out_cold("boone_ko_back")


def ko_front():
    return out_cold("boone_ko_front", free=0.75)
