"""Gets the open recordings the sounds are built from. Most are CC0 (no strings). The CC BY ones may be used and sold too, but the game has to name who made them.
    python fetch.py            into $DF_AUDIO_WORK/open
    python fetch.py credits    prints who made what
"""
import os, subprocess, sys
from kit import WORK

ESC = "https://raw.githubusercontent.com/karolpiczak/ESC-50/master/audio/"                 # Freesound clips with the licence of each one listed
MT = "https://raw.githubusercontent.com/luanti-org/minetest_game/master/mods/default/sounds/"
CC = "https://raw.githubusercontent.com/Fris0uman/CDDA-Soundpacks/02b65460a808624b500013d4b9aa71dccd968817/sound/CC-Sounds/"      # the same, a credits file in every folder
BL = "https://raw.githubusercontent.com/rafaelmardojai/blanket/master/data/resources/sounds/"      # a listening app that lists the source and licence of each of its recordings
OPEN = os.path.join(WORK, "open")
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
    "throat2": (ESC + "4-154443-A-24.wav", "ecfike", 154443, "CC0"),
    "throat3": (ESC + "5-184871-A-24.wav", "Eelke", 184871, "CC0"),
    "throat4": (ESC + "2-123896-A-24.wav", "Sempoo", 123896, "CC0"),
    "throat5": (ESC + "5-204604-A-24.wav", "pikachu09", 204604, "CC0"),
    "throat6": (ESC + "3-146873-A-24.wav", "tgfcoder", 146873, "CC0"),
    "laugh1": (ESC + "5-263775-A-26.wav", "scottemoil", 263775, "CC0"),
    "laugh2": (ESC + "5-263775-B-26.wav", "scottemoil", 263775, "CC0"),
    "laugh3": (ESC + "3-119459-A-26.wav", "Eneasz", 119459, "CC0"),
    "snore1": (ESC + "1-20545-A-28.wav", "sirplus", 20545, "CC0"),
    "snore2": (ESC + "3-151557-A-28.wav", "Erik Pritzens", 151557, "CC0"),
    "snore3": (ESC + "5-244459-A-28.wav", "milton.", 244459, "CC0"),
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
    "laugh7": (ESC + "4-181599-A-26.wav", "JulieBaka", 181599, "CC0"),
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
    "hurt1": (CC + "deal_damage/hurt_m/hurt_m_1.ogg", "micahlg", 413181, "CC0"),
    "hurt2": (CC + "deal_damage/hurt_m/hurt_m_2.ogg", "micahlg", 413183, "CC0"),
    "hurt3": (CC + "deal_damage/hurt_m/hurt_m_3.ogg", "micahlg", 413184, "CC0"),
    "hurt4": (CC + "deal_damage/hurt_m/hurt_m_4.ogg", "micahlg", 413185, "CC0"),
    "breath_man": (CC + "speech/ferals/male_heavy_breathing_1.ogg", "Teebee_Deael", 620932, "CC0"),
    "night1": (CC + "environment/weather/night/clear_night_3.ogg", "rsn267", 209804, "CC0"),
    "night2": (CC + "environment/weather/night/clear_night_2.ogg", "GiovanniProvenzale", 237161, "CC BY 4.0"),
    "panel1": (CC + "smash_success/hit_vehicle/hit_vehicle1.ogg", "Halleck", 121621, "CC BY"),
    "panel2": (CC + "smash_success/hit_vehicle/hit_vehicle2.ogg", "Halleck", 121621, "CC BY"),
    "panel3": (CC + "smash_success/hit_vehicle/hit_vehicle3.ogg", "Halleck", 121621, "CC BY"),
    "panel4": (CC + "smash_success/hit_vehicle/hit_vehicle4.ogg", "Halleck", 121621, "CC BY"),
    "door": (CC + "vehicle_close/door/close_car_door.ogg", "monotraum", 208695, "CC0"),
    "trunk": (CC + "vehicle_close/trunk/close_car_trunk.ogg", "jackthemurray", 433591, "CC0"),
    "engine_start": (CC + "engine_start/combustion/engine_start_combustion.ogg", "Frederik_Sunne", 324138, "CC BY"),
    "engine_run": (CC + "engine_working_external/combustion/engine_working_external_combustion.ogg", "Frederik_Sunne", 324138, "CC BY"),
    "curtain1": (CC + "open_door/window/open_curtain.ogg", "cmusounddesign", 84708, "CC BY 3.0"),
    "curtain2": (CC + "close_door/window/close_curtain.ogg", "cmusounddesign", 84708, "CC BY 3.0"),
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

def credits():
    seen = {}
    for name, (address, who, number, licence) in CLIPS.items(): seen.setdefault((licence, who, number), []).append(name)
    for (licence, who, number), names in sorted(seen.items(), key=lambda c: (not c[0][0].startswith("CC BY"), c[0][0], c[0][1].lower())): print(f"{licence:14} {who:22} {number if isinstance(number, str) else f'https://freesound.org/s/{number}/'}   ({', '.join(names)})")

if __name__ == "__main__": credits() if "credits" in sys.argv[1:] else fetch()
