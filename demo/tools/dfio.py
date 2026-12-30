"""Read and write the game's .dfm meshes and .dfa clips from Python, plus the maths to pose people.

Conventions (see CONTRACTS.md): metres, Y up, right-handed, characters face +Z, quaternions are (x, y, z, w).
Everything works on whole clips at once: arrays are shaped (frames, bones, ...).
"""
import struct
import numpy as np

CORE = ["Bip01", "Pelvis", "Spine", "Spine1", "Spine2", "Neck", "Head",
        "L Clavicle", "L UpperArm", "L Forearm", "L Hand", "R Clavicle", "R UpperArm", "R Forearm", "R Hand",
        "L Thigh", "L Calf", "L Foot", "L Toe0", "R Thigh", "R Calf", "R Foot", "R Toe0"]
FINGERS = [f"{s} Finger{a}{b}" for s in "LR" for a in range(5) for b in ("", "1", "2")]
FACE = ["REye", "LEye", "MJaw", "MBottomLip", "MTongue", "LMouthBottom", "RMouthBottom", "RMasseter", "LMasseter", "MUpperLip", "RCaninus", "LCaninus",
        "REyeBlinkBottom", "LEyeBlinkBottom", "RUpperlip", "LUpperlip", "RMouthCorner", "LMouthCorner", "RCheek", "LCheek", "REyeBlinkTop", "LEyeBlinkTop",
        "RInnerEyebrow", "LInnerEyebrow", "MMiddleEyebrow", "ROuterEyebrow", "LOuterEyebrow", "MNose"]
BONES = CORE + FINGERS + FACE            # 81 names, without the "Bip01 " prefix
B = {n: i for i, n in enumerate(BONES)}  # B["L Hand"] -> index
NUM_BONES, NUM_BODY = 81, 53             # clips drive the first 53

VERTEX = np.dtype([("pos", "<f4", 3), ("normal", "<f4", 3), ("tangent", "<f4", 4), ("uv", "<f4", 2), ("joints", "u1", 4), ("weights", "u1", 4), ("color", "u1", 4)])
DELTA = np.dtype([("vertex", "<u4"), ("dpos", "<f4", 3), ("dnrm", "<f4", 3)])
FRAME = np.dtype([("root", "<f4", 4), ("hip", "<f4", 3), ("rot", "<i2", (NUM_BODY, 4))])
LOOP, ROOT_MOTION = 1, 2


# ---------------------------------------------------------------- quaternions, vectorised over leading axes
def qmul(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    ax, ay, az, aw = np.moveaxis(a, -1, 0); bx, by, bz, bw = np.moveaxis(b, -1, 0)
    return np.stack([aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz], -1)
def qinv(q): return np.asarray(q, float) * np.array([-1, -1, -1, 1.0])
def qnorm(q): q = np.asarray(q, float); return q / np.maximum(np.linalg.norm(q, axis=-1, keepdims=True), 1e-12)
def qrot(q, v):
    q, v = np.asarray(q, float), np.asarray(v, float); u, w = q[..., :3], q[..., 3:]
    t = 2 * np.cross(u, v); return v + w * t + np.cross(u, t)
def axis_angle(axis, rad):
    axis = np.asarray(axis, float); axis = axis / np.maximum(np.linalg.norm(axis, axis=-1, keepdims=True), 1e-12); h = np.asarray(rad, float)[..., None] * 0.5
    return np.concatenate([axis * np.sin(h), np.broadcast_to(np.cos(h), axis.shape[:-1] + (1,)) if axis.ndim >= h.ndim else np.cos(h)], -1)
def yaw_quat(rad): rad = np.asarray(rad, float); z = np.zeros_like(rad); return np.stack([z, np.sin(rad / 2), z, np.cos(rad / 2)], -1)
def euler(x=0, y=0, z=0):
    """Degrees, about fixed world axes: first X (nod), then Z (tilt), then Y (turn)."""
    d = np.pi / 180; return qmul(axis_angle([0, 1, 0], np.asarray(y * d)), qmul(axis_angle([0, 0, 1], np.asarray(z * d)), axis_angle([1, 0, 0], np.asarray(x * d))))
def from_to(a, b):
    """Shortest turn taking direction a to direction b."""
    a = np.asarray(a, float); b = np.asarray(b, float); a = a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-12); b = b / np.maximum(np.linalg.norm(b, axis=-1, keepdims=True), 1e-12)
    a, b = np.broadcast_arrays(a, b); d = np.sum(a * b, -1, keepdims=True); q = np.concatenate([np.cross(a, b), 1 + d], -1)
    bad = d[..., 0] < -0.99999
    if np.any(bad): alt = np.cross(a, np.where(np.abs(a[..., :1]) < 0.9, [[1.0, 0, 0]], [[0, 1.0, 0]]).reshape(a.shape)); q = np.where(bad[..., None], np.concatenate([alt, np.zeros_like(d)], -1), q)
    return qnorm(q)
