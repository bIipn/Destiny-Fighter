"""Mesh surgery for people: load an avatar, keep or drop parts, put one head on another body, bend, refine, bake shade.

All avatars of one sex share the same skeleton, so parts can be mixed freely at their original size ("raw" space).
Shape and scale are applied last, once the person is complete.
"""
import os
import subprocess
import sys
import numpy as np
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import dfio  # noqa: E402
from dfio import B, BONES, DELTA, VERTEX, Mesh, fk, to_mat  # noqa: E402

WORK = os.environ.get("CHAR_WORK", "/tmp/characters")               # downloaded avatars and half-finished files
DFPACK = os.environ.get("DFPACK", "dfpack")

# The face shapes the named cast carries: fifteen mouth shapes for speech, and the expressions the scenes use.
SHAPES = ("AA_VI_00_Sil AA_VI_01_PP AA_VI_02_FF AA_VI_03_TH AA_VI_04_DD AA_VI_05_KK AA_VI_06_CH AA_VI_07_SS AA_VI_08_nn AA_VI_09_RR AA_VI_10_aa AA_VI_11_E AA_VI_12_I AA_VI_13_O AA_VI_14_U "
          "AK_01_BrowDownLeft AK_02_BrowDownRight AK_03_BrowInnerUp AK_04_BrowOuterUpLeft AK_05_BrowOuterUpRight AK_07_CheekSquintLeft AK_08_CheekSquintRight AK_09_EyeBlinkLeft AK_10_EyeBlinkRight "
          "AK_19_EyeSquintLeft AK_20_EyeSquintRight AK_21_EyeWideLeft AK_22_EyeWideRight AK_25_JawOpen AK_28_MouthDimpleLeft AK_29_MouthDimpleRight AK_30_MouthFrownLeft AK_31_MouthFrownRight "
          "AK_34_MouthLowerDownLeft AK_35_MouthLowerDownRight AK_36_MouthPressLeft AK_37_MouthPressRight AK_44_MouthSmileLeft AK_45_MouthSmileRight AK_46_MouthStretchLeft AK_47_MouthStretchRight "
          "AK_48_MouthUpperUpLeft AK_49_MouthUpperUpRight AK_50_NoseSneerLeft AK_51_NoseSneerRight").split()


def avatar_dir(name): return os.path.join(WORK, "src/Assets/Avatars", "Adults" if "_Adult_" in name else "Professions", name)

def load_avatar(name, faces=False):
    """One avatar at its original size, optionally with face shapes. Converted once, then kept."""
    out = os.path.join(WORK, "raw", name + ("_f" if faces else "") + ".dfm")
    if not os.path.exists(out):
        os.makedirs(os.path.dirname(out), exist_ok=True); fbx = os.path.join(avatar_dir(name), "Export", name)
        cmd = [DFPACK, "char", fbx + ".fbx", out + ".part"] + (["--facial", fbx + "_facial.fbx", "--morphs", ",".join(SHAPES)] if faces else [])
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); os.replace(out + ".part", out)
    return Mesh.load(out)


# ---------------------------------------------------------------- parts
def part(m, name):
    """(first, count) of the part whose name ends with `name`."""
    for s in m.subs:
        if s[0].endswith(name): return s[1], s[2]
    return 0, 0

def tris(m, name): f, c = part(m, name); return m.indices[f:f + c].reshape(-1, 3)

def with_tris(m, parts):
    """A new mesh from {material: triangles}; unused points are dropped, face shapes follow."""
    idx = np.concatenate([np.asarray(t).reshape(-1) for t in parts.values()]).astype(int); used, inv = np.unique(idx, return_inverse=True)
    out = Mesh(); out.flags = m.flags; out.bone_names = list(m.bone_names); out.parent, out.bind_pos, out.bind_rot, out.inv_bind = m.parent, m.bind_pos.copy(), m.bind_rot.copy(), m.inv_bind.copy()
    out.verts = m.verts[used].copy(); out.indices = inv.reshape(-1).astype("<u4"); at = 0
    for k, t in parts.items(): out.subs.append([k, at, np.size(t)]); at += np.size(t)
    new = np.full(len(m.verts), -1); new[used] = np.arange(len(used))
    for k, d in m.morphs.items(): d = d[new[d["vertex"]] >= 0].copy(); d["vertex"] = new[d["vertex"]]; out.morphs[k] = d
    return out

