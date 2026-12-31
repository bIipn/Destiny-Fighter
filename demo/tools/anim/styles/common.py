"""The moves everybody has: made on Boone, from his stance and back to it, and played on every body."""

from boone import home
from styles.kit import *

FIST = ("fist", "fist")


def fists(m):
    return straight_wrists(m).hands(*FIST)


# ---------------------------------------------------------------- hands
def hook():
    """The lead hand comes round the corner, elbow as high as the fist, the front foot grinding out a cigarette."""
    e, hit = 0.70, 0.25
    real = piece("cmu/14_01", 13.35, 14.45, [(0, 0.10), (0.10, 0.25), (0.17, 0.40), (hit, 0.53), (0.36, 0.66), (e, 1.0)], face=-20)
    m = act(home, real, [(0, 0), (0.07, 0.85), (0.38, 0.85), (e - 0.12, 0.05), (e, 0)], hip=0.6, bones=TRUNK)
    load, go = swell(m, (0.09, 1), (0.16, 0.6), (hit, 0)), swell(m, (0.13, 0), (hit, 1), (0.32, 1), (0.56, 0.1))
    m.move(x=0.03 * load - 0.03 * go, y=-0.05 * load - 0.02 * go, z=0.09 * go).torso(turn=10 * load - 20 * go, tilt=-5 * go)
    l, r = held(home, "L", True), held(home, "R", True)
    arm(m, "L", [
        (0, *l),
        (0.09, (0.27, 1.34, 0.26), (0.9, -0.7, -0.3), (-0.9, -0.1, 0.0)),
        (0.17, (0.42, 1.50, 0.36), (0.9, 0.2, -0.5), (-0.7, -0.6, -0.1)),
        (hit, (0.17, 1.60, 0.72), (0.95, 0.25, -0.05), (0.0, -0.7, -0.7)),
        (0.30, (-0.10, 1.60, 0.66), (0.95, 0.2, 0.25), (0.1, -0.7, -0.7)),
        (0.38, (-0.14, 1.52, 0.50), (0.9, -0.1, 0.4), (0.1, -0.5, -0.8)),
        (0.54, (0.08, 1.42, 0.36), (0.7, -0.9, 0.2), l[2]),
        (e, *l),
    ], world=True)
    arm(m, "R", [(0, *r), (e, *r)], world=True, carry=head_went(m, home))
    m.look(yaw=0, pitch=12, tilt=4, w=0.9)
    return steps(m, home(), {
        "L": {"yaw": -42 * go, "pitch": 26 * go, "z": 0.05 * go, "lift": hop(m, 0.02, 0.15, 0.02)},
        "R": {"yaw": -8 * go, "pitch": 6 * go},
    }).event(hit, "hit")


def overhand():
    """He lets the whole right side drop, and throws the fist over the top like a rock over a fence."""
    e, hit = 0.92, 0.35
    real = piece("cmu/14_01", 36.8, 38.0, [(0, 0.10), (0.17, 0.30), (0.26, 0.40), (hit, 0.55), (0.50, 0.72), (e, 1.1)], face=-10)
    m = act(home, real, [(0, 0), (0.10, 0.5), (0.45, 0.6), (e - 0.2, 0.1), (e, 0)], hip=0.4, bones=TRUNK)
    load, go = swell(m, (0.16, 1), (0.24, 0.7), (hit, 0)), swell(m, (0.20, 0), (hit, 0.9), (0.42, 1), (0.72, 0.1))
    m.move(x=-0.04 * load + 0.09 * go, y=-0.05 * load - 0.12 * go, z=-0.05 * load + 0.16 * go)
    m.torso(turn=-16 * load + 26 * go, nod=-6 * load + 20 * go, tilt=6 * load - 20 * go)
    l, r = held(home, "L", True), held(home, "R")
    arm(m, "R", [
        (0, *r),
        (0.12, (-0.30, -0.08, 0.02), (-0.9, -0.5, -0.5), (0.8, 0.0, 0.3)),
        (0.22, (-0.42, 0.18, -0.10), (-0.9, 0.3, -0.5), (0.5, -0.4, 0.6)),
        (0.29, (-0.36, 0.40, 0.20), (-0.9, 0.6, -0.1), (0.3, -0.9, 0.2)),
        (hit, (-0.12, 0.26, 0.56), (-0.9, 0.5, 0.1), (0.1, -0.9, -0.4)),
        (0.42, (0.06, -0.06, 0.52), (-0.9, 0.3, 0.3), (0.0, -0.7, -0.7)),
        (0.54, (0.06, -0.26, 0.36), (-0.9, -0.3, 0.3), (0.2, -0.4, -0.8)),
        (0.74, (-0.08, -0.12, 0.26), (-0.8, -0.9, 0.1), r[2]),
        (e, *r),
    ], through=((-0.05, 1.64, 0.78), hit, 0.10, 0.12))
    arm(m, "L", [(0, *held(home, "L")), (0.2, (0.13, 0.0, 0.30), (0.7, -1, 0), (-0.9, 0, -0.3)), (0.45, (0.16, -0.10, 0.16), (0.8, -1, -0.3), (-0.9, 0, -0.3)), (e, *held(home, "L"))])
    m.look(yaw=0, pitch=16, tilt=-4, w=0.85)
    return steps(m, home(), {
        "L": {"z": 0.07 * bump(m, 0.16, 0.30, 0.55, 0.80), "lift": hop(m, 0.14, 0.33, 0.03) + hop(m, 0.55, 0.82, 0.025)},
        "R": {"yaw": 56 * go - 6 * load, "pitch": 34 * go - 10 * load, "z": 0.05 * go, "x": 0.03 * go},
    }).event(hit, "hit")


