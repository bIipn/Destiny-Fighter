"""Tools for the Versus moves: acting out a recorded take from a fighter's own stance, and putting fists, shins and feet where
they belong. Everything in fighter.py and motion.py comes along.

A "home" is a function home(seconds) that gives a fighter's stance, held that long.
"""

import copy
import os

import hands
from fighter import *
from motion import DEG, FINGERS_OF, N, X, Y, Z, axis_angle, continuous, qinv, qmul, qnorm, qrot, slerp, wander, yaw_quat
from sources import CHARACTERS, DEMO


# ---------------------------------------------------------------- recorded men
def piece(name, a, b, keys=None, face=0.0, bone="Spine2", at=0.0, mirror=False, who="boone"):
    """Seconds a to b of a recorded take, turned so that this bone faces this way (degrees to his left) at moment at of the
    piece, then retimed by keys [(new seconds, old seconds), ...]."""
    m = take(name, who, a, b, 60, mirror=mirror).face(face, bone, at)
    return m.warp(keys) if keys else m


def act(home, real, w, hip=1.0, base=0.0, bones=None, low=0.0):
    """He does what the man in the take did, starting from his own stance and ending in it. w: how much of it, over time.
    hip: how much of the way his hips went (from moment base on). bones: only these. low: metres nearer the ground."""
    m = home(real.seconds)
    w = m.c(w)
    b = list(range(N)) if bones is None else list(bones)
    m.rot[:, b] = slerp(m.rot[:, b], real.rot[:, b], np.repeat(w[:, None], len(b), 1))
    went = real.hip - real.hip[real.frame(base)]
    m.hip = m.hip + (went * hip - np.array([0, low, 0])) * w[:, None]
    return m


def swell(m, *keys):
    """Keys (seconds, value) as a curve over this clip that starts and ends at 0."""
    return m.c([(0, 0), *keys, (m.seconds, 0)])


# ---------------------------------------------------------------- arriving
def bell(m, at, before, after):
    """1 at that moment, 0 this long before and this long after it."""
    return ease((m.t - at + before) / before) * ease((at + after - m.t) / after)


def land(m, side, point, at, before=0.12, after=0.16, elbow=None, fingers=None, palm=None):
    """Draw the wrist aside so that it is exactly at this point at that moment. elbow, fingers, palm: where they point then."""
    w = bell(m, at, before, after)
    wrist = m.pos(f"{side} Hand")
    wrist = wrist + (np.asarray(point, float) - wrist[m.frame(at)]) * w[:, None]
    P, Q = m.world()
    k = w[:, None]
    now = m._points(P, Q, ARM[side][1], ARM[side][3])
    pole = None if elbow is None else unit(now * (1 - k) + unit(elbow) * k)
    m.reach(side, wrist, elbow=pole)
    if fingers is not None or palm is not None:
        m.reach(side, m.pos(f"{side} Hand"), w=w, fingers=fingers, palm=palm)
    return m


def grip(m, side, frame=0):
    """Where this hand is in this picture, as the end of a row for lead(): wrist, elbow, fingers, palm."""
    P, Q = m.pick([frame]).world()
    _, u, _, h = ARM[side]
    return P[0, h], unit(P[0, B[f"{side} Forearm"]] - (P[0, u] + P[0, h]) / 2), qrot(Q[0, h], X), qrot(Q[0, h], Y)


def lead(m, side, rows, w=1.0):
    """Lead a hand through the clip's own space. Rows: second, wrist, where the elbow points, where the fingers point, where the
    palm faces."""
    t = [r[0] for r in rows]
    wrist, elbow, fingers, palm = (m.c(list(zip(t, [tuple(np.asarray(r[k], float)) for r in rows]))) for k in (1, 2, 3, 4))
    return m.reach(side, wrist, w=w, elbow=elbow, fingers=fingers, palm=palm)


def straight_wrists(m, sides="LR", w=1.0):
    """The knuckles stay in line with the forearm: recorded hands flap."""
    for s in sides:
        P, _ = m.world()
        m.reach(s, P[:, ARM[s][3]], w=w, fingers=P[:, ARM[s][3]] - P[:, ARM[s][2]])
    return m


