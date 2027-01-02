"""Billy, the counter-puncher: light on the balls of his feet, the front hand low, in and out, and never there when something lands. Quick
hands, and a right that leaves the moment the other man has missed."""

from styles import striker
from styles.striker import *

# how he stands: the guard of a recorded boxer, tall for his size and narrow, both heels up, the front hand low
me = Boxer("billy", guard=("13_18", 23.1, 23.5), hips=0.965, weight=0.45, long=0.245, wide=0.13, toes=(-20, -52), heels=(14, 30), lean=11, turned=36, chin=10, hunch=(10, 15, 10), elbows=1.0,
           lead=(0.07, -0.13, 0.24), rear=(-0.075, -0.02, 0.07), aim=1.29, cover=(0.08, -0.01, 0.15), snap=19)


def stance():
    """A small bounce that never stops, and a front hand that keeps asking."""
    m = waiting(me, 3.2, ("13_17", 33.87), beats=7, bounce=0.014, sway=0.026, fore=0.020)
    a = around(m, 2, 0.2)
    ask = pulse(m, 1.95, 0.07, 0.0, 0.16) + 0.7 * pulse(m, 2.22, 0.06, 0.0, 0.16)
    return close(feel(m, "L", np.stack([0.015 * np.sin(a), 0.018 * np.sin(a + 1.0) + 0.03 * ask, 0.022 * np.sin(a + 0.5) + 0.10 * ask], -1)))


def step_f(): return step(me, "f", 0.44, 0.36, lift=0.030)
def step_b(): return step(me, "b", 0.46, 0.36, lift=0.030)
def step_l(): return step(me, "l", 0.42, 0.36, lift=0.030)
def step_r(): return step(me, "r", 0.42, 0.36, lift=0.030)
def walk(): return striker.walk(me, 1.6, 4, 1.94, lift=0.06)
def stance_tired(): return spent(me, left=(-0.01, -0.07, -0.05), right=(-0.05, -0.18, 0.06), bow=11, heave=12)


# his blows: the take, and the second in it when the fist is out
def jab(): return blow(me, "jab", "14_02", 43.14, "m")
def right(): return blow(me, "right", "14_03", 9.62, twist=(24, 14), early=0.04, pivot=(6, 28))
def hook(): return blow(me, "hook", "17_10", 7.48, "m", swing=True, twist=(26, 32), early=0.03, bent=95, stride=0.15, pivot=(16, 34))
def overhand(): return blow(me, "overhand", "13_18", 17.84, twist=(20, 12), early=0.03)
def upper(): return blow(me, "upper", "14_03", 25.32, twist=(24, 12), early=0.04)
def body_l(): return blow(me, "body_l", "15_13", 37.87, "m", swing=True, twist=(18, 24), early=0.03, bent=102, outside=0.16, stride=0.32, sit=0.08, pivot=(14, 28))
def body_r(): return blow(me, "body_r", "14_03", 23.90, stride=0.25, sit=0.08)
def low_kick(): return kick(me, "low_kick", tip=6, lean=8, fist=(-0.32, -0.34, -0.06))
def body_kick(): return kick(me, "body_kick", lean=25, tip=33, fist=(-0.36, -0.36, -0.12))
def high_kick(): return kick(me, "high_kick", lean=42, tip=50, fist=(-0.38, -0.34, -0.14))


# out of the way: when he begins in the take, when his head is furthest off the line, and when he is back
def slip_l(): return slip(me, "slip_l", "14_02", 20.02, 20.52, 21.00, "m", sink=0.02, far=0.22)
def slip_r(): return slip(me, "slip_r", "77_09", 2.35, 2.68, 3.15, sink=0.02, far=0.22)
def slip_b(): return slip(me, "slip_b", "13_18", 6.10, 6.42, 6.90, far=0.22)


# ---------------------------------------------------------------- his show and NOW YOU DON'T: up on his toes, hands where he likes them
home = Stance(
    body("billy"),
    hip=(0.0, 0.945, -0.02),
    pelvis=(1, -38, 0),
    feet={
        "L": Foot(x=0.10, z=0.20, yaw=np.radians(-12), pitch=20, knee=(0.1, 0, 1)),
        "R": Foot(x=-0.15, z=-0.20, yaw=np.radians(-46), pitch=30, knee=(-0.5, 0, 0.9)),
    },
    back=(5, 2, 0),
    left=((0.235, -0.040, 0.335), (0.55, -0.90, 0.0), (-0.75, -0.60, -0.25)),
    right=((-0.010, 0.030, 0.205), (-0.40, -0.75, 0.55), (0.35, -0.70, -0.62)),
    face=(0, 9, 0),
)


