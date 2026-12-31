"""The cast between fights. Each one has a way of standing, and something their hands are always doing."""

from crowd import loop
from fighter import on_thigh
from hands import TIPS
from motion import B, UPPER, axes_quat, axis_angle, blur, ease, np, qrot, slerp, unit, wander
from sources import take

TAPE_GAP = 0.90  # Lonnie kneels this far in front of the cooler while he tapes
TAPED = np.array([-0.09, 0.80, 0.50])  # where Boone holds out the hand being taped
WRAPS = 8  # turns of tape in one 6-second loop, the same for both of them
LIPS = (0, 0.03, 0.125)  # from the head joint: left, up, forward


def ring(m, turns, start=0.0):
    """A point going round a circle, this many times over the whole loop."""
    a = 2 * np.pi * (m.t / m.seconds * turns + start)
    return np.sin(a), np.cos(a)


# ---------------------------------------------------------------- Lonnie: sells to the whole lot, never still, always leaning in
def lonnie(name, start, seconds, hands=("open", "open"), k=1.15, nod=4, mirror=False):
    def edit(m):
        m.bigger(k, UPPER, wrap=True).torso(nod=nod, eyes=0.8)

    return loop(name, start, seconds, hands=hands, mirror=mirror, edit=edit, who="lonnie")


def working_the_lot(name, start, seconds, left="open", right="open", rooted=True, fade=0.45, nod=3, k=1.0):
    """The big ones, from a man directing traffic: beckoning, sweeping, both arms up.
    Rooted keeps both boots on the bumper he is standing on."""
    m = take(name, "lonnie", fps=30)
    a, d = m.find_loop(start, seconds, 0.4)
    m = m.cut(a, min(a + d + fade + 0.1, m.seconds)).loop(d, fade).face(0, "Pelvis").center()
    m.bigger(k, UPPER, wrap=True).torso(nod=nod, eyes=0.8)
    strong_wrists(m).hands(left, right).level()
    return stay(m) if rooted else m.tread()


def lonnie_rules():
    """Barn rules, one for each side of the lot, with a finger on whoever needs to hear it."""
    left = [
        (1.25, "open"),
        (1.5, "point"),
        (2.0, "point"),
        (2.25, "open"),
        (3.05, "open"),
        (3.3, "point"),
        (4.15, "point"),
        (4.45, "open"),
    ]
    return working_the_lot(
        "cmu/14_24", 17.9, 5.1, left=left, right=[(0, "point"), (0.7, "point"), (1.0, "open"), (4.6, "open"), (4.9, "point")]
    )


def strong_wrists(m, k=0.55):
    """The recordings let the hands droop. A man who means it holds them up."""
    for s in "LR":
        h = B[f"{s} Hand"]
        m.rot[:, h] = slerp(m.rot[:, h], np.broadcast_to(m.rig.rest[h], (m.n, 4)), np.full(m.n, k))
    return m


def stay(m, gap=0.135, out=11):
    """Both boots pinned side by side, the body swaying over them."""
    f = m.feet()
    mid = np.stack([0.5 * (f["L"].x + f["R"].x), 0 * f["L"].x, 0.5 * (f["L"].z + f["R"].z)], -1)
    m.hip = m.hip - blur(mid, 0.3 * m.fps, True)
    m.hip[:, 1] -= 0.012
    for s, k in (("L", 1), ("R", -1)):
        g = f[s]
        g.x[:], g.z[:], g.yaw[:], g.pitch[:], g.roll[:], g.lift[:] = gap * k, 0.06, out * k * np.pi / 180, 0, 0, 0
        g.knee[:] = unit(np.array([0.22 * k, 0.1, 1.0]))
    return m.set_feet(f)


