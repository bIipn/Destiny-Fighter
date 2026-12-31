"""Pumpjack: an oilfield that got up. The beam nods, whatever happens. The joints move one after the other, and stop dead."""

from styles import beast
from styles.kit import *

home = Stance(
    body("pumpjack"),
    hip=(0.0, 0.93, -0.02),
    pelvis=(3, -16, 0),
    feet={
        "L": Foot(x=0.22, z=0.20, yaw=np.radians(6), knee=(0.2, 0, 1)),
        "R": Foot(x=-0.24, z=-0.20, yaw=np.radians(-34), knee=(-0.45, 0, 1)),
    },
    back=(8, 2, 0),
    left=((0.27, -0.14, 0.36), (0.55, -1, -0.15), (-1, 0, 0), (0, 0.05, 1)),
    right=((-0.27, -0.24, 0.18), (-0.6, -0.8, -0.6), (1, 0, 0), (0, 0.05, 1)),
    face=(0, 6, 0),
    hands=("grip", "grip"),
)
way = beast.Way(
    home,
    guard=beast.behind(  # a gate: one iron arm across, the other one up
        home,
        left=((-0.04, -0.12, 0.36), (1.0, -0.35, 0.1), (0.0, 0.2, -1.0)),
        right=((-0.16, 0.10, 0.30), (-0.5, -1.0, 0.1), (0.9, 0.0, -0.5)),
        hip=(0.0, 0.90, -0.04),
        back=(14, 2, 0),
        face=(0, 12, 0),
        fingers=("fist", "fist"),
    ),
    rise=0.65,
    knock=0.15,
    follow=0.5,
    heavy=True,
)


def nodding(m, times, k=13.0):
    """The one thing about him that never stops: slow up, slow down."""
    a = around(m, times)
    m.bend("Neck", nod=0.55 * k * np.sin(a)).bend("Head", nod=0.75 * k * np.sin(a))
    return m


def clank(m, w, k=1.0):
    """What is left in the iron when a joint stops: a short ringing."""
    return m.torso(nod=1.0 * k * w * np.sin(2 * np.pi * 9 * m.t), tilt=0.6 * k * w * np.sin(2 * np.pi * 9 * m.t + 1), eyes=0.5)


def stance():
    m = home(4.0)
    hip = snaps(m, (0.30, 1.0), (2.30, -1.0), quick=0.22)
    chest = snaps(m, (0.70, 1.0), (2.70, -1.0), quick=0.18)
    l = snaps(m, (1.10, 1.0), (3.10, 0.0), quick=0.14)
    r = snaps(m, (1.45, 1.0), (3.45, 0.0), quick=0.14)
    ring = sum(pulse(m, t, 0.01, 0.0, 0.30) for t in (0.52, 0.88, 1.24, 1.59, 2.52, 2.88, 3.24, 3.59))
    m.move(0.032 * hip, -0.010 * np.abs(hip), 0.012 * hip).bend("Pelvis", tilt=2 * hip).torso(tilt=-3.5 * chest, turn=5 * chest, eyes=0.5)
    clank(m, ring)
    home.finish(m, np.array([-0.03, 0.10, 0.03]) * l[:, None], np.array([0.03, 0.09, 0.10]) * r[:, None], face=(0, 4, 0))
    return close(nodding(home.planted(m), 2))


