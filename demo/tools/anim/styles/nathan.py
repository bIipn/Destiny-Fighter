"""Nathan, long and loose: the hands hang low, the hips lead, and everything above them arrives a little late."""

from styles import beast
from styles.kit import *

home = Stance(
    body("nathan"),
    hip=(0.0, 0.955, 0.035),
    pelvis=(-9, -30, 0),
    feet={
        "L": Foot(x=0.12, z=0.25, yaw=np.radians(-6), knee=(0.1, 0, 1)),
        "R": Foot(x=-0.15, z=-0.20, yaw=np.radians(-48), pitch=8, knee=(-0.5, 0, 0.9)),
    },
    back=(9, 4, 0),
    left=((0.27, -0.46, 0.20), (0.55, -0.6, -0.8), (-0.9, -0.1, -0.35)),
    right=((-0.10, -0.27, 0.25), (-0.75, -0.8, -0.3), (0.75, 0.0, -0.6)),
    face=(0, 0, 3),
    hands=("loose", "loose"),
)
way = beast.Way(
    home,
    guard=beast.behind(  # one long arm across him, the other glove at his cheek
        home,
        left=((-0.02, -0.12, 0.25), (0.8, -0.7, 0.0), (-0.3, 0.0, -1.0)),
        right=((-0.09, 0.05, 0.20), (-0.5, -1.0, 0.2), (0.7, -0.2, -0.6)),
        hip=(0.0, 0.925, 0.0),
        back=(16, 10, 0),
        face=(0, 12, 0),
        fingers=("fist", "fist"),
    ),
    rise=0.75,
    kick=0.85,
    knock=0.25,
    follow=0.6,
    lag=0.03,
    slow=4.0,
    load=1.1,
    clear=True,
)
LATE = [B[f"{s} {b}"] for s in "LR" for b in ("UpperArm", "Forearm", "Hand")]


def loose(m, bounces, k=1.0):
    """Down and up on soft knees; belly, shoulders and arms follow when they get round to it."""
    b = around(m, bounces)
    down = 0.5 - 0.5 * np.cos(b)
    m.move(waves(m, (0.030, 1, 0.1)) * k, -0.040 * k * down**1.3, waves(m, (0.018, 1, 0.4)) * k)
    behind = 0.5 - 0.5 * np.cos(b - 1.1)
    m.torso(nod=k * (5 * behind - 2.5), tilt=waves(m, (3.0, 1, 0.55)) * k, turn=waves(m, (4, 1, 0.2)) * k, eyes=0.5)
    for s, x in (("L", 1), ("R", -1)):
        m.bend(f"{s} Clavicle", tilt=-5 * x * k * (0.5 - 0.5 * np.cos(b - 1.7)) + 2 * x)
    swing = lambda p, x: np.stack([0.030 * x * np.sin(b / 1 - p), -0.035 * np.cos(b - 1.9 - p), 0.045 * np.sin(b / bounces - p)], -1) * k
    home.finish(m, swing(0.0, 1), swing(0.7, -1))
    return m.late(LATE, 0.09, wrap=True)


def stance():
    m = loose(home(3.6), 4)
    m.look(yaw=waves(m, (4, 1, 0.3)), pitch=0, tilt=3 + waves(m, (3, 1, 0.0)), w=0.8)
    return close(home.planted(m))


def walk():
    m = home(2.0)
    n = 2
    a = around(m, n)
    m.move(0.028 * np.sin(a + 0.4), -0.018 - 0.020 * np.cos(2 * a), 0.03)
    m.bend("Pelvis", turn=9 * np.cos(a), tilt=4 * np.sin(a + 0.4)).torso(turn=-12 * np.cos(a - 0.35), tilt=-5 * np.sin(a - 0.2), nod=3 * np.cos(2 * a - 0.8), eyes=0.75)
    for s, x in (("L", 1), ("R", -1)):
        m.bend(f"{s} Clavicle", tilt=-4 * x * np.cos(2 * a - 1.0))
    home.finish(m, np.stack([0.02 * np.sin(a), 0.03 * np.cos(2 * a - 1.2), -0.10 * np.cos(a - 0.5)], -1), np.stack([-0.02 * np.sin(a), 0.03 * np.cos(2 * a - 1.2), 0.10 * np.cos(a - 0.5)], -1))
    m.late(LATE, 0.07, wrap=True)
    f = home.feet["L"].copy(), home.feet["R"].copy()
    f[0].z, f[1].z, f[0].x, f[1].x, f[1].yaw = f[0].z * 0 + 0.08, f[1].z * 0 + 0.02, f[0].x * 0.8, f[1].x * 0.7, f[1].yaw * 0.5
    gait(m, n, 1.70, {"L": (f[0], 0.0), "R": (f[1], 0.5)}, duty=0.60, lift=0.07, heel=30, toe=14)
    return close(m)


