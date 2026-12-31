"""Turns a described key pose into two solved bodies."""
import hashlib
import os
import pickle
import numpy as np
from flesh import settle
from people import DEMO, J, NJ, man, dfio
from solver import DEG, NV, WHO, Solver, looseness
from poses import FACING, Aim, Put, axes, closed, rx, ry, rz, facing, shape, sole


class Pose:
    """root (2,3), R (2,23,3,3) aligned turns, hands {(man, side): shape name}, holds (the words that made it)."""
    def __init__(self, root, R, hands=None, holds=()):
        self.root, self.R, self.hands, self.holds, self.soft, self.cost, self.notes = np.asarray(root, float), np.asarray(R,
            float), dict(hands or {}), list(holds), {}, 0.0, []
        self.via = False
    def but(self, *words, drop=(), hands=None, soft=None, loose=1.0, base=None, **k):
        """The same pose with some words changed: a new word replaces the old one for that part of the body
        (and a new hand or forearm frees the rest of that arm, a new foot frees the knee). drop: parts that let go."""
        new = flat(words)
        gone = {h.slot for h in new} | set([drop] if isinstance(drop, str) else drop)
        gone |= {g[:-4] + x for g in gone if g.endswith(" hand") for x in ("elbow", "forearm")} | {g[:-4] + "knee" for g in gone
            if g.endswith(" foot")} | {g[:-7] + x for g in gone if g.endswith(" forearm") for x in ("hand", "elbow")}
        return solve([h for h in self.holds if h.slot not in gone] + new, base or self, {**self.hands, **grips(hands)}, {**self.soft, **(soft or {})},
            loose, **k)
    def like(self, other, *limbs):
        """The same pose with some limbs bent as in another one ("boone L arm"). Meant as a start (base) when a limb would otherwise settle
        the wrong way round."""
        from clip import pick
        p = Pose(self.root, self.R.copy(), self.hands, self.holds); p.soft = self.soft
        for i, j in pick(limbs): p.R[i, j] = other.R[i, j]
        return p
    def mirror(self):
        """The same two bodies seen in a mirror (left and right change places), without holds. Also meant as a start, so that both sides of
        a move look alike."""
        flip = np.array([-1.0, 1, 1])
        other = [J[n.replace("L ", "R ") if n[:2] == "L " else n.replace("R ", "L ") if n[:2] == "R " else n] for n in J]
        return Pose(self.root * flip, self.R[:, other] * flip[:, None] * flip, {(w, "R" if s == "L" else "L"): h for (w, s), h in self.hands.items()})
    def moved(self, x=0, z=0):
        """The same pose seen from an anchor that has moved."""
        d = np.array([x, 0, z], float); p = Pose(self.root + d, self.R, self.hands, [shift(h, d) for h in self.holds]); p.soft = self.soft; return p


def flat(words): return [h for w in words for h in (w if isinstance(w, list) else [w])]
def grips(hands):
    """'boone L': 'fist' or ('boone', 'L'): 'fist' -> the latter."""
    return {(tuple(k.split()) if isinstance(k, str) else k): v for k, v in (hands or {}).items()}
def shift(h, d):
    import copy
    if not hasattr(h, "p") or not isinstance(h.p, np.ndarray): return h
    c = copy.copy(h); c.p = h.p + d; return c


def bend(m, name, flex=0, side=0, turn=0):
    """A joint turn in a doctor's words: flex (elbow, knee, hip: folding), side (away from the body), turn (about the bone)."""
    k = 1 if name[0] == "L" else -1
    if name.endswith("Forearm"): x, y, z = axes(m, name); from solver import exp; return exp(-z * flex * DEG) @ exp(x * turn * DEG)
    if name.endswith("Calf"): x, y, z = axes(m, name); from solver import exp; return exp(-z * flex * DEG)
    if name.endswith("Thigh"): return rx(-flex) @ rz(side * k) @ ry(turn * k)
    return rx(flex) @ rz(side * k) @ ry(turn * k)


