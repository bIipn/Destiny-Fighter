"""The moves everybody has: made on Boone, from his stance and back to it, and played on every body."""

from boone import home
from styles.kit import *

FIST = ("fist", "fist")


def fists(m):
    return straight_wrists(m).hands(*FIST)


# ---------------------------------------------------------------- hands
def strike(m, load, go, x=(0, 0), y=(0, 0), z=(0, 0), turn=(0, 0), nod=(0, 0), tilt=(0, 0)):
    """The body behind a blow. Every pair is (winding up, landing)."""
    k = lambda v: v[0] * load + v[1] * go
    m.move(k(x), k(y), k(z))
    m.bend("Pelvis", turn=0.45 * k(turn), nod=0.3 * k(nod), tilt=0.3 * k(tilt))
    return m.torso(turn=0.55 * k(turn), nod=0.7 * k(nod), tilt=0.7 * k(tilt))


def hook():
    """The lead hand comes round the corner, elbow as high as the fist, the front foot grinding out a cigarette. The whole back
    turns with it: that is what you see from across the lot."""
    e, hit = 0.70, 0.25
    m = home(e)
    load, go = swell(m, (0.10, 1), (0.16, 0.7), (hit, 0)), swell(m, (0.12, 0), (hit, 0.9), (0.31, 1), (0.54, 0.1))
    strike(m, load, go, x=(0.09, -0.05), y=(-0.09, -0.05), z=(0.05, 0.16), turn=(24, -44), nod=(8, 3), tilt=(-11, 6))
    m.bend("L Clavicle", tilt=-12 * go, turn=-6 * go)
    l, r = held(home, "L", True), held(home, "R", True)
    arm(m, "L", [
        (0, *l),
        (0.09, (0.33, 1.27, 0.24), (0.9, -0.6, -0.5), (-0.9, -0.2, 0.0)),
        (0.16, (0.50, 1.40, 0.36), (0.8, 0.0, -0.9), (-0.7, -0.6, 0.0)),
        (0.21, (0.36, 1.54, 0.62), (1.0, 0.5, -0.3), (-0.5, -0.8, -0.2)),
        (hit, (0.03, 1.57, 0.73), (1.0, 0.6, 0.1), (-0.1, -0.8, -0.6)),
        (0.29, (-0.20, 1.55, 0.66), (0.9, 0.6, 0.5), (0.2, -0.8, -0.5)),
        (0.36, (-0.30, 1.46, 0.46), (0.8, 0.2, 0.8), (0.4, -0.6, -0.6)),
        (0.46, (-0.10, 1.40, 0.42), (0.8, -0.5, 0.5), (0.0, -0.4, -0.9)),
        (0.58, (0.09, 1.39, 0.35), (0.7, -0.9, 0.3), l[2]),
        (e, *l),
    ], world=True)
    arm(m, "R", [(0, *r), (e, *r)], world=True, carry=head_went(m, home))
    m.look(yaw=0, pitch=12, tilt=5, w=0.9)
    steps(m, home(), {
        "L": {"yaw": -58 * go, "pitch": 34 * go, "z": 0.06 * bump(m, 0.02, 0.15, 0.44, 0.64), "lift": hop(m, 0.02, 0.15, 0.02) + hop(m, 0.44, 0.64, 0.015)},
        "R": {"yaw": -10 * go, "pitch": 12 * go - 8 * load},
    })
    return soften(m, 0.9).event(hit, "hit")


