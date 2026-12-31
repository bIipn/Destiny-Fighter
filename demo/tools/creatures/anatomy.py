"""Flesh on the bones: arms, legs, hands, feet and a trunk made of muscles that lie where muscles lie. Every creature with skin starts from these and changes the sizes."""
import numpy as np

import body as bd
import field as fd


def frame(b, bone):
    """Along the bone, to its two sides (rows)."""
    return b.R[bd.B[bone]].T


def arm(f, b, side, upper=.075, fore=.062, wrist=.036, part="skin", shoulder=1.0, dry=0.0, k=.03, mark=""):
    """upper, fore, wrist: how thick it is. shoulder: size of the muscle over the joint. dry: 0 well fed, 1 skin and bone."""
    s = 1 if side == "L " else -1; sh, el, wr = b[side + "UpperArm"], b[side + "Forearm"], b[side + "Hand"]; X, Y, Z = frame(b, side + "UpperArm"); O = Z * s; L = np.linalg.norm(el - sh); r = upper; m = 1 - .45 * dry; u = dict(bone=side + "UpperArm" + mark, part=part); w = dict(bone=side + "Forearm" + mark, part=part)
    f.cone(sh, el, r * .72, r * .60, k=k, **u); f.egg(sh + X * .12 * L + O * .22 * r + Y * -.05 * r, (.40 * L, r * .92 * shoulder, r * .84 * shoulder), k=k * 1.3, turn=np.stack([X, Y, Z]), **u)
    f.egg(sh + X * .58 * L - Y * .36 * r, (.30 * L, r * .56 * m, r * .60 * m), k=k * .7, turn=np.stack([X, Y, Z]), **u); f.egg(sh + X * .46 * L + Y * .38 * r + O * .10 * r, (.36 * L, r * .60 * m, r * .58 * m), k=k * .7, turn=np.stack([X, Y, Z]), **u); f.egg(sh + X * .52 * L + Y * .30 * r - O * .30 * r, (.30 * L, r * .46 * m, r * .44 * m), k=k * .7, turn=np.stack([X, Y, Z]), **u)
    x, y, z = frame(b, side + "Forearm"); o = z * s; l = np.linalg.norm(wr - el); q = fore; h = frame(b, side + "Hand")
    f.cone(el, wr, q * .66, wrist * .92, k=k, flat=(.86, 1.12), side=h[1], **w); f.egg(el + x * .25 * l - y * .28 * q - o * .30 * q, (.34 * l, q * .60 * m, q * .58 * m), k=k * .7, turn=np.stack([x, y, z]), **w); f.egg(el + x * .24 * l + y * .10 * q + o * .36 * q, (.34 * l, q * .54 * m, q * .52 * m), k=k * .7, turn=np.stack([x, y, z]), **w)
    f.egg(el + x * .12 * l - y * .42 * q + o * .30 * q, (.32 * l, q * .42 * m, q * .42 * m), k=k * .6, turn=np.stack([x, y, z]), **w); f.egg(el + Y * .52 * r + x * .01, (r * .34, r * .30, r * .36), k=k * .6, turn=np.stack([x, y, z]), **w)
    f.egg(wr - x * .10 * l + y * .3 * wrist + o * .45 * wrist, wrist * .42, k=.015, **w)
    for i in range(3): f.stroke(np.stack([wr - x * t * l + h[2] * s * (i - 1) * wrist * .34 + h[1] * wrist * .86 for t in np.linspace(.0, .42, 6)]), .007, .0016 + .0016 * dry)


