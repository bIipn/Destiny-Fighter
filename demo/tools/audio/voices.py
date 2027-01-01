"""Stand-in voices for every line in voice.txt.  Nobody real is in here: each person is a blend that does not exist, first spoken by one engine to set the voice, then performed by a second engine in that voice.
Every phrase is performed several times; what a listener understands, how alive it sounds and how it moves decide which take stays.      python voices.py [line id ...]"""
import functools, hashlib, json, os, re, sys
from throat import *
from accent import texan, drawl
from listen import heard, understood, through, missed, alive
import fetch, mouths

TAKES = os.path.join(WORK, "takes"); os.makedirs(TAKES, exist_ok=True)

# ---- The cast: what they say to show their voice, who they are blended from, how fast, how the blend is pushed into shape, and how high they should end up (Hz)

PEOPLE = {
    "lonnie": dict(far=("Come on now, gentlemen, right this way! I got a whole truckload of bad ideas! Don't be shy, my man is ready tonight!", dict(am_fenrir=.7, am_echo=.3), 1.2, dict(pitch=1.3, swing=1.3, size=.92, bright=1), 225),
                   talk=("Naw, listen here, I been thinking about it all night. You do your thing, I do my thing. Everybody goes home with a little something in his pocket.", dict(am_fenrir=.7, am_echo=.3), 1.22, dict(pitch=1.17, swing=1.2, size=.93, bright=.8), 170),
                   close=("Hey, I know you're tired. Nobody else out here seen it, but I did. You just keep on doing what you're doing.", dict(am_fenrir=.7, am_echo=.3), 1.05, dict(pitch=1.1, swing=1.05, size=.94, breath=.1), 140), drawls=True),
    "boone": dict(talk=("I been working nights since about the spring. It's all right, I don't mind it. Quiet, mostly, and nobody bothers you.", dict(am_liam=.6, am_eric=.4), .95, dict(pitch=1.0, swing=.8, size=1.02), 112), drawls=True),
    "truck": dict(talk=("Well, how you doing, little man? My mama always told me to take my time. So I'm fixing to take my time.", dict(am_onyx=.7, am_adam=.3), .86, dict(pitch=.88, swing=1.05, size=1.08), 82), drawls=True, deeper=.94),
    "ofelia": dict(talk=("I have run this place for twenty two years. I don't want your story, I want my money. Then you can all go home.", dict(af_alloy=.5, ef_dora=.5), .92, dict(pitch=.88, swing=.85), 135)),
    "wyatt": dict(talk=("I was just thinking, sir, that maybe I could help out. I can drive, and I don't mind nights. That's all right with me if it's all right with you.", dict(am_puck=.5, am_echo=.5), 1.05, dict(pitch=1.2, swing=1.1, size=.95), 160), drawls=True),
    "frachand": dict(talk=("Come on, big fella, get after him! He ain't got nothing left! Look at him, he's looking for the door!", dict(am_adam=.7, am_puck=.3), 1.05, dict(pitch=1.15, swing=1.2, size=1.05, rough=.4), 175), drawls=True),
    "frachand2": dict(talk=("Come on, big fella, get after him! He ain't got nothing left! Look at him, he's looking for the door!", dict(am_onyx=.6, am_fenrir=.4), 1.1, dict(pitch=1.2, swing=1.2, size=1.04, rough=.4), 150), drawls=True),
    "righand": dict(talk=("That's it, keep your hands up, son! Work him, work him! Don't you let that old boy breathe!", dict(am_fenrir=.7, am_michael=.3), 1.05, dict(pitch=1.2, swing=1.2, size=1.02, rough=.4), 190), drawls=True),
    "righand2": dict(talk=("That's it, keep your hands up, son! Work him, work him! Don't you let that old boy breathe!", dict(am_eric=.7, am_adam=.3), 1.1, dict(pitch=1.25, swing=1.2, size=1.0, rough=.3), 170), drawls=True),
    "woman1": dict(talk=("Oh my Lord, look at that! Somebody hold my drink! I am not paying for that windshield!", dict(af_nova=.6, af_sky=.4), 1.1, dict(pitch=1.1, swing=1.25), 250), drawls=True),
}

