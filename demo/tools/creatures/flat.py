"""Laying skin out flat in few, large pieces. The body is split into patches by place and direction, each patch is flattened with as little stretch as possible, and all of them are packed into one square."""
import heapq

import numpy as np
from numba import njit
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import splu

import surface as sf


def beside(f):
    """For every triangle the three it shares an edge with (-1: none)."""
    n = len(f); e = np.sort(np.stack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]], 1).reshape(-1, 2), 1); key = e[:, 0] * (f.max() + 1) + e[:, 1]; order = np.argsort(key, kind="stable"); k = key[order]; same = np.flatnonzero(k[1:] == k[:-1]); out = np.full(3 * n, -1, np.int64); a, b = order[same], order[same + 1]; out[a], out[b] = b // 3, a // 3; return out.reshape(n, 3)


def _grow(seeds, N, C, near, axis, bend):
    """Every triangle goes to the patch it can be reached from most cheaply; leaving the direction of the patch costs a lot."""
    who = np.full(len(N), -1); heap = [(0.0, int(s), i) for i, s in enumerate(seeds)]
    while heap:
        d, t, i = heapq.heappop(heap)
        if who[t] >= 0: continue
        who[t] = i
        for u in near[t]:
            if u >= 0 and who[u] < 0:
                turn = 1 - float(N[u] @ axis[i]); heapq.heappush(heap, (d + float(np.sqrt(((C[u] - C[t]) ** 2).sum())) * (1 + bend * turn ** 2) + (9.0 if turn > .92 else 0.0), u, i))
    return who


def patches(v, f, count, rounds=5, bend=14.0, smooth=25):
    """Split the triangles into about `count` patches that each look one way. Small bumps are ignored."""
    m = sf.neighbours(f, len(v)); s = v
    for _ in range(smooth): s = s * .4 + (m @ s) * .6
    a, b, c = s[f[:, 0]], s[f[:, 1]], s[f[:, 2]]; N = np.cross(b - a, c - a); area = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1); N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-20); C = (a + b + c) / 3; near = beside(f); size = np.sqrt(area.sum() / 2 / count)
    seeds = [int(area.argmax())]; far = np.full(len(f), 1e9)
    for _ in range(count - 1): i = seeds[-1]; far = np.minimum(far, np.linalg.norm(C - C[i], axis=1) + size * 1.2 * (1 - N @ N[i])); seeds.append(int(far.argmax()))
    axis = N[seeds].copy()
    for r in range(rounds):
        who = _grow(seeds, N, C, near, axis, bend)
        for i in range(len(seeds)):
            t = np.flatnonzero(who == i)
            if len(t): x = (N[t] * area[t, None]).sum(0); axis[i] = x / (np.linalg.norm(x) + 1e-12); mid = (C[t] * area[t, None]).sum(0) / area[t].sum(); seeds[i] = int(t[(np.linalg.norm(C[t] - mid, axis=1) + size * (1 - N[t] @ axis[i])).argmin()])
    return _whole(_grow(seeds, N, C, near, axis, bend), near)


def _whole(who, near):
    """Patches in one piece each; crumbs go to the neighbour they touch most."""
    for _ in range(6):
        ok = near >= 0; a = np.repeat(np.arange(len(who)), 3)[ok.ravel()]; b = near[ok]; same = who[a] == who[b]; from scipy.sparse.csgraph import connected_components
        lab = connected_components(coo_matrix((np.ones(same.sum()), (a[same], b[same])), (len(who),) * 2), directed=False)[1]; n = np.bincount(lab); small = n[lab] < 12; who = lab
        if not small.any(): break
        for t in np.flatnonzero(small):
            o = [who[u] for u in near[t] if u >= 0 and not small[u]]
            if o: who[t] = max(set(o), key=o.count)
    return np.unique(who, return_inverse=True)[1]


