"""Nathan, long and loose: he stands tall behind a front hand that paws and measures, the other one at his cheek, his weight a little on the
back foot. Long straight blows from far away, loose shoulders, and a right hand that comes over the top like the arm of a mill."""

from styles import striker
from styles.striker import *

# how he stands: the guard of a recorded boxer, tall and narrow, the front hand far out
me = Boxer("nathan", guard=("14_02", 39.8, 40.3, "m"), hips=0.92, weight=0.40, long=0.285, wide=0.125, toes=(-14, -50), heels=(0, 16), lean=8, turned=38, chin=9, hunch=(9, 13, 8), elbows=0.8,
           lead=(0.04, -0.10, 0.42), rear=(-0.075, -0.02, 0.055), aim=1.45, fingers=("loose", "fist"), ahead=0.05, cover=(0.075, -0.01, 0.17), snap=19)


def stance():
    """The front hand is never still: it feels for the distance, out and back, and a little to the side."""
    m = waiting(me, 3.6, ("13_17", 33.33), beats=4, bounce=0.011, sway=0.030, fore=0.018)
    a = around(m, 2)
    return close(feel(m, "L", np.stack([0.020 * np.sin(a), 0.022 * np.sin(a + 1.9), 0.045 * np.sin(a + 0.9) + 0.02 * np.sin(2 * a)], -1)))


def step_f(): return step(me, "f", 0.50, 0.46)
def step_b(): return step(me, "b", 0.50, 0.46)
def step_l(): return step(me, "l", 0.46, 0.46)
def step_r(): return step(me, "r", 0.46, 0.46)
def walk(): return striker.walk(me, 2.0, 3, 1.70)
def stance_tired(): return spent(me, left=(0.01, -0.18, -0.17), right=(-0.04, -0.19, 0.07), bow=13, heave=14)


# his blows: the take, and the second in it when the fist is out
def jab(): return blow(me, "jab", "15_13", 13.37, "m")
def right(): return blow(me, "right", "14_03", 17.19, twist=(12, 8), early=0.03, pivot=(6, 0))
def hook(): return blow(me, "hook", "14_02", 15.00, "m", before=0.42, swing=True, twist=(22, 26), early=0.03, bent=104, outside=0.18, stride=0.14, pivot=(12, 26))
def overhand(): return blow(me, "overhand", "13_17", 8.89)
def upper(): return blow(me, "upper", "14_01", 35.33, before=0.36, twist=(12, 9), early=0.03)
def body_l(): return blow(me, "body_l", "14_03", 27.19, swing=True, twist=(20, 22), early=0.03, bent=106, outside=0.16, stride=0.32, sit=0.08, pivot=(12, 25))
def body_r(): return blow(me, "body_r", "14_03", 27.36, stride=0.25, sit=0.08)
def low_kick(): return kick(me, "low_kick")
def body_kick(): return kick(me, "body_kick", lean=35, fist=(-0.40, -0.46, -0.16))
def high_kick(): return kick(me, "high_kick", lean=50, fist=(-0.42, -0.42, -0.16))


# out of the way: when he begins in the take, when his head is furthest off the line, and when he is back
def slip_l(): return slip(me, "slip_l", "13_18", 4.80, 5.15, 5.55)
def slip_r(): return slip(me, "slip_r", "77_09", 5.25, 5.57, 6.00, sink=0.02)
def slip_b(): return slip(me, "slip_b", "13_18", 6.10, 6.42, 6.90)


