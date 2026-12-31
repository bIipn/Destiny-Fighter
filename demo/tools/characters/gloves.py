"""Small fingerless gloves over cotton hand wraps: padding on the back of the hand and the first finger joints, a bare palm, a wide strap round the wrist.

Painted into the body picture and pushed out of the hand itself, so every finger still bends. Our own design, no words, no brand.
"""
import numpy as np

import mesh as mx
import paint as pt
import wear


def make(p, leather, trim, cotton=(214, 206, 190), pad=0.0105, seed=31):
    """Glove both hands. leather, trim, cotton: display values 0-255; pad: thickness of the padding in metres."""
    m = p.m; t = p.t["body"]; cv = p.canvas(); s = p.size["body"]; full = mx.weights(m); pts = m.verts["pos"].astype(float); nv = m.verts["normal"].astype(float); push = np.zeros(len(pts)); col = lambda c: np.array(c, np.float32) / 255; step = pt.smooth
    for side in "LR":
        wrist, a, x, back, long, P = wear.hand_frame(p, side); near = (np.linalg.norm(cv.pos - wrist, axis=-1) < 0.22) & cv.on; yy, xx = np.nonzero(near); box = np.s_[max(yy.min() - 8, 0):yy.max() + 9, max(xx.min() - 8, 0):xx.max() + 9]; q = cv.pos[box]; here = near[box]; close = np.linalg.norm(pts - wrist, axis=1) < 0.22; mm = float(np.median(np.linalg.norm(q[:, 1:] - q[:, :-1], axis=2)[here[:, 1:] & here[:, :-1]])) * 1000; name = lambda f, j: f"{side} Finger{f}{j}"
        def layout(q, n, own):
            """How thick the glove is at each point, and the distances the drawing needs (metres). own(f): how much finger f holds the point."""
            U, V, face = (q - wrist) @ a, (q - wrist) @ x, n @ back; tip = np.full(U.shape, 9.0); gap = np.full(U.shape, 9.0); bulge = np.zeros(U.shape); on = np.zeros(U.shape)
            for f in (1, 2, 3, 4):
                A = P[mx.B[name(f, "")]]; d = P[mx.B[name(f, 1)]] - A; L = np.linalg.norm(d); d /= L; w = own(f); c = (q - A) @ d; tip = np.where(w > 0.45, L * 0.64 - c, tip); gap = np.where(w > 0.45, np.minimum(np.abs(c - 0.004), 9), gap); bulge = np.maximum(bulge, w * np.sin(np.pi * np.clip((c + 0.002) / (L * 0.66), 0, 1)) ** 0.5); on = np.maximum(on, w)
            A = P[mx.B[name(0, 1)]]; d = P[mx.B[name(0, 2)]] - A; L = np.linalg.norm(d); d /= L; w = own(0); tip = np.where(w > 0.45, L * 0.42 - (q - A) @ d, tip); hole = 1 - np.sqrt(((U - long * 0.58) / (long * 0.33)) ** 2 + (V / 0.024) ** 2); hole = np.where((face < -0.1) & (w < 0.45) & (on < 0.45), hole * 0.024, -9.0); edge = np.minimum(np.minimum(tip, U + 0.046), -hole)      # distance to the nearest border of the glove, inside positive
            upper = step(-0.15, 0.55, face); knuckle = np.sin(np.pi * np.clip((U - long * 0.36) / (long * 0.70), 0, 1)) ** 0.6 * (on < 0.5) * (w < 0.45); thick = 0.0016 + upper * (0.0022 + pad * np.maximum(knuckle, bulge * 0.82)); strap = step(-0.047, -0.044, U) * step(0.013, 0.010, U); thick = thick * (1 - strap) + 0.0042 * strap; return edge, thick, strap, gap, upper, U, V, face, np.where(on > 0.45, 1.0, 0.0), w
        sum_of = lambda f, get: sum(get(name(f, j)) for j in ("", 1, 2)); edge, thick, strap, gap, upper, U, V, face, finger, thumb = layout(q, cv.nrm[box], lambda f: cv.bones(*[name(f, j) for j in ("", 1, 2)])[box]); ve, vt, vs = layout(pts, nv, lambda f: sum_of(f, lambda b: full[:, mx.B[b]]))[:3]
        push += close * step(-0.0022, 0.0022, ve) * vt; turn = np.arctan2(V, (q - wrist) @ back); wrap_on = step(-0.098, -0.0965, U + 0.004 * np.cos(turn)) * step(0.004, -0.0005, edge) * (U < 0.0) * here; layer = (U + 0.010 * turn / np.pi) / 0.0135; ridge = np.abs(layer % 1 - 0.5) * 2; weave = pt.noise3(q, 0.0016, 1, seed)
        push += close * step(-0.101, -0.094, (pts - wrist) @ a) * step(-0.030, -0.040, (pts - wrist) @ a) * 0.0016; cloth = col(cotton) * (0.94 + 0.05 * weave + 0.06 * pt.noise3(q, 0.02, 3, seed + 1) - 0.30 * step(0.90, 1.0, ridge))[..., None]; k = wrap_on.astype(np.float32); t["color"][box] = pt.mix(t["color"][box], np.clip(cloth, 0, 1), k); t["rough"][box] = pt.mix(t["rough"][box], np.full(q.shape[:2], 0.90, np.float32), k); t["skin"][box] *= 1 - k; h = (step(1.0, 0.75, ridge) * 0.55 + 0.05 * weave) / mm; t["normal"][box] = pt.mix(t["normal"][box], pt.bump(h.astype(np.float32), 1.0), k)
        on = (step(-0.0006, 0.0006, edge) * here).astype(np.float32); big, fine = pt.noise3(q, 0.022, 3, seed + 2), pt.noise3(q, 0.0022, 2, seed + 3); piping = step(0.0034, 0.0028, edge) * (strap < 0.5); seam_at = np.minimum(np.abs(np.where(finger > 0, gap, 9.0)), np.abs(U - 0.0135)); groove = np.exp(-(seam_at / 0.0011) ** 2); stitch = step(0.0009, 0.0005, np.abs(seam_at - 0.0030)) * (np.sin((V + U) * 2 * np.pi / 0.0042) > -0.2) * upper; worn = np.clip(big * 0.8 + upper * 0.25 - 0.35, 0, 1)
        c = col(leather) * (1 + 0.10 * big + 0.06 * fine + 0.35 * worn)[..., None]; c = pt.mix(c, col(trim) * (1 + 0.08 * big)[..., None], piping); flap = strap * step(0.012, 0.0105, np.abs(V - 0.004)) * step(-0.05, 0.1, face); c = pt.mix(c, col(trim) * (0.92 + 0.08 * fine)[..., None], strap * (np.abs(U + 0.017) < 0.0115)); c = c * (1 - 0.65 * groove * (1 - strap))[..., None] + stitch[..., None] * 0.16; c = c * (1 - 0.5 * np.exp(-((np.abs(V - 0.004) - 0.0112) / 0.0007) ** 2) * strap * (face > 0))[..., None]
        h = (step(-0.001, 0.0030, edge) * 1.3 - groove * 1.1 + stitch * 0.25 + piping * 0.35 + 0.06 * fine + 0.22 * big + flap * 0.5) / mm; t["color"][box] = pt.mix(t["color"][box], np.clip(c, 0, 1).astype(np.float32), on); t["normal"][box] = pt.mix(t["normal"][box], pt.bump(h.astype(np.float32), 1.0), on); t["rough"][box] = pt.mix(t["rough"][box], np.clip(0.46 + 0.10 * big - 0.05 * fine + 0.30 * strap, 0.3, 0.95).astype(np.float32), on); t["skin"][box] *= 1 - on
        cav = t.setdefault("cavity", np.ones((s, s), np.float32)); cav[box] *= (1 - 0.45 * np.maximum(groove * on * (1 - strap), np.exp(-(edge / 0.0014) ** 2) * here)).astype(np.float32)
    m.verts["pos"] = pts + nv * push[:, None]; p.changed()
