"""Raul, not tall, but wide and heavy: he stands square, his hands low in front of his chin, and comes forward belly first. Big
swinging blows with all of him behind them, the body before the head, and hardly ever a step back."""

import os

from motion import Motion
from sources import DEMO, TAKES, rig
from styles import striker
from styles.striker import *

# how he stands: the guard of a recorded boxer, square, wide, upright for somebody who fights, and flat on his feet
STYLE = dict(guard=("14_02", 39.8, 40.3, "m"), hips=0.925, weight=0.48, long=0.262, wide=0.225, toes=(-10, -38), heels=(0, 10), lean=12, turned=20, chin=11, hunch=(20, 5), elbows=0.7,
             lead=(0.10, -0.05, 0.24), rear=(-0.11, -0.06, 0.13), aim=1.40, snap=13)
me = Boxer("raul", **STYLE)


def stance(): return waiting(me, 4.4, ("13_17", 21.95), beats=4, bounce=0.006, sway=0.028)
def step_f(): return step(me, "f", 0.48, 0.48, lift=0.018, dip=0.016)
def step_b(): return step(me, "b", 0.42, 0.48, lift=0.018, dip=0.016)
def step_l(): return step(me, "l", 0.42, 0.48, lift=0.018, dip=0.016)
def step_r(): return step(me, "r", 0.42, 0.48, lift=0.018, dip=0.016)
def stance_tired(): return spent(me, bow=14, heave=16)


# his blows: the take, and the second in it when the fist is out
def jab(): return blow(me, "jab", "14_02", 43.14, "m", before=0.17, twist=(10, 14), stride=0.05)
def right(): return blow(me, "right", "14_01", 29.38, stride=0.05, twist=(18, 14), early=0.03, pivot=(6, 16))
def hook(): return blow(me, "hook", "14_02", 18.58, "m", before=0.42, swing=True, twist=(20, 30), early=0.04, bent=106, outside=0.21, stride=0.14, pivot=(14, 24))
def overhand(): return blow(me, "overhand", "13_17", 8.89, stride=0.14, bent=125, twist=(8, 8), early=0.03)
def upper(): return blow(me, "upper", "14_03", 39.25, before=0.36, aim=(0, -0.06, 0), stride=0.05)
def body_l(): return blow(me, "body_l", "15_13", 10.22, "m", before=0.40, swing=True, twist=(20, 26), early=0.04, bent=106, outside=0.18, stride=0.20, sit=0.07, pivot=(12, 26))
def body_r(): return blow(me, "body_r", "13_17", 18.52, before=0.35, straight=False, swing=True, twist=(22, 26), early=0.04, bent=110, outside=0.18, stride=0.20, sit=0.07, pivot=(16, 24))
def low_kick(): return kick(me, "low_kick", hips=46, chest=20, lean=8, tip=6, fist=(-0.32, -0.30, -0.06))
def body_kick(): return kick(me, "body_kick", hips=68, chest=34, lean=26, tip=30, fist=(-0.36, -0.32, -0.12))
def high_kick(): return kick(me, "high_kick", hips=80, lean=46, tip=46, fist=(-0.38, -0.32, -0.14))


# out of the way: when he begins in the take, when his head is furthest off the line, and when he is back
def slip_l(): return slip(me, "slip_l", "13_18", 4.80, 5.15, 5.55)
def slip_r(): return slip(me, "slip_r", "14_02", 20.12, 20.45, 20.90, sink=0.02)
def slip_b(): return slip(me, "slip_b", "13_18", 6.10, 6.42, 6.90)


def walk():
    """In from far away, belly first: his weight rolls from one foot on to the other, and his chest stays back behind it."""
    times = 3
    m = striker.walk(me, seconds=1.95, times=times, lift=0.035)
    a = 2 * np.pi * times * m.t / m.seconds
    feet = m.feet()
    m.move(0.022 * np.sin(a), -0.006 * np.cos(2 * a), 0.03).torso(nod=-6, tilt=3 * np.sin(a), turn=4 * np.sin(a + 0.6), eyes=0.9)
    return m.set_feet(feet)


# ---------------------------------------------------------------- his show and his signature: square, arms open, his belly in front
HOME = dict(
    hip=(0, 0.845, -0.01),
    pelvis=(4, -12, 0),
    feet={
        "L": Foot(x=0.20, z=0.17, yaw=np.radians(10), knee=(0.35, 0, 1)),
        "R": Foot(x=-0.22, z=-0.16, yaw=np.radians(-30), pitch=4, knee=(-0.45, 0, 1)),
    },
    back=(14, 2, 0),
    left=((0.20, -0.16, 0.42), (0.75, -0.75, -0.30), (-0.75, -0.65, 0.1), (-0.25, 0.15, 1)),
    right=((-0.21, -0.19, 0.36), (-0.75, -0.75, -0.30), (0.75, -0.65, 0.1), (0.25, 0.10, 1)),
    face=(0, 4, 0),
    hands=("cup", "cup"),
)
home = Stance("raul", **HOME)


