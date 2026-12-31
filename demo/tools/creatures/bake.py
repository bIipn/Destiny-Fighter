"""From sculpture to pictures: find for every dot of a picture where it is on the finely detailed shape, how the light gets there, and write the pictures."""
import cv2
import numpy as np
from embreex import rtcore_scene
from embreex.mesh_construction import TriangleMesh
from numba import njit


@njit(cache=True)
def _raster(uv, f, size, tri, bar):
    for t in range(len(f)):
        x0, y0 = uv[f[t, 0]] * size - 0.5; x1, y1 = uv[f[t, 1]] * size - 0.5; x2, y2 = uv[f[t, 2]] * size - 0.5; area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(area) < 1e-12: continue
        for y in range(max(int(np.floor(min(y0, y1, y2))), 0), min(int(np.ceil(max(y0, y1, y2))), size - 1) + 1):
            for x in range(max(int(np.floor(min(x0, x1, x2))), 0), min(int(np.ceil(max(x0, x1, x2))), size - 1) + 1):
                a = ((x1 - x) * (y2 - y) - (x2 - x) * (y1 - y)) / area; b = ((x2 - x) * (y0 - y) - (x0 - x) * (y2 - y)) / area; c = 1 - a - b
                if a >= -1e-4 and b >= -1e-4 and c >= -1e-4: tri[y, x] = t; bar[y, x, 0] = a; bar[y, x, 1] = b; bar[y, x, 2] = c


def unit(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-20)


class Sheet:
    """One picture laid over the skin: which dots are used, and where on the body they are."""
    def __init__(self, uv, f, size):
        self.size, self.f = size, f; tri = np.full((size, size), -1, np.int32); bar = np.zeros((size, size, 3), np.float32); _raster(np.asarray(uv, np.float64), np.asarray(f, np.int64), size, tri, bar); self.on = tri >= 0; self.tri, self.bar = tri[self.on], bar[self.on].astype(np.float64)
        from scipy.ndimage import distance_transform_edt
        self.far, self.fill = distance_transform_edt(~self.on, return_indices=True); self.fill = self.fill.astype(np.int32)

    def spread(self, a): c = self.f[self.tri]; return sum(a[c[:, i]] * (self.bar[:, i] if a.ndim == 1 else self.bar[:, i, None]) for i in range(3))

    def picture(self, a):
        """Dots back into a square picture. The empty space around each island takes the colour of its edge, and further out something smooth, which keeps the files small."""
        im = np.zeros((self.size, self.size) + a.shape[1:], np.float32); im[self.on] = a; k = 16; s = self.size // k; low = cv2.resize(im, (s, s), interpolation=cv2.INTER_AREA); w = cv2.resize(self.on.astype(np.float32), (s, s), interpolation=cv2.INTER_AREA); low, w = cv2.GaussianBlur(low, (0, 0), 2.5), cv2.GaussianBlur(w, (0, 0), 2.5); w = np.maximum(w, 1e-4); wide = cv2.resize(low / (w[..., None] if a.ndim > 1 else w), (self.size, self.size), interpolation=cv2.INTER_LINEAR).reshape(im.shape); near = self.far <= max(self.size // 170, 4); out = np.where(near[..., None] if a.ndim > 1 else near, im[self.fill[0], self.fill[1]], wide); return out

    def blur(self, a, dots):
        """Blurred within the islands: for soft versions of a mask."""
        im = np.zeros((self.size, self.size), np.float32); im[self.on] = a; w = self.on.astype(np.float32); return (cv2.GaussianBlur(im, (0, 0), dots) / np.maximum(cv2.GaussianBlur(w, (0, 0), dots), 1e-4))[self.on]


def settle(field, relief, p, n, rounds=3, eps=0.0007, chunk=400000):
    """Move points on the coarse skin to the finely detailed one. Gives the place, the true normal, the materials, the shape on top and what the relief says about the place."""
    P, N, MM, OO, info = np.empty_like(p), np.empty_like(p), [], [], {}; T = np.array([[1, 1, 1], [1, -1, -1], [-1, 1, -1], [-1, -1, 1]]) * eps
    for s in range(0, len(p), chunk):
        q = p[s:s + chunk].copy(); m = n[s:s + chunk]; S = field.sampler(q, 0.05, 0.035)
        for _ in range(rounds): d, M, own = S(q); own = np.maximum(own, 0); h, _ = relief(q, M, own); q -= m * np.clip(d - h, -.012, .012)[:, None]
        d, M, own = S(q); own = np.maximum(own, 0); _, more = relief(q, M, own); g = np.zeros_like(q)
        for t in T: r = q + t; g += t * (S(r)[0] - relief(r, M, own)[0])[:, None]
        P[s:s + chunk] = q; N[s:s + chunk] = unit(g); MM.append(M); OO.append(own); [info.setdefault(k, []).append(v) for k, v in more.items()]
    return P, N, np.concatenate(MM), np.concatenate(OO), {k: np.concatenate(v) for k, v in info.items()}


