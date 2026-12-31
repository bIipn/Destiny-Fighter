"""What catches the light along a truck's flanks: drip rails, mouldings, marker lamps, the fuel door. And a cab with its lamp on."""

from kit import *
from trucks.atlas import TAIL_AMBER, TAIL_RED


def drip_rail(b, mat):
    """The bright gutter up the windshield post, back over the doors and a little way down behind them."""
    s = b.s
    a0, a1 = s.cowl - s.ws_gap - s.ws_bow, s.ws_top - s.ws_bow * 0.75
    post = lambda y: lerp(a0, a1, (y - s.ws_base) / (s.roof_edge - s.ws_base)) + 0.004
    top = s.roof_edge - 0.003
    zy = [(post(s.belt + 0.05), s.belt + 0.05), (post(s.belt + 0.28), s.belt + 0.28), (post(top - 0.05), top - 0.05), (post(top) - 0.07, top)]
    zy += [(z, top) for z in np.linspace(post(top) - 0.25, s.cab_r + 0.12, 5)] + [(s.cab_r + 0.075, top - 0.03), (s.cab_r + 0.065, top - 0.13)]
    p = np.array([b.glasshouse(z, y, 0.006) for z, y in zy])
    b.m.add(mat, tube(curve(p, 0.04, 3), 0.0075, 6), both=True)


def moulding(b, y, h, mat, doors_only=False):
    """A half-round strip along the side, broken at every panel gap and at the wheels."""
    s = b.s
    ends = [(s.door_f - 0.010, s.door_r + 0.010)] + ([(s.door_r - 0.010, s.door2_r + 0.010)] if s.door2_r is not None else [])
    if not doors_only:
        ends += [(s.nose - 0.36, s.door_f + 0.010), (s.door_end - 0.010, s.cab_r + 0.10), (s.bed_f - 0.030, s.bed_r + 0.035)]
    for z1, z0 in ends:
        fine = np.linspace(z1, z0, max(3, int((z1 - z0) / 0.02) + 1))
        free = (b.arch_metric(fine, np.full(len(fine), y), b.arch_f) > 1.10) & (b.arch_metric(fine, np.full(len(fine), y), b.arch_r) > 1.10)
        for run in np.split(np.arange(len(fine)), np.flatnonzero(np.diff(free.astype(int))) + 1):
            if not free[run[0]] or len(run) < 4:
                continue
            z = np.linspace(fine[run[0]], fine[run[-1]], max(3, len(run) // 8))
            y_ = np.full(len(z), y)
            b.m.add(mat, sweep(rect(0.016, h, 0.0065, 2), np.stack([b.half(z, y_) + 0.001, y_, z], -1)), both=True)


def markers(b):
    """The small side lamps the law asks for: amber on the front fender, red at the back of the bed. Lit with the headlights."""
    s = b.s
    for z, y, art in ((s.axle_f + s.arch_w + 0.115, s.bumper_y + 0.135, TAIL_AMBER), (s.bed_r + 0.125, s.bed_low + 0.30, TAIL_RED)):
        x = float(b.half(z, y))
        b.m.add("truck_trim", plate(rect(0.108, 0.050, 0.010), 0.008, 0.003).turned("y", 90).at(x + 0.002, y, z), both=True)
        b.m.add(
            "truck_marker", plate(rect(0.092, 0.034, 0.007), 0.012, 0.004, back=False).mapped_box(art).turned("y", 90).at(x + 0.006, y, z), both=True
        )


def fuel_door(b):
    """On the driver's side of the bed, with the brown trail under it."""
    s = b.s
    z, y = s.bed_f - 0.19, s.rail - 0.20
    x = float(b.half(z, y))
    lean = np.degrees(np.arctan2(float(b.half(z, y - 0.07)) - float(b.half(z, y + 0.07)), 0.14))
    b.m.add("truck_trim", plate(rect(0.172, 0.162, 0.022), 0.004, 0.001).turned("y", 90).turned("z", lean).at(x + 0.0005, y, z))
    b.m.add("truck_paint", plate(rect(0.162, 0.152, 0.018), 0.008, 0.003).turned("y", 90).turned("z", lean).at(x + 0.002, y, z))


def sides(b):
    s = b.s
    if s.drip:
        drip_rail(b, s.drip)
    for strip in s.strips:
        moulding(b, *strip)
    markers(b)
    fuel_door(b)


def lit_glass(b, material):
    """A skin just outside the windows, with a picture of the inside of a cab whose roof lamp is on."""
    return [(material, Geo(g.p + 0.004 * g.n, g.n, g.t, g.uv)) for g in b.m.parts[b.s.glass]]
