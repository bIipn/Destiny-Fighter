"""The trucks themselves: one table of numbers each, plus what makes each one its own."""

from types import SimpleNamespace
import kit
from kit import *
from place.atlas import sign
from trucks import bed, cabin, cargo, core, fronts, sides, wheels
from trucks.atlas import BULB, TAIL_AMBER
from trucks.body import Body


def bump(inner, outer, h):
    """A raised middle to the hood: full height inside `inner`, gone by `outer`, fading out toward the windshield and the front."""
    return lambda x, t: h * smooth(outer, inner, x) * smooth(-0.1, 0.35, t) * smooth(1.0, 0.75, t)


BASE = dict(
    seed=1.0,
    wavy=0.0,
    dents=[],
    lines=[],
    rows=[],
    hood_cols=[],
    bulge=lambda x, t: 0 * x,
    plate=(0.0, -0.010, 0.004),  # the front number plate: across, up and out from the bumper's middle
    dirty=1.0,
    lights=True,
    window=False,
    glass="truck_glass",
    buckets=False,
    chrome=True,
    chrome_rear=True,
    lugs=0,
    door2_r=None,
    flank_lo=0.30,
    flank_hi=1.6,
    taper_p=2.0,
    tail_taper=0.012,
    arch_n=2.2,
    flare_w=0.16,
    cab_plan=0.012,
    ws_gap=0.05,
    rail_r=0.022,
    front=fronts.work,
    tail="up",
    mirror="arm",
    rim="steel",
    band=(0, 0),
    drip=None,  # material of the gutter round the roof
    strips=[],  # mouldings along the side: height, width, material, doors only
    extra=lambda b: None,
    load=None,  # something big that stands in the bed for good: half its width, its top, where it begins and ends (only for core.py)
)

