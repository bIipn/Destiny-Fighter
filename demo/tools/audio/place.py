"""The lot at night, the trucks, small props, and the interface.      python place.py [name ...]"""
import sys
from pieces import *
from fight import layers, bones, wet


# ---- Night air

def air(name, lo, hi=16000):
    """A quiet outdoor recording with its rumble gone and its level held."""
    x = low(high(load(fetch.path(name)), lo, 2), hi, 1); e = np.sqrt(low(x ** 2, 0.6, 1).clip(1e-12)); x = x / np.maximum(e, 0.4 * e.max()); return x / np.std(x)

def night(r):
    """Crickets in the mesquite, air, the highway a long way off. Stereo."""
    T, B = 30.0, 3.0; S = T + B; out = np.zeros((n_of(S), 2)); song = air("summer_night", 900); n = n_of(S)
    for side, at in ((0, 0.4), (1, 15.3)): out[:, side] += 0.5 * song[n_of(at):n_of(at) + n] + 0.22 * low(np.roll(song, n_of(7.7 * (1 - 2 * side)))[:n], 6000, 1)      # two halves of the same field, one for each ear
    for name, pan, gain in (("crickets1", -0.6, 0.35), ("crickets2", 0.7, 0.16)): x = slivers([air(name, 1200)], S, r, gain, 1.0, (1.6, 3.2)); a = (pan + 1) * np.pi / 4; out[:, 0] += np.cos(a) * x; out[:, 1] += np.sin(a) * np.roll(x, n_of(0.0004))
    wind = air("wind", 45, 900)
    for side in (0, 1): out[:, side] += 0.4 * slivers([wind], S, r, 1.0, 1.0, (3.0, 5.0)) * slow(S, r, 0.12, 0.4, 1)
    road = band(tilted(S, r, 3), 90, 520, 1); passing = sum(np.exp(-0.5 * ((clock(S) - c) / w) ** 2) for c, w in ((7, 2.4), (19, 3.1))); out += (0.35 * road / np.std(road) * passing)[:, None] * np.array([0.8, 0.5]); return seamless(out, B)

def flare(r):
    """Burning gas half a mile off: a ragged low roar that flaps in the wind."""
    T, B = 12.0, 2.0; S = T + B; x = low(high(tilted(S, r, 4.5), 38), 520, 1); flap = 0.45 + 0.55 * slow(S, r, 5) ** 1.5; gust = 0.6 + 0.4 * slow(S, r, 0.5); x = x / np.std(x) * flap * gust
    hiss = band(white(S, r), 500, 2600, 1); x += 0.1 * hiss * flap ** 2 + 0.5 * low(grains(S, r, 9, (200, 900), (0.01, 0.04), 1.6, 0.3), 1200) / 3; return seamless(x, B)

def neon(r):
    """The sign: transformer hum with a dirty edge."""
    T, B = 6.0, 0.5; S = T + B; t = clock(S); x = sum(a * np.sin(2 * np.pi * 120 * k * t + r.uniform(0, 6)) for k, a in ((1, 1), (2, 0.55), (3, 0.42), (4, 0.2), (5, 0.24), (7, 0.16), (9, 0.1), (11, 0.08), (15, 0.05), (22, 0.03)))
    buzz = high(white(S, r), 2500, 1) * np.maximum(0, np.sin(2 * np.pi * 120 * t)) ** 8; ticks = grains(S, r, 3.5, (2500, 6000), (0.002, 0.006), 1.5, 0.4); return seamless((x + 0.35 * buzz) * (0.93 + 0.07 * slow(S, r, 9)) + 0.12 * ticks, B)


# ---- Trucks

def diesel(seconds, r, speed=1.0, load=0.4):
    """A big pickup: a real one idling, played faster as it revs. speed can be a curve (1 = idling), load = how hard it pulls."""
    n = n_of(seconds); speed = np.broadcast_to(np.asarray(speed, float), n); load = np.broadcast_to(np.asarray(load, float), n); far = int(speed.sum()) + SR; base = slivers([air("idle1", 28)[:n_of(3.7)]], far / SR, r, 1.0, 1.0, (1.4, 2.6)); top = slivers([air("idle2", 180)], far / SR, r, 1.0, 1.0, (1.2, 2.4)); at = np.cumsum(speed)
    x, y = (np.interp(at, np.arange(len(z)), z) for z in (base, top)); return drive((x + 0.35 * y) * (0.55 + load) / 3, 1.3) * (0.6 + 0.4 * load)