def both(m, rows, home=home):
    """The same row for both arms, mirrored."""
    for s, x in (("L", 1), ("R", -1)):
        turn = lambda v: (v[0] * x, v[1], v[2])
        arm(m, s, [(0, *home.row(s)), *[(t, turn(w), turn(b), turn(p)) for t, w, b, p in rows], *([(m.seconds, *home.row(s))] if rows[-1][0] < m.seconds else [])])


OPEN = (0.60, -0.10, 0.20), (0.5, -0.8, -0.4), (-0.1, 0.8, 0.5)  # an arm held wide, its palm up
NEAR, ON = ((0.22, -0.27, 0.40), (0.9, -0.5, -0.1), (-0.2, 0.0, -1)), ((0.09, -0.34, 0.25), (0.9, -0.5, -0.1), (-0.1, 0.1, -1))  # a flat hand before his belly, and on it


def taunt():
    """Two flat hands on his belly, twice, and then arms wide and the belly out: here it is. Nobody gets round it."""
    e = 2.6
    m = home(e)
    up = m.c([(0, 0), (0.35, 1), (2.10, 1), (e, 0)])
    pat = swell(m, (0.44, 0), (0.56, 1), (0.72, 0.1), (0.88, 1), (1.08, 0))
    out = m.c([(0, 0), (1.05, 0), (1.42, 1), (2.05, 1), (2.40, 0), (e, 0)])
    m.move(0.0, 0.03 * up - 0.014 * pat, 0.03 * up + 0.05 * out).torso(nod=-9 * up + 3 * pat - 9 * out, tilt=3 * out, eyes=0.7)
    both(m, [(0.40, *NEAR), (0.56, *ON), (0.72, *NEAR), (0.88, *ON), (1.06, *NEAR), (1.42, *OPEN), (2.05, *OPEN)])
    m.look(yaw=0, pitch=4 - 8 * out, tilt=-3 * out)
    palms = [(0, "cup"), (0.3, "open"), (2.1, "open"), (e, "cup")]
    home.planted(m).hands(palms, palms)
    return from_stance(me, m, home, (0.02, 0.30), (2.20, 2.58), L=((0.04, 0.24), (2.20, 2.42)), R=((0.16, 0.38), (2.34, 2.58)))


def win():
    """Both fists over his head and the whole of him from one foot on to the other, and then arms wide for everybody."""
    e = 4.2
    m = home(e)
    up = m.c([(0, 0), (0.45, 1), (2.60, 1), (3.00, 0.6), (e, 0.6)])
    sway = m.c([(0, 0), (0.50, -1), (1.00, 1), (1.50, -1), (2.00, 1), (2.50, 0), (e, 0)])
    wide = m.c([(0, 0), (2.50, 0), (3.00, 1), (e, 1)])
    pump = swell(m, (0.55, 0), (0.75, 1), (1.00, 0.1), (1.25, 1), (1.50, 0.1), (1.75, 1), (2.00, 0.1), (2.25, 1), (2.50, 0))
    m.move(0.055 * sway, 0.035 * up - 0.012 * pump, 0.02 * up + 0.04 * wide).torso(nod=-10 * up - 7 * wide, tilt=5 * sway, turn=6 * sway, eyes=0.6)
    high, low = ((0.33, 0.42, 0.08), (1, 0.1, -0.1), (-0.3, 0, 1)), ((0.38, 0.27, 0.10), (1, -0.1, -0.1), (-0.3, 0, 1))
    both(m, [(0.25, (0.44, -0.04, 0.26), (0.9, -0.5, -0.2), (-0.4, 0, 1)), (0.50, *low), (0.75, *high), (1.00, *low), (1.25, *high), (1.50, *low), (1.75, *high), (2.00, *low), (2.25, *high), (2.50, *low), (3.00, *OPEN), (e, *OPEN)])
    m.look(yaw=8 * sway, pitch=-4 * up - 2 * wide, tilt=-2 * sway, w=0.9)
    footwork(m, home, 0.0, L=[(0.28, 0.52, 0.22, 0.06, 14, 0, 0.06), (1.26, 1.50, 0.22, 0.06, 14, 0, 0.05)], R=[(0.76, 1.00, -0.23, -0.04, -16, 0, 0.05), (1.76, 2.00, -0.23, -0.04, -16, 0, 0.05)])
    fists = [(0, "cup"), (0.3, "fist"), (2.5, "fist"), (2.8, "open"), (e, "open")]
    return from_stance(me, soften(m, 0.8).hands(fists, fists), home, (0.02, 0.40), (9, 10), L=((0.28, 0.52), (9, 10)), R=((0.76, 1.00), (9, 10)))


# ---------------------------------------------------------------- SPEED BUMP. In frames, 60 a second: when raul/sig hands over to the pair, when the bellies meet after that, and how long the pair is
HIT, MEET, LENGTH = 26, 9, 120
WAY, THROUGH = 0.45, 0.561  # metres he comes in with it, and how far beyond his mark his hips are when he bumps


