"""Pumpjack: everything a dead lease leaves behind, and it got up. The horse head of an oil pump on its walking beam for a head, two work lamps that still burn, a gearbox for a chest, rams and pump barrels for arms, skid iron for feet."""
import numpy as np

import body as bd
import faces
import field as fd
import heads
import hide
import iron as ir
import noise
import parts as pt
from noise import over, soft, step

ID = "pumpjack"; PARTS = ("rubber", "hose"); LENS = .046; HINGE = (0, -.112, .066)
ROD, ARMS, FLAP = [55, 57, 58], {"L ": [59, 60], "R ": [61, 62]}, [63, 64, 65]


def bones():
    b = bd.Body(clav=(.13, 1.55, -.03), shoulder=.25, upper=.33, fore=.35, thigh=(.17, 0, 0), leg=.42, calf=.42, neck=(0, .14, .06), head=(0, .05, .09), spine=(.13, .17, .17), hand=1.55, foot=1.5)
    F = frame(b); b.face(eye=F(*EYE), lip=F(0, -.215, .200), cheek=F(.070, -.05, .13), brow=F(.118, .115, .07), nose=F(0, .02, .272)); b.loose(ROD, [F(0, -.10, .285), F(0, -.10, .285) - (0, .235, 0), F(0, -.10, .285) - (0, .43, 0)], "Head"); b.loose(FLAP, b["Pelvis"] + np.array([(0, -.045, .125), (0, -.165, .135), (0, -.285, .135)]), "Pelvis")
    for side, bones_ in ARMS.items(): s = 1 if side == "L " else -1; p = F(s * .105, -.085, -.445); b.loose(bones_, [p, p - (0, .30, 0)], "Head")
    return b


EYE = (.118, .056, .082)


def frame(b): return heads.Frame(b["Head"] + (0, .112, -.012), nod=5, size=1.0)


# ---------------------------------------------------------------- what bends: rubber boots and hoses
def sculpt(b):
    f = fd.Field(PARTS); ru = dict(part="rubber"); pe, sp, s1, s2, ne, he = (b[n] for n in ("Pelvis", "Spine", "Spine1", "Spine2", "Neck", "Head"))
    f.cone(pe - (0, .02, 0), sp, .120, .115, k=.02, bone="Pelvis", **ru); f.cone(sp, s1, .115, .125, k=.02, bone="Spine", **ru); f.cone(s1, s1 + (0, .06, 0), .125, .12, k=.02, bone="Spine1", **ru); f.cone(s2 + (0, .06, .01), ne, .098, .080, k=.03, bone="Spine2", **ru); f.cone(ne, he + (0, .055, -.02), .080, .066, k=.03, bone="Neck", **ru)
    for side in ("L ", "R "):
        s = 1 if side == "L " else -1; sh, el, wr, hi, kn, an = (b[side + n] for n in ("UpperArm", "Forearm", "Hand", "Thigh", "Calf", "Foot")); f.cone(b[side + "Clavicle"], sh, .080, .078, k=.02, bone=side + "Clavicle", **ru); f.cone(sh, b.between(side + "UpperArm", side + "Forearm", .22), .078, .060, k=.02, bone=side + "UpperArm", **ru); f.cone(b.between(side + "UpperArm", side + "Forearm", .8), el, .040, .040, k=.01, bone=side + "UpperArm", **ru); f.cone(el, b.between(side + "Forearm", side + "Hand", .2), .040, .042, k=.01, bone=side + "Forearm", **ru); f.cone(b.between(side + "Forearm", side + "Hand", .88), b.at(side + "Hand", .02), .034, .034, k=.01, bone=side + "Forearm", **ru)
        f.cone(pe + (s * .06, -.01, 0), hi, .095, .095, k=.02, bone="Pelvis", **ru); f.cone(hi, b.between(side + "Thigh", side + "Calf", .24), .095, .074, k=.02, bone=side + "Thigh", **ru); f.cone(b.between(side + "Thigh", side + "Calf", .85), kn, .048, .048, k=.01, bone=side + "Thigh", **ru); f.cone(kn, b.between(side + "Calf", side + "Foot", .18), .048, .050, k=.01, bone=side + "Calf", **ru); f.cone(b.between(side + "Calf", side + "Foot", .85), an, .050, .052, k=.01, bone=side + "Calf", **ru); f.cone(an, an - (0, .05, 0), .052, .056, k=.01, bone=side + "Foot", **ru)
        for pts, r, bone in hoses(b, side): f.line(fd.curve(pts, 16), r, k=.002, bone=bone, part="hose")
    f.body = b; return f


def hoses(b, side):
    """Pressure lines from the gearbox to the rams: they hang in bows behind the shoulders and along the arms."""
    s = 1 if side == "L " else -1; u, l = side + "UpperArm", side + "Forearm"; a = lambda n, x, y, z: b.at(n, x, y, z)  # noqa: E731
    back = b.R[bd.B[u]][:, 1]; o = 1 if back[2] < 0 else -1; q = [(s * .13, 1.50, -.15), (s * .24, 1.60, -.20), (s * .36, 1.58, -.17), tuple(a(u, .07, o * .095, 0)), tuple(a(u, .19, o * .098, 0))]; out = [(q, .0135, side + "Clavicle")]
    if s > 0: out.append(([(.17, 1.47, -.15), (.29, 1.54, -.235), (.42, 1.50, -.19), tuple(a(u, .12, o * .100, .035)), tuple(a(u, .22, o * .092, .03))], .0105, side + "Clavicle"))
    out.append(([tuple(a(u, .24, o * .078, 0)), tuple(a(u, .31, o * .115, 0)), tuple(a(l, .04, o * .115, 0)), tuple(a(l, .12, o * .080, 0))], .0115, u)); return out


def relief(f, p, M, own, fine):
    ru = M[:, 0]; q = f.local(p, own); wave = np.cos(q[:, 0] * 6.2832 / .034); big, mid = soft(p, 12, 3, seed=3), soft(p, 60, 2, seed=4); crack = np.zeros(len(p)); h = ru * (.0075 * wave + .0020 * big) + (1 - ru) * .0006 * np.cos(q[:, 0] * 6.2832 / .009)
    if fine: l, crack = hide.leather(p, 3, .8); h = h - ru * .0012 * crack + ru * .0004 * mid
    return h, dict(big=big, mid=mid, wave=wave, crack=crack, ru=ru)


