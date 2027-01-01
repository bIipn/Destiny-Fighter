"""What you see through the windshield: dash, wheel, seats, mirror, now and then a driver. And the two mirrors outside."""

import kit
from kit import *
from trucks.atlas import DRIVER, WEARS


def cabin(b):
    s, m = b.s, b.m
    I = "truck_interior"
    w = s.half_sill - 0.06
    y0 = s.ws_base
    zd = s.cowl - s.ws_gap - s.ws_bow - 0.02
    sec = rounded(
        [
            (0.02, 0.02, 0.01),
            (0.30, 0.035, 0.05),
            (0.40, -0.03, 0.05),
            (0.36, -0.14, 0.04),
            (0.38, -0.24, 0.04),
            (0.28, -0.40, 0.03),
            (0.02, -0.42, 0.0),
        ],
        3,
    )  # dash, seen from the side: x backwards
    m.add(I, sweep(sec * (-1, 1), [(-w, y0 - 0.03, zd + 0.06), (0, y0 - 0.03, zd + 0.08), (w, y0 - 0.03, zd + 0.06)][::-1]))
    x = 0.40
    m.add(I, box(0.36, 0.075, 0.16, 0.03, 1).at(x, y0 + 0.012, zd - 0.24))
    hub = np.array([x, y0 - 0.12, zd - 0.44])
    a = np.linspace(0, 2 * np.pi, 19)[:-1]
    ring = np.stack([0.19 * np.cos(a), 0.19 * np.sin(a), 0 * a], -1)
    wheel = join(
        [
            tube(ring, 0.013, 5, closed=True),
            rod((0.18, 0, 0), (-0.18, 0, 0), 0.013, 6),
            rod((0, -0.18, 0), (0, 0, 0), 0.013, 6),
            lathe([(0.06, -0.02), (0.062, 0.015), (0.04, 0.03), (0, 0.032)], 12).turned("x", -90),
        ]
    )
    m.add(I, wheel.turned("x", 24).at(*hub), rod(hub, hub + (0, -0.05, 0.22), 0.03, 8))
    seat_z = [s.door_r + 0.06] + ([s.door2_r + 0.10] if s.door2_r is not None else [])
    for i, z in enumerate(seat_z):
        base = s.floor_cab + 0.30
        top = s.belt - 0.02
        for x0, wd in ([(0.40, 0.56), (-0.40, 0.56), (0, 0.22)] if s.buckets or i else [(0.31, 0.62), (-0.31, 0.62)]):
            m.add(
                I,
                box(wd - 0.012, 0.17, 0.52, 0.06, 1).at(x0, base, z + 0.38),
                box(wd - 0.012, top - base + 0.04, 0.17, 0.065, 1).turned("x", -11).at(x0, (top + base) / 2 + 0.05, z + 0.09),
            )
            if wd > 0.3:
                m.add(
                    I,
                    box(0.27, 0.17, 0.10, 0.045, 1).at(x0, top + 0.14, z + 0.0),
                    rod((x0 - 0.07, top, z + 0.02), (x0 - 0.07, top + 0.1, z), 0.006, 5),
                    rod((x0 + 0.07, top, z + 0.02), (x0 + 0.07, top + 0.1, z), 0.006, 5),
                )
    m.add(I, box(2 * w, 0.02, s.cowl - s.cab_r - 0.1, 0).at(0, s.floor_cab, (s.cowl + s.cab_r) / 2 - 0.05))
    zs = np.linspace(s.cab_r + 0.08, s.door_f - 0.02, 5)
    m.add(
        I,
        grid(lambda a, q: np.stack([b.half(a, np.minimum(q, s.belt)) - 0.085, q, a], -1), zs, np.linspace(s.floor_cab, s.belt, 4), (-1, 0, 0)),
        both=True,
    )
    m.add(
        I,
        grid(
            lambda a, q: b.roof(a * 0.95, q) - (0, 0.045, 0),
            np.linspace(-s.half_roof, s.half_roof, 7),
            np.linspace(s.roof_r + 0.04, s.ws_top - 0.09, 4),
            (0, -1, 0),
        ),
    )
    m.add(I, card(2 * w, s.belt - s.floor_cab + 0.08).at(0, (s.belt + s.floor_cab) / 2, s.cab_r + 0.035))
    p = b.windshield(np.array([0.0]), np.array([0.86]))[0]
    m.add(
        "truck_trim",
        rod(p - (0, 0.0, 0.01), p - (0, 0.045, 0.07), 0.007, 5),
        box(0.24, 0.062, 0.025, 0.012, 1).turned("x", 8).at(p[0], p[1] - 0.06, p[2] - 0.08),
    )
    for sd in (1, -1):
        q = b.windshield(np.array([sd * 0.36]), np.array([0.93]))[0]
        m.add(I, box(0.36, 0.012, 0.15, 0.005).turned("x", -20).at(q[0], q[1] - 0.035, q[2] - 0.10))


