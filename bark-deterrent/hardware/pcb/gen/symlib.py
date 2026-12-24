"""Load symbols from the installed KiCad libraries, flattening `extends`."""

from __future__ import annotations

import copy
import functools
from pathlib import Path

from sexpr import Q, find, find_all, parse

SYMBOL_DIR = Path("/usr/share/kicad/symbols")


@functools.lru_cache(maxsize=None)
def _library(lib: str):
    tree = parse((SYMBOL_DIR / f"{lib}.kicad_sym").read_text())
    return {e[1]: e for e in find_all(tree, "symbol")}


def load(lib_id: str):
    """Return a flattened symbol definition named 'Lib:Name' (for lib_symbols)."""
    lib, name = lib_id.split(":", 1)
    syms = _library(lib)
    sym = copy.deepcopy(syms[name])
    ext = find(sym, "extends")
    if ext is not None:
        parent = copy.deepcopy(syms[ext[1]])
        pname = parent[1]
        # Child keeps its own properties; graphics and pins come from the parent.
        child_props = {p[1]: p for p in find_all(sym, "property")}
        flat = ["symbol", Q(name)]
        for e in parent[2:]:
            if isinstance(e, list) and e and e[0] == "property":
                flat.append(child_props.pop(e[1], e))
            elif isinstance(e, list) and e and e[0] == "symbol":
                unit = copy.deepcopy(e)
                unit[1] = Q(str(unit[1]).replace(pname, name, 1))
                flat.append(unit)
            else:
                flat.append(e)
        for p in child_props.values():
            flat.append(p)
        sym = flat
    sym[1] = Q(lib_id)
    return sym


def pins(lib_id: str):
    """{pin_number: (x, y, angle, name, type)} in symbol coordinates (y up)."""
    sym = load(lib_id)
    out = {}
    for unit in find_all(sym, "symbol"):
        for p in find_all(unit, "pin"):
            at = find(p, "at")
            num = find(p, "number")[1]
            name = find(p, "name")[1]
            out[str(num)] = (float(at[1]), float(at[2]), float(at[3]) if len(at) > 3 else 0.0, str(name), p[1])
    return out


def prop(lib_id: str, key: str) -> str | None:
    for p in find_all(load(lib_id), "property"):
        if p[1] == key:
            return str(p[2])
    return None
