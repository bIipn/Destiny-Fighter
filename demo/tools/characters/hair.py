"""Hair: strand pictures, and the small cards that carry them. Used for scalps, beards, moustaches, brows and lashes.

A card is a narrow strip rooted in the skin. Its picture shows a tuft of strands on nothing, so many cards together give a soft outline.
Cards take the bone weights and face shapes of the skin they grow from, so a beard follows the jaw and lashes follow a blink.
"""
import cv2
import numpy as np
from scipy.spatial import cKDTree

import mesh as mx
import paint as pt
import skin
from dfio import make_verts


# ---------------------------------------------------------------- pictures
def tuft(w, h, count, seed, length=(0.6, 1.0), gather=0.45, wave=0.0, waves=1.6, thick=(2.4, 0.9), margin=0.12, lean=0.0, start=0.28, step=3):
    """One tuft growing from the top edge down. start: strands begin at different heights over this part of the length, thin at first, so a tuft has no hard edge where it leaves the skin. Returns tone (how light), hue (a number 0..1 per strand), coverage and height, each (h, w)."""
    r = np.random.default_rng(seed); W, H = w * step, h * step; tone, hue, cover, high = (np.zeros((H, W), np.float32) for _ in range(4)); t = np.linspace(0, 1, 22); middle = r.uniform(0.3, 0.7, 3)
    for i in range(count):
        deep = i / max(count - 1, 1); x0 = r.uniform(margin, 1 - margin); goal = middle[r.integers(3)]; t0 = r.uniform(0, start) if start else -1; L = r.uniform(*length) * (0.8 + 0.2 * deep) * (1 - 0.35 * abs(x0 - 0.5) * 2 * r.random()); ph, amp = r.uniform(0, 6.28), wave * r.uniform(0.5, 1.4)
        x = x0 + (goal - x0) * gather * t ** 1.4 + amp * np.sin(6.28 * waves * t + ph) * t ** 0.7 + lean * t * t + r.normal(0, 0.05) * t * t; pts = np.stack([np.clip(x, 0.02, 0.98) * W, t * L * H], 1); a = (0.62 + 0.38 * deep) * r.uniform(0.85, 1.15); c = float(np.clip(r.beta(2, 2) * 0.8 + 0.2 * deep, 0, 1))
        for k in range(21):
            if t[k + 1] < t0: continue
            d = max(int(round(step * (thick[0] + (thick[1] - thick[0]) * t[k]) * min(0.2 + (t[k + 1] - t0) / 0.18, 1))), 1); p, q = tuple((pts[k] * 16).astype(int)), tuple((pts[k + 1] * 16).astype(int))
            for buf, v in ((tone, a * (0.85 + 0.3 * t[k])), (hue, c), (cover, 1.0), (high, 0.3 + 0.7 * deep)): cv2.line(buf, p, q, float(v), d, cv2.LINE_AA, 4)
    down = lambda a: cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA); c = down(cover); return down(tone) / np.maximum(c, 0.05), down(hue) / np.maximum(c, 0.05), c, down(high)

def picture(cols, rows, size, tones, seed=1, root=0.55, bumpy=1.2, cells={}, **kw):
    """An atlas of different tufts. tones: list of colours (0-255) from dark to light that strands are drawn from; cells: {number: other settings} for special tufts such as lashes.
    Returns colour with transparency and normals."""
    r = np.random.default_rng(seed); w, h = size // cols, size // rows; col, nrm = np.zeros((size, size, 4), np.float32), np.zeros((size, size), np.float32); y = np.linspace(0, 1, h)[:, None]
    for j in range(rows):
        for i in range(cols):
            k = {a: (b(r) if callable(b) else b) for a, b in {**kw, **cells.get(j * cols + i, {})}.items()}; tone, hue, cover, high = tuft(w, h, seed=int(r.integers(1 << 30)), **k); c = pt.ramp(tones, hue) * (tone * (root + (1 - root) * pt.smooth(0, 0.45, y)))[..., None]; c = pt.fill_out(c, cover); s = np.s_[j * h:(j + 1) * h, i * w:(i + 1) * w]; col[s] = np.concatenate([np.clip(c, 0, 1), np.clip(cover * 1.25, 0, 1)[..., None]], -1); nrm[s] = high * cover
    return {"color": col, "normal": pt.bump(nrm * bumpy * 4, 1.0)}