def keep(m, rename):
    """Keep only the parts named (by ending) in `rename`, giving them new names."""
    return with_tris(m, {new: tris(m, old) for old, new in rename.items() if part(m, old)[1]})

def join(a, b):
    """Add everything in b to a. Parts with the same name are merged."""
    n = len(a.verts); parts = {s[0]: a.indices[s[1]:s[1] + s[2]] for s in a.subs}
    for s in b.subs: t = b.indices[s[1]:s[1] + s[2]] + n; parts[s[0]] = np.concatenate([parts[s[0]], t]) if s[0] in parts else t
    a.verts = np.concatenate([a.verts, b.verts]); a.indices = np.concatenate(list(parts.values())).astype("<u4"); a.subs = []; at = 0
    for k, t in parts.items(): a.subs.append([k, at, len(t)]); at += len(t)
    for k in dict.fromkeys(list(a.morphs) + list(b.morphs)):
        d = b.morphs.get(k, np.zeros(0, DELTA)).copy(); d["vertex"] += n; a.morphs[k] = np.concatenate([a.morphs.get(k, np.zeros(0, DELTA)), d])
    return a

def weld(pos, step=5e-5):
    """Give points at the same place the same number."""
    _, inv = np.unique(np.round(np.asarray(pos, float) / step).astype(np.int64), axis=0, return_inverse=True); return inv.ravel()

def weights(m):
    """Bone weights as a full table (points, bones), adding up to one."""
    w = np.zeros((len(m.verts), len(BONES)), np.float32); r = np.arange(len(m.verts))
    for k in range(4): np.add.at(w, (r, m.verts["joints"][:, k]), m.verts["weights"][:, k] / 255.0)
    return w

def set_weights(m, w, ids=None):
    """Store a full weight table back, keeping the four strongest bones."""
    ids = np.arange(len(m.verts)) if ids is None else ids; j = np.argsort(-w, 1)[:, :4]; v = np.take_along_axis(w, j, 1); v = v / np.maximum(v.sum(1, keepdims=True), 1e-9); q = np.round(v * 255).astype(int); q[:, 0] += 255 - q.sum(1)
    m.verts["joints"][ids] = j; m.verts["weights"][ids] = q

def on_bones(m, names):
    """How strongly each point follows any of these bones, 0 to 1."""
    w = weights(m); return w[:, [B[n] for n in names]].sum(1)


# ---------------------------------------------------------------- normals
def smooth_normals(m, pos=None):
    """Normals from the surface itself, shared across texture seams."""
    p = np.asarray(m.verts["pos"] if pos is None else pos, float); t = m.indices.reshape(-1, 3).astype(int); w = weld(m.verts["pos"]); a, b, c = p[t[:, 0]], p[t[:, 1]], p[t[:, 2]]; fn = np.cross(b - a, c - a); acc = np.zeros((w.max() + 1, 3))
    un = fn / np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-20)
    for i, (x, y, z) in enumerate(((a, b, c), (b, c, a), (c, a, b))):                       # each corner counts by its angle
        u, v = y - x, z - x; ang = np.arccos(np.clip(np.sum(u * v, 1) / np.maximum(np.linalg.norm(u, axis=1) * np.linalg.norm(v, axis=1), 1e-20), -1, 1)); np.add.at(acc, w[t[:, i]], un * ang[:, None])
    n = acc[w]; return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)

def move(m, new_pos):
    """Move the points and turn the stored normals along with the surface."""
    old, new = smooth_normals(m), smooth_normals(m, new_pos); q = dfio.from_to(old, new); n = dfio.qrot(q, m.verts["normal"].astype(float)); m.verts["normal"] = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9); m.verts["pos"] = new_pos


# ---------------------------------------------------------------- one head on another body
def open_edge(m, name):
    """The largest open edge of a part, as an ordered ring of point numbers."""
    t = tris(m, name).astype(int); w = weld(m.verts["pos"]); T = w[t]; e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); key = np.sort(e, 1); u, inv, cnt = np.unique(key, axis=0, return_inverse=True, return_counts=True)
    e = e[cnt[inv.ravel()] == 1]; nxt = {}
    for a, b in e: nxt.setdefault(a, []).append(b)
    rings, seen = [], set()
    for s in nxt:
        if s in seen: continue
        ring, x = [], s
        while x is not None and x not in seen: seen.add(x); ring.append(x); x = next((y for y in nxt.get(x, []) if y not in seen), None)
        rings.append(ring)
    size = lambda r: np.linalg.norm(np.ptp(m.verts["pos"][[first[x] for x in r]], axis=0))
    first = {}
    for i in np.unique(t): first.setdefault(w[i], i)
    return np.array([first[x] for x in max(rings, key=size)])

