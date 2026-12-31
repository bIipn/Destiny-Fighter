"""A quick look at a shape while it is being sculpted: grey clay from several sides, no game needed."""
import numpy as np
from embreex import rtcore_scene
from embreex.mesh_construction import TriangleMesh

SIDES = {"front": (0, 0), "34": (35, 0), "right": (90, 0), "left": (-90, 0), "back": (180, 0), "back34": (145, 0), "top": (20, 60), "low": (25, -20)}


def clay(v, f, path, sides=("front", "34", "right", "back"), size=(420, 640), centre=None, tall=None, colour=None, columns=None, light=(0.5, 0.7, 0.6)):
    """Pictures side by side. tall: how many metres fit into the height of a picture. colour: one per point."""
    from PIL import Image
    v = np.asarray(v, np.float32); f = np.asarray(f, np.int32); lo, hi = v.min(0), v.max(0); c = np.asarray(centre if centre is not None else (lo + hi) / 2, float); tall = tall or (hi[1] - lo[1]) * 1.06; scene = rtcore_scene.EmbreeScene(); TriangleMesh(scene, v, f); w, h = size; shots = []
    a, b, d = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]; fn = np.cross(b - a, d - a); n = np.zeros_like(v)
    for i in range(3): np.add.at(n, f[:, i], fn)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-20)
    for s in sides:
        yaw, pitch = np.radians(SIDES[s] if isinstance(s, str) else s); fw = -np.array([np.sin(yaw) * np.cos(pitch), np.sin(pitch), np.cos(yaw) * np.cos(pitch)]); right = np.cross(fw, [0, 1, 0]); right /= np.linalg.norm(right); up = np.cross(right, fw)
        x, y = np.meshgrid((np.arange(w) + 0.5) / h - 0.5 * w / h, 0.5 - (np.arange(h) + 0.5) / h); o = (c + (x[..., None] * right + y[..., None] * up) * tall - fw * 5).reshape(-1, 3).astype(np.float32); r = scene.run(o, np.tile(fw.astype(np.float32), (len(o), 1)), query="INTERSECT", output=True)
        hit = r["primID"] >= 0; t = f[r["primID"][hit]]; u, q = r["u"][hit][:, None], r["v"][hit][:, None]; N = n[t[:, 0]] * (1 - u - q) + n[t[:, 1]] * u + n[t[:, 2]] * q; N /= np.linalg.norm(N, axis=1, keepdims=True); P = o[hit] + fw.astype(np.float32) * r["tfar"][hit][:, None]
        L = right * light[0] + up * light[1] - fw * light[2]; L /= np.linalg.norm(L); seen = scene.run((P + N * 0.004).astype(np.float32), np.tile(L.astype(np.float32), (len(P), 1)), query="OCCLUDED") < 0; back = -right * 0.9 + up * 0.25 + fw * 0.35; back /= np.linalg.norm(back)
        k = np.clip(N @ L, 0, 1) * (0.25 + 0.75 * seen) * 0.85 + 0.16 * (0.5 + 0.5 * N @ up) + 0.35 * np.clip(N @ back, 0, 1) ** 2 + 0.06; base = np.array([0.72, 0.70, 0.68]) if colour is None else colour[t[:, 0]] * (1 - u - q) + colour[t[:, 1]] * u + colour[t[:, 2]] * q
        im = np.full((w * h, 3), 0.13); im[hit] = np.clip(k[:, None] * base * 1.15, 0, 1) ** (1 / 1.8); shots.append(im.reshape(h, w, 3))
    k = columns or len(shots); shots += [np.full_like(shots[0], 0.13)] * (-len(shots) % k); Image.fromarray((np.concatenate([np.concatenate(shots[i:i + k], 1) for i in range(0, len(shots), k)], 0) * 255).astype(np.uint8)).save(path)