SPECS = {
    # A single-cab work truck from the nineties: soft corners, long bed, been everywhere.
    "pickup_work": dict(
        axle_f=1.71,
        axle_r=-1.71,
        nose=2.50,
        bumper_f=2.66,
        cowl=1.13,
        ws_bow=0.16,
        ws_base=1.15,
        ws_top=0.38,
        roof=1.805,
        roof_edge=1.745,
        roof_r=-0.52,
        cab_r=-0.60,
        door_f=0.98,
        door_r=-0.40,
        rocker=0.43,
        belt=1.17,
        hood_c=1.125,
        hood_f=1.02,
        hood_bow=0.018,
        hood_crown=0.030,
        hood_half=0.775,
        hood_front_half=0.700,
        wrap=0.17,
        bow=0.035,
        rake=0.18,
        lip_l=0.07,
        lip_h=0.035,
        shoulder=0.050,
        taper_z=1.75,
        taper=0.075,
        flank=[(0.34, 0.885), (0.43, 0.925), (0.60, 0.965), (0.78, 0.980), (0.95, 0.972), (1.08, 0.945), (1.20, 0.915)],
        half_sill=0.875,
        half_roof=0.690,
        rail=1.225,
        bed_f=-0.635,
        bed_r=-2.80,
        bed_low=0.48,
        bed_half=0.955,
        floor=0.80,
        bumper_r=-2.96,
        bumper_ry=0.57,
        tail_lamp=(0.12, 0.36),
        tail_y=0.94,
        tyre_r=0.372,
        tyre_w=0.245,
        rim_r=0.205,
        track=0.825,
        arch_y=0.40,
        arch_w=0.455,
        arch_h=0.455,
        flare=0.022,
        lines=[(0.70, 0.005, 0.02)],
        rows=[0.68, 0.70, 0.72],
        frame_y=0.46,
        floor_cab=0.60,
        fender_lo=0.655,
        fender_low=0.50,
        bumper_y=0.555,
        lamp=(0.735, 0.845),
        hood_cols=[0.30, 0.40],
        bulge=bump(0.30, 0.40, 0.012),
        drip="truck_chrome",
        strips=[(0.90, 0.020, "truck_chrome")],
        wavy=0.0009,
        dents=[(1.05, 0.72, 0.09, 0.010), (-2.2, 0.85, 0.12, 0.014)],
    ),
    # Square shoulders, chrome, from when gas was cheap.
    "pickup_square": dict(
        front=fronts.square,
        rim="spoke",
        plate=(0.0, -0.012, 0.014),
        seed=2.2,
        band=(0.60, 0.915),
        drip="truck_chrome",
        strips=[(0.915, 0.020, "truck_chrome"), (0.60, 0.018, "truck_chrome")],
        axle_f=1.67,
        axle_r=-1.67,
        nose=2.42,
        bumper_f=2.585,
        cowl=1.03,
        ws_bow=0.11,
        ws_base=1.165,
        ws_top=0.45,
        roof=1.815,
        roof_edge=1.760,
        roof_r=-0.54,
        cab_r=-0.62,
        door_f=0.89,
        door_r=-0.43,
        rocker=0.44,
        belt=1.20,
        hood_c=1.140,
        hood_f=1.055,
        hood_bow=0.006,
        hood_crown=0.012,
        hood_half=0.800,
        hood_front_half=0.790,
        wrap=0.055,
        bow=0.018,
        rake=0.05,
        lip_l=0.035,
        lip_h=0.022,
        shoulder=0.032,
        taper_z=2.0,
        taper=0.028,
        flank=[(0.34, 0.905), (0.44, 0.940), (0.60, 0.972), (0.80, 0.990), (0.92, 0.994), (1.02, 0.978), (1.10, 0.955), (1.22, 0.935)],
        half_sill=0.885,
        half_roof=0.725,
        rail=1.245,
        bed_f=-0.655,
        bed_r=-2.78,
        bed_low=0.50,
        bed_half=0.975,
        floor=0.80,
        bumper_r=-2.95,
        bumper_ry=0.58,
        tail_lamp=(0.105, 0.36),
        tail_y=0.95,
        tyre_r=0.378,
        tyre_w=0.255,
        rim_r=0.200,
        track=0.835,
        arch_y=0.41,
        arch_w=0.470,
        arch_h=0.460,
        arch_n=3.0,
        flare=0.020,
        flare_w=0.12,
        lines=[(0.935, 0.007, 0.012)],
        rows=[0.905, 0.925, 0.935, 0.945, 0.965],
        frame_y=0.47,
        floor_cab=0.62,
        fender_lo=0.690,
        fender_low=0.52,
        bumper_y=0.585,
        lamp=(0.795, 0.860),
        hood_cols=[0.44, 0.47, 0.52],
        bulge=bump(0.45, 0.50, 0.014),
        wavy=0.0006,
        dents=[(-1.05, 0.80, 0.10, 0.010)],
    ),
    # A big modern crew cab.
    "pickup_crew": dict(
        front=fronts.modern,
        rim="alloy",
        mirror="tow",
        plate=(0.0, 0.012, 0.010),
        dirty=0.85,
        buckets=True,
        seed=3.1,
        axle_f=1.86,
        axle_r=-1.86,
        nose=2.74,
        bumper_f=2.89,
        cowl=1.42,
        ws_bow=0.20,
        ws_base=1.315,
        ws_top=0.60,
        roof=1.945,
        roof_edge=1.870,
        roof_r=-1.02,
        cab_r=-1.12,
        door_f=1.22,
        door_r=0.16,
        door2_r=-0.88,
        rocker=0.50,
        belt=1.30,
        hood_c=1.290,
        hood_f=1.185,
        hood_bow=0.022,
        hood_crown=0.030,
        hood_half=0.800,
        hood_front_half=0.630,
        wrap=0.24,
        bow=0.055,
        rake=0.06,
        lip_l=0.09,
        lip_h=0.045,
        shoulder=0.060,
        taper_z=2.0,
        taper=0.090,
        flank=[(0.38, 0.930), (0.50, 0.965), (0.70, 0.992), (0.90, 1.005), (1.06, 1.000), (1.20, 0.975), (1.34, 0.940)],
        half_sill=0.895,
        half_roof=0.700,
        rail=1.350,
        bed_f=-1.155,
        bed_r=-2.90,
        bed_low=0.56,
        bed_half=0.985,
        floor=0.88,
        bumper_r=-3.07,
        bumper_ry=0.64,
        tail_lamp=(0.15, 0.40),
        tail_y=1.06,
        tyre_r=0.410,
        tyre_w=0.275,
        rim_r=0.262,
        track=0.850,
        arch_y=0.45,
        arch_w=0.510,
        arch_h=0.490,
        arch_n=2.5,
        flare=0.028,
        lines=[(1.02, 0.006, 0.02), (0.66, -0.006, 0.03)],
        rows=[0.63, 0.66, 0.69, 1.0, 1.02, 1.04],
        frame_y=0.54,
        floor_cab=0.68,
        fender_lo=0.780,
        fender_low=0.60,
        bumper_y=0.665,
        lamp=(0.735, 0.985),
        hood_cols=[0.36, 0.46],
        bulge=bump(0.36, 0.46, 0.020),
    ),
    # Lifted, on mud tyres, with a winch it has never needed.
    "pickup_lifted": dict(
        front=fronts.lifted,
        rim="beadlock",
        mirror="black",
        plate=(0.0, -0.132, 0.008),
        dirty=0.7,
        chrome=False,
        chrome_rear=False,
        buckets=True,
        lugs=26,
        seed=4.7,
        axle_f=1.75,
        axle_r=-1.75,
        nose=2.52,
        bumper_f=2.72,
        cowl=1.18,
        ws_bow=0.14,
        ws_base=1.425,
        ws_top=0.50,
        roof=2.085,
        roof_edge=2.025,
        roof_r=-0.56,
        cab_r=-0.65,
        door_f=1.02,
        door_r=-0.42,
        rocker=0.72,
        belt=1.450,
        hood_c=1.400,
        hood_f=1.310,
        hood_bow=0.012,
        hood_crown=0.022,
        hood_half=0.790,
        hood_front_half=0.745,
        wrap=0.13,
        bow=0.030,
        rake=0.03,
        lip_l=0.05,
        lip_h=0.030,
        shoulder=0.045,
        taper_z=1.9,
        taper=0.050,
        flank=[(0.60, 0.905), (0.72, 0.945), (0.90, 0.975), (1.08, 0.988), (1.22, 0.980), (1.36, 0.950), (1.48, 0.925)],
        flank_lo=0.5,
        flank_hi=1.9,
        half_sill=0.880,
        half_roof=0.705,
        rail=1.500,
        bed_f=-0.685,
        bed_r=-2.62,
        bed_low=0.78,
        bed_half=0.965,
        floor=1.07,
        bumper_r=-2.76,
        bumper_ry=0.84,
        tail_lamp=(0.11, 0.34),
        tail_y=1.22,
        tyre_r=0.468,
        tyre_w=0.330,
        rim_r=0.225,
        track=0.890,
        arch_y=0.62,
        arch_w=0.560,
        arch_h=0.500,
        arch_n=2.8,
        flare=0.030,
        flare_w=0.10,
        lines=[(1.10, 0.006, 0.014)],
        rows=[1.08, 1.10, 1.12],
        frame_y=0.74,
        floor_cab=0.88,
        fender_lo=0.930,
        fender_low=0.80,
        bumper_y=0.800,
        lamp=(0.750, 1.150),
        hood_cols=[0.34, 0.42],
        bulge=bump(0.34, 0.42, 0.024),
    ),
    # Hollis Strother's: new, dark, clean, and you can't see in.
    "strother_truck": dict(
        front=fronts.modern,
        rim="mesh",
        mirror="body",
        buckets=True,
        extra=lambda b: (b.decal("door_strother", 0.66), cabin.passenger(b)),
        dirty=0.12,
        window=True,
        glass="truck_glass_dark",
        tail="down",
        chrome=False,
        chrome_rear=False,
        floor=0.805,
        like="pickup_crew",
    ),
    # Truck Tackett's own, tailgate down.
    "tackett_truck": dict(tail="down", extra=cargo.booster, lights=False, floor=0.755, seed=6.4, like="pickup_work"),
    # Lonnie's water truck: small, tired, with a tank where the bed used to be useful.
    "water_truck": dict(
        front=fronts.small,
        extra=cargo.water_tank,
        mirror="arm",
        plate=(-0.18, -0.030, 0.006),
        dirty=1.2,
        lights=False,
        seed=5.9,
        chrome_rear=False,
        axle_f=1.40,
        axle_r=-1.40,
        nose=2.02,
        bumper_f=2.19,
        cowl=0.84,
        ws_bow=0.08,
        ws_base=1.130,
        ws_top=0.36,
        roof=1.705,
        roof_edge=1.655,
        roof_r=-0.44,
        cab_r=-0.51,
        door_f=0.70,
        door_r=-0.32,
        rocker=0.44,
        belt=1.150,
        hood_c=1.105,
        hood_f=1.062,
        hood_bow=0.006,
        hood_crown=0.014,
        hood_half=0.665,
        hood_front_half=0.645,
        wrap=0.065,
        bow=0.020,
        rake=0.10,
        lip_l=0.035,
        lip_h=0.022,
        shoulder=0.032,
        taper_z=1.55,
        taper=0.035,
        flank=[(0.36, 0.750), (0.44, 0.780), (0.58, 0.805), (0.74, 0.818), (0.88, 0.815), (1.03, 0.798), (1.17, 0.775)],
        half_sill=0.735,
        half_roof=0.605,
        rail=1.175,
        bed_f=-0.540,
        bed_r=-2.36,
        bed_low=0.50,
        bed_half=0.80,
        floor=0.76,
        bumper_r=-2.48,
        bumper_ry=0.55,
        tail_lamp=(0.09, 0.26),
        tail_y=0.90,
        tyre_r=0.348,
        tyre_w=0.215,
        rim_r=0.185,
        track=0.705,
        arch_y=0.40,
        arch_w=0.405,
        arch_h=0.405,
        arch_n=2.6,
        flare=0.016,
        lines=[(0.82, 0.006, 0.012)],
        rows=[0.80, 0.82, 0.84],
        frame_y=0.48,
        floor_cab=0.58,
        fender_lo=0.665,
        fender_low=0.53,
        bumper_y=0.538,
        lamp=(0.610, 0.850),
        wavy=0.0014,
        dents=[(1.72, 0.88, 0.10, 0.018), (0.2, 0.70, 0.13, 0.016), (-1.9, 0.80, 0.12, 0.022), (-0.9, 0.93, 0.08, 0.012)],
    ),
}


