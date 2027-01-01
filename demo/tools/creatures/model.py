"""The finished model: all points in one list, hung on their bones, with the face shapes and the coat, and the files the game reads."""
import os

import numpy as np
from scipy.spatial import cKDTree

import bake as bk
import fur
import weigh
from body import dfio


def assemble(c, b, f, v, t, pieces, sheets, coat):
    """pieces and sheets as in pictures.layout; coat: groups of strips from the creature's coat(), or nothing."""
    m = b.mesh(); w, extra = weigh.bind(f, v, t, **getattr(c, "BIND", {})); jaw = extra.get("jaw", np.zeros(len(v))); pos, wts, jaws, tags = [], [], [], []
    for s, groups in sheets.items():
        first = len(m.indices)
        for p, old, faces, uv in groups:
            if p is None: x, y, j, g = v[old], w[old], jaw[old], np.full(len(old), "skin", object)
            else:
                x = p.v[old]; j = np.broadcast_to(np.asarray(p.jaw, float), (len(p.v),))[old]; g = np.full(len(x), p.tag or p.name, object)
                if isinstance(p.bone, str): y = np.zeros((len(x), 81)); y[:, dfio.B[p.bone]] = 1
                else: y = p.bone[old]
            q = dfio.make_verts(x, None, uv); weigh.pack(q, y); base = len(m.verts); m.verts = np.concatenate([m.verts, q]) if base else q; m.indices = np.concatenate([m.indices, (faces.reshape(-1) + base).astype("<u4")]).astype("<u4"); pos.append(x); jaws.append(j); tags.append(g); wts.append(y)
        m.subs.append([f"{c.ID}_{s}", first, len(m.indices) - first])
    pos, wts, jaws, tags = map(np.concatenate, (pos, wts, jaws, tags)); rest = c.rest(b, pos, jaws) if hasattr(c, "rest") else pos; m.verts["pos"] = rest
    # one normal for all corners at the same place, so that no seam shows
    key = np.unique(np.round(pos * 1e5).astype(np.int64), axis=0, return_inverse=True)[1].reshape(-1); tri = m.indices.reshape(-1, 3).astype(np.int64); face = np.cross(rest[tri[:, 1]] - rest[tri[:, 0]], rest[tri[:, 2]] - rest[tri[:, 0]]); acc = np.zeros((key.max() + 1, 3))
    for i in range(3): np.add.at(acc, key[tri[:, i]], face)
    m.verts["normal"] = bk.unit(acc[key]); m.verts["color"] = [255, 0, 0, 255]; shapes = c.shapes(b, pos, rest, jaws, tags) if hasattr(c, "shapes") else {}
    if coat: shapes = _hang(c, b, m, coat, pos, wts, jaws, tags == "skin", shapes)
    dfio.fix_tangents(m)
    for n, d in shapes.items(): i = np.flatnonzero(np.abs(d).max(1) > 5e-5); r = np.zeros(len(i), dfio.DELTA); r["vertex"], r["dpos"] = i, d[i]; m.morphs[n] = r
    if hasattr(c, "finish"): c.finish(b, m, tags)
    return m


def _hang(c, b, m, coat, pos, wts, jaws, skin, shapes):
    """Strips take their bones and the movement of the face from the skin they grow on; the further down the strip, the more from the skin they lie on."""
    ids = np.flatnonzero(skin); tree = cKDTree(pos[ids]); base = len(m.verts); P = np.concatenate([g["p"] for g in coat]); n = len(P); root = np.repeat(np.concatenate([g["root"] for g in coat]), 8, 0); x = P.reshape(-1, 3); x[:, 1] = np.maximum(x[:, 1], .004); t = np.tile(np.repeat([0, .33, .67, 1.0], 2), n)

    def near(p): d, i = tree.query(p, 4); k = 1 / (d + .004); return ids[i], k / k.sum(1, keepdims=True)
    (ri, rk), (ni, nk) = near(root), near(x); take = lambda a: np.einsum("nk,nk...->n...", rk, a[ri]); W = take(wts) * (1 - .6 * t)[:, None] + np.einsum("nk,nkj->nj", nk, wts[ni]) * (.6 * t)[:, None]; J = take(jaws); k = 0
    for g in coat:          # strips with bones of their own: one bone, or one for the root and one for the end
        q = k + 8 * len(g["p"])
        if "bone" in g: one, two = (dfio.B[x] for x in ([g["bone"]] * 2 if isinstance(g["bone"], str) else g["bone"])); W[k:q] = 0; W[k:q, one] = 1 - .5 * t[k:q]; W[k:q, two] += .5 * t[k:q]; J[k:q] = 0
        k = q
    q = dfio.make_verts(c.rest(b, x, J) if hasattr(c, "rest") else x, np.concatenate([g["n"] for g in coat]).reshape(-1, 3), np.concatenate([g["uv"] for g in coat]).reshape(-1, 2)); weigh.pack(q, W); red = np.concatenate([np.tile(np.repeat(g["shade"], 2), len(g["p"])) * np.repeat(g.get("open", np.ones(len(g["p"]))), 8) for g in coat]); soft = np.concatenate([np.tile(np.repeat(g["soft"], 2), len(g["p"])) for g in coat]); q["color"] = np.stack([red * 255, 0 * red, 0 * red, 255 * (1 - soft)], 1).clip(0, 255).astype(np.uint8)
    m.verts = np.concatenate([m.verts, q]); first = len(m.indices); m.indices = np.concatenate([m.indices, fur.triangles(n) + base]).astype("<u4"); m.subs.append([f"{c.ID}_hair", first, len(m.indices) - first]); return {k: np.concatenate([d, take(d)]) for k, d in shapes.items()}


def write(c, m, out, say):
    """The model, the list of its loose parts, and its lines in creatures.txt. Everything is written whole under another name first."""
    path = os.path.join(out, "characters", c.ID + ".dfm"); m.save(path + ".part"); os.replace(path + ".part", path)
    if getattr(c, "RIG", ""): _put(path[:-3] + "rig", c.RIG)
    mats = os.path.join(out, "materials/creatures.txt"); old = open(mats).read().splitlines() if os.path.exists(mats) else ["# The beasts of Versus mode. Written by tools/creatures/make.py. ORM: red occlusion, green roughness, blue bare skin."]; lines = [x for x in old if not x.startswith(c.ID + "_")]
    for s, _, _ in m.subs:
        n = s[len(c.ID) + 1:]; kind, name = s, getattr(c, "PICTURES", {}).get(n, n); s = f"{c.ID}_{name}"; has = lambda end: os.path.exists(os.path.join(out, f"characters/{s}{end}")); glow = f" emissive=characters/{s}_glow.jpg" if has("_glow.jpg") else ""
        if n == "hair": lines.append(f"{s} albedo=characters/{s}.png normal=characters/{s}_n.jpg{glow} {c.HAIR}")
        else: lines.append(f"{kind} albedo=characters/{s}.jpg normal=characters/{s}_n.jpg orm=characters/{s}_orm.jpg{glow} {getattr(c, 'MATERIAL', {}).get(name, 'metal=0 flags=char')}")          # PICTURES: a piece that uses the pictures of another one
    _put(mats, "\n".join(lines) + "\n"); say(path, len(m.verts), "points", len(m.indices) // 3, "triangles", [x[0] for x in m.subs], len(m.morphs), "shapes")


def _put(path, text): open(path + ".part", "w").write(text); os.replace(path + ".part", path)
