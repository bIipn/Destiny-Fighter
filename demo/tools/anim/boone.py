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
