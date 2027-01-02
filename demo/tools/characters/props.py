"""Things people wear, built from scratch: a felt cowboy hat, ball cap, pencil, hair tie, reading glasses on a beaded chain.

Everything is made at original avatar size, in the rest pose: Y up, the person looks along +Z.
"""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

import mesh as mx
import paint as pt
from dfio import make_verts


# ---------------------------------------------------------------- building blocks
def surface(rows, uv=None, closed=True, flip=False):
    """A sheet of quads through a (rows, columns, 3) grid of points. closed: the last column joins the first (texture seam kept).
    Its outside is the side from which rows run down and columns run to the right; flip: the other side."""
    P = np.asarray(rows, float)
    if closed: P = np.concatenate([P, P[:, :1]], 1)
    r, c = P.shape[:2]
    if uv is None: u, v = np.meshgrid(np.linspace(0, 1, c), np.linspace(0, 1, r)); uv = np.stack([u, v], -1)
    i = np.arange((r - 1) * c).reshape(r - 1, c)[:, :-1].ravel(); q = np.stack([i, i + c, i + 1, i + 1, i + c, i + c + 1], 1); q = q[:, [0, 2, 1, 3, 5, 4]] if flip else q
    return P.reshape(-1, 3), np.asarray(uv, float).reshape(-1, 2), q.reshape(-1)

def tube(path, radius, sides=8, closed=False, uv_scale=(1, 1), box=(0, 0, 1, 1)):
    """A pipe along a path of points. radius: one number, or one per point."""
    p = np.asarray(path, float); n = len(p); r = np.broadcast_to(np.asarray(radius, float), (n,)); d = np.roll(p, -1, 0) - np.roll(p, 1, 0) if closed else np.gradient(p, axis=0); d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
    up = np.array([0, 1.0, 0]) if abs(d[0, 1]) < 0.9 else np.array([1.0, 0, 0]); a = np.cross(d[0], up); a /= np.linalg.norm(a); A = [a]
    for i in range(1, n): a = A[-1] - d[i] * np.dot(A[-1], d[i]); A.append(a / max(np.linalg.norm(a), 1e-9))
    A = np.array(A); Bn = np.cross(d, A); t = np.arange(sides) * 2 * np.pi / sides; g = p[:, None] + r[:, None, None] * (A[:, None] * np.cos(t)[None, :, None] + Bn[:, None] * np.sin(t)[None, :, None])
    if closed: g = np.concatenate([g, g[:1]], 0)
    u, v = np.meshgrid(np.linspace(0, 1, sides + 1) * uv_scale[0], np.linspace(0, 1, len(g)) * uv_scale[1]); uv = np.stack([box[0] + (u % 1.0001) * (box[2] - box[0]), box[1] + (v % 1.0001) * (box[3] - box[1])], -1); return surface(g, uv, flip=True)

def solid(m, sheets, material="part", bone=None):
    """Collect sheets into a small mesh that shares the person's skeleton, with smooth normals."""
    out = mx.Mesh(); out.flags = 1; out.bone_names = list(m.bone_names); out.parent, out.bind_pos, out.bind_rot, out.inv_bind = m.parent, m.bind_pos.copy(), m.bind_rot.copy(), m.inv_bind.copy(); n, V, U, I = 0, [], [], []
    for p, uv, i in sheets: V.append(p); U.append(uv); I.append(np.asarray(i) + n); n += len(p)
    p, uv, i = np.concatenate(V), np.concatenate(U), np.concatenate(I).astype("<u4"); out.verts = make_verts(p, uv=uv); out.indices = i; out.subs = [[material, 0, len(i)]]; out.verts["normal"] = mx.smooth_normals(out); out.verts["weights"][:, 0] = 255
    if bone: out.verts["joints"][:, 0] = mx.B[bone]
    return out

def turn(p, about, x=0.0, y=0.0, z=0.0):
    """Rotate points about a place, in degrees."""
    import dfio
    return dfio.qrot(np.broadcast_to(dfio.euler(x, y, z), (len(p), 4)), np.asarray(p, float) - about) + about


# ---------------------------------------------------------------- the silverbelly
def skull(p, y, slope=0.0, hair=0.004):
    """Half width, half length and middle of the head at a height (measured on the mesh, hair included), for things that must fit it."""
    q = p.m.verts["pos"][np.unique(np.concatenate([mx.tris(p.m, "_head").ravel(), mx.tris(p.m, "_hair").ravel()]).astype(int))]; q = q[np.abs(q[:, 1] - y - slope * q[:, 2]) < 0.012]; return np.ptp(q[:, 0]) / 2 + hair, np.ptp(q[:, 2]) / 2 + hair, (q[:, 2].max() + q[:, 2].min()) / 2

