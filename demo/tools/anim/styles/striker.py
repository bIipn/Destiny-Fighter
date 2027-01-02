"""A kit for people who fight: whole moves of recorded boxers, set down in a fighter's own stance. Nothing is posed. Feet, hips, back,
head and both arms of a blow come from one man throwing that blow; only its way in, its aim and its way out are bent, so that it
leaves the fighter's stance and comes back into it.

A fighter is a Boxer (how he stands, and how high he aims) and one function for each of his moves, which says whose take it is and
when the fist lands in it: see everett.py, and "A fighter in an hour" in README.md."""

import copy

from motion import CARRIED, _between, axes_quat, from_to, mean_quat
from styles import beast
from styles.kit import *

HAND = {"jab": "L", "right": "R", "hook": "L", "overhand": "R", "upper": "R", "body_l": "L", "body_r": "R"}  # the fist that lands
TIMES = {  # seconds to the hit and to the end: the rules are built on them
    "jab": (0.133, 0.367), "right": (0.233, 0.600), "hook": (0.250, 0.700), "overhand": (0.350, 0.917), "upper": (0.183, 0.700),
    "body_l": (0.217, 0.617), "body_r": (0.250, 0.683), "low_kick": (0.250, 0.717), "body_kick": (0.317, 0.867), "high_kick": (0.383, 1.000),
}
AT = {"jab": 1.06, "right": 1.06, "hook": 0.94, "overhand": 1.02, "upper": 0.86, "body_l": 0.95, "body_r": 0.99}  # from his mark to the other man's when it lands (src/fight)
LEAD = 0.16  # how far in front of his mark a man has his head; so everybody's reach is the same to the rules, however he stands
NECK, HEAD = B["Neck"], B["Head"]
BODY = [i for i in range(N) if i not in FINGERS_OF["L"] + FINGERS_OF["R"]]
CROUCH = [B[b] for b in ("Pelvis", "Spine", "Spine1", "Spine2", "Neck", "L Clavicle", "R Clavicle")]


def man(who, name, a, b, mirror="", fps=60):
    """Seconds a to b of a recorded man on this body. mirror: "m" if left and right have to change sides."""
    return take("cmu/" + name, who, a, b, fps, mirror=bool(mirror))


def average(m):
    """One picture: what he does on average, his feet on the origin."""
    P, _ = m.world()
    mid = np.mean([P[:, LEG[s][3]] for s in "LR"], 0)
    a = m.pick([0])
    a.rot[0], a.hip[0] = mean_quat(m.rot), (m.hip - mid * [1, 0, 1]).mean(0)
    return a


def eyes(m):
    """Where his chin is, and the directions he sees things in: to his left, up and forward, whatever way his head nods."""
    _, Q = m.world()
    f = unit(m._face(Q, HEAD) * [1, 0, 1])
    return m.on_head((0, -0.02, 0.10)), np.stack([np.cross(Y, f), np.broadcast_to(Y, f.shape), f], 1)


def fist(m, side):
    """The middle of his knuckles."""
    P, _ = m.world()
    return P[:, [B[f"{side} Finger{i}"] for i in "1234"]].mean(1)


def lies(m, side, P=None, Q=None):
    """How an arm lies, in degrees: how far its elbow is out from hanging under the line between shoulder and wrist (0: below it, 90: out to the
    side at the height of that line, below 0: in front of his chest), and how far the hand is turned on the forearm (0: thumb on the side of the
    elbow's crease, as it hangs; palm down is +, palm up is -)."""
    (u, f, h), r, x = ARM[side][1:], m.rig, 1 if side == "L" else -1
    if P is None:
        P, Q = m.world()
    down, out = beneath(P[:, h] - P[:, u], x)
    e = P[:, f] - P[:, u]
    fore, D = unit(r.P[h] - r.P[f]), lambda b: qmul(Q[:, b], np.broadcast_to(qinv(r.Q[b]), (m.n, 4)))
    a = qmul(qinv(D(f)), D(h))
    return np.degrees(np.arctan2(np.sum(e * out, 1), np.sum(e * down, 1))), short(x * 2 * np.degrees(np.arctan2(a[:, :3] @ fore, a[:, 3])))


def beneath(line, x):
    """Square to this line: straight down, and out to the side of the arm x (1 his left, -1 his right)."""
    line = unit(line)
    down = unit(line * line[:, 1:2] - Y)
    return down, x * np.cross(line, down)


def short(d):
    return (d + 180) % 360 - 180


def put_fist(m, side, place, w=1.0, elbow=None, palm=None, swivel=None, turned=None):
    """Bring the knuckles to a place, the first two of them in line with the forearm. Which way the elbow points and the palm faces: as directions
    (elbow, palm), or as lies() has them (swivel, turned): between two of those an arm goes the way an arm can."""
    u, f, h = ARM[side][1:]
    r, x = m.rig, 1 if side == "L" else -1
    first = np.mean([r.P[B[f"{side} Finger{i}"]] for i in "12"], 0) - r.P[h]
    first = qrot(qinv(r.Q[h]), first)  # from the wrist to between those two knuckles, as the hand sees it
    w = np.broadcast_to(m.c(w), (m.n,))
    goal = fist(m, side) * (1 - w[:, None]) + np.broadcast_to(place, (m.n, 3)) * w[:, None]
    bend = from_to(np.broadcast_to(unit(first), (m.n, 3)), np.broadcast_to(X, (m.n, 3)))
    for i in range(4):
        P, Q = m.world()
        gone = fist(m, side) - P[:, h]
        if i:
            if swivel is not None:
                down, out = beneath(goal - gone - P[:, u], x)
                a = np.broadcast_to(swivel, (m.n,))[:, None] * DEG
                elbow = np.cos(a) * down + np.sin(a) * out
            m.reach(side, goal - gone, elbow=elbow)
        P, Q = m.world()
        ahead = unit(P[:, h] - P[:, f])
        if turned is not None:
            D = qmul(Q[:, f], np.broadcast_to(qinv(r.Q[f]), (m.n, 4)))
            on = axis_angle(np.broadcast_to(unit(r.P[h] - r.P[f]), (m.n, 3)), x * np.broadcast_to(turned, (m.n,)) * DEG)
            down = qrot(qmul(D, on), np.broadcast_to(qrot(r.Q[h], Y), (m.n, 3)))
        else:
            down = np.broadcast_to(m.c(palm), (m.n, 3)) if palm is not None else qrot(Q[:, h], np.broadcast_to(Y, (m.n, 3)))
        inside = qmul(qinv(Q[:, h])[:, None], Q[:, FINGERS_OF[side]])
        Q[:, h] = qmul(axes_quat(ahead, np.cross(ahead, down)), bend)
        Q[:, FINGERS_OF[side]] = qmul(Q[:, h][:, None], inside)
        m.set_world(Q)
    return m


def keep_up(me, m, side, place, much=12):
    """The hand that has nothing to do stays up at this place, its elbow and its palm as in his guard; the elbow does a little of what the take did."""
    (a, b), (now, _) = lies(me(), side), lies(m, side)
    return put_fist(m, side, place, swivel=a[0] + _between(0.5 * short(now - a[0]), -much, much), turned=b[0])


def hunched(m, bend, shrug):
    """A fighter's back, in one picture: his hips level, his back round from there to the neck, every part of it a little more than the one below,
    and his shoulders up and forward. bend: from hips to chest, shrug: the collarbones; degrees."""
    r, (_, Q) = m.rig, m.world()
    yaw = lambda b: np.arctan2(*m._face(Q, B[b])[0, [0, 2]])
    hips = yaw("Pelvis")
    chest = hips + np.clip(yaw("Spine2") - hips, -12 * DEG, 12 * DEG)
    over = 0.6 * chest  # he bends over between where he faces and where the other man is
    turned = lambda k: qmul(qmul(yaw_quat(over), axis_angle(X, k * bend * DEG)), yaw_quat(hips + k * (chest - hips) - over))
    was = qmul(Q[0, B["Spine2"]], qinv(r.Q[B["Spine2"]]))
    Q[0, CARRIED["Spine2"]] = qmul(qmul(turned(1.0), qinv(was)), Q[0, CARRIED["Spine2"]])
    for bone, k in (("Bip01", 0), ("Pelvis", 0), ("Spine", 0.26), ("Spine1", 0.62), ("Neck", 1.0), ("Head", 1.0)):
        Q[0, B[bone]] = qmul(turned(k), r.Q[B[bone]])
    for s, x in (("L", 1), ("R", -1)):
        c = B[f"{s} Clavicle"]
        Q[0, c] = qmul(qmul(turned(1.0), qmul(yaw_quat(-x * (6 + shrug) * DEG), axis_angle(Z, x * 0.6 * shrug * DEG))), r.Q[c])
    return m.set_world(Q)