def engine_idle(r): T, B = 9.0, 1.2; return seamless(diesel(T + B, r), B)

def tire_gravel(r):
    T = 3.6; t = clock(T); push = np.interp(t, [0, 0.3, 2.6, T], [0.1, 0.8, 0.7, 0]) * (0.6 + 0.4 * slow(T, r, 6)); x = crushing(T, r, push, 0.8) / 3; return x + 0.5 * gravel(T, r, 900 * push, 1.2, 0.45, (0.2, 1), 1.6, 0.2 + push) + 0.6 * low(tilted(T, r, 4), 160) * push

def engine_leave(r):
    """Truck pulls out onto the highway and goes."""
    T = 9.0; t = clock(T); speed = np.interp(t, [0, 0.5, 2.4, 2.75, 5.0, 5.4, 8.0, 9.0], [1.0, 1.35, 2.7, 1.9, 2.9, 2.1, 2.7, 2.75]); pull = np.interp(t, [0, 0.4, 2.3, 2.6, 2.9, 5], [0.3, 1, 1, 0.3, 1, 0.9]); x = diesel(T, r, speed, pull)
    dirt = np.interp(t, [0, 0.4, 1.6, 2.6], [0.1, 1, 0.8, 0]); x += 0.1 * crushing(T, r, dirt, 0.9); away = 1 / (1 + (t / 3.2) ** 2.2); return sweep(x, 600 + 14000 * away ** 1.4, 0.7, "low") * away * np.clip((T - t) / 1.5, 0, 1)

HORNS = (("horn2", 1.09, 3.25, 0.84), ("horn", 0.0, 0.36, 0.8), ("horn2", 3.77, 4.72, 0.86), ("horn3", 0.17, 1.1, 0.88))
def truck_horn(r, k=iter(range(99))):
    """Four real horns, slowed a little: they are on trucks."""
    name, a, b, speed = HORNS[next(k) % 4]; x = high(load(fetch.path(name)), 220, 2)[n_of(a):n_of(b)]; return respeed(edges(x, 0.003, 0.05), speed)

def body(r, count, lo, hi, decay):
    """What a knock shakes: a door skin, a cooler. A handful of short, damped notes."""
    t = clock(max(0.02, 5 * decay)); return sum(r.uniform(0.3, 1) * np.sin(2 * np.pi * f * t + r.uniform(0, 6)) * np.exp(-t / (decay * r.uniform(0.4, 1.3) * (lo / f) ** 0.4)) for f in np.exp(r.uniform(np.log(lo), np.log(hi), count)))

def window(r, up):
    """A power window heard from beside the truck: a small tired motor inside a door, glass dragging on rubber, and the stop. Tuned by listening to it over the idling engine."""
    T, end = 2.3, 1.98; t = clock(T); on = np.interp(t, [0, 0.012, end, end + 0.05], [0, 1, 1, 0]); unit = lambda x: x / np.std(x)
    f = (166 if up else 174) * np.interp(t, [0, 0.065, end - 0.12, end, T], [0.35, 1, 0.98 if up else 1.02, 0.62, 0.2]) * (1 + 0.026 * (slow(T, r, 7.4) - 0.5) + 0.013 * (slow(T, r, 60) - 0.5)); turn = 2 * np.pi * np.cumsum(f) / SR
    hum = sum(db(-7.2 * np.log2(k)) * (0.165 if k % 2 and k > 1 else 1) * r.uniform(0.45, 1) * np.sin(k * turn + r.uniform(0, 6)) for k in range(1, 32)); gear = np.sin(3.2 * turn) * (1 + 0.17 * np.sin(turn)) + 0.5 * np.sin(6.4 * turn + 1)
    air_ = band(white(T, r), 410, 4000, 1) * (1 + 0.26 * np.sin(turn)); rubber = band(slivers(fabric(), T, r, 1.0, 0.6, (0.08, 0.2)), 500, 3000, 1) * (0.3 + 0.7 * slow(T, r, 7)); x = unit(hum) + 0.13 * unit(gear) + 0.4 * unit(air_) + 0.21 * unit(rubber)
    x = unit(on * (unit(x) + 2.8 * unit(np.convolve(x, body(r, 13, 90, 3200, 0.037))[:len(x)]))); stop = layers(0.3, (drop(0.25, 150, 75, 0.012, 0.09), 0, 1), (low(hit(r, "door", 1.1, 1.2)[:n_of(0.25)], 1500), 0, 0.8)); place(x, stop / np.abs(stop).max(), end, 9); return low(high(x, 188, 1), 8000, 1)

