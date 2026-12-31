"""Billy, the counter-puncher: up on his toes, hands high, never in the same place twice."""

from styles.kit import *

home = Stance(
    body("billy"),
    hip=(0.0, 0.945, 0.0),
    pelvis=(4, -36, 0),
    feet={
        "L": Foot(x=0.10, z=0.20, yaw=np.radians(-12), pitch=20, knee=(0.1, 0, 1)),
        "R": Foot(x=-0.15, z=-0.20, yaw=np.radians(-46), pitch=30, knee=(-0.5, 0, 0.9)),
    },
    back=(9, 5, 0),
    left=((0.265, 0.050, 0.155), (0.62, -0.75, 0.25), (-0.85, -0.45, -0.30)),
    right=((-0.010, 0.030, 0.205), (-0.40, -0.75, 0.55), (0.35, -0.70, -0.62)),
    face=(0, 9, 0),
)


def bouncing(m, times, k=1.0):
    """Both heels kiss the ground and he is up again. Every few bounces the feet switch places a little, in and out."""
    a = around(m, times)
    air = np.clip(np.sin(a), 0, 1) ** 0.8
    down = np.clip(-np.sin(a), 0, 1)
    m.move(waves(m, (0.045, 1, 0.0), (0.020, 2, 0.3)) * k, k * (0.032 * air - 0.030 * down), waves(m, (0.035, 1, 0.25), (0.02, 3, 0.0)) * k)
    m.torso(nod=2.5 * k * np.sin(a - 0.9), tilt=waves(m, (4.0, 1, 0.5), (2.5, 2, 0.8)) * k, turn=waves(m, (5, 2, 0.1)) * k, eyes=0.5)
    for s, x in (("L", 1), ("R", -1)):
        m.bend(f"{s} Clavicle", tilt=3 * x * k * np.sin(a - 0.6))
    roll = lambda p: np.stack([0.012 * np.sin(a / times * 4 + p), 0.020 * np.sin(a - 0.8 + p * 0.2), 0.030 * np.sin(a / times * 3 + p)], -1) * k
    home.finish(m, roll(0.0), roll(2.0))
    return a, air, down


def stance():
    m = home(3.2)
    a, air, down = bouncing(m, 7)
    flick = pulse(m, 1.95, 0.07, 0.0, 0.16) + 0.8 * pulse(m, 2.22, 0.06, 0.0, 0.16)
    home.arm(m, "L", np.array([-0.05, 0.02, 0.17]) * flick[:, None] + np.stack([0 * a, 0.018 * np.sin(a - 0.8), 0.02 * np.sin(a / 7 * 3)], -1))
    dance = waves(m, (0.045, 1, 0.25))
    home.planted(m, L=dict(lift=0.024 * air, pitch=8 * air - 14 * down, z=dance), R=dict(lift=0.024 * air, pitch=8 * air - 14 * down, z=dance))
    return close(m)


def walk():
    m = home(1.6)
    n = 4
    a, air, down = bouncing(m, n, 0.8)
    f = {"L": (home.feet["L"], 0.0), "R": (home.feet["R"], 0.40)}
    return close(gait(m, n, 1.94, f, duty=0.52, lift=0.06, heel=6, toe=0).hands("fist", "fist"))


def taunt():
    """Four punches at nothing, too fast to count, a slip, and a glove that says: come on, then."""
    e = 2.6
    m = home(e)
    b = 2 * np.pi * m.t / 0.325
    air, down = np.clip(np.sin(b), 0, 1) ** 0.8, np.clip(-np.sin(b), 0, 1)
    slip = swell(m, (1.05, 0), (1.25, 1), (1.48, 0))
    turn = swell(m, (0.22, 0), (0.32, -18), (0.44, 24), (0.56, -18), (0.70, 26), (0.90, 0))
    m.move(0.12 * slip, 0.026 * air - 0.024 * down - 0.15 * slip, 0.03).bend("Pelvis", turn=0.4 * turn).torso(turn=0.6 * turn, nod=6 * slip, tilt=-14 * slip, eyes=0.7)
    l, r = home.row("L"), home.row("R")
    out_l, out_r = (home.a * np.array((0.10, 0.05, 0.60)), (0.8, -0.8, 0), (-0.3, -0.9, 0)), (home.a * np.array((0.04, 0.05, 0.60)), (-0.8, -0.8, 0), (0.3, -0.9, 0))
    arm(m, "L", [(0, *l), (0.22, *l), (0.31, *out_l), (0.42, *l), (0.50, *l), (0.58, *out_l), (0.72, *l), (1.5, *l), (1.72, (0.20, -0.10, 0.46), (0.7, -1, 0), (-0.2, 1, 0.1)), (1.85, (0.20, -0.02, 0.36), (0.7, -1, 0), (-0.2, 0.2, -1)),
                 (1.98, (0.20, -0.10, 0.46), (0.7, -1, 0), (-0.2, 1, 0.1)), (2.11, (0.20, -0.02, 0.36), (0.7, -1, 0), (-0.2, 0.2, -1)), (2.24, (0.20, -0.10, 0.44), (0.7, -1, 0), (-0.2, 1, 0.1)), (e, *l)])
    arm(m, "R", [(0, *r), (0.34, *r), (0.45, *out_r), (0.56, *r), (0.60, *r), (0.70, *out_r), (0.88, *r), (1.5, *r), (1.8, (-0.16, -0.30, 0.22), (-0.8, -0.6, -0.3), (0.8, 0, -0.5)), (2.25, (-0.16, -0.30, 0.22), (-0.8, -0.6, -0.3), (0.8, 0, -0.5)), (e, *r)])
    m.look(yaw=0, pitch=7 - 8 * bump(m, 1.5, 1.75, 2.1, 2.4), tilt=8 * bump(m, 1.5, 1.75, 2.1, 2.4))
    w = 1 - 0.8 * slip
    home.planted(m, L=dict(lift=0.022 * air * w, pitch=8 * air - 14 * down), R=dict(lift=0.022 * air * w, pitch=8 * air - 14 * down))
    return m.hands([(0, "fist"), (1.5, "fist"), (1.7, "open"), (1.85, "half"), (1.98, "open"), (2.11, "half"), (2.24, "open"), (e, "fist")], "fist")


