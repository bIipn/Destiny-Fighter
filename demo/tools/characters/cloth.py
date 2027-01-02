"""Cloth that really hangs: shawls, towels, aprons, skirts.

A piece is a net of points, rows down and columns across. Its cut (where each point lies when the piece is spread out on a table) gives the lengths. The net falls
over the body in a pose from one of the crowd's own clips, slides, folds and comes to rest. Then it is carried back into the rest pose of the avatar and
takes the bone weights of what it lies on. Everything at original avatar size.
"""
import os

import numba
import numpy as np
from scipy.spatial import cKDTree

import mesh as mx
import paint as pt
import props
from mesh import dfio
from person import KINDS


@numba.njit(cache=True)
def _pull(x, free, a, b, rest, stiff, short, rounds):
    """Bring all pairs back to their lengths, one after the other. short: pairs that only push apart, which keeps folds from getting too sharp."""
    for _ in range(rounds):
        for k in range(len(a)):
            i, j = a[k], b[k]; s = free[i] + free[j]
            if s == 0: continue
            d0, d1, d2 = x[j, 0] - x[i, 0], x[j, 1] - x[i, 1], x[j, 2] - x[i, 2]; l = np.sqrt(d0 * d0 + d1 * d1 + d2 * d2); e = l - rest[k]
            if l < 1e-9 or (short[k] and e > 0): continue
            f = stiff[k] * e / (l * s); u, v = f * free[i], f * free[j]; x[i, 0] += u * d0; x[i, 1] += u * d1; x[i, 2] += u * d2; x[j, 0] -= v * d0; x[j, 1] -= v * d1; x[j, 2] -= v * d2