# ---- What they say just before a short line. The engine needs a sentence to get going, so it gets one, and it is cut off again at the pause that follows

RUNUP = {
    "lonnie": dict(far="Come on now, everybody listen up.", talk="Naw, I was thinking about that too.", close="Hey, come here a second, man."), "boone": dict(talk="I don't know about all that."), "truck": dict(talk="Well, how about that, little man."),
    "ofelia": dict(talk="I already told you people one time."), "wyatt": dict(talk="I was just thinking about it, sir."), "frachand": dict(talk="Come on, big fella, get after him."), "frachand2": dict(talk="Come on, big fella, get after him."),
    "righand": dict(talk="That's it, keep your hands up, son."), "righand2": dict(talk="That's it, keep your hands up, son."), "woman1": dict(talk="Oh my Lord, would you look at that."),
}

# ---- Direction, only for lines that need more than a breath at every full stop. /0.4/ is a pause in seconds, {close} changes how the next words are said, {breath} is a real one

READ = {
    "in_13": "Barn rules! No eyes, no nuts, no biting. /.25/ Three-minute rounds on my phone.",
    "in_14": "You tap, you holler or you go to sleep, it's over. /.25/ And anybody hits a man after he quits /.12/ answers to this whole parking lot.",
    "in_16": "And Ofelia, God help you. /.45/ Out of Rig 9, /.15/ named for the rock layer drill bits hate: /.4/ Boone Hardpan Escalante!",
    "in_08": "Somebody dies in my lot, Lonnie, /.12/ I'm burying you with him.",
    "co_ate_2": "You're all right! You're all right! /.75/ {close} Is he all right?",
    "co_jab_2": "Jab! Boone! That's what it's for!", "co_shoot_1": "Now! Go under him! Now!", "co_ten_1": "Ten seconds! Ten!", "co_base_1": "Post! Post your hand!", "co_elbow_1": "Short ones! Short elbows!", "co_letgo_1": "He's done! Boone! He's done!",
    "co_circle_2": "Don't you back up straight! Circle!", "tr_tap_1": "Okay! Okay!", "tr_gassed_1": "{breath} Hold on. /.1/ {breath} Hold on now.", "tr_taunt_2": "Come on. Stand still a second.",
    "ro_win_1": "Look at him. He's breathing like a leaf blower and you ain't hardly sweating. /.2/ Don't get cute. Same thing again.",
    "ro_even_1": "You keep backing straight up, you're going to back into Ofelia's truck, /.15/ and she will bill you for the dent.",
    "ro_even_2": "Every time he throws that right, he digs his back foot in first. /.22/ Like a bull pawing. /.35/ {close} You heard it. I watched you hear it.",
    "ro_lose_1": "Hey. Look at me. /.3/ Breathe through your nose, you sound like me on a flight of stairs.", "ro_lose_3": "Okay. New plan. Same as the old plan, except you do it: /.15/ he swings, you go under.",
    "de_mailbox": "You stood there like a mailbox, Boone. /.35/ His name is Truck. What do trucks do to mailboxes?", "de_tape": "Look. Every time.",
    "wi_house": "Escalante. The big one's out of gas and I'm out of patience.", "wi_brand": "A decision. In a parking lot. /.3/ You're killing my brand.",
    "ou_02": "Side action. Minus the house. /.1/ Minus Wyatt's eighty, that boy's buying a boat. /.1/ Minus what I owe Darnell.", "ou_05": "Okay. The side action was more of a spiritual win.",
    "ou_06": "That thing you do. Where you go all still, and then.", "ou_07": "That ain't bar fighting, Boone. /.45/ That's something real.",
}

