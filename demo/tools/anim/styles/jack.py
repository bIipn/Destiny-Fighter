"""Jack: two long ears, a rack of antlers and no patience. Up on the balls of his feet, every hair awake."""

from styles import beast
from styles.kit import *

home = Stance(
    body("jack"),
    hip=(0.0, 0.86, -0.04),
    pelvis=(8, -30, 0),
    feet={
        "L": Foot(x=0.12, z=0.18, yaw=np.radians(4), pitch=26, knee=(0.2, 0, 1)),
        "R": Foot(x=-0.16, z=-0.14, yaw=np.radians(-30), pitch=32, knee=(-0.45, 0, 1)),
    },
    back=(8, 4, 0),
    left=((0.20, -0.02, 0.26), (0.7, -0.9, -0.1), (-0.5, -0.8, 0.1), (-0.15, -0.35, 1)),
    right=((-0.10, -0.08, 0.27), (-0.7, -0.9, -0.1), (0.5, -0.8, 0.1), (0.15, -0.45, 1)),
    face=(0, 6, 0),
    hands=("half", "half"),
)
way = beast.Way(
    home,
    guard=beast.behind(  # both paws before the nose
        home,
        left=((0.10, 0.03, 0.24), (0.5, -1.0, 0.0), (-0.9, 0.0, -0.5)),
        right=((-0.06, 0.00, 0.27), (-0.5, -1.0, 0.0), (0.9, 0.0, -0.5)),
        hip=(0.0, 0.79, -0.06),
        back=(20, 4, 0),
        face=(0, 16, 0),
        fingers=("fist", "fist"),
    ),
    rise=0.7,
    knock=0.3,
    follow=1.0,
)


def nervous(m, hops, k=1.0):
    """Tiny hops, and under them a tremble that never stops."""
    a = around(m, hops)
    air, down = np.clip(np.sin(a), 0, 1) ** 0.8, np.clip(-np.sin(a), 0, 1)
    m.move(waves(m, (0.030, 1, 0)) * k, k * (0.024 * air - 0.026 * down), waves(m, (0.022, 1, 0.3)) * k)
    m.torso(nod=2.5 * k * np.sin(a - 0.8), tilt=waves(m, (3, 1, 0.5)) * k, turn=waves(m, (4, 2, 0.1)) * k, eyes=0.6)
    m = shiver(m, 0.45 + 0.35 * waves(m, (1, 2, 0.2)), 12.0, 0.8, 0.8, 0.5)
    box = lambda p: np.stack([0.008 * np.sin(2 * a + p), 0.022 * np.sin(a - 0.7 + p), 0.020 * np.sin(a / hops * 4 + p)], -1) * k
    home.finish(m, box(0.0), box(2.4))
    return air, down


def stance():
    m = home(3.0)
    air, down = nervous(m, 6)
    thump = sum(pulse(m, t, 0.10, 0.0, 0.06) for t in (1.50, 1.75, 2.00))  # one foot, three times, hard
    calm = 1 - bump(m, 1.38, 1.52, 2.05, 2.25)
    home.planted(m, L=dict(lift=0.020 * air * calm, pitch=8 * air - 14 * down), R=dict(lift=0.020 * air * calm + 0.085 * thump, pitch=8 * air - 14 * down - 40 * thump))
    m.look(yaw=0, pitch=6 + 3 * thump, tilt=0, w=0.4)
    return close(m)


def walk():
    """Not steps: bounds. Both feet nearly together, the front one a little ahead."""
    n = 4
    m = home(1.6)
    a = around(m, n)
    air = np.sin(a - 0.75)
    m.move(0, 0.055 * air - 0.02, 0.03).bend("Pelvis", nod=6 * np.cos(a - 0.3)).torso(nod=-7 * np.cos(a - 0.6) + 5, eyes=0.7)
    flap = np.stack([0 * a, -0.045 * np.sin(a - 1.5), 0.03 * np.cos(a - 1.2)], -1)
    home.finish(m, flap, flap)
    f = {s: home.feet[s].copy() for s in "LR"}
    f["R"].yaw, f["L"].z, f["R"].z, f["L"].x, f["R"].x = f["R"].yaw * 0.4, f["L"].z * 0.5, f["R"].z * 0.3, f["L"].x * 0.85, f["R"].x * 0.7
    return close(gait(m, n, 1.84, {"L": (f["L"], 0.10), "R": (f["R"], 0.0)}, duty=0.44, lift=0.11, heel=30, toe=-18))


