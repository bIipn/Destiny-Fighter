"""Boone's hands, in the story and in Versus, and what else he needs there. A welder who taught himself: a real jab, a right like a hammer,
everything short, and nothing to prove. The hook, the overhand, the uppercut, the blows to the body and the kicks lie in vs/, for everybody
who has none of his own."""

from boone import home as stand_like_boone
from styles.kit import *
from styles.striker import Boxer, blow, kick, slip, step

home = Known("boone", stand_like_boone)
him = Boxer.standing("boone", stand_like_boone(), 1.50, ("15_13", 28.5, 29.5, "m"), hunch=(8, 12, 8))


def hits(clip, *take, at=None, **how):
    """A recorded man's blow out of his stance (striker.py). at: where his knuckles land, if not at the mouth of a man of his own size."""
    return him.at_home(blow(him, clip, *take, aim=np.array(at) - him.target(clip) if at else (0, 0, 0), **how))


# the jab and the right belong to the story too: between Truck's mouth and those of the men he meets in Versus (the game does the rest)
def jab(): return hits("jab", "15_13", 13.36, "m", at=(0.02, 1.60, 0.90), before=0.17, stride=0.10, sit=0.02, dip=0.3, leans=(-3, 8))
def right(): return hits("right", "14_03", 14.67, at=(0.02, 1.60, 0.86), stride=0.14, sit=0.07, pivot=(8, 8))
def hook(): return hits("hook", "14_02", 18.58, "m", at=(0.03, 1.50, 0.70), before=0.42, swing=True, twist=(20, 28), early=0.03, bent=98, stride=0.14, sit=0.05, pivot=(14, 30))
def overhand(): return hits("overhand", "13_17", 17.37, at=(-0.05, 1.50, 0.80), stride=0.16, sit=0.08, bent=125, leans=(-8, 8))
def upper(): return hits("upper", "14_03", 29.77, at=(0, 1.42, 0.58), before=0.36, sit=0.05, stride=0.08, bent=98, twist=(12, 10), early=0.03)
def body_l(): return hits("body_l", "15_13", 8.32, "m", before=0.40, swing=True, twist=(16, 22), early=0.03, bent=102, outside=0.16, stride=0.30, sit=0.08, pivot=(12, 25))
def body_r(): return hits("body_r", "14_03", 27.02, before=0.35, stride=0.22, sit=0.07)
def low_kick(): return him.at_home(kick(him, "low_kick", lean=9, tip=7, fist=(-0.30, -0.34, -0.06)))
def body_kick(): return him.at_home(kick(him, "body_kick", lean=24, tip=30, fist=(-0.32, -0.38, -0.12)))
def high_kick(): return him.at_home(kick(him, "high_kick", lean=40, tip=46, fist=(-0.34, -0.36, -0.14)))
def slip_l(): return him.at_home(slip(him, "slip_l", "14_03", 18.60, 18.80, 19.20))
def slip_r(): return him.at_home(slip(him, "slip_r", "14_02", 20.21, 20.42, 20.95, sink=0.03))
def slip_b(): return him.at_home(slip(him, "slip_b", "13_17", 25.40, 25.64, 25.96))
def step_f(): return step(him, "f", 0.48, 0.42)
def step_b(): return step(him, "b", 0.48, 0.42)
def step_l(): return step(him, "l", 0.46, 0.42)
def step_r(): return step(him, "r", 0.46, 0.42)


def walk():
    """The jab hand measures the distance, the back foot pushes."""
    m = home(1.68)
    n = 4
    a = around(m, n)
    m.move(0.012 * np.sin(a), -0.010 * np.cos(2 * a) - 0.012, 0.02).torso(nod=2, tilt=-2 * np.sin(a), turn=2.5 * np.sin(a - 0.6), eyes=0.7)
    feel = pulse(m, 0.55, 0.10, 0.02, 0.22) + 0.7 * pulse(m, 1.25, 0.10, 0.02, 0.22)
    home.finish(m, np.array([-0.02, 0.0, 0.09]) * feel[:, None] + np.stack([0 * a, 0.012 * np.sin(a), 0.014 * np.cos(a)], -1), np.stack([0 * a, 0.010 * np.sin(a + 2), 0.010 * np.cos(a + 2)], -1), face=(0, 11, 2))
    return close(gait(m, n, 1.73, {"L": (home.feet["L"], 0.0), "R": (home.feet["R"], 0.44)}, duty=0.60, lift=0.045, heel=8, toe=4))