def taunt():
    """Four punches at nothing, too fast to count. Then he stops, looks at the watch he does not wear, taps it, taps his foot, and
    turns up both palms: where were you?"""
    e = 2.6
    m = home(e)
    b = 2 * np.pi * m.t / 0.325
    lively = m.c([(0, 1), (0.62, 1), (0.82, 0), (2.2, 0), (e, 0.6)])
    air, down = lively * np.clip(np.sin(b), 0, 1) ** 0.8, lively * np.clip(-np.sin(b), 0, 1)
    turn = swell(m, (0.10, 0), (0.20, -18), (0.32, 24), (0.44, -18), (0.58, 26), (0.78, 0))
    watch, shrug = bump(m, 0.72, 0.96, 1.62, 1.80), bump(m, 1.66, 1.84, 2.12, 2.36)
    tap = watch * sum(np.exp(-(((m.t - t) / 0.045) ** 2)) for t in (1.12, 1.32, 1.52))
    m.move(-0.03 * watch, 0.026 * air - 0.024 * down + 0.020 * (watch + shrug), 0.03 * lively - 0.05 * watch - 0.03 * shrug).bend("Pelvis", turn=0.4 * turn + 10 * watch).torso(turn=0.6 * turn + 6 * watch, nod=-8 * watch - 13 * shrug, tilt=5 * watch, eyes=0.7)
    for s, x in (("L", 1), ("R", -1)):
        m.bend(f"{s} Clavicle", tilt=-13 * x * shrug)
    row = lambda t, w, b, p: (t, tuple(home.a * np.array(w)), b, p)
    l, r = home.row("L"), home.row("R")
    out_l, out_r = ((0.10, 0.05, 0.60), (0.8, -0.8, 0), (-0.3, -0.9, 0)), ((0.04, 0.05, 0.60), (-0.8, -0.8, 0), (0.3, -0.9, 0))
    wrist, finger = ((0.00, -0.235, 0.33), (1.0, -0.25, 0.1), (-0.1, -0.7, -0.7)), ((-0.14, -0.055, 0.32), (-1.0, 0.0, 0.0), (0.2, -0.8, -0.3))
    palm_l, palm_r = ((0.44, -0.14, 0.30), (0.4, -1, -0.3), (0.1, 1, 0.0)), ((-0.44, -0.14, 0.30), (-0.4, -1, -0.3), (-0.1, 1, 0.0))
    arm(m, "L", [(0, *l), (0.10, *l), row(0.19, *out_l), (0.30, *l), (0.38, *l), row(0.46, *out_l), (0.60, *l), (0.72, *l), row(0.98, *wrist), row(1.64, *wrist), row(1.86, *palm_l), row(2.12, *palm_l), (2.42, *l), (e, *l)])
    arm(m, "R", [(0, *r), (0.22, *r), row(0.33, *out_r), (0.44, *r), (0.48, *r), row(0.58, *out_r), (0.72, *r), row(1.00, *finger), row(1.60, *finger), row(1.86, *palm_r), row(2.12, *palm_r), (2.42, *r), (e, *r)], carry=np.stack([0.030 * tap, -0.062 * tap, 0 * tap], -1))
    m.look(yaw=0, pitch=7 + 24 * watch * m.c([(0, 1), (1.40, 1), (1.58, 0), (e, 0)]) - 12 * shrug, tilt=-10 * shrug + 6 * watch)
    home.planted(m, L=dict(lift=0.022 * air, pitch=8 * air - 14 * down - (20 + 16 * (watch - tap)) * watch), R=dict(lift=0.022 * air, pitch=8 * air - 14 * down))
    m.hands([(0, "fist"), (1.64, "fist"), (1.84, "open"), (2.12, "open"), (2.35, "fist")], [(0, "fist"), (0.72, "fist"), (0.95, "point"), (1.62, "point"), (1.84, "open"), (2.12, "open"), (2.35, "fist")])
    return from_stance(me, m, home, (0.0, 0.14), (2.20, 2.58), L=((0.02, 0.16), (2.20, 2.40)), R=((0.10, 0.26), (2.36, 2.58)), lift=0.02)