SHIN = 0.72  # where a shin lands: this far from the knee to the ankle


def leg(m, side, ankle, knee=None, w=1.0):
    """Put an ankle at a place, the knee pointing that way. The foot keeps its angle to the shin."""
    P, Q = m.world()
    th, ca, fo, to = LEG[side]
    w = m.c(w)[:, None]
    goal = P[:, fo] * (1 - w) + m.c(ankle) * w
    out = m._points(P, Q, th, fo)
    if knee is not None:
        out = unit(out * (1 - w) + unit(m.c(knee)) * w)
    held = qmul(qinv(Q[:, ca])[:, None], Q[:, [fo, to]])
    Q[:, th], Q[:, ca] = m._limb(P[:, th], goal, out, ca, fo)
    Q[:, [fo, to]] = qmul(Q[:, ca][:, None], held)
    return m.set_world(Q)


def shin(m, side):
    P, _ = m.world()
    _, ca, fo, _ = LEG[side]
    return P[:, ca] + SHIN * (P[:, fo] - P[:, ca])


def kick_to(m, side, point, at, before=0.14, after=0.16):
    """Bend the path of a kick so that the shin meets this point at that moment."""
    w = bell(m, at, before, after)[:, None]
    i = m.frame(at)
    for _ in range(6):
        off = np.asarray(point, float) - shin(m, side)[i]
        if np.linalg.norm(off) < 0.004:
            break
        leg(m, side, m.pos(f"{side} Foot") + off * w)
    return m


def soften(m, frames=1.2, bones=None, wrap=False, hip=True):
    """Take the snap out of joints that change direction too suddenly: every turn is averaged with its neighbours in time."""
    b = [i for i in range(N) if i not in FINGERS_OF["L"] + FINGERS_OF["R"]] if bones is None else list(bones)
    q = continuous(m.rot[:, b])
    m.rot[:, b] = qnorm(blur(q, frames, wrap))
    if hip and 0 in b:
        m.hip = blur(m.hip, frames, wrap)
    return m


# ---------------------------------------------------------------- feet
def foot_of(home, side, n):
    return home().feet()[side].pick([0] * n)


def stand_on(m, home, side, w=1.0, **change):
    """One foot stands where the stance has it, moved by these curves (x, z, yaw in degrees, pitch, roll, lift). w: how much of
    the time it stands there; the rest of the time it does what the clip already does."""
    f = foot_of(home, side, m.n)
    for k, v in change.items():
        v = m.c(v)
        setattr(f, k, getattr(f, k) + (v * DEG if k == "yaw" else v))
    now = m.feet()[side]
    return m.set_feet({side: now.mix(f, m.c(w))})


# ---------------------------------------------------------------- loops and life
def around(m, k=1, lag=0.0):
    """The phase of a loop: k turns of a circle over the whole clip, this many seconds late."""
    return 2 * np.pi * k * (m.t - lag) / m.seconds


def close(m):
    m.hip[-1], m.rot[-1] = m.hip[0], m.rot[0]
    return m


def waves(m, *parts):
    """Sines that fit the loop. Each part: how much, how many times over the loop, where in its swing it starts (0 to 1)."""
    return sum(a * np.sin(2 * np.pi * (k * m.t / m.seconds + p)) for a, k, p in parts)


def pulse(m, at, up, hold, down):
    """0 to 1 and back, once in a loop: starts at that second, takes this long to rise, holds, and falls."""
    t = (m.t - at) % m.seconds
    return ease(t / up) * (1 - ease((t - up - hold) / down))


def snaps(m, *moments, quick=0.08):
    """A value that jumps from one to the next, as birds and machines move. moments: (second, new value), going round the loop."""
    v = np.full((m.n,) + np.shape(moments[0][1]), 0.0) + np.asarray(moments[-1][1], float)
    last = np.asarray(moments[-1][1], float)
    for at, to in moments:
        w = ease((m.t - at) / quick).reshape((-1,) + (1,) * np.ndim(to))
        v = v + (np.asarray(to, float) - last) * w
        last = np.asarray(to, float)
    return v


