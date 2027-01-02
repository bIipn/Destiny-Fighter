"""Lechuza: upright, folded into her own wings, still as a fence post. Only the head turns, and it turns too far."""

from styles import beast
from styles.kit import *

home = Stance(
    body("lechuza"),
    hip=(0.0, 0.965, 0.0),
    pelvis=(-5, -16, 0),
    feet={
        "L": Foot(x=0.10, z=0.11, yaw=np.radians(10), knee=(0.15, 0, 1)),
        "R": Foot(x=-0.12, z=-0.10, yaw=np.radians(-26), knee=(-0.3, 0, 1)),
    },
    back=(-5, 0, 0),
    left=((0.235, -0.105, 0.110), (0.35, -0.75, -1), (-0.95, 0.0, -0.25), (0.02, -0.97, -0.20)),
    right=((-0.225, -0.120, 0.100), (-0.35, -0.75, -1), (0.95, 0.0, -0.25), (-0.02, -0.97, -0.20)),
    face=(0, 2, 0),
    hands=("relaxed", "relaxed"),
)
way = beast.Way(
    home,
    guard=beast.behind(  # both wings drawn across the face like a cloak
        home,
        left=((-0.03, 0.02, 0.27), (1.0, -0.35, 0.15), (-0.2, 0.0, -1.0)),
        right=((0.02, -0.09, 0.31), (-1.0, -0.35, 0.15), (0.2, 0.0, -1.0)),
        hip=(0.0, 0.93, 0.0),
        back=(12, 0, 0),
        face=(0, 12, 0),
        fingers=("open", "open"),
    ),
    rise=0.75,
    hand="open",
    load=0.9,
    far=(0.80, 0.76, 0.67, 0.67, 0.62, 0.64, 0.71),
)


def wings(m, w, up=0.10):
    """Both wings out by w (0 folded to 1 wide open), the wrists this high over the base of the neck."""
    n, c = chest_space(m)
    up = m.c(up)
    for s, x in (("L", 1), ("R", -1)):
        far = np.sqrt(np.maximum(0.64**2 - up**2, 0.02)) / 0.64
        out = np.stack([0.60 * x * far, up, np.full(m.n, -0.06)], -1)
        turn = lambda v: np.einsum("ni,nij->nj", np.broadcast_to(np.asarray(v, float), (m.n, 3)), c)
        m.reach(s, n + np.einsum("ni,nij->nj", home.a * out, c), w=w, elbow=turn((0.35 * x, -0.45, -0.8)))
        m.reach(s, m.pos(f"{s} Hand"), w=w, fingers=turn(np.stack([0.9 * x * far, 1.3 * up, np.full(m.n, -0.15)], -1)), palm=turn((0.0, -0.35, 1.0)))
    return m


def stance():
    m = home(4.2)
    breath = waves(m, (1, 1, 0.0))
    look = snaps(m, (0.55, 38.0), (1.45, -74.0), (2.30, -40.0), (2.75, 0.0), quick=0.10)
    cock = snaps(m, (0.62, -10.0), (1.50, 14.0), (2.34, 30.0), (2.80, 0.0), (3.55, 16.0), (3.95, 0.0), quick=0.09)
    settle = pulse(m, 3.05, 0.12, 0.05, 0.35)
    m.move(waves(m, (0.010, 1, 0.2)), 0.004 * breath + 0.008 * settle, 0).torso(nod=-1.2 * breath - 3 * settle, turn=0.10 * look, eyes=0.0)
    for s, x in (("L", 1), ("R", -1)):
        m.bend(f"{s} Clavicle", tilt=x * (2.0 * breath + 9 * settle))
    home.finish(m, np.array([0.05, 0.03, -0.02]) * settle[:, None], np.array([-0.05, 0.03, -0.02]) * settle[:, None], face=(look, 3, cock))
    return close(home.planted(m))