def kneel(m, hip=0.475, lean=16):
    """Down on the right knee, left foot forward."""
    f = m.feet()
    m.hip = m.hip + [0, hip - m.hip[:, 1].mean(), 0]
    for s, x, z, yaw, pitch, knee in (("L", 0.15, 0.30, 0.14, 0, (0.18, 0.5, 1)), ("R", -0.11, -0.40, 0.0, 66, (0, -1, 0.75))):
        f[s].x[:], f[s].z[:], f[s].yaw[:], f[s].pitch[:], f[s].roll[:], f[s].lift[:] = x, z, yaw, pitch, 0, 0
        f[s].knee[:] = unit(np.array(knee, float))
    return m.torso(nod=lean).set_feet(f)


def lonnie_tape():
    """Around and around the knuckles. His left hand holds Boone's wrist, his right carries the roll."""
    m = take("rbx/m_idle_neutral_03", "lonnie", 4.0, 10.7, 30).face(0, "Pelvis").loop(6.0, 0.6)
    m.hip -= [m.hip[0, 0], 0, m.hip[0, 2]]
    kneel(m)
    s, c = ring(m, WRAPS)
    fist = np.array([-TAPED[0], TAPED[1], TAPE_GAP - TAPED[2]])
    m.torso(turn=3 * s, nod=1.5 * c)
    m.reach(
        "L",
        fist + np.array([0.10, -0.015, -0.055]) + 0.006 * np.stack([s, c, s], -1),
        elbow=(0.8, -0.8, -0.2),
        fingers=(-0.75, 0.05, 0.6),
        palm=(0.2, 0.9, 0.3),
    )
    m.reach(
        "R",
        fist + np.stack([-0.115 + 0.012 * s, 0.075 * c + 0.01, -0.045 + 0.075 * s], -1),
        elbow=(-0.8, -0.6, -0.3),
        fingers=np.stack([np.full(m.n, 0.75), -0.45 * c, 0.65 - 0.2 * s], -1),
        palm=np.stack([np.full(m.n, 0.1), -c, -0.7 * s], -1),
    )
    return m.look(yaw=4, pitch=34, w=0.95, tilt=4).hands("grip", "cup")


def lonnie_count():
    """Bills onto the hood, and a licked thumb every so often."""
    m = take("rbx/m_idle_neutral_03", "lonnie", 14.0, 20.7, 30).face(0, "Pelvis").center().loop(6.0, 0.6)
    f = m.feet()
    beat = m.t * 2.5
    k = beat % 1
    n = np.floor(beat)
    lick = m.c([(0, 0), (4.15, 0), (4.5, 1), (4.75, 1), (5.15, 0), (6, 0)])
    peel = ease(k / 0.35) * (1 - ease((k - 0.6) / 0.4))
    m.move(y=-0.02, z=-0.03).torso(nod=17, turn=2.5 * wander(m.n, 30, 0.4, 5, True))
    m.look(yaw=-3 - 7 * peel * (1 - lick), pitch=36 - 14 * lick + 3 * np.cos(2 * np.pi * k), w=0.9)
    stack = np.array([0.07, 1.10, 0.31]) + 0.004 * np.stack([0 * k, np.cos(2 * np.pi * k), 0 * k], -1)
    pile = np.stack([-0.20 - 0.012 * (n % 3), np.full(m.n, 1.075), 0.40 + 0.01 * (n % 2)], -1)
    hand = (
        (stack + [-0.075, 0.035, 0.03]) * (1 - peel[:, None])
        + (pile + [0, 0.07, -0.05]) * peel[:, None]
        + np.stack([0 * k, 0.05 * np.sin(np.pi * peel), 0 * k], -1)
    )
    fingers = np.stack([0.55 - 0.5 * peel, -0.45 + 1.1 * lick, 0.7 - 0.9 * lick], -1)
    hand = hand * (1 - lick[:, None]) + (m.on_head(LIPS) - 0.115 * unit([0.4, 0.65, -0.2])) * lick[:, None]
    m.reach("L", stack, elbow=(0.7, -1, -0.2), fingers=(-0.55, 0.05, 0.8), palm=(-0.25, 0.95, 0.1))
    m.reach(
        "R",
        hand,
        elbow=(-0.75, -0.9, -0.1),
        fingers=fingers,
        palm=np.stack([0.5 + 0 * k, -0.8 + 0.4 * lick, -0.1 - 0.9 * lick], -1),
    )
    return m.hands("cup", "pinch").set_feet(f)