def around(ring_pos, points):
    """Closest place on a closed ring for each point: (segment start, segment end, how far along)."""
    a = np.asarray(ring_pos, float); b = np.roll(a, -1, 0); d = b - a; p = np.asarray(points, float)[:, None]; s = np.clip(np.sum((p - a) * d, -1) / np.maximum(np.sum(d * d, -1), 1e-12), 0, 1); q = a + d * s[..., None]; k = np.argmin(np.sum((p - q) ** 2, -1), 1)
    return k, (k + 1) % len(a), s[np.arange(len(k)), k]

def fit_neck(head, body, reach=0.075):
    """Ease the bottom of a neck into the collar of another body: same edge, same movement, fading out up the neck."""
    hr, br = open_edge(head, "_head"), open_edge(body, "_body"); hp, bp = head.verts["pos"][hr].astype(float), body.verts["pos"][br].astype(float)
    c0, c1 = hp.mean(0), bp.mean(0); size = np.array([np.ptp(bp[:, 0]) / np.ptp(hp[:, 0]), 1, np.ptp(bp[:, 2]) / np.ptp(hp[:, 2])]); i, j, s = around(bp, (hp - c0) * size + c1); goal = bp[i] * (1 - s[:, None]) + bp[j] * s[:, None]
    bw = weights(body)[br]; gw = bw[i] * (1 - s[:, None]) + bw[j] * s[:, None]; p = head.verts["pos"].astype(float); d, near = cKDTree(hp).query(p, k=4); k = 1 / np.maximum(d, 1e-5) ** 2; k /= k.sum(1, keepdims=True)
    f = np.clip(1 - d[:, 0] / reach, 0, 1); f = (f * f * (3 - 2 * f))[:, None]; low = np.nonzero(f[:, 0] > 0)[0]; neck = weights(head)
    move(head, p + np.einsum("nk,nkj->nj", k, (goal - hp)[near]) * f); w = neck * (1 - f) + np.einsum("nk,nkj->nj", k, gw[near]) * f; set_weights(head, w[low], low); return head

def tuck_neck(m, name, depth=0.02, inward=0.008):
    """Carry the open bottom edge of a neck down under the collar, so no gap can show when the head turns."""
    r = open_edge(m, name); n = len(r); v = m.verts[r].copy(); c = v["pos"].mean(0); out = v["pos"] - c; out[:, 1] = 0; out /= np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-9); v["pos"] = v["pos"] - out * inward - np.array([0, depth, 0]); base = len(m.verts); m.verts = np.concatenate([m.verts, v]); q = []
    for i in range(n): a, b = r[i], r[(i + 1) % n]; A, Bb = base + i, base + (i + 1) % n; q += [b, a, A, b, A, Bb]
    f, cnt = part(m, name); t = np.array(q, "<u4"); at = f + cnt; m.indices = np.concatenate([m.indices[:at], t, m.indices[at:]])
    for s in m.subs:
        if s[0].endswith(name): s[2] += len(t)
        elif s[1] >= at: s[1] += len(t)
    return m


def border(m, a, b=None, step=0.0015):
    """Points strung along the edges two sets of triangles share (a seam between shirt and arm), or along the open edges of one set (a collar, a hem)."""
    w = weld(m.verts["pos"]); first = np.unique(w, return_index=True)[1]
    def edges(t): T = w[np.asarray(t, int)]; return np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1)
    ea = edges(a); u, cnt = np.unique(ea, axis=0, return_counts=True)
    if b is None: u = u[cnt == 1]
    else: key = lambda e: e[:, 0].astype(np.int64) * (w.max() + 1) + e[:, 1]; u = u[np.isin(key(u), key(edges(b)))]
    p, q = m.verts["pos"][first[u[:, 0]]].astype(float), m.verts["pos"][first[u[:, 1]]].astype(float); out = [p, q]
    for i in range(1, 40): t = i / 40; far = np.linalg.norm(q - p, axis=1) > step; out.append((p + (q - p) * t)[far])
    return np.concatenate(out)


# ---------------------------------------------------------------- shape and scale
def read_shape(path):
    S = np.ones((len(BONES), 3))
    if path:
        for line in open(path):
            f = line.split("#")[0].split()
            if f: S[B[" ".join(f[:-3])]] = [float(x) for x in f[-3:]]
    return S

