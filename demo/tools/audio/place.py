"""The lot at night, the trucks, small props, and the interface.      python place.py [name ...]"""
import sys
from pieces import *
from fight import layers, bones, wet


# ---- Night air

def cricket(seconds, r, pitch, pulses, chirp, gap, level):
    """One cricket: short bursts of a nearly pure tone, a few wing strokes each."""
    x = np.zeros(n_of(seconds) + n_of(1)); t = r.uniform(0, gap); drift = 1
    while t < seconds:
        drift = np.clip(drift * np.exp(r.normal(0, 0.01)), 0.96, 1.04); f = pitch * drift
        for k in range(pulses): c = clock(chirp); place(x, np.sin(2 * np.pi * f * c * (1 - 0.02 * c / chirp)) * np.sin(np.pi * c / chirp) ** 1.5, t + k * chirp * 1.55, level * (0.55 + 0.45 * k / max(1, pulses - 1)) * r.uniform(0.9, 1.05))
        t += pulses * chirp * 1.55 + gap * np.exp(r.normal(0, 0.12)) + (r.uniform(1, 5) if r.random() < 0.05 else 0)
    return x[:n_of(seconds)]

def night(r):
    """Crickets in the mesquite, air, the highway a long way off. Stereo."""
    T, B = 30.0, 3.0; S = T + B; out = np.zeros((n_of(S), 2))
    def lay(x, pan, late=0.0): a = (pan + 1) * np.pi / 4; out[:, 0] += np.cos(a) * x; out[:, 1] += np.sin(a) * np.roll(x, n_of(late))
    for i in range(9):
        far = r.uniform(0.15, 1); x = cricket(S, r, r.uniform(4100, 5200), int(r.integers(2, 5)), r.uniform(0.012, 0.018), r.uniform(0.28, 0.62), 0.05 * far); lay(low(x, 3500 + 6000 * far, 1), r.uniform(-1, 1), r.uniform(0, 0.0006))
    for i in range(4): f = r.uniform(2700, 3300); t = clock(S); lay(0.006 * np.sin(2 * np.pi * f * t + 2 * np.sin(2 * np.pi * 0.3 * t)) * (0.5 + 0.5 * np.sin(2 * np.pi * r.uniform(28, 38) * t)) ** 2 * slow(S, r, 0.15, 0.3, 1), r.uniform(-0.9, 0.9))
    for side in (0, 1):
        out[:, side] += 0.02 * low(high(tilted(S, r, 4), 60), 900, 1) * slow(S, r, 0.12, 0.5, 1); out[:, side] += 0.004 * band(white(S, r), 1500, 7000, 1) * slow(S, r, 0.1, 0.4, 1)
    road = band(tilted(S, r, 3), 90, 520, 1); passing = sum(np.exp(-0.5 * ((clock(S) - c) / w) ** 2) for c, w in ((7, 2.4), (19, 3.1))); lay(0.02 * road * passing, -0.4)
    return seamless(out, B)

def flare(r):
    """Burning gas half a mile off: a ragged low roar that flaps in the wind."""
    T, B = 12.0, 2.0; S = T + B; x = low(high(tilted(S, r, 4.5), 38), 520, 1); flap = 0.45 + 0.55 * slow(S, r, 5) ** 1.5; gust = 0.6 + 0.4 * slow(S, r, 0.5); x = x / np.std(x) * flap * gust
    hiss = band(white(S, r), 500, 2600, 1); x += 0.1 * hiss * flap ** 2 + 0.5 * low(grains(S, r, 9, (200, 900), (0.01, 0.04), 1.6, 0.3), 1200) / 3; return seamless(x, B)

