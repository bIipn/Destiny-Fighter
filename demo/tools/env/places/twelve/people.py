"""Photographs our own onlookers for the thousands in the bowl: 64 of them, half of them standing, side by side on one picture with a clear background. Runs inside Blender:

    blender -b --factory-startup -P people.py

What it makes is not in the repository: pictures.py turns it into fans.png.
"""

import glob
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, *[".."] * 3))
sys.path[:0] = [HERE, TOOLS]

import dfio
from sizes import CELL, COLS, LINES, SITS, WORK

ASSETS = os.path.normpath(os.path.join(TOOLS, "..", "assets"))
SEAT, LOW = 0.95, 0.44  # the clips of people who sit were made for the hood of a pickup; a chair is lower. Nobody comes to a fight in a safety vest: 3 and 4 stay at home
MEN, WOMEN = [1, 2, 5, 6, 7, 8, 14], [9, 10, 11, 12, 13]
STAND = dict(m="cheer_1 cheer_2 cheer_4 cheer_5 clap_1 clap_2 fistpump_1 fistpump_2 idle_3 talk_1 phone_1 cheer_3".split(), w="f_cheer_1 f_cheer_2 f_cheer_3 f_clap_1 f_idle_2 f_idle_3".split())
SIT = dict(m="sit_1 sit_1 sit_2 sit_3".split(), w=["f_sit_1"])


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def posed(who, clip, when):
    """The mesh of somebody and where its points are at this moment of a clip, the soles at y = 0."""
    m, c = dfio.Mesh.load(os.path.join(ASSETS, "characters", who + ".dfm")), dfio.Clip.load(os.path.join(ASSETS, "anim", "crowd", clip + ".dfa"))
    k = int(when * (len(c.rot) - 1))
    P, Q = dfio.fk(m, c.hip[k : k + 1], c.rot[k : k + 1])
    p = dfio.skin(m, P, Q)
    if "sit_" in clip:  # the soles come up to where a floor is
        up, world = np.array([[0, SEAT - LOW - p[:, 1].min(), 0.04]]), Q.copy()
        for side in "LR":
            hip, knee, ankle = (dfio.BONES.index(side + " " + b) for b in ("Thigh", "Calf", "Foot"))
            upper, lower = dfio.two_bone_ik(P[:, hip], P[:, knee], P[:, ankle], P[:, ankle] + up, unit(P[:, knee] - P[:, hip]) + (0, 0.7, 0))
            world[:, hip], world[:, knee] = dfio.qmul(upper, Q[:, hip]), dfio.qmul(lower, Q[:, knee])
        P, Q = dfio.fk(m, c.hip[k : k + 1], dfio.world_to_local(m, world))
        p = dfio.skin(m, P, Q) - (0, SEAT - LOW, 0)
    return m, p


def material(name, _made={}):
    if name not in _made:
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        tree, base = mat.node_tree, mat.node_tree.nodes["Principled BSDF"]
        base.inputs["Roughness"].default_value = 0.8
        files = [f for f in sorted(glob.glob(os.path.join(ASSETS, "characters", name.replace("_f_", "_") + ".*"))) if f[-3:] in ("jpg", "png")]
        if files:
            tex = tree.nodes.new("ShaderNodeTexImage")
            tex.image = bpy.data.images.load(files[0])
            tree.links.new(tex.outputs["Color"], base.inputs["Base Color"])
            if files[0].endswith("png"):
                tree.links.new(tex.outputs["Alpha"], base.inputs["Alpha"])
        else:
            print("no picture for", name)
            base.inputs["Base Color"].default_value = (0.05, 0.04, 0.03, 1)
        _made[name] = mat
    return _made[name]