def paint(k):
    p = k.p; fine = soft(p, 150, 2, seed=5); c = np.array((.034, .032, .033)) * (1 + .5 * k.mid + .4 * fine)[:, None]; c = over(c, (.075, .066, .056), k.ru * step(.0, .9, k.wave + .5 * k.mid) * .7); c = over(c, (.014, .012, .011), k.ru * k.crack * .7); dust = np.clip(step(.2, .9, k.N[:, 1] + .3 * k.mid) * .65, 0, 1); c = over(c, np.array((.27, .205, .140)) * (1 + .3 * fine)[:, None], dust); oil = step(.25, .6, k.big + .3 * k.mid) * .6; c = over(c, (.016, .013, .011), oil); c *= (.45 + .55 * step(.05, .6, k.ao))[:, None]
    return {"colour": np.clip(c, .004, 1), "rough": np.clip(noise.mix(.78 + .1 * k.mid + .15 * dust, .32, oil), .2, 1), "bare": np.full(len(p), .1)}


# ---------------------------------------------------------------- the horse head and its beam
UP = np.array([(.055, -.095), (.085, -.101), (.112, -.080), (.134, -.099), (.158, -.071), (.180, -.094), (.206, -.063), (.224, -.087), (.264, -.055), (.272, -.01), (.270, .05), (.257, .11), (.232, .17), (.194, .225), (.152, .264), (.118, .257), (.094, .20), (.074, .13), (.055, .085)])
LOW = np.array([(.072, -.130), (.096, -.168), (.146, -.210), (.196, -.228), (.230, -.210), (.252, -.155), (.262, -.105), (.264, -.080), (.227, -.107), (.206, -.086), (.181, -.115), (.159, -.094), (.135, -.121), (.112, -.103), (.088, -.121)])
BITE = np.array([(.070, -.108), (.112, -.092), (.134, -.110), (.158, -.083), (.180, -.104), (.206, -.075), (.226, -.097), (.264, -.067)])          # the middle of the cut


def head(y, b):
    F = frame(b); X, Y, Z = F.way(1, 0, 0), F.way(0, 1, 0), F.way(0, 0, 1); H = "Head"
    for o, jaw in ((UP, 0), (LOW, 1)):
        for s in (1, -1): y.add(ir.plate(o, F(s * .064, 0, 0), Z, Y, .010, .0022), H, "chalk", "head", 1.5, jaw)
        c = o.mean(0); y.add(ir.plate(c + (o - c) * .86, F(0, 0, 0), Z, Y, .060, .002), H, "cast", "head", .5, jaw)
    front = np.array([F(0, h, z) for z, h in UP[8:15]]); y.add(ir.sweep(front, X, ir.broken(ir.box(.150, .010), .002)), H, "chalk", "head", 1.5); low = np.array([F(0, h, z) for z, h in LOW[2:8]]); y.add(ir.sweep(low, X, ir.broken(ir.box(.146, .010), .002)), H, "chalk", "head", 1.5, 1)
    for s in (1, -1):
        y.add(ir.sweep(np.array([F(s * .046, h, z + .008) for z, h in UP[8:15]]), X, ir.box(.007, .012)), H, "rust", "head"); y.add(ir.plate([(-.034, -.026), (.036, -.030), (.030, .030), (-.028, .034)], F(s * .071, .165, .165), Z, Y, .006, .0015), H, "primer" if s > 0 else "rust", "head", 1.3)      # a patch somebody welded on
        y.bolts([F(s * .070, h, z) for z, h in ((.082, .05), (.082, -.045), (.082, .0), (.118, .222), (.235, .135), (.250, .0))], X * s, H, .0075, sheet="head"); y.bolts([F(s * .070, h, z) for z, h in ((.120, -.170), (.225, -.180))], X * s, H, .0075, sheet="head", jaw=1)
        y.add(ir.lathe(F(s * .066, *HINGE[1:]), F(s * .090, *HINGE[1:]), ir.rows((0, .010, .027), (.010, .024, .017), edge=.002), 16), H, "cast", "head")
        # the bridle: two wire ropes from the top of the head over its front, past the mouth
        rope = [F(s * .030, .272, .128)] + [F(s * .030, h + .004 * (i > 4), z + .010) for i, (z, h) in enumerate(UP[14:7:-1])] + [F(s * .030, -.10, .285)]; v, f_, a = pt.tube(fd.curve(rope, 22), .0055, 6); y.add((v, f_, a[:, :1]), H, "zinc", "head", .8)
    # the walking beam, from behind the head to where the pitman arms hang
    y.add(ir.sweep([F(0, -.008, z) for z in (.074, -.12, -.505)], X, ir.broken(ir.ibeam(.112, .158, .012, .014), .0015)), H, "chalk", "head", 1.1)
    for z in (-.06, -.25, -.40):
        for s in (1, -1): y.add(ir.block(F(s * .030, -.008, z), (.046, .126, .009), X, Y, .0015), H, "chalk", "head", .8)
    y.add(ir.block(F(0, -.110, -.030), (.130, .050, .120), X, Y, .006), H, "cast", "head"); y.add(ir.lathe(F(-.085, -.120, -.030), F(.085, -.120, -.030), ir.rows((0, .016, .026), (.016, .154, .034), (.154, .170, .026)), 18), H, "cast", "head"); y.add(ir.sweep([F(-.135, -.085, -.445), F(.135, -.085, -.445)], Y, ir.broken(ir.box(.060, .050), .005)), H, "rust", "head", .8); y.add(ir.block(F(0, -.040, -.445), (.085, .040, .080), X, Y, .004), H, "cast", "head")
    y.bolts([F(x, .073, z) for x in (.036, -.036) for z in (.03, -.03, -.36, -.46)], Y, H, .0085, sheet="head"); y.add(ir.plate(ir.disc(.040, 14), F(0, .078, -.20), X, Z, .012, .002), H, "red", "head"); y.add(ir.lathe(F(0, .070, -.20), F(0, .118, -.20), ir.rows((0, .030, .012), (.030, .048, .020)), 12), H, "red", "head")
    # what hangs from the bridle in front of his chest like a tie: the carrier bar, and a bit of polished rod
    p, q, e = (b.P[i] for i in ROD); one, two = bd.NAMES[ROD[0]], bd.NAMES[ROD[1]]
    for s in (1, -1): v, f_, a = pt.tube(np.linspace(p + (s * .030, 0, 0), q + (s * .030, .012, 0), 5), .0055, 6); y.add((v, f_, a[:, :1]), one, "zinc", "head", .8)
    y.add(ir.block(q, (.110, .034, .040), edge=.004), two, "chalk", "head"); y.add(ir.lathe(q + (0, .075, 0), e, ir.rows((0, .245, .0125), (.245, .27, .017), edge=.002), 12), two, "chrome", "head"); y.add(ir.block(q + (0, .036, 0), (.050, .030, .036), edge=.004), two, "cast", "head"); y.bolts([q + (x, 0, .020) for x in (.036, -.036)], (0, 0, 1), two, .0065, sheet="head")
    for side, (m, n) in ARMS.items(): p, e = b.P[m], b.P[n]; w = bd.NAMES[m]; y.add(ir.block((p + e) / 2 - (0, .01, 0), (.022, np.linalg.norm(e - p) - .05, .044), edge=.003), w, "chalk", "head", .8); [y.add(ir.lathe(c - (.020, 0, 0), c + (.020, 0, 0), ir.rows((0, .040, .036)), 16), w, "cast", "head", .8) for c in (p, e)]


