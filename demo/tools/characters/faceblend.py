"""New faces out of old ones: give one head mesh the features of other heads.

All Rocketbox heads share one texture layout, so the same spot of the picture is the same spot of the face on everybody.
For each point of the mesh we look up where that spot lies on another head, and move there, fully or part of the way.
The neck keeps its own shape, so a head made this way still fits the body it came with.
"""
import numpy as np
from scipy.spatial import cKDTree

import mesh as mx
import paint as pt


def pieces(m):
    """Label the points of a head: 0 face, neck and skull, 1 and 2 the eyeballs (his right, his left), 3 and more the parts of the mouth, by where they lie on the picture."""
    T = mx.tris(m, "_head").astype(int); lab = mx.islands(m, "_head"); w = mx.weights(m); out = np.full(len(m.verts), -1)
    for i in range(lab.max() + 1):
        ids = np.unique(T[lab == i]); uv = m.verts["uv"][ids]
        if i == 0: out[ids] = 0
        elif w[ids][:, [mx.B["REye"], mx.B["LEye"]]].sum(1).mean() > 0.5: out[ids] = 1 if m.verts["pos"][ids, 0].mean() < 0 else 2
        else: out[ids] = 3 + int(uv[:, 0].mean() * 20) + 20 * int(uv[:, 1].mean() * 20)
    return out

def lookup(src, uv, only):
    """For points of the picture: the triangle of `src` (among the points `only`) that covers each, and the place inside it. Outside, the nearest edge counts."""
    T = mx.tris(src, "_head").astype(int); T = T[only[T].all(1)]; A = src.verts["uv"].astype(float)[T]; e0, e1 = A[:, 1] - A[:, 0], A[:, 2] - A[:, 0]; det = e0[:, 0] * e1[:, 1] - e0[:, 1] * e1[:, 0]; ok = np.abs(det) > 1e-12; T, A, e0, e1, det = T[ok], A[ok], e0[ok], e1[ok], det[ok]
    tri, bary = np.zeros((len(uv), 3), int), np.zeros((len(uv), 3))
    for a in range(0, len(uv), 256):
        d = uv[a:a + 256, None] - A[None, :, 0]; b1 = (d[..., 0] * e1[:, 1] - d[..., 1] * e1[:, 0]) / det; b2 = (e0[:, 0] * d[..., 1] - e0[:, 1] * d[..., 0]) / det; b = np.clip(np.stack([1 - b1 - b2, b1, b2], -1), 0, 1); b /= b.sum(-1, keepdims=True)
        far = ((np.einsum("nfk,fkj->nfj", b, A) - uv[a:a + 256, None]) ** 2).sum(-1); f = far.argmin(1); r = np.arange(len(f)); tri[a:a + 256], bary[a:a + 256] = T[f], b[r, f]
    return tri, bary

def crown(x, y, brow=(0.200, 0.250)):
    """Which part of the picture belongs to the skull (1) and which to the face (0): everything above the forehead, and behind the temples all the way down, ears and nape included."""
    side = np.abs(x - 0.5); return np.maximum(pt.smooth(brow[1], brow[0], y), pt.smooth(0.165, 0.205, side + 0.25 * np.clip(0.30 - y, 0, 0.1))).astype(np.float32)

def give_face(m, sources, skull=None, keep_neck=(1.500, 1.585)):
    """Turn the head of `m` into a mix of other heads. sources: list of (avatar name, share); what is left of 1 stays with the head's own face.
    skull: avatar whose skull, ears and nape are used, for heads that wore a cap. keep_neck: heights between which the change fades in."""
    own = pieces(m); ids = np.nonzero(own >= 0)[0]; p = m.verts["pos"].astype(float); uv = m.verts["uv"].astype(float); share = sum(s for _, s in sources); top = crown(uv[:, 0], uv[:, 1]) * (own == 0) if skull else np.zeros(len(p))
    ring = p[mx.open_edge(m, "_head")]; k = mx.smooth(*keep_neck, p[:, 1]) * mx.smooth(0.004, 0.060, cKDTree(ring).query(p)[0]); k[own > 0] = 1; new = np.zeros_like(p); shapes = {n: np.zeros_like(p) for n in m.morphs}
    for name, part_of in [(n, s * (1 - top)) for n, s in sources] + ([(skull, share * top)] if skull else []):
        src = mx.keep(mx.load_avatar(name, bool(m.morphs)), {"_head": "x_head"}); lab = pieces(src); q = src.verts["pos"].astype(float)
        for part in np.unique(own[ids]):
            f = ids[own[ids] == part]; there = lab == part
            if part in (1, 2): new[f] += part_of[f, None] * (p[f] - p[f].mean(0) + q[there].mean(0)); continue          # an eyeball is round everywhere: just put it in place
            if not there.any(): there = lab == 0 if part == 0 else lab >= 3
            t, b = lookup(src, uv[f], there); new[f] += part_of[f, None] * np.einsum("nk,nkj->nj", b, q[t])
            for n, d in src.morphs.items(): full = np.zeros_like(q); full[d["vertex"]] = d["dpos"]; shapes[n][f] += part_of[f, None] * np.einsum("nk,nkj->nj", b, full[t])
    for n, d in m.morphs.items(): full = np.zeros_like(p); full[d["vertex"]] = d["dpos"]; full[ids] = full[ids] * (1 - k[ids, None] * share) + shapes[n][ids] * k[ids, None]; m.morphs[n] = mx.sparse(full)
    q = p.copy(); q[ids] = p[ids] * (1 - k[ids, None] * share) + new[ids] * k[ids, None]; w = mx.weld(p); n = np.bincount(w)[:, None]                       # both sides of a seam in the picture stay together
    for j in range(3): q[:, j] = np.bincount(w, q[:, j])[w] / n[w, 0]
    for name, d in m.morphs.items(): full = np.zeros_like(p); full[d["vertex"]] = d["dpos"]; m.morphs[name] = mx.sparse(np.stack([np.bincount(w, full[:, j])[w] / n[w, 0] for j in range(3)], 1))
    mx.move(m, q); m.verts["normal"][ids] = mx.smooth_normals(m)[ids]; return m

def face_pictures(own, face, size, skull=None, neck=(0.500, 0.565)):
    """The head pictures to go with it: the features of `face`, forehead and hair of `skull` if given, and the neck of `own`, all brought to one skin tone."""
    y = (np.arange(size, dtype=np.float32) + 0.5)[:, None] / size * np.ones((1, size), np.float32); x = y.T; load = lambda n: pt.avatar_textures(n, "head", size); a, t = load(own), load(face); low = pt.smooth(*neck, y + 0.35 * np.clip(np.abs(x - 0.5) - 0.12, 0, 1))
    tone = lambda c, where: np.median(c[where], axis=0)
    def lay(t, other, k, where):
        """Put `other` over t where k is 1, after matching their tones inside `where`."""
        gain = tone(t["color"], where) / np.maximum(tone(other["color"], where), 0.02); return {n: np.clip(pt.mix(t[n], other[n] * (gain if n == "color" else 1), k), 0, 1) for n in t if n in other}
    if skull: t = lay(t, load(skull), crown(x, y), (np.abs(y - 0.245) < 0.02) & (np.abs(x - 0.5) < 0.03))
    return lay(t, a, low, np.minimum(np.hypot(x - 0.385, y - 0.365), np.hypot(x - 0.615, y - 0.365)) < 0.03)
