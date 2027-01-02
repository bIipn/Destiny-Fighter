"""One member of the cast while being built: a mesh at original avatar size, and pictures for each part (body, head, hair, extras)."""
import os
import numpy as np
from scipy import ndimage

import mesh as mx
import faces
import paint as pt
import skin

OUT = os.environ.get("CHAR_OUT", os.path.join(mx.HERE, "../../assets/characters")); MATERIALS = {}
LEG, FOOT = ["L Thigh", "L Calf", "R Thigh", "R Calf"], ["L Foot", "L Toe0", "R Foot", "R Toe0"]
HAND = [b for b in mx.BONES if "Finger" in b or b.endswith(" Hand")]; ARM = HAND + ["L UpperArm", "L Forearm", "R UpperArm", "R Forearm"]
KINDS = ["skin", "sleeves", "torso", "legs", "shoes"]


def sway(m, name, low, high, size=0.010, behind=128.0):
    """Three shapes for a belly that swings: BellyX, BellyY and BellyZ push belly and soft sides `size` metres to his left, up and ahead, fading to nothing at the waistband (low), the ribs (high, both in
    metres on the finished man) and the back. The game mixes them with weights from -1 to 1; nothing else about them is special."""
    q = m.verts["pos"].astype(float); w = mx.weights(m); trunk = w[:, [mx.B[b] for b in ("Pelvis", "Spine", "Spine1", "Spine2")]].sum(1); mid = m.bind_world()[0][0][mx.B["Spine1"]]; on = np.zeros(len(q)); on[np.unique(mx.tris(m, "_body").astype(int))] = 1; turn = np.degrees(np.arctan2(np.abs(q[:, 0]), q[:, 2] - mid[2] + 0.02)); tall = high - low
    k = on * mx.smooth(0.75, 0.98, trunk) * mx.smooth(low, low + 0.24 * tall, q[:, 1]) * mx.smooth(high, low + 0.48 * tall, q[:, 1]) * mx.smooth(behind, 62.0, turn); k /= max(k.max(), 1e-6)
    for axis, x in zip("XYZ", np.eye(3)): m.morphs["Belly" + axis] = mx.sparse(k[:, None] * x * size)
    print(f"  belly of {name}: {int((k > 0.004).sum())} points swing, between {low:.2f} and {high:.2f} m")

