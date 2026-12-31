"""Build the four friends of Versus mode: Everett, Nathan, Jonathan and Billy.   python fighters.py [names]   (default: all)

One bare-chested avatar gives the mesh, the picture layout and the photographed skin; the MakeHuman anatomy gives each man his own build; faces are mixed from
several avatars, so nobody is anyone in particular. Skeletons are ours and frozen in the game: same bones, same directions, own lengths.
"""
import fcntl
import os
import sys

import numpy as np
from scipy.spatial import cKDTree

import anatomy
import boots
import faceblend
import gloves
import mesh as mx
import paint as pt
import person
import shorts
import skin
import supple
import torso
import whiskers
from people import belly, build, crop
from person import Person

BODY = "Sports_Male_01"; NECK, TOP = 1.518, 1.804                 # the avatar's neck joint and height
BLACK, DARK, BROWN = [(18, 14, 14), (33, 26, 24), (54, 44, 40)], [(22, 17, 16), (39, 31, 28), (61, 49, 43)], [(46, 29, 19), (82, 54, 35), (124, 87, 57)]                 # hair, from its shadows to its lights
SOOT = [(20, 15, 13), (43, 33, 28), (84, 67, 56)]                                                                     # black whiskers: skin shines through
INK = [(13, 11, 11), (25, 20, 19), (42, 34, 31)]                                                                      # straight, smooth black hair: it shines, so it has to be darker itself


DRAFT = os.environ.get("DRAFT", "")                              # DRAFT=face or DRAFT=body builds one half quickly, without face shapes, to work on it


