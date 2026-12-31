"""From key poses to a finished clip.

1. in between the keys every joint follows a smooth curve (each limb may have its own keys, so arms can be late);
2. weight is added: falls accelerate, heads and hands trail and overshoot, thuds ripple, men breathe and tremble;
3. the solver goes over the whole clip once more, so that grips hold, planted feet stay put and nobody sinks into anybody.
"""
import os
import numpy as np
from people import DEMO, J, NJ, man
from solver import DEG, NV, WHO, Solver, exp, left_jac_inv, log, looseness
from poses import Hold, Look, Put, Touch, sole
from flesh import settle
from keypose import Pose, solve
from poses import shape
import dfio

OUT = os.path.join(DEMO, "assets/anim/pair")
PARTS = {"hips": ("Bip01", "Pelvis"), "trunk": ("Spine", "Spine1", "Spine2"), "head": ("Neck", "Head"),
    **{f"{s} arm": (f"{s} Clavicle", f"{s} UpperArm", f"{s} Forearm", f"{s} Hand") for s in "LR"},
    **{f"{s} leg": (f"{s} Thigh", f"{s} Calf", f"{s} Foot", f"{s} Toe0") for s in "LR"}, **{f"{s} foot": (f"{s} Foot", f"{s} Toe0") for s in "LR"}}
PARTS["arms"] = PARTS["L arm"] + PARTS["R arm"]
PARTS["legs"] = PARTS["L leg"] + PARTS["R leg"]
PARTS["body"] = PARTS["hips"] + PARTS["trunk"] + PARTS["head"]
PARTS["all"] = tuple(J)
smooth = lambda x: (lambda t: t * t * (3 - 2 * t))(np.clip(x, 0, 1))


def pick(only):
    """'truck arms', ('boone L arm', 'boone head') or 'not boone L arm' (all the rest) -> set of (man, joint)."""
    everything = {(i, j) for i in range(2) for j in range(NJ)}
    if only is None: return everything
    if isinstance(only, str) and only.startswith("not "): return everything - pick(only[4:])
    out = set()
    for o in ([only] if isinstance(only, str) else only):
        who, _, part = o.partition(" ")
        out |= {(WHO.index(who), J[n]) for n in PARTS[part or "all"]}
    return out


def tangents(T, V, fin, fout):
    """Speeds through each key: gentle where the motion turns round, never overshooting by accident. V (n-1,3) are the average speeds between keys."""
    n = len(T); m = np.zeros((n, 3)); h = np.diff(T)
    for k in range(1, n - 1):
        a, b, w1, w2 = V[k - 1], V[k], 2 * h[k] + h[k - 1], h[k] + 2 * h[k - 1]
        same = a * b > 0
        m[k] = np.where(same, (w1 + w2) / (w1 / np.where(same, a, 1) + w2 / np.where(same, b, 1)), 0)
    return np.stack([m * fin[:, None], m * fout[:, None]])


def hermite(s, p1, m0, m1): return ((s**3 - 2 * s**2 + s)[:, None] * m0 + (3 * s**2 - 2 * s**3)[:, None] * p1 + (s**3 - s**2)[:, None] * m1)