def passenger(b):
    """Somebody in the passenger seat, as far as an inch of open window gives him away: a pale felt hat and a shoulder."""
    s, m = b.s, b.m
    x, z = -0.47, s.door_r + 0.13
    y = float(b.roof(np.array([x]), np.array([z]))[0][1]) - 0.045 - 0.135  # the crown just clears the lining
    crown = lathe([(0.088, 0.0), (0.090, 0.012), (0.083, 0.070), (0.070, 0.104), (0.040, 0.112), (0, 0.098)], 20, 50).scaled(0.92, 1, 1.18)
    a = np.linspace(0, 2 * np.pi, 25)
    rim = lambda r, up: np.stack([r * 0.88 * np.sin(a), up + 0.030 * np.sin(a) ** 2 * (r / 0.17) ** 2, r * 1.12 * np.cos(a)], -1)
    p = np.concatenate([rim(0.080, 0.004), rim(0.13, 0.002), rim(0.170, 0.004)])
    m.add("truck_felt", crown.at(x, y, z), soft_normals(p, quads(3, 25), 80).at(x, y, z))
    head = lathe([(0, -0.23), (0.05, -0.22), (0.075, -0.14), (0.085, -0.03), (0.080, 0.01)], 14, 60).scaled(0.9, 1, 1.1)
    body = [(0, -0.36), (0.20, -0.36), (0.24, -0.22), (0.20, -0.06), (0.08, 0.0), (0, 0.02)]
    m.add("truck_interior", head.at(x, y, z), lathe(body, 14, 60).scaled(1, 1, 0.62).at(x, y - 0.25, z - 0.03))


def driver(s, pose="sit_3"):
    """One of the crowd behind the wheel, as a statue: only what shows above the door."""
    body = dfio.Mesh.load(os.path.join(OUT, "..", "characters", DRIVER + ".dfm"))
    clip = dfio.Clip.load(os.path.join(OUT, "..", "anim", "crowd", pose + ".dfa"))
    P, Q = dfio.fk(body, clip.hip[:1], clip.rot[:1])
    p = dfio.skin(body, P, Q)
    body.verts["pos"] += 0.01 * body.verts["normal"]
    n = unit(dfio.skin(body, P, Q) - p)
    back = turn("x", -7)
    p, n = p @ back.T, n @ back.T
    p += (0.40, s.roof - 0.095 - p[:, 1].max(), s.door_r + 0.37 - p[p[:, 1].argmax(), 2])
    v = body.verts.copy()
    v["pos"], v["normal"] = p, n
    v["color"] = (255, 255, 0, 255)
    v["color"][:, 0] = np.round(255 * lerp(0.35, 1.0, smooth(s.belt - 0.15, s.belt + 0.30, p[:, 1])))
    v["joints"], v["weights"] = 0, 0
    mesh, points, corners = dfio.Mesh(), [], []
    for material, first, count in body.subs:
        t = body.indices[first : first + count].reshape(-1, 3)
        used, t = np.unique(t[p[t, 1].max(1) > s.belt - 0.12], return_inverse=True)
        u0, v0, u1, v1 = WEARS[material.rsplit("_", 1)[1]]
        q = v[used]
        q["uv"] = (u0, v0) + q["uv"] * (u1 - u0, v1 - v0)
        corners.append(t.ravel() + sum(map(len, points)))
        points.append(q)
    mesh.verts, mesh.indices = np.concatenate(points), np.concatenate(corners).astype("<u4")
    mesh.subs = [["driver", 0, len(mesh.indices)]]
    dfio.fix_tangents(mesh)
    return mesh