def win():
    """Straight up off the ground, knees to his chest. Then he cannot stop: left fist, right fist, left, right, and one last yes."""
    e = 3.8
    m = home(e)
    squat = swell(m, (0.35, 0), (0.62, 1), (0.80, 0)) + 0.8 * swell(m, (1.30, 0), (1.42, 1), (1.72, 0)) + 0.55 * swell(m, (2.98, 0), (3.14, 1), (3.28, 0))
    air = np.clip((m.t - 0.80) / 0.56, 0, 1)
    fly = 4 * air * (1 - air)
    open_ = m.c([(0, 0), (0.55, -0.3), (0.85, 1), (2.95, 1), (3.14, 0.2), (3.34, 1.1), (e, 1)])
    b = 2 * np.pi * (m.t - 1.76) / 0.62
    beat = bump(m, 1.70, 1.88, 2.88, 3.04)
    left, right = beat * np.clip(np.sin(b), 0, 1), beat * np.clip(-np.sin(b), 0, 1)
    small = 0.8 * (left + right) + 1.6 * np.sin(np.pi * np.clip((m.t - 3.26) / 0.24, 0, 1))
    m.move(0.02 * (left - right), -0.24 * squat + 0.46 * fly + 0.035 * small + 0.03 * np.clip(open_, 0, 1), 0.0)
    m.bend("Pelvis", turn=22 * np.clip(open_, 0, 1) + 9 * (right - left)).torso(nod=24 * squat - 13 * np.clip(open_, 0, 1) + 10 * fly, turn=8 * np.clip(open_, 0, 1) + 15 * (right - left), tilt=7 * (left - right), eyes=0.6)
    for s, x, pump in (("L", 1, left), ("R", -1, right)):
        row = lambda t, w, b, p: (t, home.a * np.array((w[0] * x, w[1], w[2])), (b[0] * x, *b[1:]), (p[0] * x, *p[1:]))
        high, mid, home_ = ((0.36, 0.38, 0.10), (0.9, -0.1, 0.1), (-0.5, 0.0, -0.9)), ((0.37, 0.20, 0.17), (0.9, -0.5, 0.0), (-0.5, 0.0, -0.9)), ((0.29, -0.33, 0.15), (0.6, -0.2, -0.9), (-0.8, 0.5, 0.3))
        rows = [row(0.52, (0.33, -0.42, -0.16), (0.7, 0.2, -0.8), (-0.8, 0, 0.4)), row(0.69, (0.42, -0.26, 0.18), (0.8, -0.3, -0.6), (-0.8, 0, -0.2)), row(0.84, (0.40, 0.18, 0.26), (0.9, -0.4, 0.0), (-0.6, 0, -0.8)), row(1.02, *high), row(1.36, *high), row(1.80, *mid), row(2.90, *mid), row(3.12, *home_)]
        last = [row(3.36, (0.20, 0.50, 0.12), (0.9, -0.1, 0.3), (-0.4, 0, -0.9)), row(e, (0.21, 0.48, 0.12), (0.9, -0.1, 0.3), (-0.4, 0, -0.9))] if s == "R" else [row(e, *home_)]
        arm(m, s, [(0, *home.row(s)), *rows, *last], carry=np.stack([-0.05 * x * pump, 0.17 * pump, -0.03 * pump], -1))
    m.look(yaw=0, pitch=9 + 6 * squat - 20 * np.clip(open_, 0, 1), tilt=0)
    lift = 0.60 * fly ** 0.9 + 0.035 * small
    toes = 26 * np.sin(np.pi * air) ** 0.5 * (air > 0)
    wide = np.clip(open_, 0, 1)
    home.planted(m, L=dict(lift=lift, pitch=toes - 16 * np.clip(squat, 0, 1), yaw=6, z=-0.08 * wide), R=dict(lift=lift, pitch=toes - 18 * np.clip(squat, 0, 1), z=0.10 * wide, yaw=20 * wide))
    return m.hands("fist", "fist")


