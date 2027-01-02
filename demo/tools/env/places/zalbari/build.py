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


def join(files, name):
    """Finished models, each set down at its place (x, y, z, yaw), written as one: every material once."""
    mesh, pieces, count = dfio.Mesh(), {}, 0
    for file, place in files:
        m = dfio.Mesh.load(file)
        if place:
            c, s = np.cos(np.radians(place[3])), np.sin(np.radians(place[3]))
            for what, move in (("pos", place[:3]), ("normal", 0), ("tangent", 0)):
                v = m.verts[what]
                v[:, 0], v[:, 2] = v[:, 0] * c + v[:, 2] * s, v[:, 2] * c - v[:, 0] * s
                v[:, :3] += move
        for material, first, n in m.subs:
            pieces.setdefault(material, []).append(m.indices[first : first + n] + count)
        mesh.verts, count = np.concatenate([mesh.verts, m.verts]), count + len(m.verts)
    first = 0
    for material, index in pieces.items():
        mesh.subs.append([material, first, sum(map(len, index))])
        first += mesh.subs[-1][2]
    mesh.indices = np.concatenate([i for index in pieces.values() for i in index]).astype("<u4")
    mesh.save(os.path.join(parts.OUT, name + ".dfm"))
    print("  %s: %d triangles, %d materials" % (name, len(mesh.indices) // 3, len(mesh.subs)))


def together(*makers):
    """Several models that are always there at the same time, as one: so the game draws each of their materials once. makers: functions, or (function, x, y, z, yaw).
    What shines only after dark stays a model of its own, <name>_lit."""

    def build(name):
        home = parts.OUT
        with tempfile.TemporaryDirectory() as work:
            parts.OUT = work
            for k, q in enumerate(makers):
                (q[0] if isinstance(q, tuple) else q)("m%02d" % k)
            parts.OUT = home
            for end in ("", "_lit"):
                files = [(os.path.join(work, "m%02d%s.dfm" % (k, end)), q[1:] if isinstance(q, tuple) else None) for k, q in enumerate(makers)]
                files = [f for f in files if os.path.exists(f[0])]
                if files:
                    join(files, name + end)

    return build


MODELS = {
    "floor": yard.floor, "mats": yard.mats, "tape": yard.tape, "ring": yard.ring, "carpets": yard.carpets, "knee_wall": yard.knee_wall,
    "hall": together(hall.front, hall.door, hall.tarp, hall.tires, hall.steps, hall.bench, hall.shoes, hall.bucket, hall.sign, things.bulbs, (things.kettlebells, -6.45, -0.045, -0.25, 20), (things.tea, -6.9, -0.045, 4.7, 84)),
    "hall_room": hall.room,
    "village": together(village.near_up, village.far_up, village.down, (village.minaret, 15.5, -12.2, 66, 190), (things.pen, 31, float(LOW.ground(31, 58)), 58, 20), (things.cat, 6.78, 0.42, -6.9, 30)),
    "slopes": together(village.ground_up, village.slope_down), "haystack": village.haystack,
    "lane": together((things.spring, -5.3, -0.10, 9.75, 186), (things.jugs, -3.6, -0.10, 9.95, 170), (things.lamp_pole, -6.25, -0.04, 7.55, 60), (things.saloon, 4.1, -0.62, 12.6, 118), things.hens),
    "lamp_glass": things.lamp_glass, "bulbs_lit": things.bulbs_lit,
    "sheep_a": lambda n: things.sheep(n, 1), "sheep_b": lambda n: things.sheep(n, 2, False),
    "walnut": trees.walnut, "apricot_a": lambda n: trees.apricot(n, 11), "apricot_b": lambda n: trees.apricot(n, 12), "poplar": trees.poplar, "bush": trees.bush, "grass": trees.grass,
}

if __name__ == "__main__":
    todo = sys.argv[sys.argv.index("--") + 1 :] or list(MODELS)
    for name in todo:
        t = time.time()
        MODELS[name](name)
        print("    %.1f s" % (time.time() - t), flush=True)