def ram(me, home, e, met=False, deep=0.25):
    """He dips behind his own belly, steps between the other man's feet and comes up and through, hips first, his arms out of the way. If
    nobody is there he runs after himself and has to find his feet again. met: somebody was; then he stops dead, looks what has become of
    him, and pats the belly that did it. deep: how far in front of him that is."""
    hit, meet = HIT / 60, (HIT + MEET) / 60
    m = home(e)
    went = travels(m, WAY, hit)
    then = [(0.72, 0.86), (0.95, 0.45), (1.30, 0), (e, 0)] if met else [(0.66, 1.06), (0.88, 0.45), (1.08, 0), (e, 0)]
    far = m.c([(0, 0), (0.18, -0.09), (0.30, 0.02), (hit, 0.36), (meet, 1), *then]) * THROUGH
    dip = m.c([(0, 0), (0.18, 1), (0.30, 0.8), (meet - 0.03, 0), (0.80, 0.5), (1.04, 0.05), (e, 0)])
    out = m.c([(0, 0), (0.18, -0.35), (0.34, 0.2), (meet, 1), (0.68, 0.9), (0.98, 0), (e, 0)])
    m.move(0.0, -0.085 * dip + 0.045 * np.clip(out, 0, 1), far).torso(nod=12 * dip - 24 * out, eyes=0.85)
    wide = [(0.18, (0.40, -0.27, 0.24), (0.9, -0.3, -0.5), (-0.6, -0.5, 0.4)), (0.32, (0.52, -0.27, 0.10), (0.8, -0.2, -0.6), (-0.5, -0.5, 0.6)), (meet, (0.57, -0.18, -0.06), (0.7, -0.3, -0.7), (-0.2, -0.3, 1)),
            (0.70, (0.58, -0.12, 0.04), (0.7, -0.4, -0.6), (-0.2, -0.3, 1)), (0.86, (0.46, -0.16, 0.28), (0.8, -0.6, -0.3), (-0.5, -0.6, 0.5))]
    on = (0.09, -0.34, deep), *ON[1:]
    both(m, wide + ([(1.24, *NEAR), (1.38, *on), (1.53, *NEAR), (1.68, *on), (1.84, *NEAR)] if met else []), home)
    m.look(yaw=0, pitch=3 - 5 * out + (m.c([(0, 0), (0.75, 0), (1.05, 24), (1.75, 22), (2.10, 0), (e, 0)]) if met else 0), tilt=0)
    back = ((0.92, 1.16), (1.20, 1.42)) if met else ((0.78, 1.00), (0.90, 1.07))  # when his feet go home, front and rear
    footwork(m, home, went, L=[(0.14, 0.41, 0.15, WAY + 0.58, 4, 0, 0.08), (*back[0], 0.20, WAY + 0.17, 10, 0, 0.04)], R=[(0.27, 0.53, -0.22, WAY + 0.12, -22, 14, 0.06), (*back[1], -0.22, WAY - 0.16, -30, 4, 0.04)])
    keys = [(0, "cup"), (0.18, "open"), (e - 0.45, "open"), (e, "cup")]
    soften(m, 0.7).hands(keys, keys)
    return from_stance(me, m, home, (0.0, 0.16), (1.85, 2.30) if met else (0.84, 1.08), L=((0.14, 0.41), back[0]), R=((0.27, 0.53), back[1]), lift=0.0).natural()


def sig(): return ram(me, home, 66 / 60).event(HIT / 60, "hit")


def sig_b():
    """From the moment he has him, on Boone's body, like everything for two. He ends on his mark, in his stance."""
    m = ram(Boxer("boone", **STYLE), Stance("boone", **HOME), (HIT + LENGTH) / 60, met=True, deep=0.17).pick([*range(HIT, HIT + LENGTH + 1)])
    m.events = []
    return m.event(MEET / 60, "bump")


def sig_t():
    """And the other man, on Truck's: the belly takes him off his feet, he comes down on the seat of his trousers a good way off, and then the
    rest of him lies down too (the fall is simulated: bumped() in knocks.py). He begins and ends where the man does whom thicket throws."""
    r = rig("truck")
    thrown = Motion.load(os.path.join(DEMO, "assets/anim/thicket/sig_t.dfa"), r)
    m = Motion.load(os.path.join(TAKES, "truck_bumped.dfa"), r)
    m = m.pick(np.clip(np.arange(LENGTH + 1) - MEET, 0, m.n - 1)).turn(180)
    m.move(z=0.95)
    hips = m.pos("Pelvis")
    down = int(np.argmax(hips[:, 1] < 0.30))
    off = (thrown.pos("Pelvis")[-1] - hips[-1])[:, None] * ease((np.arange(m.n) - MEET - 4) / (down - MEET - 4))
    m.move(x=off[0], z=off[2])
    m.mix(thrown.pick([0] * m.n), 1 - ease(m.t * 60 / MEET))
    m.mix(thrown.pick([thrown.n - 1] * m.n), ease((m.t - 1.15) / 0.75))
    m.floor(after=(down - 3) / 60)
    m.events, m.touching = [], True
    return m.event(down / 60, "land")