def domed(w, h, r, deep):
    """The housing of a mirror, open at the back: a rounded rectangle that swells forward by `deep`."""
    o = ccw(rect(w, h, r, 1) if kit.LIGHT else resample(rect(w, h, r, 3), 0.036))
    rows = [np.c_[o * 0.95, np.full(len(o), -0.020)]]
    for k in (1.0, 0.72, 0) if kit.LIGHT else (1.0, 0.97, 0.90, 0.78, 0.60, 0.40, 0.20, 0):
        x, y = np.abs(o.T * k) / ((w / 2,), (h / 2,))
        rows.append(np.c_[o * k, deep * ((1 - x**2.6) * (1 - y**2.6)) ** 0.55])
    p = np.concatenate(rows)
    g = oriented(p, p + (0, 0, 0.3), quads(len(rows), len(o), False, True))
    return soft_normals(g.p, g.t, 85 if kit.LIGHT else 60)


def mirrors(b):
    s, m = b.s, b.m
    z = s.door_f - 0.20
    y = s.belt + 0.02
    x = float(b.half(z, s.belt))
    if s.mirror == "arm":
        cx, cy = x + 0.17, y + 0.12
        head = domed(0.17, 0.25, 0.042, 0.040).turned("y", -8).at(cx, cy, z + 0.02)
        arms = [
            tube(
                curve(
                    [
                        (x - 0.01, y - 0.12, z + 0.05),
                        (x + 0.12, y - 0.08, z + 0.06),
                        (cx, cy - 0.135, z + 0.05),
                        (cx, cy + 0.135, z + 0.05),
                        (x + 0.10, y + 0.22, z + 0.05),
                        (x - 0.055, y + 0.20, z + 0.02),
                    ],
                    0.03,
                    3,
                ),
                0.0095,
                6,
            ),
            rod((x - 0.01, y - 0.02, z - 0.10), (cx, cy - 0.05, z + 0.03), 0.008, 5),
        ]
        m.add("truck_chrome" if s.chrome else "truck_trim", head, both=True)
        m.add("truck_chrome", *arms, both=True)
        m.add("truck_chrome", card(0.15, 0.23).turned("y", 172).at(cx - 0.001, cy, z - 0.001), both=True)
    else:
        big = s.mirror == "tow"
        w, h = (0.20, 0.30) if big else (0.20, 0.17)
        cx, cy = x + 0.05 + w / 2 + (0.05 if big else 0), y + h / 2 - 0.02
        shell = box(w, h, 0.11, 0.045, 1).turned("y", -10).at(cx, cy, z + 0.02)
        m.add("truck_paint" if s.mirror == "body" else "truck_trim", shell, both=True)
        m.add("truck_chrome", card(w - 0.03, h - 0.03).turned("y", 170).at(cx - 0.008, cy, z - 0.037), both=True)
        m.add("truck_trim", box(0.10, 0.05, 0.07, 0.018, 1).at(x + 0.02, y + 0.015, z + 0.02), both=True)
    for i, zr in enumerate([s.door_r] + ([s.door2_r] if s.door2_r is not None else [])):
        zh = zr + 0.11
        yh = s.belt - 0.115
        xh = float(b.half(zh, yh))
        m.add("truck_trim", plate(rect(0.15, 0.055, 0.02), 0.006, 0.002).turned("y", 90).at(xh + 0.001, yh, zh), both=True)
        m.add("truck_chrome" if s.chrome else "truck_trim", box(0.018, 0.026, 0.135, 0.008, 1).at(xh + 0.016, yh + 0.004, zh), both=True)
