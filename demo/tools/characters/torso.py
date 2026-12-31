"""Bare skin from the neck down: clean up the photographed body, bring it to the colour of the face, and add what a camera sees up close.

Everything is painted by place on the body (metres on the avatar at its original size, before anybody's build is applied), so one recipe fits all four men and
runs across the seams of the picture. The neck and the top of the chest belong to the head picture; every function here paints both.
"""
import os

import numpy as np
from scipy.spatial import cKDTree

import mesh as mx
import paint as pt
import skin


def remember(p):
    """Keep the places of the untouched avatar: the map all skin painting goes by."""
    p.rest = {k: p.canvas(k) for k in ("body", "head")}

def bare(p, k):
    """Mask of the skin this module may touch on picture k: all of the body, and of the head only what lies below the jaw."""
    cv = p.rest[k]; return cv.on.astype(np.float32) if k == "body" else (pt.smooth(1.560, 1.500, cv.pos[..., 1] - 0.10 * np.clip(-cv.pos[..., 2], 0, 1)) * cv.on * (skin.grid(p.size[k])[1] > 0.40)).astype(np.float32)

def unprint(p):
    """The avatar came in swimming trunks. Lay skin over them: the thigh just below, copied upward, and the waist filled in from above. The same for everybody, so it is done once and kept."""
    t = p.t["body"]; s = p.size["body"]; kept = os.path.join(mx.WORK, "raw", f"bare_{s}.npz")
    if os.path.exists(kept): z = np.load(kept); t["color"], t["normal"] = z["color"].astype(np.float32) / 65535, z["normal"].astype(np.float32) / 65535; return
    cv = p.rest["body"]; y = cv.pos[..., 1]; c = t["color"]; warm = c[..., 0] - c[..., 2]; L = pt.luma(c); cloth = (cv.on & (y > 0.76) & (y < 1.050) & (np.abs(cv.pos[..., 0]) < 0.24)).astype(np.float32); odd = pt.blur(((warm < 0.10) | (L < 0.30)).astype(np.float32) * cloth, s / 340) > 0.06
    m = ((y > 0.780) & (y < 1.000) & (cloth > 0)) | odd; good = (cv.on & ~m & (y > 0.62) & (y < 1.16) & (np.abs(cv.pos[..., 0]) < 0.24)); tree = cKDTree(cv.pos[good]); q = cv.pos[m].astype(float); far = np.where(q[:, 1] < 0.90, 0.770 - (q[:, 1] - 0.770) * 0.55, 1.055 + (1.050 - q[:, 1]) * 0.55); src = tree.query(np.column_stack([q[:, 0], far, q[:, 2]]), workers=2)[1]
    c[m] = c[good][src]; n = t["normal"].copy(); n[m] = n[good][src]; edge = pt.blur(m.astype(np.float32), s / 200); soft = np.clip(1 - np.abs(edge - 0.5) * 2, 0, 1); t["color"] = pt.mix(c, pt.blur_in(c, cv.on.astype(np.float32), s / 200), soft * 0.8); t["normal"] = pt.mix(n, pt.blur(n, s / 200), soft)
    tmp = f"{kept}.{os.getpid()}.npz"; np.savez(tmp, color=(np.clip(t["color"], 0, 1) * 65535).astype(np.uint16), normal=(np.clip(t["normal"], 0, 1) * 65535).astype(np.uint16)); os.replace(tmp, kept)

def seam(p, reach=0.12):
    """Bring the body to the colour of the neck where the two meet, and let what difference is left fade out over chest and shoulders."""
    ring = p.m.verts["pos"][mx.open_edge(p.m, "_body")].astype(float); near = []
    for k in ("head", "body"): cv = p.canvas(k, 1024 if k == "head" else 512); c = pt.cv2.resize(p.t[k]["color"], cv.on.shape[::-1], interpolation=pt.cv2.INTER_AREA); c = pt.blur_in(c, cv.on.astype(np.float32), 2.0); f = cv.on; near.append(np.stack([c[f][i].mean(0) for i in cKDTree(cv.pos[f]).query(ring, k=12)[1]]))
    g = near[0] / np.maximum(near[1], 0.02); mean = np.median(g, axis=0); cv = p.canvas("body", 512); q = cv.pos[cv.on]; d, i = cKDTree(ring).query(q, k=8); w = 1 / np.maximum(d, 0.004) ** 2; w /= w.sum(1, keepdims=True); own = np.einsum("nk,nkj->nj", w, g[i]); f = np.exp(-(d[:, :1] / reach) ** 2)
    t = p.t["body"]; s = p.size["body"]; gain = np.ones((512, 512, 3), np.float32) * mean.astype(np.float32); gain[cv.on] = mean * (1 - f) + own * f; gain = pt.spread(gain, cv.on); t["color"] = np.clip(t["color"] * pt.cv2.resize(gain.astype(np.float32), (s, s), interpolation=pt.cv2.INTER_LINEAR), 0, 1).astype(np.float32)

