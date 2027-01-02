"""Jonathan, the pressure boxer: compact behind a high tight guard, chin down, always half a step ahead of where he should be. Short hooks,
blows to the body, uppercuts; his head is never in the same place twice."""

from styles import striker
from styles.striker import *

# how he stands: the guard of a recorded boxer, low and round, both fists at his eyebrows, leaning on the front foot
me = Boxer("jonathan", guard=("15_13", 28.5, 29.5, "m"), hips=0.92, weight=0.54, long=0.258, wide=0.16, toes=(-12, -42), heels=(4, 24), lean=21, turned=26, chin=17, hunch=(14, 22, 12), elbows=1.6,
           lead=(0.07, 0.04, 0.125), rear=(-0.065, 0.03, 0.08), aim=1.39, snap=16)


def stance():
    """His head goes round in small circles over the front foot, and the gloves go with it."""
    return weave(me, waiting(me, 3.0, ("13_17", 24.53), beats=3, bounce=0.010, sway=0.020), 2, 0.035, 0.014)


def step_f(): return step(me, "f", 0.42, 0.38)
def step_b(): return step(me, "b", 0.38, 0.38)
def step_l(): return step(me, "l", 0.38, 0.38)
def step_r(): return step(me, "r", 0.38, 0.38)
def walk(): return weave(me, striker.walk(me, 1.6, 3, 1.75), 1, 0.030, 0.010)
def stance_tired(): return spent(me, left=(0.01, -0.15, 0.00), right=(-0.02, -0.17, 0.04), bow=14)


# his blows: the take, and the second in it when the fist is out
def jab(): return blow(me, "jab", "15_13", 15.04, "m")
def right(): return blow(me, "right", "14_01", 21.71, twist=(10, 18), early=0.03, pivot=(0, 14))
def hook(): return blow(me, "hook", "15_13", 24.90, "m", swing=True, twist=(34, 36), early=0.04, bent=88, stride=0.14, pivot=(16, 34))
def overhand(): return blow(me, "overhand", "13_17", 20.73, bent=125, twist=(4, 4), early=0.03, pivot=(14, 0))
def upper(): return blow(me, "upper", "14_01", 37.39, twist=(12, 14), early=0.03)
def body_l(): return blow(me, "body_l", "15_13", 58.35, swing=True, twist=(22, 24), early=0.03, bent=98, outside=0.16, stride=0.32, sit=0.08, pivot=(14, 28))
def body_r(): return blow(me, "body_r", "13_17", 20.00, straight=False, swing=True, twist=(18, 22), early=0.03, bent=108, outside=0.16, stride=0.36, sit=0.08, pivot=(16, 24))
def low_kick(): return kick(me, "low_kick", hips=48, chest=20, lean=9, fist=(-0.30, -0.46, -0.20))
def body_kick(): return kick(me, "body_kick", hips=70, chest=34, lean=24, fist=(-0.32, -0.50, -0.24))
def high_kick(): return kick(me, "high_kick", hips=84, lean=40)


# out of the way: when he begins in the take, when his head is furthest off the line, and when he is back
def slip_l(): return slip(me, "slip_l", "14_02", 20.02, 20.52, 21.00, "m", sink=0.0)
def slip_r(): return slip(me, "slip_r", "14_02", 20.12, 20.45, 20.90, sink=0.0)
def slip_b(): return slip(me, "slip_b", "15_13", 15.47, 15.69, 16.10, "m")


# ---------------------------------------------------------------- his show and LA CUENTA: the stance of a man who is asked to pose
home = Stance(
    body("jonathan"),
    hip=(0.005, 0.90, 0.055),
    pelvis=(11, -32, 0),
    feet={
        "L": Foot(x=0.10, z=0.25, yaw=np.radians(-10), knee=(0.05, 0, 1)),
        "R": Foot(x=-0.16, z=-0.25, yaw=np.radians(-46), pitch=24, knee=(-0.5, 0, 0.9)),
    },
    back=(20, 5, 0),
    left=((0.215, 0.045, 0.125), (0.50, -0.80, 0.35), (-0.85, -0.45, -0.30)),
    right=((-0.005, 0.030, 0.185), (-0.35, -0.75, 0.60), (0.35, -0.70, -0.62)),
    face=(0, 15, 0),
)


