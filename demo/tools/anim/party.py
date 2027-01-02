#!/usr/bin/env python3
"""Builds the winning parties of Versus: what each of the five friends does in the ring when the match is his, and the loop he
goes on with behind the menu.

    python3 party.py                   all of them, and clips.txt
    python3 party.py raul              one of them (everett also makes his two partners, ruby and della)
    DF_DRAFT=1 python3 party.py ...    a quick look: arms are not kept out of the body

60 pictures a second, +Z is where the camera stands. Everybody starts standing, and the last picture of a party is the first
picture of its loop. Nobody uses the ground track: whoever walks, walks in his hips. The fire lies at the origin of Billy's
clips; ruby and della run on everett's clock, from everett's origin.
"""

import os
import sys
import time
from functools import partial

import numpy as np

import hands
from build import OUT
from fighter import *
from motion import ARM, DEG, FINGERS_OF, LEG, N, X, Y, Z, curve, fk, qmul, qrot, skin, unit, yaw_quat
from sources import CHARACTERS
from styles.kit import around, pulse
from styles.striker import collarbones

FPS = 60
SPARE = {"raul": "truck", "ruby": "ofelia", "della": "ofelia"}  # bodies to work with until their own are there

#                                 thumb root       thumb     index              middle         ring               pinky
hands.POSES["finger"] = ((62, 36, -30), (34, 52), (82, 100, 92, 0), (-3, 3, 2, 0), (80, 102, 92, 0), (84, 104, 100, 0))  # the middle one up, the others folded
hands.POSES["bottle"] = ((46, 26, -6), (16, 24), (44, 48, 32, 2), (47, 51, 33, 0), (50, 53, 35, 1), (52, 54, 38, 3))  # round a neck or belly of 6 cm
hands.POSES["handle"] = ((58, 34, -24), (30, 46), (70, 84, 62, 0), (74, 88, 62, 0), (74, 88, 62, 0), (72, 88, 64, 1))  # round a thin handle
hands.POSES["brim"] = ((40, 34, -6), (12, 20), (48, 20, 12, 2), (50, 22, 12, 0), (52, 24, 14, 1), (54, 26, 16, 3))  # the edge of a hat between thumb and fingers


def body(who):
    return who if os.path.exists(os.path.join(CHARACTERS, who + ".dfm")) else SPARE[who]


# ---------------------------------------------------------------- tools
def idle(who, a, seconds, name="rbx/m_idle_neutral_03"):
    """Somebody who just stands there, recorded."""
    return take(name, who, a, a + seconds, FPS).face(0, "Pelvis").center()


def smooth(t, a, b):
    """0 before a, 1 after b, with no jerk at either end."""
    u = np.clip((t - a) / (b - a), 0, 1)
    return u * u * u * (u * (u * 6 - 15) + 10)


def into(m, loop, fade=0.7, steps=None):
    """He ends in the first picture of his loop, already moving the way the loop does. Feet that stand elsewhere walk there:
    steps = {"L": (from, to), "R": (from, to)} in seconds, or by themselves, one after the other, within the fade."""
    went = loop.pick((np.arange(m.n) - (m.n - 1)) % (loop.n - 1))
    start = m.seconds - fade
    here, there = m.feet(), went.feet()
    m.mix(went, ease((m.t - start) / fade))
    for s, by_itself in (("L", (start, start + 0.6 * fade)), ("R", (start + 0.4 * fade, m.seconds - 0.02))):
        t0, t1 = (steps or {}).get(s, by_itself)
        i = m.frame(t0)
        far = np.hypot(there[s].x[-1] - here[s].x[i], there[s].z[-1] - here[s].z[i])
        u = np.clip((m.t - t0) / (t1 - t0), 0, 1)
        here[s] = here[s].mix(there[s], u * u * (3 - 2 * u))
        here[s].lift = here[s].lift + 0.06 * min(1, far / 0.15) * np.sin(np.pi * u)
        here[s].pitch = here[s].pitch + 16 * min(1, far / 0.15) * np.sin(np.pi * u)
    m.set_feet(here)
    m.hip[-1], m.rot[-1] = loop.hip[0], loop.rot[0]
    return m


_skins = {}


def front(who, bone, x, y):
    """How far the skin of his trunk lies before this joint when he stands at rest: metres to his left and up from the joint."""
    if who not in _skins:
        m = Motion.rest(rig(who))
        P, Q = fk(m.rig.mesh, m.hip / m.rig.H, m.rot, m.root)
        _skins[who] = skin(m._skin_of(TRUNK), P, Q, 0), P[0]
    v, P = _skins[who]
    d = v - P[B[bone]]
    near = np.hypot(d[:, 0] - x, d[:, 1] - y)
    return float(d[near < max(0.03, np.sort(near)[12]), 2].max())


_hollows = {}


def hollow(rig_, pose):
    """Where a thing lies in a hand closed like this: metres from the wrist along the fingers and out of the palm. It is the middle
    of the circles the three middle fingers bend round; the game puts the thing into the same place."""
    key = id(rig_), pose
    if key not in _hollows:
        m = Motion.rest(rig_).hands("relaxed", pose)
        P, Q = (x[0] for x in m.world())
        h, mids = B["R Hand"], []
        for f in (1, 2, 3):
            p, q, r = (P[FINGERS_OF["R"][3 * f + j]] for j in range(3))
            u, v = q - p, r + 0.55 * (r - q) - p
            n = np.cross(u, v)
            mids.append(p + (np.cross(n, u) * (v @ v) + np.cross(v, n) * (u @ u)) * 0.5 / (n @ n))
        d = np.mean(mids, 0) - P[h]
        _hollows[key] = tuple(float(d @ qrot(Q[h : h + 1], a[None])[0]) for a in (X, Y))
    return _hollows[key]


def clasp(m, side, at, y, elbow, pose, w=1.0, roll=0.0):
    """Bring the hollow of a closed hand to a place, the thing in it pointing along y (from the little finger to the thumb).
    The hand stays in line with the forearm as far as that allows; roll turns it about the thing (degrees)."""
    along, out = hollow(m.rig, pose)
    at, y, elbow, roll = m.c(at), unit(m.c(y)), m.c(elbow), m.c(roll) * DEG
    k = 1 if side == "R" else -1
    _, u, f, h = ARM[side]
    P, _ = m.world()
    wrist = at.copy()
    for _ in range(6):
        _, fore = m._limb(P[:, u], wrist, unit(elbow), f, h)
        d = qrot(fore, np.broadcast_to(X, at.shape))
        fingers = unit(d - y * (d * y).sum(-1, keepdims=True))
        palm = k * np.cross(y, fingers)
        c, s = np.cos(roll)[:, None], np.sin(roll)[:, None]
        fingers, palm = fingers * c + palm * s, palm * c - fingers * s
        wrist = at - fingers * along - palm * out
    return m.reach(side, wrist, w, elbow=elbow, fingers=fingers, palm=palm)


def both(rows):
    """The rows of his left hand, and the same for his right."""
    flip = lambda v: (-v[0], v[1], v[2])
    return rows, [(r[0], *[flip(v) for v in r[1:]]) for r in rows]


def arms(m, rows, other=None):
    """Lead both arms through a table in the chest's own directions (left, up, forward from the base of the neck): second, wrist,
    elbow, palm, told for the left hand of a man with arms of 0.53 m."""
    k = sum(np.linalg.norm(m.rig.off[b]) for b in ARM["L"][2:]) / 0.531
    left, right = both(rows) if other is None else (rows, both(other)[1])
    for s, r in (("L", left), ("R", right)):
        arm(m, s, [(q[0], tuple(k * np.asarray(q[1], float)), *q[2:]) for q in r])
    return m


def spot(x, z, yaw=0.0, n=1):
    return Foot(n, x=x, z=z, yaw=yaw * DEG, knee=(np.sin(yaw * DEG), 0, np.cos(yaw * DEG)))


class Steps:
    """One foot's way, told by where it touches down: at(second, x, z, yaw, heel up in degrees, seconds in the air, height)."""

    def __init__(self, x, z, yaw=0.0, pitch=0.0):
        self.rows = [(-9.0, x, z, yaw, pitch, 0.0, 0.0)]

    def at(self, t, x, z, yaw=0.0, pitch=0.0, air=0.2, up=0.05):
        self.rows.append((t, x, z, yaw, pitch, air, up))
        return self

    def foot(self, t):
        x, z, yaw, pitch = (np.full(len(t), float(v)) for v in self.rows[0][1:5])
        lift = np.zeros(len(t))
        for lands, x1, z1, yaw1, pitch1, air, up in self.rows[1:]:
            u = np.clip((t - lands + air) / air, 0, 1)
            w = u * u * (3 - 2 * u)
            x, z, yaw, pitch = x + (x1 - x) * w, z + (z1 - z) * w, yaw + (yaw1 - yaw) * w, pitch + (pitch1 - pitch) * smooth(u, 0.25, 1)
            lift = lift + up * np.sin(np.pi * np.clip(u, 0, 1)) ** 1.2
        a = yaw * DEG
        return Foot(len(t), x=x, z=z, yaw=a, pitch=pitch, lift=lift, knee=np.stack([np.sin(a), 0 * a, np.cos(a)], -1))


# ---------------------------------------------------------------- Everett, and the two who came for him
MARK = 0.43  # they stand this far to either side of him
GLOW, LIFT, TOP, SINK, LAND, UP_YOURS, E_END = 0.6, 1.2, 3.6, 4.3, 6.4, 7.9, 10.0
SWAY = 6.0  # seconds of their loop
WALKS = {"ruby": ("f_walk_start", "f_walk_cool_01", "f_walk_cool_01", "f_walk_stop"), "della": ("f_walk_start", "f_walk_self-assured", "f_walk_self-assured", "f_walk_stop")}