def hand(f, b, side, thick=.0125, palm=.030, tip=.024, part="skin", dry=0.0, fingers=(0, 1, 2, 3, 4), knuckle=1.12, mark="", k=.008, spread=1.0):
    """thick: radius of a finger; palm: how thick the hand is; tip: length of the last joint. Gives for each finger its end, the way it points and which way its nail looks."""
    s = 1 if side == "L " else -1; X, Y, Z = frame(b, side + "Hand"); P = Z * s; w = b[side + "Hand"]; H = dict(bone=side + "Hand" + mark, part=part); ends = {}; out = [x for x in fingers if x]; mid = np.mean([b[f"{side}Finger{x}"] for x in out], 0); long = (mid - w) @ X; wide = max(abs((b[f"{side}Finger{x}"] - mid) @ P) for x in out) + thick * .6
    f.slab(w + X * long * .52 + P * ((mid - w) @ P) * .5, (long * .55, palm * .46, wide * .92), round=palm * .42, k=.018, turn=np.stack([X, Y, Z]), **H)
    f.egg(w + X * long * .40 + Y * palm * .34 + P * wide * .52, (long * .42, palm * .42, wide * .42), k=.014, turn=np.stack([X, Y, Z]), **H); f.egg(w + X * long * .38 + Y * palm * .40 - P * wide * .58, (long * .36, palm * .50, wide * .44), k=.014, turn=np.stack([X, Y, Z]), **H)      # heel of the hand, ball of the thumb
    f.egg(w + X * long * .86 + Y * palm * .32, (long * .20, palm * .34, wide * .84), k=.012, turn=np.stack([X, Y, Z]), **H)
    for i in fingers:
        n = [f"{side}Finger{i}", f"{side}Finger{i}1", f"{side}Finger{i}2"]; j = [b[x] for x in n]; e = frame(b, n[2]); j.append(j[2] + e[0] * tip * (1.12 if i in (0, 2, 3) else 1.0 if i == 1 else .88)); r = thick * {0: 1.16, 1: 1.0, 2: 1.04, 3: .98, 4: .86}[i]; ends[i] = (j[3], e[0], -e[1], r)
        if i: f.cone(w + X * long * .25 + (j[0] - mid) @ P * P * .55 - Y * palm * .18, j[0] - Y * thick * .18, r * .72, r * .98, k=.012, **H); f.stroke([w + X * long * .15 + (j[0] - mid) @ P * P * .35 - Y * palm * .52, w + X * long * .55 + (j[0] - mid) @ P * P * .75 - Y * palm * .56, j[0] - Y * r * .95], .0045, .0012 + .0016 * dry)
        else: f.cone(w + X * long * .10 - P * wide * .35 + Y * palm * .15, j[0], r * 1.25, r * 1.1, k=.014, **H)
        for g in range(3):
            q = frame(b, n[g]); u, v = r * (1 - .09 * g), r * (1 - .09 * (g + 1)); o = dict(bone=n[g] + mark, part=part); f.cone(j[g], j[g + 1] - (q[0] * v * .85 if g == 2 else 0), u * (.94 - .1 * dry), v * (.94 - .1 * dry), k=k * .5 if g else k, flat=(.95, 1.03), side=q[1], **o); f.egg(j[g] - q[1] * u * (.16 + .1 * dry), (u * .95, u * .98, u * 1.0) if g == 0 else (u * .80, u * .92, u * 1.0), k=k * .7, turn=q, **o)
            if g == 0 and i: f.egg(j[0] - q[1] * r * .30, (r * knuckle, r * .86, r * knuckle * .92), k=k, turn=q, **H)
            f.egg((j[g] + j[g + 1]) / 2 + q[1] * u * .22, (np.linalg.norm(j[g + 1] - j[g]) * .40, u * .72, u * .84), k=k * .5, turn=q, **o)
            if g: [f.stroke([j[g] - q[1] * u * 1.05 + q[0] * t * u + q[2] * u * .8 * c for c in (-1, 0, 1)], u * .22, -u * .075) for t in (-.42, 0, .42)]; f.stroke([j[g] + q[1] * u * 1.0 + q[2] * u * .9 * c for c in (-1, 0, 1)], u * .25, -u * .10)
    for a, c in zip(out[:-1], out[1:]): p = (b[f"{side}Finger{a}"] + b[f"{side}Finger{c}"]) / 2; f.egg(p - X * thick * .55, (thick * 1.0, thick * .55, thick * .75), k=.008, turn=np.stack([X, Y, Z]), **H)
    return ends