def standing(gap=1.3):
    """Both men upright, hands half up, facing each other `gap` apart: where every search starts."""
    root, R = np.zeros((2, 3)), np.tile(np.eye(3), (2, NJ, 1, 1))
    for i, w in enumerate(WHO):
        m = man(w); root[i] = [0, m.hip_height - .05, 0 if i == 0 else gap]; R[i, 0] = ry(FACING[w])
        for s in "LR":
            R[i, J[f"{s} UpperArm"]] = rx(-25)
            R[i, J[f"{s} Forearm"]] = bend(m, f"{s} Forearm", 60)
            R[i, J[f"{s} Thigh"]] = bend(m, f"{s} Thigh", 14, 4)
            R[i, J[f"{s} Calf"]] = bend(m, f"{s} Calf", 22)
            R[i, J[f"{s} Foot"]] = rx(-8)
    return Pose(root, R)


def from_clip(who, name, frame=0):
    """One man's pose out of a finished clip (assets/anim/<name>.dfa): hips and joint turns the way this tool keeps them."""
    m = man(who); c = dfio.Clip.load(os.path.join(DEMO, "assets/anim", name + ".dfa")); q = c.rot[frame].astype(float); W = np.zeros((NJ, 4))
    for i in range(NJ): p = m.mesh.parent[i]; W[i] = q[i] if p < 0 else dfio.qmul(W[p], q[i])
    D = np.stack([quat_to_mat(dfio.qmul(W[i], dfio.qinv(m.bind_q[i]))) for i in range(NJ)])
    R = np.stack([D[i] if i == 0 else D[m.rot_parent[i]].T @ D[i] for i in range(NJ)])
    return c.hip[frame].astype(float) * m.hip_height, R


def quat_to_mat(q):
    x, y, z, w = q / np.linalg.norm(q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)],
        [2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], [2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)]])


def planted(who, i, root, R):
    """Holds that keep both feet exactly where they are in a pose."""
    m = man(who); X, D = m.fk(root[None], R[None]); out = []
    for s in "LR":
        heel, ball, toe, f = sole(who, s); j = J[f"{s} Foot"]
        for n, o in (("ball", ball), ("heel", heel)):
            out.append(Put(who, f"{s} Foot", o, X[0, j] + D[0, j] @ o, name=f"{who} {s} foot {n}", lasting=True))
        out.append(Aim(who, f"{s} Foot", (1, 0, 0), D[0, j] @ np.array([1.0, 0, 0]), .8, f"{who} {s} foot level", True))
    return out


def lying_mount():
    """Truck on his back, Boone kneeling astride: the start for everything on the ground."""
    p = standing(); m = man("truck"); p.root[1] = [0, .17, -.10]; p.R[1, 0] = facing("truck", 0, -90)
    for s in "LR":
        p.R[1, J[f"{s} Thigh"]] = bend(m, f"{s} Thigh", 40, 12)
        p.R[1, J[f"{s} Calf"]] = bend(m, f"{s} Calf", 85)
        p.R[1, J[f"{s} UpperArm"]] = rx(-85)
        p.R[1, J[f"{s} Forearm"]] = bend(m, f"{s} Forearm", 75)
    m = man("boone"); p.root[0] = [0, .50, 0]; p.R[0, 0] = np.eye(3)
    for s in "LR": p.R[0, J[f"{s} Thigh"]] = bend(m, f"{s} Thigh", 50, 42); p.R[0, J[f"{s} Calf"]] = bend(m, f"{s} Calf", 95)
    return p


