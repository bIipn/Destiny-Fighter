"""Chupa: low, thin and patient. The fingers count, the head listens, and nothing else moves until everything does."""

from styles import beast
from styles.kit import *

home = Stance(
    body("chupa"),
    hip=(0.0, 0.72, -0.08),
    pelvis=(18, -18, 0),
    feet={
        "L": Foot(x=0.21, z=0.18, yaw=np.radians(24), pitch=14, knee=(0.75, 0, 1)),
        "R": Foot(x=-0.24, z=-0.17, yaw=np.radians(-52), pitch=26, knee=(-1, 0, 0.7)),
    },
    back=(23, 2, 0),
    left=((0.15, -0.10, 0.40), (0.9, -0.2, -0.7), (-0.6, -0.4, -0.7), (-0.05, -0.75, 0.65)),
    right=((-0.13, -0.17, 0.34), (-0.9, -0.2, -0.7), (0.6, -0.4, -0.7), (0.05, -0.75, 0.65)),
    face=(0, -3, 0),
    hands=("splay", "splay"),
)
way = beast.Way(
    home,
    guard=beast.behind(  # folded up small, and nothing to see but fingers
        home,
        left=((0.12, 0.02, 0.27), (0.9, -0.8, 0.0), (-0.5, 0.1, -0.8)),
        right=((-0.08, -0.05, 0.31), (-0.9, -0.8, 0.0), (0.5, 0.1, -0.8)),
        hip=(0.0, 0.64, -0.10),
        back=(32, 2, 0),
        face=(0, 8, 0),
        fingers=("claw", "claw"),
    ),
    rise=0.55,
    kick=0.6,
    knock=0.2,
    hand="claw",
    aside=22,
    load=0.65,
    far=(0.78, 0.75, 0.67, 0.66, 0.65, 0.65, 0.74),
)


def counting(m, beats):
    """Long fingers, opening and closing one hand after the other."""
    step = m.seconds / (2 * beats)
    a = [(i * step, "splay" if i % 2 == 0 else "cup") for i in range(2 * beats + 1)]
    b = [(0, "splay"), *[((i + 0.6) * step, "cup" if i % 2 == 0 else "splay") for i in range(2 * beats)], (m.seconds, "splay")]
    return m.hands(a, b)


def stance():
    m = home(3.6)
    shift = snaps(m, (0.70, 1.0), (1.55, -0.6), (2.60, 0.2), quick=0.16)
    cock = snaps(m, (0.40, 24.0), (1.10, -18.0), (1.80, -26.0), (2.45, 8.0), (3.10, 0.0), quick=0.07)
    turn = snaps(m, (0.42, 10.0), (1.12, -14.0), (2.47, 6.0), (3.12, 0.0), quick=0.07)
    m.move(0.035 * shift, waves(m, (0.010, 2, 0.1)) - 0.012 * np.abs(shift), 0.02 * shift).torso(nod=waves(m, (2.0, 2, 0.3)), tilt=-4 * shift, turn=3 * shift, eyes=0.6)
    creep = lambda p, x: np.stack([waves(m, (0.018, 1, p)) * x, waves(m, (0.030, 2, p), (0.012, 3, p)), waves(m, (0.028, 1, p + 0.4), (0.016, 2, p))], -1)
    home.finish(m, creep(0.0, 1), creep(0.4, -1), face=(turn, -2, cock))
    return close(counting(home.planted(m), 3))


