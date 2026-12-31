"""Tools for the Versus moves: acting out a recorded take from a fighter's own stance, and putting fists, shins and feet where
they belong. Everything in fighter.py and motion.py comes along.

A "home" is a function home(seconds) that gives a fighter's stance, held that long.
"""

from fighter import *
from motion import DEG, FINGERS_OF, N, X, Y, Z, axis_angle, continuous, qinv, qmul, qnorm, qrot, slerp, wander, yaw_quat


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