def cowboy_hat(p, sit=1.742, lean=-5.0, cols=72):
    """Felt hat with a cattleman crease: crown, curled brim, ribbon band and inner sweat band. sit: height of the band on the head."""
    a = np.arange(cols) * 2 * np.pi / cols; s, c = np.sin(a), np.cos(a); hw, hl, mid = skull(p, sit, np.tan(np.radians(-lean)))      # a = 0 looks forward (+Z)
    oval = lambda grow: np.stack([(hw + grow) * s, np.zeros(cols), (hl + grow) * c], 1); H = 0.112; crown = []
    # Crown: from the middle of the top out over the shoulder and down to the band.
    prof = [(0.02, 1.0), (0.18, 1.0), (0.34, 0.998), (0.5, 0.992), (0.64, 0.98), (0.75, 0.955), (0.83, 0.91), (0.885, 0.84), (0.915, 0.74), (0.935, 0.6), (0.955, 0.45), (0.972, 0.3), (0.988, 0.15), (1.0, 0.0)]
    for r, h in prof:
        q = np.stack([hw * r * s, np.full(cols, H * h), hl * r * c], 1); x, z = q[:, 0], q[:, 2]; top = np.clip((h - 0.25) / 0.6, 0, 1)
        q[:, 1] += top * (0.010 * (z / hl) ** 2 - 0.004 + 0.006 * z / hl)                                         # a little higher at the front and back
        q[:, 1] -= 0.024 * np.exp(-(x / 0.0185) ** 2) * pt.smooth(-1.02, -0.62, z / hl) * pt.smooth(1.02, 0.35, z / hl) * top      # the long middle crease
        for side in (-1, 1): d = np.exp(-(((x - side * 0.049) / 0.022) ** 2 + ((z - 0.030) / 0.046) ** 2)); q[:, 1] -= 0.021 * d * top; q[:, 0] -= side * 0.010 * d * top      # thumb and finger dents
        pinch = np.exp(-(((z - hl) / 0.05) ** 2)) * np.clip(h - 0.35, 0, 1) * 1.5; q[:, 0] *= 1 - 0.14 * pinch; q[:, 2] -= 0.004 * pinch; crown.append(q)
    # Brim: out from the band, sides curled up, front and back dipped.
    side = np.abs(s) ** 1.7; width = 0.094 + 0.006 * np.abs(c); fall = lambda t: 0.060 * side * t ** 2.1 - 0.016 * (1 - side) * t ** 1.4 - 0.002 * t
    def leaf(t, under=0.0): q = oval(width * t * (1 - 0.13 * side * t)); q[:, 1] = fall(t) - under; return q
    felt = 0.0028; out, back = np.append(np.linspace(0.04, 0.93, 10), [0.982, 1]), np.append([1, 0.982], np.linspace(0.93, 0, 8)); brim = [leaf(t) for t in out]; below = [leaf(t, felt * min(1, (1 - t) * 12 + 0.35)) for t in back]; lip = (brim[-1] + below[0]) / 2 + np.stack([s, 0 * s, c], 1) * 0.001
    inner = [oval(g) + [0, h - felt, 0] for h, g in ((0.0, -0.002), (0.004, -0.0035), (0.022, -0.0060), (0.027, -0.0050), (0.030, -0.0120))]; band = [oval(g) * [1 - 0.03 * h / 0.024, 1, 1] + [0, h, 0] for h, g in ((0.0246, -0.0012), (0.0240, 0.0018), (0.0016, 0.0030), (0.0012, 0.0004))]
    # Texture: crown and brim are laid out as discs by distance along the felt, so its nap is never stretched. Band and sweat band are strips.
    S1, C1 = np.append(s, 0), np.append(c, 1); disc = lambda r, at, k: np.stack([at[0] + np.asarray(r)[:, None] * k * S1, at[1] + np.asarray(r)[:, None] * k * C1], -1); strip = lambda n, y0, y1: np.stack(np.meshgrid(np.linspace(0, 1, cols + 1), np.linspace(y0, y1, n)), -1)
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.array(crown), axis=0), axis=-1).mean(1))]) + 0.002; crown_uv = disc(run / run[-1], (0.24, 0.24), 0.23); rr, ru = (hl + out * 0.098) / (hl + 0.098), (hl + back * 0.098) / (hl + 0.098)
    sheets = [surface(crown, crown_uv), surface(brim, disc(rr, (0.74, 0.24), 0.23)), surface([brim[-1], lip, below[0]], disc([1, 1, 1], (0.74, 0.24), 0.23)), surface(below, disc(ru, (0.24, 0.74), 0.23)), surface(inner, strip(5, 0.945, 0.995)), surface(band, strip(4, 0.51, 0.55) * [0.48, 1] + [0.51, 0])]
    b = np.array([hw + 0.0040, 0.0125, 0.004]); g = np.array([[b + [0.0, dy, dz] for dz in np.linspace(-0.010, 0.010, 3)] for dy in (-0.0085, 0.0085)]); sheets.append(surface(g, np.stack(np.meshgrid(np.linspace(0.56, 0.60, 3), np.linspace(0.60, 0.63, 2)), -1), closed=False))
    at = np.array([0, sit, mid]); sheets = [(turn(v + at, at, x=lean), t, i) for v, t, i in sheets]; return solid(p.m, sheets, bone="Head")

def hat_pictures(size=1024, felt=(212, 201, 184), ribbon=(92, 76, 62), seed=3, straw=0.0):
    """Silverbelly felt: pale grey-tan, brushed smooth, a little handling dirt at the pinch and the brim edge. straw: woven instead of felted."""
    x, y = np.meshgrid((np.arange(size) + 0.5) / size, (np.arange(size) + 0.5) / size); away = lambda cx, cy: np.hypot(x - cx, y - cy) / 0.23; g = pt.grain(size, seed, 0.6, 1.6); soft = pt.noise(size, 110, seed, 3); c = np.ones((size, size, 3), np.float32) * np.array(felt) / 255
    c *= (1 + 0.016 * g + 0.030 * soft)[..., None]; crown, brim, below = away(.24, .24), away(.74, .24), away(.24, .74); pinch = np.exp(-(((x - 0.24) / 0.045) ** 2 + ((y - 0.35) / 0.045) ** 2)); worn = pt.smooth(0.95, 1.0, np.where(x > 0.49, brim, np.where(y > 0.49, below, 0))) * 0.35 + pinch * 0.22 + (crown < 1) * pt.smooth(0.86, 1.0, crown) * 0.20
    c = pt.mix(c, c * np.array([0.74, 0.67, 0.58]), np.clip(worn * (1 + soft), 0, 1)); rough = 0.92 + 0.02 * soft - 0.2 * straw; weave = np.sin(x * size * 1.1) * np.sin(y * size * 1.1) * straw; c = np.clip(c * (1 + 0.16 * weave)[..., None], 0, 1); h = g * 0.10 + weave; ribs = np.sin(x * size * 0.9) * 0.5 + 0.5
    def paint(area, rgb, r, k=1.0): c[area] = (np.array(rgb) / 255 * (np.ones_like(x) * k)[..., None])[area]; rough[area] = r
    band, metal, sweat = (x > 0.5) & (y > 0.5) & (y < 0.56), (x > 0.55) & (x < 0.61) & (y > 0.58) & (y < 0.65), y >= 0.985 - 0.045
    paint(band, ribbon, 0.62, 0.85 + 0.25 * ribs); h[band] = (ribs * 0.8)[band]; paint(metal, (176, 170, 158), 0.3); paint(sweat, (96, 62, 38), 0.5, 1 + 0.12 * pt.noise(size, 14, seed + 5, 4))
    return {"color": np.clip(c, 0, 1).astype(np.float32), "normal": pt.bump(h.astype(np.float32), 0.5), "rough": np.clip(rough, 0, 1).astype(np.float32), "skin": np.zeros((size, size), np.float32)}


