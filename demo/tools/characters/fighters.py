"""Build the five friends of Versus mode: Everett, Nathan, Jonathan, Billy and Raul.   python fighters.py [names]   (default: all)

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
import faces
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

BODY = "Sports_Male_01"; NECK = 1.518                              # the avatar, and the height of its neck joint
BLACK, DARK, BROWN = [(18, 14, 14), (33, 26, 24), (54, 44, 40)], [(22, 17, 16), (39, 31, 28), (61, 49, 43)], [(46, 29, 19), (82, 54, 35), (124, 87, 57)]                 # hair, from its shadows to its lights
SOOT = [(20, 15, 13), (43, 33, 28), (84, 67, 56)]                                                                     # black whiskers: skin shines through
RAVEN = [(12, 9, 8), (26, 19, 16), (48, 37, 30)]                                                                       # Raul's beard: thin hair over skin looks grey in the headlights unless it is this dark
BLACKOUT, GOLD = (24, 23, 25), (178, 124, 38)                     # Raul's cloth and its stripes
INK = [(13, 11, 11), (25, 20, 19), (42, 34, 31)]                                                                      # straight, smooth black hair: it shines, so it has to be darker itself


DRAFT = os.environ.get("DRAFT", "")                              # DRAFT=face or DRAFT=body builds one half quickly, without face shapes, to work on it; DRAFT=form is a body whose skin has not learned to bend, quicker still, for its shape at rest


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
    def __init__(self, name, face, skull=None, tone=(200, 150, 120), form={}, shoulder=0.185, swell=()):
        super().__init__(name, BODY, faces=not DRAFT, size=256 if DRAFT == "face" else 2048, head_size=2048, hair=False); faceblend.give_face(self.m, face, skull); self.top = float(self.m.verts["pos"][np.unique(mx.tris(self.m, "_head").astype(int)), 1].max()); self.t["head"].update(faceblend.face_pictures(BODY, face[0][0], 2048, skull)); self.changed()
        self.refine(rounder); torso.remember(self); DRAFT == "face" or torso.unprint(self); anatomy.rejoint(self.m, (shoulder, 1.441, 0.013)); anatomy.wrap(self.m, name, form, jaw=(1.610, 1.555)); swell and mx.swell(self.m, swell); DRAFT in ("face", "form") or supple.bend(self.m); self.changed(); skin.basic(self, tone); torso.seam(self)

    def sort_islands(self): self.kind = np.zeros(len(mx.tris(self.m, "_body")), int); self.changed()

    def size_to(self, height, head=1.0, hand=1.0):
        """Finish at this height in metres (bare feet). The head keeps its natural size times `head`, hands grow or shrink by `hand`."""
        s = (height + 0.012 - (self.top - NECK) * head) / NECK; S = build(); S[mx.B["Head"]] *= head / s; S[53:] = S[mx.B["Head"]]; S[mx.B["Neck"], 0] *= head / s; S[[i for i, n in enumerate(mx.BONES[:53]) if n.endswith(" Hand") or "Finger" in n]] *= hand
        if any(x[0].endswith("_beard") for x in self.m.subs): lighter(self.m)
        if any(x[0].endswith("_shorts") for x in self.m.subs): self.lit.append(shorts.light(self.m))
        self.m.morphs and faces.expressive(self.m); stitch(self); ids = self.finish(S, s, quality=(86, 88, 84, 2))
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

def at(p, x, y):
    """The place in metres on the avatar that belongs to a spot of the head picture (fractions, from the top left)."""
    s = p.size["head"]; return p.canvas("head").pos[int(y * s), int(x * s)].astype(float)

def form(p, *spots):
    """Push the face out or in: (x, y on the head picture, radius in metres, metres[, direction]). A spot beside the middle counts for both sides unless it has a direction."""
    mx.swell(p.m, [(at(p, a, y), r, d, *way) for x, y, r, d, *way in spots for a in ((x,) if way or abs(x - 0.5) < 0.004 else (x, 1 - x))], "_head"); p.changed()

def shave(p):
    """No stubble on cheeks, jaw and throat."""
    s = p.size["head"]; skin.clean(p, np.clip(skin.beard_zone(s, 0.022) * 1.3, 0, 1))


# ---------------------------------------------------------------- Everett: a buff wrestler of 5 foot 8, white, brown full beard. Calm, friendly, stubborn.
def everett_face(p):
    if p.m.morphs: p.settle(MouthSmile=0.26, EyeSquint=0.28, CheekSquint=0.16)
    skin.scalp(p, BROWN[0]); whiskers.tidy(p); alive(p, 1.0, 0.42); whiskers.thatch(p, BROWN, whiskers.EVERETT); whiskers.faded(p, 0.30); skin.pores(p, 0.55, 0.6); skin.lines(p, [skin.FOREHEAD], 0.22); skin.lines(p, [skin.CROW, skin.FOLDS], 0.40); skin.brows(p, BROWN[0], 0.8); skin.eyes(p, ((52, 74, 84), (108, 134, 142))); whiskers.beard(p, BROWN); whiskers.cut(p, whiskers.calm(BROWN), top=0.028, sides=0.012, spacing=0.0046, messy=0.7)

def everett_body(p):
    torso.slack(p, (0, 1.10, 0.12), (0.16, 0.14, 0.10), 0.55); torso.flesh(p, blotch=1.45); torso.carve(p, 1.0); torso.sun(p); torso.arms(p, BROWN[1], 0.3, 1.2); torso.nipples(p); torso.veins(p, torso.UPPER_ARM, 0.6); torso.veins(p, torso.BELLY, 0.2); torso.fuzz(p, BROWN[1]); torso.moles(p, 18, 1)
    shorts.make(p, "grappler", (172, 76, 24), (238, 224, 198), (38, 32, 30)); boots.make(p, (40, 36, 34), (172, 76, 24), top=0.200); gloves.make(p, (30, 28, 28), (172, 76, 24))

# ---------------------------------------------------------------- Nathan: 5 foot 11, long thin limbs, a round belly, goatee and moustache, warm brown skin. Easy-going.
def nathan_face(p):
    if p.m.morphs: p.settle(MouthSmile=0.24, EyeSquint=0.50, CheekSquint=0.25, BrowOuterUpLeft=0.30)
    shave(p); skin.scalp(p, DARK[0]); whiskers.tidy(p); whiskers.sideburns(p); alive(p, 1.0, 0.20); whiskers.thatch(p, DARK, whiskers.NATHAN, thinner=0.42, seed=23); skin.pores(p, 0.55, 0.6); skin.stubble(p, DARK[1], 0.30); skin.lines(p, [skin.CROW, skin.FOLDS], 0.42); skin.brows(p, DARK[0], 0.85); skin.eyes(p, ((58, 33, 17), (112, 68, 32))); whiskers.goatee(p, SOOT); crop(p, DARK, top=0.042, sides=0.024, spacing=0.0052, messy=0.6, up=0.40, lie=17, wavy=0.05)

def nathan_body(p):
    torso.slack(p, (0, 1.09, 0.12), (0.17, 0.16, 0.10)); torso.flesh(p, blotch=0.9); torso.carve(p, 0.35); torso.sun(p, 0.5); torso.arms(p, BLACK[1], 0.3, 0.6); torso.nipples(p, 0.0130, (0.80, 0.66, 0.62)); torso.fuzz(p, BLACK[1], chest=0.25, line=0.9, legs=0.5); torso.moles(p, 10, 2)
    shorts.make(p, "surfer", (26, 74, 48), (222, 200, 132), (22, 44, 34)); boots.make(p, (36, 40, 38), (26, 74, 48), top=0.165, sock=(226, 222, 210)); gloves.make(p, (32, 34, 33), (26, 74, 48)); belly(p, (0, 1.06, 0.20), (0.15, 0.12, 0.13))

# ---------------------------------------------------------------- Jonathan: a boxer of 5 foot 8, compact, light brown skin, black hair, a proud moustache. Serious, patient.
def jonathan_face(p):
    if p.m.morphs: p.settle(BrowDown=0.22, EyeSquint=0.20)
    shave(p); skin.scalp(p, BLACK[0]); whiskers.tidy(p); whiskers.sideburns(p); alive(p, 0.9, 0.18); whiskers.thatch(p, BLACK, whiskers.JONATHAN, thinner=0.42, seed=41); whiskers.faded(p, 0.72); skin.pores(p, 0.55, 0.6); skin.stubble(p, BLACK[2], 0.22); skin.lines(p, [skin.FOREHEAD, skin.FROWN, skin.FOLDS], 0.24); skin.brows(p, BLACK[0], 0.9); skin.eyes(p, ((50, 30, 16), (100, 62, 30))); whiskers.moustache(p, SOOT); whiskers.cut(p, BLACK, top=0.024, sides=0.010)

def jonathan_body(p):
    torso.flesh(p, blotch=1.2); torso.carve(p, 0.6); torso.sun(p, 0.35); torso.arms(p, BLACK[1], 0.25, 0.9); torso.nipples(p, 0.0125, (0.80, 0.66, 0.62)); torso.veins(p, torso.UPPER_ARM[:1], 0.35); torso.fuzz(p, BLACK[1], chest=0.35, line=0.6, legs=0.5); torso.moles(p, 9, 3)
    shorts.make(p, "boxer", (106, 21, 25), (236, 222, 192), (236, 222, 192)); boots.make(p, (98, 21, 25), (232, 218, 190), top=0.275); gloves.make(p, (98, 21, 25), (232, 218, 190))

# ---------------------------------------------------------------- Billy: 5 foot 2, small, quick, wiry, fair skin with a light tan, high cheekbones, straight black hair, clean-shaven, a birthmark on his nose, the beginning of a grin.
def billy_face(p):
    if p.m.morphs: p.settle(MouthSmile=0.90, CheekSquint=0.50, EyeWide=0.12, BrowInnerUp=0.40, BrowOuterUp=0.10, PP=0.35)
    form(p, (0.352, 0.320, (0.024, 0.016, 0.024), 0.0034), (0.350, 0.392, (0.022, 0.024, 0.022), -0.0018)); shave(p); skin.scalp(p, BLACK[0]); whiskers.tidy(p); alive(p, 0.7, 0.16); whiskers.thatch(p, INK, whiskers.BILLY, seed=57); whiskers.faded(p, 0.35, 1.715, 1.660); skin.pores(p, 0.4, 0.5); skin.brows(p, BLACK[0], 0.85); skin.eyes(p, ((40, 24, 14), (84, 50, 26))); skin.mark(p, (0.5125, 0.3175), (0.0130, 0.0112), leaves=(0.62, 0.49, 0.42), turn=0.45); whiskers.tousled(p, whiskers.calm(BLACK))

def billy_body(p):
    torso.flesh(p, blotch=1.0); torso.carve(p, 0.6); torso.sun(p, 0.2); torso.arms(p, BLACK[1], 0.10, 0.9); torso.nipples(p, 0.0115, (0.78, 0.65, 0.61)); torso.veins(p, torso.UPPER_ARM[:1], 0.4); torso.moles(p, 8, 4)
    shorts.make(p, "boxer", (22, 64, 162), (236, 236, 232), (236, 236, 232)); boots.make(p, (236, 234, 228), (22, 64, 162), top=0.255); gloves.make(p, (22, 54, 138), (236, 236, 232))

# ---------------------------------------------------------------- Raul: 5 foot 8 and 230 lb, a door of a man, warm brown skin, black hair, a round friendly face and a beard that never quite grew in.
def raul_face(p):
    form(p, (0.5, 0.306, (0.009, 0.010, 0.012), 0.0026), (0.5, 0.332, (0.017, 0.020, 0.022), 0.0026, (1, 0, 0)), (0.484, 0.312, (0.008, 0.016, 0.012), 0.0014), (0.390, 0.372, (0.030, 0.026, 0.030), 0.0040), (0.335, 0.430, (0.034, 0.034, 0.040), 0.0045), (0.420, 0.520, (0.040, 0.026, 0.040), 0.0040))
    if p.m.morphs: p.settle(MouthSmile=0.42, CheekSquint=0.30, EyeSquint=0.20, BrowInnerUp=0.24, BrowOuterUp=0.10)
    shave(p); skin.scalp(p, BLACK[0]); whiskers.tidy(p); whiskers.sideburns(p); alive(p, 1.0, 0.24); whiskers.thatch(p, BLACK, whiskers.RAUL, thinner=0.42, seed=71); whiskers.faded(p, 0.62); skin.pores(p, 0.6, 0.7); skin.lines(p, [skin.CROW, skin.FOLDS], 0.34); skin.brows(p, BLACK[0], 0.95, thick=1.15, seed=17); skin.eyes(p, ((46, 27, 15), (94, 57, 28))); whiskers.patchy(p, RAVEN); whiskers.cut(p, whiskers.calm(BLACK), top=0.032, sides=0.011, spacing=0.0044, messy=0.42, up=0.32, lie=17)

def raul_body(p):
    torso.slack(p, (0, 1.08, 0.12), (0.18, 0.16, 0.11), 0.7); torso.flesh(p, blotch=1.1); torso.carve(p, 0.45); torso.sun(p, 0.4); torso.arms(p, BLACK[1], 0.45, 0.9); torso.nipples(p, 0.0135, (0.78, 0.64, 0.60)); torso.fuzz(p, BLACK[1], chest=0.55, line=0.9, legs=0.6); torso.moles(p, 11, 5)
    p.black = 0.6; shorts.make(p, "boxer", BLACKOUT, GOLD, GOLD, waist=1.035, dip=0.034, rough=0.60); boots.make(p, (24, 23, 24), GOLD, top=0.240); gloves.make(p, (24, 23, 24), GOLD, cotton=GOLD)


ALL = {                                                           # whose features, whose skull (for heads that wore a cap), skin tone, height in metres, size of the head, how far his shoulder joints are from the middle (metres on the avatar), build (found with fit.py from the measures in measure.py)
    "everett": dict(face=[("Male_Adult_08", 1.0)], tone=(191, 135, 106), height=1.727, shoulder=0.190,
                    form=anatomy.form(muscle=1.0, weight=0.75, shoulders=-1.0, chest=0.42, pecs=0.55, back=0.20, vshape=0.70, wide=0.28, deep=0.48, waist=0.44, hips=0.46, belly=0.10, firm=0.35, neck=0.85, deltoid=0.30, arm=0.50, forearm=0.45, thigh=-0.10, thigh_muscle=-0.28, thigh_fat=0.40, knee=-0.20, calf=-0.20)),
    "nathan": dict(face=[("Wood_Male_01", 1.0)], skull="Sports_Male_04", tone=(145, 95, 66), height=1.803, head=0.98, shoulder=0.165, sway=(1.02, 1.31),
                   form=anatomy.form(muscle=0.32, weight=0.43, age=0.35, shoulders=-1.0, chest=0.35, wide=-0.28, deep=-1.0, waist=0.51, hips=-0.37, belly=0.52, firm=-0.45, neck=0.30, deltoid=0.43, arm=0.18, forearm=0.47, thigh=-0.66, thigh_muscle=0.20, thigh_fat=-0.22, knee=0.23, calf=-0.58)),
    "jonathan": dict(face=[("Sports_Male_04", 1.0)], tone=(162, 109, 75), height=1.727, shoulder=0.178,
                     form=anatomy.form(muscle=0.90, weight=0.64, ideal=0.10, shoulders=-1.0, chest=0.10, pecs=0.15, back=0.25, wide=0.04, deep=0.05, waist=0.20, hips=0.19, belly=-0.45, firm=1.0, neck=0.21, deltoid=0.07, arm=-0.09, forearm=0.40, thigh=-0.40, thigh_muscle=-0.05, thigh_fat=-0.13, knee=0.20, calf=0.03)),
    "billy": dict(face=[("Construction_Male_08", 0.45), ("Male_Adult_10", 0.35), ("Sports_Male_04", 0.20)], tone=(180, 124, 94), height=1.575, head=0.97, shoulder=0.178,
                  form=anatomy.form(muscle=0.90, weight=0.66, ideal=0.05, shoulders=-1.0, chest=0.30, pecs=0.15, back=0.20, wide=0.03, deep=-0.14, waist=0.30, hips=0.30, belly=-0.45, firm=1.0, neck=0.44, deltoid=0.05, arm=-0.02, forearm=0.56, thigh=-0.62, thigh_muscle=0.09, knee=0.28, calf=-0.07)),
    "raul": dict(face=[("Male_Adult_16", 0.30), ("Construction_Male_02", 0.50), ("Male_Adult_17", 0.20)], skull="Sports_Male_04", tone=(138, 89, 61), height=1.727, head=1.03, hand=1.08, shoulder=0.212, sway=(0.955, 1.27),
                 form=anatomy.form(muscle=0.78, weight=0.96, age=0.10, shoulders=-0.21, chest=-0.30, pecs=0.35, back=0.05, vshape=-0.75, wide=1.35, deep=0.08, waist=1.35, hips=0.38, belly=0.81, firm=0.10, neck=1.0, deltoid=1.35, arm=-0.20, forearm=0.95, thigh=-0.04, thigh_muscle=-0.50, thigh_fat=0.70, knee=-0.45, calf=0.47, ribs=1.26, loins=0.77, arm_fat=0.40, neck_wide=0.60, nape=0.50),
                 swell=[((k * x, y, z), r, a) for k in (-1, 1) for x, y, z, r, a in ((0.058, 1.555, -0.012, (0.040, 0.050, 0.065), 0.009), (0.085, 1.520, -0.022, (0.075, 0.060, 0.055), 0.010), (0.090, 1.325, 0.110, (0.090, 0.065, 0.080), 0.010), (0.180, 1.070, 0.0, (0.060, 0.055, 0.110), 0.008))] + [((0, 1.215, 0.130), (0.160, 0.080, 0.090), 0.010)]),
}

PARTNERS = ("ruby", "della")                                     # the two women of Everett's party: partners.py

def make(name):
    if name in PARTNERS: import partners; return getattr(partners, name)()
    w = ALL[name]; p = Fighter(name, w["face"], w.get("skull"), w["tone"], w["form"], w["shoulder"], w.get("swell", ())); DRAFT in ("body", "form") or globals()[name + "_face"](p); DRAFT == "face" or globals()[name + "_body"](p); p.sway = w.get("sway"); return p.size_to(w["height"], w.get("head", 1.0), w.get("hand", 1.0))

def write_materials(path):
    """Rewrite the lines of the men just built, keep the others. A lock lets several builds run at once."""
    os.makedirs(os.path.dirname(path), exist_ok=True); lock = open(path + ".lock", "w"); fcntl.flock(lock, fcntl.LOCK_EX); lines = {}
    if os.path.exists(path): lines = {l.split()[0]: l.rstrip("\n").split(" ", 1)[1] for l in open(path) if l.strip() and not l.startswith("#")}
    built = {k.split("_")[0] for k in person.MATERIALS}; lines = {k: v for k, v in lines.items() if k.split("_")[0] not in built}; lines.update(person.MATERIALS); order = list(ALL) + list(PARTNERS)
    with open(path + ".part", "w") as f:
        f.write("# The five fighters of Versus mode and the two women of the party. Written by tools/characters/fighters.py. ORM: red occlusion, green roughness, blue bare skin.\n")
        for k in sorted(lines, key=lambda k: (order.index(k.split("_")[0]), k)): f.write(f"{k} {lines[k]}\n")
    os.replace(path + ".part", path); os.remove(path + ".lock")

if __name__ == "__main__":
    for n in sys.argv[1:] or [*ALL, *PARTNERS]: make(n); write_materials(os.path.join(person.OUT, "../materials/fighters.txt")); person.MATERIALS.clear()
