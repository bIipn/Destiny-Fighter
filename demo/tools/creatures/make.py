"""Build one creature from its description:  python make.py tizon [--size 2048] [--step 0.005] [--tris 34000] [--from sculpt|low|paint|save] [--out folder]
Sculpts it, cuts it down, lays it flat, paints it, hangs it on the bones, and writes <id>.dfm, its pictures, its .rig and its lines in creatures.txt."""
import argparse
import importlib
import os
import time

import numpy as np

import bake as bk
import dfio
import surface as sf
import weigh
from body import ROOT

WORK = os.environ.get("CREATURE_WORK", "/tmp/creatures"); T0 = time.time()


def say(*a): print(f"{time.time() - T0:6.1f} s ", *a, flush=True)


class Dots:
    """All the painter needs to know about each dot of a picture."""


def sculpt(c, a, b, f, d):
    def shape(p): e, M, own = f(p); return e - c.relief(f, p, M, np.maximum(own, 0), False)[0]
    lo, hi = f.box(0.03); v, t = sf.skin(shape, lo, hi, a.step); v, t = sf.biggest(v, t, getattr(c, "CRUMBS", 0.0)); np.savez(d + "/high.npz", v=v.astype(np.float32), f=t.astype(np.int32)); say(len(f.rows), "shapes,", len(t), "triangles"); return v, t


def cut(c, a, b, v, t, d):
    v, t = sf.fewer(v, t, a.tris, c.care(b, v) if hasattr(c, "care") else None); v, t = sf.biggest(v, t, getattr(c, "CRUMBS", 0.0)); np.savez(d + "/low.npz", v=v, f=t); say("cut down to", len(t), "triangles,", len(v), "points"); return v, t


def layout(c, b, f, v, t, pieces, size):
    """Which triangles go on which picture, and where."""
    names = sorted({x for x in f.bone if x}); near = f.nearest(v[t].mean(1), names); bone = np.array(names)[near.argmin(1)]; where = c.sheets(b, v[t].mean(1), bone); out = {}
    for s in dict.fromkeys(list(np.unique(where)) + [p.sheet for p in pieces]):
        mine = t[where == s]; used, back = np.unique(mine, return_inverse=True); groups = [(None, used, back.reshape(-1, 3), v[used], 1.0)] if len(mine) else []; groups += [(p, None, p.f, p.v, p.size) for p in pieces if p.sheet == s]; flat, charts, use = bk.unwrap([(g[3] * g[4], g[2]) for g in groups], 5, min(size, 1024)); out[s] = [(g[0], g[1], *flat[i]) for i, g in enumerate(groups)]; say(f"sheet {s}: {charts} islands, {100 * use:.0f}% used")
    return out


def slopes(sheet, height, scale):
    """Tangent normals from a height picture (metres); scale: metres per dot."""
    import cv2
    H = sheet.picture(height.astype(np.float32)); gx = cv2.Sobel(H, cv2.CV_32F, 1, 0, scale=0.125)[sheet.on] / scale; gy = cv2.Sobel(H, cv2.CV_32F, 0, 1, scale=0.125)[sheet.on] / scale; return bk.unit(np.stack([-gx, gy, np.ones_like(gx)], 1))