def palm_hat(p, sit=1.742, lean=-3.0, cols=48):
    """The plain working hat of the highlands, sewn from braided palm: a round crown with one long dent and a light pinch in front, an almost flat brim that dips a little over the eyes, a narrow dark band. Laid out like the cowboy hat; its pictures: palm_pictures."""
    a = np.arange(cols) * 2 * np.pi / cols; s, c = np.sin(a), np.cos(a); hw, hl, mid = skull(p, sit, np.tan(np.radians(-lean))); oval = lambda grow: np.stack([(hw + grow) * s, np.zeros(cols), (hl + grow) * c], 1); H = 0.104; crown = []
    for r, h in [(0.03, 1.0), (0.20, 1.0), (0.36, 0.995), (0.50, 0.98), (0.63, 0.945), (0.74, 0.89), (0.83, 0.81), (0.895, 0.70), (0.935, 0.57), (0.96, 0.42), (0.977, 0.27), (0.990, 0.13), (1.0, 0.0)]:
        q = np.stack([hw * r * s, np.full(cols, H * h), hl * r * c], 1); x, z = q[:, 0], q[:, 2]; top = np.clip((h - 0.30) / 0.55, 0, 1); q[:, 1] += top * 0.007 * z / hl                   # a little higher in front
        q[:, 1] -= 0.021 * np.exp(-(x / (0.020 + 0.010 * pt.smooth(0.03, -0.06, z))) ** 2) * pt.smooth(-0.80, -0.45, z / hl) * pt.smooth(0.98, 0.55, z / hl) * top
        for side in (-1, 1): d = np.exp(-(((x - side * 0.050) / 0.024) ** 2 + ((z - 0.050) / 0.034) ** 2)); q[:, 1] -= 0.010 * d * top; q[:, 0] -= side * 0.008 * d * top
        crown.append(q)
    side = np.abs(s) ** 1.5; width = 0.080 + 0.005 * np.abs(c); leaf = lambda t, under=0.0: oval(width * t) + np.stack([0 * s, 0.016 * side * t ** 2 - 0.013 * (1 - side) * t ** 1.3 - 0.002 * t + 0.0022 * np.sin(3 * a + 0.8) * t ** 2 - under, 0 * s], 1); thick = 0.0032
    out, back = np.append(np.linspace(0.04, 0.94, 7), [0.985, 1]), np.append([1, 0.985], np.linspace(0.94, 0, 6)); brim = [leaf(t) for t in out]; below = [leaf(t, thick * min(1, (1 - t) * 12 + 0.45)) for t in back]; lip = (brim[-1] + below[0]) / 2 + np.stack([s, 0 * s, c], 1) * 0.0012
    inner = [oval(g) + [0, h - thick, 0] for h, g in ((0.0, -0.002), (0.004, -0.0035), (0.022, -0.0060), (0.030, -0.0120))]; band = [oval(g) * [1 - 0.03 * h / 0.024, 1, 1] + [0, h, 0] for h, g in ((0.0166, -0.0010), (0.0160, 0.0016), (0.0016, 0.0026), (0.0012, 0.0004))]
    S1, C1 = np.append(s, 0), np.append(c, 1); disc = lambda r, at: np.stack([at[0] + np.asarray(r)[:, None] * 0.23 * S1, at[1] + np.asarray(r)[:, None] * 0.23 * C1], -1); strip = lambda n, y0, y1: np.stack(np.meshgrid(np.linspace(0, 1, cols + 1), np.linspace(y0, y1, n)), -1)
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.array(crown), axis=0), axis=-1).mean(1))]) + 0.002; far = lambda t: (hl + t * 0.085) / (hl + 0.085)
    sheets = [surface(crown, disc(run / run[-1], (0.24, 0.24))), surface(brim, disc(far(out), (0.74, 0.24))), surface([brim[-1], lip, below[0]], disc([1, 1, 1], (0.74, 0.24))), surface(below, disc(far(back), (0.24, 0.74))), surface(inner, strip(4, 0.945, 0.995) * [0.46, 1] + [0.53, 0]), surface(band, strip(4, 0.51, 0.55) * [0.48, 1] + [0.51, 0])]
    at = np.array([0, sit, mid]); return solid(p.m, [(turn(v + at, at, x=lean), t, i) for v, t, i in sheets], bone="Head")

def palm_pictures(size=512, straw=(226, 205, 162), ribbon=(58, 42, 32), seed=5, braid=0.0085):
    """Palm straw, sewn round and round in strips of `braid` metres, each one a flat plait; paler where the sun has been, darker where a hand takes hold of it. Same layout as hat_pictures."""
    x, y = np.meshgrid((np.arange(size) + 0.5) / size, (np.arange(size) + 0.5) / size); cx, cy = np.where(x < 0.49, 0.24, 0.74), np.where(y < 0.49, 0.24, 0.74); r = np.hypot(x - cx, y - cy) / 0.23; an = np.arctan2(x - cx, y - cy); ring = r * 0.195 / braid; n = np.floor(ring); k = ring - n
    count = np.round(2 * np.pi * (n + 0.5) * braid / 0.0075); plait = np.sin(an * count + n * 2.4 + np.abs(k - 0.5) * 7.5); ridge = np.sin(np.pi * np.clip(k, 0, 1)) ** 0.5; each = np.random.default_rng(seed).normal(size=64)[n.astype(int) % 64]; soft, g = pt.noise(size, 110, seed, 3), pt.grain(size, seed, 0.6, 1.6)
    c = np.array(straw, np.float32) / 255 * ((0.74 + 0.26 * ridge) * (0.95 + 0.06 * plait) * (1 + 0.022 * each + 0.045 * soft + 0.02 * g))[..., None]; crown, rim = (x < 0.49) & (y < 0.49), np.where((x < 0.49) & (y < 0.49), 0, r)
    worn = pt.smooth(0.955, 0.985, rim) * 0.55 + crown * (np.exp(-(((x - 0.24) / 0.05) ** 2 + ((y - 0.34) / 0.045) ** 2)) * 0.28 + pt.smooth(0.84, 1.0, r) * 0.25); c = pt.mix(c, c * np.array([0.72, 0.62, 0.50], np.float32), np.clip(worn * (1 + soft), 0, 1)); rough, h = 0.80 + 0.04 * soft, (ridge * 1.3 + plait * 0.45).astype(np.float32)
    band, sweat = (x > 0.5) & (y > 0.5) & (y < 0.57), (x > 0.5) & (y >= 0.93); weave = 0.5 + 0.5 * np.sin(y * size * 1.3)
    for area, rgb, rr, shade in ((band, ribbon, 0.70, 0.88 + 0.2 * weave), (sweat, (104, 72, 46), 0.5, 1 + 0.12 * pt.noise(size, 14, seed + 5, 4))): c[area] = (np.array(rgb) / 255 * shade[..., None])[area]; rough[area] = rr; h[area] = (weave * 0.6)[area]
    return {"color": np.clip(c, 0, 1).astype(np.float32), "normal": pt.bump(h, 0.8), "rough": np.clip(rough, 0, 1).astype(np.float32), "skin": np.zeros((size, size), np.float32)}


