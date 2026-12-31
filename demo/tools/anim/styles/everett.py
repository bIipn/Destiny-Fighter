"""Everett, the power wrestler: low, square and heavy, hands open and ready to grab, always about to go through somebody."""

from styles import beast
from styles.kit import *

home = Stance(
    body("everett"),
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
way = beast.Way(
    home,
    guard=beast.behind(  # two thick forearms and a forehead
        home,
        left=((0.13, 0.00, 0.23), (0.5, -1.0, 0.1), (-0.8, -0.2, -0.6)),
        right=((-0.10, -0.01, 0.24), (-0.5, -1.0, 0.1), (0.8, -0.2, -0.6)),
        hip=(0, 0.80, -0.04),
        back=(22, 2, 0),
        face=(0, 18, 0),
        fingers=("fist", "fist"),
    ),
    rise=0.7,
    kick=0.8,
    knock=0.25,
    follow=0.8,
    load=1.2,
    clear=True,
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
    return home.planted(m).hands(keys, keys)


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
    return soften(m, 0.8).hands(fists, fists)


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
    return soften(m, 0.7).hands(keys, keys).event(grab, "hit")
