"""Builds the models of the high yard. Run by build.sh:

    blender -b --factory-startup -P build.py -- [name ...]     (no names: every model)"""

import os
import sys
import tempfile
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import parts  # noqa: E402  sets up the path to the lot's kit
import dfio  # noqa: E402
import hall  # noqa: E402
import things  # noqa: E402
import trees  # noqa: E402
import village  # noqa: E402
import yard  # noqa: E402
from ground import LOW  # noqa: E402


BUILDINGS = {  # name: its makers, each a function or (function, x, y, z, yaw)
    "carpets": [yard.carpets],
    "knee_wall": [yard.knee_wall],
    "hall": [hall.front, hall.door, hall.tarp, hall.tires, hall.steps, hall.bench, hall.shoes, hall.bucket, hall.sign, things.bulbs, (things.kettlebells, -6.45, -0.045, -0.25, 20), (things.tea, -6.9, -0.045, 4.7, 84)],
    "lane": [(things.spring, -5.3, -0.10, 9.75, 186), (things.jugs, -3.6, -0.10, 9.95, 170), (things.lamp_pole, -6.25, -0.04, 7.55, 60), (things.saloon, 4.1, -0.62, 12.6, 118), things.hens],
    "near_up": [village.near_up, (things.cat, 6.78, 0.42, -6.9, 30)],
    "far_up": [village.far_up],
    "beside": [village.down, (village.minaret, 15.5, -12.2, 66, 190), (things.pen, 31, float(LOW.ground(31, 58)), 58, 20)],
    "slopes": [village.ground_up, village.slope_down],
}


def belongs(name, material):
    """In which model a piece is drawn. The game draws every material of a model once, so some are shared by the whole yard: what shines only after dark, what lies flat on something
    larger that throws the shadow for it, and the carpets close by. All else stays with its building: the shadow of a model is as fine as the model is small."""
    if material == "zb_lit":
        return "lit"
    if material in ("zb_pane", "zb_fruit", "zb_signs", "zb_water"):
        return "flats"
    return "carpets" if material == "zb_carpets" and name in ("hall", "near_up") else name


def pieces(makers):
    """What these makers write, each thing set down at its place: (material, corners, triangles)."""
    home = parts.OUT
    with tempfile.TemporaryDirectory() as work:
        parts.OUT = work
        for k, q in enumerate(makers):
            (q[0] if isinstance(q, tuple) else q)("m%02d" % k)
        parts.OUT = home
        for file in sorted(os.listdir(work)):
            m, q = dfio.Mesh.load(os.path.join(work, file)), makers[int(file[1:3])]
            if isinstance(q, tuple):
                c, s = np.cos(np.radians(q[4])), np.sin(np.radians(q[4]))
                for what, move in (("pos", q[1:4]), ("normal", 0), ("tangent", 0)):
                    v = m.verts[what]
                    v[:, 0], v[:, 2] = v[:, 0] * c + v[:, 2] * s, v[:, 2] * c - v[:, 0] * s
                    v[:, :3] += move
            for material, first, n in m.subs:
                used, index = np.unique(m.indices[first : first + n], return_inverse=True)
                yield material, m.verts[used], index


def buildings(_):
    """All of BUILDINGS, in one go because they share models."""
    models = {}
    for name, makers in BUILDINGS.items():
        for material, verts, index in pieces(makers):
            models.setdefault(belongs(name, material), {}).setdefault(material, []).append((verts, index))
    for name, materials in models.items():
        mesh = dfio.Mesh()
        for material, lots in materials.items():
            start = np.cumsum([0] + [len(v) for v, _ in lots])
            mesh.append(np.concatenate([v for v, _ in lots]), np.concatenate([i + k for (_, i), k in zip(lots, start)]), material)
        mesh.save(os.path.join(parts.OUT, name + ".dfm"))
        print("  %s: %d triangles, %d materials" % (name, len(mesh.indices) // 3, len(mesh.subs)))


MODELS = {
    "floor": yard.floor, "mats": yard.mats, "tape": yard.tape, "ring": yard.ring, "buildings": buildings,
    "hall_room": hall.room, "haystack": village.haystack, "lamp_glass": things.lamp_glass, "bulbs_lit": things.bulbs_lit,
    "sheep_a": lambda n: things.sheep(n, 1), "sheep_b": lambda n: things.sheep(n, 2, False),
    "walnut": trees.walnut, "apricot": lambda n: trees.apricot(n, 11), "poplar": trees.poplar, "bush": trees.bush, "grass": trees.grass,
}

if __name__ == "__main__":
    todo = sys.argv[sys.argv.index("--") + 1 :] or list(MODELS)
    for name in todo:
        t = time.time()
        MODELS[name](name)
        print("    %.1f s" % (time.time() - t), flush=True)