def spec(name):
    d = SPECS[name]
    d = {**BASE, **(SPECS[d["like"]] if "like" in d else {}), **d, "name": name}
    s = SimpleNamespace(**d)
    s.door_end = s.door_r if s.door2_r is None else s.door2_r
    s.half_low = float(np.interp(s.rocker, *np.array(sorted(s.flank)).T))
    return s


def paint_layout(s):
    """Doors and fenders use the lower half of the paint picture (height decides how dirty), hoods and roofs the upper half."""
    lift = s.rocker - 0.44

    def place(p, k):
        if k == 1:
            return np.stack([p[:, 2] / 4 + 0.13 * s.seed, np.clip((p[:, 0] + 1) / 4, 0.004, 0.496)], -1)
        return np.stack(
            [
                (p[:, 2] if k == 0 else p[:, 0] + 1.7) / 4 + 0.13 * s.seed + (0.5 * (p[:, 0] < 0) if k == 0 else 0),
                0.996 - np.clip((p[:, 1] - lift) / 2, 0, 1) * 0.492,
            ],
            -1,
        )

    return lambda g: by_axis(g, lambda n: np.where(np.abs(n[:, 1]) > 0.72, 1, np.where(np.abs(n[:, 0]) > np.abs(n[:, 2]), 0, 2)), place)