def walk():
    """Lift, swing, stamp. Lift, swing, stamp."""
    n = 2
    m = home(1.9)
    a = around(m, n)
    drop = np.abs(np.cos(a)) ** 6
    m.move(0.050 * np.clip(1.6 * np.sin(a + 0.4), -1, 1), -0.030 * drop - 0.012, 0.03).bend("Pelvis", turn=9 * np.clip(1.5 * np.cos(a), -1, 1), tilt=4 * np.clip(1.6 * np.sin(a + 0.4), -1, 1))
    m.torso(turn=-13 * np.clip(1.6 * np.cos(a - 0.5), -1, 1), tilt=-5 * np.clip(1.5 * np.sin(a), -1, 1), eyes=0.7)
    rod = lambda x: np.stack([0 * a, 0 * a, -0.13 * x * np.clip(1.6 * np.cos(a - 0.4), -1, 1)], -1)
    home.finish(m, rod(1), rod(-1), face=(0, 6, 0))
    f = {s: home.feet[s].copy() for s in "LR"}
    f["L"].z, f["R"].z, f["R"].yaw, f["L"].x, f["R"].x = f["L"].z * 0, f["R"].z * 0 - 0.03, f["R"].yaw * 0.4, f["L"].x * 0.85, f["R"].x * 0.8
    return close(nodding(gait(m, n, 1.45, {"L": (f["L"], 0.0), "R": (f["R"], 0.5)}, duty=0.64, lift=0.12, heel=16, toe=2), 2, 10))


def taunt():
    """One foot down like a pile driver, both arms up and together at the top: a derrick. Then he lets the pressure out."""
    e = 2.6
    m = home(e)
    lift = m.c([(0, 0), (0.10, 0), (0.30, 1), (0.40, 1), (0.48, 0), (e, 0)])
    up_l, up_r = m.c([(0, 0), (0.62, 0), (0.78, 1), (1.72, 1), (1.90, 0), (e, 0)]), m.c([(0, 0), (0.86, 0), (1.02, 1), (1.86, 1), (2.04, 0), (e, 0)])
    vent = bump(m, 1.20, 1.26, 1.62, 1.72)
    hit_ = [(0.48, 1.0), (0.78, 0.6), (1.02, 0.6), (1.90, 0.6), (2.04, 0.6)]
    ring = sum(k * np.exp(-np.maximum(m.t - t, 0) / 0.08) * (m.t >= t) for t, k in hit_)
    m.move(0.06 * lift, 0.03 * lift - 0.05 * np.exp(-np.abs(m.t - 0.50) / 0.07) + 0.04 * up_l, 0).torso(nod=-10 * up_l, tilt=-6 * lift, eyes=0.5)
    clank(m, np.clip(ring, 0, 1), 2.0)
    m = shiver(m, vent, 15.0, 1.1, 0.9, 0.5)
    k = home.a
    for s, x, w in (("L", 1, up_l), ("R", -1, up_r)):
        m.bend(f"{s} Clavicle", tilt=16 * x * w)
        n, c = chest_space(m)
        top = n + np.einsum("i,nij->nj", np.array([0.055 * x, 0.60, 0.10]) * k, c)
        m.reach(s, top, w=w, elbow=(x, 0.1, 0.1), fingers=(-0.3 * x, 1, 0), palm=(-x, 0, 0))
    m.look(yaw=0, pitch=6 - 14 * up_l, tilt=0, w=0.7)
    f = dict(lift=0.24 * lift, z=0.06 * lift, pitch=-6 * lift)
    home.planted(m, R=f)
    keys = [(0, "grip"), (0.6, "open"), (1.9, "open"), (e, "grip")]
    return nodding(m.hands(keys, keys), 2, 6)


