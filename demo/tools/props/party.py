#!/usr/bin/env python3
"""Makes what the winners hold and dance round: a bottle of beer with its cap, a wide hat, two shakers, a fire. Everything is ours: shapes, label, patterns.

  python3 tools/props/party.py [name ...]        writes assets/props/party/<name>.dfm and its pictures; then run tools/phone/shrink for the phone

Metres. Where the middle and the axes lie is a promise to the clips:
  bottle    the middle of the grip, +Y to the mouth; 23 cm high, 6 cm thick        shaker_l, shaker_r   the middle of the handle, +Y to the head; 24 cm long
  hat       where the top of a head touches it, +Y up, +Z to the front              fire                 on the ground in its middle
  cap       its middle, +Y up
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); DEMO = os.path.join(HERE, "..", ".."); sys.path.insert(0, os.path.join(HERE, ".."))
from dfio import Mesh, make_verts, fix_tangents
OUT = os.path.join(DEMO, "assets", "props", "party"); FONTS = os.path.join(DEMO, "tools", "env", "fonts"); R = np.random.default_rng(7)


# ---------------------------------------------------------------- shapes
class Shape:
    def __init__(self, p, t, uv, n=None, color=(255, 255, 255, 255)):
        self.p, self.t, self.uv, self.color = np.asarray(p, float), np.asarray(t, int).reshape(-1, 3), np.asarray(uv, float), np.tile(np.array(color, np.uint8), (len(p), 1)); self.n = smooth_normals(self.p, self.t) if n is None else np.asarray(n, float)

    def moved(self, fn): self.p = fn(self.p); self.n = smooth_normals(self.p, self.t); return self


def unit(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def smooth_normals(p, t):
    """Corners that share a place share a normal."""
    key = np.unique(np.round(p * 2e4).astype(np.int64), axis=0, return_inverse=True)[1].reshape(-1); f = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]]); s = np.zeros((key.max() + 1, 3))
    for k in range(3): np.add.at(s, key[t[:, k]], f)
    return unit(s[key])


def spun(profile, n=36, squash=None, us=(0.0, 1.0), vs=None, soft=None):
    """A profile of (radius, y), bottom to top, spun round Y with the seam at the back. squash(y): how wide and how deep at that height. Corners sharper than `soft` in the profile are cut by doubling the point."""
    q = np.asarray(profile, float); ln = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; ln = ln / ln[-1]; v = ln if vs is None else np.asarray(vs, float); a = np.pi + 2 * np.pi * np.arange(n + 1) / n
    P = np.stack([q[:, :1] * np.sin(a), np.repeat(q[:, 1:], n + 1, 1), q[:, :1] * np.cos(a)], -1); UV = np.stack([np.tile(us[0] + (us[1] - us[0]) * np.arange(n + 1) / n, (len(q), 1)), np.tile(v[:, None], (1, n + 1))], -1)
    if squash is not None: s = np.array([squash(y) for y in q[:, 1]]); P[..., 0] *= s[:, None, 0]; P[..., 2] *= s[:, None, 1]
    i, j = np.meshgrid(np.arange(len(q) - 1), np.arange(n), indexing="ij"); o = (i * (n + 1) + j).ravel(); t = np.concatenate([np.stack([o, o + 1, o + n + 2], -1), np.stack([o, o + n + 2, o + n + 1], -1)]); P, UV = P.reshape(-1, 3), UV.reshape(-1, 2)
    good = np.linalg.norm(np.cross(P[t[:, 1]] - P[t[:, 0]], P[t[:, 2]] - P[t[:, 0]]), axis=-1) > 1e-13; return Shape(P, t[good], UV)


def ball(n=3):
    """A round stone or a bead before it is given its shape."""
    g = (1 + 5 ** 0.5) / 2; v = [(-1, g, 0), (1, g, 0), (-1, -g, 0), (1, -g, 0), (0, -1, g), (0, 1, g), (0, -1, -g), (0, 1, -g), (g, 0, -1), (g, 0, 1), (-g, 0, -1), (-g, 0, 1)]; v = [np.array(x) / np.linalg.norm(x) for x in v]
    t = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    for _ in range(n):
        mid, out = {}, []
        def m(a, b):
            k = (min(a, b), max(a, b))
            if k not in mid: x = v[a] + v[b]; v.append(x / np.linalg.norm(x)); mid[k] = len(v) - 1
            return mid[k]
        for a, b, c in t: x, y, z = m(a, b), m(b, c), m(c, a); out += [(a, x, z), (b, y, x), (c, z, y), (x, y, z)]
        t = out
    return np.array(v), np.array(t)


def bumps(p, seed, size, octaves=3):
    """Smooth noise for solid shapes."""
    r = np.random.default_rng(seed); s = np.zeros(len(p))
    for o in range(octaves):
        for _ in range(7): d = unit(r.normal(size=3)); s += np.sin(p @ d * (size * 2 ** o) * r.uniform(0.7, 1.3) + r.uniform(0, 6.28)) / 2 ** o / 7
    return s


def save(name, parts):
    """parts: [(material, Shape)]"""
    m = Mesh(); m.subs = []; V, I, base = [], [], 0; by = {}
    for mat, s in parts: by.setdefault(mat, []).append(s)
    for mat, shapes in by.items():
        first = sum(len(i) for i in I); count = 0
        for s in shapes: v = make_verts(s.p, s.n, s.uv); v["color"] = s.color; V.append(v); I.append(s.t.ravel() + base); base += len(s.p); count += s.t.size
        m.subs.append([mat, first, count])
    m.verts = np.concatenate(V); m.indices = np.concatenate(I).astype("<u4"); fix_tangents(m); m.save(os.path.join(OUT, name + ".dfm")); lo, hi = m.verts["pos"].min(0), m.verts["pos"].max(0); print(f"{name}: {len(m.indices) // 3} triangles, {np.round((hi - lo) * 100, 1)} cm, y {lo[1]:.3f} to {hi[1]:.3f}")


# ---------------------------------------------------------------- pictures
def noise(w, h, cell, seed, octaves=4):
    """Cloudy noise that goes on at its edges, 0 to 1."""
    r = np.random.default_rng(seed); s = np.zeros((h, w)); k = 0
    for o in range(octaves):
        c = max(int(cell / 2 ** o), 1); gw, gh = max(w // c, 1), max(h // c, 1); g = r.random((gh, gw)); y, x = np.mgrid[0:h, 0:w]; fx, fy = x / w * gw, y / h * gh; x0, y0 = fx.astype(int), fy.astype(int); tx, ty = fx - x0, fy - y0; tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
        s += (g[y0 % gh, x0 % gw] * (1 - tx) * (1 - ty) + g[y0 % gh, (x0 + 1) % gw] * tx * (1 - ty) + g[(y0 + 1) % gh, x0 % gw] * (1 - tx) * ty + g[(y0 + 1) % gh, (x0 + 1) % gw] * tx * ty) / 2 ** o; k += 1 / 2 ** o
    return s / k


def picture(a, name, q=90): Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUT, name), **({"quality": q, "subsampling": 0} if name.endswith("jpg") else {}))
def bump_map(h, strength, name): gx, gy = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * strength, (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * strength; picture(unit(np.stack([-gx, gy, np.ones_like(h)], -1)) * 0.5 + 0.5, name, 92)      # Y up, as the game wants it
def orm(ao, rough, metal, name): picture(np.stack(np.broadcast_arrays(ao, rough, metal), -1).astype(float), name)
def font(file, size): return ImageFont.truetype(os.path.join(FONTS, file), size)
def centred(d, x, y, s, f, fill, track=0):
    w = sum(d.textlength(c, font=f) + track for c in s) - track; x -= w / 2
    for c in s: d.text((x, y), c, font=f, fill=fill, anchor="ls"); x += d.textlength(c, font=f) + track


def label(w, h):
    """PUMPJACK LAGER: a pumpjack before a low sun, in cream, red and brown."""
    k = 3; im = Image.new("RGB", (w * k, h * k), (236, 222, 190)); d = ImageDraw.Draw(im); W, H = w * k, h * k; red, brown, gold = (150, 34, 26), (52, 30, 20), (204, 150, 58)
    d.rectangle([0, 0, W, H * 0.045], fill=red); d.rectangle([0, H * 0.955, W, H], fill=red); d.rectangle([0, H * 0.06, W, H * 0.072], fill=gold); d.rectangle([0, H * 0.928, W, H * 0.94], fill=gold)
    cx, cy, r = W / 2, H * 0.335, H * 0.215
    for i in range(24): a = np.pi * (i + 0.5) / 24; d.polygon([(cx + np.cos(a - 0.035) * r * 1.03, cy - np.sin(a - 0.035) * r * 1.03), (cx + np.cos(a + 0.035) * r * 1.03, cy - np.sin(a + 0.035) * r * 1.03), (cx + np.cos(a) * r * 1.55, cy - np.sin(a) * r * 1.55)], fill=gold)
    d.pieslice([cx - r, cy - r, cx + r, cy + r], 180, 360, fill=(222, 120, 44)); d.rectangle([cx - W * 0.34, cy, cx + W * 0.34, cy + H * 0.008], fill=brown)
    L = lambda pts, wd: d.line([(cx + x * r, cy - y * r) for x, y in pts], fill=brown, width=int(wd * r), joint="curve")      # the jack: a frame, a walking beam, the head, the weight
    L([(-0.02, 0.98), (-0.34, 0)], 0.075); L([(-0.02, 0.98), (0.30, 0)], 0.075); L([(-0.22, 0.40), (0.18, 0.40)], 0.05); L([(-0.78, 0.74), (0.74, 1.14)], 0.12); d.pieslice([cx + 0.48 * r, cy - 1.52 * r, cx + 1.06 * r, cy - 0.66 * r], -62, 78, fill=brown); L([(0.98, 0.92), (0.98, 0)], 0.035); L([(-0.74, 0.74), (-0.66, 0.24)], 0.06); d.ellipse([cx - 0.92 * r, cy - 0.44 * r, cx - 0.44 * r, cy + 0.02 * r], fill=brown)
    centred(d, cx, H * 0.635, "PUMPJACK", font("AlfaSlabOne-Regular.ttf", int(H * 0.215)), red, W * 0.002); centred(d, cx, H * 0.79, "LAGER", font("Rye-Regular.ttf", int(H * 0.135)), brown, W * 0.022); centred(d, cx, H * 0.895, "BREWED OUT WHERE THE ROAD ENDS", font("Overpass.ttf", int(H * 0.050)), brown, W * 0.004)
    return np.asarray(im.resize((w, h), Image.LANCZOS)).astype(float) / 255


def bottle():
    # one picture: the lower half is the glass, the upper half the paper that goes round it
    W, H = 1024, 1024; al = np.zeros((H, W, 3)); g = noise(W, H, 160, 1); al[:] = np.array([0.34, 0.165, 0.055]) * (0.85 + 0.3 * g[..., None]); rough = np.full((H, W), 0.10) + 0.05 * noise(W, H, 90, 2); cold = noise(W, H, 8, 5, 2); h = np.zeros((H, W))
    lab = label(1024, 400); wear = noise(1024, 400, 60, 3); al[24:424] = lab * (0.90 + 0.12 * wear[..., None]); rough[24:424] = 0.52 + 0.1 * wear; neck = Image.new("RGB", (W * 2, 300), (150, 34, 26)); d = ImageDraw.Draw(neck); d.rectangle([0, 14, W * 2, 24], fill=(204, 150, 58)); d.rectangle([0, 276, W * 2, 286], fill=(204, 150, 58))
    for i in range(4): centred(d, W * 2 * (i + 0.5) / 4, 205, "PUMPJACK", font("AlfaSlabOne-Regular.ttf", 92), (236, 222, 190))
    al[440:590] = np.asarray(neck.resize((W, 150), Image.LANCZOS)).astype(float) / 255; rough[440:590] = 0.45; drops = np.zeros((H, W)); yy, xx = np.mgrid[-9:10, -9:10]      # it comes out of ice: small drops on the glass
    for _ in range(900):
        x, y, r = R.integers(10, W - 10), R.integers(620, H - 10), R.uniform(1.2, 4.2) ** 1.25; drops[y - 9:y + 10, x - 9:x + 10] = np.maximum(drops[y - 9:y + 10, x - 9:x + 10], np.sqrt(np.clip(1 - (xx ** 2 + yy ** 2) / (r * r), 0, 1)) * r / 8) if y - 9 >= 600 and y + 10 <= H else 0
    h += drops; rough = np.where(drops > 0.02, 0.05, rough); picture(al, "bottle.jpg"); orm(np.ones((H, W)), rough, 0.0, "bottle_orm.jpg"); bump_map(h, 2.6, "bottle_n.jpg"); V = lambda y0, y1, n: np.linspace(1 - 1 + y0 / H, y1 / H, n)
    body = [(0.0, -0.0715), (0.018, -0.0725), (0.0235, -0.0750), (0.0275, -0.0745), (0.0297, -0.0712), (0.0300, -0.066), (0.0300, -0.052)]; up = [(0.0300, 0.040), (0.0300, 0.0455), (0.0292, 0.055), (0.0268, 0.065), (0.0228, 0.0755), (0.0190, 0.085), (0.0163, 0.0945), (0.0150, 0.103)]; top = [(0.0138, 0.1290), (0.0133, 0.138), (0.0131, 0.1415), (0.0146, 0.1425), (0.0150, 0.1450), (0.0144, 0.1478), (0.0131, 0.1490), (0.0131, 0.1528), (0.0122, 0.1548), (0.0100, 0.1550), (0.0092, 0.1530), (0.0092, 0.128), (0.0, 0.127)]
    glass = lambda q, a, b: spun(q, 40, us=(0, 1), vs=V(a, b, len(q)))
    parts = [("party_bottle", glass(body, 1000, 860)), ("party_bottle", glass(up, 850, 720)), ("party_bottle", glass(top, 710, 620))]
    paper = spun([(0.0300, -0.052), (0.0304, -0.0516), (0.0304, 0.0396), (0.0300, 0.040)], 40, us=(-0.16, 1.16), vs=np.array([424, 420, 28, 24]) / H); ring = spun([(0.0150, 0.103), (0.01535, 0.1034), (0.01415, 0.1286), (0.0138, 0.129)], 40, us=(0, 1), vs=np.array([590, 586, 444, 440]) / H)
    for s in (paper, ring): s.color[:, 2] = 0; parts.append(("party_bottle", s))      # blue 0: paper, the beer does not shine through it
    paper.uv[:, 0] = np.clip(paper.uv[:, 0], 0.004, 0.996); save("bottle", parts)


def cap():
    W = 256; y, x = np.mgrid[0:W, 0:W]; d = np.hypot(x - W / 2, y - W / 2) / (W / 2); al = np.where((d < 0.66)[..., None], [0.60, 0.13, 0.09], [0.78, 0.62, 0.30]); al = np.where((d > 0.86)[..., None], [0.60, 0.13, 0.09], al); im = Image.fromarray((al * 255).astype(np.uint8)); dr = ImageDraw.Draw(im); dr.text((W / 2, W / 2 + 2), "P", font=font("AlfaSlabOne-Regular.ttf", 110), fill=(236, 222, 190), anchor="mm"); picture(np.asarray(im) / 255.0, "cap.jpg")
    s = spun([(0.0158, -0.0042), (0.0150, -0.0010), (0.0143, 0.0016), (0.0128, 0.0026), (0.0, 0.0030)], 63); a = np.arctan2(s.p[:, 0], s.p[:, 2]); low = np.clip((0.0020 - s.p[:, 1]) / 0.006, 0, 1); s.p *= 1; r = 1 + 0.055 * low * np.cos(21 * a); s.p[:, 0] *= r; s.p[:, 2] *= r; s.n = smooth_normals(s.p, s.t); s.uv = np.stack([0.5 + s.p[:, 0] / 0.0165 * 0.5, 0.5 - s.p[:, 2] / 0.0165 * 0.5], -1); inner = Shape(s.p * [0.97, 0.9, 0.97], s.t[:, ::-1], np.full((len(s.p), 2), 0.93)); save("cap", [("party_cap", s), ("party_cap", inner)])


def hat():
    """Black felt, silver thread. u goes round, v from the top of the crown out to the edge of the brim; the right part of the picture is plain felt for the inside."""
    W, H = 2048, 1024; u, v = np.meshgrid((np.arange(W) + 0.5) / W, (np.arange(H) + 0.5) / H); felt = noise(W, H, 12, 11, 3); fuzz = noise(W, H, 300, 12); thread = np.zeros((H, W))
    def line(dist, width): return np.clip(1.5 - np.abs(dist) / width, 0, 1)
    def repeat(n): x = (u * n) % 1 - 0.5; return x, np.floor(u * n)
    # the brim: a running wave with leaves between two cords, points towards the crown, and small stars
    def band(v0, v1, n, turn=1):
        x, _ = repeat(n); y = (v - (v0 + v1) / 2) / (v1 - v0); wave = 0.26 * np.sin(2 * np.pi * x) * turn; out = line(y - wave, 0.050) * (np.abs(y) < 0.5)
        for s in (-1, 1):
            cx, cy = x - 0.25 * s, y + 0.06 * s * turn; rr = np.hypot(cx * 1.25, cy); th = np.arctan2(cy, cx * 1.25); out = np.maximum(out, line(rr - 0.115 - 0.020 * th * s, 0.030) * (rr < 0.21)); out = np.maximum(out, np.clip(1.6 - rr / 0.045, 0, 1))
            for k in range(3): lx, ly = x - s * (0.08 + 0.10 * k) + 0.02, y - wave - 0.13 * s * (-1) ** k; c, sn = np.cos(0.9 * s), np.sin(0.9 * s); a, b = lx * 1.3 * c + ly * sn, -lx * 1.3 * sn + ly * c; out = np.maximum(out, np.clip(1.5 - np.hypot(a / 0.075, b / 0.028), 0, 1))
        return np.clip(out, 0, 1)
    for a, w in ((0.985, 0.006), (0.962, 0.003), (0.800, 0.004), (0.786, 0.002)): thread = np.maximum(thread, line(v - a, w))
    thread = np.maximum(thread, band(0.805, 0.958, 14) * ((v > 0.805) & (v < 0.958))); x, _ = repeat(28); tip = np.abs(x) * 2; thread = np.maximum(thread, line(v - (0.782 - 0.055 * (1 - tip)), 0.0030) * (v > 0.72) * (v < 0.79)); thread = np.maximum(thread, np.clip(1.4 - np.hypot(x * 4.0, (v - 0.710) / 0.018) / 0.42, 0, 1))
    # the crown: a cord round its foot, and six tall leaves that grow up it
    for a, w in ((0.474, 0.006), (0.452, 0.0025), (0.405, 0.0025)): thread = np.maximum(thread, line(v - a, w))
    thread = np.maximum(thread, band(0.408, 0.450, 18, -1) * ((v > 0.408) & (v < 0.450))); x, _ = repeat(6); t = np.clip((0.398 - v) / 0.245, 0, 1); leaf = 0.30 * np.sin(np.pi * np.clip(t, 0, 1) ** 0.8) * (1 - 0.35 * t); thread = np.maximum(thread, line(np.abs(x) - leaf, 0.012) * (t > 0) * (t < 1)); thread = np.maximum(thread, line(np.abs(x) - leaf * 0.62, 0.008) * (t > 0.06) * (t < 0.86)); thread = np.maximum(thread, line(x, 0.007) * (t > 0.05) * (t < 0.80)); thread = np.maximum(thread, line(((t * 9 - np.abs(x) * 9) % 1) - 0.5, 0.13) * (np.abs(x) < leaf * 0.60) * (t > 0.08) * (t < 0.80)); x2, _ = repeat(6); x2 = ((u * 6 + 0.5) % 1) - 0.5; thread = np.maximum(thread, np.clip(1.5 - np.hypot(x2 * 3.1, (v - 0.335) / 0.05) / 0.5, 0, 1) * (np.hypot(x2 * 3.1, (v - 0.335) / 0.05) > 0.28))
    stitch = 0.72 + 0.28 * np.sin(2 * np.pi * (u * 620 + v * 210)); al = np.array([0.020, 0.019, 0.021]) * (0.75 + 0.5 * felt[..., None]) * (0.85 + 0.3 * fuzz[..., None]); silver = np.array([0.74, 0.73, 0.70]) * (0.62 + 0.38 * stitch[..., None]); k = np.clip(thread * 1.4, 0, 1)[..., None]; al = al * (1 - k) + silver * k
    picture(al, "hat.jpg", 88); orm(1 - 0.12 * felt, 0.94 - 0.50 * k[..., 0], 0.55 * k[..., 0], "hat_orm.jpg"); bump_map(0.10 * felt + 1.1 * np.clip(thread, 0, 1) * (0.55 + 0.45 * stitch), 1.6, "hat_n.jpg")
    foot = -0.088; wide = lambda y: np.array([0.1060, 0.1230]) / 0.0965      # the head it sits on: narrower than it is deep
    crown = [(0.0, 0.082), (0.014, 0.0815), (0.028, 0.0785), (0.040, 0.0715), (0.049, 0.060), (0.0565, 0.044), (0.064, 0.022), (0.072, -0.004), (0.080, -0.032), (0.0870, -0.058), (0.0935, -0.078), (0.0965, foot)][::-1]
    brim = [(0.0965, foot), (0.108, -0.0925), (0.126, -0.0955), (0.150, -0.0965), (0.176, -0.0945), (0.200, -0.0885), (0.222, -0.0775), (0.240, -0.0620), (0.252, -0.0450), (0.259, -0.0290), (0.2625, -0.0180)]; brim = [(0.0965 + (r - 0.0965) * 1.12, y) for r, y in brim]
    def spread(q, a, b): q = np.array(q); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; return a + (b - a) * l / l[-1]
    def out_round(p):                                            # oval at the head, a circle at the edge; the brim dips a little before and behind, and a fold runs over the top of the crown
        r = np.hypot(p[:, 0], p[:, 2]); k = np.clip((r - 0.0965) / 0.13, 0, 1)[:, None]; s = wide(0) * (1 - k) + np.array([1.0, 1.0]) * k; q = p.copy(); q[:, 0] *= s[:, 0]; q[:, 2] *= s[:, 1]; q[:, 1] += k[:, 0] * (0.012 * np.cos(2 * np.arctan2(p[:, 0], p[:, 2]) + np.pi)); top = np.clip((p[:, 1] - 0.030) / 0.05, 0, 1); q[:, 1] -= top * 0.020 * np.exp(-(q[:, 0] / 0.013) ** 2) * (np.abs(q[:, 2]) < 0.09); return q
    n = 64; c = spun(crown, n, vs=spread(crown, 0.478, 0.0)).moved(out_round); b = spun(brim[::-1], n, vs=spread(brim[::-1], 0.992, 0.482)).moved(out_round)
    shell = lambda q, d: [(max(r - d * 0.9, 0), y - d * 0.55) for r, y in q]
    inside = spun(shell(crown, 0.004), n, vs=np.full(len(crown), 0.60)).moved(out_round); inside.t = inside.t[:, ::-1]; inside.n = -inside.n; under = spun([(r, y - 0.0042) for r, y in brim[::-1]], n, vs=spread(brim[::-1], 0.992, 0.482)).moved(out_round); under.t = under.t[:, ::-1]; under.n = -under.n      # the underside carries the same pattern
    a = np.linspace(0, 2 * np.pi, 9); cord = [(0.2827 + 0.0052 * np.sin(x), -0.0185 + 0.0052 * np.cos(x)) for x in a][::-1]; edge = spun(cord, n, vs=np.full(9, 0.985)).moved(out_round); band = spun([(0.0980, foot - 0.001), (0.1005, foot + 0.004), (0.0992, foot + 0.012), (0.0950, foot + 0.0165)], n, vs=np.linspace(0.462, 0.476, 4)).moved(out_round); save("hat", [("party_hat", x) for x in (c, b, inside, under, edge, band)])


def shakers():
    for side, main, second in (("l", (0.55, 0.075, 0.045), (0.93, 0.66, 0.20)), ("r", (0.035, 0.27, 0.27), (0.90, 0.80, 0.62))):
        W, H = 1024, 512; u, v = np.meshgrid((np.arange(W) + 0.5) / W, (np.arange(H) + 0.5) / H); w = noise(W, H, 200, 31); grain = np.sin(2 * np.pi * (u * 46 + 2.2 * noise(W, H, 240, 32) + v * 1.5)) * 0.5 + 0.5; wood = np.array([0.50, 0.27, 0.115]) * (0.72 + 0.35 * grain[..., None]) * (0.85 + 0.3 * w[..., None]); al = wood.copy(); cream, dark = np.array([0.88, 0.80, 0.62]), np.array([0.06, 0.035, 0.03])
        def put(mask, c): m = np.clip(mask, 0, 1)[..., None]; al[:] = al * (1 - m) + np.array(c) * m
        put((v < 0.56) * 1.0, main); put(((v > 0.235) & (v < 0.375)) * 1.0, cream)
        for y in (0.222, 0.388): put(np.clip(1.5 - np.abs(v - y) / 0.008, 0, 1), dark)
        x = (u * 10) % 1 - 0.5; put(((np.abs(x) * 0.17 + np.abs(v - 0.305)) < 0.056) * 1.0, main); put(((np.abs(x) * 0.17 + np.abs(v - 0.305)) < 0.026) * 1.0, second); x = (u * 10 + 0.5) % 1 - 0.5; put(((np.abs(x) * 0.17 + np.abs(v - 0.305)) < 0.014) * 1.0, dark); x = (u * 20) % 1 - 0.5
        put((np.hypot(x * 0.085, v - 0.455) < 0.013) * 1.0, second); put((np.hypot(x * 0.085, v - 0.155) < 0.011) * 1.0, second); x = (u * 12) % 1 - 0.5; put(((v < 0.085 - 0.05 * np.abs(x) * 2) & (v > 0.0)) * 1.0, second); put((np.abs(v - 0.515) < 0.012) * 1.0, cream); al *= (0.90 + 0.16 * noise(W, H, 40, 33)[..., None]); scuff = np.clip((noise(W, H, 22, 34, 3) - 0.70) * 9, 0, 1) * (v < 0.56); al = al * (1 - 0.55 * scuff[..., None]) + wood * 0.55 * scuff[..., None]
        picture(al, f"shaker_{side}.jpg"); orm(1.0, 0.26 + 0.10 * w + 0.35 * scuff, 0.0, f"shaker_{side}_orm.jpg")
        t = np.linspace(0, np.pi, 17); head = [(0.0350 * np.sin(x) ** 0.92, 0.1285 - 0.0470 * np.cos(x)) for x in t][::-1]; neck = [(0.0125, 0.0845), (0.0100, 0.078), (0.0088, 0.060), (0.0086, 0.030), (0.0092, 0.0), (0.0100, -0.030), (0.0112, -0.052), (0.0122, -0.0605), (0.0095, -0.0645), (0.0, -0.0650)]; h = [p for p in head if p[1] > 0.0845 or p[0] > 0.0125]; prof = (h + neck)[::-1]; top = len(neck); vs = np.r_[np.linspace(0.99, 0.57, top), np.linspace(0.555, 0.0, len(prof) - top)]; save(f"shaker_{side}", [(f"party_shaker_{side}", spun(prof, 32, vs=vs))])


def fire():
    """A ring of stones, five logs that lean on each other, and the embers between them. The flames are drawn by the game."""
    W = 512; g = noise(W, W, 120, 41, 5); f = noise(W, W, 14, 42, 3); al = np.array([0.33, 0.30, 0.27]) * (0.55 + 0.65 * g[..., None]) * (0.8 + 0.4 * f[..., None]); picture(al, "stone.jpg"); bump_map(0.9 * g + 0.5 * f, 2.2, "stone_n.jpg")
    y, x = np.mgrid[0:W, 0:W] / W; cells = noise(W, W, 34, 43, 2); bark = np.abs(np.sin(2 * np.pi * (x * 5 + 0.6 * noise(W, W, 90, 44)))) ** 0.6 * np.abs(np.sin(2 * np.pi * (y * 9 + 0.5 * cells))) ** 0.45; ash = np.clip((noise(W, W, 60, 45) - 0.55) * 4, 0, 1); al = np.array([0.050, 0.038, 0.030]) * (0.5 + bark[..., None]) + np.array([0.26, 0.25, 0.24]) * 0.45 * ash[..., None]; picture(al, "log.jpg"); bump_map(1.4 * bark, 2.0, "log_n.jpg")
    hot = np.clip(1 - bark * 1.9, 0, 1) ** 1.3 * np.clip((noise(W, W, 110, 46) - 0.30) * 2.6, 0, 1); picture(np.stack([hot, hot ** 2.0 * 0.42, hot ** 4 * 0.10], -1), "glow.jpg"); parts = []
    dist = np.full((W, W), 9.0); second = np.full((W, W), 9.0)
    for px, py in R.random((150, 2)):
        d = np.hypot((x - px + 0.5) % 1 - 0.5, (y - py + 0.5) % 1 - 0.5); second = np.minimum(second, np.maximum(d, dist)); dist = np.minimum(dist, d)
    e = np.clip((second - dist) * 16, 0, 1); coal = (1 - e) ** 1.2 + 0.30 * noise(W, W, 40, 47) ** 2; coal *= np.clip(0.35 + 1.3 * noise(W, W, 150, 48), 0, 1.3); picture(np.stack([np.clip(coal, 0, 1), np.clip(coal, 0, 1) ** 1.8 * 0.50, np.clip(coal, 0, 1) ** 3.5 * 0.16], -1), "ember.jpg")
    v, t = ball(3)
    for i in range(13):
        a = 2 * np.pi * (i + R.uniform(-0.16, 0.16)) / 13; s = np.array([R.uniform(0.070, 0.092), R.uniform(0.050, 0.072), R.uniform(0.058, 0.078)]); p = v * (1 + 0.20 * bumps(v, 100 + i, 2.2)[:, None] + 0.05 * bumps(v, 200 + i, 7)[:, None]) * s; p[:, 1] = np.where(p[:, 1] < 0, p[:, 1] * 0.55, p[:, 1]); c, sn = np.cos(a + R.uniform(-0.3, 0.3)), np.sin(a + R.uniform(-0.3, 0.3)); p = np.stack([p[:, 0] * c + p[:, 2] * sn, p[:, 1], -p[:, 0] * sn + p[:, 2] * c], -1); r = 0.385 + R.uniform(-0.012, 0.016); p += [np.sin(a) * r, 0.026, np.cos(a) * r]
        s = Shape(p, t, np.stack([np.arctan2(v[:, 0], v[:, 2]) / 2.2 + i * 0.37, v[:, 1] * 0.55 + i * 0.21], -1)); inner = np.clip(1 - (np.hypot(p[:, 0], p[:, 2]) - 0.31) / 0.07, 0, 1) * 0.72; s.color[:, 0] = np.clip(255 * (0.55 + p[:, 1] * 7) * (1 - 0.35 * inner), 40, 255); s.color[:, 3] = 255; s.soot = inner; parts.append(("party_stone", s))
    for i in range(6):                                          # the logs: feet out at the stones, heads together over the middle
        a = 2 * np.pi * (i + R.uniform(-0.2, 0.2)) / 6 + 0.25; lean = R.uniform(24, 38) * np.pi / 180; ln, rad = R.uniform(0.40, 0.50), R.uniform(0.026, 0.038); n = 12; q = [(rad * 0.2, 0.0), (rad * 0.98, 0.001), (rad, 0.02), (rad * 1.03, ln * 0.33), (rad * 0.97, ln * 0.66), (rad * 0.90, ln - 0.02), (rad * 0.80, ln - 0.004), (rad * 0.1, ln)]; s = spun(q, n, us=(0, 1), vs=np.array([0.02, 0.05, 0.10, 0.40, 0.68, 0.92, 0.97, 0.99])); w = 1 + 0.10 * bumps(s.p * 30 + i * 9, 300 + i, 1.0); s.p[:, 0] *= w; s.p[:, 2] *= w
        d = np.array([-np.sin(a) * np.cos(lean), np.sin(lean), -np.cos(a) * np.cos(lean)]); side = unit(np.cross(d, [0, 1, 0])); up = np.cross(side, d); foot = np.array([np.sin(a) * 0.30, 0.030, np.cos(a) * 0.30]); M = np.stack([side, d, up], 0); s.p = s.p @ M + foot; s.n = smooth_normals(s.p, s.t); s.color[:, 0] = np.clip(255 * (0.45 + s.p[:, 1] * 4), 60, 255); parts.append(("party_log", s)); far = Shape(s.p + s.n * 0.0009, s.t, s.uv, s.n); tri = far.p[far.t].mean(1); far.t = far.t[np.hypot(tri[:, 0], tri[:, 2]) < 0.215]; parts.append(("party_glow", far))
    k = 26; gx, gz = np.meshgrid(np.linspace(-0.34, 0.34, k), np.linspace(-0.34, 0.34, k)); p = np.stack([gx.ravel(), 0 * gx.ravel(), gz.ravel()], -1); rr = np.hypot(p[:, 0], p[:, 2]); p[:, 1] = 0.012 + 0.045 * np.clip(1 - rr / 0.30, 0, 1) + 0.016 * bumps(p, 400, 42, 2); i, j = np.meshgrid(np.arange(k - 1), np.arange(k - 1), indexing="ij"); o = (i * k + j).ravel(); t = np.concatenate([np.stack([o, o + k, o + k + 1], -1), np.stack([o, o + k + 1, o + 1], -1)]); t = t[(rr[t] < 0.345).all(1)]; bed = Shape(p, t, p[:, [0, 2]] * 2.3 + 0.5); parts.append(("party_ember", bed))
    for _, s in parts: s.color = s.color.astype(np.uint8)
    save("fire", parts)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True); every = {"bottle": bottle, "cap": cap, "hat": hat, "shakers": shakers, "fire": fire}
    for n in sys.argv[1:] or every: every[n]()