def neon(r):
    """The sign: transformer hum with a dirty edge."""
    T, B = 6.0, 0.5; S = T + B; t = clock(S); x = sum(a * np.sin(2 * np.pi * 120 * k * t + r.uniform(0, 6)) for k, a in ((1, 1), (2, 0.55), (3, 0.42), (4, 0.2), (5, 0.24), (7, 0.16), (9, 0.1), (11, 0.08), (15, 0.05), (22, 0.03)))
    buzz = high(white(S, r), 2500, 1) * np.maximum(0, np.sin(2 * np.pi * 120 * t)) ** 8; ticks = grains(S, r, 3.5, (2500, 6000), (0.002, 0.006), 1.5, 0.4); return seamless((x + 0.35 * buzz) * (0.93 + 0.07 * slow(S, r, 9)) + 0.12 * ticks, B)


# ---- Trucks

def diesel(seconds, r, rpm, load=0.3):
    """A big diesel pickup, one bang at a time. rpm can be a curve."""
    n = n_of(seconds); rpm = np.broadcast_to(np.asarray(rpm, float), n); load = np.broadcast_to(np.asarray(load, float), n); turn = np.cumsum(rpm / 60 * 4) / SR; bangs = np.searchsorted(turn, np.arange(1, int(turn[-1]))); x = np.zeros(n + n_of(0.3)); cyl = r.uniform(0.75, 1.15, 8)
    for k, i in enumerate(bangs):
        g = cyl[k % 8] * r.uniform(0.9, 1.1); s = (900 / max(rpm[min(i, n - 1)], 500)) ** 0.5; b = drop(0.09, 105 / s ** 0.2, 58, 0.012, 0.075 * s, 0.003); x[i:i + len(b)] += g * b * (0.7 + load[min(i, n - 1)])
        c = struck(0.02, ((1450, 0.006, 0.5), (2300, 0.005, 0.7), (3400, 0.004, 0.5), (780, 0.01, 0.4)), r, 0.12); x[i:i + len(c)] += 0.22 * g * r.uniform(0.6, 1.3) * c
    x = x[:n]; body = bell(bell(x, 92, 5, 1.6), 210, 4, 1.4); t = clock(seconds); fan = band(white(seconds, r), 200, 1800, 1) * (rpm / 900) ** 1.5; return body + 0.035 * fan * (1 + 0.3 * np.sin(2 * np.pi * np.cumsum(rpm / 60 * 1.7) / SR))

def engine_idle(r): T, B = 8.0, 1.0; return seamless(diesel(T + B, r, 640 + 14 * (slow(T + B, r, 1.2) - 0.5)), B)

def tire_gravel(r):
    T = 3.6; t = clock(T); push = np.interp(t, [0, 0.3, 2.6, T], [0.1, 0.8, 0.7, 0]) * (0.6 + 0.4 * slow(T, r, 6)); x = crushing(T, r, push, 0.8) / 3; return x + 0.5 * gravel(T, r, 900 * push, 1.2, 0.45, (0.2, 1), 1.6, 0.2 + push) + 0.6 * low(tilted(T, r, 4), 160) * push

def engine_leave(r):
    """Truck pulls out onto the highway and goes."""
    T = 9.0; t = clock(T); rpm = np.interp(t, [0, 0.5, 2.4, 2.75, 5.0, 5.4, 8.0, 9.0], [650, 900, 2250, 1500, 2400, 1700, 2300, 2350]); load = np.interp(t, [0, 0.4, 2.3, 2.6, 2.9, 5], [0.2, 1, 1, 0.2, 1, 0.9]); x = diesel(T, r, rpm, load); whine = np.sin(2 * np.pi * np.cumsum(rpm * 0.62) / SR) * load * 0.02; x += whine
    dirt = np.interp(t, [0, 0.4, 1.6, 2.6], [0.1, 1, 0.8, 0]); x += 0.12 * crushing(T, r, dirt, 0.9) + 0.35 * gravel(T, r, 500 * dirt, 1.3, 0.45, (0.2, 1), 1.6, 0.2 + dirt); away = 1 / (1 + (t / 3.2) ** 2.2); x = sweep(x, 600 + 14000 * away ** 1.4, 0.7, "low") * away
    return x * np.clip((T - t) / 1.5, 0, 1)