def walk():
    """Small exact steps. The body glides, the head stays where it was and then catches up."""
    n = 3
    m = home(1.5)
    a = around(m, n)
    step = 2 * a
    peck = ((step / (2 * np.pi)) % 1.0)
    bob = np.where(peck < 0.68, peck / 0.68, 1 - ease((peck - 0.68) / 0.32)) - 0.5  # falls back slowly, jumps forward
    m.move(0.014 * np.sin(a), -0.012 * np.cos(step) - 0.012, 0.0).bend("Pelvis", turn=7 * np.cos(a)).torso(turn=-7 * np.cos(a), tilt=-2 * np.sin(a), eyes=0.9)
    m.bend("Neck", nod=-15 * bob).bend("Head", nod=15 * bob)
    home.finish(m, np.stack([0 * a, 0.010 * np.cos(step), 0.02 * np.cos(a)], -1), np.stack([0 * a, 0.010 * np.cos(step), -0.02 * np.cos(a)], -1), face=(0, 4, 0))
    f = {s: home.feet[s].copy() for s in "LR"}
    f["L"].x, f["R"].x, f["R"].yaw, f["L"].z, f["R"].z = f["L"].x * 0.6, f["R"].x * 0.5, f["R"].yaw * 0.5, f["L"].z * 0, f["R"].z * 0
    return close(gait(m, n, 1.90, {"L": (f["L"], 0.0), "R": (f["R"], 0.5)}, duty=0.56, lift=0.10, heel=34, toe=2))


def taunt():
    """The head goes round, and goes on going round. Then both wings open at once, and she is twice as big as she was."""
    e = 2.6
    m = home(e)
    k = snaps(m, (0.18, -48.0), (0.50, -96.0), (0.98, 0.0), (2.55, 0.0), quick=0.11)
    k = np.where(m.t < 0.1, 0, k)
    open_ = m.c([(0, 0), (1.14, 0), (1.32, 1), (1.95, 1), (2.35, 0), (e, 0)])
    beat = swell(m, (1.32, 0), (1.45, 1), (1.62, 0), (1.78, 1), (1.95, 0))
    crouch = swell(m, (1.02, 0), (1.15, 1), (1.32, 0))
    m.move(0, -0.06 * crouch + 0.03 * open_, 0.05 * open_).torso(nod=10 * crouch + 9 * open_, turn=0.14 * k, eyes=0.2)
    for s, x in (("L", 1), ("R", -1)):
        m.bend(f"{s} Clavicle", tilt=x * (12 * open_ - 8 * beat))
    wings(m, open_, 0.30 - 0.16 * beat)
    m.look(yaw=k, pitch=4 + 10 * open_, tilt=0.18 * k)
    home.planted(m, L=dict(pitch=12 * open_), R=dict(pitch=20 * open_))
    m.touching = True  # wings may lie on the body
    keys = [(0, "relaxed"), (1.15, "relaxed"), (1.35, "splay"), (1.95, "splay"), (e, "relaxed")]
    return m.hands(keys, keys)


def win():
    """The wings open, beat once, and close in front of her like a door. Over the edge of it: the face, and the head goes slowly over
    to one side."""
    e = 4.4
    m = home(e)
    w = m.c([(0, 0), (0.55, 1), (2.15, 1), (2.75, 0), (e, 0)])
    beat = swell(m, (0.55, 0.15), (0.95, 1), (1.30, 0), (1.80, 0.1), (2.2, 0.5))
    shut = m.c([(0, 0), (2.10, 0), (2.80, 1), (e, 1)])
    tall = bump(m, 0.2, 0.7, 1.9, 2.6) - 0.6 * beat * (m.t < 1.5)
    m.move(0, 0.045 * tall, 0.02 * tall).torso(nod=-7 * tall + 8 * shut, eyes=0.4)
    for s, x in (("L", 1), ("R", -1)):
        m.bend(f"{s} Clavicle", tilt=x * (18 * tall - 6 * beat))
    wings(m, w, 0.30 - 0.36 * beat)
    n, c = chest_space(m)
    for s, x, low in (("L", 1, 0.0), ("R", -1, 0.08)):  # one wing over the other, the upper edge under her chin
        m.reach(s, n + home.a * np.einsum("nij,i->nj", c, [-0.05 * x, -0.13 - low, 0.29 + 0.04 * (x < 0)]), w=shut, elbow=(1.0 * x, -0.25, 0.25), fingers=(-0.9 * x, 0.1, 0.1), palm=(-0.1 * x, 0, -1))
    m.look(yaw=snaps(m, (0.75, 40.0), (1.25, -36.0), (1.85, 0.0), (e - 0.05, 0.0), quick=0.12), pitch=2 + 10 * shut, tilt=snaps(m, (2.95, 0.0), (3.25, 26.0), (e + 1, 26.0), quick=0.30) * (m.t > 0.5))
    home.planted(m, L=dict(pitch=12 * tall), R=dict(pitch=14 * tall))
    m.touching = True
    keys = [(0, "relaxed"), (0.6, "splay"), (2.1, "splay"), (2.8, "relaxed"), (e, "relaxed")]
    return m.hands(keys, keys)