class Boxer(Known):
    """How a man stands when he fights: the average of a piece of recorded guard, set right.

    guard: that piece: (take, from, to), and "m" if he has to be mirrored to have his left foot in front.
    hips: how high they are, in parts of his hips when he stands upright. weight: where they are between the rear foot (0) and the front one (1).
    long, wide: from ball to ball, in parts of his height. toes, heels: which way the two feet point, and how far their heels are up (front, rear; degrees).
    lean: how far he leans forward, from his hips to his neck. hunch: how round his back is, from hips to chest, and how far his shoulders are
    up and forward; he keeps that back in every move. turned: how far his chest turns away from the other man, to his right. chin: how far down his face looks.
    lead, rear: where his fists are, seen from his chin: metres to his left, up, forward. elbows: how far they come in.
    fingers: what his hands do while he waits. aim: how high he hits, in metres: the mouth of a man of his own size in his stance.
    ahead: how far in front of his mark he has his head, if he fights from further away than the others. cover: where his front fist comes
    back to while the other hand hits, if he carries it low or far out (as lead). snap: how many degrees his chin goes up in
    the first 60 thousandths of a second when a straight one lands on it (0: what the simulation gives)."""

    def __init__(self, who, guard, hips, weight, long, wide, toes, heels, lean, turned, chin, lead, rear, aim, hunch=(24, 4), elbows=0.3, tilt=None, fingers=("fist", "fist"), ahead=LEAD, cover=None, snap=0):
        r = rig(who)
        tall = r.P[HEAD, 1] * 1.13
        raw = average(man(who, *guard).face(0, "Head"))
        m = hunched(raw.copy(), *hunch)
        self.back = qmul(qinv(raw.rot[0]), m.rot[0])[CROUCH]  # what has to be added to a recorded back to make it his
        f = m.feet()
        for s, x, toe, heel in (("L", 0.5, toes[0], heels[0]), ("R", -0.5, toes[1], heels[1])):
            f[s] = Foot(1, x * wide * tall, x * long * tall, toe * DEG, heel, 0, 0, unit(f[s].knee + [0.6 * np.sin(toe * DEG), 0, 0.6 * np.cos(toe * DEG)]))
        for _ in range(4):  # lean, turn and the place of the hips hang together
            P, Q = m.world()
            back = P[0, NECK] - (P[0, B["L Thigh"]] + P[0, B["R Thigh"]]) / 2
            nod, aside = lean - np.arctan2(back[2], back[1]) / DEG, np.arctan2(back[0], back[1]) / DEG
            turn = -turned - np.arctan2(*m._face(Q, B["Spine2"])[0, [0, 2]]) / DEG
            m.bend("Bip01", nod=nod, turn=0.7 * turn, tilt=0.6 * aside).torso(turn=0.3 * turn, tilt=0.4 * aside)
            m.hip[0] += [0, hips * r.P[B["Pelvis"], 1], (weight - 0.5) * long * tall] - m.pos("Pelvis")[0]
        m.set_feet(f).look(yaw=0, pitch=chin, tilt=tilt).natural()
        m.move(z=ahead - m.on_head((0, 0.09, 0.02))[0, 2])
        jaw, see = eyes(m)
        for s, spot in (("L", lead), ("R", rear)):
            put_fist(m, s, jaw + np.asarray(spot) @ see[0], elbow=unit(points(m, s) + elbows * np.array([0, -1.0, 0.0])))
        m.natural()
        self.cover, self.snap = cover, snap
        self.stands(who, m.hands(*fingers), aim, fingers)

    @classmethod
    def standing(cls, who, pose, aim, guard, hunch=(20, 3), fingers=("fist", "fist"), cover=None):
        """A man whose stance was made long ago (pose: one picture of it): Boone and Truck. guard, hunch: as above, but they only say what
        makes a recorded back his. His arms stay where they are, but his hands are in line with them, as in every blow here (at_home
        gives him back the wrists of his stance at both ends of a move)."""
        me, raw, m = cls.__new__(cls), average(man(who, *guard).face(0, "Head")), pose.copy()
        me.back, me.cover, me.own = qmul(qinv(raw.rot[0]), hunched(raw.copy(), *hunch).rot[0])[CROUCH], cover, pose
        for s in "LR":
            for _ in range(4):
                put_fist(m, s, fist(m, s) + pose.pos(f"{s} Hand") - m.pos(f"{s} Hand"))
        return me.stands(who, m, aim, fingers)

    def at_home(self, m, begin=0.08, end=0.12):
        """For a man who has a stance of his own (standing): his wrists as they are there at the beginning and at the end of a move."""
        return m.mix(self.own, 1 - ease(m.t / begin) + ease((m.t - m.seconds + end) / end), bones=[B["L Hand"], B["R Hand"]])

    def stands(self, who, pose, aim, fingers=("fist", "fist")):
        """Take this picture for his stance."""
        self.pose, self.aim, self.fingers = pose, aim, fingers
        jaw, see = eyes(pose)
        self.spot = {s: see[0] @ (fist(pose, s) - jaw)[0] for s in "LR"}  # his fists, seen from his chin
        super().__init__(who, self, fingers)
        face = pose.facing("Head")[0]
        self.face = (0, np.arcsin(-face[1]) / DEG, 0)
        return self

    def __call__(self, seconds=0.0, fps=60):
        m = self.pose.pick([0] * (int(round(seconds * fps)) + 1))
        m.fps = fps
        return m

    def man(self, name, a, b, mirror="", fps=60):
        """Seconds a to b of a recorded man on his body, with his own back. Feet, arms and face stay as they were recorded."""
        m = man(self.who, name, a, b, mirror, fps)
        feet, (_, was) = m.feet(), m.world()
        m.rot[:, CROUCH] = qmul(m.rot[:, CROUCH], self.back)
        _, Q = m.world()
        for bone in ("Head", "L UpperArm", "R UpperArm"):
            Q[:, CARRIED[bone]] = was[:, CARRIED[bone]]
        return m.set_world(Q).set_feet(feet)

    def target(self, clip):
        """Where his knuckles should be when this blow lands on a man of his own size: as the game will aim them."""
        s, body = HAND[clip], clip.startswith("body")
        x = 0.0 if clip in ("jab", "right", "upper") else 0.06 if s == "L" else -0.06
        return np.array([x, 0.76 * self.aim if body else self.aim, AT[clip] - (0.06 if body else LEAD + 0.13)])


# ---------------------------------------------------------------- from the stance into the take, and back
PALM = {"jab": (0, -1, 0), "right": (0, -1, 0), "hook": (0, -0.8, -0.6), "overhand": (0.5, -1, 0), "upper": (0, 0.3, -1), "body_l": (0, -0.3, -1), "body_r": (0, -1, 0)}  # where the palm faces when it lands: outside, up, forward
WAY = {"hook": (0.26, 0.0, -0.04), "overhand": (0.34, 0.40, 0), "upper": (0.05, -0.62, -0.10), "body_l": (0.40, -0.10, -0.10), "body_r": (0.40, -0.10, -0.10)}  # a round blow does not go straight: what pulls its way aside, half of it at the middle; the same directions
ELBOW = {"hook": (1, -0.12, -0.3), "overhand": (1, 0.25, -0.2), "upper": (0.30, -1, -0.4), "body_l": (0.8, -0.6, -0.4), "body_r": (0.8, -0.6, -0.4)}  # and where its elbow points


def melt(m, pose, home, w):
    """Add what is different between a picture of the take and his stance to this move, as strongly as w says."""
    d = qmul(qinv(pose.rot), home.rot)[0]
    one = np.broadcast_to([0, 0, 0, 1.0], (m.n * N, 4))
    m.rot = qmul(m.rot, slerp(one, np.broadcast_to(d, (m.n, N, 4)).reshape(-1, 4), np.repeat(w, N)).reshape(m.n, N, 4))
    m.hip = m.hip + (home.hip[0] - pose.hip[0]) * w[:, None]
    return m


def settled(me, m, w_in, w_out):
    """The feet of a take on the spots of his stance. They do there what they did in the take: heels come up, a foot turns on its ball."""
    feet = m.feet()
    for side, f in feet.items():
        own = me.feet[side]
        for part in ("yaw", "pitch", "roll"):
            v = getattr(f, part)
            setattr(f, part, getattr(own, part)[0] + v - v[0] - (v[-1] - v[0]) * w_out)
        w = np.minimum(w_in + w_out, 1)[:, None]
        f.knee, f.pitch = unit(f.knee * (1 - w) + own.knee * w), np.maximum(f.pitch, 0)
        f.x, f.z, f.lift = own.x[0] + 0 * f.x, own.z[0] + 0 * f.z, 0 * f.lift
    return feet


def seen(v, see):
    """Directions as he sees them: to his left, up, forward. as_told() turns them back."""
    return np.einsum("nj,nij->ni", v, see)


def as_told(v, see):
    return np.einsum("ni,nij->nj", np.broadcast_to(v, (len(see), 3)), see)


def points(m, side):
    """Which way an elbow points."""
    P, Q = m.world()
    return m._points(P, Q, ARM[side][1], ARM[side][3])


def heads_for(v):
    return np.degrees(np.arctan2(v[0], v[2]))


def shoulder(m, side, up, ahead, w):
    """Bring one shoulder up and forward, degrees: in front of the chin, where it belongs when the arm goes out."""
    _, Q = m.world()
    x, b = 1 if side == "L" else -1, CARRIED[f"{side} Clavicle"]
    chest = unit(m._face(Q, B["Spine2"]) * [1, 0, 1])
    q = qmul(rot_about(chest, up * x * DEG * w), yaw_quat(-ahead * x * DEG * w))
    Q[:, b] = qmul(q[:, None], Q[:, b])
    return m.set_world(Q)


