"""The people further back: on the church steps, under the arches, along the trees. They are the onlookers themselves, each caught in one moment of a clip and thinned to
a few hundred triangles, three to a model. They stand still, but the wind rocks them a little (see Sheet.add: hold), most of all a raised arm.
"""

import bpy

from atlas import GUEST
from parts.tools import *

ASSETS = os.path.normpath(os.path.join(PLAZA, "..", ".."))
SEAT = 0.95  # the clips of people who sit were made for the hood of a pickup, this high
SOLES = -0.42  # a bench and a step are lower than that: the soles come up to here, seen from the seat


def thinned_out(p, t, uv, tris):
    """Fewer triangles, the picture still in its place: the seams of the clothes and of the face stay edges. Gives corners, their places in the picture, and triangles."""
    _, first, same = np.unique(np.round(np.c_[p, uv], 4), axis=0, return_index=True, return_inverse=True)
    q, k = p[first], same.ravel()[t]
    ok = (k[:, 0] != k[:, 1]) & (k[:, 1] != k[:, 2]) & (k[:, 0] != k[:, 2])
    me = bpy.data.meshes.new("guest")
    me.from_pydata(q.tolist(), [], k[ok].tolist())
    me.uv_layers.new().data.foreach_set("uv", uv[t[ok]].ravel())
    ob = bpy.data.objects.new("guest", me)
    bpy.context.collection.objects.link(ob)
    less = ob.modifiers.new("less", "DECIMATE")
    less.ratio = min(1.0, tris / ok.sum())
    out = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    out.calc_loop_triangles()
    at = np.array([v.co for v in out.vertices])
    layer = np.array([q.uv for q in out.uv_layers.active.data])
    v, l = np.array([q.vertices for q in out.loop_triangles]), np.array([q.loops for q in out.loop_triangles])
    bpy.data.objects.remove(ob)
    bpy.data.meshes.remove(me)
    corner, k = np.unique(np.c_[v.ravel(), np.round(layer[l.ravel()], 4)], axis=0, return_inverse=True)
    who = corner[:, 0].astype(int)
    flat = np.cross(at[v[:, 1]] - at[v[:, 0]], at[v[:, 2]] - at[v[:, 0]])
    place = np.unique(np.round(at, 3), axis=0, return_inverse=True)[1].ravel()  # round over the seams, too
    n = np.zeros_like(at)
    for i in range(3):
        np.add.at(n, place[v[:, i]], flat)
    n = n[place]
    return at[who], unit(n)[who], corner[:, 1:], k.reshape(-1, 3)


def guest(s, who, clip, when, x, z=0.0, yaw=0.0):
    m, c = dfio.Mesh.load(os.path.join(ASSETS, "characters", who + ".dfm")), dfio.Clip.load(os.path.join(ASSETS, "anim", "crowd", clip + ".dfa"))
    k = int(when * (len(c.rot) - 1))
    P, Q = dfio.fk(m, c.hip[k : k + 1], c.rot[k : k + 1])
    p = dfio.skin(m, P, Q)
    sits = "sit_" in clip
    if sits:
        up, world = np.array([[0, SOLES + SEAT - p[:, 1].min(), 0.04]]), Q.copy()
        for side in "LR":
            hip, knee, ankle = (dfio.BONES.index(side + " " + b) for b in ("Thigh", "Calf", "Foot"))
            upper, lower = dfio.two_bone_ik(P[:, hip], P[:, knee], P[:, ankle], P[:, ankle] + up, unit(P[:, knee] - P[:, hip]) + (0, 0.7, 0))
            world[:, hip], world[:, knee] = dfio.qmul(upper, Q[:, hip]), dfio.qmul(lower, Q[:, knee])
        P, Q = dfio.fk(m, c.hip[k : k + 1], dfio.world_to_local(m, world))
        p = dfio.skin(m, P, Q)
    for name, first, count in m.subs:
        part = next((w for w in ("body", "head") if w in name), "top")
        t = np.asarray(m.indices[first : first + count], int).reshape(-1, 3)
        u0, v0, u1, v1 = GUEST[who + "_" + part]
        uv = np.asarray(m.verts["uv"], float) % 1.0
        q, n, uv, t = thinned_out(p, t, np.stack([lerp(u0, u1, uv[:, 0]), lerp(v0, v1, uv[:, 1])], -1), {"body": 560, "head": 240, "top": 90}[part])
        high = np.maximum(q[:, 1], 0)
        shade = lerp(0.60, 1.0, smooth(0.0, 0.9, high)) * (0.88 + 0.12 * n[:, 1])
        hold = 1 - 0.10 * np.clip((high - 0.5) / 1.2, 0, 1) - 0.30 * np.clip((high - 1.75) / 0.3, 0, 1)
        r = turn("y", yaw)
        s.add("pl_guest", q @ r.T + (x, -SEAT if sits else 0.0, z), n @ r.T, uv, np.stack([shade, 0 * shade + 0.92, 0 * shade], -1), t, hold)


def smooth(a, b, x):
    k = np.clip((x - a) / (b - a), 0, 1)
    return k * k * (3 - 2 * k)


# who, clip, moment (0 to 1), x, z, yaw. All stand or sit in one line, so that they fit on a step
GROUPS = dict(
    a=(("crowd07", "cheer_1", 0.35, -0.74, 0.02, 6), ("crowd11", "f_cheer_1", 0.5, 0.0, -0.04, -4), ("crowd14", "clap_1", 0.3, 0.70, 0.03, -10)),
    b=(("crowd06", "talk_1", 0.4, -0.66, 0.0, 34), ("crowd13", "f_idle_1", 0.2, 0.02, 0.05, -24), ("crowd08", "idle_3", 0.6, 0.74, -0.02, -8)),
    c=(("crowd12", "f_clap_1", 0.4, -0.70, 0.0, 8), ("crowd08", "fistpump_1", 0.45, 0.02, 0.0, 0), ("crowd10", "f_idle_3", 0.5, 0.68, 0.04, -14)),
    d=(("crowd14", "phone_1", 0.5, -0.72, 0.03, 4), ("crowd06", "cheer_4", 0.4, 0.0, -0.03, 2), ("crowd12", "f_cheer_2", 0.55, 0.76, 0.0, -6)),
    e=(("crowd10", "f_sit_1", 0.3, -0.62, 0.0, 8), ("crowd07", "sit_1", 0.5, 0.04, 0.02, -3), ("crowd13", "f_sit_1", 0.8, 0.66, 0.0, -12)),
    g=(("crowd10", "f_idle_2", 0.4, -0.66, 0.0, 10), ("crowd06", "idle_4", 0.5, 0.70, 0.02, -12)),  # they sell the food
    f=(("crowd08", "sit_2", 0.4, -0.58, 0.0, 14), ("crowd11", "f_sit_1", 0.6, 0.02, 0.0, 2), ("crowd14", "sit_3", 0.5, 0.72, 0.01, -9)),
)


def guests():
    for name, people in GROUPS.items():
        s = Sheet("guests_" + name)
        for one in people:
            guest(s, *one)
        s.save()


MODELS = {"guests": guests}
