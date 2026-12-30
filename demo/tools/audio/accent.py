"""West Texas on paper: ordinary words written the way they are said out there. texan() writes sounds for one speech engine, drawl() respells for the other. What is on screen never changes."""
import re
from throat import engine

VOWEL = "aeiouɑæʌɐəɔɛɜɚɪʊ"

def _word(w):
    w = w.replace("aɪ", "aː").replace("aʊ", "æʊ")                                             # "right" keeps its mouth open, "out" starts further forward
    if w.endswith("ɪŋ") and any(c in VOWEL for c in w[:-2]): w = w[:-1] + "n"                 # fighting, running, something
    w = re.sub("ɛ(?=[nm])", "ɪ", w)                                                          # ten = tin
    w = re.sub("ˈæ(?=n[dt]?$)", "ˈæɪ", w)                                                    # hand, man, stand
    w = re.sub("ˈɪ(?=[mlnd]$)", "ˈɪə", w)                                                    # him, will: two beats
    w = re.sub("ˈɛ(?=[dls]$)", "ˈɛɪ", w)                                                     # bed, yes
    return w

def texan(text):
    s = engine().tokenizer.phonemize(text, "en-us"); return " ".join(_word(re.match(r"^(.*?)([.,!?;:…]*)$", w)[1]) + re.match(r"^(.*?)([.,!?;:…]*)$", w)[2] for w in s.split())


DROPS = {"get": "git", "ten": "tin", "twenty-four": "twenny-four", "fires": "fahrs", "environment": "envahrnment"}
AHS = {"i": "ah", "i'm": "ahm", "i'd": "ahd", "my": "mah", "right": "raht", "time": "tahm", "like": "lahk", "9": "nahn", "five": "fahv", "side": "sahd", "private": "prahvate", "minus": "mahnus", "popularized": "popular-ahzed", "signed": "sahned", "climb": "clahmb", "mind": "mahnd", "fair": "fay-er"}

def drawl(text, thick=True):
    """Respell a line for the engine that reads letters. thick also flattens every "eye" sound, which is truer but not always as easy to follow."""
    def say(m):
        w = m[0]; k = w.lower(); s = (AHS.get(k) if thick else None) or DROPS.get(k) or (k[:-1] + "'" if re.search("[aeiouy].*ing$", k) else None)
        return w if s is None else s[0].upper() + s[1:] if w[0].isupper() or k == "9" else s
    return re.sub(r"[A-Za-z0-9'\-]+", say, re.sub('[”“"]', "", text.replace("ought to be", "oughta be").replace("going to", "gonna")))