def window_down(r): return window(r, False)
def window_up(r): return window(r, True)


# ---- Props

def can_open(r):
    x = load(fetch.path("can1" if r.random() < 0.5 else "can2")); m = np.abs(x); a = np.argmax(m > 0.2 * m.max()); return high(x[max(0, a - 60):a + n_of(1.1)], 120)

def bell_(r):
    """Lonnie's phone alarm: a rooster through a speaker the size of a dime, twice."""
    x = load(fetch.path("rooster")); m = np.abs(x); a = np.argmax(m > 0.12 * m.max()); x = x[a:a + n_of(1.75)]; x = x / np.abs(x).max(); x = squash(x * 4, 0.7); x = np.round(low(x, 5200, 4) * 90) / 90; x = bell(band(drive(x, 2.2), 620, 5200, 2), 2300, 7, 1.6)
    return np.concatenate([edges(x, 0.002, 0.03), np.zeros(n_of(0.34)), edges(x, 0.002, 0.03)])

def money(r):
    """A roll of worn bills, thumbed: each one bends, lets go and flaps onto the last."""
    x = np.zeros(n_of(1.15)); place(x, low(slap(r, 0.8), 3000), 0, 0.12); t = 0.1
    while t < 0.95:
        d = 0.097 * r.uniform(0.8, 1.25); c = np.arange(n_of(d)) / n_of(d); f = slivers(fabric(), d, r, 1.0, 0.21, (0.02, 0.05)); f = band(0.58 * f / np.std(f) + 0.42 * white(d, r), 870, 3200, 1); tick = band(white(0.004, r), 1500, 8000, 1) * fall(0.004, 0.0015)
        place(x, f * np.minimum(c / 0.63, 1) ** 1.5 * (1 - c) ** 0.47, t, r.uniform(0.5, 1)); place(x, tick / np.abs(tick).max(), t + 0.63 * d, r.uniform(0.35, 0.95)); t += 0.057 * r.uniform(0.8, 1.3)
    return x

def _bend(d, r, lo=900, hi=5200):
    """One worn bill: it bends and rubs, louder and louder, and lets go."""
    c = np.arange(n_of(d)) / n_of(d); f = slivers(fabric(), d, r, 1.0, 0.24, (0.02, 0.05)); return band(0.6 * f / np.std(f) + 0.4 * white(d, r), lo, hi, 1) * np.minimum(c / 0.6, 1) ** 1.6 * (1 - c) ** 0.5

def cash_peel(r):
    """A thumb pushes a bill off the stack: it slides, snaps free and flutters once."""
    d = r.uniform(0.085, 0.115); rub = _bend(d, r); tick = band(white(0.005, r), 1400, 8500, 1) * fall(0.005, 0.0016); flap = _bend(0.07, r, 600, 3000)[::-1]
    return layers(0.26, (rub / np.abs(rub).max(), 0, 0.5), (tick / np.abs(tick).max(), 0.62 * d, r.uniform(0.55, 0.9)), (flap / np.abs(flap).max(), d + 0.012, 0.32))

def cash_tap(r):
    """The edge of a stack on the hood of a truck: paper first, and under it the sheet of steel."""
    steel = low(hit(r, "panel", 1.15, 1.3), 1500, 1); edge = low(slap(r, 0.9), 2600); rub = _bend(0.05, r)
    return layers(0.3, (edge / np.abs(edge).max(), 0, 0.8), (steel[:n_of(0.25)] / np.abs(steel).max(), 0.001, 0.42), (rub / np.abs(rub).max(), 0.03, 0.2))

def cash_slap(r):
    """Five hundred dollars into an open hand: skin, twenty-five sheets of paper giving way, and the fingers closing on them."""
    skin = low(slap(r, 0.78), 4200, 1); weight = low(hit(r, "smack", 0.7, 0.8), 700, 1); leaves = np.zeros(n_of(0.5)); t = 0.004
    while t < 0.07: b = _bend(0.03, r, 1200, 6500); place(leaves, b / np.abs(b).max(), t, r.uniform(0.3, 0.8)); t += r.uniform(0.006, 0.012)
    for t in (0.20, 0.27, 0.35): b = _bend(0.09, r, 800, 4200); place(leaves, b / np.abs(b).max(), t, r.uniform(0.16, 0.3))
    return layers(0.55, (skin / np.abs(skin).max(), 0, 1), (weight[:n_of(0.3)] / np.abs(weight).max(), 0, 0.7), (leaves, 0, 0.5))

