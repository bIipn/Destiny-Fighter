"""Jack: two long ears, a rack of antlers and no patience. Up on the balls of his feet, every hair awake."""

from styles import beast
from styles.kit import *

home = Stance(
    body("jack"),
    hip=(0.0, 0.90, -0.04),
    pelvis=(6, -30, 0),
    feet={
        "L": Foot(x=0.12, z=0.18, yaw=np.radians(4), pitch=6, knee=(0.2, 0, 1)),
        "R": Foot(x=-0.16, z=-0.14, yaw=np.radians(-30), pitch=12, knee=(-0.45, 0, 1)),
    },
    back=(6, 4, 0),
    left=((0.20, -0.02, 0.26), (0.7, -0.9, -0.1), (-0.5, -0.8, 0.1), (-0.15, -0.35, 1)),
    right=((-0.10, -0.08, 0.27), (-0.7, -0.9, -0.1), (0.5, -0.8, 0.1), (0.15, -0.45, 1)),
    face=(0, 0, 0),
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
    load=1.0,
    far=(0.80, 0.76, 0.68, 0.65, 0.60, 0.65, 0.70),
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


def raking(m, *moments):
    """The hind foot reaches forward and rakes the gravel out behind him, claws first: how high, how far and how much on its toes."""
    way = lambda *keys: sum(swell(m, *((t + at, v) for at, v in keys)) for t in moments)
    lift = way((-0.10, 0), (-0.02, 0.060), (0.05, 0.004), (0.13, 0.030), (0.20, 0.075), (0.34, 0))
    z = way((-0.10, 0), (0.0, 0.10), (0.05, 0.07), (0.16, -0.20), (0.34, 0))
    toes = way((-0.10, 0), (0.0, -16), (0.06, 8), (0.16, 40), (0.34, 0))
    return home.k * lift, home.k * z, toes


def stance():
    m = home(3.0)
    air, down = nervous(m, 6)
    lift, z, toes = raking(m, 1.55, 2.02)  # twice, and he means it
    calm = 1 - bump(m, 1.38, 1.50, 2.28, 2.42)
    m.move(0.030 * (1 - calm)).torso(nod=5 * (1 - calm), eyes=0.8)
    home.planted(m, L=dict(lift=0.020 * air * calm, pitch=8 * air - 14 * down), R=dict(lift=0.020 * air * calm + lift, z=z, pitch=(8 * air - 14 * down) * calm + toes))
    m.look(yaw=0, pitch=4 * (1 - calm), tilt=0, w=0.4)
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
    """Both paws go like drumsticks, faster than you can see, and then he lowers the antlers and rakes the gravel out behind him,
    twice. Well?"""
    e = 2.4
    m = home(e)
    drum = bump(m, 0.12, 0.25, 1.02, 1.18)
    a = 2 * np.pi * 6.0 * m.t
    lift, z, toes = raking(m, 1.38, 1.80)
    lean = bump(m, 1.16, 1.32, 2.05, 2.30)
    m.move(0.035 * lean, 0.05 * drum - 0.05 * lean, 0.03 * drum + 0.05 * lean).torso(nod=-7 * drum + 17 * lean, turn=5 * drum * np.sin(a), eyes=0.5)
    one, two = np.clip(np.sin(a), 0, 1) * drum, np.clip(-np.sin(a), 0, 1) * drum
    home.arm(m, "L", np.stack([-0.10 * drum, 0.10 * drum + 0.06 * one, 0.24 * one + 0.02 * drum], -1) + np.array([0.12, -0.12, -0.22]) * lean[:, None])
    home.arm(m, "R", np.stack([0.04 * drum, 0.14 * drum + 0.06 * two, 0.24 * two + 0.02 * drum], -1) + np.array([-0.18, -0.10, -0.22]) * lean[:, None])
    m = shiver(m, 0.5, 12.0, 0.7, 0.7, 0.4)
    m.look(yaw=0, pitch=17 * lean, tilt=-6 * lean)
    home.planted(m, L=dict(pitch=6 * drum), R=dict(lift=1.25 * lift, z=1.25 * z, pitch=toes))
    return m.hands([(0, "half"), (0.2, "fist"), (1.05, "fist"), (1.3, "half"), (e, "half")], [(0, "half"), (0.2, "fist"), (1.05, "fist"), (1.3, "half"), (e, "half")])


def win():
    """He jumps, twists his back end one way and his front end the other, and does it again, because he can."""
    e = 3.8
    m = home(e)
    jumps = [(0.42, 0.84, 1, 0.30), (1.18, 1.62, -1, 0.36), (1.96, 2.38, 1, 0.28)]
    u = [np.clip((m.t - a) / (b - a), 0, 1) for a, b, _, _ in jumps]
    air = sum(4 * v * (1 - v) * h for v, (_, _, _, h) in zip(u, jumps))
    twist = sum(np.sin(np.pi * v) * d for v, (_, _, d, _) in zip(u, jumps))
    kick = sum(np.sin(np.pi * np.clip(v * 1.5 - 0.25, 0, 1)) * d for v, (_, _, d, _) in zip(u, jumps))
    squat = sum(np.exp(-(((m.t - t) / 0.075) ** 2)) for a, b, _, _ in jumps for t in (a - 0.07, b + 0.07))
    proud = m.c([(0, 0), (2.48, 0), (2.82, 1), (e, 1)])
    lift, z, toes = raking(m, 3.22)
    side = m.c([(0, 0), (0.42, 0), (0.84, 0.12), (1.18, 0.12), (1.62, -0.12), (1.96, -0.12), (2.38, 0.0), (e, 0)])
    m.move(side, air - 0.12 * squat + 0.09 * proud, 0).bend("Pelvis", turn=-44 * twist + 24 * proud, tilt=22 * twist).torso(turn=62 * twist, tilt=-30 * twist, nod=-14 * proud + 8 * squat, eyes=0.5)
    fly = np.abs(twist)
    home.arm(m, "L", np.array([0.12, 0.10, -0.06]) * fly[:, None])
    home.arm(m, "R", np.array([-0.12, 0.10, -0.06]) * fly[:, None])
    neck, chest = chest_space(m)
    for s, x in (("L", 1), ("R", -1)):  # chest out, fists low and wide
        fist = neck + home.a * np.einsum("nij,i->nj", chest, [0.36 * x, -0.36, 0.06])
        m.reach(s, fist, w=proud, elbow=(x, 0.2, -0.5), fingers=(-0.15 * x, -0.9, 0.4), palm=(-0.9 * x, 0, -0.4))
    m = shiver(m, 0.6 * proud, 12.0, 0.7, 0.7, 0.4)
    m.look(yaw=0, pitch=-9 * proud, tilt=0, w=0.8)
    wide = m.c([(0, 0), (1.96, 0), (2.38, 0.08), (e, 0.08)])
    k = home.k
    f = {}
    for s, x in (("L", 1), ("R", -1)):
        g = home.feet[s].pick([0] * m.n)
        out = np.clip(kick * x, 0, 1)
        g.x, g.z, g.lift = g.x + side + k * (0.42 * x * out - 0.10 * twist + x * wide), g.z - k * 0.16 * fly, air * 0.95 + k * (0.16 * out + 0.10 * fly)
        g.pitch, g.yaw = g.pitch + 34 * fly - 12 * squat - 4 * proud, g.yaw - 40 * DEG * twist
        if s == "R":
            g.lift, g.z, g.pitch = g.lift + lift, g.z + z, g.pitch + toes
        f[s] = g
    m.set_feet(f)
    keys = [(0, "half"), (2.5, "half"), (2.8, "fist"), (e, "fist")]
    return m.hands(keys, keys)


def holding(m, t, w):
    """Chest out, and every hair on it trembling. He is ready for the next one."""
    a = 2 * np.pi * 11 * t
    m.torso(nod=0.8 * w * np.sin(a), tilt=0.7 * w * np.sin(1.27 * a), eyes=0.3).bend("Head", turn=w * snaps(m, (m.seconds - 2.9, 20.0), (m.seconds - 2.0, -20.0), (m.seconds - 1.3, 0.0), quick=0.08))


def sig():
    """BOTH BARRELS: one leap, half round in the air and down onto his hands, and everything he has goes out behind him, heels first."""
    e, hit = 80 / 60, 28 / 60
    m = home(e)
    k, went = home.k, travels(m, 0.40, hit)
    over = m.c([(0, 0), (0.08, 0.16), (0.20, 0.55), (0.30, 0.86), (hit, 1), (0.56, 0.95), (0.74, 0.45), (0.98, 0), (e, 0)])  # how far his head is down
    out, fly = swell(m, (0.36, 0), (hit, 1), (0.53, 0.95), (0.66, 0)), bump(m, 0.07, 0.19, 0.64, 0.74)
    m.bend("Bip01", nod=96 * over).torso(nod=22 * over - 12 * out, eyes=0.2)
    m.look(yaw=0, pitch=80 * over, tilt=0, w=1 - 0.6 * over)
    m.turn([(0, 0), (0.07, 8), (0.27, -172), (hit, -180), (0.68, -182), (0.96, -352), (1.04, -360), (e, -360)])
    m.move(0, m.c([(0, 0), (0.07, -0.10), (0.18, 0.06), (0.30, -0.06), (hit, 0.12), (0.56, 0.08), (0.72, -0.22), (0.90, -0.04), (1.08, 0), (e, 0)]),
           m.c([(0, 0), (0.07, -0.06), (0.30, 0.64), (hit, 0.62), (0.56, 0.60), (0.72, 0.50), (0.98, 0.06), (1.08, 0), (e, 0)]))
    hips, f = m.pos("Pelvis"), {}
    for s, x, z, yaw in (("L", 0.12, 0.18, 4), ("R", -0.16, -0.14, -30)):
        g = told(m, k, x=[(0, x), (0.09, x), (0.25, -0.75 * x), (0.80, -0.75 * x), (0.97, x), (e, x)], z=[(0, z), (0.09, z), (0.68, 0.56), (0.80, 0.56), (0.97, z), (e, z)],
                 lift=[(0, 0), (0.80, 0), (0.88, 0.10), (0.97, 0), (e, 0)], yaw=[(0, yaw), (0.07, yaw), (0.27, -174), (0.76, -182), (0.97, yaw - 360), (e, yaw - 360)],
                 pitch=[(0, 6), (0.08, 34), (0.20, 40), (0.34, 24), (hit, 62), (0.54, 58), (0.70, 12), (e, 6 if s == "L" else 12)])
        g.z = g.z + fly * (hips[:, 2] + k * (-0.10 + 0.72 * out) - g.z)
        g.lift = g.lift + fly * (hips[:, 1] + k * (-0.44 + 0.46 * out) - g.lift)
        g.knee = (1 - fly)[:, None] * g.knee + fly[:, None] * np.array([0.0, -0.9, -0.45])
        f[s] = g
    m.set_feet(f)
    for s, x in (("L", 1), ("R", -1)):  # both hands flat on the ground, and there they stay until his feet are down again
        m.reach(s, np.stack([np.full(m.n, -0.19 * x), np.full(m.n, 0.09), 0.58 - went], -1), w=bump(m, 0.17, 0.28, 0.62, 0.78), elbow=(-x, 0.3, 0.6), fingers=(0.15 * x, -0.2, -1), palm=(0, -1, -0.1))
    keys = [(0, "half"), (0.2, "open"), (0.8, "open"), (e, "half")]
    return soften(m, 0.7).event(hit, "hit").hands(keys, keys)
