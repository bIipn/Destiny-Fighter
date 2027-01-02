"""Skin: find it, take the photographed light out of it, set its tone and shine, and match the hands to the face.

Every Rocketbox head shares one texture template, so features sit at known places (fractions of the picture, from the top left).
"""
import numpy as np

import mesh as mx
import paint as pt

LIPS, NOSE, CHEEKS, BROWS = (0.500, 0.403), (0.500, 0.340), ((0.385, 0.365), (0.615, 0.365)), ((0.425, 0.252), (0.575, 0.252))


def grid(size): a = (np.arange(size, dtype=np.float32) + 0.5) / size; return np.meshgrid(a, a)
def blob(size, at, rx, ry=None, soft=0.5):
    """Soft oval spot on a picture: 1 inside, fading out over the outer `soft` part."""
    x, y = grid(size); r = np.hypot((x - at[0]) / rx, (y - at[1]) / (ry or rx)); return pt.smooth(1.0, 1.0 - soft, r)

def head_parts(p):
    """Label each triangle of the head: 0 face, scalp and neck, 1 eyeball, 2 inside of the mouth, 3 caps and the like, 4 ponytails: behind the head or below it."""
    m = p.m; T = mx.tris(m, "_head").astype(int); lab = mx.islands(m, "_head"); w = mx.weights(m); out = np.zeros(len(T), int); pos = m.verts["pos"]; eye = m.bind_world()[0][0][mx.B["LEye"]][1]
    for i in range(1, lab.max() + 1):
        ids = T[lab == i].ravel(); q = pos[ids]; e = w[ids][:, [mx.B["REye"], mx.B["LEye"]]].sum(1).mean(); uv = m.verts["uv"][ids].mean(0)
        out[lab == i] = 1 if e > 0.5 else 2 if uv[0] < 0.2 and uv[1] > 0.6 and np.ptp(q[:, 0]) < 0.09 else 4 if q[:, 2].mean() < -0.05 or q[:, 1].mean() < eye - 0.05 else 3
    return out

def find(p):
    """Masks on the head picture: skin, hair, eyes, mouth, other (caps and ponytails), tail (ponytails alone)."""
    s = p.size["head"]; cv = p.canvas("head"); c = p.t["head"]["color"]; lab = head_parts(p); kind = np.where(cv.on, lab[np.maximum(cv.face, 0)], -1); face = kind == 0; x, y = grid(s)
    f = pt.blur(c, s / 700); ref = np.median(f[sum(blob(s, q, 0.035) for q in CHEEKS) > 0.5], axis=0); L, L0 = pt.luma(f), pt.luma(ref); d = np.log(np.maximum(L, 0.01) / L0); ch = f / np.maximum(L, 0.02)[..., None] - ref / L0
    dist = np.sqrt((np.minimum(d, 0) / 1.05) ** 2 + (np.maximum(d, 0) / 0.75) ** 2 + (ch[..., 0] / 0.45) ** 2 + (ch[..., 2] / 0.42) ** 2); like = pt.smooth(0.95, 0.55, dist) * face
    mid = pt.blur(like, s / 400); inner = blob(s, (0.5, 0.33), 0.17, 0.15, 0.25); neck = pt.smooth(0.47, 0.52, y) * face; skin = np.clip(np.maximum(mid, inner * face), 0, 1); skin = np.maximum(skin, neck * pt.smooth(0.2, 0.5, pt.blur(like, s / 60)))
    p.head = {"skin": skin, "hair": (1 - skin) * face, "eyes": (kind == 1).astype(np.float32), "mouth": (kind == 2).astype(np.float32), "other": (kind >= 3).astype(np.float32), "tail": (kind == 4).astype(np.float32), "face": face.astype(np.float32), "ref": ref}; return p.head

def silver(p):
    """Grey and white hair is no darker than skin, so find() takes it for skin. What tells it apart is that it has hardly any colour. Corrects the masks: whole hair inside, single hairs along the edge."""
    s = p.size["head"]; c = p.t["head"]["color"]; warm = (c[..., 0] - c[..., 2]) / np.maximum(pt.luma(c), 0.03); warm = warm / np.median(warm[sum(blob(s, q, 0.035) for q in CHEEKS) > 0.5])
    off = np.maximum.reduce([blob(s, (0.5, 0.36), 0.205, 0.22, 0.12), *(blob(s, e, 0.046, 0.075, 0.2) for e in EARS)]); broad = pt.blur(pt.smooth(0.94, 0.80, pt.blur(warm, s / 50)) * (1 - off) * (grid(s)[1] < 0.53), s / 60)
    a = np.maximum(pt.smooth(0.92, 0.62, pt.blur(warm, s / 1500)) * np.clip(broad * 2.2, 0, 1) * (1 - off), pt.smooth(0.55, 0.95, broad)) * p.head["face"]; p.head["hair"] = np.maximum(p.head["hair"], a); p.head["skin"] = p.head["skin"] * (1 - a); p.head["silver"] = a

def whiten(p, tones, seed=12):
    """Give the hair that silver() found its colours, from the shade between the hairs to the lightest hair. White hair lets light through, so it is lit like skin."""
    t = p.t["head"]; s = p.size["head"]; c = t["color"]; L = pt.luma(c); a = p.head["silver"]; broad = pt.blur(L, s / 60); broad = broad / np.median(broad[a > 0.9]) - 1
    t["color"] = pt.mix(c, np.clip(pt.ramp(tones, 0.42 + 0.95 * (np.clip(L / np.maximum(pt.blur(L, s / 200), 0.01), 0.4, 2.2) - 1) + 0.5 * np.clip(broad, -0.5, 0.5) + 0.14 * pt.noise(s, s / 45, seed, 3)), 0, 1), a); t["skin"] = np.clip(t["skin"] + 0.55 * a, 0, 1)

def delight(p, far=0.6, near=0.3):
    """Even out the broad light and shade that was photographed into the face, so the game's own light can do the work."""
    t = p.t["head"]; c, s = t["color"], p.size["head"]; k = p.head["skin"]; w = (k > 0.6).astype(np.float32) * (1 - blob(s, LIPS, 0.075, 0.035)); L = pt.luma(c); goal = float(np.median(L[w > 0]))
    for r, amount in ((s / 11, far), (s / 45, near)): low = pt.blur_in(L, w, r); gain = np.clip(goal / np.maximum(low, 0.02), 0.6, 1.9) ** amount; gain = pt.mix(np.ones_like(gain), gain, k * np.clip(pt.blur(w, r) * 3, 0, 1)); c = c * gain[..., None]; L = L * gain
    t["color"] = np.clip(c, 0, 1)