def leg(f, b, side, thigh=.095, knee=.056, calf=.062, ankle=.036, part="skin", dry=0.0, k=.035, seat=1.0, mark=""):
    s = 1 if side == "L " else -1; hp, kn, an = b[side + "Thigh"], b[side + "Calf"], b[side + "Foot"]; R = frame(b, side + "Thigh"); X, Y, Z = R; O = -Z * s; L = np.linalg.norm(kn - hp); r = thigh; m = 1 - .40 * dry; u = dict(bone=side + "Thigh" + mark, part=part); w = dict(bone=side + "Calf" + mark, part=part)
    f.cone(hp, kn, r * .80, knee * .88, k=k, **u); f.egg(hp + X * .42 * L + Y * .30 * r, (.46 * L, r * .60 * m, r * .72 * m), k=k * .8, turn=R, **u); f.egg(hp + X * .52 * L + O * .36 * r + Y * .12 * r, (.42 * L, r * .60 * m, r * .46 * m), k=k * .7, turn=R, **u); f.egg(hp + X * .50 * L - Y * .36 * r, (.42 * L, r * .52 * m, r * .66 * m), k=k * .8, turn=R, **u)
    f.egg(hp + X * .24 * L - O * .36 * r, (.34 * L, r * .66 * m, r * .48 * m), k=k, turn=R, **u); f.egg(hp + X * .82 * L - O * .42 * knee + Y * .30 * knee, (.14 * L, knee * .62, knee * .52), k=k * .5, turn=R, **u); f.egg(hp - Y * .62 * r * seat + X * .02 * L + O * .05 * r, (r * 1.05 * seat, r * .72 * seat, r * .86 * seat), k=k * 1.2, turn=R, bone=side + "Thigh" + mark, part=part)
    R2 = frame(b, side + "Calf"); x, y, z = R2; o = -z * s; l = np.linalg.norm(an - kn); q = calf
    f.cone(kn, an, knee * .80, ankle * .86, k=k * .8, **w); f.egg(kn + Y * .52 * knee + X * .02 * L, (knee * .72, knee * .46, knee * .62), k=k * .5, turn=R, **w); f.egg(kn + x * .13 * l + y * .55 * knee, (knee * .40, knee * .30, knee * .36), k=k * .5, turn=R2, **w)
    f.egg(kn + x * .28 * l - y * .42 * q + o * .26 * q, (.27 * l, q * .56 * m, q * .46 * m), k=k * .5, turn=R2, **w); f.egg(kn + x * .31 * l - y * .40 * q - o * .30 * q, (.29 * l, q * .58 * m, q * .48 * m), k=k * .5, turn=R2, **w); f.egg(kn + x * .30 * l + y * .16 * q + o * .32 * q, (.32 * l, q * .44 * m, q * .36 * m), k=k * .6, turn=R2, **w)
    f.cone(kn + x * .60 * l - y * .55 * ankle, an - y * .62 * ankle, ankle * .46, ankle * .32, k=k * .5, **w); f.stroke([kn + x * t * l + y * (.62 * knee * (1 - t) + .74 * ankle * t) for t in np.linspace(.12, .92, 6)], .012, .003 + .003 * dry)
    f.egg(an + o * .68 * ankle + x * .0, ankle * .40, k=.014, **w); f.egg(an - o * .70 * ankle - x * .008, ankle * .42, k=.014, **w)