def holding(m, t, w):
    """Behind the wings nothing moves. Over them the face tips slowly from one side to the other."""
    m.bend("Head", tilt=-34 * w * ease((t - 0.7) / 0.9))


def sig():
    """NO MOON: one beat of the wings, no sound, and she lies back in the air and both feet arrive, talons first, one after the other.
    She is on the ground again, folded, before he is."""
    e, off, one, two = 84 / 60, 11 / 60, 34 / 60, 40 / 60
    m = home(e)
    low = swell(m, (0.12, 1), (off + 0.04, 0))
    fly = m.c([(0, 0), (off, 0.02), (0.36, 0.34), (one, 0.44), (two, 0.44), (0.88, 0.16), (1.06, -0.06), (1.18, 0), (e, 0)])
    lie = m.c([(0, 0), (off, 0), (0.36, 0.20), (one, 1), (two + 0.02, 1), (0.90, 0.2), (1.06, 0), (e, 0)])  # how far she lies back behind her feet
    m.move(0, -0.18 * low + fly, m.c([(0, 0), (0.12, -0.03), (0.30, 0.03), (one, 0.10), (two, 0.09), (0.90, -0.14), (1.06, -0.05), (e, 0)]))
    m.bend("Bip01", nod=12 * low + 10 * bump(m, 0.14, 0.24, 0.32, 0.46) - 40 * lie).torso(nod=20 * low + 14 * lie, eyes=0.5)
    open_ = m.c([(0, 0), (0.10, 0.85), (0.16, 1), (0.98, 1), (1.24, 0), (e, 0)])
    up = m.c([(0, 0), (0.12, 0.42), (0.17, 0.46), (0.29, -0.28), (0.44, 0.24), (one, 0.34), (0.66, 0.30), (0.80, -0.10), (0.94, 0.30), (1.08, 0.0), (e, 0)])
    for s, x in (("L", 1), ("R", -1)):
        m.bend(f"{s} Clavicle", tilt=x * 24 * up * open_)
    wings(m, open_, up)
    m.look(yaw=0, pitch=4 + 10 * lie, tilt=0, w=0.9)
    k = home.k
    L = dict(x=[(0, 0.10), (off, 0.10), (0.34, 0.08), (one, 0.08), (0.80, 0.11), (e, 0.10)], z=[(0, 0.11), (off, 0.10), (0.30, -0.08), (0.44, 0.30), (one, 0.84), (two, 0.84), (0.80, 0.44), (0.95, 0.13), (1.04, 0.11), (e, 0.11)],
             lift=[(0, 0), (off - 0.02, 0), (0.30, 0.32), (0.44, 0.82), (one, 1.06), (two, 1.06), (0.80, 0.50), (0.95, 0.10), (1.03, 0), (e, 0)], pitch=[(0, 0), (0.12, 4), (off, 20), (0.30, 26), (0.44, -30), (one, -64), (two, -64), (0.80, -18), (0.95, 8), (1.04, 0), (e, 0)], yaw=[(0, 10), (0.4, 2), (e, 10)], knee=[(0, 9), (0.4, 12), (e, 9)])
    R = dict(x=[(0, -0.12), (off, -0.12), (0.34, -0.09), (two, -0.08), (0.84, -0.13), (e, -0.12)], z=[(0, -0.10), (off, -0.10), (0.32, -0.20), (0.46, 0.20), (one, 0.44), (two, 0.84), (0.84, 0.40), (0.99, -0.06), (1.10, -0.10), (e, -0.10)],
             lift=[(0, 0), (off - 0.02, 0), (0.32, 0.30), (0.46, 0.74), (one, 0.98), (two, 1.20), (0.84, 0.46), (0.99, 0.10), (1.09, 0), (e, 0)], pitch=[(0, 0), (0.12, 10), (off, 26), (0.32, 30), (0.46, -26), (one, -44), (two, -64), (0.84, -16), (0.99, 10), (1.10, 0), (e, 0)], yaw=[(0, -26), (0.4, -4), (0.9, -8), (e, -26)], knee=[(0, -17), (0.4, -12), (e, -17)])
    m.set_feet({"L": told(m, k, **L), "R": told(m, k, **R)})
    m.touching = True
    keys = [(0, "relaxed"), (0.12, "splay"), (1.0, "splay"), (1.25, "relaxed"), (e, "relaxed")]
    return soften(m, 0.7).event(one, "hit").event(two, "hit2").hands(keys, keys)


