"""Faces that move: lips that close, teeth that show but never come through the skin, eyelids that meet. For the six who talk.

Lips, teeth and lids are set at original avatar size; shade and normals follow once a person has been stretched. Places are fractions of the head picture, which all avatars share.
"""
import numpy as np
from scipy.spatial import cKDTree

import mesh as mx
from dfio import DELTA

LIPS, TEETH = (0.500, 0.403), (0.15, 0.78, 0.84)       # middle of the mouth; and the rows of teeth: left of this, between these heights
UPPER_LID, LOWER_LID = ((0.5584, 0.2740), (0.5703, 0.2741), (0.5783, 0.2752)), ((0.5622, 0.2928), (0.5718, 0.2943), (0.5805, 0.2948))      # edges that must meet when his left eye closes


def follow_jaw(m):
    """How far each point goes down with the jaw: 1 for the lower lip and lower teeth, 0 for the upper ones."""
    d = m.morphs["AK_25_JawOpen"]; k = np.zeros(len(m.verts)); k[d["vertex"]] = -d["dpos"][:, 1]; return k

def rows(m):
    """Point numbers of the upper and the lower row of teeth."""
    T = mx.tris(m, "_head").astype(int); lab = mx.islands(m, "_head"); k = follow_jaw(m); up, low = [], []
    for i in range(1, lab.max() + 1):
        ids = np.unique(T[lab == i]); uv = m.verts["uv"][ids]; x, y = uv.mean(0)
        if x < TEETH[0] and TEETH[1] < y < TEETH[2] and np.ptp(uv[:, 1]) > 0.12: (low if k[ids].mean() > 0.004 else up).append(ids)
    return np.sort(np.concatenate(up)), np.sort(np.concatenate(low))

def rim(m):
    """The edge of the lips: where the skin of the face ends and the inside of the mouth begins."""
    T = mx.tris(m, "_head").astype(int); T = T[mx.islands(m, "_head") == 0]; w = mx.weld(m.verts["pos"]); e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); _, inv, n = np.unique(np.sort(w[e], 1), axis=0, return_inverse=True, return_counts=True); ids = np.unique(e[n[inv.ravel()] == 1]); uv = m.verts["uv"][ids]
    return ids[(np.abs(uv[:, 0] - LIPS[0]) < 0.08) & (np.abs(uv[:, 1] - LIPS[1]) < 0.04)]

def close_lips(m, lower=0.0007, upper=0.0004, reach=0.0045):
    """The avatars rest with their lips a hair apart. Let them touch, so that no teeth shine through a closed mouth."""
    edge = rim(m); p = m.verts["pos"].astype(float); k = follow_jaw(m); k = k / np.percentile(k[edge], 90); side = np.clip((k - 0.16) / 0.08, -1, 1)     # -1 upper lip, 0 the corner of the mouth, 1 lower lip
    ids = np.setdiff1d(np.unique(mx.tris(m, "_head").astype(int)), np.concatenate(rows(m))); g = np.exp(-(cKDTree(p[edge]).query(p[ids])[0] / reach) ** 2); p[ids, 1] += g * np.where(side[ids] > 0, side[ids] * lower, side[ids] * upper); mx.move(m, p)

def covered(m, ids, pose):
    """Share of the teeth that the closed lips hide, seen from in front and from all sides of it."""
    from embreex import rtcore_scene as rs
    from embreex.mesh_construction import TriangleMesh
    p = m.verts["pos"].astype(float)
    if pose: d = m.morphs[pose]; p[d["vertex"]] += d["dpos"]
    T = mx.tris(m, "_head").astype(int); scene = rs.EmbreeScene(); TriangleMesh(scene, p[T[mx.islands(m, "_head") == 0]].astype(np.float32)); hit = []
    for a in ((0, 0, 1), (0, 0.4, 1), (0, -0.4, 1), (0.6, 0, 1), (-0.6, 0, 1)): a = np.array(a) / np.linalg.norm(a); hit.append(scene.run((p[ids] + a * 0.0005).astype(np.float32), np.broadcast_to(a, (len(ids), 3)).astype(np.float32), query="DISTANCE") < 0.05)
    return np.mean(hit)