def overhand():
    """He lets the whole right side drop, and throws the fist over the top like a rock over a fence."""
    e, hit = 0.92, 0.35
    m = home(e)
    load, go = swell(m, (0.15, 1), (0.23, 0.8), (hit, 0)), swell(m, (0.18, 0), (hit, 0.92), (0.43, 1), (0.74, 0.1))
    strike(m, load, go, x=(-0.05, 0.10), y=(-0.08, -0.11), z=(-0.07, 0.20), turn=(-26, 40), nod=(-4, 22), tilt=(9, -18))
    m.bend("R Clavicle", tilt=14 * go, turn=8 * go)
    l, r = held(home, "L"), held(home, "R", True)
    arm(m, "R", [
        (0, *r),
        (0.10, (-0.36, 1.16, 0.02), (-0.6, -0.6, -0.8), (0.7, 0.3, 0.4)),
        (0.18, (-0.50, 1.32, -0.14), (-0.8, -0.1, -0.8), (0.5, -0.4, 0.6)),
        (0.27, (-0.42, 1.66, 0.22), (-0.9, 0.5, -0.5), (0.3, -0.9, 0.2)),
        (hit, (-0.05, 1.66, 0.77), (-0.8, 0.9, -0.25), (0.1, -0.9, -0.4)),
        (0.41, (0.12, 1.36, 0.80), (-0.8, 0.9, 0.0), (0.0, -0.7, -0.7)),
        (0.50, (0.16, 1.08, 0.62), (-0.9, 0.4, 0.2), (0.2, -0.4, -0.8)),
        (0.64, (0.00, 1.14, 0.44), (-0.9, -0.5, 0.1), (0.5, 0.0, -0.8)),
        (0.80, (-0.12, 1.36, 0.30), (-0.8, -0.9, 0.1), r[2]),
        (e, *r),
    ], world=True)
    arm(m, "L", [(0, *l), (0.2, (0.13, 0.0, 0.30), (0.7, -1, 0), (-0.9, 0, -0.3)), (0.45, (0.14, -0.06, 0.18), (0.8, -1, -0.3), (-0.9, 0, -0.3)), (e, *l)])
    m.look(yaw=0, pitch=16, tilt=-4, w=0.85)
    steps(m, home(), {
        "L": {"z": 0.07 * bump(m, 0.16, 0.30, 0.55, 0.80), "lift": hop(m, 0.14, 0.33, 0.03) + hop(m, 0.55, 0.82, 0.025)},
        "R": {"yaw": 56 * go - 6 * load, "pitch": 34 * go - 10 * load, "z": 0.05 * go, "x": 0.03 * go},
    })
    return soften(m, 1.1).event(hit, "hit")


def upper():
    """Down on the back leg, and up through the floor of his chin."""
    e, hit = 0.70, 0.183
    m = home(e)
    load, go = swell(m, (0.075, 1), (0.11, 0.8), (hit, 0)), swell(m, (0.09, 0), (hit, 0.85), (0.27, 1), (0.52, 0.1))
    strike(m, load, go, x=(-0.04, 0.05), y=(-0.16, 0.03), z=(0.03, 0.17), turn=(-20, 34), nod=(10, -10), tilt=(12, -4))
    m.bend("R Clavicle", tilt=10 * go, turn=8 * go)
    l, r = held(home, "L", True), held(home, "R", True)
    arm(m, "R", [
        (0, *r),
        (0.05, (-0.24, 1.18, 0.22), (-0.5, -0.8, -0.7), (0.8, 0.5, -0.1)),
        (0.095, (-0.22, 0.98, 0.30), (-0.4, -0.5, -0.9), (0.3, 0.9, 0.0)),
        (0.14, (-0.10, 1.10, 0.52), (-0.4, -1.0, -0.4), (0.1, 0.7, -0.7)),
        (hit, (-0.03, 1.45, 0.63), (-0.4, -1.0, 0.1), (0.1, 0.2, -1.0)),
        (0.25, (0.02, 1.78, 0.56), (-0.5, -0.6, 0.6), (0.2, 0.0, -1.0)),
        (0.33, (0.00, 1.74, 0.46), (-0.5, -0.8, 0.5), (0.3, 0.0, -1.0)),
        (0.48, (-0.12, 1.50, 0.32), (-0.6, -1.0, 0.2), r[2]),
        (e, *r),
    ], world=True)
    arm(m, "L", [(0, *l), (e, *l)], world=True, carry=head_went(m, home))
    m.look(yaw=0, pitch=8, tilt=0, w=0.8)
    steps(m, home(), {
        "L": {"yaw": 10 * go, "z": 0.05 * go, "lift": hop(m, 0.0, 0.10, 0.02)},
        "R": {"yaw": 50 * go, "pitch": 34 * go, "z": 0.06 * go},
    })
    return soften(m, 0.8).event(hit, "hit")


