"""Writes assets/audio/versus_only.txt: every recording that only Versus needs, one path a line from assets/ on. The page fetches them after the story's.      python versus_only.py
Mouth movements are not in it: they are tiny, and the game reads them once, at the start. Run this after adding or removing a sound."""
import gzip, os, re

ASSETS = os.environ.get("DF_ASSETS", os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../assets"))
KINDS = (("fighters' voices", r"/(grunt|effort|hurt|taunt|win|sig)_"), ("their breath", r"/breath_"), ("Lonnie and the lot", r"/voice/"), ("music", r"/music/"), ("everything", ""))

def rows(name): return [line for line in open(os.path.join(ASSETS, "audio", name)).read().split("\n") if line.strip()]

def only():
    """Sounds stand under a Versus headline and nowhere above it; lines have an id that starts with vs_."""
    table = rows("sounds.txt"); start = next(i for i, line in enumerate(table) if line.startswith("# ---- Versus")); files = lambda lines: {f for line in lines if line[0] != "#" for f in re.findall(r"\S+\.ogg", line)}
    lines = [f"voice/{line.split('|')[0].strip()}.ogg" for line in rows("voice.txt") if line.startswith("vs_")]
    return ["audio/" + f for f in sorted(files(table[start:]) - files(table[:start])) + lines if os.path.exists(os.path.join(ASSETS, "audio", f))]

if __name__ == "__main__":
    names = only(); out = os.path.join(ASSETS, "audio/versus_only.txt"); open(out + ".part", "w").write("\n".join(names) + "\n"); os.replace(out + ".part", out)
    for kind, like in KINDS: some = [open(os.path.join(ASSETS, n), "rb").read() for n in names if re.search(like, n)]; print(f"{kind:20} {len(some):4} files {sum(map(len, some)) / 1e6:6.2f} MB, squeezed for the page {len(gzip.compress(b''.join(some), 6)) / 1e6:5.2f} MB")