def collarbones(m, share=1 / 3, hold=0.0):
    """An arm that goes above the height of his shoulder takes its collarbone with it: a third of what it rises. hold: how much the hand stays
    where it is (1), or goes up with the shoulder (0)."""
    r = m.rig
    for s, x in (("L", 1), ("R", -1)):
        (c, u, f, h), carried = ARM[s], CARRIED[f"{s} Clavicle"]
        P, Q = m.world()
        chest = qmul(Q[:, B["Spine2"]], np.broadcast_to(qinv(r.Q[B["Spine2"]]), (m.n, 4)))
        up = lambda v, way: np.arcsin(np.clip(np.sum(unit(v) * way, -1), -1, 1)) / DEG
        over = up(P[:, f] - P[:, u], qrot(chest, np.broadcast_to(Y, (m.n, 3))))
        has = up(P[:, u] - P[:, c], qrot(chest, np.broadcast_to(Y, (m.n, 3)))) - up(r.P[u] - r.P[c], Y)
        lift = np.maximum(share * np.clip(over, 0, 90) - np.maximum(has, 0), 0)
        if lift.max() < 0.5:
            continue
        turn, arm, at = rot_about(qrot(chest, np.broadcast_to(Z, (m.n, 3))), x * lift * DEG), Q[:, carried].copy(), P[:, h].copy()
        Q[:, carried] = arm
        Q[:, c] = qmul(turn, Q[:, c])
        m.set_world(Q)
        if hold:
            m.reach(s, at, w=hold)
    return m


def rot_about(axis, angle):
    return np.concatenate([axis * np.sin(angle / 2)[:, None], np.cos(angle / 2)[:, None]], -1)


def thrown(me, clip, name, at, mirror, before, after, fast, brake, aim, turn, sit, stride):
    """The take, with its blow at the right moment, and the man where he has to be for it: his fist in front of the other man, his hips
    between his feet as far forward as they were in the take. It knows nothing of the stance yet."""
    (hit, e), s, still = TIMES[clip], HAND[clip], me()
    m, goal = me.man(name, at - before, at + after, mirror), me.target(clip) + aim
    i, start = m.frame(before), still.on_head((0, 0.09, 0.02))[0]
    m.turn(heads_for(goal - start) - heads_for(fist(m, s)[i] - m.on_head((0, 0.09, 0.02))[:6].mean(0)) + turn)
    P, _ = m.world()
    hips, front, rear = P[i, B["Pelvis"]], P[i, LEG["L"][3], 2], P[i, LEG["R"][3], 2]
    between = np.clip((hips[2] - rear) / max(front - rear, 0.3), 0.36, 0.62)
    (fx, fz), rz = (me.feet["L"].x[0], me.feet["L"].z[0] + stride), me.feet["R"].z[0]
    m.move(
        float(np.clip(goal[0] - fist(m, s)[i, 0] + hips[0], me.feet["R"].x[0], fx)) - hips[0],
        still.pos("Pelvis")[0, 1] - sit * m.rig.P[B["Pelvis"], 1] - hips[1],
        rz + between * (fz - rz) - hips[2],
    )
    tick = 1 / 60
    k = min(fast, hit - tick - 0.025)
    return m.warp([(0, 0), (hit - tick - k, before - brake - k), (hit - tick, before - brake), (hit, before), (hit + 0.05, before + 0.05), (e, before + after)]), goal


def through(t, hit, n):
    """The turn of a hook, 0 to 1: a little back, then round, fastest when it lands, a little past it, and home."""
    k = np.array([(0, 0, 0), (0.42 * hit, -0.35, 0), (hit, 0.70, 2.9 / hit), (hit + 0.09 * n + 0.02, 1, 0), (hit + 0.85 * n, 0, 0), (hit + n, 0, 0)])  # time, value, speed
    a = np.clip(np.searchsorted(k[:, 0], t, "right") - 1, 0, len(k) - 2)
    (t0, a0, v0), (t1, a1, v1) = k[a].T, k[a + 1].T
    d, u = t1 - t0, np.clip((t - t0) / (t1 - t0), 0, 1)
    return a0 + (a1 - a0) * u * u * (3 - 2 * u) + d * u * (1 - u) * (v0 * (1 - u) - v1 * u)


# A punch comes out of the hips. Which way he faces when it lands, hips and chest, in degrees to his left; he stands with both of them 25 to 40 to his
# right. A right brings his right side through until the hips are square to the other man and the shoulder is past them; a left hook ends with his
# left side in front. A man who has them elsewhere in the take is turned on until he is there; who is further round stays so.
FACES = {"jab": (-54, -62), "right": (18, 40), "hook": (-64, -78), "overhand": (20, 42), "upper": (10, 32), "body_l": (-66, -80), "body_r": (14, 38)}
# The foot on the side of that fist goes with them, or the hips could not get round: so many degrees its heel is up, and it has turned in on its ball.
DRIVE = {"right": (42, 46), "overhand": (40, 48), "upper": (42, 38), "body_r": (40, 42), "hook": (26, 42), "body_l": (24, 40)}
# And the front foot, which steps in under him, lands turned out by so much, or the hips could not get round over it.
OUTWARD = {"right": 14, "overhand": 16, "upper": 12, "body_r": 16}
# Before that he loads: for the first third of the way hips and chest go back, away from the blow, at least so many degrees.
COIL = {"right": (7, 13), "overhand": (8, 14), "upper": (8, 14), "body_r": (8, 14), "hook": (18, 24), "body_l": (14, 20)}


def driven(m, i, faces, sign, hips, chest):
    """Turns his hips and his chest on until they face that way in frame i. sign: 1 to his left. hips, chest: how much of it is there in every frame.
    He turns half about the plumb line and half about his own back: a man who leans forward and turns on the spot would end up hanging to the side."""
    over = lambda: (m.pos("Neck") - m.pos("Pelvis"))[i]
    leaned = over()
    for _ in range(3):
        _, Q = m.world()
        now = [np.arctan2(*m._face(Q, B[b])[i, [0, 2]]) / DEG for b in ("Pelvis", "Spine2")]
        a, b = (sign * max(sign * (to - was), 0) for to, was in zip(faces, now))
        m.bend("Bip01", turn=a * hips).torso(turn=b * chest - a * hips)
    off = 0.5 * (leaned - over()) / max(leaned[1], 0.1) / DEG
    return m.bend("Bip01", nod=float(off[2]) * hips, tilt=-float(off[0]) * hips)


def drive(t, hit, n, start, late):
    """How far that turn is, 1 when the blow lands. It begins at start, in parts of the way to the hit, and is at its end so many seconds after the hit
    (below 0: before it). Then it comes back."""
    top = hit + late
    w = np.where(t <= top, ease((t / top - start) / (1 - start)), 1 - ease((t - top - 0.06 * n) / (0.74 * n)))
    return w / float(ease(np.array((min(hit, top) / top - start) / (1 - start))))