class Person:
    def __init__(self, name, body, head=None, faces=False, size=1024, head_size=None, hair=True):
        """body, head: avatar names. The head keeps its hair cards unless hair is False; hard hats and tools stay behind."""
        self.name, self.size = name, {"body": size, "head": head_size or size, "hair": size // 2}; n = name; head = head or body; self.t = {}; self.extra = {}; self.lit = []; self._canvas = {}
        self.tag = name + "_f" * (name.startswith("crowd") and body.startswith("Female"))     # start of the material names: women in the crowd are crowdNN_f, so the game gives them women's moves
        src = mx.load_avatar(body, faces); rest = {"_head": n + "_head", **({"_opacity": n + "_hair"} if hair else {})}
        if head == body: self.m = mx.keep(src, {"_body": n + "_body", **rest})
        else: self.m = mx.keep(src, {"_body": n + "_body"}); h = mx.keep(mx.load_avatar(head, faces), rest); mx.fit_neck(h, self.m); mx.join(self.m, h)
        self.m = mx.single_cards(self.m); self.t["body"] = pt.avatar_textures(body, "body", size); self.t["head"] = pt.avatar_textures(head, "head", self.size["head"])
        self.own_hair = bool(mx.part(self.m, "_hair")[1])
        if self.own_hair: self.t["hair"] = pt.avatar_textures(head, "opacity", self.size["hair"])
        self.sort_islands()
        for k in ("body", "head"): s = self.size[k]; self.t[k]["rough"] = np.full((s, s), 0.85, np.float32); self.t[k]["skin"] = np.zeros((s, s), np.float32)

    # -------------------------------------------------------- what is where on the body texture
    def sort_islands(self):
        """Call every texture island of the body skin, sleeve, torso, legs or shoes, from the bones it follows and its colour (a beige waistcoat or boot is not skin)."""
        m = self.m; T = mx.tris(m, "_body").astype(int); lab = mx.islands(m, "_body"); w = mx.weights(m); col = self.t["body"]["color"]; s = col.shape[0]; self.kind = np.zeros(len(T), int); info = []
        for i in range(lab.max() + 1):
            f = lab == i; ids = T[f].ravel(); share = lambda names: w[ids][:, [mx.B[b] for b in names]].sum() / len(ids); q = np.clip((m.verts["uv"][T[f]].mean(1) * s).astype(int), 0, s - 1); info.append((f, share(ARM), share(HAND), share(LEG + FOOT), m.verts["pos"][ids][:, 1].max(), np.median(col[q[:, 1], q[:, 0]], axis=0)))
        skinlike = lambda c: c[0] > c[1] * 1.12 > c[2] * 1.15 and c[0] - c[2] > 0.07; bare = [c for f, arm, hand, leg, top, c in info if hand > 0.2 and skinlike(c)]; ref = bare[0] if bare else None
        for f, arm, hand, leg, top, c in info: near = ref is not None and np.abs(c - ref).max() < 0.13 and skinlike(c) and (arm > 0.3 or leg > 0.5 and top > 0.3); self.kind[f] = 0 if near else 4 if leg > 0.5 and top < 0.3 else 3 if leg > 0.5 else 1 if arm > 0.5 else 2
        self.changed()

    def changed(self): self._canvas = {}; self._label = None

    def canvas(self, k="body", size=None):
        s = size or self.size[k]
        if (k, s) not in self._canvas: self._canvas[k, s] = pt.Canvas(self.m, "_" + k, s)
        return self._canvas[k, s]

    def where(self, *kinds, soft=0.0):
        """Mask of the body texture for 'legs', 'torso' and so on. Unused texels go with their nearest neighbour."""
        if self._label is None: cv = self.canvas(); l = np.where(cv.on, self.kind[np.maximum(cv.face, 0)], 0); i = ndimage.distance_transform_edt(~cv.on, return_distances=False, return_indices=True); self._label = l[tuple(i)]
        a = np.isin(self._label, [KINDS.index(k) for k in kinds]).astype(np.float32); return pt.blur(a, soft) if soft else a

    def at(self, k, points, radius):
        """Mask around places on the body, in metres at original avatar size."""
        return self.canvas(k).edge(points, radius)

    def spot(self, k, uv):
        """Where points of the texture (fractions) lie on the person: places and surface directions."""
        cv = self.canvas(k, 1024); q = np.clip((np.asarray(uv) * 1024).astype(int), 0, 1023); return cv.pos[q[:, 1], q[:, 0]].astype(float), cv.nrm[q[:, 1], q[:, 0]].astype(float)

    # -------------------------------------------------------- clothes
    def wear(self, donor, kinds):
        """Take over another avatar's shoes, trousers and so on: mesh and picture both. All bodies share one texture template."""
        d = Person.__new__(Person); d.name, d.size = self.name, dict(self.size); d.m = mx.keep(mx.load_avatar(donor, bool(self.m.morphs)), {"_body": self.name + "_body"}); d.t = {"body": pt.avatar_textures(donor, "body", self.size["body"])}; d._canvas = {}; d.sort_islands()
        idx = [KINDS.index(k) for k in kinds]; take = np.isin(d.kind, idx); cv = d.canvas(); here = cv.on & take[np.maximum(cv.face, 0)]; mine = ~np.isin(self.kind, idx); old = self.canvas(); busy = old.on & mine[np.maximum(old.face, 0)]
        near = ndimage.distance_transform_edt(~here) < ndimage.distance_transform_edt(~busy)
        for k in ("color", "normal", "gloss"):
            if k in self.t["body"] and k in d.t["body"]: self.t["body"][k] = np.where(near[..., None], d.t["body"][k], self.t["body"][k])
        body = mx.tris(self.m, "_body"); parts = {s[0]: mx.tris(self.m, s[0]) for s in self.m.subs}; parts[self.name + "_body"] = body[mine]; self.m = mx.with_tris(self.m, parts); mx.join(self.m, mx.with_tris(d.m, {self.name + "_body": mx.tris(d.m, "_body")[take]})); self.sort_islands(); return near

    def dye(self, mask, rgb, keep=0.35, contrast=1.0, blocks=1):
        """New colour for cloth (display values 0-255), folds and wear stay. blocks: how many differently coloured panels the cloth had, to be made one."""
        t = self.t["body"]; t["color"] = pt.recolor(t["color"], self.where(mask) if isinstance(mask, str) else mask, np.array(rgb) / 255, keep, contrast, self.canvas().on, blocks)

    def drop(self, *boxes, k="body"):
        """Take off small things (watches, beads, radios): every separate piece whose texture lies inside one of these boxes."""
        m = self.m; T = mx.tris(m, "_" + k).astype(int); lab = mx.islands(m, "_" + k); uv = m.verts["uv"][T]; gone = np.zeros(len(T), bool)
        for i in range(lab.max() + 1): f = lab == i; a, b = uv[f].reshape(-1, 2).min(0), uv[f].reshape(-1, 2).max(0); gone |= f & any(a[0] >= x0 and a[1] >= y0 and b[0] <= x1 and b[1] <= y1 for x0, y0, x1, y1 in boxes)
        parts = {s[0]: mx.tris(m, s[0]) for s in m.subs}; parts[f"{self.name}_{k}"] = T[~gone]; self.m = mx.with_tris(m, parts); self.sort_islands()

    def front(self, x, y, k="body"):
        """The front of the body at a place seen from ahead (metres): position and surface direction."""
        cv = self.canvas(k, 1024); q, n = cv.pos[cv.on], cv.nrm[cv.on]; d = np.hypot(q[:, 0] - x, q[:, 1] - y) + (q[:, 2] < 0) * 9; f = d < d.min() + 0.004; i = np.nonzero(f)[0][np.argmax(q[f][:, 2])]; return q[i].astype(float), n[i].astype(float)

    def settle(self, **amounts):
        """Make part of an expression the resting face, for people whose look is kind, tired or stern. Names are the ends of shape names, for example MouthSmile=0.2 (both sides)."""
        m = self.m; q = np.zeros((len(m.verts), 3))
        for key, a in amounts.items():
            for n, d in m.morphs.items():
                if n.endswith((key, key + "Left", key + "Right")): q[d["vertex"]] += d["dpos"] * a; d["dpos"] *= 1 - a
        mx.move(m, m.verts["pos"].astype(float) + q); self.changed()

    def scrub(self, box, k="body", threshold=None):
        """Remove a print inside a box (left, top, right, bottom as fractions of the texture) or under a mask."""
        t = self.t[k]; s = self.size[k]; m = np.zeros((s, s), bool)
        if isinstance(box, np.ndarray): m = box > 0.3
        else: x0, y0, x1, y1 = (int(v * s) for v in box); m[y0:y1, x0:x1] = True
        if threshold is not None: c = t["color"]; far = np.abs(pt.luma(c) - pt.blur(pt.luma(c), s / 20)) + np.ptp(c, axis=-1); m &= pt.blur((far > threshold).astype(np.float32), 2) > 0.1
        t["color"] = pt.heal(t["color"], m)
        if "normal" in t: t["normal"] = pt.mix(t["normal"], pt.blur(t["normal"], s / 256), pt.blur(m.astype(np.float32), 2))

    def flatten(self, box, k="body", amount=0.9):
        """Smooth away the photographed bumps inside a box (embossed letters, the groove of a necklace)."""
        t = self.t[k]; s = self.size[k]; x0, y0, x1, y1 = (int(v * s) for v in box); m = np.zeros((s, s), np.float32); m[y0:y1, x0:x1] = amount; t["normal"] = pt.mix(t["normal"], np.array([0.5, 0.5, 1.0], np.float32), pt.blur(m, s / 400))

    def refine(self, select):
        """Split triangles in four for a rounder outline. select: function giving one flag per triangle."""
        mx.subdivide(self.m, select(self)); self.sort_islands()

    # -------------------------------------------------------- finishing
    def add(self, extra, part, tex=None, **material):
        """Hats, beards, glasses: a small mesh at original size with its own material `<name>_<part>`, or merged into an existing one."""
        extra.subs = [[f"{self.name}_{part}", s[1], s[2]] for s in extra.subs]; mx.join(self.m, extra); self.changed()
        if tex is not None: self.t[part] = tex
        if material or part not in ("body", "head", "hair"): self.extra[part] = material

    def keep_light(self, box, least=200):
        """Points of the head inside this box of its picture (left, top, right, bottom) get no baked shade darker than `least`. For the last row of skin under a hat: its darkness would smear down over a whole row of triangles."""
        ids = np.unique(mx.tris(self.m, "_head").astype(int)); u, v = self.m.verts["uv"][ids].T; self.lit.append((ids[(u > box[0]) & (v > box[1]) & (u < box[2]) & (v < box[3])], least))

    def finish(self, shape=None, scale=1.0, frozen=None, quality=(88, 92, 85, 1)):
        """Stretch to size, bake shade, write the mesh, the pictures and the material lines. quality: colour, normals, surface picture, and how much smaller the surface picture is."""
        m = self.m; os.makedirs(OUT, exist_ok=True)
        if m.morphs: faces.close_lips(m); faces.bring_teeth(m); faces.close_eyes(m); skin.lids(self)
        mx.apply_shape(m, shape, scale, frozen); mx.dfio.fix_tangents(m); mx.shade_verts(m)
        if getattr(self, "sway", None): sway(m, self.name, *self.sway)
        if self.own_hair: c = self.t["hair"]["color"]; ids = np.unique(mx.tris(m, "_hair").astype(int)); m.verts["color"][ids, 0] = m.verts["color"][ids, 0] * (1 - 0.32 * skin.thick(c[c[..., 3] > 0.5]))     # as painted hair does: skin.hair_shade
        for ids, least in self.lit: m.verts["color"][ids, 0] = np.maximum(m.verts["color"][ids, 0], least)
        faces.light_mouth(m, self.inside_mouth()); faces.turn_normals(m); faces.light_lids(m); self.masks(); m.subs = [[x[0].replace(self.name, self.tag, 1), *x[1:]] for x in m.subs]; path = os.path.join(OUT, self.name + ".dfm"); m.save(path + ".part"); os.replace(path + ".part", path)
        for k in ("body", "head"): self.pictures(k, quality)
        if "hair" in self.t: self.cutout("hair", self.t["hair"])
        for k, mat in self.extra.items():
            if k in self.t: self.cutout(k, self.t[k], **mat) if self.t[k]["color"].shape[-1] == 4 else self.pictures(k, quality, **mat)
        tri = {s[0].split("_", 1)[1]: s[2] // 3 for s in m.subs}; print(f"{self.name}: {len(m.verts)} points, {len(m.indices) // 3} triangles {tri}, {len(m.morphs)} face shapes, {m.verts['pos'][:, 1].max():.3f} m tall"); return self

    def inside_mouth(self):
        ids = np.unique(mx.tris(self.m, "_head").astype(int)); s = self.size["head"]; q = np.clip((self.m.verts["uv"][ids] * s).astype(int), 0, s - 1); return ids[self.head["mouth"][q[:, 1], q[:, 0]] > 0.5]

    def masks(self):
        """Green marks hands, blue marks the head, as dfpack does; alpha (softness) is left as it was painted."""
        w = mx.weights(self.m); c = self.m.verts["color"]; c[:, 1] = w[:, [mx.B[b] for b in HAND]].sum(1) * 255; c[:, 2] = w[:, [mx.B["Head"]] + list(range(53, 81))].sum(1) * 255

    def pictures(self, k, quality, **mat):
        """Colour, normal and occlusion-roughness-skin pictures of one part."""
        t = self.t[k]; n = f"{self.name}_{k}"; s = t["color"].shape[0]; cv = pt.Canvas(self.m, "_" + k, s); small = pt.Canvas(self.m, "_" + k, s // 4); o = np.ones((s // 4,) * 2, np.float32); o[small.on] = mx.occlusion(self.m, small.pos[small.on].astype(float), small.nrm[small.on].astype(float), 0.07, 40, skip=("_hair", "_beard"))
        o = pt.cv2.resize(np.squeeze(pt.spread(o, small.on)), (s, s), interpolation=pt.cv2.INTER_CUBIC); ao = np.clip(0.35 + 0.65 * o, 0, 1) * t.get("cavity", 1.0) * (skin.hair_shade(self) if k == "head" else 1); ao = np.where(self.head["eyes"] > 0, skin.eye_shade(s), np.maximum(ao, np.maximum(0.92 * self.head["mouth"], self.head.get("lids", 0)))) if k == "head" else ao; rough = t.get("rough", np.full((s, s), 0.85)); bare = t.get("skin", np.zeros((s, s)))
        swallow = 1 - getattr(self, "black", 0.0) * (1 - bare) * pt.smooth(34 / 255, 26 / 255, pt.luma(t["color"][..., :3]))      # black cloth shines a little under any sky, and a little is enough to make it look grey: p.black takes that much of it away
        pt.save_jpg(f"{OUT}/{n}.jpg", cv.fill(t["color"][..., :3]), quality[0]); pt.save_jpg(f"{OUT}/{n}_orm.jpg", cv.fill(np.stack([ao * swallow, rough, bare], -1)), quality[2], quality[3]); line = f"albedo=characters/{n}.jpg "
        if "normal" in t: pt.save_jpg(f"{OUT}/{n}_n.jpg", cv.fill(t["normal"]), min(quality[1], 90) if k == "head" else quality[1]); line += f"normal=characters/{n}_n.jpg "     # a head has the finest texels, so it can be packed a little harder
        MATERIALS[f"{self.tag}_{k}"] = line + f"orm=characters/{n}_orm.jpg metal=0 flags=char" + (",twoside" if mat.get("twoside") else "")

    def cutout(self, k, t, rough=0.85, **mat):
        """Hair, lashes and beards: colour with transparency, and an optional normal map. Hair in the headlights shines a little, not like metal, hence so rough."""
        n = f"{self.name}_{k}"; pt.save_png(f"{OUT}/{n}.png", t["color"]); line = f"albedo=characters/{n}.png "
        if "normal" in t: pt.save_jpg(f"{OUT}/{n}_n.jpg", t["normal"], 90); line += f"normal=characters/{n}_n.jpg "
        MATERIALS[f"{self.tag}_{k}"] = line + f"rough={rough} metal=0 flags=char,alpha,twoside"


def write_materials(path, names):
    """Rewrite the lines of the people just built, keep everybody else's."""
    lines = {}
    if os.path.exists(path):
        for l in open(path):
            if l.strip() and not l.startswith("#"): lines[l.split()[0]] = l.rstrip("\n").split(" ", 1)[1]
    lines = {k: v for k, v in lines.items() if k.split("_")[0] not in names}; lines.update(MATERIALS); os.makedirs(os.path.dirname(path), exist_ok=True)
    order = ["boone", "truck", "lonnie", "strother", "wyatt", "ofelia"]; key = lambda k: (order.index(k.split("_")[0]) if k.split("_")[0] in order else 99, k)
    with open(path + ".part", "w") as f:
        f.write("# People. Written by tools/characters/people.py. ORM: red occlusion, green roughness, blue bare skin.\n")
        for k in sorted(lines, key=key): f.write(f"{k} {lines[k]}\n")
    os.replace(path + ".part", path)