# ---------------------------------------------------------------- where hair grows
def scatter(p, mask, spacing, seed=1, part="head", min_y=-9.0):
    """Evenly spread roots over the painted area. mask: picture 0..1. Returns places, surface directions and texture coordinates."""
    m = p.m; T = mx.tris(m, "_" + part).astype(int); a, b, c = (m.verts["pos"][T[:, k]].astype(float) for k in range(3)); area = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2; s = mask.shape[0]; uv = m.verts["uv"][T].astype(float); q = np.clip((uv.mean(1) * s).astype(int), 0, s - 1); near = pt.blur(mask, s / 200)[q[:, 1], q[:, 0]] > 0.02
    r = np.random.default_rng(seed); w = area * near; n = int(w.sum() / spacing ** 2 * 7); f = r.choice(len(T), n, p=w / w.sum()); u, v = r.random(n), r.random(n); k = u + v > 1; u[k], v[k] = 1 - u[k], 1 - v[k]; B = np.stack([1 - u - v, u, v], 1); pos = np.einsum("nk,nkj->nj", B, m.verts["pos"][T[f]].astype(float)); nrm = np.einsum("nk,nkj->nj", B, m.verts["normal"][T[f]].astype(float)); tx = np.einsum("nk,nkj->nj", B, uv[f])
    q = np.clip((tx * s).astype(int), 0, s - 1); ok = (r.random(n) < mask[q[:, 1], q[:, 0]]) & (pos[:, 1] > min_y); pos, nrm, tx = pos[ok], nrm[ok], tx[ok]; tree = cKDTree(pos); taken = np.zeros(len(pos), bool); gone = np.zeros(len(pos), bool)
    for i in range(len(pos)):
        if gone[i]: continue
        taken[i] = True; gone[tree.query_ball_point(pos[i], spacing)] = True
    return pos[taken], nrm[taken] / np.linalg.norm(nrm[taken], axis=1, keepdims=True), tx[taken]

def along(v, n):
    """The part of v that runs along the surface, unit length."""
    v = v - n * np.sum(v * n, 1, keepdims=True); return v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-6)


# ---------------------------------------------------------------- cards
def above(m, ids, pos, gap=0.0003, rise=0.0006, most=0.006):
    """Lift strips that would run under the skin: from the second point on, both edges clear it, a little more toward the tip. ids: points of the skin; pos: strip, point, edge, xyz."""
    at, nrm = m.verts["pos"][ids].astype(float), m.verts["normal"][ids].astype(float); tree = cKDTree(at); k = pos.shape[1]
    for i in range(1, k):
        for _ in range(2): j = tree.query(pos[:, i])[1]; low = ((pos[:, i] - at[j]) * nrm[j]).sum(-1).min(1); v = nrm[j].sum(1); v /= np.linalg.norm(v, axis=1, keepdims=True); pos[:, i:] += (v * np.clip(gap + rise * i / (k - 1) - low, 0, most)[:, None])[:, None, None]
    return pos