def dirt(s):
    """How much caliche sticks where: low down, behind the wheels, on ledges and in corners."""
    lift = s.rocker - 0.44

    def fn(p, n, shade, mat):
        y = p[:, 1] - lift
        d = 0.70 * smooth(0.66, 0.22, y) + 0.17 * smooth(1.05, 0.5, y) + 0.10 * smooth(0.5, 0.95, n[:, 1]) + 0.30 * (1 - shade) * smooth(1.6, 0.9, y)
        for z in (s.axle_f, s.axle_r):
            d = d + 0.45 * np.exp(-(((p[:, 2] - z + 0.55) / 0.35) ** 2 + ((y - 0.55) / 0.30) ** 2))
        k = {"truck_interior": 0.25, "truck_lens": 0.25, "truck_marker": 0.6, "truck_rubber": 0.9}.get(mat, 1.0)
        return np.clip(d * k * s.dirty, 0, 1)

    return fn


def color(s):
    """The scene's tint is for the paint alone. The square truck keeps a white band down its side."""

    def fn(p, n, mat):
        if mat != "truck_paint":
            return np.zeros(len(p))
        band = (np.abs(p[:, 0]) > 0.6) & (p[:, 1] > s.band[0]) & (p[:, 1] < s.band[1])
        return np.where(band, 0.0, 1.0)

    return fn