# ---------------------------------------------------------------- his show and his LAST CALL: upright, hands low, everything a little late
home = Stance(
    body("nathan"),
    hip=(0.0, 0.955, 0.035),
    pelvis=(-9, -30, 0),
    feet={
        "L": Foot(x=0.12, z=0.25, yaw=np.radians(-6), knee=(0.1, 0, 1)),
        "R": Foot(x=-0.15, z=-0.20, yaw=np.radians(-48), pitch=8, knee=(-0.5, 0, 0.9)),
    },
    back=(9, 4, 0),
    left=((0.27, -0.46, 0.20), (0.55, -0.6, -0.8), (-0.9, -0.1, -0.35)),
    right=((-0.10, -0.27, 0.25), (-0.75, -0.8, -0.3), (0.75, 0.0, -0.6)),
    face=(0, 0, 3),
    hands=("loose", "loose"),
)
LATE = [B[f"{s} {b}"] for s in "LR" for b in ("UpperArm", "Forearm", "Hand")]


def taunt():
    """LAST CALL: he reaches up for the bell rope over the bar, rings it twice, and points at who is paying."""
    e = 2.6
    m = home(e)
    high = m.c([(0, 0), (0.42, 1), (0.60, 0.25), (0.85, 1), (1.03, 0.2), (1.30, 0.35), (2.0, 0.35), (e, 0)])
    pull = swell(m, (0.44, 0), (0.62, 1), (0.84, 0), (1.05, 1), (1.35, 0.2), (2.0, 0.2))
    m.move(-0.02 * high, 0.055 * high - 0.05 * pull, 0.02).torso(nod=-9 * high + 8 * pull, tilt=9 * high, eyes=0.5)
    m.bend("R Clavicle", tilt=16 * high)
    l, r = home.row("L"), home.row("R")
    arm(m, "R", [(0, *r), (0.40, (-0.17, 0.60, 0.22), (-0.9, -0.2, 0.4), (0.7, 0, 0.6)), (0.62, (-0.12, 0.18, 0.30), (-0.9, -0.7, 0.0), (0.7, 0, 0.6)), (0.84, (-0.17, 0.60, 0.22), (-0.9, -0.2, 0.4), (0.7, 0, 0.6)),
                 (1.05, (-0.12, 0.14, 0.30), (-0.9, -0.7, 0.0), (0.7, 0, 0.6)), (1.38, (0.12, -0.02, 0.52), (-0.7, -0.9, 0.1), (0.7, -0.7, 0.0)), (1.48, (0.10, 0.04, 0.60), (-0.7, -0.9, 0.1), (0.7, -0.7, 0.0)),
                 (1.95, (0.10, 0.03, 0.58), (-0.7, -0.9, 0.1), (0.7, -0.7, 0.0)), (e, *r)])
    arm(m, "L", [(0, *l), (0.5, (0.22, -0.40, 0.06), (1, 0, -0.5), (-0.3, -0.5, -0.8)), (1.9, (0.22, -0.40, 0.06), (1, 0, -0.5), (-0.3, -0.5, -0.8)), (e, *l)])
    m.look(yaw=-10 * swell(m, (0.3, 1), (1.05, 1), (1.3, 0)), pitch=-18 * high * (m.t < 1.2) + 2, tilt=3, w=0.85)
    home.planted(m, L=dict(pitch=16 * high * (1 - pull)), R=dict(pitch=22 * high * (1 - pull)))
    m.hands([(0, "loose"), (0.5, "half"), (1.9, "half"), (e, "loose")], [(0, "fist"), (0.25, "open"), (0.44, "fist"), (1.15, "fist"), (1.38, "point"), (2.0, "point"), (e, "fist")])
    return from_stance(me, m, home, (0.02, 0.30), (2.10, 2.58), L=((0.04, 0.24), (2.14, 2.36)), R=((0.16, 0.38), (2.32, 2.56)))