def bring_teeth(m, down=0.0025, forward=0.0025):
    """Teeth sit deep and high in the avatars' mouths and never show. Bring both rows toward the lips and the upper one down to their edge, the front teeth most, as far as closed lips can still hide them.
    Where a face shape draws the lips tight over a tooth (E, F), that tooth slides back inside that shape."""
    up, low = rows(m); both = np.concatenate([up, low]); home = m.verts["pos"][both].copy(); poses = (None, "AA_VI_01_PP"); before = [covered(m, both, q) for q in poses]; side = np.abs(home[:, 0] - home[:, 0].mean())
    step = np.zeros((len(both), 3)); step[:, 2] = forward; step[: len(up), 1] = -down; step *= 1 - 0.5 * mx.smooth(0.006, 0.016, side)[:, None]
    for f in np.linspace(1, 0, 11):
        m.verts["pos"][both] = home + step * f
        if all(covered(m, both, q) >= b - 0.002 for q, b in zip(poses, before)): break
    for name, d in m.morphs.items():
        full = np.zeros((len(m.verts), 3)); full[d["vertex"]] = d["dpos"]
        if any([tuck(m, ids, full) for ids in (up, low)]): m.morphs[name] = mx.sparse(full)
    return f

def softer_vowels(m, shapes=(("AA_VI_10_aa", 0.72), ("AA_VI_13_O", 0.82), ("AA_VI_11_E", 0.90))):
    """The avatars shout every open vowel. People who only talk open the mouth about three quarters as far. Call before Person.finish, which fits the teeth to the shapes."""
    for name, k in shapes: m.morphs[name]["dpos"] *= k

def expressive(m, gains=(("BrowDown", 1.9), ("NoseSneer", 1.9), ("CheekSquint", 1.6), ("MouthSmile", 2.0), ("MouthStretch", 1.4), ("EyeSquint", 1.25))):
    """The avatars' feelings are timid: a full smile lifts the corners of the mouth by 4 mm, pain looks like sleep. Let these shapes go as far as in a real face. Call after Person.settle and before Person.finish."""
    for name, d in m.morphs.items():
        for part, k in gains:
            if part in name: d["dpos"] *= k

def skin_of(m, p):
    """The skin of the face alone, with all points at p, ready to be looked through."""
    from embreex import rtcore_scene as rs
    from embreex.mesh_construction import TriangleMesh
    T = mx.tris(m, "_head").astype(int); scene = rs.EmbreeScene(); TriangleMesh(scene, p[T[mx.islands(m, "_head") == 0]].astype(np.float32)); return scene

def coming_through(m, ids, p, skin, margin=0.0008, thick=0.008):
    """Which teeth of a row stick out through the skin? Looks from just outside each corner and each small face of a tooth toward the middle of the mouth: no skin may lie there.
    Gives the points in question (numbers within ids) and the way into the mouth for every point of the row."""
    T = mx.tris(m, "_head").astype(int); t = np.searchsorted(ids, T[np.isin(T, ids).all(1)]); r = p[ids]; q = np.concatenate([r, r[t].mean(1)]); a = np.append(r.mean(0)[:2], r[:, 2].min()) - q; a = mx.unit(a * (1, 0.2, 1))
    bad = skin.run((q - a * margin).astype(np.float32), a.astype(np.float32), query="DISTANCE") < thick; return np.union1d(np.nonzero(bad[: len(ids)])[0], t[bad[len(ids):]]).astype(int), a[: len(ids)] * (1, 0, 1)

def tuck(m, ids, full, step=0.0003, width=0.008, margin=0.0016):
    """Draw teeth that would come through the skin in this shape (full: how it moves every point) back into the mouth, their neighbours a little less. Says whether there were any.
    margin: how far under the skin they must stay; the phone's face has fewer corners and lies up to a millimetre deeper."""
    rest = m.verts["pos"].astype(float); x = rest[ids, 0]; found = False
    for k in (0.4, 0.55, 0.7, 0.85, 1):                                            # a shape is often only half there
        skin = skin_of(m, rest + full * k)
        for _ in range(40):
            bad, inward = coming_through(m, ids, rest + full * k, skin, margin)
            if not len(bad): break
            full[ids] += inward * (step / k * np.exp(-(np.abs(x[:, None] - x[bad]).min(1) / width) ** 2))[:, None]; found = True
    return found

