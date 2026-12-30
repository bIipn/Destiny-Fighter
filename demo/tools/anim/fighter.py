"""What both fighters share: building a stance, moving the weight, and what a punch does to a head.

boone.py and truck.py take all their tools from here, the ones from motion.py included.
"""

from motion import ARM, ARMS, B, LEG, SPINE, TRUNK, UPPER, Foot, Motion, blur, curve, ease, np, unit, wander
from sources import rig, take


def stand(who, hip, pelvis, feet, seconds=0.0, fps=60):
    """A body on its feet, arms not yet placed. hip = (x, y, z); pelvis = (nod, turn, tilt); feet = {side: Foot}."""
    m = Motion.rest(rig(who), seconds, fps)
    m.hip[:] = 0
    m.bend("Bip01", *pelvis)
    m.hip[:] = hip
    return m.set_feet({s: f.pick([0] * m.n) for s, f in feet.items()})


def guard(m, left, right, w=1.0):
    """Put both hands up. Each hand is (wrist, elbow points, fingers point, palm faces)."""
    for s, (wrist, elbow, fingers, palm) in (("L", left), ("R", right)):
        m.reach(s, wrist, w=w, elbow=elbow, fingers=fingers, palm=palm)
    return m


def head_space(m, x, y, z):
    """A point carried by the chest: metres to his left, up and forward of the base of the neck, whatever the body is doing."""
    P, Q = m.world()
    k = B["Spine2"]
    return P[:, B["Neck"]] + sum(m._face(Q, k, a) * np.asarray(v)[..., None] for a, v in zip(np.eye(3), (x, y, z)))


def on_thigh(m, s, along, out, up, forward):
    """A spot on top of his thigh: this far from the knee (0) to the hip (1), then metres outward, up and forward."""
    P, _ = m.world()
    knee, hip = P[:, B[f"{s} Calf"]], P[:, B[f"{s} Thigh"]]
    return knee + along * (hip - knee) + [out if s == "L" else -out, up, forward]


def steps(m, home, moves):
    """Feet that leave the home stance and come back.
    moves: {side: dict of curves added to x, z, yaw (degrees), pitch, roll, lift}."""
    f = home.pick([0] * m.n).feet()
    for s, change in moves.items():
        for k, v in change.items():
            v = m.c(v)
            setattr(f[s], k, getattr(f[s], k) + (v * np.pi / 180 if k == "yaw" else v))
    return m.set_feet(f)


def bump(m, up, top, down, end):
    """0, rising to 1 between up and top, held, and back to 0 between down and end."""
    return ease((m.t - up) / (top - up)) * (1 - ease((m.t - down) / (end - down)))


def hop(m, a, b, height):
    """A foot in the air between a and b."""
    return height * np.sin(np.pi * np.clip((m.t - a) / (b - a), 0, 1))


def chest_space(m):
    """The chest's own directions over time: (base of the neck, matrix whose rows point to his left, up and forward)."""
    P, Q = m.world()
    return P[:, B["Neck"]], np.stack([m._face(Q, B["Spine2"], a) for a in np.eye(3)], 1)


def held(home, side, world=False):
    """Where the home stance holds this hand (wrist, elbow, palm), as a row for arm()."""
    m = home()
    n, c = chest_space(m)
    P, Q = m.world()
    u, h = ARM[side][1], ARM[side][3]
    v = (
        P[0, h] - (0 if world else n[0]),
        m._points(P, Q, u, h)[0],
        m._face(Q, h, np.array([-1.0 if side == "L" else 1.0, 0, 0]))[0],
    )
    return v if world else tuple(c[0] @ x for x in v)


def head_went(m, home):
    """How far his head is from where the stance holds it. A guard hand that carries this along stays by his chin."""
    return m.pos("Head") - home().pos("Head")[0]


def arm(m, side, rows, through=None, world=False, carry=0.0):
    """Lead one arm through a table of moments. Each row: seconds, wrist, where the elbow points, where the palm faces.

    They are told in the chest's own directions (left, up, forward), the wrist measured from the base of the neck; or, with world,
    in the clip's own space (his left, up, toward the other man). The knuckles stay in line with the forearm.
    through = (point, seconds, before, after): the wrist is drawn aside so that it passes exactly through this point of the clip's
    space at that moment. carry: a path added to the wrist."""
    t = [r[0] for r in rows]
    n, c = chest_space(m)
    wrist, elbow, palm = (m.c(list(zip(t, [tuple(r[k]) for r in rows]))) for k in (1, 2, 3))
    if not world:
        wrist, elbow, palm = (
            n + np.einsum("ni,nij->nj", wrist, c),
            np.einsum("ni,nij->nj", elbow, c),
            np.einsum("ni,nij->nj", palm, c),
        )
    wrist = wrist + carry
    if through is not None:
        point, at, before, after = through
        pull = ease((m.t - at + before) / before) * ease((at + after - m.t) / after)
        wrist = wrist + (np.asarray(point, float) - wrist[m.frame(at)]) * pull[:, None]
    m.reach(side, wrist, elbow=elbow)
    P, _ = m.world()
    return m.reach(side, wrist, elbow=elbow, fingers=P[:, ARM[side][3]] - P[:, ARM[side][2]], palm=palm)


def knocked(name, home, keys, moves=None, back=0.5):
    """A simulated knock (knocks.py) made into a clip: timed by keys, his feet where he would put them, and in his stance again
    by the end."""
    m = take("own/" + name, name.split("_")[0]).warp(keys)
    e = m.seconds
    w = ease((m.t - e * back) / (e * (0.97 - back)))
    return steps(m.mix(home(e), w), home(), moves or {})


def out_cold(name, limp=0.35, belly=0.0, free=None):
    """A simulated knockout made into a clip: the fists come open, nothing sinks into the ground (but a soft belly, which
    flattens), and at the end he lies still. free: until this moment his arms are kept outside his own body; from then on he may
    be lying on them."""
    m = take("own/" + name, name.split("_")[0])
    e = m.seconds
    P, _ = m.world()
    y = P[:, [B["Pelvis"], B["Spine2"]], 1].mean(1)
    fall = np.gradient(np.gradient(blur(y, 1))) * m.fps**2
    m.hands([(0, "fist"), (limp, "relaxed")], [(0, "fist"), (limp, "relaxed")])
    m.off_body(until=free).floor(0.25, belly=belly).mix(m.still(e), ease((m.t - e + 0.6) / 0.55))
    return m.event(m.t[np.argmax(fall)], "land")
