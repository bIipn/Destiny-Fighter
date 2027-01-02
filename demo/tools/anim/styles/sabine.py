"""Sabine Jack: an old river alligator who learned to stand. The hips swing, the tail answers, the snout goes slowly from side to side."""

from styles import beast
from styles.kit import *

home = Stance(
    body("sabine"),
    hip=(0.0, 0.90, 0.01),
    pelvis=(2, -14, 0),
    feet={
        "L": Foot(x=0.23, z=0.17, yaw=np.radians(18), knee=(0.45, 0, 1)),
        "R": Foot(x=-0.26, z=-0.17, yaw=np.radians(-40), knee=(-0.6, 0, 0.9)),
    },
    back=(10, 2, 0),
    left=((0.39, -0.32, 0.20), (0.9, 0.1, -0.5), (-0.6, -0.7, -0.3), (-0.25, -0.35, 1)),
    right=((-0.38, -0.40, 0.14), (-0.9, 0.1, -0.5), (0.6, -0.7, -0.3), (0.25, -0.45, 1)),
    face=(0, 0, 0),
    hands=("cup", "cup"),
)
way = beast.Way(
    home,
    guard=beast.behind(  # both forearms up along the jaws
        home,
        left=((0.23, -0.04, 0.32), (0.5, -1.0, 0.0), (-0.8, 0.0, -0.6)),
        right=((-0.20, -0.08, 0.35), (-0.5, -1.0, 0.0), (0.8, 0.0, -0.6)),
        hip=(0.0, 0.87, 0.0),
        back=(18, 2, 0),
        face=(0, 8, 0),
        fingers=("fist", "fist"),
    ),
    rise=0.7,
    follow=0.7,
    aside=32,
    heavy=True,
    load=0.9,
    far=(1.05, 0.98, 0.84, 0.84, 0.70, 0.81, 0.86),
)


def swinging(m, times, k=1.0, sweep=26.0):
    """From the hips: they lead, the chest goes the other way, the snout looks at all of it."""
    a = around(m, times)
    m.move(0.055 * k * np.sin(a), -0.018 * k * np.cos(2 * a) - 0.005, 0.02 * k * np.cos(a)).bend("Pelvis", tilt=8 * k * np.sin(a), turn=11 * k * np.cos(a - 0.3))
    m.torso(tilt=-10 * k * np.sin(a - 0.35), turn=-10 * k * np.cos(a - 0.7), nod=1.5 * np.cos(2 * a), eyes=0.6)
    claw = lambda x: np.stack([-0.02 * np.sin(a - 0.8), 0.030 * x * np.sin(a - 0.6), 0.030 * x * np.cos(a - 0.6)], -1) * k
    return home.finish(m, claw(1), claw(-1), face=(sweep * np.sin(a - 1.0), 3 * np.cos(2 * a), 4 * np.cos(a)))


def stance():
    m = swinging(home(4.8), 2, 0.9, 20)
    return close(dangling(home.planted(m), 0.08).hands("cup", "cup"))


def walk():
    n = 2
    m = home(1.8)
    a = around(m, n)
    m.move(0.055 * np.sin(a + 0.4), -0.024 * np.cos(2 * a + 0.2) - 0.02, 0.03).bend("Pelvis", turn=16 * np.cos(a), tilt=8 * np.sin(a + 0.4))
    m.torso(turn=-24 * np.cos(a - 0.25), tilt=-11 * np.sin(a), nod=2 * np.cos(2 * a) + 3, eyes=0.7)
    paddle = lambda x: np.stack([0 * a, 0.03 * np.cos(2 * a - 0.8), -0.07 * x * np.cos(a - 0.5)], -1)
    home.finish(m, paddle(1), paddle(-1), face=(9 * np.sin(a - 0.5), 1, 3 * np.sin(a)))
    dangling(m, 0.06)
    f = {s: home.feet[s].copy() for s in "LR"}
    f["L"].z, f["R"].z, f["R"].yaw = f["L"].z * 0, f["R"].z * 0 - 0.03, f["R"].yaw * 0.6
    return close(gait(m, n, 1.53, {"L": (f["L"], 0.0), "R": (f["R"], 0.5)}, duty=0.63, lift=0.07, heel=22, toe=8).hands("cup", "cup"))


