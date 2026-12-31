"""Jonathan, the pressure boxer: chin down behind a tight guard, head always circling, always leaning on the front foot."""

from styles.kit import *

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


def circling(m, times, k=1.0, press=0.0):
    """The head goes round in small circles over the front foot, and the hands go with it."""
    a = around(m, times)
    m.move(0.035 * k * np.sin(a), -0.018 * k * (1 - np.cos(a)) - 0.012 * k * np.cos(2 * a), 0.018 * k * np.cos(a) + press)
    m.torso(tilt=-6.0 * k * np.sin(a + 0.3), nod=4.0 * k * np.cos(a + 0.5), turn=4.0 * k * np.sin(a + 1.2), eyes=0.35)
    for s, x in (("L", 1), ("R", -1)):
        m.bend(f"{s} Clavicle", tilt=-2.5 * x * np.sin(a * 1 + x))
    jab = lambda p: np.stack([0.008 * np.sin(2 * a + p), 0.016 * np.sin(2 * a + p + 1), 0.022 * np.sin(a + p)], -1) * k
    return home.finish(m, jab(0.0), jab(2.2))


def stance():
    m = circling(home(3.0), 3, 1.0)
    fake = pulse(m, 1.62, 0.09, 0.02, 0.22)
    home.arm(m, "L", np.array([-0.02, 0.0, 0.10]) * fake[:, None])
    return close(home.planted(m, L=dict(pitch=6 * pulse(m, 0.5, 0.15, 0.1, 0.2))))


def walk():
    m = home(1.6)
    n = 4
    circling(m, 2, 0.9, 0.02)
    m.move(0, 0.008 * np.cos(around(m, 2 * n)) - 0.01)
    f = {"L": (home.feet["L"], 0.0), "R": (home.feet["R"], 0.44)}
    return close(gait(m, n, 1.75, f, duty=0.60, lift=0.045, heel=8, toe=5).hands("fist", "fist"))


def taunt():
    """First the moustache, thumb and finger, out to the very tip. Then the gloves together, twice. Shall we?"""
    e = 2.6
    m = home(e)
    up = m.c([(0, 0), (0.40, 1), (1.30, 1), (1.65, 0.3), (2.1, 0.2), (e, 0)])
    m.move(0, 0.045 * up, -0.02 * up).torso(nod=-15 * up, turn=6 * up, eyes=0.4)
    knock = swell(m, (1.55, 0), (1.68, 1), (1.80, 0.2), (1.94, 1), (2.1, 0.2))
    m.look(yaw=0, pitch=15 - 17 * up + 6 * swell(m, (1.5, 0), (1.72, 1), (1.98, 0.6), (2.2, 0)), tilt=-7 * swell(m, (0.5, 0.6), (1.1, 1), (1.4, 0)))
    P, Q = m.world()
    k = B["Head"]
    lip = lambda x, y, z: P[:, k] + sum(m._face(Q, k, a) * (v if np.ndim(v) else np.full(m.n, v))[:, None] for a, v in zip(np.eye(3), (x, y, z)))
    slide = m.c([(0, -0.02), (0.50, -0.01), (0.95, 0.075), (e, 0.075)])
    n, c = chest_space(m)
    l, r = home.row("L"), home.row("R")
    arm(m, "R", [(0, *r), (0.35, (-0.05, -0.05, 0.30), (-0.8, -0.8, 0.2), (0.3, -0.2, -0.9)), (1.35, (-0.05, -0.05, 0.34), (-0.8, -0.8, 0.2), (0.3, -0.2, -0.9)), (1.55, (-0.07, -0.10, 0.36), (-0.9, -0.6, 0), (0.6, -0.7, -0.3)), (2.1, (-0.07, -0.10, 0.36), (-0.9, -0.6, 0), (0.6, -0.7, -0.3)), (e, *r)],
        carry=np.stack([0.045 * knock, 0 * knock, 0 * knock], -1))
    m.reach("R", lip(-0.045 - slide * 0.9, -0.055 + 0.25 * np.clip(slide, 0, 1), 0.205), w=bump(m, 0.25, 0.48, 1.05, 1.40), elbow=(-0.8, -1, 0.35), fingers=(0.55, 0.62, -0.30), palm=(0.35, -0.2, -0.95))
    arm(m, "L", [(0, *l), (0.45, (0.24, -0.20, 0.24), (0.7, -0.8, 0), (-0.8, -0.3, -0.5)), (1.25, (0.24, -0.20, 0.24), (0.7, -0.8, 0), (-0.8, -0.3, -0.5)), (1.55, (0.10, -0.10, 0.36), (0.9, -0.6, 0), (-0.6, -0.7, -0.3)), (2.1, (0.10, -0.10, 0.36), (0.9, -0.6, 0), (-0.6, -0.7, -0.3)), (e, *l)],
        carry=np.stack([-0.045 * knock, 0 * knock, 0 * knock], -1))
    home.planted(m)
    return m.hands("fist", [(0, "fist"), (0.40, "pinch"), (1.1, "pinch"), (1.4, "fist")])


