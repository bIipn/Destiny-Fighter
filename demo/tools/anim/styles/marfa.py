"""Marfa: the lights out on the flats, in the shape of somebody. Hardly touches the ground, moves like a thing under water."""

from styles import beast
from styles.kit import *

home = Stance(
    body("marfa"),
    hip=(0.0, 1.045, 0.0),
    pelvis=(-5, -20, 0),
    feet={
        "L": Foot(x=0.06, z=0.12, yaw=np.radians(2), pitch=34, knee=(0.05, 0, 1)),
        "R": Foot(x=-0.08, z=-0.10, yaw=np.radians(-22), pitch=46, knee=(-0.2, 0, 1)),
    },
    back=(4, 2, 0),
    left=((0.34, -0.22, 0.27), (0.6, -0.7, -0.5), (-0.4, -0.9, 0.1), (0.1, -0.25, 1)),
    right=((-0.30, -0.40, 0.16), (-0.7, -0.4, -0.7), (0.5, -0.8, 0.1), (-0.1, -0.6, 0.8)),
    face=(0, 4, 0),
    hands=("relaxed", "relaxed"),
)
way = beast.Way(
    home,
    guard=beast.behind(  # two long arms crossed, and the light behind them
        home,
        left=((-0.02, 0.05, 0.28), (0.8, -0.9, 0.0), (-0.3, 0.0, -1.0)),
        right=((0.03, -0.10, 0.25), (-0.9, -0.7, 0.0), (0.3, 0.0, -1.0)),
        pelvis=(-2, -34, 0),
        back=(12, 8, 0),
        face=(0, 8, 0),
        fingers=("open", "open"),
    ),
    rise=0.55,
    follow=0.65,
    lag=0.04,
    slow=5.0,
    hand="open",
    load=1.0,
    far=(0.90, 0.83, 0.71, 0.79, 0.70, 0.68, 0.78),
)


def drifting(m, k=1.0, times=1):
    """One slow wave from the hips up through the back into the arms, each part later than the one below."""
    a = around(m, times)
    m.move(0.045 * k * np.sin(a), 0.028 * k * np.sin(a + 1.4) + 0.012, 0.030 * k * np.cos(a)).bend("Pelvis", tilt=5 * k * np.sin(a), nod=3 * k * np.sin(a + 0.8))
    for bone, late, size in (("Spine", 0.5, 5), ("Spine1", 1.0, 6), ("Spine2", 1.5, 6), ("Neck", 2.0, 6), ("Head", 2.4, 6)):
        m.bend(bone, tilt=-size * k * np.sin(a - late), nod=0.55 * size * k * np.cos(a - late))
    arm_ = lambda x, p: np.stack([0.07 * np.sin(a - 2.2 + p) * x, 0.13 * np.sin(a - 2.6 + p), 0.08 * np.cos(a - 2.4 + p)], -1) * k
    home.finish(m, arm_(1, 0.0), arm_(-1, 2.2), face=(8 * k * np.sin(a - 2.8), 4, -7 * k * np.sin(a - 2.2)))
    for s in "LR":
        m.late([ARMS[s][1]], 0.12 * m.seconds / 4.8, wrap=True).late([ARMS[s][2]], 0.34 * m.seconds / 4.8, wrap=True)
    return m


def stance():
    m = drifting(home(4.8), 1.0)
    float_ = 0.028 * np.sin(around(m, 1) + 1.4)
    return close(home.planted(m, L=dict(pitch=300 * float_ + 4, lift=0.012 + 0.4 * np.clip(float_, 0, 1)), R=dict(pitch=260 * float_ + 4, lift=0.010 + 0.3 * np.clip(float_, 0, 1))))


def walk():
    """She does not walk, she arrives: leaning into it, arms and legs trailing like a swimmer's, the toes brushing the ground."""
    trailing = home.like(
        rows={
            "L": ((0.34, -0.57, -0.16), (0.5, -0.3, -1), (-0.3, -0.4, -1)),
            "R": ((-0.34, -0.56, -0.21), (-0.5, -0.3, -1), (0.3, -0.4, -1)),
        }
    )
    m = home(2.4)
    a = around(m, 1)
    m.move(0.025 * np.sin(a), 0.030 * np.cos(a) + 0.045, 0.0).bend("Bip01", nod=20 + 2 * np.sin(a + 1), tilt=3 * np.sin(a))
    m.bend("Pelvis", turn=6 * np.cos(a)).torso(nod=3, turn=-7 * np.cos(a - 0.6), tilt=-4 * np.sin(a - 0.6), eyes=0.9)
    trail = lambda x, p: np.stack([x * (0.02 + 0.04 * np.sin(a - 1 + p)), 0.02 + 0.03 * np.sin(a - 0.6 + p), 0.09 * np.cos(a - 0.9 + p)], -1)
    trailing.finish(m, trail(1, 0.0), trail(-1, 2.4), face=(0, 6, 4 * np.sin(a - 1)))
    for s in "LR":
        m.late([ARMS[s][1]], 0.08, wrap=True).late([ARMS[s][2]], 0.20, wrap=True)
    f = {}
    for s, p in (("L", 0.0), ("R", np.pi)):  # one slow beat of the legs after the other, nearly straight
        hip, back = m.pos(f"{s} Thigh"), np.radians(21 + 8 * np.sin(2 * a + p))
        long = 0.861 - 0.022 * (0.5 + 0.5 * np.cos(2 * a + p))
        f[s] = home.feet[s].pick([0] * m.n)
        f[s].x, f[s].yaw, f[s].pitch = hip[:, 0], f[s].yaw * 0.4, f[s].pitch * 0 + 64
        f[s].z = hip[:, 2] - long * np.sin(back) - 0.03
        f[s].lift = np.maximum(hip[:, 1] - long * np.cos(back) - 0.20, 0.0)
    return close(m.set_feet(f))