def walk_to(who, mark, heading, face, names, arrive, seconds):
    """A recorded walk that ends on a mark at that moment: she stands, starts, walks and stops, her path bending so that she comes
    along heading and ends facing face (degrees to his left of the line to the camera)."""
    parts = [take("rbx/" + n, who, fps=FPS) for n in names]
    m, d = parts[0], int(0.12 * FPS)
    for q in parts[1:]:  # the next piece starts where this one ends; d pictures of both lie over each other
        q = q.copy()
        q.hip = q.hip + [m.hip[-1, 0] - q.hip[0, 0], 0, m.hip[-1, 2] - q.hip[0, 2]]
        k = np.arange(m.n + q.n - 1) - m.n + 1
        a, b = m.pick(np.minimum(k + m.n - 1, m.n - 1)), q.pick(np.clip(k, 0, q.n - 1))
        a.hip = a.hip + (m.hip[-1] - m.hip[-3])[None] / 2 * np.clip(k, 0, None)[:, None] * [1, 0, 1]
        m = a.mix(b, ease((k + 0.5) / d) * (k >= 0))
    went, total = m.hip[-1, 2] - m.hip[0, 2], int(round(seconds * FPS)) + 1
    still = int(round(arrive * FPS)) - m.n + 1  # she waits this long
    w = m.pick(np.clip(np.arange(total) - still, 0, m.n - 1))
    wait = idle(who, 4.0, seconds, "rbx/f_idle_neutral_05")
    wait.hip = wait.hip + [m.hip[0, 0] - wait.hip[0, 0], 0, m.hip[0, 2] - wait.hip[0, 2]]
    w.mix(wait, 1 - ease((np.arange(total) - still + 14) / 14))
    r = np.linspace(-0.3, went + 0.3, 400)  # metres to go, and which way she looks there
    h = (face + (heading - face) * smooth(r, 0.0, 1.5)) * DEG
    px, pz = (-np.cumsum(f(h)) * (r[1] - r[0]) for f in (np.sin, np.cos))
    zero = np.argmin(np.abs(r))
    left = m.hip[-1, 2] - w.hip[:, 2]
    yaw, side = np.interp(left, r, h), w.hip[:, 0] - m.hip[-1, 0]
    w.hip = np.stack([mark[0] + np.interp(left, r, px - px[zero]) + side * np.cos(yaw), w.hip[:, 1], mark[1] + np.interp(left, r, pz - pz[zero]) - side * np.sin(yaw)], -1)
    w.rot[:, 0] = qmul(yaw_quat(yaw), w.rot[:, 0])
    w.start = still / FPS
    return w.plant(strike=0.03, hold=0.08)


def partner(name, loop, him=None):
    """Ruby stands at his left, Della at his right, turned in to him. Without him: her body only, for his arms to find."""
    who, k = body(name), 1 if name == "ruby" else -1
    face = -32 * k
    w = walk_to(who, (k * MARK, 0.06), -64 * k, face, WALKS[name], 6.0 if k > 0 else 6.2, E_END)
    stood = {s: f.pick([-1]) for s, f in w.feet().items()}

    def there(seconds, at):
        """On her mark, leaning in to him and swaying with him, from this moment of the loop on."""
        m = idle(who, 6.0 + 9.0 * (k < 0), SWAY + 0.8, "rbx/f_idle_neutral_05").loop(SWAY, 0.7)
        m.hip = m.hip - m.hip.mean(0) * [1, 0, 1]
        m = m.turn(face).pick((np.arange(int(round(seconds * FPS)) + 1) + int(round(at * FPS))) % (m.n - 1))
        t = m.t + at
        a = 2 * np.pi * t / (SWAY / 2)
        m.move(x=k * MARK + 0.036 * np.sin(a) - 0.05 * k, y=-0.010 + 0.006 * np.cos(2 * a), z=0.05)
        ha = np.interp(t % SWAY, *((3.3, 3.7, 4.7, 5.4), (0, 1, 1, 0)) if k > 0 else ((0.9, 1.3, 2.0, 2.6), (0, 1, 1, 0)))  # she laughs too
        return m.torso(tilt=k * 7.5 + 2.8 * np.sin(a + 0.4), nod=2 + 4 * ha + 1.5 * ha * np.sin(2 * np.pi * 4.5 * t), turn=-5 * k, eyes=0.3), t

    m, t = there(SWAY, 0.0) if loop else there(E_END, -E_END % SWAY)
    on = np.ones(m.n) if loop else smooth(m.t, 5.9, 6.8)
    m = m if loop else w.mix(m, on)
    f = m.feet()
    m.set_feet({s: f[s].mix(stood[s].pick([0] * m.n), on) for s in "LR"})
    a = 2 * np.pi * t / (SWAY / 2)
    if loop:  # one lays her head on his shoulder, the other looks at him and back at us
        if k > 0:
            m.look(yaw=-4 + 5 * np.sin(a / 2), pitch=3 + 3 * np.sin(a / 2 + 1), tilt=15 + 2 * np.sin(a), w=0.9)
        else:
            m.look(yaw=6 + 34 * pulse(m, 2.9, 0.5, 1.0, 0.6) + 4 * np.sin(a / 2), pitch=3 - 5 * pulse(m, 2.9, 0.5, 1.0, 0.6), tilt=-10, w=0.9)
    else:  # her eyes are on him until he is down, then on us
        goal = (np.array([0, 1.6, 0.05]) if him is None else him.pos("Head")) - m.pos("Head")
        yaw, pitch = np.arctan2(goal[:, 0], goal[:, 2]) / DEG, -np.arctan2(goal[:, 1], np.hypot(goal[:, 0], goal[:, 2])) / DEG
        f = m.facing("Spine2")
        chest = np.unwrap(np.arctan2(f[:, 0], f[:, 2])) / DEG
        m.look(yaw=chest + np.clip((yaw - chest + 180) % 360 - 180, -60, 60), pitch=np.clip(pitch, -40, 10), w=smooth(m.t, w.start, w.start + 1.0) * (1 - smooth(m.t, 7.0, 7.6)))
        m.look(yaw=-4 * k, pitch=3, tilt=k * (15 if k > 0 else 10), w=smooth(m.t, 7.0, 7.7) * 0.9)
    if him is None:
        return m
    # the near arm goes round his back, the far hand lies flat on him: hers on the heart, hers on the shoulder
    near, far = ("R", "L") if k > 0 else ("L", "R")
    at = on if loop else smooth(m.t, 6.3, 7.0)
    m.reach(near, him_spot(him, 0.03 * k, -0.30, -0.16), w=at, elbow=(0.3 * k, -0.5, -1.0), fingers=(-1.0 * k, 0.05, 0.25), palm=(0.2 * k, 0, 1))
    x, y = (0.125, -0.19) if k > 0 else (-0.15, -0.115)
    hide = np.zeros(m.n) if loop or k < 0 else smooth(m.t, 8.05, 8.38) * (1 - smooth(m.t, 9.05, 9.5))  # Ruby laughs at it behind her hand
    m.torso(nod=7 * hide + 1.6 * hide * np.sin(2 * np.pi * 4.2 * m.t), eyes=0.3)
    lips = m.on_head((0.055, -0.045, 0.165))
    spot_ = him_spot(him, x, y, front(him.who, "Neck", x, y) + 0.034)
    h = hide[:, None]
    mix = lambda p, q: np.asarray(p, float) * (1 - h) + np.asarray(q, float) * h
    m.reach(far, mix(spot_, lips), w=at, elbow=mix((0.55 * k, -0.9, 0.30), (0.6, -0.8, 0.5)), fingers=mix((-0.84 * k, 0.54, -0.10), (-0.75, 0.6, -0.1)), palm=mix((-0.10 * k, 0, -1), (-0.15, 0, -1)))
    lie = [(0, "relaxed"), (6.4, "relaxed"), (7.0, "open")]
    return m.hands("open" if loop else lie, "open" if loop else lie)


def him_spot(him, x, y, z):
    """A spot carried by his chest: metres to his left, up and forward of the base of his neck."""
    n, c = chest_space(him)
    return n + np.einsum("i,nij->nj", np.array([x, y, z], float), c)


def round_them(m, ruby, della, w, up):
    """His arms lie round their shoulders; up: how far both hands have come up (0 to 1)."""
    u = up[:, None]
    for s, her, k in (("L", ruby, 1), ("R", della, -1)):
        outer = her.pos(f"{s} UpperArm")  # the shoulder she has on the far side of him
        wrist = outer + np.array([0.045 * k, 0.05, 0.115]) * (1 - u) + np.array([0.02 * k, 0.215, 0.10]) * u
        fingers = np.array([0.35 * k, -0.85, 0.45]) * (1 - u) + np.array([0.18 * k, 1.0, 0.05]) * u
        palm = np.array([-0.55 * k, -0.25, -0.75]) * (1 - u) + np.array([-0.35 * k, 0.05, -1.0]) * u
        m.reach(s, wrist, w=w, elbow=(0.15 * k, 0.1, -1.0), fingers=fingers, palm=palm)
    return m