def rounder(p):
    """Which triangles are split in four: all the skin, but not fingers and the inside of the mouth, where nobody would see it."""
    finger = mx.weights(p.m)[:, 23:53].sum(1); flags = {"body": finger[mx.tris(p.m, "_body").astype(int)].mean(1) < 0.5, "head": skin.head_parts(p) != 2}
    return np.concatenate([flags.get(x[0].split("_")[-1], np.zeros(x[2] // 3, bool)) for x in p.m.subs])

def lighter(m, part="_beard", least=0.0020):
    """Forget moves of the face that are too small to see in hair: they are most of the file."""
    hairs = np.zeros(len(m.verts), bool); hairs[mx.tris(m, part).ravel().astype(int)] = True
    for k, d in m.morphs.items(): m.morphs[k] = d[~hairs[d["vertex"]] | (np.linalg.norm(d["dpos"], axis=1) > least)]

class Fighter(Person):
    """A bare-chested man: every piece of the body picture is skin."""
    def __init__(self, name, face, skull=None, tone=(200, 150, 120), form={}, swell=()):
        super().__init__(name, BODY, faces=not DRAFT, size=256 if DRAFT == "face" else 2048, head_size=2048, hair=False); faceblend.give_face(self.m, face, skull); self.t["head"].update(faceblend.face_pictures(BODY, face[0][0], 2048, skull)); self.changed()
        self.refine(rounder); torso.remember(self); DRAFT == "face" or torso.unprint(self); anatomy.wrap(self.m, name, form); mx.swell(self.m, swell, "_body"); DRAFT == "face" or supple.bend(self.m); self.changed(); skin.basic(self, tone); torso.seam(self)

    def sort_islands(self): self.kind = np.zeros(len(mx.tris(self.m, "_body")), int); self.changed()

    def size_to(self, height, head=1.0, **longer):
        """Finish at this height in metres (bare feet). The head keeps its natural size times `head`; longer: extra length of bones (X_ for both sides)."""
        s = (height + 0.012 - (TOP - NECK) * head) / NECK; S = build(); S[mx.B["Head"]] *= head / s; S[53:] = S[mx.B["Head"]]; S[mx.B["Neck"], 0] *= head / s
        for k, v in longer.items():
            for n in ([k.replace("_", " ")] if k[0] != "X" else ["L" + k[1:].replace("_", " "), "R" + k[1:].replace("_", " ")]): S[mx.B[n], 0] *= v
        if any(x[0].endswith("_beard") for x in self.m.subs): lighter(self.m)
        if any(x[0].endswith("_shorts") for x in self.m.subs): self.lit.append(shorts.light(self.m))
        stitch(self); ids = self.finish(S, s, quality=(86, 88, 84, 2))
        for k in person.MATERIALS: person.MATERIALS[k] = person.MATERIALS[k].replace("rough=0.6 ", "rough=0.85 ")                 # hair in the headlights shines a little, not like metal
        return ids


def alive(p, amount=1.0, red=0.30, seed=61):
    """Skin with blood under it instead of one flat colour: cheeks and nose redder, and all of it a little uneven in colour and in light."""
    t = p.t["head"]; s = p.size["head"]; k = (p.head["skin"] * amount * (0.35 * pt.smooth(0.78, 0.60, skin.grid(s)[1]) + 0.65 * pt.smooth(0.56, 0.46, skin.grid(s)[1])))[..., None]; warm = np.clip(0.6 * pt.noise(s, s / 24, seed, 3) + 0.5 * pt.noise(s, s / 110, seed + 1, 2), -1, 1)[..., None] * np.array([0.02, -0.055, -0.065], np.float32)
    t["color"] = np.clip(t["color"] * (1 + k * (warm + 0.05 * pt.noise(s, s / 55, seed + 2, 3)[..., None])), 0, 1).astype(np.float32); skin.flush(p, red)

def stitch(p, near=0.0015):
    """Where head and body meet, both get the same places, directions and bones, so that no crack opens there; and the body takes the colour of the neck once more after everything that was painted."""
    m = p.m; q = m.verts["pos"].astype(float); w = mx.weld(q); t = w[mx.tris(m, "_head").astype(int)]; e, n = np.unique(np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), 1), axis=0, return_counts=True)
    a, b = (np.unique(mx.tris(m, k).astype(int)) for k in ("_head", "_body")); a = a[np.isin(w[a], e[n == 1])]; d, i = cKDTree(q[a]).query(q[b]); far = d[d < near].max(); b, i = b[d < near], a[i[d < near]]      # b: corners of the body on the edge of the head, i: the head's own there
    n = m.verts["normal"][b] + m.verts["normal"][i]; n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9); print(f"  neck: {len(b)} corners joined, up to {far * 1000:.2f} mm apart")
    for name, v in (("pos", m.verts["pos"][i]), ("normal", n), ("joints", m.verts["joints"][i]), ("weights", m.verts["weights"][i])): m.verts[name][b] = v; m.verts[name][i] = v
    m.verts["color"][b, 3] = m.verts["color"][i, 3]                 # a soft chest that shakes must not shake away from the neck
    p.changed(); torso.seam(p, 0.07, m.verts["pos"][b].astype(float))

def shave(p):
    """No stubble on cheeks, jaw and throat."""
    s = p.size["head"]; skin.clean(p, np.clip(skin.beard_zone(s, 0.022) * 1.3, 0, 1))


# ---------------------------------------------------------------- Everett: a buff wrestler of 5 foot 8, white, brown full beard. Calm, friendly, stubborn.
def everett_face(p):
    if p.m.morphs: p.settle(MouthSmile=0.26, EyeSquint=0.28, CheekSquint=0.16)
    skin.scalp(p, BROWN[0]); whiskers.tidy(p); alive(p, 1.0, 0.42); whiskers.thatch(p, BROWN, whiskers.EVERETT); whiskers.faded(p, 0.30); skin.pores(p, 0.55, 0.6); skin.lines(p, [skin.FOREHEAD], 0.22); skin.lines(p, [skin.CROW, skin.FOLDS], 0.40); skin.brows(p, BROWN[0], 0.8); skin.eyes(p, ((52, 74, 84), (108, 134, 142))); whiskers.beard(p, BROWN); whiskers.cut(p, whiskers.calm(BROWN), top=0.028, sides=0.012, spacing=0.0046, messy=0.7)

def everett_body(p):
    torso.flesh(p, blotch=1.45); torso.carve(p, 0.85); torso.sun(p); torso.arms(p, BROWN[1], 0.3, 1.2); torso.nipples(p); torso.veins(p, torso.UPPER_ARM, 0.6); torso.veins(p, torso.BELLY, 0.2); torso.fuzz(p, BROWN[1]); torso.moles(p, 18, 1)
    shorts.make(p, "grappler", (172, 76, 24), (238, 224, 198), (38, 32, 30)); boots.make(p, (40, 36, 34), (172, 76, 24), top=0.200); gloves.make(p, (30, 28, 28), (172, 76, 24))

# ---------------------------------------------------------------- Nathan: 5 foot 11, long thin limbs, a round belly, goatee and moustache, warm brown skin. Easy-going.
def nathan_face(p):
    if p.m.morphs: p.settle(MouthSmile=0.24, EyeSquint=0.50, CheekSquint=0.25, BrowOuterUpLeft=0.30)
    shave(p); skin.scalp(p, DARK[0]); whiskers.tidy(p); whiskers.sideburns(p); alive(p, 1.0, 0.20); whiskers.thatch(p, DARK, whiskers.NATHAN, thinner=0.42, seed=23); skin.pores(p, 0.55, 0.6); skin.stubble(p, DARK[1], 0.30); skin.lines(p, [skin.CROW, skin.FOLDS], 0.42); skin.brows(p, DARK[0], 0.85); skin.eyes(p, ((58, 33, 17), (112, 68, 32))); whiskers.goatee(p, SOOT); crop(p, DARK, top=0.042, sides=0.024, spacing=0.0052, messy=0.6, up=0.40, lie=17, wavy=0.05)

def nathan_body(p):
    torso.slack(p, (0, 1.12, 0.12), (0.15, 0.13, 0.10)); torso.flesh(p, blotch=0.9); torso.carve(p, 0.35); torso.sun(p, 0.5); torso.arms(p, BLACK[1], 0.3, 0.6); torso.nipples(p, 0.0130, (0.80, 0.66, 0.62)); torso.fuzz(p, BLACK[1], chest=0.25, line=0.9, legs=0.5); torso.moles(p, 10, 2)
    shorts.make(p, "surfer", (26, 74, 48), (222, 200, 132), (22, 44, 34)); boots.make(p, (36, 40, 38), (26, 74, 48), top=0.165, sock=(226, 222, 210)); gloves.make(p, (32, 34, 33), (26, 74, 48)); belly(p, (0, 1.09, 0.22), (0.14, 0.12, 0.13))

# ---------------------------------------------------------------- Jonathan: a boxer of 5 foot 8, compact, light brown skin, black hair, a proud moustache. Serious, patient.
def jonathan_face(p):
    if p.m.morphs: p.settle(BrowDown=0.22, EyeSquint=0.20)
    shave(p); skin.scalp(p, BLACK[0]); whiskers.tidy(p); whiskers.sideburns(p); alive(p, 0.9, 0.18); whiskers.thatch(p, BLACK, whiskers.JONATHAN, thinner=0.42, seed=41); whiskers.faded(p, 0.72); skin.pores(p, 0.55, 0.6); skin.stubble(p, BLACK[2], 0.22); skin.lines(p, [skin.FOREHEAD, skin.FROWN, skin.FOLDS], 0.24); skin.brows(p, BLACK[0], 0.9); skin.eyes(p, ((50, 30, 16), (100, 62, 30))); whiskers.moustache(p, SOOT); whiskers.cut(p, BLACK, top=0.024, sides=0.010)

def jonathan_body(p):
    torso.flesh(p, blotch=1.2); torso.carve(p, 0.6); torso.sun(p, 0.35); torso.arms(p, BLACK[1], 0.25, 0.9); torso.nipples(p, 0.0125, (0.80, 0.66, 0.62)); torso.veins(p, torso.UPPER_ARM[:1], 0.35); torso.fuzz(p, BLACK[1], chest=0.35, line=0.6, legs=0.5); torso.moles(p, 9, 3)
    shorts.make(p, "boxer", (106, 21, 25), (236, 222, 192), (236, 222, 192)); boots.make(p, (98, 21, 25), (232, 218, 190), top=0.275); gloves.make(p, (98, 21, 25), (232, 218, 190))

# ---------------------------------------------------------------- Billy: 5 foot 2, small, quick, wiry, brown skin, straight black hair, clean-shaven, the beginning of a grin.
def billy_face(p):
    if p.m.morphs: p.settle(MouthSmile=0.90, CheekSquint=0.50, EyeWide=0.12, BrowInnerUp=0.40, BrowOuterUp=0.10, PP=0.35)
    shave(p); skin.scalp(p, BLACK[0]); whiskers.tidy(p); alive(p, 0.7, 0.14); whiskers.thatch(p, INK, whiskers.BILLY, seed=57); whiskers.faded(p, 0.35, 1.715, 1.660); skin.pores(p, 0.4, 0.5); skin.brows(p, BLACK[0], 0.85); skin.eyes(p, ((40, 24, 14), (84, 50, 26))); whiskers.mop(p, INK)

def billy_body(p):
    torso.flesh(p, blotch=1.0); torso.carve(p, 0.6); torso.sun(p, 0.2); torso.arms(p, BLACK[1], 0.10, 0.9); torso.nipples(p, 0.0115, (0.78, 0.65, 0.61)); torso.veins(p, torso.UPPER_ARM[:1], 0.4); torso.moles(p, 8, 4)
    shorts.make(p, "boxer", (22, 64, 162), (236, 236, 232), (236, 236, 232)); boots.make(p, (236, 234, 228), (22, 64, 162), top=0.255); gloves.make(p, (22, 54, 138), (236, 236, 232))


ARMS = lambda upper, shoulder, lower: {"arms/x-upperarm-muscle-incr": upper, "arms/x-upperarm-shoulder-muscle-incr": shoulder, "arms/x-lowerarm-muscle-incr": lower}
ALL = {                                                           # whose features, whose skull (for heads that wore a cap), skin tone, build, height in metres, size of the head, longer or shorter bones
    "everett": dict(face=[("Male_Adult_08", 1.0)], tone=(191, 135, 106), height=1.727, longer=dict(X_Clavicle=1.08),
                    form=dict(muscle=1.0, weight=0.62, ideal=1.0, details={**ARMS(0.9, 0.7, 0.7), "torso/torso-muscle-pectoral-incr": 0.7, "torso/torso-muscle-dorsi-incr": 0.7, "torso/torso-vshape-incr": 0.4, "neck/neck-scale-horiz-incr": 1.0, "neck/neck-scale-depth-incr": 0.8})),
    "nathan": dict(face=[("Wood_Male_01", 1.0)], skull="Sports_Male_04", tone=(145, 95, 66), height=1.803, head=0.98, longer=dict(X_Clavicle=0.93), swell=[((0, 1.12, 0.14), (0.120, 0.105, 0.10), 0.024, (0, 0.10, 1))],
                   form=dict(muscle=0.28, weight=0.28, ideal=0.0, details={"stomach/stomach-pregnant-incr": 0.92, "stomach/stomach-tone-decr": 0.5})),
    "jonathan": dict(face=[("Sports_Male_04", 1.0)], tone=(162, 109, 75), height=1.727,
                     form=dict(muscle=0.86, weight=0.38, ideal=0.8, details={**ARMS(0, 0.6, 0), "torso/torso-muscle-dorsi-incr": 0.6, "torso/torso-vshape-incr": 0.5, "neck/neck-scale-horiz-incr": 0.5})),
    "billy": dict(face=[("Construction_Male_08", 0.45), ("Male_Adult_10", 0.35), ("Sports_Male_04", 0.20)], tone=(127, 81, 53), height=1.575, head=0.97,
                  form=dict(muscle=0.82, weight=0.10, ideal=0.7, details={"torso/torso-vshape-incr": 0.3})),
}

def make(name):
    w = ALL[name]; p = Fighter(name, w["face"], w.get("skull"), w["tone"], w["form"], w.get("swell", ())); DRAFT == "body" or globals()[name + "_face"](p); DRAFT == "face" or globals()[name + "_body"](p); return p.size_to(w["height"], w.get("head", 1.0), **w.get("longer", {}))

def write_materials(path):
    """Rewrite the lines of the men just built, keep the others. A lock lets several builds run at once."""
    os.makedirs(os.path.dirname(path), exist_ok=True); lock = open(path + ".lock", "w"); fcntl.flock(lock, fcntl.LOCK_EX); lines = {}
    if os.path.exists(path): lines = {l.split()[0]: l.rstrip("\n").split(" ", 1)[1] for l in open(path) if l.strip() and not l.startswith("#")}
    built = {k.split("_")[0] for k in person.MATERIALS}; lines = {k: v for k, v in lines.items() if k.split("_")[0] not in built}; lines.update(person.MATERIALS); order = list(ALL)
    with open(path + ".part", "w") as f:
        f.write("# The four fighters of Versus mode. Written by tools/characters/fighters.py. ORM: red occlusion, green roughness, blue bare skin.\n")
        for k in sorted(lines, key=lambda k: (order.index(k.split("_")[0]), k)): f.write(f"{k} {lines[k]}\n")
    os.replace(path + ".part", path); os.remove(path + ".lock")

if __name__ == "__main__":
    for n in sys.argv[1:] or ALL: make(n); write_materials(os.path.join(person.OUT, "../materials/fighters.txt")); person.MATERIALS.clear()
