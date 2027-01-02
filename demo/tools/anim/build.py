#!/usr/bin/env python3
"""Builds every clip in assets/anim/ except pair/.

    python3 build.py                    everything, and clips.txt
    python3 build.py boone truck/jab    only clips whose path contains one of these words

The table below is the whole list: the clip, how it is made, and from what.
"""

import os
import sys
import time
import traceback
import boone
import payoff
import scene
import truck
from crowd import dangle, filming, fist_pump, hang, holding_drink, loop, on_his_hands, pockets, shove, sitting, slouch, wince
from sources import DEMO
from styles import boone as fists

OUT = os.environ.get("DF_ANIM_OUT", os.path.join(DEMO, "assets", "anim"))

# clip: (is it a loop, how to make it). For loop() and sitting(): recorded take, from second, length in seconds
CLIPS = {
    # ---- the lot, standing
    "crowd/idle_1": (True, lambda: loop("rbx/m_idle_neutral_08", 23.2, 5.0, edit=lambda m: slouch(m, 4))),  # arms folded
    "crowd/idle_2": (True, lambda: loop("rbx/m_idle_waiting_01", 13.0, 6.0)),  # hands on hips
    "crowd/idle_3": (True, lambda: loop("rbx/m_drink_idle", 9.0, 7.0, edit=holding_drink)),  # a beer at his belt
    "crowd/idle_4": (True, lambda: loop("rbx/m_idle_drunk_01", 22.0, 7.5)),  # swaying
    "crowd/idle_5": (True, lambda: loop("rbx/m_idle_nervous_01", 2.0, 8.0)),  # can't stand still
    "crowd/idle_6": (True, lambda: loop("rbx/m_idle_neutral_04", 14.0, 6.5, edit=pockets)),  # thumbs in his pockets
    "crowd/talk_1": (True, lambda: loop("rbx/m_gestic_talk_relaxed_01", 16.5, 7.0)),
    "crowd/talk_2": (True, lambda: loop("rbx/m_gestic_talk_neutral_04", 6.0, 8.5)),
    "crowd/talk_3": (True, lambda: loop("rbx/m_gestic_talk_excited_01", 14.5, 7.5)),
    "crowd/cheer_1": (True, lambda: loop("rbx/m_cheer_01", 2.6, 6.5)),
    "crowd/cheer_2": (True, lambda: loop("rbx/m_cheer_02", 7.7, 6.0)),
    "crowd/cheer_3": (True, lambda: loop("rbx/m_cheer_04", 0.1, 5.1, hands=("fist", "fist"))),
    "crowd/cheer_4": (True, lambda: loop("rbx/m_cheer_02", 0.1, 4.9)),
    "crowd/cheer_5": (True, lambda: loop("rbx/f_cheer_02", 3.0, 5.0, hands=("loose", "fist"), mirror=True)),
    "crowd/cheer_6": (True, lambda: loop("rbx/m_cheer_05", 0.1, 6.1)),
    "crowd/clap_1": (True, lambda: loop("rbx/m_claphands_01", 0.3, 5.4)),
    "crowd/clap_2": (True, lambda: loop("rbx/m_claphands_02", 3.0, 6.0)),
    "crowd/fistpump_1": (True, lambda: fist_pump("R", 5, 4.4, holler=True)),
    "crowd/fistpump_2": (True, lambda: fist_pump("L", 6, 5.0, seed=8, both=True)),
    "crowd/phone_1": (True, lambda: loop("rbx/m_idle_neutral_04", 14.0, 8.0, edit=filming)),
    "crowd/drink_1": (True, lambda: loop("rbx/m_drink_drinking", 16.5, 7.5, edit=holding_drink)),
    "crowd/wince_1": (False, lambda: wince(1)),  # hands on top of his head
    "crowd/wince_2": (False, lambda: wince(2)),  # a fist to his mouth
    "crowd/shove_1": (False, shove),
    # ---- the lot, on hoods and bed rails
    "crowd/sit_1": (
        True,
        lambda: sitting("rbx/m_sit_chair_idle_relaxed_01", 7.5, 6.5, 0.95, edit=lambda m: hang(on_his_hands(m), size=6)),
    ),
    "crowd/sit_2": (True, lambda: sitting("rbx/m_sit_chair_idle_waiting_02", 3.6, 7.0, 0.95)),
    "crowd/sit_3": (True, lambda: sitting("rbx/m_sit_chair_idle_nervous_01", 10.5, 8.0, 0.95, edit=dangle)),
    # ---- the women in the lot
    "crowd/f_idle_1": (True, lambda: loop("rbx/f_idle_waiting_01", 19.5, 7.0)),
    "crowd/f_idle_2": (True, lambda: loop("rbx/f_gestic_listen_self-assured_01", 8.0, 8.0)),
    "crowd/f_idle_3": (True, lambda: loop("rbx/f_idle_neutral_08", 5.0, 7.5)),
    "crowd/f_cheer_1": (True, lambda: loop("rbx/f_cheer_01", 2.0, 6.5)),
    "crowd/f_cheer_2": (True, lambda: loop("rbx/f_cheer_02", 2.8, 5.6)),
    "crowd/f_cheer_3": (True, lambda: loop("rbx/f_cheer_05", 0.4, 5.1)),
    "crowd/f_clap_1": (True, lambda: loop("rbx/f_claphands_01", 3.0, 6.0)),
    "crowd/f_sit_1": (True, lambda: sitting("rbx/f_sit_chair_idle_relaxed_01", 9.0, 7.0, 0.95)),
    # ---- Boone, fighting
    "boone/stance": (True, boone.stance),
    "boone/stance_tired": (True, boone.stance_tired),
    "boone/guard": (True, boone.guard_loop),
    "boone/jab": (False, fists.jab),
    "boone/right": (False, fists.right),
    "boone/guard_hit": (False, boone.guard_hit),
    "boone/slip_l": (False, fists.slip_l),
    "boone/slip_r": (False, fists.slip_r),
    "boone/slip_b": (False, fists.slip_b),
    "boone/hit_l": (False, lambda: boone.hit("l")),
    "boone/hit_r": (False, lambda: boone.hit("r")),
    "boone/hit_f": (False, lambda: boone.hit("f")),
    "boone/hit_heavy_l": (False, lambda: boone.hit_heavy("l")),
    "boone/hit_heavy_r": (False, lambda: boone.hit_heavy("r")),
    "boone/hit_body": (False, boone.hit_body),
    "boone/stagger": (False, boone.stagger),
    "boone/shoved": (False, boone.shoved),
    "boone/ko_back": (False, boone.ko_back),
    "boone/ko_front": (False, boone.ko_front),
    # ---- Truck, fighting
    "truck/stance": (True, truck.stance),
    "truck/stance_tired": (True, truck.stance_tired),
    "truck/stalk": (True, truck.stalk),
    "truck/paw": (False, truck.paw),
    "truck/hook": (False, truck.hook),
    "truck/wide_right": (False, truck.wide_right),
    "truck/wide_right_miss": (False, truck.wide_right_miss),
    "truck/laugh": (False, truck.laugh),
    "truck/winded": (False, truck.winded),
    "truck/winded_loop": (True, truck.winded_loop),
    "truck/hit_l": (False, lambda: truck.hit("l")),
    "truck/hit_r": (False, lambda: truck.hit("r")),
    "truck/hit_f": (False, lambda: truck.hit("f")),
    "truck/hit_heavy_l": (False, lambda: truck.hit_heavy("l")),
    "truck/hit_heavy_r": (False, lambda: truck.hit_heavy("r")),
    "truck/hit_body": (False, truck.hit_body),
    "truck/stagger": (False, truck.stagger),
    "truck/shoved": (False, truck.shoved),
    "truck/ko_back": (False, truck.ko_back),
    "truck/ko_front": (False, truck.ko_front),
    # ---- the cast between fights
    "scene/lonnie_hype_1": (
        True,
        lambda: scene.working_the_lot("cmu/14_24", 9.3, 6.7, rooted=False),
    ),  # come on, come on: beckoning the whole lot
    "scene/lonnie_hype_2": (True, lambda: scene.working_the_lot("cmu/13_27", 19.6, 5.8)),  # both arms up: here he is
    "scene/lonnie_hype_3": (True, scene.lonnie_rules),  # no this, no that, and you over there
    "scene/lonnie_hype_4": (
        True,
        lambda: scene.working_the_lot("cmu/14_26", 7.5, 5.7),
    ),  # one arm over every truck here, then both up
    "scene/lonnie_talk_1": (
        True,
        lambda: scene.working_the_lot("cmu/19_08", 0.4, 4.4, rooted=False, nod=6, k=0.7),
    ),  # close, fast hands
    "scene/lonnie_talk_2": (
        True,
        lambda: scene.lonnie("rbx/m_gestic_talk_self_assured_02", 14.0, 5.5, k=0.9),
    ),  # the quiet one: for once he isn't selling
    "scene/lonnie_talk_3": (
        True,
        lambda: scene.working_the_lot("cmu/19_08", 10.0, 5.8, rooted=False, nod=8, k=0.75),
    ),  # in the corner, one minute, everything at once
    "scene/lonnie_listen": (True, lambda: scene.lonnie("rbx/m_gestic_listen_angry_01", 6.0, 6.0, hands=("half", "half"), k=1.0)),
    "scene/lonnie_tape": (True, scene.lonnie_tape),
    # the pay-off on the hood, in its order
    "scene/lonnie_count": (True, payoff.lonnie_count),
    "scene/lonnie_pay": (False, payoff.lonnie_pay),
    "scene/boone_take": (False, payoff.boone_take),
    "scene/lonnie_minus": (False, payoff.lonnie_minus),
    "scene/lonnie_rest": (False, payoff.lonnie_rest),
    "scene/lonnie_tithe": (False, payoff.lonnie_tithe),
    "scene/lonnie_lean": (True, payoff.lonnie_lean),
    "scene/lonnie_snap": (False, payoff.lonnie_snap),
    "scene/boone_cash": (True, payoff.boone_cash),
    "scene/boone_look": (False, payoff.boone_look),
    "scene/boone_sit_tape": (True, scene.boone_sit_tape),
    "scene/boone_sit_ice": (True, scene.boone_sit_ice),
    "scene/boone_stand": (True, scene.boone_stand),
    "scene/boone_walk": (True, scene.boone_walk),
    "scene/boone_rise": (False, scene.boone_rise),
    "scene/truck_stand": (True, scene.truck_stand),
    "scene/truck_hairtie": (False, scene.truck_hairtie),
    "scene/truck_sit_phone": (True, scene.truck_sit_phone),
    "scene/strother_seeds": (True, scene.strother_seeds),
    "scene/strother_stop": (False, scene.strother_stop),
    "scene/wyatt_talk": (True, scene.wyatt_talk),
    "scene/wyatt_nod": (False, scene.wyatt_nod),
    "scene/ofelia_talk": (True, lambda: loop("rbx/f_gestic_talk_angry_01", 4.6, 6.0, hands=("half", "open"), who="ofelia")),
    "scene/ofelia_hold": (True, scene.ofelia_hold),
    "scene/ofelia_arms": (True, lambda: loop("rbx/m_idle_neutral_08", 22.0, 5.7, mirror=True, who="ofelia")),  # folded
}


