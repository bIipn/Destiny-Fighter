"""Painting for people. Pictures are float arrays 0..1, shaped (height, width, channels), row 0 at the top (uv v = 0).

`Canvas` draws a mesh part into texture space, so paint can follow the real body: height above the ground, distance to a knuckle,
which bone a spot belongs to. That keeps dust, sweat and tape continuous across texture seams.
"""
import os
import cv2
import numba
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree

import mesh as mx

cv2.setNumThreads(2)


# ---------------------------------------------------------------- reading and writing
def load(path, size=None, mode="RGB"):
    im = Image.open(path).convert(mode)
    if size and im.size != (size, size): im = im.resize((size, size), Image.LANCZOS if size < im.size[0] else Image.BICUBIC)
    a = np.asarray(im, np.float32) / 255; return a if a.ndim == 3 else a[..., None]

def green_up(n):
    """True if the normal map's green points up the picture. A real surface has slopes that agree with each other; only one reading does."""
    a = cv2.resize(n, (1024, 1024), interpolation=cv2.INTER_AREA) * 2 - 1; z = np.maximum(a[..., 2], 0.2); x, y = a[..., 0] / z, a[..., 1] / z
    return np.sum((np.roll(x, -1, 0) - np.roll(x, 1, 0)) * -(np.roll(y, -1, 1) - np.roll(y, 1, 1))) > 0

def avatar_textures(name, piece, size):
    """Colour, normal (green up) and gloss pictures of one piece ('body', 'head', 'opacity', 'helmet') of an avatar."""
    d = os.path.join(mx.avatar_dir(name), "Textures"); code = next(f for f in sorted(os.listdir(d)) if f.endswith("_body_color.tga"))[:-15]; p = os.path.join(d, f"{code}_{piece}_"); out = {}
    im = Image.open(p + "color.tga"); out["color"] = load(p + "color.tga", size, "RGBA" if im.mode == "RGBA" and piece == "opacity" else "RGB")
    if os.path.exists(p + "normal.tga"):
        n = load(p + "normal.tga", size)
        if not green_up(n): n[..., 1] = 1 - n[..., 1]
        out["normal"] = n
    if os.path.exists(p + "specular.tga"): out["gloss"] = load(p + "specular.tga", size, "L")
    return out

def fill_out(c, cover):
    """Carry strand colour into the empty gaps so nothing pale shows at the edges."""
    w = (cover > 0.3).astype(np.float32); a, k = c * w[..., None], w
    for r in (2, 5, 12, 40): b, n = cv2.GaussianBlur(a, (0, 0), r), cv2.GaussianBlur(k, (0, 0), r); e = np.clip(k, 0, 1)[..., None]; a = a * e + b / np.maximum(n, 1e-4)[..., None] * (1 - e) * (n > 1e-3)[..., None]; k = np.maximum(k, (n > 1e-3).astype(np.float32))
    return a

def save_jpg(path, a, quality, shrink=1):
    """Written under another name first, then moved into place, so nobody ever reads half a file."""
    a = np.clip(np.nan_to_num(a), 0, 1); a = cv2.resize(a, None, fx=1 / shrink, fy=1 / shrink, interpolation=cv2.INTER_AREA) if shrink > 1 else a; im = Image.fromarray((a * 255 + 0.5).astype(np.uint8).squeeze()); im.save(path + ".part", "JPEG", quality=quality, optimize=True, subsampling=0 if quality > 90 else 2); os.replace(path + ".part", path)