def everett(loop):
    who = body("everett")
    ruby, della = partner("ruby", loop), partner("della", loop)
    feet = {"L": spot(0.115, 0.07, 12), "R": spot(-0.115, 0.06, -12)}
    if loop:
        m = idle(who, 3.0, SWAY + 0.8).loop(SWAY, 0.7)
        m.who = who
        a = 2 * np.pi * m.t / (SWAY / 2)
        m.hip = m.hip - m.hip.mean(0) * [1, 0, 1]
        m.move(x=0.036 * np.sin(a), y=-0.010 + 0.006 * np.cos(2 * a)).torso(tilt=3.4 * np.sin(a + 0.4), nod=-1, eyes=0.4)
        laugh, nods = pulse(m, 3.2, 0.3, 1.2, 0.8), pulse(m, 0.9, 0.16, 0.0, 0.3) + pulse(m, 1.5, 0.16, 0.0, 0.34)
        m.torso(nod=-7 * laugh + 2.0 * laugh * np.sin(2 * np.pi * 4.0 * m.t), eyes=0.5)
        m.look(yaw=14 * np.sin(a / 2 + 0.3), pitch=2 + 10 * nods - 9 * laugh, tilt=4 * np.sin(a / 2))
        m.set_feet({s: f.pick([0] * m.n) for s, f in feet.items()})
        return round_them(m, ruby, della, 1.0, np.zeros(m.n)).hands("half", "half")
    m = idle(who, 12.0, E_END)
    m.who = who
    t, H = m.t, m.rig.H
    m.hip = m.hip - m.hip[:1] * [1, 0, 1]
    tip = sum(np.linalg.norm(m.rig.off[b]) for b in LEG["L"][1:3]) + 0.17 * (H / 0.914)  # how high his hips are when he stands on his toes
    rise = smooth(t, 0.62, 3.75) * (1 - smooth(t, 4.2, 6.5)) * (1.8 + tip - H)
    gone = smooth(rise, 0.09, 0.70)  # 0 on the ground, 1 when he hangs free
    drift = gone * np.sin(2 * np.pi * (t - 1.2) / 3.1)
    # the body: drawn up by the breastbone, then hanging from it, a little hollow in the back
    draw = smooth(t, 0.5, 1.45) * (1 - smooth(t, 5.2, 6.5))
    m.torso(nod=6 * (1 - smooth(t, 0.4, 1.0)) - 16 * draw + 2.5 * drift, tilt=2.5 * drift * draw)
    m.bend("Pelvis", nod=4 * draw * gone)
    yaw = 62 * smooth(t, 1.5, 3.7) * (1 - smooth(t, 3.9, 6.2))  # a slow quarter turn, and back
    m.turn(yaw)
    m.hip[:, 1] += -m.hip[:, 1].mean() + H * 0.99 + rise + 0.025 * drift - 0.03 * smooth(t, 6.2, 6.55) * (1 - smooth(t, 6.6, 7.1))
    m.move(x=0.03 * gone * np.sin(2 * np.pi * (t - 1.2) / 4.3), z=0.02 * gone * np.sin(2 * np.pi * (t - 1.5) / 3.7))
    # the legs: heels, then toes leave; they trail under him with the toes down, one knee loose
    f, a = {}, yaw * DEG
    for s, k, loose, back in (("L", 1, 0.012, -0.015), ("R", -1, 0.085, -0.15)):
        g = feet[s].pick([0] * m.n)
        high = m.hip[:, 1] - H
        lift = np.maximum(m.hip[:, 1] - tip + loose * gone, 0) * smooth(high, 0.02, 0.10)
        bx, bz = 0.080 * k, back + 0.025 * np.sin(2 * np.pi * (t - 1.0) / 2.6 + 1.5 * k)
        x, z = m.hip[:, 0] + bx * np.cos(a) + bz * np.sin(a), m.hip[:, 2] - bx * np.sin(a) + bz * np.cos(a)
        y = g.yaw * (1 - gone) + (a + 7 * k * DEG) * gone
        f[s] = Foot(m.n, x=g.x + (x - g.x) * gone, z=g.z + (z - g.z) * gone, yaw=y, pitch=58 * smooth(high, 0.0, 0.085) + 9 * gone, lift=lift, knee=np.stack([np.sin(y), 0 * y, np.cos(y)], -1))
    m.set_feet(f)
    arms(m, [  # he looks into his hands, opens them, and weighs nothing
        (0.0, (0.15, -0.36, 0.30), (0.6, -0.8, -0.3), (-0.15, 0.85, -0.5)),
        (0.75, (0.15, -0.35, 0.31), (0.6, -0.8, -0.3), (-0.15, 0.85, -0.5)),
        (1.55, (0.36, -0.50, 0.16), (0.6, -0.5, -0.6), (-0.1, 0.5, 0.85)),
        (2.6, (0.60, -0.30, 0.02), (0.3, -0.7, -0.6), (0.0, 0.45, 0.9)),
        (3.8, (0.67, -0.13, -0.05), (0.2, -0.8, -0.5), (0.0, 0.6, 0.8)),
        (4.8, (0.68, -0.10, 0.0), (0.2, -0.8, -0.5), (0.0, 0.3, 0.95)),
        (5.9, (0.67, 0.09, 0.0), (0.2, -0.7, -0.6), (0.0, -0.4, 0.9)),
        (10.0, (0.60, 0.09, 0.0), (0.2, -0.7, -0.6), (0.0, -0.4, 0.9)),
    ])
    finger = smooth(t, UP_YOURS - 0.32, UP_YOURS) * (1 - smooth(t, 9.15, 9.6))
    round_them(m, ruby, della, smooth(t, 5.95, 6.75), finger)
    m.hands(*[[(0, "open"), (1.0, "open"), (2.0, "relaxed"), (5.6, "open"), (6.6, "half"), (7.55, "half"), (7.85, "finger"), (9.15, "finger"), (9.5, "half")]] * 2)
    f = m.facing("Spine2")
    chest = np.arctan2(f[:, 0], f[:, 2]) / DEG * (1 - smooth(t, 5.4, 6.2))
    m.look(yaw=chest + m.c([(0, 0), (6.1, 0), (6.55, 34), (6.85, 32), (7.2, -32), (7.4, -30), (7.75, 0), (10, 0)]), pitch=m.c([(0, 30), (0.5, 28), (1.3, -6), (2.6, -24), (3.9, -28), (5.0, -6), (5.9, 12), (6.5, 8), (7.0, 6), (7.5, 1), (8.0, -3), (10, 2)]), tilt=3 * drift)
    for when, what in ((GLOW, "glow"), (LIFT, "lift"), (TOP, "top"), (SINK, "sink"), (LAND, "land"), (UP_YOURS, "finger")):
        m.event(when, what)
    return into(m, made("everett", True), 0.6)


def shared(name, loop):
    """One of the two, on his clock."""
    m = partner(name, loop, made("everett", loop))
    return m if loop else into(m, made(name, True), 0.6).event(2.2 if name == "ruby" else 2.5, "enter")


# ---------------------------------------------------------------- Nathan
N_CATCH, N_OPEN, N_DRINK, N_EMPTY, N_THROW, N_END = 1.0, 1.7, 2.6, 6.1, 8.2, 10.0
GULPS = [2.95 + 0.47 * i for i in range(7)]
NECK_OUT = 0.155  # metres from the middle of the grip to the mouth of the bottle
N_FOOT = 0.084, 0.486, 17  # where his left foot lands when he throws: there it stays