def taunt():
    """LAST CALL: he reaches up for the bell rope over the bar, rings it twice, and points at who is paying."""
    e = 2.6
    m = home(e)
    high = m.c([(0, 0), (0.42, 1), (0.60, 0.25), (0.85, 1), (1.03, 0.2), (1.30, 0.35), (2.0, 0.35), (e, 0)])
    pull = swell(m, (0.44, 0), (0.62, 1), (0.84, 0), (1.05, 1), (1.35, 0.2), (2.0, 0.2))
    m.move(-0.02 * high, 0.055 * high - 0.05 * pull, 0.02).torso(nod=-9 * high + 8 * pull, tilt=9 * high, eyes=0.5)
    m.bend("R Clavicle", tilt=16 * high)
    l, r = home.row("L"), home.row("R")
    arm(m, "R", [(0, *r), (0.40, (-0.17, 0.60, 0.22), (-0.9, -0.2, 0.4), (0.7, 0, 0.6)), (0.62, (-0.12, 0.18, 0.30), (-0.9, -0.7, 0.0), (0.7, 0, 0.6)), (0.84, (-0.17, 0.60, 0.22), (-0.9, -0.2, 0.4), (0.7, 0, 0.6)),
                 (1.05, (-0.12, 0.14, 0.30), (-0.9, -0.7, 0.0), (0.7, 0, 0.6)), (1.38, (0.12, -0.02, 0.52), (-0.7, -0.9, 0.1), (0.7, -0.7, 0.0)), (1.48, (0.10, 0.04, 0.60), (-0.7, -0.9, 0.1), (0.7, -0.7, 0.0)),
                 (1.95, (0.10, 0.03, 0.58), (-0.7, -0.9, 0.1), (0.7, -0.7, 0.0)), (e, *r)])
    arm(m, "L", [(0, *l), (0.5, (0.22, -0.40, 0.06), (1, 0, -0.5), (-0.3, -0.5, -0.8)), (1.9, (0.22, -0.40, 0.06), (1, 0, -0.5), (-0.3, -0.5, -0.8)), (e, *l)])
    m.look(yaw=-10 * swell(m, (0.3, 1), (1.05, 1), (1.3, 0)), pitch=-18 * high * (m.t < 1.2) + 2, tilt=3, w=0.85)
    home.planted(m, L=dict(pitch=16 * high * (1 - pull)), R=dict(pitch=22 * high * (1 - pull)))
    return m.hands([(0, "loose"), (0.5, "half"), (1.9, "half"), (e, "loose")], [(0, "loose"), (0.35, "open"), (0.44, "fist"), (1.15, "fist"), (1.38, "point"), (2.0, "point"), (e, "loose")])


def win():
    """Two hops with both arms in the air, and then he dances like the tube man outside a car lot: the wave starts in his knees and
    comes out of his fingers. Then the longest arms in the county, as wide as they go."""
    e = 4.0
    m = home(e)
    up = m.c([(0, 0), (0.45, 1), (e, 1)])
    hops = [(0.55, 0.93), (1.03, 1.41)]
    air = sum(np.sin(np.pi * np.clip((m.t - a) / (b - a), 0, 1)) for a, b in hops)
    squat = sum(np.exp(-(((m.t - t) / 0.07) ** 2)) for t in (0.50, 0.98, 1.46))
    dance = bump(m, 1.45, 1.72, 3.00, 3.30)
    wide = m.c([(0, 0), (3.02, 0), (3.36, 1.06), (3.55, 1), (e, 1)])
    a = 2 * np.pi * (m.t - 1.45) / 0.78
    wave = lambda late: dance * np.sin(a - late)  # one swing, and the further up his body, the later it comes
    m.move(0.085 * wave(0.0), 0.11 * air - 0.07 * squat + 0.02 * up - dance * (0.05 + 0.03 * np.cos(2 * a)), 0)
    m.bend("Pelvis", tilt=-9 * wave(0.3), turn=9 * wave(0.1))
    m.torso(nod=-10 * up + 6 * squat + 7 * wave(1.6) - 5 * wide, tilt=21 * wave(0.8), eyes=0.4)
    flap = np.concatenate([np.zeros(6), air])[: m.n]
    l, r = home.row("L"), home.row("R")
    left, right = np.sin(a - 1.7), np.sin(a - 2.3)
    for s, x, start, swing, falls in (("L", 1, l, left, np.clip(left, 0, 1)), ("R", -1, r, right, np.clip(-right, 0, 1))):
        row = lambda t, w, b, p: (t, (w[0] * x, *w[1:]), (b[0] * x, *b[1:]), (p[0] * x, *p[1:]))
        high, out = ((0.36, 0.53, 0.06), (0.9, 0.0, -0.3), (-0.6, 0.0, 0.8)), ((0.72, 0.13, 0.06), (0.3, -0.9, -0.4), (0.0, 0.5, 0.9))
        arm(m, s, [(0, *start), row(0.42, (0.42, 0.30, 0.20), (0.9, -0.5, -0.2), (-0.6, 0.0, 0.8)), row(0.72, *high), row(3.02, *high), row(3.36, *out), row(e, *out)],
            carry=np.stack([0.10 * x * flap + dance * (0.20 * swing + 0.12 * x * falls), -0.14 * flap - 0.42 * dance * falls, 0.10 * dance * np.sin(2 * a - x)], -1))
    m.late(LATE, 0.05 * dance)
    m.look(yaw=16 * wave(1.4), pitch=-12 * up - 6 * wide, tilt=-10 * wave(1.2), w=0.85)
    lift = 0.085 * air
    home.planted(m, L=dict(lift=lift, pitch=30 * air + 12 * dance * np.clip(np.sin(a), 0, 1), yaw=6 * up, z=-0.12 * up, x=0.05 * up), R=dict(lift=lift * 0.9, pitch=34 * air + 12 * dance * np.clip(-np.sin(a), 0, 1), z=0.12 * up, yaw=24 * up, x=-0.04 * up))
    return m.hands([(0, "loose"), (0.4, "splay"), (e, "splay")], [(0, "loose"), (0.4, "splay"), (e, "splay")])