def lamp(y, b, s):
    """A work lamp with its hood, two shutters and a cage. The left one is newer and brighter; the right one hangs a little."""
    F = frame(b); e = F(s * EYE[0], EYE[1] - (.006 if s < 0 else 0), EYE[2]); z = F.way(s * .22, -.06 if s > 0 else -.14, 1); z /= np.linalg.norm(z); x = np.cross((0, 1, 0), z); x /= np.linalg.norm(x); u = np.cross(z, x); H, r, who = "Head", LENS * (1 if s > 0 else .92), "L" if s > 0 else "R"; at = lambda a, h, c: e + x * a + u * h + z * c  # noqa: E731
    y.add(ir.lathe(at(0, 0, -.085), at(0, 0, .012), [(0, 0), (0, .018), (.010, .024), (.030, .030), (.050, r + .004), (.078, r + .008), (.084, r + .013), (.094, r + .013), (.097, r + .009), (.093, r + .002), (.080, r * .9), (.080, 0)], 22), H, "primer" if s > 0 else "rust", "head", 1.2); y.add(ir.sweep([at(0, -.030, -.05), F(s * .070, .010, .035), F(s * .050, .0, .02)], u, ir.box(.030, .010)), H, "rust", "head")
    v, f, a = pt.ball(at(0, 0, -.006), r * .98, 7, 20, front=z, up=u, stretch=(1, 1, .42)); keep = (v[f].mean(1) - at(0, 0, -.006)) @ z > 0; out = [pt.Piece(f"lens{who}", v, f[keep], np.column_stack([a, np.full(len(a), s)]), "head", H, look=glass, size=2.4)]
    for h in (-.40, .40): t = np.linspace(-1.15, 1.15, 7); q = np.array([at(np.sin(w) * r * 1.16, h * r, .010 + np.cos(w) * r * .72) for w in t]); v, f, a = pt.tube(q, .0026, 5); y.add((v, f, a[:, :1]), H, "zinc", "head", .8)
    t = np.linspace(-1.35, 1.35, 9); y.add(ir.sweep(np.array([at(np.sin(w) * (r + .018), np.cos(w) * (r + .018), .022) for w in t]), z, ir.broken(ir.box(.076, .0045), .001)), H, "chalk" if s > 0 else "red", "head", 1.2, tag="hood" + who)
    for name, lo, hi in (("up", 32, 108), ("low", -104, -38)):          # the shutters: strips of a ball that slides over the glass
        el, az = np.radians(np.linspace(lo, hi, 6)), np.radians(np.linspace(-80, 80, 11)); g = np.array([[at(np.sin(w) * np.cos(j) * (r + .0035), np.sin(j) * (r + .0035), -.002 + np.cos(w) * np.cos(j) * (r + .0035) * .62) for w in az] for j in el]); v, f, a = pt.sheet(g); n = np.cross(v[f[0, 1]] - v[f[0, 0]], v[f[0, 2]] - v[f[0, 0]]); f = f if n @ (v[f[0, 0]] - e) > 0 else f[:, ::-1]; back = v - (v - e) * .035; y.add(pt.join([(v, f, a[:, :1]), (back, f[:, ::-1], a[:, :1])]), H, "cast" if s > 0 else "rust", "head", 1.2, tag=name + who)
    return out


def glass(P, n, a):
    """A lens with ribs, dust round its rim and the wire burning behind it."""
    x, h, s = a[:, 1], a[:, 2], a[:, 3]; d = np.hypot(x, h); k = soft(P, 90, 3, seed=2); rib = np.cos(x * 34); hot = np.exp(-(((x - .02) / .20) ** 2 + ((h - .03) / .10) ** 2)); wide = np.clip(1 - d * .80, 0, 1) ** 1.5; crack = np.exp(-(np.abs(h - .55 * x + .10 * np.sin(x * 9) + .18) / .022) ** 2) * (s < 0); dirt = np.clip(step(.45, 1.0, d + .25 * k) * .8 + .25 * step(.1, .6, k), 0, .9); power = np.where(s > 0, 1.0, .55); glow = (np.array((1.0, .86, .62)) * (hot * 1.0)[:, None] + np.array((1.0, .60, .25)) * (wide * (.42 + .12 * rib))[:, None]) * (power * (1 - .75 * dirt) * (1 - .8 * crack))[:, None]
    return {"colour": np.clip(over(np.array((.52, .42, .26)) * (1 + .2 * rib)[:, None], (.16, .11, .07), dirt), 0, 1), "rough": np.clip(.10 + .6 * dirt, 0, 1), "bare": np.full(len(P), .1), "glow": np.clip(glow, 0, 1), "height": .0006 * rib}


