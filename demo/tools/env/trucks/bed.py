"""Everything behind the cab: bedsides, floor, tailgate, tail lamps, rear bumper."""

from kit import *
from trucks.atlas import TAIL_RED
from trucks.body import SEAM


def bed(b, tailgate="up"):
    s, m = b.s, b.m
    P = "truck_paint"
    f0, f1 = s.bed_f, s.bed_r
    r = s.rail_r
    topw = 0.075
    bmax = s.rail - r + r * np.pi / 2 + topw - r
    arch = b.arch_line(b.arch_r, s.bed_low)
    o = [(f1, s.bed_low + 0.03), (f1, bmax), (f0, bmax), (f0, s.bed_low)] + [tuple(q) for q in arch]
    rows = [s.rail - r + k * r * np.pi / 4 for k in range(-1, 4)] + s.rows
    m.add(P, panel(np.array(o), b.bedside, (1, 0.35, 0), step=0.20, r=0.005, depth=0.02, gap=SEAM, rows=rows), both=True)
    z = np.linspace(f1, f0, 6)
    xi = b.half(z, np.full(6, s.rail - 0.05)) - topw
    inner = float(xi.min())
    fl = s.floor
    m.add("truck_bed", grid(lambda a, q: np.stack([np.interp(a, z, xi), q, a], -1), z, np.linspace(fl, s.rail, 4), (-1, 0, 0)), both=True)
    # Ribbed floor.
    k = 12
    xs, ys = [], []
    for i in range(k):
        x0 = lerp(-inner, inner, i / k)
        w = 2 * inner / k
        xs += [x0, x0 + w * 0.42, x0 + w * 0.5, x0 + w * 0.92]
        ys += [0, 0, 0.012, 0.012]
    xs.append(inner)
    ys.append(0)
    sec = np.stack([xs, ys], -1)[::-1]
    m.add(
        "truck_bed",
        sweep(np.stack([-sec[:, 0], sec[:, 1]], -1)[::-1], [(0, fl, f0), (0, fl, (f0 + f1) / 2), (0, fl, f1 + 0.075)], closed_section=False, soft=5),
    )
    w = float(b.half(f0, s.rail - 0.1))
    m.add(
        P,
        panel(
            rounded([(-w, s.bed_low + 0.1), (w, s.bed_low + 0.1), (w, s.rail - 0.005), (-w, s.rail - 0.005)]),
            lambda a, q: np.stack([a, q, np.full(np.shape(a), f0 - 0.001)], -1),
            (0, 0, 1),
            step=0.3,
            r=0.004,
            depth=0.03,
        ),
    )
    m.add("truck_bed", card(2 * inner, s.rail - fl).turned("y", 180).at(0, (s.rail + fl) / 2, f0 - 0.036))
    for sd in (1, -1):
        t = box(0.24, 0.22, s.arch_w * 2.1, 0.05, 1).at(inner - 0.10, fl + 0.10, s.axle_r)
        m.add("truck_bed", t if sd > 0 else t.mirrored())
    m.add(
        P,
        box(2 * b.half(f1, s.bed_low + 0.12) - 0.10, fl - s.bed_low - 0.10, 0.04, 0.008).at(0, (fl + s.bed_low) / 2, f1 + 0.03),
        box(2 * inner, 0.02, 0.10, 0.004).at(0, fl - 0.004, f1 + 0.05),
    )  # sill under the tailgate
    gate(b, tailgate, inner)
    lamps(b)
    bumper(b)


def gate(b, how, inner):
    """The tailgate, shut or folded down flat (a seat)."""
    s, m = b.s, b.m
    w = inner + 0.035
    h = s.rail - s.floor + 0.05
    fn = lambda a, q: np.stack([a, q, np.full(np.shape(a), 0.0)], -1)
    o = rounded([(-w, 0, 0.015), (w, 0, 0.015), (w, h, 0.02), (-w, h, 0.02)])
    parts = [
        (
            "truck_paint",
            panel(
                o,
                lambda a, q: np.stack([a, q, 0.012 * smooth(0.02, 0.05, np.minimum(np.minimum(w - 0.12 - np.abs(a), q - 0.09), h - 0.12 - q))], -1),
                (0, 0, 1),
                step=0.30,
                r=0.008,
                depth=0.045,
                rows=[0.10, 0.12, 0.145, h - 0.17, h - 0.145, h - 0.12],
                cols=[k * (w - q) for k in (-1, 1) for q in (0.125, 0.145, 0.175)],
            ),
        ),
        ("truck_bed", card(2 * w - 0.02, h - 0.02, nx=4).turned("y", 180).at(0, h / 2, -0.050)),
        ("truck_trim", plate(rect(0.20, 0.075, 0.012), 0.018, 0.004).at(0, h - 0.085, 0.014)),
        ("truck_chrome", box(0.13, 0.022, 0.012, 0.005).at(0, h - 0.080, 0.028)),
    ]
    for mat, g in parts:
        g = g.turned("y", 180)
        m.add(mat, g.at(0, s.floor - 0.03, s.bed_r + 0.045) if how == "up" else g.turned("x", -90).at(0, s.floor - 0.055, s.bed_r - 0.02))
    if how != "up":
        for sd in (1, -1):
            m.add(
                "truck_trim", rod((sd * (w - 0.01), s.rail - 0.10, s.bed_r + 0.05), (sd * (w - 0.02), s.floor + 0.01, s.bed_r - h * 0.72), 0.004, 5)
            )