def cards(p, part, root, nrm, flow, length, width, lift, grid, pull=(0, 0, 0), curl=0.0, segments=3, twist=0.3, sink=0.002, shade=0.45, soft=None, seed=1, narrow=0.8, round_normal=0.75, under="_head", order=None, clear=False):
    """Grow one strip per root and add them to the person as material part `part`.
    flow: direction along the skin; lift: angle off the skin in degrees; pull: gravity or comb, added more toward the tip; curl: bends back toward the skin (degrees over the length);
    grid: (columns, rows) of the picture; shade: darkness at the root; soft: jiggle softness at the tip (0..1); clear: no strip may run under the skin."""
    m = p.m; T = mx.tris(m, under).astype(int); src = np.unique(T[skin.head_parts(p) == 0] if under == "_head" else T); n = len(root); r = np.random.default_rng(seed); k = segments + 1; one = lambda v: np.broadcast_to(np.asarray(v, float), (n,)).copy(); length, width, lift, curl = one(length), one(width), np.radians(one(lift)), np.radians(one(curl)); flow = along(flow, nrm); s = np.linspace(0, 1, k); P = np.zeros((n, k, 3)); D = np.zeros((n, k, 3)); at = root - nrm * np.minimum(sink, length * 0.08)[:, None]; pull = np.broadcast_to(np.asarray(pull, float), (n, 3))
    for i in range(k):
        a = lift - curl * s[i]; d = flow * np.cos(a)[:, None] + nrm * np.sin(a)[:, None] + pull * s[i]; d /= np.linalg.norm(d, axis=1, keepdims=True); D[:, i] = d; P[:, i] = at; at = at + d * (length / segments)[:, None]
    side = np.cross(D, nrm[:, None]); side /= np.maximum(np.linalg.norm(side, axis=-1, keepdims=True), 1e-6); up = np.cross(side, D); tw = (r.normal(0, twist, n))[:, None, None]; side = side * np.cos(tw) + up * np.sin(tw); face = np.cross(side, D); w = width[:, None] * (1 - (1 - narrow) * s ** 2)[None]; pos = np.stack([P - side * w[..., None] / 2, P + side * w[..., None] / 2], 2); pos = above(m, src, pos) if clear else pos; N = nrm[:, None] * round_normal + face * (1 - round_normal) + D * 0.15; N /= np.linalg.norm(N, axis=-1, keepdims=True)
    cols, rows = grid; cell = r.integers(cols * rows, size=n) if order is None else np.asarray(order); cx, cy = cell % cols, cell // cols; mirror = r.random(n) < 0.5; u0, u1 = (cx + 0.01) / cols, (cx + 0.99) / cols; ua, ub = np.where(mirror, u1, u0), np.where(mirror, u0, u1); v = (cy[:, None] + 0.004 + 0.992 * s[None]) / rows; uv = np.stack([np.stack([np.broadcast_to(ua[:, None], v.shape), v], -1), np.stack([np.broadcast_to(ub[:, None], v.shape), v], -1)], 2)
    q = np.arange(n)[:, None] * (2 * k) + np.arange(segments)[None] * 2; I = np.stack([q, q + 1, q + 2, q + 1, q + 3, q + 2], -1).reshape(-1); V = make_verts(pos.reshape(-1, 3), uv=uv.reshape(-1, 2)); V["normal"] = np.repeat(N, 2, 1).reshape(-1, 3); V["color"][:, 0] = np.repeat(np.broadcast_to((shade + (1 - shade) * pt.smooth(0, 0.7, s)) * 255, (n, k)), 2, 1).reshape(-1)
    x = mx.Mesh(); x.flags = 1; x.bone_names = list(m.bone_names); x.parent, x.bind_pos, x.bind_rot, x.inv_bind = m.parent, m.bind_pos.copy(), m.bind_rot.copy(), m.inv_bind.copy(); x.verts, x.indices = V, I.astype("<u4"); x.subs = [[part, 0, len(I)]]; first = len(m.verts); src_pos = m.verts["pos"][src].astype(float); base = 1 - m.verts["color"][src[cKDTree(src_pos).query(root)[1]], 3] / 255.0
    V["color"][:, 3] = 255 * (1 - np.clip(np.repeat(base[:, None] + np.broadcast_to(np.asarray(0 if soft is None else soft, float).reshape(-1, 1), (n, 1)) * s[None] ** 1.3, 2, 1).reshape(-1), 0, 1)); p.add(x, part)
    # Every point of a card moves like the skin at its root, so cards stay stiff while the face moves beneath them.
    ids = np.arange(first, first + len(V)); mx.follow(p.m, ids, src_pos, src, n=4, at=np.repeat(root, 2 * k, 0)); return ids