def twirl(m, slide, w):
    """Thumb and finger along the moustache, out to the very tip (slide: metres from the middle of the lip), elbow up."""
    P, Q = m.world()
    k = B["Head"]
    lip = P[:, k] + sum(m._face(Q, k, a) * (np.broadcast_to(v, m.n))[:, None] for a, v in zip(np.eye(3), (-0.045 - slide * 0.9, -0.055 + 0.25 * np.clip(slide, 0, 1), 0.205)))
    return m.reach("R", lip, w=w, elbow=(-1, -0.45, 0.35), fingers=(0.62, 0.50, -0.30), palm=(0.35, -0.2, -0.95))


def taunt():
    """He stands up tall, one fist on his hip, and twirls the moustache out to the very tip. The hand flies open: after you. Then
    both fists together like a door, and the chin goes down again."""
    e = 2.6
    m = home(e)
    up = m.c([(0, 0), (0.32, 1), (1.45, 1), (1.72, 0.25), (2.0, 0.15), (e, 0)])
    show, bang = swell(m, (0.98, 0), (1.20, 1), (1.42, 0.9), (1.60, 0)), swell(m, (1.60, 0), (1.76, 1), (1.90, 0.7), (2.15, 0))
    m.move(0, 0.060 * up - 0.03 * bang, -0.03 * up + 0.04 * bang).torso(nod=-21 * up + 7 * bang - 4 * show, turn=8 * up - 16 * show, tilt=4 * show, eyes=0.5)
    m.look(yaw=0, pitch=15 - 19 * up + 5 * bang, tilt=-9 * swell(m, (0.45, 0.6), (0.95, 1), (1.3, 0)))
    l, r = home.row("L"), home.row("R")
    hip = ((0.235, -0.43, 0.05), (1.0, 0.0, -0.6), (-0.2, -0.7, -0.7))
    apart, shut = (0.44, -0.06, 0.26), (0.050, -0.10, 0.37)
    arm(m, "R", [(0, *r), (0.32, (-0.09, -0.02, 0.30), (-1, -0.4, 0.2), (0.3, -0.2, -0.9)), (0.98, (-0.10, 0.00, 0.32), (-1, -0.4, 0.2), (0.3, -0.2, -0.9)), (1.20, (-0.52, 0.10, 0.30), (-0.8, -0.7, -0.2), (-0.2, 0.9, 0.4)),
                 (1.42, (-0.54, 0.04, 0.30), (-0.8, -0.7, -0.2), (-0.2, 0.9, 0.4)), (1.62, (-apart[0], *apart[1:]), (-1, -0.2, -0.2), (0.8, 0, -0.6)), (1.76, (-shut[0], *shut[1:]), (-1, -0.4, 0), (0.6, -0.7, -0.3)), (1.92, (-shut[0] - 0.02, *shut[1:]), (-1, -0.4, 0), (0.6, -0.7, -0.3)), (2.30, *r), (e, *r)])
    twirl(m, m.c([(0, -0.02), (0.45, -0.01), (0.95, 0.080), (e, 0.080)]), bump(m, 0.20, 0.40, 0.93, 1.10))
    arm(m, "L", [(0, *l), (0.34, *hip), (1.42, *hip), (1.62, apart, (1, -0.2, -0.2), (-0.8, 0, -0.6)), (1.76, shut, (1, -0.4, 0), (-0.6, -0.7, -0.3)), (1.92, (shut[0] + 0.02, *shut[1:]), (1, -0.4, 0), (-0.6, -0.7, -0.3)), (2.30, *l), (e, *l)])
    home.planted(m).hands("fist", [(0, "fist"), (0.32, "pinch"), (0.95, "pinch"), (1.12, "open"), (1.45, "open"), (1.65, "fist")])
    return from_stance(me, m, home, (0.02, 0.30), (2.10, 2.58), L=((0.04, 0.24), (2.14, 2.36)), R=((0.16, 0.38), (2.32, 2.56)))