def texel(p, k):
    """Size of one picture point on the skin, in millimetres (the middle value over what bare() covers)."""
    cv = p.rest[k]; d = np.linalg.norm(cv.pos[:, 1:] - cv.pos[:, :-1], axis=2); f = cv.on[:, 1:] & cv.on[:, :-1] & (bare(p, k)[:, 1:] > 0.5); return float(np.median(d[f])) * 1000

def relief(p, k, height, m):
    """Add relief to the skin of picture k. height: picture in millimetres."""
    t = p.t[k]; t["normal"] = pt.add_normal(t["normal"], pt.bump((height / texel(p, k)).astype(np.float32), 1.0), m)

def flesh(p, seed=41, rough=1.0, blotch=1.0):
    """Living skin: fine relief, larger unevenness, blood under the surface, a drier or oilier shine from place to place. Computed by place on the body, so it runs across the seam of neck and chest.
    Close to that seam the photograph of the body gives way to plain skin: the two photographs have a different grain, and that is what would show as a line."""
    ring = cKDTree(p.m.verts["pos"][mx.open_edge(p.m, "_body")].astype(float)); now = {k: p.canvas(k, 512) for k in ("body", "head")}
    for k in ("body", "head"):
        cv = p.rest[k]; t = p.t[k]; s = p.size[k]; q = cv.pos; m = bare(p, k); lines = pt.noise3(q, 0.0034, 2, seed + 3); n1, n2, n3 = pt.noise3(q, 0.090, 3, seed), pt.noise3(q, 0.028, 3, seed + 1), pt.noise3(q, 0.0085, 2, seed + 2)
        near = np.full((512, 512), 9.0, np.float32); near[now[k].on] = ring.query(now[k].pos[now[k].on])[0]; near = pt.cv2.resize(near, (s, s), interpolation=pt.cv2.INTER_LINEAR); calm = pt.smooth(0.075 if k == "body" else 0.030, 0.004, near) * m; wide = s / (90 if k == "body" else 45); t["normal"] = pt.mix(t["normal"], pt.blur(t["normal"], wide), calm * 0.92); t["color"] = pt.mix(t["color"], pt.blur_in(t["color"], cv.on.astype(np.float32), wide), calm * 0.85); t["rough"] = pt.mix(t["rough"], np.full((s, s), 0.52, np.float32), m if k == "body" else calm)
        relief(p, k, (lines * 0.012 + n3 * 0.018) * rough + n2 * 0.09, m); red = np.clip(0.5 * n1 + 0.4 * n2, -1, 1) * 0.045 * blotch; c = t["color"] * (1 + m[..., None] * (red[..., None] * np.array([0.35, -0.9, -0.8], np.float32) + (0.020 * n3 + 0.012 * lines + 0.022 * n2)[..., None])); t["color"] = np.clip(c, 0, 1).astype(np.float32)
        t["rough"] = np.clip(t["rough"] + m * (0.05 * n2 - 0.03 * lines + 0.03 * n1), 0.2, 1).astype(np.float32); t["skin"] = np.maximum(t["skin"], m)

def arms(p, hair, hairy, vein):
    """Forearms and hands close up (see skin.arms); that recipe also roughens all other skin of the picture, so everything above the elbow is put back."""
    t = p.t["body"]; old = {n: t[n].copy() for n in ("color", "normal", "rough")}; skin.arms(p, hair, hairy, vein); q = p.rest["body"].pos; x = np.abs(q[..., 0]); k = pt.smooth(0.36, 0.46, x)
    for n, a in old.items(): t[n] = pt.mix(a, t[n], k)
