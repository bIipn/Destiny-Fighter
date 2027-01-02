"""A small motion-editing kit: cut recorded takes, bend and blend them, plant the feet, close the hands.

Directions are the character's own: he faces +Z, +X is his left, Y is up. Metres, seconds, degrees.
A "curve" is a number, or keys [(seconds, value), ...] joined smoothly. A "point" is (x, y, z), or keys of those.
Almost every method changes the motion and returns it, so an edit reads as a chain.
"""

import os
import sys
from types import SimpleNamespace

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from dfio import *  # noqa: F401,F403,E402  (the maths, the skeleton and the file formats)

DEG = np.pi / 180
N = NUM_BODY
X, Y, Z = np.eye(3)
ARM = {s: [B[f"{s} {b}"] for b in ("Clavicle", "UpperArm", "Forearm", "Hand")] for s in "LR"}
LEG = {s: [B[f"{s} {b}"] for b in ("Thigh", "Calf", "Foot", "Toe0")] for s in "LR"}
FINGERS_OF = {s: list(range(B[f"{s} Finger0"], B[f"{s} Finger0"] + 15)) for s in "LR"}
ARMS = {s: ARM[s] + FINGERS_OF[s] for s in "LR"}
SPINE = [B[b] for b in ("Spine", "Spine1", "Spine2", "Neck", "Head")]
TRUNK = [B["Bip01"], B["Pelvis"]] + SPINE[:4] + [ARM["L"][0], ARM["R"][0]]  # hips to shoulders, no head
UPPER = SPINE[1:] + ARMS["L"] + ARMS["R"]  # chest, arms, head


def _carried():
    """What turns along when a bone is bent. The rig hangs the arms on the neck and the legs on the spine; people don't."""
    arms = ARMS["L"] + ARMS["R"]
    c = {"Bip01": list(range(N)), "Pelvis": [B["Pelvis"]], "Neck": SPINE[3:], "Head": SPINE[4:]}
    for i, b in enumerate(("Spine", "Spine1", "Spine2")):
        c[b] = SPINE[i:] + arms
    for s in "LR":
        for i, b in enumerate(("Clavicle", "UpperArm", "Forearm", "Hand")):
            c[f"{s} {b}"] = ARM[s][i:] + FINGERS_OF[s]
    return c


CARRIED = _carried()


# ---------------------------------------------------------------- curves
def curve(keys, t, ends=False):
    """Smooth curve through keys at times t, never overshooting. It eases in and out of the ends unless ends is true."""
    t = np.asarray(t, float)
    if np.isscalar(keys):
        return np.full(t.shape, float(keys))
    if isinstance(keys, np.ndarray):
        return (
            np.broadcast_to(keys, t.shape + keys.shape[1:])
            if keys.ndim and len(keys) == len(t)
            else np.broadcast_to(keys, t.shape + keys.shape)
        )
    if np.isscalar(keys[0]):
        return np.broadcast_to(np.array(keys, float), t.shape + (len(keys),)).copy()
    x = np.array([k[0] for k in keys], float)
    y = np.array([k[1] for k in keys], float)
    flat = y.reshape(len(y), -1)
    if len(x) == 1:
        return np.broadcast_to(y[0], t.shape + y.shape[1:]).copy()
    h = np.diff(x)
    d = np.diff(flat, axis=0) / h[:, None]
    m = np.zeros_like(flat)
    if ends:
        m[0], m[-1] = d[0], d[-1]
    for i in range(1, len(x) - 1):
        a, b = d[i - 1], d[i]
        w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
        same = a * b > 0
        m[i] = np.where(same, (w1 + w2) / (w1 / np.where(same, a, 1) + w2 / np.where(same, b, 1)), 0)
    i = np.clip(np.searchsorted(x, t, "right") - 1, 0, len(h) - 1)
    u = np.clip((t - x[i]) / h[i], 0, 1)[..., None]
    k = h[i][..., None]
    v = (
        (2 * u**3 - 3 * u**2 + 1) * flat[i]
        + (u**3 - 2 * u**2 + u) * k * m[i]
        + (3 * u**2 - 2 * u**3) * flat[i + 1]
        + (u**3 - u**2) * k * m[i + 1]
    )
    return v.reshape(t.shape + y.shape[1:])


def ease(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def blur(v, frames, wrap=False):
    """Gaussian smoothing along the first axis; frames is the standard deviation."""
    v = np.asarray(v, float)
    n = len(v)
    if frames <= 0 or n < 3:
        return v.copy()
    r = int(np.ceil(frames * 3))
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / frames) ** 2)
    k /= k.sum()
    i = np.arange(-r, n + r)
    if wrap:
        p = v[i % n]
    else:
        near = np.clip(i, 0, n - 1)
        far = np.clip(2 * near - i, 0, n - 1)
        p = 2 * v[near] - v[far]
    return np.stack([np.tensordot(k, p[a : a + 2 * r + 1], (0, 0)) for a in range(n)])


def wander(n, fps, hz, seed, wrap=False):
    """Gentle random drift, mostly within -1 to 1, that changes about hz times a second."""
    v = blur(np.random.default_rng(seed).normal(size=n), fps / hz / 2.5, wrap)
    return v / max(v.std(), 1e-9) * 0.5


def unit(v):
    v = np.asarray(v, float)
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def axes_quat(x, z):
    """Turn whose own +X is x and whose +Z is as near z as possible."""
    x = unit(x)
    z = unit(z - x * np.sum(z * x, -1, keepdims=True))
    m = np.stack([x, np.cross(z, x), z], -1)
    r = lambda i, j: m[..., i, j]
    t = np.stack(
        [
            1 + r(0, 0) - r(1, 1) - r(2, 2),
            1 - r(0, 0) + r(1, 1) - r(2, 2),
            1 - r(0, 0) - r(1, 1) + r(2, 2),
            1 + r(0, 0) + r(1, 1) + r(2, 2),
        ],
        -1,
    )
    a, b, c = r(2, 1) - r(1, 2), r(0, 2) - r(2, 0), r(1, 0) - r(0, 1)
    d, e, f = r(0, 1) + r(1, 0), r(0, 2) + r(2, 0), r(1, 2) + r(2, 1)
    q = np.stack(
        [np.stack(row, -1) for row in ([t[..., 0], d, e, a], [d, t[..., 1], f, b], [e, f, t[..., 2], c], [a, b, c, t[..., 3]])],
        -2,
    )
    return qnorm(np.take_along_axis(q, np.argmax(t, -1)[..., None, None], -2)[..., 0, :])


def continuous(q):
    """Flip signs so neighbouring frames never jump to the far side."""
    q = np.array(q, float)
    for k in range(1, len(q)):
        q[k] = np.where(np.sum(q[k] * q[k - 1], -1, keepdims=True) < 0, -q[k], q[k])
    return q


def mean_quat(q):
    return qnorm(continuous(q).mean(0))


# ---------------------------------------------------------------- the skeleton at rest
def _held_back(q, most):
    """A turn, but never more than this many degrees: the first two thirds of them as they are, what is beyond more and more held back. Also by how much."""
    q = np.where(q[:, 3:] < 0, -q, q)
    a = 2 * np.arccos(np.clip(q[:, 3], -1, 1)) / DEG
    free = most * 2 / 3
    b = np.where(a <= free, a, free + (most - free) * np.tanh((a - free) / (most - free)))
    one = np.broadcast_to([0, 0, 0, 1.0], q.shape)
    return slerp(one, q, b / np.maximum(a, 1e-6)), a - b


def _turn(a):
    """The short way round, in radians."""
    return (a + np.pi) % (2 * np.pi) - np.pi