def win():
    """Two hops with both arms in the air, and then he dances like the tube man outside a car lot: the wave starts in his knees and
    comes out of his fingers. Then the longest arms in the county, as wide as they go."""
    e = 4.0
    m = home(e)
    up = m.c([(0, 0), (0.45, 1), (e, 1)])
    hops = [(0.55, 0.93), (1.03, 1.41)]
    air = sum(np.sin(np.pi * np.clip((m.t - a) / (b - a), 0, 1)) for a, b in hops)
    squat = sum(np.exp(-(((m.t - t) / 0.07) ** 2)) for t in (0.50, 0.98, 1.46))
    dance = bump(m, 1.45, 1.72, 3.00, 3.30)
    wide = m.c([(0, 0), (3.02, 0), (3.36, 1.06), (3.55, 1), (e, 1)])
    a = 2 * np.pi * (m.t - 1.45) / 0.78
    wave = lambda late: dance * np.sin(a - late)  # one swing, and the further up his body, the later it comes
    m.move(0.085 * wave(0.0), 0.11 * air - 0.07 * squat + 0.02 * up - dance * (0.05 + 0.03 * np.cos(2 * a)), 0)
    m.bend("Pelvis", tilt=-9 * wave(0.3), turn=9 * wave(0.1))
    m.torso(nod=-10 * up + 6 * squat + 7 * wave(1.6) - 5 * wide, tilt=21 * wave(0.8), eyes=0.4)
    flap = np.concatenate([np.zeros(6), air])[: m.n]
    l, r = home.row("L"), home.row("R")
    left, right = np.sin(a - 1.7), np.sin(a - 2.3)
    for s, x, start, swing, falls in (("L", 1, l, left, np.clip(left, 0, 1)), ("R", -1, r, right, np.clip(-right, 0, 1))):
        row = lambda t, w, b, p: (t, (w[0] * x, *w[1:]), (b[0] * x, *b[1:]), (p[0] * x, *p[1:]))
        high, out = ((0.36, 0.53, 0.06), (0.9, 0.0, -0.3), (-0.6, 0.0, 0.8)), ((0.72, 0.13, 0.06), (0.3, -0.9, -0.4), (0.0, 0.5, 0.9))
        arm(m, s, [(0, *start), row(0.42, (0.42, 0.30, 0.20), (0.9, -0.5, -0.2), (-0.6, 0.0, 0.8)), row(0.72, *high), row(3.02, *high), row(3.36, *out), row(e, *out)],
            carry=np.stack([0.10 * x * flap + dance * (0.20 * swing + 0.12 * x * falls), -0.14 * flap - 0.42 * dance * falls, 0.10 * dance * np.sin(2 * a - x)], -1))
    m.late(LATE, 0.05 * dance)
    m.look(yaw=16 * wave(1.4), pitch=-12 * up - 6 * wide, tilt=-10 * wave(1.2), w=0.85)
    lift = 0.085 * air
    home.planted(m, L=dict(lift=lift, pitch=30 * air + 12 * dance * np.clip(np.sin(a), 0, 1), yaw=6 * up, z=-0.12 * up, x=0.05 * up), R=dict(lift=lift * 0.9, pitch=34 * air + 12 * dance * np.clip(-np.sin(a), 0, 1), z=0.12 * up, yaw=24 * up, x=-0.04 * up))
    m.hands([(0, "loose"), (0.4, "splay"), (e, "splay")], [(0, "fist"), (0.4, "splay"), (e, "splay")])
    return from_stance(me, m, home, (0.02, 0.36), (9, 10), L=((0.04, 0.22), (9, 10)), R=((0.20, 0.40), (9, 10)))


def holding(m, t, w):
    """The arms stay out there and go up and down like the wings of something that is far too happy to land."""
    a = 2 * np.pi * t / 1.3
    m.move(0.030 * w * np.sin(a)).torso(tilt=-7 * w * np.sin(a), eyes=0.6)
    for s, x in (("L", 1), ("R", -1)):
        m.reach(s, m.pos(f"{s} Hand") + w[:, None] * np.stack([0 * a, 0.10 * x * np.sin(a + 0.5), 0 * a], -1))