def add(name, p, t, mats, which, uv=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(np.stack([p[:, 0], -p[:, 2], p[:, 1]], -1).tolist(), [], t.tolist())  # the game's up is y, Blender's is z
    for m in mats:
        me.materials.append(m)
    me.polygons.foreach_set("material_index", which)
    if uv is not None:
        me.uv_layers.new().data.foreach_set("uv", np.stack([uv[:, 0], 1 - uv[:, 1]], -1)[t.ravel()].ravel())
    me.polygons.foreach_set("use_smooth", np.ones(len(t), bool))
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    return ob


def sun(direction, colour, strength, soft):
    lamp = bpy.data.lights.new("sun", "SUN")
    lamp.color, lamp.energy, lamp.angle = colour, strength, np.radians(soft)
    ob = bpy.data.objects.new("sun", lamp)
    ob.rotation_euler = Vector(direction).to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(ob)
    return lamp


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    rng = np.random.default_rng(12)
    seat = bpy.data.materials.new("seat")
    seat.use_nodes = True
    seat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.020, 0.026, 0.036, 1)
    w, h = CELL
    for i in range(COLS * LINES):
        woman, sits = rng.random() < 0.40, i >= SITS
        who = "crowd%02d" % rng.choice(WOMEN if woman else MEN)
        clip = str(rng.choice((SIT if sits else STAND)["w" if woman else "m"]))
        m, p = posed(who, clip, rng.uniform(0.15, 0.85))
        yaw = np.radians(rng.uniform(-16, 16))
        p = p @ np.array([[np.cos(yaw), 0, -np.sin(yaw)], [0, 1, 0], [np.sin(yaw), 0, np.cos(yaw)]])
        p[:, 0] -= (p[:, 0].min() + p[:, 0].max()) / 2 if not sits else 0
        at = np.array([(i % COLS + 0.5 - COLS / 2) * w, (LINES / 2 - i // COLS - 1) * h + 0.02, -4.0 * i])  # each further back than the last, so that nobody stands in another one's shade
        t, which, mats = [], [], []
        for k, (name, first, count) in enumerate(m.subs):
            q = np.asarray(m.indices[first : first + count], int).reshape(-1, 3)
            t.append(q)
            which += [k] * len(q)
            mats.append(material(name))
        add(who, p + at, np.concatenate(t), mats, which, np.asarray(m.verts["uv"], float))
        if sits:
            x, y0, y1, z0, z1 = 0.235, 0.0, 0.86, -0.34, -0.28
            for y0, y1, z0, z1 in ((0.40, 0.86, -0.34, -0.29), (0.36, 0.42, -0.30, 0.16)):
                box = np.array([(a, b, c) for a in (-x, x) for b in (y0, y1) for c in (z0, z1)]) + at
                add("chair", box, np.array([(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]), [seat], [0] * 6)
    front = sun((0.25, 0.75, -0.62), (1.0, 0.96, 0.90), 3.0, 14)  # the light that comes back from the cage
    sun((-0.45, -0.60, -0.70), (0.42, 0.62, 1.0), 3.4, 6)  # blue from the roof behind them
    sun((0.80, -0.30, -0.45), (1.0, 0.56, 0.28), 1.6, 6)  # copper from the side
    world = bpy.data.worlds.new("world")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.35, 0.45, 0.65, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.16
    scene = bpy.context.scene
    scene.world = world
    cam = bpy.data.cameras.new("camera")
    cam.type, cam.ortho_scale, cam.clip_end = "ORTHO", COLS * w, 1000
    ob = bpy.data.objects.new("camera", cam)
    ob.location, ob.rotation_euler = (0, -60, 0), (np.pi / 2, 0, 0)
    bpy.context.collection.objects.link(ob)
    scene.camera = ob
    r = scene.render
    r.engine, r.film_transparent, r.resolution_x, r.resolution_y, r.resolution_percentage = "CYCLES", True, 2048, 1024, 100
    scene.cycles.device, scene.cycles.samples, scene.cycles.use_denoising, scene.cycles.max_bounces, scene.cycles.transparent_max_bounces = "CPU", 40, False, 2, 12
    r.threads_mode, r.threads = "FIXED", 3
    scene.view_settings.view_transform = "Standard"
    r.image_settings.file_format, r.image_settings.color_mode = "PNG", "RGBA"
    os.makedirs(WORK, exist_ok=True)
    r.filepath = os.path.join(WORK, "fans.png")
    bpy.ops.render.render(write_still=True)
    # once more for the seats far up, where the light of the cage hardly reaches: dark shapes with an edge of light
    for lamp in bpy.data.lights:
        lamp.energy *= 6
    front.energy, world.node_tree.nodes["Background"].inputs[1].default_value = 0.10, 0.04
    r.resolution_percentage, r.filepath = 50, os.path.join(WORK, "fans_far.png")
    bpy.ops.render.render(write_still=True)


main()