def win():
    """A kiss on the glove, and up it goes, to whoever is watching from there. Then the left hand high, the way they do it when it
    is official, a fist on his heart, and while everybody claps: the moustache, once, out to the tip."""
    e = 4.2
    m = home(e)
    tall = m.c([(0, 0), (0.45, 0.7), (1.0, 1), (e, 1)])
    sky = m.c([(0, 0), (0.75, 0), (1.10, 1), (1.62, 1), (1.95, 0), (e, 0)])
    proud = m.c([(0, 0), (1.65, 0), (2.15, 1), (e, 1)])
    knock = pulse(m, 2.38, 0.10, 0.0, 0.16)
    twist = bump(m, 2.85, 3.10, 3.72, 3.95)
    show = proud * np.sin(2 * np.pi * np.clip(m.t - 2.2, 0, 2.0) / 2.0)  # once to that side of the circle, once to the other
    m.move(0.025 * show, 0.075 * tall - 0.010 * knock, -0.07 * tall).bend("Pelvis", turn=20 * tall + 7 * show).torso(nod=-22 * tall - 6 * sky - 3 * proud, tilt=-6 * proud, turn=6 * tall + 12 * show, eyes=0.3)
    m.bend("L Clavicle", tilt=-12 * proud)
    m.look(yaw=20 * show, pitch=15 - 12 * tall - 34 * sky - 8 * proud, tilt=-8 * twist)
    l, r = home.row("L"), home.row("R")
    heart, away = ((0.045, -0.13, 0.235), (-0.9, -0.5, 0.1), (0.25, 0.0, -1)), ((-0.30, -0.05, 0.36), (-1, -0.5, 0.0), (0.2, 0.6, 0.6))
    arm(m, "R", [(0, *r), (0.40, (-0.05, 0.00, 0.23), (-0.8, -0.8, 0.2), (0.4, 0.1, -0.9)), (0.75, (-0.02, 0.055, 0.20), (-0.9, -0.6, 0.3), (0.4, 0.1, -0.9)), (1.10, (-0.12, 0.50, 0.26), (-0.8, -0.3, 0.5), (0.3, 0, -1)),
                 (1.62, (-0.12, 0.52, 0.24), (-0.8, -0.3, 0.5), (0.3, 0, -1)), (1.90, (-0.16, 0.16, 0.36), (-0.9, -0.5, 0.3), (0.4, -0.1, -0.9)), (2.20, *heart), (2.72, *heart), (3.0, (-0.08, -0.02, 0.31), (-1, -0.4, 0.2), (0.3, -0.2, -0.9)), (3.70, (-0.10, 0.0, 0.32), (-1, -0.4, 0.2), (0.3, -0.2, -0.9)),
                 (3.98, *away), (e, *away)], carry=np.stack([0 * knock, 0.01 * knock, 0.10 * knock], -1))
    twirl(m, m.c([(0, -0.02), (3.10, -0.01), (3.70, 0.080), (e, 0.080)]), twist)
    hang, high = ((0.13, -0.26, 0.19), (0.9, -0.5, -0.1), (-0.8, 0, -0.6)), ((0.34, 0.35, 0.09), (1, -0.1, 0.1), (-0.5, 0, -0.9))
    arm(m, "L", [(0, *l), (0.5, *hang), (1.62, *hang), (1.90, (0.36, 0.02, 0.24), (0.9, -0.5, -0.1), (-0.6, 0, -0.8)), (2.18, *high), (e, *high)], carry=np.stack([0 * show, 0.015 * show, 0 * show], -1))
    footwork(m, home, 0.0, R=[(0.35, 0.70, -0.14, -0.10, -30, 4, 0.04)], L=[(0.55, 0.90, 0.12, 0.10, 4, 2, 0.04)])
    m.hands("fist", [(0, "fist"), (0.80, "fist"), (1.02, "point"), (1.62, "point"), (1.95, "fist"), (2.75, "fist"), (2.95, "pinch"), (3.72, "pinch"), (3.92, "open")])
    return from_stance(me, m, home, (0.02, 0.40), (9, 10), L=((0.55, 0.90), (9, 10)), R=((0.35, 0.70), (9, 10)), lift=0.0)


