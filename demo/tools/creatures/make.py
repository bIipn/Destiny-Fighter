"""Build one creature from its description:  python make.py tizon [--size 2048] [--step 0.005] [--tris 34000] [--from sculpt|low|paint|coat|save] [--out folder]
Sculpts it, cuts it down, lays it flat, paints it, gives it its coat, hangs it on the bones, and writes <id>.dfm, its pictures, its .rig and its lines in creatures.txt. Every stage keeps its result in the work folder, so --from can start in the middle."""
import argparse
import importlib
import os
import pickle
import time

import numpy as np

import bake as bk
import fur
import model
import pictures
import surface as sf

WORK = os.environ.get("CREATURE_WORK", "/tmp/creatures"); STAGES = ["sculpt", "low", "paint", "coat", "save"]; T0 = time.time()


def say(*a): print(f"{time.time() - T0:6.1f} s ", *a, flush=True)


def sculpt(c, f, step):
    """The shape with all its larger detail, as millions of small triangles."""
    def shape(p): e, M, own = f(p); return e - c.relief(f, p, M, np.maximum(own, 0), False)[0]
    lo, hi = f.box(0.03); v, t = sf.skin(shape, lo, hi, step); v, t = sf.biggest(v, t, getattr(c, "CRUMBS", 0.0)); say(len(f.rows), "shapes,", len(t), "triangles"); return v, t


def cut(c, b, v, t, count):
    """The same shape with few triangles, more of them where the creature says it matters."""
    v, t = sf.fewer(v, t, count, c.care(b, v) if hasattr(c, "care") else None); v, t = sf.biggest(v, t, getattr(c, "CRUMBS", 0.0)); say("cut down to", len(t), "triangles,", len(v), "points"); return v, t


def main():
    p = argparse.ArgumentParser(); p.add_argument("id"); p.add_argument("--size", type=int, default=1024); p.add_argument("--step", type=float, default=0.006); p.add_argument("--tris", type=int, default=32000); p.add_argument("--from", dest="start", default="sculpt", choices=STAGES); p.add_argument("--out", default=os.path.join(WORK, "out")); a = p.parse_args(); start = STAGES.index(a.start)
    c = importlib.import_module(a.id); d = os.path.join(WORK, a.id); [os.makedirs(x, exist_ok=True) for x in (d, a.out + "/characters", a.out + "/materials")]; b = c.bones(); f = c.sculpt(b)

    def stage(n, name, work):
        """Do it, or take what was kept last time."""
        path = os.path.join(d, name + ".pkl")
        if start > n: return pickle.load(open(path, "rb"))
        r = work(); pickle.dump(r, open(path, "wb")); return r
    hv, ht = stage(0, "high", lambda: sculpt(c, f, a.step)); v, t = stage(1, "low", lambda: cut(c, b, hv, ht, a.tris)); pieces = c.pieces(b, f); vn = sf.normals(v, t); by = {q.name: q for q in pieces}
    solid = [(hv, ht)] + [(q.v, q.f) for q in pieces]; k = np.cumsum([0] + [len(x[0]) for x in solid]); shade = bk.Shade(np.concatenate([x[0] for x in solid]), np.concatenate([x[1] + k[i] for i, x in enumerate(solid)])) if start < 4 else None
    places = stage(2, "layout", lambda: {s: [(None if g[0] is None else g[0].name, *g[1:]) for g in gs] for s, gs in pictures.layout(c, b, f, v, t, pieces, say).items()}); sheets = {s: [(None if g[0] is None else by[g[0]], *g[1:]) for g in gs] for s, gs in places.items()}
    if start < 3:
        for s, groups in sheets.items(): pictures.paint(c, b, f, s, groups, v, vn, shade, int(a.size * getattr(c, "SCALE", {}).get(s, 1)), a.out, say)

    def coat():
        """The strips, and the picture they carry."""
        gs = c.coat(b, f, v, t, vn)
        for g in gs: g["open"] = .25 + .75 * shade.open(g["root"], g["n"][:, 0, 0], .25, 32, .004)
        size = min(a.size, 1024); col, nrm = fur.locks(size, c.CELLS, c.STYLES); path = os.path.join(a.out, "characters", c.ID + "_hair"); bk.save(path + ".png", col); bk.save(path + "_n.jpg", nrm * .5 + .5, 78); [bk.save(path + "_glow.jpg", c.lit(col), 88)] if hasattr(c, "lit") else None; say("coat:", sum(len(g["p"]) for g in gs), "strips"); return gs
    model.write(c, model.assemble(c, b, f, v, t, pieces, sheets, stage(3, "coat", coat) if hasattr(c, "coat") else None), a.out, say)


if __name__ == "__main__": main()
