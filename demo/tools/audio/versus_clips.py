"""The recordings Versus needs on top of the story's (see fetch.py).      python versus_clips.py fetches them, python versus_clips.py credits lists who made what, the story's included"""
import sys
from urllib.parse import quote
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

def esc(licence, who, number, **names):
    """Recordings out of the same collection: name = the take, letter and class number the way the collection writes them."""
    fetch.CLIPS.update({name: (f"{ESC}{take[0]}-{number}-{take[1:]}.wav", who, number, licence) for name, take in names.items()})

# ---- What the creatures are made of
esc("CC0", "felix.blume", 158746, hog_low1="2A-2", hog_low2="2B-2", hog_low3="2C-2", hog_low4="2D-2")
esc("CC0", "tompallant", 257858, hog_snort="3A-2")
esc("CC0", "JarredGibb", 233151, hog_scream="3A-2")
esc("CC BY", "rvinyard", 117250, hog_boar="5A-2")
esc("CC BY", "confusion_music", 103418, hog_deep="5A-2")
esc("CC BY", "confusion_music", 103416, hog_howl="5A-2")
esc("CC BY", "YleArkisto", 253084, shoat1="3A-2", shoat2="3B-2", shoat3="3C-2", shoat4="3D-2", shoat5="3E-2")
esc("CC BY", "YleArkisto", 250869, shoat_long1="4B-2", shoat_long2="4C-2")
esc("CC BY", "confusion_music", 103423, bull1="2A-3")
esc("CC BY", "confusion_music", 103427, bull2="2A-3")
esc("CC BY", "confusion_music", 103428, bull3="2A-3")
esc("CC0", "lolamadeus", 194899, cow_rough1="5A-3", cow_rough2="5B-3", cow_rough3="5C-3", cow_rough4="5D-3")
esc("CC0", "kd_jack", 261464, chest_wind="5A-23")
esc("CC0", "RutgerMuller", 103999, wood_knocks="1A-30")
esc("CC0", "keweldog", 181132, nest="3A-14")
esc("CC0", "soundmary", 117630, leaves1="4A-25")
esc("CC0", "Ryding", 94342, leaves2="3A-25")
esc("CC0", "stijnjobse", 103401, timber1="3A-33", timber2="3B-33", timber3="3C-33", timber4="3D-33")
esc("CC0", "kingsrow", 181563, embers1="4A-12")
esc("CC0", "sagetyrtle", 145774, embers2="3A-12")
esc("CC0", "Everard", 17808, embers3="1A-12")
esc("CC0", "ReadeOnly", 186924, blaze="5A-12")
esc("CC0", "kyles", 51805, squeal1="1A-33", squeal2="1B-33", squeal3="1C-33", squeal4="1D-33", squeal5="1E-33", squeal6="1F-33", squeal7="1G-33")
esc("CC BY", "beskhu", 70367, groan="2A-33")
esc("CC BY", "dheming", 177779, ticking="5A-33")
esc("CC BY", "Benboncan", 101381, floorboard1="3A-33", floorboard2="3B-33")
esc("CC BY", "Anton", 160036, thunks="4A-33")
esc("CC0", "temawas", 133047, mad_cat1="4A-5", mad_cat2="4C-5")
esc("CC0", "Zabuhailo", 146964, yowl1="3A-5")
esc("CC0", "Zabuhailo", 146965, yowl2="3A-5")
esc("CC0", "Zabuhailo", 146972, yowl3="3A-5")
esc("CC0", "Pierre Grandjean", 203128, dog1="5A-0", dog2="5B-0")
esc("CC0", "Ligidium", 192236, dog3="4A-0")
esc("CC0", "polipa", 117271, dog4="2A-0")
esc("CC0", "Mewsel", 208030, dog5="5A-0")
esc("CC0", "the_yura", 211527, baby1="1A-20", baby2="1C-20")
esc("CC0", "TheAcidRomance", 260640, pig_long1="1A-2", pig_long2="1C-2")
esc("CC BY", "lonemonk", 107228, one_lung="2A-44")
esc("CC BY", "Stevious42", 259622, diesel="3A-44")
esc("CC BY", "Yuval", 209992, crane="5A-44")
esc("CC0", "avakas", 197118, brakes="5A-45")
esc("CC0", "felix.blume", 165845, coupling1="4A-45", coupling2="4B-45")
esc("CC0", "C_Rogers", 203373, bulb1="3A-39")
esc("CC0", "C_Rogers", 203374, bulb2="3A-39")
esc("CC0", "C_Rogers", 203377, bulb3="3A-39")