# ---------------------------------------------------------------- long hair
def tresses(p, part, mask, tones, parting=0.0, spacing=0.0080, length=(0.33, 0.45), width=0.022, volume=0.020, wave=0.010, curl=0.150, ahead=(0.5, 0.3), face=0.078, sway=0.30, low=1.575, seed=7, size=1024):
    """Long hair that falls: every strip starts on the scalp, leaves the parting, slides down over head, neck and shoulders without entering them, and runs in soft waves that its neighbours share.
    mask: where it grows on the head picture; parting: where it is parted, in metres to the left of the middle; length, width: of a strip; volume: how far the outermost strips stand off; wave, curl: how high and how long
    the waves are; ahead: share that falls in front of the left and the right shoulder; low: down to where it grows at the nape; face: no strip comes nearer to the middle of the face than this; sway: how much the tips swing when the person moves."""
    m = p.m; r = np.random.default_rng(seed); root, nrm, tx = scatter(p, mask, spacing, seed, min_y=low); n, k, K = len(root), 14, 16; ids = np.unique(np.concatenate([mx.tris(m, a).ravel() for a in ("_body", "_head")]).astype(int)); arms = mx.weights(m)[ids][:, [i for i, b in enumerate(mx.BONES) if any(w in b for w in ("UpperArm", "Forearm", "Hand", "Finger"))]].sum(1) > 0.55; ids = ids[~arms]; q, N = m.verts["pos"][ids].astype(float), mx.smooth_normals(m)[ids]; tree = cKDTree(q)
    layer = r.random(n); L = r.uniform(*length, n); h = L / (k - 1); side = np.where(root[:, 0] > parting, 1.0, -1.0); top = mx.smooth(1.68, 1.76, root[:, 1]); front = r.random(n) < np.where(side > 0, *ahead); lift = np.radians(2 + 8 * layer); off = np.zeros(n); d = along(np.stack([side * (0.30 + 0.70 * top), np.full(n, -0.15), -0.45 * top + r.normal(0, 0.10, n)], 1), nrm) * np.cos(lift)[:, None] + nrm * np.sin(lift)[:, None]; at = root - nrm * 0.002; P = np.zeros((n, k, 3))
    for i in range(k):
        P[:, i] = at; s = i / (k - 1); steer = np.where(front, 0.16, -0.20) * mx.smooth(1.64, 1.48, at[:, 1]); d = mx.unit(d * 0.60 + 0.40 * np.stack([side * 0.04, np.full(n, -1.0), steer], 1)); at = at + d * h[:, None]
        for _ in range(3):
            far, j = tree.query(at); gap = 0.0035 + volume * layer * (0.30 + 0.70 * mx.smooth(0, 0.3, s)); deep = ((at - q[j]) * N[j]).sum(1); near = mx.smooth(1.60, 1.66, at[:, 1]) * 0.8; at = at + N[j] * np.where(far < 0.10, np.maximum(gap - deep, 0) + np.minimum(gap - deep, 0) * near, 0)[:, None]; near = (at[:, 2] > 0.035) & (at[:, 1] > 1.47) & (at[:, 1] < 1.735) & (np.abs(at[:, 0]) < face); at[near, 0] = side[near] * face
        off = np.maximum(off, np.where(at[:, 1] > 1.64, tree.query(at)[0], 0))
    lies = off < volume + 0.016; P, layer, root, n = P[lies], layer[lies], root[lies], int(lies.sum())      # no strip stands off the head
    for _ in range(3): P[:, 1:-1] = P[:, 1:-1] * 0.5 + (P[:, :-2] + P[:, 2:]) * 0.25
    u = np.linspace(0, k - 1, K); a = np.minimum(u.astype(int), k - 2); P = P[:, a] * (1 - (u - a))[None, :, None] + P[:, a + 1] * (u - a)[None, :, None]
    for _ in range(2): P[:, 1:-1] = P[:, 1:-1] * 0.5 + (P[:, :-2] + P[:, 2:]) * 0.25
    step = np.linalg.norm(np.diff(P, axis=1), axis=-1); arc = np.concatenate([np.zeros((n, 1)), np.cumsum(step, 1)], 1); D = mx.unit(np.gradient(P, axis=1)); out = (P - np.array([0, 0, 0.005])) * np.array([1, 0, 1]); out[..., 1] = np.maximum(P[..., 1] - 1.70, 0); out = mx.unit(out); out = mx.unit(out - D * (out * D).sum(-1, keepdims=True)); S = np.cross(D, out)
    ph = 6.2832 * (1.1 * pt.noise3(root, 0.085, 2, seed) + 0.07 * r.normal(size=n))[:, None] + 6.2832 * arc / curl; amp = wave * (0.25 * mx.smooth(0.03, 0.12, arc) + mx.smooth(0.10, 0.32, arc)) * r.uniform(0.7, 1.3, n)[:, None]; P = P + S * (amp * np.sin(ph))[..., None] + out * (0.55 * amp * (1 + np.cos(ph)))[..., None]; D = mx.unit(np.gradient(P, axis=1)); S = mx.unit(np.cross(D, out)); tw = r.normal(0, 0.30, n)[:, None, None]; E = S * np.cos(tw) + out * np.sin(tw); t = np.linspace(0, 1, K); w = width * (1.75 - 1.0 * layer)[:, None] * r.uniform(0.85, 1.2, n)[:, None] * (1 - 0.40 * t ** 2)[None] * (0.55 + 0.45 * mx.smooth(0, 0.12, t))[None]
    pos = np.stack([P - E * w[..., None] / 2, P + E * w[..., None] / 2], 2); flat = np.cross(E, D); flat *= np.sign((flat * out).sum(-1, keepdims=True)); nr = mx.unit(out * 0.62 + flat * 0.38); thin = layer > r.uniform(0.62, 1.05, n); cell = np.where(thin, 4 + r.integers(4, size=n), r.integers(4, size=n)); flip = r.random(n) < 0.5; u0, u1 = (cell + 0.02) / 8, (cell + 0.98) / 8; ua, ub = np.where(flip, u1, u0), np.where(flip, u0, u1); v = 0.004 + 0.992 * t; uv = np.stack([np.stack([np.broadcast_to(a[:, None], (n, K)), np.broadcast_to(v, (n, K))], -1) for a in (ua, ub)], 2)
    i0 = np.arange(n)[:, None] * (2 * K) + np.arange(K - 1)[None] * 2; I = np.stack([i0, i0 + 1, i0 + 2, i0 + 1, i0 + 3, i0 + 2], -1).reshape(-1); V = make_verts(pos.reshape(-1, 3), uv=uv.reshape(-1, 2)); V["normal"] = np.repeat(nr, 2, 1).reshape(-1, 3); light = (0.55 + 0.45 * layer)[:, None] * (0.70 + 0.30 * mx.smooth(0, 0.25, t))[None]; V["color"][:, 0] = np.repeat(light * 255, 2, 1).reshape(-1); V["color"][:, 3] = np.repeat(np.broadcast_to(255 * (1 - sway * t ** 2), (n, K)), 2, 1).reshape(-1)
    x = mx.Mesh(); x.flags = 1; x.bone_names = list(m.bone_names); x.parent, x.bind_pos, x.bind_rot, x.inv_bind = m.parent, m.bind_pos.copy(), m.bind_rot.copy(), m.inv_bind.copy(); x.verts, x.indices = V, I.astype("<u4"); x.subs = [[part, 0, len(I)]]; first = len(m.verts); y = pos.reshape(-1, 3)[:, 1]; W = np.zeros((len(V), len(mx.BONES))); head = mx.smooth(1.44, 1.60, y); neck = mx.smooth(1.32, 1.46, y); W[:, mx.B["Head"]], W[:, mx.B["Neck"]], W[:, mx.B["Spine2"]] = head, (1 - head) * neck, (1 - head) * (1 - neck)
    thinner = dict(count=lambda r: int(r.integers(18, 26)), length=(0.78, 1.0), gather=lambda r: r.uniform(0.0, 0.25), thick=(4.8, 1.8)); p.t[part] = picture(8, 1, size, tones, seed, root=0.80, bumpy=0.9, count=lambda r: int(r.integers(44, 58)), length=(0.86, 1.0), gather=lambda r: r.uniform(0.02, 0.16), wave=lambda r: r.uniform(0.005, 0.025), waves=2.3, thick=(6.4, 2.6), margin=0.05, start=0.02, cells={i: thinner for i in range(4, 8)}); p.add(x, part); mx.set_weights(p.m, W, np.arange(first, first + len(V))); print(f"  {n} strips of long hair"); return first

