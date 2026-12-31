"""Everett, the power wrestler: low, square and heavy, hands open and ready to grab, always about to go through somebody."""

from styles.common import strike
from styles.kit import *

home = Stance(
    body("everett"),
    hip=(0, 0.80, -0.03),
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


def prowl(m, k=1.0, fake=0.0):
    """His weight rolls from one leg to the other and his hands never stop looking for a grip."""
    m.move(k * waves(m, (0.055, 1, 0), (0.012, 3, 0.2)), -0.022 * k * np.cos(around(m, 2)) - 0.05 * fake, k * waves(m, (0.02, 1, 0.2)) + 0.06 * fake)
    m.torso(nod=waves(m, (1.5, 2, 0.3)) + 7 * fake, tilt=k * waves(m, (3.5, 1, 0.52)), turn=k * waves(m, (4, 1, 0.1)), eyes=0.6)
    for s, x in (("L", 1), ("R", -1)):
        m.bend(f"{s} Clavicle", tilt=-3 * x * k * waves(m, (1, 2, 0.1)))
    paw = lambda p, x: np.stack([waves(m, (0.030, 2, p), (0.012, 3, p)) * x, waves(m, (0.045, 2, p + 0.25), (0.015, 1, p)), waves(m, (0.040, 1, p), (0.03, 2, p + 0.6))], -1)
    return home.finish(m, k * paw(0.0, 1) + np.array([-0.02, 0.0, 0.13]) * np.reshape(fake, (-1, 1)), k * paw(0.45, -1))


def grabbing(m):
    """The fingers close and open."""
    a = [(0, "cup"), (0.9, "open"), (1.5, "half"), (2.1, "open"), (3.0, "half"), (m.seconds, "cup")]
    b = [(0, "cup"), (0.5, "half"), (1.2, "open"), (2.4, "cup"), (3.3, "open"), (m.seconds, "cup")]
    return m.hands(a, b)


def stance():
    m = home(4.0)
    prowl(m, 1.0, pulse(m, 2.45, 0.14, 0.05, 0.40))
    return close(grabbing(home.planted(m)))


def walk():
    m = home(1.76)
    n = 4
    beat = np.cos(around(m, 2 * n, 0.03))
    m.move(0.030 * np.sin(around(m, n)), -0.012 * beat - 0.02, 0.03).torso(nod=3, tilt=-3 * np.sin(around(m, n)), eyes=0.6)
    sweep = lambda p, x: np.stack([0.02 * x * np.sin(around(m, 2) + p), 0.035 * np.sin(around(m, n) + p), 0.05 * np.sin(around(m, 2) + p)], -1)
    home.finish(m, sweep(0, 1), sweep(np.pi, -1))
    gait(m, n, 1.65, {"L": (home.feet["L"], 0.0), "R": (home.feet["R"], 0.46)}, lift=0.055, heel=10, toe=4)
    return close(m.hands("cup", "cup"))


def taunt():
    """One clap like a door slamming, both hands on his thighs, and then: come here."""
    e = 2.6
    m = home(e)
    up = m.c([(0, 0), (0.30, 1), (0.52, 0.6), (0.80, 0.1), (1.15, 0.7), (2.0, 0.7), (e, 0)])
    m.move(0.0, 0.085 * up, 0.03 * up).torso(nod=-12 * up, eyes=0.7)
    chin = m.c([(0, 0), (1.2, 0), (1.45, 1), (1.7, 0), (1.9, 1), (2.15, 0), (e, 0)])
    l, r = home.row("L"), home.row("R")
    arm(m, "L", [(0, *l), (0.28, (0.44, 0.02, 0.36), (0.9, -0.5, -0.4), (-1, 0, 0.1)), (0.40, (0.045, -0.12, 0.47), (0.9, -0.5, 0.0), (-1, 0, 0.0)),
                 (0.52, (0.06, -0.14, 0.45), (0.9, -0.6, 0.0), (-1, 0, 0.0)), (0.72, (0.26, -0.45, 0.42), (0.9, -0.2, -0.5), (-0.3, -1, 0.2)), (0.80, (0.24, -0.56, 0.34), (0.9, -0.1, -0.6), (-0.2, -1, 0.1)),
                 (1.20, (0.46, -0.20, 0.42), (0.6, -1, -0.2), (-0.2, 0.9, -0.5)), (1.40, (0.44, -0.10, 0.32), (0.7, -1, 0.0), (-0.2, 0.3, -1)), (1.62, (0.46, -0.20, 0.42), (0.6, -1, -0.2), (-0.2, 0.9, -0.5)),
                 (1.84, (0.44, -0.10, 0.32), (0.7, -1, 0.0), (-0.2, 0.3, -1)), (2.06, (0.46, -0.20, 0.42), (0.6, -1, -0.2), (-0.2, 0.9, -0.5)), (e, *l)])
    arm(m, "R", [(0, *r), (0.28, (-0.44, 0.02, 0.36), (-0.9, -0.5, -0.4), (1, 0, 0.1)), (0.40, (-0.045, -0.12, 0.47), (-0.9, -0.5, 0.0), (1, 0, 0.0)),
                 (0.52, (-0.06, -0.14, 0.45), (-0.9, -0.6, 0.0), (1, 0, 0.0)), (0.72, (-0.26, -0.45, 0.42), (-0.9, -0.2, -0.5), (0.3, -1, 0.2)), (0.80, (-0.24, -0.56, 0.34), (-0.9, -0.1, -0.6), (0.2, -1, 0.1)),
                 (1.20, (-0.46, -0.20, 0.42), (-0.6, -1, -0.2), (0.2, 0.9, -0.5)), (1.40, (-0.44, -0.10, 0.32), (-0.7, -1, 0.0), (0.2, 0.3, -1)), (1.62, (-0.46, -0.20, 0.42), (-0.6, -1, -0.2), (0.2, 0.9, -0.5)),
                 (1.84, (-0.44, -0.10, 0.32), (-0.7, -1, 0.0), (0.2, 0.3, -1)), (2.06, (-0.46, -0.20, 0.42), (-0.6, -1, -0.2), (0.2, 0.9, -0.5)), (e, *r)])
    m.look(yaw=0, pitch=6 - 16 * chin, tilt=0)
    keys = [(0, "cup"), (0.2, "open"), (1.1, "open"), (1.40, "half"), (1.62, "open"), (1.84, "half"), (2.06, "open"), (e, "cup")]
    return home.planted(m).hands(keys, keys)


def win():
    """Both arms up and bent, first to this side, then to that one, and the chest out at the end."""
    e = 4.0
    m = home(e)
    up = m.c([(0, 0), (0.5, 1), (e, 1)])
    way = m.c([(0, 0), (0.6, 24), (1.2, 26), (1.9, -30), (2.6, -28), (3.2, 0), (e, 0)])
    pump = swell(m, (0.70, 0), (0.92, 1), (1.15, 0.2), (1.32, 1), (1.55, 0), (2.0, 0), (2.22, 1), (2.45, 0.2), (2.62, 1), (2.9, 0))
    m.move(-0.0012 * way, (0.14 - 0.03 * pump) * up, 0.02 * up).bend("Pelvis", turn=0.4 * way + 8 * up).torso(nod=-26 * up - 5 * pump, turn=0.6 * way, eyes=0.6)
    l, r = home.row("L"), home.row("R")
    flex = lambda x: [(0.35, (0.50 * x, 0.05, 0.10), (1.0 * x, -0.2, -0.2), (-0.6 * x, 0, -0.8)), (0.62, (0.36 * x, 0.30, 0.06), (1.0 * x, 0.05, 0.0), (-0.8 * x, 0, -0.6)),
                      (2.75, (0.36 * x, 0.30, 0.06), (1.0 * x, 0.05, 0.0), (-0.8 * x, 0, -0.6))]
    arm(m, "L", [(0, *l), *flex(1), (3.25, (0.27, -0.44, -0.02), (1, 0.1, -0.5), (-0.5, -0.3, -0.7)), (e, (0.27, -0.44, -0.02), (1, 0.1, -0.5), (-0.5, -0.3, -0.7))])
    arm(m, "R", [(0, *r), *flex(-1), (3.20, (-0.30, 0.46, 0.12), (-1, 0.2, 0.1), (0.4, 0, -1)), (3.55, (-0.26, 0.56, 0.10), (-0.9, 0.0, 0.3), (0.4, 0, -1)), (e, (-0.26, 0.56, 0.10), (-0.9, 0.0, 0.3), (0.4, 0, -1))])
    for s, x in (("L", 1), ("R", -1)):
        m.bend(f"{s} Hand", nod=0)
    m.look(yaw=0.8 * way, pitch=-4 - 6 * pump, w=0.9)
    footwork(m, home, 0.0, R=[(0.25, 0.60, -0.22, -0.04, -24, 0, 0.05)], L=[(0.45, 0.80, 0.21, 0.10, 14, 0, 0.05)], pitch_L=8 * pump, pitch_R=0)
    fists = [(0, "cup"), (0.4, "fist"), (e, "fist")]
    return m.hands([(0, "cup"), (0.4, "fist"), (2.9, "fist"), (3.2, "half"), (e, "half")], fists)


def sig():
    """HAY BALE, the way in: a step deep between the other man's feet, arms wide, and then they shut. If nobody is there he hugs the
    night, and has to find his feet again."""
    e, grab = 64 / 60, 24 / 60
    m = home(e)
    went = travels(m, 0.72, grab)
    low = swell(m, (0.14, 0.7), (grab - 0.05, 1), (0.55, 0.9), (0.80, 0.35))
    shut = m.c([(0, 0), (grab - 0.10, 0), (grab + 0.02, 1), (0.62, 1), (0.85, 0), (e, 0)])
    m.move(0, -0.10 * low, 0.10 * low).torso(nod=16 * low - 6 * shut, eyes=0.8)
    l, r = home.row("L"), home.row("R")
    wide = lambda x: [(0.17, (0.46 * x, -0.20, 0.30), (0.8 * x, -0.5, -0.5), (-0.9 * x, -0.1, 0.4)), (0.31, (0.42 * x, -0.24, 0.52), (0.9 * x, -0.3, -0.3), (-1 * x, 0, 0)),
                      (grab, (0.10 * x, -0.28, 0.52), (1.0 * x, -0.2, 0.0), (-0.6 * x, 0, -0.8)), (0.56, (0.04 * x, -0.28, 0.42), (1.0 * x, -0.3, 0.1), (-0.5 * x, 0, -0.9)), (0.74, (0.24 * x, -0.22, 0.40), (0.8 * x, -0.7, -0.2), (-0.8 * x, -0.4, -0.2))]
    arm(m, "L", [(0, *l), *wide(1), (e, *l)])
    arm(m, "R", [(0, *r), *[(t, np.array(w) + [0, -0.05, 0], b, p) for t, w, b, p in wide(-1)], (e, *r)])
    m.look(yaw=0, pitch=2 - 8 * low, tilt=0)
    footwork(m, home, went, L=[(0.08, 0.27, 0.17, 0.95, 4, 0, 0.07), (0.78, 1.00, 0.21, 0.91, 6, 0, 0.04)], R=[(0.24, 0.43, -0.22, 0.62, -26, 8, 0.05), (0.62, 0.80, -0.25, 0.55, -28, 5, 0.04)])
    keys = [(0, "cup"), (0.15, "open"), (grab, "half"), (0.60, "half"), (e, "cup")]
    return m.hands(keys, keys).event(grab, "hit")
