"""Thicket: too tall for the brush he lives in. Stooped, arms hanging to his knees, always smelling who is there."""

from styles import beast
from styles.kit import *

home = Stance(
    body("thicket"),
    hip=(0.0, 0.88, -0.05),
    pelvis=(10, -14, 0),
    feet={
        "L": Foot(x=0.18, z=0.17, yaw=np.radians(10), knee=(0.35, 0, 1)),
        "R": Foot(x=-0.21, z=-0.17, yaw=np.radians(-34), knee=(-0.5, 0, 0.9)),
    },
    back=(36, 2, 0),
    left=((0.27, -0.40, 0.34), (0.8, 0.1, -0.8), (-0.8, 0.0, -0.5), (-0.1, -0.76, 0.62)),
    right=((-0.25, -0.44, 0.30), (-0.8, 0.1, -0.8), (0.8, 0.0, -0.5), (0.1, -0.76, 0.62)),
    face=(0, 12, 0),
    hands=("relaxed", "relaxed"),
)
way = beast.Way(
    home,
    guard=beast.behind(  # low and wide: his face looks out between his forearms
        home,
        left=((0.31, -0.04, 0.36), (0.6, -1.0, 0.0), (-0.8, 0.0, -0.6)),
        right=((-0.28, -0.08, 0.40), (-0.6, -1.0, 0.0), (0.8, 0.0, -0.6)),
        hip=(0.0, 0.85, -0.05),
        fingers=("half", "half"),
    ),
    rise=0.5,
    kick=0.65,
    knock=0.15,
    follow=0.6,
    lag=0.05,
    hand="half",
    aside=12,
    heavy=True,
    load=0.7,
    far=(1.27, 1.20, 0.99, 1.01, 0.88, 0.94, 1.02),
)


def swaying(m, times, k=1.0, sniff=0.0, face=0.0):
    """From one foot to the other like something tall in the wind."""
    a = around(m, times)
    m.move(0.075 * k * np.sin(a), -0.020 * k * np.cos(2 * a), 0.012 * k * np.cos(a)).bend("Pelvis", tilt=3.5 * k * np.sin(a))
    m.torso(tilt=-9 * k * np.sin(a - 0.4), turn=6 * k * np.cos(a - 0.3), nod=2.5 * k * np.cos(2 * a - 0.8) - 8 * sniff, eyes=0.5)
    pend = lambda x: np.stack([-0.05 * np.sin(a - 0.9), 0.012 * np.cos(2 * a), 0.05 * x * np.cos(a - 0.9)], -1) * k
    return home.finish(m, pend(1), pend(-1), face=(face, 12 - 26 * sniff, 6 * np.sin(a - 0.6) * k))


def stance():
    m = home(4.0)
    nose = pulse(m, 1.05, 0.16, 0.0, 0.16) + pulse(m, 1.42, 0.14, 0.25, 0.45)
    swaying(m, 2, 1.0, np.clip(nose, 0, 1), 16 * pulse(m, 1.0, 0.3, 0.6, 0.5))
    return dangling(close(home.planted(m)), 0.16)


def walk():
    """Long soft steps with bent knees, the back never straightening, the arms two pendulums that never quite agree with the legs."""
    n = 2
    m = home(2.0)
    a = around(m, n)
    m.move(0.045 * np.sin(a + 0.4), -0.030 * np.cos(2 * a + 0.2) - 0.02, 0.05).bend("Pelvis", turn=11 * np.cos(a), tilt=4 * np.sin(a + 0.4))
    m.torso(turn=-16 * np.cos(a - 0.35), tilt=-7 * np.sin(a), nod=3.5 * np.cos(2 * a - 0.9) + 3, eyes=0.7)
    swing = lambda x: np.stack([0 * a, 0.03 * np.abs(np.sin(a)), -0.19 * x * np.cos(a - 0.5)], -1)
    home.finish(m, swing(1), swing(-1), face=(5 * np.sin(a), 12 + 3 * np.cos(2 * a - 0.5), 4 * np.sin(a)))
    dangling(m, 0.09)
    f = {s: home.feet[s].copy() for s in "LR"}
    f["L"].z, f["R"].z, f["L"].x, f["R"].x, f["R"].yaw = f["L"].z * 0, f["R"].z * 0 - 0.04, f["L"].x * 0.75, f["R"].x * 0.7, f["R"].yaw * 0.5
    return close(gait(m, n, 1.56, {"L": (f["L"], 0.0), "R": (f["R"], 0.5)}, duty=0.62, lift=0.09, heel=30, toe=8))