def win():
    """He pumps faster and faster, and then somebody turns the valve: head, arms, back, one after the other, and off."""
    e = 4.4
    m = home(e)
    speed = m.c([(0, 0.9), (0.6, 1.6), (1.6, 3.2), (2.3, 3.4), (2.45, 0.0), (e, 0.0)])
    a = 2 * np.pi * np.cumsum(speed) / m.fps
    run = bump(m, 0.15, 0.6, 2.30, 2.45)
    off_head, off_l, off_r, off_back = (m.c([(0, 0), (t, 0), (t + 0.16, 1), (e, 1)]) for t in (2.62, 2.92, 3.14, 3.40))
    ring = sum(np.exp(-np.maximum(m.t - t, 0) / 0.09) * (m.t >= t) for t in (2.78, 3.08, 3.30, 3.56))
    m.move(0, -0.028 * run * (0.5 + 0.5 * np.sin(a)) - 0.05 * off_back, 0).torso(nod=6 * run * np.sin(a - 0.5) + 20 * off_back, tilt=5 * off_l - 5 * off_r, eyes=0.2)
    clank(m, np.clip(ring, 0, 1), 1.5)
    beam = np.sin(a)
    drop = lambda w, x: np.array([0.06 * x, -0.36, -0.20]) * w[:, None]
    home.arm(m, "L", np.stack([0 * a, 0.20 * run * beam, 0.10 * run * beam], -1) + drop(off_l, 1))
    home.arm(m, "R", np.stack([0 * a, -0.20 * run * beam, -0.10 * run * beam], -1) + drop(off_r, -1) + np.array([0, 0.06, 0.12]) * (run * (1 - off_r))[:, None])
    m.look(yaw=0, pitch=6 - 6 * run, tilt=0)
    m.bend("Neck", nod=11 * run * np.sin(a + 0.6) + 20 * off_head).bend("Head", nod=15 * run * np.sin(a + 0.6) + 26 * off_head)
    home.planted(m)
    return m.hands([(0, "grip"), (2.95, "grip"), (3.1, "relaxed"), (e, "relaxed")], [(0, "grip"), (3.15, "grip"), (3.3, "relaxed"), (e, "relaxed")])


def sig():
    """FULL STROKE: the beam tips back, notch by notch, and stays there long enough for you to know. Then one stroke, all the way."""
    e, hit = 104 / 60, 46 / 60
    m = home(e)
    went = travels(m, 0.45, hit)
    notch = m.c([(0, 0), (0.08, 0), (0.16, 0.45), (0.24, 0.45), (0.32, 0.80), (0.40, 0.80), (0.47, 1), (0.66, 1), (hit, 0), (e, 0)])
    out = m.c([(0, 0), (0.67, 0), (hit, 1), (1.12, 1), (1.20, 0.66), (1.28, 0.66), (1.36, 0.30), (1.44, 0.30), (1.54, 0), (e, 0)])
    ring = sum(k * np.exp(-np.maximum(m.t - t, 0) / 0.07) * (m.t >= t) for t, k in ((0.16, 0.4), (0.32, 0.4), (0.47, 0.5), (hit, 1.0), (1.20, 0.5), (1.36, 0.5), (1.54, 0.5)))
    m.move(0, -0.02 * notch - 0.06 * out, -0.10 * notch + 0.14 * out).bend("Pelvis", turn=-18 * notch + 30 * out, nod=-6 * notch + 8 * out)
    m.torso(turn=-30 * notch + 32 * out, nod=-16 * notch + 16 * out, eyes=0.75)
    m.bend("R Clavicle", turn=-12 * notch + 16 * out)
    clank(m, np.clip(ring, 0, 1), 1.6)
    home.arm(m, "L", np.array([-0.02, 0.06, 0.06]) * notch[:, None] + np.array([0.02, -0.12, -0.30]) * out[:, None])
    home.arm(m, "R", np.array([-0.06, 0.12, -0.34]) * notch[:, None])
    rod = m.pos("R Hand") * (1 - out[:, None]) + np.array([-0.05, 1.50, 1.00]) * out[:, None]
    m.reach("R", rod, w=m.c([(0, 0), (0.35, 1), (1.44, 1), (1.65, 0), (e, 0)]), elbow=(-0.6, -0.8, 0), fingers=(0, 0, 1), palm=(1, 0, 0))
    m.look(yaw=0, pitch=6 - 6 * notch + 6 * out, tilt=0)
    footwork(m, home, went, L=[(0.40, 0.62, 0.20, 0.78, 4, 0, 0.12)], R=[(0.66, 0.84, -0.20, 0.22, -20, 26, 0.03), (1.40, 1.60, -0.24, 0.30, -34, 0, 0.06)])
    nodding(m, 2, 7)
    return m.event(hit, "hit").hands([(0, "grip"), (e, "grip")], [(0, "grip"), (0.4, "fist"), (1.5, "fist"), (e, "grip")])