def build(name):
    s = spec(name)
    m = Model(name)
    b = Body(s, m)
    b.front_clip()
    b.cab()
    bed.bed(b, s.tail)
    bed.chassis(b)
    cabin.cabin(b)
    cabin.mirrors(b)
    sides.sides(b)
    s.front(b)
    s.extra(b)
    wheels.wheel(m, s, s.track, s.axle_f)
    wheels.wheel(m, s, s.track, s.axle_r, low=True)
    if kit.LIGHT:
        core.core(b)
    if name == "strother_truck":  # the others get their plates in scene.py, but this one drives away with his
        m.add("truck_lamps", cab_gap(b))
        for x, y, z, turn_ in plates(name):
            m.add("signs", card(0.305, 0.152, sign("plate_20")).turned("y", turn_).at(x, y, z))
    m.build({"truck_paint": paint_layout(s), "truck_glass": box_layout(1.5)}, rays=40, reach=0.9, ground=0.45, dust=dirt(s), tint=color(s))
    m.trim(around(m))
    swap = {} if s.lights else {"truck_lamps": "truck_lamps_off"}
    if name == "strother_truck":
        swap = {"truck_paint": "truck_paint_clean"}
    for sub in m.mesh.subs:
        sub[0] = swap.get(sub[0], sub[0])
    return m


def cab_light(name):
    """The roof lamp of a pickup_square, for the one whose driver left it on. What it lights up is up to a `glow` in the scene."""
    x, y, z = roof_lamp("pickup_square")
    m = Model(name)
    m.add("truck_grey", plate(rect(0.16, 0.085, 0.016), 0.010, 0.003).turned("x", 90).at(x, y, z))
    m.add("truck_lens", plate(rect(0.13, 0.060, 0.014), 0.016, 0.006).turned("x", 90).at(x, y - 0.006, z).mapped_flat(*BULB))
    return m.build({}, rays=0)


def cab_driver(name):
    """And the man himself."""
    m = Model(name)
    m.mesh = cabin.driver(spec("pickup_square"))
    return m