def high_kick():
    """She does not lift a leg that high. She goes up there herself, one beat of the wings, and rakes at his face."""
    e, hit = 60 / 60, 23 / 60
    m = home(e)
    low = swell(m, (0.09, 1), (0.17, 0))
    fly = m.c([(0, 0), (0.13, 0.02), (0.26, 0.42), (hit, 0.60), (0.47, 0.53), (0.68, 0.12), (0.78, -0.09), (0.92, 0), (e, 0)])
    lie = swell(m, (0.18, 0), (hit, 1), (0.47, 0.9), (0.72, 0))
    m.move(0, -0.14 * low + fly, m.c([(0, 0), (0.09, 0.02), (hit, 0.38), (0.47, 0.36), (0.76, 0.03), (0.90, 0), (e, 0)]))
    m.bend("Bip01", nod=12 * low - 30 * lie).torso(nod=16 * low + 8 * lie, turn=12 * lie, eyes=0.6)
    open_ = m.c([(0, 0), (0.09, 0.9), (0.13, 1), (0.66, 1), (0.90, 0), (e, 0)])
    up = m.c([(0, 0), (0.10, 0.36), (0.14, 0.38), (0.26, -0.30), (hit, 0.16), (0.50, 0.34), (0.62, -0.12), (0.80, 0.0), (e, 0)])
    for s, x in (("L", 1), ("R", -1)):
        m.bend(f"{s} Clavicle", tilt=x * 24 * up * open_)
    wings(m, open_, up)
    m.look(yaw=0, pitch=4 + 6 * lie, tilt=0, w=0.9)
    k = home.k
    L = dict(x=[(0, 0.10), (0.13, 0.10), (0.30, 0.10), (0.70, 0.10), (e, 0.10)], z=[(0, 0.11), (0.13, 0.11), (0.26, 0.10), (hit, 0.42), (0.52, 0.42), (0.70, 0.14), (0.76, 0.11), (e, 0.11)], lift=[(0, 0), (0.12, 0), (0.26, 0.28), (hit, 0.70), (0.52, 0.56), (0.68, 0.10), (0.75, 0), (e, 0)],
             pitch=[(0, 0), (0.12, 16), (0.24, 30), (hit, 10), (0.55, 0), (0.75, 0), (e, 0)], yaw=[(0, 10), (e, 10)])
    R = dict(x=[(0, -0.12), (0.13, -0.12), (0.26, -0.12), (hit, -0.02), (0.52, -0.08), (0.80, -0.12), (e, -0.12)], z=[(0, -0.10), (0.13, -0.10), (0.21, 0.02), (0.29, 0.52), (0.33, 1.00), (hit, 1.24), (0.46, 0.96), (0.56, 0.42), (0.68, 0.02), (0.82, -0.10), (e, -0.10)], lift=[(0, 0), (0.12, 0), (0.21, 0.30), (0.29, 0.68), (0.33, 1.06), (hit, 1.70), (0.46, 1.10), (0.56, 0.58), (0.68, 0.22), (0.82, 0), (e, 0)],
             pitch=[(0, 0), (0.12, 20), (0.21, 22), (0.29, 0), (hit, -46), (0.46, -20), (0.60, 0), (0.83, 0), (e, 0)], yaw=[(0, -26), (0.3, 0), (0.6, 0), (0.83, -26), (e, -26)])
    f = {"L": told(m, k, **L), "R": told(m, k, **R)}
    knee_ahead(m, f["R"], "R", bump(m, 0.10, 0.16, 0.66, 0.78))
    m.set_feet(f)
    m.touching = True
    keys = [(0, "relaxed"), (0.1, "splay"), (0.7, "splay"), (0.92, "relaxed"), (e, "relaxed")]
    return soften(m, 0.6).event(hit, "hit").hands(keys, keys)
