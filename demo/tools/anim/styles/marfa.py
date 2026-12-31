"""Marfa: the lights out on the flats, in the shape of somebody. Hardly touches the ground, moves like a thing under water."""

from styles.kit import *

home = Stance(
    body("marfa"),
    hip=(0.0, 0.975, 0.0),
    pelvis=(-5, -20, 0),
    feet={
        "L": Foot(x=0.06, z=0.12, yaw=np.radians(2), pitch=24, knee=(0.05, 0, 1)),
        "R": Foot(x=-0.08, z=-0.10, yaw=np.radians(-22), pitch=36, knee=(-0.2, 0, 1)),
    },
    back=(4, 2, 0),
    left=((0.34, -0.22, 0.27), (0.6, -0.7, -0.5), (-0.4, -0.9, 0.1), (0.1, -0.25, 1)),
    right=((-0.30, -0.40, 0.16), (-0.7, -0.4, -0.7), (0.5, -0.8, 0.1), (-0.1, -0.6, 0.8)),
    face=(0, 4, 0),
    hands=("relaxed", "relaxed"),
)


def drifting(m, k=1.0, times=1):
    """One slow wave from the hips up through the back into the arms, each part later than the one below."""
    a = around(m, times)
    m.move(0.045 * k * np.sin(a), 0.028 * k * np.sin(a * 1 + 1.4) + 0.012, 0.030 * k * np.cos(a)).bend("Pelvis", tilt=5 * k * np.sin(a), nod=3 * k * np.sin(a + 0.8))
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
    """She does not walk so much as arrive. The feet barely brush the ground."""
    n = 2
    m = home(2.0)
    a = around(m, n)
    m.move(0.020 * np.sin(a), 0.012 * np.cos(2 * a) + 0.012, 0.0).bend("Pelvis", nod=8, turn=7 * np.cos(a)).torso(nod=4, turn=-9 * np.cos(a - 0.6), tilt=-3 * np.sin(a - 0.4), eyes=0.9)
    trail = lambda x: np.stack([0.02 * x * np.sin(a), -0.10 + 0.05 * np.sin(a - 1 + x), -0.34 - 0.10 * x * np.cos(a - 0.9)], -1)
    home.finish(m, trail(1) + [0, -0.12, 0], trail(-1) + [0, 0.0, 0.0], face=(0, 6, 3 * np.sin(a - 1)))
    for s in "LR":
        m.late([ARMS[s][1]], 0.06, wrap=True).late([ARMS[s][2]], 0.14, wrap=True)
    f = {s: home.feet[s].copy() for s in "LR"}
    f["R"].yaw, f["L"].z, f["R"].z = f["R"].yaw * 0.3, f["L"].z * 0, f["R"].z * 0
    f["L"].pitch, f["R"].pitch = f["L"].pitch * 0 + 14, f["R"].pitch * 0 + 14
    return close(gait(m, n, 1.80, {"L": (f["L"], 0.0), "R": (f["R"], 0.5)}, duty=0.54, lift=0.06, heel=34, toe=-10))


def taunt():
    """She turns away, slowly, as if there were nobody there, looks back over a shoulder, and one long finger says: come with me."""
    e = 2.8
    m = home(e)
    away = m.c([(0, 0), (0.80, 1), (2.05, 1), (e, 0)])
    curl = swell(m, (1.15, 0), (1.40, 1), (1.62, 0), (1.86, 1), (2.05, 0.2))
    m.move(0.02 * away, 0.02 * away, -0.03 * away).bend("Pelvis", turn=-52 * away, tilt=5 * away).torso(turn=-22 * away, tilt=-10 * away, nod=-7 * away, eyes=0.4)
    l, r = home.row("L"), home.row("R")
    arm(m, "R", [(0, *r), (0.9, (-0.26, -0.44, 0.02), (-0.7, -0.2, -0.8), (0.6, -0.6, 0.1)), (2.0, (-0.26, -0.44, 0.02), (-0.7, -0.2, -0.8), (0.6, -0.6, 0.1)), (e, *r)])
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
    """Both arms go up as if the air were water, she turns once round herself, and the light goes with her."""
    e = 4.6
    m = home(e)
    up = m.c([(0, 0), (1.5, 1), (2.6, 1), (3.9, 0.15), (e, 0.15)])
    yaw = m.c([(0, 0), (0.5, 8), (3.4, 352), (4.0, 360), (e, 360)])
    a = 2 * np.pi * m.t / 2.3
    m.move(0.02 * np.sin(a), 0.055 * up, 0).torso(nod=-14 * up, tilt=6 * np.sin(a), eyes=0.3)
    l, r = home.row("L"), home.row("R")
    arm(m, "L", [(0, *l), (0.7, (0.56, -0.02, 0.12), (0.5, -0.5, -0.7), (-0.2, -0.9, 0.3)), (1.5, (0.26, 0.56, 0.06), (0.9, 0, -0.3), (-0.6, 0, 0.7)), (2.6, (0.30, 0.55, 0.02), (0.9, 0, -0.3), (-0.6, 0, 0.7)), (3.5, (0.54, 0.0, 0.12), (0.5, -0.5, -0.7), (-0.2, -0.9, 0.3)), (e, *l)])
    arm(m, "R", [(0, *r), (0.9, (-0.56, -0.04, 0.12), (-0.5, -0.5, -0.7), (0.2, -0.9, 0.3)), (1.7, (-0.24, 0.56, 0.08), (-0.9, 0, -0.3), (0.6, 0, 0.7)), (2.7, (-0.28, 0.55, 0.04), (-0.9, 0, -0.3), (0.6, 0, 0.7)), (3.6, (-0.54, 0.0, 0.12), (-0.5, -0.5, -0.7), (0.2, -0.9, 0.3)), (e, *r)])
    m.look(yaw=0, pitch=4 - 30 * bump(m, 1.0, 1.6, 2.6, 3.4), tilt=6 * np.sin(a), w=0.8)
    for s in "LR":
        m.late([ARMS[s][1]], 0.10).late([ARMS[s][2]], 0.24)
    f = {s: home.feet[s].pick([0] * m.n) for s in "LR"}
    for s, p in (("L", 0.0), ("R", 0.5)):
        turning = bump(m, 0.4, 0.7, 3.5, 4.0)
        f[s].pitch = f[s].pitch + 16 * up
        f[s].lift = f[s].lift + 0.03 * turning * np.clip(np.sin(2 * np.pi * (m.t / 0.62 + p)), 0, 1)
        f[s].x, f[s].z = f[s].x * (1 - 0.3 * turning), f[s].z * (1 - 0.5 * turning)
    m.turn(yaw)
    m.set_feet(turned(f, yaw))
    return m.hands([(0, "relaxed"), (1.3, "open"), (2.8, "open"), (e, "relaxed")], [(0, "relaxed"), (1.5, "open"), (2.9, "open"), (e, "relaxed")])