def blow(me, clip, name, at, mirror="", before=0.28, after=0.40, fast=0.10, brake=0.045, aim=(0, 0, 0), turn=0, sit=0.015, stride=0.05, step=None, pivot=(0, 0), twist=(0, 0), early=0.0, swing=False, outside=0.20, dip=1.0,
         leave=0.8, home=0.3, guard=0.85, straight=None, quick=None, flare=(15, 55), stray=0.2, way=None, elbow=None, bent=None, raised=(6, 10), look=0.6, leans=(-16, 6), faces=None):
    """A punch. name, at: the take, and the second in it when the fist is out. before, after: how many seconds of it are used. fast: this last part
    before the hit runs as it was recorded; only what comes before is shortened. brake: this much is left out just before it: he hit nothing but
    air and braked his fist there, and here it has to arrive with all its speed.
    The body does what the man in the take did. His fist goes a shorter way than that man's: out of the guard, to the other man, and back.
    aim: metres away from where the game will aim (to his left, up, forward). turn: degrees to his left for the whole of him. sit: how much lower
    his hips are at the hit, in parts of their height. stride: how far the front foot steps toward the other man, and back after the hit; step:
    how high it goes. pivot: degrees more for the foot on the side of that fist at the hit: its heel up, and turned in on its ball.
    twist: degrees more that his hips and his chest turn into the blow. early: how many seconds the hips are ahead with that.
    swing: a hook. He winds up a little, comes round, and is fastest when it lands (twist says how far); his chest carries the bent arm with it;
    outside: how far his shoulder is beside the fist then. dip: how much is kept of the man's bobbing up and down before it lands.
    leave: how much of the way to the hit he still carries his stance with him. home: how much of the way back is over when it draws him in again.
    guard: how much the other hand does of what it did in the take (0: it stays at its place by the chin).
    quick: when the fist leaves (in parts of the way to the hit), and how steeply it gets faster. straight: on a line; flare: then the elbow stays
    under the fist, so many degrees to the outside while the arm is bent, and when it is straight; stray: how much is kept of what the man in the
    take did beside that line. Not straight: way, elbow: as in WAY and ELBOW. bent: degrees between upper arm and forearm at the hit, if not as recorded.
    faces: which way his hips and his chest face when it lands, if not as in FACES.
    raised: how far the shoulder of that fist comes up and forward. leans: how many degrees his back may come up, or go further down, to make the
    distance."""
    hit, e = TIMES[clip]
    s, still = HAND[clip], me()
    step = step or 0.02 + 0.08 * stride * swing
    o, x = "LR"["RL".index(s)], 1 if s == "L" else -1
    straight = clip in ("jab", "right", "body_r") if straight is None else straight
    quick = quick or {"jab": (0.05, 2.4), "upper": (0.10, 2.0)}.get(clip, (0.25, 2.7))
    m, goal = thrown(me, clip, name, at, mirror, before, after, fast, brake, aim, turn, sit, stride)
    i, t, n = m.frame(hit), m.t, e - hit
    w_in, w_out = 1 - ease(t / (leave * hit)), ease((t - hit - home * n) / ((0.97 - home) * n))
    on = np.where(t < hit, 1 - ease((hit - t) / hit), 1 - ease((t - hit) / (0.9 * n)))
    jaw, see = eyes(m)
    real = {h: seen(fist(m, h) - jaw, see) for h in "LR"}  # what his two hands did, seen from his own chin
    feet = settled(me, m, w_in, w_out)
    melt(melt(m, m.pick([0]), still, w_in), m.pick([m.n - 1]), still, w_out)
    go, back = (t / hit - 0.08) / 0.80, (t - hit - 0.35 * n) / (0.45 * n)  # the front foot is in the air: on the way in, and on the way back
    feet["L"].lift = step * np.sin(np.pi * np.clip(go, 0, 1)) + (0.01 + 0.1 * stride) * np.sin(np.pi * np.clip(back, 0, 1)) ** 2
    feet["L"].z = feet["L"].z + stride * ease(go) * (1 - ease(back))
    for side, f in feet.items():  # what the take does with them, but less of it: one turn on the ball, one way back, and no swivelling in between
        own = me.feet[side]
        f.yaw = own.yaw[0] + _between(0.4 * (f.yaw - own.yaw[0]) / DEG, -14, 14) * DEG
        f.pitch, f.roll = own.pitch[0] + 0.5 * (f.pitch - own.pitch[0]), own.roll[0] + 0.5 * (f.roll - own.roll[0])
    m.hip[:, 1] = still.hip[0, 1] + _between(m.hip[:, 1] - still.hip[0, 1], -1, 0.02)  # nor does he bob up out of his stance
    feet["L"].yaw = feet["L"].yaw + OUTWARD.get(clip, 0) * DEG * ease(go) * (1 - ease(back))
    come = through(t, hit, n) if swing else on
    begin = 0.05 if clip == "jab" else 0.22
    w_hips, w_chest = drive(t, hit, n, begin, -0.01), drive(t, hit, n, begin + 0.12, 0.025)  # first the hips, then the chest, which still moves when it lands
    ball = feet[s]
    up, inward = DRIVE.get(clip, (0, 0))
    up, inward = max(pivot[0], up - ball.pitch[i]), max(pivot[1], inward + x * (ball.yaw[i] - ball.yaw[0]) / DEG)
    ball.pitch, ball.yaw = ball.pitch + up * np.clip(w_hips, 0, 1), ball.yaw - x * inward * DEG * np.clip(w_hips, 0, 1)
    ball.yaw = me.feet[s].yaw[0] + _between((ball.yaw - me.feet[s].yaw[0]) / DEG, -72, 72) * DEG
    ball.knee = qrot(yaw_quat(-x * inward * DEG * np.clip(w_hips, 0, 1)), ball.knee)
    level = np.interp(t, [0, hit], m.hip[[0, i], 1])
    m.hip[:i, 1] = (level + dip * (m.hip[:, 1] - level))[:i]
    hips = twist[0] * np.interp(t + early * (1 - ease((t - hit) / (0.5 * n))), t, come)
    m.bend("Bip01", turn=-x * hips).torso(turn=-x * (twist[1] * come - hips))
    load = np.sin(np.pi * np.clip(t / (0.62 * hit), 0, 1)) ** 2
    _, Q = m.world()
    gone = [x * np.unwrap(np.arctan2(*m._face(Q, B[k])[: i + 1, [0, 2]].T)) / DEG for k in ("Pelvis", "Spine2")]
    a, b = (max(want - (g.max() - g[0]), 0) for want, g in zip(COIL.get(clip, (0, 0)), gone))  # what he does of it already
    m.bend("Bip01", turn=x * a * load).torso(turn=x * (b - a) * load)
    driven(m, i, faces or FACES[clip], -x, w_hips, w_chest)
    shoulder(m, s, *raised, on)
    m.set_feet(feet)
    if swing:  # his shoulder has to be outside of the fist, or the arm cannot come round: he brings his hips and his back there
        for _ in range(3):
            out = goal[0] + x * outside - m.pos(f"{s} UpperArm")[i, 0]
            one = m.copy().bend("Bip01", tilt=on).pos(f"{s} UpperArm")[i, 0] - m.pos(f"{s} UpperArm")[i, 0]
            m.move(x=float(np.clip(0.5 * out, -0.05, 0.05)) * on).bend("Bip01", tilt=float(np.clip(0.5 * out / one, -5, 5)) * on).set_feet(feet)
    # the distance: first he leans less or more, from the hips; only then the whole body makes what is missing, so that the arm is as long at the hit as it should be
    P, _ = m.world()
    (a, b), hand = np.linalg.norm(m.rig.off[list(ARM[s][2:])], axis=1), np.linalg.norm(fist(m, s)[i] - P[i, ARM[s][3]])
    long = np.linalg.norm(P[i, ARM[s][3]] - P[i, ARM[s][1]])
    long = 0.99 * (a + b) if straight else np.sqrt(a * a + b * b - 2 * a * b * np.cos(bent * DEG)) if bent else min(long, 0.985 * (a + b))
    full = np.sqrt(long**2 + hand**2 + 2 * long * hand * (1 if straight else (a * a - b * b - long**2) / (-2 * b * long)))  # from the shoulder to the knuckles, the hand in line with the forearm

    def missing():
        gap = goal - m.pos(f"{s} UpperArm")[i]
        return gap[2] - np.sqrt(max(full**2 - gap[0] ** 2 - gap[1] ** 2, 0))

    left = leans
    for _ in range(4):
        more = float(np.clip(missing() / (0.011 * me.k), left[0], left[1]))
        left = (left[0] - more, left[1] - more)
        m.bend("Bip01", nod=more * on)
        driven(m, i, faces or FACES[clip], -x, w_hips, w_chest).set_feet(feet)
    m.move(z=float(np.clip(missing(), -0.10, 0.16)) * on).set_feet(feet)
    m.look(yaw=0, pitch=me.face[1], w=look * (1 - w_in) * (1 - w_out))
    # the fist
    jaw, see = eyes(m)
    r, spot, there = real[s], me.spot[s], see[i] @ (goal - jaw[i])
    run = np.where(t <= hit, np.clip((t / hit - quick[0]) / (1 - quick[0]), 0, 1) ** quick[1], 1 - ease((t - hit - 0.10 * n) / (0.62 * n)))[:, None]
    line = spot + run * (there - spot)
    if straight:
        went = np.where(t <= hit, ease((t - 0) / hit), 1 - ease((t - hit) / n))[:, None]
        beside = r - np.where((t <= hit)[:, None], r[0] + went * (r[i] - r[0]), r[-1] + went * (r[i] - r[-1]))
        line = line + stray * beside * [1, 1, 0] * np.sin(np.pi * np.clip(run, 0, 1))
        a = np.linalg.norm(jaw + as_told(line, see) - m.pos(f"{s} UpperArm"), axis=1) / full
        a = ease((a - 0.72) / 0.27)
        a = np.convolve(np.pad(a, 3, "edge"), np.array([1, 2, 3, 4, 3, 2, 1]) / 16, "valid")  # the last of the way is so fast that the elbow would turn out from one picture to the next
        a = (flare[0] + (flare[1] - flare[0]) * a) * DEG
        pole = np.stack([x * np.sin(a), -np.cos(a), 0 * a - 0.15], -1)
    else:
        aside = np.array(way or WAY[clip]) * [x, 1, 1]
        line = line + aside * 2 * run * (1 - run) * np.where(t <= hit, 1, -0.25)[:, None]  # and back the short way, past his own chest
        pole = np.broadcast_to(np.array(elbow or ELBOW[clip]) * [x, 1, 1], (m.n, 3))
    place = jaw + as_told(line, see)
    if swing:  # the elbow comes up first, the fist stays by his chin; then out of the guard into the bent arm that lands, and his chest carries it round
        _, Q = m.world()
        chest, sh = Q[:, B["Spine2"]], m.pos(f"{s} UpperArm")
        with_him = lambda v: qrot(chest, np.broadcast_to(qrot(qinv(chest[i]), v), (m.n, 3)))
        g = np.where(t <= hit, ease((t / hit - 0.30) / 0.64), 1 - ease((t - hit - 0.10 * n) / (0.60 * n)))[:, None]
        place, pole = (jaw + as_told(np.broadcast_to(spot, line.shape), see)) * (1 - g) + (sh + with_him(goal - sh[i])) * g, with_him(unit(pole[i]))
    w, run = np.where(t <= hit, ease(t / (0.55 * hit)), 1 - ease((t - hit - 0.25 * n) / (0.5 * n))), run[:, 0]
    lands = put_fist(m.pick([i]), s, place[[i]], elbow=unit(pole)[[i]], palm=unit(np.array(PALM[clip]) * [x, 1, 1]))  # how the arm lies when it lands
    (up, over), (a0, b0) = lies(lands, s), (v[[0, -1]] for v in lies(m, s))
    up, over = np.degrees(a) if straight else up[0], np.clip(over[0], -88, 88)  # a hand turns so far on its forearm, and no further
    a0, b0 = (np.where(t <= hit, *v) for v in (a0, b0))
    put_fist(m, s, place, swivel=a0 + short(up - a0) * w, turned=b0 + (over - b0) * run)
    # the other hand keeps the chin: it moves as it did in the take, but it never goes far, and it does not sink
    d = (real[o] - real[o][0]) * (guard * (1 - w_in) * (1 - w_out))[:, None]
    d = d / np.sqrt(1 + np.sum(d * d, 1) / 0.12**2)[:, None]
    d[:, 1] = np.maximum(d[:, 1], -0.03)
    keep_up(me, m, o, jaw + as_told(covering(me, o, on) + d, see))
    m.hands(*[[(0, me.fingers[j]), (0.6 * hit, "fist"), (hit + 0.5 * n, "fist"), (e, me.fingers[j])] for j in (0, 1)])
    return m.event(hit, "hit")


