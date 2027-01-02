"""Everett, a strong wrestler with heavy hands: lower and wider than the others, weight in front, chin down behind the front shoulder, both
fists in front of his face and always about to go through somebody. Short steps, and everything comes out of his legs."""

from styles.striker import *

# how he stands: the guard of a recorded boxer, lower, wider and rounder
me = Boxer("everett", guard=("13_17", 22.5, 22.9), hips=0.90, weight=0.47, long=0.285, wide=0.20, toes=(-10, -40), heels=(0, 14), lean=22, turned=25, chin=15, hunch=(15, 23, 12), elbows=1.4,
           lead=(0.08, -0.01, 0.21), rear=(-0.09, -0.03, 0.07), aim=1.38, snap=17)


def stance(): return waiting(me, 4.0, ("13_17", 21.95), beats=5, bounce=0.008, sway=0.022)
def step_f(): return step(me, "f", 0.50, 0.42)
def step_b(): return step(me, "b", 0.46, 0.42)
def step_l(): return step(me, "l", 0.44, 0.42)
def step_r(): return step(me, "r", 0.44, 0.42)
def stance_tired(): return spent(me)


# his blows: the take, and the second in it when the fist is out
def jab(): return blow(me, "jab", "14_02", 6.59, "m", before=0.17, twist=(14, 20), stride=0.08)
def right(): return blow(me, "right", "13_17", 5.19, pivot=(8, 0), stride=0.13)
def hook(): return blow(me, "hook", "14_02", 18.58, "m", before=0.42, swing=True, twist=(16, 24), early=0.03, bent=95, stride=0.16, pivot=(14, 30))
def overhand(): return blow(me, "overhand", "13_17", 1.97, stride=0.13)
def upper(): return blow(me, "upper", "14_03", 39.25, before=0.36, aim=(0, -0.08, 0))
def body_l(): return blow(me, "body_l", "15_13", 10.22, "m", before=0.40, swing=True, twist=(14, 20), early=0.03, bent=100, outside=0.16, stride=0.32, sit=0.09, pivot=(12, 25))
def body_r(): return blow(me, "body_r", "13_17", 18.52, before=0.35, straight=False, swing=True, twist=(20, 24), early=0.03, bent=110, outside=0.16, stride=0.36, sit=0.08, pivot=(16, 24))
def low_kick(): return kick(me, "low_kick")
def body_kick(): return kick(me, "body_kick")
def high_kick(): return kick(me, "high_kick")


# out of the way: when he begins in the take, when his head is furthest off the line, and when he is back
def slip_l(): return slip(me, "slip_l", "13_18", 4.80, 5.15, 5.55)
def slip_r(): return slip(me, "slip_r", "14_02", 20.12, 20.45, 20.90, sink=0.0)
def slip_b(): return slip(me, "slip_b", "13_18", 6.10, 6.42, 6.90)


# ---------------------------------------------------------------- his show and his throw: low, square, hands open and ready to grab
home = Stance(
    "everett",
    hip=(0, 0.775, -0.03),
    pelvis=(12, -12, 0),
    feet={
        "L": Foot(x=0.21, z=0.19, yaw=np.radians(6), knee=(0.35, 0, 1)),
        "R": Foot(x=-0.25, z=-0.17, yaw=np.radians(-28), pitch=5, knee=(-0.45, 0, 1)),
    },
    back=(24, 2, 0),
    left=((0.20, -0.18, 0.46), (0.75, -0.75, -0.35), (-0.75, -0.65, 0.1), (-0.25, 0.10, 1)),
    right=((-0.22, -0.24, 0.40), (-0.75, -0.75, -0.35), (0.75, -0.65, 0.1), (0.25, 0.05, 1)),
    face=(0, 5, 0),
    hands=("cup", "cup"),
)


def both(m, rows, right=0.0):
    """The same row for both arms, mirrored; right: a little more or less for the right hand."""
    for s, x in (("L", 1), ("R", -1)):
        turn = lambda v: (v[0] * x, v[1], v[2])
        arm(m, s, [(0, *home.row(s)), *[(t, np.array(turn(w)) + (right if s == "R" else 0), turn(b), turn(p)) for t, w, b, p in rows], *([(m.seconds, *home.row(s))] if rows[-1][0] < m.seconds else [])])