def taunt():
    """The snout goes up, the whole chest shakes with something too low to hear, and then the jaws shut a hand's width from your nose."""
    e = 2.6
    m = home(e)
    up = m.c([(0, 0), (0.45, 1), (1.45, 1), (1.62, 0), (e, 0)])
    snap = swell(m, (1.48, 0), (1.66, 1), (1.80, 0.8), (2.15, 0))
    m.move(0, 0.02 * up - 0.05 * snap, -0.06 * up + 0.17 * snap).bend("Pelvis", nod=-8 * up + 12 * snap).torso(nod=-22 * up + 24 * snap, eyes=0.4)
    m = shiver(m, bump(m, 0.45, 0.65, 1.25, 1.50), 12.0, 1.6, 1.4, 0.6)
    home.table(m, "L", [(0,), (0.45, (0.42, -0.30, 0.02), (0.6, -0.2, -0.9), (-0.4, -0.2, 0.8)), (1.45, (0.44, -0.28, 0.00), (0.6, -0.2, -0.9), (-0.4, -0.2, 0.8)), (1.68, (0.36, -0.30, -0.04), (0.6, 0.2, -0.9), (-0.6, -0.4, 0.2)), (e,)])
    home.table(m, "R", [(0,), (0.45, (-0.42, -0.32, 0.02), (-0.6, -0.2, -0.9), (0.4, -0.2, 0.8)), (1.45, (-0.44, -0.30, 0.00), (-0.6, -0.2, -0.9), (0.4, -0.2, 0.8)), (1.68, (-0.36, -0.32, -0.04), (-0.6, 0.2, -0.9), (0.6, -0.4, 0.2)), (e,)])
    m.look(yaw=0, pitch=-38 * up + 8 * snap, tilt=0)
    home.planted(m, R=dict(pitch=22 * snap))
    keys = [(0, "cup"), (0.4, "splay"), (1.5, "splay"), (1.7, "claw"), (e, "cup")]
    return m.hands(keys, keys)


def win():
    """Hands on the hips and belly first. He has all night, and the tail knows the song."""
    e = 4.4
    m = home(e)
    on = m.c([(0, 0), (0.6, 1), (e, 1)])
    a = 2 * np.pi * np.clip(m.t - 0.5, 0, 3.2) / 0.8
    k = bump(m, 0.45, 0.8, 3.3, 3.75)
    slow = np.sin(a / 2) * k
    m.move(0.075 * slow, 0.04 * on - 0.025 * np.abs(np.cos(a / 2)) * k, 0).bend("Pelvis", tilt=12 * slow, turn=12 * np.cos(a / 2) * k + 14 * on).torso(tilt=-15 * np.sin(a / 2 - 0.35) * k, turn=-12 * np.cos(a / 2 - 0.5) * k, nod=-12 * on, eyes=0.5)
    P, Q = m.world()
    for s, x in (("L", 1), ("R", -1)):
        waist = P[:, B["Pelvis"]] + sum(m._face(Q, B["Pelvis"], a_) * v for a_, v in zip(np.eye(3), (0.29 * x, 0.23, 0.05)))
        m.reach(s, waist, w=on, elbow=(x, 0.1, -0.45), fingers=(-0.35 * x, -0.55, 0.75), palm=(-0.9 * x, -0.2, -0.4))
    m.look(yaw=20 * np.sin(a / 4) * k, pitch=-8 * on - 14 * bump(m, 3.3, 3.7, 4.3, 4.6), tilt=6 * slow, w=0.85)
    home.planted(m, L=dict(pitch=12 * np.clip(-slow, 0, 1)), R=dict(pitch=14 * np.clip(slow, 0, 1)))
    m.touching = True  # the hands lie on the hips
    return m.hands([(0, "cup"), (0.5, "half"), (e, "half")], [(0, "cup"), (0.5, "half"), (e, "half")])


def holding(m, t, w):
    """The song is not over yet, says the tail."""
    a = 2 * np.pi * t / 1.3
    m.move(0.045 * w * np.sin(a)).bend("Pelvis", tilt=7 * w * np.sin(a), turn=9 * w * np.cos(a - 0.3)).torso(tilt=-8 * w * np.sin(a - 0.35), turn=-8 * w * np.cos(a - 0.7), eyes=0.7)