def covering(me, side, w):
    """Where this fist stays while the other one hits: at its place, or back at his chin if he carries it further out (cover; for both hands: {"L": .., "R": ..})."""
    there = me.cover.get(side) if isinstance(me.cover, dict) else me.cover if side == "L" else None
    return me.spot[side] + (np.outer(w, np.array(there) - me.spot[side]) if there else 0)


# ---------------------------------------------------------------- kicks
# No free recording shows a round kick as fighters throw it, so this one is built. It is a chain: the front foot steps out and turns, the pelvis turns
# over it and tips, the knee comes round from his side, the shin comes last. Each link has its own beat, 0 to 1 the way in, 1 the hit, 1 to 2 the way back.
# goal: where the shin lands (to his left, how high on a man of 1.73 m, how far ahead of his mark). foot, hips, chest: where they face then, degrees to
# his left. tip: how much higher the kicking hip is. lean: his back, away from the other man. tall: how straight the leg is he stands on.
# leg: beat, which way the thigh points (degrees to his left, degrees up), how far the knee is bent, and how steeply the shin comes up. At the hit
# (1) the thigh points where the shin meets the goal; after it the first number counts from there.
KICK = {
    "low_kick": dict(goal=(-0.12, 0.60, 1.01), stride=(0.06, 0.16), foot=60, hips=40, chest=14, tip=9, lean=12, tall=0.95, fist=(-0.34, -0.40, -0.10),
                     leg=[(0.56, -74, -62, 60, 16), (0.78, -48, -48, 78, 8), (0.90, -24, -35, 62, -6), (1, 0, 0, 30, -18), (1.12, 24, -6, 34, -24), (1.38, 6, -30, 74, 5), (1.62, -34, -52, 74, 20)]),
    "body_kick": dict(goal=(-0.10, 1.04, 1.17), stride=(0.07, 0.20), foot=82, hips=64, chest=28, tip=30, lean=30, tall=0.975, fist=(-0.36, -0.44, -0.18),
                      leg=[(0.56, -78, -50, 78, 42), (0.76, -52, -20, 96, 36), (0.90, -20, -4, 66, 24), (1, 0, 0, 24, 18), (1.12, 28, 0, 22, 14), (1.38, 10, -16, 86, 30), (1.62, -30, -46, 92, 30)]),
    "high_kick": dict(goal=(-0.07, None, 0.98), stride=(0.08, 0.17), foot=94, hips=78, chest=40, tip=46, lean=44, tall=0.985, fist=(-0.36, -0.42, -0.20),
                      leg=[(0.54, -72, -44, 88, 46), (0.76, -44, 6, 112, 42), (0.90, -16, 20, 72, 28), (1, 0, 0, 20, 20), (1.12, 30, -4, 20, 10), (1.38, 12, -10, 94, 30), (1.62, -28, -42, 100, 30)]),
}
KICK_TIMES = {"low_kick": (0.250, 0.717), "body_kick": (0.317, 0.867), "high_kick": (0.383, 1.000)}
OFF, DOWN, BACK = 0.36, 1.76, (1.76, 1.97)  # the beats when the kicking foot leaves the ground and is back on it, and when the front foot steps back


def compass(to_left, up):
    """The direction so many degrees to his left and so many up, and its two tangents: to his left and up."""
    a, b = np.broadcast_arrays(np.asarray(to_left, float) * DEG, np.asarray(up, float) * DEG)
    return [np.stack(v, -1) for v in ((np.sin(a) * np.cos(b), np.sin(b), np.cos(a) * np.cos(b)), (np.cos(a), 0 * a, -np.sin(a)), (-np.sin(a) * np.sin(b), np.cos(b), -np.cos(a) * np.sin(b)))]


def leg_of(m, side="R"):
    """How a leg is held: where the thigh points, where its shin would fly if the knee opened, and how far the knee is bent (radians)."""
    a, b, c = (m.pos(f"{side} {p}") for p in ("Thigh", "Calf", "Foot"))
    thigh, shin = unit(b - a), unit(c - b)
    k = np.sum(thigh * shin, 1)
    return thigh, unit(k[:, None] * thigh - shin), np.arccos(np.clip(k, -1, 1))


def held(m, thigh, whip, bent, point, w, side="R"):
    """Hold a leg like that, the foot stretched by so many degrees. w: how much of it, for the foot."""
    whip = unit(whip - thigh * np.sum(whip * thigh, 1)[:, None])
    hinge, shin = np.cross(thigh, whip), thigh * np.cos(bent)[:, None] - whip * np.sin(bent)[:, None]
    th, ca, fo, to = (B[f"{side} {b}"] for b in ("Thigh", "Calf", "Foot", "Toe0"))
    _, Q = m.world()
    r = m.rig
    own = qmul(qinv(Q[:, ca]), Q[:, fo])
    Q[:, th], Q[:, ca] = axes_quat(thigh, hinge), axes_quat(shin, hinge)
    free = qmul(axis_angle(Z, -np.broadcast_to(point, (m.n,)) * DEG), np.broadcast_to(qmul(qinv(r.Q[ca]), r.Q[fo]), (m.n, 4)))
    Q[:, fo] = qmul(Q[:, ca], slerp(own, free, w))
    Q[:, to] = qmul(Q[:, fo], np.broadcast_to(r.rest[to], (m.n, 4)))
    return m.set_world(Q)