# ---------------------------------------------------------------- lashes
RIM = [(0.4015, 0.2875), (0.4110, 0.2785), (0.4235, 0.2738), (0.4360, 0.2735), (0.4480, 0.2770), (0.4555, 0.2830)]          # edge of the upper lid on the shared head texture, right eye

def lashes(p, part, grid, cells, length=0.0065, per_eye=15, seed=5):
    """A sparse fringe on both upper lids."""
    r = np.random.default_rng(seed)
    for side in (0, 1):
        uv = pt.path(RIM, per_eye); uv = np.stack([1 - uv[:, 0], uv[:, 1]], 1) if side else uv; pos, _ = p.spot("head", uv); out = np.sign(pos[:, :1].mean()); n = np.tile([out * 0.25, 0.05, 1.0], (per_eye, 1)); n /= np.linalg.norm(n, axis=1, keepdims=True); k = np.linspace(1, 0, per_eye); flow = np.stack([out * (0.1 + 0.9 * k), np.ones(per_eye), 0 * k], 1)
        cards(p, part, pos, n, flow, length * (0.75 + 0.35 * k), 0.0046, 48, grid, curl=34, segments=3, twist=0.1, sink=0.0004, shade=0.9, seed=seed + side, narrow=1.25, round_normal=1.0, order=r.choice(cells, per_eye))


