"""Bare hands close up: creases over the finger joints, redder knuckles, tendons on the back, short clean nails. Call after skin.arms."""
import numpy as np

import mesh as mx
import paint as pt
import wear


def knuckles(p, red=0.6, creases=1.0, nail=(214, 170, 150)):
    """Everything is drawn into the body picture (colour, relief, shine) from where the finger bones are, so it fits every avatar's hands.
    The lines live in the relief: as colour they would melt into brown rings on the phone's smaller pictures."""
    m = p.m; t = p.t["body"]; s = p.size["body"]; z = s / 2048; cv = p.canvas(); full = mx.weights(m); pts = m.verts["pos"].astype(float); bare = p.where("skin"); h, dark, warm, plate, rim = (np.zeros((s, s), np.float32) for _ in range(5))
    for side in "LR":
        wrist, a, x, back, long, P = wear.hand_frame(p, side); yy, xx = np.nonzero((np.linalg.norm(cv.pos - wrist, axis=-1) < 0.25) & cv.on & (bare > 0.5)); q = cv.pos[yy, xx].astype(float); wob = pt.noise3(cv.pos[yy, xx], 0.006, 2, 5) * 0.0007; broken = 0.75 + 0.5 * pt.noise3(cv.pos[yy, xx], 0.004, 2, 9); put = lambda pic, v: pic.__setitem__((yy, xx), np.maximum(pic[yy, xx], v))
        for f in range(5):
            names = [f"{side} Finger{f}", f"{side} Finger{f}1", f"{side} Finger{f}2"]; J = [P[mx.B[n]] for n in names]; own = pt.smooth(0.15, 0.85, cv.bones(*names)[yy, xx]); last = pts[full[:, mx.B[names[2]]] > 0.5]; tip = J[2] + (J[2] - J[1]) / np.linalg.norm(J[2] - J[1]) * ((last - J[2]) @ (J[2] - J[1])).max() / np.linalg.norm(J[2] - J[1])
            b = back if f else back * 0.55 + x * 0.84; up = lambda c, d: (lambda v: v @ (b - d * (b @ d)) / np.maximum(np.linalg.norm(v, axis=1) * np.linalg.norm(b - d * (b @ d)), 1e-6))((q - c) - ((q - c) @ d)[:, None] * d)          # 1 on the back of the finger, -1 on its inside
            for k, (c, d) in enumerate(((J[1], J[2] - J[0]), (J[2], tip - J[1]))):
                d = d / np.linalg.norm(d); u = (q - c) @ d + wob; side_ = up(c, d); top = pt.smooth(-0.1, 0.7, side_); bow = 1 + 0.35 * (1 - np.clip(side_, 0, 1)); line = (sum(np.exp(-((u - o * bow) / 0.0008) ** 2) for o in ((-0.0042, -0.0014, 0.0014, 0.0042) if k == 0 else (-0.0018, 0.0010))) * top * broken + 0.8 * np.exp(-(u / 0.0011) ** 2) * pt.smooth(0.1, -0.5, side_)) * (1 if f or k else 0); put(dark, np.clip(line, 0, 1) * own); put(warm, np.exp(-(u / 0.0095) ** 2) * pt.smooth(-0.7, 0.8, side_) * own * (1 - 0.35 * k))
            put(warm, 0.8 * own * pt.smooth(0.016, 0.004, (tip - q) @ (tip - J[2]) / np.linalg.norm(tip - J[2])))
            if f:
                d = J[0] - wrist; d /= np.linalg.norm(d); v = q - J[0]; put(warm, np.exp(-np.sum(v ** 2, 1) / 0.0125 ** 2) * pt.smooth(-0.2, 0.7, up(J[0], d))); w = q - wrist; along = w @ d / np.linalg.norm(J[0] - wrist); r = np.linalg.norm(w - (w @ d)[:, None] * d - b * ((w - (w @ d)[:, None] * d) @ b)[:, None], axis=1); tendon = np.exp(-(r / 0.0026) ** 2) * pt.smooth(0.25, 0.6, along) * pt.smooth(1.08, 0.92, along) * pt.smooth(0.2, 0.7, w @ b / 0.012); h[yy, xx] += tendon * 1.6 * z
            d = (tip - J[2]) / np.linalg.norm(tip - J[2]); e = np.cross(d, b); e /= np.linalg.norm(e); wide = 0.0056 if f else 0.0072; v = q - (tip - d * 0.0078); r = ((np.abs(v @ e) / wide) ** 4 + (np.abs(v @ d) / 0.0068) ** 4) ** 0.25; on = own * pt.smooth(0.35, 0.6, up(tip - d * 0.0078, d)); put(plate, pt.smooth(1.05, 0.92, r) * on); put(rim, np.exp(-((r - 1.10) / 0.10) ** 2) * on)
    k = bare; warm = pt.blur(warm, 2.5 * z) * k; c = t["color"] * (1 + (warm * red)[..., None] * np.array([0.015, -0.14, -0.13], np.float32)); c = c * (1 - (dark * k * 0.10 * creases)[..., None] * np.array([0.7, 1.1, 1.1], np.float32)); near = pt.blur(c, 6 * z); c = pt.mix(c, near * 0.45 + np.array(nail, np.float32) / 255 * 0.55 * pt.luma(near)[..., None] / max(pt.luma(np.array(nail, np.float32) / 255), 0.1), plate * 0.8); t["color"] = np.clip(c * (1 - 0.22 * rim * k)[..., None], 0, 1).astype(np.float32)
    h = h - dark * 0.9 * creases * z + plate * 0.5 * z - rim * 0.9 * z; t["normal"] = pt.add_normal(t["normal"], pt.bump(h.astype(np.float32), 1.0), k); t["rough"] = pt.mix(t["rough"], np.full((s, s), 0.30, np.float32), plate * k); t["cavity"] = t.get("cavity", np.ones((s, s), np.float32)) * (1 - 0.30 * dark * k * creases) * (1 - 0.25 * rim * k)