def slerp(a, b, t):
    a, b = np.broadcast_arrays(np.asarray(a, float), np.asarray(b, float)); t = np.asarray(t, float)[..., None] if np.ndim(t) else float(t); d = np.sum(a * b, -1, keepdims=True); b = np.where(d < 0, -b, b); d = np.clip(np.abs(d), 0, 1); th = np.arccos(d); s = np.sin(th)
    lin = s < 1e-4; ka = np.where(lin, 1 - t, np.sin((1 - t) * th) / np.where(lin, 1, s)); kb = np.where(lin, t, np.sin(t * th) / np.where(lin, 1, s)); return qnorm(a * ka + b * kb)
def to_mat(q):
    q = np.asarray(q, float); e = np.eye(3); return np.stack([qrot(q, np.broadcast_to(e[i], q.shape[:-1] + (3,))) for i in range(3)], -1)
def from_mat(m):
    m = np.asarray(m, float); flat = m.reshape(-1, 3, 3); out = np.zeros((len(flat), 4))
    for i, r in enumerate(flat):
        t = np.trace(r)
        if t > 0: s = np.sqrt(t + 1) * 2; out[i] = [(r[2, 1] - r[1, 2]) / s, (r[0, 2] - r[2, 0]) / s, (r[1, 0] - r[0, 1]) / s, s / 4]
        else:
            k = int(np.argmax(np.diag(r))); j, l = (k + 1) % 3, (k + 2) % 3; s = np.sqrt(max(1 + r[k, k] - r[j, j] - r[l, l], 1e-12)) * 2
            q = np.zeros(4); q[k] = s / 4; q[j] = (r[j, k] + r[k, j]) / s; q[l] = (r[l, k] + r[k, l]) / s; q[3] = (r[l, j] - r[j, l]) / s; out[i] = q
    return qnorm(out).reshape(m.shape[:-2] + (4,))
def look_rot(fwd, up=(0, 1, 0)):
    """Turn whose +Z is fwd and whose +Y is as close to up as it can be."""
    z = np.asarray(fwd, float); z = z / np.linalg.norm(z); x = np.cross(up, z)
    if np.linalg.norm(x) < 1e-6: x = np.cross([1, 0, 0], z)
    x = x / np.linalg.norm(x); return from_mat(np.stack([x, np.cross(z, x), z], -1))


# ---------------------------------------------------------------- meshes
class Mesh:
    """verts (numpy VERTEX records), indices, subs [[material, first, count]], skeleton (parent, bind_pos, bind_rot local; inv_bind 3x4), morphs {name: DELTA records}."""
    def __init__(self): self.flags = 0; self.verts = np.zeros(0, VERTEX); self.indices = np.zeros(0, "<u4"); self.subs = []; self.parent = np.zeros(0, int); self.bind_pos = np.zeros((0, 3)); self.bind_rot = np.zeros((0, 4)); self.inv_bind = np.zeros((0, 3, 4)); self.morphs = {}; self.bone_names = []

    @classmethod
    def load(cls, path):
        d = open(path, "rb").read(); m = cls(); magic, m.flags, nv, ni, ns, nb, nm, _ = struct.unpack_from("<8I", d, 0); assert magic == 0x314D4644, "not a .dfm file: " + str(path); o = 32 + 24
        for _ in range(ns): name, first, count = struct.unpack_from("<48s2I", d, o); m.subs.append([name.split(b"\0")[0].decode(), first, count]); o += 56
        par, pos, rot, inv = [], [], [], []
        for _ in range(nb): name, p = struct.unpack_from("<32si", d, o); f = struct.unpack_from("<19f", d, o + 36); m.bone_names.append(name.split(b"\0")[0].decode()); par.append(p); pos.append(f[:3]); rot.append(f[3:7]); inv.append(np.reshape(f[7:], (3, 4))); o += 36 + 76
        m.parent = np.array(par, int); m.bind_pos = np.array(pos, float).reshape(-1, 3); m.bind_rot = np.array(rot, float).reshape(-1, 4); m.inv_bind = np.array(inv, float).reshape(-1, 3, 4)
        m.verts = np.frombuffer(d, VERTEX, nv, o).copy(); o += nv * VERTEX.itemsize; m.indices = np.frombuffer(d, "<u4", ni, o).copy(); o += ni * 4
        for _ in range(nm): name, c = struct.unpack_from("<32sI", d, o); o += 36; m.morphs[name.split(b"\0")[0].decode()] = np.frombuffer(d, DELTA, c, o).copy(); o += c * DELTA.itemsize
        return m

    def save(self, path):
        p = self.verts["pos"]; lo, hi = (p.min(0), p.max(0)) if len(p) else (np.zeros(3), np.zeros(3)); flags = (self.flags & 1) | (2 if self.morphs else 0)
        out = [struct.pack("<8I", 0x314D4644, flags, len(self.verts), len(self.indices), len(self.subs), len(self.parent), len(self.morphs), 0), struct.pack("<6f", *lo, *hi)]
        for s in self.subs: out.append(struct.pack("<48s2I", s[0].encode()[:47], s[1], s[2]))
        for i in range(len(self.parent)): n = (BONES[i] if i == 0 else "Bip01 " + BONES[i]) if i < NUM_BONES else "extra"; out.append(struct.pack("<32si", n.encode(), int(self.parent[i])) + struct.pack("<19f", *self.bind_pos[i], *self.bind_rot[i], *np.ravel(self.inv_bind[i])))
        out += [self.verts.tobytes(), self.indices.astype("<u4").tobytes()]
        for n, dlt in self.morphs.items(): out.append(struct.pack("<32sI", n.encode()[:31], len(dlt)) + dlt.astype(DELTA).tobytes())
        open(path, "wb").write(b"".join(out))

    def append(self, verts, indices, material, bone=None):
        """Add more geometry. verts: VERTEX records in bind-pose space. bone: name of the bone it sticks to (hats, tape, glasses)."""
        v = np.array(verts, VERTEX)
        if bone is not None: v["joints"] = 0; v["joints"][:, 0] = B[bone]; v["weights"] = 0; v["weights"][:, 0] = 255
        base = len(self.verts); self.subs.append([material, len(self.indices), len(indices)]); self.indices = np.concatenate([self.indices, np.asarray(indices, "<u4") + base]).astype("<u4"); self.verts = np.concatenate([self.verts, v])

    @property
    def hip_height(self): return float(self.bind_pos[0][1])
    def bind_world(self): return fk(self, np.array([self.bind_pos[0] / self.hip_height]), self.bind_rot[None])