def taunt():
    """He shakes himself like a wet dog, from the head down to the hands, and then he tells the whole county about it."""
    e = 2.6
    m = home(e)
    shake = swell(m, (0.20, 1), (0.80, 1), (1.12, 0))
    a = 2 * np.pi * 4.6 * m.t
    call = m.c([(0, 0), (1.02, 0), (1.40, 1), (2.08, 1), (2.48, 0), (e, 0)])
    m.move(0.03 * shake * np.sin(a), -0.07 * shake + 0.05 * call, 0.02 * call).bend("Pelvis", turn=7 * shake * np.sin(a + 0.8), nod=5 * shake)
    m.torso(turn=21 * shake * np.sin(a - 0.5), tilt=7 * shake * np.sin(a), nod=8 * shake - 27 * call, eyes=0.1)
    m.bend("Neck", turn=11 * shake * np.sin(a - 0.1)).bend("Head", turn=19 * shake * np.sin(a + 0.3), tilt=11 * shake * np.sin(a + 1.0))
    for s, x in (("L", 1), ("R", -1)):  # the arms fly out and round, half a beat late
        by_mouth = ((0.30 * x, -0.08, 0.34), (0.9 * x, -0.5, -0.1), (-0.9 * x, 0, -0.3))
        fly = np.stack([0.13 * x * shake + 0.05 * shake * np.sin(a - 1.6), 0.05 * shake, 0.17 * x * shake * np.sin(a - 1.4)], -1)
        home.table(m, s, [(0,), (1.05,), (1.40, *by_mouth), (2.08, *by_mouth), (e,)], carry=fly)
    hoot = call * (0.7 + 0.3 * np.cos(2 * np.pi * (m.t - 1.40) / 0.34))
    m.look(yaw=14 * np.sin(2 * np.pi * (m.t - 1.4) / 1.36) * call, pitch=12 - 40 * hoot, tilt=0, w=1 - 0.9 * shake)
    for s, x in (("L", 1), ("R", -1)):  # hands like a funnel round the mouth
        m.reach(s, m.on_head((0.17 * x, -0.17, 0.20)), w=bump(m, 1.06, 1.38, 2.10, 2.46), elbow=(0.9 * x, -0.45, -0.05), fingers=(-0.10 * x, 0.72, 0.62), palm=(-0.95 * x, 0.05, -0.25))
    home.planted(m)
    keys = [(0, "relaxed"), (1.1, "relaxed"), (1.4, "cup"), (2.05, "cup"), (e, "relaxed")]
    return m.hands(keys, keys)


def win():
    """Arms up, swaying as a tree does. Then he forgets what it was about, and scratches his head."""
    e = 4.6
    m = home(e)
    up = m.c([(0, 0), (0.75, 1), (2.45, 1), (3.05, 0.3), (e, 0.3)])
    a = 2 * np.pi * m.t / 1.15
    s = np.sin(a) * bump(m, 0.45, 0.85, 2.15, 2.65)
    think = m.c([(0, 0), (2.75, 0), (3.3, 1), (e, 1)])
    m.move(0.10 * s, 0.07 * up - 0.02 * np.abs(s), 0.02).bend("Pelvis", nod=-6 * up, tilt=6 * s).torso(nod=-34 * up, tilt=-19 * s + 6 * think, eyes=0.4)
    sway = np.stack([-0.20 * s, -0.04 * np.abs(s), 0 * s], -1)
    for side, x in (("L", 1), ("R", -1)):
        out = ((0.50 * x, -0.02, 0.24), (0.8 * x, -0.5, -0.4), (-0.6 * x, 0, 0.6))
        high = ((0.28 * x, 0.55, 0.06), (0.9 * x, 0, -0.2), (-0.6 * x, 0, 0.7))
        hang = ((0.26 * x, -0.50, 0.16), (0.8 * x, 0.0, -0.8), (-0.8 * x, 0.0, -0.5))
        rows = [(0,), (0.42, *out), (0.80, *high), (2.35, *high)]
        home.table(m, side, rows + ([(3.1, *hang), (e, *hang)] if side == "L" else [(e, *high)]), carry=sway)
    scratch = 0.045 * np.sin(2 * np.pi * m.t * 3.0) * bump(m, 3.2, 3.4, 4.15, 4.4)
    m.look(yaw=8 * s - 14 * think, pitch=12 - 30 * up * (1 - think) + 2 * think, tilt=8 * s + 15 * think, w=0.85)
    m.reach("R", m.on_head(m.c((-0.13, 0.41, -0.02)) + scratch[:, None] * [1, 0, 0.4]), w=m.c([(0, 0), (2.5, 0), (3.2, 1), (e, 1)]), elbow=(-1, 0.15, 0.25), fingers=(0.75, -0.45, -0.1), palm=(-0.45, -0.9, 0.0))
    home.planted(m)
    return m.hands([(0, "relaxed"), (0.6, "splay"), (2.4, "splay"), (3.1, "relaxed"), (e, "relaxed")], [(0, "relaxed"), (0.6, "splay"), (2.4, "splay"), (3.1, "half"), (e, "half")])


