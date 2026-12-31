"""Lonnie calls the Versus fights. The same voice, made the same way as in voices.py. Here is only what these lines need on top: names short enough to be shouted in a row, and a count that keeps time.
    python versus_lines.py [line id or group ...]"""
import sys
import listen, mouths, voices
from voices import *

READ.update({                                                                              # see voices.py: /0.3/ is a pause, {talk} drops the holler
    "vs_name_tizon": "Tee-sone!", "vs_name_lechuza": "La Leh-choo-sa!", "vs_name_chupa": "Choopa-cobra!", "vs_name_sabine": "Sabeen Jack!", "vs_name_pumpjack": "Pump jack!", "vs_name_jack": "Jack-a-lope!",
    "vs_wins_3": "Wins it! /.3/ {talk} And I bet the other way.", "vs_wins_4": "That's your winner! /.1/ I never doubted it. /.45/ {talk} I doubted it a little.",
    "vs_draw": "A draw! /.1/ All bets go to the house! /.3/ I'm the house!",
})
listen.SAME.update({"1": "one", "2": "two", "4": "four", "5": "five", "6": "six", "7": "seven", "8": "eight", "one": "one", "won": "one", "too": "two", "for": "four", "ate": "eight", "tin": "ten"})

COUNT = "One Two Three Four Five Six Seven Eight Nine Ten".split(); EVERY = 0.56             # he counts every 0.6 seconds, and a number that is still going would swallow the next one

def cut_short(x, seconds, fade=0.05):
    """No longer than this: what is left of the echo goes, never the word."""
    return x if len(x) <= n_of(seconds) else edges(x[:n_of(seconds)], 0, fade)

def counting(numbers, after, seed):
    """He counts a few numbers in one go, so that every one leans into the next. Returns the ones the listener heard, {number: sound}."""
    path = os.path.join(TAKES, f"lonnie_{key('count', numbers, seed)}.wav" if not after else f"lonnie_{key('count', numbers, after, seed)}.wav")
    if not os.path.exists(path): x = perform("Come on now, everybody count it! " + " ".join(f"{n}!" for n in numbers) + after, voice_of("lonnie", "far"), seed, 0.7); sf.write(path, x / np.abs(x).max() * 0.8, SR)
    x = load(path); got = heard(x); text = [" ".join(listen._plain(w)) for w, _ in got]; at = [i for i, w in enumerate(text) if w == "it"][:1]; e = np.sqrt(np.convolve(x ** 2, np.ones(720) / 720, "same")); cuts = []
    if not at: return {}
    for w in list(numbers) + after.split():
        if at[-1] + 1 >= len(text) or text[at[-1] + 1] != w.lower().strip("!"): break
        at.append(at[-1] + 1); a, b = max(0, n_of(got[at[-1]][1] - 0.16)), n_of(got[at[-1]][1] + 0.05); cuts.append(a + int(np.argmin(e[a:b])))
    return {n: trim(x[a:b], -34, 0.008) for n, a, b in zip(numbers, cuts, cuts[1:] + ([] if after else [len(x)]))}

def count(wanted):
    """Every number, the best of all the times he said it."""
    said = [counting(part, after, s) for part, after in ((COUNT[:4], ""), (COUNT[3:7], ""), (COUNT[6:], ""), (COUNT[1:4], " And that is that!"), (COUNT[7:], " And that is that!")) for s in range(1, 9)]
    for i, n in enumerate(COUNT):
        if f"vs_count_{i + 1}" not in wanted: continue
        best = None
        for x in (t[n] for t in said if n in t):
            y = cut_short(finish(edges(x, 0.003, 0.03), "far"), EVERY); mid, wide, _ = melody(x); sure = 1 - missed(n, understood(y)); long = len(x) / SR; score = 2 * sure + alive(y) - 3 * max(0, long - 0.46) - 0.8 * abs(np.log2(max(mid, 60) / (225 + 5 * i)))
            if best is None or score > best[0]: best = (score, y, sure, long, mid)
        if best is None: print(f"   {n}: nobody heard it"); continue
        yield f"vs_count_{i + 1}", best[1]; print(f"   {n}: heard {best[2]:.0f}, {best[3]:.2f} s, {best[4]:.0f} Hz")

def keep(name, x, text, how): save(os.path.join("voice", name), x, 5, rate=32000); mouths.write(name, mouths.shapes(x, text, mouths.width(how))); print(f"{name}: {len(x) / SR:.2f} s", flush=True)

def main(only=()):
    rows = {name: (who, group, how, text) for name, who, group, how, text in mouths.script() if name.startswith("vs_") and (not only or name in only or group in only)}
    for name, x in count([n for n in rows if n.startswith("vs_count")]) if any(n.startswith("vs_count") for n in rows) else (): keep(name, x, rows[name][3], rows[name][2])
    for name, (who, group, how, text) in rows.items():
        if group == "vs_count": continue
        x = line(name, who, how, text); x = cut_short(x, len(x) / SR - (0.24 if group in ("vs_name", "vs_versus") else 0.1), 0.08); keep(name, x, text, how)

if __name__ == "__main__": main(sys.argv[1:])
