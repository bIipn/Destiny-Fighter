"""The lot: forty people who should never look like one person. Recorded loops, mostly, with their hands put to use."""

from motion import B, blur, np, wander
from sources import take

WHO = "boone"  # the crowd shares one skeleton; clips scale to each person's own legs


def loop(name, start, seconds, hands=None, mirror=False, edit=None, fade=0.45, who=WHO):
    """A seamless loop from a recorded take, near these seconds, facing forward with its feet cleaned."""
    m = take(name, who, fps=30, mirror=mirror)
    a, d = m.find_loop(start, seconds)
    m = m.cut(a, min(a + d + fade + 0.1, m.seconds)).loop(d, min(fade, m.seconds - a - d))
    m.face(0, "Pelvis").center()
    if hands:
        m.hands(*hands)
    if edit:
        m = edit(m) or m
    return m.level().tread(clear=0.045)


def sitting(name, start, seconds, height, feet=None, hands=None, mirror=False, edit=None, who=WHO):
    """The same, sitting on something this high."""
    m = take(name, who, fps=30, mirror=mirror)
    a, d = m.find_loop(start, seconds)
    m = m.cut(a, min(a + d + 0.6, m.seconds)).loop(d, 0.45).face(0, "Pelvis")
    m.hip -= [m.hip[0, 0], 0, m.hip[0, 2]]
    if hands:
        m.hands(*hands)
    if edit:
        m = edit(m) or m
    return m.level().sit(height, feet)


# ---------------------------------------------------------------- what the plain loops need on top
def slouch(m, nod=5, tilt=0):
    return m.torso(nod=nod, tilt=tilt, eyes=1)


def pockets(m):
    """Thumbs hooked in the front pockets, elbows out."""
    P, Q = m.world()
    hips = P[:, B["Pelvis"]]
    for s, k in (("L", 1), ("R", -1)):
        m.reach(
            s,
            hips + np.array([0.185 * k, 0.045, 0.115]),
            elbow=(0.75 * k, -0.1, -0.7),
            fingers=(-0.25 * k, -1, 0.12),
            palm=(-0.95 * k, 0, -0.3),
        )
    return m.hands("half", "half")


def filming(m, side="R"):
    """A phone held up in front of his face, following the fight from side to side."""
    n, k = m.n, 1 if side == "L" else -1
    sway = wander(n, m.fps, 0.35, 11, True)
    bob = wander(n, m.fps, 0.6, 12, True)
    m.torso(turn=sway * 5, nod=3)
    head = m.pos("Head")
    m.reach(
        side,
        head + np.stack([0.06 * k + 0.09 * sway, 0.02 + 0.012 * bob, np.full(n, 0.36)], -1),
        elbow=(0.55 * k, -1, 0.1),
        fingers=(-0.35 * k, 0.75, 0.25),
        palm=(-0.45 * k, -0.15, -1),
    )
    m.look(sway * 11, 3)
    return m.hands(**{"left" if side == "L" else "right": "phone"})


def holding_drink(m):
    return m.hands("relaxed", "can")


def on_his_hands(m, back=11):
    """Leaning back on both hands, on the metal behind him."""
    m.torso(nod=-back, eyes=1)
    hips = m.pos("Pelvis")
    for s, k in (("L", 1), ("R", -1)):
        m.reach(
            s,
            hips + np.array([0.27 * k, 0.005, -0.21]),
            elbow=(0.5 * k, 0, -1),
            fingers=(0.75 * k, -0.12, -0.6),
            palm=(0, -1, 0.1),
        )
    return m.hands("open", "open")


def hang(m, knee=62, **swing):
    """Knees over the edge, shins hanging: for a man recorded with his legs stretched out in front of him."""
    for s in "LR":
        m.fold(f"{s} Calf", z=-knee)
    return dangle(m, **swing)


def dangle(m, speed=0.8, size=9):
    """Legs that hang and swing a little."""
    t = m.t / m.seconds * 2 * np.pi * max(1, round(speed * m.seconds / 2))
    return (
        m.fold("L Calf", z=size * np.sin(t) - 8)
        .fold("R Calf", z=size * np.sin(t + 2.4) - 6)
        .fold("L Foot", z=-14)
        .fold("R Foot", z=-14)
    )


# ---------------------------------------------------------------- made by hand on top of a recorded idle
def base(name, start, seconds, who=WHO, fps=60, mirror=False):
    return take(name, who, start, start + seconds, fps, mirror).face(0, "Pelvis").center()


