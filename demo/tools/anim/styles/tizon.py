"""Tizon: a leaning heap of burnt wood and slag. Slow, knuckles near the ground, breathing like a bellows, never quite out."""

from styles import beast
from styles.kit import *

home = Stance(
    body("tizon"),
    hip=(-0.02, 0.90, -0.10),
    pelvis=(14, -16, 3),
    feet={
        "L": Foot(x=0.27, z=0.20, yaw=np.radians(14), knee=(0.45, 0, 1)),
        "R": Foot(x=-0.30, z=-0.20, yaw=np.radians(-38), knee=(-0.65, 0, 0.9)),
    },
    back=(21, 7, 8),
    shoulders={"L": (0, 16, 0), "R": (0, -10, 0)},
    left=((0.40, -0.25, 0.30), (0.9, -0.2, -0.5), (-0.6, -0.33, -0.62), (-0.1, -0.73, 0.65)),
    right=((-0.36, -0.30, 0.32), (-0.9, -0.2, -0.5), (0.6, -0.33, -0.62), (0.1, -0.73, 0.65)),
    face=(0, -6, 6),
    hands=("half", "half"),
)
way = beast.Way(
    home,
    guard=beast.behind(
        home,
        left=((0.19, -0.22, 0.32), (0.7, -1.0, 0.0), (-0.7, 0.0, -0.7)),
        right=((-0.16, -0.25, 0.35), (-0.7, -1.0, 0.0), (0.7, 0.0, -0.7)),
        hip=(-0.02, 0.86, -0.10),
        pelvis=(10, -16, 3),
        back=(23, 7, 6),
        face=(0, 2, 0),
        fingers=("fist", "fist"),
    ),
    rise=0.55,
    kick=0.6,
    knock=0.15,
    follow=0.7,
    aside=28,
    heavy=True,
    load=0.9,
    far=(1.12, 1.04, 0.89, 0.86, 0.72, 0.86, 0.89),
)


def bellows(m, breaths, sway=1.0, k=1.0):
    """The whole heap lifts and settles, rolls onto the other leg, and the arms drag after it."""
    a = around(m, breaths)
    fill = 0.5 - 0.5 * np.cos(a)
    m.move(sway * waves(m, (0.050, 1, 0.0)), 0.018 * k * fill - 0.012 * sway * np.cos(around(m, 2)), waves(m, (0.02, 1, 0.3)) * sway)
    m.torso(nod=-7.0 * k * fill + 3, tilt=sway * waves(m, (5.0, 1, 0.55)), turn=sway * waves(m, (5.0, 1, 0.25)), eyes=0.35)
    for s, x in (("L", 1), ("R", -1)):
        m.bend(f"{s} Clavicle", tilt=7.0 * x * k * fill)
    drag = lambda p, x: np.stack([waves(m, (0.03, 1, p)) * x, waves(m, (0.03, 1, p + 0.3)) - 0.02 * fill, waves(m, (0.06, 1, p + 0.5))], -1)
    return home.finish(m, sway * drag(0.1, 1), sway * drag(0.6, -1), face=(waves(m, (9, 1, 0.4)), 1 - 6 * fill, 6 + waves(m, (4, 1, 0.1))))


def stance():
    m = bellows(home(4.8), 2)
    m = shiver(m, 0.8 * pulse(m, 3.35, 0.10, 0.12, 0.35), 10.0, 1.6, 1.4, 1.0)  # an ember shifts somewhere inside
    return dangling(close(home.planted(m)), 0.14)


def walk():
    """He falls forward onto one leg after the other. The knuckles swing just over the gravel."""
    n = 2
    m = home(2.0)
    a = around(m, n)
    m.move(0.065 * np.sin(a + 0.5), -0.028 * np.cos(2 * a + 0.3) - 0.01, 0.10).bend("Pelvis", turn=12 * np.cos(a), tilt=7 * np.sin(a + 0.5))
    m.torso(turn=-19 * np.cos(a - 0.3), tilt=-8 * np.sin(a + 0.1), nod=4 * np.cos(2 * a - 0.7) - 4, eyes=0.7)
    swing = lambda x: np.stack([0.03 * x + 0 * a, 0.03 * np.cos(2 * a - 0.8) + 0.02, -0.16 * x * np.cos(a - 0.4)], -1)
    home.finish(m, swing(1), swing(-1), face=(6 * np.sin(a), -2 + 3 * np.cos(2 * a), 6))
    dangling(m, 0.07)
    f = {s: home.feet[s].copy() for s in "LR"}
    f["L"].z[:], f["R"].z[:] = -0.02, -0.06
    f["R"].yaw = f["R"].yaw * 0.55
    return close(gait(m, n, 1.50, {"L": (f["L"], 0.0), "R": (f["R"], 0.5)}, duty=0.64, lift=0.07, heel=22, toe=6))