# ---------------------------------------------------------------- the rest of him
def chest(y, b):
    S = "Spine2"; c = np.array([0, 1.402, .012])
    y.add(ir.plate(ir.broken([(-.215, -.165), (.215, -.165), (.235, .02), (.215, .150), (.150, .190), (-.150, .190), (-.215, .150), (-.235, .02)], .012), c, (1, 0, 0), (0, 1, 0), .290, .016), S, "sage", size=1.1); y.add(ir.plate(ir.broken(ir.box(.505, .345), .040), c + (0, .030, 0), (1, 0, 0), (0, 0, -1), .030, .003), S, "sage", size=1.1)
    y.bolts([c + (x, .045, z) for x in (-.21, -.13, -.045, .045, .13, .21) for z in (.157, -.157)] + [c + (x, .045, z) for x in (-.236, .236) for z in (-.08, 0, .08)], (0, 1, 0), S, .0095)
    for x in (-.155, .155): y.add(ir.block(c + (x, -.075, .150), (.014, .150, .030), edge=.003), S, "sage")
    h = c + (-.075, -.078, .146); y.add(ir.lathe(h, h + (0, 0, .026), ir.rows((0, .014, .074), (.014, .026, .058)), 24), S, "cast"); y.bolts(ir.ring_of(8, h + (0, 0, .014), (0, 0, 1), .066), (0, 0, 1), S, .0062); y.add(ir.sweep([h + (-.030, .030, .034), h + (.030, -.030, .034)], (0, 0, 1), ir.box(.010, .012)), S, "rust")
    y.add(ir.lathe(c + (.110, .098, .140), c + (.110, .098, .176), ir.rows((0, .020, .022), (.020, .036, .047)), 22), S, "cast"); y.add(ir.lathe(c + (.110, -.095, .140), c + (.110, -.095, .195), ir.rows((0, .035, .020), (.035, .055, .028)), 14), S, "cast"); wheel(y, c + (.110, -.095, .212), (0.12, .10, 1), .060, S)
    y.add(ir.plate(ir.broken([(-.17, -.05), (.17, -.05), (.125, .035), (-.125, .035)], .01), c + (0, .232, -.02), (1, 0, 0), (0, 1, 0), .200, .010), S, "sage"); y.add(ir.block(c + (-.110, .095, .148), (.13, .080, .010), edge=.002), S, "zinc", size=1.3); y.bolts([c + (-.110 + x, .095 + h_, .154) for x in (-.055, .055) for h_ in (-.030, .030)], (0, 0, 1), S, .005)
    # behind: the post that carries the beam, with the rungs of its ladder; the belt wheel; the cranks and their weights
    for s in (1, -1):
        y.add(ir.sweep([(s * .165, 1.27, -.175), (s * .060, 1.715, -.055)], (0, 0, 1), ir.broken(ir.corner(.050, .050, .010), .0015)), S, "chalk"); y.add(ir.sweep([(s * .150, 1.33, -.150), (s * .062, 1.68, .03)], (1, 0, 0), ir.broken(ir.box(.034, .012), .002)), S, "rust")
        k = np.array([s * .292, 1.365, -.150]); y.add(ir.lathe((s * .22, 1.365, -.150), (s * .335, 1.365, -.150), ir.rows((0, .055, .034), (.055, .115, .050)), 18), S, "cast"); t = np.radians(np.linspace(-8, 188, 13) + 180); o = np.concatenate([np.stack([np.cos(t) * .150, np.sin(t) * .150], 1), [(-.050, .060), (.050, .060)]]); y.add(ir.plate(o, k + (s * .012, 0, 0), (0, 0, 1), (0, 1, 0), .056, .006), S, "chalk" if s > 0 else "rust", size=1.1); y.add(ir.lathe(k + (s * .02, .042, .0), k + (s * .070, .042, .0), ir.rows((0, .05, .020)), 12), S, "chrome", size=.7)
    for h in (1.40, 1.51, 1.62): w = .165 - (h - 1.27) * .236; y.add(ir.lathe((-w, h, -.172 + (h - 1.27) * .27), (w, h, -.172 + (h - 1.27) * .27), ir.rows((0, 2 * w, .0105), edge=.002), 8), S, "rust", size=.7)
    y.add(ir.lathe((0, 1.345, -.125), (0, 1.345, -.215), [(0, 0), (0, .035), (.028, .035), (.030, .135), (.036, .140), (.042, .124), (.048, .124), (.052, .140), (.058, .140), (.062, .124), (.068, .124), (.072, .140), (.078, .135), (.080, .112), (.058, .105), (.058, .040), (.088, .036), (.090, 0)], 22), S, "red", size=1.1)
    return gauge(c + (.110, .098, .1765))


def wheel(y, c, out, r, bone, kind="red"):
    """The hand wheel of a valve."""
    z = np.asarray(out, float) / np.linalg.norm(out); x = np.cross((0, 1, 0), z); x /= np.linalg.norm(x); u = np.cross(z, x); t = np.linspace(0, 2 * np.pi, 21); v, f, a = pt.tube(np.array([c + (x * np.cos(q) + u * np.sin(q)) * r * (1 + .05 * np.sin(q * 5)) for q in t]), .0075, 7, cap=False); y.add((v, f, a[:, :1]), bone, kind)
    for q in np.linspace(0, 2 * np.pi, 6)[:-1]: y.add(ir.sweep([c + (x * np.cos(q) + u * np.sin(q)) * .012 - z * .006, c + (x * np.cos(q) + u * np.sin(q)) * r], z, ir.box(.007, .010)), bone, kind, size=.7)
    y.add(ir.lathe(c - z * .018, c + z * .012, ir.rows((0, .022, .017), (.022, .030, .011)), 10), bone, "cast", size=.7)