def sig():
    """NOW YOU DON'T: under everything on the way in, and then three at once: a left to the body, a right underneath, and a left
    that he brings all the way up from his shoes."""
    e, one, two, three = 76 / 60, 24 / 60, 33 / 60, 45 / 60
    m = home(e)
    went = travels(m, 0.72, one)
    duck = swell(m, (0.09, 1), (0.30, 1), (one, 0.72), (two, 0.45), (0.66, 0.75), (three, 0.0))
    g1, g2 = swell(m, (0.30, 0), (one, 1), (0.47, 0)), swell(m, (0.45, 0), (two, 1), (0.63, 0.1), (0.7, 0))
    l3, g3 = swell(m, (0.56, 0), (0.66, 1), (three, 0)), swell(m, (0.66, 0), (three, 1), (0.88, 0.9), (1.10, 0.1))
    fly = np.sin(np.pi * np.clip((m.t - 0.71) / 0.24, 0, 1))
    m.move(0.10 * swell(m, (0.12, 1), (0.28, -0.6), (one, 0.3), (0.6, 0)), -0.30 * duck + 0.10 * fly, 0.06 * duck + 0.10 * g3)
    m.bend("Pelvis", turn=-22 * g1 + 26 * g2 + 14 * l3 - 34 * g3).torso(nod=20 * duck - 14 * g3, turn=-26 * g1 + 34 * g2 + 20 * l3 - 40 * g3, tilt=-10 * g1 + 6 * g2 + 6 * g3, eyes=0.8)
    m.bend("L Clavicle", tilt=-16 * g3, turn=-6 * g1).bend("R Clavicle", tilt=8 * g2, turn=6 * g2)
    k = home.a
    l, r = home.row("L"), home.row("R")
    row = lambda t, w, b, p: (t, k * np.array(w), b, p)
    arm(m, "L", [(0, *l), row(0.12, (0.20, 0.00, 0.20), (0.6, -0.8, 0.2), (-0.8, -0.3, -0.5)), row(0.28, (0.34, -0.26, 0.14), (0.9, -0.5, -0.6), (-0.7, 0.4, 0)), row(one, (0.10, -0.12, 0.56), (0.95, -0.3, -0.3), (-0.4, 0.3, -0.8)),
                 row(0.50, (0.22, 0.02, 0.24), (0.7, -0.8, 0), (-0.8, -0.3, -0.5)), row(0.65, (0.34, -0.46, 0.10), (0.7, -0.4, -0.8), (-0.4, 0.8, 0.2)), row(0.70, (0.26, -0.24, 0.42), (0.7, -0.9, -0.4), (-0.2, 0.7, -0.7)),
                 row(three, (0.10, 0.22, 0.56), (0.6, -1, 0.1), (-0.1, 0.1, -1)), row(0.82, (0.06, 0.56, 0.28), (0.7, -0.6, 0.5), (-0.2, 0, -1)), row(0.95, (0.12, 0.50, 0.20), (0.7, -0.6, 0.5), (-0.4, 0, -1)), (e, *l)])
    arm(m, "R", [(0, *r), row(0.34, (0.00, 0.02, 0.20), (-0.5, -0.8, 0.3), (0.4, -0.6, -0.6)), row(0.455, (-0.19, -0.23, 0.22), (-0.6, -0.8, -0.4), (0.4, 0.8, 0)), row(two, (0.02, 0.06, 0.55), (-0.5, -1, 0.0), (0.1, 0.3, -1)),
                 row(0.60, (0.02, 0.16, 0.44), (-0.5, -1, 0.2), (0.2, 0.2, -1)), row(0.70, (-0.04, 0.02, 0.22), (-0.5, -0.8, 0.4), (0.4, -0.6, -0.6)), (e, *r)])
    land(m, "L", (0.10, 1.05, 0.74), one, 0.09, 0.08)
    land(m, "R", (-0.02, 1.46, 0.74), two, 0.09, 0.09)
    land(m, "L", (0.02, 1.52, 0.72), three, 0.07, 0.09)
    m.look(yaw=0, pitch=4 - 10 * duck, tilt=0, w=0.95)
    footwork(m, home, went, L=[(0.04, 0.17, 0.16, 0.42, -4, 14, 0.04), (0.22, 0.36, 0.12, 0.88, -8, 8, 0.05), (0.70, 0.95, 0.10, 0.90, -12, 18, 0.10)], R=[(0.12, 0.26, -0.18, 0.26, -36, 26, 0.04), (0.33, 0.46, -0.14, 0.58, -36, 26, 0.03), (0.71, 0.97, -0.14, 0.50, -44, 28, 0.10)])
    return soften(m, 0.7).event(one, "hit").event(two, "hit2").event(three, "hit3").hands("fist", "fist")