def taunt():
    """One clap like a door slamming, both hands on his thighs, and then: come here."""
    e = 2.6
    m = home(e)
    up = m.c([(0, 0), (0.28, 1), (0.44, 0.5), (0.80, 0.0), (1.15, 0.7), (2.1, 0.7), (e, 0)])
    slam = swell(m, (0.30, 0), (0.42, 1), (0.60, 0.2), (0.70, 0.3), (0.82, 1), (1.05, 0))
    m.move(0.0, 0.10 * up - 0.03 * slam, 0.03 * up).torso(nod=-15 * up + 6 * slam, eyes=0.7)
    chin = m.c([(0, 0), (1.2, 0), (1.42, 1), (1.64, 0), (1.86, 1), (2.10, 0), (e, 0)])
    far, near = ((0.44, -0.16, 0.46), (0.6, -1, -0.2), (-0.2, 0.9, -0.5)), ((0.40, 0.04, 0.27), (0.8, -1, 0.0), (-0.2, 0.3, -1))
    both(m, [(0.26, (0.56, 0.06, 0.20), (0.9, -0.5, -0.5), (-0.8, 0, 0.6)), (0.40, (0.045, -0.04, 0.49), (0.9, -0.5, 0.0), (-1, 0, 0.0)),
             (0.52, (0.07, -0.08, 0.47), (0.9, -0.6, 0.0), (-1, 0, 0.0)), (0.70, (0.34, -0.30, 0.44), (0.9, -0.2, -0.5), (-0.3, -1, 0.2)), (0.82, (0.24, -0.56, 0.34), (0.9, -0.1, -0.6), (-0.2, -1, 0.1)),
             (0.94, (0.24, -0.56, 0.34), (0.9, -0.1, -0.6), (-0.2, -1, 0.1)), (1.20, *far), (1.42, *near), (1.64, *far), (1.86, *near), (2.10, *far)])
    m.look(yaw=0, pitch=6 - 18 * chin, tilt=0)
    keys = [(0, "cup"), (0.2, "open"), (1.2, "open"), (1.42, "half"), (1.64, "open"), (1.86, "half"), (2.10, "open"), (e, "cup")]
    home.planted(m).hands(keys, keys)
    return from_stance(me, m, home, (0.02, 0.30), (2.20, 2.58), L=((0.04, 0.24), (2.20, 2.42)), R=((0.16, 0.38), (2.34, 2.58)))


def win():
    """Both arms up and bent, first to this side, then to that one; then everything he has, low in front of his belt, and a shout."""
    e = 4.2
    m = home(e)
    up = m.c([(0, 0), (0.45, 1), (2.75, 1), (3.10, 0.15), (e, 0.15)])
    way = m.c([(0, 0), (0.55, 42), (1.35, 44), (1.85, -46), (2.65, -44), (3.10, 0), (e, 0)])
    pump = swell(m, (0.62, 0), (0.80, 1), (1.00, 0.2), (1.18, 1), (1.45, 0), (1.95, 0), (2.12, 1), (2.32, 0.2), (2.50, 1), (2.75, 0))
    crab = m.c([(0, 0), (2.75, 0), (3.10, 1), (e, 1)])
    shake = 1.0 * np.sin(2 * np.pi * 8 * m.t) * ease((m.t - 3.05) / 0.2) * (1 - 0.6 * ease((m.t - 3.6) / 0.5))
    m.move(0, (0.155 - 0.035 * pump) * up + 0.01 * crab, 0.01 * up + 0.03 * crab).bend("Pelvis", turn=0.55 * way + 10 * up, nod=-8 * up)
    m.torso(nod=-33 * up - 6 * pump + 4 * crab + shake, turn=0.5 * way, eyes=0.5)
    for s, x in (("L", 1), ("R", -1)):
        m.bend(f"{s} Clavicle", tilt=-(6 * pump + 14 * crab) * x)
    flex, tight = ((0.42, 0.17, 0.02), (1.0, 0.0, -0.1), (-0.9, 0, -0.4)), ((0.33, 0.16, 0.02), (1.0, 0.1, -0.1), (-0.8, 0, -0.6))
    front = ((0.09, -0.28, 0.37), (1.0, 0.45, -0.1), (-0.3, -0.2, -1))
    both(m, [(0.28, (0.50, -0.12, 0.16), (0.9, -0.5, -0.4), (-0.6, 0, -0.8)), (0.55, *flex), (0.80, *tight), (1.00, *flex), (1.18, *tight), (1.45, *flex), (1.95, *flex), (2.12, *tight), (2.32, *flex),
             (2.50, *tight), (2.72, (0.46, 0.20, 0.10), (1, 0, 0), (-0.8, 0, -0.6)), (3.08, *front), (e, *front)])
    m.look(yaw=0.9 * way, pitch=-3 - 6 * pump + 6 * crab, w=0.9)
    footwork(m, home, 0.0, R=[(0.22, 0.50, -0.20, -0.08, 0, 0, 0.05), (1.45, 1.78, -0.24, -0.10, -52, 0, 0.05), (2.78, 3.06, -0.27, -0.12, -28, 4, 0.08)],
             L=[(0.36, 0.62, 0.20, 0.12, 50, 0, 0.05), (1.55, 1.88, 0.20, 0.10, 2, 0, 0.05), (2.70, 2.96, 0.23, 0.17, 12, 0, 0.05)])
    fists = [(0, "cup"), (0.4, "fist"), (e, "fist")]
    return from_stance(me, soften(m, 0.8).hands(fists, fists), home, (0.02, 0.40), (9, 10), L=((0.36, 0.62), (9, 10)), R=((0.22, 0.50), (9, 10)))