def taunt():
    """She turns away, slowly, as if there were nobody there, looks back over a shoulder, and one long finger says: come with me."""
    e = 2.8
    m = home(e)
    away = m.c([(0, 0), (0.80, 1), (2.05, 1), (e, 0)])
    curl = swell(m, (1.15, 0), (1.40, 1), (1.62, 0), (1.86, 1), (2.05, 0.2))
    m.move(0.02 * away, 0.02 * away, -0.03 * away).bend("Pelvis", turn=-52 * away, tilt=5 * away).torso(turn=-22 * away, tilt=-10 * away, nod=-7 * away, eyes=0.4)
    home.table(m, "R", [(0,), (0.9, (-0.36, -0.50, -0.20), (-0.5, -0.4, -1), (0.4, -0.4, -1)), (2.0, (-0.42, -0.46, -0.20), (-0.5, -0.4, -1), (0.4, -0.4, -1)), (e,)])
    P = m.pos("L Hand")
    goal = m.c([(0, P[0]), (0.55, (0.34, 1.10, 0.50)), (1.10, (0.14, 1.42, 0.66)), (2.0, (0.14, 1.42, 0.66)), (e, P[-1])])
    goal = goal + np.stack([0 * curl, 0.03 * curl, -0.10 * curl], -1)
    m.reach("L", goal, w=bump(m, 0.15, 0.7, 2.05, 2.7), elbow=(0.5, -1, 0.0))
    m.reach("L", m.pos("L Hand"), w=bump(m, 0.5, 1.0, 2.0, 2.5), fingers=np.stack([-0.1 + 0 * curl, 0.35 + 0.9 * curl, 1 - 1.0 * curl], -1), palm=np.stack([0 * curl - 0.1, 0.9 - 0.5 * curl, -0.4 - 0.5 * curl], -1))
    m.look(yaw=0, pitch=4, tilt=14 * away, w=m.c([(0, 1), (0.45, 0.2), (0.95, 1), (e, 1)]))
    home.planted(m, L=dict(yaw=-34 * away, pitch=8 * away), R=dict(yaw=-44 * away, pitch=6 * away))
    late = lambda s: m.late([ARMS[s][2]], 0.10)
    late("R")
    return m.hands([(0, "relaxed"), (0.9, "point"), (1.15, "point"), (1.40, "half"), (1.62, "point"), (1.86, "half"), (2.05, "point"), (e, "relaxed")], "relaxed")


def win():
    """She lets herself be lifted, turns once with both arms out, like something that drifts in deep water, and then comes down
    toward whoever is watching, bent low, her head to one side, and stays like that."""
    e = 4.8
    m = home(e)
    up = m.c([(0, 0), (1.3, 1), (2.3, 1), (3.3, 0.45), (e, 0.45)])
    bow = m.c([(0, 0), (2.4, 0), (3.5, 1), (e, 1)])
    yaw = m.c([(0, 0), (0.35, 5), (2.8, 354), (3.3, 360), (e, 360)])
    a = 2 * np.pi * m.t / 2.4
    calm = 1 - 0.6 * bow
    m.move(0.02 * np.sin(a) * calm, 0.15 * up + 0.02 * np.sin(a + 1), 0.06 * bow).bend("Bip01", nod=-7 * up + 16 * bow, tilt=5 * np.sin(a) * calm)
    m.torso(nod=-12 * up * (1 - bow) + 15 * bow, tilt=6 * np.sin(a - 0.7) * calm, turn=10 * bow, eyes=0.3)
    mirrored = lambda v: (-v[0], v[1], v[2])
    out, back = (0.4, -0.6, -0.8), (0.5, -0.2, -1)
    home.table(m, "L", [(0,), (0.8, (0.56, -0.16, 0.10), out, (-0.2, -0.9, 0.3)), (1.6, (0.56, 0.20, 0.02), out, (0.0, -0.6, 0.8)), (2.6, (0.60, 0.04, 0.02), out, (0.0, -0.8, 0.6)),
                        (3.7, (0.42, -0.36, -0.16), back, (0.2, -0.3, -1)), (e, (0.45, -0.32, -0.20), back, (0.2, -0.3, -1))])
    home.table(m, "R", [(0,), (1.0, (-0.56, -0.20, 0.08), mirrored(out), (0.2, -0.9, 0.3)), (1.9, (-0.48, 0.34, 0.04), mirrored(out), (0.0, -0.6, 0.8)), (2.8, (-0.58, 0.14, 0.02), mirrored(out), (0.0, -0.8, 0.6)),
                        (3.9, (-0.46, -0.28, -0.14), mirrored(back), (-0.2, -0.3, -1)), (e, (-0.49, -0.22, -0.18), mirrored(back), (-0.2, -0.3, -1))])
    m.look(yaw=0, pitch=4 - 18 * up * (1 - bow), tilt=26 * bow, w=0.9)
    for s in "LR":
        m.late([ARMS[s][1]], 0.10).late([ARMS[s][2]], 0.24)
    f = {s: home.feet[s].pick([0] * m.n) for s in "LR"}
    for s, x in (("L", 1), ("R", -1)):
        f[s].pitch = f[s].pitch + 20 * up
        f[s].lift = f[s].lift + 0.13 * up + 0.02 * np.sin(a + x)
        f[s].x, f[s].z = f[s].x * (1 - 0.3 * up), f[s].z * (1 - 0.4 * up) - 0.14 * bow
    m.turn(yaw)
    m.set_feet(turned(f, yaw))
    return m.hands([(0, "relaxed"), (1.0, "open"), (2.8, "open"), (3.7, "splay"), (e, "splay")], [(0, "relaxed"), (1.2, "open"), (3.0, "open"), (3.9, "splay"), (e, "splay")])