# ---------------------------------------------------------------- a fighter's own stance
def body(name, spare="boone"):
    """Whose body the clips are made on: his own, or, until there is one, somebody of his size."""
    return name if os.path.exists(os.path.join(CHARACTERS, name + ".dfm")) else spare


class Stance:
    """How somebody stands when he fights. Call it with a number of seconds to get him standing there that long.

    hip: aside, height as a part of his own hip height, forward. pelvis: nod, turn, tilt in degrees. feet: {"L": Foot, "R": Foot}.
    back: nod, turn, tilt of the spine. shoulders: {"L": (nod, turn, tilt), "R": ...}.
    left, right: wrist (from the base of the neck: to his left, up, forward, in the chest's own directions), where the elbow
    points, where the palm faces, and, if the hand is not in line with the forearm, where the fingers point.
    face: yaw, pitch, tilt. Metres are Boone's: they grow and shrink with the legs and arms of whoever it is."""

    def __init__(self, who, hip, pelvis, feet, back, left, right, face=(0, 8, 0), hands=("fist", "fist"), shoulders=None):
        self.who, self.hip, self.pelvis, self.back, self.face, self.fingers = who, hip, pelvis, back, face, hands
        self.rows, self.shoulders = {"L": left, "R": right}, shoulders or {}
        r = rig(who)
        P = r.P
        self.k = r.H / 0.900
        self.a = sum(np.linalg.norm(P[ARM["L"][i + 1]] - P[ARM["L"][i]]) for i in (1, 2)) / 0.565
        self.feet = {}
        for s, f in feet.items():
            f = f.copy()
            f.x, f.z = f.x * self.k, f.z * self.k
            self.feet[s] = f

    def __call__(self, seconds=0.0, fps=60):
        x, y, z = self.hip
        m = stand(self.who, (x * self.k, y * rig(self.who).H, z * self.k), self.pelvis, self.feet, seconds, fps)
        m.torso(*self.back)
        for s, v in self.shoulders.items():
            m.bend(f"{s} Clavicle", *v)
        return self.finish(m)

    def like(self, **change):
        """The same stance with something changed: hip, pelvis, back, face, fingers, rows, shoulders or feet."""
        other = copy.copy(self)
        for k, v in change.items():
            setattr(other, k, v)
        return other

    def finish(self, m, left=0.0, right=0.0, w=1.0, face=None, hands=True):
        """Hands where they belong on this chest (plus a path, in the chest's directions), eyes ahead."""
        self.arm(m, "L", left, w)
        self.arm(m, "R", right, w)
        yaw, pitch, tilt = self.face if face is None else face
        m.look(yaw=yaw, pitch=pitch, tilt=tilt)
        return m.hands(*self.fingers) if hands else m

    def row(self, side, by=0.0):
        """His hand's place for arm(): wrist, elbow, palm."""
        wrist, elbow, palm = self.rows[side][:3]
        return tuple(self.a * (np.asarray(wrist, float) + by)), elbow, palm

    def arm(self, m, side, by=0.0, w=1.0):
        n, c = chest_space(m)
        row = self.rows[side]
        wrist = n + np.einsum("ni,nij->nj", self.a * (np.asarray(row[0], float) + m.c(by) if np.ndim(by) else np.broadcast_to(row[0], (m.n, 3)) * 1.0), c)
        turn = lambda v: np.einsum("ni,nij->nj", np.broadcast_to(np.asarray(v, float), (m.n, 3)), c)
        m.reach(side, wrist, w=w, elbow=turn(row[1]))
        P, _ = m.world()
        fingers = turn(row[3]) if len(row) > 3 else P[:, ARM[side][3]] - P[:, ARM[side][2]]
        return m.reach(side, P[:, ARM[side][3]], w=w, fingers=fingers, palm=turn(row[2]))

    def table(self, m, side, rows, carry=0.0):
        """Lead one arm through a table of moments, as arm() of fighter.py does, but told in Boone's metres. A row with nothing
        but a time means: where the stance has this hand."""
        full = [(r[0], tuple(self.a * np.asarray(r[1], float)), *r[2:]) if len(r) > 1 else (r[0], *self.row(side)) for r in rows]
        return arm(m, side, full, carry=carry)

    def planted(self, m, **change):
        """Both feet where the stance has them. change: L=dict(z=curve, lift=curve, ...) moves one."""
        f = {}
        for s in "LR":
            f[s] = self.feet[s].pick([0] * m.n)
            for k, v in change.get(s, {}).items():
                v = m.c(v)
                setattr(f[s], k, getattr(f[s], k) + (v * DEG if k == "yaw" else v))
        return m.set_feet(f)


