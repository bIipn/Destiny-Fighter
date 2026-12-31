"""Build the four friends of Versus mode: Everett, Nathan, Jonathan and Billy.   python fighters.py [names]   (default: all)

One bare-chested avatar gives the mesh, the picture layout and the photographed skin; the MakeHuman anatomy gives each man his own build; faces are mixed from
several avatars, so nobody is anyone in particular. Skeletons are ours and frozen in the game: same bones, same directions, own lengths.
"""
import fcntl
import os
import sys

import numpy as np

import anatomy
import boots
import faceblend
import gloves
import mesh as mx
import person
import shorts
import skin
import torso
import whiskers
from people import belly, build, crop
from person import Person

BODY = "Sports_Male_01"; NECK, TOP = 1.518, 1.804                 # the avatar's neck joint and height
BLACK, BROWN = [(16, 13, 13), (30, 24, 23), (50, 41, 38)], [(46, 29, 19), (82, 54, 35), (124, 87, 57)]


DRAFT = os.environ.get("DRAFT", "")                              # DRAFT=face or DRAFT=body builds one half quickly, without face shapes, to work on it


class Fighter(Person):
    """A bare-chested man: every piece of the body picture is skin."""
    def __init__(self, name, face, skull=None, tone=(200, 150, 120), form={}):
        super().__init__(name, BODY, faces=not DRAFT, size=256 if DRAFT == "face" else 2048, head_size=2048, hair=False); faceblend.give_face(self.m, face, skull); self.t["head"].update(faceblend.face_pictures(BODY, face[0][0], 2048, skull)); self.changed()
        self.refine(lambda q: np.concatenate([np.full(s[2] // 3, s[0].endswith(("_body", "_head"))) for s in q.m.subs])); torso.remember(self); DRAFT == "face" or torso.unprint(self); anatomy.wrap(self.m, name, form); self.changed(); skin.basic(self, tone); torso.seam(self)

    def sort_islands(self): self.kind = np.zeros(len(mx.tris(self.m, "_body")), int); self.changed()

    def size_to(self, height, head=1.0, **longer):
        """Finish at this height in metres (bare feet). The head keeps its natural size times `head`; longer: extra length of bones (X_ for both sides)."""
        s = (height + 0.012 - (TOP - NECK) * head) / NECK; S = build(); S[mx.B["Head"]] *= head / s; S[53:] = S[mx.B["Head"]]; S[mx.B["Neck"], 0] *= head / s
        for k, v in longer.items():
            for n in ([k.replace("_", " ")] if k[0] != "X" else ["L" + k[1:].replace("_", " "), "R" + k[1:].replace("_", " ")]): S[mx.B[n], 0] *= v
        return self.finish(S, s)


# ---------------------------------------------------------------- Everett: a buff wrestler of 5 foot 8, white, brown full beard. Calm, friendly, stubborn.
def everett_face(p):
    whiskers.thatch(p, BROWN); skin.scalp(p, BROWN[0]); skin.pores(p, 0.55, 0.6); skin.brows(p, BROWN[0], 0.8); skin.eyes(p, ((60, 84, 92), (128, 154, 158))); whiskers.beard(p, BROWN); crop(p, BROWN, top=0.026, sides=0.010)

def everett_body(p):
    torso.flesh(p); torso.arms(p, BROWN[1], 0.3, 1.2); shorts.make(p, "grappler", (188, 86, 28), (238, 224, 198), (38, 32, 30)); boots.make(p, (40, 36, 34), (188, 86, 28), top=0.200); gloves.make(p, (30, 28, 28), (188, 86, 28))

# ---------------------------------------------------------------- Nathan: 5 foot 11, long thin limbs, a round belly, goatee and moustache, warm brown skin. Easy-going.
def nathan_face(p):
    skin.scalp(p, BLACK[0]); skin.pores(p, 0.55, 0.6); skin.brows(p, BLACK[0], 0.85); skin.eyes(p, ((58, 33, 17), (112, 68, 32))); whiskers.goatee(p, BLACK); crop(p, BLACK, top=0.040, sides=0.018, messy=0.5, up=0.3, lie=20)

def nathan_body(p):
    torso.flesh(p); torso.arms(p, BLACK[1], 0.3, 0.6); shorts.make(p, "surfer", (28, 82, 54), (222, 200, 132), (22, 44, 34)); boots.make(p, (36, 40, 38), (28, 82, 54), top=0.165, sock=(226, 222, 210)); gloves.make(p, (32, 34, 33), (28, 82, 54)); belly(p, (0, 1.09, 0.22), (0.14, 0.12, 0.13))

# ---------------------------------------------------------------- Jonathan: a boxer of 5 foot 8, compact, light brown skin, black hair, a proud moustache. Serious, patient.
def jonathan_face(p):
    skin.scalp(p, BLACK[0]); skin.pores(p, 0.55, 0.6); skin.brows(p, BLACK[0], 0.9); skin.eyes(p, ((50, 30, 16), (100, 62, 30))); whiskers.moustache(p, BLACK); crop(p, BLACK, top=0.024, sides=0.008)

def jonathan_body(p):
    torso.flesh(p); torso.arms(p, BLACK[1], 0.25, 0.9); shorts.make(p, "boxer", (122, 26, 30), (236, 222, 192), (236, 222, 192)); boots.make(p, (110, 26, 30), (232, 218, 190), top=0.275); gloves.make(p, (112, 26, 30), (232, 218, 190))

# ---------------------------------------------------------------- Billy: 5 foot 2, small, quick, wiry, brown skin, straight black hair, clean-shaven, the beginning of a grin.
def billy_face(p):
    if p.m.morphs: p.settle(MouthSmile=0.18)
    skin.scalp(p, BLACK[0]); skin.pores(p, 0.4, 0.5); skin.brows(p, BLACK[0], 0.85); skin.eyes(p, ((40, 24, 14), (84, 50, 26))); crop(p, BLACK, top=0.036, sides=0.016, messy=0.4, up=0.35, lie=18)

def billy_body(p):
    torso.flesh(p); torso.arms(p, BLACK[1], 0.10, 0.9); shorts.make(p, "boxer", (28, 74, 176), (236, 236, 232), (236, 236, 232)); boots.make(p, (236, 234, 228), (28, 74, 176), top=0.255); gloves.make(p, (28, 60, 150), (236, 236, 232))


ARMS = lambda upper, shoulder, lower: {"arms/x-upperarm-muscle-incr": upper, "arms/x-upperarm-shoulder-muscle-incr": shoulder, "arms/x-lowerarm-muscle-incr": lower}
ALL = {                                                           # whose features, whose skull (for heads that wore a cap), skin tone, build, height in metres, size of the head, longer or shorter bones
    "everett": dict(face=[("Male_Adult_08", 1.0)], tone=(212, 158, 130), height=1.727, longer=dict(X_Clavicle=1.08),
                    form=dict(muscle=1.0, weight=0.62, ideal=1.0, details={**ARMS(0.9, 0.7, 0.7), "torso/torso-muscle-pectoral-incr": 0.7, "torso/torso-muscle-dorsi-incr": 0.7, "torso/torso-vshape-incr": 0.4, "neck/neck-scale-horiz-incr": 1.0, "neck/neck-scale-depth-incr": 0.8})),
    "nathan": dict(face=[("Wood_Male_01", 1.0)], skull="Sports_Male_04", tone=(184, 130, 94), height=1.803, head=0.98, longer=dict(X_Clavicle=0.93),
                   form=dict(muscle=0.28, weight=0.28, ideal=0.0, details={"stomach/stomach-pregnant-incr": 0.80, "stomach/stomach-tone-decr": 0.5})),
    "jonathan": dict(face=[("Sports_Male_04", 1.0)], tone=(194, 142, 106), height=1.727,
                     form=dict(muscle=0.86, weight=0.38, ideal=0.8, details={**ARMS(0, 0.6, 0), "torso/torso-muscle-dorsi-incr": 0.6, "torso/torso-vshape-incr": 0.5, "neck/neck-scale-horiz-incr": 0.5})),
    "billy": dict(face=[("Construction_Male_08", 0.45), ("Male_Adult_10", 0.35), ("Sports_Male_04", 0.20)], tone=(164, 112, 78), height=1.575, head=0.97,
                  form=dict(muscle=0.82, weight=0.10, ideal=0.7, details={"torso/torso-vshape-incr": 0.3})),
}

def make(name):
    w = ALL[name]; p = Fighter(name, w["face"], w.get("skull"), w["tone"], w["form"]); DRAFT == "body" or globals()[name + "_face"](p); DRAFT == "face" or globals()[name + "_body"](p); return p.size_to(w["height"], w.get("head", 1.0), **w.get("longer", {}))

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