def holding(m, t, w):
    """She hangs there like something in slow water."""
    a = 2 * np.pi * t / 2.6
    m.move(0.03 * w * np.sin(a), 0.035 * w * np.sin(a + 1.4)).bend("Pelvis", tilt=4 * w * np.sin(a))
    for bone, late in (("Spine", 0.5), ("Spine1", 1.0), ("Spine2", 1.5), ("Neck", 2.0)):
        m.bend(bone, tilt=6 * w * np.sin(a - late))


def sig():
    """LIGHTS OUT: she folds up like paper in a fire and is gone. When she can be seen again she stands behind him, and both her
    hands are already there."""
    e, gone, back, hit = 86 / 60, 10 / 60, 44 / 60, 46 / 60
    m = home(e)
    fold = m.c([(0, 0), (0.05, 0.12), (gone, 1), (0.40, 1), (0.60, 0), (e, 0)])
    push = m.c([(0, 0), (0.60, 0), (0.68, 0.35), (hit, 1), (0.92, 0.95), (1.22, 0), (e, 0)])
    m.move(0, -0.20 * fold - 0.05 * push, -0.04 * fold + 0.16 * push).bend("Pelvis", nod=16 * fold + 14 * push, turn=20 * push + 40 * fold).torso(nod=52 * fold + 8 * push, turn=30 * fold, tilt=14 * fold, eyes=0.3)
    shut = lambda x, y, cross: [(gone, (-cross * x, y, 0.22), (0.6 * x, -0.8, 0.1), (-0.2 * x, -0.3, -0.9)), (0.45, (0.12 * x, -0.12, 0.20), (0.6 * x, -0.8, 0.1), (-0.2 * x, -0.3, -0.9))]
    palms = lambda x: [(0.64, (0.16 * x, -0.08, 0.24), (0.8 * x, -0.8, -0.2), (0, 0.2, 1)), (hit, (0.14 * x, 0.0, 0.56), (0.8 * x, -0.7, 0), (0, 0.1, 1)), (0.94, (0.15 * x, 0.02, 0.55), (0.8 * x, -0.7, 0), (0, 0.1, 1)),
                       (1.2, (0.34 * x, -0.12, 0.32), (0.6 * x, -0.7, -0.4), (-0.4 * x, -0.7, 0.4))]
    home.table(m, "L", [(0,), *shut(1, -0.16, 0.06), *palms(1), (e,)])
    home.table(m, "R", [(0,), *shut(-1, -0.12, 0.08), *palms(-1), (e,)])
    for s, x in (("L", 1), ("R", -1)):  # both palms, flat, at once
        land(m, s, (0.12 * x, 1.36, 0.66), hit, 0.10, 0.20, fingers=(-0.05 * x, 1, 0.15), palm=(0, 0.15, 1))
    m.look(yaw=0, pitch=4 + 46 * fold + 8 * push, tilt=0)
    home.planted(m, L=dict(z=m.c([(0, 0), (0.30, 0), (0.45, 0.16), (1.05, 0.16), (1.28, 0), (e, 0)]), lift=hop(m, 1.03, 1.30, 0.04), pitch=-10 * push), R=dict(pitch=12 * push))
    return soften(m, 0.6).event(hit, "hit").hands([(0, "relaxed"), (0.15, "half"), (0.6, "open"), (1.0, "open"), (e, "relaxed")], [(0, "relaxed"), (0.15, "half"), (0.6, "open"), (1.0, "open"), (e, "relaxed")])