def taunt():
    """He comes up to his whole height, opens like a stove door, and brings one fist down on the ground."""
    e, down = 2.6, 1.40
    m = home(e)
    up = m.c([(0, 0), (0.72, 1), (1.02, 1), (down, 0.0), (e, 0)])
    slam = swell(m, (1.06, 0), (down, 1), (1.70, 0.85), (2.2, 0.1))
    shock = swell(m, (down - 0.02, 0), (down + 0.04, 1), (down + 0.28, 0))
    m.move(0.0, 0.14 * up - 0.18 * slam, 0.03 * up + 0.08 * slam).bend("Pelvis", nod=-14 * up + 20 * slam).torso(nod=-30 * up + 33 * slam, tilt=-10 * up + 6 * slam, turn=16 * up - 14 * slam, eyes=0.5)
    for s, x in (("L", 1), ("R", -1)):
        m.bend(f"{s} Clavicle", tilt=10 * x * up)
    home.table(m, "L", [(0,), (0.70, (0.62, -0.05, 0.06), (0.4, -0.8, -0.5), (-0.1, 0.5, 0.9)), (1.04, (0.64, 0.0, 0.02), (0.4, -0.8, -0.5), (-0.1, 0.5, 0.9)), (1.44, (0.46, -0.28, 0.24), (0.9, 0.1, -0.7), (-0.5, -0.2, -0.8)), (e,)])
    home.table(m, "R", [(0,), (0.62, (-0.56, 0.16, 0.10), (-0.8, -0.3, -0.5), (0.9, -0.38, 0.14)), (0.98, (-0.36, 0.52, -0.02), (-0.9, 0.2, -0.3), (0.75, -0.27, 0.60)), (1.20, (-0.27, 0.36, 0.34), (-0.9, 0.2, 0.2), (0.60, -0.78, 0.0)),
                 (down, (-0.15, -0.40, 0.52), (-0.9, 0.1, -0.2), (0.3, -0.3, -0.9)), (1.70, (-0.15, -0.40, 0.50), (-0.9, 0.1, -0.2), (0.3, -0.3, -0.9)), (2.12, (-0.22, -0.34, 0.46), (-0.9, 0.0, -0.6), (0.5, -0.2, -0.8)), (e,)])
    P = m.pos("R Hand")
    m.reach("R", np.stack([P[:, 0], np.maximum(P[:, 1], 0.19), P[:, 2]], -1), w=bump(m, 1.10, 1.30, 1.75, 2.05), fingers=(0.1, -0.8, 0.55), palm=(0.4, -0.3, -0.85))
    m.look(yaw=0, pitch=-2 - 10 * up + 6 * slam, tilt=6 * (1 - up), w=0.9)
    home.planted(m)
    m = shiver(m, shock, 12.0, 1.8, 1.4, 1.0)
    return m.hands([(0, "half"), (0.5, "splay"), (1.2, "splay"), (e, "half")], [(0, "half"), (0.6, "fist"), (1.8, "fist"), (e, "half")])


def win():
    """Both arms up like a tree catching fire, once round with the head, and then it burns lower again."""
    e = 4.4
    m = home(e)
    up = m.c([(0, 0), (1.0, 1), (2.7, 1), (3.9, 0.35), (e, 0.35)])
    a = 2 * np.pi * np.clip(m.t - 1.0, 0, 1.7) / 1.7
    roar = bump(m, 0.8, 1.15, 2.5, 3.0)
    m.move(0.03 * np.sin(a) * roar, 0.10 * up, 0.04 * up).bend("Pelvis", nod=-12 * up).torso(nod=-22 * up - 6 * roar, tilt=-10 * up - 7 * np.sin(a) * roar, eyes=0.4)
    y = lambda x: [(0.55, (0.62 * x, 0.02, 0.20), (0.8 * x, -0.3, -0.5), (-0.3 * x, 0.3, 0.9)), (1.05, (0.42 * x, 0.52, 0.04), (0.9 * x, 0.1, -0.3), (-0.5 * x, 0.2, 0.8)), (2.65, (0.44 * x, 0.52, 0.02), (0.9 * x, 0.1, -0.3), (-0.5 * x, 0.2, 0.8)),
                   (3.3, (0.58 * x, -0.02, 0.24), (0.8 * x, -0.4, -0.5), (-0.5 * x, 0, 0.6)), (3.95, (0.36 * x, -0.42, 0.24), (0.9 * x, 0, -0.7), (-0.5 * x, -0.2, -0.8)), (4.4, (0.36 * x, -0.42, 0.24), (0.9 * x, 0, -0.7), (-0.5 * x, -0.2, -0.8))]
    sway = np.stack([-0.10 * np.sin(a) * roar, 0 * a, 0.06 * (1 - np.cos(a)) * roar], -1)
    home.table(m, "L", [(0,), *y(1)], carry=sway)
    home.table(m, "R", [(0,), *y(-1)], carry=sway)
    m.look(yaw=26 * np.sin(a) * roar, pitch=-2 - 22 * roar * up, tilt=6 * (1 - up) - 10 * np.sin(a) * roar, w=0.8)
    home.planted(m)
    m = shiver(m, 0.7 * roar, 11.0)
    keys = [(0, "half"), (0.7, "splay"), (2.9, "splay"), (3.8, "half"), (e, "half")]
    return dangling(m.hands(keys, keys), 0.10, wrap=False)