def make_verts(pos, normal=None, uv=None, color=255):
    v = np.zeros(len(pos), VERTEX); v["pos"] = pos; v["color"] = color; v["tangent"] = [1, 0, 0, 1]
    if normal is not None: v["normal"] = normal
    if uv is not None: v["uv"] = uv
    return v

def fix_tangents(m):
    """Recompute tangents for the whole mesh from its texture layout."""
    p, uv, n, t = m.verts["pos"], m.verts["uv"], m.verts["normal"], m.indices.reshape(-1, 3); e1, e2 = p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]]; d1, d2 = uv[t[:, 1]] - uv[t[:, 0]], uv[t[:, 2]] - uv[t[:, 0]]
    det = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]; det = np.where(np.abs(det) < 1e-12, np.inf, det); T = (e1 * d2[:, 1:] - e2 * d1[:, 1:]) / det[:, None]; Bi = (e2 * d1[:, :1] - e1 * d2[:, :1]) / det[:, None]; at, ab = np.zeros((len(p), 3)), np.zeros((len(p), 3))
    for k in range(3): np.add.at(at, t[:, k], T); np.add.at(ab, t[:, k], Bi)
    at -= n * np.sum(at * n, -1, keepdims=True); l = np.linalg.norm(at, axis=-1); alt = np.cross(n, np.where(np.abs(n[:, 1:2]) < 0.9, [[0, 1.0, 0]], [[1.0, 0, 0]])); at = np.where(l[:, None] < 1e-9, alt, at); at /= np.maximum(np.linalg.norm(at, axis=-1, keepdims=True), 1e-9)
    m.verts["tangent"][:, :3] = at; m.verts["tangent"][:, 3] = np.where(np.sum(np.cross(n, at) * ab, -1) < 0, -1, 1)


