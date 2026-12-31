"""From a field to triangles: walk through the space in slices, take the skin out, and cut it down to a number of good triangles."""
import numpy as np
from skimage.measure import marching_cubes


def weld(v, f, eps=1e-5):
    key = np.round(v / eps).astype(np.int64); _, first, back = np.unique(key, axis=0, return_index=True, return_inverse=True); f = back.reshape(-1)[f]; keep = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2]); return v[first], f[keep]


def skin(shape, lo, hi, step, rows=48, block=8, band=1.9):
    """shape(points) says how far points are from the skin. Only blocks that the skin can pass through are looked at closely."""
    lo, hi = np.asarray(lo, float), np.asarray(hi, float); n = (np.ceil((hi - lo) / step / block).astype(int) + 1) * block; b = n // block; last_mask = None
    c = np.stack(np.meshgrid(*[np.arange(b[a]) for a in range(3)], indexing="ij"), -1).reshape(-1, 3); mid = lo + (c + 0.5) * block * step; d = shape(mid).reshape(b); half = block * step * 0.87 * band; out_v, out_f, count = [], [], 0; r = rows // block
    for y0 in range(0, b[1], r):
        y1 = min(y0 + r, b[1]); vol = np.empty((n[0] + 1, (y1 - y0) * block + 1, n[2] + 1), np.float32); lay = d[:, y0:min(y1 + 1, b[1])]; near = np.abs(lay) < half
        vol[:] = np.repeat(np.repeat(np.repeat(np.pad(lay, ((0, 1), (0, max(0, y1 + 1 - y0 - lay.shape[1])), (0, 1)), mode="edge"), block, 0), block, 1), block, 2)[:vol.shape[0], :vol.shape[1], :vol.shape[2]]
        mask = np.zeros(vol.shape, bool); ids = np.argwhere(near)
        for i, j, k in ids: mask[i * block:i * block + block + 1, j * block:min(j * block + block + 1, vol.shape[1]), k * block:k * block + block + 1] = True
        if y0: mask[:, 0] |= last_mask
        at = np.argwhere(mask)
        if len(at) == 0: last_mask = mask[:, -1].copy(); continue
        vol[mask] = shape(lo + (at + [0, y0 * block, 0]) * step)
        if vol.min() < 0 < vol.max(): v, f, _, _ = marching_cubes(vol, 0.0); out_v.append(lo + (v + [0, y0 * block, 0]) * step); out_f.append(f + count); count += len(v)
        last_mask = mask[:, -1].copy()
    return weld(np.concatenate(out_v), np.concatenate(out_f).astype(np.int64), step * 1e-3)


def pieces(f, n):
    """Which loose piece each point belongs to."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]]]); return connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)), directed=False)[1]


def biggest(v, f, least=0.0):
    """Drop crumbs: keep the biggest piece, and any other that has at least this share of the triangles."""
    lab = pieces(f, len(v)); n = np.bincount(lab[f[:, 0]]); keep = (n >= max(least * n.sum(), 1)) if least else (np.arange(len(n)) == n.argmax()); f = f[keep[lab[f[:, 0]]]]; used, back = np.unique(f, return_inverse=True); return v[used], back.reshape(-1, 3)


def fewer(v, f, triangles, care=None):
    """Cut down to this many triangles. care: per point, how much it matters (1 is normal, 4 keeps far more)."""
    import pymeshlab as ml
    s = ml.MeshSet(verbose=False); s.add_mesh(ml.Mesh(vertex_matrix=v.astype(np.float64), face_matrix=f.astype(np.int32), v_scalar_array=np.ones(len(v)) if care is None else np.asarray(care, np.float64)))
    s.meshing_decimation_quadric_edge_collapse(targetfacenum=int(triangles), qualitythr=0.5, preserveboundary=True, preservenormal=True, optimalplacement=True, planarquadric=True, planarweight=0.002, qualityweight=care is not None, autoclean=True); m = s.current_mesh(); v, f = m.vertex_matrix().copy(), m.face_matrix().astype(np.int64)
    _, back, n = np.unique(np.sort(f, 1), axis=0, return_inverse=True, return_counts=True); f = f[n[back.reshape(-1)] == 1]; used, back = np.unique(f, return_inverse=True); return v[used], back.reshape(-1, 3)      # no flaps: two triangles back to back


def normals(v, f):
    """Smooth normals, weighted by the angle and size of the faces around a point."""
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]; n = np.cross(b - a, c - a); out = np.zeros_like(v)
    for i in range(3): np.add.at(out, f[:, i], n)
    return out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-20)


def neighbours(f, n):
    """The points next to each point, as a matrix whose rows add up to one."""
    from scipy.sparse import coo_matrix, diags
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); e = np.concatenate([e, e[:, ::-1]]); m = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)).tocsr(); m.data[:] = 1; return diags(1 / np.maximum(np.asarray(m.sum(1)).ravel(), 1)) @ m


def relax(v, f, rounds=3, much=0.5, shape=None):
    """Even out the triangles by sliding points towards the middle of their neighbours, then back onto the skin."""
    m = neighbours(f, len(v))
    for _ in range(rounds):
        n = normals(v, f); move = m @ v - v; move -= n * (move * n).sum(1, keepdims=True); v = v + move * much
        if shape is not None: n = normals(v, f); v = v - n * np.clip(shape(v), -0.004, 0.004)[:, None]
    return v