# ---------------------------------------------------------------- walking on the spot
def gait(m, times, speed, feet, duty=0.62, lift=0.07, heel=28.0, toe=14.0, knees=None):
    """Feet that walk while the ground runs away under them at this speed, this many double steps in the loop.
    feet: {side: (Foot he comes from, when in the double step this foot lands, 0 to 1)}. duty: how much of the time a foot is
    down. heel: how far the heel comes up as it leaves; toe: how far the toes are up as it lands (degrees)."""
    T = m.seconds / times
    reach = speed * T * duty
    out = {}
    for s, (f0, first) in feet.items():
        u = (m.t / T - first) % 1.0
        down = u < duty
        a = np.clip(u / duty, 0, 1)  # on the ground
        b = np.clip((u - duty) / (1 - duty), 0, 1)  # in the air
        v = -speed * T * (1 - duty)
        h = b * b * (3 - 2 * b)
        air = -reach / 2 + reach * h + v * (b - 3 * b**2 + 2 * b**3)  # leaves and arrives at the speed of the ground
        f = f0.pick([0] * m.n)
        f.z = f.z + np.where(down, reach / 2 - reach * a, air)
        push = heel * ease((a - 0.62) / 0.38)
        f.pitch = f.pitch + np.where(down, push - toe * (1 - ease(a / 0.16)), heel - (heel + toe) * ease((b - 0.12) / 0.80))
        f.lift = f.lift + np.where(down, 0, lift * np.sin(np.pi * b) ** 1.3)
        out[s] = f
    return m.set_feet(out)


# ---------------------------------------------------------------- moves that carry him forward
def travels(m, metres, hit):
    """How far the rules have carried him at each moment of a signature move: from a third of the way to the first hit until it
    lands, evenly. The clip itself stays over its own spot."""
    a = 0.35 * hit
    return metres * np.clip((m.t - a) / (hit - a), 0, 1)


def footwork(m, stance, went=0.0, L=(), R=(), **curves):
    """Feet told as steps over the real ground: L and R are lists of (leaves, lands, x, z, yaw, heel up, height of the step),
    metres and degrees. Before the first step a foot stands where the stance has it; between two steps it stays put. went: how
    far he has been carried by then. curves: extra yaw_L, pitch_R, lift_L ... on top."""
    out = {}
    went = np.broadcast_to(went, (m.n,))
    for s, moves in (("L", L), ("R", R)):
        f = stance.feet[s].pick([0] * m.n)
        x, z, yaw, pitch, lift = f.x, f.z, f.yaw / DEG, f.pitch, f.lift
        for leaves, lands, x1, z1, yaw1, heel, height in moves:
            u = np.clip((m.t - leaves) / (lands - leaves), 0, 1)
            w = u * u * u * (u * (u * 6 - 15) + 10)
            x, z, yaw = x + (x1 * stance.k - x) * w, z + (z1 * stance.k - z) * w, yaw + (yaw1 - yaw) * w
            pitch = pitch + (heel - pitch) * w + 26 * np.sin(np.pi * np.clip(u * 1.25, 0, 1)) * (u < 1)
            lift = lift + height * np.sin(np.pi * u) ** 1.2
        f.x, f.z, f.yaw, f.pitch, f.lift = x, z - went, yaw * DEG, pitch, lift
        for part in ("x", "z", "yaw", "pitch", "roll", "lift"):
            if f"{part}_{s}" in curves:
                v = m.c(curves[f"{part}_{s}"])
                setattr(f, part, getattr(f, part) + (v * DEG if part == "yaw" else v))
        out[s] = f
    return m.set_feet(out)