def gauge(c):
    """A pressure gauge where his heart would be; the needle has been in the red for years."""
    v, f, a = pt.sheet([[c + (x * .041, h * .041, 0) for x in np.linspace(-1, 1, 7)] for h in np.linspace(1, -1, 7)]); q = v - c; r = np.maximum(np.abs(q[:, 0]), np.abs(q[:, 1])); d = np.hypot(q[:, 0], q[:, 1]); v = c + q * np.where(d > 0, r / np.maximum(d, 1e-9), 1)[:, None]; v[:, 2] += .003 * (1 - (r / .041) ** 2)
    def look(P, n, a_):
        w = (P - c) / .041; d_ = np.hypot(w[:, 0], w[:, 1]); t = np.degrees(np.arctan2(w[:, 0], w[:, 1])); k = soft(P, 80, 3, seed=2); col = np.array((.46, .43, .35)) * (1 + .2 * k)[:, None]; tick = (np.abs((t + 180) % 15 - 7.5) > 6.6) * (d_ > .68) * (d_ < .88) * (np.abs(t) < 140); col = over(col, (.03, .03, .03), tick); col = over(col, (.42, .05, .03), (d_ > .74) * (d_ < .90) * (t > 80) * (t < 140) * .9); g = np.radians(112); al, ac = w[:, 0] * np.sin(g) + w[:, 1] * np.cos(g), w[:, 0] * np.cos(g) - w[:, 1] * np.sin(g); needle = (np.abs(ac) < .045 * (1 - .7 * al)) * (al > -.18) * (al < .72) + (d_ < .09); col = over(col, (.015, .012, .012), np.clip(needle, 0, 1)); stain = np.clip(step(.55, 1, d_ + .3 * k) * .6 + step(0, -.8, w[:, 1] + .5 * k) * .5, 0, .85); col = over(col, (.10, .06, .035), stain)
        return {"colour": col, "rough": .14 + .5 * stain, "bare": np.full(len(P), .1), "glow": np.clip(col * .06, 0, 1) * (1 - stain)[:, None]}
    return [pt.Piece("gauge", v, f, a, "head", "Spine2", look=look, size=2.0)]


def waist(y, b):
    """An old electric motor lies across his belly, a skid of beams carries his hips."""
    m = np.array([0, 1.128, .040]); w = .165; fins = [(0, 0), (0, .050), (.012, .085), (.030, .100)]; h = .030
    while h < 2 * w - .045: fins += [(h, .102), (h + .001, .116), (h + .005, .116), (h + .006, .102)]; h += .0320
    y.add(ir.lathe(m - (w, 0, 0), m + (w, 0, 0), fins + [(2 * w - .030, .100), (2 * w - .012, .085), (2 * w, .050), (2 * w, 0)], 22), "Spine", "primer", size=1.1); y.add(ir.block(m + (.02, .02, .118), (.110, .075, .042), edge=.006), "Spine", "primer"); y.bolts([m + (.02 + x, .02 + q, .140) for x in (-.043, .043) for q in (-.026, .026)], (0, 0, 1), "Spine", .005); y.add(ir.sweep([m + (.02, -.115, .02), m + (.02, -.1165, -.06)], (1, 0, 0), ir.box(.20, .012)), "Spine", "rust")
    p = b["Pelvis"]; y.add(ir.sweep([p + (-.215, -.005, .075), p + (.215, -.005, .075)], (0, 0, 1), ir.broken(ir.ibeam(.075, .125, .010, .012), .0015)), "Pelvis", "chalk"); y.add(ir.sweep([p + (-.200, -.005, -.105), p + (.200, -.005, -.105)], (0, 0, 1), ir.broken(ir.ibeam(.075, .125, .010, .012), .0015)), "Pelvis", "rust")
    for s in (1, -1): y.add(ir.sweep([p + (s * .110, .064, -.145), p + (s * .110, .064, .125)], (1, 0, 0), ir.broken(ir.box(.060, .014), .002)), "Pelvis", "chalk"); y.bolts([p + (s * .110 + x, .071, z) for x in (-.018, .018) for z in (-.115, .095)], (0, 1, 0), "Pelvis", .008)
    # a mud flap hangs in front
    q = [b.P[i] for i in FLAP]; g = np.array([[q[0] + (x * (.120 + .018 * t), -.270 * t, .010 * np.sin(x * 5 + 1) * t) for x in np.linspace(-1, 1, 7)] for t in np.linspace(0, 1, 9)]); w_ = np.zeros((63, 81)); t = np.repeat(np.linspace(0, 2, 9), 7); i = np.minimum(t.astype(int), 1); w_[np.arange(63), np.array(FLAP)[i]] = 1 - (t - i); w_[np.arange(63), np.array(FLAP)[i + 1]] += t - i; v, f, a = pt.sheet(g); back = v - (0, 0, .009); y.add(ir.sweep([q[0] + (-.13, .004, .010), q[0] + (.13, .004, .010)], (0, 1, 0), ir.box(.030, .008)), "Pelvis", "rust")
    def flap(P, n, a_): k, l = soft(P, 14, 3, seed=2), soft(P, 90, 2, seed=3); c = np.array((.030, .029, .030)) * (1 + .5 * k)[:, None]; band = step(.02, .04, .30 - np.abs(a_[:, 1] - .62) * 3) * step(-.25, .2, l + .8 * k + .15); c = over(c, (.36, .33, .27), band * .7); c = over(c, (.27, .205, .14), np.clip(step(.25, 1.1, a_[:, 1] + .5 * k), 0, .75)); return {"colour": np.clip(c, 0, 1), "rough": np.full(len(P), .82), "bare": np.full(len(P), .1), "height": .0010 * np.sign(np.sin(a_[:, 1] * 95)) * (np.abs(a_[:, 0] - .5) < .44)}  # noqa: E306
    return [pt.Piece("flap", *pt.join([(v, f, a), (back, f[:, ::-1], a)]), "body", np.concatenate([w_, w_]), look=flap, size=.8)]