def nathan(loop):
    who = body("nathan")
    k = rig(who).H / 0.97
    if loop:  # hands on his hips, he laughs and cannot believe us
        raw = take("rbx/m_gestic_laugh_loud", who, 2.0, 12.0, FPS).face(0, "Pelvis").center()
        a, d = raw.find_loop(1.2, 6.0)
        m = raw.cut(a, a + d + 0.75).loop(d, 0.7)
        m.hip = m.hip - m.hip.mean(0) * [1, 0, 1] + [N_FOOT[0] - 0.16, 0, N_FOOT[1] - 0.14]
        # head back and laugh, shake the head at the floor, look at us and laugh once more, with the weight going from foot to foot
        ha, no = pulse(m, 0.35, 0.45, 1.3, 0.8) + 0.6 * pulse(m, 4.7, 0.35, 0.8, 0.5), pulse(m, 2.7, 0.35, 0.9, 0.6)
        shake, rock = np.sin(around(m, round(4 * m.seconds))) * ha, np.sin(around(m, 1, 0.8))
        m.move(x=0.030 * rock, y=-0.014 - 0.008 * ha + 0.006 * shake).bend("Pelvis", tilt=2.5 * rock, nod=-2 * ha)
        m.torso(nod=-2 - 8 * ha + 2.0 * shake + 6 * no, tilt=-3 * rock, eyes=0.6)
        for s, side in (("L", 1), ("R", -1)):
            m.bend(f"{s} Clavicle", tilt=-side * (ha + shake) * 2.2)
        m.look(yaw=17 * no * np.sin(2 * np.pi * 1.45 * (m.t - 2.7)) + 7 * np.sin(around(m, 1)), pitch=3 - 25 * ha + 2 * shake + 14 * no, tilt=5 * np.sin(around(m, 1, 0.4)), w=0.95)
        for s, side in (("L", 1), ("R", -1)):
            m.reach(s, m.pos("Pelvis") + np.array([0.225 * side, 0.03, 0.03]) * k, elbow=(side, 0.0, -0.75), fingers=(-0.45 * side, -0.45, 0.8), palm=(-0.9 * side, 0, -0.35))
        m.set_feet({"L": spot(*N_FOOT, m.n), "R": spot(N_FOOT[0] - 0.34, N_FOOT[1] - 0.07, -16, m.n)})
        return m.hands("half", "half")
    m = idle(who, 5.0, N_END)
    t = m.t
    m.hip = m.hip - m.hip[:1] * [1, 0, 1] + [0.06, 0, -0.50]
    bent = 1 - smooth(t, 0.35, 1.0)
    breath = np.sin(2 * np.pi * t / 0.72)
    full = smooth(t, 2.3, 3.0) * (1 - smooth(t, 6.15, 6.6))  # head back, belly out
    deep = m.c([(0, 0), (2.6, 0), (3.4, 0.35), (5.9, 1.0), (6.1, 1.0), (6.45, 0), (10, 0)])  # further back the emptier it gets
    swallow = sum(np.exp(-(((t - g) / 0.09) ** 2)) for g in GULPS)
    sigh = smooth(t, 6.6, 6.95) * (1 - smooth(t, 7.0, 7.4))  # a big breath
    m.move(x=0.022 * np.sin(2 * np.pi * (t - 2.4) / 2.7) * full, y=-0.13 * bent - 0.014 * full - 0.012 * deep - 0.004 * swallow, z=-0.07 * bent + 0.05 * full + 0.03 * deep)
    m.bend("Pelvis", nod=22 * bent - 4 * full - 3 * deep)
    m.torso(nod=34 * bent + 2 * breath * bent - 7 * full - 11 * deep - 9 * sigh, tilt=-2.5 * full + 2 * np.sin(2 * np.pi * (t - 2.4) / 2.7) * full, turn=5 * full)
    m.set_feet({"L": spot(0.25, -0.38, 14, m.n), "R": spot(-0.13, -0.47, -16, m.n)})
    m.look(yaw=m.c([(0, 0), (1.0, 4), (1.5, -6), (2.2, -3), (2.7, 0), (6.3, 0), (6.5, -5), (6.9, 0)]), pitch=m.c([(0, 42), (0.4, 38), (0.95, 2), (1.35, 20), (1.8, 20), (2.5, -10), (3.5, -24), (5.0, -36), (5.8, -46), (6.15, -46), (6.42, 14), (6.7, 10), (7.0, -2)]) + 2.2 * swallow, w=0.95)
    # the bottle: out of the air, before his chest for the cap, at his lips, upside down, looked at
    chest = lambda x, y, z: him_spot(m, x * k, y * k, z * k)
    lips = m.on_head((0, 0.03, 0.125))
    way = unit(m.c([(0, (0, 0.35, -0.94)), (2.1, (0.1, 0.9, -0.42)), (2.6, (0, 0.05, -1)), (3.4, (0, -0.35, -0.94)), (5.0, (0, -0.68, -0.73)), (5.9, (0, -0.94, -0.34)), (6.2, (0, -0.97, -0.25)), (6.5, (0.1, 0.5, -0.6))]))
    drip = 0.012 * np.sin(2 * np.pi * 6 * t) * smooth(t, 5.95, 6.0) * (1 - smooth(t, 6.15, 6.25))  # the last drop has to be shaken out
    drink = lips - way * (NECK_OUT + 0.005 + 0.05 * smooth(t, 5.8, 6.05))[:, None] + np.stack([0 * t, drip, 0 * t + 0.004], -1)
    at = on_thigh(m, "R", 0.14, 0.0, 0.085, 0.04)
    for a, b, p in ((0.45, 0.97, chest(-0.60, -0.02, 0.30)), (1.05, 1.5, chest(-0.06, -0.20, 0.34)), (2.05, 2.58, drink), (6.18, 6.46, chest(-0.10, -0.04, 0.34)), (6.62, 6.95, chest(-0.26, -0.20, 0.28))):
        w = smooth(t, a, b)[:, None]
        at = at * (1 - w) + p * w
    y = m.c([(0, (0.9, 0.1, 0.4)), (0.5, (0.3, 0.9, 0.2)), (1.0, (-0.1, 1, 0.1)), (1.5, (0.1, 0.96, -0.1)), (2.0, (0.1, 0.96, -0.2))])
    for a, b, p in ((2.05, 2.5, way), (6.2, 6.44, np.array([0.12, 0.95, 0.1]))):
        w = smooth(t, a, b)[:, None]
        y = y * (1 - w) + p * w
    clasp(m, "R", at, y, m.c([(0, (-1, 0.1, -0.2)), (0.9, (-0.4, -1, -0.2)), (1.5, (-0.7, -0.8, 0)), (2.5, (-0.8, -0.6, 0.3)), (5.0, (-0.9, 0.1, 0.5)), (6.1, (-0.9, 0.25, 0.4)), (6.45, (-0.8, -0.7, 0)), (7.0, (-0.7, -0.8, -0.2))]), "bottle")
    # his left hand: on the knee, at the cap, out to the side, across his mouth
    cap = at + unit(y) * NECK_OUT
    left = on_thigh(m, "L", 0.14, 0.0, 0.085, 0.04)
    for a, b, p in ((0.4, 0.95, chest(0.30, -0.42, 0.22)), (1.2, 1.62, cap + [0.095, -0.055, 0.02]), (1.70, 1.84, cap + [0.14, -0.01, 0.07]), (1.95, 2.8, chest(0.60, -0.30, 0.10)), (4.6, 5.9, chest(0.63, -0.10, 0.02)), (6.2, 6.5, m.on_head((0.10, 0.0, 0.155))), (6.85, 7.15, chest(0.22, -0.30, 0.30))):
        w = smooth(t, a, b)[:, None]
        left = left * (1 - w) + p * w
    left = left + (smooth(t, 6.5, 6.75) * (1 - smooth(t, 6.75, 7.0)))[:, None] * [-0.13, 0, 0]
    m.reach("L", left, elbow=m.c([(0, (1, 0.1, -0.2)), (0.9, (0.6, -0.8, -0.4)), (1.6, (0.8, -0.7, 0)), (2.7, (0.3, -0.9, -0.4)), (6.15, (0.3, -0.9, -0.4)), (6.5, (0.9, -0.5, 0.2)), (7.1, (0.7, -0.8, -0.2))]),
            fingers=m.c([(0, (-0.35, -0.6, 0.7)), (0.9, (0.1, -0.7, 0.7)), (1.6, (-0.75, 0.5, 0.25)), (1.85, (-0.5, 0.8, 0.4)), (2.7, (0.75, -0.2, 0.6)), (6.15, (0.8, 0.1, 0.5)), (6.5, (-1, 0.15, 0.1)), (7.1, (-0.4, 0.5, 0.7))]),
            palm=m.c([(0, (0.1, -0.9, -0.3)), (0.9, (-0.9, -0.2, 0)), (1.6, (-0.5, -0.7, 0.3)), (2.7, (0.1, 0.9, 0.3)), (6.15, (0.1, 0.9, 0.3)), (6.5, (0.05, -0.15, 1)), (7.1, (-0.9, 0, 0.3))]))
    m.hands([(0, "half"), (1.0, "half"), (1.5, "loose"), (1.9, "half"), (2.7, "splay"), (6.0, "open"), (6.4, "half"), (7.1, "half"), (8.4, "half"), (8.9, "open"), (9.5, "half")],
            [(0, "half"), (0.55, "open"), (0.92, "open"), (1.04, "bottle"), (N_THROW - 0.03, "bottle"), (N_THROW + 0.05, "open"), (8.7, "relaxed"), (8.95, "point"), (9.4, "point"), (9.75, "half")])
    # the throw: a real pitch, turned so that it comes at us, the stride a little shorter
    p = take("cmu/124_02", who, 7.75, 9.95, FPS)
    d = p.hip[p.frame(1.35)] - p.hip[p.frame(0.3)]
    p.turn(-np.arctan2(d[0], d[2]) / DEG).plant()
    p = p.warp([(0, 0), (0.45, 0.35), (0.85, 0.75), (1.22, 1.08), (1.40, 1.22), (1.8, 1.55), (2.3, 1.95), (2.6, 2.2)])
    f = p.feet()
    zero = p.hip[0] * [1, 0, 1]
    for s in "LR":
        f[s].x, f[s].z = f[s].x - zero[0], (f[s].z - zero[2]) * 0.8
    p.hip = (p.hip - zero) * [1, 1, 0.8]
    p.set_feet(f)
    start = N_THROW - 1.19
    went = p.pick(np.clip(np.round((t - start) * FPS).astype(int), 0, p.n - 1))
    went.hip = went.hip + m.hip[m.frame(start)] * [1, 0, 1]
    w = smooth(t, start - 0.05, start + 0.38)
    f0, f1 = m.feet(), went.feet()
    m.mix(went, w, [i for i in range(N) if i not in FINGERS_OF["L"] + FINGERS_OF["R"]])
    f = {}
    for s, a in (("L", 0.0), ("R", 0.0)):
        f[s] = f0[s].mix(f1[s], w)
        far = np.hypot(f1[s].x - f0[s].x, f1[s].z - f0[s].z)[m.frame(start + 0.1)]
        f[s].lift = np.maximum(f[s].lift, 0) + 0.03 * min(1, far / 0.1) * np.sin(np.pi * np.clip(w, 0, 1))
    m.set_feet(f)
    for when, what in ((N_CATCH, "catch"), (N_OPEN, "open"), (N_DRINK, "drink"), *[(g, "gulp") for g in GULPS], (N_EMPTY, "empty"), (N_THROW, "throw")):
        m.event(when, what)
    # he points at us and laughs
    m = into(m, made("nathan", True), 1.1, steps={"L": (8.5, 8.9), "R": (8.52, 8.95)})
    return m.reach("R", m.pos("Neck") + np.array([-0.20, -0.07, 0.56]) * k, w=smooth(t, 8.7, 9.05) * (1 - smooth(t, 9.4, 9.85)), elbow=(-0.7, -0.7, 0), fingers=(0.12, 0.02, 1), palm=(0.3, -1, 0))


# ---------------------------------------------------------------- Jonathan
BEAT, J_HAT, J_OUT, J_FIRST, J_POSE, J_END = 0.5, 1.0, 2.0, 3.0, 10.0, 11.0