def phrases(line, text, how):
    """[(seconds of silence before, how, words, real breath first)]"""
    out = []; wait = 0.0; feel = mood(how); breath = False
    if line not in READ:                                                                    # short sentences are said in one go, longer ones get a breath between them
        parts = re.findall(r"[^.!?]+[.!?]+", text) or [text]; joined = [parts[0]]
        for p in parts[1:]:
            if len(joined[-1].split()) < 5 or len(p.split()) < 4: joined[-1] += p
            else: joined.append(p)
        text = f" /{dict(far=.2, talk=.26, close=.34)[feel]}/ ".join(joined)
    else: text = READ[line]
    for bit in re.split(r"(/[\d.]+/|\{\w+\})", text):
        bit = bit.strip()
        if not bit: continue
        if bit[0] == "/": wait += float(bit.strip("/"))
        elif bit == "{breath}": breath = True
        elif bit[0] == "{": feel = bit[1:-1]
        else: out.append((wait, feel, bit, breath)); wait = 0.0; feel = mood(how); breath = False
    return out


# ---- The performing engine

@functools.lru_cache(None)
def _performer():
    import sherpa_onnx as so
    p = os.path.join(fetch.SPEECH, "pocket") + "/"; c = so.OfflineTtsPocketModelConfig(lm_flow=p + "lm_flow.int8.onnx", lm_main=p + "lm_main.int8.onnx", encoder=p + "encoder.onnx", decoder=p + "decoder.int8.onnx", text_conditioner=p + "text_conditioner.onnx", vocab_json=p + "vocab.json", token_scores_json=p + "token_scores.json")
    return so.OfflineTts(so.OfflineTtsConfig(model=so.OfflineTtsModelConfig(pocket=c, num_threads=1, provider="cpu")))