def shoulders(y, b):
    """Left the half moon of a counterweight, right a gate valve with its wheel."""
    c = b["L UpperArm"] + (.030, .055, 0); t = np.radians(np.linspace(-6, 186, 15)); o = np.concatenate([np.stack([np.cos(t) * .165, np.sin(t) * .165], 1), [(-.062, -.075), (.062, -.075)]]); out = np.array([.94, .34, 0]); u = np.array([-.34, .94, 0]); y.add(ir.plate(o, c, (0, 0, 1), u, .078, .009), "L Clavicle", "chalk", size=1.2); y.add(ir.lathe(c + out * .034, c + out * .056, ir.rows((0, .022, .052)), 20), "L Clavicle", "cast"); y.bolts(ir.ring_of(6, c + out * .056, out, .036), out, "L Clavicle", .0075); y.add(ir.plate(np.concatenate([o[1:14] * .82, [(-.05, -.02), (.05, -.02)]]), c + out * .038, (0, 0, 1), u, .010, .003), "L Clavicle", "chalk")
    c = b["R UpperArm"] + (-.020, .070, 0); out = np.array([-.30, .95, .08]); out /= np.linalg.norm(out); y.add(ir.lathe(c - out * .085, c + out * .10, [(0, 0), (0, .078), (.004, .082), (.022, .082), (.026, .078), (.030, .058), (.060, .066), (.100, .066), (.125, .052), (.130, .072), (.134, .076), (.150, .076), (.154, .072), (.158, .034), (.185, .026), (.185, 0)], 22), "R Clavicle", "rust", size=1.1); y.bolts(ir.ring_of(8, c + out * .069, out, .062), out, "R Clavicle", .0075); y.add(ir.lathe(c + (0, 0, -.112), c + (0, 0, .112), ir.rows((0, .018, .062), (.018, .206, .044), (.206, .224, .062)), 18), "R Clavicle", "primer"); y.add(ir.lathe(c + out * .09, c + out * .165, ir.rows((0, .075, .010), edge=.002), 10), "R Clavicle", "chrome", size=.7); wheel(y, c + out * .150, out, .082, "R Clavicle")


def limb_frame(b, bone):
    """Along the bone, across it to the outside of the joint's hinge, and the hinge itself."""
    R = b.R[bd.B[bone]]; return R[:, 0], R[:, 1], R[:, 2]


def arm(y, b, side):
    s = 1 if side == "L " else -1; U, L, HA = side + "UpperArm", side + "Forearm", side + "Hand"; at = b.at; kind = "chalk" if s > 0 else "primer"; el, wr = b[L], b[HA]; x, o, h = limb_frame(b, U); o = o if o[2] < 0 else -o; far = np.linalg.norm(el - b[U])
    y.add(ir.pipe(at(U, .055), at(U, .262), .062, (0, 1), 20), U, kind, size=1.1); y.bolts(ir.ring_of(6, at(U, .262), x, .067), x, U, .0065); y.add(ir.lathe(at(U, .262), at(U, far - .02), ir.rows((0, far - .282, .030), edge=.002), 14), U, "chrome"); m = b[U] - o * .072; y.add(ir.lathe(m + x * .07, m + x * .215, ir.rows((0, .012, .026), (.012, .133, .021), (.133, .145, .026), edge=.002), 14), U, "cast"); y.add(ir.lathe(m + x * .215, m + x * (far - .035), ir.rows((0, far - .25, .010), edge=.002), 8), U, "chrome", size=.7)
    for q in (.045, -.045): y.add(ir.plate(ir.broken([(-.055, -.034), (.034, -.040), (.044, 0), (.034, .040), (-.055, .034)], .010), el + h * q * 1.42 - x * .012, x, np.cross(h, x), .013, .002), U, kind); X, Y = limb_frame(b, L)[0], np.cross(h, limb_frame(b, L)[0]); y.add(ir.plate(ir.broken([(-.036, -.034), (.060, -.036), (.060, .036), (-.036, .034)], .012), el + h * q, X, Y, .014, .002), L, "rust")
    y.add(ir.lathe(el - h * .088, el + h * .088, ir.rows((0, .014, .030), (.014, .162, .022), (.162, .176, .030)), 14), U, "cast"); X = limb_frame(b, L)[0]; O = limb_frame(b, L)[1]; O = O if O[2] < 0 else -O; far = np.linalg.norm(wr - el)
    y.add(ir.lathe(at(L, .045), at(L, .250), [(0, 0), (0, .050), (.004, .056), (.020, .056), (.024, .070), (.040, .076), (.062, .076), (.064, .083), (.080, .083), (.082, .076), (.128, .076), (.130, .083), (.146, .083), (.148, .076), (.180, .074), (.196, .060), (.205, .056), (.205, 0)], 22), L, "chalk" if s < 0 else "rust", size=1.15); y.add(ir.lathe(at(L, .245), at(L, far - .012), ir.rows((0, far - .257, .036), edge=.002), 16), L, "chrome")
    y.add(ir.lathe(at(L, far - .030), at(L, far + .004), ir.rows((0, .012, .050), (.012, .034, .058)), 18), L, "cast"); hand(y, b, side)


def hand(y, b, side):
    """Three thick fingers of welded box iron, with teeth like a pipe wrench."""
    H = side + "Hand"; w = b[H]; k1, k3 = b[side + "Finger1"], b[side + "Finger3"]; mid = (k1 + k3) / 2; x = mid - w; L = np.linalg.norm(x); x /= L; z = k1 - k3; z -= x * (x @ z); z /= np.linalg.norm(z); up = np.cross(z, x); y.add(ir.plate(ir.broken([(.010, -.036), (.045, -.052), (L + .004, -.054), (L + .012, .054), (.045, .050), (.010, .034)], .008), w, x, z, .050, .006), H, "chalk" if side == "R " else "rust", size=1.2); [y.bolts([w + x * (.055 + .034 * i) + z * j + up * s * .025 for i in (0, 1) for j in (-.024, .024)], up * s, H, .0065) for s in (1, -1)]
    for i, wide in ((0, .042), (1, .046), (3, .044)):
        n = [side + f"Finger{i}{j}" for j in ("", 1, 2)]; p = [b[q] for q in n]; e = p[2] + (p[2] - p[1]) / np.linalg.norm(p[2] - p[1]) * .056; p.append(e); g = b.R[bd.B[n[1]]][:, 2]
        for j in range(3):
            a, c = p[j], p[j + 1]; d = c - a; l = np.linalg.norm(d); d /= l; t = np.cross(g, d); high = .042 - .005 * j; o = [(-.012, -high / 2), (l - .013, -high / 2), (l - .006, 0), (l - .013, high / 2), (-.012, high / 2)]; tip = [(-.012, -high / 2), (.010, -high / 2), (l - .004, -.004), (l + .004, .006), (l - .006, high / 2), (-.012, high / 2)]; y.add(ir.plate(ir.broken(tip if j == 2 else o, .004), a, d, t, wide - .004 * (j % 2), .003), n[j], ("rust", "cast", "zinc")[j] if side == "L " else ("chalk", "rust", "zinc")[j], size=1.1); y.add(ir.lathe(a - g * (wide / 2 + .006), a + g * (wide / 2 + .006), ir.rows((0, wide + .012, .0115), edge=.002), 10), n[j], "cast", size=.7)


