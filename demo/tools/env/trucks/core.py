"""What the phone makes its truck shadows from: one plain body of big dark sheets between the outer and the inner skin, in the light trucks only.

tools/phone boils every truck down to some 800 triangles that nobody sees and that only throw its shadow. It drops separate pieces, the small
ones first, and a truck is nothing but separate pieces: at sunset the shadow of a roof lay on the ground all by itself. This body hangs
together at its corners and is as long as the truck, so it goes last. All of it lies 3 to 7 cm behind the paint.
"""

from kit import *


def core(b):
    s, m = b.s, b.m
    add = lambda p, out, f, both=False: m.add("truck_trim", oriented(np.asarray(p, float), np.tile(np.array(out, float), (len(p), 1)), f), both=both)
    nose, screen, cab, tail = max(s.nose - 0.30, s.axle_f + s.arch_w * 1.04 + 0.02), s.cowl - 0.04, s.cab_r + 0.018, s.bed_r + 0.07  # the walls across
    front, back = b.turn - 0.02, s.bed_r + 0.06
    sill, eaves = s.belt - 0.02, s.roof_edge - 0.02

    # The posts that hold the roof up, each from one z to another, at the sill and under the roof.
    slope = lambda y: lerp(s.cowl - s.ws_gap - s.ws_bow, s.ws_top - s.ws_bow * 0.75, (y - s.ws_base) / (s.roof_edge - s.ws_base)) - 0.016
    last = s.door_r if s.door2_r is None else s.door2_r
    posts = [((cab, last + 0.048), (float(b.rake(cab, eaves)), last + 0.048)), *(((slope(y) - 0.050, slope(y) - 0.008) for y in (sill, eaves)),)]
    posts = [posts[0], tuple(posts[1])] + ([((s.door_r - 0.040, s.door_r + 0.048),) * 2] if s.door2_r is not None else [])

    # The side in one piece: fender, doors and bed, with holes for the wheels.
    def under(z):
        y = s.bed_low + 0.05 if z < s.bed_f else max(s.rocker + 0.03, s.fender_low + 0.02 if z > s.axle_f else 0)
        for c in (b.arch_f, b.arch_r):
            k = abs(z - c[0]) / (s.arch_w * 1.04)
            y = max(y, c[1] + s.arch_h * 1.04 * (1 - k**s.arch_n) ** (1 / s.arch_n)) if k < 1 else y
        return y

    over = lambda z: s.rail - 0.03 if z < s.bed_f else sill if z < s.cowl - 0.02 else float(b.crown(s.hood_half, z)) - 0.09
    rims = [c[0] + s.arch_w * 1.04 * k for c in (b.arch_f, b.arch_r) for k in (-1, -0.93, -0.55, 0.55, 0.93, 1)]
    bottom = [(z, under(z)) for z in sorted({back, front, nose, screen, cab, tail, *rims})]
    top = [(z, over(z)) for z in sorted({back, front, nose, tail, s.cowl, s.bed_f - 0.002, s.bed_f, *(z for post in posts for z in post[0])})]
    middle = [(z, s.floor - 0.02) for z in (tail, cab, (cab + screen) / 2, screen, nose) if under(z) < s.floor - 0.06] + [(screen, s.ws_base - 0.06)]
    v, f = fill(np.array(bottom + top[::-1]), (), np.array(middle))
    x = np.min([b.half(v[:, 0] + dz, v[:, 1] + dy) for dz in (-0.12, 0, 0.12) for dy in (-0.05, 0, 0.05)], 0) - 0.035
    side = np.stack([x, v[:, 1], v[:, 0]], -1)
    add(side, (1, 0, 0), f, both=True)
    corner = lambda z, y: side[np.argmin(np.hypot(v[:, 0] - z, v[:, 1] - y))]

    # Walls from one side to the other: behind the grille, under the windshield, behind the seats, in the tailgate.
    walls = [(nose, [0, s.floor, over(nose)], 1), (screen, [0, s.floor, s.ws_base - 0.06], 1), (cab, [0, s.floor, sill], -1)]
    for z, ys, ahead in walls + ([(tail, [s.floor, s.rail], -1)] if s.tail == "up" else []):
        p = np.array([corner(z, y) for y in ys])
        add(np.concatenate([p, p * (-1, 1, 1)]), (0, 0, ahead), quads(2, len(p)))
    # A lid under the hood, and the bed floor, which keeps clear of the wheels.
    p = np.array([corner(z, over(z)) for z in (front, nose, s.cowl)])
    add(np.concatenate([p, p * (-1, 1, 1)]), (0, 1, 0), quads(2, 3))
    w, y, z0, z1 = s.load or (s.track - s.tyre_w / 2 - 0.05, 0, s.axle_r - s.arch_w, s.axle_r + s.arch_w)
    p = np.array([corner(tail, s.floor), (w, s.floor - 0.02, z0), (w, s.floor - 0.02, z1), corner(cab, s.floor)])
    add(np.concatenate([p, p * (-1, 1, 1)]), (0, -1, 0), quads(2, 4))
    if s.load:  # it grows out of that floor
        p = np.array([p[1], p[2], (w, y, z0), (w, y, z1)])
        add(p, (1, 0, 0), quads(2, 2), both=True)
        for k, out in (([0, 2], (0, 0, -1)), ([1, 3], (0, 0, 1)), ([2, 3], (0, 1, 0))):
            add(np.concatenate([p[k], p[k] * (-1, 1, 1)]), out, quads(2, 2))

    # A six-sided plate in every tyre, hanging from the wheel arch.
    for axle in (s.axle_f, s.axle_r):
        q, r = np.radians([60, 120, 180, 240, 300, 360]), s.tyre_r * 1.1
        rim = np.stack([np.full(6, s.track - 0.05), s.tyre_r + r * np.sin(q), axle + r * np.cos(q)], -1)
        hooks = [corner(axle + s.arch_w * k, s.arch_y + s.arch_h) for k in (0.57, -0.57)]
        add([*rim, *hooks], (1, 0, 0), np.array([(0, 1, 2), (0, 2, 5), (2, 3, 5), (3, 4, 5), (0, 6, 7), (0, 7, 1)]), both=True)

    # Posts, roof, and the back of the cab on both sides of its window.
    under_roof = lambda z: b.glasshouse(np.array([z]), np.array([eaves]), -0.028)[0]
    for low, high in posts:
        add([corner(low[0], sill), corner(low[1], sill), under_roof(high[0]), under_roof(high[1])], (1, 0, 0), quads(2, 2), both=True)
    rows = []
    for z in sorted(z for post in posts for z in post[1]):
        a = np.array([-0.5, 0.5]) * s.half_roof
        rows += [under_roof(z) * (-1, 1, 1), *(b.roof(a, np.full(2, z)) - (0, 0.022, 0)), under_roof(z)]
    add(rows, (0, 1, 0), quads(len(rows) // 4, 4))
    w, ys = s.half_roof - 0.145, np.array([s.belt + 0.05, s.roof_edge - 0.03])
    pane = np.stack([[w, w - 0.03], ys, b.rake(np.full(2, cab), ys)], -1)
    add([corner(cab, sill), under_roof(posts[0][1][0]), *pane], (0, 0, -1), quads(2, 2), both=True)