def roof_lamp(name):
    """Where that lamp sits, in the truck's own space."""
    b = Body(spec(name), Model("cab"))
    z = b.s.door_r + 0.52
    return 0.0, float(b.roof(np.array([0.0]), np.array([z]))[0][1]) - 0.050, z


def cab_gap(b):
    """The lit lining just inside the passenger window: a warm line along the top of the glass once that comes down an inch."""
    rim = []
    for z, y in sorted(map(tuple, b.passenger_glass.p[:, [2, 1]])):  # the upper outline of the glass
        while len(rim) > 1 and (rim[-1][0] - rim[-2][0]) * (y - rim[-2][1]) >= (rim[-1][1] - rim[-2][1]) * (z - rim[-2][0]):
            rim.pop()
        rim.append((z, y))
    z = np.linspace(rim[0][0], rim[-1][0], 40)
    y = np.interp(z, *zip(*rim))
    q = b.glasshouse(np.tile(z, 2), np.concatenate([y + 0.02, y - 0.07]), -0.06) * (-1, 1, 1)
    return oriented(q, np.tile([-1.0, 0, 0], (len(q), 1)), quads(2, len(z))).mapped_flat(*BULB)


def window(name):
    """The front passenger window of strother_truck, in the truck's own space, with the pale ground edge that shows once it is down."""
    s, m = spec("strother_truck"), Model(name)
    b = Body(s, Model("cab"))
    b.cab()
    g = b.passenger_glass
    top = g.p[g.p[:, 1] > g.p[:, 1].max() - 0.003]
    top = top[np.argsort(top[:, 2])] - (0.0015, 0, 0)
    edge = oriented(np.concatenate([top, top - (0, 0.006, 0)]), np.tile([-1.0, 0.3, 0], (2 * len(top), 1)), quads(2, len(top)))
    m.add(s.glass, g, edge.mapped_flat(0.995, 0.99))
    return m.build({}, rays=0)


def bed_lamp(name):
    """The lamp over the back window of strother_truck, in the truck's own space: it has a switch of its own."""
    m = Model(name)
    b = Body(spec("strother_truck"), Model("cab"))
    b.cab()
    b.m = m
    cargo.cargo_light(b)
    return m.build({}, rays=0)


# ---------------------------------------------------------------- things that follow the metal of one model
def plates(name):
    """Where the number plates hang: (x, y, z, turn) at the front and at the back."""
    s = spec(name)
    return (s.plate[0], s.bumper_y + s.plate[1], s.bumper_f + s.plate[2] + 0.005, 0), (0.0, s.bumper_ry, s.bumper_r - 0.053, 180)


def door_sign(name):
    """The company's name for both doors of a pickup_work."""
    m = Model(name)
    Body(spec("pickup_work"), m).decal("door_roustabout", 0.62)
    return m.build({}, rays=0, dust=lambda p, n, shade, mat: 0.25 + 0 * shade)


def roof_markers(name):
    """Five amber lamps along the front of a pickup_crew's roof."""
    m = Model(name)
    s = spec("pickup_crew")
    b = Body(s, m)
    for x in (-0.50, -0.16, 0, 0.16, 0.50):
        z = s.ws_top - s.ws_bow * 0.75 * (x / s.half_roof) ** 2 - 0.10
        p, q = b.roof(np.array([x, x]), np.array([z, z - 0.06]))
        lean = np.degrees(np.arctan2(q[1] - p[1], 0.06))
        lamp = lathe([(0.032, 0), (0.030, 0.012), (0.018, 0.022), (0, 0.025)], 12, 50).scaled(1, 1, 1.7).mapped_box(TAIL_AMBER)
        m.add("truck_marker", lamp.turned("x", lean).at(x, p[1] + 0.004, z))
        m.add(
            "truck_trim", lathe([(0.040, -0.01), (0.038, 0.006), (0.030, 0.008)], 12, 50).scaled(1, 1, 1.6).turned("x", lean).at(x, p[1] + 0.002, z)
        )
    return m.build({}, rays=0)