def flat_cap(p, sit=1.738, lean=3.0, cols=40):
    """A flat cap of tweed: one soft, low crown, highest behind the middle, that slopes forward and lies on a short stiff brim. lean: degrees the front is pulled down. Its pictures: tweed."""
    a = np.arange(cols) * 2 * np.pi / cols; s, c = np.sin(a), np.cos(a); hw, hl, mid = skull(p, sit, 0.0, 0.003); ring = np.stack([hw * s, hl * c], 1); front = np.clip(c, 0, 1) ** 1.5; edge = np.stack([(hw + 0.014) * s, (hl + 0.012 + 0.030 * front) * c], 1); low = 0.019 + 0.002 * np.clip(-c, 0, 1) - 0.011 * front; k = 1.6; rng = np.random.default_rng(3)
    top = lambda z: np.interp(z, [-0.115, -0.09, -0.06, -0.02, 0.02, 0.06, 0.10, 0.145], [0.034, 0.056, 0.071, 0.077, 0.073, 0.060, 0.041, 0.021]); crown = []
    for r in (0.0, 0.25, 0.46, 0.64, 0.79, 0.90, 0.97, 1.0): z = edge[:, 1] * r; h = low + (top(z) - low) * (1 - r ** 2.4) ** (1 / 2.4); sag = 0.0035 * np.sin(5 * a + 1.0) * np.clip(r * 1.4 - 0.3, 0, 1) * (1 - r ** 6) + 0.0025 * np.sin(z * 95 + 0.6 * np.sin(a * 2)) * pt.smooth(0.0, 0.05, z) * (1 - r ** 4); crown.append(np.stack([edge[:, 0] * r, h + sag, z], 1))
    under = lambda f, h: np.stack([edge[:, 0] + (ring[:, 0] - edge[:, 0]) * f, h, edge[:, 1] + (ring[:, 1] - edge[:, 1]) * f], 1); crown += [under(0.10, low - 0.006), under(0.55, low * 0.50), under(0.92, low * 0 + 0.002), under(1.0, low * 0)]; inner = [under(1.0, low * 0), under(1.06, low * 0 + 0.002), under(1.10, low * 0 + 0.020), under(1.35, low * 0 + 0.026)]
    run = np.concatenate([np.zeros((1, cols)), np.cumsum(np.linalg.norm(np.diff(np.array(crown), axis=0), axis=-1), 0)]) + 0.003; S1, C1 = np.append(s, 0), np.append(c, 1); run = np.concatenate([run, run[:, :1]], 1); uv = np.stack([0.34 + run * k * S1, 0.34 + run * k * C1], -1); at = np.array([0, sit, mid]); strip = np.stack(np.meshgrid(np.linspace(0.01, 0.66, cols + 1), np.linspace(0.93, 0.99, 4)), -1)
    n = 17; b = np.radians(np.linspace(-64, 64, n)); bs, bc = np.sin(b), np.cos(b); deep = 0.064 * np.maximum(1 - (np.abs(b) / b[-1]) ** 2.6, 0) ** 0.75; rows = lambda f, lift: np.stack([(hw - 0.001) * bs + bs * deep * f * 0.55, 0.004 - 0.020 * f ** 1.4 * bc * deep / 0.064 - 0.010 * bs ** 2 * f * deep / 0.064 + lift, (hl - 0.001) * bc + deep * f], 1)
    over, below = [rows(f, 0.0) for f in (0, 0.35, 0.7, 0.93, 1.0)], [rows(f, h) for f, h in ((1.0, -0.0018), (0.93, -0.0036), (0.5, -0.0038), (0.0, -0.0038))]; place = lambda q, y: np.stack([np.array(q)[..., 0] * k + 0.84, (np.array(q)[..., 2] - 0.06) * k + y], -1)
    sheets = [surface(crown, uv), surface(inner, strip), surface(over, place(over, 0.03), closed=False), surface([over[-1], *below], place([over[-1], *below], 0.27), closed=False)]; return solid(p.m, [(turn(v + at, at, x=lean), t, i) for v, t, i in sheets], bone="Head")