def flatten(p, t, rounds=6):
    """One patch on the plane: first angles only, then as rigid as it will go."""
    a, b, c = p[t[:, 0]], p[t[:, 1]], p[t[:, 2]]; x = b - a; l = np.linalg.norm(x, axis=1); x = x / np.maximum(l, 1e-12)[:, None]; n = np.cross(x, c - a); two = np.linalg.norm(n, axis=1); y = np.cross(n / np.maximum(two, 1e-20)[:, None], x); X = np.stack([np.zeros((len(t), 2)), np.stack([l, np.zeros(len(t))], 1), np.stack([((c - a) * x).sum(1), ((c - a) * y).sum(1)], 1)], 1); two = np.maximum(two, 1e-10)
    m, k = len(p), len(t); W = np.stack([X[:, 2] - X[:, 1], X[:, 0] - X[:, 2], X[:, 1] - X[:, 0]], 1) / np.sqrt(two)[:, None, None]; r = np.repeat(np.arange(k), 3); j = t.ravel(); wr, wi = W[..., 0].ravel(), W[..., 1].ravel()
    A = coo_matrix((np.r_[wr, -wi, wi, wr], (np.r_[r, r, r + k, r + k], np.r_[j, j + m, j, j + m])), (2 * k, 2 * m)).tocsr(); q = p - p.mean(0); i0 = int((q @ np.linalg.svd(q, full_matrices=False)[2][0]).argmin()); i1 = int((q @ np.linalg.svd(q, full_matrices=False)[2][0]).argmax()); pin = np.array([i0, i1, i0 + m, i1 + m]); val = np.array([0, np.linalg.norm(p[i1] - p[i0]), 0, 0]); free = np.setdiff1d(np.arange(2 * m), pin); B = A[:, free]; uv = np.zeros(2 * m); uv[pin] = val; uv[free] = splu((B.T @ B + 1e-9 * _eye(len(free))).tocsc()).solve(B.T @ -(A[:, pin] @ val)); uv = uv.reshape(2, m).T
    cot = np.stack([((X[:, (i + 1) % 3] - X[:, i]) * (X[:, (i + 2) % 3] - X[:, i])).sum(1) for i in range(3)], 1) / two[:, None]; cot = np.clip(cot, .05, 8)      # weight of the edge opposite each corner
    e = [((i + 1) % 3, (i + 2) % 3) for i in range(3)]; I, J, V = [], [], []
    for i, (u, w) in enumerate(e): I += [t[:, u], t[:, w], t[:, u], t[:, w]]; J += [t[:, w], t[:, u], t[:, u], t[:, w]]; V += [-cot[:, i], -cot[:, i], cot[:, i], cot[:, i]]
    L = coo_matrix((np.concatenate(V), (np.concatenate(I), np.concatenate(J))), (m, m)).tocsr() + 1e-7 * _eye(m); solve = splu(L.tocsc()); best = uv
    for _ in range(rounds):
        S = np.zeros((k, 2, 2))
        for i, (u, w) in enumerate(e): S += cot[:, i, None, None] * np.einsum("ni,nj->nij", uv[t[:, u]] - uv[t[:, w]], X[:, u] - X[:, w])
        th = np.arctan2(S[:, 1, 0] - S[:, 0, 1], S[:, 0, 0] + S[:, 1, 1]); co, si = np.cos(th), np.sin(th); rhs = np.zeros((m, 2))
        for i, (u, w) in enumerate(e): d = X[:, u] - X[:, w]; g = cot[:, i, None] * np.stack([co * d[:, 0] - si * d[:, 1], si * d[:, 0] + co * d[:, 1]], 1); np.add.at(rhs, t[:, u], g); np.add.at(rhs, t[:, w], -g)
        uv = solve.solve(rhs)
        if bad(uv, t) <= bad(best, t) + .004: best = uv
    return best


def twice(uv, t): a, b = uv[t[:, 1]] - uv[t[:, 0]], uv[t[:, 2]] - uv[t[:, 0]]; return a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]        # twice the area of each triangle, with its sign


def _eye(n): from scipy.sparse import identity; return identity(n, format="csr")


def bad(uv, t): a = twice(uv, t); return float((a * np.sign(a.sum()) <= 0).mean())


@njit(cache=True)
def _covered(uv, t, n):
    g = np.zeros((n, n), np.bool_); c = 0
    for k in range(len(t)):
        x0, y0 = uv[t[k, 0]]; x1, y1 = uv[t[k, 1]]; x2, y2 = uv[t[k, 2]]; a = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(a) < 1e-9: continue
        for y in range(max(int(min(y0, y1, y2)), 0), min(int(max(y0, y1, y2)) + 1, n - 1) + 1):
            for x in range(max(int(min(x0, x1, x2)), 0), min(int(max(x0, x1, x2)) + 1, n - 1) + 1):
                u = ((x1 - x) * (y2 - y) - (x2 - x) * (y1 - y)) / a; w = ((x2 - x) * (y0 - y) - (x0 - x) * (y2 - y)) / a
                if u >= 0 and w >= 0 and u + w <= 1 and not g[y, x]: g[y, x] = True; c += 1
    return c