# ---------------------------------------------------------------- a full beard
MOUTH = (0.5, 0.404)

def full_beard(p, zone, tip=(0.0, 1.458, 0.128), wide=0.104, deep=0.116, middle=(0.0, 1.600, 0.062), slope=0.021, lip=0.010):
    """Grow the face itself out into a beard: skin inside `zone` moves out onto a big soft egg that hangs from the chin. It keeps its texture, bone weights and
    face shapes, so it moves with the jaw. slope: how quickly it stands out below the mouth; lip: thickness of the moustache."""
    m = p.m; ids = np.unique(mx.tris(m, "_head")[skin.head_parts(p) == 0].astype(int)); q = m.verts["pos"].astype(float); s = zone.shape[0]; tx = m.verts["uv"][ids]; uv = np.clip((tx * s).astype(int), 0, s - 1); z = pt.blur(zone, s / 170)[uv[:, 1], uv[:, 0]]; c = np.array(middle); axis = np.array(tip) - c; long = np.linalg.norm(axis); axis /= long; fwd = np.array([0, -axis[2], -axis[1]]); fwd *= np.sign(fwd[2])
    v = q[ids] - c; R = np.linalg.norm(v, axis=1); d = v / R[:, None]; e = 2.25; far = (np.abs(d[:, 0] / wide) ** e + np.abs(d @ fwd / deep) ** e + np.abs(d @ axis / np.where(d @ axis > 0, long, 0.06)) ** e) ** (-1 / e); away = np.hypot((tx[:, 0] - MOUTH[0]) / 0.062, (tx[:, 1] - MOUTH[1]) / 0.021); cap = np.where(tx[:, 1] < MOUTH[1], lip + 0.10 * np.clip(np.abs(tx[:, 0] - 0.5) - 0.09, 0, 1), 0.003 + slope * np.clip(away - 1, 0, 9)); out = np.clip(far - R, 0.004, np.maximum(cap, 0.004)) * pt.smooth(0.0, 0.85, z); out = out * (1 + 0.22 * pt.noise3(q[ids], 0.034, 2, 7) * pt.smooth(0.006, 0.02, out)); move = d * out[:, None]
    # Smooth the result over the surface so the skin's own bumps do not show through.
    w = mx.weld(q); T = mx.tris(m, "_head")[skin.head_parts(p) == 0].astype(int); E = np.unique(np.sort(np.concatenate([w[T[:, [0, 1]]], w[T[:, [1, 2]]], w[T[:, [2, 0]]]]), 1), axis=0); n = w.max() + 1; new, k = np.zeros((n, 3)), np.zeros(n); first = np.zeros(n, int); first[w] = np.arange(len(w)); new[:] = q[first]; new[w[ids]] = q[ids] + move; k[w[ids]] = pt.smooth(0.004, 0.022, out)
    for _ in range(12): acc, cnt = np.zeros((n, 3)), np.zeros(n); np.add.at(acc, E[:, 0], new[E[:, 1]]); np.add.at(acc, E[:, 1], new[E[:, 0]]); np.add.at(cnt, E[:, 0], 1); np.add.at(cnt, E[:, 1], 1); new += (acc / np.maximum(cnt, 1)[:, None] - new) * (0.5 * k * (cnt > 0))[:, None]
    full = mx.weights(m); g = pt.smooth(0.004, 0.022, out)[:, None]; head = np.zeros((1, full.shape[1])); head[0, mx.B["Head"]] = 1; mx.set_weights(m, full[ids] * (1 - g) + head * g, ids); mx.move(m, new[w]); m.verts["color"][ids, 3] = np.minimum(m.verts["color"][ids, 3], 255 * (1 - 0.30 * pt.smooth(1.56, 1.47, new[w][ids, 1]) * g[:, 0])); p.changed()