def tweed(size=512, rgb=(62, 60, 58), fleck=(128, 124, 116), seed=6):
    """Dark tweed in a fine herringbone for the flat cap: the seams of the crown, a stitched edge round the brim, a dark lining."""
    x, y = np.meshgrid((np.arange(size) + 0.5) / size, (np.arange(size) + 0.5) / size); k = 1.6; u, v = x / k, y / k; zig = np.abs((u / 0.011) % 2 - 1); bone = np.sin((v + zig * 0.011) / 0.0052 * 2 * np.pi); g, soft = pt.grain(size, seed, 0.6, 1.3), pt.noise(size, 70, seed + 1, 3); spots = pt.smooth(1.5, 2.4, pt.grain(size, seed + 2, 0.7, 1.2)); crown = (x < 0.68) & (y < 0.68); X, Z = (x - 0.34) / k, (y - 0.34) / k
    seam = crown * np.exp(-((np.abs(X) - 0.060 - 0.16 * np.clip(Z, -0.1, 0.12) ** 2 / 0.01 * 0.05) / 0.0016) ** 2) * pt.smooth(-0.13, -0.10, Z); c = pt.mix(np.broadcast_to(np.array(rgb, np.float32) / 255, (size, size, 3)).astype(np.float32), np.array(fleck, np.float32) / 255, (spots * 0.5).astype(np.float32)) * (1 + 0.16 * bone + 0.06 * g + 0.07 * soft - 0.35 * seam)[..., None]; lining = (y > 0.92) & (x < 0.68); c[lining] = np.array([0.05, 0.045, 0.04]) * (1 + 0.1 * g[lining])[:, None]
    return {"color": np.clip(c, 0, 1).astype(np.float32), "normal": pt.bump((bone * 0.25 + g * 0.5 + soft * 1.5 - seam * 2.0).astype(np.float32), 0.9), "rough": np.full((size, size), 0.95, np.float32), "skin": np.zeros((size, size), np.float32)}


def press(p, part, gap=0.004, slope=0.5):
    """Some heads carry a thick shell of hair. Press it in under a cap; below the cap's edge it swells out again, as hair does."""
    m = p.m; q = m.verts["pos"].astype(float); T = q[mx.tris(m, "_" + part).astype(int)]; w = np.array([[a, b, 6 - a - b] for a in range(7) for b in range(7 - a)]) / 6; cap = np.einsum("wk,nkj->nwj", w, T).reshape(-1, 3); ids = np.unique(mx.tris(m, "_head").astype(int)); c = np.array([0, 1.700, np.median(cap[:, 2])]); R = np.linalg.norm(cap - c, axis=1); cap, R = (cap - c) / R[:, None], R
    d = q[ids] - c; r = np.linalg.norm(d, axis=1); d /= r[:, None]; off, k = cKDTree(cap).query(d, k=6); most = R[k].min(1) - gap + slope * np.clip(off[:, 0] - 0.05, 0, 9) * 0.1; go = (r > most) & (d[:, 1] > -0.2); q[ids[go]] = c + d[go] * most[go, None]; mx.move(m, q); p.changed()

def tuck_hair(p, part, gap=0.002, clear=None, room=0.009):
    """Take away hair cards that grow under a hat or cap (part), and those in the way of something behind the ear. clear: a line of points."""
    m = p.m; h = mx.tris(m, "_hair").astype(int); q = m.verts["pos"].astype(float); hat = q[np.unique(mx.tris(m, "_" + part).astype(int))]; mid = np.median(hat[:, 2]); turned = lambda v: np.arctan2(v[:, 0], v[:, 2] - mid)
    close = hat[np.hypot(hat[:, 0], hat[:, 2] - mid) < 0.125]; an = turned(close); th = np.radians(np.arange(-180, 181, 10)); rim = np.array([close[np.abs(np.angle(np.exp(1j * (an - a)))) < 0.16][:, 1].min() for a in th])
    _, card = connected_components(coo_matrix((np.ones(len(h) * 2), (h[:, [0, 1]].ravel(), h[:, [1, 2]].ravel())), shape=(len(q),) * 2)); ids = np.unique(h); bad = q[ids, 1] > np.interp(turned(q[ids]), th, rim) - gap
    if clear is not None: bad |= cKDTree(even(clear, 0.003)).query(q[ids])[0] < room
    gone = np.zeros(card.max() + 1, bool); gone[card[ids[bad]]] = True; parts = {x[0]: mx.tris(m, x[0]) for x in m.subs}; parts[p.name + "_hair"] = h[~gone[card[h[:, 0]]]]; p.m = mx.with_tris(m, {k: t for k, t in parts.items() if len(t)}); p.changed()


# ---------------------------------------------------------------- ball cap, borrowed from one avatar for others
def ball_cap(p, tilt=0.0, up=0.0, back=0.0, grow=1.0, spin=0.0, rgb=None, size=512):
    """The worn cap of Wood_Male_01, re-fitted. tilt: degrees pushed back; spin: 180 wears it backwards; rgb: another colour. Its pictures are cut out of that avatar's head texture."""
    src = mx.load_avatar("Wood_Male_01"); T = mx.tris(src, "_head").astype(int); lab = mx.islands(src, "_head"); uv = src.verts["uv"][T].mean(1); pos = src.verts["pos"][T].mean(1)
    take = np.zeros(len(T), bool)
    for i in range(1, lab.max() + 1):
        f = lab == i
        if pos[f][:, 1].min() > 1.665 and not (uv[f][:, 0].max() < 0.34 and uv[f][:, 1].min() > 0.55): take |= f
    cap = mx.with_tris(src, {"cap": T[take]}); q = cap.verts["pos"].astype(float); c = np.array([0, 1.715, 0.01]); q = turn(turn((q - c) * grow + c, c, y=spin), c, x=-tilt) + [0, up, -back]; cap.verts["pos"] = q; cap.verts["normal"] = turn(turn(cap.verts["normal"], np.zeros(3), y=spin), np.zeros(3), x=-tilt); cap.verts["joints"] = 0; cap.verts["joints"][:, 0] = mx.B["Head"]; cap.verts["weights"] = [255, 0, 0, 0]
    t = pt.avatar_textures("Wood_Male_01", "head", size); t["rough"] = np.full((size, size), 0.9, np.float32); t["skin"] = np.zeros((size, size), np.float32)
    if rgb is not None: L = pt.luma(t["color"]); on = pt.Canvas(cap, "cap", size).on; t["color"] = np.clip((L / np.median(L[on]))[..., None] ** 0.8 * np.array(rgb, np.float32) / 255, 0, 1)
    return cap, t