def lonnie_snap():
    """ "Where you go all still, and then..." One snap, and the hand stays up there a while."""
    m = take("rbx/m_idle_neutral_03", "lonnie", 8.0, 10.2, 60).face(0, "Pelvis").center()
    snap = 0.35
    chest = m.pos("Spine2")
    w = m.c([(0, 0), (0.26, 1), (1.25, 1), (1.95, 0), (2.2, 0)])
    pop = m.c([(0, 0), (snap - 0.03, 0), (snap + 0.03, 1), (0.70, 0.4), (2.2, 0)])
    hand = chest + np.stack([-0.20 - 0.015 * pop, 0.05 - 0.045 * pop, np.full(m.n, 0.33)], -1)
    fingers = np.stack([0.35 * np.ones(m.n), 0.85 - 0.5 * pop, 0.55 + 0.3 * pop], -1)
    m.torso(nod=4 * w, turn=-4 * w, eyes=0.8).reach(
        "R", hand, w=w, elbow=(-0.6, -1, -0.1), fingers=fingers, palm=(0.8, 0.2, -0.45)
    ).look(pitch=4, w=0.5 * w)
    return (
        m.hands(
            "relaxed",
            [(0, "relaxed"), (0.24, "snap"), (snap - 0.03, "snap"), (snap + 0.03, "half"), (1.2, "half"), (1.8, "relaxed")],
        )
        .plant()
        .event(snap, "snap")
    )


# ---------------------------------------------------------------- Boone, away from the fight: nothing wasted
def seat(m, height, fold=0, gap=0.16, out=0.36, toe=8):
    """Sit square on something with both soles on the ground."""
    f = m.feet()
    m.hip -= [m.hip[0, 0], 0, m.hip[0, 2]]
    m.move(y=height - m.underside())
    for s, k in (("L", 1), ("R", -1)):
        f[s].x[:], f[s].z[:], f[s].yaw[:], f[s].pitch[:], f[s].roll[:], f[s].lift[:] = (
            gap * k,
            out,
            toe * k * np.pi / 180,
            0,
            0,
            0,
        )
        f[s].knee[:] = unit(np.array([0.32 * k, 0.6, 1.0]))
    return m.torso(nod=fold).set_feet(f)


def boone_sit_tape():
    m = take("rbx/m_sit_table_idle_neutral_01", "boone", 6.0, 12.8, 30).face(0, "Pelvis").loop(6.0, 0.6)
    seat(m, 0.45, fold=10)
    s, c = ring(m, WRAPS, 0.1)
    tug = np.stack([0.004 * s, 0.005 * c, 0.004 * s], -1)
    m.reach("R", TAPED + tug - [0, 0, 0.09], elbow=(-0.8, -0.7, -0.2), fingers=(0.05, 0.08, 1), palm=(0.35, -0.95, 0))
    m.reach("L", np.array([0.13, 0.70, 0.36]), elbow=(0.9, -0.6, -0.3), fingers=(-0.2, -0.05, 1), palm=(-0.45, -0.9, 0))
    return m.look(yaw=3 * wander(m.n, 30, 0.25, 3, True), pitch=12, w=0.8, tilt=0).hands("half", "loose")


def boone_sit_ice():
    m = take("rbx/m_sit_table_idle_neutral_01", "boone", 6.0, 13.8, 30).face(0, "Pelvis").loop(7.0, 0.6)
    seat(m, 0.60, fold=17, out=0.40, gap=0.17)
    m.torso(tilt=-4, turn=3)
    head = m.look(yaw=-6, pitch=20, w=0.9, tilt=-8).pos("Head")
    m.reach("L", head + [0.105, -0.055, 0.055], elbow=(0.75, -1, 0.35), fingers=(-0.05, 0.85, -0.15), palm=(-1, 0, -0.25))
    m.reach("R", on_thigh(m, "R", 0.12, 0.0, 0.105, -0.01), elbow=(-1, 0, -0.4), fingers=(0.35, -0.3, 1), palm=(0.35, 0.95, 0.2))
    return m.hands("cup", "relaxed")


