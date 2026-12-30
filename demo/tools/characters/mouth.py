"""Lips, teeth and the inside of the mouth, for people who talk. Everything happens at original avatar size, before a person is stretched."""
import numpy as np
from scipy.spatial import cKDTree

import mesh as mx

LIPS, TEETH = (0.500, 0.403), (0.15, 0.78, 0.84)       # on the head picture: middle of the mouth; and the rows of teeth: left of this, between these heights


def follow_jaw(m):
    """How far each point goes down with the jaw: 1 for the lower lip and lower teeth, 0 for the upper ones."""
    d = m.morphs["AK_25_JawOpen"]; k = np.zeros(len(m.verts)); k[d["vertex"]] = -d["dpos"][:, 1]; return k

def rows(m):
    """Point numbers of the upper and the lower row of teeth."""
    T = mx.tris(m, "_head").astype(int); lab = mx.islands(m, "_head"); k = follow_jaw(m); up, low = [], []
    for i in range(1, lab.max() + 1):
        ids = np.unique(T[lab == i]); uv = m.verts["uv"][ids]; x, y = uv.mean(0)
        if x < TEETH[0] and TEETH[1] < y < TEETH[2] and np.ptp(uv[:, 1]) > 0.12: (low if k[ids].mean() > 0.004 else up).append(ids)
    return np.concatenate(up), np.concatenate(low)

def rim(m):
    """The edge of the lips: where the skin of the face ends and the inside of the mouth begins."""
    T = mx.tris(m, "_head").astype(int); T = T[mx.islands(m, "_head") == 0]; w = mx.weld(m.verts["pos"]); e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); _, inv, n = np.unique(np.sort(w[e], 1), axis=0, return_inverse=True, return_counts=True); ids = np.unique(e[n[inv.ravel()] == 1]); uv = m.verts["uv"][ids]
    return ids[(np.abs(uv[:, 0] - LIPS[0]) < 0.08) & (np.abs(uv[:, 1] - LIPS[1]) < 0.04)]

def close_lips(m, lower=0.0007, upper=0.0004, reach=0.0045):
    """The avatars rest with their lips a hair apart. Let them touch, so that no teeth shine through a closed mouth."""
    edge = rim(m); p = m.verts["pos"].astype(float); k = follow_jaw(m); k = k / np.percentile(k[edge], 90); side = np.clip((k - 0.16) / 0.08, -1, 1)     # -1 upper lip, 0 the corner of the mouth, 1 lower lip
    ids = np.setdiff1d(np.unique(mx.tris(m, "_head").astype(int)), np.concatenate(rows(m))); g = np.exp(-(cKDTree(p[edge]).query(p[ids])[0] / reach) ** 2); p[ids, 1] += g * np.where(side[ids] > 0, side[ids] * lower, side[ids] * upper); mx.move(m, p)

def covered(m, ids, pose):
    """Share of the teeth that the closed lips hide, seen from in front and from all sides of it."""
    from embreex import rtcore_scene as rs
    from embreex.mesh_construction import TriangleMesh
    p = m.verts["pos"].astype(float)
    if pose: d = m.morphs[pose]; p[d["vertex"]] += d["dpos"]
    T = mx.tris(m, "_head").astype(int); scene = rs.EmbreeScene(); TriangleMesh(scene, p[T[mx.islands(m, "_head") == 0]].astype(np.float32)); hit = []
    for a in ((0, 0, 1), (0, 0.4, 1), (0, -0.4, 1), (0.6, 0, 1), (-0.6, 0, 1)): a = np.array(a) / np.linalg.norm(a); hit.append(scene.run((p[ids] + a * 0.0005).astype(np.float32), np.broadcast_to(a, (len(ids), 3)).astype(np.float32), query="DISTANCE") < 0.05)
    return np.mean(hit)

def bring_teeth(m, down=0.0025, forward=0.0025):
    """Teeth sit deep and high in the avatars' mouths and never show. Bring both rows toward the lips and the upper one down to their edge, as far as closed lips can still hide them."""
    up, low = rows(m); both = np.concatenate([up, low]); home = m.verts["pos"][both].copy(); poses = (None, "AA_VI_01_PP"); before = [covered(m, both, q) for q in poses]; step = np.zeros((len(both), 3)); step[:, 2] = forward; step[: len(up), 1] = -down
    for f in np.linspace(1, 0, 11):
        m.verts["pos"][both] = home + step * f
        if all(covered(m, both, q) >= b - 0.002 for q, b in zip(poses, before)): return f

def light(m, inside):
    """Teeth and tongue are only seen when the mouth is open, so they must not keep the darkness of a closed one; the back of the mouth stays dark. inside: the points in question."""
    z = m.verts["pos"][inside][:, 2]; deep = np.ptp(z); m.verts["color"][inside, 0] = np.maximum(m.verts["color"][inside, 0], 100 + 105 * mx.smooth(deep * 0.35, deep * 0.95, z - z.min()))
