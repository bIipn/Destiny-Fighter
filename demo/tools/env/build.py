"""Builds the models of the lot. Run by build.sh:

    blender -b --factory-startup -P build.py -- [name ...]        (no names: every model, then scene.txt)
    blender -b --factory-startup -P build.py -- light [name ...]  (the phone's trucks: whole and clean at a quarter of the triangles)
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit  # noqa: E402
import place.sheet  # noqa: E402  who shares which picture
import trucks.sheet  # noqa: E402
from place import far, ground, hands, horizon, icehouse, props  # noqa: E402
from trucks import cargo, fleet  # noqa: E402

MODELS = {
    "ground": ground.build,
    "desert": ground.desert,
    "worn": ground.worn,
    "tracks": ground.tracks,
    "wet": ground.wet,
    "icehouse": icehouse.build,
    "cooler_red": lambda n: props.cooler(n, "red", big=True),
    "phone_cup": props.phone_cup,
    "spare_tire": props.spare_tire,
    "ice_bag": hands.ice_bag,
    "phone": hands.phone,
    "cash_note_1": lambda n: hands.cash_note(n, 4, 0.006),
    "cash_note_2": lambda n: hands.cash_note(n, 9, -0.007),
    "cash_heap": hands.cash_heap,
    "cash_heap_big": lambda n: hands.cash_heap(n, 29, 1.30, 0.034, 21),
    "cash_stack": hands.cash_stack,
    "cash_wad": hands.cash_wad,
    "cash_500": hands.cash_500,
    "cash_folded": hands.cash_folded,
    "seed_shells": hands.seed_shells,
    "power_pole": far.power_pole,
    "power_pole_plain": lambda n: far.power_pole(n, transformer=False),
    "pole_span": far.pole_span,
    "fence": far.fence,
    "creosote_1": lambda n: far.creosote(n, 1, 1.35),
    "creosote_2": lambda n: far.creosote(n, 2, 1.05),
    "mesquite": far.mesquite,
    "grass": far.grass,
    "tumbleweed": far.tumbleweed,
    "oil_pump": far.pumpjack,
    "pump_beam": far.pump_beam,
    "pump_arms": far.pump_arms,
    "pump_crank": far.pump_crank,
    "tank_battery": far.tank_battery,
    "flare_stack": far.flare_stack,
    "highway": far.highway,
    "horizon": horizon.build,
    "horizon_lamps": horizon.lamps,
    "tower_lamps": horizon.tower_lamps,
    "far_car": horizon.car,
    **{"pebble_%d" % i: (lambda n, i=i, q=q: ground.rock(n, *q, 100 + i, split=False)) for i, q in enumerate(ground.PEBBLES, 1)},
    **{"rock_%d" % i: (lambda n, i=i, q=q: ground.rock(n, *q, 110 + i)) for i, q in enumerate(ground.ROCKS, 1)},
    **{n: fleet.build for n in fleet.SPECS},
    **cargo.MODELS,
    "strother_window": fleet.window,
    "strother_lamp": fleet.bed_lamp,
    "cargo_cab_light": fleet.cab_light,
    "cargo_driver": fleet.cab_driver,
    "cargo_markers": fleet.roof_markers,
}

if __name__ == "__main__":
    import scene
    names = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    kit.LIGHT = names[:1] == ["light"]
    names = list(dict.fromkeys("scene" if n in ("left_behind", "gone_later") else n for n in names))  # these two are made with the scene
    wrong = [n for n in names if n not in MODELS and n not in ("light", "scene")]
    if wrong:
        sys.exit("No model is called %s. There are: %s" % (", ".join(wrong), ", ".join([*MODELS, "scene"])))
    for name in (names[1:] or fleet.SPECS) if kit.LIGHT else names or [*MODELS, "scene"]:
        start = time.time()
        if kit.LIGHT:
            fleet.build(name).save(os.path.join(kit.HERE, "light"))
        elif name == "scene":
            scene.build()
        else:
            MODELS[name](name).save()
        print("  %.1f s" % (time.time() - start))