def apply_shape(m, shape=None, scale=1.0, frozen=None):
    """Stretch the person bone by bone (same maths as dfpack), stand them on the ground, and if given, copy a frozen skeleton exactly."""
    S = read_shape(shape) if isinstance(shape, (str, type(None))) else shape; P0, Q0 = (x[0] for x in m.bind_world()); bp = m.bind_pos.copy()
    for i, p in enumerate(m.parent): bp[i] = bp[i] * (S[p] if p >= 0 else 1) * scale
    m.bind_pos = bp; P1, Q1 = (x[0] for x in m.bind_world()); R0, R1 = to_mat(Q0), to_mat(Q1); A = np.einsum("bij,bj,bkj->bik", R1, S * scale, R0); An = np.einsum("bij,bj,bkj->bik", R1, 1 / S, R0)
    v = m.verts; p = v["pos"].astype(float); n = v["normal"].astype(float); q, nn, M = np.zeros_like(p), np.zeros_like(p), np.zeros((len(p), 3, 3))
    for k in range(4):
        j, w = v["joints"][:, k], v["weights"][:, k:k + 1] / 255.0; q += (np.einsum("nij,nj->ni", A[j], p - P0[j]) + P1[j]) * w; nn += np.einsum("nij,nj->ni", An[j], n) * w; M += A[j] * w[..., None]
    v["pos"] = q; v["normal"] = nn / np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9)
    for d in m.morphs.values(): d["dpos"] = np.einsum("nij,nj->ni", M[d["vertex"]], d["dpos"].astype(float))
    drop = float(v["pos"][:, 1].min()) if frozen is None else float(m.bind_pos[0][1] - frozen.bind_pos[0][1]); v["pos"][:, 1] -= drop; m.bind_pos[0][1] -= drop
    if frozen is not None:
        P2, _ = m.bind_world(); F, _ = frozen.bind_world(); off = np.linalg.norm(P2 - F, axis=-1).max()
        if off > 0.003: raise SystemExit(f"skeleton is {off * 1000:.1f} mm away from the frozen one")
        m.parent, m.bind_pos, m.bind_rot, m.inv_bind = frozen.parent.copy(), frozen.bind_pos.copy(), frozen.bind_rot.copy(), frozen.inv_bind.copy()
        flatten_soles(m)
    else: set_inverse(m)
    return m

def bulk(m, S):
    """Thicken or thin the flesh round each bone without moving any bone. S: like a .shape table, thickness only."""
    P, Q = (x[0] for x in m.bind_world()); R = to_mat(Q); S = np.array(S, float); S[:, 0] = 1; A = np.einsum("bij,bj,bkj->bik", R, S, R); w = weights(m); p = m.verts["pos"].astype(float); D = np.zeros((len(p), 3, 3)); q = np.zeros_like(p)
    for b in np.nonzero(np.abs(S - 1).max(1) > 1e-6)[0]: k = w[:, b:b + 1]; q += ((p - P[b]) @ A[b].T + P[b] - p) * k; D += (A[b] - np.eye(3)) * k[..., None]
    move(m, p + q)
    for d in m.morphs.values(): d["dpos"] += np.einsum("nij,nj->ni", D[d["vertex"]], d["dpos"].astype(float))

def swell(m, spots, name=None):
    """Push soft bumps out along the surface (or along a direction): list of (place, radius, amount in metres[, direction]). Use for muscle, bellies, cheeks."""
    p = m.verts["pos"].astype(float); n = smooth_normals(m); q = np.zeros_like(p); on = np.ones(len(p), bool)
    if name: on = np.zeros(len(p), bool); on[tris(m, name).ravel().astype(int)] = True
    for at, r, a, *d in spots: r = np.broadcast_to(np.asarray(r, float), (3,)); k = np.exp(-np.sum(((p - np.asarray(at)) / r) ** 2, 1)) * a * on; q += (n if not d else np.asarray(d[0], float) / np.linalg.norm(d[0])) * k[:, None]
    move(m, p + q)

def set_inverse(m):
    P, Q = (x[0] for x in m.bind_world()); R = np.swapaxes(to_mat(Q), 1, 2); m.inv_bind = np.concatenate([R, -np.einsum("bij,bj->bi", R, P)[..., None]], -1)