# ---------------------------------------------------------------- snaps, buckle, glasses, apron
def dome(at, nrm, r, h, box, sides=12, tall=1.0):
    """A small round (or oval) button standing on a surface. box: its square on the picture, mapped from the middle out."""
    n = np.asarray(nrm, float); n /= np.linalg.norm(n); x = np.cross([0, 1.0, 0], n); x /= max(np.linalg.norm(x), 1e-6); y = np.cross(n, x); a = np.arange(sides + 1) * 2 * np.pi / sides; rim = x * np.cos(a)[:, None] + y * np.sin(a)[:, None] * tall; rr, hh = np.array([0.0, 0.5, 0.85, 1.0, 1.02]), np.array([1.0, 0.92, 0.62, 0.15, -0.8]); c = (np.array(box[:2]) + box[2:]) / 2; w = (np.array(box[2:]) - box[:2]) / 2
    return surface(np.asarray(at) + rim[None] * r * rr[:, None, None] + n * h * hh[:, None, None], c + np.stack([np.cos(a), -np.sin(a)], -1)[None] * w * np.minimum(rr, 0.98)[:, None, None], closed=False)

SNAPS = [(0.4827, 0.4184), (0.5169, 0.4169), (0.5059, 0.4471), (0.5040, 0.5059), (0.5044, 0.5607), (0.5063, 0.6103), (0.5081, 0.6588), (0.4353, 0.5055), (0.5640, 0.5051)]      # where Wood_Male_01's shirt closes

def snaps(p, places=SNAPS, size=0.0062, buckle=None, at=()):
    """Pearl snaps that catch the light, and a silver belt buckle (buckle: height above the ground) if wanted. places: on the body picture; at: places seen from ahead, in metres."""
    sheets = [dome(q, n, size, 0.0022, (0.02, 0.02, 0.48, 0.48)) for q, n in [*(zip(*p.spot("body", places)) if len(places) else ()), *(p.front(x, y) for x, y in at)]]
    if buckle: q, n = p.front(0.0, buckle); sheets.append(dome(q + [0, 0, 0.004], [0, 0.10, 1], 0.046, 0.0050, (0.52, 0.02, 0.98, 0.98), 24, 0.68))
    size = 256; x, y = np.meshgrid((np.arange(size) + 0.5) / size, (np.arange(size) + 0.5) / size); r = np.hypot(x - 0.25, y - 0.25) / 0.23; c = np.ones((size, size, 3), np.float32) * np.array([0.86, 0.83, 0.80]); c *= (1 + 0.10 * pt.noise(size, 26, 3, 3))[..., None] * np.array([1.0, 1.0, 1.0]); c = pt.mix(c, np.array([0.50, 0.49, 0.47], np.float32), pt.smooth(0.80, 0.88, r)); e = np.hypot((x - 0.75) / 0.23, (y - 0.5) / 0.48); an = np.arctan2(y - 0.5, (x - 0.75) * 2); rope = 0.5 + 0.5 * np.sin(an * 34); leaf = 0.5 + 0.5 * np.sin(an * 7 + np.sin(e * 11) * 2.2); metal = 0.62 + 0.16 * leaf * (e < 0.8) + 0.20 * rope * (e > 0.84); c = np.where((x > 0.5)[..., None], metal[..., None] * np.array([1.0, 0.97, 0.90]), c)
    h = np.where(x > 0.5, leaf * (e < 0.8) * 2 + rope * (e > 0.84) * 2, 0).astype(np.float32); rough = np.where(x > 0.5, 0.22 + 0.10 * leaf, 0.16).astype(np.float32); pin(p, sheets, "snaps", {"color": np.clip(c, 0, 1).astype(np.float32), "normal": pt.bump(h, 1.0), "rough": rough, "skin": np.zeros((size, size), np.float32)})

def pin(p, sheets, part, pictures, near=6, under="_body"):
    """Add a small object that moves with the cloth or skin beneath it."""
    m = p.m; ids = np.unique(mx.tris(m, under).astype(int)); q = m.verts["pos"][ids].astype(float); first = len(m.verts); p.add(solid(m, sheets, part), part, pictures); mx.follow(p.m, np.arange(first, len(p.m.verts)), q, ids, n=near)

def beads(path, r, box):
    """Small round beads strung along a path. box(i): the texture square of bead number i."""
    t, g = np.arange(5) * 2 * np.pi / 5, 0.447; o = np.array([[0, 1, 0]] + [[2 * g * np.cos(a), g, 2 * g * np.sin(a)] for a in t] + [[2 * g * np.cos(a), -g, 2 * g * np.sin(a)] for a in t + np.pi / 5] + [[0, -1, 0]]); f = []
    for i in range(5): j = (i + 1) % 5; f += [0, 1 + j, 1 + i, 1 + i, 1 + j, 6 + i, 1 + j, 6 + j, 6 + i, 11, 6 + i, 6 + j]
    out = []
    for i, q in enumerate(path): x0, y0, x1, y1 = box(i); out.append((q + o * r, np.stack([x0 + (x1 - x0) * (0.5 + 0.3 * o[:, 0]), y0 + (y1 - y0) * (0.5 + 0.3 * o[:, 2])], 1), np.array(f)))
    return out

def even(path, step):
    """Points at equal distances along a path."""
    p = np.asarray(path, float); d = np.append(0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))); t = np.arange(0, d[-1], step); return np.stack([np.interp(t, d, p[:, k]) for k in range(3)], 1)

def skin_of(p, parts=("body", "head"), size=512):
    """Points and directions all over the outside of the person, without the layers hidden inside the clothes."""
    out = [(cv.pos[cv.on].astype(float), cv.nrm[cv.on].astype(float)) for cv in (p.canvas(k, size) for k in parts)]; q, n = (np.concatenate(v) for v in zip(*out)); f = mx.occlusion(p.m, q, n, 0.05, 24, skip=("_hair",)) > 0.45; return q[f], n[f]

def taut(path, q, n, lift=0.002, rounds=500):
    """Pull a string tight over the body: its ends stay, the rest shortens itself and slides on the surface points q (directions n)."""
    x = even(path, 0.006); tree = cKDTree(q)
    for i in range(rounds):
        x[1:-1] += ((x[:-2] + x[2:]) / 2 - x[1:-1]) * 0.9; d, k = tree.query(x, k=5); deep = ((x[:, None] - q[k]) * n[k]).sum(-1); near = d < 0.022; push = np.where(near, np.maximum(lift - deep, 0), 0); j = push.argmax(1); r = np.arange(len(x)); step = n[k[r, j]] * push[r, j][:, None]; step[[0, -1]] = 0; x += step
    return x