def sig():
    """TAIL SWEEP: once all the way round. The tail comes last, and lowest, and it does not care about his boots."""
    e, hit = 84 / 60, 38 / 60
    t = hit - 0.04  # the hips are there first: the tail, which the game swings, lags two or three pictures behind them
    m = home(e)
    yaw = m.c([(0, 0), (0.15, 24), (0.26, -10), (t, -180), (0.82, -318), (0.98, -360), (e, -360)])
    spin = swell(m, (0.16, 0.2), (0.41, 1), (0.76, 1), (1.01, 0.1))
    m.move(0, -0.13 * spin, 0).bend("Pelvis", nod=10 * spin, tilt=-8 * spin)
    m.torso(nod=22 * spin, tilt=4 * spin, turn=m.c([(0, 0), (0.15, 14), (0.38, -26), (t, -20), (0.86, 10), (1.06, 0), (e, 0)]), eyes=0.5)
    away, side = (0.5, 0, -0.9), (0.9, -0.3, -0.5)
    home.table(m, "L", [(0,), (0.15, (0.20, -0.16, 0.30), side, (-0.6, -0.5, -0.5)), (0.46, (0.54, -0.14, 0.12), away, (-0.2, -0.9, 0.2)),
                        (0.81, (0.52, -0.16, 0.14), away, (-0.2, -0.9, 0.2)), (1.08, (0.34, -0.24, 0.24), (0.9, -0.3, -0.7), (-0.5, -0.8, -0.2)), (e,)])
    home.table(m, "R", [(0,), (0.15, (-0.46, -0.16, 0.10), (-0.6, 0, -0.9), (0.4, -0.8, 0.2)), (0.46, (-0.40, -0.10, 0.34), (-0.9, 0, -0.5), (0.4, -0.8, -0.2)),
                        (0.81, (-0.46, -0.16, 0.20), (-0.7, 0, -0.8), (0.3, -0.9, 0.0)), (1.08, (-0.32, -0.28, 0.24), (-0.9, -0.3, -0.7), (0.5, -0.8, -0.2)), (e,)])
    m.look(yaw=m.c([(0, 0), (0.15, 6), (0.36, -30), (t, -46), (0.76, -30), (0.94, 0), (e, 0)]), pitch=8 * spin, tilt=0)
    m.turn(yaw)
    went = travels(m, 0.25, hit)
    L = dict(
        x=[(0, 0.23), (0.05, 0.23), (0.20, 0.02), (0.66, 0.02), (0.92, 0.23), (e, 0.23)],
        z=[(0, 0.17), (0.05, 0.17), (0.20, 0.30), (0.66, 0.30), (0.92, 0.42), (e, 0.42)],
        lift=[(0, 0), (0.05, 0), (0.12, 0.05), (0.20, 0), (0.66, 0), (0.80, 0.09), (0.92, 0), (e, 0)],
        yaw=[(0, 18), (0.05, 18), (0.20, -58), (0.32, -80), (t, -205), (0.68, -238), (0.92, -342), (e, -342)],
        pitch=[(0, 0), (0.20, 0), (0.30, 16), (0.66, 16), (0.92, 0), (e, 0)],
    )
    R = dict(
        x=[(0, -0.26), (0.20, -0.26), (0.46, 0.22), (0.76, 0.22), (0.96, -0.16), (1.04, -0.26), (e, -0.26)],
        z=[(0, -0.17), (0.20, -0.17), (0.33, -0.02), (0.46, 0.14), (0.76, 0.14), (0.92, 0.02), (1.04, 0.08), (e, 0.08)],
        lift=[(0, 0), (0.20, 0), (0.33, 0.07), (0.46, 0), (0.78, 0), (0.91, 0.06), (1.04, 0), (e, 0)],
        yaw=[(0, -40), (0.20, -58), (0.46, -190), (t, -214), (0.78, -300), (1.04, -400), (e, -400)],
        pitch=[(0, 0), (0.18, 24), (0.46, 6), (0.76, 22), (1.04, 0), (e, 0)],
    )
    f = {"L": told(m, home.k, **L), "R": told(m, home.k, **R)}
    for s in f:
        f[s].z = f[s].z - went
    m.set_feet(f)
    paws = [(0, "cup"), (0.26, "splay"), (0.96, "splay"), (e, "cup")]
    return soften(m, 0.8).event(hit, "hit").hands(paws, paws)
