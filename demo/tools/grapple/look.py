"""Pictures of poses and clips from several sides at once (uses dfview; for checking, not for the game).

  python look.py keys shot out.png [views]                          the key poses of a clip, before anything is built
  python look.py clip shot out.png [views] [first last count]       a finished clip, frames first to last
Set DFVIEW to the dfview program if it is not in demo/build. COLS, TALL and DIST set the pictures in a row, their height and how far away
the camera is.
"""
import os
import subprocess
import sys
import tempfile
import numpy as np
from people import DEMO, man
from solver import WHO
from poses import shape
import dfio

DFVIEW = os.environ.get("DFVIEW", os.path.join(DEMO, "build/dfview"))
# side: Boone on the left, Truck on the right
# about where the game's camera stands
VIEWS = {"side": (-90, 6), "far side": (90, 6), "34": (-40, 16), "34 far": (40, 16), "34 back": (-140, 16), "34 back far": (140, 16), "front": (0, 8),
    "back": (180, 8), "top": (-90, 88), "low": (-55, 1), "ground l": (58, 9), "ground r": (-58, 9), "choke l": (102, 7), "choke r": (-102, 7),
    "feet l": (124, 6), "feet r": (-124, 6)}


def to_clip(who, root, R, hands, fps=60.0):
    """root (n,3), R (n,23,3,3), hands {side: (curl (n,15), swing (n,))} -> a dfio.Clip."""
    m = man(who); f = {}
    for s in "LR": f[s], f[s + "t"] = hands[s]
    c = dfio.Clip(len(root), fps); c.hip, c.rot = m.export(root, R, f); return c


def pose_clips(poses, fps=1.0):
    out = []
    for i, w in enumerate(WHO):
        hands = {s: tuple(np.stack(x) for x in zip(*[shape(p.hands.get((w, s), "easy")) for p in poses])) for s in "LR"}
        out.append(to_clip(w, np.stack([p.root[i] for p in poses]), np.stack([p.R[i] for p in poses]), hands, fps))
    return out


def sheet(clip_b, clip_t, out, views=("side", "34", "front", "top"), times=(0,), cell=(430, 400), dist=0, target=None, fov=32, extra=(), cols=7,
    follow=True):
    """One row per view and one column per time, in blocks of `cols` times; a single time makes a square of views. follow: keep both men in
    the middle (then only the height of target counts)."""
    from PIL import Image
    chars = os.path.join(DEMO, "assets/characters"); pics = []; times = list(times); blocks = [times[i:i + cols] for i in range(0, len(times), cols)]
    with tempfile.TemporaryDirectory() as tmp:
        a, b, p = (os.path.join(tmp, n) for n in ("b.dfa", "t.dfa", "v.png")); clip_b.save(a); clip_t.save(b)
        for block in blocks:
            for v in views:
                yaw, pitch = VIEWS[v] if isinstance(v, str) else v; tg = target or (0, .55, .4)
                cmd = [DFVIEW, "sheet", p, "--char", f"{chars}/boone.dfm", "--clip", a, "--char", f"{chars}/truck.dfm", "--clip", b, "--times",
                    ",".join(f"{t:.4f}" for t in block), "--cols", str(len(block)), "--cell", f"{cell[0]}x{cell[1]}", "--yaw", str(yaw), "--pitch",
                    str(pitch), "--fov", str(fov), "--dist", str(dist or 3.4), "--target", ",".join(map(str, tg)), *(["--follow"] if follow else []),
                    *extra]
                subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                    env={**os.environ, "DF_ASSETS": os.path.join(DEMO, "assets")})
                pics.append(Image.open(p).convert("RGB").copy())
    across = 1 if len(times) > 1 else 2
    w, h = max(p.width for p in pics), pics[0].height
    im = Image.new("RGB", (w * across, h * -(-len(pics) // across)))
    for n, p in enumerate(pics): im.paste(p, (n % across * w, n // across * h))
    im.save(out); return im.size


def middle(clip_b, clip_t):
    """Where to point the camera: between the two men."""
    h = [man(w).hip_height for w in WHO]
    z = [c.hip[:, 2] * k for c, k in zip((clip_b, clip_t), h)]
    y = [c.hip[:, 1] * k for c, k in zip((clip_b, clip_t), h)]
    return 0, float(np.clip(np.mean(y) + .05, .4, .95)), float((min(map(np.min, z)) + max(map(np.max, z))) / 2)


if __name__ == "__main__":
    kind, name, out = sys.argv[1:4]; views = sys.argv[4].split(",") if len(sys.argv) > 4 else ("side", "34")
    if kind == "keys":
        from moves import load
        c = load()[name](); ks = sorted(c.keys, key=lambda k: k[0]); a, b = pose_clips([k[1] for k in ks])
        for f, p, _, _ in ks: print(f"key {f}: cost {p.cost:.0f}  " + "; ".join(p.notes))
        n = len(ks)
        cols = min(n, int(os.environ.get("COLS", 6)))
        m = middle(a, b)
        print(sheet(a, b, out, views, range(n), cell=(1780 // cols, int(os.environ.get("TALL", 300))), dist=float(os.environ.get("DIST", 4.2)),
            target=m, fov=30, cols=cols))
    else:
        d = os.environ.get("CLIPS", os.path.join(DEMO, "assets/anim/pair"))
        a, b = (dfio.Clip.load(os.path.join(d, f"{name}_{w[0]}.dfa")) for w in WHO)
        n = len(a.rot) - 1
        f0, f1, k = (list(map(int, sys.argv[5:8])) + [0, n, 9][len(sys.argv[5:8]):]) if len(sys.argv) > 5 else (0, n, 9)
        times = np.linspace(f0, f1, k) / 60
        cols = min(k, int(os.environ.get("COLS", 7)))
        print("frames", [round(t * 60) for t in times], sheet(a, b, out, views, times, cell=(1780 // cols, int(os.environ.get("TALL", 300))),
            dist=float(os.environ.get("DIST", 4.2)), target=middle(a, b), fov=30, cols=cols))