def paint(c, a, b, f, name, groups, v, vn, shade, size):
    """One picture set: colour, normals, occlusion/roughness/bare skin, glow."""
    verts, uv, faces, kind, base = [], [], [], [], 0
    for i, (p, used, old, t, u) in enumerate(groups): x = v[used][old] if p is None else p.v[old]; verts.append(x); uv.append(u); faces.append(t + base); kind.append(np.full(len(t), i)); base += len(x)
    verts, uv, faces, kind = map(np.concatenate, (verts, uv, faces, kind)); nrm = np.concatenate([vn[used][old] if p is None else sf.normals(p.v, p.f)[old] for p, used, old, t, u in groups]); m = dfio.Mesh(); m.verts = dfio.make_verts(verts, nrm, uv); m.indices = faces.reshape(-1).astype("<u4"); dfio.fix_tangents(m); tan = m.verts["tangent"].astype(float)
    sheet = bk.Sheet(uv, faces, size); who = kind[sheet.tri]; n = len(who); P, nn = sheet.spread(verts), bk.unit(sheet.spread(nrm)); e1, e2 = verts[faces[:, 1]] - verts[faces[:, 0]], verts[faces[:, 2]] - verts[faces[:, 0]]; d1, d2 = uv[faces[:, 1]] - uv[faces[:, 0]], uv[faces[:, 2]] - uv[faces[:, 0]]; scale = (np.sqrt(np.linalg.norm(np.cross(e1, e2), axis=1) / np.maximum(np.abs(d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]), 1e-12)) / size)[sheet.tri]
    col, rough, bare, glow, flat = np.zeros((n, 3)), np.ones(n), np.zeros(n), np.zeros((n, 3)), np.tile([0, 0, 1.0], (n, 1)); ao = bk.slow(sheet, lambda i: shade.open(P[i], nn[i], 0.22, 32), 4 if size > 1024 else 2); say(f"{name}: {n} dots, light worked out")
    skin = np.flatnonzero(who == 0) if groups[0][0] is None else np.zeros(0, int)
    if len(skin):
        k = Dots(); k.name, k.sheet, k.body, k.field, k.who, k.n, k.ao = name, sheet, b, f, skin, nn[skin], ao[skin]; k.p, k.N, k.M, k.own, info = bk.settle(f, lambda p, M, o: c.relief(f, p, M, o, True), P[skin], nn[skin]); k.__dict__.update(info); k.part = lambda q, k=k: k.M[:, c.PARTS.index(q)]; say(f"{name}: details in place"); full = lambda x: _full(x, skin, n); k.blur = lambda x, dots, full=full: sheet.blur(full(x), dots)[skin]  # noqa: E731
        o = c.paint(k); col[skin], rough[skin] = o["colour"], o["rough"]; bare[skin] = o.get("bare", 0); glow[skin] = o.get("glow", 0); tn = np.zeros((n, 3)); tn[:, 2] = 1; N = nn.copy(); N[skin] = k.N; tn = bk.flat_normals(sheet, N, nrm, tan); flat[skin] = tn[skin]; ao[skin] = o.get("ao", k.ao)
        if "height" in o: flat[skin] = bk.unit(flat[skin] + slopes(sheet, full(o["height"]), scale)[skin] * [1, 1, 0])
    at = 0
    for i, (p, used, old, t, u) in enumerate(groups):
        if p is None: at += len(old); continue
        d = np.flatnonzero(who == i); A = np.zeros((len(verts), p.a.shape[1])); A[at:at + len(old)] = p.a[old]; at += len(old); o = p.look(P[d], nn[d], sheet.spread(A)[d]); col[d], rough[d] = o["colour"], o["rough"]; bare[d] = o.get("bare", 0); glow[d] = o.get("glow", 0); ao[d] = np.minimum(ao[d] * o.get("ao", 1), 1)
        if "height" in o: h = np.zeros(n); h[d] = o["height"]; flat[d] = slopes(sheet, h, scale)[d]
    base_ = os.path.join(a.out, "characters", f"{c.ID}_{name}"); bk.save(base_ + ".jpg", sheet.picture(col), 88); bk.save(base_ + "_n.jpg", sheet.picture(flat) * .5 + .5, 86); bk.save(base_ + "_orm.jpg", sheet.picture(np.stack([ao, rough, bare], 1)), 86)
    if glow.max() > .01: import cv2; g = sheet.picture(glow); bk.save(base_ + "_glow.jpg", cv2.resize(g, (size // 2, size // 2), interpolation=cv2.INTER_AREA), 88)
    say(f"{name}: painted"); return verts, nrm, uv, faces, who


def _full(x, at, n): o = np.zeros(n); o[at] = x; return o


def assemble(c, a, b, f, v, t, pieces, sheets):
    """The model: all points in one list, hung on their bones, with the face shapes."""
    m = b.mesh(); w, extra = weigh.bind(f, v, t, **getattr(c, "BIND", {})); jaw = extra.get("jaw", np.zeros(len(v))); pos, wts, jaws, tags = [], [], [], []
    for s, groups in sheets.items():
        first = len(m.indices)
        for p, used, old, faces, uv in groups:
            if p is None: x, y, j, g = v[used][old], w[used][old], jaw[used][old], np.full(len(old), "skin", object)
            else: x = p.v[old]; y = np.zeros((len(x), 81)) if isinstance(p.bone, str) else p.bone[old]; j = np.full(len(x), float(p.jaw)); g = np.full(len(x), p.tag or p.name, object); isinstance(p.bone, str) and y.__setitem__((slice(None), dfio.B[p.bone]), 1.0)
            q = dfio.make_verts(x, None, uv); weigh.pack(q, y); base = len(m.verts); m.verts = np.concatenate([m.verts, q]) if base else q; m.indices = np.concatenate([m.indices, (faces.reshape(-1) + base).astype("<u4")]).astype("<u4"); pos.append(x); jaws.append(j); tags.append(g); wts.append(y)
        m.subs.append([f"{c.ID}_{s}", first, len(m.indices) - first])
    pos, jaws, tags = np.concatenate(pos), np.concatenate(jaws), np.concatenate(tags); rest = c.rest(b, pos, jaws) if hasattr(c, "rest") else pos; m.verts["pos"] = rest; key = np.unique(np.round(pos * 1e5).astype(np.int64), axis=0, return_inverse=True)[1].reshape(-1); tri = m.indices.reshape(-1, 3).astype(np.int64); fn = np.cross(rest[tri[:, 1]] - rest[tri[:, 0]], rest[tri[:, 2]] - rest[tri[:, 0]]); acc = np.zeros((key.max() + 1, 3))
    for i in range(3): np.add.at(acc, key[tri[:, i]], fn)
    m.verts["normal"] = bk.unit(acc[key]); dfio.fix_tangents(m); m.verts["color"] = [255, 0, 0, 255]
    for n, d in (c.shapes(b, pos, rest, jaws, tags) if hasattr(c, "shapes") else {}).items():
        i = np.flatnonzero(np.abs(d).max(1) > 5e-5); r = np.zeros(len(i), dfio.DELTA); r["vertex"], r["dpos"] = i, d[i]; m.morphs[n] = r
    if hasattr(c, "finish"): c.finish(b, m, tags)
    return m


def write(c, a, m, b):
    path = os.path.join(a.out, "characters", c.ID + ".dfm"); m.save(path + ".part"); os.replace(path + ".part", path); rig = getattr(c, "RIG", ""); r = path[:-3] + "rig"
    if rig: open(r + ".part", "w").write(rig); os.replace(r + ".part", r)
    mats = os.path.join(a.out, "materials/creatures.txt"); old = open(mats).read().splitlines() if os.path.exists(mats) else ["# The beasts of Versus mode. Written by tools/creatures/make.py. ORM: red occlusion, green roughness, blue bare skin."]; keep = [x for x in old if not x.startswith(c.ID + "_")]
    for s, _, _ in m.subs:
        n = s[len(c.ID) + 1:]; g = f" emissive=characters/{s}_glow.jpg" if os.path.exists(os.path.join(a.out, f"characters/{s}_glow.jpg")) else ""; keep.append(f"{s} albedo=characters/{s}.jpg normal=characters/{s}_n.jpg orm=characters/{s}_orm.jpg{g} {c.MATERIAL.get(n, 'metal=0 flags=char')}" if n not in getattr(c, "CARDS", {}) else f"{s} {c.CARDS[n]}")
    os.makedirs(os.path.dirname(mats), exist_ok=True); open(mats + ".part", "w").write("\n".join(keep) + "\n"); os.replace(mats + ".part", mats); say(path, len(m.verts), "points", len(m.indices) // 3, "triangles", [x[0] for x in m.subs], len(m.morphs), "shapes")


def main():
    p = argparse.ArgumentParser(); p.add_argument("id"); p.add_argument("--size", type=int, default=1024); p.add_argument("--step", type=float, default=0.006); p.add_argument("--tris", type=int, default=32000); p.add_argument("--from", dest="start", default="sculpt", choices=["sculpt", "low", "paint", "save"]); p.add_argument("--out", default=os.path.join(WORK, "out")); a = p.parse_args()
    c = importlib.import_module(a.id); d = os.path.join(WORK, a.id); [os.makedirs(x, exist_ok=True) for x in (d, a.out + "/characters", a.out + "/materials")]; b = c.bones(); f = c.sculpt(b); order = ["sculpt", "low", "paint", "save"].index(a.start)
    if order < 1: hv, ht = sculpt(c, a, b, f, d)
    else: z = np.load(d + "/high.npz"); hv, ht = z["v"].astype(float), z["f"].astype(np.int64)
    if order < 2: v, t = cut(c, a, b, hv, ht, d)
    else: z = np.load(d + "/low.npz"); v, t = z["v"], z["f"]
    pieces = c.pieces(b, f); vn = sf.normals(v, t); parts_ = [(hv, ht)] + [(q.v, q.f) for q in pieces]; k = np.cumsum([0] + [len(x[0]) for x in parts_])
    import pickle
    if order < 3:
        sheets = layout(c, b, f, v, t, pieces, a.size); pickle.dump({s: [(None if g[0] is None else g[0].name, *g[1:]) for g in gs] for s, gs in sheets.items()}, open(d + "/layout.pkl", "wb")); shade = bk.Shade(np.concatenate([x[0] for x in parts_]), np.concatenate([x[1] + k[i] for i, x in enumerate(parts_)]))
        for s, groups in sheets.items(): paint(c, a, b, f, s, groups, v, vn, shade, int(a.size * getattr(c, "SCALE", {}).get(s, 1)))
    else: by = {q.name: q for q in pieces}; sheets = {s: [(None if g[0] is None else by[g[0]], *g[1:]) for g in gs] for s, gs in pickle.load(open(d + "/layout.pkl", "rb")).items()}
    write(c, a, assemble(c, a, b, f, v, t, pieces, sheets), b)


if __name__ == "__main__": main()