def foot(f, b, side, wide=.046, high=.040, toes=(1, .92, .84, .74, .62), toe=.0135, reach=.055, part="skin", dry=0.0, mark="", splay=1.0, heel=1.0):
    """A foot that stands on the ground, big toe on the inside. Gives the ends of the toes for nails or claws."""
    s = 1 if side == "L " else -1; an, to = b[side + "Foot"], b[side + "Toe0"]; d = to - an; d[1] = 0; d /= np.linalg.norm(d); up = np.array([0, 1.0, 0]); inn = np.cross(up, d) * -s; F = dict(bone=side + "Foot" + mark, part=part); T = dict(bone=side + "Toe0" + mark, part=part); g = lambda p, h: np.array([p[0], h, p[2]]); ends = []  # noqa: E731
    f.egg(g(an - d * .032 * heel, high * .82), (high * .95 * heel, high * .80, wide * .74), k=.02, turn=np.stack([d, up, np.cross(d, up)]), **F); f.cone(g(an, an[1] * .78), g(to - d * .01, high * .62), high * .92, high * .58, k=.03, flat=(wide / high * .80, 1), side=inn, **F); f.egg(g(an + d * .05, high * .52), (.075, high * .50, wide * .82), k=.02, turn=np.stack([d, up, np.cross(d, up)]), **F)
    f.egg(g(to, high * .46), (.030, high * .44, wide * .98), k=.018, turn=np.stack([d, up, np.cross(d, up)]), **T); f.egg(g(to + inn * wide * .58 - d * .004, high * .48), (.030, high * .46, wide * .40), k=.014, turn=np.stack([d, up, np.cross(d, up)]), **T)
    for i, z in enumerate(toes):
        t = i / (len(toes) - 1); at = inn * wide * (.78 - 1.62 * t) * splay; r = toe * (1.45 if i == 0 else 1.12 - .10 * i); base = to + at * .92 + d * (.010 - .028 * t); e = base + d * reach * z + at * .16; m = (base + e) / 2; f.cone(g(base, r * 1.35), g(m, r * 1.55), r * .98, r * .98, k=.008, **T); f.cone(g(m, r * 1.55), g(e, r * .98), r * .98, r * .92, k=.005, **T); f.egg(g(m, r * 1.75), (r * .8, r * .8, r * .98), k=.006, **T); ends.append((g(e, r * .98), d + inn * .15 * (.5 - t), up, r))
        f.stroke([g(an + d * .035 + at * .35, an[1] * .62), g(to - d * .03 + at * .75, high * .95), g(base, r * 2.2)], .006, .0012 + .0022 * dry)
    f.egg(g(an + d * .055 + inn * wide * .95, -.004), (.055, .016, wide * .5), k=.02, op=fd.CUT); return ends


def trunk(f, b, chest=(.20, .145), waist=(.15, .115), hips=(.165, .125), part="skin", dry=0.0, k=.05, neck=.062, hump=0.0, mark="", pecs=1.0):
    """Rib cage, belly and pelvis along the spine; half widths and half depths. pecs: how much breast muscle."""
    pe, s0, s1, s2 = (b[n] for n in ("Pelvis", "Spine", "Spine1", "Spine2")); top = b["L Clavicle"][1]
    f.egg((0, s2[1] * .60 + top * .40 - .01, s2[2] - .010), (chest[0] - .012, (top - s1[1]) * .60, chest[1] - .012), k=k, bone="Spine2" + mark, part=part); f.egg((0, s1[1] * .45 + s2[1] * .55, s1[2] + .002), (chest[0] * .55 + waist[0] * .45 - .012, (s2[1] - s1[1]) * 1.05, chest[1] * .6 + waist[1] * .4 - .012), k=k * 1.8, bone="Spine1" + mark, part=part)
    f.egg((0, (s0[1] + s1[1]) / 2 - .01, s0[2] + .006), (waist[0] - .014, (s1[1] - s0[1]) * 1.15, waist[1] - .014), k=k * 1.8, bone="Spine" + mark, part=part); f.egg((0, pe[1] + .035, -.006), (hips[0] - .012, .115, hips[1] - .012), k=k * 1.8, bone="Pelvis" + mark, part=part)
    f.cone((0, top - .02, s2[2] - .02), b["Neck"] + (0, .01, 0), neck * 1.35, neck, k=k * .8, bone="Neck" + mark, part=part); f.cone(b["Neck"], b["Head"] + (0, .01, 0), neck, neck * .95, k=k * .6, bone="Neck" + mark, part=part)
    for s, side in ((1, "L "), (-1, "R ")):
        sh, cl = b[side + "UpperArm"], b[side + "Clavicle"]; f.cone(cl + (s * -.02, .0, .03), sh + (0, .012, .022), .015, .018, k=.02, bone=side + "Clavicle" + mark, part=part); f.cone(cl + (0, .0, -.04), sh + (0, .0, -.03), .050 * (1 - .4 * dry), .042 * (1 - .3 * dry), k=k, bone=side + "Clavicle" + mark, part=part)                    # collar bone, shoulder blade
        if pecs: f.egg((s * chest[0] * .46, s2[1] * .42 + top * .58, s2[2] + chest[1] * .70), (chest[0] * .50, (top - s2[1]) * .50, chest[1] * .20 * pecs), k=k * .9, turn=(14, s * 16, s * -16), bone="Spine2" + mark, part=part)
        f.cone((s * chest[0] * .78, s2[1] + .06, -chest[1] * .34), (s * waist[0] * .42, s0[1] + .03, -waist[1] * .52), .055 * (1 - .4 * dry), .030, k=k * 1.4, flat=(1.5, .7), side=(s, 0, -.6), bone="Spine1" + mark, part=part)                                       # the broad muscle of the back
        f.cone(b["Neck"] + (s * .02, .02, -.03), sh * [.72, 1, 1] + (0, .035, -.03), neck * .62, .040, k=k * .8, bone=side + "Clavicle" + mark, part=part)
        f.stroke([(s * .030, t, s1[2] - (chest[1] * .96 if t > s1[1] else waist[1])) for t in np.linspace(s0[1], top - .03, 6)], .03, .006)
    if hump: f.egg((0, top - .01, s2[2] - chest[1] * .62), (chest[0] * .80, hump, hump * .95), k=k * 1.3, bone="Spine2" + mark, part=part)