def truck_horn(r):
    """Two notes, not quite in tune with each other."""
    T = r.uniform(0.7, 1.5); t = clock(T); x = np.zeros(len(t))
    for f in (392 * r.uniform(0.985, 1.01), 494 * r.uniform(0.985, 1.01)): p = 2 * np.pi * f * t * (1 - 0.012 * np.exp(-t / 0.04)); x += np.tanh(3.2 * np.sin(p) + 1.1 * np.sin(2 * p + 0.6))
    x = bell(bell(band(x, 330, 5200, 1), 1250, 7, 1.5), 2600, 6, 1.8); return x * np.minimum(t / 0.018, 1) * np.clip((T - t) / 0.05, 0, 1)

def window(r, up):
    T = 2.3; t = clock(T); f = np.interp(t, [0, 0.12, 1.95, 2.05, T], [90, 205, 190 if up else 214, 120, 60]) * (1 + 0.012 * np.sin(2 * np.pi * 7 * t)); p = 2 * np.pi * np.cumsum(f) / SR; on = np.interp(t, [0, 0.03, 1.98, 2.06], [0, 1, 1, 0])
    motor = sum(a * np.sin(k * p + k) for k, a in ((1, 0.6), (2, 1), (3, 0.5), (4, 0.6), (6, 0.35), (8, 0.3), (12, 0.12))) * on; rub = band(white(T, r), 700, 3800, 1) * on * (0.5 + 0.5 * slow(T, r, 12)); stop = layers(0.25, (drop(0.2, 160, 80, 0.012, 0.09), 0, 1), (bones(r, ((520, 0.02, 1), (1300, 0.01, 0.7))), 0, 0.5))
    x = 0.18 * motor + 0.05 * rub; place(x, stop, 1.99, 0.5 if up else 0.35); place(x, bones(r, ((1900, 0.006, 1), (900, 0.01, 0.7)), 0.03), 0, 0.12); return low(x, 6000, 1)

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
    """A fist of worn bills slapped into a palm and thumbed."""
    x = np.zeros(n_of(0.9)); place(x, low(slap(r, 0.85), 3500), 0, 0.5); t = 0.1
    while t < 0.72: c = clock(0.03); place(x, band(white(0.03, r), 1200, 7500, 1) * np.exp(-c / 0.006) / 3, t, r.uniform(0.35, 0.8)); t += r.uniform(0.045, 0.08)
    return x + 0.2 * np.resize(rustle(r, 0.9, 1500, 8000), len(x))

def seed_crack(r):
    a = bones(r, ((2300, 0.004, 1), (3900, 0.003, 0.8), (1300, 0.006, 0.5)), 0.02); return layers(0.16, (a, 0, 1), (a[::2], r.uniform(0.014, 0.03), 0.55), (grains(0.1, r, 260, (2000, 6500), (0.001, 0.003), 1.6, 0.7), 0.01, 0.4), (wet(r, 0.05), 0.03, 0.12))

def ice(r):
    x = np.zeros(n_of(0.6))
    for _ in range(int(r.integers(4, 8))): f = r.uniform(1700, 4200); place(x, struck(0.09, ((f, 0.035, 1), (f * 1.53, 0.022, 0.7), (f * 2.27, 0.014, 0.5), (f * 0.52, 0.03, 0.3)), r, 0.05), r.uniform(0, 0.36) ** 1.3, r.uniform(0.25, 1))
    return x + 0.25 * grains(0.6, r, np.interp(clock(0.6), [0, 0.35, 0.6], [140, 60, 0]), (2500, 6500), (0.004, 0.012), 1.6, 0.3)

def tape_rip(r):
    T = r.uniform(0.42, 0.6); t = clock(T); f = np.interp(t, [0, 0.8 * T, T], [90, 240, 300]) * (1 + 0.25 * (slow(T, r, 18) - 0.5)); p = np.cumsum(f) / SR % 1; x = band(white(T, r), 900, 8500, 1) * np.exp(-p / 0.22) * np.interp(t, [0, 0.02, 0.8 * T, T], [0.5, 0.8, 1, 0.9])
    snap = band(white(0.05, r), 800, 7000, 1) * fall(0.05, 0.03); y = np.zeros(n_of(T + 0.08)); place(y, x, 0, 0.7); place(y, snap, T, 0.9); return y