def _between(v, low, high):
    """Softly kept between two bounds, low below and high above 0."""
    def side(a, most):
        free = most * 0.6
        return np.where(a <= free, a, free + (most - free) * np.tanh((a - free) / (most - free)))

    return np.where(v >= 0, side(v, high), -side(-v, -low))


class Rig:
    """What we need to know about one character: rest pose, bone lengths, soles."""

    _known = {}

    def __init__(self, path):
        m = self.mesh = Mesh.load(path)
        P, Q = m.bind_world()
        self.P, self.Q = P[0, :N], Q[0, :N]
        self.parent, self.off, self.rest, self.H = m.parent[:N], m.bind_pos[:N], m.bind_rot[:N].copy(), m.hip_height
        self.foot_yaw = {s: np.arctan2(*(self.P[LEG[s][3]] - self.P[LEG[s][2]])[[0, 2]]) for s in "LR"}
        v = m.verts
        self.sole = {}  # points under each foot, in the space of the bone that carries them
        for s in "LR":
            self.sole[s] = []
            for b in LEG[s][2:]:
                w = np.where(v["joints"] == b, v["weights"], 0).sum(1)
                p = v["pos"][(w > 140) & (v["pos"][:, 1] < 0.03)]
                if len(p):
                    self.sole[s].append((b, qrot(qinv(self.Q[b]), p[p[:, 1] < p[:, 1].min() + 0.012] - self.P[b])))

    @classmethod
    def of(cls, path):
        if path not in cls._known:
            cls._known[path] = cls(path)
        return cls._known[path]


class Foot:
    """One foot over time: the ball's place on the ground, heading (radians), heel lift and roll (degrees), height, and where the
    knee points."""

    PARTS = ("x", "z", "yaw", "pitch", "roll", "lift", "knee")

    def __init__(self, n=1, x=0, z=0, yaw=0, pitch=0, roll=0, lift=0, knee=None):
        full = lambda v: np.broadcast_to(np.asarray(v, float), n).copy()
        self.x, self.z, self.yaw, self.pitch, self.roll, self.lift = (full(v) for v in (x, z, yaw, pitch, roll, lift))
        self.knee = np.broadcast_to(np.asarray([0, 0, 1.0] if knee is None else knee, float), (n, 3)).copy()

    @property
    def n(self):
        return len(self.x)

    def pick(self, i):
        """The same track at other frames: a list of frames, or one frame held (pass [i] * n)."""
        f = Foot(1)
        [setattr(f, k, getattr(self, k)[np.asarray(i)].copy()) for k in self.PARTS]
        return f

    def copy(self):
        return self.pick(np.arange(self.n))

    def mix(self, other, w):
        """Toward other by w (0 to 1, per frame)."""
        w = np.broadcast_to(w, self.x.shape)
        f = self.copy()
        f.yaw = self.yaw + w * ((other.yaw - self.yaw + np.pi) % (2 * np.pi) - np.pi)
        f.knee = unit(self.knee * (1 - w[:, None]) + other.knee * w[:, None])
        for k in ("x", "z", "pitch", "roll", "lift"):
            setattr(f, k, getattr(self, k) * (1 - w) + getattr(other, k) * w)
        return f


def _smooth_way(q, trust, stiff, wrap=False):
    """Turns that keep to q where trust is near 1 and go smoothly from one good frame to the next where it is near 0."""
    n = len(q)
    q, last = q.copy(), None
    for i in np.argsort(-trust, kind="stable")[:1].tolist() + list(range(n)):  # all on the same side, led by the good frames
        if last is not None and np.dot(q[i], last) < 0:
            q[i] = -q[i]
        if last is None or trust[i] > 0.5:
            last = q[i]
    k = 3 if wrap else 1  # a loop is solved three times over, and the middle one is taken
    w = np.tile(200 * trust**2 + 0.001 * stiff, k)
    D = np.zeros((k * n - 2, k * n))
    i = np.arange(k * n - 2)
    D[i, i], D[i, i + 1], D[i, i + 2] = 1, -2, 1
    out = np.linalg.solve(stiff * D.T @ D + np.diag(w), w[:, None] * np.tile(q, (k, 1)))
    return qnorm(out[n : 2 * n] if wrap else out)