class Dance:
    """Steps on the beat, for both feet, and where his weight goes meanwhile. Metres are Jonathan's. k is +1 for the left, -1 for
    the right foot."""

    def __init__(self):
        self.feet, self.weight, self.hops, self.taps = {"L": [], "R": []}, [], [], []

    def put(self, t, k, x, z, yaw=0.0, heel=0.0, air=0.2, up=0.06, sound=True):
        self.feet["L" if k > 0 else "R"].append((t, x, z, yaw, heel, air, up))
        if sound:
            self.taps.append(t)

    def over(self, t, x):
        self.weight.append((t, x))

    def heels(self, t0, n, k=1):
        """A hop on every beat: he lands on one foot while the heel of the other strikes in front."""
        for t, k in ((t0 + i * BEAT, k * (-1) ** i) for i in range(n)):
            self.put(t, -k, -0.075 * k, 0.0, -8 * k, 0, 0.24, 0.055)
            self.put(t + 0.02, k, 0.13 * k, 0.35, 12 * k, -28, 0.26, 0.09, sound=False)
            self.over(t, -0.030 * k)
            self.hops.append(t)

    def rows(self, t0, n, k=1):
        """A flat foot on the beat, and the other goes heel, toe, heel on the halves. Two beats a side, n times."""
        for t, k in ((t0 + 2 * i * BEAT, k * (-1) ** i) for i in range(n)):
            self.put(t, -k, -0.085 * k, 0.02, -10 * k, 0, 0.2, 0.08)
            self.put(t + 0.25, k, 0.20 * k, 0.28, 14 * k, -26, 0.2, 0.07)
            self.put(t + 0.50, k, 0.14 * k, 0.02, 4 * k, 36, 0.19, 0.07)
            self.put(t + 0.75, k, 0.22 * k, 0.26, 18 * k, -26, 0.19, 0.07)
            self.over(t + 0.02, -0.055 * k)
            self.over(t + 0.7, -0.060 * k)

    def tracks(self, t, k):
        out = {}
        for s in "LR":
            rows = sorted(self.feet[s])
            w = Steps(rows[0][1] * k, rows[0][2] * k, rows[0][3], rows[0][4])
            for r in rows[1:]:
                w.at(r[0], r[1] * k, r[2] * k, *r[3:])
            out[s] = w.foot(t)
        return out


HOP = [(-0.30, 0.0), (-0.22, -0.010), (-0.11, 0.050), (-0.01, 0.006), (0.08, -0.020), (0.20, -0.006), (0.30, 0.0)]  # what a hop does to his hips


def dance(m, d, on=1.0, spin=0.0):
    """The body that belongs to these feet: the weight over the foot he stands on, soft knees, hips going with the leg in front
    and shoulders against them."""
    t, k = m.t, m.rig.H / 0.918
    f = d.tracks(t, k)
    over = blur(curve(sorted(d.weight), t), 2.5) * k
    up = sum(np.interp(t - h, *zip(*HOP), left=0, right=0) for h in d.hops) + 0 * t
    beat = 0.5 + 0.5 * np.cos(4 * np.pi * (t - J_FIRST - 0.05) / BEAT)
    m.move(x=over, y=k * (-0.022 - on * 0.020 + blur(up, 1.0) - on * 0.007 * beat))
    m.rot[:, 0] = qmul(yaw_quat(np.broadcast_to(spin, (m.n,)) * DEG), m.rot[:, 0])
    c, s = np.cos(np.broadcast_to(spin, (m.n,)) * DEG), np.sin(np.broadcast_to(spin, (m.n,)) * DEG)
    ahead = (f["L"].x - f["R"].x) * s + (f["L"].z - f["R"].z) * c  # + while his left foot is in front of him
    ahead = blur(np.clip(ahead / (0.33 * k), -1, 1), 3) * on
    lean = np.clip(over / (0.06 * k), -1.2, 1.2) * on
    m.bend("Pelvis", tilt=4.0 * lean + 2.5 * ahead, turn=-10 * ahead + 4 * lean, nod=-2 * on)
    m.torso(tilt=-5.5 * lean - 3.0 * ahead, turn=21 * ahead - 8 * lean, nod=-2 * on)
    return m.set_feet(f)


def shaking(m, moments, place, w=1.0):
    """Both shakers: every stroke is a flick of the wrist and a short drop of the hand that ends dead. moments and place by hand:
    when, and where before his chest (left, up, forward from the base of the neck)."""
    t = m.t
    n, c = chest_space(m)
    world = lambda v: np.einsum("ni,nij->nj", v, c)
    for s, k in (("L", 1), ("R", -1)):
        hit, when = np.zeros(m.n), sorted(moments[s])
        for a, b in zip([-9.0, *when], [*when, 99.0]):  # a soft way up, a wind-up, and the stroke
            d, i = min(b - a, 0.5), (t >= a) & (t < b)
            since, to = t[i] - a, b - t[i]
            hit[i] = np.exp(-since / (0.30 * d)) * (a > -9) - 0.24 * np.exp(-(((to - 0.30 * d) / (0.16 * d)) ** 2)) + np.exp(-((to / (0.10 * d)) ** 2)) * (b < 99)
        at = m.c(place[s]) + np.stack([0 * hit, -0.055 * hit, 0.035 * hit], -1)
        y = np.stack([0.20 * k + 0 * hit, 1.0 - 0.50 * hit, 0.05 + 0.85 * hit], -1)
        clasp(m, s, n + world(at), world(y), world(np.broadcast_to([0.60 * k, -0.80, -0.1], (m.n, 3))), "handle", w)
    return m


def jonathan(loop):
    who = body("jonathan")
    d = Dance()
    home = lambda k: (0.28 * k, -0.05, 0.31)
    if loop:  # four beats of heels, four of rows
        m = idle(who, 9.0, 8 * BEAT + 0.8).loop(8 * BEAT, 0.7)
        for r in (-1, 0, 1):
            d.heels(r * 8 * BEAT, 4)
            d.rows((r * 8 + 4) * BEAT, 2)
        m.hip = m.hip - m.hip.mean(0) * [1, 0, 1]
        dance(m, d)
        beats = [i * BEAT for i in range(-4, 14)]
        shaking(m, {"L": beats, "R": [b + 0.25 for b in beats]}, {"L": [(0, home(1))], "R": [(0, home(-1))]})
        m.look(yaw=12 * np.sin(around(m, 1)), pitch=-3 + 1.5 * np.cos(around(m, 8)), tilt=5 * np.sin(around(m, 2)))
        for i in range(8):
            m.event(i * BEAT, "shake_l").event(i * BEAT + 0.25, "shake_r")
        for x in sorted({round(x, 3) for x in d.taps}):
            if 0 <= x < m.seconds - 1e-6:
                m.event(x, "step")
        return m.hands("handle", "handle")
    m = idle(who, 9.0, J_END)
    t = m.t
    m.hip = m.hip - m.hip[:1] * [1, 0, 1]
    for k in (1, -1):
        d.put(-1.0, k, 0.10 * k, 0.03, 10 * k, sound=False)
    [d.over(*x) for x in ((0, 0.0), (1.3, 0.02), (2.55, 0.03))]
    d.heels(J_FIRST, 4)
    # crossing, along to his left and back again, a step on every half beat
    a = J_FIRST + 4 * BEAT
    for i, (k, x, z, yaw, heel) in enumerate(((-1, 0.17, 0.19, 12, 0), (1, 0.38, 0.0, 12, 0), (-1, 0.25, -0.17, -14, 32), (1, 0.50, 0.02, 12, 0), (-1, 0.30, 0.03, -12, 0), (1, 0.12, 0.20, -12, 0), (-1, -0.06, 0.0, -12, 0), (1, 0.09, 0.02, 8, 0))):
        d.put(a + i * 0.25, k, x, z, yaw, heel, 0.2, 0.07)
        d.over(a + i * 0.25 + 0.03, x - 0.03 * k)
    # once round on the spot with six quick steps
    b = a + 4 * BEAT
    spin = -360 * smooth(t, b - 0.12, b + 1.52)
    for i in range(6):
        k, yaw = (-1 if i % 2 == 0 else 1), -60.0 * (i + 1)
        c, s = np.cos(yaw * DEG), np.sin(yaw * DEG)
        d.put(b + i * 0.25, k, 0.085 * k * c + 0.03 * s, -0.085 * k * s + 0.03 * c, yaw + 8 * k, 14, 0.2, 0.05)
        d.over(b + i * 0.25 + 0.03, 0.02 * k)
    # two stamps, two heels, and the pose
    e = b + 3 * BEAT
    full = -360
    d.put(e, -1, -0.10, 0.0, full - 10, 0, 0.2, 0.10)
    d.put(e + 0.25, 1, 0.10, 0.0, full + 10, 0, 0.2, 0.10)
    d.over(e, -0.04), d.over(e + 0.27, 0.035)
    for when, k in ((e + 0.5, -1), (e + 1.0, 1)):
        d.put(when, -k, -0.075 * k, 0.0, full - 8 * k, 0, 0.24, 0.055)
        d.put(when + 0.02, k, 0.13 * k, 0.35, full + 12 * k, -28, 0.26, 0.09, sound=False)
        d.over(when, -0.03 * k)
        d.hops.append(when)
    d.put(J_POSE - 0.25, 1, 0.10, 0.06, full + 6, 30, 0.2, 0.05)
    d.put(J_POSE, 1, 0.13, 0.30, full + 10, 0, 0.22, 0.09)
    d.over(J_POSE - 0.2, -0.05), d.over(J_POSE + 0.1, -0.02), d.over(J_END - 0.25, -0.02), d.over(J_END, -0.03)
    on = smooth(t, J_FIRST - 0.35, J_FIRST - 0.05) * (1 - 0.8 * smooth(t, J_POSE - 0.1, J_POSE + 0.15) * (1 - smooth(t, J_END - 0.3, J_END)))
    dance(m, d, on, spin)
    pose = smooth(t, J_POSE - 0.3, J_POSE) * (1 - smooth(t, J_END - 0.35, J_END))
    m.torso(nod=7 * (1 - smooth(t, 0.75, 1.5)) - 4 * smooth(t, 1.2, 2.2) - 7 * pose, turn=-8 * pose)
    late = np.clip((-spin / 360 - 0.15) / 0.7, 0, 1)  # in the turn his eyes stay on us as long as they can, then whip round
    m.look(yaw=-360 * late * late * (3 - 2 * late) + 9 * np.sin(2 * np.pi * (t - 3) / 2.0) * on, pitch=m.c([(0, 34), (0.5, 32), (1.0, 24), (1.35, 20), (1.75, -4), (3, -3), (9.6, -3), (10.0, -15), (10.6, -13), (11, -3)]), tilt=4 * np.sin(2 * np.pi * (t - 3) / 2) * on)
    # the hat: before his chest, up and on; then both hands behind him, and out with the shakers
    for s, k in (("L", 1), ("R", -1)):
        up = smooth(t, 0.35, 0.95)[:, None]
        at = him_spot(m, 0.300 * k, -0.30, 0.22) * (1 - up) + m.on_head((0.312 * k, 0.085, 0.0)) * up + [0, 0, 1] * (0.10 * np.sin(np.pi * up))
        for a, b, p in ((1.02, 1.42, him_spot(m, 0.42 * k, -0.42, 0.06)), (1.40, 1.76, m.pos("Pelvis") + np.array([0.13 * k, 0.07, -0.19])), (1.78, 2.02, him_spot(m, 0.24 * k, -0.20, 0.34))):
            w = smooth(t, a, b)[:, None]
            at = at * (1 - w) + p * w
        m.reach(s, at, elbow=m.c([(0, (k, -0.5, 0)), (0.6, (k, -0.3, 0.1)), (1.0, (k, -0.1, 0.1)), (1.5, (k, -0.3, -0.5)), (1.75, (0.9 * k, 0, -1)), (2.0, (0.6 * k, -0.9, -0.2))]),
                fingers=m.c([(0, (-0.2 * k, 0.15, 1)), (0.6, (-0.3 * k, 0.5, 0.8)), (1.0, (-0.25 * k, 0.9, 0.2)), (1.45, (0.2 * k, -1, 0.2)), (1.74, (-0.8 * k, -0.5, 0.1)), (2.0, (-0.1 * k, 0.5, 0.85))]),
                palm=m.c([(0, (-1 * k, 0, 0)), (1.0, (-1 * k, 0, 0)), (1.45, (-0.5 * k, 0, -0.9)), (1.74, (0.2 * k, 0, 1)), (2.0, (-1 * k, 0, 0))]))
    beats = [J_FIRST + i * 0.25 for i in range(28)]
    roll = [J_POSE + 0.09 * i for i in range(8)]
    hits = {"L": [2.5, *beats[0::2], *roll], "R": [2.25, 2.75, *beats[1::2], *[x + 0.045 for x in roll]]}
    low = lambda k: [(0, (0.24 * k, -0.20, 0.34)), (2.3, (0.24 * k, -0.18, 0.34)), (3.0, home(k)), (5.0, home(k)), (6.0, (0.36 * k, 0.04, 0.26)), (7.0, (0.30 * k, -0.02, 0.30)), (7.4, (0.22 * k, -0.10, 0.33)), (8.3, (0.22 * k, -0.10, 0.33)), (9.0, home(k)), (9.7, (0.25 * k, -0.10, 0.34)), (10.0, (0.56 * k, 0.17, 0.12)), (10.6, (0.56 * k, 0.17, 0.12)), (11.0, home(k))]
    shaking(m, hits, {"L": low(1), "R": low(-1)}, smooth(t, 2.0, 2.2))
    m.hands(*[[(0, "brim"), (1.02, "brim"), (1.25, "open"), (1.7, "half"), (1.82, "handle")]] * 2)
    m.event(J_HAT, "hat").event(J_OUT, "shakers").event(J_POSE, "end")
    for s, name in (("L", "shake_l"), ("R", "shake_r")):
        [m.event(x, name) for x in hits[s]]
    [m.event(x, "step") for x in sorted({round(x, 3) for x in d.taps})]
    return into(m, made("jonathan", True), 0.3, steps={"L": (J_END - 0.24, J_END), "R": (J_END - 0.24, J_END)})