def sig():
    """LIGHTS OUT: she folds up like paper in a fire and is gone. When she can be seen again she stands behind him, and both her
    hands are already there."""
    e, gone, back, hit = 86 / 60, 10 / 60, 44 / 60, 46 / 60
    m = home(e)
    fold = m.c([(0, 0), (0.05, 0.12), (gone, 1), (0.40, 1), (0.60, 0), (e, 0)])
    push = m.c([(0, 0), (0.60, 0), (0.68, 0.35), (hit, 1), (0.92, 0.95), (1.22, 0), (e, 0)])
    m.move(0, -0.20 * fold - 0.05 * push, -0.04 * fold + 0.16 * push).bend("Pelvis", nod=16 * fold + 14 * push, turn=20 * push + 40 * fold).torso(nod=52 * fold + 8 * push, turn=30 * fold, tilt=14 * fold, eyes=0.3)
    l, r = home.row("L"), home.row("R")
    arm(m, "L", [(0, *l), (gone, (-0.06, -0.16, 0.22), (0.6, -0.8, 0.1), (-0.2, -0.3, -0.9)), (0.45, (0.12, -0.12, 0.20), (0.6, -0.8, 0.1), (-0.2, -0.3, -0.9)), (0.64, (0.16, -0.08, 0.24), (0.8, -0.8, -0.2), (0, 0.2, 1), (0, 1, 0.3)), (hit, (0.14, 0.0, 0.56), (0.8, -0.7, 0), (0, 0.1, 1), (0, 1, 0.3)), (0.94, (0.15, 0.02, 0.55), (0.8, -0.7, 0), (0, 0.1, 1), (0, 1, 0.3)), (1.2, (0.34, -0.10, 0.34), (0.6, -0.7, -0.4), (-0.4, -0.7, 0.4)), (e, *l)][:4] + [(hit, (0.14, 0.0, 0.56), (0.8, -0.7, 0), (0, 0.1, 1)), (0.94, (0.15, 0.02, 0.55), (0.8, -0.7, 0), (0, 0.1, 1)), (1.2, (0.34, -0.10, 0.34), (0.6, -0.7, -0.4), (-0.4, -0.7, 0.4)), (e, *l)])
    arm(m, "R", [(0, *r), (gone, (0.08, -0.12, 0.22), (-0.6, -0.8, 0.1), (0.2, -0.3, -0.9)), (0.45, (-0.12, -0.12, 0.20), (-0.6, -0.8, 0.1), (0.2, -0.3, -0.9)), (0.64, (-0.16, -0.08, 0.24), (-0.8, -0.8, -0.2), (0, 0.2, 1)), (hit, (-0.14, 0.0, 0.56), (-0.8, -0.7, 0), (0, 0.1, 1)), (0.94, (-0.15, 0.02, 0.55), (-0.8, -0.7, 0), (0, 0.1, 1)), (1.2, (-0.34, -0.16, 0.30), (-0.6, -0.7, -0.4), (0.4, -0.7, 0.4)), (e, *r)])
    for s, x in (("L", 1), ("R", -1)):  # both palms, flat, at once
        land(m, s, (0.12 * x, 1.36, 0.66), hit, 0.10, 0.20, fingers=(-0.05 * x, 1, 0.15), palm=(0, 0.15, 1))
    m.look(yaw=0, pitch=4 + 46 * fold + 8 * push, tilt=0)
    home.planted(m, L=dict(z=m.c([(0, 0), (0.30, 0), (0.45, 0.16), (1.05, 0.16), (1.28, 0), (e, 0)]), lift=hop(m, 1.03, 1.30, 0.04), pitch=-10 * push), R=dict(pitch=12 * push))
    return soften(m, 0.6).event(hit, "hit").hands([(0, "relaxed"), (0.15, "half"), (0.6, "open"), (1.0, "open"), (e, "relaxed")], [(0, "relaxed"), (0.15, "half"), (0.6, "open"), (1.0, "open"), (e, "relaxed")])