def pack(folder, who, page, **names):
    """The same for the packs whose files have plain names: name = the file."""
    fetch.CLIPS.update({name: (CO + quote(f"{folder}/{file}"), who, page, "CC0") for name, file in names.items()})

DUCK = ("rubberduck", "https://opengameart.org/users/rubberduck"); BURNES = ("Ben Burnes", "https://abstractionmusic.com")
pack("80-CC0-RPG-SFX", *DUCK, **{f"chain{k}": f"chain_0{k}.ogg" for k in (1, 2, 3)}, **{f"flames{k}": f"spell_fire_0{k}.ogg" for k in range(1, 8)})
pack("100-CC0-wood-metal-SFX", *DUCK, **{f"crack{k}": f"wood_cracking_0{k}.ogg" for k in (1, 2, 3, 4)}, **{f"snap_wood{k}": f"wood_breaking_0{k}.ogg" for k in (1, 2)})
pack("40-cc0-water-splash-slime-sfx", *DUCK, **{f"bubbles{k}": f"bubble_0{k}.ogg" for k in (1, 2, 3)})
pack("bb - Fans and Drones (Jul 2021)", *BURNES, furnace="Furnace Fan.wav")
pack("bb - Smol Mechanisms (May 2021)", *BURNES, ratchet="Ratchet Harsh 1.wav", wrench="Pipe Wrench 7.wav")
pack("bb - Toolbox Rummaging (Sept 2021)", *BURNES, stamp="Big Thump.wav")
pack("75-cc0-breaking-falling-hit-sfx", *DUCK, bolts1="bfh1_metal_falling_01.ogg", bolts2="bfh1_metal_falling_02.ogg", plate="bfh1_metal_hit_05.ogg")
pack("100-cc0-sfx-2", *DUCK, girder="sfx100v2_metal_hit_01.ogg")
pack("Micro Pack - NazdyNate - Electromagnetic Sounds", "NazdyNate", "https://github.com/lavenderdotpet/CC0-Public-Domain-Sounds", **{f"wires{k}": f"NazdyNate - {file}.wav" for k, file in enumerate(("Computer Monitor 1", "Computer Monitor 3", "Cell Phone 3", "EM Room Noise 1", "EM Room Noise 2"), 1)}, wires6="NazdyNate -Cell Microphone 2.wav", wires7="NazdyNate -Computer Tower 2.wav")
fetch.CLIPS.update({
    "static": (CC + "radio/static.ogg", "digifishmusic", 74936, "CC BY 4.0"),
    "chatter1": (CC + "radio/inaudible_chatter.ogg", "kwahmah_02", 255851, "CC BY 3.0"), "chatter2": (CC + "radio/inaudible_chatter_3.ogg", "kwahmah_02", 255851, "CC BY 3.0"),
    "ringing": (CC + "smash_fail/metal/smash_fail_metal_1.ogg", "dheming", 177783, "CC BY 4.0"), "steel": (CC + "smash_success/hit_vehicle/hit_vehicle1.ogg", "Halleck", 121621, "CC BY 3.0"),
    "torch": (CC + "tool/oxytorch_1.ogg", "rombart", 197800, "CC0"),
    "ignition": (CC + "fire/ignition.ogg", "Glaneur de sons", 34172, "CC BY 3.0"),
    "eruption": (CC + "explosion/small/explosion_small.ogg", "j1987", 140727, "CC0"),
})

if __name__ == "__main__": fetch.credits() if sys.argv[1:] == ["credits"] else fetch.fetch()