def save_png(path, a, colours=255):
    """Cut-outs, with a palette of 255 colours and transparencies: a quarter of the size, and between strands of hair nobody can tell. What can never be seen is one flat colour."""
    a = np.concatenate([fill_out(a[..., :3], a[..., 3]), a[..., 3:]], -1); q = (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8); near = cv2.dilate((q[..., 3] > 4).astype(np.uint8), np.ones((17, 17), np.uint8)) > 0; q[~near] = (*q[near][:, :3].mean(0).astype(np.uint8), 0) if near.any() else 0
    weight = np.array([1, 1, 1, 0.8], np.float32); px = q[near].astype(np.float32) * weight; cv2.setRNGSeed(1); _, _, mids = cv2.kmeans(px[:: max(len(px) // 60000, 1)], min(colours, len(px)), None, (3, 25, 0.5), 1, cv2.KMEANS_PP_CENTERS)
    lab = np.full(q.shape[:2], len(mids), np.uint8); lab[near] = cKDTree(mids).query(px, workers=2)[1]; table = np.vstack([np.clip(mids / weight + 0.5, 0, 255), q[~near][:1] if (~near).any() else np.zeros((1, 4))]).astype(np.uint8)
    im = Image.fromarray(lab, "P"); im.putpalette(table[:, :3].tobytes()); im.save(path + ".part", "PNG", optimize=True, transparency=table[:, 3].tobytes()); os.replace(path + ".part", path)


# ---------------------------------------------------------------- the mesh laid flat in texture space
@numba.njit(cache=True)
def _draw(uv, tri, size, face, bary, grow):
    """For every texel: which triangle covers it and where inside. Texels just outside an edge take the nearest triangle."""
    best = np.full((size, size), -1e9, np.float32)
    for f in range(len(tri)):
        ax, ay = uv[tri[f, 0]] * size - 0.5; bx, by = uv[tri[f, 1]] * size - 0.5; cx, cy = uv[tri[f, 2]] * size - 0.5; det = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
        if abs(det) < 1e-9: continue
        x0 = max(int(np.floor(min(ax, bx, cx) - grow)), 0); x1 = min(int(np.ceil(max(ax, bx, cx) + grow)), size - 1); y0 = max(int(np.floor(min(ay, by, cy) - grow)), 0); y1 = min(int(np.ceil(max(ay, by, cy) + grow)), size - 1)
        la = np.hypot(cx - bx, cy - by); lb = np.hypot(ax - cx, ay - cy); lc = np.hypot(bx - ax, by - ay); s = abs(det)
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                w1 = ((x - ax) * (cy - ay) - (cx - ax) * (y - ay)) / det; w2 = ((bx - ax) * (y - ay) - (x - ax) * (by - ay)) / det; w0 = 1 - w1 - w2; inside = min(w0 * s / max(la, 1e-9), w1 * s / max(lb, 1e-9), w2 * s / max(lc, 1e-9))    # distance to the nearest edge, in texels
                if inside < -grow: continue
                inside = min(inside, 0.0)
                if inside > best[y, x]: best[y, x] = inside; face[y, x] = f; bary[y, x, 0] = w0; bary[y, x, 1] = w1; bary[y, x, 2] = w2

class Canvas:
    """One part of a person laid flat. pos and nrm are (size, size, 3) in metres; covered marks texels the mesh really uses."""
    def __init__(self, m, name, size, grow=2.0):
        self.m, self.size = m, size; self.tri = mx.tris(m, name).astype(np.int64); self.face = np.full((size, size), -1, np.int32); self.bary = np.zeros((size, size, 3), np.float32); uv = m.verts["uv"].astype(np.float64); _draw(uv, self.tri, size, self.face, self.bary, grow)
        self.on = self.face >= 0; b = np.clip(self.bary, 0, 1); self.bary = b / np.maximum(b.sum(-1, keepdims=True), 1e-6); self.pos = self.data(m.verts["pos"]); n = self.data(m.verts["normal"]); self.nrm = n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-6); self._w = None

    def data(self, per_point):
        """Spread one value per mesh point over the texture."""
        a = np.asarray(per_point, np.float32); a = a[:, None] if a.ndim == 1 else a; out = np.zeros((self.size, self.size, a.shape[1]), np.float32); t = self.tri[self.face[self.on]]; b = self.bary[self.on]
        out[self.on] = a[t[:, 0]] * b[:, :1] + a[t[:, 1]] * b[:, 1:2] + a[t[:, 2]] * b[:, 2:]; return out if a.shape[1] > 1 else out[..., 0]

    def bones(self, *names):
        """How strongly each texel follows any of these bones."""
        if self._w is None: self._w = mx.weights(self.m)
        return self.data(self._w[:, [mx.B[n] for n in names]].sum(1))

    def edge(self, points, radius):
        """1 at these points in space, falling to 0 at `radius` metres."""
        from scipy.spatial import cKDTree
        d = np.full(self.on.shape, 1e9, np.float32); d[self.on] = cKDTree(np.atleast_2d(points)).query(self.pos[self.on])[0]; return smooth(radius, 0, d)

    def fill(self, a):
        """Spread colours outward from the used area so small mip levels never pick up the background."""
        return spread(a, self.on)


def spread(a, on):
    a = a if a.ndim == 3 else a[..., None]; out, w = a * on[..., None], on.astype(np.float32); levels = [(out, w)]
    while min(w.shape) > 4: out = cv2.resize(out, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA).reshape(w.shape[0] // 2, w.shape[1] // 2, -1); w = cv2.resize(w, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA); levels.append((out, w))
    c = out / np.maximum(w, 1e-4)[..., None]
    for o, w in reversed(levels[:-1]): up = cv2.resize(c, (w.shape[1], w.shape[0]), interpolation=cv2.INTER_LINEAR).reshape(o.shape); k = np.clip(w, 0, 1)[..., None]; c = o + up * (1 - k)
    return c.astype(np.float32)


# ---------------------------------------------------------------- small tools
def smooth(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def luma(c): return c[..., 0] * 0.2126 + c[..., 1] * 0.7152 + c[..., 2] * 0.0722
def mix(a, b, k): k = np.asarray(k); k = k[..., None] if k.ndim == 2 and np.ndim(a) == 3 else k; return a * (1 - k) + np.asarray(b, np.float32) * k
def blur(a, r): return cv2.GaussianBlur(a, (0, 0), r) if r < 24 else cv2.resize(cv2.GaussianBlur(cv2.resize(a, None, fx=0.125, fy=0.125, interpolation=cv2.INTER_AREA), (0, 0), r / 8), (a.shape[1], a.shape[0]), interpolation=cv2.INTER_CUBIC)
def blur_in(a, w, r):
    """Blur that only listens to the area marked by w."""
    a = a if a.ndim == 3 else a[..., None]; n = blur(a * w[..., None], r); n = n if n.ndim == 3 else n[..., None]; return np.squeeze(n / np.maximum(blur(w.astype(np.float32), r), 1e-4)[..., None])

def noise(size, cell, seed=0, octaves=1):
    """Soft random noise around 0, about -1..1. `cell` is the size of a blob in texels."""
    r = np.random.default_rng(seed); out, amp, tot = np.zeros((size, size), np.float32), 1.0, 0.0
    for _ in range(octaves):
        n = max(int(size / cell) + 3, 4); g = r.normal(size=(n, n)).astype(np.float32); big = cv2.resize(g, (int(n * cell) + 1, int(n * cell) + 1), interpolation=cv2.INTER_CUBIC); out += big[:size, :size] * amp; tot += amp * amp; amp *= 0.55; cell = max(cell / 2, 1.0)
    return out / np.sqrt(tot) * 0.6

@numba.njit(cache=True)
def _hash(x, y, z):
    n = (x * 73856093) ^ (y * 19349663) ^ (z * 83492791); n = (n ^ (n >> 13)) * 1274126177; return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0

@numba.njit(cache=True)
def _noise3(p, out):
    for i in range(len(p)):
        x, y, z = p[i]; X, Y, Z = int(np.floor(x)), int(np.floor(y)), int(np.floor(z)); fx, fy, fz = x - X, y - Y, z - Z; fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy); fz = fz * fz * (3 - 2 * fz); s = 0.0
        for a in range(2):
            for b in range(2):
                for c in range(2): s += _hash(X + a, Y + b, Z + c) * (fx if a else 1 - fx) * (fy if b else 1 - fy) * (fz if c else 1 - fz)
        out[i] = s * 2 - 1

def noise3(pos, cell, octaves=3, seed=0):
    """Noise that lives in space (metres), so it runs unbroken over texture seams. About -1..1."""
    p = pos.reshape(-1, 3).astype(np.float64); tot, amp, out = 0.0, 1.0, np.zeros(len(p))
    for o in range(octaves): t = np.zeros(len(p)); _noise3(p / cell * 2 ** o + 37.2 * (seed + o + 1), t); out += t * amp; tot += amp; amp *= 0.5
    return (out / tot * 1.6).reshape(pos.shape[:-1]).astype(np.float32)

def bump(h, slope_scale=1.0):
    """Normal map from a height picture (height in texels); green up."""
    h = np.asarray(h, np.float32); gx = cv2.Sobel(h, cv2.CV_32F, 1, 0, ksize=3) / 8 * slope_scale; gy = cv2.Sobel(h, cv2.CV_32F, 0, 1, ksize=3) / 8 * slope_scale; n = np.stack([-gx, gy, np.ones_like(h)], -1); return n / np.linalg.norm(n, axis=-1, keepdims=True) * 0.5 + 0.5

def add_normal(base, detail, k=1.0):
    """Lay a fine normal map over a coarse one."""
    a, b = base * 2 - 1, detail * 2 - 1; k = np.asarray(k, np.float32); k = k[..., None] if k.ndim == 2 else k; x = a[..., :2] / np.maximum(a[..., 2:], 0.15) + b[..., :2] / np.maximum(b[..., 2:], 0.15) * k; n = np.concatenate([x, np.ones_like(x[..., :1])], -1); return n / np.linalg.norm(n, axis=-1, keepdims=True) * 0.5 + 0.5

def recolor(c, mask, target, keep=0.6, contrast=1.0, on=None, blocks=1):
    """Dye cloth: keep its light and dark (and `keep` of its own colour drift), give it a new average colour (display values 0..1).
    on: texels the mesh really uses; blocks: panels of different colours that should all come out alike."""
    t = np.asarray(target, np.float32); w = (mask > 0.5) if on is None else (mask > 0.5) & on; w = w if w.any() else mask > -1; l = luma(c); mid = np.full(l.shape, max(float(np.median(l[w])), 0.02), np.float32); ref = np.broadcast_to(np.median(c[w] / np.maximum(l[w], 0.02)[:, None], axis=0), c.shape)
    if blocks > 1:
        cv2.setRNGSeed(1); px = c[w].astype(np.float32); pick = px[:: max(len(px) // 40000, 1)]; _, _, mids = cv2.kmeans(pick, blocks, None, (3, 30, 1e-4), 3, cv2.KMEANS_PP_CENTERS); lab = np.argmin(((cv2.medianBlur((c * 255).astype(np.uint8), 5) / 255.0)[..., None, :] - mids) ** 2 @ np.ones(3), -1); mid = np.maximum(luma(mids)[lab], 0.02).astype(np.float32); ref = (mids / np.maximum(luma(mids), 0.02)[:, None])[lab]
    rel = np.clip(l / mid, 0, 4) ** contrast; own = c / np.maximum(l, 0.02)[..., None] / np.maximum(ref, 0.05); out = t * rel[..., None] * mix(np.ones_like(own), np.clip(own, 0.5, 2), np.full(l.shape, keep, np.float32)); return mix(c, np.clip(out, 0, 1), mask)

def heal(c, mask, on=None):
    """Remove a print or a mark: fill it from its surroundings, then put fabric-sized grain back."""
    m8 = (cv2.dilate(mask.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0); src = c.copy(); keep = ~m8 if on is None else (~m8 & on); soft = spread(src, keep); fine = src - blur(src, 6); y, x = np.nonzero(m8)
    if not len(y): return c
    dy = int(np.ptp(y)) + 24; shift = dy if y.max() + dy < c.shape[0] - 8 else -dy; g = np.zeros_like(c); yy = np.clip(y + shift, 0, c.shape[0] - 1); good = keep[yy, x]; g[y, x] = fine[yy, x] * good[:, None]; k = blur(m8.astype(np.float32), 2.5); k = np.maximum(k, m8); return mix(c, np.clip(soft + g, 0, 1), k)

def grain(size, seed, lo=0.6, hi=1.6):
    r = np.random.default_rng(seed); a = r.normal(size=(size, size)).astype(np.float32); return cv2.GaussianBlur(a, (0, 0), lo) * 2.2 - cv2.GaussianBlur(a, (0, 0), hi) * 2.2

@numba.njit(cache=True)
def _strokes(out, tone, xs, ys, an, ln, wd, tn, bend, fade):
    H, W = out.shape
    for i in range(len(xs)):
        x, y, a, n = xs[i], ys[i], an[i], max(int(ln[i] * 1.5), 2)
        for k in range(n):
            t = k / (n - 1); r = wd[i] * (1 - 0.65 * t); s = 1 - fade * t * t; R = int(np.ceil(r + 0.7)); X, Y = int(x), int(y)
            for v in range(max(Y - R, 0), min(Y + R + 2, H)):
                for u in range(max(X - R, 0), min(X + R + 2, W)):
                    c = min(max(r + 0.5 - np.hypot(u - x, v - y), 0.0), 1.0) * s
                    if c > out[v, u]: out[v, u] = c; tone[v, u] = tn[i]
            x += np.cos(a) * ln[i] / (n - 1); y += np.sin(a) * ln[i] / (n - 1); a += bend[i] / n

def strokes(mask, angle, length, width=0.7, per=16.0, seed=1, messy=0.25, bend=0.0, fade=0.6):
    """Draw many short hairs into a picture. mask: where (0..1, also how dense); angle: 0 points right, pi/2 down (number or picture); length and width in texels; per: texels per hair.
    Returns how covered each texel is and a random tone per hair (about 0.6 to 1.4)."""
    s = mask.shape[0]; r = np.random.default_rng(seed); n = int(s * s / per); x, y = r.random(n) * s, r.random(n) * s; q = (y.astype(int), x.astype(int)); ok = r.random(n) < mask[q]; x, y = x[ok], y[ok]; q = (y.astype(int), x.astype(int)); a = (angle[q] if np.ndim(angle) else np.full(len(x), float(angle))) + r.normal(0, messy, len(x)); L = (length[q] if np.ndim(length) else length) * r.uniform(0.6, 1.3, len(x)); b = (bend[q] if np.ndim(bend) else bend) + r.normal(0, messy, len(x)); out, tone = np.zeros((s, s), np.float32), np.ones((s, s), np.float32)
    _strokes(out, tone, x, y, a, L, width * r.uniform(0.7, 1.3, len(x)), np.clip(r.normal(1, 0.2, len(x)), 0.5, 1.6), b, float(fade)); return out, tone

def ramp(tones, x):
    """Colour between a few given colours (0-255) at x = 0..1."""
    T = np.array(tones, np.float32) / 255; x = np.clip(x, 0, 1) * (len(T) - 1); a = np.minimum(x.astype(int), max(len(T) - 2, 0)); f = (x - a)[..., None]; return T[a] * (1 - f) + T[np.minimum(a + 1, len(T) - 1)] * f

def region(size, points, soft=0.006):
    """Filled outline on a picture; points are fractions of its size."""
    a = np.zeros((size, size), np.uint8); cv2.fillPoly(a, [(np.array(points) * size * 16).astype(np.int32)], 255, cv2.LINE_AA, 4); return blur(a.astype(np.float32) / 255, max(soft * size, 0.6))

def path(points, n=60):
    """A smooth curve through a few points."""
    from scipy.interpolate import CubicSpline
    p = np.array(points, float); t = np.append(0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))); return CubicSpline(t, p)(np.linspace(0, t[-1], n)) if len(p) > 2 else p[0] + (p[-1] - p[0]) * np.linspace(0, 1, n)[:, None]

def line(size, points, radius, soft=1.0, taper=0.0, wobble=0.0):
    """1 along a curve on a picture, falling to 0 at `radius` (fractions of its size). taper: how much it thins out toward both ends; wobble: how unsteady it is, in radii."""
    t = np.linspace(0, 1, 90); q = path(points, 90) * size; R = radius * size * (1 - taper + taper * np.sin(np.pi * t) ** 0.6); q = q + noise(90, 9, 3, 2)[:2].T * wobble * radius * size; lo, hi = np.maximum(q.min(0) - R.max() - 3, 0).astype(int), np.minimum(q.max(0) + R.max() + 4, size).astype(int); y, x = np.mgrid[lo[1]:hi[1], lo[0]:hi[0]]; d = np.full(x.shape, 9.0)
    for (a, b), r in zip(q, R): d = np.minimum(d, np.hypot(x - a, y - b) / max(r, 0.4))
    out = np.zeros((size, size), np.float32); out[lo[1]:hi[1], lo[0]:hi[0]] = smooth(1, 0, d) ** soft; return out

def bump_angle(cv, direction):
    """Which way a direction in space runs across the picture, in radians (0 right, pi/2 down). Lets painted hair and drips follow the body."""
    p = cv.pos; ok = cv.on; du = (np.roll(p, -1, 1) - np.roll(p, 1, 1)) * (ok & np.roll(ok, -1, 1) & np.roll(ok, 1, 1))[..., None]; dv = (np.roll(p, -1, 0) - np.roll(p, 1, 0)) * (ok & np.roll(ok, -1, 0) & np.roll(ok, 1, 0))[..., None]; return np.arctan2(dv @ direction, du @ direction).astype(np.float32)