# ---------------------------------------------------------------- the motion itself
class Motion:
    """A clip being edited: hip (n,3 metres), rot (n,53,4 local turns), root (n,3: x, z, yaw of the ground track) and events
    [(seconds, name)], on one person's rig."""

    def __init__(self, rig, fps, hip, rot, root=None):
        self.rig, self.fps, self.hip, self.rot = rig, fps, np.array(hip, float), qnorm(rot)
        self.root = np.zeros((len(self.hip), 3)) if root is None else np.array(root, float)
        self.events = []

    # ---- basics
    @classmethod
    def load(cls, path, rig):
        c = Clip.load(path)
        return cls(rig, c.fps, c.hip * rig.H, c.rot, c.root)

    @classmethod
    def rest(cls, rig, seconds=0, fps=60):
        n = int(round(seconds * fps)) + 1
        return cls(rig, fps, np.repeat(rig.P[:1], n, 0), np.repeat(rig.rest[None], n, 0))

    @property
    def n(self):
        return len(self.hip)

    @property
    def t(self):
        return np.arange(self.n) / self.fps

    @property
    def seconds(self):
        return (self.n - 1) / self.fps

    def copy(self):
        m = Motion(self.rig, self.fps, self.hip, self.rot, self.root)
        m.events = list(self.events)
        return m

    def frame(self, t):
        return int(np.clip(round(t * self.fps), 0, self.n - 1))

    def c(self, keys):
        return curve(keys, self.t)

    def event(self, t, name):
        self.events.append((float(t), name))
        return self

    def pick(self, frames):
        """The poses at these frames, in this order."""
        i = np.asarray(frames)
        return Motion(self.rig, self.fps, self.hip[i], self.rot[i], self.root[i])

    def still(self, t, seconds=0):
        return self.pick([self.frame(t)] * (int(round(seconds * self.fps)) + 1))

    def world(self):
        """Joint positions and world turns of every body bone, without the ground track."""
        P, Q = np.zeros((self.n, N, 3)), np.zeros((self.n, N, 4))
        P[:, 0], Q[:, 0] = self.hip, self.rot[:, 0]
        for i in range(1, N):
            p = self.rig.parent[i]
            Q[:, i] = qmul(Q[:, p], self.rot[:, i])
            P[:, i] = P[:, p] + qrot(Q[:, p], np.broadcast_to(self.rig.off[i], (self.n, 3)))
        return P, Q

    def set_world(self, Q):
        self.rot = world_to_local(self.rig.mesh, Q)
        return self

    def pos(self, bone):
        return self.world()[0][:, B[bone]]

    def on_head(self, spot):
        """Where a spot on his face is: (left, up, forward) in metres from the head joint, turning with the head.
        The lips are at (0, 0.03, 0.125)."""
        P, Q = self.world()
        h = B["Head"]
        return P[:, h] + qrot(
            qmul(Q[:, h], np.broadcast_to(qinv(self.rig.Q[h]), (self.n, 4))),
            np.broadcast_to(np.asarray(spot, float), (self.n, 3)),
        )

    def facing(self, bone="Spine2"):
        """Which way a bone faces: unit vectors that point forward (+Z) when he stands at rest."""
        _, Q = self.world()
        return self._face(Q, B[bone])

    def _face(self, Q, b, axis=Z):
        return qrot(Q[:, b], np.broadcast_to(qrot(qinv(self.rig.Q[b]), axis), (self.n, 3)))

    # ---- time
    def at(self, times):
        """Resample at these times (seconds), smoothly in between."""
        s = np.clip(np.asarray(times, float) * self.fps, 0, self.n - 1)
        i = np.minimum(s.astype(int), max(self.n - 2, 0))
        u = s - i
        j = np.minimum(i + 1, self.n - 1)
        a, d = np.maximum(i - 1, 0), np.minimum(i + 2, self.n - 1)

        def between(v, u):
            return 0.5 * (
                2 * v[i]
                + (v[j] - v[a]) * u
                + (2 * v[a] - 5 * v[i] + 4 * v[j] - v[d]) * u**2
                + (3 * v[i] - v[a] - 3 * v[j] + v[d]) * u**3
            )

        return Motion(
            self.rig,
            self.fps,
            between(self.hip, u[:, None]),
            between(continuous(self.rot), u[:, None, None]),
            between(self.root, u[:, None]),
        )

    def cut(self, a, b, fps=None):
        fps = fps or self.fps
        m = self.at(a + np.arange(int(round((b - a) * fps)) + 1) / fps)
        m.fps = fps
        return m

    def warp(self, keys):
        """Retime: keys [(new seconds, old seconds), ...], the first new time being 0."""
        return self.at(curve(keys, np.arange(int(round(keys[-1][0] * self.fps)) + 1) / self.fps, ends=True))

    def speed(self, s):
        return self.at(np.arange(int(round(self.seconds / s * self.fps)) + 1) / self.fps * s)

    def join(self, other, fade=0.2):
        """Play other after this one, crossing over for fade seconds."""
        d = int(round(fade * self.fps))
        n = self.n + other.n - d
        a = self.pick(np.minimum(np.arange(n), self.n - 1))
        b = other.pick(np.clip(np.arange(n) - (self.n - d), 0, other.n - 1))
        return a.mix(b, ease((np.arange(n) - (self.n - d)) / max(d, 1)))

    # ---- place
    def turn(self, deg):
        """Turn everything about the origin (positive = toward his left)."""
        q = yaw_quat(self.c(deg) * DEG)
        self.hip = qrot(q, self.hip)
        self.rot[:, 0] = qmul(q, self.rot[:, 0])
        return self

    def move(self, x=0, y=0, z=0):
        self.hip = self.hip + np.stack([self.c(x), self.c(y), self.c(z)], -1)
        return self

    def center(self, t=0.0):
        """Put the middle of his feet at that moment on the origin."""
        P = self.still(t).world()[0][0]
        m = np.mean([P[LEG[s][k]] for s in "LR" for k in (2, 3)], 0)
        self.hip = self.hip - [m[0], 0, m[2]]
        return self

    def face(self, deg=0, bone="Pelvis", t=None):
        """Turn the whole take so that bone faces deg (at time t, or on average)."""
        f = self.facing(bone)
        f = f[self.frame(t)] if t is not None else f.mean(0)
        return self.turn(deg - np.arctan2(f[0], f[2]) / DEG)

    def mirror(self):
        """Swap left and right."""
        _, Q = self.world()
        twin = [B[{"L": "R", "R": "L"}[b[0]] + b[1:]] if b[:2] in ("L ", "R ") else B[b] for b in BONES[:N]]
        moved = qmul(Q, qinv(self.rig.Q))[:, twin] * [1, -1, -1, 1]
        self.hip, self.root = self.hip * [-1, 1, 1], self.root * [-1, 1, -1]
        return self.set_world(qmul(moved, self.rig.Q))

    def untwist(self):
        """Turn the limbs about their own length until elbows and knees fold as the mesh was built to: about the bone's own -Z."""
        P, Q = self.world()
        for a, b, c in [ARM[s][1:] for s in "LR"] + [LEG[s][:3] for s in "LR"]:
            fold = np.cross(unit(P[:, b] - P[:, a]), unit(P[:, c] - P[:, b]))
            bent = np.linalg.norm(fold, axis=-1) > 0.4
            if bent.sum() < 5:
                continue
            for k in (a, b):
                h = qrot(qinv(Q[bent, k]), unit(fold[bent])).mean(0)
                Q[:, k] = qmul(Q[:, k], axis_angle(X, np.arctan2(h[1], -h[2])))
        return self.set_world(Q)

    def collars(self, rise=30.0, ahead=16.0):
        """Lay the collarbones where ours rest, and let them go up and forward with the arm, as a real shoulder does. A recorded take carries a
        constant turn of both (26 to 46 degrees, another one for every man): the rest pose of its own skeleton, no movement, and on our bodies
        it pulls the shoulders up to the ears. rise, ahead: degrees when the arm points straight up, and straight ahead. Arms and hands keep
        their directions."""
        P, Q = self.world()
        chest = qmul(Q[:, B["Spine2"]], np.broadcast_to(qinv(self.rig.Q[B["Spine2"]]), (self.n, 4)))
        for s, x in (("L", 1), ("R", -1)):
            c, u, f, _ = ARM[s]
            way = qrot(qinv(chest), unit(P[:, f] - P[:, u]))
            up = np.clip((np.arccos(np.clip(-way[:, 1], -1, 1)) / DEG - 30) / 150, 0, 1)
            turn = qmul(yaw_quat(-x * ahead * np.clip(way[:, 2], -0.6, 1) * DEG), axis_angle(Z, x * rise * up * DEG))
            Q[:, c] = qmul(qmul(chest, turn), np.broadcast_to(self.rig.Q[c], (self.n, 4)))
        return self.set_world(Q)

    # ---- joints as a real body has them
    def natural(self, trunk=36.0, neck=52.0, rise=15.0, ahead=21.0, inward=30.0, twist=12.0, kicks=False):
        """Bends every joint the way a healthy man can, and shares a bend among the joints that make it, so that the skin over them keeps its shape.
        What he does stays: where his chest points, where his fists and the balls of his feet are.
        trunk: from hips to chest, neck: from chest to head, in degrees, both shared by their joints; what is more than that his hips come after his
        chest, and his head stays back (his eyes do the rest). rise, ahead: how far a collarbone goes up and forward; then the arm is laid anew to the
        same fist. inward: how far his hips go round over a foot that stands. Legs: a knee points where the toes point, to within so many degrees
        (twist); a heel comes up before the ankle folds too far; the foot tips with a leg that stands aslant; no leg is ever quite straight.
        kicks: a foot in the air keeps the leg it has."""
        r, n = self.rig, self.n
        full = lambda v: np.broadcast_to(np.asarray(v, float), (n, np.shape(v)[-1]))
        rest = np.broadcast_to(r.Q, (n, N, 4))
        feet = self.feet()
        P, Q = self.world()
        legs = Q.copy()
        fists = {s: P[:, ARM[s][3]].copy() for s in "LR"}
        held = {s: Q[:, [ARM[s][3], *FINGERS_OF[s]]].copy() for s in "LR"}
        out = {s: self._points(P, Q, ARM[s][1], ARM[s][3]) for s in "LR"}
        D = qmul(Q, qinv(rest))  # how every bone has turned since he stood at rest
        hips, chest, head = (D[:, B[b]].copy() for b in ("Pelvis", "Spine2", "Head"))
        one = np.broadcast_to([0, 0, 0, 1.0], (n, 4))
        # the back: the hips come after the chest
        bend, _ = _held_back(qmul(qinv(hips), chest), trunk)
        hips, was = qmul(chest, qinv(bend)), chest
        # and no further round than his legs let them: a thigh turns in by so many degrees, and out by more
        yaw = lambda q: np.arctan2(*qrot(q, full(Z))[:, [0, 2]].T)
        side = {s: _turn(feet[s].yaw - r.foot_yaw[s] - yaw(hips)) / DEG for s in "LR"}  # where his toes point, from where his hips do
        on = {s: 1 - ease((feet[s].lift - 0.05) / 0.10) for s in "LR"}
        back = on["L"] * (np.minimum(side["L"] + inward, 0) + np.maximum(side["L"] - 65, 0)) + on["R"] * (np.maximum(side["R"] - inward, 0) + np.minimum(side["R"] + 65, 0))
        hips = qmul(yaw_quat(blur(back, 1.0) * DEG), hips)
        bend, _ = _held_back(qmul(qinv(hips), chest), trunk + 8)
        chest = qmul(hips, bend)
        for b, k in (("Bip01", 0.0), ("Pelvis", 0.0), ("Spine", 0.26), ("Spine1", 0.62), ("Spine2", 1.0)):
            D[:, B[b]] = qmul(hips, slerp(one, bend, np.full(n, k)))
        # the head stays back
        bend, _ = _held_back(qmul(qinv(chest), head), neck)
        for b, k in (("Neck", 0.48), ("Head", 1.0)):
            D[:, B[b]] = qmul(chest, slerp(one, bend, np.full(n, k)))
        # the collarbones
        for s, x in (("L", 1), ("R", -1)):
            c, u = ARM[s][:2]
            lies = unit(r.P[u] - r.P[c])
            v = qrot(qmul(qinv(was), D[:, c]), full(lies))
            up, fore = np.arcsin(np.clip(v[:, 1], -1, 1)) / DEG, np.arctan2(v[:, 2], x * v[:, 0]) / DEG
            up0, fore0 = np.arcsin(lies[1]) / DEG, np.arctan2(lies[2], x * lies[0]) / DEG
            up = up0 + _between(up - up0, -3, rise)
            fore = (fore0 + _between(fore - fore0, -6, ahead)) * DEG
            want = np.stack([x * np.cos(up * DEG) * np.cos(fore), np.sin(up * DEG), np.cos(up * DEG) * np.sin(fore)], -1)
            D[:, c] = qmul(chest, from_to(full(lies), want))
        Q = qmul(D, rest)
        self.set_world(Q)
        for s in "LR":
            self.reach(s, fists[s], elbow=out[s])
            _, Q = self.world()
            Q[:, [ARM[s][3], *FINGERS_OF[s]]] = held[s]
            self.set_world(Q)
        self.stands(feet, twist)
        if kicks:
            _, Q = self.world()
            for s, f in feet.items():
                w = ease((f.lift - 0.012) / 0.04)
                Q[:, LEG[s]] = slerp(Q[:, LEG[s]], legs[:, LEG[s]], np.repeat(w[:, None], 4, 1))
            self.set_world(Q)
        return self

    def stands(self, feet, twist=12.0, bent=12.0):
        """The legs under these feet: knees over the toes, no ankle turned, folded or tipped further than one goes, and no leg straighter than
        bent degrees in the knee: first its heel comes up, then his hips come down."""
        r, n = self.rig, self.n
        was = {s: f.copy() for s, f in feet.items()}
        more = {s: np.zeros(n) for s in feet}  # how much further the knee goes after the toes
        for turn in range(5):
            for s, f in feet.items():
                toes = f.yaw - r.foot_yaw[s]
                off = _turn(np.arctan2(was[s].knee[:, 0], was[s].knee[:, 2]) - toes) / DEG
                clear = np.linalg.norm(was[s].knee[:, [0, 2]], axis=1)  # a knee that points up or down has no such way
                yaw = toes + (_between(off, -twist, twist) * np.clip(clear / 0.5, 0, 1) + more[s]) * DEG
                f.knee = np.stack([np.sin(yaw), 0 * yaw, np.cos(yaw)], -1)
            self.set_feet(feet, bent, 50)
            if turn == 4:
                return self
            P, Q = self.world()
            down = np.zeros(n)
            for s, f in feet.items():
                th, ca, fo, to = LEG[s]
                D = lambda b: qmul(Q[:, b], np.broadcast_to(qinv(r.Q[b]), (n, 4)))
                a = qmul(qinv(D(ca)), D(fo))
                yaw = _turn(2 * np.arctan2(a[:, 1], a[:, 3]))
                tip = qmul(axis_angle(Y, -yaw), a)
                tip = 2 * np.where(tip[:, 3:] < 0, -tip, tip)[:, :3] / DEG  # small enough for that
                on = np.clip(1 - (f.lift - 0.03) / 0.05, 0, 1)
                more[s] = np.clip(more[s] + 0.7 * on * (yaw / DEG - _between(yaw / DEG, -twist, twist)), -30, 30)
                f.pitch = f.pitch + on * np.maximum(np.minimum(-tip[:, 0] - 30, 50 - f.pitch), 0)
                f.pitch = np.where(f.pitch > 0, f.pitch * (1 - on) + on * _between(f.pitch, -30, 54), f.pitch)
                f.roll = f.roll - on * (tip[:, 2] - _between(tip[:, 2], -15, 15))
                down = np.maximum(down, on * self.short[s] / np.maximum(-unit(P[:, fo] - P[:, th])[:, 1], 0.5))
            if down.any():
                self.hip[:, 1] -= np.maximum(blur(down, 1.5), down)

    # ---- bending the body
    def turns(self, nod=0, turn=0, tilt=0):
        a = [self.c(v) * DEG for v in (nod, turn, tilt)]
        return qmul(axis_angle(Y, a[1]), qmul(axis_angle(Z, a[2]), axis_angle(X, a[0])))

    def bend(self, bone, nod=0, turn=0, tilt=0):
        """Turn a bone and everything it carries. nod + is forward and down, turn + is to his left, tilt + is toward his right."""
        _, Q = self.world()
        b = CARRIED[bone]
        Q[:, b] = qmul(self.turns(nod, turn, tilt)[:, None], Q[:, b])
        return self.set_world(Q)

    def fold(self, bone, x=0, y=0, z=0):
        """Turn a bone about its own axes: x twists along it; z folds fingers in, and opens elbows and knees."""
        q = qmul(axis_angle(X, self.c(x) * DEG), qmul(axis_angle(Y, self.c(y) * DEG), axis_angle(Z, self.c(z) * DEG)))
        self.rot[:, B[bone]] = qmul(self.rot[:, B[bone]], q)
        return self

    def torso(self, nod=0, turn=0, tilt=0, share=(0.3, 0.35, 0.35), eyes=0.0):
        """Bend the whole back. eyes = how much of it the head gives back (1 keeps the face where it was)."""
        nod, turn, tilt = self.c(nod), self.c(turn), self.c(tilt)
        for b, s in zip(("Spine", "Spine1", "Spine2"), share):
            self.bend(b, nod * s, turn * s, tilt * s)
        k = -0.5 * eyes
        return self.bend("Neck", nod * k, turn * k, tilt * k).bend("Head", nod * k, turn * k, tilt * k) if eyes else self

    def look(self, yaw=0, pitch=0, w=1.0, tilt=None, neck=0.5):
        """Point the face: yaw + to his left, pitch + down. w = how strongly.
        tilt also levels the head, leaning it toward his right."""
        _, Q = self.world()
        h, k = B["Head"], B["Neck"]
        y, p, w = self.c(yaw) * DEG, self.c(pitch) * DEG, self.c(w)
        want = np.stack([np.sin(y) * np.cos(p), -np.sin(p), np.cos(y) * np.cos(p)], -1)
        r = from_to(self._face(Q, h), want)
        one = np.broadcast_to([0, 0, 0, 1.0], r.shape)
        if tilt is not None:
            up = qrot(r, self._face(Q, h, Y))
            level = unit(np.cross(want, np.cross(Y, want)))
            a = np.arctan2(np.sum(np.cross(up, level) * want, -1), np.sum(up * level, -1))
            r = qmul(axis_angle(want, a + self.c(tilt) * DEG), r)
        Q[:, k] = qmul(slerp(one, r, w * neck), Q[:, k])
        Q[:, h] = qmul(slerp(one, r, w), Q[:, h])
        return self.set_world(Q)

    def level(self, most=8.0):
        """Heads that lie on a shoulder draw the eye: whatever tilt goes beyond this many degrees is softly held back."""
        _, Q = self.world()
        h, k = B["Head"], B["Neck"]
        face = self._face(Q, h)
        side = np.cross(Y, face)  # his left, shorter the more he looks straight up or down
        clear = ease(np.linalg.norm(side, axis=1) / 0.5)
        lean = np.arcsin(np.clip(np.sum(self._face(Q, h, Y) * unit(side), -1), -1, 1)) / DEG
        r = axis_angle(face, (lean - most * np.tanh(lean / most)) * clear * DEG)
        one = np.broadcast_to([0, 0, 0, 1.0], r.shape)
        Q[:, k] = qmul(slerp(one, r, np.full(self.n, 0.5)), Q[:, k])
        Q[:, h] = qmul(r, Q[:, h])
        return self.set_world(Q)

    # ---- arms
    def reach(self, side, target, w=1.0, elbow=None, fingers=None, palm=None):
        """Put the wrist at target. elbow, fingers and palm are the directions they point; left out, they stay as they were."""
        P, Q = self.world()
        _, u, f, h = ARM[side]
        w = self.c(w)
        k = w[:, None]
        goal = P[:, h] * (1 - k) + self.c(target) * k
        out = self._points(P, Q, u, h)
        if elbow is not None:
            out = unit(out * (1 - k) + unit(self.c(elbow)) * k)
        held = qmul(qinv(Q[:, f]), Q[:, h])
        fist = qmul(qinv(Q[:, h])[:, None], Q[:, FINGERS_OF[side]])
        Q[:, u], Q[:, f] = self._limb(P[:, u], goal, out, f, h)
        hand = qmul(Q[:, f], held)
        if fingers is not None or palm is not None:
            a = unit(self.c(fingers)) if fingers is not None else qrot(hand, np.broadcast_to(X, (self.n, 3)))
            b = self.c(palm) if palm is not None else qrot(hand, np.broadcast_to(Y, (self.n, 3)))
            hand = slerp(hand, axes_quat(a, np.cross(a, b)), w)
        Q[:, h] = hand
        Q[:, FINGERS_OF[side]] = qmul(hand[:, None], fist)
        return self.set_world(Q)

    def _points(self, P, Q, a, c):
        """Which way the elbow or knee between bones a and c points."""
        u = unit(P[:, c] - P[:, a])
        return unit(np.cross(qrot(Q[:, a], np.broadcast_to(Z, (self.n, 3))), u))

    def _limb(self, root, target, pole, b, c):
        """Solve a two-bone limb outright: world turns of its upper and lower bone. b and c are its middle and end joints."""
        la, lb = np.linalg.norm(self.rig.off[b]), np.linalg.norm(self.rig.off[c])
        d = target - root
        L = np.linalg.norm(d, axis=-1, keepdims=True)
        D = np.clip(L, abs(la - lb) + 0.02, (la + lb) * 0.9995)
        u = d / np.maximum(L, 1e-9)
        p = unit(pole - u * np.sum(pole * u, -1, keepdims=True))
        ca = np.clip((la * la + D * D - lb * lb) / (2 * la * D), -1, 1)
        mid = root + u * la * ca + p * la * np.sqrt(1 - ca * ca)
        hinge = np.cross(u, p)
        return axes_quat(mid - root, hinge), axes_quat(root + u * D - mid, hinge)

    def hands(self, left=None, right=None):
        """Set the fingers: a pose name from hands.py, or keys [(seconds, name), ...] to change over time."""
        from hands import pose

        for s, want in (("L", left), ("R", right)):
            if want is None:
                continue
            keys = [(0, want)] if isinstance(want, str) else want
            at = np.array([k[0] for k in keys], float)
            q = np.stack([pose(k[1], s, self.rig) for k in keys])
            i = np.clip(np.searchsorted(at, self.t, "right") - 1, 0, len(at) - 1)
            j = np.minimum(i + 1, len(at) - 1)
            u = ease((self.t - at[i]) / np.maximum(at[j] - at[i], 1e-6))
            self.rot[:, FINGERS_OF[s]] = slerp(q[i], q[j], np.repeat(u[:, None], 15, 1))
        return self

    # ---- legs
    def lowest(self, P=None, Q=None):
        """Height of the lowest point of each sole, per frame."""
        if P is None:
            P, Q = self.world()
        return {
            s: np.min(
                [np.min(P[:, b, 1][:, None] + qrot(Q[:, b][:, None], pts[None])[..., 1], 1) for b, pts in self.rig.sole[s]], 0
            )
            for s in "LR"
        }

    def feet(self):
        """Read both feet as tracks that can be edited and given back to set_feet."""
        P, Q = self.world()
        low = self.lowest(P, Q)
        out = {}
        for s in "LR":
            th, ca, fo, to = LEG[s]
            f = Foot(self.n, lift=low[s], x=P[:, to, 0], z=P[:, to, 2])
            out[s] = f
            m = to_mat(qmul(Q[:, fo], np.broadcast_to(qmul(qinv(self.rig.Q[fo]), yaw_quat(self.rig.foot_yaw[s])), (self.n, 4))))
            f.yaw = np.unwrap(np.arctan2(m[:, 0, 2], m[:, 2, 2]))
            f.pitch = np.arcsin(np.clip(-m[:, 1, 2], -1, 1)) / DEG
            f.roll = np.arctan2(m[:, 1, 0], m[:, 1, 1]) / DEG
            f.knee = self._points(P, Q, th, fo)
        return out

    def set_feet(self, feet, bent=7.2, heel=75.0):
        """Bend both legs so the feet follow these tracks. The hips stay; if a leg is too short, its heel comes up, as far as heel says (degrees);
        what it lacks even then is kept in self.short, in metres. bent: no knee is straighter than that."""
        P, Q = self.world()
        n, r = self.n, self.rig
        self.short = {}
        for s, f in feet.items():
            th, ca, fo, to = LEG[s]
            a, b = np.linalg.norm(r.off[ca]), np.linalg.norm(r.off[fo])
            reach = np.sqrt(a * a + b * b + 2 * a * b * np.cos(bent * DEG))
            pitch = np.broadcast_to(f.pitch, n).copy()
            ball = np.stack([f.x, 0 * f.x, f.z], -1)
            yaw = yaw_quat(f.yaw - r.foot_yaw[s])
            flat = np.clip(1 - f.lift / 0.06, 0, 1)
            for _ in range(10):  # each round lifts the heel of a leg that cannot reach
                tilt = qmul(yaw_quat(f.yaw), qmul(axis_angle(X, pitch * DEG), axis_angle(Z, f.roll * DEG)))
                back = yaw_quat(-r.foot_yaw[s])
                Q[:, fo] = qmul(tilt, qmul(back, r.Q[fo]))
                Q[:, to] = qmul(yaw, np.broadcast_to(r.Q[to], (n, 4)))
                loose = np.where(pitch > 0, (1 - flat) * 0.6, 1.0)
                Q[:, to] = slerp(Q[:, to], qmul(Q[:, fo], np.broadcast_to(r.rest[to], (n, 4))), loose)
                P[:, to] = ball
                P[:, fo] = ball - qrot(Q[:, fo], np.broadcast_to(r.off[to], (n, 3)))
                up = (f.lift - self.lowest(P, Q)[s])[:, None] * Y
                ankle = P[:, fo] + up
                far = np.linalg.norm(ankle - P[:, th], axis=-1) - reach
                if np.all(far < 5e-4):
                    break
                pitch = np.maximum(np.minimum(pitch + np.clip(far, 0, None) * 330, heel), pitch)
            self.short[s] = np.maximum(far, 0)
            Q[:, th], Q[:, ca] = self._limb(P[:, th], ankle, f.knee, ca, fo)
        return self.set_world(Q)

    def plant(self, speed=0.25, height=0.035, hold=0.1, fade=0.12, strike=0.0, clear=0.0):
        """Clean the feet of a recorded take: find when each one stands, pin it there, and keep both out of the ground.
        strike, for walks: a landing foot stays up until it is this close to its spot, then comes down on it, never skimming in.
        clear, for a man who drags his feet: a step from one spot to the next leaves the ground by this much."""
        feet = self.feet()
        for f in feet.values():
            f.lift = f.lift - np.percentile(f.lift, 8)
            v = blur(np.hypot(np.gradient(blur(f.x, 1.5)), np.gradient(blur(f.z, 1.5))) * self.fps, 1.5)
            down = (v < speed) & (f.lift < height)
            runs, a = [], None
            for i in range(self.n + 1):
                if i < self.n and down[i]:
                    a = i if a is None else a
                elif a is not None:
                    if i - a >= hold * self.fps or (a == 0 and i == self.n):
                        runs.append((a, i))
                    a = None
            if not runs:
                f.lift = np.maximum(f.lift, 0)
                continue
            at, fix = [], []
            for a, b in runs:
                spot = {p: np.median(getattr(f, p)[a:b]) for p in ("x", "z", "yaw")}
                if strike and a > 0:
                    short = np.hypot(f.x - spot["x"], f.z - spot["z"])
                    a = a - np.argmax(np.r_[short[a - 1 :: -1] > strike, True])
                    way = slice(max(0, a - int(0.25 * self.fps)), a)
                    f.lift[way] = np.maximum(f.lift[way], np.minimum(0.3 * (short[way] - strike) + 0.008, 0.06))
                k = slice(a, b)
                err = [spot[p] - getattr(f, p)[k] for p in ("x", "z", "yaw")]
                at += list(range(a, b))
                fix += list(np.stack(err, -1))
            fix = np.stack([np.interp(np.arange(self.n), at, np.array(fix)[:, j]) for j in range(3)], -1)
            stand = np.zeros(self.n)
            stand[at] = 1
            stand = np.clip(blur(stand, fade * self.fps / 2), 0, 1)
            stand[at] = np.maximum(stand[at], 0.5)
            f.x, f.z, f.yaw = f.x + fix[:, 0], f.z + fix[:, 1], f.yaw + fix[:, 2]
            f.lift = np.maximum(f.lift, 0) * (1 - ease(stand * 1.4 - 0.2))
            f.roll = f.roll * (1 - 0.7 * stand)
            f.pitch = np.where(f.pitch < 0, f.pitch * (1 - stand), f.pitch)
            for (_, a), (b, _) in zip(runs, runs[1:]):
                if clear and b - a > 1:
                    k = slice(a, b)
                    far = np.hypot(f.x[b] - f.x[a - 1], f.z[b] - f.z[a - 1])
                    f.lift[k] = np.maximum(
                        f.lift[k], clear * min(far / 0.15, 1) * np.sin(np.pi * np.arange(1, b - a + 1) / (b - a + 1))
                    )
        return self.set_feet(feet)

    # ---- mixing
    def _like(self, other):
        return other if other.n == self.n else other.pick([0] * self.n)

    def mix(self, other, w, bones=None):
        """Blend toward other (as long as this, or a single pose) by w.
        bones: only these; the hips move only if the first bone is among them."""
        o = self._like(other)
        w = np.asarray(self.c(w))
        b = list(range(N)) if bones is None else list(bones)
        self.rot[:, b] = slerp(self.rot[:, b], o.rot[:, b], np.repeat(w[:, None], len(b), 1))
        if 0 in b:
            self.hip = self.hip * (1 - w[:, None]) + o.hip * w[:, None]
        return self

    def alive(self, take, k=1.0, bones=None, hip=None):
        """Add the small movements of a recorded take (how it differs from its own average) on top of this pose."""
        b = [i for i in range(N) if i not in FINGERS_OF["L"] + FINGERS_OF["R"]] if bones is None else list(bones)
        t = self._like(take)
        d = qmul(qinv(mean_quat(t.rot[:, b]))[None], t.rot[:, b])
        one = np.broadcast_to([0, 0, 0, 1.0], d.shape)
        self.rot[:, b] = qmul(self.rot[:, b], slerp(one, d, np.repeat(np.asarray(self.c(k))[:, None], len(b), 1)))
        h = k if hip is None else hip
        self.hip = self.hip + (t.hip - t.hip.mean(0)) * np.asarray(self.c(h))[:, None]
        return self

    def borrow(self, take, k=1.0, bones=TRUNK, hip=1.0, base=0.0):
        """Do what the man in another take does: every turn of his body since his own moment base, and every shift of his hips,
        added to this pose."""
        i = take.frame(base)
        b = list(bones)
        _, Q = self.world()
        _, T = take.world()
        d = qmul(T[:, b], qinv(T[i, b])[None])
        d = np.where(d[..., 3:] < 0, -d, d)
        one = np.broadcast_to([0, 0, 0, 1.0], d.shape)
        Q[:, b] = qmul(slerp(one, d, np.repeat(np.asarray(self.c(k))[:, None], len(b), 1)), Q[:, b])
        self.hip = self.hip + (take.hip - take.hip[i]) * np.asarray(self.c(hip))[:, None]
        return self.set_world(Q)

    def bigger(self, k, bones=None, wrap=False, seconds=0.9):
        """Push each joint away from its own slow average: above 1 makes the gestures larger, below 1 holds them back."""
        b = list(range(1, N)) if bones is None else list(bones)
        q = continuous(self.rot[:, b])
        base = qnorm(blur(q, seconds * self.fps, wrap))
        d = qmul(qinv(base), q)
        d = np.where(d[..., 3:] < 0, -d, d)
        one = np.broadcast_to([0, 0, 0, 1.0], d.shape)
        self.rot[:, b] = qmul(base, slerp(one, d, np.repeat(np.asarray(self.c(k))[:, None], len(b), 1)))
        return self

    def late(self, bones, seconds, w=1.0, wrap=False):
        """These joints do what they did a moment ago: loose, heavy parts."""
        t = self.t - self.c(seconds)
        o = self.at(t % self.seconds if wrap else np.maximum(t, 0))
        b = list(bones)
        self.rot[:, b] = slerp(self.rot[:, b], o.rot[:, b], np.full((self.n, len(b)), w))
        return self

    def loop(self, seconds, fade=0.5):
        """Make a seamless loop of this length: what comes after its end is faded over its beginning."""
        k = int(round(seconds * self.fps))
        d = min(int(round(fade * self.fps)), self.n - 1 - k)
        assert d > 1, "the take is too short to fade the loop"
        a = self.pick(np.arange(k + 1))
        w = np.zeros(k + 1)
        w[: d + 1] = 1 - ease(np.arange(d + 1) / d)
        a.mix(self.pick(np.minimum(np.arange(k + 1) + k, self.n - 1)), w)
        a.hip[-1], a.rot[-1] = a.hip[0], a.rot[0]
        return a

    def find_loop(self, start, seconds, slack=0.8):
        """The nearby start and length whose two ends match best in pose and speed."""
        P, _ = self.world()
        k = [
            B[b]
            for b in (
                "Pelvis",
                "Spine2",
                "Head",
                "L Forearm",
                "L Hand",
                "R Forearm",
                "R Hand",
                "L Calf",
                "L Foot",
                "R Calf",
                "R Foot",
            )
        ]
        p = P[:, k].reshape(self.n, -1)
        v = np.gradient(p, axis=0) * self.fps * 0.15
        f = np.concatenate([p, v], 1)
        a = np.arange(self.frame(start - slack), self.frame(start + slack) + 1)
        d = np.arange(int((seconds - slack) * self.fps), int((seconds + slack) * self.fps) + 1)
        best = (1e9, 0, 1)
        for i in a:
            j = i + d[(i + d) < self.n - 2]
            if len(j):
                e = np.linalg.norm(f[j] - f[i], axis=1) + 0.02 * np.abs((j - i) / self.fps - seconds)
                m = int(np.argmin(e))
                best = min(best, (e[m], i, j[m] - i))
        return best[1] / self.fps, best[2] / self.fps

    # ---- walking
    def straighten(self, seconds=0.7):
        """Lay a walk out along +Z, however the path curved, and move its travel to the ground track at one steady speed."""
        p = blur(self.hip[:, [0, 2]], seconds * self.fps)
        d = np.gradient(p, axis=0)
        a = np.unwrap(np.arctan2(d[:, 0], d[:, 1]))
        s = np.cumsum(np.linalg.norm(d, axis=1))
        steady = np.linspace(s[0], s[-1], self.n)
        q = yaw_quat(-a)
        self.hip = qrot(q, self.hip - np.stack([p[:, 0], 0 * a, p[:, 1]], -1)) + np.stack([0 * a, 0 * a, s - steady], -1)
        self.rot[:, 0] = qmul(q, self.rot[:, 0])
        self.root = np.stack([0 * a, steady - steady[0], 0 * a], -1)
        return self

    def longer(self, k):
        """Longer (or shorter) steps: scales the travel and how far the feet swing with it."""
        f = self.feet()
        self.root[:, 1] *= k
        for s in "LR":
            f[s].z = self.hip[:, 2] + (f[s].z - self.hip[:, 2]) * k
        return self.set_feet(f)

    def tread(self, **options):
        """Clean the feet of a finished loop, walking or standing, so they match across the seam as well. Options as for plant."""
        n = self.n - 1
        i = np.arange(3 * n + 1)
        m = self.pick(i % n)
        root = (self.root - self.root[0])[i % n] + (i // n)[:, None] * (self.root[-1] - self.root[0])
        shift = np.stack([root[:, 0], 0 * root[:, 0], root[:, 1]], -1)
        m.root[:] = 0
        m.hip = m.hip + shift
        m.plant(**options)
        m.hip = m.hip - shift
        k = np.arange(n, 2 * n + 1)
        self.hip, self.rot = m.hip[k], m.rot[k]
        self.root = self.root - self.root[0]
        self.hip[-1], self.rot[-1] = self.hip[0], self.rot[0]
        return self

    # ---- sitting
    def underside(self, frame=0):
        """Height of the lowest skin under the hips: what touches the seat."""
        m = self.rig.mesh
        P, Q = fk(m, self.hip[[frame]] / self.rig.H, self.rot[[frame]])
        v = skin(m, P, Q)
        near = np.hypot(*(v - P[0, B["Pelvis"]])[:, [0, 2]].T) < 0.17
        own = np.isin(m.verts["joints"][:, 0], [B[b] for b in ("Pelvis", "Spine", "L Thigh", "R Thigh")])
        return v[near & own, 1].min()

    def sit(self, height, feet=None):
        """Lift him so he sits on something this high.
        feet: how high the soles rest (0 = the ground); None lets them hang where the legs take them."""
        i = range(0, self.n, max(1, self.n // 8))
        f = self.feet()
        self.move(y=height - np.mean([self.underside(k) for k in i]))
        if feet is None:
            return self
        for s in "LR":
            f[s].lift = np.maximum(f[s].lift - np.percentile(f[s].lift, 10), 0) + feet
        return self.set_feet(f)

    # ---- touching himself and the ground
    def off_body(self, wrap=False, until=None, press=0.01, fade=0.08):
        """Keep his forearms and hands outside the rest of him. Where a forearm would sink in, the arm swings out from the
        shoulder; where a hand would, it is drawn straight out, and elbow and shoulder give way.
        press: how far flesh gives. until: only up to this moment."""
        n = self.n - 1 if wrap else self.n
        look = np.arange(0, n if until is None else self.frame(until), max(1, round(self.fps / 30)))
        each = np.minimum(np.arange(self.n) % n, look[-1])
        arms = ARMS["L"][1:] + ARMS["R"][1:]
        body = self._posed(self._skin_of([b for b in range(NUM_BONES) if b not in arms], 0.035), look)
        for s in "LR":
            fore, hand = self._skin_of([ARM[s][2]], 0.025), self._skin_of([ARM[s][3]] + FINGERS_OF[s], 0.02)
            for _ in range(3):
                spot, out, far = self._way_out(fore, body, look, each, press, fade, wrap)
                if far.any():
                    P, Q = self.world()
                    arm = spot - P[:, B[f"{s} UpperArm"]]
                    q = axis_angle(np.cross(arm, out), np.minimum(far / np.linalg.norm(arm, axis=1), 1.0))
                    Q[:, CARRIED[f"{s} UpperArm"]] = qmul(q[:, None], Q[:, CARRIED[f"{s} UpperArm"]])
                    self.set_world(Q)
                _, out, more = self._way_out(hand, body, look, each, press, fade, wrap)
                if more.any():
                    self.reach(s, self.pos(f"{s} Hand") + more[:, None] * out)
                elif not far.any():
                    break
        return self

    def _way_out(self, part, body, look, each, press, fade, wrap):
        """How a part of an arm gets out of the body: where it is stuck, which way is out, and how far; smooth over time."""
        spot, way, far = np.zeros((len(look), 3)), np.zeros((len(look), 3)), np.zeros(len(look))
        for k, (v, at, out) in enumerate(zip(self._posed(part, look)[0], *body)):
            near = np.all((at > v.min(0) - 0.16) & (at < v.max(0) + 0.16), axis=1)  # the rest of him cannot matter
            if not near.any():
                continue
            at, out = at[near], out[near]
            gap = (v**2).sum(1)[:, None] - 2 * np.einsum("vi,bi->vb", v, at) + (at**2).sum(1)
            j = gap.argmin(1)
            deep = np.maximum(np.where(gap.min(1) < 0.16**2, np.sum((at[j] - v) * out[j], -1) - press, 0), 0)
            if deep.any():
                spot[k] = (v * deep[:, None]).sum(0) / deep.sum()
                way[k], far[k] = unit((out[j] * deep[:, None]).sum(0)), deep.max()
        stuck = far > 0
        if not stuck.any():
            return spot, way, far
        spot = np.stack([np.interp(each, look[stuck], x) for x in spot[stuck].T], -1)
        way = np.stack([np.interp(each, look, x) for x in (way * far[:, None]).T], -1)
        far = self._ahead(np.interp(each, look, far), fade, wrap)
        return spot, unit(blur(way, fade * self.fps / 2, wrap)), far

    def floor(self, after=0.0, fade=0.1, sink=0.004, belly=0.0):
        """Keep him above the ground from this moment on. He lies on his trunk, head and legs, and is lifted wherever they would
        go under. An arm that is still too low, often one he fell on, then turns up at the shoulder and the elbow by itself.
        belly: how far a soft belly may flatten against the ground."""
        start = self.frame(after)
        arms = ARMS["L"][1:] + ARMS["R"][1:]
        body = self._skin_of([b for b in range(NUM_BONES) if b not in arms])
        soft = belly * np.isin(body.verts["joints"][:, 0], [B["Spine"], B["Spine1"]])
        P, Q = fk(self.rig.mesh, self.hip / self.rig.H, self.rot)
        up = np.zeros(self.n)
        for i in range(start, self.n):
            up[i] = max(-(skin(body, P, Q, i)[:, 1] + soft).min() - sink, 0)
        self.hip[:, 1] += self._ahead(up, fade)
        for s in "LR":
            for joint in ("UpperArm", "Forearm", "UpperArm", "Forearm"):
                self._raise(f"{s} {joint}", start, fade, sink)
        return self

    def _skin_of(self, bones, gap=None):
        """The skin that these bones carry, as something skin() can pose. With gap: one point every so many metres, and only of
        his body and head: no hair, no hat, no inside of a sleeve."""
        m = self.rig.mesh
        v = m.verts
        own = v["joints"][np.arange(len(v)), v["weights"].argmax(1)]
        mine = np.isin(own, bones)
        if gap:
            flesh = np.zeros(len(v), bool)
            for part, first, count in m.subs:
                if part.endswith(("_body", "_head")):
                    flesh[m.indices[first : first + count]] = True
            for b in np.unique(own[mine]):
                k = own == b
                flesh[k] &= np.sum(v["normal"][k] * (v["pos"][k] - v["pos"][k].mean(0)), -1) > 0
            mine &= flesh
            _, one = np.unique(np.floor(v["pos"][mine] / gap).astype(int), axis=0, return_index=True)
            return SimpleNamespace(inv_bind=m.inv_bind, verts=v[mine][one])
        return SimpleNamespace(inv_bind=m.inv_bind, verts=v[mine])

    def _posed(self, part, frames):
        """Where those points are at these frames, and which way the skin faces there."""
        P, Q = fk(self.rig.mesh, self.hip[frames] / self.rig.H, self.rot[frames])
        turn = np.einsum("fbij,bjk->fbik", to_mat(Q), part.inv_bind)
        turn[..., 3] += P
        v = part.verts
        at, out = 0, 0
        for k in range(4):
            w = v["weights"][:, k : k + 1] / 255.0
            m = turn[:, v["joints"][:, k]]
            at = at + w * (np.einsum("fvij,vj->fvi", m[..., :3], v["pos"]) + m[..., 3])
            out = out + w * np.einsum("fvij,vj->fvi", m[..., :3], v["normal"])
        return at, unit(out)

    def _ahead(self, up, fade, wrap=False):
        """An amount that is never less than asked for, and comes and goes smoothly around it."""
        r = max(1, int(fade * self.fps))
        i = np.arange(self.n)[:, None] + np.arange(-r, r + 1)
        wide = up[i % (self.n - 1) if wrap else np.clip(i, 0, self.n - 1)].max(1)
        return np.maximum(blur(wide, r / 2, wrap), up)

    def _raise(self, bone, start, fade, sink, part=None):
        """Turn this bone, and what hangs from it, up until none of its skin (or of this part of it) is under the ground."""
        b = B[bone]
        part = part or self._skin_of(CARRIED[bone])
        P, Q = fk(self.rig.mesh, self.hip / self.rig.H, self.rot)
        turn = np.zeros((self.n, 3))  # axis times angle
        for i in range(start, self.n):
            v = skin(part, P, Q, i)
            r = v[v[:, 1].argmin()] - P[i, b]
            flat = max(np.hypot(r[0], r[2]), 0.08)
            turn[i] = unit([-r[2], 0, r[0]]) * np.clip((-v[:, 1].min() - sink) / flat, 0, 0.5)
        if turn.any():
            Q = Q[:, :N]
            need = np.linalg.norm(turn, axis=1)
            turn = blur(turn, fade * self.fps / 2)  # the turn as a whole, or it snaps when the lowest point changes sides
            size = np.linalg.norm(turn, axis=1)
            q = axis_angle(turn, size * np.clip(self._ahead(need, fade) / np.maximum(size, 1e-4), 1, 2))
            Q[:, CARRIED[bone]] = qmul(q[:, None], Q[:, CARRIED[bone]])
            self.set_world(Q)

    # ---- out
    def _spin(self, q, wrap=False):
        """How fast a bone turns at every frame, in degrees a second."""
        s = np.degrees(2 * np.arccos(np.clip(np.abs(np.sum(q * np.roll(q, 1, 0), -1)), 0, 1))) * self.fps
        if not wrap:
            s[0] = 0
        return np.maximum(s, np.r_[s[1:], s[:1]])

    def calm_wrists(self, twist=90.0, bend=100.0, arm=0.5, fast=700.0, wrap=False):
        """A wrist is no screw and no hinge: a hand is never turned further than twist degrees about the length of its forearm, nor
        bent further than bend degrees, both seen from the rest pose. Where a pose leads far outside that, mostly because it goes the
        long way round, the hand takes the smoothest way from the last good frame to the next one, and starts earlier and ends
        later until it turns no faster than fast degrees a second. The forearm gives up to 30 degrees of the turn that is missing,
        as a real one does."""
        n = self.n
        for s in "LR":
            f, h = B[f"{s} Forearm"], B[f"{s} Hand"]
            q = qmul(self.rot[:, h], np.broadcast_to(qinv(self.rig.rest[h]), (n, 4)))
            q = np.where(q[:, 3:] < 0, -q, q)
            t = 2 * np.arctan2(q[:, 0], q[:, 3]) / DEG  # the turn, -180 to 180, and what is left of it: the bend
            turn = axis_angle(np.broadcast_to(X, (n, 3)), t * DEG)
            b = 2 * np.arccos(np.clip(np.hypot(q[:, 0], q[:, 3]), 0, 1)) / DEG
            far = np.maximum(np.abs(t) - twist, b - bend)
            whirl = self._spin(q, wrap) > 1.6 * fast
            for at, name in self.events:
                if name == "hit":  # a fist may turn over as quickly as it likes when it lands
                    whirl[np.abs(np.arange(n) / self.fps - at) < 0.15] = False
            if far.max() <= 0 and not whirl.any():
                continue
            kept = np.clip(t, -twist, twist)
            one = np.broadcast_to([0, 0, 0, 1.0], (n, 4))
            held = qmul(slerp(one, qmul(q, qinv(turn)), np.minimum(1, bend / np.maximum(b, 1))), axis_angle(np.broadcast_to(X, (n, 3)), kept * DEG))
            trust = np.where(far <= 0, 1.0, np.exp(-far / 6))
            near = np.minimum(1, blur((far > 8).astype(float), 0.10 * self.fps, wrap) * 6)  # around such a place, no whirling either
            trust *= 1 - near * (1 - np.minimum(1, 500 / np.maximum(self._spin(held, wrap), 1)) ** 2)
            around_it = blur(((far > 0) | whirl).astype(float), 0.25 * self.fps, wrap) > 1e-3
            good = held
            for wider in range(1, 9):
                held = _smooth_way(good, trust, 2.0 * (self.fps / 60) ** 4, wrap)
                quick = (self._spin(held, wrap) > fast) & around_it
                if not quick.any():
                    break
                trust *= 1 - np.minimum(1, blur(quick.astype(float), 0.025 * wider * self.fps, wrap) * 4)
                if not wrap:  # a clip begins and ends where its neighbours do
                    trust[0] = trust[-1] = 1.0
            give = blur(np.clip(arm * (t - kept), -30, 30) * trust ** 0.25, 2 * self.fps / 60, wrap)
            x = axis_angle(np.broadcast_to(X, (n, 3)), give * DEG)
            self.rot[:, h] = qnorm(qmul(held, np.broadcast_to(self.rig.rest[h], (n, 4))))
            self.rot[:, f] = qnorm(qmul(self.rot[:, f], x))
        return self

    def save(self, path, fps=None, loop=False):
        m = self if fps in (None, self.fps) else self.cut(0, self.seconds, fps)
        c = Clip(m.n, m.fps)
        c.loop, c.root_motion = loop, bool(np.abs(m.root).max() > 1e-4)
        c.root, c.hip, c.rot, c.events = m.root, m.hip / self.rig.H, m.rot.copy(), sorted(self.events)
        if loop:
            c.hip[-1], c.rot[-1] = c.hip[0], c.rot[0]
        c.save(path + ".tmp")
        os.replace(path + ".tmp", path)
        return self