def flat_normals(sheet, N, vn, vt):
    """The true normal as the game wants it: against the smooth normal and tangent of the model; green points up the picture."""
    n = unit(sheet.spread(vn)); t = sheet.spread(vt[:, :3]); t = unit(t - n * (t * n).sum(1, keepdims=True)); w = np.where(sheet.spread(vt[:, 3]) < 0, -1.0, 1.0); b = np.cross(n, t) * w[:, None]; o = np.stack([(N * t).sum(1), -(N * b).sum(1), np.maximum((N * n).sum(1), .12)], 1); return unit(o)


class Shade:
    """Rays against a detailed mesh: how open a place is, how thick the body is there."""
    def __init__(self, v, f): self.scene = rtcore_scene.EmbreeScene(); TriangleMesh(self.scene, v.astype(np.float32), f.astype(np.int32))

    def open(self, p, n, reach=0.25, rays=32, lift=0.003, seed=1):
        """1 where nothing is near, 0 in a hole."""
        r = np.random.default_rng(seed); out = np.zeros(len(p)); a = unit(np.cross(n, np.where(np.abs(n[:, 1:2]) < .9, [[0, 1.0, 0]], [[1.0, 0, 0]]))); b = np.cross(n, a); o = (p + n * lift).astype(np.float32); turn = r.random(len(p)) * 6.283
        for i in range(rays): z = np.sqrt(1 - (i + .5) / rays); s = np.sqrt(1 - z * z); th = i * 2.39996 + turn; d = (a * (np.cos(th) * s)[:, None] + b * (np.sin(th) * s)[:, None] + n * z).astype(np.float32); t = self.scene.run(o, d, query="DISTANCE"); out += np.clip(np.where(t >= 1e9, reach, t) / reach, 0, 1)
        return out / rays

    def rims(self, p, n, reach=0.014, rays=8, lift=0.003, seed=3):
        """For hard things: how near the next edge of the own part is, and how near the next other part (1: right there, 0: further than `reach`)."""
        r = np.random.default_rng(seed); edge, joint = np.zeros(len(p)), np.zeros(len(p)); a = unit(np.cross(n, np.where(np.abs(n[:, 1:2]) < .9, [[0, 1.0, 0]], [[1.0, 0, 0]]))); b = np.cross(n, a); deep = self.scene.run((p - n * .0004).astype(np.float32), (-n).astype(np.float32), query="DISTANCE"); low, high = (p - n * np.minimum(lift, deep * .4)[:, None]).astype(np.float32), (p + n * .002).astype(np.float32); turn = r.random(len(p)) * 6.283
        for i in range(rays):
            th = i * 6.2832 / rays + turn; d = (a * np.cos(th)[:, None] + b * np.sin(th)[:, None]).astype(np.float32)
            for o, side, out in ((low, 1, edge), (high, -1, joint)): h = self.scene.run(o, d, output=True); near = np.clip(1 - h["tfar"] / reach, 0, 1) * ((np.asarray(h["Ng"]) * d).sum(1) * side > 0) * (h["primID"] >= 0); np.maximum(out, near, out)
        return edge, joint

    def thick(self, p, n, most=0.08, rays=6, seed=2):
        """How much stuff is behind the skin: 0 thin as an ear, 1 at least `most`."""
        r = np.random.default_rng(seed); out = np.zeros(len(p))
        for _ in range(rays): d = unit(-n + r.normal(size=p.shape) * .3).astype(np.float32); t = self.scene.run((p - n * .001).astype(np.float32), d, query="DISTANCE"); out += np.clip(np.minimum(t, most) / most, 0, 1)
        return out / rays


def slow(sheet, fn, step=4):
    """Work something out on a picture a few times smaller, then make it big again."""
    k = sheet.size // step; small = np.zeros((k, k), np.float32); yy, xx = np.nonzero(sheet.on); cell = (yy // step) * k + xx // step; order = np.unique(cell, return_index=True); first = order[1]; val = fn(first); w = np.zeros((k, k), np.float32); small.ravel()[order[0]] = val; w.ravel()[order[0]] = 1
    b = cv2.GaussianBlur(small, (0, 0), 0.7) / np.maximum(cv2.GaussianBlur(w, (0, 0), 0.7), 1e-4); b = np.where(w > 0, b, 0); num = cv2.resize(b, (sheet.size, sheet.size), interpolation=cv2.INTER_LINEAR); den = cv2.resize(w, (sheet.size, sheet.size), interpolation=cv2.INTER_LINEAR); return (num / np.maximum(den, 1e-3))[sheet.on]


def save(path, im, quality=90):
    """Colours 0..1. Written whole under another name first, so that nobody reads half a picture."""
    import os

    from PIL import Image
    tmp = path + ".part"; Image.fromarray((np.clip(im, 0, 1) * 255 + .5).astype(np.uint8)).save(tmp, format="PNG" if path.endswith("png") else "JPEG", **({"optimize": True} if path.endswith("png") else {"quality": quality, "subsampling": 0 if "_n." in path else 2})); os.replace(tmp, path)
