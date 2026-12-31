"""From sculpture to pictures: lay the skin out flat, and find for every dot of the picture where it is on the finely detailed shape."""
import cv2
import numpy as np
from embreex import rtcore_scene
from embreex.mesh_construction import TriangleMesh
from numba import njit


def unwrap(groups, margin=6, size=1024, cost=6.0):
    """Lay out several pieces (points, faces) on one square. Gives for each: which old point every new point is, the new faces, and uv."""
    import xatlas
    a = xatlas.Atlas(); c = xatlas.ChartOptions(); c.max_cost = cost; c.normal_deviation_weight = 1.2; c.normal_seam_weight = 1.0; c.max_iterations = 2; k = xatlas.PackOptions(); k.resolution = size; k.padding = margin; k.bilinear = True; k.create_image = False
    for v, f in groups: a.add_mesh(v.astype(np.float32), f.astype(np.uint32))
    a.generate(c, k); out = []; most = max(a.width, a.height)
    for i in range(len(groups)): old, f, uv = a[i]; out.append((old.astype(np.int64), f.astype(np.int64), uv * [a.width / most, a.height / most]))
    return out, a.chart_count, a.utilization[0] if len(a.utilization) else 0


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
        self.fill = distance_transform_edt(~self.on, return_distances=False, return_indices=True).astype(np.int32)

    def spread(self, a): c = self.f[self.tri]; return sum(a[c[:, i]] * (self.bar[:, i] if a.ndim == 1 else self.bar[:, i, None]) for i in range(3))

    def picture(self, a):
        """Dots back into a square picture; the empty space around each island takes the colour of its edge."""
        im = np.zeros((self.size, self.size) + a.shape[1:], np.float32); im[self.on] = a; return im[self.fill[0], self.fill[1]]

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