def taunt():
    """Both paws go like drumsticks, faster than you can see, and then the big foot: once, twice. Well?"""
    e = 2.4
    m = home(e)
    drum = bump(m, 0.12, 0.25, 1.02, 1.18)
    a = 2 * np.pi * 6.0 * m.t
    thump = sum(np.clip(np.sin(np.pi * (m.t - t) / 0.18), 0, 1) * (m.t > t) * (m.t < t + 0.18) for t in (1.32, 1.62))
    lean = bump(m, 1.20, 1.34, 1.95, 2.25)
    m.move(0.0, 0.05 * drum - 0.04 * lean, 0.03 * drum + 0.05 * lean).torso(nod=-7 * drum + 10 * lean, turn=5 * drum * np.sin(a), eyes=0.8)
    one, two = np.clip(np.sin(a), 0, 1) * drum, np.clip(-np.sin(a), 0, 1) * drum
    home.arm(m, "L", np.stack([-0.10 * drum, 0.10 * drum + 0.06 * one, 0.24 * one + 0.02 * drum], -1) + np.array([0.12, -0.12, -0.22]) * lean[:, None])
    home.arm(m, "R", np.stack([0.04 * drum, 0.14 * drum + 0.06 * two, 0.24 * two + 0.02 * drum], -1) + np.array([-0.18, -0.10, -0.22]) * lean[:, None])
    m = shiver(m, 0.5, 12.0, 0.7, 0.7, 0.4)
    m.look(yaw=0, pitch=6 + 6 * lean, tilt=-9 * lean)
    home.planted(m, L=dict(pitch=6 * drum), R=dict(lift=0.16 * thump, pitch=-44 * thump, z=0.08 * thump))
    return m.hands([(0, "half"), (0.2, "fist"), (1.05, "fist"), (1.3, "half"), (e, "half")], [(0, "half"), (0.2, "fist"), (1.05, "fist"), (1.3, "half"), (e, "half")])


def win():
    """He jumps, twists his back end one way and his front end the other, and does it again, because he can."""
    e = 3.8
    m = home(e)
    jumps = [(0.42, 0.88, 1, 0.42), (1.20, 1.68, -1, 0.50), (2.02, 2.48, 1, 0.38)]
    u = [np.clip((m.t - a) / (b - a), 0, 1) for a, b, _, _ in jumps]
    air = sum(4 * v * (1 - v) * h for v, (_, _, _, h) in zip(u, jumps))
    twist = sum(np.sin(np.pi * v) * d for v, (_, _, d, _) in zip(u, jumps))
    kick = sum(np.sin(np.pi * np.clip(v * 1.5 - 0.25, 0, 1)) * d for v, (_, _, d, _) in zip(u, jumps))
    squat = sum(np.exp(-(((m.t - t) / 0.075) ** 2)) for a, b, _, _ in jumps for t in (a - 0.07, b + 0.07))
    proud = m.c([(0, 0), (2.62, 0), (3.0, 1), (e, 1)])
    side = m.c([(0, 0), (0.42, 0), (0.88, 0.12), (1.20, 0.12), (1.68, -0.12), (2.02, -0.12), (2.48, 0.0), (e, 0)])
    m.move(side, air - 0.12 * squat + 0.09 * proud, 0).bend("Pelvis", turn=-44 * twist + 24 * proud, tilt=22 * twist).torso(turn=62 * twist, tilt=-30 * twist, nod=-14 * proud + 8 * squat, eyes=0.5)
    fly = np.abs(twist)
    home.arm(m, "L", np.array([0.12, 0.10, -0.06]) * fly[:, None] + np.array([0.06, -0.30, -0.18]) * proud[:, None])
    home.arm(m, "R", np.array([-0.12, 0.10, -0.06]) * fly[:, None] + np.array([-0.16, -0.24, -0.18]) * proud[:, None])
    m = shiver(m, 0.6 * proud, 12.0, 0.7, 0.7, 0.4)
    m.look(yaw=0, pitch=6 - 14 * proud, tilt=0, w=0.8)
    k = home.k
    f = {}
    for s, x in (("L", 1), ("R", -1)):
        g = home.feet[s].pick([0] * m.n)
        out = np.clip(kick * x, 0, 1)
        g.x, g.z, g.lift = g.x + side + k * (0.42 * x * out - 0.10 * twist), g.z - k * 0.16 * fly, air * 0.95 + k * (0.16 * out + 0.10 * fly)
        g.pitch, g.yaw = g.pitch + 34 * fly - 12 * squat - 12 * proud, g.yaw - 40 * DEG * twist
        f[s] = g
    m.set_feet(f)
    return m