def upper():
    """Down on the back leg, and up through the floor of his chin."""
    e, hit = 0.70, 0.183
    real = piece("cmu/13_17", 10.30, 11.70, [(0, 0.16), (0.06, 0.40), (0.12, 0.55), (hit, 0.70), (0.26, 0.80), (0.40, 0.92), (e, 1.30)], face=-30)
    m = act(home, real, [(0, 0), (0.06, 0.9), (0.30, 1), (0.42, 0.7), (e - 0.08, 0), (e, 0)], hip=0.8)
    land(m, "R", (-0.02, 1.42, 0.60), hit, 0.09, 0.14)
    m.look(yaw=0, pitch=8, tilt=0, w=0.7)
    go = swell(m, (0.09, 0), (hit, 0.9), (0.27, 1), (0.50, 0.1))
    return fists(steps(m, home(), {
        "L": {"yaw": 10 * go},
        "R": {"yaw": 46 * go, "pitch": 34 * go, "z": 0.04 * go},
    })).event(hit, "hit")


def body_l():
    """The left goes to the liver: a drop, a lean, the elbow riding on the hip."""
    e, hit = 0.62, 0.217
    real = piece("cmu/14_03", 26.7, 27.7, face=-20)
    m = home(e)
    load, go = swell(m, (0.09, 1), (0.15, 0.6), (hit, 0)), swell(m, (0.10, 0), (hit, 1), (0.28, 1), (0.48, 0.1))
    down = swell(m, (0.10, 0.9), (hit, 1), (0.30, 0.9), (0.52, 0.1))
    m.move(x=0.07 * down - 0.02 * go, y=-0.14 * down, z=0.05 * down + 0.07 * go)
    m.torso(turn=14 * load - 30 * go, nod=13 * down, tilt=-13 * down)
    l, r = held(home, "L"), held(home, "R", True)
    arm(m, "L", [
        (0, *l),
        (0.10, (0.26, -0.26, 0.14), (0.7, -0.8, -0.6), (-0.6, 0.6, 0.2)),
        (0.16, (0.32, -0.32, 0.26), (0.8, -0.5, -0.7), (-0.7, 0.5, 0.1)),
        (hit, (0.10, -0.26, 0.52), (0.9, -0.3, -0.5), (-0.6, 0.4, -0.6)),
        (0.27, (-0.02, -0.24, 0.48), (0.9, -0.3, -0.2), (-0.4, 0.4, -0.8)),
        (0.42, (0.10, -0.12, 0.34), (0.7, -0.9, 0.0), l[2]),
        (e, *l),
    ], through=((0.20, 1.10, 0.72), hit, 0.10, 0.12))
    arm(m, "R", [(0, *r), (e, *r)], world=True, carry=head_went(m, home))
    m.look(yaw=0, pitch=2, tilt=-2, w=0.85)
    return steps(m, home(), {
        "L": {"yaw": -34 * go, "pitch": 24 * go, "z": 0.05 * down, "lift": hop(m, 0.01, 0.13, 0.02)},
        "R": {"pitch": 10 * down},
    }).event(hit, "hit")