def leg(y, b, side):
    s = 1 if side == "L " else -1; T, C, FO, TO = (side + n for n in ("Thigh", "Calf", "Foot", "Toe0")); kind = "rust" if s > 0 else "chalk"; kn, an, to = b[C], b[FO], b[TO]; x, _, h = limb_frame(b, T); at = b.at; fw = np.cross(h, x); fw = fw if fw[2] > 0 else -fw
    y.add(ir.pipe(at(T, .070), at(T, .330), .082, (0, .52, 1), 22, thick=.024, wide=.016), T, kind, size=1.1); y.bolts(ir.ring_of(8, at(T, .330), x, .089), x, T, .007); y.add(ir.lathe(b[T] + (s * .075, 0, 0), b[T] + (s * .118, 0, 0), ir.rows((0, .025, .070), (.025, .043, .050)), 20), T, "cast"); y.bolts(ir.ring_of(6, b[T] + (s * .118, 0, 0), (1, 0, 0), .036), (s, 0, 0), T, .0075); y.add(ir.plate(ir.broken([(.10, -.045), (.31, -.040), (.31, .040), (.10, .045)], .012), b[T] + fw * .096, x, h, .014, .003), T, "chalk" if s > 0 else "primer")
    X = limb_frame(b, C)[0]; H = limb_frame(b, C)[2]; Y = np.cross(H, X); front = 1 if Y[2] > 0 else -1; cl = np.linalg.norm(an - kn)
    for q in (.062, -.062): y.add(ir.plate(ir.broken([(-.050, -.042), (.044, -.046), (.054, 0), (.044, .046), (-.050, .042)], .012), kn + h * q * 1.30 - x * .02, x, np.cross(h, x), .015, .002), T, kind); y.add(ir.plate(ir.broken([(-.044, -.042), (.085, -.050), (.085, .050), (-.044, .042)], .014), kn + H * q, X, Y, .015, .002), C, "cast")
    top = at(T, .318); gap = np.linalg.norm(kn - top); y.add(ir.lathe(top, kn, ir.rows((0, .030, .066), (.030, gap - .004, .046)), 16), T, "cast")      # the neck between the drum of the thigh and the pin of the knee: without it one sees daylight there
    y.add(ir.lathe(kn - h * .112, kn + h * .112, ir.rows((0, .018, .040), (.018, .206, .026), (.206, .224, .040)), 18), T, "cast"); y.add(ir.plate(ir.broken([(.070, -.088), (.150, -.092), (cl - .070, -.056), (cl - .070, .056), (.150, .092), (.070, .088)], .008), kn, X, H, .112, .010), C, "chalk" if s > 0 else "rust", size=1.15)
    for q in (.055, -.055): y.add(ir.plate(ir.broken([(.080, -.012), (.150, -.018), (cl - .080, -.010), (cl - .080, .010), (.150, .016), (.080, .012)], .004), kn + H * q * .8 + Y * front * .062, X, Y, .010, .0015), C, "chalk" if s > 0 else "rust")
    y.bolts([kn + X * u + Y * front * .056 for u in (.11, .17, .23, .29)], Y * front, C, .0075); m = kn - Y * front * .085; y.add(ir.lathe(m + X * .055, m + X * .215, ir.rows((0, .014, .034), (.014, .146, .027), (.146, .160, .034)), 14), C, "cast"); y.add(ir.lathe(m + X * .215, an - Y * front * .070 - (0, .01, 0), ir.rows((0, cl - .235, .0135), edge=.002), 10), C, "chrome", size=.8)
    # the ankle: a tongue under the shin, and the pin it turns on
    y.add(ir.sweep([kn + X * (cl - .125), an + X * .020], Y, ir.broken(ir.box(.056, .060), .008)), C, "cast"); y.add(ir.lathe(an - H * .045, an + H * .045, ir.rows((0, .090, .042)), 16), C, "cast"); y.add(ir.lathe(an - H * .092, an + H * .092, ir.rows((0, .020, .027), (.020, .164, .016), (.164, .184, .027)), 12), FO, "zinc")
    # the foot: a skid with a hinged toe
    d = to - an; d[1] = 0; d /= np.linalg.norm(d); w = np.cross((0, 1, 0), d); g = np.array([an[0], 0, an[2]]); y.add(ir.plate(ir.broken([(-.115, -.070), (.150, -.092), (.196, -.092), (.196, .092), (.150, .092), (-.115, .070)], .014), g + (0, .029, 0), d, -w, .058, .008), FO, kind, size=1.1); y.add(ir.plate(ir.broken([(-.012, -.088), (.090, -.080), (.128, -.045), (.128, .045), (.090, .080), (-.012, .088)], .012), g + d * .208 + (0, .027, 0), d, -w, .050, .010), TO, "rust" if s < 0 else "chalk", size=1.1)
    y.add(ir.lathe(g + d * .200 - w * .098 + (0, .032, 0), g + d * .200 + w * .098 + (0, .032, 0), ir.rows((0, .196, .020)), 12), FO, "cast"); up = an[1] - .055 + .034; [y.add(ir.plate([(-.075, 0), (.110, 0), (.034, up), (-.034, up)], g + w * q + (0, .055, 0), d, (0, 1, 0), .014, .002), FO, "cast") for q in (.062, -.062)]; y.bolts([g + d * u + w * q + (0, .058, 0) for u in (-.085, .145) for q in (.048, -.048)] , (0, 1, 0), FO, .0105)
    for q in (-.045, .0, .045): y.add(ir.lathe(g + d * .275 + w * q + (0, .040, 0), g + d * (.345 - abs(q) * .5) + w * q + (0, .018, 0), [(0, 0), (0, .020), (.030, .021), (.052, .013), (.062, 0)], 9), TO, "zinc", size=.9)


