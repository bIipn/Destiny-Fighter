"""Lonnie calls the Versus fights and the lot hollers names. The same people, made the same way as in voices.py. Here is only what these lines need on top: names short enough to be shouted in a row, and a count that keeps time.
    python versus_lines.py [how a line's id begins ...]"""
import sys
import listen, mouths, voices
from voices import *

READ.update({                                                                              # see voices.py: /0.3/ is a pause, {talk} drops the holler
    "vs_name_raul": "Rah-ool!", "vs_go_raul_1": "Speed bump, Rah-ool! Speed bump!", "vs_go_raul_2": "Shake it, Rah-ool! Shake it!",
    "vs_name_tizon": "Tee-sohn!", "vs_name_lechuza": "Lah Leh-choo-zah!", "vs_name_chupa": "Choopa kahbra!", "vs_name_sabine": "Sabeen Jack!", "vs_name_pumpjack": "Pump Jack!",
    "vs_wins_3": "Wins it! /.3/ {talk} And I bet the other way.", "vs_wins_4": "That's your winner! /.1/ I never doubted it. /.45/ {talk} I doubted it a little.",
    "vs_draw": "A draw! /.1/ All bets go to the house! /.3/ I'm the house!",
    "vs_go_tizon_1": "Tee-sohn! Turn up the heat!", "vs_go_tizon_2": "Somebody find a hose! Go, Tee-sohn!", "vs_go_chupa_1": "Get his goat, Choopa! Get his goat!", "vs_go_chupa_2": "Good Choopa! Stay over there!",
    "vs_go_sabine_1": "Take him swimming, Sabeen!", "vs_go_sabine_2": "Supper time, Sabeen! Supper time!", "vs_go_lechuza_1": "Claws out, Leh-choo-zah! Claws out!", "vs_go_lechuza_2": "I ain't looking, Leh-choo-zah! I ain't looking!",
})
listen.SAME.update({"1": "one", "2": "two", "4": "four", "5": "five", "6": "six", "7": "seven", "8": "eight", "won": "one", "too": "two", "for": "four", "ate": "eight", "tin": "ten", "sabeen": "sabine", "pump jack": "pumpjack", "lah": "la", "camp out": "campout", "tee sohns": "tizon", "jackalopes": "jackalope", "somebodys": "somebody", "wind shield": "windshield", "suppertime": "supper time"})
listen.SAME.update({way: "raul" for way in ("rah ool", "raoul", "rahul", "ra ool", "rah ul", "rah rule", "raule")})
listen.SAME.update({way: "tizon" for way in ("tee sohn", "tee son", "t sohn", "t son", "t san", "t sone", "tee zone", "tyson")} | {way: "chupacabra" for way in ("choopa kahbra", "choopa cabra", "chupa cabra", "chupa cobra", "chuppacabra")} | {way: "lechuza" for way in ("leh choo zah", "let you za", "late you sa", "lay chusa", "lay choo sah", "le chuza", "letchuza")} | {way: "chupa" for way in ("choopa", "chuppa", "jupa")})     # how the listener writes down words it never learned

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
    """Every number, the best of all the times he said it. Each one is a little higher and a little louder than the one before, the way people count when he might still get up."""
    said = [counting(part, after, s) for part, after, tries in ((COUNT[:4], "", 8), (COUNT[3:7], "", 8), (COUNT[6:], "", 8), (COUNT[1:4], " And that is that!", 8), (COUNT[7:], " And that is that!", 20)) for s in range(1, tries + 1)]
    for i, n in enumerate(COUNT):
        if f"vs_count_{i + 1}" not in wanted: continue
        best = None; goal = 225 * 1.069 ** i; tries = []
        for x in (t[n] for t in said if n in t):
            mid = max(melody(x)[0], 60)
            for much in (1, 0.5, 0):                                                           # as far towards the height it should have as still sounds like him, or half of that, or not at all
                lift = float(np.clip(goal / mid, 0.92, 1.08)) ** much; y = respeed(x, lift); long = len(y) / SR; y = cut_short(finish(edges(y, 0.003, 0.03), "far"), EVERY); tries.append((alive(y) - 3 * max(0, long - 0.5) - 3 * abs(np.log2(mid * lift / goal)), y, long, mid * lift))
        for score, y, long, mid in sorted(tries, key=lambda t: -t[0]):                         # the listener is slow: only ask him about those that can still win
            if best and score + 2 <= best[0]: break
            sure = 1 - (missed(n, understood(y)) + missed(n, through(y)) + missed(n, through(y, 1.1))) / 3      # alone, and with everybody shouting behind him
            if best is None or score + 2 * sure > best[0]: best = (score + 2 * sure, y, sure, long, mid)
        if best is None: print(f"   {n}: nobody heard it"); continue
        yield f"vs_count_{i + 1}", level(best[1], -15.2 + 0.27 * i, -1); print(f"   {n}: heard {best[2]:.1f}, {best[3]:.2f} s, {best[4]:.0f} Hz")

QUICK = {"vs_name": 0.72, "vs_round": 0.9}                                                 # called in a row or against the clock: a short take beats a grand one