def reading_glasses(p, y=1.235, frame=(112, 34, 30)):
    """Reading glasses hanging on the chest from a beaded chain round the neck."""
    m = p.m; ring = m.verts["pos"][mx.open_edge(m, "_body", top=True)].astype(float); c = ring.mean(0); q, nrm = skin_of(p); w, h = 0.0235, 0.0165; z = max(p.front(x, y)[0][2] for x in (0.0, 0.03, -0.03)) + 0.006; sheets = []
    loop = [np.array([-0.0575, y + 0.009, z]), [-0.075, y + 0.10, z + 0.02], [-0.085, 1.46, 0.10]] + [c + [np.sin(a) * 0.105, 0.045, -np.cos(a) * 0.105] for a in np.radians(np.linspace(-100, 100, 9))] + [[0.085, 1.46, 0.10], [0.075, y + 0.10, z + 0.02], [0.0575, y + 0.009, z]]
    chain = even(taut(np.array(loop), q, nrm, 0.0022), 0.0046); r = np.random.default_rng(4); pick = r.integers(0, 4, len(chain)); sheets += beads(chain, 0.0021, lambda i: (0.25 * pick[i] + 0.02, 0.52, 0.25 * pick[i] + 0.23, 0.98))
    a = np.linspace(0, 2 * np.pi, 28, endpoint=False); sq = lambda v: np.sign(v) * np.abs(v) ** 0.72; tilt = lambda v: turn(v, np.array([0, y + 0.012, z]), x=-6); box = (0.02, 0.02, 0.98, 0.48)
    for k in (-1, 1):
        lens = np.stack([k * 0.0325 + w * sq(np.cos(a)), y + h * sq(np.sin(a)) - 0.002, np.full(28, z)], 1); sheets.append(tube(tilt(lens), 0.0015, 6, closed=True, box=box))
        leg = np.array([[k * 0.0565, y + 0.008, z], [k * 0.0580, y + 0.007, z - 0.004], [k * 0.040, y + 0.004, z - 0.0065], [-k * 0.030, y - 0.002, z - 0.0060], [-k * 0.052, y - 0.010, z - 0.0060]]); sheets.append(tube(tilt(leg), 0.0014, 6, box=box))
    sheets.append(tube(tilt(np.array([[-0.0095, y + 0.004, z], [-0.004, y + 0.007, z + 0.001], [0.004, y + 0.007, z + 0.001], [0.0095, y + 0.004, z]])), 0.0015, 6, box=box))
    size = 128; col = np.ones((size, size, 3), np.float32) * np.array(frame) / 255 * (1 + 0.35 * pt.noise(size, 14, 3, 2))[..., None]
    for i, rgb in enumerate(((64, 170, 172), (216, 210, 198), (186, 74, 48), (58, 50, 50))): col[size // 2:, i * size // 4:(i + 1) * size // 4] = np.array(rgb) / 255
    pin(p, sheets, "glasses", {"color": np.clip(col, 0, 1).astype(np.float32), "rough": np.full((size, size), 0.28, np.float32), "skin": np.zeros((size, size), np.float32)}, near=16)

def apron(p, top=1.000, low=0.580, reach=70, rgb=(138, 122, 98)):
    """A canvas bar apron with a pocket, tied behind. It follows the widest outline of hips and thighs, so nothing pokes through."""
    cv = p.canvas("body", 1024); q = cv.pos[cv.on].astype(float); q = q[np.abs(q[:, 0]) < 0.24]; phi = np.radians(np.arange(0, 360, 5)); D = np.stack([np.sin(phi), np.cos(phi)], 1)
    def outline(y, th, stretched=True):
        """Around the body at one height: the shape of a cloth pulled round it, or of a band that lies in the hollows too."""
        s = q[np.abs(q[:, 1] - y) < 0.008][:, [0, 2]]; c = np.array([0, (s[:, 1].max() + s[:, 1].min()) / 2]); d = np.angle(np.exp(1j * (th[:, None] - phi)))
        if stretched: h = ((s - c) @ D.T).max(0); r = np.where(np.abs(d) < 1.3, h / np.maximum(np.cos(d), 0.2), 9).min(1)
        else: a, R = np.arctan2(s[:, 0], s[:, 1] - c[1]), np.hypot(s[:, 0], s[:, 1] - c[1]); g = np.array([R[np.abs(np.angle(np.exp(1j * (a - t)))) < 0.07].max() for t in phi]); g = np.max([np.roll(g, k) for k in (-1, 0, 1)], 0); g = sum(np.roll(g, k) for k in (-2, -1, 0, 1, 2)) / 5; r = np.interp(th % (2 * np.pi), np.append(phi, 2 * np.pi), np.append(g, g[0]))
        return np.stack([np.sin(th) * r, np.full(len(th), y), np.cos(th) * r + c[1]], 1), np.stack([np.sin(th), 0 * th, np.cos(th)], 1)
    n, k = 25, 15; th = np.radians(np.linspace(-reach, reach, n)); rows, far = [], np.zeros(n)
    for y in np.linspace(top, low, k): a, o = outline(y, th); d = np.linalg.norm(a[:, [0, 2]], axis=1); far = np.maximum(d, far - 0.002); rows.append(a + o * (far - d + 0.006 + 0.0030 * np.sin(th * 9) * (top - y) / (top - low))[:, None])
    uv = np.stack(np.meshgrid(np.linspace(0.02, 0.98, n), np.linspace(0.06, 0.98, k)), -1); inner = np.array(rows) - np.stack([np.sin(th), 0 * th, np.cos(th)], 1) * 0.0015; sheets = [surface(rows, uv, closed=False), surface(inner, uv, closed=False, flip=True)]; tb = np.radians(np.linspace(reach - 4, 364 - reach, 37)); band = []
    for y, g in ((top + 0.004, 0.002), (top + 0.002, 0.005), (top - 0.018, 0.005), (top - 0.020, 0.002)): a, o = outline(top - 0.008, tb, False); a[:, 1] = y; band.append(a + o * g)
    sheets.append(surface(band, np.stack(np.meshgrid(np.linspace(0, 1, 37), np.linspace(0.005, 0.045, 4)), -1), closed=False)); size = 512; g = pt.grain(size, 4, 0.6, 1.5); x, y = np.meshgrid((np.arange(size) + 0.5) / size, (np.arange(size) + 0.5) / size); edge = lambda v, at, w: np.exp(-((v - at) / w) ** 2); inside = (x > 0.24) & (x < 0.76) & (y > 0.18) & (y < 0.50); tall, wide = (y > 0.18) & (y < 0.50), (x > 0.24) & (x < 0.76); seam = np.maximum.reduce([edge(x, 0.24, 0.004) * tall, edge(x, 0.76, 0.004) * tall, edge(x, 0.5, 0.003) * tall, edge(y, 0.50, 0.006) * wide, edge(y, 0.95, 0.005), edge(x, 0.045, 0.003), edge(x, 0.955, 0.003)])
    used = np.clip(pt.noise(size, 90, 6, 4) * 0.9 + 0.1, 0, 1) * pt.smooth(0.1, 0.4, y); c = np.array(rgb, np.float32) / 255 * (1 + 0.06 * g - 0.22 * used - 0.35 * seam - 0.25 * edge(y, 0.186, 0.004) * inside)[..., None]; hgt = (g * 0.4 + inside * 1.2 - seam * 1.2).astype(np.float32); pin(p, sheets, "apron", {"color": np.clip(c, 0, 1).astype(np.float32), "normal": pt.bump(hgt, 0.8), "rough": np.full((size, size), 0.9, np.float32), "skin": np.zeros((size, size), np.float32)}, near=24)


# ---------------------------------------------------------------- small things
PENCIL = np.array([[0.0885, 1.7080, 0.106], [0.1005, 1.6880, -0.062]])

def pencil(p, ear=1):
    """A carpenter-yellow pencil tucked behind the ear (1: his left, -1: his right), point forward."""
    a, b = PENCIL * [ear, 1, 1]; d = np.array([0, 0.09, 0.092, 0.3, 0.5, 0.7, 0.9, 1.0])[:, None]; r = np.full(8, 0.0036); r[0] = 0.0006; return solid(p.m, [tube(a + (b - a) * d, r, 6)], bone="Head")

def pencil_pictures(size=128):
    y = np.linspace(0, 1, size)[:, None]; c = np.zeros((size, size, 3), np.float32); c[:] = np.array([228, 168, 44]) / 255; c = np.where((y < 0.10)[..., None], np.array([196, 158, 112]) / 255, c); c = np.where((y < 0.02)[..., None], 0.10, c); c = np.where((y > 0.90)[..., None], np.array([150, 150, 145]) / 255, c); c = np.where((y > 0.95)[..., None], np.array([188, 98, 92]) / 255, c); c = c * (1 + 0.06 * pt.noise(size, 6, 4, 2))[..., None]
    return {"color": c.astype(np.float32), "rough": np.where(np.broadcast_to(y > 0.9, (size, size)), 0.4, 0.5).astype(np.float32), "skin": np.zeros((size, size), np.float32)}

def hair_tie(p, side="R", along=-0.030, thick=0.0030, rgb=(158, 88, 214)):
    """A child's elastic on a grown man's wrist: two soft turns, slightly bunched. Fitted to the arm it sits on."""
    m = p.m; P = m.bind_world()[0][0]; A, H = P[mx.B[side + " Forearm"]], P[mx.B[side + " Hand"]]; d = (H - A) / np.linalg.norm(H - A); c = H + d * along; T = mx.tris(m, "_body").astype(int); ids = np.unique(T[p.kind == 0]); q = m.verts["pos"][ids].astype(float); near = (np.abs((q - c) @ d) < 0.016) & (np.linalg.norm(q - c, axis=1) < 0.09); v = q[near] - c; v = v - (v @ d)[:, None] * d; x = np.cross(d, [0, 0, 1.0]); x /= np.linalg.norm(x); y = np.cross(d, x); mid = v.mean(0); v = v - mid; an, R = np.arctan2(v @ y, v @ x), np.linalg.norm(v, axis=1); th = np.arange(56) * 2 * np.pi / 56; w = np.exp(-(np.angle(np.exp(1j * (an[:, None] - th))) / 0.28) ** 2); r = (w * R[:, None]).sum(0) / w.sum(0); sheets = []
    for k, off in ((0, -0.0030), (1, 0.0032)): ring = c + mid + (x * np.cos(th)[:, None] + y * np.sin(th)[:, None]) * (r + thick * 0.75 + 0.0006 * np.sin(th * 5 + k))[:, None] + d * (off + 0.0016 * np.sin(th * 2 + 0.6 + k * 1.3))[:, None]; sheets.append(tube(ring, thick * (1 + 0.14 * np.sin(th * 14 + k) + 0.10 * np.sin(th * 3 + 2 * k)), 8, closed=True, uv_scale=(1, 1)))
    tie = solid(m, sheets, "tie"); first = len(m.verts); size = 128; v_ = np.linspace(0, 1, size)[:, None]; u_ = np.linspace(0, 1, size)[None]; ribs = 0.5 + 0.5 * np.sin((v_ * 44 + u_ * 2) * 2 * np.pi); col = np.array(rgb, np.float32) / 255 * (0.72 + 0.42 * ribs)[..., None] * (1 + 0.08 * pt.noise(size, 5, 2, 2))[..., None]
    p.add(tie, "tie", {"color": np.clip(col, 0, 1).astype(np.float32), "normal": pt.bump((ribs * 1.6).astype(np.float32) * np.ones((size, size), np.float32), 1.0), "rough": np.full((size, size), 0.82, np.float32), "skin": np.zeros((size, size), np.float32)}); mx.follow(p.m, np.arange(first, len(p.m.verts)), q, ids, n=4)