def win():
    """Straight up off the ground, knees to his chest. Then he cannot stop: left fist, right fist, left, right, and one last yes."""
    e = 3.8
    m = home(e)
    squat = swell(m, (0.35, 0), (0.62, 1), (0.80, 0)) + 0.8 * swell(m, (1.30, 0), (1.42, 1), (1.72, 0)) + 0.55 * swell(m, (2.98, 0), (3.14, 1), (3.28, 0))
    air = np.clip((m.t - 0.80) / 0.56, 0, 1)
    fly = 4 * air * (1 - air)
    open_ = m.c([(0, 0), (0.55, -0.3), (0.85, 1), (2.95, 1), (3.14, 0.2), (3.34, 1.1), (e, 1)])
    b = 2 * np.pi * (m.t - 1.76) / 0.62
    beat = bump(m, 1.70, 1.88, 2.88, 3.04)
    left, right = beat * np.clip(np.sin(b), 0, 1), beat * np.clip(-np.sin(b), 0, 1)
    small = 0.8 * (left + right) + 1.6 * np.sin(np.pi * np.clip((m.t - 3.26) / 0.24, 0, 1))
    m.move(0.02 * (left - right), -0.24 * squat + 0.46 * fly + 0.035 * small + 0.03 * np.clip(open_, 0, 1), 0.0)
    m.bend("Pelvis", turn=22 * np.clip(open_, 0, 1) + 9 * (right - left)).torso(nod=24 * squat - 13 * np.clip(open_, 0, 1) + 10 * fly, turn=8 * np.clip(open_, 0, 1) + 15 * (right - left), tilt=7 * (left - right), eyes=0.6)
    for s, x, pump in (("L", 1, left), ("R", -1, right)):
        row = lambda t, w, b, p: (t, home.a * np.array((w[0] * x, w[1], w[2])), (b[0] * x, *b[1:]), (p[0] * x, *p[1:]))
        high, mid, home_ = ((0.36, 0.38, 0.10), (0.9, -0.1, 0.1), (-0.5, 0.0, -0.9)), ((0.37, 0.20, 0.17), (0.9, -0.5, 0.0), (-0.5, 0.0, -0.9)), ((0.29, -0.33, 0.15), (0.6, -0.2, -0.9), (-0.8, 0.5, 0.3))
        rows = [row(0.52, (0.33, -0.42, -0.16), (0.7, 0.2, -0.8), (-0.8, 0, 0.4)), row(0.69, (0.42, -0.26, 0.18), (0.8, -0.3, -0.6), (-0.8, 0, -0.2)), row(0.84, (0.40, 0.18, 0.26), (0.9, -0.4, 0.0), (-0.6, 0, -0.8)), row(1.02, *high), row(1.36, *high), row(1.80, *mid), row(2.90, *mid), row(3.12, *home_)]
        last = [row(3.36, (0.20, 0.50, 0.12), (0.9, -0.1, 0.3), (-0.4, 0, -0.9)), row(e, (0.21, 0.48, 0.12), (0.9, -0.1, 0.3), (-0.4, 0, -0.9))] if s == "R" else [row(e, *home_)]
        arm(m, s, [(0, *home.row(s)), *rows, *last], carry=np.stack([-0.05 * x * pump, 0.17 * pump, -0.03 * pump], -1))
    m.look(yaw=0, pitch=9 + 6 * squat - 20 * np.clip(open_, 0, 1), tilt=0)
    lift = 0.60 * fly ** 0.9 + 0.035 * small
    toes = 26 * np.sin(np.pi * air) ** 0.5 * (air > 0)
    wide = np.clip(open_, 0, 1)
    home.planted(m, L=dict(lift=lift, pitch=toes - 16 * np.clip(squat, 0, 1), yaw=6, z=-0.08 * wide), R=dict(lift=lift, pitch=toes - 18 * np.clip(squat, 0, 1), z=0.10 * wide, yaw=20 * wide))
    return from_stance(me, m.hands("fist", "fist"), home, (0.0, 0.30), (9, 10), L=((0.02, 0.18), (9, 10)), R=((0.14, 0.32), (9, 10)))


def holding(m, t, w):
    """The fist up there cannot keep still, and neither can his heels."""
    beat = w * np.clip(np.sin(2 * np.pi * t / 0.44), 0, 1)
    m.move(0, 0.014 * beat)
    m.reach("R", m.pos("R Hand") + beat[:, None] * np.array([0.0, 0.085, 0.01]))