def holding(m, t, w):
    """The arms stay out there and go up and down like the wings of something that is far too happy to land."""
    a = 2 * np.pi * t / 1.3
    m.move(0.030 * w * np.sin(a)).torso(tilt=-7 * w * np.sin(a), eyes=0.6)
    for s, x in (("L", 1), ("R", -1)):
        m.reach(s, m.pos(f"{s} Hand") + w[:, None] * np.stack([0 * a, 0.10 * x * np.sin(a + 0.5), 0 * a], -1))


def sig():
    """LAST CALL: the right hand goes all the way back behind him, comes over the top like the arm of a mill, and takes him with it."""
    e, hit = 84 / 60, 36 / 60
    m = home(e)
    went = travels(m, 0.68, hit)
    load = swell(m, (0.16, 0.8), (0.32, 1), (0.48, 0.5), (hit, 0))
    go = swell(m, (0.38, 0), (0.50, 0.5), (hit, 1), (0.74, 1.15), (1.05, 0.3))
    m.move(-0.05 * load + 0.06 * go, -0.05 * load - 0.10 * go, -0.08 * load + 0.20 * go)
    m.bend("Pelvis", turn=-20 * load + 34 * go, nod=-6 * load + 10 * go)
    m.torso(turn=-34 * load + 46 * go, nod=-14 * load + 26 * go, tilt=16 * load - 20 * go, eyes=0.7)
    m.bend("R Clavicle", tilt=14 * go + 10 * load, turn=-10 * load + 8 * go)
    r, l = home.row("R"), home.row("L")
    arm(m, "R", [
        (0, *r),
        (0.12, (-0.26, -0.50, 0.16), (-0.6, -0.4, -0.8), (0.7, 0.2, -0.5)),
        (0.24, (-0.36, -0.46, -0.24), (-0.7, 0.3, -0.7), (0.4, 0.5, 0.6)),
        (0.36, (-0.52, 0.06, -0.36), (-0.5, 0.3, -0.8), (0.3, -0.2, 0.9)),
        (0.47, (-0.40, 0.52, -0.02), (-0.9, 0.4, -0.3), (0.2, -0.6, 0.7)),
        (0.54, (-0.22, 0.44, 0.40), (-0.9, 0.5, -0.1), (0.2, -0.9, 0.2)),
        (hit, (-0.02, 0.12, 0.64), (-0.8, 0.7, 0.0), (0.2, -0.9, -0.3)),
        (0.70, (0.16, -0.30, 0.46), (-0.8, 0.6, 0.2), (0.3, -0.6, -0.7)),
        (0.84, (0.22, -0.50, 0.18), (-0.8, 0.0, 0.5), (0.5, -0.2, -0.8)),
        (1.08, (0.02, -0.40, 0.26), (-0.8, -0.7, 0.0), (0.7, 0, -0.6)),
        (e, *r),
    ], through=((-0.02, 1.60, 1.07), hit, 0.10, 0.10))
    arm(m, "L", [(0, *l), (0.28, (0.34, -0.10, 0.40), (0.8, -0.6, -0.2), (-0.7, -0.6, 0)), (0.46, (0.36, -0.20, 0.30), (0.9, -0.5, -0.4), (-0.7, -0.6, 0)), (hit, (0.40, -0.36, -0.10), (0.9, 0, -0.6), (-0.6, 0, -0.8)), (0.84, (0.46, -0.20, -0.14), (0.9, 0, -0.6), (-0.6, -0.4, -0.6)), (e, *l)])
    m.look(yaw=0, pitch=6 * go, tilt=0, w=0.85)
    footwork(m, home, went, L=[(0.20, 0.44, 0.13, 1.02, -4, 0, 0.09)], R=[(0.48, 0.80, -0.10, 0.72, 0, 20, 0.05), (0.98, 1.24, -0.15, 0.50, -48, 8, 0.04)], pitch_R=14 * bump(m, 0.38, 0.50, 0.5, 0.6), z_L=m.c([(0, 0), (1.10, 0), (1.34, -0.09), (e, -0.09)]), lift_L=hop(m, 1.12, 1.33, 0.03))
    return soften(m, 1.0).event(hit, "hit").hands([(0, "loose"), (0.3, "open"), (1.0, "open"), (e, "loose")], [(0, "loose"), (0.2, "fist"), (0.9, "fist"), (e, "loose")])
