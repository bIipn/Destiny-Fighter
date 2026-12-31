"""Gets the open recordings the sounds are built from. Most are CC0 (no strings). The CC BY ones may be used and sold too, but the game has to name who made them.
    python fetch.py            the recordings, 25 MB, into $DF_AUDIO_WORK/open
    python fetch.py speech     what voices.py and listen.py need, 1.3 GB, into $DF_AUDIO_WORK/speech
    python fetch.py credits    prints who made what
"""
import os, subprocess, sys
from kit import WORK

ESC = "https://raw.githubusercontent.com/karolpiczak/ESC-50/master/audio/"                 # Freesound clips with the licence of each one listed
MT = "https://raw.githubusercontent.com/luanti-org/minetest_game/master/mods/default/sounds/"
CC = "https://raw.githubusercontent.com/Fris0uman/CDDA-Soundpacks/02b65460a808624b500013d4b9aa71dccd968817/sound/CC-Sounds/"      # the same, a credits file in every folder
BL = "https://raw.githubusercontent.com/rafaelmardojai/blanket/master/data/resources/sounds/"      # a listening app that lists the source and licence of each of its recordings
SP = "https://raw.githubusercontent.com/sonic-pi-net/sonic-pi/dev/etc/samples/"            # the recordings that come with a music program, all CC0, each with its page on Freesound
CO = "https://raw.githubusercontent.com/lavenderdotpet/CC0-Public-Domain-Sounds/f2b6264f9ab89fabc266914c3654685d68c5a39b/"      # packs of small everyday noises, all CC0; the packs say so themselves
KO = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
SH = "https://github.com/k2-fsa/sherpa-onnx/releases/download/"
OPEN = os.path.join(WORK, "open"); SPEECH = os.path.join(WORK, "speech")
ENGINES = {                                                                                # in the game you hear the first three; the last two only listen
    "kokoro-v1.0.onnx": KO + "kokoro-v1.0.onnx", "voices-v1.0.bin": KO + "voices-v1.0.bin",     # Kokoro, Apache-2.0
    "pocket": SH + "tts-models/sherpa-onnx-pocket-tts-int8-2026-01-26.tar.bz2",                 # Pocket TTS by Kyutai, CC BY 4.0: has to be named in the credits
    "listener": SH + "asr-models/sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8.tar.bz2", "ears": SH + "audio-tagging-models/sherpa-onnx-ced-base-audio-tagging-2024-04-19.tar.bz2",
}
CLIPS = {                                                                                  # our name: (address, who recorded it, its number on freesound.org or its page, licence)
    "stones1": (MT + "default_gravel_dug.1.ogg", "lolamadeus", 179341, "CC0"),
    "stones2": (MT + "default_gravel_dug.2.ogg", "lolamadeus", 179341, "CC0"),
    "stones3": (MT + "default_gravel_dug.3.ogg", "lolamadeus", 179341, "CC0"),
    "stones4": (MT + "default_gravel_dig.1.ogg", "lolamadeus", 179341, "CC0"),
    "stones5": (MT + "default_gravel_dig.2.ogg", "lolamadeus", 179341, "CC0"),
    "gravel1": (ESC + "4-218304-A-25.wav", "MentalSanityOff", 218304, "CC0"),
    "gravel2": (ESC + "4-218304-B-25.wav", "MentalSanityOff", 218304, "CC0"),
    "claps1": (ESC + "2-76408-A-22.wav", "therabidfrog", 76408, "CC0"),
    "claps2": (ESC + "2-76408-B-22.wav", "therabidfrog", 76408, "CC0"),
    "claps3": (ESC + "2-76408-C-22.wav", "therabidfrog", 76408, "CC0"),
    "claps4": (ESC + "2-76408-D-22.wav", "therabidfrog", 76408, "CC0"),
    "breath_slow": (ESC + "1-30709-A-23.wav", "UncleSigmund", 30709, "CC0"),
    "breath_mid": (ESC + "1-30709-B-23.wav", "UncleSigmund", 30709, "CC0"),
    "breath_fast": (ESC + "1-30709-C-23.wav", "UncleSigmund", 30709, "CC0"),
    "breath_nose1": (ESC + "4-205526-A-23.wav", "movethemoon", 205526, "CC0"),
    "breath_nose2": (ESC + "4-205526-B-23.wav", "movethemoon", 205526, "CC0"),
    "can1": (ESC + "2-144031-A-34.wav", "timgormly", 144031, "CC0"),
    "can2": (ESC + "5-236299-A-34.wav", "beansqueso31", 236299, "CC0"),
    "rooster": (ESC + "1-34119-A-1.wav", "Charliefarley", 34119, "CC0"),
    "throat1": (ESC + "4-157296-A-24.wav", "husky70", 157296, "CC0"),
    "throat3": (ESC + "5-184871-A-24.wav", "Eelke", 184871, "CC0"),
    "throat5": (ESC + "5-204604-A-24.wav", "pikachu09", 204604, "CC0"),
    "laugh1": (ESC + "5-263775-A-26.wav", "scottemoil", 263775, "CC0"),
    "laugh2": (ESC + "5-263775-B-26.wav", "scottemoil", 263775, "CC0"),
    "laugh3": (ESC + "3-119459-A-26.wav", "Eneasz", 119459, "CC0"),
    "cheer1": (ESC + "5-221567-A-22.wav", "AlaskaRobotics", 221567, "CC0"),
    "cheer2": (ESC + "5-221568-A-22.wav", "AlaskaRobotics", 221568, "CC0"),
    "crowd1": (ESC + "4-189830-A-22.wav", "klankbeeld", 189830, "CC BY 3.0"),
    "crowd_claps": (ESC + "3-138114-A-22.wav", "snakebarney", 138114, "CC0"),
    "clapping1": (ESC + "1-115920-B-22.wav", "issalcake", 115920, "CC0"),
    "clapping2": (ESC + "1-115920-A-22.wav", "issalcake", 115920, "CC0"),
    "clapping3": (ESC + "2-25293-A-22.wav", "freesound", 25293, "CC0"),
    "clapping4": (ESC + "3-149465-A-22.wav", "Clagnut", 149465, "CC0"),
    "laughs1": (ESC + "1-30039-A-26.wav", "Corsica_S", 30039, "CC BY 3.0"),
    "laughs2": (ESC + "1-30043-A-26.wav", "Corsica_S", 30043, "CC BY 3.0"),
    "laugh4": (ESC + "1-36164-B-26.wav", "sagetyrtle", 36164, "CC0"),
    "laugh5": (ESC + "1-73123-A-26.wav", "sagetyrtle", 73123, "CC0"),
    "laugh6": (ESC + "5-244526-A-26.wav", "smartxxd", 244526, "CC0"),
    "room_talk": (BL + "coffee-shop.ogg", "stephan", "https://soundbible.com/1664-Restaurant-Ambiance.html", "Public domain"),
    "summer_night": (BL + "summer-night.ogg", "Lisa Redfern", "https://soundbible.com/2083-Crickets-Chirping-At-Night.html", "Public domain"),
    "wind": (BL + "wind.ogg", "felix.blume", 217506, "CC0"),
    "punch1": (CC + "melee_hit_flesh/default/unarmed_hit_flesh_1.ogg", "deleted_user_7146007", 383882, "CC0"),
    "punch2": (CC + "melee_hit_flesh/default/unarmed_hit_flesh_2.ogg", "deleted_user_7146007", 383882, "CC0"),
    "punch3": (CC + "melee_hit_flesh/default/unarmed_hit_flesh_3.ogg", "deleted_user_7146007", 383882, "CC0"),
    "punch4": (CC + "melee_hit_flesh/default/unarmed_hit_flesh_4.ogg", "deleted_user_7146007", 383882, "CC0"),
    "punch5": (CC + "melee_hit_flesh/default/unarmed_hit_flesh_5.ogg", "deleted_user_7146007", 383882, "CC0"),
    "smack1": (CC + "melee_hit_flesh/small_bash/small_bash_flesh_1.ogg", "mateusboga", 426065, "CC0"),
    "smack2": (CC + "melee_hit_flesh/small_bash/small_bash_flesh_2.ogg", "mateusboga", 426065, "CC0"),
    "smack3": (CC + "melee_hit_flesh/small_bash/small_bash_flesh_3.ogg", "mateusboga", 426065, "CC0"),
    "smack4": (CC + "melee_hit_flesh/small_bash/small_bash_flesh_4.ogg", "mateusboga", 426065, "CC0"),
    "thud1": (CC + "melee_hit_flesh/big_bash/big_bash_flesh_1.ogg", "SilverIllusionist", 470587, "CC BY 3.0"),
    "thud2": (CC + "melee_hit_flesh/big_bash/big_bash_flesh_2.ogg", "original_sound", 376818, "CC BY 3.0"),
    "step1": (CC + "plmove/walk_t_gravel_1.ogg", "ali-6868", 384871, "CC0"),
    "step2": (CC + "plmove/walk_t_gravel_2.ogg", "ali-6868", 384872, "CC0"),
    "step3": (CC + "plmove/walk_t_gravel_3.ogg", "ali-6868", 384873, "CC0"),
    "step4": (CC + "plmove/walk_t_gravel_4.ogg", "ali-6868", 384874, "CC0"),
    "step5": (CC + "plmove/walk_t_gravel_5.ogg", "ali-6868", 384875, "CC0"),
    "step6": (CC + "plmove/walk_t_gravel_6.ogg", "ali-6868", 384876, "CC0"),
    "step7": (CC + "plmove/walk_t_gravel_7.ogg", "ali-6868", 384877, "CC0"),
    "step8": (CC + "plmove/walk_t_gravel_8.ogg", "ali-6868", 384878, "CC0"),
    "step9": (CC + "plmove/walk_t_gravel_9.ogg", "ali-6868", 384879, "CC0"),
    "step10": (CC + "plmove/walk_t_gravel_10.ogg", "ali-6868", 384880, "CC0"),
    "puddle": (CC + "plmove/walk_t_water_sh_1.ogg", "nathanaelj83", 145242, "CC0"),
    "brook": ("https://raw.githubusercontent.com/luanti-org/minetest_game/master/mods/env_sounds/sounds/env_sounds_water.4.ogg", "Halion", 17785, "CC0"),
    "wade1": (CC + "plmove/walk_water_6.ogg", "dawidwmika", 372518, "CC0"),
    "wade2": (CC + "plmove/walk_water_8.ogg", "dawidwmika", 372518, "CC0"),
    "wade3": (CC + "plmove/walk_water_9.ogg", "dawidwmika", 372518, "CC0"),
    "wade4": (CC + "plmove/walk_water_10.ogg", "dawidwmika", 372518, "CC0"),
    "hurt1": (CC + "deal_damage/hurt_m/hurt_m_1.ogg", "micahlg", 413181, "CC0"),
    "hurt2": (CC + "deal_damage/hurt_m/hurt_m_2.ogg", "micahlg", 413183, "CC0"),
    "hurt3": (CC + "deal_damage/hurt_m/hurt_m_3.ogg", "micahlg", 413184, "CC0"),
    "hurt4": (CC + "deal_damage/hurt_m/hurt_m_4.ogg", "micahlg", 413185, "CC0"),
    "moan1": (CC + "mon_death/zombie_death/zombie_death_3.ogg", "bananplyte", 452347, "CC0"),
    "moan2": (CC + "mon_death/zombie_death/zombie_death_4.ogg", "tonsil5", 555412, "CC0"),
    "moan3": (CC + "speech/zombie/speech_zombie_groan_1.ogg", "FuzzyTuesday", 730386, "CC0"),
    "breath_man": (CC + "speech/ferals/male_heavy_breathing_1.ogg", "Teebee_Deael", 620932, "CC0"),
    "panel1": (CC + "smash_success/hit_vehicle/hit_vehicle1.ogg", "Halleck", 121621, "CC BY"),
    "panel2": (CC + "smash_success/hit_vehicle/hit_vehicle2.ogg", "Halleck", 121621, "CC BY"),
    "panel3": (CC + "smash_success/hit_vehicle/hit_vehicle3.ogg", "Halleck", 121621, "CC BY"),
    "panel4": (CC + "smash_success/hit_vehicle/hit_vehicle4.ogg", "Halleck", 121621, "CC BY"),
    "door": (CC + "vehicle_close/door/close_car_door.ogg", "monotraum", 208695, "CC0"),
    "trunk": (CC + "vehicle_close/trunk/close_car_trunk.ogg", "jackthemurray", 433591, "CC0"),
    "clink": (CC + "smash_fail/glass/smash_fail_glass_1.ogg", "Sheyvan", 523254, "CC0"),
    "curtain1": (CC + "open_door/window/open_curtain.ogg", "cmusounddesign", 84708, "CC BY 3.0"),
    "curtain2": (CC + "close_door/window/close_curtain.ogg", "cmusounddesign", 84708, "CC BY 3.0"),
    "snap1": (SP + "perc_snap.flac", "SoundCollectah", 109400, "CC0"),
    "snap2": (SP + "perc_snap2.flac", "Peram", 158615, "CC0"),
    "tape": (CO + "bb%20-%20Toolbox%20Rummaging%20(Sept%202021)/Pull%20Tape%203.wav", "Ben Burnes", "https://abstractionmusic.com", "CC0"),
    "peel1": (CO + "Micro%20Pack%20-%20CaptSubtle%20-%20Melon/Peel%20Sticker%201.wav", "Ben Burnes and CaptSubtle", "https://abstractionmusic.com", "CC0"),
    "peel2": (CO + "Micro%20Pack%20-%20CaptSubtle%20-%20Melon/Peel%20Sticker%202.wav", "Ben Burnes and CaptSubtle", "https://abstractionmusic.com", "CC0"),
    "cracks1": (CO + "BB_Retail%20Therapy%20Sample%20Pack/Crinkle%20Plastic%2010.wav", "Ben Burnes", "https://abstractionmusic.com", "CC0"),
    "cracks2": (CO + "BB_Retail%20Therapy%20Sample%20Pack/Crinkle%20Plastic%2011.wav", "Ben Burnes", "https://abstractionmusic.com", "CC0"),
    "bite": (CO + "80-CC0-creature-SFX/eat_03.ogg", "rubberduck", "https://opengameart.org/users/rubberduck", "CC0"),
    "spit1": (CO + "80-CC0-creature-SFX/spit_01.ogg", "rubberduck", "https://opengameart.org/users/rubberduck", "CC0"),
    "spit2": (CO + "80-CC0-creature-SFX/spit_02.ogg", "rubberduck", "https://opengameart.org/users/rubberduck", "CC0"),
    "spit3": (CO + "80-CC0-creature-SFX/spit_03.ogg", "rubberduck", "https://opengameart.org/users/rubberduck", "CC0"),
    "clack1": (CO + "100-cc0-sfx-2/sfx100v2_stones_01.ogg", "rubberduck", "https://opengameart.org/users/rubberduck", "CC0"),
    "clack2": (CO + "100-cc0-sfx-2/sfx100v2_stones_02.ogg", "rubberduck", "https://opengameart.org/users/rubberduck", "CC0"),
    "clack3": (CO + "100-cc0-sfx-2/sfx100v2_stones_03.ogg", "rubberduck", "https://opengameart.org/users/rubberduck", "CC0"),
    "tick1": (CO + "75-cc0-breaking-falling-hit-sfx/bfh1_rock_falling_01.ogg", "rubberduck", "https://opengameart.org/users/rubberduck", "CC0"),
    "tick2": (CO + "75-cc0-breaking-falling-hit-sfx/bfh1_rock_falling_02.ogg", "rubberduck", "https://opengameart.org/users/rubberduck", "CC0"),
    "tick3": (CO + "75-cc0-breaking-falling-hit-sfx/bfh1_rock_falling_05.ogg", "rubberduck", "https://opengameart.org/users/rubberduck", "CC0"),
    "mud1": (CO + "25-CC0-mud-sfx/mud_02.ogg", "rubberduck", "https://opengameart.org/users/rubberduck", "CC0"),
    "mud2": (CO + "25-CC0-mud-sfx/mud_17.ogg", "rubberduck", "https://opengameart.org/users/rubberduck", "CC0"),
    "mud3": (CO + "25-CC0-mud-sfx/mud_20.ogg", "rubberduck", "https://opengameart.org/users/rubberduck", "CC0"),
    "crickets1": (ESC + "4-202749-A-13.wav", "rayjensen", 202749, "CC0"),
    "crickets2": (ESC + "4-195707-A-13.wav", "adneonlux", 195707, "CC0"),
    "idle1": (ESC + "4-186940-A-44.wav", "ReadeOnly", 186940, "CC0"),
    "idle2": (ESC + "3-128160-A-44.wav", "ibirdfilm", 128160, "CC0"),
    "horn2": (ESC + "2-125520-A-43.wav", "krissyeliot", 125520, "CC0"),
    "horn3": (ESC + "4-175855-A-43.wav", "toiletrolltube", 175855, "CC0"),
    "horn": (CC + "vehicle/horn_medium/horn_medium.ogg", "Legnalegna55", 545015, "CC0"),
    "heart": (CC + "plmove/fatigue/fatigue_low.ogg", "klankbeeld", 181954, "CC BY 4.0"),
}