def cash_rake(r):
    """A hand rakes what is left over the edge of the hood."""
    T = 0.55; t = clock(T); f = slivers(fabric(), T, r, 1.0, 0.3, (0.03, 0.07)); x = band(f / np.std(f) + 0.35 * white(T, r), 700, 5000, 1) * np.interp(t, [0, 0.06, 0.30, 0.42, T], [0, 0.55, 1, 0.5, 0]) ** 1.3; x = x / np.abs(x).max()
    for at in (0.07, 0.15, 0.21, 0.29, 0.33, 0.37): b = _bend(0.05, r, 1200, 6500); place(x, b / np.abs(b).max(), at, r.uniform(0.3, 0.6))
    return x

def press_stud(r):
    """The snap on a shirt pocket: two small cups of brass, and the cloth behind them."""
    cup = lambda f, d: struck(0.06, ((f, d, 1), (1.52 * f, 0.7 * d, 0.6), (2.31 * f, 0.5 * d, 0.45)), r, 0.02); click = band(white(0.003, r), 2000, 9000, 1) * fall(0.003, 0.0008)
    return layers(0.16, (cup(3100, 0.0045), 0.004, 0.7), (click / np.abs(click).max(), 0.0035, 0.9), (cup(2500, 0.006), 0.019, 0.8), (click / np.abs(click).max(), 0.0185, 1), (low(slap(r, 0.6), 500), 0.017, 0.5))

CRACKS = (("cracks1", 1.117), ("cracks1", 2.275), ("cracks2", 2.491), ("cracks1", 0.715))
def seed_crack(r, k=iter(CRACKS)):
    """A sunflower seed between the teeth: the shell gives, then one small bite."""
    name, at = next(k); return layers(0.34, (piece(name, at, at + 0.055, 200), 0, 1), (respeed(piece("bite", 0.026, 0.2, 200), r.uniform(0.95, 1.25)), r.uniform(0.1, 0.17), r.uniform(0.35, 0.5)))

def ice(r):
    """A hand goes into the cooler: one scoop, then the cubes settle. They are stones, knocked together a little too fast."""
    T = 0.85; x = np.zeros(n_of(T)); cube = lambda name, lo, hi: respeed(piece(f"{name}{r.integers(1, 4)}", 0, 0.8, 350), r.uniform(lo, hi))
    for k in range(int(r.integers(5, 8))): c = cube("clack", 1.15, 1.6); place(x, c / np.abs(c).max(), 0 if k == 0 else r.uniform(0, 0.42) ** 1.1, 1 if k == 0 else r.uniform(0.25, 0.8))
    for _ in range(3): c = cube("tick", 1.0, 1.35); place(x, c / np.abs(c).max(), r.uniform(0.05, 0.5), r.uniform(0.25, 0.6))
    box = band(np.convolve(x, body(r, 9, 170, 900, 0.018))[:len(x)], 120, 1200, 1); return low(x + 0.3 * box / np.abs(box).max() * np.abs(x).max(), 6500, 1) * np.interp(clock(T), [0, 0.6, T], [1, 1, 0])

RIPS = ((1.08, 1.34, 0.83, "peel1", 0.60, 0.76, 1.27, 0.09), (2.09, 2.32, 0.72, "peel2", 0.40, 0.50, 1.69, 0.09), (0.03, 0.31, 0.75, "peel1", 2.695, 2.80, 1.59, 0.04))
def tape_rip(r, k=iter(RIPS)):
    """A length of tape pulled off a real roll, then torn across."""
    a, b, speed, name, c, d, tear, gap = next(k); pull, torn = respeed(piece("tape", a, b), speed), piece(name, c, d); x = np.zeros(len(pull) + len(torn) + n_of(gap)); place(x, pull / np.std(pull), 0); place(x, torn / np.std(torn), len(pull) / SR + gap, tear); return squash(high(x, 250), 5)

def finger_snap(r, k=iter(("snap1", "snap2"))): x = high(load(fetch.path(next(k))), 500, 3); return edges(x[np.argmax(np.abs(x) > 0.5 * np.abs(x).max()) - 100:], 0.001, 0.03)

