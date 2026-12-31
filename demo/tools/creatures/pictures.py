"""The pictures of a creature: which part of the skin goes where on which sheet, and what every dot of a sheet shows (colour, normal, occlusion / roughness / bare skin, glow)."""
import os

import cv2
import numpy as np

import bake as bk
import flat
import surface as sf
from body import dfio


class Dots:
    """All the painter needs to know about each dot of a picture."""


def layout(c, b, f, v, t, pieces, say):
    """Which triangles go on which sheet, and where. For each sheet a list of (piece or None for the skin, old point of each new corner, triangles, uv)."""
    names = sorted({x for x in f.bone if x}); near = f.nearest(v[t].mean(1), names); bone = np.array(names)[near.argmin(1)]; where = c.sheets(b, v[t].mean(1), bone); out = {}; count = getattr(c, "PATCHES", {})
    for s in dict.fromkeys(list(np.unique(where)) + [p.sheet for p in pieces]):
        mine = t[where == s]; groups = []
        if len(mine): used, back = np.unique(mine, return_inverse=True); old, tri, uv, _ = flat.lay(v[used], back.reshape(-1, 3), count.get(s, 120 if s == "body" else 60)); groups.append((None, used[old], tri, uv, np.arange(len(old))))
        for p in (p for p in pieces if p.sheet == s): old, tri, uv, same = flat.charts(p.v, p.f, *p.copies); groups.append((p, old, tri, uv * p.size, same))
        # everything that has a place of its own is packed; copies then take the place of their first
        base = np.cumsum([0] + [len(g[1]) for g in groups]); T, U, S = (np.concatenate([g[i] + (0 if i == 3 else base[j]) for j, g in enumerate(groups)]) for i in (2, 3, 4))
        own = T[S[T[:, 0]] == T[:, 0]]; used, own = np.unique(own, return_inverse=True); own = own.reshape(-1, 3); lab = flat.islands(own, len(used)); put = np.zeros_like(U); put[used], share = flat.pack(U[used], own, lab); put = put[S]
        out[s] = [(g[0], g[1], g[2], put[base[j]:base[j + 1]]) for j, g in enumerate(groups)]; say(f"sheet {s}: {lab.max() + 1} islands, {100 * share:.0f}% used")
    return out


def slopes(sheet, height, scale):
    """Tangent normals from a height picture (metres); scale: metres per dot."""
    H = sheet.picture(height.astype(np.float32)); gx = cv2.Sobel(H, cv2.CV_32F, 1, 0, scale=0.125)[sheet.on] / scale; gy = cv2.Sobel(H, cv2.CV_32F, 0, 1, scale=0.125)[sheet.on] / scale; return bk.unit(np.stack([-gx, gy, np.ones_like(gx)], 1))


def _all(x, at, n): o = np.zeros(n); o[at] = x; return o


def paint(c, b, f, name, groups, v, vn, shade, size, out, say):
    """One set of pictures."""
    x = [v[old] if p is None else p.v[old] for p, old, _, _ in groups]; n0 = [vn[old] if p is None else sf.normals(p.v, p.f)[old] for p, old, _, _ in groups]; base = np.cumsum([0] + [len(q) for q in x])
    verts, nrm, uv = np.concatenate(x), np.concatenate(n0), np.concatenate([g[3] for g in groups]); faces = np.concatenate([g[2] + base[i] for i, g in enumerate(groups)]); kind = np.concatenate([np.full(len(g[2]), i) for i, g in enumerate(groups)])
    m = dfio.Mesh(); m.verts = dfio.make_verts(verts, nrm, uv); m.indices = faces.reshape(-1).astype("<u4"); dfio.fix_tangents(m); tan = m.verts["tangent"].astype(float)
    sheet = bk.Sheet(uv, faces, size); who = kind[sheet.tri]; n = len(who); P, nn = sheet.spread(verts), bk.unit(sheet.spread(nrm)); real = np.linalg.norm(np.cross(verts[faces[:, 1]] - verts[faces[:, 0]], verts[faces[:, 2]] - verts[faces[:, 0]]), axis=1); scale = (np.sqrt(real / np.maximum(np.abs(flat.twice(uv, faces)), 1e-12)) / size)[sheet.tri]
    col, rough, bare, glow, bump = np.zeros((n, 3)), np.ones(n), np.zeros(n), np.zeros((n, 3)), np.tile([0, 0, 1.0], (n, 1)); stand = P.copy()
    skin = np.flatnonzero(who == 0) if groups[0][0] is None else np.zeros(0, int)
    if len(skin):
        k = Dots(); k.name, k.sheet, k.body, k.field, k.n = name, sheet, b, f, nn[skin]; k.p, k.N, k.M, k.own, info = bk.settle(f, lambda p, M, o: c.relief(f, p, M, o, True), P[skin], nn[skin]); k.__dict__.update(info); stand[skin] = k.p; say(f"{name}: {n} dots, details in place")
    # how open every place is, seen from where the detailed skin really is
    ao = bk.slow(sheet, lambda i: shade.open(stand[i], nn[i], 0.22, 32, 0.006), 4 if size > 1024 else 2); say(f"{name}: light worked out")
    if len(skin):
        k.ao = ao[skin]
        k.part = lambda q: k.M[:, c.PARTS.index(q)]; k.blur = lambda q, dots: sheet.blur(_all(q, skin, n), dots * size / 1024)[skin]; o = c.paint(k); col[skin], rough[skin] = o["colour"], o["rough"]; bare[skin] = o.get("bare", 0); glow[skin] = o.get("glow", 0); ao[skin] = o.get("ao", k.ao)
        N = nn.copy(); N[skin] = k.N; bump[skin] = bk.flat_normals(sheet, N, nrm, tan)[skin]
        if "height" in o: bump[skin] = bk.unit(bump[skin] + slopes(sheet, _all(o["height"], skin, n), scale)[skin] * [1, 1, 0])
    for i, (p, old, _, _) in enumerate(groups):
        if p is None: continue
        d = np.flatnonzero(who == i); A = np.zeros((len(verts), p.a.shape[1])); A[base[i]:base[i + 1]] = p.a[old]; o = p.look(P[d], nn[d], sheet.spread(A)[d], *(shade.rims(P[d], nn[d]) if p.close else ())); col[d], rough[d] = o["colour"], o["rough"]; bare[d] = o.get("bare", 0); glow[d] = o.get("glow", 0); ao[d] = np.minimum(ao[d] * o.get("ao", 1), 1)
        if "height" in o: bump[d] = slopes(sheet, _all(o["height"], d, n), scale)[d]
    path = os.path.join(out, "characters", f"{c.ID}_{name}"); bk.save(path + ".jpg", sheet.picture(col), 86); bk.save(path + "_n.jpg", sheet.picture(bump) * .5 + .5, 78); bk.save(path + "_orm.jpg", sheet.picture(np.stack([ao, rough, bare], 1)), 80)
    if glow.max() > .01: bk.save(path + "_glow.jpg", cv2.resize(sheet.picture(glow), (size // 2, size // 2), interpolation=cv2.INTER_AREA), 86)
    say(f"{name}: painted")