def flatten_soles(m, height=0.05):
    """If new boots reach a little below or above the ground, squeeze the lowest few centimetres so the soles sit on it."""
    y = m.verts["pos"][:, 1]; lo = float(y.min()); low = y < height; m.verts["pos"][low, 1] = (y[low] - lo) * height / (height - lo)


# ---------------------------------------------------------------- refinement
def subdivide(m, select=None, roundness=0.75):
    """Split triangles in four and push the new points onto a rounded surface. `select` (one flag per triangle) limits it; borders stay closed."""
    t = m.indices.reshape(-1, 3).astype(np.int64); nt = len(t); sel = np.ones(nt, bool) if select is None else np.asarray(select, bool); v = m.verts; w = weld(v["pos"]); acc = np.zeros((w.max() + 1, 3)); np.add.at(acc, w, v["normal"]); wn = acc[w]; wn /= np.maximum(np.linalg.norm(wn, axis=1, keepdims=True), 1e-9)
    e = np.stack([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]], 1); lo, hi = e.min(-1), e.max(-1); N = len(v); key = lo * N + hi; we = np.sort(w[e], -1); W = we[..., 0] * (w.max() + 1) + we[..., 1]
    split = np.isin(W, np.unique(W[sel])); uk, inv = np.unique(key[split], return_inverse=True); a, b = uk // N, uk % N; mid = np.full((nt, 3), -1, np.int64); mid[split] = N + inv.ravel()
    A, Bv = v[a], v[b]; nv = np.zeros(len(uk), VERTEX); pa, pb = A["pos"].astype(float), Bv["pos"].astype(float); c = (pa + pb) / 2; qa = c - wn[a] * np.sum((c - pa) * wn[a], 1, keepdims=True); qb = c - wn[b] * np.sum((c - pb) * wn[b], 1, keepdims=True); nv["pos"] = c + ((qa + qb) / 2 - c) * roundness
    n = A["normal"].astype(float) + Bv["normal"]; nv["normal"] = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9); nv["uv"] = (A["uv"] + Bv["uv"]) / 2; nv["color"] = ((A["color"].astype(int) + Bv["color"]) // 2); nv["tangent"] = A["tangent"]
    full = weights(m); m.verts = np.concatenate([v, nv]); set_weights(m, (full[a] + full[b]) / 2, np.arange(N, N + len(uk)))
    for k, d in m.morphs.items():                                                                   # face shapes: new points move with their neighbours
        dense = np.zeros((N, 3)); dense[d["vertex"]] = d["dpos"]; m.morphs[k] = sparse(np.concatenate([dense, (dense[a] + dense[b]) / 2]))
    out, subs = [], []; at = 0
    for s in m.subs:
        r = slice(s[1] // 3, (s[1] + s[2]) // 3); T, Mi = t[r], mid[r]; cnt = (Mi >= 0).sum(1); parts = [T[cnt == 0]]; f = cnt == 3; x, y = T[f], Mi[f]
        parts += [np.stack([x[:, 0], y[:, 0], y[:, 2]], 1), np.stack([y[:, 0], x[:, 1], y[:, 1]], 1), np.stack([y[:, 2], y[:, 1], x[:, 2]], 1), y]
        for k in range(3):                                                                          # borders: one or two split edges
            i, j, l = k, (k + 1) % 3, (k + 2) % 3; f = (cnt == 1) & (Mi[:, k] >= 0); x, y = T[f], Mi[f]; parts += [np.stack([x[:, i], y[:, i], x[:, l]], 1), np.stack([y[:, i], x[:, j], x[:, l]], 1)]
            f = (cnt == 2) & (Mi[:, k] < 0); x, y = T[f], Mi[f]; parts += [np.stack([x[:, i], x[:, j], y[:, j]], 1), np.stack([x[:, i], y[:, j], y[:, l]], 1), np.stack([y[:, l], y[:, j], x[:, l]], 1)]
        q = np.concatenate(parts); out.append(q); subs.append([s[0], at, q.size]); at += q.size
    m.indices = np.concatenate(out).reshape(-1).astype("<u4"); m.subs = subs; return m

def sparse(dense, eps=4e-5):
    """Face shape from a full table of offsets: leave out what moves less than a hair's width."""
    i = np.nonzero(np.linalg.norm(dense, axis=1) > eps)[0]; d = np.zeros(len(i), DELTA); d["vertex"] = i; d["dpos"] = dense[i]; return d

def follow(m, ids, src_pos, src_ids, n=4, strength=1.0, at=None):
    """Give new points the bone weights and face shapes of the nearest points of the face beneath them (or beneath the places `at`)."""
    ids = np.asarray(ids); d, near = cKDTree(src_pos).query(m.verts["pos"][ids] if at is None else at, k=n); k = 1 / np.maximum(d, 1e-4); k /= k.sum(1, keepdims=True); near = np.asarray(src_ids)[near]; full = weights(m); set_weights(m, np.einsum("nk,nkj->nj", k, full[near]), ids); s = np.broadcast_to(np.asarray(strength, float), (len(ids),))[:, None]
    for name, dl in m.morphs.items():
        dense = np.zeros((len(m.verts), 3)); dense[dl["vertex"]] = dl["dpos"]; dense[ids] = np.einsum("nk,nkj->nj", k, dense[near]) * s; m.morphs[name] = sparse(dense)


# ---------------------------------------------------------------- baked shade
def _sphere(n):
    i = np.arange(n) + 0.5; z = np.sqrt(1 - i / n); a = np.pi * (1 + 5 ** 0.5) * i; r = np.sqrt(1 - z * z); return np.stack([r * np.cos(a), r * np.sin(a), z], 1)     # more rays straight out than sideways

def occlusion(m, pos, nrm, dist=0.35, rays=64, skip=(), chunk=400000):
    """How open each point is, 0 (buried) to 1 (open): rays that hit the person's own body within `dist` metres count as shade."""
    from embreex import rtcore_scene as rs
    from embreex.mesh_construction import TriangleMesh
    solid = [m.indices[s[1]:s[1] + s[2]] for s in m.subs if not any(s[0].endswith(x) for x in skip)]; t = np.concatenate(solid).reshape(-1, 3); scene = rs.EmbreeScene(); TriangleMesh(scene, m.verts["pos"][t].astype(np.float32))
    n = np.where(np.linalg.norm(nrm, axis=1, keepdims=True) > 1e-6, nrm, [0, 1.0, 0]); n = n / np.linalg.norm(n, axis=1, keepdims=True); up = np.where(np.abs(n[:, 1:2]) < 0.9, [[0, 1.0, 0]], [[1.0, 0, 0]]); u = np.cross(up, n); u /= np.linalg.norm(u, axis=1, keepdims=True); w = np.cross(n, u); dirs = _sphere(rays); out = np.zeros(len(pos)); turn = np.random.default_rng(5).random(len(pos)) * 6.2832; c, s = np.cos(turn)[:, None], np.sin(turn)[:, None]
    for d in dirs:
        x, y = d[0] * c - d[1] * s, d[0] * s + d[1] * c; r = (u * x + w * y + n * d[2]).astype(np.float32); o = (pos + n * 0.0012).astype(np.float32)
        for a in range(0, len(pos), chunk): h = scene.run(o[a:a + chunk], r[a:a + chunk], query="DISTANCE"); out[a:a + chunk] += np.clip(h / dist, 0, 1) ** 0.7
    return out / rays

def shade_verts(m, dist=0.35, rays=96, floor=0.25):
    """Write baked shade into the red of every point; points at the same place agree. What red already held (dark hair roots) stays in."""
    w = weld(m.verts["pos"]); first = np.unique(w, return_index=True)[1]; n = m.verts["normal"].astype(float); o = occlusion(m, m.verts["pos"][first].astype(float), n[first], dist, rays, skip=("_hair", "_beard")); m.verts["color"][:, 0] = np.clip((floor + (1 - floor) * o[w]) * m.verts["color"][:, 0], 0, 255)


# ---------------------------------------------------------------- texture islands
def islands(m, name):
    """Number the separate pieces of a part's texture layout: one number per triangle, biggest piece first."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    t = tris(m, name).astype(int); v = m.verts; k = weld(np.concatenate([v["pos"], v["uv"]], 1)); T = k[t]; n = k.max() + 1; a, b = np.concatenate([T[:, 0], T[:, 1]]), np.concatenate([T[:, 1], T[:, 2]])
    lab = connected_components(coo_matrix((np.ones(len(a)), (a, b)), shape=(n, n)), directed=False)[1][T[:, 0]]; u, inv, cnt = np.unique(lab, return_inverse=True, return_counts=True); order = np.empty(len(u), int); order[np.argsort(-cnt, kind="stable")] = np.arange(len(u)); return order[inv.ravel()]