def tone(p, rgb, amount=1.0):
    """Shift the skin toward a new average colour (display values 0-255), keeping all its variation."""
    t = p.t["head"]; k = p.head["skin"]; ref = np.median(t["color"][k > 0.8], axis=0); gain = (np.array(rgb, np.float32) / 255 / ref) ** amount; t["color"] = pt.mix(t["color"], np.clip(t["color"] * gain, 0, 1), k); p.head["ref"] = ref * gain

def hands(p, darker=0.96, bare="skin"):
    """Match hands and forearms to the face and neck, and mark them as bare skin."""
    t = p.t["body"]; k = p.where(bare); c = t["color"]; s = p.size["body"]; cv = p.canvas(); own = np.median(c[(k > 0.5) & cv.on], axis=0); y = grid(p.size["head"])[1]; hs = (p.head["skin"] > 0.8) & p.canvas("head").on; mid = lambda f: np.median(p.t["head"]["color"][hs & f], axis=0); neck = (mid(y > 0.5) + mid((y > 0.12) & (y < 0.45))) / 2; t["color"] = pt.mix(c, np.clip(c * neck / own * darker, 0, 1), k)
    t["skin"] = np.maximum(t["skin"], k); t["rough"] = pt.mix(t["rough"], np.full((s, s), 0.56, np.float32), k)

def shine(p):
    """How glossy each spot of the head is: oily forehead and nose, drier cheeks, wet eyes and lips, matt hair."""
    t = p.t["head"]; h = p.head; s = p.size["head"]; r = np.full((s, s), 0.56, np.float32); g = t.get("gloss")
    oily = np.maximum.reduce([blob(s, (0.5, 0.19), 0.12, 0.07, 0.8), blob(s, NOSE, 0.035, 0.09, 0.7), blob(s, (0.5, 0.455), 0.05, 0.03, 0.8) * 0.5]); r -= 0.16 * oily
    if g is not None: g = g[..., 0]; w = h["skin"]; r -= np.clip((g - pt.blur_in(g, w, s / 30)) * 2.0, -0.08, 0.12) * w
    r = pt.mix(r, np.full_like(r, 0.36), blob(s, LIPS, 0.055, 0.024, 0.5)); r = pt.mix(r, np.full_like(r, 0.80), h["hair"]); r = pt.mix(r, np.full_like(r, 0.08), h["eyes"]); r = pt.mix(r, np.full_like(r, 0.50), h["mouth"]); r = pt.mix(r, np.full_like(r, 0.88), h["other"])
    lids = np.maximum(*(blob(s, (x, 0.284), 0.056, 0.040, 0.6) for x in (0.428, 0.572))) * (1 - h["eyes"]); t["rough"] = pt.mix(r, np.maximum(r, 0.62), lids); t["skin"] = np.maximum(h["skin"] * (1 - 0.3 * lids), h["mouth"] * 0.45)

def teeth(p, rgb=(184, 169, 144)):
    """Plain teeth of one colour, a little darker toward the back; the photographs have a flash on the front ones and soot on the rest."""
    t = p.t["head"]; c = t["color"]; s = p.size["head"]; x, y = grid(s); tooth = p.head["mouth"] * pt.smooth(0.60, 0.76, c[..., 1] / np.maximum(c[..., 0], 0.02)) * (x < 0.15) * (np.abs(y - 0.81) < 0.085); tooth = pt.blur(tooth, s / 2048)
    L = pt.luma(c); relief = np.clip(L / np.maximum(pt.blur_in(L, tooth, s / 170), 0.02), 0.55, 1.25) ** 0.8; back = 1 - 0.35 * pt.smooth(0.015, 0.075, np.abs(y - 0.81)); t["color"] = pt.mix(c, np.clip(np.array(rgb, np.float32) / 255 * (relief * back)[..., None], 0, 1), tooth)

def basic(p, rgb=None, amount=1.0, bare="skin", ivory=(184, 169, 144), grey=False):
    """The usual treatment in one go. grey: grey or white hair."""
    find(p); silver(p) if grey else None; delight(p); teeth(p, ivory)
    if rgb is not None: tone(p, rgb, amount)
    if (p.where("skin") > 0.5).any(): hands(p, bare=bare)
    shine(p)


# ---------------------------------------------------------------- close-up detail
def beard_zone(size, soft=0.010):
    """Where a man's beard grows: sideburns, jaw, chin, moustache and throat, without the lips."""
    half = [(0.285, 0.335), (0.313, 0.338), (0.327, 0.385), (0.372, 0.408), (0.425, 0.398), (0.441, 0.374), (0.468, 0.363), (0.492, 0.368)]; low = [(0.500, 0.565), (0.400, 0.548), (0.330, 0.500), (0.290, 0.420)]
    a = pt.region(size, half + [(1 - x, y) for x, y in reversed(half)] + [(1 - x, y) for x, y in reversed(low)][:-1] + low, soft); return a * (1 - blob(size, (0.5, 0.404), 0.064, 0.026, 0.35))

BROW = [(0.468, 0.262), (0.458, 0.246), (0.425, 0.238), (0.398, 0.243), (0.380, 0.262), (0.397, 0.254), (0.425, 0.251), (0.450, 0.259)]

BROW_THIN = [(0.476, 0.253), (0.459, 0.2425), (0.435, 0.2375), (0.412, 0.2425), (0.392, 0.257), (0.412, 0.2495), (0.435, 0.2455), (0.459, 0.2505), (0.474, 0.259)]      # plucked and drawn on

def brow_area(size, soft=0.004): return np.clip(pt.region(size, BROW, soft) + pt.region(size, [(1 - a, b) for a, b in BROW], soft), 0, 1)