# ---------------------------------------------------------------- Billy
DRUM, STEPS, AROUND = 0.55, 20, 1.15  # seconds a beat, steps to a round (two beats each), metres from the fire
START = 155.0  # where his loop begins: degrees round the fire, 0 is behind it, 90 at its left side
DIP = (np.linspace(0, 2, 81), curve([(-0.75, 0.016), (0.0, 0.002), (0.62, -0.004), (1.0, -0.034), (1.22, -0.040), (1.7, 0.020), (2.0, 0.002), (2.62, -0.004)], np.linspace(0, 2, 81)))  # his hips over the two beats of a step


def circle(a):
    """Where he is when he has gone this many degrees round the fire, and which way he looks there."""
    return AROUND * np.sin(a * DEG), -AROUND * np.cos(a * DEG), 90.0 - a


def billy(loop):
    """The step dance round the fire: on one beat a foot touches with its toes, on the next its heel comes down with the weight."""
    who = body("billy")
    k = rig(who).H / 0.824
    seconds = (2 * STEPS if loop else 22) * DRUM
    m = idle(who, 2.0, seconds + 0.8)
    m = m.loop(seconds, 0.7) if loop else m.cut(0, seconds)
    t, one = m.t, 360 / STEPS
    # every step: its number (even ones are the right foot), when its toes touch, how far round. The party ends with number 0.
    if loop:
        rows = [(i, 2 * DRUM * i, START + one * i) for i in range(-3, STEPS + 4)]
    else:  # he stops once, feet together, and lifts his arms
        rows = [(i, seconds + 2 * DRUM * i, START + one * (i if i > -4 else i + 1)) for i in range(-9, 2)]
    still = rows[0][2] - 0.8 * one  # where he stands at first
    keys = [] if loop else [(-1.0, still), (rows[0][1] - 1.5 * DRUM, still)]
    for j, (i, a, d) in enumerate(rows):  # his hips: between his feet when the toes touch, over the front foot when the heel is down
        gap = d - (rows[j - 1][2] if j else still)
        keys += [(a, d - 0.50 * gap), (a + DRUM, d - 0.10 * gap)]
    x, z, way = circle(curve(keys, t))
    on = np.ones(m.n) if loop else smooth(t, rows[0][1] - 1.6 * DRUM, rows[0][1] + 0.2)
    halt = seconds - 2 * DRUM * 4  # the step he stops with
    up = pulse(m, 13.4, 1.0, 0.7, 1.1) if loop else smooth(t, halt + 0.1, halt + 1.2) * (1 - smooth(t, halt + 2.0, halt + 3.0))
    spin = -360 * smooth(t, 5 * 2 * DRUM - 0.35, 8 * 2 * DRUM + 0.1) if loop else 0 * t  # once about himself
    yaw = way * on + spin
    # the body: forward from the hips with a straight back, sinking with every heel
    m.hip = m.hip - (m.hip.mean(0) if loop else m.hip[0]) * [1, 0, 1]
    m.hip[:, 1] += k * on * (-0.050 + 1.25 * np.interp((t / DRUM) % 2, *DIP))
    drum = np.exp(-((((t / DRUM + 0.5) % 1 - 0.5) * DRUM / 0.11) ** 2)) * smooth(t, 0.2, 0.5) * (1 - on)  # at first he only takes up the beat
    m.hip[:, 1] += -k * (0.012 * smooth(t, 0.2, 0.6) * (1 - on) + 0.022 * drum)
    m.bend("Pelvis", nod=9 * on * (1 - 1.3 * up))
    m.torso(nod=4 * on * (1 - 3.0 * up))
    sway = np.sin(np.pi * t / (2 * DRUM) + 0.3) * on  # + while he is over his left foot
    m.bend("Pelvis", tilt=-3.0 * sway, turn=-6 * sway).torso(tilt=3.5 * sway, turn=12 * sway)
    m.rot[:, 0] = qmul(yaw_quat(yaw * DEG), m.rot[:, 0])
    m.hip += np.stack([x, 0 * x, z], -1)
    # the feet: up under him, forward, toes, heel; while he turns about himself they turn on their balls
    feet = {}
    for s, side in (("L", 1), ("R", -1)):
        put = lambda d, y: (circle(d)[0] + k * (0.085 * side * np.cos(y * DEG) + 0.05 * np.sin(y * DEG)), circle(d)[1] + k * (-0.085 * side * np.sin(y * DEG) + 0.05 * np.cos(y * DEG)))
        mine = [r for r in rows if (r[0] % 2 == 1) == (s == "L")]
        px, pz = put(mine[0][2] if loop else still, np.interp(mine[0][1], t, yaw) if loop else 0.0)
        fx, fz, fy, fl, fp = np.full(m.n, px), np.full(m.n, pz), (yaw if loop else 0 * t) + 8 * side, 0 * t, 0 * t
        for i, a, d in mine[1:] if loop else mine:
            there = np.interp(a, t, yaw) + 7 * side if a <= seconds else np.interp(a - seconds, t, yaw) - 360 + 7 * side if loop else 90 - d + 7 * side
            air = 0.60
            u = np.clip((t - a + air) / air, 0, 1)
            v = np.clip((u - 0.12) / 0.88, 0, 1)  # the knee comes up first, then the foot goes forward
            w = v * v * (3 - 2 * v)
            px, pz = put(d, there - 7 * side)
            far = yaw + 7 * side - there  # while he turns, the standing foot follows on its ball once it is twisted too far
            stand_ = there + np.sign(far) * np.clip(np.abs(far) - 20, 0, 45) * loop
            fx, fz, fy = fx + (px - fx) * w, fz + (pz - fz) * w, fy + (stand_ - fy) * w
            fl = fl + 0.27 * k * np.sin(np.pi * u ** 0.9) ** 1.3
            fp = fp + 40 * smooth(t, a - 0.9, a - 0.45) * (1 - smooth(t, a + DRUM - 0.13, a + DRUM))
        a = fy * DEG
        feet[s] = Foot(m.n, x=fx, z=fz, yaw=a, pitch=fp, lift=fl, knee=np.stack([np.sin(a), 0 * a, np.cos(a)], -1))
    m.set_feet(feet)
    # the arms: elbows out, fists low before him, going with the steps; once wide open to the sky
    n, c = chest_space(m)
    world = lambda v: np.einsum("ni,nij->nj", v, c)
    beat = 0.5 + 0.5 * np.cos(2 * np.pi * (t - 0.06) / DRUM)
    wing = pulse(m, 5.0, 0.7, 3.0, 0.9) if loop else 0 * t  # wider while he turns
    mix = lambda rest_, low, high: np.array(rest_, float) * (1 - on)[:, None] + (np.array(low, float) * (1 - up)[:, None] + np.array(high, float) * up[:, None]) * on[:, None]
    for s, side in (("L", 1), ("R", -1)):
        wrist = mix((0.27 * side, -0.60, 0.05), (0.43 * side, -0.36, 0.17), (0.50 * side, 0.19, 0.10)) + ((wing * (1 - up))[:, None] * [0.22 * side, 0.16, -0.05])
        wrist = wrist + np.stack([0 * t, (0.030 * side * sway - 0.030 * beat) * (1 - up) * on, 0.030 * side * sway * (1 - up)], -1)
        elbow, palm = mix((0.5 * side, -0.3, -0.8), (side, 0.05, -0.55), (0.3 * side, -0.9, -0.3)), mix((-0.9 * side, 0, 0.1), (-0.45 * side, -0.75, -0.2), (0, 0.75, 0.65))
        at = n + world(wrist * 0.9 * k)
        m.reach(s, at, elbow=world(elbow))
        P, _ = m.world()
        m.reach(s, at, elbow=world(elbow), fingers=P[:, ARM[s][3]] - P[:, ARM[s][2]], palm=world(palm))
    open_ = [(0, "relaxed"), (1.6, "loose"), (halt, "loose"), (halt + 1.0, "open"), (halt + 2.1, "open"), (halt + 3.0, "loose")]
    m.hands(*[[(0, "loose"), (13.3, "loose"), (14.3, "open"), (15.1, "open"), (16.0, "loose")] if loop else open_] * 2)
    f = m.facing("Spine2")
    m.look(yaw=np.unwrap(np.arctan2(f[:, 0], f[:, 2])) / DEG - 10 * sway + 9 * on * (1 - up), pitch=m.c([(0, 26), (1.2, 22), (2.4, 12)]) * (not loop) + 12 * loop + 5 * drum - 4 * np.cos(np.pi * t / DRUM) * on - 46 * up, w=0.9)
    for i, a, d in rows:
        for when, what in ((a, "toe"), (a + DRUM, "step")):
            if -1e-6 < when < seconds - 1e-6:
                m.event(when, what)
    for i in range(0 if loop else 1, int(round(seconds / DRUM))):
        m.event(i * DRUM, "beat")
    m.event(14.5 if loop else halt + 1.3, "up")
    return m if loop else into(m, made("billy", True), 0.4, steps={"L": (seconds - 0.05, seconds), "R": (seconds - 0.05, seconds)})