def holding(m, t, w):
    """The bellows: he is still burning in there."""
    a = 2 * np.pi * t / 1.3
    m.move(0, 0.018 * w * np.sin(a)).torso(nod=-5 * w * np.sin(a - 0.2), eyes=0.4)


def sig():
    """PIT FIRE: up go both fists, over that broken horn, up comes a foot, and down into the ground goes everything he is made of.
    He has to pull the fists out again."""
    e, hit = 96 / 60, 40 / 60
    m = home(e)
    up = m.c([(0, 0), (0.33, 1), (0.40, 1), (hit, 0), (e, 0)])
    down = swell(m, (0.42, 0), (hit, 1), (0.98, 0.95), (1.32, 0.15))
    shock = swell(m, (hit - 0.02, 0), (hit + 0.03, 1), (hit + 0.30, 0))
    side = np.maximum(up, down)
    m.move(0, 0.18 * up - 0.30 * down, -0.02 * up + 0.30 * down).bend("Pelvis", nod=-20 * up + 30 * down, turn=16 * side)
    m.torso(nod=-36 * up + 40 * down, tilt=-10 * side, eyes=0.5)
    for s, x in (("L", 1), ("R", -1)):
        m.bend(f"{s} Clavicle", tilt=14 * x * up)
        over, low = ((1.0 * x, 0.1, 0.2), (-0.5 * x, -0.6, -0.6)), ((1.0 * x, 0.2, -0.1), (-0.4 * x, -0.5, -0.8))
        home.table(m, s, [
            (0,),
            (0.13, (0.44 * x, -0.10, 0.40), (0.9 * x, 0, -0.5), (-0.7 * x, -0.2, -0.6)),
            (0.31, (0.29 * x, 0.52, 0.16), *over),
            (0.42, (0.27 * x, 0.55, 0.05), *over),
            (0.55, (0.24 * x, 0.30, 0.50), (1.0 * x, 0.3, 0.2), (-0.4 * x, -0.9, -0.2)),
            (hit, (0.15 * x, -0.36, 0.60), *low),
            (1.0, (0.16 * x, -0.36, 0.56), *low),
            (1.22, (0.30 * x, -0.26, 0.46), (0.9 * x, 0.1, -0.6), (-0.5 * x, -0.2, -0.8)),
            (e,),
        ])
        # into the ground, both at once, as deep as knuckles go
        spot, w = np.tile([0.17 * x, 0.15, 1.10], (m.n, 1)), bump(m, hit - 0.16, hit, 0.98, 1.18)
        m.reach(s, spot, w=w, elbow=(x, 0.3, -0.5), fingers=(-0.1 * x, -0.9, 0.35), palm=(-0.4 * x, -0.3, -0.85))
    m.look(yaw=0, pitch=-2 - 8 * up + 12 * down, tilt=6 * (1 - side), w=0.9)
    home.planted(
        m,
        L=dict(
            pitch=10 * up,
            z=[(0, 0), (0.16, 0), (0.36, 0.12), (hit, 0.32), (1.08, 0.32), (1.32, 0), (e, 0)],
            lift=[(0, 0), (0.16, 0), (0.36, 0.17), (hit - 0.02, 0), (1.08, 0), (1.20, 0.06), (1.32, 0), (e, 0)],
        ),
        R=dict(pitch=24 * up + 22 * down),
    )
    m = shiver(m, shock, 13.0, 2.0, 1.6, 1.2)
    m.touching = True  # his fists pass the horns at full speed: nothing may push them aside
    fists = [(0, "half"), (0.3, "fist"), (1.15, "fist"), (e, "half")]
    return soften(m, 0.8).event(hit, "hit").hands(fists, fists)