def body_l():
    """The left goes to the liver: a drop, a lean, the elbow riding on the hip."""
    e, hit = 0.62, 0.217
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
    steps(m, home(), {
        "L": {"yaw": -34 * go, "pitch": 24 * go, "z": 0.05 * down, "lift": hop(m, 0.01, 0.13, 0.02)},
        "R": {"pitch": 10 * down},
    })
    return soften(m, 0.7).event(hit, "hit")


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
def kick(e, hit, real, point, out, w, retreat, lean=0.0, sink=0.0):
    """The front foot steps out and opens, the hip rolls over it, and the shin comes round like a gate on its post.
    out: how far the front foot steps (left, forward); retreat: when the leg is on its way back to the ground."""
    m = act(home, real, w, hip=0.35)
    on = bump(m, 0.02, 0.09, retreat + 0.10, e - 0.03)
    go = bump(m, 0.05, hit, hit + 0.06, retreat + 0.12)
    m.move(x=out[0] * on, y=-sink * go, z=out[1] * on + 0.07 * go).torso(tilt=lean * go, eyes=0.4)
    stand_on(m, home, "L", 1.0, x=out[0] * on, z=out[1] * on, yaw=78 * go + 14 * on, pitch=12 * go,
             lift=hop(m, 0.0, 0.10, 0.03) + hop(m, retreat + 0.10, e - 0.03, 0.03))
    kick_to(m, "R", point, hit)
    back = bump(m, retreat + 0.14, e - 0.10, 2 * e, 3 * e) + (1 - bump(m, 0.0, 0.07, 2 * e, 3 * e))
    stand_on(m, home, "R", np.clip(back, 0, 1))
    m.look(yaw=0, pitch=6, w=0.75)
    return soften(fists(m), 0.8).event(hit, "hit")


def low_kick():
    """The shin goes into the outside of the thigh, all hip, nothing wasted above the belt."""
    e, hit = 0.72, 0.25
    real = piece("cmu/143_24", 2.05, 3.05, [(0, 0.05), (0.10, 0.20), (0.17, 0.29), (hit, 0.44), (0.36, 0.60), (0.50, 0.74), (e, 0.98)],
                 face=-30, mirror=True)
    return kick(e, hit, real, (-0.16, 0.62, 0.98), (0.12, 0.17), [(0, 0), (0.06, 0.7), (0.12, 1), (0.42, 1), (0.60, 0.3), (e, 0)], 0.42, sink=0.05, lean=6)


def body_kick():
    """To the ribs, off the ball of the standing foot."""
    e, hit = 0.86, 0.317
    real = piece("cmu/135_07", 6.00, 7.00, [(0, 0.05), (0.14, 0.17), (0.23, 0.27), (hit, 0.40), (0.42, 0.53), (0.58, 0.72), (e, 0.95)], face=-30)
    return kick(e, hit, real, (-0.13, 1.11, 1.06), (0.14, 0.24), [(0, 0), (0.09, 0.7), (0.16, 1), (0.52, 1), (0.74, 0.25), (e, 0)], 0.55)


def high_kick():
    """The same kick, and he only finds out at the last moment that it isn't going to his ribs."""
    e, hit = 1.00, 0.383
    real = piece("cmu/135_07", 0.50, 1.60, [(0, 0.08), (0.17, 0.22), (0.28, 0.34), (hit, 0.47), (0.50, 0.60), (0.68, 0.80), (e, 1.05)], face=-30)
    return kick(e, hit, real, (-0.08, 1.57, 0.98), (0.12, 0.26), [(0, 0), (0.10, 0.7), (0.18, 1), (0.60, 1), (0.86, 0.25), (e, 0)], 0.64)