# ---------------------------------------------------------------- Raul
SHAKE = 60 / 132  # one beat; the belly swings twice in it
R_SLAPS, R_JIG, R_WAIT, R_FLIP = (1.1, 1.52), (2.0, 5.3), 5.75, 6.38
R_END = R_JIG[0] + 18 * SHAKE  # the tune starts with the jig: the loop comes in on a beat and is 14 of them long


def belly(m, s, side, away, w):
    """A flat hand on his belly: this far to the hand's own side of the middle, this far off the skin."""
    k = 1 if s == "L" else -1
    f = m.facing("Spine")
    left = np.stack([f[:, 2], 0 * f[:, 0], -f[:, 0]], -1)
    out = front(m.who, "Spine1", k * side, -0.06) + 0.035 + np.broadcast_to(away, (m.n,))
    wrist = m.pos("Spine1") + [0, -0.06, 0] + left * (k * (side + 0.07)) + f * out[:, None]
    return m.reach(s, wrist, w=w, elbow=left * k - 0.3 * f + np.array([0, -0.25, 0]), fingers=-0.9 * left * k + 0.1 * f + np.array([0, -0.15, 0]), palm=-f)


def backflip(who):
    """Recorded, from two feet to two feet, at the speed a man really falls. Returns it with the moments his feet leave and land."""
    p = take("cmu/87_04", who, 0.625, 1.79, FPS * 2)
    p = Motion(p.rig, FPS, p.hip, p.rot).speed(0.92).face(0, "Pelvis", 0.0)
    p.hip = p.hip - p.hip[:1] * [1, 0, 1] + [0, 0.025, 0]
    air = np.minimum(*p.lowest().values()) > 0.12
    up = np.where(air)[0]
    a, b = up[0], up[np.argmax(np.diff(up, append=10**6) > 1)]
    back = p.hip[b, 2] - p.hip[a, 2]
    p.hip[:, 2] -= 0.62 * back * np.clip((np.arange(p.n) - a) / (b - a), 0, 1)  # he goes up rather than away
    f = p.feet()
    for s, k in (("L", 1), ("R", -1)):  # a broad man stands broader
        f[s].x = f[s].x + k * 0.06
    flat = p.copy().set_feet(f).plant(speed=0.45, height=0.06)
    ground = 1 - smooth(np.arange(p.n), a - 3, a + 5) * (1 - smooth(np.arange(p.n), b - 3, b + 3))
    p.mix(flat, ground)
    f = p.feet()
    deep = curve([(b - 8, 0), (b + 7, 1), (b + 16, 0.9), (b + 34, 0)], np.arange(p.n))  # his weight goes into his knees, not over his toes
    p.move(y=-0.11 * deep, z=-0.05 * deep).bend("Pelvis", nod=-15 * deep).torso(nod=-20 * deep, eyes=0.3)
    sole = smooth(np.arange(p.n), b - 3, b + 3)
    for s, k in (("L", 1), ("R", -1)):
        f[s].x, f[s].yaw = f[s].x + 0.05 * k * sole, f[s].yaw + 10 * k * DEG * sole
    return p.set_feet({s: p.feet()[s].mix(f[s], sole) for s in "LR"}), (a - 2) / FPS, (b + 2) / FPS