def boone_stand():
    m = take("rbx/m_idle_neutral_03", "boone", 9.0, 15.7, 30).face(0, "Pelvis").center().loop(6.0, 0.6)
    return m.torso(nod=3).look(pitch=5, w=0.8, tilt=0).hands("half", "half").plant()


def boone_rise():
    """Up off the cooler without using his hands. He ends 0.36 m in front of where he sat."""
    sit = boone_sit_tape().cut(0, 0, 60)
    up = boone_stand().cut(0, 0, 60).move(z=0.36)
    n = int(1.5 * 60) + 1
    m = sit.pick([0] * n)
    lean = m.c([(0, 0), (0.45, 1), (0.95, 0.35), (1.5, 0)])
    rise = m.c([(0, 0), (0.35, 0.02), (1.15, 1), (1.5, 1)])
    go = m.c([(0, 0), (0.55, 0.75), (1.0, 1), (1.5, 1)])
    fs, fu = m.feet(), up.pick([0] * n).feet()
    m.mix(up, rise)
    a, b = sit.hip[0], up.hip[0]
    m.hip = np.stack([a[0] + (b[0] - a[0]) * go, a[1] + (b[1] - a[1]) * rise, a[2] + (b[2] - a[2]) * go], -1)
    m.torso(nod=30 * lean, eyes=0.7)
    keep = m.c([(0, 0), (1.0, 0), (1.45, 1), (1.5, 1)])
    return m.set_feet({s: fs[s].mix(fu[s], keep) for s in "LR"})