def taunt():
    """Hands down, neck loose, left, right, and then he shows the other man the exact spot."""
    e = 2.6
    m = home(e)
    down = m.c([(0, 0), (0.35, 1), (2.15, 1), (e, 0)])
    roll = m.c([(0, 0), (0.45, 0), (0.70, 1), (1.00, -1), (1.25, 0), (e, 0)])
    lift = swell(m, (0.40, 0), (0.58, 1), (0.80, 0), (0.92, 1), (1.15, 0))
    show = m.c([(0, 0), (1.20, 0), (1.45, 1), (2.05, 1), (2.35, 0), (e, 0)])
    dab = swell(m, (1.45, 0), (1.60, 1), (1.74, 0), (1.90, 1), (2.05, 0))
    m.move(0, 0.04 * down, -0.015 * down).torso(nod=-9 * down + 5 * show, turn=8 * show, eyes=0.5)
    for s, x in (("L", 1), ("R", -1)):
        m.bend(f"{s} Clavicle", tilt=6 * x * lift)
    l, r = home.row("L"), home.row("R")
    hang = (0.25, -0.57, 0.05), (0.7, 0.0, -0.8), (-0.8, 0, -0.5)
    arm(m, "L", [(0, *l), (0.42, *hang), (2.1, *hang), (e, *l)])
    arm(m, "R", [(0, *r), (0.42, (-0.24, -0.57, 0.06), (-0.7, 0.0, -0.8), (0.8, 0, -0.5)), (1.20, (-0.24, -0.57, 0.06), (-0.7, 0.0, -0.8), (0.8, 0, -0.5)),
                 (1.47, (0.02, -0.30, 0.46), (-0.9, -0.3, -0.3), (0.6, 0.0, -0.8)), (2.02, (0.02, -0.30, 0.46), (-0.9, -0.3, -0.3), (0.6, 0.0, -0.8)), (e, *r)], carry=np.stack([0 * dab, -0.07 * dab, 0.03 * dab], -1))
    m.reach("R", m.pos("R Hand"), w=show, fingers=(0.05, -0.85, 0.5), palm=(0.9, 0, 0.1))
    m.look(yaw=8 * roll, pitch=6 + 14 * swell(m, (1.35, 0), (1.55, 1), (1.85, 0.2), (2.1, 0)), tilt=16 * roll, w=0.9)
    home.planted(m)
    return m.hands([(0, "fist"), (0.35, "relaxed"), (2.1, "relaxed"), (e, "fist")], [(0, "fist"), (0.35, "relaxed"), (1.2, "relaxed"), (1.42, "point"), (2.05, "point"), (e, "fist")])


def win():
    """He is more tired than he wants to be. Hands on his knees, one breath, up again, a wrist across the mouth, and one fist, not very high."""
    e = 4.4
    m = home(e)
    bent = m.c([(0, 0), (0.55, 1), (1.45, 1), (2.05, 0), (e, 0)])
    up = m.c([(0, 0), (1.5, 0), (2.15, 1), (e, 1)])
    heave = np.sin(2 * np.pi * (m.t - 0.35) / 0.62) * bump(m, 0.45, 0.7, 1.3, 1.6)
    fist_up = m.c([(0, 0), (2.95, 0), (3.40, 1), (e, 1)])
    m.move(0, -0.055 * bent + 0.060 * up + 0.008 * heave, -0.10 * bent).bend("Pelvis", nod=12 * bent - 5 * up, turn=18 * up).torso(nod=30 * bent - 12 * up - 4 * heave - 3 * fist_up, turn=6 * up, eyes=0.55)
    for s, x in (("L", 1), ("R", -1)):
        m.bend(f"{s} Clavicle", tilt=-5 * x * heave)
    l, r = home.row("L"), home.row("R")
    side = (0.25, -0.57, 0.05), (0.7, 0.0, -0.8), (-0.8, 0, -0.5)
    arm(m, "L", [(0, *l), (0.4, (0.24, -0.30, 0.20), (0.9, -0.2, -0.5), (-0.6, -0.6, 0)), (1.9, *side), (e, *side)])
    arm(m, "R", [(0, *r), (0.4, (-0.24, -0.30, 0.20), (-0.9, -0.2, -0.5), (0.6, -0.6, 0)), (1.75, (-0.26, -0.40, 0.14), (-0.8, -0.3, -0.7), (0.8, 0, -0.5)), (2.30, (0.03, -0.02, 0.21), (-0.9, -0.5, 0.3), (0.1, 0.2, -1)),
                 (2.62, (-0.14, 0.00, 0.20), (-1, -0.4, 0.2), (0.1, 0.2, -1)), (2.95, (-0.26, -0.30, 0.16), (-0.8, -0.5, -0.6), (0.8, 0, -0.5)), (3.40, (-0.24, 0.24, 0.26), (-0.8, -0.8, 0.1), (0.4, 0.1, -0.9)), (e, (-0.24, 0.24, 0.26), (-0.8, -0.8, 0.1), (0.4, 0.1, -0.9))])
    footwork(m, home, 0.0, R=[(1.75, 2.10, -0.15, -0.10, -34, 0, 0.04)], L=[(1.95, 2.30, 0.13, 0.10, 2, 0, 0.03)])
    for s, x in (("L", 1), ("R", -1)):  # hands really on the knees
        m.reach(s, on_thigh(m, s, 0.10, 0.03, 0.085, 0.02), w=bump(m, 0.25, 0.55, 1.40, 1.75), elbow=(x, 0.1, -0.35), fingers=(-0.35 * x, -0.65, 0.65), palm=(0, -0.7, -0.6))
    m.look(yaw=0, pitch=11 + 12 * bent - 13 * up + 9 * swell(m, (3.4, 0), (3.6, 1), (3.85, 0)), tilt=2, w=0.85)
    return m.hands([(0, "fist"), (0.4, "cup"), (1.7, "cup"), (2.1, "relaxed"), (e, "relaxed")], [(0, "fist"), (0.4, "cup"), (1.7, "cup"), (2.1, "loose"), (3.0, "loose"), (3.3, "fist"), (e, "fist")])