def folded(uv, t):
    """Does the patch lie on itself?"""
    lo, hi = uv.min(0), uv.max(0); s = 180 / (hi - lo).max(); q = (uv - lo) * s + 1; area = np.abs(twice(q, t)).sum() / 2; return _covered(q, t, 184) < area * .955


def lay(v, f, count):
    """The whole skin. Gives for each new corner its old point, the new triangles, uv in metres, and the number of patches."""
    who = patches(v, f, count); todo = [np.flatnonzero(who == i) for i in range(who.max() + 1)]; old, tri, uv, base, n = [], [], [], 0, 0; near = beside(f)
    while todo:
        ids = todo.pop(); used, t = np.unique(f[ids], return_inverse=True); t = t.reshape(-1, 3); p = v[used]; q = flatten(p, t); q = q * np.sqrt(_area3(p, t) / max(np.abs(twice(q, t)).sum(), 1e-12))
        if len(ids) > 16 and (bad(q, t) > .02 or folded(q, t)):        # cut it in two and try again
            c = p[t].mean(1); d = np.linalg.svd(c - c.mean(0), full_matrices=False)[2][0]; side = (c - np.median(c, 0)) @ d > 0
            for s in (side, ~side): part = ids[s]; where = np.full(len(f), -1); where[part] = 0; loc = near[part]; ok = (loc >= 0) & (where[np.maximum(loc, 0)] == 0); back = np.full(len(f), -1); back[part] = np.arange(len(part)); a = np.repeat(np.arange(len(part)), 3)[ok.ravel()]; b = back[loc[ok]]; from scipy.sparse.csgraph import connected_components; lab = connected_components(coo_matrix((np.ones(len(a)), (a, b)), (len(part),) * 2), directed=False)[1]; todo += [part[lab == i] for i in range(lab.max() + 1)] if len(part) else []
            continue
        if twice(q, t).sum() < 0: q = q * [1, -1]
        old.append(used); tri.append(t + base); uv.append(q + [n * 10.0, 0]); base += len(used); n += 1
    return np.concatenate(old), np.concatenate(tri), np.concatenate(uv), n


def _area3(p, t): return np.linalg.norm(np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]]), axis=1).sum()


def charts(v, f, copies=1, kinds=1):
    """Small smooth things (teeth, links, cloth) need no help: the library cuts them up. copies: so many equal things follow each other in v and f; they share the places of the first `kinds` of them.
    Gives for each new corner its old point, the new triangles, uv in metres, and which corner it shares its place with (mostly itself)."""
    import xatlas
    nv, nf = len(v) // copies * min(kinds, copies), len(f) // copies * min(kinds, copies); a = xatlas.Atlas(); c = xatlas.ChartOptions(); c.max_cost = 6; c.normal_deviation_weight = 1.2; c.normal_seam_weight = 1.0; a.add_mesh(v[:nv].astype(np.float32), f[:nf].astype(np.uint32)); a.generate(c, xatlas.PackOptions()); old, t, uv = a[0]; old, t = old.astype(np.int64), t.astype(np.int64); uv = uv * [a.width, a.height]
    a3, a2 = _area3(v[old], t), np.abs(twice(uv, t)).sum(); uv = uv * np.sqrt(a3 / max(a2, 1e-20)); O, T, S = [old], [t], [np.arange(len(old))]; one = len(v) // copies; each = [old // one == k for k in range(min(kinds, copies))]; base = len(old)
    for i in range(min(kinds, copies), copies): k = i % kinds; pick = np.flatnonzero(each[k]); back = np.full(len(old), -1); back[pick] = np.arange(len(pick)); O.append(old[pick] + (i - k) * one); T.append(back[t[each[k][t[:, 0]]]] + base); S.append(pick); base += len(pick)
    S = np.concatenate(S); return np.concatenate(O), np.concatenate(T), uv[S], S


def islands(t, n):
    from scipy.sparse.csgraph import connected_components
    return connected_components(coo_matrix((np.ones(2 * len(t)), (np.r_[t[:, 0], t[:, 1]], np.r_[t[:, 1], t[:, 2]])), (n, n)), directed=False)[1]