def boone_walk():
    """Doesn't bounce. Just walks to the middle."""
    one = take("rbx/m_walk_neutral_01", "boone", fps=30)
    n = one.n - 1
    i = np.arange(3 * n + 1)
    m = one.pick(i % n)
    m.hip = m.hip + (i // n)[:, None] * (one.hip[-1] - one.hip[0]) * [1, 0, 1]
    m = m.straighten(0.4).pick(np.arange(n, 2 * n + 1))
    m.root -= m.root[0]
    m.hip[-1], m.rot[-1] = m.hip[0], m.rot[0]
    m.torso(nod=4, eyes=0.5).tread()
    return m.hands("half", "half")


# ---------------------------------------------------------------- Truck, before and after
def barn_door(m, breath=0.25):
    """Two hundred and eighty pounds, standing: feet wide, arms held off his sides by his own back."""
    s = np.sin(2 * np.pi * m.t / m.seconds * max(1, round(m.seconds * breath)))
    f = m.feet()
    for k, sgn in (("L", 1), ("R", -1)):
        f[k].x += 0.075 * sgn
        f[k].yaw += 0.12 * sgn
    m.move(y=-0.015).torso(nod=-5 - 1.2 * s, eyes=0.7)
    sway = blur(m.pos("Pelvis") - m.pos("Spine2"), 6, True)
    sway -= sway.mean(0)
    chest = m.pos("Spine2")
    for k, sgn in (("L", 1), ("R", -1)):
        m.bend(f"{k} Clavicle", tilt=-3 * sgn * (0.5 + 0.5 * s))
        hang = chest + np.stack([sgn * (0.385 + 0.008 * s), -0.418 + 0.006 * s, np.full(m.n, 0.05)], -1) + 0.6 * sway
        m.reach(k, hang, elbow=(sgn, 0.0, -0.75), fingers=(-0.10 * sgn, -1, 0.22), palm=(-0.75 * sgn, 0.1, -0.65))
    return m.hands("half", "half").set_feet(f)


def truck_stand():
    m = take("rbx/m_idle_neutral_03", "truck", 4.0, 12.7, 30).face(0, "Pelvis").center().loop(8.0, 0.6)
    return barn_door(m.plant()).look(pitch=8, w=0.7, tilt=0)


def truck_sit_phone():
    """On his own tailgate, a phone at his ear, nodding at whoever it is."""
    m = take("rbx/m_sit_chair_idle_neutral_01", "truck", 4.0, 12.9, 30).face(0, "Pelvis").loop(8.0, 0.6)
    m.hip -= [m.hip[0, 0], 0, m.hip[0, 2]]
    nod = m.c([(0, 0), (2.0, 0), (2.25, 1), (2.5, 0), (2.8, 0.7), (3.1, 0), (6.0, 0), (6.35, 0.8), (6.7, 0), (8, 0)])
    m.sit(0.75).torso(nod=15)
    m.look(yaw=8, pitch=22 + 9 * nod, w=0.9, tilt=-9)
    way = lambda *v: m.on_head(v) - m.pos("Head")
    m.reach(
        "L", m.on_head((0.140, -0.050, 0.075)), elbow=(0.6, -1, 0.35), fingers=way(-0.12, 0.92, -0.40), palm=way(-1, -0.05, -0.1)
    )
    m.reach("R", on_thigh(m, "R", 0.2, 0.01, 0.12, 0), elbow=(-1, 0.1, -0.2), fingers=(0.35, -0.3, 1), palm=(0.15, -1, -0.2))
    return m.hands("phone", "half")


# The tie on his right forearm: its middle, then from there to its edge the long way and the short way (forearm's own axes)
TIE = (0.261, 0.008, 0.002), (0, 0.0535, 0.022), (0, -0.017, 0.041)


def on_tie(m, way):
    """The spot on the outside of the tie that faces this way."""
    P, Q = m.world()
    f = B["R Forearm"]
    middle, u, v = [qrot(Q[:, f], np.broadcast_to(x, (m.n, 3))) for x in TIE]
    a, b = np.sum(way * u, -1, keepdims=True), np.sum(way * v, -1, keepdims=True)
    return P[:, f] + middle + (a * u + b * v) / np.hypot(a, b)


def truck_hairtie():
    """Rolls the tie on his right wrist between finger and thumb, once, the way a man checks for his wallet, and his fists come
    up. The camera sits on his hands for 1.7 seconds, then climbs to his face by 2.7: his eyes go first and the fists climb with
    it. It is cut to, so it starts with the hands already on their way to each other."""
    from truck import stance

    m = truck_stand().cut(0, 4.6, 60)
    meet = m.c([(0, 0.75), (0.30, 1), (4.6, 1)])
    left = m.c([(0, 0.35), (0.48, 1), (4.6, 1)])
    roll = m.c([(0, -0.45), (0.52, -0.45), (0.92, 0.35), (1.22, 0), (4.6, 0)])  # around the wrist, in radians
    done = m.c([(0, 0), (1.26, 0), (1.80, 1), (4.6, 1)])
    m.torso(nod=6)
    over = np.broadcast_to(unit(np.array([0.70, -0.35, 0.55])), (m.n, 3))  # his right hand hangs over his belly
    palm = qrot(axis_angle(over, -0.8 * roll), np.broadcast_to([-0.10, -1.0, -0.35], (m.n, 3)))
    m.reach("R", m.pos("Spine2") + [-0.05, -0.17, 0.42], w=meet, elbow=(-1, -0.55, -0.1), fingers=over, palm=palm)
    way = np.stack([0 * roll - 0.1, np.cos(roll), np.sin(roll)], -1)
    across = np.broadcast_to(unit(np.array([-0.93, -0.25, 0.25])), (m.n, 3))
    hand = axes_quat(across, np.cross(across, -way))
    wrist = on_tie(m, way) - qrot(hand, np.broadcast_to(TIPS, (m.n, 3))) + done[:, None] * [0.10, 0.02, 0.07]
    m.reach("L", wrist, w=left, elbow=(1, -0.3, 0.1), fingers=across, palm=-way)
    m.look(yaw=-4, pitch=30, w=m.c([(0, 0.9), (1.45, 0.9), (2.10, 0), (4.6, 0)]))
    up = m.c([(0, 0), (1.62, 0), (2.62, 1), (4.6, 1)])
    ready = stance()
    ready = ready.pick(np.arange(m.n) % (ready.n - 1))
    f, g = m.feet(), ready.feet()
    m.mix(ready, up)
    m.hands(
        [(0, "half"), (0.45, "tips"), (1.26, "tips"), (1.60, "half"), (2.3, "loose")],
        [(0, "half"), (0.6, "half"), (0.95, "relaxed"), (1.3, "half"), (1.7, "half"), (2.3, "loose")],
    )
    step = {"L": m.c([(0, 0), (1.80, 0), (2.20, 1), (4.6, 1)]), "R": m.c([(0, 0), (2.15, 0), (2.60, 1), (4.6, 1)])}
    out = {}
    for s in "LR":
        out[s] = f[s].mix(g[s], step[s])
        out[s].lift += 0.045 * np.sin(np.pi * step[s])
    return m.set_feet(out).event(2.2, "step").event(2.6, "step")


# ---------------------------------------------------------------- Strother: stillness and seeds
def strother(seconds=6.0, start=5.0):
    """Upright on the tailgate, forearms along his thighs. Nothing moves that doesn't have to."""
    m = take("rbx/m_sit_chair_idle_neutral_01", "strother", start, start + seconds + 0.8, 30).face(0, "Pelvis").loop(seconds, 0.6)
    m.hip -= [m.hip[0, 0], 0, m.hip[0, 2]]
    m.bigger(0.4, UPPER, True).sit(0.80).torso(nod=9)
    m.reach("L", np.array([0.10, 1.03, 0.30]), elbow=(1, -0.5, -0.3), fingers=(-0.65, -0.05, 0.75), palm=(-0.2, 1, 0.1))
    return m.look(pitch=5, w=0.9, tilt=0)


def seed_hand(m, up, drop):
    """His right hand: between the palm full of seeds, his teeth, and the pile of shells between his boots."""
    palm, pile = np.array([0.02, 1.085, 0.335]), np.array([-0.02, 0.98, 0.45])
    teeth = m.on_head(LIPS) - 0.118 * unit([0.35, 0.8, -0.25])
    u, d = up[:, None], drop[:, None]
    p = palm * (1 - u) + teeth * u
    p = p * (1 - d) + pile * d
    fingers = np.stack([0.65 - 0.3 * up - 0.3 * drop, -0.35 + 1.15 * up - 0.4 * drop, 0.45 - 0.7 * up], -1)
    face = np.stack([0.3 + 0 * up, -0.7 + 0.4 * up, -0.2 - 0.9 * up], -1)
    return m.reach("R", p, elbow=(-0.75, -0.9, 0.0), fingers=fingers, palm=face).hands("cup", "pinch")


def strother_seeds():
    """A seed from his palm to his teeth, a crack, and the shell goes on the pile between his boots."""
    m = strother()
    up = m.c([(0, 0), (0.6, 0), (1.35, 1), (1.7, 1), (2.4, 0.12), (3.1, 0.12), (3.7, 0.92), (4.0, 0.92), (4.7, 0), (6, 0)])
    drop = m.c([(0, 0), (4.0, 0), (4.65, 1), (5.0, 1), (5.6, 0), (6, 0)])
    return seed_hand(m, up, drop).event(1.55, "crack").event(4.75, "drop")


def strother_stop():
    """The hand is halfway to his mouth, and it stops."""
    m = strother(4.0).cut(0, 3.6, 30)
    up = m.c([(0, 0), (0.25, 0), (0.85, 0.52), (3.6, 0.52)])
    m.torso(nod=m.c([(0, 0), (0.8, 0), (1.5, -3), (3.6, -3)]))
    return seed_hand(m, up, 0 * up).event(0.85, "stop")


# ---------------------------------------------------------------- Wyatt: nineteen, forty dollars down, hands that won't behave
def lead(m, side, rows):
    """Direct one hand. Each row: seconds, wrist, fingers, palm, elbow as (left, up, forward).
    The wrist is measured from the ground under his hips."""
    t = [r[0] for r in rows]
    wrist, fingers, palm, elbow = (m.c(list(zip(t, [tuple(r[k]) for r in rows]))) for k in (1, 2, 3, 4))
    return m.reach(side, wrist + m.pos("Pelvis") * [1, 0, 1], elbow=elbow, fingers=fingers, palm=palm)


def fidget(m, t, on):
    """Rubbing one thumb into the other palm, a little too fast."""
    s = np.sin(2 * np.pi * 2.6 * t) * on
    return np.stack([0.012 * s, 0.006 * np.cos(2 * np.pi * 2.6 * t) * on, 0.010 * s], -1)


def wyatt_talk():
    """Wrings his hands, offers the bet up in one of them, wipes both down his jeans, rubs the back of his neck, starts over."""
    m = loop("cmu/18_08", 2.0, 6.4, who="wyatt")
    T = m.seconds
    k = T / 6.4
    neck = m.c([(0, 0), (3.75 * k, 0), (4.3 * k, 1), (5.15 * k, 1), (5.7 * k, 0), (T, 0)])
    give = m.c([(0, 0), (1.0 * k, 0), (1.35 * k, 1), (1.9 * k, 1), (2.3 * k, 0), (T, 0)])
    m.torso(nod=4 + 5 * give + 3 * neck, tilt=-4 * neck, turn=-6 * give, eyes=0.7).look(
        pitch=6 + 14 * neck, yaw=10 * neck, w=0.8, tilt=-9 * neck
    )
    wring = m.c([(0, 1), (0.8 * k, 1), (1.1 * k, 0), (5.7 * k, 0), (6.1 * k, 1), (T, 1)])
    rub = np.sin(2 * np.pi * 2.0 * m.t) * neck
    L, R = (0.075, 1.055, 0.235), (-0.085, 1.075, 0.225)
    fl, pl, el = (-0.75, -0.05, 0.6), (-0.25, 0.75, -0.6), (0.9, -0.6, -0.4)
    fr, pr, er = (0.8, -0.15, 0.5), (0.2, -0.8, -0.5), (-0.9, -0.6, -0.4)
    hip = (0.18, 0.93, 0.10), (0.12, -0.95, 0.3), (-0.75, 0.0, -0.6), (0.8, 0.1, -0.8)
    knee = (0.175, 0.80, 0.15), (0.05, -0.95, 0.35), (-0.55, 0.0, -0.8), (0.9, 0.1, -0.7)
    other = lambda p: tuple((-a, b, c) for a, b, c in p)
    nape = m.on_head((-0.105, -0.02, -0.075)) + np.stack([0.01 * rub, 0.016 * rub, 0 * rub], -1)
    lead(
        m,
        "L",
        [
            (0, L, fl, pl, el),
            (0.9 * k, L, fl, pl, el),
            (1.35 * k, (0.12, 1.03, 0.22), (-0.6, -0.2, 0.7), pl, el),
            (2.3 * k, *hip),
            (2.65 * k, *knee),
            (3.0 * k, *hip),
            (3.35 * k, *knee),
            (3.9 * k, (0.19, 0.90, 0.11), (0.05, -0.98, 0.15), (-0.85, 0, -0.4), (0.8, 0, -0.9)),
            (5.1 * k, (0.19, 0.89, 0.11), (0.05, -0.98, 0.15), (-0.85, 0, -0.4), (0.8, 0, -0.9)),
            (5.95 * k, L, fl, pl, el),
            (T, L, fl, pl, el),
        ],
    )
    lead(
        m,
        "R",
        [
            (0, R, fr, pr, er),
            (0.8 * k, R, fr, pr, er),
            (1.3 * k, (-0.20, 1.12, 0.44), (0.15, 0.2, 1.0), (0.2, 1.0, -0.1), er),
            (1.85 * k, (-0.19, 1.10, 0.42), (0.15, 0.1, 1.0), (0.2, 1.0, 0.0), er),
            (2.3 * k, *other(hip)),
            (2.65 * k, *other(knee)),
            (3.0 * k, *other(hip)),
            (3.35 * k, *other(knee)),
            (3.9 * k, (-0.25, 1.10, 0.20), (0.2, 0.6, 0.6), (0.7, 0, -0.5), (-0.9, -0.2, 0.2)),
            (5.45 * k, (-0.24, 1.15, 0.24), (0.3, 0.3, 0.8), (0.6, 0, -0.6), (-0.9, -0.4, 0.1)),
            (6.0 * k, R, fr, pr, er),
            (T, R, fr, pr, er),
        ],
    )
    f = fidget(m, m.t, wring)
    P, _ = m.world()
    m.reach("L", P[:, B["L Hand"]] - 0.5 * f)
    m.reach("R", P[:, B["R Hand"]] + f)
    m.reach("R", nape, w=neck, elbow=(-0.7, 0.35, 0.65), fingers=(0.7, 0.1, -0.7), palm=(0.65, 0.0, 0.65))
    return m.hands(
        "half",
        [
            (0, "half"),
            (1.0 * k, "half"),
            (1.3 * k, "open"),
            (1.9 * k, "open"),
            (2.3 * k, "relaxed"),
            (5.4 * k, "relaxed"),
            (6.0 * k, "half"),
        ],
    ).tread()


def wyatt_nod():
    """Nods like that settles it. The hands go down his jeans while he does."""
    m = take("cmu/18_08", "wyatt", 3.0, 5.6, 60).face(0, "Pelvis").center()
    nod = m.c([(0, 0), (0.30, 0), (0.46, 1), (0.66, -0.15), (0.84, 0.75), (1.02, -0.05), (1.20, 0.55), (1.42, 0), (2.6, 0)])
    sure = m.c([(0, 0), (0.35, 1), (1.6, 1), (2.3, 0.4), (2.6, 0.4)])
    m.torso(nod=2 + 6 * nod, eyes=0).look(pitch=4 + 24 * nod, w=0.85)
    m.bend("L Clavicle", tilt=5 * sure).bend("R Clavicle", tilt=-5 * sure)
    hip = (0.18, 0.92, 0.10), (0.12, -0.95, 0.3), (-0.75, 0.0, -0.6), (0.8, 0.1, -0.8)
    knee = (0.175, 0.80, 0.15), (0.05, -0.95, 0.35), (-0.55, 0.0, -0.8), (0.9, 0.1, -0.7)
    for s, k in (("L", 1), ("R", -1)):
        a, b = (tuple((k * x, y, z) for x, y, z in p) for p in (hip, knee))
        lead(m, s, [(0, *a), (0.35, *a), (0.75, *b), (1.10, *a), (1.55, *b), (2.0, *a), (2.6, *a)])
    return m.hands("relaxed", "relaxed").plant()


# ---------------------------------------------------------------- Ofelia: has seen all of it before
def ofelia_hold():
    """Hand out for the money. She can wait. The fingers can't."""
    m = loop("rbx/f_gestic_listen_self-assured_01", 9.0, 5.0, who="ofelia")
    n = m.n
    ask = m.c([(0, 0), (1.6, 0), (1.8, 1), (2.0, 0), (2.2, 0.9), (2.45, 0), (m.seconds, 0)])
    chest = m.pos("Spine2")
    m.reach(
        "R",
        chest + np.stack([np.full(n, -0.16), -0.20 + 0.012 * ask, 0.38 - 0.012 * ask], -1),
        elbow=(-0.55, -1, -0.2),
        fingers=np.stack([np.full(n, 0.05), 0.1 + 0.3 * ask, np.ones(n)], -1),
        palm=(0.12, 1, -0.05),
    ).look(yaw=0, pitch=7, w=0.8, tilt=5)
    return m.hands("half", [(0, "open"), (1.6, "open"), (1.8, "half"), (2.0, "open"), (2.2, "half"), (2.45, "open")])
