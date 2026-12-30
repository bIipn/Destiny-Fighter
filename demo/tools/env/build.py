"""Builds the models of the lot. Run by build.sh:

    blender -b --factory-startup -P build.py -- [name ...]        (no names: every model, then scene.txt)
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from place import far, ground, icehouse, props  # noqa: E402
from trucks import cargo, fleet  # noqa: E402

MODELS = {
    "ground": ground.build,
    "desert": ground.desert,
    "tracks": ground.tracks,
    "wet": ground.wet,
    "icehouse": icehouse.build,
    "cooler_red": lambda n: props.cooler(n, "red", big=True),
    "cooler_blue": lambda n: props.cooler(n, "blue"),
    "bottle_a": lambda n: props.bottles(n, "label_a"),
    "bottle_b": lambda n: props.bottles(n, "label_b", "green_glass"),
    "bottle_down": lambda n: props.bottles(n, "label_a", lying=True),
    "can_a": lambda n: props.can(n, "can_a"),
    "can_b": lambda n: props.can(n, "can_b"),
    "can_crushed": lambda n: props.can(n, "can_b", crushed=True),
    "phone_cup": props.phone_cup,
    "folding_chair": props.folding_chair,
    "pallet": props.pallet,
    "hard_hat": props.hard_hat,
    "gloves": props.gloves,
    "dumpster": props.dumpster,
    "picnic_table": props.picnic_table,
    "ice_machine": props.ice_machine,
    "propane_cage": props.propane_cage,
    "spare_tire": props.spare_tire,
    "power_pole": far.power_pole,
    "power_pole_plain": lambda n: far.power_pole(n, transformer=False),
    "pole_span": far.pole_span,
    "bulb_string": far.bulb_string,
    "fence": far.fence,
    "creosote_1": lambda n: far.creosote(n, 1, 1.35),
    "creosote_2": lambda n: far.creosote(n, 2, 1.05),
    "mesquite": far.mesquite,
    "grass": far.grass,
    "tumbleweed": far.tumbleweed,
    "pumpjack": far.pumpjack,
    "tank_battery": far.tank_battery,
    "flare_stack": far.flare_stack,
    "highway": far.highway,
    "sign_road": lambda n: far.road_sign(n, "road_name", 3.2),
    "sign_route": lambda n: far.road_sign(n, "route", 0.75),
    **{"plate_%d" % i: props.number_plate for i in range(12)},
    **{"pebble_%d" % i: (lambda n, i=i, q=q: ground.rock(n, *q, 100 + i, split=False)) for i, q in enumerate(ground.PEBBLES, 1)},
    **{"rock_%d" % i: (lambda n, i=i, q=q: ground.rock(n, *q, 110 + i)) for i, q in enumerate(ground.ROCKS, 1)},
    **{n: fleet.build for n in fleet.SPECS},
    **cargo.MODELS,
    "cargo_door_sign": fleet.door_sign,
    "cargo_markers": fleet.roof_markers,
}

if __name__ == "__main__":
    import scene
    for name in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []) or [*MODELS, "scene"]:
        start = time.time()
        if name == "scene":
            scene.build()
        else:
            MODELS[name](name).save()
        print("  %.1f s" % (time.time() - start))