def pores(p, strength=1.0, lumps=1.0, seed=2):
    """Skin that is not plastic: pores in the normal map and the shine, larger unevenness underneath."""
    t = p.t["head"]; s = p.size["head"]; k = p.head["skin"]; z = s / 2048; area = np.maximum.reduce([blob(s, NOSE, 0.060, 0.080, 0.6), *(blob(s, q, 0.075, 0.075, 0.7) * 0.9 for q in CHEEKS), blob(s, (0.5, 0.19), 0.16, 0.08, 0.6) * 0.8, blob(s, (0.5, 0.455), 0.05, 0.04, 0.6) * 0.8]) * 0.75 + 0.35
    pit = np.minimum(pt.grain(s, seed, 0.62 * z, 1.5 * z), 0) * 0.8 + pt.grain(s, seed + 1, 1.3 * z, 3.2 * z) * 0.35; soft = pt.noise(s, 30 * z, seed + 2, 3) * 0.55 * lumps; lips = blob(s, LIPS, 0.058, 0.026, 0.4); lines = pt.cv2.GaussianBlur(np.random.default_rng(seed).normal(size=(s, s)).astype(np.float32), (0, 0), sigmaX=1.1 * z, sigmaY=9 * z) * 7
    h = (pit * area * strength * 0.55 * (1 - lips) + soft) + lines * lips * 0.5; t["normal"] = pt.add_normal(t["normal"], pt.bump(h.astype(np.float32), 1.5), k); t["rough"] = np.clip(t["rough"] + k * (-pit * area * 0.10 + soft * 0.03), 0.05, 1); t["color"] = np.clip(t["color"] * (1 + k * (pit * area * 0.045 * strength))[..., None], 0, 1); t["cavity"] = np.clip(1 + pit * k * area * 0.10, 0, 1)

def stubble(p, rgb, amount=0.5, length=4.0, seed=4, zone=None, per=10.0):
    """Short beard hair painted into the skin, each one also a tiny bump."""
    t = p.t["head"]; s = p.size["head"]; z = s / 2048; x, y = grid(s); m = (beard_zone(s) if zone is None else zone) * np.maximum(p.head["skin"], 0.0); patch = np.clip(0.75 + 0.5 * pt.noise(s, 60 * z, seed, 3), 0.2, 1); a, tone = pt.strokes(m * patch, np.pi / 2 + (0.5 - x) * 2.2, length * z, 0.62 * max(z, 0.6), per * z * z, seed)
    c = t["color"]; under = c * (1 - (1 - np.array([0.86, 0.87, 0.90], np.float32)) * (m * amount)[..., None]); t["color"] = pt.mix(under, np.array(rgb, np.float32) / 255 * tone[..., None], a * min(amount * 1.3, 0.95)); t["normal"] = pt.add_normal(t["normal"], pt.bump(a * 0.8, 1.0), 0.7 * m); t["rough"] = np.clip(t["rough"] + 0.07 * m * amount, 0, 1)

def brows(p, rgb, amount=0.8, length=13, thick=1.0, gap=None, seed=6, per=7.0, shape=BROW):
    """Thicken and darken the eyebrows with single hairs. gap: (start, end, width) of a scar with no hair, on the texture."""
    t = p.t["head"]; s = p.size["head"]; z = s / 2048; x, y = grid(s); m = np.maximum(pt.region(s, shape, 0.004), pt.region(s, [(1 - a, b) for a, b in shape], 0.004)) * thick; side = np.where(x < 0.5, 1.0, -1.0); inner = np.clip(1 - np.abs(np.abs(x - 0.5) - 0.045) / 0.075, 0, 1); a = np.where(side > 0, np.pi - 0.15 + inner * 0.95, 0.15 - inner * 0.95)
    c, tone = pt.strokes(np.clip(m, 0, 1) ** 1.3, a, length * z, 0.55 * max(z, 0.7), per * z * z, seed, 0.16, side * -0.45); c = c * amount
    if gap: c = c * (1 - np.clip(pt.line(s, gap[0], gap[1], taper=0.4, wobble=0.6) * 1.6, 0, 1))
    t["color"] = pt.mix(t["color"], np.array(rgb, np.float32) / 255 * tone[..., None], c); t["normal"] = pt.add_normal(t["normal"], pt.bump(c * 1.4, 1.0), 0.8); t["rough"] = pt.mix(t["rough"], np.full((s, s), 0.62, np.float32), c); t["skin"] = t["skin"] * (1 - 0.5 * c)

EARS = ((0.243, 0.345), (0.757, 0.345))