def quick(name, words, longest):
    """The take that is good and over in time."""
    keep_, RUNUP["lonnie"] = RUNUP["lonnie"], dict(RUNUP["lonnie"], far="Come on now, everybody listen to me.") if name == "vs_name_pumpjack" else RUNUP["lonnie"]      # after "listen up" his P disappears
    tries = sorted(ranked("lonnie", "far", words, voice_of("lonnie", "far"), "whole", 6, 6), key=lambda m: 1.5 * max(0, m["seconds"] - longest) - m["score"])[:5]; RUNUP["lonnie"] = keep_; best = None
    for m in tries:
        x = finish(dressed(m, "lonnie", "far"), "far"); score = alive(x) + 0.5 * m["score"] - 2 * missed(words, understood(x)) - missed(words, through(x)) - 1.5 * max(0, m["seconds"] - longest)
        if best is None or score > best[0]: best = (score, x, m)
    print(f"   {best[2]['seconds']:.2f} s, alive {best[2]['alive']:.2f}, heard: {best[2]['got']}"); return cut_short(best[1], best[2]["seconds"] + 0.12, 0.09)

def versus(longest=0.58):
    """That word only comes out short with a name on both sides of it."""
    best = None
    for s in range(1, 11):
        a, b = (("Billy", "Nathan"), ("Everett", "Boone"))[s % 2]; path = os.path.join(TAKES, f"lonnie_{key('versus', a, b, s)}.wav")
        if not os.path.exists(path): x = perform(f"Come on now, everybody listen up. {a} versus {b}!", voice_of("lonnie", "far"), s, 0.75); sf.write(path, x / np.abs(x).max() * 0.8, SR)
        x = load(path); got = heard(x); i = next((i for i, (w, _) in enumerate(got) if w.lower().strip(".,!") == "versus"), None)
        if i is None or i + 1 >= len(got): continue
        e = np.sqrt(np.convolve(x ** 2, np.ones(480) / 480, "same")); cut = [(lambda lo, hi: lo + int(np.argmin(e[lo:hi])))(max(0, n_of(t - 0.12)), n_of(t + 0.06)) for t in (got[i][1], got[i + 1][1])]; y = trim(x[cut[0]:cut[1]], -34, 0.008); z = cut_short(finish(edges(y, 0.004, 0.03), "far"), longest); score = alive(z) - 2 * missed("versus", understood(z)) - 3 * max(0, len(y) / SR - 0.5)
        if best is None or score > best[0]: best = (score, z, len(y) / SR, understood(z))
    print(f"   {best[2]:.2f} s, heard: {best[3]}"); return best[1]

def soon(who, feel, words, count):
    """As take() in voices.py, but happy sooner: there are eighty of these lines."""
    for more in (0, 4):
        best = ranked(who, feel, words, voice_of(who, feel), "whole", count, more)[:3]
        for m in best:
            kept = f"{m['path'][:-4]}.{feel}.json"
            if not os.path.exists(kept): x = finish(dressed(m, who, feel), feel); json.dump(dict(got=understood(x), crowd=through(x), alive=alive(x)), open(kept, "w"))
            out = json.load(open(kept)); lost = missed(words, out["crowd"]); m["score"] += out["alive"] - m["alive"] - 2.5 * missed(words, out["got"]) - lost; m.update(out, missed=missed(words, out["got"]), lost=lost)
        top = max(best, key=lambda m: m["score"])
        if top["missed"] < 0.2 and top["alive"] > 0.5 and (who == "lonnie" or top["lost"] < 0.5): break                     # somebody in the crowd has to be understood through the crowd
    return top

def spoken(name, who, how, text):
    """Any other line, as in voices.py but with fewer tries: two for Lonnie, one for somebody far off in the crowd."""
    feel = mood(how); x = np.zeros(0)
    for wait, f, words, _ in phrases(name, text, how): m = soon(who, f, words, 2 if who == "lonnie" else 1); x = np.concatenate([x, np.zeros(n_of(wait)), dressed(m, who, f)]); print(f"   {who} alive {m['alive']:.2f} in the crowd {m['lost']:.2f} | {m['got']}", flush=True)
    x = finish(x, feel); return cut_short(x, len(x) / SR - 0.1, 0.08) if who == "lonnie" else x

def keep(name, x, text, how): save(os.path.join("voice", name), x, 3, rate=32000); mouths.write(name, mouths.shapes(x, text, mouths.width(how))); print(f"{name}: {len(x) / SR:.2f} s", flush=True)

def main(only=()):
    rows = {name: (who, group, how, text) for name, who, group, how, text in mouths.script() if name.startswith("vs_") and (not only or any(name.startswith(o) for o in only))}
    for name, x in count([n for n in rows if n.startswith("vs_count")]) if any(n.startswith("vs_count") for n in rows) else (): keep(name, x, rows[name][3], rows[name][2])
    for name, (who, group, how, text) in rows.items():
        if group == "vs_count": continue
        if name == "vs_versus": x = versus()
        elif group in QUICK: x = quick(name, READ.get(name, text), QUICK[group])
        else: x = spoken(name, who, how, text)
        keep(name, x, text, how)

if __name__ == "__main__": main(sys.argv[1:])