def paw(f, b, side, shank=.030, ball=.036, toes=4, toe=.0135, reach=.070, spread=34, part="skin", mark="", hock=1.0, k=.010):
    """A foot that walks on its toes: the heel stays up in the air. Gives the ends of the toes for claws."""
    s = 1 if side == "L " else -1; an, to = b[side + "Foot"], b[side + "Toe0"]; d = to - an; d[1] = 0; d /= np.linalg.norm(d); up = np.array([0, 1.0, 0]); inn = np.cross(up, d) * -s; F = dict(bone=side + "Foot" + mark, part=part); T = dict(bone=side + "Toe0" + mark, part=part); at = lambda p, h: np.array([p[0], h, p[2]]); ends = []; R = np.stack([d, up, np.cross(d, up)])  # noqa: E731
    f.cone(an, at(to - d * .012, ball * .82), shank, ball * .70, k=.02, flat=(1.12, .92), side=inn, **F); f.egg(an - d * shank * .62 * hock + up * shank * .30, (shank * .82 * hock, shank * .90, shank * .62), k=.018, turn=R, **F); f.egg(at(to, ball * .62), (ball * 1.05, ball * .62, ball * 1.12), k=.016, turn=R, **T)
    for i in range(3): f.stroke([an + d * .02 + inn * (i - 1) * shank * .5 + up * shank * .2, at((an + to) / 2 + inn * (i - 1) * ball * .55, (an[1] + ball) * .5 + shank * .72), at(to + inn * (i - 1) * ball * .75, ball * 1.12)], .008, .0024)
    for i in range(toes):
        t = i / (toes - 1) - .5 if toes > 1 else 0; a = np.radians(t * spread); w = d * np.cos(a) - inn * np.sin(a); base = to - inn * t * ball * 1.75 + d * ball * .35; long = reach * (1.05 - .55 * abs(t)); m, e = base + w * long * .48, base + w * long; r = toe * (1.05 - .20 * abs(t))
        f.cone(at(base, ball * .62), at(m, r * 1.95), r * 1.12, r * .98, k=k, **T); f.cone(at(m, r * 1.95), at(e, r * 1.02), r * .98, r * .90, k=k * .6, **T); f.egg(at(m, r * 2.15), (r * .95, r * .85, r * 1.02), k=k * .6, turn=R, **T); f.egg(at(e - w * r * .2, r * .62), (r * 1.15, r * .62, r * 1.05), k=k * .5, turn=R, **T); ends.append((at(e, r * 1.05), w, up, r))
    return ends


def ribs(f, b, chest, y0, y1, count=8, much=.0045, width=.013, drop=.075, front=.80, z=0.0):
    """Ribs that show through the skin, from the spine down and round to the front."""
    for i in range(count):
        y = y0 + (y1 - y0) * i / (count - 1); a = np.radians(np.linspace(168, 40 + 5 * i, 14)); t = np.linspace(0, 1, 14); grow = 1 - .16 * abs(i / (count - 1) - .55)
        f.stroke(np.stack([chest[0] * grow * np.sin(a), y - drop * t ** .8 * 1.25 + .012, z + chest[1] * grow * np.cos(a) * np.where(a < np.pi / 2, front, 1.0)], 1), width, much, both=True, radius=.004)