def holding(m, t, w):
    """One shoulder squeezes, then the other, then the first again: everybody gets to see both."""
    for s, x, p in (("L", 1, 0.0), ("R", -1, np.pi)):
        k = w * np.clip(np.sin(2 * np.pi * t / 0.86 + p), 0, 1) ** 2
        m.bend(f"{s} Clavicle", tilt=9 * x * k)
        m.reach(s, m.pos(f"{s} Hand") + k[:, None] * np.array([-0.035 * x, 0.055, 0.0]))


def sig():
    """HAY BALE, the way in: one deep step between the other man's feet, arms wide and low, and then they shut round his waist. If
    nobody is there he hugs the night, and has to find his feet again."""
    e, grab = 64 / 60, 24 / 60
    m = home(e)
    went = travels(m, 0.72, grab)
    low = swell(m, (0.15, 1), (grab - 0.06, 0.9), (grab, 0.8), (0.55, 0.8), (0.80, 0.35))
    into = swell(m, (0.12, 0.1), (grab, 1), (0.56, 1), (0.82, 0.2))
    m.move(-0.04 * into, -0.09 * low, 0.05 * low + 0.12 * into).torso(nod=12 * low - 19 * into, tilt=5 * into, turn=-6 * into, eyes=0.8)
    l, r = grip(home(), "L"), grip(home(), "R")
    lead(m, "L", [(0, *l), (0.17, (0.40, 0.92, 0.50), (0.8, 0.1, -0.7), (-0.1, -0.1, 1), (-1, 0, 0)), (0.30, (0.42, 0.94, 0.74), (0.9, 0.1, -0.4), (-0.2, 0, 1), (-1, 0, 0)),
                  (grab, (0.21, 0.99, 0.86), (0.9, 0.0, -0.3), (-0.6, 0.1, 0.8), (-0.8, 0, -0.6)), (0.50, (0.10, 0.99, 0.84), (0.9, 0.0, -0.2), (-0.9, 0, 0.3), (-0.3, 0, -1)),
                  (0.60, (0.10, 0.97, 0.80), (0.9, 0.0, -0.2), (-0.9, 0, 0.3), (-0.3, 0, -1)), (0.80, (0.30, 0.86, 0.62), (0.8, -0.3, -0.5), (-0.1, 0, 1), (-0.8, -0.5, 0)), (e, *l)])
    lead(m, "R", [(0, *r), (0.17, (-0.42, 0.84, 0.44), (-0.8, 0.1, -0.7), (0.1, -0.1, 1), (1, 0, 0)), (0.30, (-0.43, 0.88, 0.70), (-0.9, 0.1, -0.4), (0.2, 0, 1), (1, 0, 0)),
                  (grab, (-0.22, 0.94, 0.84), (-0.9, 0.0, -0.3), (0.6, 0.1, 0.8), (0.8, 0, -0.6)), (0.50, (-0.12, 0.94, 0.82), (-0.9, 0.0, -0.2), (0.9, 0, 0.3), (0.3, 0, -1)),
                  (0.60, (-0.12, 0.92, 0.78), (-0.9, 0.0, -0.2), (0.9, 0, 0.3), (0.3, 0, -1)), (0.80, (-0.32, 0.80, 0.56), (-0.8, -0.3, -0.5), (0.1, 0, 1), (0.8, -0.5, 0)), (e, *r)])
    m.look(yaw=m.c([(0, 0), (0.15, 0), (grab, 24), (0.56, 20), (0.8, 0), (e, 0)]), pitch=2 - 6 * low, tilt=0)
    footwork(m, home, went, L=[(0.08, 0.27, 0.17, 0.97, 4, 0, 0.07), (0.78, 1.00, 0.21, 0.91, 6, 0, 0.04)], R=[(0.22, 0.40, -0.22, 0.60, -26, 10, 0.05), (0.62, 0.80, -0.25, 0.55, -28, 5, 0.04)])
    keys = [(0, "cup"), (0.15, "open"), (grab, "half"), (0.60, "half"), (e, "cup")]
    soften(m, 0.7).hands(keys, keys).event(grab, "hit")
    return from_stance(me, m, home, (0.0, 0.20), (0.78, 1.05), L=((0.08, 0.27), (0.78, 1.00)), R=((0.22, 0.395), (0.62, 0.80)), lift=0.0)