def sig():
    """NOW YOU DON'T: under everything on the way in, and then three at once: a left to the body, a right underneath, and a left
    that he brings all the way up from his shoes."""
    e, one, two, three = 76 / 60, 24 / 60, 33 / 60, 45 / 60
    m = home(e)
    went = travels(m, 0.72, one)
    duck = swell(m, (0.09, 1), (0.30, 1), (one, 0.72), (two, 0.45), (0.66, 0.75), (three, 0.0))
    g1, g2 = swell(m, (0.30, 0), (one, 1), (0.47, 0)), swell(m, (0.45, 0), (two, 1), (0.63, 0.1), (0.7, 0))
    l3, g3 = swell(m, (0.56, 0), (0.66, 1), (three, 0)), swell(m, (0.66, 0), (three, 1), (0.88, 0.9), (1.10, 0.1))
    fly = np.sin(np.pi * np.clip((m.t - 0.71) / 0.24, 0, 1))
    m.move(0.10 * swell(m, (0.12, 1), (0.28, -0.6), (one, 0.3), (0.6, 0)), -0.30 * duck + 0.10 * fly, 0.06 * duck + 0.10 * g3)
    m.bend("Pelvis", turn=-22 * g1 + 26 * g2 + 14 * l3 - 34 * g3).torso(nod=20 * duck - 14 * g3, turn=-26 * g1 + 34 * g2 + 20 * l3 - 40 * g3, tilt=-10 * g1 + 6 * g2 + 6 * g3, eyes=0.8)
    m.bend("L Clavicle", tilt=-16 * g3, turn=-6 * g1).bend("R Clavicle", tilt=8 * g2, turn=6 * g2)
    k = home.a
    l, r = home.row("L"), home.row("R")
    row = lambda t, w, b, p: (t, k * np.array(w), b, p)
    arm(m, "L", [(0, *l), row(0.12, (0.20, 0.00, 0.20), (0.6, -0.8, 0.2), (-0.8, -0.3, -0.5)), row(0.28, (0.34, -0.26, 0.14), (0.9, -0.5, -0.6), (-0.7, 0.4, 0)), row(one, (0.10, -0.12, 0.56), (0.95, -0.3, -0.3), (-0.4, 0.3, -0.8)),
                 row(0.50, (0.22, 0.02, 0.24), (0.7, -0.8, 0), (-0.8, -0.3, -0.5)), row(0.625, (0.34, -0.44, 0.12), (0.7, -0.4, -0.8), (-0.4, 0.8, 0.2)), row(0.69, (0.23, -0.15, 0.47), (0.7, -0.9, -0.4), (-0.2, 0.7, -0.7)),
                 row(three, (0.10, 0.22, 0.56), (0.6, -1, 0.1), (-0.1, 0.1, -1)), row(0.82, (0.06, 0.56, 0.28), (0.7, -0.6, 0.5), (-0.2, 0, -1)), row(0.95, (0.12, 0.50, 0.20), (0.7, -0.6, 0.5), (-0.4, 0, -1)), (e, *l)])
    arm(m, "R", [(0, *r), row(0.34, (0.00, 0.02, 0.20), (-0.5, -0.8, 0.3), (0.4, -0.6, -0.6)), row(0.455, (-0.19, -0.23, 0.22), (-0.6, -0.8, -0.4), (0.4, 0.8, 0)), row(two, (0.02, 0.06, 0.55), (-0.5, -1, 0.0), (0.1, 0.3, -1)),
                 row(0.60, (0.02, 0.16, 0.44), (-0.5, -1, 0.2), (0.2, 0.2, -1)), row(0.70, (-0.04, 0.02, 0.22), (-0.5, -0.8, 0.4), (0.4, -0.6, -0.6)), (e, *r)])
    land(m, "L", (0.10, 1.05, 0.74), one, 0.09, 0.08)
    land(m, "R", (-0.02, 1.46, 0.74), two, 0.09, 0.09)
    land(m, "L", (0.02, 1.52, 0.72), three, 0.07, 0.09)
    m.look(yaw=0, pitch=4 - 10 * duck, tilt=0, w=0.95)
    footwork(m, home, went, L=[(0.04, 0.17, 0.16, 0.42, -4, 14, 0.04), (0.22, 0.36, 0.12, 0.88, -8, 8, 0.05), (0.70, 0.95, 0.10, 0.90, -12, 18, 0.10)], R=[(0.12, 0.26, -0.18, 0.26, -36, 26, 0.04), (0.33, 0.46, -0.14, 0.58, -36, 26, 0.03), (0.71, 0.97, -0.14, 0.50, -44, 28, 0.10)])
    soften(m, 0.7).event(one, "hit").event(two, "hit2").event(three, "hit3").hands("fist", "fist")
    return from_stance(me, m, home, (0.0, 0.14), (0.94, 1.22), L=((0.04, 0.17), (0.70, 0.95)), R=((0.12, 0.26), (0.71, 0.97)), lift=0.0)