def perform(words, voice, seed, heat=0.8):
    """One performance. The text goes in whole and its pauses stay as long as they are: left alone, the engine starts cold on every sentence and squeezes the silences."""
    import sherpa_onnx as so
    longest = 2.5 + 0.42 * len(words.split()); g = so.GenerationConfig(); g.reference_audio = signal.resample_poly(voice, 1, 2).astype(np.float32); g.reference_sample_rate = 24000; g.num_steps = 5; g.silence_scale = 1.0
    g.extra = {"seed": str(seed), "temperature": str(heat), "min_char_in_sentence": "400", "max_char_in_sentence": "600", "frames_after_eos": "4", "max_frames": str(int(longest * 12.5))}; a = _performer().generate(words, g)
    return trim(signal.resample_poly(np.asarray(a.samples, float), SR // 24000, a.sample_rate // 24000))

def without(x, lead, words):
    """(the sound, what was heard) of a line whose run-up has been cut off at the pause after it. Nothing if there was no pause."""
    got = heard(x); text = lambda a, b: " ".join(w for w, _ in got[a:b]); k = min(range(1, len(got)), key=lambda k: missed(words, text(k, None)) + 0.5 * missed(lead, text(0, k)), default=0)
    if not k: return None, ""
    e = np.sqrt(np.convolve(x ** 2, np.ones(480) / 480, "same"))[::240]; quiet = e < 0.03 * np.percentile(e, 95); lo, hi = int(max(got[k - 1][1], got[k][1] - 0.7) * 200), min(int((got[k][1] + 0.12) * 200), len(e)); run = most = end = 0
    for i in range(lo, hi):
        run = run + 1 if quiet[i] else 0
        if run > most: most, end = run, i
    return (trim(x[end * 240 - 480:]), text(k, None)) if most >= 14 else (None, "")

def melody(x):
    f, _ = pyworld.harvest(np.ascontiguousarray(x), SR, 65, 620, 5.0); v = f[f > 0]
    if len(v) < 8: return 0.0, 0.0, 0.0
    end = f[int(len(f) * 0.8):]; end = end[end > 0]; mid = np.median(v); return float(mid), float(12 * np.log2(np.percentile(v, 95) / np.percentile(v, 5))), float(12 * np.log2(np.median(end) / mid)) if len(end) else 0.0

def role(who, feel): return PEOPLE[who].get(feel) or PEOPLE[who]["talk"]

def key(*what): return hashlib.md5(repr(what).encode()).hexdigest()[:14]

@functools.lru_cache(None)
def sketch(who, feel):
    """The blend itself, reading its own introduction. Clear, but stiff."""
    words, blend, speed, push, _ = role(who, feel); path = os.path.join(TAKES, f"{who}_{key('sketch', words, blend, speed, push)}.wav")
    if not os.path.exists(path): d = bool(PEOPLE[who].get("drawls")); x = reshape(speak(texan(words) if d else words, person(**blend), speed, d), r=rng(3), **push); sf.write(path, x / np.abs(x).max() * 0.7, SR)
    return load(path)[:n_of(10)]

@functools.lru_cache(None)
def voice_of(who, feel):
    """The same person once the performer has read that introduction in their voice: the best take of each sentence, joined. This is what gives the lines their life."""
    out = []
    for words in re.findall(r"[^.!?]+[.!?]+", role(who, feel)[0]): x = load(ranked(who, feel, words.strip(), sketch(who, feel), "intro", 3)[0]["path"]); out += [x / np.sqrt(np.mean(x ** 2)) * 0.1, np.zeros(n_of(0.18))]
    return np.concatenate(out)[:n_of(10)]

def ranked(who, feel, words, voice, stage, count, more=0):
    """Several performances of one phrase, the best one first. All of them are kept, so running this again costs nothing."""
    high_ = role(who, feel)[4]; tries = []; lead = "" if stage == "intro" or len(words.split()) > 16 else RUNUP[who].get(feel) or RUNUP[who]["talk"]; count += 2 * (len(words.split()) < 5) + more
    for seed in range(1, count + 9):
        thick = seed % 2 == 1; say = (lambda t: drawl(t, thick)) if PEOPLE[who].get("drawls") else str; spoken = " ".join(filter(None, (lead and say(lead), say(words)))); path = os.path.join(TAKES, f"{who}_{key(stage, spoken, seed, role(who, feel))}.wav")
        if not os.path.exists(path[:-4] + ".json"):
            x = perform(spoken, voice, seed, 0.8 if seed < 25 else 1.0); x, got = without(x, lead, words) if lead else (x, understood(x))
            if x is None or missed(words, got) > 0.5: json.dump(dict(missed=9), open(path[:-4] + ".json", "w"))
            else: mid, wide, end = melody(x); sf.write(path, x / (np.abs(x).max() + 1e-9) * 0.8, SR); json.dump(dict(words=words, got=got, missed=missed(words, got), alive=alive(x), pitch=mid, wide=wide, end=end, seconds=len(x) / SR, path=path), open(path[:-4] + ".json", "w"))
        m = json.load(open(path[:-4] + ".json"))
        if m["missed"] >= 9: continue
        m["missed"] = missed(words, m["got"])
        pace = max(1, len(re.findall("[aeiouy]+", words.lower()))) / m["seconds"]; off = abs(np.log2(max(m["pitch"], 40) / high_))
        m["score"] = -2.5 * m["missed"] + m["alive"] + 0.03 * min(m["wide"], 14) + (0.02 * m["end"] if feel == "far" else 0) + 0.08 * thick - 0.25 * max(0, 2.6 - pace) - 0.25 * max(0, pace - 7.5) - 0.9 * off; tries.append(m)
        clean = [t for t in tries if t["missed"] == 0]
        if not more and seed >= 4 and any(t["score"] > 1.25 for t in clean) or seed >= count and clean: break      # plainly good already, or good enough after a fair number of tries
    if not tries: raise SystemExit(f"nobody could understand {who}: {words}")
    return sorted(tries, key=lambda t: -t["score"])

def dressed(m, who, feel):
    """A take with its pauses and its weight put right."""
    k = PEOPLE[who].get("deeper", 1.0); x = load(m["path"]); x = respeed(x, k) if k != 1.0 else x; x = brisk(edges(trim(x, -40, 0.012), 0.004, 0.03), dict(far=0.26, talk=0.34, close=0.5)[feel]); return x / np.sqrt(np.mean(x ** 2)) * 0.1

def good(m, who, feel):
    """Every word there, in the crowd too, nothing of a machine in it (real people who read calmly score between 0.3 and 0.9 as well), a tone that can be mended, and the person's own pitch, give or take six semitones."""
    return m["missed"] == 0 and m["lost"] < 0.3 and m["alive"] > (0.5 if feel == "far" else 0.4) and m["dull"] < 9 and abs(np.log2(max(m["pitch"], 40) / role(who, feel)[4])) < 0.55

def take(who, feel, words, count=6):
    """The performance that still stands up once it is finished and out in the lot, with a crowd around it. If none of the first ones is good, more are tried."""
    for more in (0, count, 2 * count, 4 * count):
        tries = ranked(who, feel, words, voice_of(who, feel), "whole", count, more)
        for m in tries: m["dull"] = dull(dressed(m, who, feel), feel); m["score"] -= 0.05 * max(0, m["dull"] - 3)
        best = sorted(tries, key=lambda m: -m["score"])[:8]
        for m in best:
            kept = f"{m['path'][:-4]}.{feel}.2.json"
            if not os.path.exists(kept): x = finish(dressed(m, who, feel), feel); json.dump(dict(got=understood(x), crowd=through(x), alive=alive(x)), open(kept, "w"))
            out = json.load(open(kept)); lost = missed(words, out["crowd"]); m["score"] += out["alive"] - m["alive"] - 2.5 * missed(words, out["got"]) - lost; m.update(out, missed=missed(words, out["got"]), lost=lost)
        top = max(best, key=lambda m: m["score"])
        if good(top, who, feel): break
    return top


# ---- Putting a line together

def breath(r, speed=0.85): return respeed(high(load(fetch.path("breath_man")), 150, 2)[n_of(1.03):n_of(1.6)], speed * r.uniform(0.95, 1.05))

def chuckle(r):
    """Truck laughing through a bloody mouth: a real laugh, slowed until it weighs 280 pounds."""
    x = np.zeros(n_of(2.6)); a = high(load(fetch.path("laugh2")), 120, 2); place(x, edges(respeed(a[n_of(0.86):n_of(1.24)], 0.56), 0.01, 0.1), 0, 0.8); place(x, edges(respeed(a[n_of(1.42):n_of(2.02)], 0.57), 0.01, 0.12), 0.95, 0.7); return low(x[:n_of(2.15)], 3400, 1)

def brisk(x, longest):
    """The same words with no pause longer than this: the engine likes to think between sentences, people at a fight don't."""
    e = np.sqrt(np.convolve(x ** 2, np.ones(480) / 480, "same"))[::240]; quiet = np.concatenate([[False], e < 0.05 * np.percentile(e, 95), [False]]); edge = np.flatnonzero(np.diff(quiet.astype(int))); keep = n_of(longest / 2); out = x[:0]; at = 0
    for a, b in edge.reshape(-1, 2) * 240:
        if b - a > 2 * keep and a > 0 and b < len(x): out = np.concatenate([out, edges(x[at:a + keep], 0.001 if at else 0, 0.02)]); at = b - keep
    return np.concatenate([out, edges(x[at:], 0.02 if at else 0, 0)])

def line(name, who, how, text):
    r = rng([sum(map(ord, name)), 5]); feel = mood(how)
    if name == "tr_laugh_1": x = chuckle(r)
    else:
        x = np.zeros(0)
        for wait, f, words, gasp in phrases(name, text, how):
            m = take(who, f, words); s = dressed(m, who, f)
            if gasp: b = breath(r); s = np.concatenate([edges(b / np.abs(b).max() * 0.16, 0.05, 0.1), np.zeros(n_of(0.05)), s])
            print(f"   {who} {f:5} missed {m['missed']:.2f} in the crowd {m['lost']:.2f} alive {m['alive']:.2f} dull {m['dull']:4.1f} pitch {m['pitch']:3.0f} wide {m['wide']:4.1f} | {m['got']}", flush=True)
            x = np.concatenate([x, np.zeros(n_of(wait)), s])
    return finish(x, feel)

def main(only=()):
    for name, who, group, how, text in mouths.script():
        if only and name not in only and who not in only and group not in only: continue
        x = line(name, who, how, text); save(os.path.join("voice", name), x, 5, rate=32000); mouths.write(name, mouths.shapes(x, text, mouths.width(how))); print(f"{name}: {len(x) / SR:.2f} s", flush=True)

if __name__ == "__main__": main(sys.argv[1:])