def sig():
    """LAST CALL: the right hand goes all the way back behind him, comes over the top like the arm of a mill, and takes him with it."""
    e, hit = 84 / 60, 36 / 60
    m = home(e)
    went = travels(m, 0.68, hit)
    load = swell(m, (0.16, 0.8), (0.32, 1), (0.48, 0.5), (hit, 0))
    go = swell(m, (0.38, 0), (0.50, 0.5), (hit, 1), (0.74, 1.15), (1.05, 0.3))
    m.move(-0.05 * load + 0.06 * go, -0.05 * load - 0.10 * go, -0.08 * load + 0.20 * go)
    m.bend("Pelvis", turn=-20 * load + 34 * go, nod=-6 * load + 10 * go)
    m.torso(turn=-34 * load + 46 * go, nod=-14 * load + 26 * go, tilt=16 * load - 20 * go, eyes=0.7)
    m.bend("R Clavicle", tilt=14 * go + 10 * load, turn=-10 * load + 8 * go)
    r, l = home.row("R"), home.row("L")
    arm(m, "R", [
        (0, *r),
        (0.12, (-0.26, -0.50, 0.16), (-0.6, -0.4, -0.8), (0.7, 0.2, -0.5)),
        (0.24, (-0.36, -0.46, -0.24), (-0.7, 0.3, -0.7), (0.4, 0.5, 0.6)),
        (0.36, (-0.52, 0.06, -0.36), (-0.5, 0.3, -0.8), (0.3, -0.2, 0.9)),
        (0.47, (-0.40, 0.52, -0.02), (-0.9, 0.4, -0.3), (0.2, -0.6, 0.7)),
        (0.54, (-0.22, 0.44, 0.40), (-0.9, 0.5, -0.1), (0.2, -0.9, 0.2)),
        (hit, (-0.02, 0.12, 0.64), (-0.8, 0.7, 0.0), (0.2, -0.9, -0.3)),
        (0.70, (0.16, -0.30, 0.46), (-0.8, 0.6, 0.2), (0.3, -0.6, -0.7)),
        (0.84, (0.22, -0.50, 0.18), (-0.8, 0.0, 0.5), (0.5, -0.2, -0.8)),
        (1.08, (0.02, -0.40, 0.26), (-0.8, -0.7, 0.0), (0.7, 0, -0.6)),
        (e, *r),
    ], through=((-0.02, 1.60, 1.07), hit, 0.10, 0.10))
    arm(m, "L", [(0, *l), (0.28, (0.34, -0.10, 0.40), (0.8, -0.6, -0.2), (-0.7, -0.6, 0)), (0.46, (0.36, -0.20, 0.30), (0.9, -0.5, -0.4), (-0.7, -0.6, 0)), (hit, (0.40, -0.36, -0.10), (0.9, 0, -0.6), (-0.6, 0, -0.8)), (0.84, (0.46, -0.20, -0.14), (0.9, 0, -0.6), (-0.6, -0.4, -0.6)), (e, *l)])
    m.look(yaw=0, pitch=6 * go, tilt=0, w=0.85)
    footwork(m, home, went, L=[(0.20, 0.44, 0.13, 1.02, -4, 0, 0.09)], R=[(0.48, 0.80, -0.10, 0.72, 0, 20, 0.05), (0.98, 1.24, -0.15, 0.50, -48, 8, 0.04)], pitch_R=14 * bump(m, 0.38, 0.50, 0.5, 0.6), z_L=m.c([(0, 0), (1.10, 0), (1.34, -0.09), (e, -0.09)]), lift_L=hop(m, 1.12, 1.33, 0.03))
    soften(m, 1.0).event(hit, "hit").hands([(0, "loose"), (0.3, "open"), (1.0, "open"), (e, "loose")], "fist")
    return from_stance(me, m, home, (0.0, 0.18), (0.96, 1.36), L=((0.20, 0.44), (1.12, 1.33)), R=((0.48, 0.80), (0.98, 1.24)), lift=0.0)