# ---------------------------------------------------------------- hurt, down, and up again
def hit_leg():
    """The leg goes out from under him. For a moment he hangs over it, one hand down for balance, and then he catches himself and
    stands on it a little less."""
    e = 0.60
    m = take("own/vs_hit_leg", "boone").warp([(0, 0), (e, 0.62)])
    m.mix(home(e), ease((m.t - 0.32) / 0.27))
    knee = swell(m, (0.05, 0.7), (0.13, 1), (0.25, 0.75), (0.44, 0.1))
    m.move(x=0.06 * knee, y=-0.075 * knee, z=0.03 * knee).bend("Pelvis", tilt=-9 * knee, nod=5 * knee).torso(nod=17 * knee, tilt=-7 * knee, turn=-10 * knee, eyes=0.5)
    l = held(home, "L")
    arm(m, "L", [(0, *l), (0.14, (0.42, -0.34, 0.22), (0.8, 0.0, -0.8), (-0.3, -0.9, 0.2)), (0.25, (0.44, -0.36, 0.18), (0.8, 0.0, -0.8), (-0.3, -0.9, 0.2)), (0.46, (0.27, -0.06, 0.16), (0.7, -0.7, 0.0), l[2]), (e, *l)])
    steps(m, home(), {
        "L": {"x": -0.13 * swell(m, (0.09, 1), (0.30, 1), (0.52, 0)), "z": -0.05 * swell(m, (0.09, 1), (0.30, 1), (0.52, 0)), "yaw": -26 * knee, "pitch": 42 * knee, "lift": hop(m, 0.02, 0.11, 0.02) + hop(m, 0.34, 0.55, 0.045)},
        "R": {"pitch": 12 * knee},
    })
    return soften(m, 0.8).hands([(0, "fist"), (0.12, "splay"), (0.30, "splay"), (0.50, "fist")], [(0, "fist"), (0.12, "half"), (0.40, "fist")])


def _down(name, keys, open_by=0.35):
    """A simulated fall made into a clip that ends lying still."""
    m = take("own/vs_" + name, "boone").warp(keys)
    e = m.seconds
    P, _ = m.world()
    fall = np.gradient(np.gradient(blur(P[:, [B["Pelvis"], B["Spine2"]], 1].mean(1), 1)))
    m.hands([(0, "fist"), (open_by, "relaxed")], [(0, "fist"), (open_by, "relaxed")])
    m.off_body(until=0.5).floor(0.2).mix(m.still(e), ease((m.t - e + 0.32) / 0.30))
    m.touching = True
    return m.event(m.t[np.argmax(fall)], "land")


def fall_back():
    return _down("fall_back", [(0, 0), (0.64, 0.64), (1.2, 1.62)])


def fall_front():
    return _down("fall_front", [(0, 0), (0.74, 0.76), (1.2, 1.80)])


def _lying(fall, seconds):
    return fall().still(9, seconds)


def lie_back():
    """On his back, breathing hard. A hand finds the ground, he gets his shoulders off it to see what happened, a knee comes up to
    help, and then all of it falls back again."""
    m = _lying(fall_back, 3.0)
    air = np.sin(around(m, 3)) ** 2
    up = m.c([(0, 0), (0.50, 0), (1.05, 1), (1.50, 0.92), (1.74, 0), (1.84, 0.07), (1.96, 0), (3, 0)])
    m.bend("Spine1", nod=-6 * air).bend("Spine2", nod=-5 * air).bend("Neck", nod=9 * air)
    for s, x in (("L", 1), ("R", -1)):
        m.bend(f"{s} Clavicle", tilt=-7 * x * air)
    m.torso(nod=42 * up, turn=-8 * up, share=(0.25, 0.40, 0.35)).bend("Neck", nod=10 * up).bend("Head", nod=14 * up, turn=16 * up)
    prop = bump(m, 0.18, 0.55, 1.50, 1.90)
    m.reach("R", (-0.52, 0.055, -0.66), w=prop, elbow=(-0.8, 0.5, -0.6), fingers=(-0.6, -0.15, 0.6), palm=(0, -1, 0))
    m.reach("L", np.stack([0.30 + 0.10 * up, 0.055 + 0.02 * up, -1.02 + 0.05 * up], -1), w=bump(m, 0.35, 0.8, 1.45, 1.80), elbow=(0.8, 0.5, -0.5), fingers=(0.8, -0.2, 0.3), palm=(0, -1, 0))
    knee = m.c([(0, 0), (0.7, 0), (1.2, 1), (1.55, 0.95), (2.0, 0), (3, 0)])
    m.fold("L Thigh", z=16 * knee).fold("L Calf", z=-34 * knee)
    m.hands([(0, "relaxed"), (0.6, "open"), (1.5, "open"), (1.9, "relaxed")], [(0, "relaxed"), (0.4, "open"), (1.5, "open"), (1.9, "relaxed")])
    m.floor(0).touching = True
    return close(m)