def phone_beep(r):
    t = clock(0.09); b = np.sin(2 * np.pi * 1760 * t) + 0.3 * np.sin(2 * np.pi * 3520 * t); b *= np.minimum(t / 0.003, 1) * np.clip((0.09 - t) / 0.01, 0, 1); return np.concatenate([b, np.zeros(n_of(0.07)), b])


# ---- Interface: leather, wood and steel rather than bleeps

def ui_move(r): return layers(0.07, (bones(r, ((520, 0.018, 1), (1240, 0.01, 0.7), (2600, 0.004, 0.35))), 0, 1), (drop(0.05, 190, 120, 0.008, 0.035), 0, 0.5))
def ui_pick(r): return layers(0.3, (bones(r, ((340, 0.035, 1), (690, 0.022, 0.7), (1480, 0.01, 0.5))), 0, 0.8), (drop(0.22, 130, 74, 0.02, 0.16), 0, 1), (gravel(0.12, r, 160, 1.2), 0.03, 0.1))
def ui_back(r): return layers(0.16, (bones(r, ((410, 0.02, 1), (820, 0.012, 0.6))), 0, 0.7), (drop(0.12, 150, 92, 0.012, 0.07), 0.028, 0.8))

def read_in(r):
    """The world is pulled away: air rushes in, the floor drops a little, and it is quiet in time to hear a boot."""
    T = 0.9; t = clock(T); a = 0.26; pull = np.where(t < a, (t / a) ** 3, np.exp(-(t - a) / 0.045)); air_ = sweep(tilted(T, r, 2), np.interp(t, [0, a, T], [300, 2600, 300]), 0.9) * pull; deep = band(tilted(T, r, 4), 34, 78, 2) * np.interp(t, [0, a, a + 0.03, 0.62, T], [0, 0.4, 1, 0.12, 0]) ** 1.5
    return 0.55 * air_ / np.abs(air_).max() + 0.4 * deep / np.abs(deep).max()

def read_out(r):
    """And slammed back: a body blow of air with the door of the night behind it."""
    T = 0.95; t = clock(T); burst = low(tilted(T, r, 2.5), 4200, 1) * np.minimum(t / 0.004, 1) * np.exp(-t / 0.13) * (0.7 + 0.3 * slow(T, r, 30)); boom = low(tilted(T, r, 5), 130, 2) * np.minimum(t / 0.006, 1) * np.exp(-t / 0.2)
    return drive(layers(T, (burst / np.abs(burst).max(), 0, 0.6), (boom / np.abs(boom).max(), 0, 0.8), (low(hit(r, "thud", 0.6, 0.7), 900), 0, 0.9), (drop(0.5, 92, 40, 0.05, 0.3, 0.004), 0, 0.35)), 1.6)


TABLE = {
    "night": (night, 1, -30, dict(loop=True, quality=5)), "flare": (flare, 1, -24, dict(loop=True, quality=3)), "neon": (neon, 1, -28, dict(loop=True, quality=3)), "engine_idle": (engine_idle, 1, -20, dict(loop=True, quality=4)),
    "engine_leave": (engine_leave, 1, -18, dict(quality=4)), "tire_gravel": (tire_gravel, 2, -20), "truck_horn": (truck_horn, 4, -14), "window_down": (window_down, 1, -26, dict(quality=4, picks=(18,))), "window_up": (window_up, 1, -26, dict(quality=4, picks=(4,))),
    "bell": (bell_, 1, -17), "money": (money, 2, -24), "cash_peel": (cash_peel, 5, -29), "cash_tap": (cash_tap, 2, -25), "cash_slap": (cash_slap, 1, -18), "cash_rake": (cash_rake, 1, -25), "press_stud": (press_stud, 1, -25), "seed_crack": (seed_crack, 4, -27), "can_open": (can_open, 2, -20), "ice": (ice, 3, -24), "tape_rip": (tape_rip, 3, -22), "finger_snap": (finger_snap, 2, -22), "phone_beep": (phone_beep, 1, -24),
    "ui_move": (ui_move, 3, -27), "ui_pick": (ui_pick, 2, -21), "ui_back": (ui_back, 2, -24), "read_in": (read_in, 1, -20, dict(floor=26)), "read_out": (read_out, 1, -13, dict(floor=24)),
}

if __name__ == "__main__": build(TABLE, sys.argv[1:])