def holding(m, t, w):
    """A slow nod to the left of the circle, a slow nod to the right, and the raised hand gives the beat."""
    a = 2 * np.pi * t / 1.3
    m.bend("Neck", nod=5 * w * np.clip(np.sin(a), 0, 1)).bend("Head", nod=8 * w * np.clip(np.sin(a - 0.3), 0, 1))
    m.reach("L", m.pos("L Hand") + w[:, None] * np.stack([0.02 * np.sin(a), 0.045 * np.sin(2 * a), 0 * a], -1))


def sig():
    """LA CUENTA, the bill: the left hand to the liver, and when he folds over it, the same hand again, upstairs."""
    e, one, two = 74 / 60, 24 / 60, 40 / 60
    m = home(e)
    went = travels(m, 0.50, one)
    load, go = swell(m, (0.16, 1), (0.28, 0.8), (one, 0)), swell(m, (0.27, 0), (one, 1), (0.46, 0.9), (0.56, 0))
    back, up = swell(m, (0.46, 0), (0.565, 1), (two, 0)), swell(m, (0.55, 0), (two, 1), (0.74, 1), (0.98, 0.1))
    low = swell(m, (0.18, 0.8), (one, 1), (0.50, 0.9), (two, 0.15), (0.80, 0.1))
    m.move(0.06 * load + 0.08 * low - 0.05 * up, -0.15 * low + 0.035 * up, 0.05 * low + 0.08 * go + 0.12 * up)
    m.bend("Pelvis", turn=14 * load - 24 * go + 14 * back - 26 * up).torso(turn=20 * load - 34 * go + 22 * back - 34 * up, nod=10 * low - 8 * up, tilt=-14 * low + 8 * up, eyes=0.7)
    m.bend("L Clavicle", tilt=-14 * up, turn=-8 * up - 6 * go)
    l, r = home.row("L"), home.row("R")
    arm(m, "L", [
        (0, *l),
        (0.17, (0.32, -0.26, 0.06), (0.7, -0.7, -0.7), (-0.6, 0.5, 0.3)),
        (0.30, (0.38, -0.32, 0.22), (0.9, -0.3, -0.6), (-0.7, 0.5, 0.0)),
        (one, (0.10, -0.24, 0.52), (0.95, -0.2, -0.4), (-0.5, 0.5, -0.7)),
        (0.46, (0.06, -0.24, 0.48), (0.95, -0.2, -0.3), (-0.4, 0.5, -0.8)),
        (0.545, (0.35, -0.10, 0.24), (0.95, -0.1, -0.5), (-0.8, -0.1, -0.1)),
        (0.605, (0.41, 0.06, 0.37), (1.0, 0.2, -0.5), (-0.6, -0.7, -0.2)),
        (two, (0.12, 0.11, 0.53), (1.0, 0.35, -0.2), (-0.2, -0.7, -0.7)),
        (0.74, (-0.08, 0.10, 0.44), (0.95, 0.3, 0.3), (0.1, -0.6, -0.8)),
        (0.90, (0.10, 0.00, 0.24), (0.7, -0.7, 0.3), l[2]),
        (e, *l),
    ])
    land(m, "L", (0.13, 1.10, 0.74), one, 0.10, 0.10)
    land(m, "L", (0.09, 1.56, 0.75), two, 0.07, 0.10)
    home.arm(m, "R", np.array([-0.01, 0.0, 0.01]) * up[:, None])
    m.look(yaw=0, pitch=12 - 4 * low, tilt=0, w=0.9)
    footwork(m, home, went, L=[(0.10, 0.30, 0.14, 0.76, -6, 0, 0.05)], R=[(0.26, 0.46, -0.13, 0.27, -40, 22, 0.04)], yaw_L=-34 * go - 40 * up + 8 * back, pitch_L=22 * go + 28 * up, pitch_R=10 * go + 12 * up)
    soften(m, 1.0).event(one, "hit").event(two, "hit2").hands("fist", "fist")
    return from_stance(me, m, home, (0.0, 0.18), (0.86, 1.20), L=((0.10, 0.30), (0.90, 1.08)), R=((0.26, 0.46), (1.02, 1.22)), lift=0.02)