def lie_front():
    """On his face. Both hands find the ground, he presses his chest off it, arms shaking, and it isn't enough."""
    m = _lying(fall_front, 3.0)
    air = np.sin(around(m, 3)) ** 2
    up = m.c([(0, 0), (0.62, 0), (1.22, 1), (1.62, 0.86), (1.86, 0), (1.95, 0.08), (2.06, 0), (3, 0)])
    shake = 1.2 * np.sin(2 * np.pi * 9 * m.t) * bump(m, 0.9, 1.15, 1.6, 1.75)
    m.bend("Spine1", nod=-4 * air).bend("Spine2", nod=-3 * air)
    m.torso(nod=-34 * up + shake, share=(0.3, 0.4, 0.3)).bend("Neck", nod=-10 * up + 6 * air * (1 - up)).bend("Head", nod=-12 * up, turn=-10 * up)
    push = bump(m, 0.15, 0.60, 1.62, 1.95)
    m.reach("L", (-0.02, 0.055, 1.24), w=push, elbow=(0.9, 0.5, -0.4), fingers=(0.1, -0.1, 1), palm=(0, -1, 0))
    m.reach("R", (-0.90, 0.055, 1.12), w=bump(m, 0.05, 0.62, 1.66, 2.35), elbow=(-0.9, 0.5, -0.4), fingers=(-0.1, -0.1, 1), palm=(0, -1, 0))
    knee = m.c([(0, 0), (0.8, 0), (1.3, 1), (1.7, 0.9), (2.2, 0), (3, 0)])
    m.fold("L Thigh", z=20 * knee).fold("L Calf", z=-32 * knee)
    m.hands([(0, "relaxed"), (0.5, "splay"), (1.7, "splay"), (2.1, "relaxed")], [(0, "relaxed"), (0.5, "splay"), (1.7, "splay"), (2.2, "relaxed")])
    m.floor(0).touching = True
    return close(m)


def _rise(lying, name, a, b, keys, face, arrive):
    """From the pose he lies in, through a recorded man getting up, into the stance. arrive: his hips are over his feet, where the
    stance has them, from this moment to that one."""
    real = piece(name, a, b, keys, face=face, bone="Pelvis", at=9)
    m = lying.still(0, real.seconds)
    e = m.seconds
    start, end = m.hip[0], home().hip[0]
    way = ease((m.t - arrive[0]) / (arrive[1] - arrive[0]))[:, None]
    real.hip = real.hip - real.hip[real.frame(0.1)] * [1, 0, 1] + start * [1, 0, 1]
    left = (end - real.hip[real.frame(arrive[1])]) * [1, 0, 1]
    real.hip = real.hip + left * way
    m.mix(real, ease(m.t / 0.24))
    return m.mix(home(e), ease((m.t - e + 0.34) / 0.32))


def rise_back():
    m = _rise(lie_back(), "cmu/140_08", 1.2, 6.2, [(0, 0.35), (0.26, 1.45), (0.46, 2.9), (0.60, 3.4), (0.80, 4.0), (1.1, 4.7)], 0, (0.3, 0.9))
    m.hands([(0, "relaxed"), (0.2, "splay"), (0.6, "loose"), (1.0, "fist")], [(0, "relaxed"), (0.2, "splay"), (0.6, "loose"), (1.0, "fist")])
    m.floor(0)
    return steps_home(m, 0.72, 1.08)


def rise_front():
    m = _rise(lie_front(), "cmu/139_16", 1.0, 4.0, [(0, 0.40), (0.26, 0.95), (0.44, 1.55), (0.60, 2.1), (0.80, 2.55), (1.1, 3.0)], 0, (0.3, 0.9))
    m.hands([(0, "relaxed"), (0.2, "splay"), (0.6, "loose"), (1.0, "fist")], [(0, "relaxed"), (0.2, "splay"), (0.6, "loose"), (1.0, "fist")])
    m.floor(0)
    return steps_home(m, 0.72, 1.08)


