"""Makes the models of the Twelve. Runs inside Blender, all of them or the ones that are named:

    blender -b --factory-startup -P build.py -- [canvas] [fence] ...
"""

import importlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, *[".."] * 3))
sys.path[:0] = [HERE, os.path.join(TOOLS, "env"), TOOLS]

PARTS = ("ring", "hall", "bowl")

if __name__ == "__main__":
    models = {}
    for part in PARTS:
        models.update(importlib.import_module("parts." + part).MODELS)
    names = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    for name in names or models:
        models[name]()