class Known(Stance):
    """The same tools for somebody whose stance was made long ago: Boone and Truck."""

    def __init__(self, who, stand, hands=("fist", "fist")):
        self.who, self.stand, self.fingers = who, stand, hands
        r = rig(who)
        self.k = r.H / 0.900
        self.a = sum(np.linalg.norm(r.P[ARM["L"][i + 1]] - r.P[ARM["L"][i]]) for i in (1, 2)) / 0.565
        self.feet = {s: f.pick([0]) for s, f in stand().feet().items()}
        self.rows = {s: (w / self.a, e, p) for s in "LR" for w, e, p in [held(stand, s)]}
        self.face = (0, 11, 0)

    def __call__(self, seconds=0.0, fps=60):
        return self.stand(seconds)


# ---------------------------------------------------------------- creatures
#                      thumb root      thumb     index               middle             ring               pinky
hands.POSES["claw"] = ((10, -20, -14), (18, 34), (-12, 58, 44, 10), (-12, 60, 46, 0), (-10, 60, 46, 9), (-10, 58, 46, 20))  # fingers wide and hooked
ARMS = {s: [B[f"{s} {b}"] for b in ("UpperArm", "Forearm", "Hand")] for s in "LR"}


def knee_ahead(m, f, side, w):
    """The knee of a leg that is swung high stays a quarter turn ahead of the leg, wherever that points, so it never flips over."""
    d = np.stack([f.x, f.lift, f.z], -1) - m.pos(f"{side} Thigh")
    f.knee = f.knee + w[:, None] * (unit(np.stack([0 * d[:, 0], d[:, 2], -d[:, 1]], -1)) - f.knee)
    return f


def dangling(m, seconds=0.12, wrap=True):
    """Long arms that hang: what the shoulders do reaches the elbows later, and the hands later still."""
    for s in "LR":
        for bone, k in zip(ARMS[s], (0.4, 1.0, 1.7)):
            m.late([bone], seconds * k, wrap=wrap)
    return m


def shiver(m, w, per_second=11.0, nod=1.2, tilt=1.0, turn=0.8):
    """A quick tremble of the back and shoulders, as strong as w (0 to 1) says. Fits a loop whose length times per_second is whole."""
    a = 2 * np.pi * per_second * m.t
    m.torso(nod=w * nod * np.sin(a), tilt=w * tilt * np.sin(a + 1.1), turn=w * turn * np.sin(a + 2.3), eyes=0.4)
    for s, x in (("L", 1), ("R", -1)):
        m.bend(f"{s} Clavicle", tilt=2.0 * x * w * np.sin(a + x))
    return m


def turned(feet, deg, x=0.0, z=0.0):
    """The same foot tracks after the ground has been turned by this curve (degrees, + to his left) about (x, z)."""
    out = {}
    for s, f in feet.items():
        f = f.copy()
        a = np.broadcast_to(deg, (f.n,)) * DEG
        dx, dz, c, n = f.x - x, f.z - z, np.cos(a), np.sin(a)
        f.x, f.z, f.yaw = x + dx * c + dz * n, z - dx * n + dz * c, f.yaw + a
        f.knee = np.stack([f.knee[:, 0] * c + f.knee[:, 2] * n, f.knee[:, 1], -f.knee[:, 0] * n + f.knee[:, 2] * c], -1)
        out[s] = f
    return out


def told(m, k, **keys):
    """One foot from curves: x, z, lift (Boone's metres, times k), yaw, pitch (degrees), knee (degrees, where it points)."""
    c = {p: m.c(v) for p, v in keys.items()}
    knee = c.get("knee", c.get("yaw", np.zeros(m.n))) * DEG
    return Foot(m.n, x=k * c["x"], z=k * c["z"], lift=k * c.get("lift", 0.0), yaw=c.get("yaw", np.zeros(m.n)) * DEG, pitch=c.get("pitch", 0.0),
                knee=np.stack([np.sin(knee), 0 * knee, np.cos(knee)], -1))