def win():
    """A kiss on the glove, and up it goes, to whoever is watching from there. Then that hand on his heart, twice, and the other one
    high, the way they do it when it is official."""
    e = 4.2
    m = home(e)
    tall = m.c([(0, 0), (0.5, 0.7), (1.2, 1), (e, 1)])
    sky = m.c([(0, 0), (0.85, 0), (1.28, 1), (2.0, 1), (2.4, 0), (e, 0)])
    proud = m.c([(0, 0), (2.05, 0), (2.60, 1), (e, 1)])
    knock = pulse(m, 2.78, 0.10, 0.0, 0.16) + pulse(m, 3.12, 0.10, 0.0, 0.16)
    show = proud * np.sin(2 * np.pi * np.clip(m.t - 2.5, 0, 1.7) / 1.7)  # once to that side of the circle, once to the other
    m.move(0.025 * show, 0.075 * tall - 0.010 * knock, -0.07 * tall).bend("Pelvis", turn=20 * tall + 7 * show).torso(nod=-22 * tall - 6 * sky - 3 * proud, tilt=-6 * proud, turn=6 * tall + 12 * show, eyes=0.3)
    m.bend("L Clavicle", tilt=-12 * proud)
    m.look(yaw=20 * show, pitch=15 - 12 * tall - 34 * sky - 6 * proud, tilt=0)
    l, r = home.row("L"), home.row("R")
    heart = ((0.045, -0.13, 0.235), (-0.9, -0.5, 0.1), (0.25, 0.0, -1))
    arm(m, "R", [(0, *r), (0.45, (-0.05, 0.00, 0.23), (-0.8, -0.8, 0.2), (0.4, 0.1, -0.9)), (0.85, (-0.02, 0.055, 0.20), (-0.9, -0.6, 0.3), (0.4, 0.1, -0.9)), (1.28, (-0.12, 0.50, 0.26), (-0.8, -0.3, 0.5), (0.3, 0, -1)),
                 (2.0, (-0.12, 0.52, 0.24), (-0.8, -0.3, 0.5), (0.3, 0, -1)), (2.30, (-0.16, 0.16, 0.36), (-0.9, -0.5, 0.3), (0.4, -0.1, -0.9)), (2.62, *heart), (e, *heart)], carry=np.stack([0 * knock, 0.01 * knock, 0.10 * knock], -1))
    hang, high = ((0.13, -0.26, 0.19), (0.9, -0.5, -0.1), (-0.8, 0, -0.6)), ((0.34, 0.35, 0.09), (1, -0.1, 0.1), (-0.5, 0, -0.9))
    arm(m, "L", [(0, *l), (0.6, *hang), (2.05, *hang), (2.32, (0.36, 0.02, 0.24), (0.9, -0.5, -0.1), (-0.6, 0, -0.8)), (2.62, *high), (e, *high)], carry=np.stack([0 * show, 0.015 * show, 0 * show], -1))
    footwork(m, home, 0.0, R=[(0.35, 0.70, -0.14, -0.10, -30, 4, 0.04)], L=[(0.55, 0.90, 0.12, 0.10, 4, 2, 0.04)])
    return m.hands("fist", [(0, "fist"), (0.95, "fist"), (1.2, "point"), (2.0, "point"), (2.3, "fist")])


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
    return soften(m, 1.0).event(one, "hit").event(two, "hit2").hands("fist", "fist")