def body_r():
    """The right hand to the belly, from a bent knee, his head well off the line."""
    e, hit = 0.68, 0.25
    m = home(e)
    load, go = swell(m, (0.10, 1), (0.17, 0.6), (hit, 0)), swell(m, (0.12, 0), (hit, 1), (0.31, 1), (0.52, 0.1))
    down = swell(m, (0.13, 0.8), (hit, 1), (0.33, 0.9), (0.56, 0.1))
    m.move(x=0.10 * down, y=-0.17 * down, z=0.04 * down + 0.11 * go)
    m.torso(turn=-10 * load + 44 * go, nod=20 * down, tilt=-7 * down)
    l, r = held(home, "L"), held(home, "R")
    arm(m, "R", [
        (0, *r),
        (0.10, (-0.17, -0.20, 0.10), (-0.6, -1, -0.4), (0.7, 0.3, -0.3)),
        (0.17, (-0.20, -0.24, 0.20), (-0.7, -0.8, -0.6), (0.5, -0.3, -0.5)),
        (hit, (-0.06, -0.20, 0.60), (-0.9, -0.5, -0.2), (0.3, -0.9, -0.2)),
        (0.29, (-0.04, -0.20, 0.60), (-0.9, -0.5, -0.2), (0.3, -0.9, -0.2)),
        (0.44, (-0.12, -0.10, 0.34), (-0.7, -1, 0.0), (0.8, -0.3, -0.3)),
        (e, *r),
    ], through=((-0.06, 1.12, 0.78), hit, 0.10, 0.12))
    arm(m, "L", [(0, *l), (0.18, (0.10, 0.02, 0.26), (0.6, -1, 0.1), (-0.9, 0.0, -0.4)), (0.33, (0.10, 0.02, 0.24), (0.6, -1, 0.1), (-0.9, 0.0, -0.4)), (e, *l)])
    m.look(yaw=0, pitch=0, tilt=3, w=0.85)
    return steps(m, home(), {
        "L": {"yaw": 8 * go, "z": 0.03 * down, "lift": hop(m, 0.02, 0.14, 0.02)},
        "R": {"yaw": 50 * go, "pitch": 30 * go + 6 * down, "z": 0.05 * go},
    }).event(hit, "hit")


# ---------------------------------------------------------------- legs
def kick(e, hit, real, point, out, w, retreat, lean=0.0, sink=0.0, hands=1.0):
    """The front foot steps out and opens, the hip rolls over it, and the shin comes round like a gate on its post.
    out: how far the front foot steps (left, forward); retreat: when the leg is on its way back to the ground."""
    m = act(home, real, w, hip=0.35)
    on = bump(m, 0.02, 0.09, retreat + 0.10, e - 0.03)
    go = bump(m, 0.05, hit, hit + 0.06, retreat + 0.12)
    m.move(x=out[0] * on, y=-sink * go, z=out[1] * on).torso(tilt=lean * go, eyes=0.4)
    stand_on(m, home, "L", 1.0, x=out[0] * on, z=out[1] * on, yaw=78 * go + 14 * on, pitch=12 * go,
             lift=hop(m, 0.0, 0.10, 0.03) + hop(m, retreat + 0.10, e - 0.03, 0.03))
    kick_to(m, "R", point, hit)
    back = bump(m, retreat + 0.14, e - 0.10, 2 * e, 3 * e) + (1 - bump(m, 0.0, 0.07, 2 * e, 3 * e))
    stand_on(m, home, "R", np.clip(back, 0, 1))
    m.look(yaw=0, pitch=6, w=0.75)
    return fists(m).event(hit, "hit")


def low_kick():
    """The shin goes into the outside of the thigh, all hip, nothing wasted above the belt."""
    e, hit = 0.72, 0.25
    real = piece("cmu/143_24", 2.05, 3.05, [(0, 0.05), (0.10, 0.20), (0.17, 0.29), (hit, 0.44), (0.36, 0.60), (0.50, 0.74), (e, 0.98)],
                 face=-30, mirror=True)
    return kick(e, hit, real, (-0.17, 0.62, 0.90), (0.10, 0.08), [(0, 0), (0.06, 0.7), (0.12, 1), (0.42, 1), (0.60, 0.3), (e, 0)], 0.42, sink=0.05, lean=6)


def body_kick():
    """To the ribs, off the ball of the standing foot."""
    e, hit = 0.86, 0.317
    real = piece("cmu/135_07", 6.00, 7.00, [(0, 0.05), (0.14, 0.17), (0.23, 0.27), (hit, 0.40), (0.42, 0.53), (0.58, 0.72), (e, 0.95)], face=-30)
    return kick(e, hit, real, (-0.14, 1.10, 0.98), (0.12, 0.10), [(0, 0), (0.09, 0.7), (0.16, 1), (0.52, 1), (0.74, 0.25), (e, 0)], 0.55)


def high_kick():
    """The same kick, and he only finds out at the last moment that it isn't going to his ribs."""
    e, hit = 1.00, 0.383
    real = piece("cmu/135_07", 0.50, 1.60, [(0, 0.08), (0.17, 0.22), (0.28, 0.34), (hit, 0.47), (0.50, 0.60), (0.68, 0.80), (e, 1.05)], face=-30)
    return kick(e, hit, real, (-0.10, 1.58, 0.92), (0.10, 0.14), [(0, 0), (0.10, 0.7), (0.18, 1), (0.60, 1), (0.86, 0.25), (e, 0)], 0.64)