def finger_snap(r): return layers(0.12, (bones(r, ((1650, 0.012, 1), (2450, 0.009, 0.8), (980, 0.012, 0.5), (3900, 0.005, 0.4)), 0.05), 0.012, 1), (band(white(0.014, r), 1500, 6000, 1), 0, 0.12), (low(slap(r, 1.1), 5000), 0.012, 0.5))
def phone_beep(r):
    t = clock(0.09); b = np.sin(2 * np.pi * 1760 * t) + 0.3 * np.sin(2 * np.pi * 3520 * t); b *= np.minimum(t / 0.003, 1) * np.clip((0.09 - t) / 0.01, 0, 1); return np.concatenate([b, np.zeros(n_of(0.07)), b])


# ---- Interface: leather, wood and steel rather than bleeps

def ui_move(r): return layers(0.07, (bones(r, ((520, 0.018, 1), (1240, 0.01, 0.7), (2600, 0.004, 0.35))), 0, 1), (drop(0.05, 190, 120, 0.008, 0.035), 0, 0.5))
def ui_pick(r): return layers(0.3, (bones(r, ((340, 0.035, 1), (690, 0.022, 0.7), (1480, 0.01, 0.5))), 0, 0.8), (drop(0.22, 130, 74, 0.02, 0.16), 0, 1), (gravel(0.12, r, 160, 1.2), 0.03, 0.1))
def ui_back(r): return layers(0.16, (bones(r, ((410, 0.02, 1), (820, 0.012, 0.6))), 0, 0.7), (drop(0.12, 150, 92, 0.012, 0.07), 0.028, 0.8))

def read_in(r):
    """The world is pulled away: air rushes in, then the floor drops out."""
    T = 1.3; t = clock(T); a = 0.34; pull = np.where(t < a, (t / a) ** 3, np.exp(-(t - a) / 0.05)); air = sweep(tilted(T, r, 2), np.interp(t, [0, a, T], [300, 2600, 300]), 0.9) * pull; deep = np.sin(2 * np.pi * np.cumsum(np.interp(t, [0, a, T], [38, 62, 33])) / SR) * np.interp(t, [0, a, a + 0.05, T], [0, 0.5, 1, 0]) ** 1.3
    return 0.4 * air / np.abs(air).max() + 0.8 * deep

def read_out(r):
    """And slammed back."""
    T = 0.9; t = clock(T); burst = low(tilted(T, r, 2.5), 5200, 1) * np.minimum(t / 0.004, 1) * np.exp(-t / 0.09); return drive(0.45 * burst / np.abs(burst).max() + drop(T, 118, 40, 0.05, 0.55, 0.004), 1.7)


TABLE = {
    "night": (night, 1, -38, dict(loop=True, quality=4)), "flare": (flare, 1, -24, dict(loop=True, quality=3)), "neon": (neon, 1, -28, dict(loop=True, quality=3)), "engine_idle": (engine_idle, 1, -20, dict(loop=True, quality=4)),
    "engine_leave": (engine_leave, 1, -18, dict(quality=4)), "tire_gravel": (tire_gravel, 2, -20), "truck_horn": (truck_horn, 4, -13), "window_down": (window_down, 1, -24, dict(quality=4)), "window_up": (window_up, 1, -24, dict(quality=4)),
    "bell": (bell_, 1, -17), "money": (money, 2, -24), "seed_crack": (seed_crack, 4, -27), "can_open": (can_open, 2, -20), "ice": (ice, 3, -24), "tape_rip": (tape_rip, 3, -22), "finger_snap": (finger_snap, 2, -22), "phone_beep": (phone_beep, 1, -24),
    "ui_move": (ui_move, 3, -27), "ui_pick": (ui_pick, 2, -21), "ui_back": (ui_back, 2, -24), "read_in": (read_in, 1, -17, dict(floor=22)), "read_out": (read_out, 1, -13, dict(floor=24)),
}

if __name__ == "__main__": build(TABLE, sys.argv[1:])