def mark(p, at, size, leaves=(0.56, 0.44, 0.39), turn=0.0, seed=31):
    """A birthmark: a flat brown patch in the skin with an uneven edge. at: its middle on the head picture; size: length (down the face) and width in metres on the avatar; leaves: how much of the
    skin's own red, green and blue it lets through, so pores, shine and every small unevenness stay visible in it. Call after pores."""
    t = p.t["head"]; s = p.size["head"]; cv = p.canvas("head"); q = cv.pos.astype(np.float32); i, j, o = int(at[1] * s), int(at[0] * s), max(s // 256, 2); c = q[i, j]; unit = lambda v: v / max(float(np.linalg.norm(v)), 1e-9); down = unit(q[i + o, j] - q[i - o, j]); over = q[i, j + o] - q[i, j - o]; over = unit(over - down * float(over @ down))
    d = q - c; u, v = d @ down, d @ over; u, v = u * np.cos(turn) + v * np.sin(turn), v * np.cos(turn) - u * np.sin(turn); near = cv.on & (np.linalg.norm(d, axis=-1) < 1.2 * max(size)); r = np.hypot(u / (size[0] / 2), v / (size[1] / 2)); n = [pt.noise(s, s * w / 0.5, seed + k, 2) for k, w in enumerate((0.0042, 0.0016))]
    k = (pt.smooth(1.10, 0.86, r + 0.34 * n[0] + 0.14 * n[1]) * near * p.head["skin"]).astype(np.float32); t["color"] = np.clip(t["color"] * (1 - k[..., None] * (1 - np.array(leaves, np.float32) * (1 + 0.10 * n[1])[..., None])), 0, 1).astype(np.float32); return k

def scalp(p, rgb, seed=8):
    """Paint the shaved and combed hair under the cards in one colour: every texel is part skin, part hair, by how dark it was."""
    t = p.t["head"]; s = p.size["head"]; c = t["color"]; h = p.head["hair"]; L = pt.luma(c); k = p.head["skin"]; light, dark = pt.luma(np.median(c[k > 0.9], axis=0)), np.percentile(L[h > 0.9], 20); near = pt.blur(h, s / 200); w = pt.smooth(0.03, 0.35, near) * p.head["face"] * (1 - np.maximum(*(blob(s, e, 0.050, 0.085, 0.15) for e in EARS))); a = np.clip((light * 0.86 - L) / max(light * 0.86 - dark, 0.05), 0, 1)
    soft = np.median(c[k > 0.9], axis=0) * (0.93 + 0.07 * pt.noise(s, 40, seed, 2))[..., None]; fine = np.clip(L / np.maximum(pt.blur(L, s / 170), 0.02), 0.5, 1.8)[..., None]; new = soft * (1 - a)[..., None] + np.array(rgb, np.float32) / 255 * a[..., None] * fine; t["color"] = pt.mix(c, np.clip(new, 0, 1), w); t["skin"] = np.clip(t["skin"] * (1 - w) + (1 - a) * w, 0, 1)

def thick(colours):
    """How well hair of these colours (0..1) keeps the sky out: dark hair fully, red, blond and white hair little. Red tells it best, because the pigment takes blue and green first."""
    return 1 - 0.8 * float(pt.smooth(0.35, 0.65, np.median(colours[:, 0]))) if len(colours) else 0.0

def hair_shade(p, amount=0.42):
    """Hair shades itself: where the head picture shows hair instead of skin, less of the sky gets in. Without this painted hair looks veiled in grey."""
    t = p.t["head"]; s = p.size["head"]; cover = (1 - t.get("skin", np.ones((s, s), np.float32))) * p.head["face"] * (1 - blob(s, (0.5, 0.404), 0.070, 0.035, 0.3)); cover = np.maximum(pt.smooth(0.35, 0.85, pt.blur_in(cover, p.head["face"], s / 300)) * p.head["face"], p.head["tail"]); on = cover > 0.5
    return 1 - np.maximum(amount * cover, p.head.get("trimmed", 0)) * thick(t["color"][on])

SIDE = [(0.350, 0.225), (0.331, 0.257), (0.317, 0.294), (0.308, 0.317), (0.303, 0.342), (0.297, 0.368), (0.289, 0.388), (0.283, 0.384), (0.283, 0.355), (0.284, 0.335), (0.277, 0.314), (0.262, 0.298), (0.240, 0.286), (0.240, 0.215), (0.300, 0.195)]     # the shaved side of a man's head, from the temple down to the end of the sideburn
BURN = [(0.272, 0.325), (0.290, 0.300), (0.312, 0.318), (0.310, 0.350), (0.303, 0.380), (0.292, 0.402), (0.278, 0.402), (0.279, 0.360)]          # the thick patch in front of the ear

def trim(p, tones, even=0.9, amount=0.6, length=12.0, per=5.0, seed=13):
    """Temple and sideburn as one trimmed area: the dark patch in front of the ear is brought level with the thin hair above it, then fine short hairs run over both. tones: hair from dark to light (0-255)."""
    t = p.t["head"]; s = p.size["head"]; z = s / 2048; x, y = grid(s); side = np.where(x < 0.5, 1.0, -1.0); a, b = (np.maximum(pt.region(s, o, soft), pt.region(s, [(1 - u, v) for u, v in o], soft)) for o, soft in ((BURN, 0.005), (SIDE, 0.0045)))
    c = t["color"]; lift = np.clip(pt.luma(p.head["ref"]) * 0.78 / np.maximum(pt.blur(pt.luma(c), s / 130), 0.02), 1, 3) ** even; c = np.clip(c * pt.mix(np.ones_like(lift), lift, a)[..., None], 0, 1)
    h, tone = pt.strokes(b * (1 - 0.45 * pt.smooth(0.345, 0.388, y)), np.pi / 2 + side * (0.42 - 0.25 * pt.smooth(0.32, 0.38, y)), length * z, 0.46 * max(z, 0.8), per * z * z, seed, 0.16, side * -0.10, 0.5); k = h * amount
    t["color"] = pt.mix(c, pt.ramp(tones, 0.45 * tone), k); t["normal"] = pt.add_normal(t["normal"], pt.bump(h * 0.7, 1.0), 0.6 * b); t["rough"] = pt.mix(t["rough"], np.full((s, s), 0.88, np.float32), 0.7 * b); t["skin"] = np.maximum(t["skin"], a) * (1 - b * (0.45 + 0.30 * h)); p.head["trimmed"] = 0.5 * b

def eyes(p, iris=((74, 44, 22), (128, 80, 38)), pupil=0.40, white=(206, 192, 180), red=0.35, seed=5):
    """A clean eyeball: no photographed windows, a dark ring round the iris, fine veins, and shade from the upper lid."""
    s = p.size["head"]; t = p.t["head"]; n = int(0.124 * s) * 4; cx, cy = 0.26355, 0.9324; r = np.random.default_rng(seed); a = (np.arange(n) + 0.5) / n - 0.5; x, y = np.meshgrid(a * 0.124, a * 0.124); d = np.hypot(x, y) / 0.0172; an = np.arctan2(y, x)
    veins = np.zeros((n, n), np.float32)
    for i in range(46):
        q = r.uniform(0, 6.28); pts = []; e = r.uniform(2.3, 3.2)
        for k in range(14): pts.append((np.cos(q) * e, np.sin(q) * e)); q += r.normal(0, 0.05); e -= r.uniform(0.03, 0.13)
        pt.cv2.polylines(veins, [((np.array(pts) * 0.0172 / 0.124 + 0.5) * n).astype(np.int32)], False, float(r.uniform(0.3, 1.0)), 2, pt.cv2.LINE_AA)
    edge = pt.smooth(1.5, 3.1, d); c = np.array(white, np.float32) / 255 * (1 - edge[..., None] * np.array([0.10, 0.34, 0.40])); c = pt.mix(c, np.array([0.62, 0.20, 0.16], np.float32), pt.blur(veins, 1.6) * red); c = c * (1 - 0.10 * np.exp(-((d - 1.05) / 0.12) ** 2))[..., None]
    ray = np.zeros((n, n), np.float32)
    for f, m in ((38, 0.5), (71, 0.35), (127, 0.3)): ray += np.interp(an, np.linspace(-np.pi, np.pi, f), np.append(v := r.normal(size=f - 1), v[0])).astype(np.float32) * m
    lo, hi = (np.array(v, np.float32) / 255 for v in iris); warm = np.exp(-((d - pupil - 0.17) / 0.17) ** 2) + 0.25 * ray * pt.smooth(pupil, pupil + 0.2, d); ir = lo + (hi - lo) * np.clip(warm * 0.8 + 0.25, 0, 1)[..., None]; ir = ir * (1 - 0.75 * pt.smooth(0.78, 1.0, d))[..., None]; ir = pt.mix(ir, np.full(3, 0.012, np.float32), pt.smooth(pupil + 0.05, pupil - 0.03, d)); c = pt.mix(c, ir, pt.smooth(1.06, 0.95, d)); lid = 1 - 0.42 * pt.smooth(-0.55, -1.6, y / 0.0172); c = c * lid[..., None]
    h = n // 4; c = pt.cv2.resize(c.astype(np.float32), (h, h), interpolation=pt.cv2.INTER_AREA); x0, y0 = int(round((cx - 0.062) * s)), int(round((cy - 0.062) * s)); hh = min(h, s - y0); box = np.s_[y0:y0 + hh, x0:x0 + h]; on = p.head["eyes"][box] > 0; D = pt.cv2.resize(d.astype(np.float32), (h, h), interpolation=pt.cv2.INTER_AREA)[:hh]
    for key, v in (("color", c[:hh]), ("normal", np.broadcast_to(np.array([0.5, 0.5, 1.0], np.float32), (hh, h, 3))), ("rough", (0.07 + 0.09 * pt.smooth(0.95, 1.3, D))), ("skin", np.ones((hh, h), np.float32))): t[key][box] = np.where(on if v.ndim == 2 else on[..., None], v, t[key][box])

def eye_shade(s):
    """Soft shade on the eyeball from both lids. A shade baked from the mesh comes out speckled in so narrow a gap."""
    x, y = grid(s); x, y = np.abs(x - 0.26355) / 0.0172, np.abs(y - 0.9324) / 0.0172; return ((1 - 0.45 * pt.smooth(0.5, 1.6, y)) * (1 - 0.35 * pt.smooth(1.2, 2.6, x))).astype(np.float32)

def soften(p, places, amount=0.8):
    """Take broad photographed bumps out of the normal map and leave the pores: list of (x, y, half width, half height)."""
    t = p.t["head"]; s = p.size["head"]; m = np.maximum.reduce([blob(s, (a, b), c, d, 0.8) for a, b, c, d in places]) * amount; v = t["normal"] * 2 - 1; v[..., :2] -= pt.blur(v, s / 100)[..., :2] * m[..., None]; v[..., 2] = np.sqrt(np.clip(1 - v[..., 0] ** 2 - v[..., 1] ** 2, 0.05, 1)); t["normal"] = v * 0.5 + 0.5

CREASE = [(0.5368, 0.2735), (0.5528, 0.2678), (0.5695, 0.2668), (0.5795, 0.2684), (0.5914, 0.2736), (0.5982, 0.2829)]      # the fold above his left eye, from the nose outward
LASHES = [(0.5945, 0.2844), (0.5897, 0.2749), (0.5798, 0.2703), (0.5698, 0.2700), (0.5545, 0.2697), (0.5442, 0.2757), (0.5396, 0.2813)]       # the edge of the lid, and back

def lids(p, amount=0.92, own=0.6, tint=(0.96, 0.89, 0.87)):
    """The narrow strip between fold and lashes is stretched over the whole eye when it closes, and the photographs have shadow, lashes and make-up there. Paint it with the person's own skin, a little redder, and keep the edge dark, where the lashes are.
    Comes after everything else: a single pore on the strip would turn into a ring on the closed lid."""
    t = p.t["head"]; s = p.size["head"]; ref = p.head["ref"]; open_to_light = p.head["lids"] = np.zeros((s, s), np.float32)
    for turn in (lambda a: a, lambda a: 1 - a):
        up = lambda line, dy: [(turn(a), b + dy) for a, b in line]; strip = pt.region(s, up(CREASE, -0.0012) + up(LASHES, 0.0010), 0.0004) * amount; above = pt.region(s, up(CREASE, -0.0090) + up(CREASE[::-1], -0.0025), 0.0008); edge = pt.region(s, up(LASHES, 0.0014) + up(LASHES[::-1], 0.0040), 0.0004)
        t["color"] = pt.mix(t["color"], (pt.blur_in(t["color"], above, s / 90) * (1 - own) + ref * own) * np.array(tint, np.float32), strip); t["color"] = t["color"] * (1 - edge * (1 - np.minimum(1, 0.4 * pt.luma(ref) / np.maximum(pt.luma(t["color"]), 0.01))))[..., None]
        t["normal"] = pt.mix(t["normal"], np.array([0.5, 0.5, 1.0], np.float32), strip); t["rough"] = pt.mix(t["rough"], np.full((s, s), 0.55, np.float32), strip); np.maximum(open_to_light, pt.region(s, up(CREASE, -0.0012) + up(LASHES, 0.0045), 0.0010) * 0.95, out=open_to_light)

def scar(p, points, width=0.0030, depth=1.0, amount=0.6):
    """An old healed cut: a little paler and shinier than the skin round it, with a slight groove; thin at the ends."""
    t = p.t["head"]; s = p.size["head"]; a = pt.line(s, points, width, taper=0.8, wobble=0.3); core = pt.line(s, points, width * 0.5, taper=0.8, wobble=0.3); pale = np.clip(p.head["ref"] * np.array([1.13, 1.12, 1.12]), 0, 1).astype(np.float32); t["color"] = pt.mix(t["color"], pale * (0.96 + 0.06 * pt.noise(s, 7, 3, 2))[..., None], np.clip(a * 1.5, 0, 1) * amount); t["normal"] = pt.add_normal(t["normal"], pt.bump((-1.0 * core + 0.4 * a) * depth * s / 1024, 1.0)); t["rough"] = pt.mix(t["rough"], np.full((s, s), 0.42, np.float32), a * 0.6)

def calm(p, center, rx, ry, amount=0.6):
    """Pull a patch that photographed too red (ears, nostrils) back toward the skin's own hue."""
    t = p.t["head"]; s = p.size["head"]; m = blob(s, center, rx, ry, 0.5) * p.head["skin"] * amount; c = t["color"]; L = pt.luma(c)[..., None]; ref = p.head["ref"] / pt.luma(p.head["ref"]); t["color"] = pt.mix(c, np.clip(L * ref, 0, 1), m)

def flush(p, amount=0.25, rgb=(1.10, 0.82, 0.80), places=((0.5, 0.345, 0.05, 0.05), (0.385, 0.35, 0.07, 0.06), (0.615, 0.35, 0.07, 0.06))):
    """Blood under the skin at the nose and cheeks (or any spots given), a little blotchy."""
    t = p.t["head"]; s = p.size["head"]; m = np.maximum.reduce([blob(s, (a, b), c, d, 0.9) for a, b, c, d in places]) * p.head["skin"] * np.clip(0.8 + 0.5 * pt.noise(s, s / 50, 9, 3), 0, 1.3) * amount; t["color"] = np.clip(t["color"] * (1 + (np.array(rgb, np.float32) - 1) * m[..., None] * 1.6), 0, 1)

def arms(p, hair=(60, 44, 36), hairy=0.35, vein=1.0, seed=31):
    """Forearms and hands close up: veins, pores, fine hair, uneven colour, darker knuckle creases, clean nails."""
    t = p.t["body"]; s = p.size["body"]; z = s / 2048; cv = p.canvas(); q = cv.pos; k = p.where("skin", soft=0.8) * cv.on; P = p.m.bind_world()[0][0]; r = np.random.default_rng(seed); lump = np.zeros((s, s), np.float32); fuzz = np.zeros((s, s), np.float32); ang = np.zeros((s, s), np.float32)
    for side in "LR":
        A, H = P[mx.B[side + " Forearm"]], P[mx.B[side + " Hand"]]; own = (q[..., 0] * np.sign(A[0]) > 0.2) & cv.on; d = H - A; L = np.linalg.norm(d); d /= L; x = P[mx.B[side + " Finger1"]] - P[mx.B[side + " Finger4"]]; x = x - d * np.dot(x, d); x /= np.linalg.norm(x); b = np.cross(x, d); b = b if b[0] * np.sign(A[0]) > 0 else -b
        v = q - A; u = (v @ d) / L; rad = v - (v @ d)[..., None] * d; th = np.arctan2(rad @ x, rad @ b); R = np.linalg.norm(rad, axis=-1)                   # th 0: back of the arm, + toward the thumb
        for th0, u0, u1, w, a in ((0.55, 0.30, 1.25, 0.0030, 1.0), (-0.35, 0.45, 1.30, 0.0026, 0.8), (1.25, 0.10, 0.95, 0.0030, 0.9), (2.55, 0.15, 0.90, 0.0026, 0.7), (-2.75, 0.30, 0.95, 0.0022, 0.6), (0.10, 0.80, 1.35, 0.0022, 0.8)):
            ph = r.uniform(0, 6.28, 3); c = th0 + 0.20 * np.sin(u * 7 + ph[0]) + 0.10 * np.sin(u * 17 + ph[1]) + 0.05 * np.sin(u * 41 + ph[2]); dd = np.abs(np.angle(np.exp(1j * (th - c)))) * R; lump += (np.exp(-(dd / w) ** 2) * pt.smooth(u0 - 0.08, u0 + 0.08, u) * pt.smooth(u1 + 0.08, u1 - 0.08, u) * a * own).astype(np.float32)
        fuzz += (own * pt.smooth(0.15, 0.4, u) * pt.smooth(1.05, 0.9, u) * (0.35 + 0.65 * np.clip(np.cos(th), 0, 1))).astype(np.float32); ang = np.where(own, pt.bump_angle(cv, d + x * -0.5), ang)
    lump = np.clip(lump, 0, 1.2) * vein; n3 = pt.noise3(q, 0.03, 4, seed); pit = np.minimum(pt.grain(s, seed, 0.6, 1.5), 0) * 0.8 + pt.grain(s, seed + 1, 1.2, 3) * 0.4; h = lump * 1.5 * z + pit * 0.22; hairs, tone_ = pt.strokes(np.clip(fuzz * k, 0, 1), ang, 12 * z, 0.42, 30 * z * z, seed, 0.22)
    t["normal"] = pt.add_normal(t["normal"], pt.bump(h.astype(np.float32), 1.0), k); c = t["color"] * (1 + k * (0.028 * n3 + 0.008 * pit))[..., None]; c = pt.mix(c, c * np.array([0.90, 0.95, 1.02], np.float32), lump * 0.6 * k); t["color"] = np.clip(pt.mix(c, np.array(hair, np.float32) / 255 * tone_[..., None], hairs * hairy * k), 0, 1); t["rough"] = np.clip(t["rough"] + k * (-0.05 * pit + 0.05 * n3), 0.2, 1)

def clean(p, area, amount=0.95):
    """Wash dirt off the face inside `area` (picture 0..1): the colour comes from the clean skin around, blotches go, light and shade as fine as pores stay. Brows, eyes and lips are left alone."""
    t = p.t["head"]; s = p.size["head"]; c = t["color"]; k = p.head["skin"]; off = np.clip(pt.blur(brow_area(s), s / 160) * 2.5, 0, 1) + sum(blob(s, (x, 0.287), 0.045, 0.026, 0.4) for x in (0.428, 0.572)) + blob(s, LIPS, 0.07, 0.035, 0.4); m = area * (1 - np.clip(off, 0, 1)) * p.head["face"]
    on = np.maximum(m, k); L = pt.luma(pt.blur_in(c, on, s / 420)); ok = ((L > np.percentile(L[m > 0.6], 55)) * on).astype(np.float32); base = pt.blur_in(c, ok, s / 11); fine = pt.luma(c) / np.maximum(pt.luma(pt.blur_in(c, on, s / 1000)), 0.02)
    t["color"] = pt.mix(c, np.clip(np.clip(fine, 0.90, 1.08)[..., None] * base, 0, 1), m * amount); k[:] = np.maximum(k, m); p.head["hair"] = p.head["hair"] * (1 - m); t["skin"] = np.maximum(t["skin"], m)

def rehair(p, tones, zone, solid=None, seed=12, thin=0.86):
    """Recolour photographed hair (beard, brows, nape) inside `zone`: every texel is part skin, part hair. tones: hair colours from dark to light (0-255).
    solid: where the hair hides the skin completely; new strands are painted there."""
    t = p.t["head"]; s = p.size["head"]; z = s / 2048; c = t["color"]; L = pt.luma(c); mid = np.median(c[p.head["skin"] > 0.9], axis=0); light = pt.luma(mid) * thin; f = (zone > 0.8) & (p.head["hair"] > 0.7); dark = np.percentile(L[f], 25) if f.any() else light * 0.35; a = np.clip((light - L) / max(light - dark, 0.05), 0, 1); fine = np.clip(L / np.maximum(pt.blur(L, s / 200), 0.01), 0.4, 2.2); drift = 0.22 * pt.noise(s, s / 45, seed, 3)
    new = mid * (1 - a)[..., None] + pt.ramp(tones, 0.42 + 0.55 * (fine - 1) + drift) * a[..., None]
    if solid is not None: x, y = grid(s); cover, tone = pt.strokes(solid, np.pi / 2 + (0.5 - x) * 2.4, 34 * z, 0.95 * z, 9 * z * z, seed, 0.28, 0.0, 0.5); under = pt.ramp(tones, 0.15 + drift * 0.5) * 0.75; full = pt.mix(under, pt.ramp(tones, (tone - 0.5) + drift), cover); new = pt.mix(new, full, solid); a = np.maximum(a, solid); t["normal"] = pt.add_normal(t["normal"], pt.bump(cover * tone * 1.6, 1.0), solid)
    t["color"] = pt.mix(c, np.clip(new, 0, 1), zone); t["skin"] = t["skin"] * (1 - zone * a); t["rough"] = pt.mix(t["rough"], np.full((s, s), 0.62, np.float32), zone * a)

def dye_hair(p, tones, solid=0.0):
    """New hair colour for the head picture and the hair cards; light and shade between the strands stay. tones: from dark to light (0-255)."""
    s = p.size["head"]; h = np.clip(p.head["hair"] + p.head["other"], 0, 1); h = np.maximum(np.clip(pt.blur(h, s / 400) * 1.4 - 0.2, 0, 1), pt.smooth(0.42, 0.58, pt.blur(h, s / 32))) * (1 - np.clip(sum(blob(s, (x, 0.287), 0.050, 0.030, 0.3) for x in (0.428, 0.572)) + blob(s, LIPS, 0.07, 0.035, 0.3), 0, 1))
    for t, m in ((p.t["head"], h), (p.t.get("hair"), None)):
        if t is None: continue
        c = t["color"]; m = c[..., 3] if m is None else m; L = pt.luma(c[..., :3]); lo, hi = np.percentile(L[m > 0.6], [8, 96]); c[..., :3] = pt.mix(c[..., :3], pt.ramp(tones, (L - lo) / max(hi - lo, 0.05)), np.minimum(m * 2, 1) if c.shape[-1] == 4 else m)

def hat_line(p, y=0.205, amount=0.10):
    """The pale strip of forehead that a hat or cap has kept out of the sun."""
    t = p.t["head"]; s = p.size["head"]; k = pt.smooth(y + 0.012, y - 0.012, grid(s)[1] + 0.006 * pt.noise(s, s / 30, 5, 2)) * p.head["skin"] * (np.abs(grid(s)[0] - 0.5) < 0.2) * amount; t["color"] = np.clip(t["color"] * (1 + k[..., None] * np.array([0.8, 1.25, 1.5], np.float32)), 0, 1)

def freckles(p, amount=0.35, rgb=(150, 82, 52), seed=14, body=True):
    """A scatter of small soft spots over nose, cheeks, forehead and forearms."""
    for part, k in (("head", p.head["skin"]), ("body", p.t["body"]["skin"])) if body else (("head", p.head["skin"]),):
        t = p.t[part]; s = p.size[part]; z = s / 2048; where = np.clip(0.35 + pt.noise(s, 90 * z, seed, 3), 0.05, 1) * k; a = np.zeros((s, s), np.float32)
        for size, per in ((1.6, 260), (2.6, 900), (3.8, 3800)): b, _ = pt.strokes(where, 0.0, 1.6 * z, size * z, per * z * z, seed + int(size * 10), 3.0, 0.0, 0.0); a = np.maximum(a, pt.blur(b, 1.1 * z) * (0.6 + 0.1 * size))
        t["color"] = pt.mix(t["color"], np.array(rgb, np.float32) / 255 * (0.9 + 0.2 * pt.luma(t["color"]) / max(float(np.median(pt.luma(t["color"])[k > 0.8])), 0.05))[..., None], np.clip(a, 0, 1) * k * amount)

# Lines a life leaves, on the right half of the shared head texture (x < 0.5); each is mirrored. width as a fraction of the picture, depth 0..1.
CROW = [([(0.393, 0.287), (0.378, 0.281), (0.363, 0.270)], 0.0022, 0.8), ([(0.392, 0.291), (0.376, 0.292), (0.358, 0.290)], 0.0024, 1.0), ([(0.393, 0.296), (0.379, 0.303), (0.364, 0.313)], 0.0022, 0.7)]
BAGS = [([(0.455, 0.298), (0.435, 0.3125), (0.411, 0.307), (0.398, 0.297)], 0.0030, 0.7), ([(0.452, 0.308), (0.436, 0.3235), (0.415, 0.321)], 0.0036, 0.5)]
FOREHEAD = [([(0.40, 0.205), (0.45, 0.196), (0.50, 0.199)], 0.0030, 0.8), ([(0.395, 0.182), (0.45, 0.173), (0.50, 0.177)], 0.0030, 0.8), ([(0.41, 0.160), (0.45, 0.153), (0.50, 0.156)], 0.0028, 0.6)]
FROWN = [([(0.487, 0.228), (0.489, 0.243), (0.484, 0.258)], 0.0026, 0.9)]
FOLDS = [([(0.462, 0.352), (0.437, 0.376), (0.424, 0.404), (0.427, 0.425)], 0.0042, 1.0), ([(0.440, 0.415), (0.434, 0.436), (0.440, 0.455)], 0.0030, 0.5)]
NECK = [([(0.36, 0.560), (0.43, 0.575), (0.50, 0.580)], 0.0045, 0.8), ([(0.35, 0.605), (0.43, 0.620), (0.50, 0.624)], 0.0045, 0.7)]

def heal_wrist(p, at, r=0.022):
    """Paint skin over a watch that was only a picture on the wrist."""
    s = p.size["body"]; x, y = grid(s); p.scrub(((np.abs(x - at[0]) < r) & (np.abs(y - at[1]) < 0.075)).astype(np.float32))

def lines(p, sets, depth=1.0, shade=0.12):
    """Wrinkles: a soft groove with a slightly darker, redder floor and raised banks."""
    t = p.t["head"]; s = p.size["head"]; r = np.random.default_rng(8); h = np.zeros((s, s), np.float32); dark = np.zeros((s, s), np.float32)
    for pts, w, d in [x for q in sets for x in q]:
        for flip in (False, True): q = [((1 - a) if flip else a, b) for a, b in (np.array(pts) + r.normal(0, 0.0012, (len(pts), 2)))]; core, bank = pt.line(s, q, w, taper=0.7, wobble=0.35), pt.line(s, q, w * 2.6, taper=0.7); h += (bank * 0.5 - core * 1.25) * d; dark = np.maximum(dark, core * d)
    k = np.maximum(p.head["skin"], 0.2); t["normal"] = pt.add_normal(t["normal"], pt.bump(h * depth * 2.4 * s / 2048, 1.0), k); t["color"] = t["color"] * (1 - (dark * shade * depth * k)[..., None] * np.array([0.8, 1.15, 1.2], np.float32)); t["cavity"] = t.get("cavity", np.ones((s, s), np.float32)) * (1 - 0.25 * dark * depth)

def rest(p, amount=0.5):
    """Lighten the dark rings round the eyes, for somebody young or well slept."""
    t = p.t["head"]; s = p.size["head"]; k = p.head["skin"]; m = sum(blob(s, (x, 0.297), 0.055, 0.042, 0.7) for x in (0.428, 0.572)) * k; L = pt.luma(t["color"]); low = pt.blur_in(L, k, s / 70); goal = float(np.median(L[sum(blob(s, q, 0.035) for q in CHEEKS) > 0.5])); t["color"] = np.clip(t["color"] * (1 + (np.clip(goal / np.maximum(low, 0.02), 1.0, 1.8) - 1) * amount * m)[..., None], 0, 1)

def grey(p, amount=0.6, rgb=(188, 182, 174), seed=19):
    """Grey in dark hair: single strands that run with the photographed ones, thickest at the temples and the hairline."""
    for part in ("head", "hair"):
        if part not in p.t: continue
        t = p.t[part]; c = t["color"][..., :3]; s = c.shape[0]; z = s / 2048; L = pt.blur(pt.luma(c), 1.5 * z); gy, gx = np.gradient(L); jx, jy, jc = (pt.blur(v.astype(np.float32), 14 * z) for v in (gx * gx, gy * gy, gx * gy)); along = 0.5 * np.arctan2(2 * jc, jx - jy) + np.pi / 2; where = np.full((s, s), 0.45, np.float32); long = 110 * z; patchy = np.clip(0.5 + 0.9 * pt.noise(s, s / 22, seed, 3), 0.05, 1)
        if part == "head": front = np.maximum(blob(s, (0.345, 0.235), 0.10, 0.14, 0.9), blob(s, (0.655, 0.235), 0.10, 0.14, 0.9)); tail = p.head["tail"]; where = np.clip(p.head["hair"] * (0.35 + 0.8 * front) + tail * 0.12, 0, 1) * (1 - np.maximum(*(blob(s, e, 0.034, 0.062, 0.3) for e in EARS))); long = long * (1 + 2 * tail); patchy = np.maximum(patchy, 0.8 * tail)
        cover, tone = pt.strokes(where * patchy, along, long, 0.62 * max(z, 0.7), 26 * z * z, seed, 0.08); t["color"][..., :3] = pt.mix(c, np.clip(np.array(rgb, np.float32) / 255 * (0.55 + 0.5 * tone)[..., None], 0, 1), np.clip(cover * amount, 0, 1))

MOUSTACHE = [(0.500, 0.366), (0.468, 0.363), (0.446, 0.372), (0.432, 0.392), (0.438, 0.400), (0.455, 0.389), (0.480, 0.384), (0.500, 0.388)]

def moustache_zone(size, soft=0.004): return pt.region(size, MOUSTACHE + [(1 - x, y) for x, y in reversed(MOUSTACHE[1:-1])], soft)

def alive(p, amount=1.0, red=0.0, seed=61):
    """Blood and weather under the skin, so a face is never one flat colour: warm and pale patches, broad and small, redder lids, nose and ears, a cooler jaw. red: how rosy nose and cheeks are."""
    t = p.t["head"]; s = p.size["head"]; y = grid(s)[1]; k = p.head["skin"] * amount * (0.35 * pt.smooth(0.78, 0.60, y) + 0.65 * pt.smooth(0.56, 0.46, y)); warm = np.clip(0.6 * pt.noise(s, s / 24, seed, 3) + 0.5 * pt.noise(s, s / 110, seed + 1, 2), -1, 1)[..., None] * np.array([0.02, -0.055, -0.065], np.float32)
    blood = np.maximum.reduce([0.6 * blob(s, (0.5, 0.345), 0.055, 0.060, 0.9), *(0.8 * blob(s, (u, 0.292), 0.060, 0.042, 0.8) for u in (0.428, 0.572)), *(0.7 * blob(s, e, 0.040, 0.075, 0.6) for e in EARS)]); jaw = blob(s, (0.5, 0.470), 0.190, 0.090, 0.9) * (1 - blob(s, LIPS, 0.075, 0.035))
    zones = blood[..., None] * np.array([-0.01, -0.070, -0.075], np.float32) + jaw[..., None] * np.array([-0.045, -0.020, 0.0], np.float32); t["color"] = np.clip(t["color"] * (1 + k[..., None] * (warm + zones + 0.05 * pt.noise(s, s / 55, seed + 2, 3)[..., None])), 0, 1).astype(np.float32)
    if red: flush(p, red)

def tired(p, amount=0.5, rgb=(0.86, 0.76, 0.78)):
    """Skin under the eyes is thin: darker and a little violet, on somebody who works nights."""
    t = p.t["head"]; s = p.size["head"]; m = sum(blob(s, (0.5 + d * 0.074, 0.3075), 0.036, 0.0165, 0.8) for d in (-1, 1)) * p.head["skin"] * amount; t["color"] = t["color"] * (1 + (np.array(rgb, np.float32) - 1) * m[..., None])

def nape(p, top=0.400):
    """Wash the back of the neck below the hairline: the photographs have stray hairs and red patches there."""
    s = p.size["head"]; x, y = grid(s); u = np.minimum(x, 1 - x); ragged = 0.010 * pt.noise(s, s / 90, 71, 2); clean(p, (pt.smooth(0.205, 0.175, u) * pt.smooth(top - 0.014, top + 0.022, y + ragged + 0.05 * pt.smooth(0.10, 0.18, u)) * pt.smooth(0.60, 0.56, y)).astype(np.float32), 0.95)

def only(p, area, paint):
    """Run a painting step on the head and keep what it did only inside `area` (0..1 over the picture)."""
    t = p.t["head"]; old = {k: t[k].copy() for k in ("color", "normal", "rough", "skin")}; masks = {k: p.head[k].copy() for k in ("hair", "skin")}; paint()
    for d, before in ((t, old), (p.head, masks)):
        for k, v in before.items(): d[k] = (v + (d[k] - v) * (area[..., None] if v.ndim == 3 else area)).astype(np.float32)