# ---------------------------------------------------------------- what somebody once painted on him
def marks(b):
    F = frame(b); B0, B1 = BITE[:-1], BITE[1:]
    def draw(P, n, k, c, bare):
        """The county fair was here once: remains of a friendly mouth and an eye with lashes on the side of the horse head, warning stripes down its front, and a number on the weight."""
        q = F.seen(P); on = (np.abs(np.abs(q[:, 0]) - .069) < .004) * (q[:, 2] > .05) * (k == 0); z, h = q[:, 2], q[:, 1]
        if on.any():
            e = B1 - B0; u = np.stack([z, h], 1)[:, None] - B0; t = np.clip((u * e).sum(-1) / (e * e).sum(-1), 0, 1); d = np.linalg.norm(u - e * t[..., None], axis=-1).min(1); chip = step(-.25, .15, soft(P, 40, 3, seed=61) + .1) * (1 - bare); teeth = (d < .026) * on; line = np.abs(((z * 1.0) % .0185) / .0185 - .5) > .42; c = over(c, (.62, .59, .50), teeth * chip * .85); c = over(c, (.045, .035, .03), teeth * line * chip * .8); c = over(c, (.33, .055, .040), (d >= .026) * (d < .034) * on * chip * .85); w, g = (z - .165) / .030, (h - .070) / .018; r = np.hypot(w, g); eye = ((np.abs(r - 1) < .14) * (g > -.2) + (np.abs((np.degrees(np.arctan2(g, w)) % 26) - 13) < 2.6) * (r > 1.1) * (r < 1.55) * (g > .35)); c = over(c, (.045, .035, .03), np.clip(eye, 0, 1) * on * chip * .8)
        front = (k == 0) * (np.abs(q[:, 0]) < .080) * (q[:, 2] > .09) * step(.30, .55, n @ F.way(0, .25, .97)); bar = ((h + np.abs(q[:, 0]) * .95) % .104) / .104; chip = step(-.30, .10, soft(P, 26, 3, seed=62) + .14) * (1 - bare); c = over(c, np.array((.560, .520, .430)) * (1 + .18 * soft(P, 18, 3, seed=63))[:, None], front * chip * .88); c = over(c, np.array((.360, .062, .042)) * (1 + .25 * soft(P, 18, 3, seed=64))[:, None], front * chip * step(.49, .51, bar) * step(1.0, .98, bar) * .92)          # warning stripes, as on a wide load, once red and white
        s = P - (b["L UpperArm"] + (.030, .055, 0)); u, v = s @ [0, 0, -1.0], s @ [-.34, .94, 0] - .062; seven = ((np.abs(v - .040) < .011) * (np.abs(u) < .034) + (np.abs((u - .024) - (v - .040) * .42) < .0125) * (v > -.052) * (v < .04)) * (s @ [.94, .34, 0] > .036) * (np.hypot(u, v) < .09); return over(c, (.050, .045, .040), np.clip(seven, 0, 1) * (1 - bare) * step(-.4, .1, soft(P, 60, 2, seed=8)) * .85)
    return draw


def pieces(b, f):
    y = ir.Yard(marks(b)); head(y, b); out = lamp(y, b, 1) + lamp(y, b, -1) + chest(y, b) + waist(y, b); shoulders(y, b)
    for side in ("L ", "R "): arm(y, b, side); leg(y, b, side)
    F = frame(b); belt = np.array([F(0, h, z) for z, h in ((.075, -.118), (.12, -.112), (.17, -.108), (.215, -.112), (.245, -.128))]); y.add(ir.sweep(belt, F.way(1, 0, 0), ir.broken(ir.box(.052, .008), .002)), "Head", "rubber", "head", jaw=1, tag="tongue"); return out + y.pieces()


# ---------------------------------------------------------------- how he moves
def rest(b, v, jaw): return v


def shapes(b, v, now, jaw, tags):
    """The mouth opens at the cut, shutters close over the lamps, the hoods over them frown."""
    F = frame(b); out = {}; h = F(*HINGE); J = lambda a: faces.swing(v, jaw, h, a, F.way(1, 0, 0)) - v  # noqa: E731
    out["AK_25_JawOpen"] = J(24); side = (v - F.at) @ F.way(1, 0, 0)
    for i, (s, who) in enumerate(((1, "L"), (-1, "R"))):
        e = b["LEye" if s > 0 else "REye"]; n = lambda name, i=i: f"AK_{faces.NUMBERS[name] + i:02d}_{name}{'Right' if i else 'Left'}"; up, low, hood = ((tags == t + who).astype(float) for t in ("up", "low", "hood")); X = F.way(1, 0, 0); shut = faces.swing(v, up, e, 44, X) - v + faces.swing(v, low, e, -28, X) - v; out[n("EyeBlink")] = shut; out[n("EyeSquint")] = shut * .52; out[n("EyeWide")] = shut * -.35  # noqa: E731
        out[n("BrowDown")] = (faces.swing(v, hood, e, 17, X) - v) + (faces.swing(v, hood, e, s * -16, F.way(0, 0, 1)) - v) + hood[:, None] * F.way(0, -.006, .004); out[n("BrowOuterUp")] = (faces.swing(v, hood, e, -16, X) - v) + hood[:, None] * F.way(0, .007, 0); out[n("CheekSquint")] = low[:, None] * F.way(0, .012, .002); out[n("NoseSneer")] = shut * .20 + hood[:, None] * F.way(0, -.004, 0); half = jaw * (.5 + .5 * np.clip(side * s / .06, -1, 1)); out[n("MouthSmile")] = half[:, None] * F.way(s * .004, .006, .004); out[n("MouthFrown")] = J(3.5) * .5; out[n("MouthStretch")] = J(5) * .5 + half[:, None] * F.way(s * .008, 0, 0); out[n("MouthPress")] = half[:, None] * F.way(0, .005, .002)
    return out


def care(b, v): return np.ones(len(v))
def sheets(b, c, bone): return np.full(len(c), "body")


MATERIAL = {"body": "metal=0.15 flags=char", "head": "glowk=26 metal=0.15 flags=char,twoside"}; BIND = {"soft": .030, "rounds": 6, "much": .5}; PATCHES = {"body": 60}
RIG = "chain rod " + " ".join(map(str, ROD)) + " stiff=0.02 damp=0.16 heavy=1.6 reach=75\n" + "".join(f"chain pitman_{s.strip().lower()} " + " ".join(map(str, x)) + " stiff=0.05 damp=0.18 heavy=1.6 reach=60\n" for s, x in ARMS.items()) + "chain flap " + " ".join(map(str, FLAP)) + " stiff=0.18 damp=0.35 heavy=1.1 reach=50\n"
