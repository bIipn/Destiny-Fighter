"""Truck in Versus: what he needs besides his clips from the story."""

import truck
from styles.kit import *

home = Known("truck", truck.home, ("loose", "loose"))


def walk():
    """How he walks a man down in the story, at the pace the rules give him here."""
    return truck.stalk()


def taunt():
    """Arms out, as wide as a gate. Go on. Here. He taps his own chin to show where."""
    e = 2.6
    m = home(e)
    wide = m.c([(0, 0), (0.45, 1), (1.05, 1), (1.40, 0.35), (2.1, 0.3), (e, 0)])
    lean = swell(m, (1.15, 0), (1.45, 1), (2.05, 1), (2.4, 0.1))
    tap = swell(m, (1.50, 0), (1.60, 1), (1.72, 0), (1.84, 1), (1.98, 0))
    m.move(0, 0.03 * wide - 0.03 * lean, 0.07 * lean - 0.02 * wide).torso(nod=-14 * wide + 18 * lean, tilt=-4 * lean, eyes=0.5)
    for s, x in (("L", 1), ("R", -1)):
        m.bend(f"{s} Clavicle", tilt=5 * x * wide, turn=-6 * x * wide)
    l, r = home.row("L"), home.row("R")
    arm(m, "L", [(0, *l), (0.42, (0.68, -0.18, 0.16), (0.3, -0.9, -0.5), (-0.1, 0.8, 0.5)), (0.75, (0.72, -0.12, 0.12), (0.3, -0.9, -0.5), (-0.1, 0.8, 0.5)), (1.05, (0.70, -0.16, 0.14), (0.3, -0.9, -0.5), (-0.1, 0.8, 0.5)), (1.45, (0.44, -0.42, 0.16), (0.9, -0.4, -0.6), (-0.6, -0.4, -0.6)), (2.1, (0.44, -0.42, 0.16), (0.9, -0.4, -0.6), (-0.6, -0.4, -0.6)), (e, *l)])
    arm(m, "R", [(0, *r), (0.42, (-0.68, -0.18, 0.16), (-0.3, -0.9, -0.5), (0.1, 0.8, 0.5)), (0.75, (-0.72, -0.12, 0.12), (-0.3, -0.9, -0.5), (0.1, 0.8, 0.5)), (1.05, (-0.70, -0.16, 0.14), (-0.3, -0.9, -0.5), (0.1, 0.8, 0.5)),
                 (1.48, (-0.10, -0.12, 0.32), (-0.9, -0.7, 0.2), (0.3, 0.2, -1)), (2.02, (-0.10, -0.12, 0.32), (-0.9, -0.7, 0.2), (0.3, 0.2, -1)), (e, *r)])
    P, Q = m.world()
    k = B["Head"]
    chin = P[:, k] + sum(m._face(Q, k, a) * v[:, None] for a, v in zip(np.eye(3), (-0.055 - 0 * tap, -0.10 - 0 * tap, 0.225 + 0.045 * (1 - tap))))
    m.reach("R", chin, w=bump(m, 1.25, 1.50, 2.0, 2.25), elbow=(-0.9, -0.8, 0.3), fingers=(0.55, 0.45, -0.72), palm=(0.35, 0.1, -0.95))
    m.look(yaw=0, pitch=9 - 12 * wide - 10 * lean, tilt=-3 - 6 * lean, w=0.9)
    home.planted(m)
    return m.hands([(0, "loose"), (0.35, "splay"), (1.1, "splay"), (1.5, "relaxed"), (e, "loose")], [(0, "loose"), (0.35, "splay"), (1.1, "splay"), (1.45, "point"), (2.05, "point"), (e, "loose")])


def win():
    """He takes his time. Arms open, a look at them all, two flat hands on his own chest, and the head goes back."""
    e = 4.4
    m = home(e)
    up = m.c([(0, 0), (0.7, 1), (e, 1)])
    way = m.c([(0, 0), (0.7, 14), (1.3, 28), (2.1, -26), (2.7, 0), (e, 0)])
    slap = m.c([(0, 0), (2.62, 0), (2.80, 1), (2.98, 0.2), (3.12, 1), (3.35, 0.6), (e, 0.6)])
    roar = m.c([(0, 0), (3.1, 0), (3.45, 1), (e, 0.8)])
    m.move(-0.0014 * way, 0.035 * up - 0.02 * slap, 0).bend("Pelvis", turn=0.4 * way + 14 * up).torso(nod=-9 * up - 10 * roar + 6 * slap, turn=0.6 * way, eyes=0.5)
    l, r = home.row("L"), home.row("R")
    open_ = lambda x: [(0.7, (0.66 * x, -0.02, 0.14), (0.4 * x, -0.9, -0.4), (-0.1 * x, 0.7, 0.7)), (2.2, (0.68 * x, 0.04, 0.10), (0.4 * x, -0.9, -0.4), (-0.1 * x, 0.7, 0.7)), (2.62, (0.42 * x, -0.02, 0.34), (0.9 * x, -0.5, 0), (-0.6 * x, 0, -0.8))]
    chest = lambda x: [(2.80, (0.10 * x, -0.16, 0.255), (1 * x, -0.4, 0.1), (-0.1 * x, 0.1, -1)), (2.97, (0.22 * x, -0.13, 0.33), (1 * x, -0.4, 0.1), (-0.2 * x, 0.1, -1)), (3.12, (0.10 * x, -0.16, 0.255), (1 * x, -0.4, 0.1), (-0.1 * x, 0.1, -1)), (3.35, (0.10 * x, -0.16, 0.265), (1 * x, -0.4, 0.1), (-0.1 * x, 0.1, -1)), (4.4, (0.10 * x, -0.16, 0.265), (1 * x, -0.4, 0.1), (-0.1 * x, 0.1, -1))]
    arm(m, "L", [(0, *l), *open_(1), *chest(1)])
    arm(m, "R", [(0, *r), *open_(-1), *chest(-1)])
    m.look(yaw=0.7 * way, pitch=9 - 14 * up - 16 * roar, tilt=-3, w=0.9)
    footwork(m, home, 0.0, R=[(0.35, 0.80, -0.22, -0.12, -24, 0, 0.04)], L=[(0.70, 1.10, 0.21, 0.14, 12, 0, 0.03)])
    palms = [(0, "loose"), (0.5, "splay"), (e, "open")]
    return m.hands(palms, palms)


def sig():
    """THE MAILBOX: the wide right of the story, a step longer and a shade quicker."""
    e, hit = 91 / 60, 39 / 60
    m = truck.wide_right()
    at = dict((name, t) for t, name in m.events)["hit"]
    end = m.seconds
    m = m.warp([(0, 0), (hit - 0.10, at - 0.115), (hit, at), (0.86, at + 0.21), (e, end)])
    m.events = []
    went = travels(m, 0.42, hit)
    f = m.feet()
    left = home.feet["L"]
    own = {s: f[s].copy() for s in "LR"}
    z = m.c([(0, left.z[0]), (0.34, left.z[0]), (0.56, left.z[0] + 0.52), (1.02, left.z[0] + 0.52), (1.28, left.z[0] + 0.42), (e, left.z[0] + 0.42)])
    own["L"].z = z - went
    own["L"].lift = np.maximum(hop(m, 0.33, 0.57, 0.06), hop(m, 1.02, 1.29, 0.03))
    own["R"].z = own["R"].z + m.c([(0, 0), (0.52, 0), (0.80, 0.42), (e, 0.42)]) - went
    own["R"].lift = np.maximum(own["R"].lift, hop(m, 0.52, 0.80, 0.03))
    m.set_feet(own)
    return m.event(hit, "hit")