# ---------------------------------------------------------------- packing
@njit(cache=True)
def _mark(q, t, w, h):
    """Which cells of a grid a patch touches (looked at three times finer than the grid)."""
    g = np.zeros((h, w), np.bool_)
    for k in range(len(t)):
        x0, y0 = q[t[k, 0]] * 3; x1, y1 = q[t[k, 1]] * 3; x2, y2 = q[t[k, 2]] * 3
        for a, b, c, d in ((x0, y0, x1, y1), (x1, y1, x2, y2), (x2, y2, x0, y0)):
            n = int(max(abs(c - a), abs(d - b))) + 1
            for i in range(n + 1): g[min(int((b + (d - b) * i / n) / 3), h - 1), min(int((a + (c - a) * i / n) / 3), w - 1)] = True
        a = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(a) < 1e-9: continue
        for y in range(int(min(y0, y1, y2)), int(max(y0, y1, y2)) + 2):
            for x in range(int(min(x0, x1, x2)), int(max(x0, x1, x2)) + 2):
                u = ((x1 - x) * (y2 - y) - (x2 - x) * (y1 - y)) / a; v = ((x2 - x) * (y0 - y) - (x0 - x) * (y2 - y)) / a
                if u >= 0 and v >= 0 and u + v <= 1: g[min(y // 3, h - 1), min(x // 3, w - 1)] = True
    return g


@njit(cache=True)
def _fit(full, g, first):
    """The first free place for a patch, row by row."""
    H, W = full.shape; h, w = g.shape; ys, xs = np.nonzero(g); order = np.random.permutation(len(ys)); ys, xs = ys[order], xs[order]
    for y in range(first, H - h + 1):
        for x in range(0, W - w + 1):
            ok = True
            for i in range(len(ys)):
                if full[y + ys[i], x + xs[i]]: ok = False; break
            if ok: return y, x
    return -1, -1


def pack(uv, t, patch, grid=512, pad=1, guess=.84):
    """Put all patches (uv in metres, patch: number of each corner's patch) into one square without touching. Gives uv 0..1 and the share that is used."""
    n = patch.max() + 1; area = np.bincount(patch[t[:, 0]], np.abs(twice(uv, t)) / 2, n); shapes = []
    for i in range(n):
        c = np.flatnonzero(patch == i); q = uv[c]; best = None
        for a in np.radians(np.arange(0, 90, 6)): r = q @ np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]]); s = np.ptp(r, 0); best = (s.prod(), r) if best is None or s.prod() < best[0] else best
        r = best[1] - best[1].min(0); r = r[:, ::-1] * [1, -1] + [0, np.ptp(r[:, 0])] if np.ptp(r[:, 0]) < np.ptp(r[:, 1]) else r; back = np.full(len(uv), -1); back[c] = np.arange(len(c)); shapes.append((c, r, back[t[patch[t[:, 0]] == i]]))
    order = np.argsort([-np.ptp(s[1][:, 1]) * 2 - np.ptp(s[1][:, 0]) for s in shapes]); scale = np.sqrt(guess / area.sum()) * grid
    while True:
        full = np.zeros((grid, grid), bool); put = {}
        for i in order:
            c, r, f = shapes[i]; done = None
            for turn in range(4):
                q = (r, (r[:, ::-1] * [1, -1]) + [0, np.ptp(r[:, 0])], [np.ptp(r[:, 0]), np.ptp(r[:, 1])] - r, (r[:, ::-1] * [-1, 1]) + [np.ptp(r[:, 1]), 0])[turn] * scale; w, h = (np.ptp(q, 0) + 1 + 2 * pad).astype(int) + 1
                if w > grid or h > grid: continue
                g = _mark(q + pad, f, w, h); y, x = _fit(full, g, 0)
                if y >= 0 and (done is None or y + h * .8 < done[0]): done = (y + h * .8, y, x, g, q)
            if done is None: break
            _, y, x, g, q = done
            for _ in range(pad): g = g | np.roll(g, 1, 0) | np.roll(g, -1, 0); g = g | np.roll(g, 1, 1) | np.roll(g, -1, 1)
            full[y:y + g.shape[0], x:x + g.shape[1]] |= g; put[i] = q + [x + pad, y + pad]
        if len(put) == n: break
        scale *= .97
    out = np.zeros_like(uv)
    for i, q in put.items(): out[shapes[i][0]] = q / grid
    return out, float(area.sum() * scale * scale / grid ** 2)