WRIST = 6                                                                             # how much stiffer wrists are when only one limb may move
def solve(words, base, hands=None, soft=None, loose=1.0, steps=60, hits=True, free=None):
    """words: list of holds for both men. base: the pose to start from and stay near. free: the only limbs that may move ("boone L arm").
    Returns a Pose."""
    words = flat(words); held = {**base.hands, **grips(hands)}; out = Pose(base.root, base.R, held, words); out.soft = dict(soft or {})
    for h in words: h.w = None; h.off = None
    keep = remembered(words, base, held, soft, loose, steps, hits, *([free, WRIST] if free else []))
    if keep and os.path.exists(keep): out.root, out.R, out.cost, out.notes = pickle.load(open(keep, "rb")); return out
    S = Solver(base.root[None], base.R[None])
    S.w_ref[..., :3] = 1 / (.25 * loose)
    S.w_ref[..., 3:] = np.repeat(1 / (looseness() * loose), 3)
    S.soft = out.soft
    S.tasks = words
    S.w_limit = 45.0
    if free:
        from clip import pick
        stay = np.ones((2, NV), bool)
        for i, j in pick(free): stay[i, 3 + 3 * j if j else 0:6 + 3 * j] = False
        # and a wrist should not bend only to reach a spot
        S.w_ref[:, stay] = 3e3
        hands = [3 * J[f"{s} Hand"] + d for s in "LR" for d in (3, 4, 5)]
        S.w_ref[:, :, hands] *= WRIST
    for i, w in enumerate(WHO):
        for s in "LR": S.sink[i][:, man(w).gp_tip[s]] = .004 + closed(held.get((w, s), "easy"))
    # First the big shapes with bodies free to pass through each other, then the same again as solid flesh.
    full = S.w_hit; S.use_hits = False; S.run(steps // 3, damp=1e-2); S.use_hits = hits
    for part in (.06, .25, 1.0): S.w_hit = full * part; S.run(steps // 2, damp=1e-2)
    # and last with the real skin
    if hits:
        settle(S, {w: {s: one(held.get((w, s), "easy")) for s in "LR"} for w in WHO}, lambda w, s: grips_on(words, w, s), rounds=5, steps=10)
    root, R, _, _ = S.result(); out.root, out.R, out.cost = root[0], R[0], S.cost; out.notes = report(S, words)
    if keep: pickle.dump((out.root, out.R, out.cost, out.notes), open(keep + f".{os.getpid()}", "wb")); os.replace(keep + f".{os.getpid()}", keep)
    return out


# 1 if this hand holds or leans on something
def grips_on(words, who, side):
    return np.array([float(any(h.slot == f"{who} {side} hand" and h.lasting for h in words))])
def one(name): curl, swing = shape(name); return curl[None], np.array([swing])                                  # a hand shape for a single frame


_stamp = b""
def remembered(words, base, *rest):
    """Where the answer to exactly this question is kept, if the folder GRAPPLE_CACHE is set. Saves solving the same pose again and again
    while working."""
    global _stamp; folder = os.environ.get("GRAPPLE_CACHE")
    if not folder: return None
    if not _stamp:
        here = os.path.dirname(os.path.abspath(__file__))
        files = [os.path.join(here, f) for f in ("people.py", "solver.py", "poses.py", "flesh.py")] + [os.path.join(DEMO, "assets/characters", w
            + ".dfm") for w in WHO]
        for f in files: _stamp = hashlib.sha1(_stamp + open(f, "rb").read()).digest()
    os.makedirs(folder, exist_ok=True)
    plain = lambda v: v.tobytes() if isinstance(v, np.ndarray) else tuple(map(plain, v)) if isinstance(v, (tuple, list)) else v
    said = [(type(h).__name__, [(a, plain(v)) for a, v in sorted(h.__dict__.items())]) for h in words]
    return os.path.join(folder, hashlib.sha1(_stamp
        + repr((said, plain(base.root), plain(base.R), [sorted(r.items()) if isinstance(r, dict) else r for r in rest])).encode()).hexdigest())


def report(S, words):
    """What the solve could not satisfy, in plain numbers."""
    k = S.kin(S.e); gap, s, t, n = S.hits(k); deep = gap[0] + S.allow()[0]; A, Bb = S.pairs; out = []
    for h in words:
        if hasattr(h, "error"):
            e = float(h.error(k, S)[0])
            if e > .015: out.append(f"{h.name} off by {e*100:.1f} cm")
    for q in np.argsort(deep)[:4]:
        if deep[q] < -.004:
            a, b = A[q], Bb[q]
            out.append(f"{WHO[a[0]]} {S.men[a[0]].cap_names[a[1]]} into {WHO[b[0]]} {S.men[b[0]].cap_names[b[1]]} {-gap[0, q]*100:.1f} cm")
    for i, w in enumerate(WHO):
        js, over, _ = S.past(k, i)
        over = np.abs(over[0]).max(1) / DEG
        names = list(J)
        out += [f"{w} {names[j]} {v:.0f} degrees past its limit" for j, v in zip(js, over) if v > 6]
    return out
