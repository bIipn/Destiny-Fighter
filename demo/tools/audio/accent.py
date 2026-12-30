"""West Texas on paper: turns ordinary words into sounds the way they are said out there."""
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