def fist_pump(side="R", beats=5, seconds=4.0, seed=3, both=False, holler=False):
    """An arm punching the sky, the whole body bouncing under it. holler: the other hand cupped to his mouth."""
    m = base("rbx/m_idle_neutral_03", 6.0, seconds + 0.6, fps=30).loop(seconds, 0.5)
    beat = (m.t / seconds * beats) % 1
    up = np.interp(beat, [0, 0.12, 0.40, 0.55, 1.0], [0, 0.06, 1, 0.92, 0])
    up = blur(up, 1.2, True)
    size = 0.86 + 0.2 * wander(m.n, 30, 0.7, seed, True)
    lean = 6 if side == "R" else -6
    sides = "LR" if both else side
    f = m.feet()
    m.move(y=-0.075 + 0.075 * up).torso(
        nod=9 - 15 * up * size, turn=0 if both else lean * up, tilt=0 if both else 0.7 * lean * up, eyes=0.8
    )
    for s in sides:
        m.bend(f"{s} Clavicle", tilt=(-17 if s == "L" else 17) * up * size)
    for s in "LR":
        f[s].pitch += 13 * up * size  # up on his toes with it
    head = m.pos("Head")
    for s in sides:
        k = 1 if s == "L" else -1
        high = up * size
        goal = head + np.stack([k * (0.30 - 0.10 * high), -0.17 + 0.60 * high, 0.24 - 0.16 * high], -1)
        m.reach(
            s,
            goal,
            elbow=(0.9 * k, -0.7, 0.1),
            fingers=np.stack([0.10 * k * np.ones(m.n), np.ones(m.n), 0.45 - 0.45 * high], -1),
            palm=(-0.7 * k, 0.1, -0.7),
        ).hands(**{"left" if s == "L" else "right": "fist"})
    if holler:
        k = -1 if side == "L" else 1
        o = "R" if side == "L" else "L"
        m.reach(
            o,
            m.on_head((0.105 * k, -0.02, 0.10)),
            elbow=(0.7 * k, -0.9, 0.2),
            fingers=(-0.10 * k, 0.75, 0.65),
            palm=(-0.95 * k, 0.1, 0.2),
        ).hands(**{"left" if o == "L" else "right": "cup"})
    return m.set_feet(f).plant()


def wince(kind):
    """The whole lot goes "ohhh": a flinch away from the punch, then a slow look back."""
    m = base("rbx/m_idle_neutral_03", 9.0, 1.5)
    go = m.c([(0, 0), (0.05, 0), (0.24, 1), (0.62, 0.9), (1.5, 0)])
    late = m.c([(0, 0), (0.12, 0), (0.42, 1), (0.95, 0.85), (1.5, 0)])
    w = 1 if kind == 1 else -1
    m.move(y=-0.07 * go, z=-0.05 * go).torso(nod=-9 * go + 14 * late * (kind == 2), turn=16 * w * go, tilt=-7 * w * go).look(
        yaw=34 * w * go, pitch=14 * go, w=0.85 * go
    )
    for s in "LR":
        m.bend(f"{s} Clavicle", tilt=(-14 if s == "L" else 14) * go)
    head = m.pos("Head")
    if kind == 1:  # both hands on top of his head
        w = m.c([(0, 0), (0.06, 0), (0.44, 1), (0.92, 0.97), (1.42, 0), (1.5, 0)])
        out = 4 * (1 - w)  # on the way they go around in front of him, not straight up through his own shoulders
        for s, k in (("L", 1), ("R", -1)):
            m.reach(
                s,
                head + np.array([0.12 * k, 0.17, 0.03]) + out[:, None] * [0.09 * k, -0.04, 0.33],
                w=w,
                elbow=np.stack([np.full(m.n, 1.0 * k), 0.1 - 0.30 * out, 0.35 - 0.12 * out], -1),
                fingers=(-0.8 * k, 0.35, -0.5),
                palm=(-0.3 * k, -1, 0),
            )
        fingers = [(0, "relaxed"), (0.3, "open"), (1.0, "open"), (1.45, "relaxed")]
        m.hands(fingers, fingers)
    else:  # a fist to his mouth
        m.reach(
            "R",
            head + np.array([-0.07, -0.01, 0.17]),
            w=late,
            elbow=(-0.6, -1, 0.35),
            fingers=(0.75, 0.4, 0.1),
            palm=(0.1, 0, -1),
        ).hands("half", [(0, "relaxed"), (0.35, "loose"), (1.1, "loose"), (1.5, "relaxed")])
    return m.plant()


def shove():
    """Both hands into somebody's chest: back into the ring with you."""
    m = base("rbx/m_idle_neutral_03", 3.0, 1.0)
    load = m.c([(0, 0), (0.18, 1), (0.34, 0), (1.0, 0)])
    push = m.c([(0, 0), (0.16, 0), (0.33, 1), (0.46, 0.95), (1.0, 0)])
    arms = m.c([(0, 0), (0.15, 1), (0.52, 1), (0.95, 0), (1.0, 0)])
    f = m.feet()
    m.move(z=-0.05 * load + 0.24 * push, y=-0.04 * load - 0.07 * push).torso(nod=-5 * load + 17 * push, eyes=0.8)
    step = m.c([(0, 0), (0.14, 0), (0.30, 1), (0.62, 1), (0.92, 0), (1.0, 0)])
    lift = np.sin(np.pi * np.clip(step, 0, 1))
    f["L"].z += 0.36 * step
    f["L"].lift = np.maximum(f["L"].lift, 0) + 0.05 * lift * (np.abs(step - 0.5) < 0.5)
    f["R"].pitch += 32 * push
    chest = m.pos("Spine2")
    for s, k in (("L", 1), ("R", -1)):
        m.reach(
            s,
            chest + np.stack([np.full(m.n, 0.13 * k), -0.02 + 0.02 * push, 0.24 + 0.32 * push], -1),
            w=arms,
            elbow=(0.8 * k, -0.7, -0.2),
            fingers=(0.1 * k, 0.75 - 0.1, 0.6),
            palm=(0, -0.35, 1),
        )
    m.hands(
        [(0, "relaxed"), (0.18, "open"), (0.6, "open"), (0.95, "relaxed")],
        [(0, "relaxed"), (0.18, "open"), (0.6, "open"), (0.95, "relaxed")],
    )
    return m.set_feet(f).event(0.33, "hit")