def holding(m, t, w):
    """He goes on scratching. It was something about a fight."""
    a = 2 * np.pi * t / 0.33
    m.bend("Head", tilt=-6 * w).reach("R", m.pos("R Hand") + w[:, None] * np.stack([0.025 * np.sin(a), 0.020 * np.cos(a), 0 * a], -1))


def sig():
    """TIMBER, the way in: two long arms that open wider than any door, and close round whoever is in the middle."""
    e, grab = 66 / 60, 26 / 60
    m = home(e)
    went = travels(m, 0.75, grab)
    low = swell(m, (0.18, 0.8), (grab, 1), (0.62, 0.9), (0.88, 0.2))
    shut = m.c([(0, 0), (grab - 0.11, 0), (grab + 0.02, 1), (0.66, 1), (0.90, 0), (e, 0)])
    m.move(0, -0.09 * low, 0.10 * low).torso(nod=4 * low, eyes=0.8)
    l, r = home.row("L"), home.row("R")
    for s, x, own in (("L", 1, l), ("R", -1, r)):
        world = [(0, m.pos(f"{s} Hand")[0]), (0.20, (0.78 * x, 1.18, 0.30)), (0.34, (0.66 * x, 1.12, 0.78)), (grab, (0.20 * x, 1.02 - 0.05 * x, 0.98)), (0.64, (0.12 * x, 1.00 - 0.05 * x, 0.80)), (0.84, (0.46 * x, 0.90, 0.52)), (e, m.pos(f"{s} Hand")[-1])]
        m.reach(s, m.c(world), elbow=m.c([(0, (0.8 * x, 0.1, -0.8)), (0.2, (0.8 * x, -0.4, -0.6)), (grab, (1.0 * x, -0.1, -0.2)), (0.64, (1.0 * x, -0.1, -0.1)), (e, (0.8 * x, 0.1, -0.8))]))
        m.reach(s, m.pos(f"{s} Hand"), w=bump(m, 0.05, 0.2, 0.75, 1.0), fingers=m.c([(0, (0, -0.5, 1)), (0.2, (0.5 * x, 0, 1)), (0.34, (0.0, 0, 1)), (grab, (-0.9 * x, 0, 0.5)), (e, (-0.9 * x, 0, 0.5))]), palm=m.c([(0, (-x, 0, 0)), (0.34, (-x, 0, 0)), (grab, (-0.4 * x, 0, -1)), (e, (-0.4 * x, 0, -1))]))
    m.look(yaw=0, pitch=8 - 4 * low, tilt=0)
    footwork(m, home, went, L=[(0.09, 0.29, 0.16, 0.84, 6, 0, 0.09), (0.80, 1.02, 0.18, 0.88, 10, 0, 0.05)], R=[(0.26, 0.46, -0.20, 0.52, -26, 10, 0.06), (0.62, 0.82, -0.21, 0.54, -34, 0, 0.05)])
    keys = [(0, "relaxed"), (0.18, "open"), (grab, "half"), (0.68, "half"), (e, "relaxed")]
    return m.hands(keys, keys).event(grab, "hit")