def sig():
    """THE DOUBLE, the way in: the level goes, the back foot drives, and on the hit he is exactly where the takedown for two begins
    (pair/shot_b, frame 8). If there is nobody, his hands find the gravel, and he pushes himself up again."""
    e, hit = 62 / 60, 22 / 60
    pair = Motion.load(os.path.join(DEMO, "assets", "anim", "pair", "shot_b.dfa"), rig("boone"))
    entry = pair.cut(0, 14 / 60, 60).warp([(0, 0), (0.10, 0.012), (hit, 8 / 60), (0.52, 13 / 60), (e, 14 / 60)])
    m = home(e)
    m.mix(entry, m.c([(0, 0), (0.12, 0.6), (hit - 0.02, 1), (0.52, 1), (0.98, 0), (e, 0)]))
    went = travels(m, 0.85, hit)
    low = swell(m, (0.14, 0.09), (0.30, 0.02), (hit, 0), (0.50, 0.16), (0.72, 0.05), (0.9, 0))
    m.move(0, -low, 0).torso(nod=swell(m, (0.12, 9), (hit, 0), (0.52, 16), (0.78, 6), (0.95, 0)), eyes=0.6)
    down = bump(m, 0.42, 0.54, 0.62, 0.80)
    for s, x in (("L", 1), ("R", -1)):
        P = m.pos(f"{s} UpperArm")
        m.reach(s, np.stack([P[:, 0] + 0.02 * x, np.full(m.n, 0.115), P[:, 2] + 0.16], -1), w=down, elbow=(x, 0.2, -0.6), fingers=(-0.2 * x, -0.25, 1), palm=(0, -1, 0))
    L, R = (m.feet()[s].pick([m.frame(hit)]) for s in "LR")  # from here his feet stay where the pair will need them
    w = went[-1]
    footwork(m, home, went,
             L=[(0.10, hit + 0.08, 0.05, (L.z[0] + w) / home.k + 0.12, -4, 6, 0.05), (0.72, 0.96, home.feet["L"].x[0], home.feet["L"].z[0] + w, -12, 0, 0.05)],
             R=[(0.30, 0.52, -0.15, (R.z[0] + w) / home.k + 0.10, -20, 48, 0.03), (0.58, 0.80, home.feet["R"].x[0], home.feet["R"].z[0] + w, -52, 17, 0.05)])
    m.look(yaw=0, pitch=2 + 6 * down, tilt=0, w=0.8)
    return soften(m, 0.8).event(hit, "hit").hands([(0, "fist"), (0.15, "open"), (0.8, "open"), (e, "fist")], [(0, "fist"), (0.15, "open"), (0.8, "open"), (e, "fist")])