def walk():
    """Quick and low, the back level, like something that crosses a road."""
    n = 4
    m = home(1.6)
    a = around(m, n)
    m.move(0.020 * np.sin(a), -0.012 * np.cos(2 * a) - 0.01, 0.04).bend("Pelvis", turn=9 * np.cos(a)).torso(turn=-13 * np.cos(a - 0.2), nod=5 + 1.5 * np.cos(2 * a), tilt=-3 * np.sin(a), eyes=0.85)
    paddle = lambda x: np.stack([0 * a, 0.025 * np.cos(2 * a), -0.06 * x * np.cos(a - 0.3)], -1)
    home.finish(m, paddle(1), paddle(-1), face=(0, -4, snaps(m, (0.5, 12.0), (1.1, -10.0), (1.5, 0.0), quick=0.07)))
    f = {s: home.feet[s].copy() for s in "LR"}
    f["L"].z, f["R"].z, f["L"].x, f["R"].x, f["R"].yaw = f["L"].z * 0.4, f["R"].z * 0.4, f["L"].x * 0.7, f["R"].x * 0.7, f["R"].yaw * 0.6
    return close(counting(gait(m, n, 1.94, {"L": (f["L"], 0.0), "R": (f["R"], 0.5)}, duty=0.52, lift=0.08, heel=20, toe=-8), 2))


def taunt():
    """The fingers ripple in front of its own face, it folds up small, and the whole length of it hisses at you."""
    e = 2.4
    m = home(e)
    show = bump(m, 0.05, 0.30, 0.95, 1.15)
    coil = swell(m, (0.95, 0.1), (1.20, 1), (1.32, 0))
    out = swell(m, (1.18, 0), (1.34, 1), (1.85, 0.9), (2.15, 0.1))
    m.move(0, 0.08 * show - 0.07 * coil + 0.07 * out, -0.07 * coil + 0.24 * out).bend("Pelvis", nod=6 * out).torso(nod=-16 * show + 18 * coil + 2 * out, eyes=0.7)
    home.table(m, "L", [(0,), (0.30, (0.20, 0.05, 0.34), (0.9, -0.7, -0.3), (-0.5, 0, -0.8)), (0.95, (0.17, 0.05, 0.32), (0.9, -0.7, -0.3), (-0.5, 0, -0.8)), (1.20, (0.10, -0.12, 0.20), (0.9, -0.5, -0.5), (-0.5, -0.4, -0.7)),
                 (1.34, (0.52, 0.12, 0.14), (0.7, -0.4, -0.7), (-0.2, -0.3, 0.9)), (1.85, (0.54, 0.12, 0.12), (0.7, -0.4, -0.7), (-0.2, -0.3, 0.9)), (e,)])
    home.table(m, "R", [(0,), (0.30, (-0.18, 0.02, 0.32), (-0.9, -0.7, -0.3), (0.5, 0, -0.8)), (0.95, (-0.15, 0.02, 0.30), (-0.9, -0.7, -0.3), (0.5, 0, -0.8)), (1.20, (-0.10, -0.14, 0.20), (-0.9, -0.5, -0.5), (0.5, -0.4, -0.7)),
                 (1.34, (-0.52, 0.12, 0.14), (-0.7, -0.4, -0.7), (0.2, -0.3, 0.9)), (1.85, (-0.54, 0.12, 0.12), (-0.7, -0.4, -0.7), (0.2, -0.3, 0.9)), (e,)])
    rattle = np.sin(2 * np.pi * 14 * m.t) * bump(m, 1.32, 1.40, 1.75, 1.95)
    m.look(yaw=3 * rattle, pitch=2 * show - 14 * out, tilt=20 * bump(m, 0.45, 0.52, 0.75, 0.82) - 16 * bump(m, 0.78, 0.85, 1.0, 1.1) + 2 * rattle)
    home.planted(m, L=dict(pitch=10 * out), R=dict(pitch=24 * out))
    ripple = [(0, "splay"), (0.40, "cup"), (0.58, "splay"), (0.76, "cup"), (0.94, "splay"), (1.18, "claw"), (1.34, "splay"), (e, "splay")]
    return m.hands(ripple, ripple)