def kick(me, clip, look=0.9, **own):
    """A round kick with the rear leg (see KICK for everything a man can do his own way)."""
    o = {**KICK[clip], **own}
    (hit, e), still = KICK_TIMES[clip], me()
    m = me(e)
    i = m.frame(hit)
    beat = lambda keys: m.c([(hit * u if u <= 1 else hit + (e - hit) * (u - 1), v) for u, v in keys])
    x, y, z = o["goal"]
    goal = np.array([x, me.aim - 0.03 if y is None else y * m_tall(me) / 1.73, z])
    out, there = np.array([o["stride"][0], 0, o["stride"][1]]), beat([(0, 0), (0.04, 0), (0.40, 1), (BACK[0], 1), (BACK[1], 0), (2, 0)])
    # the front foot: out, turned a little already when it lands, then on its ball
    L, yaw = me.feet["L"].pick([0] * m.n), me.feet["L"].yaw[0] / DEG
    L.x, L.z = L.x + out[0] * there, L.z + out[2] * there
    L.yaw = beat([(0, yaw), (0.04, yaw), (0.40, 30), (0.90, 0.92 * o["foot"]), (1, o["foot"]), (1.14, o["foot"] + 7), (1.34, 0.80 * o["foot"]), (BACK[0], 22), (BACK[1], yaw), (2, yaw)]) * DEG
    L.pitch = L.pitch + beat([(0, 0), (0.42, 0), (0.72, 14), (1, 17), (1.25, 14), (1.5, 0), (2, 0)])
    L.lift = 0.03 * np.sin(np.pi * beat([(0, 0), (0.04, 0), (0.40, 1), (2, 1)])) + 0.022 * np.sin(np.pi * beat([(0, 0), (BACK[0], 0), (BACK[1], 1), (2, 1)]))
    L.knee = unit(me.feet["L"].knee[0] * (1 - there[:, None]) + compass(L.yaw / DEG - 8, 0)[0] * there[:, None])
    # the rear foot: turns on its ball and leaves, and comes back to its place
    R, yaw_r = me.feet["R"].pick([0] * m.n), me.feet["R"].yaw[0] / DEG
    turn = beat([(0, 0), (OFF, 1), (1.5, 1), (DOWN, 0.5), (1.94, 0), (2, 0)])
    R.yaw = (yaw_r + 42 * turn) * DEG
    R.pitch = R.pitch + 30 * turn
    R.knee = unit(R.knee * (1 - turn[:, None]) + compass(yaw_r + 42, 0)[0] * turn[:, None])
    # pelvis and back
    faces = lambda b: (lambda f: np.arctan2(f[0], f[2]) / DEG)(still.facing(b)[0])
    p, c = faces("Pelvis"), faces("Spine2")
    hips = beat([(0, p), (OFF, p + 0.20 * (o["hips"] - p)), (0.74, p + 0.66 * (o["hips"] - p)), (1, o["hips"]), (1.13, o["hips"] + 15), (1.36, p + 0.70 * (o["hips"] - p)), (1.66, p + 0.10 * (o["hips"] - p)), (1.92, p), (2, p)])
    chest = beat([(0, c), (0.28, c + 3), (0.74, c + 0.52 * (o["chest"] - c)), (1, o["chest"]), (1.15, o["chest"] + 8), (1.42, c + 0.62 * (o["chest"] - c)), (1.76, c + 2), (2, c)])
    tip = o["tip"] * beat([(0, 0), (0.34, 0), (0.76, 0.68), (1, 1), (1.14, 1.02), (1.38, 0.52), (1.64, 0), (2, 0)])
    lean = o["lean"] * beat([(0, 0), (0.25, 0), (0.72, 0.62), (1, 1), (1.16, 1.03), (1.46, 0.45), (1.78, 0), (2, 0)])
    front = compass(hips, 0)[0]
    low = qmul(axis_angle(front, -tip * DEG), yaw_quat((hips - p) * DEG))
    high = qmul(axis_angle(front, -lean * DEG), yaw_quat((chest - c) * DEG))
    _, Q0 = still.world()
    Q = np.repeat(Q0[:1], m.n, 0)
    for b in range(Q.shape[1]):
        Q[:, b] = qmul(high, Q[:, b])
    for b, w in (("Pelvis", 0), ("Spine", 0.30), ("Spine1", 0.66)):
        Q[:, B[b]] = qmul(slerp(low, high, w), np.broadcast_to(Q0[0, B[b]], (m.n, 4)))
    m.set_world(Q)
    # where his hips go: onto the front foot, over it, and back. The distance and the height are what the leg needs
    ball, at = np.array([me.feet["L"].x[0], 0, me.feet["L"].z[0]]) + out, still.hip[0]
    over, over_y, home = np.array([ball[0] - 0.03, 0, ball[2] - 0.02]), 0.04, m.hip.copy()
    on, sink = beat([(0, 0), (0.45, 0.72), (0.80, 1), (1, 1), (1.20, 1), (1.72, 0.42), (1.97, 0), (2, 0)]), beat([(0, 0), (0.28, 1), (0.60, 0), (1.66, 0), (1.82, 0.8), (2, 0)])
    rise = beat([(0, 0), (0.34, 0.05), (0.80, 0.9), (1, 1), (1.18, 1), (1.56, 0.1), (2, 0)])
    keys = o["leg"]
    strike = next(k for k in keys if k[0] == 1)
    free = beat([(0, 0), (OFF - 0.02, 0), (0.60, 1), (1.42, 1), (DOWN, 0), (2, 0)])
    a, b_ = (np.linalg.norm(m.rig.off[B[f"R {n}"]]) for n in ("Calf", "Foot"))
    way = [0.0, 10.0]
    for _ in range(7):
        m.hip = home + np.outer(on, (over - at) * [1, 0, 1]) + np.stack([0 * on, rise * over_y - 0.022 * sink, 0 * on], -1)
        m.set_feet({"L": L, "R": R})
        ground = leg_of(m)
        hip = m.pos("R Thigh")[i]
        for _ in range(8):  # the thigh points so that the shin meets the goal
            d, side, up = (v[None] if v.ndim == 1 else v for v in compass(*way))
            bent, steep = strike[3] * DEG, strike[4] * DEG
            whip = np.cos(steep) * side + np.sin(steep) * up
            tip_ = (a * d + 0.74 * b_ * (np.cos(bent) * d - np.sin(bent) * whip))[0]
            want, has = unit(goal - hip), unit(tip_)
            way[0] += (np.arctan2(want[0], want[2]) - np.arctan2(has[0], has[2])) / DEG
            way[1] += (np.arcsin(want[1]) - np.arcsin(has[1])) / DEG
        far = np.linalg.norm(goal - hip) - np.linalg.norm(tip_)
        over = over + np.clip(far, -0.06, 0.06) * unit((goal - hip) * [1, 0, 1])
        over = ball + np.clip(over - ball, [-0.10, 0, -0.10], [0.04, 0, o.get("reach", 0.10)]) * [1, 0, 1]
        leg = m.pos("L Foot")[i] - m.pos("L Thigh")[i]
        long = o["tall"] * (a + b_)
        over_y += np.clip(np.sqrt(max(long**2 - leg[0] ** 2 - leg[2] ** 2, 0)) + leg[1], -0.05, 0.05)
    flat = [(u, to_left + way[0], (up + way[1]) if u >= 1 else up) if u >= 1 else (u, to_left, up) for u, to_left, up, *_ in keys]
    first, last = keys[0][0], keys[-1][0]
    track = lambda j, v: beat([(0, v[0][j]), *[(k[0], k[j]) for k in v], (2, v[-1][j])])
    d, side, up = compass(track(1, flat), track(2, flat))
    bent, steep = track(3, keys) * DEG, (track(4, keys) * DEG)[:, None]
    w = free[:, None]
    thigh = unit(ground[0] * (1 - w) + d * w)
    whip = ground[1] * (1 - w) + (np.cos(steep) * side + np.sin(steep) * up) * w
    held(m, thigh, whip, ground[2] * (1 - free) + bent * free, 38, np.clip(1.6 * free, 0, 1))
    foot, was = m.feet()["R"], m.rot.copy()
    far = np.hypot(foot.x - R.x[0], foot.z - R.z[0])
    short = np.clip(0.6 * (far - 0.006), 0, 0.10) - foot.lift  # it is up as soon as it leaves its place, and only comes down on it
    foot.lift = foot.lift + np.maximum(short, 0)
    m.set_feet({"L": L, "R": foot})
    m.rot = slerp(was, m.rot, np.repeat(np.clip(1 + short / 0.02, 0, 1)[:, None], N, 1))
    m.look(yaw=0, pitch=me.face[1], w=look)
    jaw, see = eyes(m)
    swing = beat([(0, 0), (0.34, 0.03), (0.92, 1), (1.12, 1), (1.72, 0), (2, 0)])[:, None]
    elbow = points(m, "R")
    put_fist(m, "R", jaw + as_told(me.spot["R"] * (1 - swing) + np.array(o["fist"]) * swing, see), elbow=unit(elbow * (1 - swing) + as_told(unit(np.array([-0.35, -0.45, -0.80])), see) * swing))
    keep_up(me, m, "L", jaw + as_told(covering(me, "L", swing[:, 0]) + (0 if me.cover else np.array([-0.03, 0.01, -0.06])) * swing, see))
    return m.hands("fist", "fist").event(hit, "hit")


def m_tall(me):
    """How tall he is, in metres."""
    return rig(me.who).P[HEAD, 1] * 1.13


# ---------------------------------------------------------------- out of the way
def slip(me, clip, name, a, peak, b, mirror="", far=0.20, k=1.0, sink=0.03, hands_=0.3, eyes_=0.8):
    """His head leaves the line of a fist and comes back, his feet stay where they are and his hands stay with his chin. name, a, peak, b: a take
    in which a man does that: when he begins, when he is furthest away and when he is back. k: how much he does of what that man did.
    far: how far his head goes, in metres; what the take lacks he bends in the waist. sink: how far his knees give."""
    e, quick, hold, still = 0.433, 0.125, 0.235, me()
    x, z = {"slip_l": (1, 0), "slip_r": (-1, 0), "slip_b": (0, -1)}[clip]
    real = me.man(name, a, b, mirror)
    real.turn(np.arctan2(*still.facing()[0, [0, 2]]) / DEG - np.arctan2(*real.facing()[0, [0, 2]]) / DEG)
    real = real.warp([(0, 0), (quick, peak - a), (hold, min(peak - a + 0.06, b - a)), (e, b - a)])
    m = me(e)
    i, on = m.frame(quick), m.c([(0, 0), (quick, 1), (hold, 1), (0.95 * e, 0), (e, 0)])
    w = k * np.where(m.t < hold, 1, on)
    jaw, see = eyes(real)
    did = {s: seen(fist(real, s) - jaw, see) for s in "LR"}
    m.borrow(real, w, hip=w).move(y=-sink * on)
    at = lambda q: q.on_head((0, 0.09, 0.02))
    feet = {s: me.feet[s].pick([0] * m.n) for s in "LR"}
    feet["R" if x > 0 or z < 0 else "L"].pitch += (16 if x > 0 else 0) * on  # the heel of the foot that carries less comes up
    for _ in range(5):
        gone = (at(m) - at(still))[i]
        dx, dz = x * far - gone[0], z * far - gone[2] if z else -np.clip(gone[2], -0.05, 0.10) * 0 - max(gone[2] - 0.10, 0) - min(gone[2] + 0.05, 0)
        m.move(0.30 * dx * on, 0, 0.35 * dz * on).torso(tilt=-0.7 * dx / 0.0100 * on, nod=0.65 * dz / 0.0100 * on)
        m.set_feet(feet)
    m.look(yaw=0, pitch=me.face[1], w=eyes_)
    jaw, see = eyes(m)
    for s in "LR":
        keep_up(me, m, s, jaw + as_told(me.spot[s] + hands_ * (did[s] - did[s][0]) * w[:, None], see))
    return m


