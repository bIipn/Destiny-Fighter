"""One file per group of moves. A function marked @move makes one clip; build.py finds them all here."""
import importlib
import pkgutil

MOVES = {}


def move(f): MOVES[f.__name__] = f; return f


def load():
    for m in pkgutil.iter_modules(__path__): importlib.import_module(f"moves.{m.name}")
    return MOVES