def win():
    """Head thrown back, arms spread low behind, one long cry, and two small hops because it feels so good."""
    e = 4.0
    m = home(e)
    cry = m.c([(0, 0), (0.55, 1), (1.75, 1), (2.15, 0.1), (e, 0.1)])
    hops = [(2.20, 2.46, 1), (2.62, 2.88, -1), (3.04, 3.30, 1)]
    air = sum(np.sin(np.pi * np.clip((m.t - a) / (b - a), 0, 1)) for a, b, _ in hops)
    side = m.c([(0, 0), (2.20, 0), (2.46, 0.14), (2.62, 0.14), (2.88, -0.12), (3.04, -0.12), (3.30, 0.02), (e, 0.02)])
    squat = sum(np.exp(-(((m.t - t) / 0.06) ** 2)) for t in (2.17, 2.52, 2.95, 3.36))
    m.move(side, 0.07 * cry + 0.13 * air - 0.05 * squat, 0.02 * cry).bend("Pelvis", nod=-6 * cry).torso(nod=-30 * cry + 4 * air, tilt=-6 * m.c([(0, 0), (2.2, 0), (2.5, 1), (2.9, -1), (3.3, 0), (e, 0)]), eyes=0.2)
    home.table(m, "L", [(0,), (0.55, (0.50, -0.22, -0.16), (0.6, 0.1, -0.9), (-0.2, 0.2, 0.9)), (1.75, (0.52, -0.18, -0.18), (0.6, 0.1, -0.9), (-0.2, 0.2, 0.9)), (2.2, (0.22, 0.02, 0.32), (0.9, -0.7, -0.3), (-0.6, -0.2, -0.7)), (e, (0.20, 0.0, 0.34), (0.9, -0.7, -0.3), (-0.6, -0.2, -0.7))], carry=np.stack([0 * air, -0.05 * air, 0 * air], -1))
    home.table(m, "R", [(0,), (0.55, (-0.50, -0.22, -0.16), (-0.6, 0.1, -0.9), (0.2, 0.2, 0.9)), (1.75, (-0.52, -0.18, -0.18), (-0.6, 0.1, -0.9), (0.2, 0.2, 0.9)), (2.2, (-0.22, 0.0, 0.32), (-0.9, -0.7, -0.3), (0.6, -0.2, -0.7)), (e, (-0.20, -0.02, 0.34), (-0.9, -0.7, -0.3), (0.6, -0.2, -0.7))], carry=np.stack([0 * air, -0.05 * air, 0 * air], -1))
    m.look(yaw=0, pitch=-52 * cry + 2, tilt=16 * snaps(m, (2.46, 1.0), (2.88, -1.0), (3.45, 1.2), (3.95, 1.2)) * (m.t > 2.3), w=0.95)
    home.planted(m, L=dict(x=side, lift=0.11 * air, pitch=14 * air), R=dict(x=side, lift=0.11 * air, pitch=10 * air))
    keys = [(0, "splay"), (0.5, "claw"), (1.7, "claw"), (2.2, "splay"), (2.6, "cup"), (3.0, "splay"), (3.4, "cup"), (3.8, "splay"), (e, "splay")]
    return m.hands(keys, keys)


def holding(m, t, w):
    """Nothing but the head: a little to this side, a little to that. It has heard something."""
    m.bend("Head", tilt=w * snaps(m, (m.seconds - 3.2, 15.0), (m.seconds - 2.2, -14.0), (m.seconds - 1.3, 0.0), quick=0.10))