def beard_cards(p, zone, tones, spacing=0.0074, seed=9, base=0.85):
    """What makes a beard a beard: a pelt of short tufts, long wiry locks at jaw and chin that break up the outline, and a moustache combed out over the lip.
    base: how light the hair is where it leaves the skin. Two cells of the picture hold lashes."""
    r = np.random.default_rng(seed); s = zone.shape[0]; x, y = skin.grid(s); near = np.hypot((x - MOUTH[0]) / 0.062, (y - MOUTH[1]) / 0.021); fringe = dict(count=lambda r: int(r.integers(5, 8)), length=(0.7, 1.0), gather=0.1, wave=0.0, thick=(5.0, 1.6), margin=0.10, start=0)
    p.t["beard"] = picture(4, 2, 1024, tones, seed, root=base, count=lambda r: int(r.integers(20, 34)), length=(0.45, 1.0), gather=lambda r: r.uniform(0.0, 0.5), wave=lambda r: r.uniform(0.03, 0.10), waves=1.9, thick=(4.6, 1.5), cells={6: fringe, 7: fringe}); grow = zone * (near > 1.5) * np.where((y < 0.40) & (np.abs(x - 0.5) < 0.10), 0, 1); pick = lambda n: r.integers(6, size=n)
    def layer(gap, length, width, lift, spread, curl, soft, first, only=None):
        root, n, _ = scatter(p, grow if only is None else grow * only, gap, seed + first); low = pt.smooth(1.60, 1.50, root[:, 1]); N = len(root); fan = np.stack([root[:, 0] * 7 + r.normal(0, spread, N), np.full(N, -1.0), np.full(N, 0.32) + r.normal(0, spread, N)], 1); L = (length[0] + (length[1] - length[0]) * low) * r.uniform(0.65, 1.2, N)
        cards(p, "beard", root, n, fan, L, width * r.uniform(0.7, 1.25, N), lift[0] + (lift[1] - lift[0]) * low + r.normal(0, 8, N), (4, 2), pull=(0, -0.20, 0.04), curl=curl + r.normal(0, 14, N), segments=3, twist=0.45, sink=0.004, shade=base, soft=soft * (0.3 + 0.7 * low), seed=seed + first, order=pick(N))
    low = pt.smooth(0.42, 0.47, y) + pt.smooth(0.33, 0.30, np.abs(x - 0.5) * -1 + 0.5) * 0.6; layer(spacing, (0.024, 0.046), 0.0135, (15, 24), 0.20, 16, 0.25, 0); layer(0.0125, (0.045, 0.085), 0.0150, (26, 40), 0.34, 6, 0.45, 1, np.clip(low, 0, 1)); layer(0.021, (0.050, 0.105), 0.0120, (34, 52), 0.55, -20, 0.55, 2, np.clip(low, 0, 1))
    moustache(p, "beard", (4, 2), range(6), seed=seed + 3)
    lashes(p, "beard", (4, 2), (6, 7))

def moustache(p, part, grid, cells, rows=((0.3705, 0.017, 34), (0.3775, 0.017, 34), (0.3845, 0.015, 30)), wide=0.062, long=0.016, width=0.0105, patchy=0.0, shade=0.7, seed=12):
    """Combed out to both sides over the lip. rows: (height on the picture, length in the middle, how many); patchy: share of tufts that never grew; shade: darkness at the roots, near 1 for white hair."""
    r = np.random.default_rng(seed)
    for k, (dy, L0, n) in enumerate(rows):
        u = np.linspace(-1, 1, n) + r.normal(0, 0.015, n); u = u[r.random(n) >= patchy * (0.5 + np.abs(np.abs(u) - 0.45))]; n = len(u); pos, nn = p.spot("head", np.stack([0.5 + wide * u, dy + 0.016 * np.abs(u) ** 1.7], 1)); side = np.sign(pos[:, 0] + r.normal(0, 0.002, n)); f = np.clip(np.abs(pos[:, 0]) / 0.035, 0, 1); flow = np.stack([side * (0.40 + 1.1 * f), np.full(n, -1.0) + 0.40 * f, np.full(n, 0.2)], 1) + r.normal(0, 0.14, (n, 3))
        cards(p, part, pos, nn, flow, (L0 + long * f) * r.uniform(0.85, 1.15, n), width, 20 + r.normal(0, 6, n), grid, pull=(0, -0.10, 0), curl=20, segments=3, twist=0.25, sink=0.002, shade=shade, seed=seed + k, order=r.choice(list(cells), n))