def lamps(b):
    s, m = b.s, b.m
    w, h = s.tail_lamp
    y = s.tail_y
    x = float(b.half(s.bed_r, y)) - w / 2 - 0.004
    z = s.bed_r
    frame = plate(rect(w, h, 0.015), 0.05, 0.005, [rect(w - 0.022, h - 0.022, 0.010)]).turned("y", 180).at(x, y, z + 0.012)
    lens = plate(rect(w - 0.024, h - 0.024, 0.010), 0.03, 0.008, back=False).mapped_box(TAIL_RED)
    m.add("truck_trim", frame, both=True)
    m.add("truck_marker", lens.turned("y", 180).at(x, y, z + 0.004), both=True)
    for sd in (1, -1):
        m.add("truck_paint", box(w + 0.02, s.rail - s.bed_low - 0.03, 0.03, 0.006).at(sd * (x - 0.002), (s.rail + s.bed_low) / 2 + 0.01, z + 0.022))


def bumper(b):
    s, m = b.s, b.m
    w = s.bed_half - 0.02
    z, y = s.bumper_r, s.bumper_ry
    path = curve([(w, y, z + 0.16), (w - 0.02, y, z + 0.02), (0, y, z), (-w + 0.02, y, z + 0.02), (-w, y, z + 0.16)], [0, 0.08, 1, 0.08, 0], 4)
    sec = rounded([(-0.035, -0.085, 0.01), (0.035, -0.07, 0.02), (0.045, 0.0, 0.02), (0.035, 0.07, 0.02), (-0.045, 0.08, 0.01)], 3)
    m.add("truck_chrome" if s.chrome_rear else "truck_trim", sweep(sec * (-1, 1), path))
    m.add("truck_trim", box(2 * w - 0.12, 0.012, 0.11, 0.004).at(0, y + 0.085, z + 0.045))
    m.add("truck_trim", rod((0, y - 0.07, z + 0.10), (0, y - 0.07, z - 0.13), 0.032, 6), box(0.075, 0.02, 0.22, 0.004).at(0, y - 0.115, z - 0.09))
    m.add(
        "truck_chrome",
        lathe([(0.012, 0), (0.012, 0.03), (0.022, 0.036), (0.025, 0.055), (0.018, 0.074), (0.0, 0.079)], 12).at(0, y - 0.105, z - 0.16),
    )


def chassis(b):
    """Frame, axles, wells and the dark lumps under the floor."""
    s, m = b.s, b.m
    T = "truck_trim"
    y = s.frame_y
    for sd in (1, -1):
        m.add(T, box(0.07, 0.15, s.nose - 0.15 - s.bed_r - 0.05, 0.01).at(sd * 0.42, y, (s.nose - 0.15 + s.bed_r + 0.05) / 2))
    for z in (s.bed_r + 0.25, s.bed_f, s.cab_r + 0.5, s.axle_f - 0.35, s.nose - 0.35):
        m.add(T, box(0.84, 0.10, 0.10, 0.02).at(0, y - 0.02, z))
    for z, front in ((s.axle_f, True), (s.axle_r, False)):
        m.add(T, rod((-s.track, s.tyre_r, z), (s.track, s.tyre_r, z), 0.042, 8))
        d = lathe([(0, -0.13), (0.12, -0.08), (0.12, 0.08), (0, 0.13)], 10, 80).turned("x", 90).at(0.0 if not front else 0.18, s.tyre_r, z)
        m.add(T, d)
        a = np.linspace(-0.25, np.pi + 0.25, 11)
        w, h = s.arch_w + 0.03, s.arch_h + 0.03
        well = lambda q, x, w=w, h=h, z=z: np.stack([x, s.arch_y + h * np.sin(q), z + w * np.cos(q)], -1)
        outer = float(b.half(z + s.arch_w * 0.9, s.arch_y + 0.1)) - 0.03
        m.add(T, grid(well, a, [0.42, outer], None), both=True)
        g = grid(
            lambda q, k, z=z, w=w, h=h: np.stack(
                [np.full(np.shape(q), 0.42), s.arch_y + k * h * np.sin(q) - (1 - k) * 0.1, z + k * w * np.cos(q)], -1
            ),
            a,
            [0, 0.5, 1],
            (1, 0, 0),
        )
        m.add(T, g, both=True)
    m.add(
        T,
        box(0.62, 0.34, 0.75, 0.08, 1).at(0, y + 0.12, s.axle_f + 0.05),
        box(0.40, 0.26, 0.9, 0.08, 1).at(0, y + 0.02, s.axle_f - 0.85),
        rod((0, y, s.axle_f - 1.2), (0, s.tyre_r, s.axle_r), 0.04, 8),
        box(0.40, 0.22, 0.75, 0.06, 1).at(0.62, y - 0.02, s.cab_r + 0.1),
    )
    m.add(
        T,
        tube(
            curve(
                [
                    (-0.45, y - 0.08, s.axle_f - 0.6),
                    (-0.50, y - 0.10, s.cab_r),
                    (-0.52, y - 0.04, s.axle_r + 0.45),
                    (-0.60, y + 0.10, s.axle_r),
                    (-0.66, y - 0.04, s.axle_r - 0.45),
                    (-0.72, y - 0.06, s.bed_r + 0.02),
                ],
                0.15,
                3,
            ),
            0.03,
            7,
        ),
        rod((-0.48, y - 0.09, s.cab_r + 0.45), (-0.51, y - 0.09, s.cab_r - 0.25), 0.075, 10),
    )
    m.add(T, box(2 * s.half_low - 0.12, 0.02, s.door_f - s.cab_r + 0.1, 0).at(0, s.rocker - 0.02, (s.door_f + s.cab_r) / 2))