# ---------------------------------------------------------------- standing there, and stepping
def heading(m, frames=20):
    """Which way he looks, slowly changing: radians to his left."""
    f = m.facing("Head")
    return blur(np.unwrap(np.arctan2(f[:, 0], f[:, 2])), frames)


def small(name, a, seconds, who, mirror="", fade=0.7):
    """What a recorded man does while he waits, as a loop: how every joint and his hips differ from its first picture. It begins where he is most
    himself, so it can be laid over any pose that stands still."""
    m = man(who, name, a, a + seconds + fade + 0.05, mirror)
    q = yaw_quat(-heading(m))
    P, _ = m.world()
    mid = blur(np.mean([P[:, LEG[s][3]] for s in "LR"], 0), 12) * [1, 0, 1]
    m.hip, m.rot[:, 0] = qrot(q, m.hip - mid), qmul(q, m.rot[:, 0])
    m = m.loop(seconds, fade)
    home = mean_quat(m.rot[:-1])
    far = (1 - np.abs(np.sum(m.rot[:-1] * home, -1)))[:, BODY].sum(1) + 4 * np.linalg.norm(m.hip[:-1] - m.hip[:-1].mean(0), axis=1) ** 2
    return m.pick((np.arange(m.n) + int(np.argmin(far))) % (m.n - 1))


def alive(m, life, k, hip=None):
    """Lay the small movements of such a loop over this move. k: how much of them."""
    life = life.pick(np.arange(m.n) % (life.n - 1))
    d = qmul(qinv(life.rot[0])[None], life.rot)
    d = np.where(d[..., 3:] < 0, -d, d)
    one = np.broadcast_to([0, 0, 0, 1.0], d.shape)
    m.rot[:, BODY] = qmul(m.rot[:, BODY], slerp(one, d, np.repeat(np.broadcast_to(m.c(k), (m.n,))[:, None], N, 1))[:, BODY])
    m.hip = m.hip + (life.hip - life.hip[0]) * np.broadcast_to(m.c(k if hip is None else hip), (m.n,))[:, None]
    return m


def stand_still(me, m, w=1.0, **change):
    """Both feet where the stance has them, the eyes on the other man."""
    return me.planted(m, **change).look(yaw=0, pitch=me.face[1], w=w)


def waiting(me, seconds, life, much=0.3, beats=5, bounce=0.008, sway=0.02, fore=0.012):
    """His stance, alive: the small movements of a recorded man (life: take, second), and under them a beat of his own: so many
    small bounces in the loop, and his weight going from one foot to the other and back."""
    m = alive(me(seconds), small(*life[:2], seconds, me.who, *life[2:]), much)
    a = around(m, beats)
    m.move(sway * np.sin(around(m, 2)), bounce * (np.cos(a) - 1), fore * np.sin(around(m, 2, 0.35)))
    m.torso(nod=0.9 * (1 - np.cos(a)), tilt=-60 * sway * np.sin(around(m, 2)), eyes=0.7)
    return close(stand_still(me, m, 0.7, R=dict(pitch=-2.5 * (np.cos(a) - 1))))


def feel(m, side, path):
    """This fist also goes along a path: metres to his left, up and forward, as he sees it."""
    _, see = eyes(m)
    return put_fist(m, side, fist(m, side) + as_told(path, see))


def weave(me, m, times, aside=0.03, dip=0.012):
    """His head goes round in a flat circle so many times in this loop: over one foot, under, over the other. Hips and knees do it, and his hands stay with his chin."""
    a = around(m, times)
    feet = m.feet()
    m.move(0.55 * aside * np.sin(a), -dip * (1 - np.cos(2 * a)), 0.3 * aside * np.cos(a)).torso(tilt=-0.45 * aside * 100 * np.sin(a + 0.25), nod=0.3 * aside * 100 * np.cos(a + 0.4), turn=0.35 * aside * 100 * np.sin(a + 0.9), eyes=0.9)
    return close(m.set_feet(feet).look(yaw=0, pitch=me.face[1], w=0.7))


def step(me, way, far=0.46, seconds=0.42, life=None, lift=0.022, dip=0.012):
    """One step and drag: f, b, l or r. The foot of that side goes first and the other one follows; nobody crosses his feet, and both
    stand still on the ground while they carry him. The way is in the ground track, and it is even: the game plays a step by how far he goes."""
    m = me(seconds)
    if life is not None:
        alive(m, life, 0.25)
    u = m.t / seconds
    x, z = {"f": (0, 1), "b": (0, -1), "l": (1, 0), "r": (-1, 0)}[way]
    first = {"f": "L", "b": "R", "l": "L", "r": "R"}[way]
    went = far * u
    m.root = np.stack([x * went, z * went, 0 * u], -1)
    feet = {}
    for s in "LR":
        a, b = (0.04, 0.50) if s == first else (0.20, 0.72)  # when it leaves and when it lands
        v = np.clip((u - a) / (b - a), 0, 1)
        go = v * v * v * (v * (6 * v - 15) + 10)
        f = me.feet[s].pick([0] * m.n)
        f.x, f.z = f.x + x * (far * go - went), f.z + z * (far * go - went)
        air = np.sin(np.pi * v)
        f.lift = f.lift + lift * air**0.8
        push = np.clip((went - far * go) / far, 0, 1)  # how far he has left this foot behind
        rear = s == "R"
        f.pitch = f.pitch + (30 if z > 0 or (x and s != first) else 12) * push * (1 if rear or z < 0 or x else 0.5) + (6 if rear else 3) * air
        feet[s] = f
    wide = np.sin(np.pi * u) ** 2
    lead = np.sin(2 * np.pi * u - 0.5) + np.sin(0.5)
    m.move(x * 0.018 * lead, -dip * wide, z * 0.018 * lead)
    m.torso(nod=z * 1.6 * np.sin(2 * np.pi * u), tilt=-x * 2.0 * np.sin(2 * np.pi * u), turn=(-3 if first == "L" else 3) * np.sin(2 * np.pi * u), eyes=0.8)
    m.bend("Pelvis", turn=(-4 if first == "L" else 4) * np.sin(2 * np.pi * u) * (1 if z else 0.5))
    m.set_feet(feet).look(yaw=0, pitch=me.face[1], w=0.7)
    m.hip[-1], m.rot[-1] = m.hip[0], m.rot[0]
    return m


def walk(me, seconds=1.767, times=3, speed=1.6, near=0.72, lift=0.05):
    """In from far away: quick flat steps with his hands up, the rear foot coming up to the front one and the front one going on."""
    m = me(seconds)
    a = around(m, times)
    m.move(0.016 * np.sin(a + 0.4), -0.012 - 0.008 * np.cos(2 * a + 0.5), 0.02)
    m.bend("Pelvis", turn=5 * np.sin(a)).torso(nod=2, turn=-7 * np.sin(a), tilt=1.5 * np.sin(a + 0.4), eyes=0.9)
    hands_up(me, m, {s: np.stack([0 * a, 0.010 * np.sin(2 * a + p), 0.014 * np.sin(a + p)], -1) for s, p in (("L", 0), ("R", np.pi))})
    feet = {s: f.pick([0]) for s, f in me.feet.items()}
    for f in feet.values():
        f.z, f.x = f.z * near, f.x * 0.9
    gait(m, times, speed, {"L": (feet["L"], 0.0), "R": (feet["R"], 0.48)}, duty=0.56, lift=lift, heel=16, toe=5)
    return close(m.look(yaw=0, pitch=me.face[1]))


# ---------------------------------------------------------------- behind his arms, and out of breath
def hands_up(me, m, by=None):
    """Both fists where his stance has them, seen from his chin, plus a path for each: to his left, up, forward."""
    jaw, see = eyes(m)
    for s in "LR":
        put_fist(m, s, jaw + as_told(me.spot[s] + (0 if by is None else by[s]), see))
    return m


def covered(me, lead=(0.085, 0.045, 0.085), rear=(-0.075, 0.035, 0.060), sit=0.02, nod=7, chin=7):
    """The same man behind his own arms: a little lower and rounder, both fists at his temples and the forearms in front of his ribs."""
    m = me().move(y=-sit * me.pose.hip[0, 1]).torso(nod=nod)
    for s, x in (("L", 1), ("R", -1)):
        m.bend(f"{s} Clavicle", tilt=6 * x, turn=-6 * x)
    m.set_feet(me.feet).look(yaw=0, pitch=me.face[1] + chin)
    jaw, see = eyes(m)
    for s, spot, x in (("L", lead, 1), ("R", rear, -1)):
        put_fist(m, s, jaw + as_told(np.array(spot), see), elbow=(0.25 * x, -1, 0.35), palm=(-0.8 * x, 0, -0.6))
    return copy.copy(me).stands(me.who, m, me.aim)


def guard(me, seconds=2.4):
    """Behind his arms, small and still, but breathing."""
    m = covered(me)(seconds)
    a = around(m, 2)
    m.move(0.010 * np.sin(around(m, 1)), 0.006 * np.sin(a), 0).torso(nod=1.5 * np.sin(a + 2), tilt=1.2 * np.sin(around(m, 1, 0.1)))
    return close(m.set_feet({s: f.pick([0] * m.n) for s, f in me.feet.items()}))