def light_mouth(m, inside):
    """Teeth and tongue are only seen when the mouth is open, so they must not keep the darkness of a closed one; the back of the mouth stays dark. inside: the points in question."""
    z = m.verts["pos"][inside][:, 2]; deep = np.ptp(z); m.verts["color"][inside, 0] = np.maximum(m.verts["color"][inside, 0], 100 + 105 * mx.smooth(deep * 0.35, deep * 0.95, z - z.min()))

def lid_edges(m, right):
    """Points on the edge of the upper lid, from the nose outward, and the points of the lower lid that they must reach."""
    face = np.unique(mx.tris(m, "_head").astype(int)[mx.islands(m, "_head") == 0]); uv = m.verts["uv"][face]; find = lambda q: face[np.argmin(np.hypot(uv[:, 0] - (1 - q[0] if right else q[0]), uv[:, 1] - q[1]))]
    return [find(q) for q in UPPER_LID], [find(q) for q in LOWER_LID]

def close_eyes(m, overlap=0.0004):
    """A blink of the avatars leaves a slit through which the eye shines. Let the upper lid come all the way down."""
    p = m.verts["pos"].astype(float)
    for name, d in m.morphs.items():
        if "EyeBlink" not in name: continue
        top, low = lid_edges(m, "Right" in name); fall = np.zeros(len(p)); fall[d["vertex"]] = -d["dpos"][:, 1]
        d["dpos"] *= np.interp(np.abs(p[d["vertex"], 0]), np.abs(p[top, 0]), np.maximum(1, (p[top, 1] - p[low, 1] + overlap) / np.maximum(fall[top], 1e-3)))[:, None]

def turn_normals(m, least=0.03):
    """Light has to follow a face that moves: keep with every shape how far it turns the skin."""
    ids = np.unique(mx.tris(m, "_head").astype(int)); rest = mx.smooth_normals(m)[ids]
    for name, d in m.morphs.items():
        go, turn = np.zeros((2, len(m.verts), 3)); go[d["vertex"]] = d["dpos"]; turn[ids] = mx.smooth_normals(m, m.verts["pos"] + go)[ids] - rest; turn[np.linalg.norm(turn, axis=1) < least] = 0
        i = np.nonzero(np.any(go != 0, axis=1) | np.any(turn != 0, axis=1))[0]; m.morphs[name] = d = np.zeros(len(i), DELTA); d["vertex"], d["dpos"], d["dnrm"] = i, go[i], turn[i]

def light_lids(m):
    """At rest the upper lid is folded away in the dark and looks down. It must not bring that along when it closes: lift the shade, and let it face the way it will when closed. Call after turn_normals."""
    n = m.verts["normal"]
    for name, d in m.morphs.items():
        if "EyeBlink" not in name: continue
        i = d["vertex"]; p = m.verts["pos"].astype(float); p[i] += d["dpos"]; shut = mx.smooth_normals(m, p)[i]; k = np.linalg.norm(d["dpos"], axis=1); k /= k.max()
        n[i] = mx.unit(n[i] + (shut - n[i]) * mx.smooth(0.15, 0.5, k)[:, None]); lid = k > 0.15; d["dnrm"][lid] = (shut - n[i])[lid]; up = i[k > 0.3]; m.verts["color"][up, 0] = np.maximum(m.verts["color"][up, 0], 225)

def faults(m):
    """For check.py, on a finished person: face shapes in which a tooth comes through the skin or an eye stays open."""
    bad = []; rest = m.verts["pos"].astype(float); teeth = rows(m)
    for name, d in m.morphs.items():
        go = np.zeros((len(rest), 3)); go[d["vertex"]] = d["dpos"]
        bad += [f"teeth through the skin in {name} at {k}" for k in (0.4, 0.7, 1.0) for skin in [skin_of(m, rest + go * k)] if any(len(coming_through(m, ids, rest + go * k, skin, margin=0)[0]) for ids in teeth)]
        if "EyeBlink" in name: top, low = lid_edges(m, "Right" in name); bad += [f"{name} leaves the eye open"] * bool(np.any((rest + go)[top, 1] > rest[low, 1]))
    return bad
