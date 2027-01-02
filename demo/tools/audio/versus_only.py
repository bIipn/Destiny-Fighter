"""Writes assets/audio/versus_only.txt: every recording nobody hears in the first minutes of the page, one path a line from assets/ on: all that only Versus needs, and what the story plays once the
fight is over (the corner, the win, the loss). The page fetches them while the game already runs.      python versus_only.py
Mouth movements are not in it: they are tiny, and the game reads them once, at the start. Run this after adding or removing a sound."""
import gzip, os, re

ASSETS = os.environ.get("DF_ASSETS", os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../assets"))
LATER = "win_theme payday failed engine_leave tire_gravel money cash_peel cash_tap cash_slap cash_rake press_stud ice window_down window_up finger_snap".split(); SPOKEN_LATER = ("corner", "advice", "debrief", "outro")      # sounds, and groups of lines
KINDS = (("fighters' voices", r"/(grunt|effort|hurt|taunt|win|sig)_[a-z]+_\d"), ("their breath", r"/breath_"), ("Lonnie and the lot", r"/voice/vs_"), ("the story's end", r"/voice/(?!vs_)|/(" + "|".join(LATER) + r")[_.\d]*ogg"), ("music", r"/music/"), ("everything", ""))

def rows(name): return [line for line in open(os.path.join(ASSETS, "audio", name)).read().split("\n") if line.strip()]

def only():
    """Sounds of Versus stand under its headline and nowhere above it; its lines have an id that starts with vs_."""
    table = rows("sounds.txt"); start = next(i for i, line in enumerate(table) if line.startswith("# ---- Versus")); files = lambda lines: {f for line in lines if line[0] != "#" for f in re.findall(r"\S+\.ogg", line)}
    soon = [line for line in table[:start] if line.split()[0] not in LATER]; late = files(table) - files(soon); said = [[c.strip() for c in line.split("|")] for line in rows("voice.txt") if line[0] != "#"]
    lines = [f"voice/{c[0]}.ogg" for c in said if c[0].startswith("vs_") or c[2].startswith(SPOKEN_LATER)]
    return ["audio/" + f for f in sorted(late) + lines if os.path.exists(os.path.join(ASSETS, "audio", f))]

if __name__ == "__main__":
    names = only(); out = os.path.join(ASSETS, "audio/versus_only.txt"); open(out + ".part", "w").write("\n".join(names) + "\n"); os.replace(out + ".part", out)
    for kind, like in KINDS: some = [open(os.path.join(ASSETS, n), "rb").read() for n in names if re.search(like, n)]; print(f"{kind:20} {len(some):4} files {sum(map(len, some)) / 1e6:6.2f} MB, squeezed for the page {len(gzip.compress(b''.join(some), 6)) / 1e6:6.2f} MB")