# ---------------------------------------------------------------- clips
class Clip:
    """fps, loop, root_motion, root (n,3: x, z, yaw), hip (n,3, in units of the character's own hip height), rot (n,53,4 local), events [(seconds, name)]."""
    def __init__(self, n=1, fps=30): self.fps = fps; self.loop = False; self.root_motion = False; self.root = np.zeros((n, 3)); self.hip = np.zeros((n, 3)); self.rot = np.zeros((n, NUM_BODY, 4)); self.rot[..., 3] = 1; self.events = []
    @property
    def seconds(self): return (len(self.rot) - 1) / self.fps

    @classmethod
    def load(cls, path):
        d = open(path, "rb").read(); magic, flags, nf, ne, fps, _, _, _ = struct.unpack_from("<4I2f2I", d, 0); assert magic == 0x31414644, "not a .dfa file: " + str(path); c = cls(nf, fps); o = 32
        for _ in range(ne): t, name = struct.unpack_from("<f28s", d, o); c.events.append((t, name.split(b"\0")[0].decode())); o += 32
        f = np.frombuffer(d, FRAME, nf, o); c.loop = bool(flags & LOOP); c.root_motion = bool(flags & ROOT_MOTION); c.root = f["root"][:, :3].astype(float); c.hip = f["hip"].astype(float); c.rot = qnorm(f["rot"].astype(float) / 32767); return c

    def save(self, path):
        n = len(self.rot); f = np.zeros(n, FRAME); f["root"][:, :3] = self.root; f["hip"] = self.hip; q = qnorm(self.rot)
        for i in range(1, n): s = np.sum(q[i] * q[i - 1], -1, keepdims=True); q[i] = np.where(s < 0, -q[i], q[i])
        f["rot"] = np.round(q * 32767).astype("<i2"); ev = sorted(self.events)
        open(path, "wb").write(struct.pack("<4I2f2I", 0x31414644, (LOOP if self.loop else 0) | (ROOT_MOTION if self.root_motion else 0), n, len(ev), self.fps, 1.0, 0, 0) + b"".join(struct.pack("<f28s", t, e.encode()[:27]) for t, e in ev) + f.tobytes())


# ---------------------------------------------------------------- posing
def fk(mesh, hip, rot, root=None):
    """Local pose -> world. hip (n,3) in hip heights, rot (n,53 or 81,4). Returns pos (n,81,3), quat (n,81,4) in metres."""
    hip, rot = np.asarray(hip, float), np.asarray(rot, float); n = len(rot); P, Q = np.zeros((n, NUM_BONES, 3)), np.zeros((n, NUM_BONES, 4)); H = mesh.hip_height
    for i in range(NUM_BONES):
        q = rot[:, i] if i < rot.shape[1] else np.broadcast_to(mesh.bind_rot[i], (n, 4)); p = mesh.parent[i]
        if p < 0: Q[:, i] = q; P[:, i] = hip * H
        else: Q[:, i] = qmul(Q[:, p], q); P[:, i] = P[:, p] + qrot(Q[:, p], np.broadcast_to(mesh.bind_pos[i], (n, 3)))
    if root is not None: y = yaw_quat(root[:, 2])[:, None]; P = qrot(np.broadcast_to(y, Q.shape), P) + np.stack([root[:, 0], np.zeros(n), root[:, 1]], -1)[:, None]; Q = qmul(np.broadcast_to(y, Q.shape), Q)
    return P, Q

def world_to_local(mesh, Q):
    """World turns (n,>=53,4) -> local turns (n,53,4)."""
    Q = np.asarray(Q, float); out = np.zeros((len(Q), NUM_BODY, 4)); out[:, 0] = Q[:, 0]
    for i in range(1, NUM_BODY): out[:, i] = qmul(qinv(Q[:, mesh.parent[i]]), Q[:, i])
    return qnorm(out)

def two_bone_ik(root, mid, end, target, pole):
    """Positions (n,3) of shoulder/elbow/hand or hip/knee/ankle, wanted end point, and the direction the elbow or knee should point.
    Returns (turn for the upper bone, turn for the lower bone): multiply each onto that bone's world turn. Out-of-reach targets are stretched toward."""
    root, mid, end, target, pole = (np.asarray(x, float) for x in (root, mid, end, target, pole)); a = np.linalg.norm(mid - root, axis=-1, keepdims=True); b = np.linalg.norm(end - mid, axis=-1, keepdims=True); d = target - root; L = np.linalg.norm(d, axis=-1, keepdims=True); D = np.clip(L, np.abs(a - b) + 1e-3, (a + b) * 0.999); u = d / np.maximum(L, 1e-9)
    p = pole - u * np.sum(pole * u, -1, keepdims=True); p = p / np.maximum(np.linalg.norm(p, axis=-1, keepdims=True), 1e-9); c = np.clip((a * a + D * D - b * b) / (2 * a * D), -1, 1); nm = root + u * a * c + p * a * np.sqrt(1 - c * c); ne = root + u * D
    q1 = from_to(mid - root, nm - root); q2 = qmul(from_to(qrot(q1, end - mid), ne - nm), q1); return q1, q2

def skin(mesh, P, Q, frame=0):
    """Vertex positions of one posed frame, for checking contact and ground cuts."""
    R = to_mat(Q[frame]); inv = mesh.inv_bind; M = np.einsum("bij,bjk->bik", R, inv); M[:, :, 3] += P[frame]; v = mesh.verts; h = np.concatenate([v["pos"], np.ones((len(v), 1))], -1); out = np.zeros((len(v), 3))
    for k in range(4): out += np.einsum("vij,vj->vi", M[v["joints"][:, k]], h) * (v["weights"][:, k:k + 1] / 255.0)
    return out