def tired(me, seconds=2.8, low=0.045, nod=9, sag=0.10):
    """The air has gone out of him: his hands hang, and every breath lifts the whole of him."""
    m = me(seconds)
    a = around(m, 2)
    fill = 0.5 - 0.5 * np.cos(a + 0.35 * np.sin(a))  # in fast, out slowly
    m.move(0.025 * np.sin(around(m, 1)), (-low + 0.022 * fill) * me.k, 0.010 * fill).torso(nod=nod - 9 * fill, tilt=2.5 * np.sin(around(m, 1, 0.2)))
    for s, x in (("L", 1), ("R", -1)):
        m.bend(f"{s} Clavicle", tilt=8.0 * x * fill)
    m.look(yaw=4 * np.sin(around(m, 1, 0.5)), pitch=me.face[1] + 9 - 14 * fill)
    down = np.stack([0 * a, -sag * (1 - 0.25 * fill), 0.01 * fill], -1)
    hands_up(me, m, {"L": down, "R": 0.8 * down})
    return dangling(close(stand_still(me, m, 0.0)), 0.07)


def spent(me, seconds=2.8, left=(0.01, -0.16, -0.05), right=(-0.03, -0.18, 0.05), bow=12, heave=13, chin=9):
    """He is done, and one sees it from across the lot: flat on both feet, his back round, his fists sunk to his chest, and every breath lifts his
    shoulders and his chin. left, right: how far his fists have sunk (to his left, up, forward). bow: how far his back has given way, heave: how far
    a breath lifts his shoulders, chin: and his face, all in degrees."""
    m = me(seconds)
    a, sway = around(m, 2), np.sin(around(m, 1, 0.1))
    fill = (0.5 - 0.5 * np.cos(a + 0.5 * np.sin(a))) * (0.88 + 0.12 * np.cos(around(m, 1)))  # in fast, out slowly, and every other one deeper
    m.move(0.028 * sway, (-0.045 + 0.034 * fill) * me.k, -0.02 + 0.016 * fill).torso(nod=bow * (1 - 0.85 * fill), tilt=-3.5 * sway, share=(0.15, 0.35, 0.5))
    for s in "LR":
        shoulder(m, s, heave * fill - 5, 5 * (1 - fill), 1)
    jaw, see = eyes(m)
    sunk = {s: fist(m, s) + as_told(np.array(d) + np.stack([0 * a, 0.012 * np.sin(a - 1.2), 0 * a], -1), see) for s, d in (("L", left), ("R", right))}
    m.look(yaw=3 * np.sin(around(m, 1, 0.6)), pitch=me.face[1] + 3 - (chin + 6) * fill, tilt=-3 * sway)
    for s in "LR":
        put_fist(m, s, sunk[s])
    f = me.feet["R"]
    return dangling(close(stand_still(me, m, 0.0, R=dict(pitch=4 - f.pitch[0]))), 0.07)


# ---------------------------------------------------------------- hurt
HURT = {  # clip: (how the simulated knock is timed, when he comes back into his stance)
    "hit_l": ([(0, 0), (0.10, 0.20), (0.40, 0.61)], 0.50), "hit_r": ([(0, 0), (0.10, 0.20), (0.40, 0.61)], 0.50), "hit_f": ([(0, 0), (0.10, 0.20), (0.40, 0.61)], 0.50),
    "hit_heavy_l": ([(0, 0), (0.17, 0.30), (0.80, 1.04)], 0.55), "hit_heavy_r": ([(0, 0), (0.17, 0.30), (0.80, 1.04)], 0.55),
    "hit_body": ([(0, 0), (0.10, 0.15), (0.60, 0.70)], 0.55), "hit_leg": ([(0, 0), (0.60, 0.70)], 0.55), "guard_hit": ([(0, 0), (0.08, 0.12), (0.333, 0.55)], 0.45),
    "shoved": ([(0, 0), (0.16, 0.21), (0.60, 0.80)], 0.50), "stagger": ([(0, 0), (0.22, 0.30), (1.20, 1.40)], 0.66),
}


def caught(m, clip):
    """Where his feet go to keep him up."""
    there = lambda a, b, c, d: bump(m, a, b, c, d)
    if clip.startswith("hit_heavy"):
        go, side = there(0.10, 0.28, 0.50, 0.74), 1 if clip.endswith("l") else -1
        return {"R": {"z": -0.17 * go, "x": -0.05 * side * go, "lift": hop(m, 0.09, 0.29, 0.04) + hop(m, 0.49, 0.75, 0.03)}}
    if clip == "hit_leg":
        off = there(0.03, 0.11, 0.30, 0.54)
        return {"L": {"x": -0.10 * off, "z": -0.03 * off, "yaw": -18 * off, "pitch": 24 * off, "lift": hop(m, 0.01, 0.12, 0.025) + hop(m, 0.33, 0.55, 0.035)}}
    if clip == "shoved":
        go = there(0.06, 0.18, 0.36, 0.55)
        return {"L": {"z": 0.20 * go, "lift": hop(m, 0.04, 0.20, 0.05) + hop(m, 0.33, 0.58, 0.04)}}
    if clip == "stagger":
        r, l = there(0.12, 0.25, 0.70, 0.90), there(0.31, 0.45, 0.92, 1.10)
        return {"R": {"z": -0.27 * r, "x": -0.10 * r, "yaw": -14 * r, "lift": hop(m, 0.09, 0.28, 0.07) + hop(m, 0.67, 0.93, 0.05)},
                "L": {"z": -0.18 * l, "x": -0.09 * l, "yaw": 16 * l, "lift": hop(m, 0.28, 0.48, 0.06) + hop(m, 0.90, 1.13, 0.04)}}
    return {}


def hurt(me, clip):
    """He is hit. What that does to him is a simulation of his own weight, in his own stance (knocks.py), kept in takes/."""
    keys, back = HURT[clip]
    home = covered(me) if clip == "guard_hit" else me
    m = knocked(f"{me.who}_{clip}", home, keys, caught(me(keys[-1][0]), clip), back)
    for t in {"shoved": (0.20,), "stagger": (0.28, 0.48, 0.93)}.get(clip, ()):
        m.event(t, "step")
    if clip == "hit_f" and getattr(me, "snap", 0):  # a straight one on the chin: it goes up at once, and comes down slowly
        up = np.arcsin(m.facing("Head")[:, 1]) / DEG
        down = up - up[0] - me.snap * m.c([(0, 0), (0.03, 0.5), (0.06, 1), (0.11, 1.3), (0.20, 0.9), (0.33, 0.15), (0.40, 0)])
        m.bend("Neck", nod=0.4 * down).bend("Head", nod=0.6 * down)
    m.touching = clip == "hit_body"  # a hand that goes to the belly may stay there
    return m


# ---------------------------------------------------------------- moves he makes in another stance
def from_stance(me, m, there, first, last, L=None, R=None, lift=0.035):
    """A move that was made in another stance of his (there) begins and ends in the one he fights in. first, last: the seconds in which he
    goes from one into the other, and back. L, R: when that foot steps, (leaves, lands) for both; a foot without it slides along while it is up anyway."""
    w = 1 - ease((m.t - first[0]) / (first[1] - first[0])) + ease((m.t - last[0]) / (last[1] - last[0]))
    feet, own, was = m.feet(), me.feet, there().feet()
    melt(m, there(), me(), w)
    for s, when in (("L", L), ("R", R)):
        (a, b), (c, d) = when or (first, last)
        k, f = 1 - ease((m.t - a) / (b - a)) + ease((m.t - c) / (d - c)), feet[s]
        for part in ("x", "z", "yaw", "pitch", "roll"):
            setattr(f, part, getattr(f, part) + k * (getattr(own[s], part)[0] - getattr(was[s], part)[0]))
        f.knee = unit(f.knee + k[:, None] * (own[s].knee - was[s].knee))
        if when:
            f.lift = f.lift + hop(m, a, b, lift) + hop(m, c, d, lift)
    return m.set_feet(feet)


# ---------------------------------------------------------------- everything a fighter needs
MOVES = {  # clip: (is it a loop, pictures a second)
    **{clip: (True, 30) for clip in ("stance", "stance_tired", "guard", "walk")},
    **{clip: (True, 60) for clip in ("step_f", "step_b", "step_l", "step_r")},
    **{clip: (False, 60) for clip in (*TIMES, "slip_l", "slip_r", "slip_b", "hit_l", "hit_r", "hit_f", "hit_heavy_l", "hit_heavy_r")},
    **{clip: (False, 30) for clip in ("hit_body", "hit_leg", "guard_hit", "shoved", "stagger", "rise_back", "rise_front")},
}


def make(me, clip):
    """A move he has no function of his own for: everybody does it like this, but in his stance."""
    if clip.startswith("rise"):
        return beast.down(beast.Way(me, me), clip)
    if clip.startswith("step"):
        return step(me, clip[-1])
    if clip in HURT:
        return hurt(me, clip)
    return {"guard": guard, "stance_tired": tired, "walk": walk}[clip](me)