def steps_home(m, a, b):
    """The last two steps: each foot, one after the other, goes from where it is to its place in the stance."""
    now, f = m.feet(), home().feet()
    mid = (a + b) / 2
    out = {}
    for s, (p, q) in {"R": (a, mid + 0.04), "L": (mid - 0.04, b)}.items():
        w = ease((m.t - p) / (q - p))
        k = now[s].mix(f[s].pick([0] * m.n), w)
        k.lift = np.maximum(k.lift, 0) + hop(m, p, q, 0.05)
        out[s] = k
    return m.set_feet(out)


# ---------------------------------------------------------------- after it
def _from_stance(real, by=0.45):
    """He comes out of his fighting stance into what the recorded man is doing."""
    m = home(real.seconds)
    real = real.center(0)
    real.hip = real.hip + (home().hip[0] * [1, 0, 1] - real.hip[0] * [1, 0, 1])
    m.mix(real, ease(m.t / by))
    return m


def win_1():
    """Arms up, all the way round to everybody who came."""
    m = _from_stance(piece("cmu/79_69", 0.75, 4.15, [(0, 0), (0.6, 0.55), (2.2, 2.45), (3.8, 3.4)], face=0))
    m.bend("Bip01", turn=m.c([(0, 0), (0.8, 0), (2.2, 70), (3.8, 100)]))
    return m.hands([(0, "fist"), (0.5, "splay")], [(0, "fist"), (0.5, "splay")]).plant()


def win_2():
    """He has to laugh. It takes him a moment, hands on his knees, and then one fist goes up."""
    return _from_stance(piece("rbx/m_gestic_laugh_extreme", 8.3, 13.1, face=0)).hands([(0, "fist"), (0.4, "half"), (4, "half"), (4.4, "fist")], [(0, "fist"), (0.4, "half"), (4, "half"), (4.4, "fist")]).plant()


def win_3():
    """A slow nod. That spot there, on the ground: that's where."""
    m = home(3.6)
    w = m.c([(0, 0), (0.6, 1), (3.6, 1)])
    m.move(y=0.05 * w).bend("Pelvis", turn=18 * w).torso(nod=-14 * w, turn=6 * w)
    m.reach("L", m.pos("Pelvis") + np.array([0.24, -0.02, 0.10]), w=w, elbow=(1, 0, -0.6))
    jab = swell(m, (1.1, 0), (1.35, 1), (1.6, 0.3), (1.85, 1), (2.2, 0.5), (3.0, 0.5))
    down = m.c([(0, 0), (0.7, 1), (3.6, 1)])
    spot = np.stack([m.c(-0.20), 1.02 - 0.12 * jab, 0.42 + 0.05 * jab], -1)
    m.reach("R", spot, w=down, elbow=(-1, -0.6, -0.4), fingers=(0.1, -1, 0.35), palm=(0.9, 0, 0.2))
    nod = m.c([(0, 0), (0.5, 0), (0.8, 1), (1.1, 0), (1.5, 1), (1.8, 0), (2.4, 0.8), (2.8, 0), (3.6, 0)])
    m.look(yaw=0, pitch=8 + 16 * nod, w=w)
    return steps(m, home(), {}).hands([(0, "fist"), (0.5, "loose")], [(0, "fist"), (0.5, "point")])


def win_4():
    """He can't keep his feet on the ground."""
    m = _from_stance(piece("cmu/143_06", 0.65, 2.7, [(0, 0), (1.4, 1.05), (2.6, 2.05), (3.2, 2.05)], face=0))
    up = m.c([(0, 0), (0.7, 0.3), (1.0, 1), (1.5, 0.5), (1.9, 1), (3.2, 1)])
    for s, x in (("L", 1), ("R", -1)):
        m.reach(s, m.pos(f"{s} UpperArm") + np.array([0.16 * x, 0.46, 0.10]), w=up, elbow=(x, 0.2, 0.4))
    return m.hands("fist", "fist")