def sig():
    """BOTH BARRELS: round he goes, hands on the ground, and everything he has goes out behind him, heels first."""
    e, hit = 80 / 60, 28 / 60
    m = home(e)
    yaw = m.c([(0, 0), (0.05, 6), (0.25, -176), (hit, -180), (0.66, -182), (0.98, -352), (1.06, -360), (e, -360)])
    down = m.c([(0, 0), (0.10, 0.25), (0.27, 1), (0.36, 1), (hit, 1), (0.62, 0.95), (0.86, 0.35), (1.04, 0), (e, 0)])
    tuck, out = swell(m, (0.24, 0.1), (0.36, 1), (hit, 0)), swell(m, (0.36, 0), (hit, 1), (0.54, 0.95), (0.70, 0))
    went = travels(m, 0.40, hit)
    m.move(0, -0.34 * down + 0.10 * tuck + 0.16 * out, -0.05 * down).bend("Pelvis", nod=62 * down + 16 * tuck - 6 * out).torso(nod=22 * down - 10 * out, eyes=0.2)
    m.look(yaw=0, pitch=6 + 60 * down, tilt=0, w=1 - 0.5 * down)
    k = home.k
    m.turn(yaw)
    m.move(0, 0, 0.10 * down)
    L = dict(x=[(0, 0.12), (0.06, 0.12), (0.22, -0.11), (0.72, -0.11), (0.98, 0.10), (1.10, 0.12), (e, 0.12)], z=[(0, 0.18), (0.06, 0.18), (0.22, 0.24), (0.31, 0.24), (0.38, 0.52), (hit, 1.40), (0.53, 1.34), (0.68, 0.62), (0.80, 0.50), (0.94, 0.56), (1.10, 0.58), (e, 0.58)],
             lift=[(0, 0), (0.06, 0), (0.14, 0.08), (0.22, 0), (0.30, 0), (0.38, 0.52), (hit, 1.04), (0.53, 1.02), (0.68, 0.36), (0.78, 0), (0.92, 0.07), (1.06, 0), (e, 0)],
             yaw=[(0, 4), (0.06, 4), (0.22, -176), (0.70, -180), (0.98, -350), (e, -356)], pitch=[(0, 26), (0.22, 30), (0.31, 40), (0.38, 88), (hit, 104), (0.54, 98), (0.70, 40), (0.80, 24), (e, 26)], knee=[(0, 11), (0.24, -178), (0.70, -178), (1.0, -349), (e, -349)])
    R = dict(x=[(0, -0.16), (0.02, -0.16), (0.18, 0.12), (0.76, 0.12), (1.00, -0.14), (e, -0.16)], z=[(0, -0.14), (0.02, -0.14), (0.18, 0.18), (0.31, 0.18), (0.38, 0.50), (hit, 1.39), (0.53, 1.33), (0.70, 0.50), (0.82, 0.30), (1.00, 0.26), (e, 0.26)],
             lift=[(0, 0), (0.02, 0), (0.10, 0.10), (0.18, 0), (0.30, 0), (0.38, 0.50), (hit, 1.03), (0.53, 1.0), (0.70, 0.28), (0.80, 0), (0.90, 0.05), (1.00, 0), (e, 0)],
             yaw=[(0, -30), (0.02, -34), (0.20, -190), (0.72, -184), (1.0, -386), (e, -390)], pitch=[(0, 32), (0.18, 30), (0.31, 40), (0.38, 88), (hit, 104), (0.54, 98), (0.72, 40), (0.82, 30), (e, 32)], knee=[(0, -24), (0.20, -184), (0.72, -184), (1.0, -380), (e, -384)])
    f = {"L": told(m, k, **L), "R": told(m, k, **R)}
    for s in f:
        f[s].z = f[s].z - went
    m.set_feet(f)
    for s, x in (("L", 1), ("R", -1)):  # his back to you, both hands flat on the ground, and there they stay
        m.reach(s, np.stack([np.full(m.n, -0.19 * x), np.full(m.n, 0.09), -0.52 * k - went], -1), w=bump(m, 0.16, 0.27, 0.62, 0.82),
                elbow=(-x, 0.3, 0.6), fingers=(0.15 * x, -0.2, -1), palm=(0, -1, -0.1))
    keys = [(0, "half"), (0.2, "open"), (0.8, "open"), (e, "half")]
    return soften(m, 0.7).event(hit, "hit").hands(keys, keys)
