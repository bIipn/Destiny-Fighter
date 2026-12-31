"""The recordings Versus needs on top of the story's (see fetch.py).      python versus_clips.py fetches them, python versus_clips.py credits lists who made what, the story's included"""
import sys
import fetch
from fetch import ESC, CC, CO

fetch.CLIPS.update({
    "man_deep": (ESC + "5-260164-A-23.wav", "klankbeeld", 260164, "CC BY"),
    "man_loose": (ESC + "4-210000-B-23.wav", "jason130178", 210000, "CC BY"),
    "man_long": (ESC + "2-54961-A-23.wav", "cidchili", 54961, "CC0"),
    "man_quick": (ESC + "5-234335-A-23.wav", "mcroce", 234335, "CC0"),
    "scream1": (CC + "speech/ferals/male_scream_1.ogg", "tim.kahn", 631835, "CC BY 4.0"),
    "scream2": (CC + "speech/ferals/male_scream_2.ogg", "tim.kahn", 631835, "CC BY 4.0"),
})

if __name__ == "__main__": fetch.credits() if sys.argv[1:] == ["credits"] else fetch.fetch()