class Clip:
    def __init__(self, name, frames, loop=False):
        self.name, self.F, self.loop = name, frames, loop
        self.keys, self.hand_keys, self.events, self.falls, self.steps = [], [], [], [], {}
        self.breaths, self.shakes, self.thuds, self.extra, self.fast, self.soft, self.trail_k = [], [], [], [], [], {}, 1.0

    # ------------------------------------------------------------ writing it down
    def key(self, f, pose, flow=1.0, only=None):
        """A key pose at frame f. flow: 0 = come to rest here, 1 = pass through, (in, out) for a hit such as (2, .2). only: limbs this key is for."""
        self.keys.append((f, pose, flow if isinstance(flow, tuple) else (flow, flow), pick(only))); return self
    def via(self, f, limbs, *words, flow=1.0, hands=None):
        """A waypoint: at frame f these limbs are led round a body instead of through it. All the rest stays as the keys given so far have it."""
        root, R = self.curves(); shapes = {}
        for a, p, _, on in self.sorted:
            if a <= f: shapes.update({(w, s): n for (w, s), n in p.hands.items() if (WHO.index(w), J[f"{s} Hand"]) in on})
        p = solve(words, Pose(root[f], R[f], shapes), hands, loose=1.6, free=limbs); p.via = True; return self.key(f, p, flow, limbs)
    def event(self, name, f): self.events.append((f / 60, name)); return self
    def fall(self, who, a, b): self.falls.append((WHO.index(who), a, b)); return self
    def step(self, who, side, a, b, lift=.07): self.steps.setdefault((who, side), []).append((a, b, lift)); return self
    def breathe(self, who, seconds, depth=1.0, phase=0.0): self.breaths.append((WHO.index(who), seconds, depth, phase)); return self
    def shake(self, who, part, a, b, degrees=.5, hz=7): self.shakes.append((who, part, a, b, degrees, hz)); return self
    def thud(self, who, f, turn, parts=("trunk", "head", "arms")): self.thuds.append((WHO.index(who), f, np.asarray(turn, float), parts)); return self
    def sharp(self, a, b, who="boone", ease=.2):
        """A blow or a flick from frame a to b: here the solver may change its mind quickly, so that a correction at the end of it does
        not eat up the wind-up before it, and a hand or an elbow takes hold only when it is there."""
        self.fast.append((WHO.index(who), a, b, ease)); return self
    def hold(self, a, b, *words, ramp=3):
        """Extra holds from frame a to b, whatever the keys say."""
        for w in words:
            for h in (w if isinstance(w, list) else [w]): self.extra.append((h, a, b, ramp))
        return self
    def hand(self, who, side, f, name): self.hand_keys.append((who, side, f, name)); return self

    # ------------------------------------------------------------ 1. between the keys
    def curves(self):
        F, f = self.F, np.arange(self.F + 1, dtype=float)
        root, R = np.zeros((F + 1, 2, 3)), np.zeros((F + 1, 2, NJ, 3, 3))
        keys = sorted(self.keys, key=lambda k: k[0])
        self.sorted = keys
        late = {"Head": 1.6, "Neck": .8, "Hand": 1.4, "Forearm": .6, "Spine2": .4, "Clavicle": .5}
        win = smooth(f / 6) * smooth((F - f) / 9) * self.trail_k
        for i in range(2):
            for j, name in enumerate(J):
                ks = [k for k in keys if (i, j) in k[3]]
                T = np.array([k[0] for k in ks], float)
                fin, fout = np.array([k[2][0] for k in ks], float), np.array([k[2][1] for k in ks], float)
                K = np.stack([k[1].R[i, j] for k in ks])
                t = f - late.get(name.split()[-1], 0) * win
                W = log(np.swapaxes(K[:-1], -1, -2) @ K[1:])
                h = np.diff(T)
                mi, mo = tangents(T, W / h[:, None], fin, fout)
                R[:, i, j] = K[-1]
                for n in range(len(ks) - 1):
                    r = (t >= T[n]) & (t <= T[n + 1])
                    s = (t[r] - T[n]) / h[n]
                    R[r, i, j] = K[n] @ exp(hermite(s, W[n], mo[n] * h[n], (left_jac_inv(-W[n]) @ mi[n + 1]) * h[n]))
                if j == 0:
                    P = np.stack([k[1].root[i] for k in ks])
                    d = np.diff(P, axis=0)
                    mi, mo = tangents(T, d / h[:, None], fin, fout)
                    root[:, i] = P[-1]
                    for n in range(len(ks) - 1):
                        r = (f >= T[n]) & (f <= T[n + 1])
                        s = (f[r] - T[n]) / h[n]
                        root[r, i] = P[n] + hermite(s, d[n], mo[n] * h[n], mi[n + 1] * h[n])
        for i, a, b in self.falls:
            y0, y1 = root[a, i, 1], root[b, i, 1]
            t = (f[a:b + 1] - a) / 60
            L = (b - a) / 60
            v = (y1 - y0 + 4.905 * L * L) / L
            root[a:b + 1, i, 1] = y0 + v * t - 4.905 * t * t
        return root, R

    def fingers(self):
        F = self.F; f = np.arange(F + 1, dtype=float); out = {}
        for i, w in enumerate(WHO):
            out[w] = {}
            for s in "LR":
                grips = lambda p: any(isinstance(h, Touch) and h.slot == f"{w} {s} hand" for h in p.holds)
                ks = [(k[0], k[1].hands.get((w, s), "easy"), grips(k[1])) for k in self.sorted if (i, J[f"{s} Hand"]) in k[3]]
                ks += [(b, n, False) for a, c, b, n in self.hand_keys if (a, c) == (w, s)]
                ks = sorted(ks)
                C, sw = shape(ks[0][1])
                curl, swing = np.tile(C, (F + 1, 1)), np.full(F + 1, sw)
                for (a, n0, g0), (b, n1, g1) in zip(ks[:-1], ks[1:]):
                    if n0 == n1: r = f >= b; c, q = shape(n1); curl[r] = c; swing[r] = q; continue
                    # a hand opens before it leaves, and closes when it arrives
                    leaves = g0 and not g1
                    w8 = min(b - a, 4 if leaves else 9)
                    start = a - 1 if leaves and a else b - w8 if not leaves else a
                    (c0, q0), (c1, q1) = shape(n0), shape(n1)
                    u = smooth((f - start) / max(w8, 1))
                    r = f >= min(a, start)
                    stag = np.repeat(np.array([0, 0, .6, 1.2, 1.8]), 3) if w8 > 5 else np.zeros(15)
                    U = smooth((f[:, None] - start - stag) / max(w8 - 1.8, 1))
                    curl[r] = (c0 + (c1 - c0) * U)[r]
                    swing[r] = (q0 + (q1 - q0) * u)[r]
                out[w][s] = (curl, swing)
        return out

    # ------------------------------------------------------------ 2. weight and life
    def alive(self, root, R):
        F = self.F
        f = np.arange(F + 1)
        win = smooth(f / 5) * smooth((F - f) / 8) if not self.loop else np.ones(F + 1)
        rng = np.random.default_rng(sum(map(ord, self.name)))
        add = np.zeros((F + 1, 2, NJ, 3))
        for i, sec, depth, ph in self.breaths:
            u = 2 * np.pi * (f / 60 / sec + ph); a = (.5 - .5 * np.cos(u)) ** .8 * depth * DEG; a = a - a[0] if self.loop else a * win
            for n, ax, k in (("Spine1", 0, -1.3), ("Spine2", 0, -2.6), ("Neck", 0, 1.6), ("Head", 0, 1.2), ("L Clavicle", 2, 2.6),
                ("R Clavicle", 2, -2.6), ("L Clavicle", 1, .8), ("R Clavicle", 1, -.8)):
                add[:, i, J[n], ax] += a * k
        for who, part, a, b, deg, hz in self.shakes:
            env = smooth((f - a) / 6) * smooth((b - f) / 6)
            for i, j in pick(f"{who} {part}"):
                for ax in range(3):
                    c = max(round(hz * F / 60 * rng.uniform(.75, 1.25)), 1) if self.loop else hz * F / 60 * rng.uniform(.75, 1.25)
                    d = c * rng.uniform(1.6, 2.1)
                    d = round(d) if self.loop else d
                    add[:, i, j, ax] += env * deg * DEG * (np.sin(2 * np.pi * (c * f / F + rng.uniform()))
                        + .5 * np.sin(2 * np.pi * (d * f / F + rng.uniform()))) * rng.uniform(.4, 1)
        for i, f0, turn, parts in self.thuds:
            for part, k, hz, dmp, late in (("trunk", .45, 5.0, .34, 0), ("head", 1.0, 4.2, .30, 1.5), ("arms", .6, 5.5, .36, 1)):
                if part not in parts: continue
                t = np.maximum(f - f0 - late, 0) / 60
                w = 2 * np.pi * hz
                y = np.exp(-dmp * w * t) * np.sin(w * np.sqrt(1 - dmp * dmp) * t) * smooth((F - f) / 10)
                for n in PARTS[part]:
                    if n.split()[-1] in ("Spine2", "Head", "Neck", "Clavicle", "UpperArm", "Forearm"): add[:, i, J[n]] += y[:, None] * turn * DEG * k
        return root, exp(add) @ R

    # ------------------------------------------------------------ 3. contact
    def holds(self):
        """Every hold in the keys, with how strong it is in each frame."""
        F = self.F; f = np.arange(F + 1); out = []
        def same(a, b):
            if a is b: return True
            if type(a) is not type(b) or a.name != b.name: return False
            if isinstance(a, Touch): return True
            if hasattr(a, "p"): return np.allclose(a.p, b.p, atol=.004) and np.allclose(a.o, b.o)
            return hasattr(a, "to") and np.allclose(a.to, b.to, atol=.03)
        for who_part in {h.slot for _, p, _, _ in self.sorted for h in p.holds if h.lasting}:
            i = WHO.index(who_part.split()[0])
            joints = slot_joints(who_part)
            ks = [(a, p) for a, p, _, on in self.sorted if not joints or any((i, j) in on for j in joints)]
            runs = []
            for n, (a, p) in enumerate(ks):
                for h in [h for h in p.holds if h.slot == who_part and h.lasting]:
                    r = next((r for r in runs if r[2] == n - 1 and same(r[0], h)), None)
                    if r: r[1][1] = a; r[2] = n; r[0] = h
                    else: runs.append([h, [a, a], n])
            for h, (a, b), n in runs:
                on, off = (2 if any(m == i and s <= t <= e for m, s, e, _ in self.fast) else 4 for t in (a, b))
                out.append((h, np.where(f < a, smooth(1 - (a - f) / on), 1) * np.where(f > b, smooth(1 - (f - b) / off), 1)))
        # Feet that move from one spot to another take a real step.
        for i, who in enumerate(WHO):
            for s in "LR":
                ks = [(a, p) for a, p, _, on in self.sorted if (i, J[f"{s} Foot"]) in on]
                given = sorted(self.steps.get((who, s), []))
                balls = lambda p: next((h for h in p.holds if h.name == f"{who} {s} foot ball"), None)
                for (a, p), (b, q) in zip(ks[:-1], ks[1:]):
                    x, y = balls(p), balls(q)
                    if x is None or y is None or b - a < 3 or np.linalg.norm((x.p - y.p)[[0, 2]]) < .02: continue
                    g = next((g for g in given if a <= g[0] and g[1] <= b), None)
                    s0, s1, lift = g or (a + .12 * (b - a), b - .06 * (b - a), min(.03 + .12 * np.linalg.norm(x.p - y.p), .11))
                    u = smooth((f - s0) / (s1 - s0))
                    A, Z = foot_at(p, i, s), foot_at(q, i, s)
                    path = A + (Z - A) * u[:, None]
                    path[:, 1] += lift * np.sin(np.pi * np.clip((f - s0) / (s1 - s0), 0, 1))
                    w = smooth((f - a) / 2) * smooth((b - f) / 2) * ((f >= a) & (f <= b))
                    h = Put(who, f"{s} Foot", (0, 0, 0), path, .8, name=f"{who} {s} step")
                    h.slot = f"{who} {s} foot"
                    out.append((h, w))
                    for o, w2 in out:  # the old spot lets go when the foot leaves, the new one takes hold when it lands
                        if o.slot == f"{who} {s} foot" and o is not h and o.lasting:
                            if any(o is z for z in p.holds) and not any(same(o, z) for z in q.holds):
                                w2[(f > a) & (f <= s0)] = 1
                                w2[(f > s0) & (f <= b)] = 0
                            if any(o is z for z in q.holds) and not any(same(o, z) for z in p.holds):
                                w2[(f >= s1) & (f < b)] = 1
                                w2[(f < s1) & (f >= a)] = 0
        for h, a, b, ramp in self.extra:
            out.append((h, np.where(f < a, smooth(1 - (a - f) / ramp), 1) * np.where(f > b, smooth(1 - (f - b) / ramp), 1)))
        # A hold is met in the clip exactly as well as in its key poses (a palm that rests 2 cm off stays 2 cm off), blended from key to key.
        import copy
        done = []; K, kk = self.as_solved()
        for h, w in out:
            h = copy.copy(h)
            h.w = w
            at = [(a, n) for n, (a, p, _, _) in enumerate(self.sorted) if w[a] > .99 and h.lasting and any(h2 is h or same(h2, h) for h2 in p.holds)]
            vals = [(a, h.miss(kk, K, n)) for a, n in at]
            if vals and vals[0][1] is not None:
                t, v = np.array([a for a, _ in vals], float), np.stack([m for _, m in vals])
                h.off = h.between(f, t, v)
            done.append(h)
        return done
    def as_solved(self):
        """The key poses just as they were solved, one after the other: breathing, trembling and trailing have not moved anything yet."""
        P = [p for _, p, _, _ in self.sorted]; K = Solver(np.stack([p.root for p in P]), np.stack([p.R for p in P])); return K, K.kin(K.e)
    def leeway(self):
        """Skin that is pressed in or dug in at a key pose may be so on the way to and from it as well."""
        S = self.S
        K, k = self.as_solved()
        f = np.arange(self.F + 1, dtype=float)
        whole = np.array([not p.via for _, p, _, _ in self.sorted])
        at = np.array([a for a, _, _, _ in self.sorted])
        T = np.unique(at[whole])
        # v: one row per key pose; waypoints do not count, only their limb was posed
        over = lambda v: np.stack([np.interp(f, T, c) for c in np.stack([v[whole & (at == t)].max(0) for t in T], 1)], 1)
        S.room = np.maximum(S.allow(), over(np.maximum(-K.hits(k)[0], 0)) + .001)
        for i, w in enumerate(WHO):
            S.sink[i] = np.maximum(.004, over(np.maximum(-K.low(k, i), 0)) + .001)
            for s in "LR": S.sink[i][:, man(w).gp_tip[s]] += np.clip(self.hands[w][s][0][:, 3:].mean(1) / DEG - 12, 0, 60)[:, None] / 60 * .3
            past = np.abs(K.past(k, i)[1]); S.give[i] = over(past.reshape(len(past), -1)).reshape((len(f),) + past.shape[1:]) + .01

    def build(self, steps=14, say=False):
        root, R = self.curves(); self.hands = self.fingers(); root, R = self.alive(root, R); F = self.F; self.ref = root.copy(), R.copy()
        S = self.S = Solver(root, R)
        S.soft = {a: b for _, p, _, _ in self.sorted for a, b in p.soft.items()} | self.soft
        S.tasks = self.holds()
        self.leeway()
        S.w_ref[..., :3] = 1 / .10
        S.w_ref[..., 3:] = np.repeat(3 / looseness(), 3)      # close to the curves: only what has to give way for a grip or a body does
        S.w_smooth[..., :3] = 1 / .0025
        S.w_smooth[..., 3:] = 1 / .014
        S.w_ref[[0, F]] = 3e3; S.w_hit *= .8
        for i, f, r in [(i, f, 0) for i, f0, _, _ in self.thuds for f in range(max(f0 - 2, 1), min(f0 + 4, F))]: S.w_smooth[f, i] *= .35
        for i, a, b, k in self.fast: S.w_smooth[a:b + 1, i] *= k
        # The first and last picture are the key pose itself, and the clip before or after holds still there as well: a correction has to
        # start and end as gently as if it had been nothing for one picture more.
        for f in (1, F - 1): S.w_ref[f] = np.hypot(S.w_ref[f], S.w_smooth[f])
        S.run(steps, damp=1e-3, tol=2e-3, say=say); held = {(w, s): self.holding(w, s) for w in WHO for s in "LR"}
        self.hands = settle(S, self.hands, lambda w, s: held[w, s], rounds=4, steps=3, every=1 if F < 60 else 2 if F < 200 else 3)
        self.root, self.R, self.X, self.D = S.result(); self.root[[0, F]], self.R[[0, F]] = root[[0, F]], R[[0, F]]; return self

    def holding(self, who, side):
        """How much this hand is holding or leaning on something, frame by frame."""
        out = np.zeros(self.F + 1)
        for h in self.S.tasks:
            if h.slot == f"{who} {side} hand" and h.lasting and h.w is not None and (isinstance(h, Touch) or h.name.endswith("hand")):
                out = np.maximum(out, h.w)
        return out

    def contacts(self):
        """Where skin should meet skin: (man, bone, other man, bone, frames), for every hand or limb that holds on to something."""
        return [(h.a[0], h.a[1], h.b[0], h.b[1], set(np.nonzero(h.w > .99)[0].tolist())) for h in self.S.tasks if isinstance(h, Touch)
            and h.w is not None]

    def past(self):
        """The joint that is farthest outside what a body can do: (degrees, name)."""
        k = self.S.kin(self.S.e); worst = (0.0, "")
        for i, w in enumerate(WHO):
            js, over, _ = self.S.past(k, i)
            a = np.abs(over).max(2) / DEG
            f, j = np.unravel_index(a.argmax(), a.shape)
            worst = max(worst, (float(a[f, j]), f"{w} {list(J)[js[j]]} at {f}"))
        return worst

    def save(self, folder=OUT):
        """Writes both files whole: first under another name, then moved into place."""
        from look import to_clip
        os.makedirs(folder, exist_ok=True); done = []
        for i, w in enumerate(WHO):
            c = to_clip(w, self.root[:, i], self.R[:, i], self.hands[w])
            c.loop = self.loop
            c.events = sorted(self.events)
            p = os.path.join(folder, f"{self.name}_{w[0]}.dfa")
            c.save(p + ".new")
            os.replace(p + ".new", p)
            done.append(c)
        return done


def foot_at(p, i, s): X, _ = man(WHO[i]).fk(p.root[i][None], p.R[i][None]); return X[0, J[f"{s} Foot"]]
def slot_joints(slot):
    """Which joints must be keyed for a hold to count."""
    who, _, part = slot.partition(" "); s = part[0] if part[:2] in ("L ", "R ") else ""
    if not s: return [J["Head"]] if part == "head" else [J["Bip01"]] if part == "hips" else [J["Spine2"]] if part == "chest" else [J["Bip01"]]
    return [J[f"{s} Foot"]] if part[2:] in ("foot", "knee") else [J[f"{s} Hand"]] if part[2:] in ("hand", "elbow") else [J["Bip01"]]