def build(words):
    failed = []
    for clip, (loops, make) in CLIPS.items():
        if words and not any(w in clip for w in words):
            continue
        start = time.time()
        path = os.path.join(OUT, clip + ".dfa")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        try:
            m = make()
        except Exception:
            traceback.print_exc()
            failed.append(clip)
            continue  # keep the old file and carry on with the rest
        if clip.startswith(("boone/", "truck/")) and not any(w in clip for w in ("/ko_", "/paw", "/laugh", "/winded")):
            m.natural()  # no joint of a man goes further than one does
        if not clip.startswith("crowd/") and "/ko_" not in clip:
            m.off_body(wrap=loops)  # the crowd is too far away to notice, and out_cold() sees to it by itself
        m.save(path, loop=loops)
        kind, events = "loop" if loops else "    ", " ".join(f"{e}@{t:.2f}" for t, e in m.events)
        print(f"{clip:26s} {m.seconds:5.2f} s {kind} {events}  ({time.time() - start:.1f} s to make)", flush=True)
    listing = sorted(os.path.relpath(os.path.join(d, f), OUT) for d, _, fs in os.walk(OUT) for f in fs if f.endswith(".dfa"))
    with open(os.path.join(OUT, "clips.txt.tmp"), "w") as f:
        f.write("\n".join(listing) + "\n")
    os.replace(os.path.join(OUT, "clips.txt.tmp"), os.path.join(OUT, "clips.txt"))
    print(len(listing), "clips listed", "FAILED: " + ", ".join(failed) if failed else "")
    return bool(failed)


if __name__ == "__main__":
    sys.exit(build(sys.argv[1:]))