class Body:
    """A person held still in a moment of a clip, as a cloud of points on his skin and clothes, each with its direction outward and its bone weights."""
    def __init__(self, p, clip=None, at=0.0, arms=True, count=60000, seed=1, only=None):
        """clip, at: the moment (seconds); without a clip he stands as the avatar was made, arms half raised. arms=False: the cloth passes through them. only: one kind of clothes, such as "legs": nothing else holds the cloth."""
        m = p.m; P, Q = m.bind_world()
        if clip: c = dfio.Clip.load(os.path.join(mx.HERE, "../../assets/anim/crowd", clip + ".dfa")); f = min(int(at * c.fps), len(c.rot) - 1); P, Q = dfio.fk(m, c.hip[f:f + 1], c.rot[f:f + 1])
        self.bones = np.einsum("bij,bjk->bik", dfio.to_mat(Q[0]), m.inv_bind); self.bones[:, :, 3] += P[0]; self.at = P[0]; T = np.concatenate([mx.tris(m, "_body").astype(int), mx.tris(m, "_head").astype(int)]) if only is None else mx.tris(m, "_body").astype(int)[p.kind == KINDS.index(only)]; T = T if arms else T[mx.weights(m)[T][:, :, [mx.B[b] for b in ARM]].sum(-1).mean(1) < 0.3]; q, n, w = m.verts["pos"].astype(float), mx.smooth_normals(m), mx.weights(m).astype(float); r = np.random.default_rng(seed); area = np.linalg.norm(np.cross(q[T[:, 1]] - q[T[:, 0]], q[T[:, 2]] - q[T[:, 0]]), axis=1); t = T[r.choice(len(T), count, p=area / area.sum())]; u, v = r.random(count), r.random(count); k = u + v > 1; u[k], v[k] = 1 - u[k], 1 - v[k]; b = np.stack([1 - u - v, u, v], 1)
        mid = lambda a: np.einsum("nk,nkj->nj", b, a[t]); q, n, w = mid(q), mx.unit(mid(n)), mid(w); out = mx.occlusion(m, q, n, 0.05, 24, skip=("_hair",)) > 0.40; self.w = w[out]; M = np.einsum("nb,bij->nij", self.w, self.bones); self.q = np.einsum("nij,nj->ni", M[:, :, :3], q[out]) + M[:, :, 3]; self.n = mx.unit(np.einsum("nij,nj->ni", M[:, :, :3], n[out])); self.tree = cKDTree(self.q)

    def bone(self, name): return self.at[mx.B[name]].copy()

    def outline(self, y, turns, reach=9.0, low=0.008):
        """How far the body reaches from its middle at one height, in each direction (0: ahead, a quarter turn: his left), as a string drawn tight round it; and that middle (x, z). reach: only this close to the spine, to leave out the arms."""
        s = self.q[np.abs(self.q[:, 1] - y) < low][:, [0, 2]]; s = s[np.abs(s[:, 0] - self.at[0, 0]) < reach]; c = (s.max(0) + s.min(0)) / 2; phi = np.radians(np.arange(0, 360, 5)); D = np.stack([np.sin(phi), np.cos(phi)], 1); h = ((s - c) @ D.T).max(0); d = np.angle(np.exp(1j * (np.asarray(turns)[:, None] - phi))); return np.where(np.abs(d) < 1.3, h / np.maximum(np.cos(d), 0.2), 9).min(1), c

    def hang(self, start, cut, closed=False, pins=None, thick=0.005, steps=500, rounds=14, bend=0.15, body=0.5, shear=0.6, grip=1.2, lead=(), apart=0.0, air=0.985, calm=0.6):
        """Let a net fall. start: where its points begin (rows, columns, xyz); cut: the same points spread out flat (rows, columns, 2); closed: the last column is sewn to the first, and cut needs one column more.
        pins: points that stay where they are (true or false for each); lead: (points, goal, first step, last step): hands that carry points to a place and then let go; bend: how stiff the cloth is, and body how much of that holds over a hand's breadth (0: it falls in small folds); grip: friction, 1 holds cloth on a slope of 45 degrees; apart: how near two layers may come."""
        R, C = start.shape[:2]; x = np.array(start, float).reshape(-1, 3); n = len(x); no = np.arange(n).reshape(R, C); flat = np.asarray(cut, float); A, B_, L, S, H = [], [], [], [], []
        def tie(di, dj, s, short):
            i, j = np.meshgrid(np.arange(R), np.arange(C), indexing="ij"); i2, j2 = i + di, j + dj; ok = (i2 < R) & (i2 >= 0) & (closed | ((j2 < C) & (j2 >= 0)))
            i, j, i2, j2 = i[ok], j[ok], i2[ok], j2[ok]; A.append(no[i, j % C]); B_.append(no[i2, j2 % C]); far = lambda a, b: np.linalg.norm(flat[a] - flat[b], axis=-1) if not closed else np.hypot(flat[a[0], 0, 1] - flat[b[0], 0, 1], (b[1] - a[1]) * (flat[a[0], -1, 0] + flat[b[0], -1, 0]) / 2 / C)
            L.append(far((i, j), (i2, j2))); S.append(np.full(len(i), s)); H.append(np.full(len(i), short))
        tie(0, 1, 1.0, False); tie(1, 0, 1.0, False); tie(1, 1, shear, False); tie(1, -1, shear, False); tie(0, 2, bend, True); tie(2, 0, bend, True); tie(0, 4, bend * body, True); tie(4, 0, bend * body, True)
        a, b, rest, stiff, short = (np.concatenate(v) for v in (A, B_, L, S, H)); free = np.ones(n) if pins is None else 1.0 - np.asarray(pins, float).ravel(); order = np.random.default_rng(3).permutation(len(a)); a, b, rest, stiff, short = a[order], b[order], rest[order], stiff[order].astype(float), short[order]; v = np.zeros((n, 3)); h = 1 / 90; home = x.copy()
        for step in range(steps):
            old = x.copy(); held = free.copy(); v[:, 1] -= 9.8 * h; v *= air if step < steps * calm else 0.90; x = x + np.clip(v, -2.5, 2.5) * h * free[:, None]
            for pick, goal, t0, t1 in lead:
                if t0 <= step <= t1: k = np.asarray(pick).ravel(); home[k] = old[k] if step == t0 else home[k]; f = (step - t0 + 1) / (t1 - t0 + 1); x[k] = old[k] + (np.asarray(goal, float).reshape(-1, 3) - old[k]) / max(t1 - step + 1, 1); held[k] = 0
            _pull(x, held, a, b, rest, stiff, short, rounds)
            if apart:
                two = cKDTree(x).query_pairs(apart, output_type="ndarray")
                if len(two): i, j = two.T; far = np.maximum(np.abs(i // C - j // C), np.abs(i % C - j % C)) > 2; i, j = i[far], j[far]; d = x[j] - x[i]; l = np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6); d = d / l * (apart - l) * 0.25; np.add.at(x, i, -d * held[i, None]); np.add.at(x, j, d * held[j, None])
            d, k = self.tree.query(x, k=5, distance_upper_bound=0.06); near = np.isfinite(d); k = np.where(near, k, 0); deep = ((x[:, None] - self.q[k]) * self.n[k]).sum(-1); push = np.where(near & (deep > -0.05), np.maximum(thick - deep, 0), 0); j = push.argmax(1); r = np.arange(n); push = push[r, j]; N = self.n[k[r, j]]; hit = (push > 0) & (held > 0); x[hit] += N[hit] * push[hit, None]; s = x[hit] - old[hit]; s -= N[hit] * (s * N[hit]).sum(1, keepdims=True); x[hit] -= s * np.minimum(grip * push[hit, None] / np.maximum(np.linalg.norm(s, axis=1, keepdims=True), 1e-9), 1); v = (x - old) / h
        return x.reshape(R, C, 3)

    def back(self, x, closed=False, near=0.030, spread=10, count=24, only=None):
        """Carry a net from the pose back to the avatar's rest pose. Every point takes the weights of the body around it, evened out over the cloth so that nothing tears. Returns places and the full table of weights. only: names of bones it may follow."""
        R, C = x.shape[:2]; q = x.reshape(-1, 3); d, k = self.tree.query(q, k=count); g = np.exp(-((d - d[:, :1]) / near) ** 2); g /= g.sum(1, keepdims=True); w = np.einsum("nk,nkb->nb", g, self.w[k])
        if only is not None: f = np.zeros(w.shape[1]); f[[mx.B[b] for b in only]] = 1; w = w * f + 1e-6 * f
        w = w.reshape(R, C, -1)
        for _ in range(spread):
            e = np.concatenate([w[:1], w, w[-1:]], 0); s = e[:-2] + e[2:]; e = np.concatenate([w[:, -1:], w, w[:, :1]] if closed else [w[:, :1], w, w[:, -1:]], 1); w = w * 0.5 + (s + e[:, :-2] + e[:, 2:]) * 0.125
        w = w.reshape(len(q), -1); top = np.argsort(-w, 1)[:, :4]; keep = np.zeros_like(w); np.put_along_axis(keep, top, np.take_along_axis(w, top, 1), 1); keep /= keep.sum(1, keepdims=True); M = np.einsum("nb,bij->nij", keep, self.bones); return np.linalg.solve(M[:, :, :3], (q - M[:, :, 3])[..., None])[..., 0].reshape(R, C, 3), keep


def _hem(a, closed=False):
    """The same net with one more line close to every free edge: the edge gets narrow and round, not one cell wide."""
    line = lambda a: np.concatenate([a[:1], a[:1] * 0.9 + a[1:2] * 0.1, a[1:-1], a[-2:-1] * 0.1 + a[-1:] * 0.9, a[-1:]], 0); a = line(a); return a if closed else line(a.swapaxes(0, 1)).swapaxes(0, 1)

def sheet(p, x, w, uv, part, pictures, closed=False, flip=False, thick=0.0, strips=1, **material):
    """Add a net (rows, columns) to the person as its own part, with its pictures. uv: texture place of every point, one column more if the net is closed. thick: a second layer this far behind the first, sewn to it along all free edges. strips: a closed net is long and low; its picture lies cut into this many strips, one under the other."""
    uv = np.asarray(uv, float); w = w.reshape(*x.shape[:2], -1)
    if closed: x, w = (np.concatenate([a, a[:, :1]], 1) for a in (x, w))
    x, w, uv = (_hem(a, closed) for a in (x, w, uv)); R, C = x.shape[:2]; cuts = [slice(i * (C - 1) // strips, (i + 1) * (C - 1) // strips + 1) for i in range(strips)]; sheets = [props.surface(x[:, c], np.stack([uv[:, c, 0] * strips - i, (i + 0.006 + 0.988 * uv[:, c, 1]) / strips], -1) if strips > 1 else uv, closed=False, flip=flip) for i, c in enumerate(cuts)]; w = np.concatenate([w[:, c].reshape(-1, w.shape[-1]) for c in cuts])
    if thick: a, c = np.gradient(x, axis=0), np.gradient(x, axis=1); n = mx.unit(np.cross(a, c)) * (-1 if flip else 1); n[[0, -1]] = 0; n[:, [0, -1]] = n[:, [0, -1]] if closed else 0; sheets.append(props.surface(x - n * thick, uv, closed=False, flip=not flip)); w = np.concatenate([w, w])
    s = props.solid(p.m, sheets, part); first = len(p.m.verts); p.add(s, part, pictures, **material); mx.set_weights(p.m, w, np.arange(first, first + len(w)))
    n = p.m.verts["normal"][first:]; flat = np.linalg.norm(n, axis=1) < 0.5        # at the corners of a sewn sheet front and back lie in one place and cancel out: they take over from the nearest point
    if flat.any(): q = p.m.verts["pos"][first:].astype(float); n[flat] = n[~flat][cKDTree(q[~flat]).query(q[flat])[1]]


def tuck(p, x, depth=0.009, reach=0.035, beside=9.0):
    """What lies under a net or a cloud of points (in the rest pose) sinks in a little, so that it does not show through when he moves. Call it before the net is added. beside: how far to the side of the cloth it still counts as under it."""
    m = p.m; ids = np.unique(np.concatenate([mx.tris(m, "_body").ravel(), mx.tris(m, "_head").ravel()]).astype(int)); q, n = m.verts["pos"][ids].astype(float), m.verts["normal"][ids].astype(float); mid = lambda a: (a[1:] + a[:-1]) / 2; net = x if x.ndim == 2 else np.concatenate([a.reshape(-1, 3) for a in (x, mid(x), mid(x.swapaxes(0, 1)), mid(mid(x).swapaxes(0, 1)))]); d, k = cKDTree(net).query(q); up = ((net[k] - q) * n).sum(1); over = (up > -0.004) * mx.smooth(beside, beside * 0.4, np.linalg.norm(net[k] - q - n * up[:, None], axis=1)); m.verts["pos"][ids] = q - n * (depth * over * mx.smooth(reach, reach * 0.6, d))[:, None]


# ---------------------------------------------------------------- the pieces
ARM = [b for b in mx.BONES if any(w in b for w in ("UpperArm", "Forearm", "Hand", "Finger"))]
TRUNK = ("Spine1", "Spine2", "Neck", "L Clavicle", "R Clavicle")

def _plain(c, h, rough=0.9): return {"color": np.clip(c, 0, 1).astype(np.float32), "normal": pt.bump(np.asarray(h, np.float32), 1.0), "rough": np.full(c.shape[:2], rough, np.float32), "skin": np.zeros(c.shape[:2], np.float32)}

def _grid(size): return np.meshgrid((np.arange(size) + 0.5) / size, (np.arange(size) + 0.5) / size)

def towel(p, clip="idle_4", at=1.0, long=1.04, wide=0.15, rgb=(196, 194, 186), stripe=(92, 108, 132)):
    """A small towel, folded once lengthwise and thrown round the neck; both ends hang down in front."""
    b = Body(p, clip, at); N = b.bone("Neck"); R, C = 6, 39; s = np.linspace(-0.5, 0.5, C) * long; v = np.linspace(0, wide, R); r = 0.100; turn = np.clip(s / r, -np.pi / 2, np.pi / 2); ahead = np.maximum(np.abs(s) - r * np.pi / 2, 0)
    out = np.stack([np.sin(turn), 0 * s, -np.cos(turn)], 1); top = N + out * r + np.stack([0 * s, 0 * s + 0.075, ahead], 1); start = top[None] + v[:, None, None] * (out * 0.80 + np.array([0, -0.60, 0])); cut = np.stack(np.meshgrid(s, v), -1)
    x = b.hang(start, cut, thick=0.010, steps=260, grip=1.5, bend=0.25, apart=0.012); x, w = b.back(x, only=TRUNK); tuck(p, x)
    size = 512; X, Y = _grid(size); loops = pt.grain(size, 7, 0.7, 1.5); soft = pt.noise(size, 60, 8, 3); band = sum(pt.smooth(a - 0.004, a + 0.004, X) * pt.smooth(c + 0.004, c - 0.004, X) for a, c in ((0.80, 0.84), (0.865, 0.88))); flat = pt.smooth(0.975, 0.985, X) + band
    c = pt.mix(np.broadcast_to(np.array(rgb, np.float32) / 255, (size, size, 3)).astype(np.float32), np.array(stripe, np.float32) / 255, band.astype(np.float32)) * (1 + 0.05 * loops * (1 - flat) + 0.03 * soft)[..., None]; h = (loops * 0.5 * (1 - 0.8 * np.clip(flat, 0, 1)) + 1.5 * soft).astype(np.float32)
    uv = 0.01 + 0.98 * np.stack([np.abs(cut[..., 0]), cut[..., 1]], -1) / long * 2; sheet(p, x, w, uv, "towel", _plain(c, h, 0.95), thick=0.006)

def skirt(p, paint, top=1.052, tilt=0.022, hem=0.40, full=2.0, gather=1.25, waves=10, cols=60, rows=12, size=512, steps=300, bend=0.03, under=None, sewn=1.0, snug=False):
    """A gathered skirt that falls from the belt to the calves in soft folds. under: it hangs on this kind of clothes (legs) and inside everything else, which gives way a little. top, tilt: height of the waist, higher behind; hem: where it would end without folds; full: metres round the hem; gather: how much more cloth than waist there is at the top; waves: folds round it; sewn: how plainly seams show; snug: it lies close to the waist, as the lower half of a dress. paint(x, y): its colours at places given in metres of cloth, 0 to 1."""
    b = Body(p, arms=False, only=under); a = (np.arange(cols) / cols + 0.5) * 2 * np.pi; r0, c = b.outline(top, a); ring = np.stack([c[0] + np.sin(a) * r0, c[1] + np.cos(a) * r0], 1); waist = np.linalg.norm(np.roll(ring, -1, 0) - ring, axis=1).sum() * 1.01; L = np.linspace(0, 1, rows) ** 0.9 * (top - hem); share = L / L[-1]; wide = waist * gather + (full - waist * gather) * share; rng = np.random.default_rng(6)
    wave = np.sin(waves * a + 0.7 * np.sin(2 * a + 1) + 0.5 * np.sin(3 * a)); lean = (full / gather - waist) / (2 * np.pi) * 0.75; r = r0[None] + 0.005 + 0.007 * (1 + wave[None]) * (mx.smooth(0, 0.22, share)[:, None] if snug else 1) + share[:, None] * (lean + 0.035 * wave[None]); high = np.sqrt(np.maximum(1 - (lean / L[-1]) ** 2, 0.1))
    start = np.stack([c[0] + np.sin(a) * r, top - tilt * np.cos(a) * (1 - 0.3 * share[:, None]) - (L * high)[:, None] + 0 * a, c[1] + np.cos(a) * r], -1) + rng.normal(0, 0.0015, (rows, cols, 3)) * share[:, None, None]; cut = np.stack([np.arange(cols + 1)[None] / cols * wide[:, None], np.repeat(L[:, None], cols + 1, 1)], -1); pins = np.zeros((rows, cols)); pins[0] = 1
    x = b.hang(start, cut, closed=True, pins=pins, thick=0.006, steps=steps, bend=bend, body=0, shear=0.3, grip=0.5); x, w = b.back(x, closed=True, near=0.05, spread=14); uv = np.stack(np.meshgrid(np.linspace(0, 1, cols + 1), share), -1)
    if under: m = p.m; ids = np.unique(mx.tris(m, "_body").astype(int)[p.kind == KINDS.index("torso")]); q = m.verts["pos"][ids].astype(float); ids, q = ids[q[:, 1] < top], q[q[:, 1] < top]; d, k = cKDTree(x.reshape(-1, 3)).query(q, k=4); net = x.reshape(-1, 3)[k].mean(1); out = mx.unit((net - [c[0], 0, c[1]]) * [1, 0, 1]); far = ((q - net) * out).sum(1); m.verts["pos"][ids] = q + out * np.maximum(0.010 - far, 0)[:, None]
    X, Y = _grid(size); X, Y = (X + np.floor(Y * 2)) / 2, (Y * 2) % 1; gore = np.floor(X * 6); W = np.interp(Y, share, wide); c = paint(((X * 6) % 1 - 0.5) * W / 6 + gore * 0.371, Y * L[-1] + gore * 0.217); seam = np.exp(-((((X * 6 + 0.5) % 1) - 0.5) * W / 6 / 0.0022) ** 2); stitched = pt.smooth(0.0022, 0.0, np.abs((1 - Y) * L[-1] - 0.028)); creases = pt.cv2.GaussianBlur(np.random.default_rng(9).normal(size=(size, size)).astype(np.float32), (0, 0), sigmaX=size / 65, sigmaY=size / 28); creases /= creases.std()
    sheet(p, x, w, uv, "skirt", _plain(c * (1 - (0.35 * seam + 0.22 * stitched) * sewn + 0.035 * creases)[..., None], creases * 2.2 * (1 - 0.6 * Y) - (1.5 * seam + stitched) * sewn, 0.86), closed=True, strips=2, twoside=True)

def shawl(p, clip="f_idle_3", at=1.0, long=1.60, wide=0.42, gather=0.55, rgb=(88, 58, 98), stripe=(168, 138, 158), tassel=0.085, seed=2):
    """A woven shawl over the shoulders, gathered into soft folds along its length, both ends hanging down in front with knotted fringes. gather: how much of its width still shows."""
    b = Body(p, clip, at); N = b.bone("Neck"); R, C = 12, 43; s = np.linspace(-0.5, 0.5, C) * long; v = np.linspace(0, wide, R); r = 0.125; turn = np.clip(s / r, -np.pi / 2, np.pi / 2); ahead = np.maximum(np.abs(s) - r * np.pi / 2, 0); rng = np.random.default_rng(seed)
    out = np.stack([np.sin(turn), 0 * s, -np.cos(turn)], 1); top = N + out * r + np.stack([0 * s, 0 * s + 0.050, ahead], 1); slope = out * 0.84 + np.array([0, -0.54, 0]); up = out * 0.54 + np.array([0, 0.84, 0]); pleat = np.cos(np.arange(R) * np.pi / 2 + 0.4) * wide / (R - 1) * np.sqrt(1 - gather ** 2) * 0.7
    start = top[None] + v[:, None, None] * gather * slope + pleat[:, None, None] * up + rng.normal(0, 0.002, (R, C, 3)); cut = np.stack(np.meshgrid(s, v), -1); x = b.hang(start, cut, thick=0.008, steps=330, grip=1.4, bend=0.12, apart=0.008); _, w = b.back(x, only=TRUNK + ("L UpperArm", "R UpperArm"))
    for side in "LR": i = mx.B[f"{side} UpperArm"]; k = 0.8 * mx.smooth(-0.11, 0.01, x[..., 1].ravel() - b.bone(f"{side} UpperArm")[1]); w[:, mx.B["Spine2"]] += w[:, i] * (1 - k); w[:, i] *= k         # only what lies on top of the shoulder goes up with the arm
    hang = []                                                                                                   # fringes: one flat thread for every tassel, straight down from the hem
    for j, k in ((0, 1), (C - 1, C - 2)):
        for i in np.arange(0.3, R - 1, 0.5): a = int(i); f = i - a; q = x[a, j] * (1 - f) + x[a + 1, j] * f; d = mx.unit(0.35 * mx.unit(x[a, j] - x[a, k]) + np.array([rng.normal(0, 0.06), -1, rng.normal(0, 0.06)])); hang.append((q, d, a * C + j, tassel * rng.uniform(0.85, 1.1)))
    M = np.einsum("nb,bij->nij", w, b.bones); home = lambda q, i: np.linalg.solve(M[i, :, :3], (q - M[i, :, 3])[..., None])[..., 0]; net = home(x.reshape(-1, 3), np.arange(R * C)).reshape(R, C, 3); tuck(p, net); size = 512; X, Y = _grid(size); line = sum(np.exp(-((Y - a) / 0.006) ** 2) for a in np.arange(0.06, 1, 0.125)) * 0.55 + sum(np.exp(-((Y - a) / 0.0035) ** 2) for a in np.arange(0.095, 1, 0.125)) * 0.35; fleck = pt.grain(size, 5, 0.8, 1.6); soft = pt.noise(size, 50, 6, 3)
    c = pt.mix(np.broadcast_to(np.array(rgb, np.float32) / 255, (size, size, 3)).astype(np.float32), np.array(stripe, np.float32) / 255, np.clip(line * (1 + 0.5 * fleck), 0, 1).astype(np.float32)) * (1 + 0.07 * fleck + 0.06 * soft)[..., None]; sheet(p, net, w, 0.01 + 0.98 * np.stack([np.abs(cut[..., 0]) / long * 2, cut[..., 1] / wide], -1), "shawl", _plain(c, pt.blur(fleck, 1.2) * 0.8 + soft * 2, 0.92), flip=True, thick=0.005)
    P, U, I, W = [], [], [], []
    for q, d, i, l in hang:
        across = np.array([0.0028, 0, 0]); z = np.stack([q - across * 0.5, q + across * 0.5, q + d * l * 0.45 - across, q + d * l * 0.45 + across, q + d * l - across * 1.3, q + d * l + across * 1.3]); n = len(P) * 6; P.append(home(z, np.full(6, i))); U.append(np.stack([np.tile([0.30, 0.31], 3), np.repeat([0.20, 0.24, 0.28], 2)], 1)); I.append(np.array([0, 2, 1, 1, 2, 3, 2, 4, 3, 3, 4, 5]) + n); W.append(np.repeat(w[i][None], 6, 0))
    first = len(p.m.verts); p.add(props.solid(p.m, [(np.concatenate(P), np.concatenate(U), np.concatenate(I))], "shawl"), "shawl", twoside=True); mx.set_weights(p.m, np.concatenate(W), np.arange(first, len(p.m.verts)))

def apron(p, top=1.345, waist=1.085, low=0.52, rgb=(62, 44, 33), seed=11):
    """A smith's apron of thick leather: a bib on the chest, a strap round the neck, straight down to the knees, tied behind with two long ends. top, waist, low: heights in the rest pose."""
    b = Body(p, arms=False); R, C = 16, 17; y = np.concatenate([np.linspace(top, waist, 7), np.linspace(waist, low, R - 6)[1:]]); u = np.linspace(-1, 1, C); half = np.interp(y, [low, waist, waist + 0.05, waist + 0.11, waist + 0.17, top], [0.245, 0.252, 0.245, 0.180, 0.142, 0.125]); deg = np.radians(np.arange(-120, 121, 2)); start = np.zeros((R, C, 3)); tight = None
    def round_(h, gap): r, c = b.outline(h, deg); return np.stack([c[0] + np.sin(deg) * (r + gap), c[1] + np.cos(deg) * (r + gap)], 1)
    for i, h in enumerate(y): q = round_(h, 0.010); q = q if tight is None or h > waist else np.stack([q[:, 0], np.maximum(q[:, 1], tight[:, 1] - 0.012 * (i - 6))], 1); tight = q; s = np.append(0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))); s -= np.interp(0, deg, s); start[i] = np.stack([np.interp(u * half[i], s, q[:, 0]), np.full(C, h), np.interp(u * half[i], s, q[:, 1])], 1)
    cut = np.stack([u[None] * half[:, None], np.repeat(y[:, None], C, 1)], -1); pins = np.zeros((R, C)); pins[0, [0, 1, -2, -1]] = 1; pins[6, [0, -1]] = 1; x = b.hang(start, cut, pins=pins, thick=0.007, steps=200, bend=0.5, shear=0.8, grip=0.6, air=0.96); trunk = ("Pelvis", "Spine", "L Thigh", "R Thigh", "L Calf", "R Calf") + TRUNK; net, w = b.back(x, near=0.04, spread=16, only=trunk); tuck(p, net)
    size = 512; X, Y = _grid(size); k = 0.80; uv = np.stack([(0.5 + cut[..., 0] / 0.62) * k, 0.01 + 0.98 * (top - cut[..., 1]) / (top - low)], -1); wide = np.interp(Y, (top - y) / (top - low), half); side = wide - np.abs(X / k - 0.5) * 0.62; edge = np.minimum(np.minimum(side, Y * (top - low)), (1 - Y) * (top - low)); main = X < k + 0.005; fine, soft, big = pt.grain(size, seed, 0.7, 1.6), pt.noise(size, 26, seed + 1, 3), pt.noise(size, 120, seed + 2, 3)
    seam = main * np.exp(-((edge - 0.009) / 0.0016) ** 2); thread = seam * (np.sin((X + Y) * size * 0.9) > -0.2); rub = pt.smooth(0.35, 0.95, big) * 0.5 + pt.smooth(0.012, 0.0, edge) * 0.35 * main; rng = np.random.default_rng(seed); marks = np.zeros((size, size), np.float32)
    for _ in range(26): px, py, a, l = rng.uniform(0.10, 0.70) * size, rng.uniform(0.12, 0.9) * size, rng.normal(0.9, 0.7), rng.uniform(6, 26); pt.cv2.line(marks, (int(px), int(py)), (int(px + np.cos(a) * l), int(py + np.sin(a) * l)), float(rng.uniform(0.25, 0.8)), 1, pt.cv2.LINE_AA)
    c = np.array(rgb, np.float32) / 255 * (1 + 0.06 * soft + 0.05 * fine + 0.20 * rub + 0.25 * marks - 0.14 * pt.smooth(0.3, 1.0, -big) - 0.30 * seam)[..., None]; c = pt.mix(c, np.array([0.50, 0.42, 0.30], np.float32), (thread * 0.55).astype(np.float32)); sheet(p, net, w, uv, "apron", _plain(c, soft * 0.7 + fine * 0.6 - seam * 2 + thread - marks * 0.8, 0.62), thick=0.0035)
    bands = []; strap = lambda q, n, h, i: bands.append((np.asarray(q), np.asarray(n), h, i))                          # flat leather bands: middle line, direction outward, half width, strip of the picture
    near = lambda q, gap: (lambda k_: b.q[k_] + b.n[k_] * gap)(cKDTree(b.q).query(q)[1]); N = b.bone("Neck"); corner = net[0, [1, -2]]; turn = np.linspace(-1, 1, 23); path = np.stack([np.interp(turn, [-1, -0.62, -0.38, 0, 0.38, 0.62, 1], [corner[0, 0], -0.100, -0.082, 0, 0.082, 0.100, corner[1, 0]]), np.interp(np.abs(turn), [0, 0.30, 0.45, 0.60, 1], [N[1] + 0.030, N[1] + 0.022, N[1] - 0.004, N[1] - 0.030, top - 0.008]), np.interp(np.abs(turn), [0, 0.30, 0.45, 0.60, 1], [N[2] - 0.085, N[2] - 0.050, N[2] + 0.005, N[2] + 0.060, corner[:, 2].mean()])], 1); q = near(path, 0.007); q[[0, -1]] = corner + [0, -0.012, 0.004]; q[1:-1] = (q[:-2] + q[1:-1] * 2 + q[2:]) / 4; d, i = b.tree.query(q); strap(q, b.n[i], 0.011, 0)
    th = np.radians(np.linspace(0, 1, 25)); r, c0 = b.outline(waist, np.arange(0, 2 * np.pi, 0.02)); ends = [np.arctan2(*(net[6, j, [0, 2]] - [c0[0], c0[1]])) for j in (-1, 0)]; a = np.linspace(ends[0] - 0.10, ends[1] + 2 * np.pi + 0.10, 25); r, _ = b.outline(waist, a); out = np.stack([np.sin(a), 0 * a, np.cos(a)], 1); strap(np.array([c0[0], waist, c0[1]]) + out * (r + 0.006)[:, None], out, 0.010, 1); mid = np.array([c0[0], waist, c0[1]]) + out[12] * (r[12] + 0.011)
    for s, l in ((-1, 0.19), (1, 0.23)): v = np.linspace(0, 1, 6); q = mid + np.stack([s * (0.008 + 0.030 * v ** 0.7), -l * v, 0 * v], 1); d, i = b.tree.query(q); q[:, 2] = np.minimum(q[:, 2], b.q[i][:, 2] - 0.008); strap(q, np.tile([0, 0, -1.0], (6, 1)), 0.009, 1)
    strap(mid + np.array([[-0.016, 0, 0], [0, 0, -0.006], [0.016, 0, 0]]), np.tile([0, 0, -1.0], (3, 1)), 0.014, 1); P, U, I, M, count = [], [], [], [], 0
    for q, n, h, i in bands: along = mx.unit(np.gradient(q, axis=0)); cross = mx.unit(np.cross(along, n)) * h; rows = np.array([q - cross, q + n * 0.0015, q + cross]); v = np.linspace(0.02, 0.98, len(q)); s = props.surface(rows, np.stack(np.meshgrid(v, [0.86 + 0.05 * i, 0.88 + 0.05 * i, 0.90 + 0.05 * i]), -1)[..., ::-1], closed=False); P.append(s[0]); U.append(s[1]); I.append(s[2] + count); count += len(s[0])
    P = np.concatenate(P); d, i = b.tree.query(P, k=12); g = np.exp(-((d - d[:, :1]) / 0.03) ** 2); g /= g.sum(1, keepdims=True); f = np.zeros(b.w.shape[1]); f[[mx.B[n] for n in trunk]] = 1; w = np.einsum("nk,nkb->nb", g, b.w[i]) * f; w /= w.sum(1, keepdims=True); first = len(p.m.verts); p.add(props.solid(p.m, [(P, np.concatenate(U), np.concatenate(I))], "apron"), "apron", twoside=True); mx.set_weights(p.m, w, np.arange(first, len(p.m.verts)))

def headscarf(p, donor="Female_Adult_06", rgb=(27, 30, 38), size=512, gap=0.005):
    """A wide woollen scarf round head, neck and shoulders, with fringes, taken over from an avatar who wears one. It makes room for who is under it now, and she sinks in a little where it lies on her. The back of her head, hair and all, goes: nobody can see it."""
    m = p.m; H = mx.tris(m, "_head").astype(int); parts = {s[0]: mx.tris(m, s[0]) for s in m.subs}; parts[p.name + "_head"] = H[m.verts["pos"][H][:, :, 2].mean(1) > 0.0]; p.m = mx.with_tris(m, parts); p.changed()
    h = mx.keep(mx.load_avatar(donor), {"_head": "x_scarf", "_opacity": "x_fringe"}); t = pt.avatar_textures(donor, "head", size); T = mx.tris(h, "_scarf").astype(int); lab = mx.islands(h, "_scarf"); uv = np.clip((h.verts["uv"][T].mean(1) * size).astype(int), 0, size - 1); col = t["color"][uv[:, 1], uv[:, 0]]; eyes = mx.weights(h)[T][:, :, [mx.B["REye"], mx.B["LEye"]]].sum((1, 2)) > 1
    cloth = np.array([np.median(np.ptp(col[lab == i], axis=1)) < 0.08 and np.median(pt.luma(col[lab == i])) > 0.4 for i in range(lab.max() + 1)])[lab] & ~eyes; F = mx.tris(h, "_fringe").astype(int); F = F[h.verts["pos"][F][:, :, 1].mean(1) < 1.45]; q = h.verts["pos"].astype(float); ids = np.unique(np.concatenate([T[cloth], F])); b = Body(p); push = np.zeros((len(ids), 3)); near = cKDTree(q[ids]); d, k = near.query(q[ids], k=24); g = np.exp(-(d / 0.018) ** 2); g /= g.sum(1, keepdims=True)
    for _ in range(6): x = q[ids] + push; d, j = b.tree.query(x, k=5); deep = ((x[:, None] - b.q[j]) * b.n[j]).sum(-1); need = np.where((d < 0.05) & (deep > -0.045), np.maximum(gap - deep, 0), 0); i = need.argmax(1); r = np.arange(len(ids)); push += b.n[j[r, i]] * need[r, i, None]; push = np.maximum(np.abs(push), np.abs(np.einsum("nk,nkj->nj", g, push[k]))) * np.where(push == 0, np.sign(np.einsum("nk,nkj->nj", g, push[k])), np.sign(push))
    h.verts["pos"][ids] = q[ids] + push; bary = np.array([[a, c, 4 - a - c] for a in range(5) for c in range(5 - a)]) / 4; tuck(p, np.einsum("wk,nkj->nwj", bary, h.verts["pos"][T[cloth]].astype(float)).reshape(-1, 3), 0.010, 0.040, beside=0.014)
    X, Y = _grid(size); fleck = pt.grain(size, 5, 0.8, 1.6); twill = np.sin((X + Y) * size * 1.1) * 0.5; c = pt.recolor(t["color"], np.ones((size, size), np.float32), np.array(rgb) / 255, 0.0, 1.5); c = c * (1 + 0.08 * fleck + 0.05 * twill)[..., None]; pics = _plain(c, fleck * 0.12 + twill * 0.10, 0.96); pics["normal"] = pt.add_normal(t["normal"], pics["normal"], np.ones((size, size), np.float32)); s = mx.with_tris(h, {"x_scarf": T[cloth]}); mx.subdivide(s, s.verts["pos"][s.indices.reshape(-1, 3).astype(int)][:, :, 1].mean(1) > 1.50); p.add(s, "scarf", pics, twoside=True)      # rounder over the head
    o = pt.avatar_textures(donor, "opacity", 256)["color"]; o = np.concatenate([np.clip(pt.luma(o[..., :3])[..., None] / 0.8, 0.5, 1.2) * np.array(rgb, np.float32) / 255 * 1.15, o[..., 3:]], -1).astype(np.float32); p.add(mx.with_tris(h, {"x_fringe": F}), "fringe", {"color": o})