def path(name): return os.path.join(OPEN, name + os.path.splitext(CLIPS[name][0])[1])

def fetch():
    os.makedirs(OPEN, exist_ok=True)
    for name, (address, who, number, licence) in CLIPS.items():
        p = path(name)
        if os.path.exists(p): continue
        subprocess.run(["curl", "-sS", "-f", "-L", "-m", "90", "-o", p + ".part", address], check=True); os.replace(p + ".part", p); print(name, "by", who)

def speech():
    os.makedirs(SPEECH, exist_ok=True)
    for name, address in ENGINES.items():
        p = os.path.join(SPEECH, name)
        if os.path.exists(p): continue
        subprocess.run(["curl", "-sS", "-f", "-L", "-o", p + ".part", address], check=True)
        if address.endswith("bz2"): os.makedirs(p + ".new", exist_ok=True); subprocess.run(["tar", "xjf", p + ".part", "-C", p + ".new", "--strip-components=1"], check=True); os.remove(p + ".part"); os.replace(p + ".new", p)
        else: os.replace(p + ".part", p)
        print(name)

def credits():
    seen = {}
    for name, (address, who, number, licence) in CLIPS.items(): seen.setdefault((licence, who, number), []).append(name)
    for (licence, who, number), names in sorted(seen.items(), key=lambda c: (not c[0][0].startswith("CC BY"), c[0][0], c[0][1].lower())): print(f"{licence:14} {who:22} {number if isinstance(number, str) else f'https://freesound.org/s/{number}/'}   ({', '.join(names)})")

if __name__ == "__main__": {"credits": credits, "speech": speech}.get(sys.argv[1] if len(sys.argv) > 1 else "", fetch)()