def raul(loop):
    who = body("raul")
    k = rig(who).H / 0.968
    wide = {"L": spot(0.22 * k, 0.06, 16), "R": spot(-0.22 * k, 0.05, -16)}
    if loop:  # out of breath, laughing, three pats on the belly
        raw = take("rbx/m_gestic_laugh_loud", who, 2.0, 12.0, FPS).face(0, "Pelvis").center()
        a, d = raw.find_loop(1.2, 6.0)
        m = raw.cut(a, a + d + 0.75).loop(d, 0.7).speed(d / (14 * SHAKE))
        m.who = who
        m.hip = m.hip - m.hip.mean(0) * [1, 0, 1]
        air, ha, rock = np.sin(around(m, 6)), pulse(m, 4.15, 0.4, 1.1, 0.7), np.sin(around(m, 1, 0.6))
        shake = np.sin(around(m, round(4 * m.seconds))) * ha
        m.move(x=0.028 * rock, y=-0.025 + 0.010 * air - 0.010 * ha + 0.006 * shake).bend("Pelvis", tilt=2.5 * rock, nod=-2 * ha)
        m.torso(nod=-1 - 4 * air * (1 - 0.6 * ha) - 8 * ha + 2.2 * shake, tilt=-3 * rock, eyes=0.5)
        for s, side in (("L", 1), ("R", -1)):
            m.bend(f"{s} Clavicle", tilt=-side * (2.2 * (1 + air) + 2 * shake)).bend(f"{s} UpperArm", tilt=-side * (4 + 2 * air))
        m.look(yaw=16 * np.sin(around(m, 1)), pitch=-2 - 4 * air - 22 * ha, tilt=5 * np.sin(around(m, 1, 0.5)), w=0.85)
        m.set_feet({s: f.pick([0] * m.n) for s, f in wide.items()})
        taps = [i * SHAKE - 0.08 for i in (6, 7, 8)]
        tap = sum(pulse(m, x, 0.08, 0.0, 0.14) for x in taps)
        belly(m, "R", -0.05, 0.05 * (1 - tap), pulse(m, 2.1, 0.45, 1.15, 0.6))
        [m.event(x + 0.08, "slap") for x in taps]
        return m.hands("relaxed", "open")
    m = idle(who, 14.0, R_END)
    m.who = who
    t, z0 = m.t, 0.45
    m.hip = m.hip - m.hip[:1] * [1, 0, 1] + [0, 0, z0]
    roar = smooth(t, 0.1, 0.5) * (1 - smooth(t, 0.8, 1.05))
    jig = smooth(t, 1.85, 2.15) * (1 - smooth(t, 5.1, 5.45))
    a = 2 * np.pi * (t - R_JIG[0]) / SHAKE  # left and right once in a beat
    turn = m.c([(1.9, 0), (2.4, 0), (3.0, 32), (3.5, 32), (4.2, -32), (4.7, -32), (5.3, 0)])  # everybody gets some
    hit = sum(np.exp(-(((t - h - 0.03) / 0.07) ** 2)) for h in R_SLAPS)
    m.move(x=0.032 * jig * np.sin(a), y=-0.045 * k + 0.02 * roar - jig * (0.035 + 0.014 * np.cos(2 * a)) - 0.012 * hit)
    m.bend("Pelvis", tilt=7.5 * jig * np.sin(a - 0.3), turn=turn * 0.5 + 11 * jig * np.sin(a + 0.5), nod=-6 * jig)
    m.torso(nod=-12 * roar - 7 * jig + 7 * smooth(t, 1.0, 1.15) * (1 - smooth(t, 1.6, 1.9)) + 3 * hit, tilt=-8 * jig * np.sin(a - 0.3), turn=turn * 0.5 - 12 * jig * np.sin(a + 0.5))
    p, leaves, lands = backflip(who)
    start = p.feet()
    feet = {}
    for s, t0, t1 in (("L", 5.95, 6.25), ("R", 6.2, 6.5)):  # two steps back, to where he jumps from
        f = wide[s].pick([0] * m.n)
        f.z = f.z + z0
        f.pitch, f.yaw = jig * (0.5 + 0.5 * np.cos(2 * a)) * 16, f.yaw + turn * 0.35 * DEG
        g = start[s].pick([0] * m.n)
        g.z = g.z + z0 - 0.32
        u = np.clip((t - t0) / (t1 - t0), 0, 1)
        feet[s] = f.mix(g, u * u * (3 - 2 * u))
        feet[s].lift, feet[s].pitch = feet[s].lift + 0.06 * np.sin(np.pi * u), feet[s].pitch + 14 * np.sin(np.pi * u)
    m.move(z=-0.32 * smooth(t, 5.95, 6.55))
    m.set_feet(feet)
    m.look(yaw=turn * 0.9 + 7 * jig * np.sin(a / 2), pitch=-14 * roar + 3 * jig + m.c([(0, 4), (1.0, 4), (1.3, 18), (1.8, 6), (5.3, 0), (10, 0)]), tilt=6 * jig * np.sin(a / 2), w=0.9)
    hang = ((0.34, -0.50, 0.09), (0.7, -0.4, -0.5), (-0.9, 0, 0.1))
    arms(m, [(0.0, *hang), (0.45, (0.58, 0.16, 0.10), (0.3, -0.9, -0.3), (-0.1, 0.2, 1)), (0.8, (0.60, 0.14, 0.08), (0.3, -0.9, -0.3), (-0.1, 0.2, 1)),
             (1.9, (0.50, -0.10, 0.25), (0.6, -0.8, 0), (-0.5, 0, -0.8)), (5.3, (0.50, -0.10, 0.25), (0.6, -0.8, 0), (-0.5, 0, -0.8)), (5.75, *hang), (10.0, *hang)])
    first, second = R_SLAPS
    away = 0.17 * np.minimum(smooth(np.abs(t - first), 0.02, 0.17), smooth(np.abs(t - second), 0.02, 0.17))
    for s, side in (("L", 1), ("R", -1)):
        belly(m, s, 0.10, away, smooth(t, first - 0.34, first - 0.06) * (1 - smooth(t, second + 0.05, second + 0.3)))
        m.reach(s, m.on_head((0.115 * side, 0.06, -0.085)), w=smooth(t, 1.66, 2.03) * (1 - smooth(t, 5.15, 5.5)), elbow=(side, 0.25, -0.1), fingers=(-0.8 * side, 0.45, -0.5), palm=(-0.35 * side, 0, 0.95))
    wag = np.sin(2 * np.pi * (t - R_WAIT) / 0.34) * smooth(t, R_WAIT - 0.05, R_WAIT + 0.05) * (1 - smooth(t, 6.15, 6.25))
    m.reach("R", him_spot(m, -0.27 * k, 0.02, 0.33) + np.stack([0.012 * wag, 0 * t, 0 * t], -1), w=smooth(t, 5.35, R_WAIT) * (1 - smooth(t, 6.2, 6.5)), elbow=(-0.6, -0.9, 0), fingers=np.stack([0.05 + 0.16 * wag, 0 * t + 1, 0 * t + 0.1], -1), palm=(0.1, 0, 1))
    same = [(0, "relaxed"), (0.4, "splay"), (0.9, "open"), (1.6, "open"), (2.0, "cup"), (5.3, "half")]
    m.hands([*same, (6.5, "relaxed"), (8.5, "relaxed"), (8.9, "splay"), (9.6, "relaxed")], [*same, (5.7, "point"), (6.25, "point"), (6.5, "relaxed"), (8.5, "relaxed"), (8.9, "splay"), (9.6, "open")])
    # the backflip
    at = m.hip[m.frame(R_FLIP)] * [1, 0, 1]
    went = p.pick(np.clip(np.round((t - R_FLIP) * FPS).astype(int), 0, p.n - 1))
    went.hip = went.hip + at
    f0, f1, w = m.feet(), went.feet(), smooth(t, R_FLIP - 0.02, R_FLIP + 0.3)
    m.mix(went, w, [i for i in range(N) if i not in FINGERS_OF["L"] + FINGERS_OF["R"]])
    low = t < R_FLIP + leaves - 0.05
    f2 = m.feet()
    m.set_feet({s: f2[s].mix(f0[s].mix(f1[s], w), low * 1.0) for s in "LR"})
    # he catches himself with half a step, looks at his feet, can hardly believe it and comes back to us
    down = R_FLIP + lands
    i, here = m.frame(down + 0.16), m.feet()
    spot_ = {s: here[s].pick([i] * m.n) for s in "LR"}
    after = idle(who, 16.0, R_END)
    after.hip = after.hip - after.hip[i] * [1, 0, 1]
    mid = lambda f: np.stack([(f["L"].x + f["R"].x) / 2, 0 * t, (f["L"].z + f["R"].z) / 2 - 0.07], -1)
    there = {s: f.pick([0] * m.n) for s, f in made("raul", True).feet().items()}
    for s, rows in (("L", ((0.20, 0.46, 0.24), (1.22, 1.55, None))), ("R", ((0.92, 1.30, None),))):
        for t0, t1, far in rows:
            goal = there[s] if far is None else spot_[s].pick([0] * m.n)
            if far:
                goal.z = goal.z + far
            u = np.clip((t - down - t0) / (t1 - t0), 0, 1)
            spot_[s] = spot_[s].mix(goal, u * u * (3 - 2 * u))
            spot_[s].lift = spot_[s].lift + (0.05 if far else 0.08) * np.sin(np.pi * u)
            spot_[s].pitch = spot_[s].pitch + 16 * np.sin(np.pi * u)
    way = mid(spot_)
    after.hip += np.stack([blur(way[:, 0], 5), 0 * t, blur(way[:, 2], 5)], -1)
    sunk = 1 - smooth(t, down + 0.3, down + 0.85)
    after.move(y=-0.02 - 0.05 * sunk).torso(nod=14 * sunk)
    m.mix(after, smooth(t, down + 0.14, down + 0.62), [i for i in range(N) if i not in FINGERS_OF["L"] + FINGERS_OF["R"]])
    m.set_feet({s: here[s].mix(spot_[s], t >= down + 0.16) for s in "LR"})
    off = pulse(m, down + 0.12, 0.25, 0.25, 0.3)  # arms out, or he falls
    for s, side in (("L", 1), ("R", -1)):
        m.reach(s, him_spot(m, 0.60 * side * k, (-0.10 - 0.10 * side) * k, 0.16), w=0.85 * off, elbow=(0.3 * side, -0.8, -0.5), fingers=(0.8 * side, 0.1, 0.5), palm=(0, -1, 0.2))
    m.look(yaw=m.c([(0, 0), (down + 0.55, 0), (down + 0.75, 6), (down + 1.0, 0), (10, 0)]), pitch=m.c([(0, 0), (down + 0.3, 20), (down + 0.55, 44), (down + 0.78, 44), (down + 1.0, 0), (10, 0)]), w=smooth(t, down + 0.2, down + 0.5) * (1 - smooth(t, down + 1.0, down + 1.2)))
    joy = smooth(t, down + 0.88, down + 1.25) * (1 - smooth(t, 9.5, 9.95))
    m.torso(nod=-9 * joy)
    m.look(pitch=-16 * joy, w=joy)
    m = into(m, made("raul", True), 0.6)
    for s, side in (("L", 1), ("R", -1)):
        m.reach(s, m.pos("Neck") + np.array([0.36 * side, 0.42, 0.08]) * k, w=joy, elbow=(side, -0.2, 0), fingers=(0.1 * side, 1, 0), palm=(-0.5 * side, 0, 0.9))
    for when, what in ((first, "slap"), (second, "slap"), (R_FLIP + leaves, "jump"), (down, "land"), (down + 1.2, "end")):
        m.event(when, what)
    for i in range(99):  # the ends of its swings
        when = R_JIG[0] + (i + 0.5) * SHAKE / 2
        if when < 5.2:
            m.event(when, "shake")
    return m


# ---------------------------------------------------------------- building
MAKE = {"everett": everett, "ruby": partial(shared, "ruby"), "della": partial(shared, "della"), "nathan": nathan, "jonathan": jonathan, "billy": billy, "raul": raul}
WITH = {"everett": ("everett", "ruby", "della")}
_made = {}


def made(name, loop):
    if (name, loop) not in _made:
        _made[name, loop] = MAKE[name](loop)
    return _made[name, loop]


def path(name, loop):
    return os.path.join(OUT, f"vs/{name}{'_loop' if loop else ''}.dfa" if name in ("ruby", "della") else f"{name}/party{'_loop' if loop else ''}.dfa")


def build(name):
    for loop in (True, False):
        t0 = time.time()
        m = made(name, loop).copy()
        m.events = list(made(name, loop).events)
        collarbones(m, hold=1.0)
        m.natural().calm_wrists(twist=88, bend=75, wrap=loop)  # no joint goes further than one does
        if not os.environ.get("DF_DRAFT"):
            m.off_body(wrap=loop)
        if loop:
            done = m
        else:
            m.mix(done.pick((np.arange(m.n) - (m.n - 1)) % (done.n - 1)), smooth(m.t, m.seconds - 0.2, m.seconds))
        out = path(name, loop)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        m.save(out, FPS, loop)
        print(f"{os.path.relpath(out, OUT):26s} {m.seconds:5.2f} s, {len(m.events)} events, {time.time() - t0:.1f} s", flush=True)


if __name__ == "__main__":
    wanted = sys.argv[1:] or ["everett", "nathan", "jonathan", "billy", "raul"]
    for name in [x for w in wanted for x in WITH.get(w, (w,))]:
        build(name)
    if not sys.argv[1:]:
        import versus

        versus.listing()
