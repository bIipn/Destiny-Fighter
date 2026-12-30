"""A second opinion on the light: the finished lot in Blender's own renderer, lit only by the headlights in scene.txt.

    blender -b --factory-startup -P preview.py -- out.png [camera] [width] [samples]        camera: x,y,z,tx,ty,tz,fov

Small and grainy on purpose: it shows whether the ring works as a picture, not what the game looks like.
"""
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "..", "..", "assets")
sys.path.insert(0, os.path.join(HERE, ".."))
import dfio  # noqa: E402

UP = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))  # the game's Y is up, Blender's Z
COLOR = {"warm": (1.0, 0.78, 0.50), "white": (1.0, 0.93, 0.82), "led": (0.80, 0.90, 1.0)}
WATTS = 55


def materials():
    """Colour picture, tint, roughness and glow of every line in env.txt."""
    out = {}
    for text in open(os.path.join(ASSETS, "materials", "env.txt")):
        w = text.split("#")[0].split()
        if w:
            out[w[0]] = dict(q.split("=", 1) for q in w[1:])
    return out


def shader(name, line):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, link = m.node_tree.nodes, m.node_tree.links.new
    skin = n["Principled BSDF"]
    new = lambda kind, **k: [q := n.new("ShaderNode" + kind), [setattr(q, a, b) for a, b in k.items()]][0]
    paint = new("Mix", data_type="RGBA", blend_type="MULTIPLY")  # the thing's own colour, where blue says so
    link(new("ObjectInfo").outputs["Color"], paint.inputs[7])
    split = new("SeparateColor")
    link(new("VertexColor", layer_name="Col").outputs[0], split.inputs[0])
    link(split.outputs[2], paint.inputs[0])
    flags = line.get("flags", "")
    paint.inputs[6].default_value = (*[float(q) for q in line.get("tint", "0.8,0.8,0.8" if "albedo" not in line else "1,1,1").split(",")], 1)
    if "albedo" in line:
        picture = new("TexImage", image=bpy.data.images.load(os.path.join(ASSETS, line["albedo"]), check_existing=True))
        tint = new("Mix", data_type="RGBA", blend_type="MULTIPLY")
        tint.inputs[0].default_value, tint.inputs[7].default_value = 1, paint.inputs[6].default_value
        link(picture.outputs[0], tint.inputs[6])
        link(tint.outputs[2], paint.inputs[6])
        if "alpha" in flags:
            link(picture.outputs[1], skin.inputs["Alpha"])
    link(paint.outputs[2], skin.inputs["Base Color"])
    skin.inputs["Roughness"].default_value = min(1, float(line.get("rough", 0.8)) * (0.6 if "orm" in line else 1))
    if "glass" in flags:
        skin.inputs["Alpha"].default_value = 0.5
    if "glow" in line and "albedo" in line:
        link(paint.outputs[2], skin.inputs["Emission Color"])
        skin.inputs["Emission Strength"].default_value = float(line.get("glowk", 1)) * 0.5
    return m


def model(name, known, lines):
    d = dfio.Mesh.load(os.path.join(ASSETS, "env", name))
    me = bpy.data.meshes.new(name)
    faces = d.indices.reshape(-1, 3).astype(int)
    me.from_pydata(d.verts["pos"].tolist(), [], faces.tolist())
    uv = d.verts["uv"][d.indices] * (1, -1) + (0, 1)
    me.uv_layers.new(name="UV").data.foreach_set("uv", uv.astype("f").ravel())
    me.color_attributes.new("Col", "BYTE_COLOR", "POINT").data.foreach_set("color_srgb", (d.verts["color"] / 255).astype("f").ravel())
    slot = np.zeros(len(faces), int)
    for i, (mat, first, count) in enumerate(d.subs):
        if mat not in known:
            known[mat] = shader(mat, lines[mat])
        me.materials.append(known[mat])
        slot[first // 3 : (first + count) // 3] = i
    me.polygons.foreach_set("material_index", slot)
    me.polygons.foreach_set("use_smooth", np.ones(len(faces), bool))
    me.normals_split_custom_set_from_vertices(d.verts["normal"].tolist())
    return me


def main(out, camera="0,1.45,-3.2,0.6,1.1,8,60", width="640", samples="24"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s, lines, known, models, files, lamps = bpy.context.scene, materials(), {}, {}, {}, {}
    put = lambda ob, where: [s.collection.objects.link(ob), setattr(ob, "matrix_world", UP @ where)]
    for text in open(os.path.join(ASSETS, "env", "scene.txt")):
        w = text.split("#")[0].split()
        opt = dict(q.split("=", 1) for q in w if "=" in q)
        if not w:
            continue
        if w[0] == "mesh":
            files[w[1]] = w[2]
        elif w[0] == "lamp":
            lamps[w[1]] = [float(q) for q in w[2:5]]
        elif w[0] in ("put", "truck"):
            models[w[1]] = models.get(w[1]) or model(files[w[1]], known, lines)
            x, y, z, yaw = [float(q) for q in w[2:6]]
            where = Matrix.Translation((x, y, z)) @ Matrix.Rotation(np.radians(yaw), 4, "Y") @ Matrix.Scale(float(opt.get("scale", 1)), 4)
            ob = bpy.data.objects.new(w[1], models[w[1]])
            ob.color = (*[float(q) for q in opt.get("tint", "1,1,1").split(",")], 1)
            put(ob, where)
            for side in (-1, 1) if w[0] == "truck" else ():
                a, b, c = lamps[w[1]]
                spot = bpy.data.lights.new("lamp", "SPOT")
                spot.energy, spot.color, spot.shadow_soft_size = WATTS * float(opt["power"]), COLOR[opt["lamp"]], 0.07
                spot.spot_size, spot.spot_blend = np.radians(75), 0.9
                put(bpy.data.objects.new("lamp", spot), where @ Matrix.Translation((side * a, b, c + 0.06)) @ Matrix.Rotation(np.radians(180 + 2), 4, "X") @ Matrix.Rotation(np.pi, 4, "Z"))
    s.world = bpy.data.worlds.new("night")
    s.world.color = (0.0004, 0.0005, 0.0009)
    q = [float(k) for k in camera.split(",")]
    eye, at = Vector((q[0], -q[2], q[1])), Vector((q[3], -q[5], q[4]))
    cam = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    s.collection.objects.link(cam)
    cam.data.sensor_fit, cam.data.angle = "VERTICAL", np.radians(q[6])
    cam.matrix_world = Matrix.Translation(eye) @ (at - eye).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    s.camera, s.render.engine = cam, "CYCLES"
    s.render.resolution_x, s.render.resolution_y = int(width), int(width) * 9 // 16
    s.render.threads_mode, s.render.threads = "FIXED", 2
    s.cycles.samples, s.cycles.use_denoising, s.cycles.max_bounces, s.cycles.sample_clamp_indirect = int(samples), False, 4, 4
    s.view_settings.view_transform, s.view_settings.exposure = "Filmic", 1.0
    s.render.filepath = os.path.abspath(out)
    bpy.ops.render.render(write_still=True)


main(*sys.argv[sys.argv.index("--") + 1 :])