def sig():
    """NIGHT POUNCE: it gets smaller, and then it is on you, feet and hands at once. It never stays."""
    e, off, hit = 78 / 60, 11 / 60, 34 / 60
    m = home(e)
    coil = swell(m, (0.10, 1), (0.15, 1), (off + 0.03, 0))
    u = np.clip((m.t - off) / (hit - off), 0, 1)
    air = 4 * u * (1 - u) * (m.t < hit)
    long = swell(m, (off, 0.2), (0.30, 1), (hit - 0.10, 0.5), (hit, 0.0))
    on = swell(m, (0.42, 0), (hit, 1), (0.72, 0.6), (0.86, 0))
    rise = m.c([(0, 0), (off, 0.10), (0.32, 0.46), (hit, 0.52), (0.72, 0.10), (0.84, -0.06), (1.0, 0.0), (e, 0)])
    m.move(0, -0.16 * coil + rise, m.c([(0, 0), (0.12, -0.10), (0.32, 0.10), (hit, 0.10), (0.80, -0.08), (e, 0)]))
    m.bend("Bip01", nod=6 * coil + 26 * long - 16 * on).torso(nod=14 * coil - 14 * long + 6 * on, eyes=0.7)
    claws = lambda x, d: [(0.12, (0.20 * x, -0.34, 0.10), (0.8 * x, 0, -0.9), (-0.5 * x, -0.3, -0.7)), (0.30, (0.28 * x, 0.30, 0.40), (0.9 * x, 0, -0.3), (-0.2 * x, -0.8, -0.4)), (0.46, (0.30 * x, 0.42, 0.26), (0.9 * x, 0.1, -0.3), (-0.2 * x, -0.8, -0.4)),
                          (hit, (0.13 * x, (0.10 + d), 0.56), (0.9 * x, 0, -0.2), (-0.2 * x, -0.8, -0.6)), (0.68, (0.02 * x, (-0.26 + d), 0.46), (0.9 * x, 0, -0.4), (-0.1 * x, -0.5, -0.9)), (0.86, (0.24 * x, -0.10, 0.34), (0.9 * x, -0.3, -0.6), (-0.6 * x, -0.4, -0.7))]
    home.table(m, "L", [(0,), *claws(1, 0.04), (e,)])
    home.table(m, "R", [(0,), *claws(-1, -0.02), (e,)])
    m.look(yaw=0, pitch=-6 * coil + 8 * on, tilt=0, w=0.9)
    L = dict(x=[(0, 0.21), (off, 0.21), (0.32, 0.15), (hit, 0.15), (0.80, 0.22), (e, 0.21)], z=[(0, 0.18), (off, 0.16), (0.30, -0.34), (0.44, 0.28), (hit, 0.88), (0.66, 0.62), (0.84, 0.12), (1.02, 0.12), (1.16, 0.18), (e, 0.18)],
             lift=[(0, 0), (off - 0.02, 0), (0.30, 0.34), (0.44, 0.52), (hit, 0.66), (0.68, 0.34), (0.80, 0), (1.0, 0), (1.08, 0.03), (1.16, 0), (e, 0)], pitch=[(0, 14), (0.12, 20), (off, 48), (0.30, 60), (hit, -24), (0.72, 8), (0.84, 20), (e, 14)], yaw=[(0, 24), (0.3, 6), (hit, 10), (e, 24)], knee=[(0, 37), (0.3, 14), (hit, 26), (e, 37)])
    R = dict(x=[(0, -0.24), (off, -0.24), (0.32, -0.15), (hit, -0.15), (0.80, -0.25), (e, -0.24)], z=[(0, -0.17), (off, -0.15), (0.32, -0.46), (0.46, 0.18), (hit, 0.80), (0.66, 0.50), (0.80, -0.20), (0.96, -0.20), (1.08, -0.17), (e, -0.17)],
             lift=[(0, 0), (off - 0.01, 0), (0.32, 0.36), (0.46, 0.44), (hit, 0.52), (0.66, 0.26), (0.76, 0), (0.94, 0), (1.02, 0.03), (1.08, 0), (e, 0)], pitch=[(0, 26), (0.12, 34), (off, 56), (0.32, 64), (hit, -20), (0.72, 20), (0.82, 34), (e, 26)], yaw=[(0, -52), (0.3, -10), (hit, -14), (e, -52)], knee=[(0, -55), (0.3, -16), (hit, -30), (e, -55)])
    m.set_feet({"L": told(m, home.k, **L), "R": told(m, home.k, **R)})
    keys = [(0, "splay"), (0.12, "cup"), (0.30, "splay"), (hit, "claw"), (0.8, "splay"), (e, "splay")]
    return soften(m, 0.7).event(hit, "hit").hands(keys, keys)
